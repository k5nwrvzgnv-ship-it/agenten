"""Tests für anonym.py: gleiche Haken wie mit echten Daten, keine Namen übrig. Alle Namen sind erfunden."""

import tempfile
import unittest
from pathlib import Path

import openpyxl

import anonym
import kern
try:
    from tests.test_kern import Grundlage, als_xlsx, export_zeilen
except ImportError:  # Aufruf ohne -t .
    from test_kern import Grundlage, als_xlsx, export_zeilen

NAMEN = ["Muster", "Anna", "Beispiel", "René", "Rene", "Probe", "Karl", "Test", "Erna", "Fremd", "Max"]


def alle_texte(inhalt):
    wb = openpyxl.load_workbook(inhalt if isinstance(inhalt, Path) else __import__("io").BytesIO(inhalt))
    return " ".join(str(v) for ws in wb for z in ws.iter_rows(values_only=True) for v in z if v is not None)


class TestAnonym(Grundlage):
    def test_gleiches_ergebnis_ohne_namen(self):
        export = kern.Export(als_xlsx(export_zeilen()), "Butler Muster.xlsx")
        ordner = Path(tempfile.mkdtemp())
        liste_neu, export_neu = anonym.speichern([export], self.pfad, ordner)
        for p in (liste_neu, export_neu):
            text = alle_texte(p)
            for n in NAMEN:
                self.assertNotRegex(text, rf"\b{n}\b")
            self.assertNotIn("01.02.1960", text)
        self.assertNotIn("Muster", export_neu.name)
        echt = kern.abgleichen(export, kern.Mandantenliste(self.pfad), 2026)
        anon = kern.abgleichen(kern.Export(export_neu.read_bytes(), export_neu.name), kern.Mandantenliste(liste_neu), 2026)

        def form(e):
            return sorted(((z["blatt"], *[(z[a]["zustand"], z[a]["datum"]) if z[a] else None for a in ("RL", "JB")])
                           for z in e["zeilen"]), key=repr)
        self.assertEqual(form(echt), form(anon))
        self.assertEqual([r["anzahl"] for r in echt["regeln"]], [r["anzahl"] for r in anon["regeln"]])
        self.assertEqual(len(echt["unbekannt"]), len(anon["unbekannt"]))
        text = alle_texte(export_neu)
        self.assertIn("Rechnungslegung mit Buchungslisten vom 11.07.2025 bis 10.07.2026", text)

    def test_csv_gleiche_kunstwoerter(self):
        ordner = Path(tempfile.mkdtemp())
        csv_pfad = ordner / "mandanten.csv"
        csv_pfad.write_bytes("﻿Name;Kürzel;Ordner\r\nMuster Anna 01.02.1960;TC;Muster Anna\r\n".encode("utf-8"))
        export = kern.Export(als_xlsx(export_zeilen()), "export.xlsx")
        an = anonym.Anonymisierer(b"fest")
        liste_neu, _, csv_neu = anonym.speichern([export], self.pfad, ordner / "aus", [csv_pfad], an)
        roh = csv_neu.read_bytes()
        self.assertTrue(roh.startswith(b"\xef\xbb\xbf"))
        zeilen = roh.decode("utf-8-sig").split("\r\n")
        self.assertEqual(zeilen[0], "Name;Kürzel;Ordner")
        name, kuerzel, ordner_name = zeilen[1].split(";")
        self.assertEqual(kuerzel, "TC")
        self.assertNotIn("Muster", zeilen[1])
        for wort in name.split():  # gleicher Name wie in der Liste
            self.assertIn(wort, alle_texte(liste_neu).split())
        self.assertEqual(ordner_name, an.text("Muster Anna"))

    def test_text(self):
        an = anonym.Anonymisierer(b"fest")
        self.assertEqual(an.text("Jahresbericht vom 01.03.2025 bis 28.02.2026"), "Jahresbericht vom 01.03.2025 bis 28.02.2026")
        self.assertEqual(an.text("Tel. 0331123456, Konto 12345678"), "Tel. 0000000000, Konto 00000000")
        self.assertEqual(an.text("Müller Jürgen"), an.text("Muller Jurgen"))
        self.assertEqual(an.text("Heim/TG"), "Heim/TG")
        mail = an.text("AW: Termin von Anna Muster <anna.muster@bank-beispiel.de>, siehe www.muster.de/x")
        self.assertNotIn("muster", mail.lower())
        self.assertIn("@beispiel.invalid", mail)
        self.assertEqual(an.text("anna.muster@bank-beispiel.de"), an.text("Anna.Muster@bank-beispiel.de"))
        self.assertEqual(an.text("Übersicht Büro März"), "Übersicht Büro März")
        self.assertEqual(an.text("=B3&C3"), "=B3&C3")


if __name__ == "__main__":
    unittest.main()
