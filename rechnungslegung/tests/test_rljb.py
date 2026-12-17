"""Tests für rljb.py (Kommandozeile für den Scan-Assistenten). Alle Namen sind erfunden."""

import json
import unittest
from pathlib import Path

import openpyxl

import rljb

try:
    from tests.test_kern import Grundlage, als_xlsx, export_zeilen
except ImportError:  # Aufruf ohne -t .
    from test_kern import Grundlage, als_xlsx, export_zeilen


class TestRljb(Grundlage):
    def setUp(self):
        super().setUp()
        self.export = self.ordner / "Export TC.xlsx"
        self.export.write_bytes(als_xlsx(export_zeilen()))

    def lauf(self, befehl, *weitere):
        aus = self.ordner / "aus.json"
        code = rljb.main([befehl, "--liste", str(self.pfad), "--export", str(self.export), "--jahr", "2026",
                          "--aus", str(aus), *weitere])
        antwort = json.loads(aus.read_text(encoding="utf-8"))
        self.assertEqual(code, 0 if antwort["ok"] else 1)
        return antwort

    def test_vorschlagen_mit_begruendung(self):
        v = self.lauf("vorschlagen")
        self.assertTrue(v["ok"])
        ids = {x["id"]: x for x in v["vorschlaege"]}
        self.assertEqual(len(ids), 5)  # Muster RL+JB, Beispiel JB, Probe RL+JB
        muster_jb = next(x for x in v["vorschlaege"] if x["betreuung"].startswith("Muster") and x["art"] == "JB")
        self.assertIn("Zeitraum bis 10.07.2026 -> Berichtsjahr 2026", muster_jb["warum"])
        self.assertIn("neuester von 2 Treffern", muster_jb["warum"])
        self.assertIn("enthält „Jahresbericht“ -> JB", muster_jb["warum"])
        beispiel = next(x for x in v["vorschlaege"] if x["betreuung"].startswith("Beispiel"))
        self.assertEqual(beispiel["vorher"], "x")
        self.assertEqual(v["unbekannt"][0]["mandant"], "Fremd Max 01.01.1950")

    def test_anwenden_nur_mit_passendem_stand(self):
        v = self.lauf("vorschlagen")
        falsch = self.lauf("anwenden", "--stand", "0000")
        self.assertFalse(falsch["ok"])
        self.assertIn("neu vorschlagen", falsch["fehler"])
        probe_rl = next(x["id"] for x in v["vorschlaege"] if x["betreuung"].startswith("Probe") and x["art"] == "RL")
        auswahl = self.ordner / "auswahl.json"
        auswahl.write_text(json.dumps({"auslassen": [probe_rl]}), encoding="utf-8")
        a = self.lauf("anwenden", "--stand", v["stand"], "--auswahl", str(auswahl))
        self.assertTrue(a["ok"], a)
        self.assertEqual(a["eingetragen"], 4)
        ws = openpyxl.load_workbook(self.pfad).active
        werte = {r[0].split()[0]: (r[5], r[6]) for r in ws.iter_rows(min_row=2, values_only=True)}
        self.assertEqual(werte["Probe"], (None, "✓"))
        # Liste hat sich geändert: alter Stand gilt nicht mehr
        self.assertFalse(self.lauf("anwenden", "--stand", v["stand"])["ok"])
        r = rljb.main(["rueckgaengig", "--liste", str(self.pfad), "--sicherung", a["sicherung"],
                       "--aus", str(self.ordner / "r.json")])
        self.assertEqual(r, 0)
        self.assertIsNone(openpyxl.load_workbook(self.pfad).active.cell(5, 6).value)

    def test_aufnehmen_ueber_auswahl(self):
        v = self.lauf("vorschlagen")
        auswahl = self.ordner / "auswahl.json"
        auswahl.write_text(json.dumps({"aufnehmen": {"Fremd Max 01.01.1950": 0}}), encoding="utf-8")
        v2 = self.lauf("vorschlagen", "--auswahl", str(auswahl))
        self.assertEqual(v["stand"], v2["stand"])
        neu = [x for x in v2["vorschlaege"] if x["neu_anlegen"]]
        self.assertEqual([(x["betreuung"], x["art"]) for x in neu], [("Fremd Max 01.01.1950", "RL")])
        self.assertTrue(self.lauf("anwenden", "--stand", v2["stand"], "--auswahl", str(auswahl))["ok"])
        self.assertEqual(openpyxl.load_workbook(self.pfad).active.cell(6, 1).value, "Fremd Max 01.01.1950")

    def test_vergleich_mit_handhaken(self):
        ws_wb = openpyxl.load_workbook(self.pfad)
        ws = ws_wb.active
        ws.cell(5, 6).value = "✓"  # Muster RL schon da
        ws.cell(2, 6).value = "✓"  # Test Erna RL von Hand, aber kein Dokument 2026
        ws_wb.save(self.pfad)
        v = self.lauf("vergleich")
        self.assertEqual(v["anzahl"], {"gleich": 1, "neu": 4, "nur_liste": 1})
        self.assertTrue(v["nur_liste"][0]["betreuung"].startswith("Test"))

    def test_fehlende_spalten_werden_angelegt(self):
        wb = openpyxl.load_workbook(self.pfad)
        wb.active.cell(1, 7).font = openpyxl.styles.Font(bold=True)
        wb.active.column_dimensions["G"].width = 7
        wb.save(self.pfad)
        export = openpyxl.load_workbook(self.export)
        export.active.append(["Anfangsbericht", "Anfangsbericht.pdf", "", "", "Probe Karl 05.06.1945", "versendet",
                              "", "01.03.26", "01.03.26"])
        export.save(self.export)
        v = self.lauf("vorschlagen")
        self.assertEqual(v["neue_spalten"], [{"blatt": "Sheet", "spalte": "AB"}, {"blatt": "Sheet", "spalte": "VV"}])
        self.assertEqual([x["betreuung"][:5] for x in v["vorschlaege"] if x["art"] == "AB"], ["Probe"])
        self.assertEqual(openpyxl.load_workbook(self.pfad).active.cell(1, 11).value, None)  # vorschlagen speichert nicht
        a = self.lauf("anwenden", "--stand", v["stand"])
        self.assertTrue(a["ok"], a)
        ws = openpyxl.load_workbook(self.pfad).active
        self.assertEqual([ws.cell(1, c).value for c in (10, 11, 12)], ["SB", "AB", "VV"])
        self.assertTrue(ws.cell(1, 11).font.bold)
        self.assertEqual(ws.column_dimensions["K"].width, 7)
        probe = next(r for r in range(2, 6) if str(ws.cell(r, 1).value).startswith("Probe"))
        self.assertEqual(ws.cell(probe, 11).value, "✓")
        self.assertEqual(self.lauf("vorschlagen")["neue_spalten"], [])

    def test_mandanten_abgleich_und_aufnehmen(self):
        csv_pfad = self.ordner / "mandanten.csv"
        csv_pfad.write_bytes("\ufeffnachname;vorname;geburtsdatum;betreuer;aktenzeichen\r\n"
                             "Muster;Anna;01.02.1960;Thomas Chaya;1-2-3\r\n"
                             "Probe;Karl;05.06.1945;Thomas Chaya;\r\n"
                             "Beispiel;René;03.04.1970;Thomas Chaya;\r\n"
                             "Fremd;Max;01.01.1950;Thomas Chaya;\r\n"
                             "Alt;Otto;01.01.1930;Thomas Chaya;\r\n".encode("utf-8"))
        aus = self.ordner / "m.json"
        code = rljb.main(["mandanten", "--liste", str(self.pfad), "--mandanten", str(csv_pfad), "--export",
                          str(self.export), "--jahr", "2026", "--aus", str(aus)])
        m = json.loads(aus.read_text(encoding="utf-8"))
        self.assertEqual(code, 0, m)
        self.assertEqual(m["betreuer_blatt"], {"Thomas Chaya": "Sheet"})
        self.assertEqual([x["betreuung"][:4] for x in m["nur_uebersicht"]], ["Test"])  # fehlt im Scan-Assistenten
        nur_scan = {x["name"]: (x["empfohlen"], x["hinweis"], x["blatt_index"]) for x in m["nur_scan"]}
        self.assertEqual(nur_scan, {"Fremd Max 01.01.1950": (True, "", 0),
                                    "Alt Otto 01.01.1930": (False, "kein Dokument im Export", 0)})
        auswahl = self.ordner / "a.json"
        auswahl.write_text(json.dumps({"aufnehmen": {"Fremd Max 01.01.1950": 0, "Muster Anna 01.02.1960": 0}}))
        r = rljb.main(["aufnehmen", "--liste", str(self.pfad), "--auswahl", str(auswahl), "--aus", str(aus)])
        a = json.loads(aus.read_text(encoding="utf-8"))
        self.assertEqual((r, [x["name"] for x in a["aufgenommen"]]), (0, ["Fremd Max 01.01.1950"]))  # Muster gibt es
        self.assertTrue(Path(a["sicherung"]).exists())
        spalte = [r[0] for r in openpyxl.load_workbook(self.pfad).active.iter_rows(values_only=True)]
        self.assertEqual(spalte[-1], "Fremd Max 01.01.1950")

    def test_fehlende_datei(self):
        self.export.unlink()
        v = self.lauf("vorschlagen")
        self.assertFalse(v["ok"])
        self.assertIn("nicht gefunden", v["fehler"])

    def test_excel_offen(self):
        v = self.lauf("vorschlagen")
        (self.ordner / "~$Mandantenliste.xlsx").touch()
        a = self.lauf("anwenden", "--stand", v["stand"])
        self.assertFalse(a["ok"])
        self.assertIn("Excel", a["fehler"])


if __name__ == "__main__":
    unittest.main()
