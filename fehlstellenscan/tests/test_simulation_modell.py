"""Tests für simulation/modell.py (3D-Modell von Henris Scanner mit Linearführung)."""

import math
import unittest

import numpy as np

from simulation import lichtschnitt as ls
from simulation import modell as mo
from simulation.balken import Balken


class Teile(unittest.TestCase):
    def test_vslot_querschnitt_hat_aussenmass(self):
        q = np.array(mo.vslot_querschnitt())
        self.assertAlmostEqual(q[:, 0].max() - q[:, 0].min(), 20)
        self.assertAlmostEqual(q[:, 1].max() - q[:, 1].min(), 40)
        self.assertEqual(len(q), 4 + 6 * 4)  # vier Ecken, sechs Nuten (2040) zu je vier Punkten

    def test_prisma_liegt_von_null_bis_laenge(self):
        q = mo.vslot_querschnitt()
        for achse, idx in (("x", 0), ("y", 1), ("z", 2)):
            bb = mo._prisma(q, 123.0, achse).bounding_box()
            lo, hi = (bb.min.X, bb.min.Y, bb.min.Z), (bb.max.X, bb.max.Y, bb.max.Z)
            self.assertAlmostEqual(lo[idx], 0, places=6)
            self.assertAlmostEqual(hi[idx], 123.0, places=6)

    def test_fehlerfarbe(self):
        f = mo.fehlerfarbe([-1, 0, 1], 0.3)
        np.testing.assert_allclose(f[1], (1, 1, 1))
        self.assertGreater(f[0, 2], f[0, 0])  # zu tief: blau
        self.assertGreater(f[2, 0], f[2, 2])  # zu hoch: rot


class Modell(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = Balken(laenge=600, krummung=3, verdrehung_grad=1, baumkanten=(20.0, 0.0, 0.0, 0.0))
        a = ls.Aufbau(geschwindigkeit=200)
        cls.punkte = ls.scanne(a, cls.b, zeilen_schritt=16)
        cls.laengen = {}
        cls.p, cls.d, cls.f = mo.bauen(cls.b, cls.punkte, a, mo.Anordnung(schlitten_x=300), cls.laengen)

    def test_netz_stimmig(self):
        self.assertEqual(self.d.shape[1], 3)
        self.assertEqual(len(self.d), len(self.f))
        self.assertLess(self.d.max(), len(self.p))
        self.assertTrue(np.isfinite(self.p).all())

    def test_profilstuecke_passen_ins_vierte_profil(self):
        self.assertEqual(set(self.laengen), {"saeule", "ausleger", "laengs"})
        self.assertLessEqual(sum(self.laengen.values()), 1000)

    def test_balken_oberseite_auf_bezugshoehe(self):
        a = mo.Anordnung()
        netz = mo.Netz()
        mo.balken_netz(netz, Balken(laenge=1000), a)
        p, _, _ = netz.fertig()
        self.assertAlmostEqual(p[:, 2].max(), a.hoehe_oben)
        self.assertAlmostEqual(p[:, 2].min(), a.hoehe_oben - 180)
        self.assertAlmostEqual(p[:, 1].max() - p[:, 1].min(), 240)

    def test_laserebene_trifft_unter_der_kamera(self):
        """Die rote Linie liegt bei x = Schlittenstand, wie in lichtschnitt.treffer."""
        rot = np.all(np.isclose(self.f, mo.FARBEN["laserlicht"]), axis=1)
        ecken = np.unique(self.d[rot].ravel())
        unten = self.p[ecken][self.p[ecken][:, 2] < mo.Anordnung().hoehe_oben + 5]
        self.assertTrue(len(unten))
        # x = Schlittenstand + Höhe der Oberfläche * tan 30° (Krümmung 3 mm in der Mitte)
        x_linie = unten[np.abs(unten[:, 1]) < 50, 0]
        self.assertTrue(np.all((x_linie > 299.5) & (x_linie < 300 + 3 * math.tan(math.radians(30)) + 0.5)))
        quelle = self.p[ecken][np.argmax(self.p[ecken][:, 2])]
        winkel = math.degrees(math.atan2(quelle[0] - 300, quelle[2] - mo.Anordnung().hoehe_oben))
        self.assertAlmostEqual(winkel, 30, delta=0.5)


if __name__ == "__main__":
    unittest.main()
