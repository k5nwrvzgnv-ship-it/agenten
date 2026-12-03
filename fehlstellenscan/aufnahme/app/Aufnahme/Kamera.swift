// Kamera: nur die Weitwinkel-Hauptkamera (kein Makrowechsel), Belichtung und Weißabgleich gesperrt und gespeichert.
// Modus „fest“: gesetzte Werte, Priorität Tempo (nur so hält iOS sie ein, 12 MP).
// Modus „fein“: größte Auflösung (48 MP, wo vorhanden), iOS darf von den Werten abweichen. Die echten Werte jedes
// Fotos gehen mit zum Mac.
// Modus „roh“ (Jan 03.12.2026): wie „fest“, dazu aus derselben Aufnahme Bayer-RAW als DNG (12-MP-Klasse). Ob das
// iPhone fremden Apps Bayer-RAW gibt, steht in „roh“ des Zustands; ProRAW (nur Pro-Modelle) wird nicht benutzt.
import AVFoundation
import Combine
import CoreImage
import ImageIO
import UIKit

struct KameraFehler: LocalizedError {
    let text: String
    var errorDescription: String? { text }
}

struct Foto {
    let daten: Data
    let roh: Data?
    let werte: String
}

final class Kamera: NSObject, ObservableObject {
    let session = AVCaptureSession()
    @Published var anzeige = ""

    private let warteschlange = DispatchQueue(label: "kamera")
    private let bildschlange = DispatchQueue(label: "bilder")
    private let ausgabe = AVCapturePhotoOutput()
    private let video = AVCaptureVideoDataOutput()
    private let kontext = CIContext()
    private let schloss = NSLock()
    private let speicher = UserDefaults.standard
    private var geraet: AVCaptureDevice?
    private var letztesBild: CVPixelBuffer?
    private var letzterFehler = ""
    private var modus = "fest"
    private var rohFormat: OSType?
    private var letzterFokus = ""
    private var laeuft = false
    private var empfaenger: FotoEmpfaenger?

    var fehler: String { schloss.withLock { letzterFehler } }

    // MARK: Einrichten

    func start() {
        AVCaptureDevice.requestAccess(for: .video) { ok in
            self.warteschlange.async {
                guard ok else {
                    self.merke("Kamerazugriff fehlt: Einstellungen, Aufnahme, Kamera.")
                    return
                }
                self.richteEin()
            }
        }
    }

    private func merke(_ text: String) { schloss.withLock { letzterFehler = text } }

    private func richteEin() {
        if laeuft { return }
        guard let g = AVCaptureDevice.default(.builtInWideAngleCamera, for: .video, position: .back),
              let eingang = try? AVCaptureDeviceInput(device: g) else {
            merke("Keine Rückkamera gefunden.")
            return
        }
        session.beginConfiguration()
        session.sessionPreset = .photo
        guard session.canAddInput(eingang), session.canAddOutput(ausgabe), session.canAddOutput(video) else {
            session.commitConfiguration()
            merke("Kamera lässt sich nicht einrichten.")
            return
        }
        session.addInput(eingang)
        session.addOutput(ausgabe)
        session.addOutput(video)
        video.alwaysDiscardsLateVideoFrames = true
        video.videoSettings = [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA]
        video.setSampleBufferDelegate(self, queue: bildschlange)
        ausgabe.maxPhotoQualityPrioritization = .quality
        session.commitConfiguration()

        // Nach dem Verbinden, weil die Session vorher noch das Format wählt
        if let groesste = g.activeFormat.supportedMaxPhotoDimensions.max(by: { $0.width < $1.width }) {
            ausgabe.maxPhotoDimensions = groesste
        }
        rohFormat = ausgabe.availableRawPhotoPixelFormatTypes.first {
            AVCapturePhotoOutput.isBayerRAWPixelFormat($0) && !AVCapturePhotoOutput.isAppleProRAWPixelFormat($0)
        }
        // Winkel 0 = Sensorlage quer, unabhängig davon, wie das Handy auf der Box liegt
        for c in [ausgabe.connection(with: .video), video.connection(with: .video)] {
            if let c, c.isVideoRotationAngleSupported(0) { c.videoRotationAngle = 0 }
        }
        geraet = g
        modus = speicher.string(forKey: "modus") ?? "fest"
        session.startRunning()
        laeuft = true
        Task {
            do {
                if self.speicher.double(forKey: "dauer") > 0 {
                    try await self.wendeGespeichertesAn()
                } else {
                    try self.automatik()     // gesperrt wird erst beim Einmessen am Mac
                }
            } catch {
                self.merke(error.localizedDescription)
            }
            self.zeige()
        }
    }

    private func mitGeraet(_ tu: (AVCaptureDevice) throws -> Void) throws {
        guard let g = geraet else { throw KameraFehler(text: "Kamera ist noch nicht bereit.") }
        try g.lockForConfiguration()
        defer { g.unlockForConfiguration() }
        try tu(g)
    }

    private func pause(_ sekunden: Double) async {
        try? await Task.sleep(nanoseconds: UInt64(sekunden * 1_000_000_000))
    }

    private func warteBis(_ hoechstens: Double, _ fertig: () -> Bool) async {
        await pause(0.4)
        let ende = Date().addingTimeInterval(hoechstens)
        while !fertig() && Date() < ende { await pause(0.1) }
    }

    // MARK: Belichtung, Weißabgleich, Fokus

    private func automatik() throws {
        let mitte = CGPoint(x: 0.5, y: 0.5)
        try mitGeraet { g in
            if g.isExposurePointOfInterestSupported { g.exposurePointOfInterest = mitte }
            if g.isExposureModeSupported(.continuousAutoExposure) { g.exposureMode = .continuousAutoExposure }
            if g.isWhiteBalanceModeSupported(.continuousAutoWhiteBalance) {
                g.whiteBalanceMode = .continuousAutoWhiteBalance
            }
            if g.isFocusPointOfInterestSupported { g.focusPointOfInterest = mitte }
            if g.isFocusModeSupported(.autoFocus) { g.focusMode = .autoFocus }
        }
    }

    /// Anteil ausgebrannter Pixel in der Bildmitte (40 % der Breite und Höhe) des letzten Live-Bilds.
    private func ausgebrannt() -> Double {
        guard let p = schloss.withLock({ letztesBild }) else { return 0 }
        CVPixelBufferLockBaseAddress(p, .readOnly)
        defer { CVPixelBufferUnlockBaseAddress(p, .readOnly) }
        guard let start = CVPixelBufferGetBaseAddress(p) else { return 0 }
        let b = CVPixelBufferGetWidth(p), h = CVPixelBufferGetHeight(p), zeile = CVPixelBufferGetBytesPerRow(p)
        let bytes = start.assumingMemoryBound(to: UInt8.self)
        var alle = 0, weg = 0
        for y in stride(from: h * 3 / 10, to: h * 7 / 10, by: 6) {
            for x in stride(from: b * 3 / 10, to: b * 7 / 10, by: 6) {
                let i = y * zeile + x * 4
                alle += 1
                if max(bytes[i], bytes[i + 1], bytes[i + 2]) >= 250 { weg += 1 }
            }
        }
        return alle > 0 ? Double(weg) / Double(alle) : 0
    }

    /// Misst auf die Bildmitte (dort liegt das Holz), sperrt und geht danach dunkler, bis dort fast nichts ausbrennt.
    func einmessen() async throws {
        try automatik()
        await warteBis(4) { [weak self] in
            guard let g = self?.geraet else { return true }
            return !g.isAdjustingExposure && !g.isAdjustingWhiteBalance && !g.isAdjustingFocus
        }
        guard let g = geraet else { throw KameraFehler(text: "Kamera ist noch nicht bereit.") }
        let dauer = CMTimeGetSeconds(g.exposureDuration) * Double(g.iso) / Double(g.activeFormat.minISO)
        let gains = g.deviceWhiteBalanceGains
        speicher.set(dauer * pow(2, -0.5), forKey: "dauer")
        speicher.set([gains.redGain, gains.greenGain, gains.blueGain].map(Double.init), forKey: "weiss")
        try await wendeGespeichertesAn()
        for _ in 0..<12 {
            await pause(0.4)             // Live-Bild muss die neue Belichtung zeigen
            if ausgebrannt() < 0.005 { break }
            try await heller(-0.5)
        }
        letzterFokus = ""
    }

    func heller(_ stufen: Double) async throws {
        let alt = speicher.double(forKey: "dauer")
        guard alt > 0 else { throw KameraFehler(text: "Erst einmessen.") }
        speicher.set(min(2, max(0.00002, alt * pow(2, stufen))), forKey: "dauer")
        try await wendeGespeichertesAn()
    }

    /// „dauer“ ist die Belichtungszeit bei kleinster ISO. Über 1/15 s wird stattdessen die ISO angehoben.
    private func wendeGespeichertesAn() async throws {
        let menge = speicher.double(forKey: "dauer")
        try mitGeraet { g in
            guard g.isExposureModeSupported(.custom) else {
                throw KameraFehler(text: "Diese Kamera erlaubt keine feste Belichtung.")
            }
            let f = g.activeFormat
            let kurz = CMTimeGetSeconds(f.minExposureDuration)
            let lang = min(CMTimeGetSeconds(f.maxExposureDuration), 1.0 / 15.0)
            let zeit = min(lang, max(kurz, menge))
            let iso = min(f.maxISO, max(f.minISO, f.minISO * Float(menge / zeit)))
            g.setExposureModeCustom(duration: CMTime(seconds: zeit, preferredTimescale: 1_000_000_000), iso: iso)
            if let w = speicher.array(forKey: "weiss") as? [Double], w.count == 3,
               g.isLockingWhiteBalanceWithCustomDeviceGainsSupported {
                func grenze(_ x: Double) -> Float { min(g.maxWhiteBalanceGain, max(1, Float(x))) }
                g.setWhiteBalanceModeLocked(with: AVCaptureDevice.WhiteBalanceGains(
                    redGain: grenze(w[0]), greenGain: grenze(w[1]), blueGain: grenze(w[2])))
            }
        }
        await pause(0.4)
        zeige()
    }

    /// Je Balkenseite (gleicher Abstand) einmal scharfstellen, danach bleibt der Fokus stehen.
    private func fokussiere(_ schluessel: String) async throws {
        if schluessel == letzterFokus && !schluessel.isEmpty { return }
        try mitGeraet { g in
            if g.isFocusPointOfInterestSupported { g.focusPointOfInterest = CGPoint(x: 0.5, y: 0.5) }
            if g.isFocusModeSupported(.autoFocus) { g.focusMode = .autoFocus }
        }
        await warteBis(3) { [weak self] in !(self?.geraet?.isAdjustingFocus ?? false) }
        try mitGeraet { g in
            if g.isFocusModeSupported(.locked) { g.focusMode = .locked }
        }
        letzterFokus = schluessel
    }

    func setzeModus(_ neu: String) {
        modus = ["fein", "roh"].contains(neu) ? neu : "fest"
        speicher.set(modus, forKey: "modus")
        zeige()
    }

    // MARK: Foto

    func foto(fokus: String) async throws -> Foto {
        guard laeuft, session.isRunning else { throw KameraFehler(text: "Kamera läuft nicht.") }
        try await fokussiere(fokus)
        let fein = modus == "fein"
        let hevc = ausgabe.availablePhotoCodecTypes.contains(.hevc)
        let format: [String: Any] = hevc ? [AVVideoCodecKey: AVVideoCodecType.hevc] : [AVVideoCodecKey: AVVideoCodecType.jpeg]
        let e: AVCapturePhotoSettings
        if modus == "roh" {
            guard let r = rohFormat else {
                throw KameraFehler(text: "Dieses iPhone gibt der App kein RAW. Am Mac 12 oder 48 wählen.")
            }
            e = AVCapturePhotoSettings(rawPixelFormatType: r, processedFormat: format)
        } else {
            e = AVCapturePhotoSettings(format: format)
        }
        e.flashMode = .off
        if fein {
            e.maxPhotoDimensions = ausgabe.maxPhotoDimensions
            e.photoQualityPrioritization = .quality
        } else {
            e.photoQualityPrioritization = .speed
        }
        return try await withCheckedThrowingContinuation { weiter in
            let em = FotoEmpfaenger { ergebnis in
                self.warteschlange.async { self.empfaenger = nil }
                weiter.resume(with: ergebnis)
            }
            warteschlange.async {
                self.empfaenger = em
                self.ausgabe.capturePhoto(with: e, delegate: em)
            }
        }
    }

    // MARK: Anzeige und Live-Bild

    func zustand() -> String {
        guard let g = geraet else { return "{}" }
        return String(format: "{\"iso\":%.0f,\"dauer\":%.6f,\"modus\":\"%@\",\"roh\":%@}",
                      locale: Locale(identifier: "en_US_POSIX"),
                      Double(g.iso), CMTimeGetSeconds(g.exposureDuration), modus, rohFormat == nil ? "false" : "true")
    }

    private func zeige() {
        guard let g = geraet else { return }
        let s = CMTimeGetSeconds(g.exposureDuration)
        let text = s > 0 ? "1/\(Int((1 / s).rounded())) s  ISO \(Int(g.iso))" : ""
        DispatchQueue.main.async { self.anzeige = text }
    }

    func livebild() -> Data? {
        guard let puffer = schloss.withLock({ letztesBild }) else { return nil }
        let bild = CIImage(cvPixelBuffer: puffer)
        let f = min(1, 1200 / max(bild.extent.width, bild.extent.height))
        let klein = bild.transformed(by: CGAffineTransform(scaleX: f, y: f))
        guard let raum = CGColorSpace(name: CGColorSpace.sRGB) else { return nil }
        return kontext.jpegRepresentation(of: klein, colorSpace: raum, options: [
            CIImageRepresentationOption(rawValue: kCGImageDestinationLossyCompressionQuality as String): 0.7,
        ])
    }
}

extension Kamera: AVCaptureVideoDataOutputSampleBufferDelegate {
    func captureOutput(_ output: AVCaptureOutput, didOutput sampleBuffer: CMSampleBuffer,
                       from connection: AVCaptureConnection) {
        guard let p = CMSampleBufferGetImageBuffer(sampleBuffer) else { return }
        schloss.withLock { letztesBild = p }
    }
}

/// Nimmt genau ein Foto entgegen, im Modus „roh“ dazu das DNG derselben Aufnahme. Meldet sich erst, wenn die
/// Aufnahme ganz fertig ist (iOS liefert RAW und HEIC einzeln), und auch, wenn kein Foto kam.
final class FotoEmpfaenger: NSObject, AVCapturePhotoCaptureDelegate {
    private var fertig: ((Result<Foto, Error>) -> Void)?
    private var daten: Data?
    private var roh: Data?
    private var werte = "{}"
    private var fehler: Error?

    init(_ fertig: @escaping (Result<Foto, Error>) -> Void) { self.fertig = fertig }

    private func melde(_ e: Result<Foto, Error>) {
        let f = fertig
        fertig = nil
        f?(e)
    }

    func photoOutput(_ output: AVCapturePhotoOutput, didFinishProcessingPhoto photo: AVCapturePhoto, error: Error?) {
        if let error {
            fehler = error
            return
        }
        guard let d = photo.fileDataRepresentation() else {
            fehler = KameraFehler(text: photo.isRawPhoto ? "RAW-Foto ist leer." : "Foto ist leer.")
            return
        }
        if photo.isRawPhoto {
            roh = d
            return
        }
        daten = d
        let exif = photo.metadata[kCGImagePropertyExifDictionary as String] as? [String: Any] ?? [:]
        let iso = (exif[kCGImagePropertyExifISOSpeedRatings as String] as? [NSNumber])?.first?.doubleValue ?? 0
        let dauer = (exif[kCGImagePropertyExifExposureTime as String] as? NSNumber)?.doubleValue ?? 0
        werte = String(format: "{\"iso\":%.0f,\"dauer\":%.6f}", locale: Locale(identifier: "en_US_POSIX"), iso, dauer)
    }

    func photoOutput(_ output: AVCapturePhotoOutput,
                     didFinishCaptureFor resolvedSettings: AVCaptureResolvedPhotoSettings, error: Error?) {
        if let e = error ?? fehler { return melde(.failure(e)) }
        guard let daten else { return melde(.failure(KameraFehler(text: "Kein Foto bekommen."))) }
        melde(.success(Foto(daten: daten, roh: roh, werte: werte)))
    }
}
