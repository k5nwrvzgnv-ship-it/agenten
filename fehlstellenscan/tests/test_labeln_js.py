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


@unittest.skipUnless(shutil.which("node"), "node fehlt")
class Kurve(unittest.TestCase):
    """spline, stueck und ohneSchlaufen in labeln.js rechnen wie linien.py (Jan 02.12.2026, Schlaufen bei Rissen)."""

    def test_gleich_wie_python(self):
        import sys
        sys.path.insert(0, str(SEITE.parent))
        import linien as li
        b004 = [[1820.0, 2711.9], [1808.3, 2379.2], [1746.1, 1503.8], [1727.7, 542.7], [1714.2, 477.2], [1685.7, 8.4]]
        linien = [b004, [[0, 0], [50, 0], [52, 6], [0, 8]], [[0, 0], [30, 30], [30, 30], [60, 0]], [[5, 5], [9, 7]]]
        roh = li.ohne_schlaufen                     # Umrisse mit Schlaufen: ohne_schlaufen kurz abschalten
        li.ohne_schlaufen = lambda p, runden=50: p
        try:
            umrisse = [li.umriss(p, 10) for p in linien[1:]]
        finally:
            li.ohne_schlaufen = roh
        umrisse.append([[0, 0], [10, 0], [10, 10], [6, 10], [4, 12], [5, 13], [5, 10], [0, 10]])
        ein = {"spline": [[p, 3] for p in linien], "stueck": [[b004, s, 3] for s in range(len(b004) - 1)],
               "schlaufen": umrisse}
        lauf = subprocess.run(["node", str(ORDNER / "js" / "labeln_kurve.mjs"), str(SEITE)], input=json.dumps(ein),
                              capture_output=True, text=True, timeout=60)
        self.assertEqual(lauf.returncode, 0, lauf.stderr[-2000:])
        aus = json.loads(lauf.stdout)

        def gleich(a, b):
            self.assertEqual(len(a), len(b))
            for q, r in zip(a, b, strict=True):
                self.assertAlmostEqual(q[0], r[0], places=6)
                self.assertAlmostEqual(q[1], r[1], places=6)

        for (p, s), js in zip(ein["spline"], aus["spline"], strict=True):
            gleich(li.spline(p, s).tolist(), js)
        voll = li.spline(b004, 3).tolist()
        stuecke = [q for i, js in enumerate(aus["stueck"]) for q in (js if i == 0 else js[1:])]
        gleich(voll, stuecke)                                   # Stücke ergeben zusammen die ganze Kurve
        for p, js in zip(umrisse, aus["schlaufen"], strict=True):
            gleich(li.ohne_schlaufen(p), js)


if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(shutil.which("node"), "node fehlt")
class Stift(unittest.TestCase):
    """Stift-Strich in labeln.js (Jan 02.12.2026, iPad mit Pencil): geschlossen heißt Umriss, offen heißt Riss-Linie,
    ausgedünnt mit dp, Überstand über den Anfang abgeschnitten, Tupfer zählt nicht; Mittelpunkt ins nächste Stück."""

    def test_striche(self):
        lauf = subprocess.run(["node", str(ORDNER / "js" / "labeln_stift.mjs"), str(SEITE)],
                              capture_output=True, text=True, timeout=60)
        self.assertEqual(lauf.returncode, 0, lauf.stderr[-2000:])
        erg = json.loads(lauf.stdout.strip().splitlines()[-1])
        self.assertEqual(len(erg), 10, erg)
        for name, ok in erg.items():
            with self.subTest(name):
                self.assertTrue(ok, name)


@unittest.skipUnless(shutil.which("node"), "node fehlt")
class Durchmesser(unittest.TestCase):
    """Kleinster Durchmesser wie mit der Schieblehre über die konvexe Hülle (Jan 04.12.2026, Messlinie ragte über den
    Umriss): richtige Breite, beide Linienenden auf der Hülle, nie breiter als die alte Rechnung in 2-Grad-Schritten."""

    def test_formen(self):
        lauf = subprocess.run(["node", str(ORDNER / "js" / "labeln_mass.mjs"), str(SEITE)],
                              capture_output=True, text=True, timeout=60)
        self.assertEqual(lauf.returncode, 0, lauf.stderr[-2000:])
        erg = json.loads(lauf.stdout.strip().splitlines()[-1])
        self.assertEqual(len(erg), 8, erg)
        for name, ok in erg.items():
            with self.subTest(name):
                self.assertTrue(ok, name)
