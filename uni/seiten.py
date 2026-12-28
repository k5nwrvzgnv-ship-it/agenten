"""Seiten der Lernunterlagen als Bilder mit Suchindex, für „zeig mir das mal“ im Lerngespräch.

Einmal vorab bauen, zur Laufzeit nur den Index lesen. Je Modul entsteht data/lernen/<modul>/seiten/:
  <kurzname>/<seite>.jpg  Seite als JPEG (lange Kante höchstens 1600 px, Qualität 80)
  fotos/<name>.jpg        Kastenfoto mit Rahmen um das gemeinte Stück
  index.json              je Seite und Foto: Fundstelle, Datei, Titel, bereinigter Text, ob eine Abbildung drauf ist

Welche Seiten ein Bild bekommen (quellenart):
  - Foliensätze, Skripte, Infokarten, Merkblätter: alle Seiten.
  - Normen (DIN, EN, ISO), TRGS, Richtlinien, Gesetze, Modulhandbuch, dicke Bücher (über 100 Seiten mit im Mittel
    über 1000 Zeichen je Seite): nur die Seiten, die in grundlagen.json, karten.json oder muendlich.json zitiert sind.
  - Transkripte und Videos: kein Bild, aber jede Seite als Text (datei null), damit die Textsuche sie findet.
Dazu die Fotos der Karten. Zeigt das Foto eine Seite, die ohnehin gerendert wird (Infokarten), bekommt diese Seite
den Kartentext, sonst wird das Foto ein eigener Eintrag mit dem Text der Kartenantwort.

Abbildung ja oder nein (abbildungen_einordnen): aus den Seitenobjekten. Rasterbilder und Pfade, die auf vielen Seiten
gleich wiederkehren (Logo, Hintergrund, Kopfbalken, Zierlinien), zählen nicht. „bild“: eigene Rasterbilder über 4 %
der Seite; „grafik“: mindestens 8 eigene, nicht winzige Pfade über mindestens 8 % der Seite (Zeichnung, Diagramm,
auch Tabellen); ganzseitige Scans entscheiden die Pixel (farbig oder viele Mitteltöne = Abbildung, sonst Text).

Aufrufe (aus dem Agent-Ordner):
  ../dokumente/.venv/bin/python seiten.py bauen <modul> [<modul> ...] [--neu]   (braucht pypdfium2)
  .venv/bin/python seiten.py suchen <modul> "<anfrage>" [--bild] [--anzahl N] [--stellen "IHS Folien S. 86; ..."]
"""

import hashlib
import json
import math
import re
import sys
import tempfile
import time
import unicodedata
from collections import Counter
from pathlib import Path

import belege

BASIS = belege.HIER  # Agent-Ordner, Pfade im Index sind relativ dazu
LANGE_KANTE = 1600
QUALITAET = 80
INDEX_VERSION = 1
MODULE = ("holzschutz", "computerbasierte-planung")

# --- Quellen ----------------------------------------------------------------------------------------------------

NUR_ZITIERT = re.compile(r"richtlinie|gesetz|verordnung|modulhandbuch|eurocode|trgs", re.I)
NORM = re.compile(r"^(din|en|iso|trgs)\b", re.I)
TEXT_QUELLE = re.compile(r"transkri|\.mp4|\.seiten\.txt$", re.I)


def quellenart(kuerzel: str, pfad: str, seitenzahl: int, zeichen: int) -> str:
    """'alle' (jede Seite als Bild), 'zitiert' (nur zitierte Seiten) oder 'text' (kein Bild, nur Text)."""
    name = f"{kuerzel} {Path(pfad).name}"
    if TEXT_QUELLE.search(name):
        return "text"
    if NORM.match(kuerzel.strip()) or NUR_ZITIERT.search(name):
        return "zitiert"
    if seitenzahl > 100 and zeichen / max(seitenzahl, 1) > 1000:  # dickes Buch
        return "zitiert"
    return "alle"


def originaldatei(pfad: Path) -> Path:
    """Registerpfad -> Originaldatei ('x.pdf.txt' -> 'x.pdf', 'v.mp4.seiten.txt' -> 'v.mp4')."""
    name = pfad.name
    for endung in (".seiten.txt", ".txt"):
        if name.endswith(endung) and "." in name[: -len(endung)]:
            return pfad.with_name(name[: -len(endung)])
    return pfad


def kuerzel_schluessel(kuerzel: str) -> str:
    """Vergleichsform eines Kürzels: 'SHB_01' und 'SHB 01' sind dasselbe."""
    return re.sub(r"[\s_]+", " ", kuerzel).strip().casefold()


def kurzname(kuerzel: str) -> str:
    """Ordnername für die Seitenbilder: 'BP3a Stücklisten' -> 'bp3a-stuecklisten'."""
    text = kuerzel.casefold()
    for alt, neu in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        text = text.replace(alt, neu)
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-") or "quelle"


def stellen_aufloesen(angabe, kuerzel: dict[str, str] | None = None) -> list[str]:
    """'IHS Folien S. 86-87; DIN 68800-4 S. 12' -> ['IHS Folien S. 86', 'IHS Folien S. 87', 'DIN 68800-4 S. 12'].

    kuerzel ordnet Vergleichsformen dem Kürzel im Register zu ('shb 01' -> 'SHB 01'). Unlesbares fällt weg.
    """
    teile = angabe if isinstance(angabe, list) else str(angabe or "").split(";")
    ergebnis = []
    for teil in (str(t).strip() for t in teile):
        m = belege.STELLE.match(teil)
        if not m:
            continue
        name = m.group("kuerzel").strip()
        if kuerzel is not None:
            name = kuerzel.get(kuerzel_schluessel(name))
            if name is None:
                continue
        art = "S." if m.group("art") == "S." else "Folie"
        try:
            nummern = belege.zahlen(m.group("zahlen"))
        except AttributeError:
            continue
        ergebnis += [f"{name} {art} {n}" for n in nummern]
    return ergebnis


def _stelle_schluessel(stelle: str) -> tuple[str, int] | None:
    m = re.match(r"^(.+?)\s+(?:S\.|Folie)\s*(\d+)$", stelle.strip())
    return (kuerzel_schluessel(m.group(1)), int(m.group(2))) if m else None


def _fundstellen_sammeln(daten, ergebnis: list[str]) -> None:
    if isinstance(daten, dict):
        for schluessel, wert in daten.items():
            if schluessel in ("quelle", "quellen") and isinstance(wert, (str, list)):
                ergebnis += [wert] if isinstance(wert, str) else [str(w) for w in wert if isinstance(w, str)]
            else:
                _fundstellen_sammeln(wert, ergebnis)
    elif isinstance(daten, list):
        for wert in daten:
            _fundstellen_sammeln(wert, ergebnis)


def zitierte_seiten(modulordner: Path, kuerzel: dict[str, str]) -> dict[str, set[int]]:
    """Kürzel -> Seiten, die in grundlagen.json, karten.json und muendlich.json zitiert sind."""
    angaben: list[str] = []
    for name in ("grundlagen.json", "karten.json", "muendlich.json"):
        pfad = modulordner / name
        if pfad.is_file():
            _fundstellen_sammeln(json.loads(pfad.read_text(encoding="utf-8")), angaben)
    seiten: dict[str, set[int]] = {}
    for angabe in angaben:
        for stelle in stellen_aufloesen(angabe, kuerzel):
            k, n = stelle.rsplit(" ", 2)[0], int(stelle.rsplit(" ", 1)[1])
            seiten.setdefault(k, set()).add(n)
    return seiten


# --- Text und Titel ---------------------------------------------------------------------------------------------

SEITENKOPF = re.compile(r"^(?:Seite|Folie|Page)\s*\d+(?:\s*(?:von|/|of)\s*\d+)?(?=$|\s*[A-ZÄÖÜ|·•-])", re.I)
AUFZAEHLUNG = " \t•▪▶►‣◦·*-–—>"


def zeilen_muster(zeile: str) -> str:
    """Vergleichsform einer Zeile: Zahlen gleich, Leerraum und Groß/klein egal."""
    return re.sub(r"\d+", "#", " ".join(zeile.split())).casefold()


def _zeile(zeile: str) -> str:
    return " ".join(zeile.split()).casefold()


def wiederholte_zeilen(seiten: list[str]) -> tuple[set[str], set[str]]:
    """(Kopf- und Fußzeilen, Zwischentitel) eines Dokuments.

    Kopf- und Fußzeilen stehen auf mindestens 40 % der Seiten (und mindestens 3). Zeilen mit Seitenzahl zählen als
    gleich, wenn eine ihrer Zahlen höchstens 3 von der Seite abweicht ('Seite 86Hochschule …' auf Seite 86), dann
    steht ihr Zeilenmuster (Zahlen als #) in der Menge. Zwischentitel stehen wörtlich auf mindestens 3 Seiten.
    """
    zaehler: Counter = Counter()
    for nr, text in enumerate(seiten, 1):
        formen = set()
        for z in text.splitlines():
            if not 0 < len(z.strip()) <= 160:
                continue
            formen.add(_zeile(z))
            if any(abs(int(zahl) - nr) <= 3 for zahl in re.findall(r"\d{1,4}", z)):
                formen.add(zeilen_muster(z))
        zaehler.update(formen)
    grenze = max(3, 0.4 * len(seiten))
    kopf = {m for m, n in zaehler.items() if n >= grenze}
    mehrfach = {m for m, n in zaehler.items() if 3 <= n < grenze and "#" not in m}
    return kopf, mehrfach


def seite_bereinigen(text: str, kopf: set[str] = frozenset()) -> list[str]:
    """Zeilen einer Seite ohne Kopf- und Fußzeilen, Seitenangaben und reine Zahlen; Silbentrennung aufgelöst."""
    text = re.sub(r"(\w)-[ \t]*\n[ \t]*([a-zäöüß])", r"\1\2", text or "")
    zeilen = []
    for zeile in text.splitlines():
        z = " ".join(zeile.split())
        if not z or _zeile(z) in kopf or zeilen_muster(z) in kopf:
            continue
        if SEITENKOPF.match(z):
            rest = SEITENKOPF.sub("", z, count=1).strip(" |·-")
            if not rest or _zeile(rest) in kopf or re.match(r"^Hochschule\b", rest):
                continue
            z = rest
        if not re.search(r"[^\W\d_]", z):  # nur Zahlen und Zeichen
            continue
        zeilen.append(z)
    return zeilen


def kuerzen(text: str, laenge: int) -> str:
    text = " ".join(text.split())
    if len(text) <= laenge:
        return text
    return text[: laenge - 1].rsplit(" ", 1)[0].rstrip(" ,;:-") + "…"


def _titelzeile(zeile: str) -> str:
    t = zeile.strip(AUFZAEHLUNG)
    if len(re.findall(r"[^\W\d_]", t)) < 3:
        return ""
    if re.match(r"^(?:quelle|quellen|bild|bildquelle|abb\.?|foto)\s*:|^(?:https?://|www\.)", t, re.I):
        return ""
    return t


def titel_finden(zeilen: list[str], mehrfach: set[str] = frozenset()) -> str:
    """Erste sinnvolle Zeile; steht sie als Zwischentitel auf mehreren Seiten, kommt die nächste dazu."""
    for i, zeile in enumerate(zeilen):
        titel = _titelzeile(zeile)
        if not titel:
            continue
        if _zeile(zeile) in mehrfach:
            for weitere in zeilen[i + 1:]:
                zusatz = _titelzeile(weitere)
                if zusatz and _zeile(weitere) not in mehrfach:
                    titel = f"{titel} – {zusatz}"
                    break
        return kuerzen(titel, 100)
    return ""


# --- Abbildung ja oder nein -------------------------------------------------------------------------------------

def abbildungen_einordnen(seiten: list[list[dict]]) -> list[str]:
    """Je Seite 'bild', 'grafik', 'scan' oder '' aus ihren Objekten.

    Objekt: {"art": "bild" | "pfad", "kennung": str, "box": (x0, y0, x1, y1)} mit Koordinaten als Anteil der Seite.
    kennung ist bei Bildern ein Prüfwert der Bilddaten, bei Pfaden die gerundete Lage: Was auf vielen Seiten gleich
    wiederkehrt, ist Logo, Hintergrund oder Zierlinie und zählt nicht. 'scan' heißt: eigene Bilder bedecken die
    Seite fast ganz, ob Text oder Abbildung, entscheiden die Pixel (scan_ist_abbildung).
    """
    n = len(seiten)
    haeufig: Counter = Counter()
    for objekte in seiten:
        haeufig.update({(o["art"], o["kennung"]) for o in objekte})
    grenze = max(3, 0.3 * n, min(n, 5))
    ergebnis = []
    for objekte in seiten:
        eigene = [o for o in objekte if haeufig[(o["art"], o["kennung"])] < grenze]
        bildflaeche = 0.0
        pfade = []
        for o in eigene:
            x0, y0, x1, y1 = (min(max(v, 0.0), 1.0) for v in o["box"])
            breite, hoehe = abs(x1 - x0), abs(y1 - y0)
            if o["art"] == "bild":
                if breite * hoehe >= 0.01:
                    bildflaeche += breite * hoehe
            elif max(breite, hoehe) >= 0.02:
                pfade.append((min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)))
        if bildflaeche >= 0.6:
            ergebnis.append("scan")
        elif bildflaeche >= 0.04:
            ergebnis.append("bild")
        elif len(pfade) >= 8:
            x0, y0 = min(p[0] for p in pfade), min(p[1] for p in pfade)
            x1, y1 = max(p[2] for p in pfade), max(p[3] for p in pfade)
            ergebnis.append("grafik" if (x1 - x0) * (y1 - y0) >= 0.08 else "")
        else:
            ergebnis.append("")
    return ergebnis


def scan_ist_abbildung(bild) -> bool:
    """Ganzseitiger Scan (PIL-Bild): farbig oder viele Mitteltöne = Foto/Zeichnung, sonst gescannter Text."""
    from PIL import ImageStat

    klein = bild.convert("RGB")
    klein.thumbnail((100, 100))
    saettigung = ImageStat.Stat(klein.convert("HSV")).mean[1]
    grau = klein.convert("L").histogram()
    mitteltoene = sum(grau[60:200]) / max(1, sum(grau))
    return saettigung >= 6 or mitteltoene >= 0.3


# --- Fotos aus den Karten ---------------------------------------------------------------------------------------

def ausschnitt_finden(ganz, teil, raster: int = 4) -> tuple[int, int, float] | None:
    """Lage (x, y) des Ausschnitts teil im Foto ganz (beides PIL) und mittlere Abweichung; None, wenn er nicht passt."""
    from PIL import ImageChops, ImageStat

    ganz, teil = ganz.convert("L"), teil.convert("L")
    if teil.width > ganz.width or teil.height > ganz.height:
        return None

    def abweichung(bild, vorlage, x, y):
        stueck = bild.crop((x, y, x + vorlage.width, y + vorlage.height))
        return ImageStat.Stat(ImageChops.difference(stueck, vorlage)).mean[0]

    g = ganz.resize((max(1, ganz.width // raster), max(1, ganz.height // raster)))
    t = teil.resize((max(1, teil.width // raster), max(1, teil.height // raster)))
    beste = min((abweichung(g, t, x, y), x, y)
                for y in range(g.height - t.height + 1) for x in range(g.width - t.width + 1))
    _, gx, gy = beste
    spiel = raster + 2
    beste = min((abweichung(ganz, teil, x, y), x, y)
                for y in range(max(0, gy * raster - spiel), min(ganz.height - teil.height, gy * raster + spiel) + 1)
                for x in range(max(0, gx * raster - spiel), min(ganz.width - teil.width, gx * raster + spiel) + 1))
    wert, x, y = beste
    return (x, y, wert) if wert <= 12 else None


def foto_markieren(ganz_pfad: Path, teil_pfad: Path, ziel: Path) -> bool:
    """Speichert das ganze Kastenfoto mit Rahmen um den Ausschnitt; False, wenn der Ausschnitt nicht zu finden ist."""
    from PIL import Image, ImageDraw

    with Image.open(ganz_pfad) as ganz, Image.open(teil_pfad) as teil:
        lage = ausschnitt_finden(ganz, teil)
        if lage is None:
            return False
        x, y, _ = lage
        bild = ganz.convert("RGB")
        bild.thumbnail((LANGE_KANTE, LANGE_KANTE))
        faktor = bild.width / ganz.width
        rand = max(6, round(min(bild.size) / 120))
        box = [round((x - 8) * faktor), round((y - 8) * faktor),
               round((x + teil.width + 8) * faktor), round((y + teil.height + 8) * faktor)]
        zeichnen = ImageDraw.Draw(bild)
        aussen = [box[0] - rand, box[1] - rand, box[2] + rand, box[3] + rand]
        zeichnen.rectangle(aussen, outline="white", width=rand // 2)
        zeichnen.rectangle(box, outline=(230, 30, 30), width=rand)
        ziel.parent.mkdir(parents=True, exist_ok=True)
        bild.save(ziel, "JPEG", quality=85, optimize=True)
    return True


def foto_angaben(bild: str, antworten: list[str]) -> tuple[str, str, str]:
    """(quelle, titel, text) eines Fotos aus den Antworten der Karten, die es zeigen."""
    erste = (antworten[0].strip().splitlines() or [""])[0] if antworten else ""
    m = re.match(r"^Kasten Nr\.\s*(\d+)\s*:\s*(.*)$", erste)
    if m:
        quelle, titel = f"Bestimmungskasten Nr. {m.group(1)}", m.group(2)
    else:
        m = re.match(r"^(Vitrine|Foto)\s*:\s*(.*)$", erste)
        if m:
            quelle, titel = f"Bestimmungskasten ({m.group(1)})", m.group(2)
        else:
            quelle, titel = f"Foto {Path(bild).stem.removesuffix('-frage')}", erste
    zeilen: list[str] = []
    for antwort in antworten:
        for zeile in antwort.strip().splitlines():
            if zeile.strip() and zeile.strip() not in zeilen:
                zeilen.append(zeile.strip())
    return quelle, kuerzen(titel.rstrip(". "), 100), "\n".join(zeilen)


# --- Suche ------------------------------------------------------------------------------------------------------

FUELLWOERTER_TEXT = """
aber ach äh ähm ah all alle also am an auch auf aus bei bild bilder bisschen bitte da dann das dazu dem den denn der
des dich die dir doch du ein eine einem einen einer eines einmal er erklär erkläre erklären es etwa foto fotos folie
folien für ganz gerade gibt grafik hab habe haben hast hat hier hm hmm ich ihr im in ist ja jetzt kann kannst kurz mach
mal man mich mir mit nicht noch nochmal nur oder ok okay schnell schon sehen seite sich sie sieht so sowas uns und vom
von vor war was welche welcher welches wenn wie wir wo zeig zeige zeigen zu zum zur abbildung aussehen aussieht genau
eigentlich irgendwie lupe unter dieser diese dieses diesem diesen gucken schau schauen nimm bzw bild bildchen beim nochmals
"""
SCHWACH_TEXT = "unterschied unterschiede vergleich zwischen beispiel art arten typ typen thema"
SYNONYME_TEXT = {  # gesprochene oder englische Wörter -> Wörter der Unterlagen
    "layer": ("schicht", "ebene"),
    "schicht": ("layer",),
    "pilzfaden": ("hyphe",),
    "fraßgang": ("larvengang",),
    "fraßgänge": ("larvengänge",),
}
ENDUNGEN = ("ern", "em", "en", "er", "es", "e", "n", "s")
K1, B = 1.2, 0.6
TITEL_GEWICHT = 3
STELLEN_VORRANG = 1.5  # Themenseiten zählen das 1,5-Fache: Ein klar besserer Treffer (mehr als 1,5-fach) bleibt vorn
TITEL_ABZUG, TITELFOLIE = 0.4, 150  # erste Seite mit so wenig Text: Titelfolie, zeigt nichts zum Thema
NORM_ABZUG = 0.6       # eine Normseite ist selten das Bild, das Jan sehen will, außer es geht um die Tabelle
MIN_ABDECKUNG = 0.5


def normal(text: str) -> str:
    """Kleinbuchstaben ohne Akzente und Umlautpunkte ('Stränge' -> 'strange')."""
    text = unicodedata.normalize("NFKD", text.casefold())
    return "".join(z for z in text if not unicodedata.combining(z))


def stamm(wort: str) -> str:
    """Leichte Grundform: bis zu zwei Endungen ab, der Rest bleibt mindestens 4 Zeichen lang."""
    for _ in range(2):
        if wort.isdigit() or len(wort) <= 4:
            return wort
        for endung in ENDUNGEN:
            if wort.endswith(endung) and len(wort) - len(endung) >= 4:
                wort = wort[: -len(endung)]
                break
        else:
            return wort
    return wort


FUELLWOERTER = {normal(w) for w in FUELLWOERTER_TEXT.split()}
SCHWACH = {stamm(normal(w)) for w in SCHWACH_TEXT.split()}
SYNONYME = {stamm(normal(k)): tuple(stamm(normal(w)) for w in v) for k, v in SYNONYME_TEXT.items()}
_STAEMME: dict[str, str] = {}


def woerter(text: str) -> list[str]:
    """Grundformen aller Wörter eines Textes."""
    ergebnis = []
    for w in re.findall(r"[a-z0-9]+", normal(text)):
        s = _STAEMME.get(w)
        if s is None:
            s = _STAEMME[w] = stamm(w)
        ergebnis.append(s)
    return ergebnis


def _abstand(a: str, b: str, grenze: int) -> int:
    """Levenshtein-Abstand, abgebrochen über grenze."""
    if abs(len(a) - len(b)) > grenze:
        return grenze + 1
    vorher = list(range(len(b) + 1))
    for i, za in enumerate(a, 1):
        jetzt = [i]
        for j, zb in enumerate(b, 1):
            jetzt.append(min(vorher[j] + 1, jetzt[j - 1] + 1, vorher[j - 1] + (za != zb)))
        if min(jetzt) > grenze:
            return grenze + 1
        vorher = jetzt
    return vorher[-1]


class _Suchindex:
    """Invertierter Index über die Einträge (Titel zählt dreifach)."""

    def __init__(self, eintraege: list[dict]):
        self.eintraege = eintraege
        self.anzahl = len(eintraege)
        self.listen: dict[str, dict[int, float]] = {}
        self.laengen = []
        for i, e in enumerate(eintraege):
            zaehler = Counter(woerter(e.get("text") or ""))
            for w in woerter(e.get("titel") or ""):
                zaehler[w] += TITEL_GEWICHT
            for w, n in zaehler.items():
                self.listen.setdefault(w, {})[i] = n
            self.laengen.append(sum(zaehler.values()))
        self.mittel = sum(self.laengen) / max(1, self.anzahl)
        self.nach_anfang: dict[str, list[str]] = {}
        for w in self.listen:
            self.nach_anfang.setdefault(w[:1], []).append(w)

    def idf(self, df: int) -> float:
        return math.log(1 + (self.anzahl - df + 0.5) / (df + 0.5))

    def varianten(self, wort: str) -> dict[str, float]:
        """Wörter im Index, die zu einem Anfragewort passen, mit Gewicht (genau 1, Teil eines Kompositums 0,7)."""
        ergebnis = {}
        if wort in self.listen:
            ergebnis[wort] = 1.0
        if len(wort) >= 4 and not wort.isdigit():
            for w in self.listen:
                if w != wort and wort in w:
                    ergebnis[w] = 0.7
        for syn in SYNONYME.get(wort, ()):
            for w in self.listen:
                if w == syn or (len(syn) >= 4 and syn in w):
                    ergebnis.setdefault(w, 0.8 if w == syn else 0.6)
        return ergebnis

    def zerlegen(self, wort: str) -> list[str]:
        """Kompositum aus zwei Wörtern des Index: 'wandelement' -> ['wand', 'element']."""
        beste: list[str] = []
        for i in range(3, len(wort) - 2):
            links, rechts = wort[:i], wort[i:]
            for r in (rechts, rechts[1:] if rechts.startswith("s") else ""):
                if len(r) >= 3 and links in self.listen and stamm(r) in self.listen:
                    if not beste or min(len(links), len(r)) > min(len(beste[0]), len(beste[1])):
                        beste = [links, stamm(r)]
        return beste

    def aehnlich(self, wort: str) -> dict[str, float]:
        """Hörfehler: Wörter mit gleichem Anfangsbuchstaben und Abstand 1 (ab 8 Zeichen 2)."""
        if len(wort) < 5 or wort.isdigit():
            return {}
        grenze = 1 if len(wort) < 8 else 2
        treffer = {}
        for w in self.nach_anfang.get(wort[:1], ()):
            if abs(len(w) - len(wort)) <= grenze and _abstand(wort, w, grenze) <= grenze:
                treffer[w] = 0.6
        return treffer


def anfrage_gruppen(index: _Suchindex, anfrage: str) -> list[tuple[dict[str, float], float]]:
    """Je Begriff der Anfrage die passenden Indexwörter und ein Gewicht (Füllwörter fallen weg)."""
    roh = [w for w in re.findall(r"[a-z0-9]+", normal(anfrage)) if w not in FUELLWOERTER]
    gruppen = []
    for wort in roh:
        s = stamm(wort)
        gewicht = 0.3 if s in SCHWACH else 1.0
        if len(s) < 2:
            continue
        varianten = index.varianten(s)
        if s != wort and wort in index.listen:
            varianten.setdefault(wort, 1.0)
        if not varianten:
            teile = index.zerlegen(s)
            if teile:
                gruppen += [({t: 0.9}, gewicht * 0.6) for t in teile]
                continue
            varianten = index.aehnlich(s)
        gruppen.append((varianten, gewicht))
    return gruppen


def _auszug(text: str, passend: list[set[str]], laenge: int = 300) -> str:
    """Höchstens laenge Zeichen um die erste Fundstelle des seltensten Anfragewortes (passend: seltenstes zuerst)."""
    text = " ".join(text.split())
    if len(text) <= laenge:
        return text
    stellen = {}
    for m in re.finditer(r"\w+", text):
        for w in woerter(m.group()):
            for rang, menge in enumerate(passend):
                if w in menge and rang not in stellen:
                    stellen[rang] = m.start()
        if 0 in stellen:
            break
    stelle = stellen[min(stellen)] if stellen else 0
    anfang = max(0, stelle - 100)
    if anfang:
        anfang = text.find(" ", anfang) + 1 or anfang
    ende = min(len(text), anfang + laenge - 2)
    stueck = text[anfang:ende]
    if ende < len(text):
        stueck = stueck.rsplit(" ", 1)[0] + "…"
    return ("…" if anfang else "") + stueck


_CACHE: list = [None, None]


def _index_fuer(eintraege: list[dict]) -> _Suchindex:
    if _CACHE[0] is not eintraege or _CACHE[1].anzahl != len(eintraege):
        _CACHE[0], _CACHE[1] = eintraege, _Suchindex(eintraege)
    return _CACHE[1]


def laden(lernen: Path, modul: str) -> list[dict]:
    """Einträge aus data/lernen/<modul>/seiten/index.json; [] wenn es keinen Index gibt."""
    pfad = Path(lernen) / modul / "seiten" / "index.json"
    if not pfad.is_file():
        return []
    return json.loads(pfad.read_text(encoding="utf-8")).get("eintraege", [])


def suchen(eintraege: list[dict], anfrage: str, anzahl: int = 3, nur_bilder: bool = False,
           stellen: frozenset[str] = frozenset()) -> list[dict]:
    """Die besten Seiten und Fotos zu einer gesprochenen Anfrage; [] wenn nichts wirklich passt.

    stellen: Fundstellen des aktuellen Themas, einzeln ('IHS Folien S. 86'). Sie zählen das 1,5-Fache.
    """
    if not eintraege or not anfrage.strip():
        return []
    index = _index_fuer(eintraege)
    gruppen = anfrage_gruppen(index, anfrage)
    if not gruppen:
        return []
    vorrang = {s for s in (_stelle_schluessel(x) for x in stellen) if s}
    normen_zurueck = nur_bilder and not re.search(r"tabelle|norm|\bdin\b", anfrage, re.I)
    gesamt = 0.0
    punkte: dict[int, float] = {}
    abdeckung: dict[int, float] = {}
    rangfolge = []
    for varianten, gewicht in gruppen:
        treffer: dict[int, float] = {}
        for w, g in varianten.items():
            for i, n in index.listen.get(w, {}).items():
                treffer[i] = treffer.get(i, 0.0) + g * n
        idf = index.idf(len(treffer)) if treffer else index.idf(0)
        gesamt += gewicht * idf
        rangfolge.append((-gewicht * idf, set(varianten)))
        for i, tf in treffer.items():
            norm = K1 * (1 - B + B * index.laengen[i] / index.mittel)
            punkte[i] = punkte.get(i, 0.0) + gewicht * idf * tf * (K1 + 1) / (tf + norm)
            abdeckung[i] = abdeckung.get(i, 0.0) + gewicht * idf
    kandidaten = []
    for i, p in punkte.items():
        e = eintraege[i]
        if nur_bilder and not e.get("bild"):
            continue
        if abdeckung[i] < MIN_ABDECKUNG * gesamt:
            continue
        if vorrang and (kuerzel_schluessel(e.get("kuerzel", "")), e.get("seite")) in vorrang:
            p *= STELLEN_VORRANG
        if nur_bilder and e.get("seite") == 1 and len(e.get("text") or "") < TITELFOLIE:
            p *= TITEL_ABZUG
        if normen_zurueck and NORM.match(e.get("kuerzel", "")):
            p *= NORM_ABZUG
        # Vollständig abgedeckte Anfragen vor teilweise abgedeckten
        kandidaten.append((p * (0.5 + 0.5 * abdeckung[i] / gesamt), i))
    kandidaten.sort(key=lambda k: (-k[0], k[1]))
    passend = [menge for _, menge in sorted(rangfolge, key=lambda r: r[0])]
    ergebnis, gesehen = [], set()
    for _, i in kandidaten:
        e = eintraege[i]
        kennung = e.get("datei") or normal(f"{e.get('titel')} {(e.get('text') or '')[:300]}")
        if kennung in gesehen:
            continue
        gesehen.add(kennung)
        auszug = _auszug(e.get("text") or e.get("titel") or "", passend)
        ergebnis.append({"quelle": e["quelle"], "datei": e.get("datei"), "titel": e.get("titel") or "",
                         "auszug": auszug, "bild": bool(e.get("bild"))})
        if len(ergebnis) >= anzahl:
            break
    return ergebnis


# --- Bauen ------------------------------------------------------------------------------------------------------

def _pypdfium2():
    try:
        import pypdfium2
        import pypdfium2.raw
    except ImportError:
        raise SystemExit("Zum Bauen fehlt pypdfium2. Bitte mit ../dokumente/.venv/bin/python seiten.py bauen ... "
                         "aufrufen, dort ist es installiert.") from None
    return pypdfium2, pypdfium2.raw


def _pdf_seitenzahl(pdf: Path) -> int:
    pdfium, _ = _pypdfium2()
    doc = pdfium.PdfDocument(str(pdf))
    try:
        return len(doc)
    finally:
        doc.close()


def _objekte(seite, roh) -> list[dict]:
    breite, hoehe = seite.get_size()
    ergebnis = []
    for o in seite.get_objects(max_depth=2):
        if o.type not in (roh.FPDF_PAGEOBJ_IMAGE, roh.FPDF_PAGEOBJ_PATH):
            continue
        try:
            x0, y0, x1, y1 = o.get_bounds()
        except Exception:  # Objekt ohne Lage: zählt nicht
            continue
        box = (x0 / breite, y0 / hoehe, x1 / breite, y1 / hoehe)
        if o.type == roh.FPDF_PAGEOBJ_IMAGE:
            try:
                kennung = hashlib.md5(bytes(o.get_data(decode_simple=False))).hexdigest()
            except Exception:
                kennung = "lage:" + ",".join(f"{v:.2f}" for v in box)
            ergebnis.append({"art": "bild", "kennung": kennung, "box": box})
        else:
            ergebnis.append({"art": "pfad", "kennung": ",".join(f"{v:.3f}" for v in box), "box": box})
    return ergebnis


def _als_pdf(quelle: Path, ordner: Path) -> Path:
    if quelle.suffix.lower() == ".pdf":
        return quelle
    from renderer.vorschau import als_pdf  # LibreOffice, nur für pptx/docx
    return als_pdf(quelle, ordner)


def _datei_kennung(pfad: Path) -> str:
    st = pfad.stat()
    return f"{st.st_size}:{int(st.st_mtime)}"


def _dokument_rendern(pdf: Path, seiten: list[int], ziel: Path, alt: dict[int, dict]) -> dict[int, str]:
    """Rendert die fehlenden Seiten und ordnet alle angefragten ein. Seite -> Abbildung ('bild', 'grafik', '')."""
    pdfium, roh = _pypdfium2()
    fehlend = [n for n in seiten if n not in alt or not (BASIS / alt[n]["datei"]).is_file()]
    ergebnis = {n: alt[n].get("abbildung", "") for n in seiten if n not in fehlend}
    if not fehlend:
        return ergebnis
    doc = pdfium.PdfDocument(str(pdf))
    try:
        objekte = []
        for i in range(len(doc)):
            seite = doc[i]
            objekte.append(_objekte(seite, roh))
            seite.close()
        einordnung = abbildungen_einordnen(objekte)
        del objekte
        ziel.mkdir(parents=True, exist_ok=True)
        for n in fehlend:
            if not 1 <= n <= len(doc):
                continue
            seite = doc[n - 1]
            breite, hoehe = seite.get_size()
            bitmap = seite.render(scale=LANGE_KANTE / max(breite, hoehe, 1))
            bild = bitmap.to_pil().convert("RGB")
            art = einordnung[n - 1]
            if art == "scan":
                art = "bild" if scan_ist_abbildung(bild) else ""
            bild.save(ziel / f"{n}.jpg", "JPEG", quality=QUALITAET, optimize=True, progressive=True)
            bild.close()
            bitmap.close()
            seite.close()
            ergebnis[n] = art
    finally:
        doc.close()
    return ergebnis


def _register_kuerzel(reg: belege.Register) -> dict[str, str]:
    return {kuerzel_schluessel(k): k for k in reg.eintraege}


def _foto_eintraege(lernen: Path, modul: str, gerendert: dict[tuple[str, int], dict], kuerzel: dict[str, str],
                    zielordner: Path, zaehler: Counter) -> list[dict]:
    """Fotos aus karten.json und grundlagen.json; Infokarten-Fotos ergänzen stattdessen ihre Seite."""
    ordner = lernen / modul
    pfad = ordner / "karten.json"
    karten = json.loads(pfad.read_text(encoding="utf-8")) if pfad.is_file() else []
    fotos: dict[str, list[str]] = {}
    for karte in karten:
        bild, antwort = karte.get("bild"), str(karte.get("antwort") or "").strip()
        if not bild or not antwort:
            continue
        stellen = stellen_aufloesen(str(karte.get("quelle") or "").split(";")[:1], kuerzel)
        seite = gerendert.get(_stelle_schluessel(stellen[0])) if stellen else None
        if seite is not None:  # Foto zeigt eine gerenderte Seite (Infokarte): Text an die Seite
            if len(seite["text"]) < 200 and antwort not in seite.get("beschreibung", []):
                seite.setdefault("beschreibung", []).append(antwort)
            continue
        fotos.setdefault(bild, [])
        if antwort not in fotos[bild]:
            fotos[bild].append(antwort)
    zusatz: dict[str, list[str]] = {}
    pfad = ordner / "grundlagen.json"
    if pfad.is_file():
        def sammeln(x):
            if isinstance(x, dict):
                if x.get("bild") and x.get("bild_text"):
                    zusatz.setdefault(x["bild"], []).append(str(x["bild_text"]))
                for v in x.values():
                    sammeln(v)
            elif isinstance(x, list):
                for v in x:
                    sammeln(v)
        sammeln(json.loads(pfad.read_text(encoding="utf-8")))
    for bild, texte in zusatz.items():
        fotos.setdefault(bild, [])
        fotos[bild] += [t for t in texte if t not in fotos[bild]]
    eintraege = []
    for bild, antworten in fotos.items():
        frage = BASIS / bild
        if not frage.is_file() or not antworten:
            continue
        quelle, titel, text = foto_angaben(bild, antworten)
        datei = bild
        ganz = frage.with_name(frage.name.replace("-frage", "-ganz"))
        if ganz != frage and ganz.is_file():
            ziel = zielordner / "fotos" / (frage.stem.removesuffix("-frage") + ".jpg")
            if not ziel.is_file():
                if foto_markieren(ganz, frage, ziel):
                    zaehler["fotos_markiert"] += 1
                else:
                    ziel = ganz
            datei = str(ziel.relative_to(BASIS))
        eintraege.append({"quelle": quelle, "kuerzel": quelle.split(" Nr.")[0], "seite": None, "datei": datei,
                          "titel": titel, "text": text, "bild": True, "abbildung": "foto", "art": "foto"})
    return eintraege


def bauen(modul: str, lernen: Path | None = None, neu: bool = False, ausgabe=print) -> dict:
    """Baut Seitenbilder und index.json eines Moduls. Schon gerenderte Seiten bleiben, wenn die Quelle gleich ist."""
    start = time.monotonic()
    lernen = Path(lernen or BASIS / "data" / "lernen")
    ordner = lernen / modul
    zielordner = ordner / "seiten"
    reg = belege.Register.laden(ordner / "quellen_register.json", BASIS)
    kuerzel = _register_kuerzel(reg)
    zitiert = zitierte_seiten(ordner, kuerzel)
    index_pfad = zielordner / "index.json"
    alt_index = json.loads(index_pfad.read_text(encoding="utf-8")) if index_pfad.is_file() and not neu else {}
    alt_dok = alt_index.get("dokumente", {})
    alt_eintraege = {(e.get("kuerzel"), e.get("seite")): e for e in alt_index.get("eintraege", []) if e.get("datei")}
    zaehler: Counter = Counter()
    eintraege: list[dict] = []
    dokumente: dict[str, dict] = {}
    gerendert: dict[tuple[str, int], dict] = {}
    namen: set[str] = set()
    for k, rel in reg.eintraege.items():
        registerpfad = BASIS / rel
        original = originaldatei(registerpfad)
        try:
            texte = reg.seiten(k) or []
        except ImportError:  # Scan ohne Textfassung: belege zählt die Seiten mit pypdf, das hier fehlen darf
            texte = []
        if not original.is_file() and not texte:
            ausgabe(f"  fehlt: {k} ({rel})")
            zaehler["fehlt"] += 1
            continue
        art = quellenart(k, str(original), len(texte), sum(len(t) for t in texte))
        if original.suffix.lower() not in (".pdf", ".pptx", ".docx") or not original.is_file():
            art = "text"
        kopf, mehrfach = wiederholte_zeilen(texte)
        name = kurzname(k)
        while name in namen:
            name += "-2"
        namen.add(name)
        kennung = _datei_kennung(original) if original.is_file() else ""
        seitenzahl = len(texte)
        if art != "text" and original.suffix.lower() == ".pdf":
            vorher = alt_dok.get(k, {})
            seitenzahl = vorher["seitenzahl"] if vorher.get("kennung") == kennung and vorher.get("seitenzahl") \
                else _pdf_seitenzahl(original)
        if art == "text":
            seiten = []
        elif art == "alle":
            seiten = list(range(1, seitenzahl + 1))
        else:
            seiten = sorted(n for n in zitiert.get(k, ()) if 1 <= n <= seitenzahl)
        dokumente[k] = {"pfad": rel, "art": art, "kennung": kennung, "ordner": name, "seitenzahl": seitenzahl,
                        "gerendert": len(seiten)}
        einordnung: dict[int, str] = {}
        if seiten:
            gleich = alt_dok.get(k, {}).get("kennung") == kennung
            alt = {n: alt_eintraege[(k, n)] for n in seiten if gleich and (k, n) in alt_eintraege}
            neu_zu_rendern = [n for n in seiten if n not in alt or not (BASIS / alt[n]["datei"]).is_file()]
            try:
                with tempfile.TemporaryDirectory() as tmp:
                    pdf = _als_pdf(original, Path(tmp)) if neu_zu_rendern else original
                    einordnung = _dokument_rendern(pdf, seiten, zielordner / name, alt)
                zaehler["neu_gerendert"] += len(neu_zu_rendern)
                if neu_zu_rendern:
                    ausgabe(f"  {k}: {len(neu_zu_rendern)} Seiten gerendert")
            except Exception as fehler:  # ein kaputtes Dokument hält den Rest nicht auf
                ausgabe(f"  FEHLER {k}: {type(fehler).__name__}: {fehler}")
                zaehler["fehler"] += 1
                einordnung = {}
        folie = original.suffix.lower() == ".pptx"
        for n in range(1, len(texte) + 1) if art == "text" else seiten:
            zeilen = seite_bereinigen(texte[n - 1] if n <= len(texte) else "", kopf)
            gerendert_jpg = n in einordnung and (zielordner / name / f"{n}.jpg").is_file()
            if art != "text" and not gerendert_jpg:
                continue
            eintrag = {"quelle": f"{k} {'Folie' if folie else 'S.'} {n}", "kuerzel": k, "seite": n,
                       "datei": str((zielordner / name / f"{n}.jpg").relative_to(BASIS)) if gerendert_jpg else None,
                       "titel": titel_finden(zeilen, mehrfach), "text": "\n".join(zeilen),
                       "bild": einordnung.get(n, "") in ("bild", "grafik"), "abbildung": einordnung.get(n, ""),
                       "art": "seite" if gerendert_jpg else "text"}
            if art == "text" and not eintrag["text"]:
                continue
            eintraege.append(eintrag)
            if gerendert_jpg:
                gerendert[(kuerzel_schluessel(k), n)] = eintrag
    eintraege += _foto_eintraege(lernen, modul, gerendert, kuerzel, zielordner, zaehler)
    for e in eintraege:
        beschreibung = e.pop("beschreibung", None)
        if beschreibung:
            e["text"] = "\n".join([e["text"], *beschreibung]).strip()
            if not e["titel"] or len(e["titel"]) < 4:
                e["titel"] = kuerzen(beschreibung[0].splitlines()[0], 100)
            e["bild"] = True
            e["abbildung"] = e["abbildung"] or "bild"
    zielordner.mkdir(parents=True, exist_ok=True)
    daten = {"version": INDEX_VERSION, "modul": modul, "stand": time.strftime("%Y-%m-%d %H:%M"),
             "dokumente": dokumente, "eintraege": eintraege}
    tmp = index_pfad.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(daten, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tmp.replace(index_pfad)
    groesse = sum(p.stat().st_size for p in zielordner.rglob("*") if p.is_file())
    statistik = {"modul": modul, "seiten": sum(1 for e in eintraege if e["art"] == "seite"),
                 "mit_abbildung": sum(1 for e in eintraege if e["art"] == "seite" and e["bild"]),
                 "fotos": sum(1 for e in eintraege if e["art"] == "foto"),
                 "nur_text": sum(1 for e in eintraege if e["art"] == "text"),
                 "neu_gerendert": zaehler["neu_gerendert"], "fehler": zaehler["fehler"], "fehlt": zaehler["fehlt"],
                 "mb": round(groesse / 1e6, 1), "sekunden": round(time.monotonic() - start, 1)}
    return statistik


# --- Kommandozeile ----------------------------------------------------------------------------------------------

def main(argv: list[str]) -> int:
    if len(argv) >= 2 and argv[1] == "bauen":
        module = [a for a in argv[2:] if not a.startswith("--")] or list(MODULE)
        for modul in module:
            print(f"{modul}:")
            print("  " + json.dumps(bauen(modul, neu="--neu" in argv), ensure_ascii=False))
        return 0
    if len(argv) >= 4 and argv[1] == "suchen":
        modul, anfrage, rest = argv[2], argv[3], argv[4:]
        anzahl = int(rest[rest.index("--anzahl") + 1]) if "--anzahl" in rest else 3
        stellen = frozenset(stellen_aufloesen(rest[rest.index("--stellen") + 1]) if "--stellen" in rest else [])
        treffer = suchen(laden(BASIS / "data" / "lernen", modul), anfrage, anzahl, "--bild" in rest, stellen)
        if "--json" in rest:
            print(json.dumps(treffer, ensure_ascii=False, indent=1))
        for t in treffer if "--json" not in rest else []:
            print(f"{t['quelle']} | {t['titel']} | {t['datei'] or '-'}{' | Abbildung' if t['bild'] else ''}")
            print(f"    {t['auszug']}")
        if not treffer:
            print("kein passender Treffer")
        return 0
    print(__doc__.strip().splitlines()[-2].strip())
    print(__doc__.strip().splitlines()[-1].strip())
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
