"""Tests für simulation/gesamt.py und die vier Lagen im Balkenmodell (Ebene 3)."""

import unittest

import numpy as np

from simulation import gesamt as g
from simulation import lichtschnitt as ls
from simulation.balken import Balken


class VierLagen(unittest.TestCase):
    def test_baumkante_je_ecke_auf_beiden_seiten(self):
        """Ecke i liegt auf Seite i rechts (u+) und auf Seite i+1 links (u-)."""
        tiefen = (10, 20, 30, 40)
        for i in range(4):
            b = Balken(laenge=1000, seite=240, tiefe=180, baumkanten=tiefen, drehung_lage=90 * i)
            halb = (240 if i % 2 == 0 else 180) / 2
            rechts = float(b.flaeche(500, halb - 1))
            links = float(b.flaeche(500, -halb + 1))
            self.assertAlmostEqual(rechts, -(tiefen[i] - 1), places=6)
            self.assertAlmostEqual(links, -(tiefen[(i - 1) % 4] - 1), places=6)

    def test_flaeche_und_volumen(self):
        b = Balken(laenge=1000, seite=200, tiefe=100, baumkanten=(20, 0, 10, 0))
        self.assertAlmostEqual(b.flaeche_netto(), 200 * 100 - 200 - 50)
        self.assertAlmostEqual(b.volumen(), b.flaeche_netto() * 1000)

    def test_versatz_und_enden(self):
        b = Balken(laenge=500, versatz_x=100, versatz_w=2)
        self.assertTrue(np.isnan(b.flaeche(50, 0)))
        self.assertAlmostEqual(float(b.flaeche(300, 0)), 2)

    def test_krummung_p_zeigt_sich_auf_seite_1(self):
        b = Balken(laenge=1000, krummung_p=5, drehung_lage=90)
        self.assertAlmostEqual(float(b.flaeche(500, 0)), 5)


class Gesamt(unittest.TestCase):
    def test_vier_seiten_ergeben_den_balken(self):
        a = ls.Aufbau(geschwindigkeit=100)
        b = Balken(laenge=400, seite=200, tiefe=140, krummung=2, krummung_p=-1.5, verdrehung_grad=1,
                   baumkanten=(20, 0, 12, 0))
        e = g.scanne_balken(a, b, fehler=g.Drehfehler(winkel_grad=1, versatz_x=8, versatz_u=4, versatz_w=1))
        v = g.vergleich(b, e)
        self.assertLess(abs(v["laenge"]), 1.5)
        self.assertLess(v["breite_p95"], 0.6)
        self.assertLess(v["hoehe_p95"], 0.6)
        for d in v["ecken"]:
            self.assertLess(abs(d), 0.8)
        self.assertLess(abs(v["volumen_prozent"]), 0.5)
        self.assertLess(abs(v["krummung"]), 0.1)
        self.assertLess(abs(v["krummung_p"]), 0.1)
        self.assertLess(abs(v["verdrehung"]), 0.05)

    def test_lagen_haben_fehler_in_grenzen(self):
        f = g.Drehfehler(winkel_grad=1, versatz_x=10, versatz_u=5, versatz_w=1)
        for i, lage in enumerate(g.lagen(Balken(), f)):
            self.assertLessEqual(abs(lage.drehung_lage - 90 * i), 1)
            self.assertEqual(lage.seite_oben(), i)
            self.assertLessEqual(abs(lage.versatz_x - 50), 10)


if __name__ == "__main__":
    unittest.main()
