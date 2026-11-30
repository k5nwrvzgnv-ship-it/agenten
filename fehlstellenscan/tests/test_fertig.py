"""Kette.fertig zählt leere, nie geprüfte Vorlabels nicht mit; KI-Sicht bekommt bei Einzelaufnahmen Maße aus dem Plan
statt 0 x 0 mm (beide Funde vom 29.11.2026, Jan 30.11.2026 „beide beheben“)."""

import tempfile
import unittest
from pathlib import Path

import claudelabel as cl
import vorlabel_claude as vc
from aufnahme import kette as k

PLAN = {"frei": True, "einzeln": True, "zuschnitt": [0.1685, 0.03, 0.7035, 0.9], "voll_mm": 421.69,
        "laengs_mm": 296.658915, "quer_mm": 284.64075}       # wie B023 S1 001
FOTO = {"breite_px": 4032, "hoehe_px": 3024, "px_je_mm": None, "plan": PLAN}


class Fertig(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.kette = k.Kette(Path(self.tmp.name), lambda i: {}, lambda: [])

    def tearDown(self):
        self.tmp.cleanup()

    def fertig(self, label):
        self.kette.label = lambda f: label
        return self.kette.fertig({})

    def test_leeres_vorlabel_ist_nicht_fertig(self):
        self.assertFalse(self.fertig({"von": "vorlabel", "objekte": []}))

    def test_offenes_vorlabel_ist_nicht_fertig(self):
        self.assertFalse(self.fertig({"von": "vorlabel", "objekte": [{"ok": False}]}))

    def test_bestaetigtes_vorlabel_ist_fertig(self):
        self.assertTrue(self.fertig({"von": "vorlabel", "objekte": [{"ok": True}, {"ok": True}]}))

    def test_von_hand_leer_gespeichert_ist_fertig(self):
        self.assertTrue(self.fertig({"von": "jan", "objekte": []}))

    def test_ohne_label_nicht_fertig(self):
        self.assertFalse(self.fertig(None))


class Masse(unittest.TestCase):
    def test_einzelaufnahme_maße_aus_dem_plan(self):
        m = vc.masse(FOTO, PLAN["zuschnitt"], PLAN)
        self.assertAlmostEqual(m["breite_mm"], PLAN["laengs_mm"], places=1)
        self.assertAlmostEqual(m["hoehe_mm"], PLAN["quer_mm"], places=1)
        self.assertAlmostEqual(vc.px_je_mm(FOTO, PLAN), 4032 / 421.69)

    def test_eingetragener_massstab_geht_vor(self):
        self.assertEqual(vc.px_je_mm({**FOTO, "px_je_mm": 22.0}, PLAN), 22.0)

    def test_ohne_massstab_null_und_prompt_sagt_unbekannt(self):
        self.assertEqual(vc.masse(FOTO, None), {"breite_mm": 0.0, "hoehe_mm": 0.0})
        self.assertEqual(cl.groesse({"breite_mm": 0.0, "hoehe_mm": 0.0}), "Maße unbekannt")
        self.assertEqual(cl.groesse({"breite_mm": 296.7, "hoehe_mm": 284.6}), "Bild etwa 297 x 285 mm")


if __name__ == "__main__":
    unittest.main()
