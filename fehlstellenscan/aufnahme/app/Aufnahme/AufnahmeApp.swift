// Fotobox-Aufnahme: Kamera mit fester Belichtung, ferngesteuert vom Mac-Programm (aufnahme/server.py).
import AVFoundation
import SwiftUI

@main
struct AufnahmeApp: App {
    var body: some Scene { WindowGroup { Ansicht() } }
}

struct Vorschau: UIViewRepresentable {
    let session: AVCaptureSession
    /// Rasterweite als Anteil der langen Bildseite, vom Mac (Plan der Seite). nil = wie am Mac ohne Plan: 1/12.
    let raster: Double?

    final class Flaeche: UIView {
        override class var layerClass: AnyClass { AVCaptureVideoPreviewLayer.self }
        var ebene: AVCaptureVideoPreviewLayer { layer as! AVCaptureVideoPreviewLayer }
        var raster: Double? { didSet { if raster != oldValue { setNeedsLayout() } } }
        private let schatten = CAShapeLayer()
        private let punkte = CAShapeLayer()
        private let achsen = CAShapeLayer()
        private let ziel = CAShapeLayer()

        /// Raster zum Ausrichten wie am Mac (aufnahme/seite/app.js, raster): Kreuzpunkte im Abstand der Rasterweite,
        /// an der Bildmitte verankert, gepunktete Mittellinien, Ecken und Ziel.
        override func layoutSubviews() {
            super.layoutSubviews()
            if punkte.superlayer == nil { richteRasterEin() }
            let hoch = bounds.height >= bounds.width
            let r = AVMakeRect(aspectRatio: hoch ? CGSize(width: 3, height: 4) : CGSize(width: 4, height: 3),
                               insideRect: bounds)
            let lang = max(r.width, r.height)
            let s = max(4, lang * CGFloat(raster ?? 1.0 / 12))
            let kreuze = UIBezierPath()
            let ni = Int(floor(r.width / 2 / s)), nj = Int(floor(r.height / 2 / s))
            for i in -ni...ni where CGFloat(i) * s < r.width / 2 {
                for j in -nj...nj where CGFloat(j) * s < r.height / 2 && (i != 0 || j != 0) {
                    let x = r.midX + CGFloat(i) * s, y = r.midY + CGFloat(j) * s
                    strich(kreuze, x - 3, y, x + 3, y)
                    strich(kreuze, x, y - 3, x, y + 3)
                }
            }
            let mitte = UIBezierPath()
            strich(mitte, r.midX, r.minY, r.midX, r.maxY)
            strich(mitte, r.minX, r.midY, r.maxX, r.midY)
            let z = UIBezierPath()
            strich(z, r.midX - 14, r.midY, r.midX - 5, r.midY)
            strich(z, r.midX + 5, r.midY, r.midX + 14, r.midY)
            strich(z, r.midX, r.midY - 14, r.midX, r.midY - 5)
            strich(z, r.midX, r.midY + 5, r.midX, r.midY + 14)
            for (x, sx) in [(r.minX + 6, CGFloat(16)), (r.maxX - 6, CGFloat(-16))] {
                for (y, sy) in [(r.minY + 6, CGFloat(16)), (r.maxY - 6, CGFloat(-16))] {
                    strich(z, x, y, x + sx, y)
                    strich(z, x, y, x, y + sy)
                }
            }
            schatten.path = kreuze.cgPath
            punkte.path = kreuze.cgPath
            achsen.path = mitte.cgPath
            ziel.path = z.cgPath
        }

        private func strich(_ p: UIBezierPath, _ x1: CGFloat, _ y1: CGFloat, _ x2: CGFloat, _ y2: CGFloat) {
            p.move(to: CGPoint(x: x1, y: y1))
            p.addLine(to: CGPoint(x: x2, y: y2))
        }

        private func richteRasterEin() {
            let cyan = UIColor(red: 0, green: 0.88, blue: 0.92, alpha: 1)
            let magenta = UIColor(red: 1, green: 0.17, blue: 0.84, alpha: 1)
            for e in [schatten, punkte, achsen, ziel] {
                e.fillColor = nil
                e.lineWidth = 1
                layer.addSublayer(e)
            }
            schatten.strokeColor = UIColor.black.withAlphaComponent(0.35).cgColor
            schatten.lineWidth = 3
            punkte.strokeColor = cyan.withAlphaComponent(0.6).cgColor
            achsen.strokeColor = cyan.withAlphaComponent(0.55).cgColor
            achsen.lineDashPattern = [2, 6]
            ziel.strokeColor = magenta.cgColor
            ziel.lineWidth = 1.5
            ziel.shadowColor = magenta.cgColor
            ziel.shadowOpacity = 0.8
            ziel.shadowRadius = 3
            ziel.shadowOffset = .zero
        }
    }

    func makeUIView(context: Context) -> Flaeche {
        let v = Flaeche()
        v.ebene.session = session
        v.ebene.videoGravity = .resizeAspect
        v.raster = raster
        return v
    }

    func updateUIView(_ uiView: Flaeche, context: Context) { uiView.raster = raster }
}

struct Ansicht: View {
    @AppStorage("adresse") private var adresse = ""
    @Environment(\.scenePhase) private var phase
    @StateObject private var kamera: Kamera
    @StateObject private var verbindung: Verbindung

    init() {
        let k = Kamera()
        _kamera = StateObject(wrappedValue: k)
        _verbindung = StateObject(wrappedValue: Verbindung(kamera: k))
    }

    var body: some View {
        ZStack {
            Color.black.ignoresSafeArea()
            VStack(spacing: 12) {
                HStack {
                    Image(systemName: "laptopcomputer")
                    Circle().fill(verbindung.da ? Color.green : Color.red).frame(width: 10, height: 10)
                    Spacer()
                    Text(kamera.anzeige).monospacedDigit()
                }
                Vorschau(session: kamera.session, raster: verbindung.raster?.anteil)
                Text(verbindung.raster?.text ?? "Raster ohne Maß, Balken am Mac wählen")
                    .font(.footnote).monospacedDigit().foregroundStyle(.secondary)
                HStack {
                    TextField("Adresse vom Mac", text: $adresse)
                        .textInputAutocapitalization(.never)
                        .autocorrectionDisabled()
                        .keyboardType(.URL)
                        .textFieldStyle(.roundedBorder)
                    Button {
                        if let t = UIPasteboard.general.string { adresse = t }
                    } label: { Image(systemName: "doc.on.clipboard") }
                    .accessibilityLabel("Adresse einfügen")
                }
                if !verbindung.meldung.isEmpty {
                    Text(verbindung.meldung).font(.footnote).foregroundStyle(.orange)
                }
            }
            .padding()
        }
        .foregroundStyle(.white)
        .preferredColorScheme(.dark)
        .onAppear {
            UIApplication.shared.isIdleTimerDisabled = true
            kamera.start()
            verbindung.start(adresse)
        }
        .onChange(of: adresse) { _, neu in verbindung.start(neu) }
        .onChange(of: phase) { _, neu in
            if neu == .active { verbindung.start(adresse) }
            if neu == .background { verbindung.stopp() }
        }
    }
}
