"""Tests für kern.py: Spaltenerkennung, Abgleich, Eintragen mit Sicherung. Alle Namen sind erfunden."""

import csv
import io
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

import openpyxl

import kern

KOPF = ["Name", "Dateiname", "Von", "An", "Für", "Status", "Gültig Ab", "Briefdatum", "gesendet am"]
DOKUMENTE = [
    # Name, Für, Status, Briefdatum, gesendet am
    ("anbei: Jahresbericht vom 11.07.2025 bis 10.07.2026", "Muster Anna 01.02.1960", "zugegangen; aktiv", "13.12.26", ""),
    ("Jahresbericht vom 11.07.2025 bis 10.07.2026", "Muster Anna 01.02.1960", "versendet; aktiv", "13.12.26", ""),
    ("Rechnungslegung mit Buchungslisten vom 11.07.2025 bis 10.07.2026", "Muster Anna 01.02.1960",
     "versendet; aktiv", "26.11.26", ""),
    ("Jahresbericht vom 18.07.2025 bis 17.07.2026", "Beispiel René 03.04.1970", "zugegangen; aktiv", "13.12.26", "13.12.26"),
    ("anbei: Jahresbericht vom 15.09.2025 bis 14.09.2026", "Probe Karl 05.06.1945", "zugegangen; aktiv", "10.12.26", ""),
    ("Jahresbericht vom 15.09.2025 bis 14.09.2026", "Probe Karl 05.06.1945", "Entwurf; aktiv", "10.12.26", ""),
    ("Rechnungslegung vom 15.09.2025 bis 14.09.2026", "Probe Karl 05.06.1945", "versendet; aktiv", "09.12.26", "10.12.26"),
    ("Jahresbericht vom 01.01.2024 bis 31.12.2024", "Test Erna 07.08.1938", "versendet; aktiv", "10.02.25", "10.02.25"),
    ("Rechnungslegung vom 01.01.2026 bis 30.06.2026", "Fremd Max 01.01.1950", "versendet; aktiv", "10.07.26", ""),
    ("Vollmacht Bank", "Muster Anna 01.02.1960", "versendet; aktiv", "01.12.26", ""),
]


def export_zeilen():
    return [KOPF] + [[n, n + ".pdf", "Büro", "Amtsgericht", f, s, b, b, g] for n, f, s, b, g in DOKUMENTE]


def als_xlsx(zeilen):
    wb = openpyxl.Workbook()
    for z in zeilen:
        wb.active.append(z)
    puffer = io.BytesIO()
    wb.save(puffer)
    return puffer.getvalue()


def als_csv(zeilen, trenner=";", kodierung="utf-8"):
    puffer = io.StringIO()
    csv.writer(puffer, delimiter=trenner).writerows(zeilen)
    return puffer.getvalue().encode(kodierung)


class Grundlage(unittest.TestCase):
    def setUp(self):
        self.ordner = Path(tempfile.mkdtemp())
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append(["Betreuung", "Monat RL", "Wohnform", "TG", "SV-Erkl.", "RL", "JB", "Amtsgericht", "Notiz"])
        ws.append(["Test Erna 07.08.1938", "01", "Heim/TG", None, None, None, None, None, "1. RL/JB ab 26.01.27"])
        ws.append(["Probe Karl 05.06.1945", "09"])
        ws.append(["Beispiel René 03.04.1970", "07", None, None, None, None, "x"])
        ws.append(["Muster  Anna 01.02.1960", "07"])
        self.pfad = self.ordner / "Mandantenliste.xlsx"
        wb.save(self.pfad)

    def ergebnis(self, inhalt, name, jahr=2026):
        liste = kern.Mandantenliste(self.pfad)
        return liste, kern.abgleichen(kern.Export(inhalt, name), liste, jahr)

    @staticmethod
    def kurz(ergebnis):
        return {z["betreuung"].split()[0]: {a: (z[a]["zustand"], z[a]["wert"]) if z[a] else None for a in ("RL", "JB")}
                for z in ergebnis["zeilen"]}


class TestErkennung(Grundlage):
    ERWARTET = {
        "Muster": {"RL": ("neu", "26.11.26"), "JB": ("neu", "13.12.26")},
        "Beispiel": {"RL": None, "JB": ("vorhanden", "x")},
        "Probe": {"RL": ("neu", "10.12.26"), "JB": ("neu", "10.12.26")},
    }

    def test_xlsx_mit_kopf(self):
        _, e = self.ergebnis(als_xlsx(export_zeilen()), "export.xlsx")
        self.assertEqual(self.kurz(e), self.ERWARTET)

    def test_csv_semikolon_cp1252(self):
        _, e = self.ergebnis(als_csv(export_zeilen(), ";", "cp1252"), "export.csv")
        self.assertEqual(self.kurz(e), self.ERWARTET)

    def test_csv_komma_andere_koepfe_titelzeilen_ohne_akzent(self):
        zeilen = [["Butler Export 16.12.2026"], [], ["Betreff", "Betroffener", "Zustand", "Versand"]]
        zeilen += [[n, f.replace("René", "Rene"), s, g or b] for n, f, s, b, g in DOKUMENTE]
        _, e = self.ergebnis(als_csv(zeilen, ","), "export.csv")
        self.assertEqual(self.kurz(e), self.ERWARTET)

    def test_ohne_kopfzeile_spalten_vertauscht(self):
        zeilen = [[s, g or b, n, "x", f] for n, f, s, b, g in DOKUMENTE]
        _, e = self.ergebnis(als_csv(zeilen), "export.csv")
        self.assertEqual(self.kurz(e), self.ERWARTET)

    def test_hinweise(self):
        _, e = self.ergebnis(als_xlsx(export_zeilen()), "export.xlsx")
        probe = next(z for z in e["zeilen"] if z["betreuung"].startswith("Probe"))
        self.assertIn("Entwurf", probe["JB"]["pruefen"])
        self.assertEqual([u["mandant"] for u in e["unbekannt"]], ["Fremd Max 01.01.1950"])
        self.assertEqual([(u["mandant"], u["grund"]) for u in e["uebersprungen"]],
                         [("Test Erna 07.08.1938", "Jahr 2024")])

    def test_anderes_jahr(self):
        _, e = self.ergebnis(als_xlsx(export_zeilen()), "export.xlsx", jahr=2024)
        self.assertEqual(self.kurz(e), {"Test": {"RL": None, "JB": ("neu", "10.02.25")}})


class TestEintragen(Grundlage):
    def test_eintragen_mit_sicherung_und_auslassen(self):
        liste, e = self.ergebnis(als_xlsx(export_zeilen()), "export.xlsx")
        probe = next(z for z in e["zeilen"] if z["betreuung"].startswith("Probe"))
        anzahl, sicherung = kern.eintragen(liste, e, [(probe["zeile"], "RL")])
        self.assertEqual(anzahl, 3)
        self.assertTrue(sicherung.exists())
        ws = openpyxl.load_workbook(self.pfad).active
        werte = {r[0].split()[0]: (r[5], r[6]) for r in ws.iter_rows(min_row=2, values_only=True)}
        self.assertEqual(werte["Probe"], (None, datetime(2026, 12, 10)))
        self.assertEqual(werte["Muster"], (datetime(2026, 11, 26), datetime(2026, 12, 13)))
        self.assertEqual(werte["Beispiel"], (None, "x"))
        alt = openpyxl.load_workbook(sicherung).active
        self.assertIsNone(alt.cell(5, 6).value)

    def test_excel_offen_verweigert(self):
        liste, e = self.ergebnis(als_xlsx(export_zeilen()), "export.xlsx")
        (self.ordner / "~$Mandantenliste.xlsx").touch()
        with self.assertRaises(RuntimeError):
            kern.eintragen(liste, e)

    def test_liste_ohne_kopf_wird_abgelehnt(self):
        wb = openpyxl.Workbook()
        wb.active.append(["Name", "Datum"])
        falsch = self.ordner / "falsch.xlsx"
        wb.save(falsch)
        with self.assertRaises(ValueError):
            kern.Mandantenliste(falsch)


class TestZweiBlaetterZweiExporte(unittest.TestCase):
    """Mandantenliste mit „Übersicht TC“ und „Übersicht CC“, je ein Butler-Export; Spalten je Blatt anders."""

    def setUp(self):
        self.ordner = Path(tempfile.mkdtemp())
        wb = openpyxl.Workbook()
        tc = wb.active
        tc.title = "Übersicht TC"
        tc.append(["Betreuung", "Monat RL", "Wohnform", "TG", "SV-Erkl.", "RL", "JB", "Amtsgericht", "Notiz"])
        tc.append(["Muster Anna 01.02.1960", "07"])
        cc = wb.create_sheet("Übersicht CC")
        cc.append(["Stand 2026"])
        cc.append(["Betreuung", "Monat RL", "RL", "JB", "Notiz"])
        cc.append(["Probe Karl 05.06.1945", "09"])
        cc.append(["Neu Hanna 02.02.1990", "03"])
        self.pfad = self.ordner / "Mandantenliste.xlsx"
        wb.save(self.pfad)
        tc_zeilen = [KOPF, ["Jahresbericht vom 11.07.2025 bis 10.07.2026", "", "", "", "Muster Anna 01.02.1960",
                            "versendet; aktiv", "", "13.12.26", ""]]
        cc_zeilen = [KOPF,
                     ["Rechnungslegung vom 15.09.2025 bis 14.09.2026", "", "", "", "Probe Karl 05.06.1945",
                      "versendet; aktiv", "", "09.12.26", "10.12.26"],
                     ["Vermögensverzeichnis zum 01.03.2026", "", "", "", "Neu Hanna 02.02.1990",
                      "versendet; aktiv", "", "20.03.26", ""],
                     ["Anfangsbericht", "", "", "", "Neu Hanna 02.02.1990", "versendet; aktiv", "", "20.03.26", ""]]
        self.exporte = [kern.Export(als_xlsx(tc_zeilen), "TC.xlsx"), kern.Export(als_csv(cc_zeilen), "CC.csv")]

    def test_beide_blaetter_beide_exporte(self):
        liste = kern.Mandantenliste(self.pfad)
        self.assertEqual([ws.title for ws, _, _ in liste.blaetter], ["Übersicht TC", "Übersicht CC"])
        e = kern.abgleichen(self.exporte, liste, 2026)
        self.assertEqual(e["unbekannt"], [])
        kurz = {z["betreuung"].split()[0]: (z["blatt"], {a: (z[a]["sorte"], z[a]["jahr"]) for a in ("RL", "JB") if z[a]})
                for z in e["zeilen"]}
        self.assertEqual(kurz, {
            "Muster": ("Übersicht TC", {"JB": ("JB", 2026)}),
            "Probe": ("Übersicht CC", {"RL": ("RL", 2026)}),
            "Neu": ("Übersicht CC", {"RL": ("VV", 2026), "JB": ("AB", 2026)}),
        })
        anzahl, _ = kern.eintragen(liste, e)
        self.assertEqual(anzahl, 4)
        cc = openpyxl.load_workbook(self.pfad)["Übersicht CC"]
        self.assertEqual((cc.cell(3, 3).value, cc.cell(4, 3).value, cc.cell(4, 4).value),
                         (datetime(2026, 12, 10), datetime(2026, 3, 20), datetime(2026, 3, 20)))

    def test_nur_gewaehlte_sorten(self):
        liste = kern.Mandantenliste(self.pfad)
        e = kern.abgleichen(self.exporte, liste, 2026, sorten={"VV", "JB"})
        kurz = {z["betreuung"].split()[0]: [z[a]["sorte"] for a in ("RL", "JB") if z[a]] for z in e["zeilen"]}
        self.assertEqual(kurz, {"Muster": ["JB"], "Neu": ["VV"]})


if __name__ == "__main__":
    unittest.main()
