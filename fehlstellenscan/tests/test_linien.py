"""Risse als Linie: Umriss aus Linie, Linien aus Masken (Gabelung trennt), Umwandeln offener Vorlabel."""
import sys
import unittest
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "aufnahme"))
import linien as li  # noqa: E402


def strich(maske, a, b, dicke):
    cv2.line(maske, a, b, 1, dicke)


def kreuzungen(p, geschlossen=True) -> int:
    """Zahl der echten Kreuzungen nicht benachbarter Strecken eines Linienzugs (geschlossen: Umriss)."""
    n = len(p)
    seg = [(p[i], p[(i + 1) % n]) for i in range(n if geschlossen else n - 1)]
    return sum(li._schnitt(*seg[i], *seg[j]) is not None for i in range(len(seg)) for j in range(i + 2, len(seg))
               if not (geschlossen and i == 0 and j == len(seg) - 1))


def flaeche(p) -> float:
    return 0.5 * sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1], strict=True))


class TestUmriss(unittest.TestCase):
    def test_gerade_linie_gibt_band(self):
        p = np.array(li.umriss([[10, 50], [90, 50]], 6))
        self.assertAlmostEqual(p[:, 1].min(), 47, delta=0.1)
        self.assertAlmostEqual(p[:, 1].max(), 53, delta=0.1)
        self.assertAlmostEqual(p[:, 0].min(), 7, delta=0.2)          # runde Enden
        self.assertAlmostEqual(p[:, 0].max(), 93, delta=0.2)

    def test_mindestbreite(self):
        p = np.array(li.umriss([[0, 0], [50, 0]], 0.5, li.MIN_BREITE_PX))
        self.assertAlmostEqual(p[:, 1].max() - p[:, 1].min(), li.MIN_BREITE_PX, delta=0.05)

    def test_spline_geht_durch_die_punkte(self):
        pts = [[0, 0], [30, 20], [60, 0]]
        s = li.spline(pts, 1)
        for q in pts:
            self.assertLess(np.hypot(*(s - q).T).min(), 1e-6)

    def test_ungleiche_abstaende_ohne_schlaufe(self):
        """Echte Vorlabel-Linie (B004 S4 08, Pixel): kurzes Stück zwischen langen, die gleichmäßige Kurve schlug dort
        eine Schlaufe (Jan 02.12.2026)."""
        pts = [[1820.0, 2711.9], [1808.3, 2379.2], [1746.1, 1503.8], [1727.7, 542.7], [1714.2, 477.2], [1685.7, 8.4]]
        s = li.spline(pts, 2).tolist()
        self.assertEqual(kreuzungen(s, geschlossen=False), 0)
        ys = [y for _, y in s]
        self.assertTrue(all(b <= a + 1e-9 for a, b in zip(ys, ys[1:], strict=False)))   # läuft nie zurück
        self.assertEqual(kreuzungen(li.umriss(pts, 15.1)), 0)

    def test_enge_kurve_ohne_kreuzung(self):
        """Knick enger als die halbe Breite (von Hand gezeichnet): die Innenseite faltet sich, die Schlaufe fällt weg."""
        for pts in ([[0, 0], [50, 0], [52, 6], [0, 8]], [[0, 0], [40, 0], [44, 3], [40, 6], [80, 6]]):
            with self.subTest(pts):
                p = li.umriss(pts, 10)
                self.assertEqual(kreuzungen(p), 0)
                self.assertGreater(abs(flaeche(p)), 0.8 * 10 * li.laenge(pts))   # Fläche bleibt

    def test_ohne_schlaufen_schneidet_die_kleine_schlaufe(self):
        p = [[0, 0], [10, 0], [10, 10], [6, 10], [4, 12], [5, 13], [5, 10], [0, 10]]    # kleine Schlaufe oben
        q = li.ohne_schlaufen(p)
        self.assertEqual(kreuzungen(q), 0)
        self.assertAlmostEqual(abs(flaeche(q)), 100, delta=1)
        self.assertEqual(li.ohne_schlaufen([[0, 0], [1, 0], [1, 1], [0, 1]]), [[0, 0], [1, 0], [1, 1], [0, 1]])

    def test_objekt_umriss_in_anteilen(self):
        p = li.objekt_umriss([[0.1, 0.5], [0.9, 0.5]], 0.01, 1000, 500)
        self.assertTrue(all(0 <= u <= 1 and 0 <= v <= 1 for u, v in p))
        self.assertAlmostEqual(max(v for _, v in p) - min(v for _, v in p), 10 / 500, delta=1e-3)


class TestLinien(unittest.TestCase):
    def test_gerader_riss_eine_linie_mit_breite(self):
        m = np.zeros((100, 300), np.uint8)
        strich(m, (20, 50), (280, 55), 7)
        gefunden = li.linien(m > 0)
        self.assertEqual(len(gefunden), 1)
        pts, b = gefunden[0]
        self.assertAlmostEqual(b, 7, delta=2)
        xs = [x for x, _ in pts]
        self.assertLess(min(xs), 30)
        self.assertGreater(max(xs), 270)
        self.assertLessEqual(len(pts), 6)

    def test_gabelung_gibt_zwei_risse(self):
        """Y: Stamm läuft gerade in einen Ast weiter, der abzweigende wird ein eigener Riss, der am Knoten endet."""
        m = np.zeros((300, 300), np.uint8)
        strich(m, (150, 20), (150, 150), 5)
        strich(m, (150, 150), (160, 280), 5)        # fast gerade weiter
        strich(m, (150, 150), (270, 230), 5)        # Abzweig
        gefunden = li.linien(m > 0)
        self.assertEqual(len(gefunden), 2)
        lang, kurz = gefunden[0][0], gefunden[1][0]
        self.assertLess(min(y for _, y in lang), 30)
        self.assertGreater(max(y for _, y in lang), 270)
        ende = min(kurz, key=lambda q: np.hypot(q[0] - 150, q[1] - 150))
        self.assertLess(np.hypot(ende[0] - 150, ende[1] - 150), 6)   # Abzweig endet am Knoten

    def test_kurze_aeste_fallen_weg(self):
        m = np.zeros((100, 300), np.uint8)
        strich(m, (20, 50), (280, 50), 9)
        m[40:60, 100:104] = 1                       # Beule, gibt im Skelett einen kurzen Ast
        self.assertEqual(len(li.linien(m > 0)), 1)

    def test_leer(self):
        self.assertEqual(li.linien(np.zeros((10, 10), bool)), [])


class TestUmwandeln(unittest.TestCase):
    def test_nur_offene_linienklassen(self):
        band = [[0.1, 0.48], [0.9, 0.48], [0.9, 0.52], [0.1, 0.52]]
        objekte = [{"k": 4, "ok": False, "p": band, "q": "claude", "a": "vorlabel"},
                   {"k": 4, "ok": True, "p": band},
                   {"k": 0, "ok": False, "p": band}]
        neu, zahl = li.umwandeln(objekte, 400, 200, {4})
        self.assertEqual(zahl, 1)
        self.assertEqual([("l" in o, o["k"]) for o in neu], [(True, 4), (False, 4), (False, 0)])
        o = neu[0]
        self.assertEqual((o["q"], o["a"], o["ok"]), ("claude", "vorlabel", False))
        self.assertAlmostEqual(o["w"] * 400, 8, delta=2)
        self.assertTrue(all(0 <= u <= 1 and 0 <= v <= 1 for u, v in o["l"] + o["p"]))
        self.assertEqual(li.umwandeln(neu, 400, 200, {4})[1], 0)     # zweimal ändert nichts


if __name__ == "__main__":
    unittest.main()
