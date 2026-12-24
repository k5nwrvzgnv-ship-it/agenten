import subprocess
import tempfile
import unittest
from pathlib import Path

from agentkit import sprache, vorgaenge
from pruefung import nacht

ROT = "ok      Tests uni (Ran 3 tests)\nFEHLER  Tests lia/chat\nAssertionError: 1 != 2\nok      Linter ruff\n" \
      "NICHT GRÜN: erst reparieren, dann committen.\n"


def attrappe(code=0, aus="ALLES GRÜN\n", fehler=None):
    aufrufe = []

    def laufen(cmd, **kw):
        aufrufe.append((cmd, kw))
        if fehler:
            raise fehler
        return subprocess.CompletedProcess(cmd, code, aus, "")
    laufen.aufrufe = aufrufe
    return laufen


class NachtTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.sperre = Path(self.tmp.name) / "commit.sperre"
        self.basis = Path(self.tmp.name) / "vorgaenge"

    def tearDown(self):
        self.tmp.cleanup()

    def nacht(self, code=0, aus="ALLES GRÜN\n", **kw):
        laufen = attrappe(code, aus, **kw)
        self.assertEqual(nacht.main(laufen, self.sperre, self.basis), 0)
        return laufen

    def offen(self):
        return {v["schluessel"]: v for v in vorgaenge.offene(self.basis)}

    def test_gruen_kein_vorgang(self):
        laufen = self.nacht()
        self.assertEqual(self.offen(), {})
        cmd, kw = laufen.aufrufe[0]
        self.assertEqual(cmd, [str(nacht.REPO / "pruefen.sh")])  # ohne Angaben = alles
        self.assertEqual(kw["timeout"], nacht.ZEITLIMIT_S)

    def test_rot_haelt_fehlerzeilen_fest(self):
        self.nacht(1, ROT)
        (v,) = self.offen().values()
        self.assertEqual(v["schluessel"], "pruefung:tests-lia-chat")
        self.assertIn("FEHLER  Tests lia/chat", v["details"])
        self.assertIn("AssertionError", v["details"])
        self.assertNotIn("Tests uni", v["details"])
        self.assertTrue(v["diagnose"])

    def test_24_naechte_derselbe_fehler_verdecken_keinen_neuen(self):
        for _ in range(23):
            self.nacht(1, ROT)
        self.nacht(1, "FEHLER  Tests shared/telegram\nKeyError\n" + ROT)
        self.assertEqual({k: v["anzahl"] for k, v in self.offen().items()},
                         {"pruefung:tests-lia-chat": 24, "pruefung:tests-shared-telegram": 1})

    def test_teil_wieder_gruen_schliesst_nur_diesen(self):
        self.nacht(1, "FEHLER  Tests shared/telegram\nKeyError\n" + ROT)
        self.nacht(1, ROT)
        self.assertEqual(list(self.offen()), ["pruefung:tests-lia-chat"])
        self.nacht()
        self.assertEqual(self.offen(), {})
        self.assertEqual(len(vorgaenge.erledigte(self.basis)), 2)

    def test_abbruch_schliesst_nichts(self):
        self.nacht(1, ROT)
        self.nacht(fehler=subprocess.TimeoutExpired("x", 1))
        offen = self.offen()
        self.assertEqual(set(offen), {"pruefung:tests-lia-chat", nacht.ABBRUCH})
        self.assertIn("abgebrochen", offen[nacht.ABBRUCH]["details"])

    def test_langer_auszug_behaelt_das_ende(self):
        self.nacht(1, "FEHLER  Tests uni\n" + "Zeile lang\n" * 3000 + "AssertionError: Schluss\n")
        (v,) = self.offen().values()
        self.assertLessEqual(len(v["details"]), vorgaenge.MAX_DETAILS)
        self.assertTrue(v["details"].endswith("AssertionError: Schluss"))
        self.assertTrue(v["details"].startswith("FEHLER  Tests uni\n"))

    def test_schluessel(self):
        self.assertEqual(nacht.schluessel("Tests Schichtplan Welle"), "pruefung:tests-schichtplan-welle")
        self.assertEqual(nacht.schluessel("Schreibschutz für Öl"), "pruefung:schreibschutz-fuer-oel")

    def test_sprache(self):
        self.nacht(1, ROT)
        self.nacht(fehler=subprocess.TimeoutExpired("x", 1))
        for v in self.offen().values():
            self.assertEqual(sprache.pruefen(vorgaenge.text_neu(v), sprache.JAN), [], v["titel"])


nacht.logger.disabled = True  # die nachgestellten Fehler sollen nicht in der Ausgabe von pruefen.sh stehen

if __name__ == "__main__":
    unittest.main()
