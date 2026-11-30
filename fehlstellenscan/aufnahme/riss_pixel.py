"""Pixelmodell für Risse: Rechenteile ohne torch (Jan 30.11.2026, docs/plan-riss-pixelmodell.md).

Für Server und Mac: Umrisse werden zur Maske, eine Wahrscheinlichkeitskarte wird zu Stücken im YOLO-seg-Format (so
zählt `kreuz.py auswerten` unverändert). Dazu die Messung nach Pixeln mit Toleranz auf der Mittellinie, die
Risslänge und die Treffer auf Klebefugen-Risse. Training und Vorhersage mit torch: mac/riss_unet.py.

  python aufnahme/riss_pixel.py auswerten <vorhersagen-Ordner> [Lauf ...]   Server: pixel-auswertung.json
  python aufnahme/riss_pixel.py bilder <vorhersagen-Ordner> <aufnahmen>      Server: ganze Fotos mit Markierung und
                                                     Vorhersage je ausgewertetem Lauf nach <Lauf>/bilder/ (Trainingsseite)

Eine Vorhersage kommt entweder als Karte (karten/<Kachel>.png, Grauwert 0..255 = Wahrscheinlichkeit, U-Net) oder
als YOLO-Ausgabe (vorhersage/labels/*.txt mit Konfidenz). Bei der Karte ist die Schwelle die Pixelwahrscheinlichkeit,
bei YOLO die Konfidenz der Stücke. Beide werden über dieselben Schwellen gerastert und gleich gemessen."""

import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parent))

from aufnahme import linien  # noqa: E402

RISS = "crack"
KLEBEFUGE = "riss_klebefuge"
TOLERANZ = 3.0              # px: Mittellinien-Pixel gilt als getroffen, wenn so nah ein Pixel der anderen Seite liegt
SCHWELLE_STUECK = 0.5       # Kartenpixel ab dieser Wahrscheinlichkeit bilden Stücke für die Objekt-Auswertung
MIN_PX = 20                 # kleinere Stücke sind Rauschen
TREFFER_ANTEIL = 0.5        # Klebefugen-Riss gilt als gesehen, wenn die Hälfte seiner Mittellinie getroffen ist
MAX_ANTEIL = 0.15           # mehr Fläche als Vorhersage wird nicht verdünnt (siehe mittellinie)
SCHWELLEN = (0.05, 0.1, 0.15, 0.25, 0.35, 0.5, 0.65, 0.8)
ERGEBNIS = "pixel-auswertung.json"
# Farben der Bilder wie die Trainingsseite (stil.css): markiert grün, gefunden gelb, ohne Markierung rot, Klebefuge blau
FARBEN = {"klebe": (79, 210, 255), "riss": (107, 234, 127), "gefunden": (255, 180, 84), "falsch": (255, 123, 123)}


# ---------------------------------------------------------------- Umrisse und Masken
def polygone(text: str, breite: int, hoehe: int) -> list[tuple[int, np.ndarray, float | None]]:
    """YOLO-seg-Zeilen als [(klasse, Punkte in Pixeln, Konfidenz oder None)]. Eine gerade Zahl von Werten heißt:
    die letzte ist die Konfidenz (save_conf). Wie masken.objekte_aus_vorhersage, aber ohne masken und datensatz,
    damit der Mac nur aufnahme/ braucht; ungültige Zeilen (unter 3 Punkten) werden übersprungen."""
    ergebnis = []
    for zeile in text.splitlines():
        teile = zeile.split()
        if not teile:
            continue
        konf = None
        if len(teile) % 2 == 0:
            konf = float(teile[-1])
            teile = teile[:-1]
        if len(teile) < 7:
            continue
        punkte = np.array([float(t) for t in teile[1:]]).reshape(-1, 2) * (breite, hoehe)
        ergebnis.append((int(teile[0]), punkte, konf))
    return ergebnis


def maske(umrisse: list[np.ndarray], breite: int, hoehe: int) -> np.ndarray:
    """Umrisse (Punkte in Pixeln) gefüllt mit Rand, bool (hoehe, breite). Rand mitgezeichnet wie auswertung.iou,
    damit ein schmaler Riss nicht verschwindet."""
    bild = Image.new("1", (breite, hoehe), 0)
    zeichnen = ImageDraw.Draw(bild)
    for punkte in umrisse:
        zeichnen.polygon([(float(x), float(y)) for x, y in punkte], fill=1, outline=1)
    return np.asarray(bild, dtype=bool)


def klasse_nummer(namen: list[str], name: str) -> int | None:
    return namen.index(name) if name in namen else None


# ---------------------------------------------------------------- Karte -> Stücke (YOLO-seg)
def stuecke(karte: np.ndarray, schwelle: float = SCHWELLE_STUECK, min_px: int = MIN_PX) -> list[tuple[np.ndarray, float]]:
    """Zusammenhängende Pixel ab schwelle (8er-Nachbarschaft) als [(Außenumriss in Pixeln, mittlere
    Wahrscheinlichkeit)], kleine Stücke unter min_px weg. Löcher im Stück werden nicht beschrieben (Risse schließen
    kaum Flächen ein)."""
    binaer = (karte >= schwelle).astype(np.uint8)
    n, marke, werte, _ = cv2.connectedComponentsWithStats(binaer, connectivity=8)
    ergebnis = []
    for i in range(1, n):
        x, y, w, h, flaeche = (int(v) for v in werte[i])
        if flaeche < min_px:
            continue
        teil = (marke[y:y + h, x:x + w] == i).astype(np.uint8)
        umrisse, _ = cv2.findContours(teil, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        umriss = max(umrisse, key=len)
        if len(umriss) < 3:
            umrisse, _ = cv2.findContours(teil, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
            umriss = max(umrisse, key=len)
        if len(umriss) < 3:
            continue
        punkte = umriss.reshape(-1, 2).astype(float) + (x, y)
        ergebnis.append((punkte, float(karte[y:y + h, x:x + w][teil > 0].mean())))
    return ergebnis


def zeilen(teile: list[tuple[np.ndarray, float]], klasse: int, breite: int, hoehe: int) -> str:
    """Stücke als YOLO-seg-Zeilen mit Konfidenz am Ende (wie `yolo predict save_txt save_conf`)."""
    ausgabe = []
    for punkte, konf in teile:
        norm = np.clip(punkte / (breite, hoehe), 0.0, 1.0)
        ausgabe.append(f"{klasse} " + " ".join(f"{x:.6f} {y:.6f}" for x, y in norm) + f" {konf:.4f}\n")
    return "".join(ausgabe)


# ---------------------------------------------------------------- Messung
def abstand(maske_: np.ndarray) -> np.ndarray:
    """Je Pixel der Abstand zum nächsten belegten Pixel (euklidisch); ohne belegtes Pixel überall unendlich."""
    if not maske_.any():
        return np.full(maske_.shape, np.inf, dtype=np.float32)
    return cv2.distanceTransform((~maske_).astype(np.uint8), cv2.DIST_L2, 5)


def laenge(skelett: np.ndarray) -> float:
    """Länge eines ein Pixel breiten Skeletts in Pixeln: waagrechte und senkrechte Nachbarn zählen 1, schräge √2,
    schräge aber nur, wenn kein Umweg über einen geraden Nachbarn besteht (Treppen nicht doppelt)."""
    a = skelett.astype(bool)
    gerade = np.count_nonzero(a[:, :-1] & a[:, 1:]) + np.count_nonzero(a[:-1] & a[1:])
    d1 = a[:-1, :-1] & a[1:, 1:] & ~a[:-1, 1:] & ~a[1:, :-1]
    d2 = a[:-1, 1:] & a[1:, :-1] & ~a[:-1, :-1] & ~a[1:, 1:]
    return float(gerade + math.sqrt(2) * (np.count_nonzero(d1) + np.count_nonzero(d2)))


def toleranz_zaehlen(mark_sk: np.ndarray, vor_sk: np.ndarray, tol: float = TOLERANZ,
                     abstand_mark: np.ndarray | None = None) -> dict:
    """Mittellinien gegeneinander: markierte Pixel mit Vorhersage höchstens tol entfernt (gefunden), vorhergesagte
    mit Markierung höchstens tol entfernt (richtig), dazu die Längen. abstand_mark spart die Rechnung, wenn die
    Markierung für mehrere Schwellen gleich bleibt."""
    d_vor = abstand(vor_sk)
    d_mark = abstand(mark_sk) if abstand_mark is None else abstand_mark
    gefunden = mark_sk & (d_vor <= tol)
    return {"markiert": int(np.count_nonzero(mark_sk)), "gefunden": int(np.count_nonzero(gefunden)),
            "vorhergesagt": int(np.count_nonzero(vor_sk)), "richtig": int(np.count_nonzero(vor_sk & (d_mark <= tol))),
            "laenge_markiert": laenge(mark_sk), "laenge_gefunden": laenge(gefunden), "laenge_vorhergesagt": laenge(vor_sk)}


def getroffen(objekt_sk: np.ndarray, d_vor: np.ndarray, tol: float = TOLERANZ, anteil: float = TREFFER_ANTEIL) -> bool:
    """Ein Objekt (Mittellinie) gilt als gesehen, wenn mindestens anteil seiner Pixel höchstens tol von der
    Vorhersage liegen."""
    n = np.count_nonzero(objekt_sk)
    return bool(n and np.count_nonzero(objekt_sk & (d_vor <= tol)) / n >= anteil)


def mittellinie(m: np.ndarray, max_anteil: float = MAX_ANTEIL) -> np.ndarray:
    """Skelett; ein Objekt, das beim Verdünnen ganz verschwindet, bleibt als Maske (kommt bei 1-px-Linien nicht vor).
    Deckt die Maske mehr als max_anteil der Fläche, bleibt sie unverdünnt (Verdünnen dauert dann Minuten, und so viel
    Fläche ist kein Riss): alles zählt als vorhergesagt, die Präzision fällt entsprechend."""
    if m.mean() > max_anteil:
        return m.astype(bool)
    sk = linien.skelett(m)
    return sk if sk.any() or not m.any() else m


def quote(z: int | float, n: int | float) -> float | None:
    return round(z / n, 3) if n else None


def kennzahlen(s: dict) -> dict:
    """Summen einer Schwelle -> R, P, F1 (Pixel mit Toleranz), Längenanteile, Klebefugen gesehen."""
    r, p = quote(s["gefunden"], s["markiert"]), quote(s["richtig"], s["vorhergesagt"])
    f1 = round(2 * r * p / (r + p), 3) if r and p else (0.0 if r is not None and p is not None else None)
    return {"R": r, "P": p, "F1": f1,
            "laenge_gefunden_anteil": quote(s["laenge_gefunden"], s["laenge_markiert"]),
            "laenge_vorhergesagt_zu_markiert": quote(s["laenge_vorhergesagt"], s["laenge_markiert"]),
            "klebefugen_gesehen": s["klebefugen_gesehen"], "klebefugen": s["klebefugen"],
            "ungeduennt": s.get("ungeduennt", 0)}


# ---------------------------------------------------------------- Auswertung eines Laufs (Server)
def _vorhersage_lesen(ort: Path, stem: str, breite: int, hoehe: int, riss: int):
    """Karte (float 0..1) oder Stücke der Rissklasse [(Punkte, Konfidenz)]. Nichts vorhergesagt: leere Liste."""
    karte = ort / "karten" / f"{stem}.png"
    if karte.exists():
        with Image.open(karte) as b:
            return np.asarray(b.convert("L"), dtype=np.float32) / 255.0
    datei = ort / "vorhersage" / "labels" / f"{stem}.txt"
    if not datei.exists():
        return []
    return [(p, 1.0 if c is None else c) for k, p, c in polygone(datei.read_text(encoding="utf-8"), breite, hoehe)
            if k == riss]


def _vor_maske(vorhersage, schwelle: float, breite: int, hoehe: int) -> np.ndarray:
    if isinstance(vorhersage, np.ndarray):
        return vorhersage >= schwelle
    return maske([p for p, c in vorhersage if c >= schwelle], breite, hoehe)


def teil_pixel(ort: Path, namen: list[str], schwellen: tuple[float, ...] = SCHWELLEN, tol: float = TOLERANZ) -> dict:
    """Ein Lauf, ein Teil (pruef oder haerte): je Schwelle R, P, F1 der Rissmittellinien mit Toleranz, Längen,
    Klebefugen-Risse gesehen. Kachelgrößen aus groessen.json, Markierung aus markierung/."""
    riss, klebe = klasse_nummer(namen, RISS), klasse_nummer(namen, KLEBEFUGE)
    if riss is None:
        raise ValueError(f"Klasse {RISS} fehlt in data.yaml von {ort.parent.name}")
    groessen = json.loads((ort / "groessen.json").read_text(encoding="utf-8"))
    summen = {s: dict.fromkeys(("markiert", "gefunden", "vorhergesagt", "richtig", "laenge_markiert",
                                "laenge_gefunden", "laenge_vorhergesagt", "klebefugen_gesehen", "klebefugen", "ungeduennt"), 0)
              for s in schwellen}
    for stem, (breite, hoehe) in sorted(groessen.items()):
        mark = polygone((ort / "markierung" / f"{stem}.txt").read_text(encoding="utf-8"), breite, hoehe)
        mark_sk = mittellinie(maske([p for k, p, _ in mark if k == riss], breite, hoehe))
        d_mark = abstand(mark_sk)
        klebe_sk = [mittellinie(maske([p], breite, hoehe)) for k, p, _ in mark if k == klebe]
        vorhersage = _vorhersage_lesen(ort, stem, breite, hoehe, riss)
        for s in schwellen:
            vor = _vor_maske(vorhersage, s, breite, hoehe)
            vor_sk = mittellinie(vor)
            z = toleranz_zaehlen(mark_sk, vor_sk, tol, d_mark)
            z["ungeduennt"] = int(vor.mean() > MAX_ANTEIL)
            if klebe_sk:
                d_vor = abstand(vor_sk)
                z["klebefugen_gesehen"] = sum(getroffen(k, d_vor, tol) for k in klebe_sk)
                z["klebefugen"] = len(klebe_sk)
            for schluessel, wert in z.items():
                summen[s][schluessel] += wert
    je = {str(s): kennzahlen(summen[s]) for s in schwellen}
    return {"kacheln": len(groessen), "toleranz_px": tol, "schwellen": je}


def beste_schwelle(teile: dict) -> str:
    """Schwelle eines Laufs: bestes F1 auf der Prüfgruppe (gewählt ohne den Härtetest), ohne Prüfgruppe auf dem
    ersten Teil. Gleichstand: die kleinere Schwelle."""
    e = teile.get("pruef") or next(iter(teile.values()))
    return max(e["schwellen"], key=lambda s: (e["schwellen"][s]["F1"] or 0, -float(s)))


def ueberlagerung(rgb: np.ndarray, riss: np.ndarray, klebe: np.ndarray, vor: np.ndarray, dicke: int = 7) -> np.ndarray:
    """Foto abgedunkelt, darauf markierte Klebefugen-Risse, markierte Risse, gefundene und nicht markierte
    Vorhersagen (Masken bool, auf dicke px verbreitert, damit sie verkleinert sichtbar bleiben)."""
    k = np.ones((dicke, dicke), np.uint8)
    breit = {n: cv2.dilate(m.astype(np.uint8), k) > 0 for n, m in (("riss", riss), ("klebe", klebe), ("vor", vor))}
    bild = (rgb.astype(np.float32) * 0.75).astype(np.uint8)
    bild[breit["klebe"]] = FARBEN["klebe"]
    bild[breit["riss"]] = FARBEN["riss"]
    bild[breit["vor"] & breit["riss"]] = FARBEN["gefunden"]
    bild[breit["vor"] & ~breit["riss"]] = FARBEN["falsch"]
    return bild


def foto_von(stem: str) -> tuple[str, int, int]:
    """B025_S1_001_..._x00838_y00720 -> (Foto, 838, 720)."""
    teile = stem.rsplit("_", 2)
    if len(teile) != 3 or not teile[1].startswith("x") or not teile[2].startswith("y"):
        raise ValueError(f"keine Kachel: {stem}")
    return teile[0], int(teile[1][1:]), int(teile[2][1:])


def bilder(ordner: Path, aufnahmen: Path, laeufe: list[str] | None = None, breite: int = 1480) -> list[Path]:
    """Je Lauf aus pixel-auswertung.json und Teil: die Kacheln wieder zum ganzen Foto (Zuschnitt aus
    <aufnahmen>/<Balken>/zuschnitt/) zusammengesetzt, mit Markierung und Vorhersage bei der Schwelle des Laufs, nach
    <Lauf>/bilder/<Foto>.jpg (breite px). Passt der Zuschnitt nicht zu den Kacheln (neu zugeschnitten), wird das Foto
    ausgelassen und gemeldet."""
    from aufnahme.kreuz import namen_aus_yaml
    pixel = json.loads((ordner / ERGEBNIS).read_text(encoding="utf-8"))
    geschrieben = []
    for lauf, teile in pixel.items():
        if laeufe and lauf not in laeufe:
            continue
        s = float(beste_schwelle(teile))
        namen = namen_aus_yaml((ordner / lauf / "data.yaml").read_text(encoding="utf-8"))
        riss_k, klebe_k = klasse_nummer(namen, RISS), klasse_nummer(namen, KLEBEFUGE)
        ziel = ordner / lauf / "bilder"
        ziel.mkdir(exist_ok=True)
        for teil in teile:
            ort = ordner / lauf / teil
            groessen = json.loads((ort / "groessen.json").read_text(encoding="utf-8"))
            fotos: dict[str, list] = {}
            for stem, groesse in groessen.items():
                foto, x0, y0 = foto_von(stem)
                fotos.setdefault(foto, []).append((stem, x0, y0, *groesse))
            for foto, kacheln in sorted(fotos.items()):
                quelle = aufnahmen / foto.split("_")[0] / "zuschnitt" / f"{foto}.jpg"
                if not quelle.exists():
                    print(f"{lauf}: Zuschnitt fehlt, ausgelassen: {quelle}", flush=True)
                    continue
                with Image.open(quelle) as b:
                    rgb = np.asarray(b.convert("RGB"))
                h, w = rgb.shape[:2]
                if max(x + kb for _, x, _, kb, _ in kacheln) != w or max(y + kh for _, _, y, _, kh in kacheln) != h:
                    print(f"{lauf}: Zuschnitt {foto} passt nicht zu den Kacheln, ausgelassen", flush=True)
                    continue
                masken = {n: np.zeros((h, w), bool) for n in ("riss", "klebe", "vor")}
                for stem, x0, y0, kb, kh in kacheln:
                    mark = polygone((ort / "markierung" / f"{stem}.txt").read_text(encoding="utf-8"), kb, kh)
                    fenster = (slice(y0, y0 + kh), slice(x0, x0 + kb))
                    masken["riss"][fenster] |= maske([p for k, p, _ in mark if k == riss_k], kb, kh)
                    masken["klebe"][fenster] |= maske([p for k, p, _ in mark if k == klebe_k], kb, kh)
                    masken["vor"][fenster] |= _vor_maske(_vorhersage_lesen(ort, stem, kb, kh, riss_k), s, kb, kh)
                bild = Image.fromarray(ueberlagerung(rgb, masken["riss"], masken["klebe"], masken["vor"]))
                bild = bild.resize((breite, round(h * breite / w)), Image.LANCZOS)
                bild.save(ziel / f"{foto}.jpg", quality=82)
                geschrieben.append(ziel / f"{foto}.jpg")
        print(f"{lauf}: Bilder bei Schwelle {s:g}", flush=True)
    return geschrieben


def auswerten(ordner: Path, laeufe: list[str] | None = None) -> dict:
    """Alle (oder die genannten) Läufe im Vorhersage-Ordner wie kreuz.auswerten; schreibt pixel-auswertung.json."""
    from aufnahme.kreuz import namen_aus_yaml
    gesamt = {}
    for lauf in sorted(p for p in ordner.iterdir() if (p / "data.yaml").exists()):
        if laeufe and lauf.name not in laeufe:
            continue
        namen = namen_aus_yaml((lauf / "data.yaml").read_text(encoding="utf-8"))
        gesamt[lauf.name] = {teil.name: teil_pixel(teil, namen)
                             for teil in sorted(lauf.iterdir()) if (teil / "groessen.json").exists()}
        print(f"{lauf.name}: fertig", flush=True)
    (ordner / ERGEBNIS).write_text(json.dumps(gesamt, ensure_ascii=False, indent=1), encoding="utf-8")
    return gesamt


def text(gesamt: dict) -> str:
    """Je Lauf und Teil: alle Schwellen mit R / P / F1, Längenanteil und Klebefugen; bestes F1 markiert."""
    f = lambda z: "  - " if z is None else f"{z:.2f}"  # noqa: E731
    zeilen = [f"Mittellinie, Toleranz {TOLERANZ:g} px. Länge = Anteil der markierten Risslänge, der gefunden wurde."]
    for lauf, teile in gesamt.items():
        for teil, e in teile.items():
            zeilen.append(f"\n{lauf} / {teil} ({e['kacheln']} Kacheln)")
            zeilen.append(f"  {'Schwelle':>8}  {'R':>4}  {'P':>4}  {'F1':>4}  {'Länge':>5}  Klebefugen")
            beste = max(e["schwellen"], key=lambda s: e["schwellen"][s]["F1"] or 0)
            for s, k in e["schwellen"].items():
                kl = f"{k['klebefugen_gesehen']}/{k['klebefugen']}" if k["klebefugen"] else "-"
                flaechig = f"  ({k['ungeduennt']} Kacheln flächig)" if k.get("ungeduennt") else ""
                zeilen.append(f"  {float(s):8.2f}  {f(k['R'])}  {f(k['P'])}  {f(k['F1'])}  "
                              f"{f(k['laenge_gefunden_anteil']):>5}  {kl}{flaechig}"
                              f"{'   <- bestes F1' if s == beste else ''}")
    return "\n".join(zeilen)


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("auswerten", "bilder") or (sys.argv[1] == "bilder" and len(sys.argv) < 4):
        raise SystemExit(__doc__)
    ort = Path(sys.argv[2]).expanduser().resolve()
    if sys.argv[1] == "bilder":
        fertig = bilder(ort, Path(sys.argv[3]).expanduser().resolve(), sys.argv[4:] or None)
        print(f"{len(fertig)} Bilder")
        raise SystemExit(0)
    print(text(auswerten(ort, sys.argv[3:] or None)))
    print(f"\nAlle Zahlen: {ort / ERGEBNIS}")
