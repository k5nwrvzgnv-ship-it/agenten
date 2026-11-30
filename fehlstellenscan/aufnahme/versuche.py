"""Versuche für die Trainingsseite (Jan 30.11.2026 „mach das alles sichtbar auf Neurolign web“): Riss-Vergleich der
Kreuzvalidierung, des Nachtlaufs und des Pixelmodells, nur lesend.

Quelle: data/laeufe/kreuz/vorhersagen (vom Mac geholt, auf dem Server ausgewertet): pixel-auswertung.json und Bilder aus
aufnahme/riss_pixel.py, iou-auswertung.json aus aufnahme/kreuz.py. Fehlt etwas, ist die Antwort leer und die Seite
zeigt den Abschnitt nicht."""

import json
import re
from pathlib import Path

try:
    from aufnahme import riss_pixel as rp
except ImportError:                        # server.py als Skript im Ordner aufnahme/
    import riss_pixel as rp

ORDNER = Path(__file__).resolve().parent.parent / "data" / "laeufe" / "kreuz" / "vorhersagen"
IOU = "iou-auswertung.json"
IOU_SCHWELLE = "0.3"                        # Risse sind schmal (docs/konzept-training-montag.md)
NAME = re.compile(r"[a-z0-9][a-z0-9-]{0,60}")
FOTO = re.compile(r"B\d{3,6}_[A-Za-z0-9_-]{1,120}")
TEILE = ("pruef", "haerte")
UMRISSE = "umrisse.json"                    # aus aufnahme/ergebnis.py: Markierung und Vorhersage je Foto


def _lesen(datei: Path) -> dict:
    if not datei.exists():
        return {}
    try:
        return json.loads(datei.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        print(f"Versuche: {datei} nicht lesbar: {e}", flush=True)
        return {}


def _kurz(k: dict) -> dict:
    return {s: k.get(s) for s in ("R", "P", "F1", "klebefugen", "klebefugen_gesehen")}


def zusammenfassung(ordner: Path = ORDNER) -> dict:
    """Pixel (Mittellinie mit Toleranz, Schwelle je Lauf nach bestem F1 der Prüfgruppe), Objekte (IoU 0,3, Klasse crack)
    und die Fotos mit Bild je Lauf."""
    pixel = _lesen(ordner / rp.ERGEBNIS)
    laeufe = []
    for name, teile in sorted(pixel.items()):
        s = rp.beste_schwelle(teile)
        laeufe.append({"name": name, "schwelle": float(s),
                       "teile": {t: _kurz(teile[t]["schwellen"][s]) | {"kacheln": teile[t]["kacheln"]}
                                 for t in TEILE if t in teile}})
    objekte, konf = [], None
    for name, teile in sorted(_lesen(ordner / IOU).items()):
        zeile = {}
        for t in TEILE:
            if t in teile:
                konf = teile[t].get("konfidenz", konf)
                c = teile[t]["iou"].get(IOU_SCHWELLE, {}).get(rp.RISS)
                if c:
                    zeile[t] = {k: c[k] for k in ("R", "P", "markiert", "vorhergesagt")}
        if zeile:
            objekte.append({"name": name, "teile": zeile})
    fotos: dict[str, dict] = {}
    for lauf in laeufe:
        for t in TEILE:
            groessen = _lesen(ordner / lauf["name"] / t / "groessen.json")
            for foto in sorted({rp.foto_von(stem)[0] for stem in groessen}):
                if (ordner / lauf["name"] / "bilder" / f"{foto}.jpg").exists():
                    fotos.setdefault(foto, {"foto": foto, "balken": foto.split("_")[0], "teil": t, "laeufe": []})
                    fotos[foto]["laeufe"].append(lauf["name"])
    umrisse = sorted(d.name for d in ordner.iterdir() if (d / UMRISSE).is_file()) if ordner.is_dir() else []
    return {"pixel": laeufe, "objekte": objekte, "konfidenz": konf, "iou": float(IOU_SCHWELLE), "umrisse": umrisse,
            "toleranz_px": rp.TOLERANZ, "fotos": sorted(fotos.values(), key=lambda f: (TEILE.index(f["teil"]), f["foto"]))}


def bild(lauf: str, foto: str, ordner: Path = ORDNER) -> Path:
    """Pfad des Bilds eines Laufs; nur Namen nach Muster, nur innerhalb des Ordners."""
    if not NAME.fullmatch(lauf) or not FOTO.fullmatch(foto):
        raise ValueError("Gibt es nicht.")
    datei = ordner / lauf / "bilder" / f"{foto}.jpg"
    if not datei.is_file():
        raise ValueError("Gibt es nicht.")
    return datei


def umrisse(lauf: str, ordner: Path = ORDNER) -> bytes:
    """umrisse.json eines Laufs (ergebnis.py) unverändert; nur Namen nach Muster."""
    if not NAME.fullmatch(lauf) or not (ordner / lauf / UMRISSE).is_file():
        raise ValueError("Gibt es nicht.")
    return (ordner / lauf / UMRISSE).read_bytes()
