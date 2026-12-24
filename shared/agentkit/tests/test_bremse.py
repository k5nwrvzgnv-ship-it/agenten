import tempfile
import unittest
from pathlib import Path

from agentkit import bremse, sprache, vorgaenge


class BremseTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.datei, self.basis = Path(tmp.name) / "bremse.json", Path(tmp.name) / "vorgaenge"

    def lauf(self, ok, jetzt, wer="uni"):
        bremse.vermerken(wer, ok, "kaputt", jetzt, self.datei, self.basis)
        return (bremse.pausiert_bis(wer, jetzt, self.datei) or jetzt) - jetzt

    def test_wachsende_wartezeit_bis_ein_versuch_am_tag(self):
        jetzt, abstaende = 1000.0, []
        for _ in range(12):
            abstand = self.lauf(False, jetzt)
            abstaende.append(abstand / 3600)
            jetzt += abstand + 1
        self.assertEqual(abstaende, [0, 0, 0.25, 0.5, 1, 2, 4, 8, 16, 24, 24, 24])
        (v,) = vorgaenge.offene(self.basis)
        self.assertEqual(v["schluessel"], "laeufe:uni")

    def test_zwei_fehler_sind_zufall(self):
        self.lauf(False, 1000.0)
        self.lauf(False, 1001.0)
        self.assertEqual(self.lauf(True, 1002.0), 0)
        self.lauf(False, 1003.0)
        self.assertEqual(vorgaenge.offene(self.basis), [])

    def test_ein_guter_lauf_loest_die_bremse(self):
        for i in range(5):
            self.lauf(False, 1000.0 + i)
        self.assertGreater(self.lauf(False, 1010.0), 0)
        self.assertEqual(self.lauf(True, 1011.0), 0)
        self.assertEqual(vorgaenge.offene(self.basis), [])

    def test_agenten_bremsen_sich_nicht_gegenseitig(self):
        for i in range(4):
            self.lauf(False, 1000.0 + i, "lia/recherche")
        self.assertIsNone(bremse.pausiert_bis("uni", 1010.0, self.datei))
        self.assertIsNotNone(bremse.pausiert_bis("lia/recherche", 1010.0, self.datei))
        (v,) = vorgaenge.offene(self.basis)
        self.assertEqual(v["titel"], "Recherche (Lia) kommt nicht weiter")
        self.assertEqual(sprache.pruefen(vorgaenge.text_neu(v), sprache.JAN), [])


if __name__ == "__main__":
    unittest.main()
