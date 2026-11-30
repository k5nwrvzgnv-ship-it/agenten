"""Tests der Versuchsübersicht für die Trainingsseite (aufnahme/versuche.py)."""

import json
import tempfile
import unittest
from pathlib import Path

from aufnahme import versuche as v

PIXEL = {"riss-unet": {
    "pruef": {"kacheln": 2, "schwellen": {"0.25": {"R": 0.6, "P": 0.7, "F1": 0.65, "klebefugen": 0, "klebefugen_gesehen": 0},
                                          "0.5": {"R": 0.5, "P": 0.7, "F1": 0.58, "klebefugen": 0, "klebefugen_gesehen": 0}}},
    "haerte": {"kacheln": 3, "schwellen": {"0.25": {"R": 0.7, "P": 0.4, "F1": 0.5, "klebefugen": 5, "klebefugen_gesehen": 2},
                                           "0.5": {"R": 0.9, "P": 0.9, "F1": 0.9, "klebefugen": 5, "klebefugen_gesehen": 4}}}}}
IOU = {"nacht-n150": {"haerte": {"konfidenz": 0.25, "iou": {"0.3": {"crack": {"R": 0.42, "P": 0.74, "markiert": 113,
                                                                             "vorhergesagt": 65, "treffer": 47}}}}},
       "kreuz-g1": {"pruef": {"konfidenz": 0.25, "iou": {"0.3": {"live_knot": {"R": 0.5}}}}}}


def ablage(t: Path) -> Path:
    (t / "pixel-auswertung.json").write_text(json.dumps(PIXEL), encoding="utf-8")
    (t / "iou-auswertung.json").write_text(json.dumps(IOU), encoding="utf-8")
    for teil, stem in (("pruef", "B009_S1_001_x00000_y00000"), ("haerte", "B025_S1_002_x00838_y00720")):
        (t / "riss-unet" / teil).mkdir(parents=True)
        (t / "riss-unet" / teil / "groessen.json").write_text(json.dumps({stem: [10, 10]}), encoding="utf-8")
    (t / "riss-unet" / "bilder").mkdir()
    (t / "riss-unet" / "bilder" / "B025_S1_002.jpg").write_bytes(b"jpg")
    return t


class Zusammenfassung(unittest.TestCase):
    def test_schwelle_aus_pruefgruppe_objekte_nur_risse_fotos_mit_bild(self):
        with tempfile.TemporaryDirectory() as t:
            z = v.zusammenfassung(ablage(Path(t)))
            lauf = z["pixel"][0]
            self.assertEqual((lauf["name"], lauf["schwelle"]), ("riss-unet", 0.25))
            self.assertEqual(lauf["teile"]["haerte"]["R"], 0.7)        # nicht das bessere 0,5 des Härtetests
            self.assertEqual([o["name"] for o in z["objekte"]], ["nacht-n150"])
            self.assertEqual(z["konfidenz"], 0.25)
            self.assertEqual([(f["foto"], f["teil"], f["laeufe"]) for f in z["fotos"]],
                             [("B025_S1_002", "haerte", ["riss-unet"])])

    def test_leer_ohne_dateien(self):
        with tempfile.TemporaryDirectory() as t:
            z = v.zusammenfassung(Path(t))
            self.assertEqual((z["pixel"], z["objekte"], z["fotos"]), ([], [], []))


class Bild(unittest.TestCase):
    def test_nur_vorhandene_bilder_nach_muster(self):
        with tempfile.TemporaryDirectory() as t:
            t = ablage(Path(t))
            self.assertEqual(v.bild("riss-unet", "B025_S1_002", t).name, "B025_S1_002.jpg")
            for lauf, foto in (("../riss-unet", "B025_S1_002"), ("riss-unet", "../x"), ("riss-unet", "B025_S1_003"),
                               ("Riss", "B025_S1_002")):
                with self.assertRaises(ValueError):
                    v.bild(lauf, foto, t)


if __name__ == "__main__":
    unittest.main()
