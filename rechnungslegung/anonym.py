"""Anonymisierte Kopien von Butler-Export und Mandantenliste, damit an echten Aufbauten ohne echte Namen gearbeitet
werden kann. Jedes groß geschriebene Wort, das kein bekanntes Fachwort ist, wird durch ein festes Kunstwort ersetzt
(gleiches Wort -> gleiches Kunstwort, in beiden Dateien). So passen Export und Liste weiter zusammen.
Geburtsdaten (Jahr vor 2000) bekommen Tag und Monat aus dem Zufall, das Jahr bleibt. Lange Ziffernfolgen (Telefon,
Konto, Aktenzeichen) werden zu Nullen. Kopfzeilen, Blattnamen, Dokumentarten, Daten ab 2000, Status und Haken bleiben.
Der Schlüssel ist bei jedem Lauf neu und wird nicht gespeichert: rückwärts geht es nicht."""

import csv
import hmac
import io
import re
import secrets
from datetime import date, datetime
from pathlib import Path

import openpyxl

import kern

# Fachwörter, die stehen bleiben (klein geschrieben, ohne Akzente verglichen). Kopfzeilen bleiben ohnehin.
FACHWOERTER = """
jahresbericht rechnungslegung buchungslisten buchungsliste vermoegensverzeichnis vermoegensverzeichnisse anfangsbericht
schlussbericht schlussrechnung bericht berichte rechnung abrechnung zwischenrechnung amtsgericht betreuungsgericht
gericht nachlassgericht entwurf versendet zugegangen verschickt gesendet erledigt offen aktiv archiv archiviert heim
pflegeheim wohnung eigene wohngruppe einrichtung betreuung betreuer betreuerin betreute betreuter uebersicht stand
notiz monat vollmacht bank sparkasse volksbank konto antrag bescheid schreiben anlage anlagen mitteilung brief
beschluss verfuegung genehmigung pdf docx doc xlsx xls csv butler buero tabelle blatt export liste summe gesamt
januar februar maerz april mai juni juli august september oktober november dezember jan feb mar apr jun jul aug sep
sept okt nov dez rente rentenversicherung krankenkasse pflegekasse grundsicherung sozialamt jobcenter wohngeld
heimkosten taschengeld barbetrag vermoegen girokonto sparbuch depot mitte nord sued ost west ende beginn verstorben
tod sterbefall aufhebung abgabe frist erinnerung mahnung tel telefon fax mobil nr az aktenzeichen herr frau mandant mandanten mandantenliste kopie neu alt
""".split()
for _r, _ in kern.STANDARD_REGELN:
    FACHWOERTER += kern.vergleichstext(_r).split()
FACHWOERTER = set(FACHWOERTER) | {kern.ohne_akzente(w) for w in kern.STATUS_WOERTER}
# Liste oben mit ae/oe/ue geschrieben, verglichen wird ohne Akzente („Übersicht“ -> „ubersicht“)
FACHWOERTER |= {w.replace("ae", "a").replace("oe", "o").replace("ue", "u") for w in FACHWOERTER}

MAIL_RE = re.compile(r"[\w.+!-]+@[\w-]+(?:\.[\w-]+)*")  # auch abgeschnittene Adressen ohne Endung
SILBEN_A = "b d f g k l m n p r s t v w z".split()
SILBEN_V = "a e i o u".split()


class Anonymisierer:
    def __init__(self, schluessel: bytes | None = None):
        self.schluessel = schluessel or secrets.token_bytes(16)
        self.woerter, self.vergeben = {}, set()

    def _zahl(self, text):
        return int.from_bytes(hmac.new(self.schluessel, text.encode(), "sha256").digest()[:8], "big")

    def kunstwort(self, wort):
        k = kern.ohne_akzente(wort.lower())
        if k not in self.woerter:
            n, zusatz = self._zahl(k), 0
            while True:
                m, teile = n + zusatz, []
                for _ in range(3):
                    teile.append(SILBEN_A[m % len(SILBEN_A)] + SILBEN_V[(m // 15) % len(SILBEN_V)])
                    m //= 75
                neu = "".join(teile).capitalize()
                if neu not in self.vergeben and kern.ohne_akzente(neu.lower()) not in FACHWOERTER:
                    break
                zusatz += 1
            self.vergeben.add(neu)
            self.woerter[k] = neu
        return self.woerter[k]

    def datum(self, d: date):
        if d.year >= 2000:
            return d
        n = self._zahl(d.isoformat())
        return date(d.year, 1 + n % 12, 1 + (n // 12) % 28)

    def text(self, wert):
        if wert is None or isinstance(wert, bool | int | float):
            return wert
        if isinstance(wert, datetime):
            d = self.datum(wert.date())
            return wert if d == wert.date() else datetime(d.year, d.month, d.day)
        if isinstance(wert, date):
            return self.datum(wert)
        t = str(wert)
        if t.startswith("="):  # Formel bleibt
            return t

        def datum_ersetzen(m):
            d = kern.als_datum(m.group(1))
            if not d or d.year >= 2000:
                return m.group(1)
            neu = self.datum(d)
            jahr = m.group(1).split(".")[-1]
            return f"{neu.day:02d}.{neu.month:02d}.{jahr}"

        t = re.sub(kern.DATUM_RE, datum_ersetzen, t)
        # Mail-Adressen enthalten Namen oft klein geschrieben: ganz ersetzen, gleiche Adresse -> gleiche Kunstadresse
        t = MAIL_RE.sub(lambda m: self.kunstwort(m.group().lower()).lower() + "@beispiel.invalid", t)
        t = re.sub(r"(?i)\b(?:https?://|www\.)\S+", "www.beispiel.invalid", t)
        t = re.sub(r"(?<![\d.])\d{5,}(?![\d.])", lambda m: "0" * len(m.group()), t)

        def wort_ersetzen(m):
            w = m.group()
            if not w[0].isupper() or (w.isupper() and len(w) <= 4):  # klein (vom, bis) oder Kürzel (TC, AG, RL)
                return w
            if kern.ohne_akzente(w.lower()) in FACHWOERTER:
                return w
            return self.kunstwort(w)

        return re.sub(r"[A-Za-zÄÖÜäöüßÀ-ÿ]+", wort_ersetzen, t)


def export_anonym(export: "kern.Export", an: Anonymisierer) -> bytes:
    """Alle Blätter des Exports als xlsx, Kopfzeile unverändert, alles andere anonym."""
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    for name, zeilen in export.roh:
        ws = wb.create_sheet(name[:31])
        kopf = kern.kopfzeile_finden(zeilen)
        for i, z in enumerate(zeilen):
            ws.append(list(z) if i == kopf else [an.text(v) for v in z])
    puffer = io.BytesIO()
    wb.save(puffer)
    return puffer.getvalue()


def liste_anonym(pfad: Path, an: Anonymisierer) -> bytes:
    """Mandantenliste mit Format und Formeln, Kopfzeilen der Blätter unverändert, alle anderen Texte anonym."""
    pfad = Path(pfad)
    wb = openpyxl.load_workbook(pfad, keep_vba=pfad.suffix.lower() == ".xlsm")
    koepfe = {ws.title: kopf for ws, kopf, _ in kern.Mandantenliste(pfad).blaetter}
    for ws in wb.worksheets:
        for zeile in ws.iter_rows():
            for c in zeile:
                if c.row == koepfe.get(ws.title) or c.value is None or type(c).__name__ == "MergedCell":
                    continue
                c.value = an.text(c.value)
        for kommentar_zelle in [c for z in ws.iter_rows() for c in z if getattr(c, "comment", None)]:
            kommentar_zelle.comment = None
    puffer = io.BytesIO()
    wb.save(puffer)
    return puffer.getvalue()


def csv_anonym(inhalt: bytes, an: Anonymisierer) -> bytes:
    """CSV (z. B. mandanten.csv des Scan-Assistenten): erste Zeile (Kopf) bleibt, alles andere anonym.
    Kodierung (auch BOM), Trennzeichen und Zeilenende bleiben wie vorgefunden."""
    for kodierung in ("utf-8-sig" if inhalt.startswith(b"\xef\xbb\xbf") else "utf-8", "cp1252", "latin-1"):
        try:
            text = inhalt.decode(kodierung)
            break
        except UnicodeDecodeError:
            continue
    trenner = max(";,\t|", key=lambda t: text.splitlines()[0].count(t) if text else 0)
    zeilenende = "\r\n" if "\r\n" in text else "\n"
    zeilen = list(csv.reader(io.StringIO(text), delimiter=trenner))
    puffer = io.StringIO(newline="")
    schreiber = csv.writer(puffer, delimiter=trenner, lineterminator=zeilenende)
    for i, z in enumerate(zeilen):
        schreiber.writerow(z if i == 0 else [an.text(v) if v else v for v in z])
    return puffer.getvalue().encode(kodierung)


def speichern(exporte, liste_pfad: Path, ordner: Path, weitere=(), an=None):
    """Schreibt „<Name> anonym.xlsx“ für Liste und jeden Export in ordner, weitere CSV-Dateien als
    „<Name> anonym.csv“. Gibt die Pfade zurück."""
    an = an or Anonymisierer()
    ordner.mkdir(parents=True, exist_ok=True)
    pfade = []
    ziel = ordner / f"{an.text(Path(liste_pfad).stem)} anonym{Path(liste_pfad).suffix}"
    ziel.write_bytes(liste_anonym(liste_pfad, an))
    pfade.append(ziel)
    for e in exporte:
        ziel = ordner / f"{an.text(Path(e.dateiname).stem)} anonym.xlsx"
        ziel.write_bytes(export_anonym(e, an))
        pfade.append(ziel)
    for p in weitere:
        p = Path(p)
        ziel = ordner / f"{an.text(p.stem)} anonym{p.suffix}"
        ziel.write_bytes(csv_anonym(p.read_bytes(), an))
        pfade.append(ziel)
    return pfade


def main(argv=None):
    """python anonym.py --liste L.xlsx --export TC.xlsx --export CC.xlsx --csv mandanten.csv --ziel Ordner"""
    import argparse
    p = argparse.ArgumentParser(prog="anonym", description="Anonymisierte Kopien für die Fehlersuche")
    p.add_argument("--liste", required=True)
    p.add_argument("--export", action="append", default=[])
    p.add_argument("--csv", action="append", default=[])
    p.add_argument("--ziel", required=True)
    args = p.parse_args(argv)
    exporte = [kern.Export(Path(e).read_bytes(), Path(e).name) for e in args.export]
    for pfad in speichern(exporte, Path(args.liste), Path(args.ziel), args.csv):
        print(pfad)


if __name__ == "__main__":
    main()
