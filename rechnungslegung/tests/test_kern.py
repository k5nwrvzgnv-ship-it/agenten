"""Tests für kern.py: Blätter, Regeln, Zuordnung, Eintragen mit Sicherung. Alle Namen sind erfunden."""

import csv
import io
import tempfile
import unittest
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
        ws.append(["Betreuung", "Monat RL", "Wohnform", "TG", "SV-Erkl.", "RL", "JB", "Amtsgericht", "Notiz", "SB"])
        ws.append(["Test Erna 07.08.1938", "01", "Heim/TG", None, None, None, None, None, "1. RL/JB ab 26.01.27"])
        ws.append(["Probe Karl 05.06.1945", "09"])
        ws.append(["Beispiel René 03.04.1970", "07", None, None, None, None, "x"])
        ws.append(["Muster  Anna 01.02.1960", "07"])
        self.pfad = self.ordner / "Mandantenliste.xlsx"
        wb.save(self.pfad)

    def ergebnis(self, inhalt, name, jahr=2026, **kw):
        liste = kern.Mandantenliste(self.pfad)
        return liste, kern.abgleichen(kern.Export(inhalt, name), liste, jahr, **kw)

    @staticmethod
    def kurz(ergebnis):
        return {z["betreuung"].split()[0]: {a: (z[a]["zustand"], z[a]["datum"]) if z[a] else None for a in ("RL", "JB")}
                for z in ergebnis["zeilen"]}


class TestErkennung(Grundlage):
    ERWARTET = {
        "Muster": {"RL": ("neu", "26.11.26"), "JB": ("neu", "13.12.26")},
        "Beispiel": {"RL": None, "JB": ("neu", "13.12.26")},  # „x“ = angefangen, wird ersetzt
        "Probe": {"RL": ("neu", "10.12.26"), "JB": ("neu", "10.12.26")},
    }

    def test_xlsx_mit_kopf(self):
        _, e = self.ergebnis(als_xlsx(export_zeilen()), "export.xlsx")
        self.assertEqual(self.kurz(e), self.ERWARTET)
        self.assertEqual(e["regeln"][0]["spalte"], "Dateiname")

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

    def test_treffer_unbekannt_und_status(self):
        _, e = self.ergebnis(als_xlsx(export_zeilen()), "export.xlsx")
        self.assertEqual([u["mandant"] for u in e["unbekannt"]], ["Fremd Max 01.01.1950"])
        jb = next(r for r in e["regeln"] if r["text"] == "Jahresbericht")
        erna = next(t for t in jb["treffer"] if t["mandant"].startswith("Test"))
        self.assertFalse(erna["im_jahr"])  # 2025 versendet
        self.assertTrue(any("Entwurf" in t["status"] for t in jb["treffer"]))
        self.assertEqual(jb["anzahl"], 5)

    def test_anderes_jahr(self):
        # 2025 gesendet, Zeitraum bis 31.12.2024: zählt für 2024, nicht für 2025
        _, e = self.ergebnis(als_xlsx(export_zeilen()), "export.xlsx", jahr=2025)
        self.assertEqual(self.kurz(e), {})
        _, e = self.ergebnis(als_xlsx(export_zeilen()), "export.xlsx", jahr=2024)
        self.assertEqual(self.kurz(e), {"Test": {"RL": None, "JB": ("neu", "10.02.25")}})

    def test_eigene_regel(self):
        regeln = [{"spalte": "Dateiname", "text": "rechnungslegung mit buchungslisten", "ziel": "RL"}]
        _, e = self.ergebnis(als_xlsx(export_zeilen()), "export.xlsx", regeln=regeln)
        self.assertEqual(self.kurz(e), {"Muster": {"RL": ("neu", "26.11.26"), "JB": None}})


class TestZeitraumUndNotiz(Grundlage):
    ZEILEN = [
        # gesendet 2026, Bericht für den Zeitraum bis Oktober 2025: zählt nicht für 2026
        ("Jahresbericht vom 15.10.2024 bis 14.10.2025", "Probe Karl 05.06.1945", "versendet", "03.02.26", "03.02.26"),
        ("Schlussbericht vom 15.09.2025 bis 03.05.2026", "Test Erna 07.08.1938", "versendet", "20.05.26", "20.05.26"),
        ("Schlussrechnung vom 15.09.2025 bis 03.05.2026", "Test Erna 07.08.1938", "Entwurf", "21.05.26", ""),
    ]

    def export(self):
        return als_xlsx([KOPF] + [[n, n + ".pdf", "", "", f, s, b, b, g] for n, f, s, b, g in self.ZEILEN])

    def test_jahr_aus_zeitraum(self):
        self.assertEqual(kern.zeitraum_ende("Jahresbericht vom 15.10.2024 bis 14.10.2025"), kern.date(2025, 10, 14))
        self.assertIsNone(kern.zeitraum_ende("Vollmacht Bank", None))
        _, e = self.ergebnis(self.export(), "export.xlsx")
        self.assertNotIn("Probe", self.kurz(e))
        _, e = self.ergebnis(self.export(), "export.xlsx", jahr=2025)
        self.assertEqual(self.kurz(e)["Probe"], {"RL": None, "JB": ("neu", "03.02.26")})

    def test_schlussbericht_schreibt_notiz(self):
        liste, e = self.ergebnis(self.export(), "export.xlsx")
        erna = next(z for z in e["zeilen"] if z["betreuung"].startswith("Test"))
        self.assertIsNone(erna["JB"])
        self.assertEqual(erna["SB"]["notiz"], "Schlussbericht zum 03.05.2026")
        self.assertEqual(erna["RL"]["notiz"], "Schlussrechnung zum 03.05.2026")
        kern.eintragen(liste, e)
        notiz = openpyxl.load_workbook(self.pfad).active.cell(2, 9).value
        self.assertEqual(notiz, "1. RL/JB ab 26.01.27; Schlussbericht zum 03.05.2026")
        _, e = self.ergebnis(self.export(), "export.xlsx")  # zweiter Lauf: nichts doppelt
        self.assertEqual([z for z in e["zeilen"] if z["betreuung"].startswith("Test")][0]["SB"]["zustand"], "vorhanden")
        self.assertEqual(openpyxl.load_workbook(self.pfad).active.cell(2, 10).value, "✓")


class TestAufnehmen(Grundlage):
    def test_fehlender_name_wird_angelegt(self):
        export = als_xlsx(export_zeilen())
        liste, e = self.ergebnis(export, "export.xlsx")
        fremd = e["unbekannt"][0]
        self.assertEqual((fremd["mandant"], fremd["aufnehmbar"], fremd["blatt"]), ("Fremd Max 01.01.1950", True, 0))
        liste, e = self.ergebnis(export, "export.xlsx", aufnehmen={"Fremd Max 01.01.1950": 0})
        neu = next(z for z in e["zeilen"] if z.get("neu_anlegen"))
        self.assertEqual((neu["betreuung"], neu["RL"]["zustand"], neu["JB"]), ("Fremd Max 01.01.1950", "neu", None))
        kern.eintragen(liste, e)
        ws = openpyxl.load_workbook(self.pfad).active
        self.assertEqual([c.value for c in ws[6]][:7], ["Fremd Max 01.01.1950", "01", None, None, None, "✓", None])
        _, e = self.ergebnis(export, "export.xlsx")  # jetzt bekannt
        self.assertEqual(e["unbekannt"], [])
        fremd = next(z for z in e["zeilen"] if z["betreuung"].startswith("Fremd"))
        self.assertEqual(fremd["RL"]["zustand"], "vorhanden")

    def test_namenswechsel_und_hinweise(self):
        idx = kern.MandantenIndex({"Muster Anna 01.02.1960 (ehemals Alt, Anna)": "0:2", "Probe Karl 05.06.1945": "0:3"})
        self.assertEqual(idx.finden("Muster Anna 01.02.1960"), "0:2")
        self.assertEqual(idx.finden("Neu Karl 05.06.1945 (ehemals Probe)"), "0:3")
        self.assertIsNone(idx.finden("Ganz Anders 05.06.1945"))  # nur gleiches Geburtsdatum reicht nicht
        zeilen = [KOPF] + [[n, n + ".pdf", "", "", f, "versendet", "03.10.26", "03.10.26", "03.10.26"] for n, f in (
            ("Schlussbericht vom 01.01.2026 bis 14.03.2026", "Tot Otto 01.01.1930 †14.03.2026"),
            ("Schlussrechnung vom 01.01.2026 bis 30.06.2026", "Ende Eva 01.01.1950"),
            ("Jahresbericht vom 01.07.2025 bis 30.06.2026", "Neu Nina 01.01.1970"))]
        _, e = self.ergebnis(als_xlsx(zeilen), "export.xlsx")
        u = {x["mandant"].split()[0]: (x["hinweis"], x["empfohlen"]) for x in e["unbekannt"]}
        self.assertEqual(u, {"Tot": ("verstorben am 14.03.2026", False),
                             "Ende": ("Schlussbericht/Schlussrechnung: Betreuung beendet", False), "Neu": ("", True)})

    def test_legende_bleibt_unten(self):
        wb = openpyxl.load_workbook(self.pfad)
        wb.active.cell(7, 1).value = "Legende:  x = angefordert / angefangen   ·   ✓ = fertig"
        wb.save(self.pfad)
        liste, e = self.ergebnis(als_xlsx(export_zeilen()), "export.xlsx", aufnehmen={"Fremd Max 01.01.1950": 0})
        self.assertNotIn("0:7", liste.zeilen)
        kern.eintragen(liste, e)
        spalte = [r[0] for r in openpyxl.load_workbook(self.pfad).active.iter_rows(values_only=True)]
        self.assertEqual(spalte[5:], ["Fremd Max 01.01.1950", None, "Legende:  x = angefordert / angefangen   ·   ✓ = fertig"])

    def test_auslassen_legt_nichts_an(self):
        liste, e = self.ergebnis(als_xlsx(export_zeilen()), "export.xlsx", aufnehmen={"Fremd Max 01.01.1950": 0})
        neu = next(z for z in e["zeilen"] if z.get("neu_anlegen"))
        kern.eintragen(liste, e, [(neu["zeile"], "RL")])
        self.assertEqual(openpyxl.load_workbook(self.pfad).active.max_row, 5)


class TestJahrUndZuordnung(unittest.TestCase):
    def test_zeitraum_formen(self):
        d = kern.date
        self.assertEqual(kern.zeitraum("vom 11.07.2025 bis 10.07.2026"), (d(2025, 7, 11), d(2026, 7, 10)))
        self.assertEqual(kern.zeitraum("Jahresbericht 10/2025")[1].year, 2025)
        self.assertEqual(kern.zeitraum("Jahresbericht 2025 Muster")[1], d(2025, 12, 31))
        # Geburtsdatum im Namen ist kein Zeitraum
        self.assertEqual(kern.zeitraum("Jahresbericht Muster Anna 01.02.1960", bezug=d(2026, 2, 3)), (None, None))

    def test_berichtsjahr_ueber_monat_rl(self):
        d = kern.date
        self.assertEqual(kern.berichtsjahr(None, d(2026, 2, 3), 10), 2025)  # Februar, Monat RL 10: Vorjahr
        self.assertEqual(kern.berichtsjahr(None, d(2026, 11, 3), 10), 2026)
        self.assertEqual(kern.berichtsjahr(None, d(2026, 2, 3), None), 2026)
        self.assertEqual(kern.berichtsjahr(d(2025, 10, 14), d(2026, 11, 3), 10), 2025)  # Zeitraum geht vor

    def test_kuerzel(self):
        self.assertEqual(kern.kuerzel_von("Thomas Chaya"), {"tc", "ct"})
        self.assertEqual(kern.kuerzel_von("Chaya, Claudia"), {"cc"})


class TestVerweise(Grundlage):
    def test_verweis_zaehlt_nicht(self):
        zeilen = [KOPF] + [[n, n + ".pdf", "", "", "Probe Karl 05.06.1945", "versendet", "03.10.26", "03.10.26", "03.10.26"]
                           for n in ("Unterlagen zur Rechnungslegung 2025-09-15 - 2026-09-14", "Belege für Rechnungslegung",
                                     "AG auf Jahresbericht", "Frist zur Abgabe Jahresbericht")]
        _, e = self.ergebnis(als_xlsx(zeilen), "export.xlsx")
        self.assertEqual(e["zeilen"], [])
        n = "Jahresbericht vom 15.09.2025 bis 14.09.2026 mit Rechnungslegung"
        zeilen.append([n, n + ".pdf", "", "",
                       "Probe Karl 05.06.1945", "versendet", "03.10.26", "03.10.26", "03.10.26"])
        _, e = self.ergebnis(als_xlsx(zeilen), "export.xlsx")
        self.assertEqual(self.kurz(e), {"Probe": {"RL": ("neu", "03.10.26"), "JB": ("neu", "03.10.26")}})

    def test_iso_datum_im_namen(self):
        self.assertEqual(kern.zeitraum("Rechnungslegung 2025-09-15 - 2026-09-14"),
                         (kern.date(2025, 9, 15), kern.date(2026, 9, 14)))
        self.assertTrue(kern.enthaelt("Anfangsbericht und Vermögensverzeichnis", "vermogensverzeichnis"))
        self.assertFalse(kern.enthaelt("Unterlagen zum Vermögensverzeichnis", "vermogensverzeichnis"))


class TestOhneZeitraum(Grundlage):
    def test_monat_rl_entscheidet(self):
        # Probe hat Monat RL 09: im Februar 2026 gesendet heißt Bericht für 2025
        zeilen = [KOPF, ["Jahresbericht", "Jahresbericht.pdf", "", "", "Probe Karl 05.06.1945", "versendet", "03.02.26", "03.02.26", "03.02.26"],
                  ["Rechnungslegung", "Rechnungslegung.pdf", "", "", "Probe Karl 05.06.1945", "versendet", "10.10.26", "10.10.26", "10.10.26"]]
        _, e = self.ergebnis(als_xlsx(zeilen), "export.xlsx")
        self.assertEqual(self.kurz(e), {"Probe": {"RL": ("neu", "10.10.26"), "JB": None}})
        jb = next(r for r in e["regeln"] if r["text"] == "Jahresbericht")
        self.assertEqual(jb["treffer"][0]["fuer"], 2025)


class TestEintragen(Grundlage):
    def test_eintragen_mit_sicherung_und_auslassen(self):
        liste, e = self.ergebnis(als_xlsx(export_zeilen()), "export.xlsx")
        probe = next(z for z in e["zeilen"] if z["betreuung"].startswith("Probe"))
        anzahl, sicherung = kern.eintragen(liste, e, [(probe["zeile"], "RL")])
        self.assertEqual(anzahl, 4)
        self.assertTrue(sicherung.exists())
        ws = openpyxl.load_workbook(self.pfad).active
        werte = {r[0].split()[0]: (r[5], r[6]) for r in ws.iter_rows(min_row=2, values_only=True)}
        self.assertEqual(werte["Probe"], (None, "✓"))
        self.assertEqual(werte["Muster"], ("✓", "✓"))
        self.assertEqual(werte["Beispiel"], (None, "✓"))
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


class TestBlaetter(unittest.TestCase):
    """Export mit Blättern TC und CC, Mandantenliste mit „Übersicht TC“ und „Übersicht CC“ (Spalten je Blatt anders)."""

    def setUp(self):
        self.ordner = Path(tempfile.mkdtemp())
        wb = openpyxl.Workbook()
        tc = wb.active
        tc.title = "Übersicht TC"
        tc.append(["Betreuung", "Monat RL", "Wohnform", "TG", "SV-Erkl.", "RL", "JB", "Amtsgericht", "Notiz"])
        tc.append(["Muster Anna 01.02.1960", "07"])
        cc = wb.create_sheet("Übersicht CC")
        cc.append(["Stand 2026"])
        cc.append(["Betreuung", "Monat RL", "RL", "JB", "VV", "AB", "Notiz"])
        cc.append(["Probe Karl 05.06.1945", "09"])
        cc.append(["Neu Hanna 02.02.1990", "03"])
        self.pfad = self.ordner / "Mandantenliste.xlsx"
        wb.save(self.pfad)
        ex = openpyxl.Workbook()
        b1 = ex.active
        b1.title = "TC"
        for z in [KOPF, ["Jahresbericht vom 11.07.2025 bis 10.07.2026", "Jahresbericht.pdf", "", "", "Muster Anna 01.02.1960",
                         "versendet; aktiv", "", "13.12.26", ""]]:
            b1.append(z)
        b2 = ex.create_sheet("CC")
        for z in [KOPF,
                  ["Rechnungslegung", "Rechnungslegung mit Buchungslisten.pdf", "", "", "Probe Karl 05.06.1945",
                   "versendet; aktiv", "", "09.12.26", "10.12.26"],
                  ["VV", "Vermögensverzeichnis zum 01.03.2026.pdf", "", "", "Neu Hanna 02.02.1990", "Entwurf; aktiv", "",
                   "20.03.26", ""],
                  ["AB", "Anfangsbericht.pdf", "", "", "Neu Hanna 02.02.1990", "versendet; aktiv", "", "20.03.26", ""]]:
            b2.append(z)
        puffer = io.BytesIO()
        ex.save(puffer)
        self.export = kern.Export(puffer.getvalue(), "Butler.xlsx")

    def test_blaetter_zuordnen_und_eintragen(self):
        liste = kern.Mandantenliste(self.pfad)
        e = kern.abgleichen(self.export, liste, 2026)
        self.assertEqual([(b["name"], b["zuordnung"]) for b in e["export_blaetter"]], [("TC", 0), ("CC", 1)])
        self.assertEqual(e["unbekannt"], [])
        kurz = {z["betreuung"].split()[0]: (z["blatt"], sorted(a for a in kern.ZIELE if z[a])) for z in e["zeilen"]}
        self.assertEqual(kurz, {"Muster": ("Übersicht TC", ["JB"]), "Probe": ("Übersicht CC", ["RL"]),
                                "Neu": ("Übersicht CC", ["AB", "VV"])})
        neu = next(z for z in e["zeilen"] if z["betreuung"].startswith("Neu"))
        self.assertTrue(neu["VV"]["status_offen"])  # Entwurf: nur markiert, trotzdem abgehakt
        self.assertEqual(kern.eintragen(liste, e)[0], 4)
        cc = openpyxl.load_workbook(self.pfad)["Übersicht CC"]
        self.assertEqual([cc.cell(4, c).value for c in range(3, 7)], [None, None, "✓", "✓"])
        self.assertEqual(cc.cell(3, 3).value, "✓")

    def test_einmalig_jahr_egal_und_fehlende_spalte(self):
        liste = kern.Mandantenliste(self.pfad)
        # Anfangsbericht 2025 zählt auch 2026; RL 2025 nicht. TC hat keine Spalte AB: gemeldet, nichts eingetragen.
        ex = openpyxl.Workbook()
        b = ex.active
        b.title = "CC"
        for z in [KOPF, ["AB", "Anfangsbericht vom 01.03.2025 bis 20.03.2025.pdf", "", "", "Neu Hanna 02.02.1990",
                         "versendet", "", "20.04.25", ""],
                  ["RL", "Rechnungslegung vom 01.03.2024 bis 28.02.2025.pdf", "", "", "Neu Hanna 02.02.1990",
                   "versendet", "", "20.04.25", ""],
                  ["AB", "Anfangsbericht.pdf", "", "", "Muster Anna 01.02.1960", "versendet", "", "20.04.26", ""]]:
            b.append(z)
        puffer = io.BytesIO()
        ex.save(puffer)
        e = kern.abgleichen(kern.Export(puffer.getvalue(), "Butler.xlsx"), liste, 2026, zuordnung={"CC": 1})
        neu = next(z for z in e["zeilen"] if z["betreuung"].startswith("Neu"))
        self.assertEqual((neu["AB"]["zustand"], neu["RL"]), ("neu", None))
        self.assertIn("einmal je Mandant, Jahr egal", neu["AB"]["warum"])
        self.assertEqual(e["ohne_spalte"], {"AB": ["Übersicht TC"]})
        self.assertFalse(any(z["betreuung"].startswith("Muster") for z in e["zeilen"]))

    def test_falsch_zugeordnet_und_nicht_verwenden(self):
        liste = kern.Mandantenliste(self.pfad)
        e = kern.abgleichen(self.export, liste, 2026, zuordnung={"TC": 1, "CC": None})
        # CC nicht verwendet; TC falsch zugeordnet: Muster steht nur in Übersicht TC, wird dort gefunden, mit Hinweis
        self.assertEqual([(z["betreuung"], z["blatt"]) for z in e["zeilen"]], [("Muster Anna 01.02.1960", "Übersicht TC")])
        self.assertIn("Mandant steht in Übersicht TC", e["zeilen"][0]["JB"]["warum"])
        self.assertEqual(e["unbekannt"], [])

    def test_vorschlag_ueber_mandanten_ohne_hinweis_im_namen(self):
        liste = kern.Mandantenliste(self.pfad)
        for b in self.export.blaetter:
            b.name = {"TC": "Tabelle1", "CC": "Tabelle2"}[b.name]
        e = kern.abgleichen(self.export, liste, 2026)
        self.assertEqual([b["zuordnung"] for b in e["export_blaetter"]], [0, 1])

    def test_vorschlag_ueber_kuerzel(self):
        liste = kern.Mandantenliste(self.pfad)
        zeilen = [["Dateiname", "Für", "Von"], ["Jahresbericht.pdf", "Fremd Max 01.01.1950", "Claudia Chaya"],
                  ["Rechnungslegung.pdf", "Andere Eva 02.02.1950", "Claudia Chaya"]]
        self.assertEqual(kern.zuordnung_vorschlagen(kern.Blatt("x.xlsx", "Tabelle1", zeilen), liste), 1)

    def test_neuer_eintrag_vollstaendig(self):
        wb = openpyxl.load_workbook(self.pfad)
        tc = wb["Übersicht TC"]
        tc.append(["Probe Paul 03.03.1950", "05", "Heim", None, None, None, None, "AG Nord", None, "=B3&\"-\"&C3"])
        tc["J1"] = "Kennung"
        tc.add_table(openpyxl.worksheet.table.Table(displayName="Liste", ref="A1:J3"))
        wb.save(self.pfad)
        liste = kern.Mandantenliste(self.pfad)
        kopf = ["Dateiname", "Für", "Amtsgericht"]
        blatt = [kopf, ["Jahresbericht vom 01.03.2025 bis 28.02.2026.pdf", "Fremd Max 01.01.1950", "AG Süd"]]
        export = kern.Export(als_xlsx(blatt), "Butler TC.xlsx")
        e = kern.abgleichen(export, liste, 2026, aufnehmen={"Fremd Max 01.01.1950": 0})
        kern.eintragen(liste, e)
        tc = openpyxl.load_workbook(self.pfad)["Übersicht TC"]
        self.assertEqual([c.value for c in tc[4]], ["Fremd Max 01.01.1950", "03", None, None, None, None, "✓", "AG Süd",
                                                     None, "=B4&\"-\"&C4"])
        self.assertEqual(tc.tables["Liste"].ref, "A1:J4")


if __name__ == "__main__":
    unittest.main()
