"""Ergebnis als Bild (Jan 30.11.2026: „visualisiert sehen, welche Maske unser Modell auf welche Fehlstelle legt“):
Markierung und Vorhersage je Foto als Umrisse in Anteilen des ganzen Zuschnitts, für die Trainingsseite. Reine Logik
ohne Netz; nur lesend auf data/laeufe/kreuz/vorhersagen.

Quelle je Lauf und Teil (pruef, haerte): groessen.json, markierung/<Kachel>.txt und vorhersage/labels/<Kachel>.txt im
YOLO-seg-Format (Vorhersagen ab Konfidenz 0,05, kreuz.VOR_KONF). Die Kacheln überlappen:
- Markierung: je Klasse die Masken aller Kacheln vereinigt und wieder als Umrisse gelesen. So wird ein Objekt über
  zwei Kacheln wieder eins (berührende Objekte derselben Klasse auch, das nehmen wir hin).
- Vorhersage: je Klasse wie kacheln.zusammen (ein kleineres zur Hälfte im größeren aus einer anderen Kachel fällt weg),
  Konfidenz bleibt am Objekt. Die Schwelle wählt erst die Seite.

Aufruf (Server, Scope wie riss_pixel): python aufnahme/ergebnis.py bauen <vorhersagen> <aufnahmen> [Lauf ...]
schreibt je Lauf <Lauf>/umrisse.json. Passt der Zuschnitt nicht mehr zu den Kacheln, fehlt das Foto (gemeldet)."""

import json
import sys
from pathlib import Path

import cv2
import numpy as np

try:
    from aufnahme import kacheln as kc
    from aufnahme import riss_pixel as rp
except ImportError:                        # server.py als Skript im Ordner aufnahme/
    import kacheln as kc
    import riss_pixel as rp

DATEI = "umrisse.json"
TEILE = ("haerte", "pruef")                # Härtetest zuerst: kein Modell hat ihn gesehen, gleich für alle
GENAU = 1.5                                # px: Umrisse so weit vereinfacht (Foto rund 2800 px breit)
STELLEN = 4                                # Nachkommastellen der Anteile


def _anteile(punkte: np.ndarray, breite: int, hoehe: int) -> list[list[float]]:
    vereinfacht = cv2.approxPolyDP(np.round(punkte).astype(np.int32).reshape(-1, 1, 2), GENAU, True).reshape(-1, 2)
    if len(vereinfacht) < 3:
        vereinfacht = np.round(punkte).astype(np.int32)
    return [[round(float(x) / breite, STELLEN), round(float(y) / hoehe, STELLEN)] for x, y in vereinfacht]


def markierung(kacheln: list[tuple[str, int, int, int, int]], texte: dict[str, str], namen: list[str],
               breite: int, hoehe: int) -> list[dict]:
    """Markierte Objekte des ganzen Fotos: je Klasse vereinigt, [{"k": Schlüssel, "p": Anteile}]."""
    masken: dict[int, np.ndarray] = {}
    for stem, x0, y0, kb, kh in kacheln:
        for k, p, _ in rp.polygone(texte.get(stem, ""), kb, kh):
            m = masken.setdefault(k, np.zeros((hoehe, breite), np.uint8))
            cv2.fillPoly(m, [np.round(p + [x0, y0]).astype(np.int32)], 1)
    aus = []
    for k in sorted(masken):
        umrisse, _ = cv2.findContours(masken[k], cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for u in umrisse:
            if cv2.contourArea(u) >= 4:
                aus.append({"k": namen[k] if k < len(namen) else str(k), "p": _anteile(u.reshape(-1, 2), breite, hoehe)})
    return aus


def vorhersage(kacheln: list[tuple[str, int, int, int, int]], texte: dict[str, str], namen: list[str],
               breite: int, hoehe: int) -> list[dict]:
    """Vorhergesagte Objekte ohne Doppelte aus der Überlappung, [{"k", "c", "p"}], nach Konfidenz absteigend."""
    je_klasse: dict[int, list[list[dict]]] = {}
    for i, (stem, x0, y0, kb, kh) in enumerate(kacheln):
        for k, p, c in rp.polygone(texte.get(stem, ""), kb, kh):
            gruppen = je_klasse.setdefault(k, [[] for _ in kacheln])
            gruppen[i].append({"c": round(float(c if c is not None else 1.0), 3),
                               "p": [[(x + x0) / breite, (y + y0) / hoehe] for x, y in p]})
    aus = []
    for k, gruppen in sorted(je_klasse.items()):
        for o in kc.zusammen(gruppen, breite, hoehe):
            punkte = np.array(o["p"]) * [breite, hoehe]
            aus.append({"k": namen[k] if k < len(namen) else str(k), "c": o["c"], "p": _anteile(punkte, breite, hoehe)})
    return sorted(aus, key=lambda o: -o["c"])


def _kacheln_je_foto(groessen: dict) -> dict[str, list[tuple[str, int, int, int, int]]]:
    fotos: dict[str, list] = {}
    for stem, (kb, kh) in groessen.items():
        foto, x0, y0 = rp.foto_von(stem)
        fotos.setdefault(foto, []).append((stem, x0, y0, kb, kh))
    return fotos


def _texte(ordner: Path, stems) -> dict[str, str]:
    return {s: (ordner / f"{s}.txt").read_text(encoding="utf-8") for s in stems if (ordner / f"{s}.txt").exists()}


def lauf_bauen(lauf: Path, groesse_von) -> dict:
    """Ein Lauf: {Teil: {Foto: {"w", "h", "markiert", "modell"}}}. groesse_von(foto) -> (breite, hoehe) des
    Zuschnitts oder None."""
    from aufnahme.kreuz import namen_aus_yaml
    namen = namen_aus_yaml((lauf / "data.yaml").read_text(encoding="utf-8"))
    ergebnis = {}
    for teil in TEILE:
        ort = lauf / teil
        if not (ort / "groessen.json").exists():
            continue
        fotos = {}
        for foto, kacheln in sorted(_kacheln_je_foto(json.loads((ort / "groessen.json").read_text("utf-8"))).items()):
            groesse = groesse_von(foto)
            breite, hoehe = max(x + kb for _, x, _, kb, _ in kacheln), max(y + kh for _, _, y, _, kh in kacheln)
            if groesse != (breite, hoehe):
                print(f"{lauf.name}/{teil}: Zuschnitt {foto} fehlt oder passt nicht zu den Kacheln, ausgelassen", flush=True)
                continue
            stems = [k[0] for k in kacheln]
            fotos[foto] = {"w": breite, "h": hoehe,
                           "markiert": markierung(kacheln, _texte(ort / "markierung", stems), namen, breite, hoehe),
                           "modell": vorhersage(kacheln, _texte(ort / "vorhersage" / "labels", stems), namen, breite, hoehe)}
        ergebnis[teil] = fotos
    return ergebnis


def bauen(ordner: Path, aufnahmen: Path, laeufe: list[str] | None = None) -> list[Path]:
    from PIL import Image

    def groesse_von(foto: str):
        quelle = aufnahmen / foto.split("_")[0] / "zuschnitt" / f"{foto}.jpg"
        if not quelle.exists():
            return None
        with Image.open(quelle) as b:
            return b.size

    geschrieben = []
    for lauf in sorted(p for p in ordner.iterdir() if (p / "data.yaml").exists()):
        if laeufe and lauf.name not in laeufe:
            continue
        daten = lauf_bauen(lauf, groesse_von)
        (lauf / DATEI).write_text(json.dumps(daten, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        geschrieben.append(lauf / DATEI)
        print(f"{lauf.name}: {sum(len(f) for f in daten.values())} Fotos", flush=True)
    return geschrieben


if __name__ == "__main__":
    if len(sys.argv) < 4 or sys.argv[1] != "bauen":
        raise SystemExit(__doc__)
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    fertig = bauen(Path(sys.argv[2]).expanduser().resolve(), Path(sys.argv[3]).expanduser().resolve(), sys.argv[4:] or None)
    print(f"{len(fertig)} Läufe")
