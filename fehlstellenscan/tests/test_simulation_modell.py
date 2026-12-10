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
        # Fachwerk: zwei Säulen, Ausleger (seit 08.12. bis über das Panel bei y 300) und Längsstück, drei 1-m-Stücke
        self.assertLessEqual(2 * self.laengen["saeule"] + self.laengen["ausleger"] + self.laengen["laengs"], 3000)
        self.assertLessEqual(self.laengen["streben_2020"] + self.laengen["led_traeger_2020"], 3000)  # drei 1-m-Stücke 2020

    def test_led_leisten_zeigen_zur_mitte_und_nach_unten(self):
        import numpy as np

        for quer in (True, False):
            for ort, kipp, dreh in mo.led_lagen(mo.Anordnung(led_quer=quer)):
                r, d = np.radians(kipp), np.radians(dreh)
                n = np.array([0, np.sin(r), -np.cos(r)])  # Rot(kipp) um x angewandt auf (0, 0, -1)
                n = np.array([n[0] * np.cos(d) - n[1] * np.sin(d), n[0] * np.sin(d) + n[1] * np.cos(d), n[2]])
                self.assertLess(n[2], 0)
                self.assertLess(float(np.dot(n[:2], ort[:2])), 0)  # zur Kamera hin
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
        # x = Schlittenstand + Höhe der Oberfläche * tan(Laserwinkel) (Krümmung 3 mm in der Mitte)
        tan = math.tan(math.radians(mo.Anordnung().laserwinkel))
        x_linie = unten[np.abs(unten[:, 1]) < 50, 0]
        self.assertTrue(np.all((x_linie > 299.5) & (x_linie < 300 + 3 * tan + 0.5)))
        quelle = self.p[ecken][np.argmax(self.p[ecken][:, 2])]
        winkel = math.degrees(math.atan2(quelle[0] - 300, quelle[2] - mo.Anordnung().hoehe_oben))
        self.assertAlmostEqual(winkel, mo.Anordnung().laserwinkel, delta=0.5)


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


class Bauformen(unittest.TestCase):
    """Portal und Seite (Jan 08.12.2026): Lage in der Welt, Profilbedarf, Hintergrund."""

    @classmethod
    def setUpClass(cls):
        from simulation import optik

        cls.b = Balken(laenge=600)
        cls.aufbau = ls.Aufbau(kamera=optik.IPHONE16_4K)
        cls.erg = {}
        for bf in ("portal", "seite"):
            a = mo.Anordnung(bauform=bf, schlitten_x=300)
            laengen = {}
            cls.erg[bf] = (a, laengen, mo.bauen(cls.b, None, cls.aufbau, a, laengen))

    def test_rahmen_ist_drehung_und_umkehrbar(self):
        for bf in mo.BAUFORMEN:
            a = mo.Anordnung(bauform=bf)
            r, _ = mo.rahmen(a)
            self.assertAlmostEqual(np.linalg.det(r), 1.0)
            p = np.array([[1.0, 2.0, 3.0], [400.0, -50.0, 900.0]])
            np.testing.assert_allclose(mo.aus_welt(a, mo.in_welt(a, p)), p)

    def test_seite_kamera_waagerecht_vor_der_flaeche(self):
        a = mo.Anordnung(bauform="seite")
        # Kamera im Scanrahmen 300 über der Sollage, gescannte Fläche bei hoehe_oben
        kamera = mo.in_welt(a, [[0.0, 0.0, a.hoehe_oben + 300]])[0]
        flaeche = mo.in_welt(a, [[0.0, 0.0, a.hoehe_oben]])[0]
        np.testing.assert_allclose(flaeche, (0, 0, a.mitte_seite), atol=1e-9)
        np.testing.assert_allclose(kamera, (0, -300, a.mitte_seite), atol=1e-9)  # gleiche Höhe, davor

    def test_netze_stimmig_und_auf_dem_boden(self):
        for bf, (_, _, (p, d, f)) in self.erg.items():
            self.assertTrue(np.isfinite(p).all(), bf)
            self.assertLess(d.max(), len(p))
            self.assertEqual(len(d), len(f))
            self.assertAlmostEqual(p[:, 2].min(), 0.0, places=3, msg=bf)  # nichts unter dem Hallenboden

    def test_profilbedarf_wie_kostenvergleich(self):
        """Ohne Längsstück (Lichtrahmen, 08.12.): Portal 9 Profile 2040 zu 1 m (6 Schiene, 3 Rahmen), Seite 4
        (3 Schiene, 1 Säule). 2020 für Lichtrahmen und Kopfstreben je höchstens drei 1-m-Stücke."""
        _, lp, _ = self.erg["portal"]
        self.assertNotIn("laengs", lp)
        self.assertLessEqual(2 * lp["saeule"] + lp["traverse"], 3000)
        self.assertGreater(2 * lp["saeule"] + lp["traverse"], 2000)
        _, ls_, _ = self.erg["seite"]
        self.assertNotIn("laengs", ls_)
        self.assertIn("1 Stück", mo.profil_bedarf(self.erg["seite"][0], ls_)[0])
        for _, laengen, _ in self.erg.values():
            self.assertLessEqual(laengen["lichtrahmen_2020"] + laengen["kopfstreben_2020"], 3000)

    def test_kopfstreben_steifen_aus_und_tragen_den_rahmen(self):
        """Portal: jede Strebe läuft von der Traverse (Unterseite) bis an die Säule (Dreieck je Ecke) und liegt
        unterwegs auf dem Holm des Lichtrahmens (Achsabstand 20 = zwei halbe Profile)."""
        for bf in ("portal", "seite"):
            a = mo.Anordnung(bauform=bf)
            g = mo.lichtrahmen(a)
            for von, bis in mo.kopfstreben(a):
                self.assertAlmostEqual(von[2], mo.traeger_unten(a))
                d = np.subtract(bis, von)
                self.assertAlmostEqual(abs(d[1]), abs(d[2]))  # 45°
                holm = np.array([0.0, math.copysign(g["holm_y"], von[1]), g["rahmen_z"]])
                abstand = np.linalg.norm(np.cross(d, holm - von)) / np.linalg.norm(d)
                self.assertAlmostEqual(abstand, 20.0, places=6)
                if bf == "portal":
                    self.assertAlmostEqual(abs(bis[1]), a.portal_y - 20)  # Innenseite der Säule
                    self.assertGreater(bis[2], a.hoehe_oben)  # über dem Balken

    def test_laser_an_der_bruecke_trifft_unter_der_kamera(self):
        a = mo.Anordnung(bauform="portal")
        g = mo.lichtrahmen(a)
        w = math.radians(a.laserwinkel)
        self.assertAlmostEqual(g["laser_x"], (g["laser_z"] - a.hoehe_oben) * math.tan(w))
        self.assertAlmostEqual(g["bruecke_x"] - g["laser_x"], (mo.LASER_LANG + mo.LASER_KLEMME) * math.sin(w))
        self.assertAlmostEqual(g["holm_bis"], g["bruecke_x"] - 10)

    def test_portal_schienen_neben_der_platte(self):
        a = mo.Anordnung(bauform="portal")
        hg = mo.hintergrund_fuer(a, self.aufbau, 2500, 80)  # Platte für das größte Maß, auch bei kleinem Balken
        rolle_innen = a.portal_y - (20 + 11.95 - 2.5) - 12  # innere Rolle, halber Durchmesser 12
        self.assertGreater(rolle_innen, hg.breite / 2)
        # Schiene unter der Plattenoberkante: der Balken fährt nicht gegen sie
        self.assertLess(mo.portal_schiene_z(a, 240) + 20, a.hoehe_oben - 240 - a.leiste)

    def test_seite_wand_hinter_dem_balken_bis_zum_boden(self):
        a, laengen, (p, d, f) = self.erg["seite"]
        _, hoehe = laengen["wand"]
        hg = mo.hintergrund_fuer(a, self.aufbau, self.b.laenge, 240)
        self.assertGreaterEqual(hoehe, a.mitte_seite + hg.breite / 2)
        schwarz = np.all(np.isclose(f, mo.FARBEN["schwarz"]), axis=1)
        ecken = p[np.unique(d[schwarz].ravel())]
        # Wand fest hinter dem größten Balken, Klötze reichen bis zum Boden, Anschlag vorn endet an der Fläche (y = 0)
        self.assertGreater(ecken[:, 1].max(), a.wand_y)
        self.assertGreater(a.wand_y, a.hoehe_max)
        self.assertAlmostEqual(ecken[:, 2].min(), 0.0, places=3)
        self.assertAlmostEqual(ecken[:, 1].min(), -12.0, places=3)

    def test_handy_linse_frei(self):
        """Kein Teil des Kopfes (Halter, Puck, Laser, Panels, Rahmen, Streben, Säulen) liegt zwischen Linse und
        Fläche im Bildkegel des Handys. Galgen: alter Kopf, Portal und Seite: Lichtrahmen."""
        from simulation import optik

        k = optik.IPHONE16_4K
        for bf in mo.BAUFORMEN:
            a = mo.Anordnung(bauform=bf, schlitten_x=0.0)
            netz = mo.Netz()
            if bf == "galgen":
                mo._kopf(netz, a, 0.0, {})
            else:
                mo.mechanik(netz, a, {})
            p, _, _ = netz.fertig()
            kamera_z = a.hoehe_oben + 300
            unten = p[(p[:, 2] < kamera_z - 0.5) & (p[:, 2] > a.hoehe_oben)]
            self.assertTrue(len(unten))
            tief = kamera_z - unten[:, 2]
            im_bild = ((np.abs(unten[:, 0]) / tief < k.sensor_y / 2 / k.brennweite * 1.1) &
                       (np.abs(unten[:, 1]) / tief < k.sensor_x / 2 / k.brennweite * 1.1))
            self.assertFalse(im_bild.any(), (bf, unten[im_bild][:5]))

    def test_panels_laengs_zum_balken(self):
        for (_, y, _), _, dreh in mo.led_lagen(mo.Anordnung()):
            self.assertEqual(dreh, 0.0)  # Leiste längs (x)
            self.assertGreater(abs(y), 100)

    def test_streiflicht_zwischen_10_und_25_grad(self):
        """Auf jeder Fläche bis 240 breit trifft das Licht jeden Punkt flach (Risse werfen Schatten), aber nicht so
        flach, dass der ferne Rand absäuft; in der Mitte 15°."""
        a = mo.Anordnung()
        for breite in (80, 160, 240):
            nah, mitte, fern = mo.streiflicht(a, breite)
            self.assertGreaterEqual(fern, 10.0)
            self.assertLessEqual(nah, 25.0)
            self.assertAlmostEqual(mitte, 15.0, delta=0.1)

    def test_panels_ausserhalb_des_bildes(self):
        from simulation import optik

        k, a = optik.IPHONE16_4K, mo.Anordnung()
        halb_quer = (300 - a.led_hoehe) * k.sensor_x / 2 / k.brennweite
        self.assertGreater(a.led_y - a.led_breite / 2, halb_quer)

    def test_laserfaecher_trifft_panels_nicht(self):
        """Laser an der Brücke des Lichtrahmens (rund 100 über der Fläche): nötiger Fächer für 240 plus Rand gut
        90°, der Picotronic mit 110° reicht und streift die Panels nicht."""
        for bf in ("portal", "seite"):
            a = mo.Anordnung(bauform=bf)
            self.assertLess(mo.laser_faecher(a), 110.0)
            d = mo.laser_abstand(a)
            # halbe Fächerbreite bei 110° auf Höhe der Panels (entlang der Ebene gemessen)
            halb = max(d - a.led_hoehe / math.cos(math.radians(a.laserwinkel)), 0.0) * math.tan(math.radians(55))
            self.assertLess(halb, a.led_y - a.led_breite)

    def test_unbekannte_bauform(self):
        with self.assertRaises(ValueError):
            mo.mechanik(mo.Netz(), mo.Anordnung(bauform="kran"))


if __name__ == "__main__":
    unittest.main()
