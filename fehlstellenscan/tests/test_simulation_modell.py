"""Tests für simulation/modell.py (3D-Modell von Henris Scanner mit Linearführung)."""

import math
import unittest

import numpy as np

from simulation import lichtschnitt as ls
from simulation import modell as mo
from simulation.balken import Balken


class Teile(unittest.TestCase):
    def test_profil_aus_bd_warehouse_liegt_von_null_bis_laenge(self):
        for achse, idx, quer in (("x", 0, (40, 20)), ("y", 1, (40, 20)), ("z", 2, (20, 40))):
            bb = mo.profil(123.0, achse).bounding_box()
            lo, hi = (bb.min.X, bb.min.Y, bb.min.Z), (bb.max.X, bb.max.Y, bb.max.Z)
            self.assertAlmostEqual(lo[idx], 0, places=5)
            self.assertAlmostEqual(hi[idx], 123.0, places=5)
            andere = [hi[i] - lo[i] for i in range(3) if i != idx]
            self.assertEqual(sorted(round(v) for v in andere), sorted(quer))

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
        self.assertEqual(set(self.laengen), {"saeule", "ausleger", "laengs", "streben_2020", "led_traeger_2020"})
        # Säule ist ausgesteift ein eigenes 4040; Ausleger und Längsstück aus einem 1-m-Stück 2040
        self.assertLessEqual(self.laengen["ausleger"] + self.laengen["laengs"], 1000)
        self.assertLessEqual(self.laengen["streben_2020"] + self.laengen["led_traeger_2020"], 2000)  # zwei 1-m-Stücke 2020

    def test_led_leisten_zeigen_zur_mitte_und_nach_unten(self):
        import numpy as np

        for (_, y, _), kipp in mo.led_lagen(mo.Anordnung()):
            r = np.radians(kipp)
            normale = np.array([0, np.sin(r), -np.cos(r)])  # Rot(kipp) um x angewandt auf (0, 0, -1)
            self.assertLess(normale[2], 0)
            self.assertLess(normale[1] * y, 0)
        self.assertEqual(mo.led_lagen(mo.Anordnung(licht=False)), [])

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


class Hintergrund(unittest.TestCase):
    def test_platte_aus_sichtfeld(self):
        a = ls.Aufbau()
        h, (quer, laengs) = mo.hintergrund_mass(a, 2000, 240, leiste=40, zugabe=20)
        self.assertAlmostEqual(quer, a.kamera.sensor_x * (300 + 240 + 40) / a.kamera.brennweite)
        self.assertAlmostEqual(h.breite, quer + 40)
        self.assertAlmostEqual(h.x_bis - h.x_von, 2000 + laengs + 40)

    def test_kamerabild_nur_holz_und_schwarz(self):
        a = ls.Aufbau()
        b = Balken(laenge=1000, krummung=4, verdrehung_grad=2, baumkanten=(30.0, 0.0, 15.0, 0.0))
        h = mo.hintergrund_mass(a, 1000, 240)[0]
        for lage in (0, 90):
            self.assertEqual(mo.anteil_fremd(a, mo.replace(b, drehung_lage=lage), h, schritt=250), 0.0)
        bild = mo.kamerabild(a, b, h, 500.0)
        self.assertGreater(np.mean(bild == 0), 0.5)  # mitten über dem Balken überwiegt Holz
        self.assertGreater(np.mean(bild == 1), 0.1)

    def test_zu_kleine_platte_wird_erkannt(self):
        a = ls.Aufbau()
        b = Balken(laenge=1000, drehung_lage=90)
        zu_schmal = mo.Hintergrund(-300, 1300, 400, 40)
        zu_kurz = mo.Hintergrund(0, 1000, 700, 40)
        self.assertGreater(mo.anteil_fremd(a, b, zu_schmal, schritt=250), 0.1)
        self.assertGreater(mo.anteil_fremd(a, b, zu_kurz, schritt=250), 0.1)


if __name__ == "__main__":
    unittest.main()
