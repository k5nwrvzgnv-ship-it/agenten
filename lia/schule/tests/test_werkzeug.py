"""Werkzeug für Lias Schulordner: Pfade, nie überschreiben, Word-Fassungen, Suche. Ohne Netz, ohne claude, ohne
LibreOffice (Seitenbilder sind ersetzt)."""

import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import docx

HIER = Path(__file__).resolve().parents[1]
LIA = HIER.parent
# Am Ziel liegen diese Module neben schule.py (aufbauen.werkzeug_kopieren), hier an ihrem Ursprung
for p in (LIA.parent / "shared" / "agentkit", LIA / "schnell", LIA.parent / "shared"):
    sys.path.insert(0, str(p))
_spec = importlib.util.spec_from_file_location("schule_werkzeug", HIER / "werkzeug" / "schule.py")
schule = importlib.util.module_from_spec(_spec)
sys.modules["schule_werkzeug"] = schule
_spec.loader.exec_module(schule)


class Basis(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.w = Path(t.name).resolve()
        self.reihe = self.w / "Ethik" / "Klasse 8" / "Helfen"
        self.reihe.mkdir(parents=True)
        (self.w / "werkzeug").mkdir()
        p = mock.patch.object(schule, "seiten", return_value=([], None, ""))
        p.start()
        self.addCleanup(p.stop)

    def ruf(self, *args) -> tuple[int, str]:
        aus = io.StringIO()
        with contextlib.redirect_stdout(aus):
            code = schule.main(list(args), self.w)
        return code, aus.getvalue()

    def word(self, name="AB_1.docx", absaetze=("Aufgabe 1: Lies den Text!", "Aufgabe 2: Begründe ausführlich!")) -> Path:
        d = docx.Document()
        for a in absaetze:
            d.add_paragraph(a)
        d.save(str(self.reihe / name))
        return self.reihe / name


class TestPfade(Basis):
    def test_freier_pfad_zaehlt_fassungen(self):
        (self.reihe / "AB.docx").touch()
        self.assertEqual(schule.freier_pfad(self.reihe, "AB", ".docx").name, "AB (Fassung 2).docx")
        (self.reihe / "AB (Fassung 2).docx").touch()
        self.assertEqual(schule.freier_pfad(self.reihe, "AB", ".docx").name, "AB (Fassung 3).docx")
        self.assertEqual(schule.freier_pfad(self.reihe, "AB (Fassung 2)", ".docx").name, "AB (Fassung 3).docx")

    def test_ergebnis_nur_im_schulordner(self):
        for falsch in ("../draussen", "/etc", "werkzeug", ".claude/skills"):
            with self.subTest(falsch), self.assertRaises(schule.Fehler):
                schule.im_schulordner(falsch, self.w)

    def test_dateiname(self):
        self.assertEqual(schule.datei_name("Arbeitsblatt Darf man lügen?"), "Arbeitsblatt Darf man lügen")
        self.assertLessEqual(len(schule.datei_name("Wort " * 60)), 80)


class TestWord(Basis):
    def aendern(self, datei: Path, *aenderungen) -> tuple[int, str]:
        j = self.w / "a.json"
        j.write_text(json.dumps({"aenderungen": list(aenderungen)}), encoding="utf-8")
        return self.ruf("word-aendern", str(datei.relative_to(self.w)), str(j))

    def test_neue_fassung_original_bleibt(self):
        p = self.word()
        vorher = p.read_bytes()
        code, aus = self.aendern(p, {"ersetzen": 2, "text": "Aufgabe 2: Schreib einen Satz!"})
        self.assertEqual(code, 0, aus)
        neu = self.reihe / "AB_1 (Fassung 2).docx"
        self.assertEqual([a.text for a in docx.Document(str(neu)).paragraphs],
                         ["Aufgabe 1: Lies den Text!", "Aufgabe 2: Schreib einen Satz!"])
        self.assertEqual(p.read_bytes(), vorher)

    def test_falsche_nummer_aendert_nichts(self):
        code, aus = self.aendern(self.word(), {"ersetzen": 99, "text": "x"})
        self.assertEqual(code, 1)
        self.assertIn("99", aus)
        self.assertEqual([p.name for p in self.reihe.iterdir()], ["AB_1.docx"])

    def test_zeigen_nummeriert(self):
        self.word()
        self.assertIn("[2] Aufgabe 2: Begründe ausführlich!", self.ruf("word-zeigen", "Ethik/Klasse 8/Helfen/AB_1.docx")[1])

    def test_nur_word(self):
        (self.reihe / "x.pdf").touch()
        self.assertEqual(self.ruf("word-zeigen", "Ethik/Klasse 8/Helfen/x.pdf")[0], 1)


class TestBauen(Basis):
    BLATT = {"art": "arbeitsblatt", "titel": "Muss ich helfen?",
             "bloecke": [{"typ": "merksatz", "titel": "Merksatz:", "text": "Hilf, wenn es dich wenig kostet."}]}

    def setUp(self):
        super().setUp()
        self.profil = tempfile.TemporaryDirectory()
        self.addCleanup(self.profil.cleanup)
        (Path(self.profil.name) / "profil.toml").write_bytes((LIA / "unterricht" / "profil.toml").read_bytes())
        for p in (mock.patch.object(schule, "HIER", Path(self.profil.name)),
                  mock.patch("renderer.vorschau.vorschau", return_value=[])):
            p.start()
            self.addCleanup(p.stop)

    def bauen(self, b: dict, *mehr) -> tuple[int, str]:
        (self.w / "b.json").write_text(json.dumps(b), encoding="utf-8")
        return self.ruf("bauen", "b.json", "--ordner", "Ethik/Klasse 8/Helfen", *mehr)

    def test_zweimal_bauen_ueberschreibt_nicht(self):
        self.assertEqual(self.bauen(self.BLATT)[0], 0)
        self.assertEqual(self.bauen(self.BLATT)[0], 0)
        self.assertEqual(sorted(p.name for p in self.reihe.iterdir()),
                         ["Arbeitsblatt Muss ich helfen (Fassung 2).docx", "Arbeitsblatt Muss ich helfen.docx"])

    def test_fach_im_kopf(self):
        self.assertIn("Darstellendes Spiel", self.bauen(self.BLATT, "--fach", "Darstellendes Spiel")[1])

    def test_fehler_ohne_datei(self):
        code, aus = self.bauen({**self.BLATT, "bloecke": [{"typ": "quatsch"}]})
        self.assertEqual(code, 1)
        self.assertIn("bloecke[0].typ", aus)
        self.assertEqual(list(self.reihe.iterdir()), [])


    def test_verwerfen_nur_eigene_unveraenderte(self):
        self.bauen(self.BLATT)
        pfad = "Ethik/Klasse 8/Helfen/Arbeitsblatt Muss ich helfen.docx"
        self.assertEqual(self.ruf("verwerfen", pfad)[0], 0)
        self.assertEqual(list(self.reihe.iterdir()), [])
        self.word()
        self.assertEqual(self.ruf("verwerfen", "Ethik/Klasse 8/Helfen/AB_1.docx")[0], 1)
        self.bauen(self.BLATT)
        self.word("Arbeitsblatt Muss ich helfen.docx")  # Lia hat sie inzwischen bearbeitet
        self.assertEqual(self.ruf("verwerfen", pfad)[0], 1)
        self.assertEqual(len(list(self.reihe.iterdir())), 2)


    def test_tauschen_im_gebauten_haelt_beschreibung_und_fach(self):
        self.bauen(self.BLATT, "--fach", "Darstellendes Spiel")
        pfad = "Ethik/Klasse 8/Helfen/Arbeitsblatt Muss ich helfen.docx"
        code, aus = self.ruf("tauschen", pfad, "wenig kostet", "nichts kostet")
        self.assertEqual(code, 0, aus)
        self.assertIn("Darstellendes Spiel", aus)
        neu = "Arbeitsblatt Muss ich helfen (Fassung 2)"
        self.assertTrue((self.reihe / f"{neu}.docx").is_file())
        self.assertIn("nichts kostet", (self.w / ".werkstatt" / "gebaut" / neu / "beschreibung.json").read_text("utf-8"))
        # und noch einmal auf der neuen Fassung
        self.assertIn("(Fassung 3)", self.ruf("tauschen", pfad.replace(".docx", " (Fassung 2).docx"), "nichts", "kaum")[1])

    def test_tauschen_laesst_angaben_fuer_den_renderer(self):
        zahl = [0]
        neu = schule._in_werten({"typ": "text", "icon": "text", "text": "Lies den text"}, [("text", "Fall")], zahl)
        self.assertEqual((neu, zahl), ({"typ": "text", "icon": "text", "text": "Lies den Fall"}, [1]))

    def test_seiten_vergleich(self):
        self.assertEqual(schule.seiten_vergleich(0, 1), [])
        self.assertIn("unverändert", schule.seiten_vergleich(1, 1)[0])
        self.assertIn("ACHTUNG", schule.seiten_vergleich(1, 2)[0])

    def test_tauschen_nimmt_lias_bearbeitung_ernst(self):
        self.bauen(self.BLATT)
        self.word("Arbeitsblatt Muss ich helfen.docx", ("Lias eigener Satz.",))  # danach von ihr überschrieben
        code, aus = self.ruf("tauschen", "Ethik/Klasse 8/Helfen/Arbeitsblatt Muss ich helfen.docx", "eigener", "neuer")
        self.assertEqual(code, 0, aus)
        neu = docx.Document(str(self.reihe / "Arbeitsblatt Muss ich helfen (Fassung 2).docx"))
        self.assertEqual([a.text for a in neu.paragraphs], ["Lias neuer Satz."])


class TestTauschen(Basis):
    PFAD = "Ethik/Klasse 8/Helfen/AB_1.docx"

    def texte(self, name: str) -> list[str]:
        return [a.text for a in docx.Document(str(self.reihe / name)).paragraphs]

    def test_mehrere_paare_original_bleibt(self):
        vorher = self.word().read_bytes()
        code, aus = self.ruf("tauschen", self.PFAD, "Lies den Text", "Lies den Fall", "ausführlich", "in einem Satz")
        self.assertEqual(code, 0, aus)
        self.assertEqual(self.texte("AB_1 (Fassung 2).docx"), ["Aufgabe 1: Lies den Fall!", "Aufgabe 2: Begründe in einem Satz!"])
        self.assertEqual((self.reihe / "AB_1.docx").read_bytes(), vorher)

    def test_mehrdeutig_und_unbekannt_aendern_nichts(self):
        self.word()
        for texte in (("Aufgabe", "Übung"), ("gibt es nicht", "x"), ("Text", "Fall", "gibt es nicht", "x"), ("allein",)):
            with self.subTest(texte):
                self.assertEqual(self.ruf("tauschen", self.PFAD, *texte)[0], 1)
        self.assertEqual([p.name for p in self.reihe.iterdir()], ["AB_1.docx"])

    def test_alle(self):
        self.word()
        self.assertEqual(self.ruf("tauschen", self.PFAD, "Aufgabe", "Übung", "--alle")[0], 0)
        self.assertEqual(self.texte("AB_1 (Fassung 2).docx"), ["Übung 1: Lies den Text!", "Übung 2: Begründe ausführlich!"])

    def test_gegeneinander_tauschen(self):
        self.word()
        self.assertEqual(self.ruf("tauschen", self.PFAD, "Lies den Text", "Begründe ausführlich", "Begründe ausführlich",
                                  "Lies den Text")[0], 0)
        self.assertEqual(self.texte("AB_1 (Fassung 2).docx"),
                         ["Aufgabe 1: Begründe ausführlich!", "Aufgabe 2: Lies den Text!"])

    def test_ganzer_absatz_weg(self):
        self.word()
        self.assertEqual(self.ruf("tauschen", self.PFAD, "Aufgabe 2: Begründe ausführlich!", "")[0], 0)
        self.assertEqual(self.texte("AB_1 (Fassung 2).docx"), ["Aufgabe 1: Lies den Text!"])


class TestSuchen(Basis):
    def test_findet_in_word_und_text(self):
        self.word(absaetze=("Merksatz zu Singer: Hilf!",))
        (self.reihe / "Stand.md").write_text("Singer erarbeitet", encoding="utf-8")
        aus = self.ruf("suchen", "singer")[1]
        self.assertIn("AB_1.docx", aus)
        self.assertIn("Stand.md", aus)
        self.assertNotIn("Stand.md", self.ruf("suchen", "Singer", "Merksatz")[1])

    def test_geaenderte_datei_neu_gelesen(self):
        p = self.word(absaetze=("alt",))
        self.ruf("suchen", "alt")
        self.word(absaetze=("ganz neuer Inhalt",))
        self.assertTrue(p.exists())
        self.assertIn("AB_1.docx", self.ruf("suchen", "neuer")[1])

    def test_verstecktes_und_werkzeug_nicht(self):
        (self.w / "werkzeug" / "geheim.md").write_text("Singer", encoding="utf-8")
        (self.w / ".werkstatt").mkdir(exist_ok=True)
        (self.w / ".werkstatt" / "x.md").write_text("Singer", encoding="utf-8")
        self.assertIn("Nichts gefunden", self.ruf("suchen", "Singer")[1])


if __name__ == "__main__":
    unittest.main()
