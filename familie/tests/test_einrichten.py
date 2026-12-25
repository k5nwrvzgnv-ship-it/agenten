import stat
import tempfile
import unittest
from pathlib import Path

from agentkit import config

import einrichten


class TestSpeichern(unittest.TestCase):
    def setUp(self):
        self.env = Path(tempfile.mkdtemp()) / ".env"

    def test_rechte_und_wieder_lesbar(self):
        werte = {"FAMILIE_BOT_TOKEN": "1:a=b#c", "FAMILIE_NUTZER": "Jan:1,Lia:2"}
        einrichten.speichern(werte, self.env)
        self.assertEqual(stat.S_IMODE(self.env.stat().st_mode), 0o600)
        self.assertEqual(config.lies_env(self.env), werte)

    def test_zeilenumbruch_wird_abgelehnt(self):
        with self.assertRaises(ValueError):
            einrichten.speichern({"A": "x\nB=1"}, self.env)
        self.assertFalse(self.env.exists())


if __name__ == "__main__":
    unittest.main()
