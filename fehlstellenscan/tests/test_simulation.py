"""Tests für simulation/ (Ebene 1: Geometrie und Optik des Lichtschnitt-Scanners)."""

import math
import unittest

import numpy as np

from simulation import lichtschnitt as ls
from simulation import optik
from simulation.balken import Balken


class Optik(unittest.TestCase):
    def test_sichtfeld_und_pixel(self):
        k = optik.HQ_VOLL
        quer, laengs = optik.sichtfeld(k, 300)
        self.assertAlmostEqual(quer, 4056 * 0.00155 * 50)
        self.assertAlmostEqual(laengs, 3040 * 0.00155 * 50)
        self.assertAlmostEqual(optik.mm_pro_pixel(k, 300), 0.0775)

    def test_schaerfentiefe_umschliesst_abstand_und_waechst_mit_blende(self):
        k = optik.HQ_VOLL
        nah, fern = optik.schaerfentiefe(k, 300)
        self.assertLess(nah, 300)
        self.assertGreater(fern, 300)
        nah8, fern8 = optik.schaerfentiefe(optik.mit(k, blende=8), 300)
        self.assertLess(nah8, nah)
        self.assertGreater(fern8, fern)

    def test_tiefe_pro_pixel_bei_45_grad_gleich_pixelmass(self):
        k = optik.HQ_BINNING
        self.assertAlmostEqual(optik.tiefe_pro_pixel(k, 300, 45), optik.mm_pro_pixel(k, 300))

    def test_zeit_und_unschaerfe(self):
        k = optik.HQ_BINNING
        self.assertAlmostEqual(optik.querschnitt_abstand(k, 40), 1.0)
        self.assertAlmostEqual(optik.bewegungsunschaerfe_px(k, 300, 155, 0.001), 1.0)
        self.assertAlmostEqual(optik.laserlinie_laenge(250, 90), 500)


class BalkenModell(unittest.TestCase):
    def test_gerader_balken_flach_bei_null(self):
        b = Balken(laenge=1000)
        w = b.flaeche([500, 500, 500], [-100, 0, 100])
        np.testing.assert_allclose(w, 0, atol=1e-9)
        self.assertTrue(np.isnan(b.flaeche(500, 130)))

    def test_krummung_mitte_und_enden(self):
        b = Balken(laenge=2000, krummung=8)
        self.assertAlmostEqual(float(b.flaeche(1000, 0)), 8)
        self.assertAlmostEqual(float(b.flaeche(0, 0)), 0)

    def test_baumkante_senkt_die_ecke(self):
        b = Balken(baumkante=30)
        self.assertAlmostEqual(float(b.flaeche(1000, 110)), -20)
        self.assertAlmostEqual(float(b.flaeche(1000, 80)), 0)

    def test_verdrehung_kippt_die_seite(self):
        b = Balken(laenge=1000, verdrehung_grad=2)
        w = b.flaeche([1000, 1000], [-50, 50])
        steigung = (w[1] - w[0]) / 100
        self.assertAlmostEqual(math.degrees(math.atan(steigung)), 1.0, places=6)


class Lichtschnitt(unittest.TestCase):
    def test_ohne_rauschen_exakt_zurueck(self):
        a = ls.Aufbau(rauschen_px=0)
        b = Balken(laenge=500, krummung=3, verdrehung_grad=1, baumkante=20)
        u = np.linspace(-110, 110, 50)
        x, uu, w = ls.treffer(a, b, 250, u)
        pu, px = ls.abbilden(a, 250, x, uu, w)
        xm, um, wm = ls.zurueckrechnen(a, 250, pu, px)
        np.testing.assert_allclose(wm, w, atol=1e-9)
        np.testing.assert_allclose(um, uu, atol=1e-9)
        np.testing.assert_allclose(xm, x, atol=1e-9)
        # Treffer liegt wirklich auf der Laserebene und der Oberfläche
        np.testing.assert_allclose(x, 250 + w * math.tan(math.radians(30)), atol=1e-6)
        np.testing.assert_allclose(b.flaeche(x, uu), w, atol=1e-6)

    def test_scan_findet_krummung_verdrehung_und_seite(self):
        a = ls.Aufbau(geschwindigkeit=200)
        b = Balken(laenge=800, krummung=4, verdrehung_grad=2, baumkante=30)
        e = ls.auswerten(a, b, ls.scanne(a, b))
        self.assertAlmostEqual(e["krummung_gemessen"], 4, delta=0.1)
        self.assertAlmostEqual(e["verdrehung_gemessen"], 2, delta=0.05)
        self.assertAlmostEqual(e["seite_gemessen"], 210, delta=1.5)
        self.assertLess(e["tiefe_rms"], 0.15)

    def test_mehr_rauschen_mehr_fehler(self):
        b = Balken(laenge=200)
        r1 = ls.auswerten(ls.Aufbau(rauschen_px=0.2), b, ls.scanne(ls.Aufbau(rauschen_px=0.2), b))["tiefe_rms"]
        r2 = ls.auswerten(ls.Aufbau(rauschen_px=1.0), b, ls.scanne(ls.Aufbau(rauschen_px=1.0), b))["tiefe_rms"]
        self.assertGreater(r2, 3 * r1)

    def test_pruefung_erkennt_unscharfe_seite_am_anschlag(self):
        a = ls.Aufbau(kamera=optik.HQ_VOLL)
        schmal = Balken(seite=240, tiefe=100)
        self.assertTrue(ls.pruefe_aufbau(a, schmal)["seite_scharf"])
        self.assertFalse(ls.pruefe_aufbau(a, schmal, bezug_tiefe=240)["seite_scharf"])
        self.assertFalse(ls.pruefe_aufbau(ls.Aufbau(abstand=250, kamera=optik.HQ_VOLL), Balken(seite=300))["seite_passt"])


if __name__ == "__main__":
    unittest.main()
