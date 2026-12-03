"""Tests für aufnahme/form.py: echte Form aus Handmaßen und Fotowerten."""

import unittest

from aufnahme import form as fo

BALKEN = {"laenge_mm": 1600.0, "breite_mm": 100.0, "hoehe_mm": 230.0}


def seite(profil=None, stirn=None, richtung=1, flaeche=230.0, grund=None):
    return {"richtung": richtung, "profil": profil or [], "stirn": stirn or {}, "grund": grund,
            "soll_mm": {"laenge": 1600.0, "flaeche": flaeche}}


class TestQuerschnitt(unittest.TestCase):
    def test_ohne_alles_quader(self):
        f = fo.form(BALKEN)
        self.assertTrue(f["quader"])
        self.assertEqual({s["w1"] for s in f["stellen"]}, {230.0})
        self.assertEqual({s["w2"] for s in f["stellen"]}, {100.0})
        self.assertEqual(f["kanten"]["12"], [0.0, 1600.0])
        self.assertEqual(f["quellen"], {"w1": "nenn", "w2": "nenn", "enden": "nenn"})

    def test_w1_ist_das_groessere_mass(self):
        self.assertEqual(fo.lang_kurz(100, 230), ("hoehe_mm", "breite_mm"))
        self.assertEqual(fo.lang_kurz(240, 180), ("breite_mm", "hoehe_mm"))

    def test_nur_hand_linear(self):
        b = {**BALKEN, "form": {"querschnitte": {"anfang": {"hoehe_mm": 220, "breite_mm": 98},
                                                 "ende": {"hoehe_mm": 240}}}}
        f = fo.form(b)
        self.assertFalse(f["quader"])
        self.assertEqual(f["stellen"][0]["w1"], 220.0)
        self.assertEqual(f["stellen"][4]["w1"], 230.0)
        self.assertEqual(f["stellen"][-1]["w1"], 240.0)
        self.assertEqual({s["w2"] for s in f["stellen"]}, {98.0})      # ein Handmaß: überall
        self.assertEqual(f["quellen"]["w1"], "hand")

    def test_hand_anfang_liegt_bei_richtung_minus_rechts(self):
        b = {**BALKEN, "form": {"querschnitte": {"anfang": {"hoehe_mm": 220}, "ende": {"hoehe_mm": 240}}}}
        k = {"seiten": {"1": seite(richtung=-1)}}
        f = fo.form(b, k)
        self.assertEqual(f["stellen"][0]["w1"], 240.0)
        self.assertEqual(f["stellen"][-1]["w1"], 220.0)

    def test_fotos_allein_aendern_nichts(self):
        # Verjüngung nur in den Fotos kann der Maßstab sein (Balken schief zur Linse): ohne zwei Handstellen nicht
        profil = [(x, 1.03 * (225 + 10 * x / 1600)) for x in range(100, 1600, 200)]
        self.assertTrue(fo.form(BALKEN, {"seiten": {"1": seite(profil), "3": seite(profil)}})["quader"])
        b = {**BALKEN, "form": {"querschnitte": {"mitte": {"hoehe_mm": 228}}}}
        f = fo.form(b, {"seiten": {"1": seite(profil)}})
        self.assertEqual(({s["w1"] for s in f["stellen"]}, f["quellen"]["w1"]), ({228.0}, "hand"))

    def test_hand_nimmt_den_gang_heraus_fotos_die_form(self):
        # Fotos: Maßstab-Gang 0 bis 6 % plus eine echte Delle von 4 mm in der Mitte; Hand: an beiden Enden 230
        def echt(x):
            return 230 - 4 * max(0, 1 - abs(x - 800) / 400)
        profil = [(x, echt(x) * (1 + 0.06 * x / 1600)) for x in range(0, 1601, 100)]
        b = {**BALKEN, "form": {"querschnitte": {"anfang": {"hoehe_mm": 230}, "ende": {"hoehe_mm": 230}}}}
        f = fo.form(b, {"seiten": {"1": seite(profil)}})
        for s in f["stellen"]:
            self.assertAlmostEqual(s["w1"], echt(s["x"]), delta=1.0)   # Glätten kostet etwas
        self.assertEqual(f["quellen"]["w1"], "hand+fotos")

    def test_ausreisser_im_foto(self):
        profil = [(x, 230 + x / 160) for x in range(0, 1601, 200)]
        profil[4] = (800, 150.0)                                      # Kante falsch gefunden
        profil[-1] = (1600, 400.0)                                    # Endfoto mit Rest der Stirnseite
        punkte = fo.foto_verlauf({"seiten": {"1": seite(profil)}}, ("1", "3"))
        self.assertEqual(len(punkte), 7)
        self.assertLess(max(w for _, w in punkte), 241)

    def test_seite_mit_grund(self):
        hand = {"querschnitte": {"anfang": {"hoehe_mm": 230}, "ende": {"hoehe_mm": 230}}}
        profil = [(x, 200.0) for x in range(0, 1601, 200)]
        for grund, quelle in (("liegt 30° schief", "hand"), ("Maß weicht 12 % ab", "hand"),
                              ("4 % der Länge fehlen", "hand+fotos")):
            f = fo.form({**BALKEN, "form": hand}, {"seiten": {"1": seite(profil, grund=grund)}})
            self.assertEqual(f["quellen"]["w1"], quelle, grund)


class TestEnden(unittest.TestCase):
    def test_schraeges_ende_aus_den_fotos(self):
        # rechtes Ende um 20 mm über die Höhe von Seite 1 schräg: Kante unten (41) 20 mm weiter als oben (12).
        # Seite 3 sieht dieselbe Schräge von hinten (oben 34, unten 23), Seiten 2 und 4 gerade.
        k = {"seiten": {"1": seite(stirn={"links": 0, "rechts": 20}), "2": seite(stirn={"links": 0, "rechts": 0}),
                        "3": seite(stirn={"links": 0, "rechts": -20}), "4": seite(stirn={"links": 0, "rechts": 0})}}
        f = fo.form(BALKEN, k)
        e = {n: v[1] for n, v in f["kanten"].items()}
        self.assertAlmostEqual(e["41"] - e["12"], 20)
        self.assertAlmostEqual(e["34"] - e["23"], 20)
        self.assertAlmostEqual(e["12"], e["23"])
        self.assertAlmostEqual(sum(e.values()) / 4, 1600)
        self.assertEqual({v[0] for v in f["kanten"].values()}, {0.0})
        self.assertFalse(f["quader"])
        self.assertEqual(f["quellen"]["enden"], "fotos")

    def test_drei_seiten_reichen(self):
        k = {"seiten": {"1": seite(stirn={"rechts": 20}), "2": seite(stirn={"rechts": 0}), "3": seite(stirn={"rechts": -20})}}
        e = {n: v[1] for n, v in fo.form(BALKEN, k)["kanten"].items()}
        self.assertAlmostEqual(e["41"] - e["12"], 20)

    def test_zwei_seiten_reichen_nicht(self):
        k = {"seiten": {"1": seite(stirn={"rechts": 20}), "3": seite(stirn={"rechts": -20})}}
        self.assertTrue(fo.form(BALKEN, k)["quader"])

    def test_nur_hand_teilt_auf_beide_enden(self):
        b = {**BALKEN, "form": {"kanten_mm": {"12": 1590, "23": 1590, "34": 1610, "41": 1610}}}
        f = fo.form(b)
        a, e = f["kanten"]["12"], f["kanten"]["41"]
        self.assertAlmostEqual((e[1] - e[0]) - (a[1] - a[0]), 20)
        self.assertAlmostEqual(a[0], 5)                               # halb links, halb rechts
        self.assertEqual(f["quellen"]["enden"], "hand")

    def test_hand_laenge_traegt_das_ende_ohne_fotobefund(self):
        k = {"seiten": {n: seite(stirn={"links": 0}) for n in "1234"}}
        b = {**BALKEN, "form": {"kanten_mm": {"12": 1590, "23": 1590, "34": 1610, "41": 1610}}}
        f = fo.form(b, k)
        self.assertEqual({v[0] for v in f["kanten"].values()}, {0.0})  # links laut Fotos gerade
        self.assertAlmostEqual(f["kanten"]["41"][1] - f["kanten"]["12"][1], 20)
        self.assertEqual(f["quellen"]["enden"], "hand+fotos")

    def test_unvollstaendige_kanten_zaehlen_nicht(self):
        b = {**BALKEN, "form": {"kanten_mm": {"12": 1590, "23": None, "34": 1610, "41": 1610}}}
        self.assertTrue(fo.form(b)["quader"])


if __name__ == "__main__":
    unittest.main()
