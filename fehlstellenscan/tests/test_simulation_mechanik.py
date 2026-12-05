"""Tests für simulation/mechanik.py und die Kopflage in simulation/lichtschnitt.py (Ebene 2)."""

import math
import unittest

import numpy as np

from simulation import lichtschnitt as ls
from simulation import mechanik as m
from simulation.balken import Balken


class Kopflage(unittest.TestCase):
    def test_ideale_lage_gleich_ebene_1(self):
        a = ls.Aufbau(rauschen_px=0)
        b = Balken(laenge=500, krummung=3, verdrehung_grad=1, baumkante=20)
        u = np.linspace(-110, 110, 40)
        x, uu, w = ls.treffer(a, b, 250, u)
        kopf, welt = ls.treffer_kopf(a, b, np.eye(3), np.array([250.0, 0, a.abstand]), u)
        np.testing.assert_allclose(welt[2], w, atol=1e-6)
        np.testing.assert_allclose(welt[0], x, atol=1e-6)

    def test_kopf_naeher_macht_flaeche_naeher(self):
        """Fährt der Kopf 0,5 mm zur Fläche, ohne dass das System es weiß, misst es die Fläche 0,5 mm näher."""
        a = ls.Aufbau(rauschen_px=0)
        b = Balken(laenge=300)
        p = ls.scanne(a, b, stoerung=lambda xs: (xs, np.eye(3), np.array([0, 0, -0.5])), zeilen_schritt=16)
        mitte = np.abs(p["um"]) < 50
        np.testing.assert_allclose(p["wm"][mitte], 0.5, atol=1e-6)

    def test_weggeber_verschiebt_laengs(self):
        a = ls.Aufbau(rauschen_px=0)
        b = Balken(laenge=300)
        p = ls.scanne(a, b, stoerung=lambda xs: (xs + 2.0, np.eye(3), np.zeros(3)), zeilen_schritt=16)
        np.testing.assert_allclose(p["xm"] - p["x"], 2.0, atol=1e-6)

    def test_referenzfahrt_nimmt_wiederholbaren_fehler_heraus(self):
        a = ls.Aufbau(geschwindigkeit=200)
        b = Balken(laenge=1000, krummung=4)
        f = m.Fuehrung(unterbau_pfeil=2.0, geradheit=0.3)
        roh = ls.scanne(a, b, stoerung=m.stoerung(a.geschwindigkeit, fuehrung=f), zeilen_schritt=16)
        ref_b = Balken(laenge=1000)
        ref = ls.lage_je_stand(ls.scanne(a, ref_b, stoerung=m.stoerung(a.geschwindigkeit, fuehrung=f),
                                         zeilen_schritt=16, rng=np.random.default_rng(3)), ref_b.seite)
        e_roh = ls.auswerten(a, b, roh)
        e_korr = ls.auswerten(a, b, ls.korrigiere(roh, ref))
        self.assertGreater(abs(e_roh["krummung_gemessen"] - 4), 0.15)
        self.assertLess(abs(e_korr["krummung_gemessen"] - 4), 0.05)
        self.assertLess(e_korr["tiefe_rms"], e_roh["tiefe_rms"] / 3)


class Mechanik(unittest.TestCase):
    def test_durchbiegung_last_null_an_schraube_groesst_in_mitte(self):
        f = m.Fuehrung()
        self.assertAlmostEqual(float(m.durchbiegung_last(f, 0)), 0)
        self.assertAlmostEqual(float(m.durchbiegung_last(f, 500)), 0)
        F = f.kopf_masse * m.G
        erwartet = F * 500 ** 3 / (48 * f.E * f.profil_I)
        self.assertAlmostEqual(float(m.durchbiegung_last(f, 250)), erwartet)

    def test_schiene_ohne_fehler_gerade(self):
        f = m.Fuehrung(geradheit=0, stoss_versatz=0, stoss_knick_grad=0)
        st = m.profilstuecke(f, np.random.default_rng(0))
        np.testing.assert_allclose(m.schiene(f, st, np.linspace(0, 3000, 50), "w"), 0)

    def test_schiene_bleibt_in_grenzen(self):
        f = m.Fuehrung(geradheit=0.3, stoss_versatz=0.1, stoss_knick_grad=0.02)
        st = m.profilstuecke(f, np.random.default_rng(4))
        y = m.schiene(f, st, np.linspace(0, 3000, 3001), "u")
        grenze = 0.3 + 0.1 + math.radians(0.02) * 500
        self.assertLessEqual(np.abs(y).max(), grenze + 1e-9)

    def test_schwingung_resonanz(self):
        s = m.Schwingung()
        k = 3 * s.E * s.arm_I / s.arm_laenge ** 3 * 1000
        self.assertAlmostEqual(s.eigenfrequenz(), math.sqrt(k / s.masse) / (2 * math.pi))
        v = s.resonanz_geschwindigkeit()
        self.assertAlmostEqual(s.amplitude(v), s.anregung / (2 * s.daempfung))
        self.assertLess(s.amplitude(v * 3), s.anregung)

    def test_riemen_dehnung_waechst_mit_weg(self):
        w = m.Weggeber(exzentrizitaet=0)
        st = m.stoerung(50, weggeber=w)
        x0 = st(0)[0]
        x1 = st(2000)[0]
        self.assertAlmostEqual(x1 - 2000 - x0, w.zugkraft * 2000 / w.riemen_EA)

    def test_messrad_massfehler(self):
        st = m.stoerung(50, weggeber=m.Weggeber(art="messrad", messrad_massfehler=0.01, messrad_schlupf=0))
        self.assertAlmostEqual(st(1000)[0], 1010)

    def test_wagen_hebel_verschiebt_kopf(self):
        st = m.stoerung(50, wagen=m.Wagen(spiel_grad=0.05))
        verschiebung = max(np.linalg.norm(st(x)[2]) for x in np.linspace(0, 2000, 200))
        self.assertGreater(verschiebung, 0.05)
        self.assertLess(verschiebung, math.radians(0.05) * math.hypot(200, 400) * 1.01)

    def test_balken_durchbiegung(self):
        d = m.durchbiegung_balken(240, 180, 2500, 2500)
        masse = 450 * 240 * 180 * 2500e-9
        q = masse * m.G / 2500
        self.assertAlmostEqual(d, 5 * q * 2500 ** 4 / (384 * 11000 * 240 * 180 ** 3 / 12))
        self.assertLess(m.durchbiegung_balken(240, 180, 2500, 1500), d)


if __name__ == "__main__":
    unittest.main()
