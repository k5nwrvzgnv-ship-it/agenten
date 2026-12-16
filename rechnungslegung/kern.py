"""Kernlogik: Butler-Export lesen, Spalten erkennen, Mandantenliste abhaken."""

import csv
import io
import re
import shutil
import unicodedata
from datetime import date, datetime
from pathlib import Path

import openpyxl

# ---------------------------------------------------------------- EINSTELLUNGEN
# Sorte: Kürzel -> (Name, Zielspalte in der Mandantenliste, Muster im Dokumentnamen). Reihenfolge = Anzeige.
SORTEN = {
    "JB": ("Jahresbericht", "JB", [r"jahresbericht"]),
    "AB": ("Anfangsbericht", "JB", [r"anfangsbericht"]),
    "SB": ("Schlussbericht", "JB", [r"schlussbericht"]),
    "RL": ("Rechnungslegung", "RL", [r"rechnungslegung"]),
    "SR": ("Schlussrechnung", "RL", [r"schlussrechnung"]),
    "VV": ("Vermögensverzeichnis", "RL", [r"verm[öo]gensverzeichnis"]),
}
STATUS_ERLEDIGT = ["versendet", "zugegangen", "verschickt", "gesendet"]
STATUS_ENTWURF = ["entwurf"]
STATUS_WOERTER = STATUS_ERLEDIGT + STATUS_ENTWURF + ["aktiv", "erledigt", "offen", "archiv"]
# Kopf-Stichwörter, die bei gleich guten Spalten den Ausschlag geben
KOPF_HINWEISE = {
    "mandant": ["für", "fuer", "betreuung", "mandant", "betroffen", "klient"],
    "dokument": ["name", "titel", "betreff", "dokument", "bezeichnung", "dateiname"],
    "status": ["status", "zustand"],
    "versand": ["gesendet", "versand", "versendet", "briefdatum", "datum"],
}
ZIEL_SPALTEN = {"betreuung": ["betreuung"], "RL": ["rl"], "JB": ["jb"]}
# ------------------------------------------------------------------------------

DATUM_RE = r"(\d{1,2}\.\d{1,2}\.\d{2,4})"
# Berichtsjahr aus dem Namen: Ende des Zeitraums ("bis 10.07.2026"), sonst Stichtag ("zum 01.03.2026")
BEZUG_RE = [re.compile(r"bis\s+" + DATUM_RE, re.I), re.compile(r"(?:zum|per|stichtag)\s+" + DATUM_RE, re.I)]


def norm(text):
    return re.sub(r"\s+", " ", str(text or "")).strip().lower()


def ohne_akzente(text):
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))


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


def person_schluessel(text):
    """'Tiegel  Holger 18.04.1967' -> (frozenset({'tiegel','holger'}), date(1967,4,18))"""
    t = ohne_akzente(norm(text))
    geb = als_datum(t)
    woerter = frozenset(w for w in re.findall(r"[a-zß]+", re.sub(DATUM_RE, " ", t)) if len(w) > 1)
    return woerter, geb


def sorte_von(text):
    for kuerzel, (_, _, muster) in SORTEN.items():
        if any(re.search(m, str(text or ""), re.I) for m in muster):
            return kuerzel
    return None


def art_von(text):
    """Zielspalte (RL oder JB) eines Dokumentnamens, sonst None."""
    s = sorte_von(text)
    return SORTEN[s][1] if s else None


# ----------------------------------------------------------------- Export lesen
def tabelle_lesen(inhalt: bytes, dateiname: str):
    """Liefert alle Zeilen als Listen (CSV, XLSX, XLS)."""
    endung = Path(dateiname).suffix.lower()
    if endung in (".xlsx", ".xlsm"):
        wb = openpyxl.load_workbook(io.BytesIO(inhalt), data_only=True, read_only=True)
        beste = []
        for ws in wb.worksheets:
            zeilen = [list(z) for z in ws.iter_rows(values_only=True)]
            if sum(1 for z in zeilen for v in z if art_von(v)) > sum(1 for z in beste for v in z if art_von(v)):
                beste = zeilen
        return beste or [list(z) for z in wb.worksheets[0].iter_rows(values_only=True)]
    if endung == ".xls":
        import xlrd  # nur für alte Excel-Dateien nötig
        ws = xlrd.open_workbook(file_contents=inhalt).sheet_by_index(0)
        return [ws.row_values(i) for i in range(ws.nrows)]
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
    return list(csv.reader(io.StringIO(text), delimiter=trenner))


def kopfzeile_finden(zeilen):
    """Die Kopfzeile ist die letzte Zeile vor dem ersten Dokument-Treffer mit mehreren Textzellen."""
    erste_daten = next((i for i, z in enumerate(zeilen) if any(art_von(v) for v in z)), 0)
    for i in range(erste_daten - 1, -1, -1):
        texte = [v for v in zeilen[i] if isinstance(v, str) and v.strip()]
        if len(texte) >= 2 and not any(art_von(v) for v in zeilen[i]):
            return i
    return -1  # keine Kopfzeile


class Export:
    def __init__(self, inhalt: bytes, dateiname: str):
        self.dateiname = dateiname
        zeilen = tabelle_lesen(inhalt, dateiname)
        k = kopfzeile_finden(zeilen)
        breite = max((len(z) for z in zeilen), default=0)
        kopf = zeilen[k] if k >= 0 else []
        self.koepfe = [str(kopf[i]).strip() if i < len(kopf) and kopf[i] not in (None, "") else f"Spalte {i + 1}"
                       for i in range(breite)]
        self.daten = [z + [None] * (breite - len(z)) for z in zeilen[k + 1:] if any(v not in (None, "") for v in z)]

    def beispiel(self, i):
        for z in self.daten:
            if z[i] not in (None, ""):
                v = z[i]
                return v.strftime("%d.%m.%y") if isinstance(v, (date, datetime)) else str(v)[:40]
        return ""

    def spalten_erkennen(self, mandanten_index):
        n = len(self.koepfe)

        def kopf_bonus(i, rolle):
            k = norm(self.koepfe[i])
            for rang, w in enumerate(KOPF_HINWEISE[rolle]):
                if k == w:
                    return 0.5 - rang * 0.01
                if w in k:
                    return 0.25 - rang * 0.01
            return 0

        def anteil(i, test):
            werte = [z[i] for z in self.daten if z[i] not in (None, "")]
            return sum(1 for v in werte if test(v)) / max(len(self.daten), 1)

        def beste(rolle, test, ausser=()):
            punkte = [(anteil(i, test) + kopf_bonus(i, rolle), -i) for i in range(n) if i not in ausser]
            if not punkte:
                return None
            p, i = max(punkte)
            return -i if p >= 0.2 else None

        dokument = beste("dokument", art_von)
        mandant = beste("mandant", lambda v: mandanten_index.finden(v) is not None, {dokument})
        if mandant is None:  # niemand aus der Liste dabei: dann Spalte mit "Name Vorname Geburtsdatum"
            mandant = beste("mandant", lambda v: als_datum(v) is not None and not art_von(v)
                            and len(person_schluessel(v)[0]) >= 2, {dokument})
        status = beste("status", lambda v: any(w in norm(v) for w in STATUS_WOERTER), {mandant, dokument})

        def ist_datum(v):
            return als_datum(v) is not None and not re.search(r"[a-z]{3}", norm(v))
        belegt = {mandant, dokument, status}
        # Versanddatum: Spalte "gesendet am" o. ä. bevorzugt, Briefdatum als Ersatz je Zeile
        versand = next((i for i in range(n) if i not in belegt and re.search(r"gesendet|versand|versendet", norm(self.koepfe[i]))
                        and anteil(i, ist_datum) > 0), None)
        ersatz = beste("versand", ist_datum, belegt | {versand})
        if versand is None:
            versand, ersatz = ersatz, None
        return {"mandant": mandant, "dokument": dokument, "status": status, "versand": versand, "versand2": ersatz}

    def dokumente(self, sp, sorten=None):
        docs = []
        for z in self.daten:
            name = str(z[sp["dokument"]] or "").strip() if sp.get("dokument") is not None else ""
            sorte = sorte_von(name)
            if not sorte or (sorten is not None and sorte not in sorten):
                continue
            status = norm(z[sp["status"]]) if sp.get("status") is not None else ""
            versand = next((als_datum(z[sp[k]]) for k in ("versand", "versand2")
                            if sp.get(k) is not None and als_datum(z[sp[k]])), None)
            treffer = next((m for regel in BEZUG_RE if (m := regel.search(name))), None)
            ende = als_datum(treffer.group(1)) if treffer else None
            bezug = ende or versand
            docs.append({
                "name": name,
                "sorte": sorte,
                "export": self.dateiname,
                "mandant": str(z[sp["mandant"]] or "").strip() if sp.get("mandant") is not None else "",
                "art": SORTEN[sorte][1],
                "status": status,
                "erledigt": sp.get("status") is None or any(s in status for s in STATUS_ERLEDIGT),
                "entwurf": any(s in status for s in STATUS_ENTWURF),
                "versand": versand,
                "jahr": bezug.year if bezug else None,
            })
        return docs


# -------------------------------------------------------------- Mandantenliste
class MandantenIndex:
    def __init__(self, namen_zu_zeile):
        self.voll = {}
        self.ohne_datum = {}
        for name, zeile in namen_zu_zeile.items():
            woerter, geb = person_schluessel(name)
            self.voll[(woerter, geb)] = zeile
            self.ohne_datum.setdefault(woerter, []).append(zeile)

    def finden(self, text):
        woerter, geb = person_schluessel(text)
        if not woerter:
            return None
        if (woerter, geb) in self.voll:
            return self.voll[(woerter, geb)]
        if geb is None and len(self.ohne_datum.get(woerter, [])) == 1:
            return self.ohne_datum[woerter][0]
        return None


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
        for b, (ws, kopf, sp) in enumerate(self.blaetter):
            for r in range(kopf + 1, ws.max_row + 1):
                v = ws.cell(r, sp["betreuung"] + 1).value
                if norm(v):
                    self.zeilen[f"{b}:{r}"] = str(v).strip()
                    self.blatt_von[f"{b}:{r}"] = ws.title
        self.index = MandantenIndex({n: k for k, n in self.zeilen.items()})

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
                    gefunden.append((ws, zeile[0].row, sp))
                    break
        return gefunden

    def zelle(self, schluessel, art):
        b, r = (int(x) for x in str(schluessel).split(":"))
        ws, _, sp = self.blaetter[b]
        return ws.cell(r, sp[art] + 1)

    def wert(self, schluessel, art):
        return self.zelle(schluessel, art).value


# -------------------------------------------------------------------- Abgleich
def abgleichen(exporte, liste: Mandantenliste, jahr: int, spalten=None, sorten=None):
    """exporte: ein Export oder eine Liste (z. B. TC und CC). spalten (von Hand) gilt für alle, sonst je Export erkannt."""
    exporte = exporte if isinstance(exporte, (list, tuple)) else [exporte]
    docs, sp = [], None
    for export in exporte:
        s = spalten or export.spalten_erkennen(liste.index)
        sp = sp or s
        docs += export.dokumente(s, sorten)
    export = exporte[0]
    erledigt, entwuerfe, unbekannt, uebersprungen = {}, [], {}, []
    for d in docs:
        zeile = liste.index.finden(d["mandant"])
        if zeile is None:
            if d["erledigt"] and d["jahr"] == jahr:
                unbekannt.setdefault(d["mandant"] or "(ohne Namen)", []).append(d["name"])
            continue
        if d["jahr"] != jahr:
            uebersprungen.append({"mandant": liste.zeilen[zeile], "dokument": d["name"],
                                  "grund": f"Jahr {d['jahr']}" if d["jahr"] else "ohne Datum"})
            continue
        if not d["erledigt"] and not d["entwurf"]:
            uebersprungen.append({"mandant": liste.zeilen[zeile], "dokument": d["name"],
                                  "grund": d["status"] or "ohne Status"})
        if d["erledigt"]:
            alt = erledigt.get((zeile, d["art"]))
            if not alt or (d["versand"] or date.min) > (alt["versand"] or date.min):
                erledigt[(zeile, d["art"])] = d
        elif d["entwurf"]:
            entwuerfe.append((zeile, d))

    zeilen = {}

    def eintrag(z):
        return zeilen.setdefault(z, {"zeile": z, "betreuung": liste.zeilen[z], "blatt": liste.blatt_von[z],
                                     "RL": None, "JB": None})

    for (z, art), d in erledigt.items():
        bisher = liste.wert(z, art)
        if isinstance(bisher, (datetime, date)):
            bisher = bisher.strftime("%d.%m.%y")
        eintrag(z)[art] = {
            "zustand": "vorhanden" if bisher not in (None, "") else "neu",
            "wert": str(bisher) if bisher not in (None, "") else (d["versand"].strftime("%d.%m.%y") if d["versand"] else "x"),
            "dokument": d["name"],
            "sorte": d["sorte"],
            "jahr": d["jahr"],
        }
    for z, d in entwuerfe:
        e = eintrag(z)
        if e[d["art"]] is None:
            e[d["art"]] = {"zustand": "entwurf", "wert": "", "dokument": d["name"], "sorte": d["sorte"], "jahr": d["jahr"]}
        elif e[d["art"]]["zustand"] == "neu":
            e[d["art"]]["pruefen"] = f"Entwurf: {d['name']}"

    return {
        "spalten": sp,
        "koepfe": [{"name": k, "beispiel": export.beispiel(i)} for i, k in enumerate(export.koepfe)],
        "zeilen": sorted(zeilen.values(), key=lambda e: (int(e["zeile"].split(":")[0]), e["betreuung"].lower())),
        "blaetter": [ws.title for ws, _, _ in liste.blaetter],
        "sorten": [{"kuerzel": k, "name": n} for k, (n, _, _) in SORTEN.items()],
        "unbekannt": [{"mandant": m, "dokumente": ds} for m, ds in sorted(unbekannt.items())],
        "uebersprungen": sorted(uebersprungen, key=lambda u: u["mandant"].lower()),
        "anzahl_dokumente": len(docs),
    }


def excel_offen(pfad: Path):
    return (pfad.parent / ("~$" + pfad.name)).exists() or (pfad.parent / ("~$" + pfad.name[2:])).exists()


def eintragen(liste: Mandantenliste, ergebnis, ausgelassen=()):
    """Schreibt neue Häkchen in die Datei. Vorher Sicherungskopie. Gibt (anzahl, sicherung) zurück."""
    if excel_offen(liste.pfad):
        raise RuntimeError("Die Mandantenliste ist in Excel geöffnet. Bitte dort schließen.")
    ausgelassen = {tuple(a) for a in ausgelassen}
    anzahl = 0
    for e in ergebnis["zeilen"]:
        for art in ("RL", "JB"):
            f = e[art]
            if not f or f["zustand"] != "neu" or (e["zeile"], art) in ausgelassen:
                continue
            zelle = liste.zelle(e["zeile"], art)
            d = als_datum(f["wert"])
            zelle.value = d if d else f["wert"]
            if d:
                zelle.number_format = "DD.MM.YY"
            anzahl += 1
    if not anzahl:
        return 0, None
    ordner = liste.pfad.parent / "Sicherungen"
    ordner.mkdir(exist_ok=True)
    sicherung = ordner / f"{liste.pfad.stem}_{datetime.now():%Y-%m-%d_%H%M%S}{liste.pfad.suffix}"
    shutil.copy2(liste.pfad, sicherung)
    liste.wb.save(liste.pfad)
    return anzahl, sicherung
