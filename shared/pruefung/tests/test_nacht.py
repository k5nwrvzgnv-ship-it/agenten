import subprocess
import tempfile
import unittest
from pathlib import Path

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
        self.meldungen = []

    def tearDown(self):
        self.tmp.cleanup()

    def melden(self, agent, text):
        self.meldungen.append((agent, text))

    def test_gruen_keine_meldung(self):
        laufen = attrappe()
        self.assertEqual(nacht.main(self.melden, laufen, self.sperre), 0)
        self.assertEqual(self.meldungen, [])
        cmd, kw = laufen.aufrufe[0]
        self.assertEqual(cmd, [str(nacht.REPO / "pruefen.sh")])  # ohne Angaben = alles
        self.assertEqual(kw["timeout"], nacht.ZEITLIMIT_S)

    def test_rot_meldet_fehlerzeilen(self):
        nacht.main(self.melden, attrappe(1, ROT), self.sperre)
        agent, text = self.meldungen[0]
        self.assertEqual(agent, "pruefung")
        self.assertIn("FEHLER  Tests lia/chat", text)
        self.assertIn("AssertionError", text)
        self.assertNotIn("Tests uni", text)

    def test_zeitlimit_meldet(self):
        nacht.main(self.melden, attrappe(fehler=subprocess.TimeoutExpired("x", 1)), self.sperre)
        self.assertIn("abgebrochen", self.meldungen[0][1])

    def test_auszug_gekuerzt(self):
        text = nacht.fehlerauszug("FEHLER x\n" + "Zeile lang\n" * 1000, max_zeichen=100)
        self.assertLessEqual(len(text), 140)
        self.assertTrue(text.endswith("[gekürzt, ganzer Lauf im Log]"))


if __name__ == "__main__":
    unittest.main()
