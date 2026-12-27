import json
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path

import abfrage
import lernmodell
from tests.test_lernmodell import JETZT, anlegen  # JETZT: 20.10.2026 18:00

NAMEN = {"hs": "Holzschutz", "cp": "Computerbasierte Planung"}


class TestAnteile(unittest.TestCase):
    def test_nach_gewicht_und_verfuegbarkeit(self):
        self.assertEqual(abfrage.anteile({"a": 2, "b": 1}, {"a": 30, "b": 30}, 20), {"a": 13, "b": 7})
        self.assertEqual(abfrage.anteile({"a": 2, "b": 1}, {"a": 3, "b": 30}, 20), {"a": 3, "b": 17})
        self.assertEqual(abfrage.anteile({"a": 1, "b": 0}, {"a": 5, "b": 5}, 20), {"a": 5, "b": 0})
        self.assertEqual(abfrage.anteile({"a": 1, "b": 1}, {"a": 0, "b": 0}, 20), {"a": 0, "b": 0})
        self.assertEqual(sum(abfrage.anteile({"a": 1, "b": 1, "c": 1}, {"a": 9, "b": 9, "c": 9}, 20).values()), 20)

    def test_gewicht_naehe_und_score(self):
        with tempfile.TemporaryDirectory() as d:
            anlegen(Path(d), [("p1", "pilze"), ("d1", "dach")], {"pilze": 5, "dach": 1})
            m = lernmodell.Modul(Path(d))
            self.assertGreater(abfrage.gewicht(m, ["p1"], 10), abfrage.gewicht(m, ["p1"], 30))
            self.assertGreater(abfrage.gewicht(m, ["p1"], 10), abfrage.gewicht(m, ["d1"], 10))
            self.assertEqual(abfrage.gewicht(m, ["p1"], 0), abfrage.gewicht(m, ["p1"], abfrage.NAH_TAGE))
            self.assertEqual(abfrage.gewicht(m, [], 5), 0.0)


class TestAbfrage(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        basis = Path(self.tmp.name)
        for name, karten, themen in (("hs", [("p1", "pilze"), ("g1", "gk")], {"pilze": 5, "gk": 4}),
                                     ("cp", [("s1", "stueck")], {"stueck": 5})):
            (basis / name).mkdir()
            anlegen(basis / name, karten, themen)
        self.module = {n: lernmodell.Modul(basis / n) for n in ("hs", "cp")}
        self.tage = {"hs": 10, "cp": 40}

    def tearDown(self):
        self.tmp.cleanup()

    def starten(self, max_karten=20):
        return abfrage.starten(self.module, self.tage, JETZT, "18:00", max_karten, NAMEN)

    def test_start_ueber_module_naechste_pruefung_zuerst(self):
        s, n = self.starten()
        self.assertEqual(s["warteschlange"], [["hs", "p1"], ["hs", "g1"], ["cp", "s1"]])
        self.assertIn("Abfrage: 3 Karten aus 2 Modulen", n.text)
        self.assertIn("Karte 1/3 · Holzschutz · pilze (Wichtigkeit 5/5)", n.text)
        self.assertEqual(n.knoepfe, abfrage.FRAGE_KNOEPFE)
        s, _ = self.starten(max_karten=2)
        self.assertEqual(len(s["warteschlange"]), 2)
        self.assertEqual(s["warteschlange"][0][0], "hs")

    def test_nichts_faellig(self):
        for m in self.module.values():
            for i in m.karten:
                m.bewerten(i, 4, JETZT - timedelta(hours=1))
        s, n = self.starten()
        self.assertIsNone(n)
        self.assertEqual(s["phase"], "fertig")

    def test_durchlauf_mit_nochmal_und_bilanz(self):
        s, _ = self.starten()
        s, n = abfrage.weiter(s, self.module, abfrage.ZEIGEN, JETZT, NAMEN)
        self.assertIn("A p1", n.text)
        self.assertNotIn("Deine Antwort", n.text)
        self.assertEqual(n.knoepfe, abfrage.BEWERTEN_KNOEPFE)
        s, n = abfrage.weiter(s, self.module, "Nochmal", JETZT, NAMEN)
        self.assertEqual(s["warteschlange"][-1], ["hs", "p1"])
        self.assertIn("Karte 2/4", n.text)
        s, n = abfrage.weiter(s, self.module, "Weißfäule, weil ...", JETZT, NAMEN)
        self.assertIn("Deine Antwort: „Weißfäule, weil ...“", n.text)
        s, n = abfrage.weiter(s, self.module, "gut", JETZT, NAMEN)  # Groß- und Kleinschreibung egal
        for bewertung in ("Leicht", "Nochmal"):  # zweites Nochmal derselben Karte: nicht noch einmal anhängen
            s, n = abfrage.weiter(s, self.module, abfrage.ZEIGEN, JETZT, NAMEN)
            s, n = abfrage.weiter(s, self.module, bewertung, JETZT, NAMEN)
        self.assertIsNone(n)
        self.assertEqual(s["phase"], "fertig")
        self.assertEqual(s["je_modul"], {"hs": [3, 1], "cp": [1, 1]})
        b = abfrage.bilanz(s, NAMEN, "nichts.", "Rückblick um 20:30 Uhr.")
        self.assertIn("Abfrage fertig: 2 von 4 gewusst.", b.text)
        self.assertIn("Erledigt: 4 Karten bewertet, 2 gewusst.", b.text)
        self.assertIn("Je Modul: Holzschutz 1 von 3 und Computerbasierte Planung 1 von 1.", b.text)
        verlauf = [json.loads(z) for z in (Path(self.tmp.name) / "hs" / "verlauf.jsonl").read_text().splitlines()]
        self.assertEqual([e["bewertung"] for e in verlauf], [1, 3, 1])
        self.assertNotIn("art", verlauf[0])

    def test_ungueltige_bewertung(self):
        s, _ = self.starten()
        s, _ = abfrage.weiter(s, self.module, abfrage.ZEIGEN, JETZT, NAMEN)
        s, n = abfrage.weiter(s, self.module, "keine Ahnung", JETZT, NAMEN)
        self.assertEqual(s["phase"], "antwort")
        self.assertEqual(n.knoepfe, abfrage.BEWERTEN_KNOEPFE)

    def test_spaeter_und_antwort_waehrend_pause(self):
        s, _ = self.starten()
        s, n = abfrage.weiter(s, self.module, abfrage.SPAETER, JETZT, NAMEN)
        self.assertEqual(s["phase"], "pause")
        self.assertIn("19:00", n.text)
        s, n = abfrage.weiter(s, self.module, "doch jetzt", JETZT, NAMEN)
        self.assertEqual(s["phase"], "frage")
        self.assertNotIn("Abfrage:", n.text)

    def test_bildkarte_schickt_bild(self):
        ordner = Path(self.tmp.name) / "hs"
        karten = json.loads((ordner / "karten.json").read_text())
        karten[0] |= {"typ": "bild", "bild": "data/lernen/holzschutz/bilder/pilz-1-frage.jpg"}
        (ordner / "karten.json").write_text(json.dumps(karten))
        self.module["hs"] = lernmodell.Modul(ordner)
        _, n = self.starten()
        self.assertEqual(n.dateien, ["data/lernen/holzschutz/bilder/pilz-1-frage.jpg"])


if __name__ == "__main__":
    unittest.main()
