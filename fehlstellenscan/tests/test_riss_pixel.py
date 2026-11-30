"""Tests für das Pixelmodell der Risse (aufnahme/riss_pixel.py): Masken, Stücke, Messung mit Toleranz, Auswertung."""

import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from aufnahme import riss_pixel as rp

NAMEN = ["live_knot", "crack", "riss_klebefuge"]
DATA = "names:\n  0: live_knot\n  1: crack\n  2: riss_klebefuge\n"


def linie(h=100, w=100, y=50, x0=10, x1=90, dicke=1):
    m = np.zeros((h, w), dtype=bool)
    m[y:y + dicke, x0:x1] = True
    return m


class Masken(unittest.TestCase):
    def test_polygone_mit_und_ohne_konfidenz(self):
        text = "1 0.1 0.1 0.5 0.1 0.5 0.2\n2 0.1 0.1 0.5 0.1 0.5 0.2 0.8\n\n1 0.1 0.1\n"
        p = rp.polygone(text, 200, 100)
        self.assertEqual([(k, c) for k, _, c in p], [(1, None), (2, 0.8)])
        np.testing.assert_allclose(p[0][1][1], [100, 10])

    def test_maske_zeichnet_auch_schmale_umrisse(self):
        m = rp.maske([np.array([[10, 20], [60, 20], [60, 20.2]])], 80, 40)
        self.assertTrue(m[20, 10:60].all())
        self.assertEqual(m.shape, (40, 80))

    def test_klasse_nummer(self):
        self.assertEqual(rp.klasse_nummer(NAMEN, "crack"), 1)
        self.assertIsNone(rp.klasse_nummer(["crack"], "riss_klebefuge"))


class Stuecke(unittest.TestCase):
    def test_zwei_stuecke_kleines_weg_und_konfidenz(self):
        karte = np.zeros((100, 100), dtype=np.float32)
        karte[10:14, 10:60] = 0.9
        karte[70:74, 20:80] = 0.6
        karte[90:92, 90:92] = 1.0          # 4 Pixel: Rauschen
        teile = rp.stuecke(karte, 0.5, 20)
        self.assertEqual(len(teile), 2)
        self.assertEqual(sorted(round(c, 2) for _, c in teile), [0.6, 0.9])

    def test_ein_pixel_breite_linie_wird_stueck(self):
        karte = linie().astype(np.float32)
        teile = rp.stuecke(karte, 0.5, 20)
        self.assertEqual(len(teile), 1)
        self.assertGreaterEqual(len(teile[0][0]), 3)

    def test_zeilen_und_zurueck(self):
        karte = np.zeros((50, 100), dtype=np.float32)
        karte[10:20, 10:40] = 0.7
        text = rp.zeilen(rp.stuecke(karte), 1, 100, 50)
        k, punkte, konf = rp.polygone(text, 100, 50)[0]
        self.assertEqual((k, round(konf, 2)), (1, 0.7))
        self.assertTrue(rp.maske([punkte], 100, 50)[15, 25])


class Messung(unittest.TestCase):
    def test_laenge_gerade_und_schraeg(self):
        self.assertAlmostEqual(rp.laenge(linie(x0=0, x1=10)), 9)
        schraeg = np.eye(10, dtype=bool)
        self.assertAlmostEqual(rp.laenge(schraeg), 9 * math.sqrt(2))
        treppe = np.zeros((3, 3), dtype=bool)
        treppe[0, 0] = treppe[0, 1] = treppe[1, 1] = True      # Ecke: nur gerade Schritte zählen
        self.assertAlmostEqual(rp.laenge(treppe), 2)

    def test_versatz_innerhalb_und_ausserhalb_der_toleranz(self):
        mark = linie(y=50)
        nah = rp.toleranz_zaehlen(mark, linie(y=52), 3)
        self.assertEqual((nah["gefunden"], nah["richtig"]), (80, 80))
        weit = rp.toleranz_zaehlen(mark, linie(y=55), 3)
        self.assertEqual((weit["gefunden"], weit["richtig"]), (0, 0))

    def test_halber_riss_gefunden(self):
        z = rp.toleranz_zaehlen(linie(), linie(x0=10, x1=50), 3)
        self.assertEqual((z["markiert"], z["gefunden"], z["vorhergesagt"], z["richtig"]), (80, 43, 40, 40))
        self.assertAlmostEqual(z["laenge_gefunden"], 42)

    def test_leer_auf_beiden_seiten(self):
        leer = np.zeros((20, 20), dtype=bool)
        z = rp.toleranz_zaehlen(leer, leer)
        self.assertEqual((z["markiert"], z["vorhergesagt"]), (0, 0))
        k = rp.kennzahlen(z | {"klebefugen_gesehen": 0, "klebefugen": 0})
        self.assertEqual((k["R"], k["P"], k["F1"]), (None, None, None))

    def test_getroffen_nach_anteil(self):
        objekt = linie()
        self.assertTrue(rp.getroffen(objekt, rp.abstand(linie(x0=10, x1=60))))
        self.assertFalse(rp.getroffen(objekt, rp.abstand(linie(x0=10, x1=40))))
        self.assertFalse(rp.getroffen(objekt, rp.abstand(np.zeros_like(objekt))))

    def test_grosse_flaeche_bleibt_unverduennt(self):
        m = np.zeros((100, 100), dtype=bool)
        m[10:60, 10:60] = True                           # 25 % der Fläche
        self.assertTrue((rp.mittellinie(m) == m).all())
        self.assertLess(rp.mittellinie(m, max_anteil=0.3).sum(), 100)

    def test_mittellinie_eines_breiten_risses(self):
        sk = rp.mittellinie(linie(dicke=5))
        self.assertLessEqual(sk.sum(axis=0).max(), 1)
        self.assertGreater(sk.sum(), 60)


def ablage(wurzel: Path, lauf: str, karte: bool) -> Path:
    """Ein Lauf mit Teil haerte, eine Kachel 100 x 100: markiert ein Riss (y 50) und ein Klebefugen-Riss (y 20)."""
    ort = wurzel / lauf / "haerte"
    (ort / "markierung").mkdir(parents=True)
    (wurzel / lauf / "data.yaml").write_text(DATA, encoding="utf-8")
    (ort / "groessen.json").write_text(json.dumps({"k1": [100, 100]}), encoding="utf-8")
    (ort / "markierung" / "k1.txt").write_text("1 0.1 0.49 0.9 0.49 0.9 0.51 0.1 0.51\n"
                                               "2 0.1 0.19 0.9 0.19 0.9 0.21 0.1 0.21\n", encoding="utf-8")
    if karte:
        k = np.zeros((100, 100), dtype=np.uint8)
        k[49:52, 10:90] = 230              # Riss sicher gefunden
        k[19:22, 10:90] = 100              # Klebefugen-Riss nur bei tiefer Schwelle
        (ort / "karten").mkdir()
        Image.fromarray(k).save(ort / "karten" / "k1.png")
    else:
        (ort / "vorhersage" / "labels").mkdir(parents=True)
        (ort / "vorhersage" / "labels" / "k1.txt").write_text(
            "1 0.1 0.49 0.5 0.49 0.5 0.51 0.1 0.51 0.3\n0 0.1 0.1 0.2 0.1 0.2 0.2 0.9\n", encoding="utf-8")
    return ort


class Auswertung(unittest.TestCase):
    def test_karte_mit_schwellen_und_klebefugen(self):
        with tempfile.TemporaryDirectory() as t:
            ort = ablage(Path(t), "riss-unet", karte=True)
            e = rp.teil_pixel(ort, NAMEN, (0.3, 0.5))
            tief, hoch = e["schwellen"]["0.3"], e["schwellen"]["0.5"]
            self.assertEqual(hoch["R"], 1.0)
            self.assertEqual(hoch["P"], 1.0)
            self.assertEqual((hoch["klebefugen_gesehen"], hoch["klebefugen"]), (0, 1))
            self.assertEqual(tief["klebefugen_gesehen"], 1)
            self.assertLess(tief["P"], 0.6)               # Klebefuge als Riss gezählt: Fehlalarm

    def test_yolo_ausgabe_nur_rissklasse_und_konfidenz(self):
        with tempfile.TemporaryDirectory() as t:
            ort = ablage(Path(t), "nacht-n150", karte=False)
            e = rp.teil_pixel(ort, NAMEN, (0.25, 0.5))
            self.assertAlmostEqual(e["schwellen"]["0.25"]["R"], 0.5, delta=0.06)
            self.assertEqual(e["schwellen"]["0.25"]["P"], 1.0)
            self.assertEqual(e["schwellen"]["0.5"]["R"], 0.0)

    def test_auswerten_schreibt_datei_und_text(self):
        with tempfile.TemporaryDirectory() as t:
            ablage(Path(t), "riss-unet", karte=True)
            ablage(Path(t), "nacht-n150", karte=False)
            gesamt = rp.auswerten(Path(t), ["riss-unet"])
            self.assertEqual(list(gesamt), ["riss-unet"])
            self.assertTrue((Path(t) / rp.ERGEBNIS).exists())
            self.assertIn("bestes F1", rp.text(gesamt))

    def test_ohne_rissklasse_klare_meldung(self):
        with tempfile.TemporaryDirectory() as t:
            ort = ablage(Path(t), "x", karte=True)
            with self.assertRaises(ValueError):
                rp.teil_pixel(ort, ["live_knot"])

    def test_beste_schwelle_nach_pruefgruppe(self):
        teile = {"pruef": {"schwellen": {"0.1": {"F1": 0.5}, "0.25": {"F1": 0.6}, "0.5": {"F1": 0.6}}},
                 "haerte": {"schwellen": {"0.1": {"F1": 0.9}, "0.25": {"F1": 0.1}, "0.5": {"F1": 0.1}}}}
        self.assertEqual(rp.beste_schwelle(teile), "0.25")          # Gleichstand: die kleinere, Härtetest zählt nicht
        self.assertEqual(rp.beste_schwelle({"haerte": teile["haerte"]}), "0.1")

    def test_foto_von(self):
        self.assertEqual(rp.foto_von("B025_S1_001_einzeln_20261127-144651-807_x00838_y00720"),
                         ("B025_S1_001_einzeln_20261127-144651-807", 838, 720))
        with self.assertRaises(ValueError):
            rp.foto_von("B025_S1_001")

    def test_ueberlagerung_farben(self):
        rgb = np.full((40, 40, 3), 200, np.uint8)
        riss, klebe, vor = (np.zeros((40, 40), bool) for _ in range(3))
        riss[10, 5:15] = vor[10, 5:15] = True
        vor[30, 25:35] = klebe[20, 20:30] = True
        b = rp.ueberlagerung(rgb, riss, klebe, vor, dicke=3)
        self.assertEqual(tuple(b[10, 10]), rp.FARBEN["gefunden"])
        self.assertEqual(tuple(b[30, 30]), rp.FARBEN["falsch"])
        self.assertEqual(tuple(b[20, 22]), rp.FARBEN["klebe"])
        self.assertEqual(tuple(b[0, 0]), (150, 150, 150))             # abgedunkelt

    def test_bilder_setzt_kacheln_zusammen(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            ort = ablage(t, "riss-unet", karte=True)
            stem = "B001_S1_001_x00000_y00000"
            (ort / "markierung" / "k1.txt").rename(ort / "markierung" / f"{stem}.txt")
            (ort / "karten" / "k1.png").rename(ort / "karten" / f"{stem}.png")
            (ort / "groessen.json").write_text(json.dumps({stem: [100, 100]}), encoding="utf-8")
            rp.auswerten(t)
            (t / "auf" / "B001" / "zuschnitt").mkdir(parents=True)
            Image.new("RGB", (100, 100), (200, 180, 150)).save(t / "auf" / "B001" / "zuschnitt" / "B001_S1_001.jpg")
            fertig = rp.bilder(t, t / "auf", breite=50)
            self.assertEqual([p.name for p in fertig], ["B001_S1_001.jpg"])
            with Image.open(fertig[0]) as b:
                self.assertEqual(b.size, (50, 50))
            Image.new("RGB", (120, 100)).save(t / "auf" / "B001" / "zuschnitt" / "B001_S1_001.jpg")
            self.assertEqual(rp.bilder(t, t / "auf"), [])               # neu zugeschnitten: ausgelassen

    def test_kein_torch(self):
        self.assertNotIn("torch", sys.modules)


if __name__ == "__main__":
    unittest.main()
