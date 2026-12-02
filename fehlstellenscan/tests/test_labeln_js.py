"""labeln.js in Node (tests/js/): Dauerspeicher für Form, Maß, Mitte und Pfad bleibt richtig, auch wenn Punkte an Ort
und Stelle geändert werden; Pfad gerundet; Entwurf ruht ohne Änderung (Tempo, Jan 02.12.2026). Ohne Node übersprungen."""

import json
import shutil
import subprocess
import unittest
from pathlib import Path

ORDNER = Path(__file__).resolve().parent
SEITE = ORDNER.parent / "aufnahme" / "seite"


@unittest.skipUnless(shutil.which("node"), "node fehlt")
class Zwischenspeicher(unittest.TestCase):
    def test_gemerkt_gleich_frisch(self):
        lauf = subprocess.run(["node", str(ORDNER / "js" / "labeln_zwischenspeicher.mjs"), str(SEITE)],
                              capture_output=True, text=True, timeout=60)
        self.assertEqual(lauf.returncode, 0, lauf.stderr[-2000:])
        erg = json.loads(lauf.stdout.strip().splitlines()[-1])
        self.assertEqual(len(erg), 10, erg)
        for name, ok in erg.items():
            with self.subTest(name):
                self.assertTrue(ok, name)


if __name__ == "__main__":
    unittest.main()
