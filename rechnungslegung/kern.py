"""Kernlogik: Butler-Export lesen (beliebig viele Blätter), Regeln anwenden, Mandantenliste abhaken.

Ablauf: Jedes Blatt des Exports wird einem Blatt der Mandantenliste zugeordnet (z. B. „TC“ -> „Übersicht TC“).
Regeln sagen, was als erledigt zählt: „In Spalte Dateiname steht Rechnungslegung -> RL“. Jede Export-Zeile, die eine
Regel trifft und deren Datum im gewählten Jahr liegt, setzt beim Mandanten in der Zielspalte ein „x“.
Der Status (z. B. Entwurf) wird nur angezeigt, er entscheidet nichts (Jan 16.12.2026).
"""

import csv
import functools
import io
import re
import shutil
from copy import copy
import unicodedata
from datetime import date, datetime, timedelta
from pathlib import Path

import openpyxl
from openpyxl.formula.translate import Translator

# ---------------------------------------------------------------- EINSTELLUNGEN
# Regeln beim ersten Start: (Text, Zielspalte). Die Spalte ist die Dokumentspalte (bevorzugt „Dateiname“).
STANDARD_REGELN = [("Rechnungslegung", "RL"), ("Schlussrechnung", "RL"), ("Vermögensverzeichnis", "VV"),
                   ("Jahresbericht", "JB"), ("Anfangsbericht", "AB"), ("Schlussbericht", "SB")]
EINTRAG = "✓"  # was in die Zelle der Mandantenliste geschrieben wird
ANGEFANGEN = ["x"]  # Zellwerte für „angefangen“: werden durch EINTRAG ersetzt, alles andere bleibt stehen
STATUS_ERLEDIGT = ["versendet", "zugegangen", "verschickt", "gesendet"]  # alles andere bekommt eine Markierung
STATUS_WOERTER = STATUS_ERLEDIGT + ["entwurf", "aktiv", "erledigt", "offen", "archiv"]
# Kopf-Stichwörter für die Erkennung (Reihenfolge = Vorrang)
KOPF_HINWEISE = {
    "mandant": ["für", "fuer", "betreuung", "mandant", "betroffen", "klient"],
    "dokument": ["dateiname", "name", "titel", "betreff", "dokument", "bezeichnung"],
    "status": ["status", "zustand"],
    "datum": ["gesendet am", "gesendet", "versand", "versendet"],
    "datum2": ["briefdatum", "datum"],
}
ZIEL_SPALTEN = {"betreuung": ["betreuung"], "RL": ["rl"], "JB": ["jb"]}  # Pflicht
# Weitere Spalten, wenn Jan sie in der Übersicht anlegt (Jan 17.12.2026). Fehlt eine, wird dafür nichts eingetragen.
ZUSATZ_SPALTEN = {"AB": ["ab", "anfangsbericht"], "VV": ["vv", "vermogensverzeichnis", "vermoegensverzeichnis"],
                  "SB": ["sb", "schlussbericht"]}
# Einmal je Mandant: zählt unabhängig vom gewählten Jahr (Jan 17.12.2026). RL und JB sind jährlich.
EINMALIG = ("AB", "VV", "SB")
NOTIZ_SPALTE = ["notiz", "notizen", "bemerkung", "bemerkungen"]  # Spalte der Mandantenliste für Notizen
# Dokumente, die beim Eintragen eine Notiz bekommen („Schlussbericht zum 03.05.2026“, Datum = Ende des Zeitraums)
NOTIZ_BEI = ["Schlussbericht", "Schlussrechnung"]
# Steht eines dieser Wörter direkt (bis zu zwei Wörter) vor dem Stichwort, ist es nur ein Verweis, nicht der
# Bericht selbst: „Unterlagen zur Rechnungslegung“, „AG ... auf Anfangsbericht“, „Frist zur Abgabe Jahresbericht“.
NUR_VERWEIS_NACH = ["zur", "zum", "für", "auf", "wegen", "wg", "betr", "betreff", "bzgl", "über", "der", "des"]
ALLGEMEINE_WOERTER = {"ubersicht", "uebersicht", "tabelle", "blatt", "export", "liste", "butler", "mandanten",
                      "mandantenliste", "dokumente", "dokumentenliste", "csv", "xlsx"}
# ------------------------------------------------------------------------------

DATUM_RE = r"(\d{1,2}\.\d{1,2}\.\d{2,4})"
ZIELE = ("RL", "JB", "AB", "VV", "SB")
EINTRAG_REIHENFOLGE = ("SB", "JB", "AB", "VV", "RL")  # Notiz „Schlussbericht“ vor „Schlussrechnung“


def norm(text):
    return re.sub(r"\s+", " ", str(text or "")).strip().lower()


def ohne_akzente(text):
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))


def vergleichstext(text):
    """Für „enthält“: klein, ohne Akzente, ß = ss, Satzzeichen und Leerraum vereinheitlicht."""
    return _vergleichstext(text if isinstance(text, str) else str(text or ""))


@functools.lru_cache(maxsize=500_000)
def _vergleichstext(text):
    t = ohne_akzente(norm(text)).replace("ß", "ss")
    return re.sub(r"[\s_\-.,;:/]+", " ", t).strip()


def enthaelt(text, stichwort):
    """Kommt stichwort (schon als vergleichstext) in text vor, und zwar nicht nur als Verweis (NUR_VERWEIS_NACH)?"""
    t = vergleichstext(text)
    if not stichwort:
        return False
    verweis = {vergleichstext(w) for w in NUR_VERWEIS_NACH}
    start = t.find(stichwort)
    while start >= 0:
        if not set(t[:start].split()[-2:]) & verweis:
            return True
        start = t.find(stichwort, start + 1)
    return False


def als_datum(wert):
    if wert is None or wert == "":
        return None
    if isinstance(wert, datetime):
        return wert.date()
    if isinstance(wert, date):
        return wert
    m = re.search(DATUM_RE, str(wert))
    if not m:
        return None
    t, mo, j = (int(x) for x in m.group(1).split("."))
    if j < 100:
        j += 2000
    try:
        return date(j, mo, t)
    except ValueError:
        return None


def zeitraum(*texte, bezug=None):
    """(Anfang, Ende) des Berichtszeitraums aus dem ersten Text, der einen nennt, sonst (None, None).
    „vom 15.10.2024 bis 14.10.2025“ -> (15.10.2024, 14.10.2025); „10/2025“ -> (None, 31.10.2025);
    „Jahresbericht 2025“ -> (None, 31.12.2025). Daten weit weg vom Versanddatum (z. B. Geburtsdaten) zählen nicht.
    Daraus kommt das Berichtsjahr: ein 2026 gesendeter Bericht für einen Zeitraum bis 2025 zählt für 2025."""
    def plausibel(d):
        return d.year >= 2000 and (bezug is None or abs(d.year - bezug.year) <= 3)
    for t in texte:
        if isinstance(t, (date, datetime)) or not t:
            continue
        t = re.sub(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)", r"\3.\2.\1", str(t))  # 2025-10-01 -> 01.10.2025
        daten = [d for d in (als_datum(x) for x in re.findall(DATUM_RE, t)) if d and plausibel(d)]
        if daten:
            return (min(daten) if len(daten) > 1 else None), max(daten)
        rest = re.sub(DATUM_RE, " ", t)
        monate = []
        for mo, j in re.findall(r"(?<![\d.])(\d{1,2})\s*[./]\s*(\d{4})(?!\d)", rest):
            if 1 <= int(mo) <= 12:
                monate.append(date(int(j), int(mo), 28))
        monate = [d for d in monate if plausibel(d)]
        if monate:
            return (min(monate) if len(monate) > 1 else None), max(monate)
        jahre = [date(int(j), 12, 31) for j in re.findall(r"(?<![\d./])(20\d{2})(?![\d./])", rest)]
        jahre = [d for d in jahre if plausibel(d)]
        if jahre:
            return None, max(jahre)
    return None, None


def zeitraum_ende(*texte, bezug=None):
    return zeitraum(*texte, bezug=bezug)[1]


def berichtsjahr(ende, gesendet, monat=None):
    """Jahr, für das ein Dokument zählt. Mit Zeitraum: dessen Ende. Sonst das Versanddatum; liegt es vor dem Monat RL
    des Mandanten (z. B. Februar, Monat RL 10), war es der Bericht für das Vorjahr."""
    if ende:
        return ende.year
    if not gesendet:
        return None
    return gesendet.year - (1 if monat and gesendet.month < monat else 0)


def kurzdatum(d):
    return d.strftime("%d.%m.%y") if d else ""


def person_schluessel(text):
    """'Muster  Anna 01.02.1960' -> (frozenset({'muster','anna'}), date(1960,2,1))"""
    t = ohne_akzente(norm(text))
    geb = als_datum(t)
    woerter = frozenset(w for w in re.findall(r"[a-zß]+", re.sub(DATUM_RE, " ", t))
                        if len(w) > 1 and w not in NAMENS_ZUSATZ)
    return woerter, geb


NAMENS_ZUSATZ = {"ehemals", "ehem", "geb", "geborene", "geborener", "verw", "verwitwete", "gesch", "geschiedene"}


def verstorben(text):
    """„Muster Anna 01.02.1940 †14.03.2026“ -> date(2026, 3, 14), sonst None."""
    m = re.search(r"†\s*" + DATUM_RE, str(text or ""))
    return als_datum(m.group(1)) if m else None


def woerter_von(name):
    return {w for w in re.findall(r"[a-z0-9]+", ohne_akzente(norm(name))) if len(w) >= 2} - ALLGEMEINE_WOERTER


def ist_dokument(text):
    t = vergleichstext(text)
    return any(_vergleichstext(r) in t for r, _ in STANDARD_REGELN)


# ----------------------------------------------------------------- Export lesen
def tabellen_lesen(inhalt: bytes, dateiname: str):
    """Liefert [(Blattname, Zeilen)] für jedes nicht leere Blatt (CSV: ein Blatt mit dem Dateinamen)."""
    endung = Path(dateiname).suffix.lower()
    if endung in (".xlsx", ".xlsm"):
        wb = openpyxl.load_workbook(io.BytesIO(inhalt), data_only=True, read_only=True)
        blaetter = [(ws.title, [list(z) for z in ws.iter_rows(values_only=True)]) for ws in wb.worksheets]
        return [(n, z) for n, z in blaetter if any(v not in (None, "") for r in z for v in r)]
    if endung == ".xls":
        import xlrd  # nur für alte Excel-Dateien nötig
        wb = xlrd.open_workbook(file_contents=inhalt)
        return [(ws.name, [ws.row_values(i) for i in range(ws.nrows)]) for ws in wb.sheets() if ws.nrows]
    for kodierung in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            text = inhalt.decode(kodierung)
            break
        except UnicodeDecodeError:
            continue
    probe = "\n".join(text.splitlines()[:200])

    def gleichmaessig(t):  # wie viele Zeilen haben die häufigste Spaltenzahl (> 1)?
        anz = [len(z) for z in csv.reader(io.StringIO(probe), delimiter=t) if len(z) > 1]
        return max((anz.count(n), n) for n in set(anz)) if anz else (0, 0)

    trenner = max(";,\t|", key=gleichmaessig)
    return [(Path(dateiname).stem, list(csv.reader(io.StringIO(text), delimiter=trenner)))]


def kopfzeile_finden(zeilen):
    """Kopfzeile: unter den ersten 15 Zeilen die erste mit mindestens zwei Textzellen, ohne Datum und ohne Dokument."""
    for i, z in enumerate(zeilen[:15]):
        werte = [v for v in z if v not in (None, "")]
        texte = [v for v in werte if isinstance(v, str) and v.strip()]
        if len(texte) >= 2 and len(texte) == len(werte) and not any(als_datum(v) or ist_dokument(v) for v in werte):
            return i
    return -1


class Blatt:
    """Ein Blatt eines Exports. kennung = Blattname (bei CSV der Dateiname ohne Endung)."""

    def __init__(self, datei: str, name: str, zeilen):
        self.datei, self.name = datei, name
        k = kopfzeile_finden(zeilen)
        breite = max((len(z) for z in zeilen), default=0)
        kopf = zeilen[k] if k >= 0 else []
        self.koepfe = []
        for i in range(breite):
            n = str(kopf[i]).strip() if i < len(kopf) and kopf[i] not in (None, "") else f"Spalte {i + 1}"
            self.koepfe.append(n if n not in self.koepfe else f"{n} ({i + 1})")
        self.daten = [list(z) + [None] * (breite - len(z)) for z in zeilen[k + 1:] if any(v not in (None, "") for v in z)]

    def beispiel(self, i):
        for z in self.daten:
            if z[i] not in (None, ""):
                v = z[i]
                return kurzdatum(v) if isinstance(v, (date, datetime)) else str(v)[:40]
        return ""

    def index_von(self, kopf):
        if kopf is None:
            return None
        if kopf in self.koepfe:
            return self.koepfe.index(kopf)
        gleich = [i for i, k in enumerate(self.koepfe) if norm(k) == norm(kopf)]
        return gleich[0] if gleich else None

    STICHPROBE = 600

    def spalten_erkennen(self, mandanten_index):
        """Liefert Kopfnamen für mandant, dokument, status, datum, datum2 (oder None). Geprüft wird eine
        gleichmäßig verteilte Stichprobe der Zeilen; das Ergebnis wird je Mandantenindex gemerkt."""
        merk = getattr(self, "_erkannt", {})
        if id(mandanten_index) not in merk:
            merk[id(mandanten_index)] = (mandanten_index, self._spalten_erkennen(mandanten_index))
            self._erkannt = merk
        return dict(merk[id(mandanten_index)][1])

    def _spalten_erkennen(self, mandanten_index):
        n = len(self.koepfe)
        schritt = max(1, len(self.daten) // self.STICHPROBE)
        probe = self.daten[::schritt]

        def kopf_bonus(i, rolle):
            k = norm(self.koepfe[i])
            for rang, w in enumerate(KOPF_HINWEISE[rolle]):
                if k == w:
                    return 0.5 - rang * 0.01
                if w in k:
                    return 0.25 - rang * 0.01
            return 0

        def anteil(i, test):
            return sum(1 for z in probe if z[i] not in (None, "") and test(z[i])) / max(len(probe), 1)

        def beste(rolle, test, ausser=()):
            punkte = [(anteil(i, test) + kopf_bonus(i, rolle), -i) for i in range(n) if i not in ausser]
            if not punkte:
                return None
            p, i = max(punkte)
            return -i if p >= 0.2 else None

        def ist_datum(v):
            return als_datum(v) is not None and not re.search(r"[a-z]{3}", norm(v))

        dokument = beste("dokument", ist_dokument)
        mandant = beste("mandant", lambda v: mandanten_index.finden(v) is not None, {dokument})
        if mandant is None:  # niemand aus der Liste dabei: Spalte mit "Name Vorname Geburtsdatum"
            mandant = beste("mandant", lambda v: als_datum(v) is not None and not ist_dokument(v)
                            and len(person_schluessel(v)[0]) >= 2, {dokument})
        status = beste("status", lambda v: any(w in norm(v) for w in STATUS_WOERTER), {mandant, dokument})
        belegt = {mandant, dokument, status}

        def nach_kopf(rolle, ausser):
            for w in KOPF_HINWEISE[rolle]:
                for i in range(n):
                    if i not in ausser and w in norm(self.koepfe[i]) and anteil(i, ist_datum) > 0:
                        return i
            return None

        # Datum: „gesendet am“, ist das leer, das Briefdatum. Ohne passende Köpfe die Spalte mit den meisten Daten.
        datum = nach_kopf("datum", belegt)
        datum2 = nach_kopf("datum2", belegt | {datum})
        if datum is None:
            datum, datum2 = datum2, None
        if datum is None:
            datum = beste("datum", ist_datum, belegt)
        def name(i):
            return self.koepfe[i] if i is not None else None
        return {"mandant": name(mandant), "dokument": name(dokument), "status": name(status),
                "datum": name(datum), "datum2": name(datum2)}


class Export:
    def __init__(self, inhalt: bytes, dateiname: str):
        self.dateiname = dateiname
        self.roh = tabellen_lesen(inhalt, dateiname)  # [(Blattname, Zeilen)] wie gelesen, für anonym.py
        self.blaetter = [Blatt(dateiname, n, z) for n, z in self.roh]


# -------------------------------------------------------------- Mandantenliste
class MandantenIndex:
    def __init__(self, namen_zu_zeile):
        self.voll = {}
        self.ohne_datum = {}
        self.je_geburt = {}
        for name, zeile in namen_zu_zeile.items():
            woerter, geb = person_schluessel(name)
            self.voll[(woerter, geb)] = zeile
            self.ohne_datum.setdefault(woerter, []).append(zeile)
            if geb:
                self.je_geburt.setdefault(geb, []).append((woerter, zeile))

    def finden(self, text):
        woerter, geb = person_schluessel(text)
        if not woerter:
            return None
        if (woerter, geb) in self.voll:
            return self.voll[(woerter, geb)]
        if geb is None and len(self.ohne_datum.get(woerter, [])) == 1:
            return self.ohne_datum[woerter][0]
        if geb:  # Namenswechsel („Neu Anna 01.02.1960 (ehemals Alt)“): gleiches Geburtsdatum, ein Name gemeinsam
            passend = {zeile for w, zeile in self.je_geburt.get(geb, []) if w & woerter}
            if len(passend) == 1:
                return passend.pop()
        return None


def ist_legende(text):
    """Legende oder Hinweis unter der Liste („Legende: x = angefordert ...“): Doppelpunkt, kein Geburtsdatum."""
    return ":" in str(text) and als_datum(text) is None


class Mandantenliste:
    """Alle Blätter mit einer Kopfzeile Betreuung, RL, JB (z. B. „Übersicht TC“ und „Übersicht CC“), je Blatt eigene
    Spalten. Eine Zeile heißt "<Blattnummer>:<Zeilennummer>"."""

    def __init__(self, pfad: Path):
        self.pfad = Path(pfad)
        self.wb = openpyxl.load_workbook(self.pfad, keep_vba=self.pfad.suffix.lower() == ".xlsm")
        self.blaetter = self._blaetter()
        if not self.blaetter:
            raise ValueError("In der Mandantenliste fehlt eine Kopfzeile mit Betreuung, RL und JB.")
        self.zeilen, self.blatt_von = {}, {}
        je_blatt = [{} for _ in self.blaetter]
        for b, (ws, kopf, sp) in enumerate(self.blaetter):
            for r in range(kopf + 1, ws.max_row + 1):
                v = ws.cell(r, sp["betreuung"] + 1).value
                if norm(v) and not ist_legende(v):
                    k = f"{b}:{r}"
                    self.zeilen[k] = str(v).strip()
                    self.blatt_von[k] = ws.title
                    je_blatt[b][self.zeilen[k]] = k
        self.index = MandantenIndex({n: k for k, n in self.zeilen.items()})
        self.index_je_blatt = [MandantenIndex(m) for m in je_blatt]

    def _blaetter(self):
        gefunden = []
        for ws in self.wb.worksheets:
            for zeile in ws.iter_rows(min_row=1, max_row=20):
                koepfe = [norm(c.value) for c in zeile]
                sp = {}
                for k, namen in ZIEL_SPALTEN.items():
                    for i, kopf in enumerate(koepfe):
                        if kopf in namen or any(kopf.startswith(n + " ") for n in namen):
                            sp[k] = i
                            break
                if len(sp) == 3:
                    for k, namen in ZUSATZ_SPALTEN.items():
                        treffer = [i for i, kopf in enumerate(koepfe) if ohne_akzente(kopf) in namen]
                        if treffer:
                            sp[k] = treffer[0]
                    notiz = [i for i, kopf in enumerate(koepfe) if kopf in NOTIZ_SPALTE]
                    if notiz:
                        sp["notiz"] = notiz[0]
                    monat = [i for i, kopf in enumerate(koepfe) if kopf.startswith("monat")]
                    if monat:
                        sp["monat"] = monat[0]
                    sp["koepfe"] = [str(c.value).strip() if c.value is not None else "" for c in zeile]
                    gefunden.append((ws, zeile[0].row, sp))
                    break
        return gefunden

    @property
    def titel(self):
        return [ws.title for ws, _, _ in self.blaetter]

    def zelle(self, schluessel, art):
        b, r = (int(x) for x in str(schluessel).split(":"))
        ws, _, sp = self.blaetter[b]
        return ws.cell(r, sp[art] + 1)

    def wert(self, schluessel, art):
        return self.zelle(schluessel, art).value

    def monat(self, schluessel):
        """Monat RL des Mandanten (1-12) oder None."""
        if not schluessel or str(schluessel).startswith("+"):
            return None
        if "monat" not in self.blaetter[int(str(schluessel).split(":")[0])][2]:
            return None
        v = self.wert(schluessel, "monat")
        if isinstance(v, (date, datetime)):
            return v.month
        m = re.search(r"\d{1,2}", str(v or ""))
        return int(m.group()) if m and 1 <= int(m.group()) <= 12 else None

    def spalten_ergaenzen(self, arten=EINMALIG):
        """Fehlende Spalten (AB, VV, SB) hinten an jedes Übersichtsblatt anhängen: Überschrift und Breite wie JB,
        Zellformat der Mandantenzeilen wie in JB. Hinten, damit sich keine Formel verschiebt. Gibt
        [(Blattname, Art)] der neuen Spalten zurück; gespeichert wird erst beim Eintragen."""
        neu = []
        for b, (ws, kopf, sp) in enumerate(self.blaetter):
            for art in arten:
                if art in sp:
                    continue
                letzte = max([i for i, k in enumerate(sp["koepfe"]) if k] + [v for k, v in sp.items()
                                                                            if isinstance(v, int)])
                spalte = letzte + 1
                jb = sp["JB"] + 1
                kopf_zelle = ws.cell(kopf, spalte + 1)
                kopf_zelle.value = art
                if ws.cell(kopf, jb).has_style:
                    kopf_zelle._style = copy(ws.cell(kopf, jb)._style)
                for k in self.zeilen:
                    if k.startswith(f"{b}:"):
                        r = int(k.split(":")[1])
                        if ws.cell(r, jb).has_style:
                            ws.cell(r, spalte + 1)._style = copy(ws.cell(r, jb)._style)
                buchstabe_jb, buchstabe = ws.cell(kopf, jb).column_letter, kopf_zelle.column_letter
                if ws.column_dimensions[buchstabe_jb].width:
                    ws.column_dimensions[buchstabe].width = ws.column_dimensions[buchstabe_jb].width
                sp[art] = spalte
                sp["koepfe"] = sp["koepfe"] + [""] * (spalte + 1 - len(sp["koepfe"]))
                sp["koepfe"][spalte] = art
                neu.append((ws.title, art))
        return neu

    def hat_spalte(self, schluessel, art):
        """Hat das Blatt dieser Zeile (auch „+b:Name“ für neu anzulegende) eine Spalte art (RL, JB, AB, ...)?"""
        return art in self.blaetter[int(str(schluessel).split(":")[0].lstrip("+"))][2]

    def hat_notiz(self, schluessel):
        return "notiz" in self.blaetter[int(str(schluessel).split(":")[0].lstrip("+"))][2]

    def anlegen(self, b, name, anlage=None):
        """Neuer Eintrag unter dem letzten Mandanten des Blatts b, so vollständig wie möglich: Format, Formeln und
        Auswahllisten der Zeile darüber, Excel-Tabelle verlängert, Monat RL aus dem Zeitraum, weitere Spalten aus
        gleichnamigen Spalten des Exports (z. B. Amtsgericht). Gibt den Schlüssel zurück."""
        anlage = anlage or {}
        ws, kopf, sp = self.blaetter[b]
        r = max([kopf] + [int(k.split(":")[1]) for k in self.zeilen if k.startswith(f"{b}:")]) + 1
        if any(ws.cell(z, c).value not in (None, "") for z in range(r, r + 3) for c in range(1, ws.max_column + 1)):
            ws.insert_rows(r)  # darunter steht noch etwas (Summe, Leerzeile vor der Legende): Platz schaffen
        oben = r - 1 if r - 1 > kopf else None
        for c in range(1, ws.max_column + 1):
            if oben is None:
                break
            alt, neu = ws.cell(oben, c), ws.cell(r, c)
            if alt.has_style:
                neu._style = copy(alt._style)
            if isinstance(alt.value, str) and alt.value.startswith("="):
                neu.value = Translator(alt.value, origin=alt.coordinate).translate_formula(neu.coordinate)
        if oben is not None:
            for dv in ws.data_validations.dataValidation:
                for c in range(1, ws.max_column + 1):
                    if ws.cell(oben, c).coordinate in dv.sqref:
                        dv.add(ws.cell(r, c).coordinate)
            for tabelle in ws.tables.values():
                start, ende = tabelle.ref.split(":")
                ende_zeile = int(re.sub(r"[A-Z]", "", ende))
                if ende_zeile == r - 1:
                    tabelle.ref = f"{start}:{re.sub(r'[0-9]', '', ende)}{r}"
        ws.cell(r, sp["betreuung"] + 1).value = name
        if "monat" in sp:
            von, bis = anlage.get("von"), anlage.get("bis")
            monat = von.month if von else (bis + timedelta(days=1)).month if bis else None
            if monat:
                ws.cell(r, sp["monat"] + 1).value = f"{monat:02d}"
        quelle = {vergleichstext(k): v for k, v in (anlage.get("quelle") or {}).items() if v not in (None, "")}
        belegt = {v for k, v in sp.items() if k != "koepfe"}
        for c, kopf_text in enumerate(sp.get("koepfe", [])):
            if c in belegt or not kopf_text or ws.cell(r, c + 1).value not in (None, ""):
                continue
            k = vergleichstext(kopf_text)
            wert = quelle.get(k) or next((v for v in quelle.values()
                                          if isinstance(v, str) and vergleichstext(v).startswith(k + " ")), None)
            if wert is not None:
                ws.cell(r, c + 1).value = wert
        k = f"{b}:{r}"
        self.zeilen[k], self.blatt_von[k] = name, ws.title
        return k


# -------------------------------------------------------------------- Abgleich
def standard_regeln(blaetter):
    """Regeln für den ersten Start: Spalte „Dateiname“, sonst die erkannte Dokumentspalte."""
    koepfe = [k for b in blaetter for k in b.koepfe]
    spalte = next((k for k in koepfe if norm(k) == "dateiname"), None)
    if spalte is None:
        spalte = next((b.spalten_erkennen(MandantenIndex({}))["dokument"] for b in blaetter), None)
    return [{"spalte": spalte, "text": t, "ziel": z} for t, z in STANDARD_REGELN]


def kuerzel_von(text):
    """Kürzel aus Personennamen: „Thomas Chaya“ und „Chaya, Thomas“ -> {"tc", "ct"}."""
    namen = re.findall(r"([A-ZÄÖÜ][a-zäöüß]+)[ ,]+([A-ZÄÖÜ][a-zäöüß]+)", str(text or ""))
    return {ohne_akzente((a[0] + b[0]).lower()) for a, b in namen} | {ohne_akzente((b[0] + a[0]).lower()) for a, b in namen}


def zuordnung_vorschlagen(blatt, liste: Mandantenliste):
    """Export-Blatt -> Index des Blatts der Mandantenliste, sonst -1 (alle). Der Reihe nach:
    1. in welchem Blatt der Liste die Mandanten dieses Export-Blatts stehen (deutlich die meisten),
    2. gemeinsame Wörter im Namen („TC“ in „Übersicht TC“),
    3. Kürzel: „Thomas Chaya“ im Blatt- oder Dateinamen oder häufig in einer Spalte (z. B. „Von“) -> „TC“."""
    titel = liste.titel
    if not isinstance(blatt, Blatt):  # nur ein Name
        blatt = Blatt("", str(blatt), [])
    if blatt.daten:
        sp = blatt.spalten_erkennen(liste.index).get("mandant")
        i = blatt.index_von(sp)
        if i is not None:
            zahl = [sum(1 for z in blatt.daten if z[i] and idx.finden(z[i]) is not None) for idx in liste.index_je_blatt]
            rang = sorted(range(len(zahl)), key=lambda b: -zahl[b])
            if zahl[rang[0]] and (len(rang) == 1 or zahl[rang[0]] >= 2 * zahl[rang[1]]):
                return rang[0]
    w = woerter_von(blatt.name) | woerter_von(Path(blatt.datei).stem if blatt.datei else "")
    passend = [i for i, t in enumerate(titel) if w & woerter_von(t)]
    if len(passend) == 1:
        return passend[0]
    kuerzel = kuerzel_von(blatt.name) | kuerzel_von(Path(blatt.datei).stem if blatt.datei else "")
    if blatt.daten:
        zaehler = {}
        for z in blatt.daten:
            for k in set().union(*(kuerzel_von(v) for v in z if isinstance(v, str))):
                zaehler[k] = zaehler.get(k, 0) + 1
        kuerzel |= {k for k, n in zaehler.items() if n >= len(blatt.daten) / 2}
    passend = [i for i, t in enumerate(titel) if kuerzel & woerter_von(t)]
    return passend[0] if len(passend) == 1 else -1


def abgleichen(exporte, liste: Mandantenliste, jahr: int, regeln=None, zuordnung=None, spalten=None, aufnehmen=None):
    """exporte: ein Export oder eine Liste. regeln: [{spalte, text, ziel}]. zuordnung: {Blattname: Index der
    Mandantenliste, -1 = alle Blätter, None = nicht verwenden}. spalten: {rolle: Kopfname} von Hand, sonst erkannt.
    aufnehmen: {Mandant aus dem Export: Blattindex}: fehlt der Name in der Liste, wird er dort angelegt (Zeile „+b:Name“)."""
    aufnehmen = {m: b for m, b in (aufnehmen or {}).items() if isinstance(b, int) and 0 <= b < len(liste.blaetter)}
    exporte = exporte if isinstance(exporte, (list, tuple)) else [exporte]
    blaetter = [b for e in exporte for b in e.blaetter]
    regeln = [r for r in (regeln if regeln is not None else standard_regeln(blaetter))
              if r.get("ziel") in ZIELE]
    zuordnung = dict(zuordnung or {})
    spalten = {k: v for k, v in (spalten or {}).items() if v}
    treffer_je_regel = [[] for _ in regeln]
    gefunden, unbekannt, ohne_spalte = {}, {}, {}
    erkannt_erstes = None
    export_blaetter = []

    for blatt in blaetter:
        vorschlag = zuordnung_vorschlagen(blatt, liste)
        ziel_blatt = zuordnung.get(blatt.name, vorschlag)
        if ziel_blatt is not None and not -1 <= ziel_blatt < len(liste.blaetter):
            ziel_blatt = vorschlag
        export_blaetter.append({"name": blatt.name, "datei": blatt.datei, "zuordnung": ziel_blatt,
                                "vorschlag": vorschlag, "zeilen": len(blatt.daten)})
        if ziel_blatt is None:
            continue
        index = liste.index if ziel_blatt == -1 else liste.index_je_blatt[ziel_blatt]
        sp = {**blatt.spalten_erkennen(liste.index), **spalten}
        erkannt_erstes = erkannt_erstes or sp
        i = {k: blatt.index_von(v) for k, v in sp.items()}
        for z in blatt.daten:
            def feld(rolle, z=z, i=i):
                return z[i[rolle]] if i.get(rolle) is not None else None
            mandant = str(feld("mandant") or "").strip()
            datum = als_datum(feld("datum")) or als_datum(feld("datum2"))
            status = str(feld("status") or "").strip()
            for n, r in enumerate(regeln):
                ri = blatt.index_von(r.get("spalte"))
                text = vergleichstext(r.get("text"))
                if ri is None or not enthaelt(z[ri], text):
                    continue
                schluessel = index.finden(mandant) if mandant else None
                anderes_blatt = None
                if schluessel is None and mandant and ziel_blatt != -1:
                    # Butler führt das Dokument unter TC, der Mandant steht aber in der Übersicht CC (oder umgekehrt)
                    schluessel = liste.index.finden(mandant)
                    anderes_blatt = liste.blatt_von[schluessel] if schluessel else None
                von, bis = zeitraum(z[ri], feld("dokument"), bezug=datum)
                bezug = bis or datum
                fuer = berichtsjahr(bis, datum, liste.monat(schluessel))
                im_jahr = fuer == jahr or r["ziel"] in EINMALIG
                treffer_je_regel[n].append({
                    "blatt": blatt.name, "mandant": mandant or "(ohne Namen)", "dokument": str(z[ri]).strip(),
                    "datum": kurzdatum(datum), "bis": kurzdatum(bis), "fuer": fuer, "status": status,
                    "im_jahr": im_jahr, "gefunden": schluessel is not None})
                if not im_jahr:
                    continue
                if schluessel is None and fuer != jahr:
                    continue  # Unbekannte nur aus dem gewählten Jahr (alte Anfangsberichte längst beendeter Fälle nicht)
                if schluessel is None:
                    u = unbekannt.setdefault(mandant or "(ohne Namen)", {
                        "mandant": mandant or "(ohne Namen)", "dokumente": [], "aufnehmbar": bool(mandant),
                        "blatt": ziel_blatt if ziel_blatt >= 0 else None, "aufnehmen": aufnehmen.get(mandant)})
                    if str(z[ri]).strip() not in u["dokumente"]:
                        u["dokumente"].append(str(z[ri]).strip())
                    # Verstorbene und beendete Betreuungen fehlen meist zu Recht in der Übersicht
                    tod = verstorben(mandant)
                    ende = any(enthaelt(d, vergleichstext(w)) for d in u["dokumente"] for w in NOTIZ_BEI)
                    u["hinweis"] = (f"verstorben am {tod:%d.%m.%Y}" if tod else
                                    "Schlussbericht/Schlussrechnung: Betreuung beendet" if ende else "")
                    if not u["hinweis"] and als_datum(mandant) is None:
                        u["hinweis"] = "ohne Geburtsdatum, vermutlich kein Mandant"
                    u["empfohlen"] = u["aufnehmbar"] and not u["hinweis"]
                    if mandant not in aufnehmen:
                        continue
                    schluessel = f"+{aufnehmen[mandant]}:{mandant}"
                if not liste.hat_spalte(schluessel, r["ziel"]):
                    blatt_name = liste.titel[int(str(schluessel).split(":")[0].lstrip("+"))]
                    ohne_spalte.setdefault(r["ziel"], set()).add(blatt_name)
                    continue
                alt = gefunden.get((schluessel, r["ziel"]))
                wann = datum or bezug
                if not alt or wann > alt["datum"]:
                    gefunden[(schluessel, r["ziel"])] = {
                        "datum": wann, "dokument": str(z[ri]).strip(), "regel": r.get("text"), "status": status,
                        "bis": bis, "von": von, "quelle": dict(zip(blatt.koepfe, z, strict=False)),
                        "gesendet": datum, "fuer": fuer, "monat": liste.monat(schluessel), "blatt": blatt.name,
                        "spalte": r.get("spalte"), "anzahl": (alt or {}).get("anzahl", 0) + 1,
                        "anderes_blatt": anderes_blatt}
                else:
                    alt["anzahl"] += 1

    zeilen = {}
    for (k, ziel), d in gefunden.items():
        if k.startswith("+"):  # wird neu angelegt
            b, name = k[1:].split(":", 1)
            e = zeilen.setdefault(k, {"zeile": k, "betreuung": name, "blatt": liste.titel[int(b)],
                                      "neu_anlegen": True, **dict.fromkeys(ZIELE),
                                      "anlage": {"von": d["von"], "bis": d["bis"], "quelle": d["quelle"]}})
            bisher = None
        else:
            e = zeilen.setdefault(k, {"zeile": k, "betreuung": liste.zeilen[k], "blatt": liste.blatt_von[k],
                                      **dict.fromkeys(ZIELE)})
            bisher = liste.wert(k, ziel)
        if isinstance(bisher, (datetime, date)):
            bisher = kurzdatum(bisher)
        leer = bisher in (None, "") or str(bisher).strip().lower() in ANGEFANGEN
        e[ziel] = {
            "zustand": "neu" if leer else "vorhanden",
            "wert": EINTRAG if leer else str(bisher),
            "vorher": "" if bisher in (None, "") or not leer else str(bisher).strip(),
            "dokument": d["dokument"], "regel": d["regel"], "datum": kurzdatum(d["datum"]), "status": d["status"],
            "status_offen": bool(d["status"]) and not any(s in norm(d["status"]) for s in STATUS_ERLEDIGT),
            "notiz": notiz_fuer(liste, k, d) if leer else "",
            "warum": begruendung(d, ziel),
        }

    koepfe = []
    for b in blaetter:
        for n, k in enumerate(b.koepfe):
            if k not in [x["name"] for x in koepfe]:
                koepfe.append({"name": k, "beispiel": b.beispiel(n)})
    return {
        "export_blaetter": export_blaetter,
        "listenblaetter": liste.titel,
        "koepfe": koepfe,
        "spalten": {**(erkannt_erstes or {}), **spalten},
        "regeln": [{**r, "treffer": t, "anzahl": sum(1 for x in t if x["im_jahr"])} for r, t in zip(regeln, treffer_je_regel, strict=True)],
        "zeilen": sorted(zeilen.values(), key=lambda e: (int(e["zeile"].split(":")[0].lstrip("+")),
                                                         e["betreuung"].lower())),
        "unbekannt": [u for _, u in sorted(unbekannt.items())],
        # Treffer für Spalten, die in der Übersicht fehlen (z. B. AB noch nicht angelegt): {Ziel: [Blätter]}
        "ohne_spalte": {z: sorted(b) for z, b in ohne_spalte.items()},
    }


def begruendung(fund, ziel):
    """Ein Satz, warum abgehakt wird: Dokument, Regel, wie das Berichtsjahr zustande kam, weitere Treffer."""
    teile = [f"„{fund['dokument']}“ (Export {fund['blatt']}"
             + (f", gesendet {fund['gesendet']:%d.%m.%Y}" if fund.get("gesendet") else "") + ")",
             f"enthält „{fund['regel']}“ -> {ziel}"]
    if ziel in EINMALIG:
        teile.append("einmal je Mandant, Jahr egal")
    elif fund.get("bis"):
        teile.append(f"Zeitraum bis {fund['bis']:%d.%m.%Y} -> Berichtsjahr {fund['fuer']}")
    elif fund.get("gesendet") and fund.get("monat") and fund["gesendet"].month < fund["monat"]:
        teile.append(f"kein Zeitraum im Namen, gesendet vor Monat RL {fund['monat']:02d} -> Vorjahr {fund['fuer']}")
    elif fund.get("gesendet"):
        teile.append(f"kein Zeitraum im Namen, Versanddatum -> {fund['fuer']}")
    if fund.get("anzahl", 1) > 1:
        teile.append(f"neuester von {fund['anzahl']} Treffern")
    if fund.get("anderes_blatt"):
        teile.append(f"Mandant steht in {fund['anderes_blatt']}, Dokument im Export-Blatt {fund['blatt']}")
    return "; ".join(teile)


def vergleichen(liste: Mandantenliste, ergebnis):
    """Vorschläge gegen das, was schon in der Liste steht (Prüfmaßstab: Jans Handhaken).
    Je Zeile und RL/JB: gleich (Liste hat einen Eintrag, Fund im Jahr), neu (Fund, Zelle leer oder „x“),
    nur_liste (Eintrag in der Liste, kein Fund im Jahr). Leere Zellen ohne Fund zählen nicht."""
    funde = {(e["zeile"], a): e[a] for e in ergebnis["zeilen"] for a in ZIELE if e[a]}
    aus = {"gleich": [], "neu": [], "nur_liste": []}
    for k, name in liste.zeilen.items():
        for a in ZIELE:
            if not liste.hat_spalte(k, a):
                continue
            wert = liste.wert(k, a)
            text = kurzdatum(wert) if isinstance(wert, (date, datetime)) else str(wert or "").strip()
            fund = funde.get((k, a))
            eintrag = {"zeile": k, "blatt": liste.blatt_von[k], "betreuung": name, "art": a, "liste": text,
                       "warum": fund["warum"] if fund else ""}
            if fund and fund["zustand"] == "vorhanden":
                aus["gleich"].append(eintrag)
            elif fund:
                aus["neu"].append(eintrag)
            elif text and text.lower() not in ANGEFANGEN:
                aus["nur_liste"].append(eintrag)
    return aus


def excel_offen(pfad: Path):
    return (pfad.parent / ("~$" + pfad.name)).exists() or (pfad.parent / ("~$" + pfad.name[2:])).exists()


def notiz_fuer(liste: Mandantenliste, schluessel, fund):
    """„Schlussbericht zum 03.05.2026“, wenn das Dokument in NOTIZ_BEI steht, die Liste eine Notizspalte hat und die
    Notiz dort noch nicht steht. Sonst ""."""
    if not liste.hat_notiz(schluessel):
        return ""
    wort = next((w for w in NOTIZ_BEI if vergleichstext(w) in vergleichstext(fund["dokument"])), None)
    if not wort:
        return ""
    text = f"{wort} zum {fund['bis']:%d.%m.%Y}" if fund.get("bis") else f"{wort} vom {fund['datum']:%d.%m.%Y}"
    bisher = "" if str(schluessel).startswith("+") else str(liste.wert(schluessel, "notiz") or "")
    return "" if vergleichstext(text) in vergleichstext(bisher) else text


def eintragen(liste: Mandantenliste, ergebnis, ausgelassen=()):
    """Schreibt neue Häkchen (EINTRAG, ersetzt „angefangen“) in die Datei. Vorher Sicherungskopie. Gibt (anzahl, sicherung) zurück."""
    if excel_offen(liste.pfad):
        raise RuntimeError("Die Mandantenliste ist in Excel geöffnet. Bitte dort schließen.")
    ausgelassen = {tuple(a) for a in ausgelassen}
    anzahl = 0
    for e in ergebnis["zeilen"]:
        arten = [a for a in EINTRAG_REIHENFOLGE
                 if e[a] and e[a]["zustand"] == "neu" and (e["zeile"], a) not in ausgelassen]
        if not arten:
            continue
        zeile = e["zeile"]
        if zeile.startswith("+"):
            b, name = zeile[1:].split(":", 1)
            zeile = liste.anlegen(int(b), name, e.get("anlage"))
        for art in arten:
            f = e[art]
            liste.zelle(zeile, art).value = f["wert"]
            if f.get("notiz"):
                zelle = liste.zelle(zeile, "notiz")
                bisher = str(zelle.value or "").strip()
                datum = f["notiz"].split(" zum ")[-1].split(" vom ")[-1]
                if datum not in bisher:  # gleiches Datum steht schon da (z. B. Schlussbericht und -rechnung)
                    zelle.value = f"{bisher}; {f['notiz']}" if bisher else f["notiz"]
            anzahl += 1
    if not anzahl:
        return 0, None
    return anzahl, speichern(liste)


def speichern(liste: Mandantenliste):
    """Sicherungskopie in „Sicherungen“ neben der Liste, dann speichern. Gibt den Pfad der Sicherung zurück."""
    ordner = liste.pfad.parent / "Sicherungen"
    ordner.mkdir(exist_ok=True)
    sicherung = ordner / f"{liste.pfad.stem}_{datetime.now():%Y-%m-%d_%H%M%S}{liste.pfad.suffix}"
    shutil.copy2(liste.pfad, sicherung)
    liste.wb.save(liste.pfad)
    return sicherung


def aufnehmen(liste: Mandantenliste, namen):
    """Mandanten ohne Dokument in die Übersicht aufnehmen (z. B. aus mandanten.csv). namen: {Name: Blattindex}.
    Wer schon drinsteht, wird übersprungen. Gibt ([angelegte Namen], Sicherung) zurück."""
    if excel_offen(liste.pfad):
        raise RuntimeError("Die Mandantenliste ist in Excel geöffnet. Bitte dort schließen.")
    neu = []
    for name, b in namen.items():
        if not isinstance(b, int) or not 0 <= b < len(liste.blaetter) or liste.index.finden(name):
            continue
        k = liste.anlegen(b, name)
        liste.index = MandantenIndex({n: z for z, n in liste.zeilen.items()})
        neu.append((name, liste.blatt_von[k]))
    return neu, (speichern(liste) if neu else None)


# ------------------------------------------------------ Abgleich mit dem Scan-Assistenten
MANDANTEN_KOEPFE = {"nachname": ["nachname", "name"], "vorname": ["vorname"],
                    "geburtsdatum": ["geburtsdatum", "geboren", "geb"], "betreuer": ["betreuer", "betreuerin"],
                    "aktenzeichen": ["aktenzeichen", "az"]}


def mandanten_lesen(inhalt: bytes, dateiname="mandanten.csv"):
    """mandanten.csv des Scan-Assistenten -> [{nachname, vorname, geburtsdatum, betreuer, aktenzeichen, name}]."""
    blaetter = tabellen_lesen(inhalt, dateiname)
    zeilen = blaetter[0][1] if blaetter else []
    if not zeilen:
        return []
    kopf = [vergleichstext(k) for k in zeilen[0]]
    spalte = {}
    for rolle, namen in MANDANTEN_KOEPFE.items():
        spalte[rolle] = next((kopf.index(n) for n in namen if n in kopf), None)
    if spalte["nachname"] is None:
        raise ValueError(f"In {dateiname} fehlt die Spalte nachname (Kopf: {', '.join(zeilen[0])}).")
    aus = []
    for z in zeilen[1:]:
        def feld(rolle, z=z):
            i = spalte[rolle]
            return str(z[i]).strip() if i is not None and i < len(z) and z[i] is not None else ""
        if not feld("nachname"):
            continue
        e = {r: feld(r) for r in MANDANTEN_KOEPFE}
        e["name"] = " ".join(x for x in (e["nachname"], e["vorname"], e["geburtsdatum"]) if x)
        aus.append(e)
    return aus


def mandanten_abgleichen(liste: Mandantenliste, mandanten, exporte=(), jahr=None):
    """Übersicht gegen mandanten.csv. Liefert
    nur_uebersicht: steht in der Übersicht, fehlt im Scan-Assistenten (dort nachtragen),
    nur_scan: steht im Scan-Assistenten, fehlt in der Übersicht; mit letztem Dokument aus dem Export, Hinweis
              (verstorben, Schlussbericht, kein Dokument) und „empfohlen“ (Dokument im gewählten Jahr, kein Hinweis),
    anderes_blatt: Mandant steht in einem anderen Blatt als die übrigen Mandanten seines Betreuers,
    betreuer_blatt: {Betreuer: Blatt}, das Blatt mit den meisten seiner Mandanten (Vorschlag für Neue)."""
    exporte = exporte if isinstance(exporte, (list, tuple)) else [exporte]
    gefunden, zaehler = {}, {}
    for m in mandanten:
        k = liste.index.finden(m["name"])
        m["zeile"] = k
        if k:
            gefunden.setdefault(k, m)
            z = zaehler.setdefault(m["betreuer"], {})
            z[liste.blatt_von[k]] = z.get(liste.blatt_von[k], 0) + 1
    betreuer_blatt = {b: max(z, key=z.get) for b, z in zaehler.items() if b}

    # letztes Dokument je Person aus den Exporten (Name ohne Datum zählt nicht)
    letzte = {}
    for blatt in [b for e in exporte for b in e.blaetter]:
        sp = blatt.spalten_erkennen(liste.index)
        i = {k: blatt.index_von(v) for k, v in sp.items()}
        if i.get("mandant") is None:
            continue
        for z in blatt.daten:
            text = z[i["mandant"]]
            schluessel = person_schluessel(text)
            if not schluessel[1]:
                continue
            datum = (als_datum(z[i["datum"]]) if i.get("datum") is not None else None) or \
                    (als_datum(z[i["datum2"]]) if i.get("datum2") is not None else None)
            dok = str(z[i["dokument"]] or "").strip() if i.get("dokument") is not None else ""
            alt = letzte.get(schluessel)
            if alt is None or (datum and (alt["datum"] is None or datum > alt["datum"])):
                letzte[schluessel] = {"datum": datum, "dokument": dok, "tod": verstorben(text) or (alt or {}).get("tod"),
                                      "ende": False}
            if verstorben(text):
                letzte[schluessel]["tod"] = verstorben(text)
            if any(enthaelt(dok, vergleichstext(w)) for w in NOTIZ_BEI):
                letzte[schluessel]["ende"] = True

    nur_scan = []
    for m in mandanten:
        if m["zeile"]:
            continue
        dok = letzte.get(person_schluessel(m["name"]))
        if dok and dok["tod"]:
            hinweis = f"verstorben am {dok['tod']:%d.%m.%Y}"
        elif dok and dok["ende"]:
            hinweis = "Schlussbericht/Schlussrechnung: Betreuung beendet"
        elif not dok:
            hinweis = "kein Dokument im Export"
        else:
            hinweis = ""
        aktuell = bool(dok and dok["datum"] and (jahr is None or dok["datum"].year >= jahr))
        nur_scan.append({**{k: m[k] for k in ("name", "betreuer", "aktenzeichen")},
                         "blatt": betreuer_blatt.get(m["betreuer"]),
                         "blatt_index": liste.titel.index(betreuer_blatt[m["betreuer"]])
                         if m["betreuer"] in betreuer_blatt else None,
                         "letztes_dokument": dok["dokument"] if dok else "",
                         "letztes_datum": kurzdatum(dok["datum"]) if dok and dok["datum"] else "",
                         "hinweis": hinweis, "empfohlen": not hinweis and aktuell})
    nur_uebersicht = [{"zeile": k, "blatt": liste.blatt_von[k], "betreuung": n}
                      for k, n in liste.zeilen.items() if k not in gefunden]
    anderes_blatt = [{"zeile": k, "betreuung": liste.zeilen[k], "blatt": liste.blatt_von[k], "betreuer": m["betreuer"],
                      "blatt_des_betreuers": betreuer_blatt[m["betreuer"]]}
                     for k, m in gefunden.items()
                     if m["betreuer"] in betreuer_blatt and betreuer_blatt[m["betreuer"]] != liste.blatt_von[k]]
    return {"betreuer_blatt": betreuer_blatt, "nur_uebersicht": nur_uebersicht,
            "nur_scan": sorted(nur_scan, key=lambda x: (not x["empfohlen"], x["hinweis"], x["name"].lower())),
            "anderes_blatt": anderes_blatt,
            "anzahl": {"scan": len(mandanten), "uebersicht": len(liste.zeilen), "gemeinsam": len(gefunden)}}
