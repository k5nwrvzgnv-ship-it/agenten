// Netz: wartet beim Mac auf Befehle, schickt Fotos und laufend ein Live-Bild.
import Combine
import Foundation

private struct Befehl: Decodable {
    let art: String
    let id: String?
    let fokus: String?
    let wert: Wert?

    enum Wert: Decodable {
        case zahl(Double), text(String)

        init(from decoder: Decoder) throws {
            let c = try decoder.singleValueContainer()
            if let z = try? c.decode(Double.self) { self = .zahl(z) } else { self = .text(try c.decode(String.self)) }
        }
    }
}

/// Raster vom Mac, kommt als Antwort auf jedes Live-Bild: Weite als Anteil der langen Bildseite und Beschriftung.
struct Raster: Decodable, Equatable {
    let anteil: Double
    let text: String
}

private struct LiveAntwort: Decodable {
    let raster: Raster?
}

private struct Netzfehler: LocalizedError {
    let text: String
    var errorDescription: String? { text }
}

@MainActor
final class Verbindung: ObservableObject {
    @Published var da = false
    @Published var meldung = ""
    @Published var raster: Raster?

    private let kamera: Kamera
    private let netz: URLSession
    private var aufgaben: [Task<Void, Never>] = []

    init(kamera: Kamera) {
        self.kamera = kamera
        let k = URLSessionConfiguration.ephemeral
        k.timeoutIntervalForRequest = 20   // der Mac schickt alle 2 s ein Lebenszeichen
        k.timeoutIntervalForResource = 86400
        netz = URLSession(configuration: k)
    }

    func stopp() {
        aufgaben.forEach { $0.cancel() }
        aufgaben = []
        da = false
    }

    func start(_ adresse: String) {
        stopp()
        // Kam versehentlich mehr als eine Adresse mit, zählt die letzte (die mit der IP-Nummer)
        let text = adresse.split(whereSeparator: \.isWhitespace).last.map(String.init) ?? ""
        guard let basis = URL(string: text), basis.scheme == "http", text.contains("/h/") else {
            meldung = "Adresse aus der Einrichtung am Mac einfügen."
            return
        }
        meldung = ""
        aufgaben = [
            Task { await self.warteSchleife(basis) },
            Task { await self.liveSchleife(basis) },
        ]
    }

    private func sende(_ url: URL, _ daten: Data?, _ koepfe: [String: String] = [:]) async throws -> Data {
        var r = URLRequest(url: url)
        r.setValue("1", forHTTPHeaderField: "X-App")
        for (k, w) in koepfe { r.setValue(w, forHTTPHeaderField: k) }
        let antwort: (Data, URLResponse)
        if let daten {
            r.httpMethod = "POST"
            antwort = try await netz.upload(for: r, from: daten)
        } else {
            antwort = try await netz.data(for: r)
        }
        guard let h = antwort.1 as? HTTPURLResponse, h.statusCode == 200 else {
            throw Netzfehler(text: "Der Mac lehnt ab. Adresse prüfen.")
        }
        return antwort.0
    }

    private func warteSchleife(_ basis: URL) async {
        while !Task.isCancelled {
            do {
                let daten = try await sende(basis.appendingPathComponent("warten"), nil)
                let befehl = try JSONDecoder().decode(Befehl.self, from: daten)
                await ausfuehren(befehl, basis)
            } catch {
                if Task.isCancelled { return }
                try? await Task.sleep(nanoseconds: 1_000_000_000)
            }
        }
    }

    private func ausfuehren(_ b: Befehl, _ basis: URL) async {
        var kopf: [String: String] = [:]
        if let id = b.id { kopf["X-Auftrag"] = id }
        do {
            switch b.art {
            case "foto":
                let foto = try await kamera.foto(fokus: b.fokus ?? "")
                kopf["X-Foto"] = foto.werte
                _ = try await sende(basis.appendingPathComponent("foto"), foto.daten, kopf)
                // DNG erst danach: das HEIC ist dann schon in der Kette, der Mac legt das DNG daneben
                if let roh = foto.roh { _ = try await sende(basis.appendingPathComponent("roh"), roh, kopf) }
            case "einmessen":
                try await kamera.einmessen()
            case "ev":
                if case .zahl(let z)? = b.wert { try await kamera.heller(z) }
            case "modus":
                if case .text(let t)? = b.wert { kamera.setzeModus(t) }
            default:
                break
            }
        } catch {
            meldung = error.localizedDescription
            _ = try? await sende(basis.appendingPathComponent("fehler"), Data(error.localizedDescription.utf8), kopf)
        }
    }

    private func liveSchleife(_ basis: URL) async {
        while !Task.isCancelled {
            if let bild = kamera.livebild() {
                do {
                    let antwort = try await sende(basis.appendingPathComponent("live"), bild,
                                                  ["X-Zustand": kamera.zustand()])
                    // Ältere Mac-Programme antworten ohne Raster, dann bleibt das Raster ohne Maß
                    let neu = (try? JSONDecoder().decode(LiveAntwort.self, from: antwort))?.raster
                    if neu != raster { raster = neu }
                    da = true
                    meldung = ""
                } catch {
                    if Task.isCancelled { return }
                    da = false
                    meldung = error.localizedDescription
                }
            } else if !kamera.fehler.isEmpty {
                meldung = kamera.fehler
            }
            try? await Task.sleep(nanoseconds: 500_000_000)
        }
    }
}
