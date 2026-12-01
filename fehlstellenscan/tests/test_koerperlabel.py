"""Tests für aufnahme/koerperlabel.py: Labels der Fotos auf den Körper, Überlappung nur einmal."""

import unittest

from aufnahme import koerperlabel as kla

QUADRAT = [[0.4, 0.4], [0.6, 0.4], [0.6, 0.6], [0.4, 0.6]]
AUF_F1 = [[0.65, 0.4], [0.85, 0.4], [0.85, 0.6], [0.65, 0.6]]        # 130..170 mm, wenn f1 bei 0 beginnt


def seite(fotos, richtung=1, grund=None):
    """fotos: (name, a_mm, b_mm); jedes Foto zeigt 200 x 100 mm, u -> a..a+200, v -> 0..100."""
    return {"richtung": richtung, "grund": grund, "soll_mm": {"laenge": 500, "flaeche": 100},
            "auswahl": [{"name": n, "a_mm": a, "b_mm": b, "abb": [200, 0, a, 0, 100, 0]} for n, a, b in fotos]}


class TestFehlstellen(unittest.TestCase):
    def test_ein_foto(self):
        k = {"laenge_mm": 500, "seiten": {"1": seite([("f1", 0, 200)])}}
        f = kla.fehlstellen(k, {"f1": [{"k": 2, "ok": True, "p": QUADRAT}]})["1"]
        self.assertEqual(f["streifen"], [[0, 200]])
        o = f["objekte"][0]
        self.assertEqual((o["k"], o["ok"], o["s"]), (2, True, 0))
        self.assertEqual(o["p"][0], [80, 40])
        self.assertEqual(o["foto"], "f1")

    def test_herkunft_kommt_mit(self):
        k = {"laenge_mm": 500, "seiten": {"1": seite([("f1", 0, 200)])}}
        o = kla.fehlstellen(k, {"f1": [{"k": 2, "p": QUADRAT, "c": 0.8, "q": "yolo", "a": "felix"}]})["1"]["objekte"][0]
        self.assertEqual((o["c"], o["q"], o["a"], "g" in o), (0.8, "yolo", "felix", False))

    def test_ueberlappung_teilt_in_der_mitte(self):
        """f1 0..200, f2 100..300: Grenze bei 150, Umrisse bleiben ganz, jeder mit seinem Streifen."""
        k = {"laenge_mm": 500, "seiten": {"1": seite([("f1", 0, 200), ("f2", 100, 300)])}}
        auf_f2 = [[0.15, 0.4], [0.35, 0.4], [0.35, 0.6], [0.15, 0.6]]       # auch 130..170 mm
        f = kla.fehlstellen(k, {"f1": [{"k": 1, "p": AUF_F1}], "f2": [{"k": 1, "p": auf_f2}]})["1"]
        self.assertEqual(f["streifen"], [[0, 150], [150, 300]])
        self.assertEqual([(o["s"], min(p[0] for p in o["p"]), max(p[0] for p in o["p"])) for o in f["objekte"]],
                         [(0, 130, 170), (1, 130, 170)])

    def test_ganz_ausserhalb_faellt_weg(self):
        k = {"laenge_mm": 500, "seiten": {"1": seite([("f1", 0, 200), ("f2", 100, 300)])}}
        weit = [[0.9, 0.4], [0.95, 0.4], [0.95, 0.6], [0.9, 0.6]]           # 180..190 mm, Streifen f1 endet bei 150
        self.assertNotIn("1", kla.fehlstellen(k, {"f1": [{"k": 1, "p": weit}], "f2": []}))

    def test_ungelabeltes_foto_nimmt_nichts_weg(self):
        k = {"laenge_mm": 500, "seiten": {"1": seite([("f1", 0, 200), ("f2", 100, 300)])}}
        f = kla.fehlstellen(k, {"f1": [{"k": 1, "p": AUF_F1}], "f2": None})["1"]
        self.assertEqual(f["streifen"], [[0, 200]])

    def test_richtung_andersherum_spiegelt_die_streifen(self):
        k = {"laenge_mm": 500, "seiten": {"1": seite([("f1", 0, 200), ("f2", 100, 300)], richtung=-1)}}
        f = kla.fehlstellen(k, {"f1": [], "f2": [{"k": 1, "p": QUADRAT}]})["1"]
        self.assertEqual(f["streifen"], [[350, 500], [200, 350]])

    def test_riss_als_linie_mit_breite_in_mm(self):
        k = {"laenge_mm": 500, "seiten": {"1": seite([("f1", 0, 200)])}}
        riss = {"k": 4, "p": QUADRAT, "l": [[0.1, 0.5], [0.9, 0.5]], "w": 0.01}
        o = kla.fehlstellen(k, {"f1": [riss]})["1"]["objekte"][0]
        self.assertEqual((o["l"], o["w"]), ([[20, 50], [180, 50]], 2.0))

    def test_grund(self):
        k = {"laenge_mm": 500, "seiten": {"2": seite([("f1", 0, 200)], grund="schief")}}
        self.assertEqual(kla.fehlstellen(k, {"f1": [{"k": 0, "p": QUADRAT}]}), {})


if __name__ == "__main__":
    unittest.main()
