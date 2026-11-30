"""Klebefugen-Raster (aufnahme/fugen.py): Schar, Finder, Lamellendicke am Balken, Vorschlag über den Server."""

import io
import math
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from aufnahme import fugen as fu
from aufnahme import server as s
from aufnahme import zugang as z


def holz(h=500, b=800, winkel=0.0, lagen=(), seed=3, staerke=0.15):
    """Graues Holz mit Maserung und Rauschen, dunkle Fugen bei den Versätzen `lagen` (px zur Mitte)."""
    r = np.random.default_rng(seed)
    ys, xs = np.mgrid[0:h, 0:b]
    w = math.radians(winkel)
    s_ = -(xs - b / 2) * math.sin(w) + (ys - h / 2) * math.cos(w)
    g = 0.6 + 0.05 * np.sin(xs / 9) + r.normal(0, 0.06, (h, b))
    for x in lagen:
        g -= staerke * np.exp(-((s_ - x) ** 2) / 1.5)
    return np.clip(g, 0, 1)


class Geometrie(unittest.TestCase):
    def test_bsh_aus_holzart(self):
        self.assertTrue(fu.ist_bsh("Fichte BSH"))
        self.assertTrue(fu.ist_bsh("brettschichtholz"))
        self.assertFalse(fu.ist_bsh("Fichte"))
        self.assertFalse(fu.ist_bsh(None))
        self.assertFalse(fu.ist_bsh("Abschnitt"))           # bsh nur als eigenes Wort

    def test_lamelle_pruefen(self):
        self.assertEqual(fu.lamelle_pruefen(40), 40.0)
        self.assertEqual(fu.lamelle_pruefen(33.333), 33.3)
        self.assertIsNone(fu.lamelle_pruefen(None))
        for falsch in (0, 2, 1000, True, "40"):
            with self.assertRaises(ValueError):
                fu.lamelle_pruefen(falsch)

    def test_waagrechte_schar(self):
        linien = fu.schar(200, 100, 0, 40, 0)
        self.assertEqual([round(l_[0][1], 6) for l_ in linien], [10, 50, 90])
        for l_ in linien:
            self.assertEqual((l_[0][0], l_[1][0]), (0, 200))

    def test_senkrechte_schar_und_versatz(self):
        linien = fu.schar(200, 100, 90, 50, 10)
        xs = sorted(round(l_[0][0], 6) for l_ in linien)
        self.assertEqual(xs, [40, 90, 140, 190])               # n = (-1, 0): Versatz 10 heißt x = 100 - 10
        for l_ in linien:
            self.assertEqual(sorted(round(p[1], 6) for p in l_), [0, 100])

    def test_schraege_schar_bleibt_im_bild(self):
        linien = fu.schar(300, 200, 7, 25, 3)
        self.assertGreater(len(linien), 6)
        for l_ in linien:
            for x, y in l_:
                self.assertTrue(-1e-9 <= x <= 300 + 1e-9 and -1e-9 <= y <= 200 + 1e-9)
            w = math.degrees(math.atan2(l_[1][1] - l_[0][1], l_[1][0] - l_[0][0]))
            self.assertAlmostEqual(w, 7, places=6)
        mitte = [((a[0] + b[0]) / 2 - 150, (a[1] + b[1]) / 2 - 100) for a, b in linien]
        n = (-math.sin(math.radians(7)), math.cos(math.radians(7)))
        lagen = [m[0] * n[0] + m[1] * n[1] for m in mitte]
        self.assertTrue(all(abs((x - 3) / 25 - round((x - 3) / 25)) < 1e-9 for x in lagen))
        self.assertEqual(lagen, sorted(lagen))

    def test_kurze_eckstuecke_fallen_weg(self):
        alle, lang = fu.schar(100, 100, 45, 10), fu.schar(100, 100, 45, 10, min_laenge=20)
        self.assertLess(len(lang), len(alle))
        self.assertTrue(all(math.dist(*l_) > 20 for l_ in lang))
        with self.assertRaises(ValueError):
            fu.schar(100, 100, 0, 0)


class Finder(unittest.TestCase):
    LAGEN = [7 + 45 * k for k in range(-6, 6)]

    def test_findet_schraege_fugen_ohne_bekannte_dicke(self):
        e = fu.finden(holz(winkel=3, lagen=self.LAGEN))
        self.assertIsNotNone(e)
        self.assertAlmostEqual(e["winkel"], 3, delta=0.5)
        self.assertAlmostEqual(e["abstand"], 45, delta=1)
        self.assertEqual(e["art"], "dunkel")
        innen = [x for x in self.LAGEN if -230 < x < 230]
        for x in innen:
            self.assertTrue(any(abs(x - y) <= 1.5 for y in e["lagen"]), (x, e["lagen"]))

    def test_senkrechte_fugen(self):
        e = fu.finden(holz(h=600, b=600, winkel=90, lagen=[-150, -90, -30, 30, 90, 150]), abstand_px=60)
        self.assertIsNotNone(e)
        self.assertAlmostEqual(e["winkel"] % 180, 90, delta=0.6)
        self.assertAlmostEqual(e["abstand"], 60, delta=1.5)

    def test_dickere_randlamelle_wird_einzeln_getroffen(self):
        """Felix 28.11.2026: Randlamellen sind manchmal anders dick als die inneren."""
        lagen = [-150, -100, -50, 0, 50, 100, 165]                # letzte Lamelle 65 statt 50
        e = fu.finden(holz(h=420, b=700, lagen=lagen), abstand_px=50)
        self.assertIsNotNone(e)
        self.assertTrue(any(abs(y - 165) <= 1.5 for y in e["lagen"]), e["lagen"])

    def test_helle_fugen(self):
        e = fu.finden(holz(lagen=self.LAGEN, staerke=-0.2))
        self.assertIsNotNone(e)
        self.assertEqual(e["art"], "hell")

    def test_ohne_fugen_kein_vorschlag(self):
        for seed in (1, 2, 3):
            self.assertIsNone(fu.finden(holz(seed=seed)))

    def test_vorschlag_in_anteilen_und_mm(self):
        bild = Image.fromarray((holz(h=500, b=800, lagen=self.LAGEN) * 255).astype(np.uint8))
        with tempfile.TemporaryDirectory() as d:
            pfad = Path(d) / "z.jpg"
            bild.save(pfad, quality=95)
            v = fu.vorschlag(pfad, laengs_mm=400)              # 0,5 mm je px: 45 px = 22,5 mm
        self.assertAlmostEqual(v["abstand"], 45 / 800, delta=0.002)
        self.assertAlmostEqual(v["lamelle_mm"], 22.5, delta=0.6)
        self.assertEqual(v["breite_px"], 800)


def jpeg_mit_fugen() -> bytes:
    a = (holz(h=800, b=1200, lagen=[-300, -200, -100, 0, 100, 200, 300]) * 255).astype(np.uint8)
    puffer = io.BytesIO()
    Image.fromarray(a).convert("RGB").save(puffer, "JPEG", quality=95)
    return puffer.getvalue()


class AmBalken(unittest.TestCase):
    def test_lamelle_merken_und_vorschlag_holen(self):
        with tempfile.TemporaryDirectory() as d:
            w = s.Werk(Path(d))
            w.kette.python = Path(sys.executable)
            b = w.balken_speichern({"holzart": "Fichte BSH", "name": "Test"})
            w.hochladen(b["id"], "1", jpeg_mit_fugen(), "jan")
            bild = w.kette.bilder()[0]
            self.assertTrue(bild["bsh"])
            self.assertIsNone(bild["lamelle_mm"])
            self.assertEqual(w.lamelle_setzen({"balken": b["id"], "lamelle_mm": 42})["vorher"], None)
            self.assertEqual(w.kette.bilder()[0]["lamelle_mm"], 42.0)
            with self.assertRaises(ValueError):
                w.lamelle_setzen({"balken": b["id"], "lamelle_mm": 1})
            w.lamelle_setzen({"balken": b["id"], "lamelle_mm": None})
            self.assertIsNone(w.kette.bilder()[0]["lamelle_mm"])
            self.assertIsNone(w.kette.bilder()[0]["fugen_winkel"])
            w.lamelle_setzen({"balken": b["id"], "lamelle_mm": 40, "winkel": 90})        # Ausrichtung gemerkt
            self.assertEqual((w.kette.bilder()[0]["fugen_winkel"], w.kette.bilder()[0]["lamelle_mm"]), (90.0, 40.0))
            w.lamelle_setzen({"balken": b["id"], "lamelle_mm": 40})                      # ohne Winkel: bleibt
            self.assertEqual(w.kette.bilder()[0]["fugen_winkel"], 90.0)
            with self.assertRaises(ValueError):
                w.lamelle_setzen({"balken": b["id"], "lamelle_mm": 40, "winkel": 400})
            w.lamelle_setzen({"balken": b["id"], "lamelle_mm": None})
            e = w.kette.fugen(bild["name"])
            self.assertTrue(e["bsh"])
            v = e["vorschlag"]
            self.assertIsNotNone(v)
            self.assertAlmostEqual(v["abstand"], 100 / 1200, delta=0.004)
            self.assertIs(w.kette.fugen(bild["name"]), e)              # gemerkt

    def test_weg_braucht_labelrecht(self):
        self.assertIn("/api/lamelle", z.POST_WEGE)
        self.assertIn("/api/lamelle", s.mac_wege(s.Werk(Path(tempfile.mkdtemp()))))


if __name__ == "__main__":
    unittest.main()
