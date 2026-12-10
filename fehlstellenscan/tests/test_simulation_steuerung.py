"""Ablaufsteuerung (simulation/steuerung.py) und Blender-Export ohne Blender (simulation/blender_export.py)."""

import json
import math
import tempfile
import unittest
from pathlib import Path

from simulation import blender_export as be
from simulation import steuerung as st

HOEHEN = [80, 203, 80, 203]


class Fahrprofil(unittest.TestCase):
    def test_trapez_und_dreieck(self):
        self.assertAlmostEqual(st._fahrzeit(1000, 30, 300), 1000 / 30 + 0.1)
        self.assertAlmostEqual(st._fahrzeit(1, 150, 300), 2 * math.sqrt(1 / 300))
        for d, v in ((1000, 30), (1, 150), (50, 150)):
            dauer = st._fahrzeit(d, v, 300)
            self.assertEqual(st._weg(d, v, 300, 0), 0)
            self.assertAlmostEqual(st._weg(d, v, 300, dauer), d)
            wege = [st._weg(d, v, 300, dauer * k / 200) for k in range(201)]
            schritte = [b - a for a, b in zip(wege, wege[1:], strict=False)]
            self.assertGreaterEqual(min(schritte), -1e-9)
            self.assertLessEqual(max(schritte), v * dauer / 200 + 1e-9)


class Steuerung(unittest.TestCase):
    def test_fehler_der_steuerung(self):
        faelle = [([st.Fahre(100, 30)], "Referenz"),
                  ([st.Referenz(), st.Fahre(5000, 30)], "Endschalter"),
                  ([st.Referenz(), st.Fahre(100, 1000)], "Schrittfrequenz"),
                  ([st.Referenz(), st.Laser(True), st.Drehen(2)], "Laser"),
                  ([st.Referenz(), st.Drehen(3)], "Seite"),
                  ([st.Referenz(), st.Licht(True), st.Drehen(2)], "Licht")]
        for befehle, text in faelle:
            with self.subTest(text), self.assertRaisesRegex(st.Steuerfehler, text):
                st.ausfuehren(befehle)

    def test_ablauf_eines_balkens(self):
        ver = st.ausfuehren(st.ablauf(2023, HOEHEN))
        z = st.zusammenfassung(ver)
        self.assertAlmostEqual(z["bildabstand_mm"], 0.75)
        # jede Seite ganz: Laserlinie (Schlitten minus Versatz) vor dem Anfang bis hinter das Ende
        scans = [a for a in ver.abschnitte if a.art == "scan"]
        self.assertEqual([a.seite for a in scans], [1, 2, 3, 4])
        for a, h in zip(scans, HOEHEN, strict=True):
            versatz = (203 - h) * math.tan(math.radians(30))
            self.assertLess(a.x0 - versatz, -1.4)
            self.assertGreater(a.x1 - versatz, 2023 + 1.4)
            self.assertTrue(a.laser and a.kamera)
        # gedreht wird im Stillstand, mit Laser aus, dreimal
        dreh = [a for a in ver.abschnitte if a.art == "drehen"]
        self.assertEqual([a.seite for a in dreh], [2, 3, 4])
        self.assertTrue(all(not a.laser and a.x0 == a.x1 for a in dreh))
        # Lage stetig, Endschalter eingehalten
        m = st.Maschine()
        xs = [ver.lage(ver.dauer * k / 3000) for k in range(3001)]
        self.assertTrue(all(m.weg_von - 1e-9 <= x <= m.weg_bis for x in xs))
        self.assertLess(max(abs(b - a) for a, b in zip(xs, xs[1:], strict=False)), 150 * ver.dauer / 3000 + 1e-6)
        self.assertTrue(4 * 60 < z["dauer_s"] < 8 * 60)
        self.assertEqual(sum(z["bilder_je_seite"].values()), z["bilder"])
        self.assertGreater(z["bilder"], 4 * 2023 / 0.75)

    def test_drehen_ohne_eintauchen(self):
        for w in range(0, 361, 5):
            r = math.radians(w)
            ecke = max(abs(203 / 2 * math.sin(r) * s + 80 / 2 * math.cos(r) * t) for s in (-1, 1) for t in (-1, 1))
            self.assertGreaterEqual(st.mitte_hoehe(w, 203, 80), ecke - 1e-9)
        self.assertAlmostEqual(st.mitte_hoehe(0, 203, 80), 40)
        self.assertAlmostEqual(st.mitte_hoehe(90, 203, 80), 101.5)
        # Seite: Unterkante bleibt auf den Klötzen, die Achse sinkt, wenn das kleine Maß senkrecht steht
        self.assertAlmostEqual(st.mitte_quer(0, 203, 80), 0)
        self.assertAlmostEqual(st.mitte_quer(90, 203, 80), 40 - 101.5)
        for w in range(0, 361, 15):
            r = math.radians(w)
            halb = 203 / 2 * abs(math.cos(r)) + 80 / 2 * abs(math.sin(r))
            self.assertAlmostEqual(st.mitte_quer(w, 203, 80) - halb, -101.5)

    def test_keyframes(self):
        ver = st.ausfuehren(st.ablauf(2023, HOEHEN))
        kf = st.keyframes(ver, 203, 80)
        self.assertEqual(kf[0]["t"], 0)
        self.assertAlmostEqual(kf[-1]["t"], ver.dauer, places=3)
        self.assertEqual(kf[-1]["drehung"], 270)
        self.assertEqual({k["drehung"] for k in kf if k["laser"]}, {0, 90, 180, 270})
        # Licht genau dann an, wenn der Laser an ist (Scan), beim Drehen aus
        self.assertTrue(all(k["licht"] == k["laser"] for k in kf))
        self.assertLessEqual(max(b["t"] - a["t"] for a, b in zip(kf, kf[1:], strict=False)), 0.2 + 1e-3)


KOERPER = {"id": "B900", "laenge_mm": 2000.0, "breite_mm": 80.0, "hoehe_mm": 200.0,
           "seiten": {n: {"grund": None, "kacheln_mm": [1000.0, 1000.0]} for n in "1234"}}


class Export(unittest.TestCase):
    def test_auswahl_und_kacheln(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            for name, grund in (("B901", None), ("B902", "Fotos der Serie passen nicht aneinander")):
                k = json.loads(json.dumps(KOERPER))
                k["seiten"]["3"]["grund"] = grund
                (tmp / name / "koerper").mkdir(parents=True)
                (tmp / name / "koerper" / "koerper.json").write_text(json.dumps(k))
            (tmp / "B903" / "koerper").mkdir(parents=True)
            (tmp / "B903" / "koerper" / "koerper.json").write_text("{kaputt")
            self.assertEqual([p.name for p in be.galerie_balken(tmp)], ["B901"])
        self.assertEqual(be.kacheln(KOERPER, "2"), [("S2_0.jpg", 0.0, 0.5), ("S2_1.jpg", 0.5, 0.5)])
        self.assertEqual(be.masse(KOERPER), (2000.0, 200.0, 80.0))

    def test_szene(self):
        d, a, hg = be.szene(KOERPER)
        self.assertAlmostEqual(d["auflage_z"], a.hoehe_oben - 200)
        self.assertAlmostEqual(d["kamera"]["z"] - d["laser"]["z"], 300)
        self.assertTrue(hg.x_von < 0 and hg.x_bis > 2000)
        self.assertEqual(d["bauform"], "galgen")
        self.assertEqual(d["rahmen"], {"drehung_x": 0.0, "ort": [0.0, 0.0, 0.0]})
        json.dumps(d)

    def test_szene_seite_gekippt(self):
        d, a, _ = be.szene(KOERPER, bauform="seite")
        self.assertEqual(a.bauform, "seite")
        self.assertAlmostEqual(d["rahmen"]["drehung_x"], 90.0)
        self.assertEqual(d["rahmen"]["ort"], [0.0, a.hoehe_oben, a.mitte_seite])
        self.assertTrue(all("mitte_quer" in k for k in d["keyframes"]))
        json.dumps(d)


if __name__ == "__main__":
    unittest.main()
