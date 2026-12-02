"""Rasterung der 3D-Ansichten (konstruktion.ansicht3d) ohne CAD: Würfel aus Dreiecken."""

import unittest

import numpy as np

from konstruktion import ansicht3d as a3


def wuerfel(x0=0.0, kante=10.0):
    p = np.array([(x0 + x, y, z) for x in (0, kante) for y in (0, kante) for z in (0, kante)], float)
    # Ecken-Index: 4*x + 2*y + z
    flaechen = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    t = np.array([d for a, b, c, d4 in flaechen for d in ((a, b, c), (a, c, d4))], int)
    return p, t


class TestRastern(unittest.TestCase):
    def test_draufsicht_fuellt_quadrat_und_tiefe(self):
        p, t = wuerfel()
        basis = a3.blickbasis((0, 0, -1), oben=(0, 1, 0))
        b = a3.rastern(p, t, np.full((len(t), 3), 0.5), np.zeros(len(t), int), basis, 100, 100, rand=0.1)
        innen = b["id"] == 0
        self.assertAlmostEqual(innen.mean(), 0.64, delta=0.03)  # 80 x 80 Pixel von 100 x 100
        # Oberseite z = 10 liegt dem Auge am nächsten: Tiefe w = -z
        self.assertAlmostEqual(float(b["tiefe"][50, 50]), -10.0, places=6)

    def test_verdeckung_vorderer_koerper_gewinnt(self):
        p1, t1 = wuerfel()
        p2, t2 = wuerfel()
        p2[:, 2] += 20  # zweiter Würfel darüber, näher am Auge
        p = np.vstack([p1, p2])
        t = np.vstack([t1, t2 + len(p1)])
        ids = np.r_[np.zeros(len(t1), int), np.ones(len(t2), int)]
        basis = a3.blickbasis((0, 0, -1), oben=(0, 1, 0))
        b = a3.rastern(p, t, np.full((len(t), 3), 0.5), ids, basis, 50, 50)
        self.assertEqual(int(b["id"][25, 25]), 1)

    def test_kanten_nur_am_umriss_bei_schraeger_flaeche(self):
        p, t = wuerfel(kante=40.0)
        basis = a3.blickbasis((1, -1.2, -0.9))
        b = a3.rastern(p, t, np.full((len(t), 3), 0.5), np.zeros(len(t), int), basis, 200, 200)
        k = a3.kanten(b)
        innen = b["id"] == 0
        # schräg gesehene Flächen dürfen nicht flächig als Kante gelten
        self.assertLess(k[innen].mean(), 0.15)
        self.assertTrue(k[innen].any())  # Würfelkanten sind da

    def test_zuschneiden(self):
        rgb = np.full((50, 60, 3), 255, np.uint8)
        rgb[10:20, 30:35] = 0
        self.assertEqual(a3.zuschneiden(rgb, 2).shape[:2], (14, 9))

    def test_farbe_tragrolle(self):
        self.assertEqual(a3.farbe_fuer("kauf", "Tragrolle Ø50 EL 300"), a3.FARBEN["rolle"])
        self.assertEqual(a3.farbe_fuer("holz", "Kantholz"), a3.FARBEN["holz"])


if __name__ == "__main__":
    unittest.main()
