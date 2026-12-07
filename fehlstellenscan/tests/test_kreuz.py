"""Tests der Kreuzvalidierung (aufnahme/kreuz.py): Aufteilung, kein Durchsickern, Dateien, Läufe mit yolo-Attrappe."""

import json
import os
import stat
import tempfile
import unittest
from pathlib import Path

from aufnahme import kreuz as kz

ZAHL = {"B009": 12, "B011": 25, "B013": 65, "B015": 25, "B019": 53, "B021": 143, "B022": 67, "B027": 22}


def kacheln(zahl=ZAHL, je=3):
    return {b: [f"/x/images/train/{b}_S1_001_x{i:05d}_y00000.jpg" for i in range(je)] for b in zahl}


class Aufteilung(unittest.TestCase):
    def test_jeder_balken_genau_einmal(self):
        g = kz.gruppen(ZAHL)
        self.assertEqual(len(g), 4)
        self.assertEqual(sorted(b for x in g for b in x), sorted(ZAHL))

    def test_ausgeglichen_und_gleich_bei_jedem_aufruf(self):
        g = kz.gruppen(ZAHL)
        summen = [sum(ZAHL[b] for b in x) for x in g]
        self.assertLess(max(summen) - min(summen), 70)     # B021 allein hat 143, die Gruppen liegen darum nicht gleich
        self.assertEqual(g, kz.gruppen(dict(reversed(list(ZAHL.items())))))

    def test_weniger_balken_als_gruppen(self):
        self.assertEqual(len(kz.gruppen({"B001": 3, "B002": 4, "B003": 5})), 3)
        with self.assertRaises(ValueError):
            kz.gruppen({"B001": 3})

    def test_balken_von_kachelname(self):
        self.assertEqual(kz.balken_von("B009_S1_001_einzeln_20261127-140915-142_x00000_y01024.jpg"), "B009")

    def test_halbe_laesst_balken_draussen(self):
        k = kacheln()
        h = kz.halbe(k, sorted(k))
        self.assertTrue(0 < len(h) < len(k))
        self.assertEqual(kz.halbe(k, ["B009", "B011"]), ["B009"])
        with self.assertRaises(ValueError):
            kz.halbe(k, ["B009"])


class Plaene(unittest.TestCase):
    def test_nie_dasselbe_in_training_und_pruefung(self):
        for lauf in kz.plaene(kacheln(), ZAHL, ["h.jpg"]):
            self.assertFalse(set(lauf["train"]) & set(lauf["val"]), lauf["name"])
            self.assertFalse(set(lauf["train_kacheln"]) & set(lauf["val_kacheln"]))
            self.assertTrue(lauf["val_kacheln"] and lauf["train_kacheln"])

    def test_alle_zuerst_und_nur_mit_haertetest(self):
        laeufe = kz.plaene(kacheln(), ZAHL, ["/x/images/val/B023_a.jpg"])
        self.assertEqual(laeufe[0]["name"], "kreuz-alle")
        self.assertEqual(sorted(laeufe[0]["train"]), sorted(ZAHL))
        self.assertEqual(laeufe[0]["val_kacheln"], ["/x/images/val/B023_a.jpg"])
        self.assertEqual(len(laeufe), 13)

    def test_jedes_foto_einmal_in_der_pruefung(self):
        laeufe = [x for x in kz.plaene(kacheln(), ZAHL, []) if x["name"].endswith("-kodytek")]
        val = [p for x in laeufe for p in x["val_kacheln"]]
        self.assertEqual(sorted(val), sorted(p for v in kacheln().values() for p in v))

    def test_reihenfolge_und_zahl(self):
        namen = [x["name"] for x in kz.plaene(kacheln(), ZAHL, [])]
        self.assertEqual(len(namen), 12)            # ohne Härtetest kein kreuz-alle
        self.assertEqual([n.rsplit("-", 1)[1] for n in namen], ["kodytek"] * 4 + ["standard"] * 4 + ["halb"] * 4)
        halb = next(x for x in kz.plaene(kacheln(), ZAHL, []) if x["name"] == "kreuz-g1-halb")
        voll = next(x for x in kz.plaene(kacheln(), ZAHL, []) if x["name"] == "kreuz-g1-kodytek")
        self.assertLess(len(halb["train"]), len(voll["train"]))
        self.assertEqual(halb["val"], voll["val"])


class Bestaetigt(unittest.TestCase):
    class Kette:
        def __init__(self, label, fertig=True):
            self.x, self.f = label, fertig

        def fertig(self, f):
            return self.f

        def label(self, f):
            return self.x

    def test_leeres_vorlabel_zaehlt_nicht(self):
        self.assertFalse(kz.bestaetigt(self.Kette({"von": "vorlabel", "objekte": []}), {}))

    def test_offenes_vorlabel_zaehlt_nicht(self):
        self.assertFalse(kz.bestaetigt(self.Kette({"von": "vorlabel", "objekte": [{"ok": False}]}, False), {}))

    def test_von_hand_gespeichert_zaehlt_auch_leer(self):
        self.assertTrue(kz.bestaetigt(self.Kette({"von": "felix", "objekte": []}), {}))
        self.assertTrue(kz.bestaetigt(self.Kette({"von": "vorlabel", "objekte": [{"ok": True}]}), {}))


class Dateien(unittest.TestCase):
    def setUp(self):
        self.t = Path(tempfile.mkdtemp())
        satz = self.t / "datensaetze" / "kreuz-1"
        for teil, balken in (("train", ["B009", "B011", "B013"]), ("val", ["B023"])):
            (satz / "images" / teil).mkdir(parents=True)
            (satz / "labels" / teil).mkdir(parents=True)
            for b in balken:
                for i in range(2):
                    (satz / "images" / teil / f"{b}_S1_00{i}_x00000_y00000.jpg").write_bytes(b"x")
                    (satz / "labels" / teil / f"{b}_S1_00{i}_x00000_y00000.txt").write_text("0 .1 .1 .2 .1 .2 .2\n1 .3 .3 .4 .3 .4 .4\n")
        self.satz = satz

    def test_kacheln_lesen(self):
        k, h, z = kz.kacheln_lesen(self.satz)
        self.assertEqual(sorted(k), ["B009", "B011", "B013"])
        self.assertEqual(len(h), 2)
        self.assertEqual(z["B009"], 4)

    def test_schreiben_und_befehle(self):
        k, h, z = kz.kacheln_lesen(self.satz)
        laeufe = kz.plaene(k, z, h, 3)
        ziel = kz.schreiben(self.satz, laeufe, h, ["a", "b"])
        lauf = laeufe[0]
        self.assertEqual(len((ziel / lauf["name"] / "val.txt").read_text().split()), len(lauf["val_kacheln"]))
        self.assertIn("1: b", (ziel / lauf["name"] / "data.yaml").read_text())
        self.assertIn("haerte.txt", (ziel / "haerte.yaml").read_text())
        self.assertEqual(len(json.loads((ziel / "plan.json").read_text())), 10)
        (self.t / "runs" / "segment" / kz.KODYTEK / "weights").mkdir(parents=True)
        (self.t / "runs" / "segment" / kz.KODYTEK / "weights" / "best.pt").write_bytes(b"x")
        tr, ha = kz.befehle(self.t, "yolo", ziel, lauf, 40)
        self.assertIn("epochs=40", tr)
        self.assertIn("imgsz=1280", tr)
        self.assertTrue(any(a.startswith("model=") and a.endswith("best.pt") for a in tr))
        self.assertIn("name=haerte", ha)
        self.assertIsNone(kz.befehle(self.t, "yolo", ziel, laeufe[0] | {"haerte": 0})[1])

    def test_aeste_zusammenlegen(self):
        k, h, z = kz.kacheln_lesen(self.satz)
        kz.schreiben(self.satz, kz.plaene(k, z, h, 3), h, ["live_knot", "dead_knot", "knot_missing", "knot_with_crack"])
        neu = kz.zusammenlegen(self.satz, self.t / "datensaetze" / "aeste", kz.AESTE, {0: "ast"})
        zeilen = (neu / "labels" / "train" / "B009_S1_000_x00000_y00000.txt").read_text().splitlines()
        self.assertEqual([x.split()[0] for x in zeilen], ["0", "0"])
        self.assertTrue(zeilen[1].endswith(".3 .3 .4 .3 .4 .4"))
        self.assertEqual(os.stat(neu / "images" / "val" / "B023_S1_000_x00000_y00000.jpg").st_ino,
                         os.stat(self.satz / "images" / "val" / "B023_S1_000_x00000_y00000.jpg").st_ino)
        yaml = (neu / "plaene" / "kreuz-g1-kodytek" / "data.yaml").read_text()
        self.assertIn("0: ast", yaml)
        self.assertIn("1: dead_knot", yaml)
        self.assertNotIn(str(self.satz) + "/", yaml)
        liste = (neu / "plaene" / "kreuz-g1-kodytek" / "val.txt").read_text().split()
        self.assertTrue(liste and all(x.startswith(str(neu)) for x in liste))
        with self.assertRaises(FileExistsError):
            kz.zusammenlegen(self.satz, neu, kz.AESTE, {})

    def test_nachtplan_und_befehle(self):
        plan = kz.nacht_plan(self.t / "datensaetze")
        self.assertEqual([x["name"] for x in plan][-1], "nacht-m150")
        aeste = next(x for x in plan if x["name"] == "nacht-n150-aeste")
        self.assertIn(kz.SATZ_AESTE, aeste["daten"])
        tr, ha = kz.befehle(self.t, "yolo", self.t, aeste)
        self.assertIn("model=yolo11n-seg.pt", tr)
        self.assertIn("epochs=150", tr)
        self.assertIn("patience=50", tr)
        self.assertIn(f"data={aeste['daten']}", tr)
        self.assertIn(f"data={aeste['haerte_daten']}", ha)

    def test_ohne_kodytek_modell_bricht_es_ab_statt_zu_tauschen(self):
        with self.assertRaises(FileNotFoundError):
            kz.modell_pfad(self.t, "kodytek")
        self.assertEqual(kz.modell_pfad(self.t, "standard"), "yolo11n-seg.pt")

    def test_laufen_ueberspringt_fertige_und_meldet_fehler(self):
        k, h, z = kz.kacheln_lesen(self.satz)
        ziel = kz.schreiben(self.satz, kz.plaene(k, z, h, 3), h, ["a", "b"])
        modell = self.t / "runs" / "segment" / kz.KODYTEK / "weights"
        modell.mkdir(parents=True)
        (modell / "best.pt").write_bytes(b"x")
        bin_ = self.t / ".venv" / "bin"
        bin_.mkdir(parents=True)
        yolo = bin_ / "yolo"
        yolo.write_text('#!/bin/sh\necho "$*" >> "$(dirname "$0")/aufrufe"\n'
                        'case "$*" in *kreuz-g2-kodytek*) exit 3;; esac\n'
                        'for a in "$@"; do case $a in project=*) p=${a#project=};; name=*) n=${a#name=};; esac; done\n'
                        'mkdir -p "$p/$n/weights"; : > "$p/$n/weights/best.pt"\n')
        yolo.chmod(yolo.stat().st_mode | stat.S_IEXEC)
        vorab = self.t / "runs" / "segment" / "kreuz-g1-kodytek" / "weights"
        vorab.mkdir(parents=True)
        (vorab / "best.pt").write_bytes(b"x")
        os.environ["PATH"], alt = str(bin_) + os.pathsep + "/usr/bin:/bin", os.environ["PATH"]
        try:
            erg = kz.laufen(self.t, ziel, 1)
        finally:
            os.environ["PATH"] = alt
        self.assertEqual(erg["kreuz-g1-kodytek"], "schon fertig")
        self.assertTrue(erg["kreuz-g2-kodytek"].startswith("Fehler (Code 3)"))
        self.assertEqual(erg["kreuz-g3-kodytek"], "fertig")
        aufrufe = (bin_ / "aufrufe").read_text()
        self.assertNotIn("name=kreuz-g1-kodytek", aufrufe)
        self.assertIn("name=haerte", aufrufe)


def quadrat(x, y, a, b=None):
    import numpy as np
    b = b or a
    return np.array([[x, y], [x + a, y], [x + a, y + b], [x, y + b]], dtype=float)


class IouAuswertung(unittest.TestCase):
    def test_schmaler_riss_zaehlt_erst_bei_iou_0_3(self):
        # markiert 100 x 3, vorhergesagt 100 x 9 darüber: IoU 0,4 (Raster mit Rand), also Treffer nur bei 0,3
        mark = [(4, quadrat(0, 0, 100, 3), None)]
        vor = [(4, quadrat(0, 0, 100, 9), 0.6)]
        self.assertEqual(kz.zaehlen(mark, vor, 0.3)[4], [1, 1, 1])
        self.assertEqual(kz.zaehlen(mark, vor, 0.5)[4], [1, 1, 0])

    def test_konfidenz_und_jede_markierung_nur_einmal(self):
        mark = [(4, quadrat(0, 0, 20), None)]
        vor = [(4, quadrat(0, 0, 20), 0.9), (4, quadrat(1, 1, 20), 0.8), (4, quadrat(0, 0, 20), 0.1)]
        self.assertEqual(kz.zaehlen(mark, vor, 0.3)[4], [1, 2, 1])

    def test_ast_gruppe_zaehlt_vertauschte_astklasse(self):
        mark = [(1, quadrat(0, 0, 20), None)]
        vor = [(3, quadrat(0, 0, 20), 0.9)]
        self.assertEqual(kz.zaehlen(mark, vor, 0.5)[1], [1, 0, 0])
        self.assertEqual(kz.zaehlen(mark, vor, 0.5, gruppe={k: 0 for k in kz.AST_GRUPPE})[0], [1, 1, 1])

    def test_listen_eines_laufs(self):
        with tempfile.TemporaryDirectory() as tmp:
            w = Path(tmp)
            plaene = w / "satz" / "plaene"
            (plaene / "kreuz-g1").mkdir(parents=True)
            (plaene / "haerte.txt").write_text("x\n")
            (plaene / "kreuz-g1" / "val.txt").write_text("y\n")
            (plaene / "kreuz-g1" / "data.yaml").write_text(f'path: "{w}"\nval: "{plaene / "kreuz-g1" / "val.txt"}"\n')
            (plaene / "haerte.yaml").write_text(f'val: "{plaene / "haerte.txt"}"\n')
            lauf = w / "runs" / "kreuz-g1"
            lauf.mkdir(parents=True)
            (lauf / "args.yaml").write_text(f"task: segment\ndata: {plaene / 'kreuz-g1' / 'data.yaml'}\n")
            self.assertEqual(kz.listen_eines_laufs(lauf), {"pruef": plaene / "kreuz-g1" / "val.txt",
                                                           "haerte": plaene / "haerte.txt"})
            (lauf / "args.yaml").write_text(f"data: {plaene / 'haerte.yaml'}\n")
            self.assertEqual(kz.listen_eines_laufs(lauf), {"haerte": plaene / "haerte.txt"})
        self.assertEqual(kz.label_von_bild(Path("/s/images/val/B023_1.jpg")), Path("/s/labels/val/B023_1.txt"))

    def test_auswerten_ordner(self):
        with tempfile.TemporaryDirectory() as tmp:
            o = Path(tmp)
            teil = o / "nacht-n150" / "haerte"
            (teil / "markierung").mkdir(parents=True)
            (teil / "vorhersage" / "labels").mkdir(parents=True)
            namen = ["live_knot", "dead_knot", "knot_missing", "knot_with_crack", "crack"]
            (o / "nacht-n150" / "data.yaml").write_text("path: x\nnames:\n" + "".join(
                f"  {i}: {n}\n" for i, n in enumerate(namen)))
            (teil / "groessen.json").write_text(json.dumps({"a": [100, 100], "b": [100, 100]}))
            (teil / "markierung" / "a.txt").write_text("4 0 0 1 0 1 0.03 0 0.03\n1 0 0.5 0.2 0.5 0.2 0.7 0 0.7\n")
            (teil / "markierung" / "b.txt").write_text("")
            (teil / "vorhersage" / "labels" / "a.txt").write_text(
                "4 0 0 1 0 1 0.09 0 0.09 0.7\n0 0 0.5 0.2 0.5 0.2 0.7 0 0.7 0.9\n")
            ergebnis = kz.auswerten(o)
            e = ergebnis["nacht-n150"]["haerte"]
            self.assertEqual(e["kacheln"], 2)
            self.assertEqual(e["iou"]["0.3"]["crack"]["R"], 1.0)
            self.assertEqual(e["iou"]["0.5"]["crack"]["R"], 0.0)
            self.assertEqual(e["iou"]["0.5"]["dead_knot"]["R"], 0.0)
            self.assertEqual(e["iou"]["0.5"]["ast (alle)"]["R"], 1.0)
            self.assertTrue((o / "iou-auswertung.json").exists())
            self.assertIn("crack", kz.text(ergebnis))


if __name__ == "__main__":
    unittest.main()


class GpuVorhersagen(unittest.TestCase):
    def test_umschluesseln_wie_im_training(self):
        text = "4 0.1 0.1 0.2 0.2 0.3 0.1\n19 0.5 0.5 0.6 0.6 0.7 0.5\n6 0.1 0.1 0.2 0.2 0.3 0.1\n12 0 0 1 0 1 1\n\n"
        self.assertEqual(kz.umschluesseln(text, kz.K6),
                         "0 0.1 0.1 0.2 0.2 0.3 0.1\n0 0.5 0.5 0.6 0.6 0.7 0.5\n3 0 0 1 0 1 1\n")
        self.assertEqual(sorted(set(kz.K6.values())), list(range(len(kz.K6_NAMEN))))

    def test_gpu_vorhersagen_mit_attrappe(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp:
            w = Path(tmp)
            export = w / "altholz-3"
            for ordner in ("val", "test"):
                (export / "images" / ordner).mkdir(parents=True)
                (export / "labels" / ordner).mkdir(parents=True)
                Image.new("RGB", (40, 30)).save(export / "images" / ordner / f"B001_S1_{ordner}_x00000_y00000.jpg")
                (export / "labels" / ordner / f"B001_S1_{ordner}_x00000_y00000.txt").write_text("4 0 0 1 0 1 1\n6 0 0 1 0 1 1\n")
            (export / "data.yaml").write_text("names:\n" + "".join(f"  {i}: k{i}\n" for i in range(20)))
            gewichte = w / "gewichte"
            gewichte.mkdir()
            (gewichte / "altholz-3-gpu.pt").write_bytes(b"x")
            (gewichte / "altholz-3-v2-k6.pt").write_bytes(b"x")
            yolo = w / "yolo"
            yolo.write_text('#!/bin/sh\necho "$*" >> "$(dirname "$0")/aufrufe"\n'
                            'for a in "$@"; do case $a in project=*) p=${a#project=};; esac; done\n'
                            'mkdir -p "$p/vorhersage/labels"\n')
            yolo.chmod(yolo.stat().st_mode | stat.S_IEXEC)
            ziel = w / "vorhersagen"
            erg = kz.gpu_vorhersagen(export, gewichte, ziel, str(yolo))
            self.assertEqual(erg["altholz-3-v1-kodytek"], "keine Gewichte")
            self.assertEqual(erg["altholz-3-v2-k6/haerte"], "1 Kacheln")
            stem = "B001_S1_test_x00000_y00000"
            self.assertEqual((ziel / "altholz-3-v2-k6" / "haerte" / "markierung" / f"{stem}.txt").read_text(),
                             "0 0 0 1 0 1 1\n")
            self.assertEqual((ziel / "altholz-3-gpu" / "haerte" / "markierung" / f"{stem}.txt").read_text(),
                             "4 0 0 1 0 1 1\n6 0 0 1 0 1 1\n")
            self.assertEqual(json.loads((ziel / "altholz-3-gpu" / "pruef" / "groessen.json").read_text()),
                             {"B001_S1_val_x00000_y00000": [40, 30]})
            self.assertEqual(kz.namen_aus_yaml((ziel / "altholz-3-v2-k6" / "data.yaml").read_text()), kz.K6_NAMEN)
            aufrufe = (w / "aufrufe").read_text()
            self.assertIn(f"source={export / 'images' / 'test'}", aufrufe)
            self.assertIn("conf=0.05", aufrufe)
            self.assertEqual(kz.gpu_vorhersagen(export, gewichte, ziel, str(yolo))["altholz-3-gpu/pruef"], "schon fertig")
