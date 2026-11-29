"""Kacheln für die Risse der KI-Sicht (aufnahme/kacheln.py): Raster, Umrechnen, Doppelte zusammenführen."""

import unittest

import claudelabel as cl
from aufnahme import kacheln as kc


def riss(x0, y0, x1, y1, breite=0.01):
    """Senkrechter Riss als Objekt mit Linie l, Breite w und Umriss p (Anteile)."""
    return {"k": 4, "ok": False, "l": [[x0, y0], [x1, y1]], "w": breite,
            "p": [[x0 - breite / 2, y0], [x0 + breite / 2, y0], [x1 + breite / 2, y1], [x1 - breite / 2, y1]]}


class Raster(unittest.TestCase):
    def test_vier_kacheln_decken_alles_und_ueberlappen(self):
        r = kc.raster(2547, 2721)
        self.assertEqual(len(r), 4)
        self.assertEqual((r[0][0], r[0][1]), (0, 0))
        for x0, y0, b, h in r:
            self.assertLessEqual(x0 + b, 2547)
            self.assertLessEqual(y0 + h, 2721)
            self.assertLess(b, 2547)
        self.assertEqual(r[3][0] + r[3][2], 2547)                       # rechte untere Kachel endet am Rand
        self.assertEqual(r[3][1] + r[3][3], 2721)
        self.assertGreater(r[0][0] + r[0][2], r[1][0])                  # Überlappung links/rechts
        self.assertEqual((r[0][2], r[0][3]), (1465, 1565))              # wie in der Messung

    def test_rissklassen_wie_im_prompt(self):
        self.assertEqual(kc.RISS, cl.RISS)

    def test_riss_gewaehlt(self):
        klassen = {"klassen": [{"id": 1, "schluessel": "live_knot", "aktiv": True},
                               {"id": 4, "schluessel": "crack", "aktiv": True},
                               {"id": 5, "schluessel": "riss_klebefuge", "aktiv": False}]}
        self.assertTrue(kc.riss_gewaehlt(klassen, None))
        self.assertTrue(kc.riss_gewaehlt(klassen, [4]))
        self.assertFalse(kc.riss_gewaehlt(klassen, [1]))
        self.assertFalse(kc.riss_gewaehlt(klassen, [5]))                # gewählt, aber nicht aktiv
        klassen["klassen"][1]["aktiv"] = False
        self.assertFalse(kc.riss_gewaehlt(klassen, None))


class Umrechnen(unittest.TestCase):
    def test_zurueck_auf_das_ganze_foto(self):
        kachel = (500, 1000, 1000, 1000)                                # in einem 2000 x 4000 Zuschnitt
        o = kc.zurueck([riss(0.5, 0.0, 0.5, 1.0, 0.02)], kachel, 2000, 4000)[0]
        self.assertEqual(o["l"], [[0.5, 0.25], [0.5, 0.5]])
        self.assertAlmostEqual(o["w"], 0.01)                            # 0,02 der Kachelbreite = 0,01 des Fotos
        self.assertEqual(o["p"][0], [round((500 + 0.49 * 1000) / 2000, 6), 0.25])
        self.assertEqual(o["k"], 4)

    def test_ohne_linie_nur_umriss(self):
        o = kc.zurueck([{"k": 4, "ok": False, "p": [[0, 0], [1, 0], [1, 1]]}], (0, 0, 500, 500), 1000, 1000)[0]
        self.assertEqual(o["p"], [[0.0, 0.0], [0.5, 0.0], [0.5, 0.5]])
        self.assertNotIn("l", o)


class Zusammen(unittest.TestCase):
    def test_derselbe_riss_aus_zwei_kacheln_wird_einer(self):
        gross, klein = riss(0.30, 0.1, 0.30, 0.6), riss(0.302, 0.4, 0.302, 0.6)      # klein liegt auf gross
        aus = kc.zusammen([[gross], [klein]], 2000, 2000)
        self.assertEqual(aus, [gross])

    def test_verschiedene_risse_bleiben(self):
        a, b = riss(0.30, 0.1, 0.30, 0.6), riss(0.60, 0.1, 0.60, 0.6)
        self.assertEqual(len(kc.zusammen([[a], [b]], 2000, 2000)), 2)

    def test_gleiche_kachel_wird_nie_zusammengefuehrt(self):
        a, b = riss(0.30, 0.1, 0.30, 0.6), riss(0.302, 0.4, 0.302, 0.6)
        self.assertEqual(len(kc.zusammen([[a, b]], 2000, 2000)), 2)

    def test_leer(self):
        self.assertEqual(kc.zusammen([[], []], 2000, 2000), [])


if __name__ == "__main__":
    unittest.main()
