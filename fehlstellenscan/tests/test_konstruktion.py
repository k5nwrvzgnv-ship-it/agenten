"""Tests für konstruktion/auslegung.py und konstruktion/katalog.py (ohne build123d)."""

import math
import unittest

from konstruktion import auslegung as a
from konstruktion import katalog as k


class Geometrie(unittest.TestCase):
    def test_welt_dreht_um_kippwinkel(self):
        y, z = a.welt(100, 0, 20, z0=750)
        self.assertAlmostEqual(y, 100 * math.cos(math.radians(20)))
        self.assertAlmostEqual(z, 750 + 100 * math.sin(math.radians(20)))
        y, z = a.welt(0, 100, 20)
        self.assertAlmostEqual(y, -100 * math.sin(math.radians(20)))
        self.assertAlmostEqual(z, 100 * math.cos(math.radians(20)))

    def test_kraefte_zerlegen_das_gewicht(self):
        f = a.kraefte(90)
        self.assertAlmostEqual(f["gewicht"], 90 * 9.81)
        self.assertAlmostEqual(f["unten"] ** 2 + f["anschlag"] ** 2, f["gewicht"] ** 2, places=6)
        self.assertAlmostEqual(f["anschlag"] / f["gewicht"], math.sin(math.radians(20)))
        self.assertEqual(a.kraefte(90, 0)["anschlag"], 0)

    def test_kamera_feld(self):
        f = a.kamera_feld(370)
        self.assertAlmostEqual(f["laengs"], 2 * 370 * math.tan(math.radians(33)))
        self.assertAlmostEqual(f["px_mm"], 4608 / f["laengs"])
        self.assertGreater(f["laengs"], f["quer"])

    def test_seitlich_220_reicht_nicht_fuer_180_hoch(self):
        self.assertTrue(any(p.startswith("anschlag") for p in a.sichtpruefung(a.Station(abstand_anschlag=220))))

    def test_kameras_sehen_jede_flaeche_ganz(self):
        self.assertEqual(a.sichtpruefung(), [])
        k_ = a.kameras()
        self.assertEqual(k_["unten"]["min"], a.Station().abstand_unten)
        self.assertEqual(k_["frei"]["max"] - k_["frei"]["min"], a.Balken().b_max - a.Balken().b_min)

    def test_sichtpruefung_meldet_zu_nahe_kamera(self):
        s = a.Station(abstand_unten=300)
        self.assertTrue(any(p.startswith("unten") for p in a.sichtpruefung(s)))


class Festigkeit(unittest.TestCase):
    def test_durchbiegung(self):
        self.assertAlmostEqual(a.durchbiegung_einfeld(1000, 1000, 90_000), 1000 * 1e9 / (48 * 70_000 * 90_000))
        self.assertAlmostEqual(a.durchbiegung_kragarm(100, 500, 90_000), 100 * 500**3 / (3 * 70_000 * 90_000))

    def test_rolle_haelt_halben_balken(self):
        f = a.kraefte(90)["unten"] / 2
        self.assertLess(a.rohr_spannung(f, 290, 40, 1.5), 50)  # 6060 T66 deutlich darüber

    def test_stuetzlaenge(self):
        self.assertEqual(a.stuetzlaenge_einlauf(3600), 2000)

    def test_schiebekraft_gleitleisten(self):
        g = 70 * 9.81
        soll = 0.2 * g * (math.cos(math.radians(20)) + math.sin(math.radians(20)))
        self.assertAlmostEqual(a.schiebekraft(70, 0.2), soll)
        self.assertGreater(a.schiebekraft(70, 0.2), a.schiebekraft(70, a.MU_ROLLE))

    def test_gleitet_an_den_anschlag(self):
        self.assertTrue(a.gleitet_an(0.30))  # tan 20° = 0,364
        self.assertFalse(a.gleitet_an(0.40))
        self.assertFalse(a.gleitet_an(0.30, 15))  # tan 15° = 0,268
        self.assertTrue(all(a.gleitet_an(hoch) for _, hoch in a.MU_GLEIT.values()))

    def test_schiene_biegt_wenig(self):
        self.assertLess(a.schienen_durchbiegung(70, a.Bahn()), 3)
        self.assertGreater(a.schienen_durchbiegung(70, a.Bahn(stuetzen=(100.0, 1900.0))),
                           a.schienen_durchbiegung(70, a.Bahn()))


class Bahn(unittest.TestCase):
    def test_luecke_ist_das_kamerafenster(self):
        self.assertEqual(a.auflage_luecke(a.Station()), 460)
        self.assertLessEqual(a.auflage_luecke(a.Station()), a.Balken().laenge_min / 2)  # Henri: 1-m-Balken
        p = a.bahn_probleme(a.Station(fenster_x=300), a.Balken(), a.Bahn())
        self.assertTrue(any("Kamerafenster" in x for x in p))

    def test_fenster_frei_fuer_die_kameras(self):
        self.assertEqual(a.sichtpruefung(), [])
        self.assertTrue(any("Kamerafenster" in x for x in a.sichtpruefung(a.Station(fenster_x=200))))

    def test_grundstand_ohne_probleme(self):
        self.assertEqual(a.bahn_probleme(a.Station(), a.Balken(), a.Bahn()), [])

    def test_startlage_braucht_leiste_hinter_dem_schwerpunkt(self):
        p = a.bahn_probleme(a.Station(), a.Balken(laenge_max=4000), a.Bahn())
        self.assertTrue(any("Startlage" in x for x in p))

    def test_kippen(self):
        # Resultierende in der Mitte: weit weg von beiden Kanten
        self.assertEqual(a.kippsicherheit([(100, 0)], 0, 0, (-100, 100)), 100)
        # waagerechte Kraft verschiebt die Resultierende um F h / V
        self.assertAlmostEqual(a.kippsicherheit([(100, 0)], 10, 500, (-100, 100)), 50)
        self.assertLess(a.kippsicherheit([(100, 0)], 30, 500, (-100, 100)), 0)

    def test_bahnbock_kippt_nicht(self):
        k_ = a.kipp_bahn(a.Station(), a.Balken(), a.Bahn())
        self.assertGreater(min(k_.values()), 20)
        self.assertLess(a.kipp_bahn(a.Station(), a.Balken(), a.Bahn(fuss=(-250, 330)))["auflegen"], 0)

    def test_laser_faecher(self):
        self.assertAlmostEqual(a.laser_faecher((0, 0), [(1, 0), (0, 1)]), 90)
        self.assertAlmostEqual(a.laser_faecher((0, 0), [(1, 1), (-1, 1)]), 90)
        oben = a.laser_faecher((300, 210), a.laser_ecken(a.Balken(), "oben_frei"))
        self.assertGreater(oben, 60)
        self.assertLess(oben, 70)


class Kosten(unittest.TestCase):
    def test_brutto(self):
        self.assertEqual(a.brutto(100), 119.0)

    def test_versand_staffel_und_ueberlaenge(self):
        self.assertEqual(a.versand_motedis(50, [500]), round(5.83 + 3.89, 2))
        self.assertEqual(a.versand_motedis(150, [1200]), round(16.33 + 3.89 + 4.44, 2))
        self.assertEqual(a.versand_motedis(500, [1980]), round(23.33 + 3.89 + 8.88, 2))
        with self.assertRaises(ValueError):
            a.versand_motedis(2000, [])

    def test_stangen_bedarf(self):
        stangen = a.stangen_bedarf([290] * 6 + [60] * 3)
        self.assertEqual(len(stangen), 1)
        self.assertEqual(len(a.stangen_bedarf([1000, 1000])), 2)
        with self.assertRaises(ValueError):
            a.stangen_bedarf([2000])

    def test_zusammenfassen_addiert_mengen_und_laengen(self):
        teile = [k.profil_40x40(445, 2), k.profil_40x40(660, 1), *k.winkel_40(3), *k.winkel_40(1)]
        z = {t.name: t for t in a.zusammenfassen(teile)}
        profil = z["Aluprofil 40x40 leicht I-Typ Nut 8, Zuschnitt"]
        self.assertAlmostEqual(profil.menge, 1.55)
        self.assertEqual(sorted(profil.laengen), [445, 445, 660])
        self.assertEqual(z["Winkel 40 I-Typ Nut 8"].menge, 4)
        self.assertEqual(z["Nutenstein mit Steg I-Typ Nut 8 M8"].menge, 8)
        self.assertEqual(teile[0].laengen, [445, 445])  # Eingabe unverändert

    def test_summe(self):
        teile = [k.profil_40x40(1000, 1), *k.winkel_40(10)]
        erwartet = round(a.brutto(15.92) + 10 * (a.brutto(0.79) + 2 * a.brutto(0.19) + 2 * a.brutto(0.13)), 2)
        self.assertAlmostEqual(a.summe(teile), erwartet, places=1)


class Stueckliste(unittest.TestCase):
    def test_zuschnitte_je_laenge_eine_position(self):
        teile = [k.profil_40x40(445, 1), k.profil_40x40(445, 1), k.profil_40x40(660, 1), *k.winkel_40(2)]
        zeilen = a.stueckliste(teile)
        profile = [z for z in zeilen if z["name"].startswith("Aluprofil")]
        self.assertEqual([(z["laenge"], z["menge"]) for z in profile], [(660, 1), (445, 2)])
        self.assertEqual([z["pos"] for z in zeilen], list(range(1, len(zeilen) + 1)))
        self.assertTrue(profile[0]["benennung"].endswith("L = 660"))

    def test_gezaehlte_koerper_kommen_dazu(self):
        zeilen = a.stueckliste([*k.winkel_40(1)], {("Kamerahalter (3D-Druck PETG)", 0): 4,
                                                   ("Winkel 40 I-Typ Nut 8", 0): 9})
        namen = {z["name"]: z for z in zeilen}
        self.assertEqual(namen["Kamerahalter (3D-Druck PETG)"]["menge"], 4)
        self.assertEqual(namen["Winkel 40 I-Typ Nut 8"]["menge"], 1)  # Liste hat Vorrang

    def test_reihenfolge_profile_zuerst(self):
        zeilen = a.stueckliste([*k.winkel_40(1), k.profil_40x40(100, 1)])
        self.assertTrue(zeilen[0]["name"].startswith("Aluprofil"))


class Katalog(unittest.TestCase):
    def test_tragrolle_staffel(self):
        self.assertEqual(k.tragrolle(300, 1).preis, 15.21)
        self.assertEqual(k.tragrolle(300, 10).preis, 12.92)
        self.assertEqual(k.tragrolle(200, 5).preis, 12.19)
        self.assertEqual(k.tragrolle(300, 1).status, "belegt")
        self.assertTrue(k.tragrolle(300, 1).url.startswith("https://torwegge.shop/"))

    def test_staffel_nach_gesamtmenge(self):
        teile = [k.tragrolle(300, 1, "a"), k.tragrolle(300, 1, "b"), k.tragrolle(200, 1)]
        alle = teile + [k.tragrolle(300, 8)]
        neu = k.tragrollen_staffeln(teile, alle)
        self.assertEqual([t.preis for t in neu], [12.92, 12.92, 13.54])
        self.assertEqual(teile[0].preis, 15.21)  # Eingabe unverändert
        self.assertEqual(k.tragrollen_staffeln(teile)[0].preis, 14.45)

    def test_versand_torwegge(self):
        self.assertEqual(k.versand_torwegge(12.6).preis, 6.90)
        self.assertEqual(k.versand_torwegge(20).preis, 9.40)
        with self.assertRaises(ValueError):
            k.versand_torwegge(60)

    def test_knotenblech_holz_ohne_nutenstein(self):
        namen = {t.name for t in k.knotenblech(1, an_profil=False)}
        self.assertNotIn("Nutenstein mit Steg I-Typ Nut 8 M8", namen)
        self.assertIn("Nutenstein mit Steg I-Typ Nut 8 M8", {t.name for t in k.knotenblech(1)})

    def test_kantholz_preis_ueber_stangen(self):
        t = k.kantholz(500, 2)
        self.assertEqual((t.menge, t.preis, t.laengen), (1.0, 0.0, [500, 500]))
        self.assertEqual(k.stangen_kantholz(3).summe, 20.10)

    def test_preise_und_status(self):
        for t in k.elektronik() + k.winkel_40(1) + [k.profil_40x40(1000), k.stellfuss(1)]:
            self.assertIn(t.status, ("belegt", "schaetzung", "vorhanden"))
            self.assertGreaterEqual(t.preis, 0)
            if t.status == "belegt" and t.lieferant == k.MOTEDIS:
                self.assertTrue(t.url.startswith("https://www.motedis.com/"))

    def test_elektronik_summe_wie_bericht(self):
        # Gruppen A bis C und E aus docs/reports/Scanaufbau mit vier Kameras.md, ohne Mechanik (D)
        self.assertAlmostEqual(a.summe(k.elektronik()), 281.60 + 181.68 + 23.00 + 14.50 + 6.0 + 5.0, places=2)


if __name__ == "__main__":
    unittest.main()
