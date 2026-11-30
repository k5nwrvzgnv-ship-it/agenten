"""Tests der Kette Foto, Label, Datensatz, Training: über den echten Server auf localhost, yolo als Attrappe."""

import http.client
import json
import math
import os
import shutil
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock
from pathlib import Path

import numpy as np
from PIL import Image

from aufnahme import bilder as bi
from aufnahme import kette as k
from aufnahme import saetze as sa
from aufnahme import server as s

DREIECK = [[0.1, 0.1], [0.3, 0.1], [0.2, 0.4]]
YOLO = """#!/bin/sh
echo "$*" >> "AUFRUFE"
for a in "$@"; do case $a in project=*) p=${a#project=};; name=*) n=${a#name=};; esac; done
mkdir -p "$p/$n"
printf 'epoch, time, train/seg_loss, metrics/mAP50(B), metrics/mAP50-95(B), metrics/mAP50(M), metrics/mAP50-95(M)\\n\
1, 60.5, 1.5, 0.2, 0.1, 0.1, 0.05\\n2, 121, 1.0, 0.5, 0.3, 0.4, 0.2\\n' > "$p/$n/results.csv"
printf 'task: segment\\nmodel: yolo11n-seg.pt\\nepochs: 60\\nbatch: 2\\nimgsz: 1280\\n' > "$p/$n/args.yaml"
cat "TABELLE"
ENDE
"""
TABELLE = """\
\x1b[K                 Class     Images  Instances      Box(P          R      mAP50  mAP50-95)     Mask(P          R      \
mAP50  mAP50-95): 50% ━━━━━━── 1/2 4.3it/s 0.2s<0.2s\r\x1b[K                 Class     Images  Instances      Box(P          \
R      mAP50  mAP50-95)     Mask(P          R      mAP50  mAP50-95): 100% ━━━━━━━━━━━━ 2/2 4.3it/s 0.5s
                   all       2026       4465      0.753      0.672      0.748      0.457      0.753      0.669      0.746      0.413
             live_knot       1277       2205       0.85      0.786      0.867      0.442      0.851      0.783      0.868       0.42
            blue_stain          5         12      0.359      0.333      0.293      0.195       0.36      0.333      0.293      0.151
Speed: 0.2ms preprocess, 0.5ms inference, 0.0ms loss, 6.5ms postprocess per image
Results saved to /x/runs/segment/altholz-1"""


class TestLogik(unittest.TestCase):
    def test_langer_umriss_wird_ausgeduennt(self):
        p = [[0.5 + 0.001 * math.cos(i / 700), i / 4100] for i in range(4100)]
        o = k.objekte_pruefen([{"k": 0, "ok": True, "p": p}])[0]
        self.assertEqual((len(o["p"]), o["p"][0]), (2000, [round(w, 6) for w in p[0]]))
        with self.assertRaises(ValueError):
            k.objekte_pruefen([{"k": 0, "p": p * 20}])

    def test_vorschlag(self):
        t = k.vorschlag({}, [f"B{i:03d}" for i in range(1, 8)])
        self.assertEqual([x["teil"] for x in t.values()], ["train", "val", "train", "train", "train", "train", "val"])
        self.assertEqual(k.vorschlag(t, ["B001"]), t)

    def test_pruefung_nie_auf_trainingsbildern(self):
        def f(b, seite, nr, objekte=1):
            return {"balken": b, "seite": seite, "nr": nr, "name": f"{b}_S{seite}_{nr}", "objekte": objekte}
        t = k.vorschlag({}, ["B001", "B002", "B003"])
        t["B003"]["teil"] = "test"
        teil, art = k.pruefung(t, [f("B001", "1", 0), f("B002", "1", 0), f("B003", "1", 0)])
        self.assertEqual((teil, art), ({("B001", "B001_S1_0"): "train", ("B002", "B002_S1_0"): "val"}, "balken"))
        t["B003"]["teil"] = "raus"                      # raus: wie Nur Test nie im Lauf
        self.assertEqual(k.pruefung(t, [f("B001", "1", 0), f("B002", "1", 0), f("B003", "1", 0)]), (teil, art))
        # nur Trainingsbalken: eine Seite mit Objekten zurück, Fotozahl nahe einem Fünftel
        fotos = [f("B001", s, n) for s in "1234" for n in range(3)] + [f("B001", "2", 3)]
        fotos[0]["objekte"] = 0
        teil, art = k.pruefung(t, fotos)
        val = sorted(n for (_, n), x in teil.items() if x == "val")
        self.assertEqual((art, val), ("seite", ["B001_S4_0", "B001_S4_1", "B001_S4_2"]))
        self.assertEqual(len(teil), 13)
        # Seite ohne Objekte prüft nichts, die mit allen Objekten ließe das Training leer
        teil, _ = k.pruefung(t, [f("B001", "1", 0, 0), f("B001", "2", 0, 3), f("B001", "3", 0, 0), f("B001", "4", 0, 2)])
        self.assertEqual({n for (_, n), x in teil.items() if x == "val"}, {"B001_S4_0"})
        # nur eine Seite: die letzten Fotos
        teil, art = k.pruefung(t, [f("B001", "1", n) for n in (3, 0, 9, 1, 2, 4, 5, 6, 7, 8)])
        self.assertEqual((art, sorted(n for (_, n), x in teil.items() if x == "val")), ("fotos", ["B001_S1_8", "B001_S1_9"]))
        self.assertEqual(k.pruefung(t, [f("B001", "1", 0), f("B001", "1", 1)])[0][("B001", "B001_S1_1")], "val")
        self.assertEqual(k.pruefung(t, [f("B001", "1", 0)]), ({}, None))
        self.assertEqual(k.pruefung(t, [f("B001", "1", 0), f("B003", "1", 0)]), ({}, None))

    def test_ergebnis_aus_log_csv_und_args(self):
        tabelle = k.tabelle_gelesen("Epoche 1\n" + TABELLE)
        self.assertEqual([t["klasse"] for t in tabelle], ["all", "live_knot", "blue_stain"])
        self.assertEqual((tabelle[0]["bilder"], tabelle[0]["box"]["map"], tabelle[2]["maske"]["p"]), (2026, 0.457, 0.36))
        self.assertEqual(k.tabelle_gelesen("kein Abschluss"), [])
        with tempfile.TemporaryDirectory() as t:
            lauf, log = Path(t), Path(t) / "lauf.log"
            log.write_text("        all  3  4  0.1 0.1 0.1 0.1 0.1 0.1 0.1 0.1\n")
            self.assertIsNone(k.ergebnis_gelesen(lauf, log, lauf / "bericht.json"))
            log.write_text(TABELLE)
            (lauf / "results.csv").write_text(
                "epoch,time,metrics/mAP50(B),metrics/mAP50-95(B),metrics/mAP50(M),metrics/mAP50-95(M)\n"
                "1,10,0.9,0.1,0.9,0.1\n2,20,0.5,0.3,0.4,0.2\n3,30,0.5,0.25,0.4,0.2\n")
            (lauf / "args.yaml").write_text("model: /m/runs/segment/kodytek-seg1-n1280/weights/best.pt\nepochs: 60\n"
                                             "imgsz: 1280\nbatch: 2\nname: null\n")
            (lauf / "bericht.json").write_text('{"probe": false, "kacheln": {"train": 30, "val": 8}}')
            e = k.ergebnis_gelesen(lauf, log, lauf / "bericht.json")
        self.assertEqual((e["beste"], e["gelaufen"], e["sekunden"], e["modell"], e["train"], e["val"]),
                         (2, 3, 30.0, "kodytek-seg1-n1280", 30, 8))

    def test_objekte_pruefen(self):
        gut = [{"k": 1, "ok": True, "p": DREIECK}]
        self.assertEqual(k.objekte_pruefen(gut)[0]["p"], DREIECK)
        for o in ({"k": 18, "p": DREIECK}, {"k": 1, "p": DREIECK[:2]}, {"k": 1, "p": [[0, 0], [1, 2], [0, 1]]},
                  {"k": True, "p": DREIECK}, None):
            with self.assertRaises(ValueError):
                k.objekte_pruefen([o])

    def test_ecken(self):
        viereck = [[0.1, 0.1], [0.5, 0.1], [0.5, 0.5], [0.1, 0.5]]
        o = k.objekte_pruefen([{"k": 1, "p": viereck, "e": [3, 0, 0]}])[0]
        self.assertEqual(o["e"], [0, 3])
        self.assertNotIn("e", k.objekte_pruefen([{"k": 1, "p": viereck, "e": []}])[0])
        for e in ([4], [-1], [True], "0", [0.5]):
            with self.assertRaises(ValueError):
                k.objekte_pruefen([{"k": 1, "p": viereck, "e": e}])
        # abgeschnitten: Ecken fallen weg; ganz drin: bleiben
        raute = [[0.3, 0.1], [0.5, 0.3], [0.3, 0.5], [0.1, 0.3]]
        x = {"zuschnitt": None, "objekte": [{"k": 1, "p": raute, "e": [0]}]}
        y = k.label_umrechnen(x, [0.2, 0.0, 0.8, 1.0])["objekte"][0]
        self.assertEqual((len(y["p"]), "e" in y), (5, False))
        self.assertEqual(k.label_umrechnen(x, [0.0, 0.0, 0.9, 1.0])["objekte"][0]["e"], [0])
        # offenes Vorlabel mit Ecken wird nicht mehr vereinfacht
        ring = [[0.5 + 0.2 * __import__("math").cos(i / 10), 0.5 + 0.2 * __import__("math").sin(i / 10)] for i in range(63)]
        self.assertEqual(len(k.fuer_editor([{"k": 1, "ok": False, "p": ring, "e": [0]}], 400, 300)[0]["p"]), 63)

    def test_riss_als_linie(self):
        o = k.objekte_pruefen([{"k": 4, "p": DREIECK, "l": [[0.1, 0.2], [0.5, 0.25]], "w": 0.004}])[0]
        self.assertEqual((o["l"], o["w"]), ([[0.1, 0.2], [0.5, 0.25]], 0.004))
        for linie, w in (([[0.1, 0.2]], 0.01), ([[0.1, 1.2], [0.2, 0.2]], 0.01), ([[0.1, 0.2], [0.2, 0.2]], 0),
                     ([[0.1, 0.2], [0.2, 0.2]], None), ("x", 0.01)):
            with self.assertRaises(ValueError):
                k.objekte_pruefen([{"k": 4, "p": DREIECK, "l": linie, "w": w}])
        # neuer Zuschnitt: Linie wandert mit, Breite bezogen auf die neue Breite; ragt sie hinaus, fällt sie weg
        x = {"zuschnitt": None, "objekte": [{"k": 4, "p": [[0.4, 0.4], [0.6, 0.4], [0.6, 0.6], [0.4, 0.6]],
                                             "l": [[0.4, 0.5], [0.6, 0.5]], "w": 0.01}]}
        y = k.label_umrechnen(x, [0.25, 0.0, 0.5, 1.0])["objekte"][0]
        self.assertEqual((y["l"], y["w"]), ([[0.3, 0.5], [0.7, 0.5]], 0.02))
        x["objekte"][0]["l"] = [[0.1, 0.5], [0.6, 0.5]]
        self.assertNotIn("l", k.label_umrechnen(x, [0.25, 0.0, 0.5, 1.0])["objekte"][0])

    def test_linienumriss_weg_und_zurueck(self):
        linie = {"k": 4, "ok": True, "p": DREIECK, "l": [[0.1, 0.2], [0.5, 0.25]], "w": 0.004}
        flaeche = {"k": 0, "ok": True, "p": DREIECK}
        leicht = k.ohne_linienumriss([linie, flaeche])
        self.assertEqual((leicht[0], leicht[1]), ({k_: v for k_, v in linie.items() if k_ != "p"}, flaeche))
        self.assertIn("p", linie)                                   # das gespeicherte Objekt bleibt unberührt
        self.assertEqual(k.linienumriss_ergaenzen([{**leicht[0], "k": 5}, flaeche], [linie])[0]["p"], DREIECK)
        # andere Linie: kein Umriss, die Prüfung lehnt ab
        anders = k.linienumriss_ergaenzen([{**leicht[0], "w": 0.005}], [linie])
        self.assertNotIn("p", anders[0])
        with self.assertRaises(ValueError):
            k.objekte_pruefen(anders)

    def test_raster_lueckenlos(self):
        for n in (500, 1280, 1300, 4032, 8064):
            r = bi.raster(n)
            self.assertEqual(r[0], 0)
            if n > bi.KACHEL:
                self.assertEqual(r[-1] + bi.KACHEL, n)
                self.assertTrue(all(b - a <= bi.KACHEL - bi.UEBERLAPPUNG for a, b in zip(r, r[1:], strict=False)))

    def test_zeilen_trennen_beruehrende(self):
        a = {"k": 1, "p": [[0, 0], [0.5, 0], [0.5, 1], [0, 1]]}
        b = {"k": 1, "p": [[0.5, 0], [1, 0], [1, 1], [0.5, 1]]}
        z = bi.zeilen([a, b], (100, 100), 0, 0, 100, 100)
        self.assertEqual(len(z), 2)
        for zeile in z:
            werte = [float(x) for x in zeile.split()[1:]]
            self.assertTrue(all(0 <= w <= 1 for w in werte))
        self.assertEqual(len(bi.zeilen([a, b], (200, 100), 0, 0, 100, 100)), 1 + 0)

    def test_schneiden_hochkant_wie_oberflaeche(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            a = np.zeros((400, 200, 3), np.uint8)
            a[:200] = (255, 0, 0)             # oben rot: liegt nach der Drehung nach rechts auf der rechten Hälfte
            Image.fromarray(a).save(t / "h.png")
            bi.schneiden(t / "h.png", t / "z.jpg", t / "k.jpg", [0.5, 0.0, 0.5, 1.0])
            with Image.open(t / "z.jpg") as z:
                self.assertEqual(z.size, (200, 200))
                self.assertGreater(z.getpixel((100, 100))[0], 200)


class TestHerkunft(unittest.TestCase):
    def test_unveraendert_behaelt_geaendert_traegt_neu_legt_an(self):
        alt = [{"k": 1, "ok": True, "p": DREIECK, "a": "henri"},
               {"k": 2, "ok": False, "p": DREIECK, "a": "vorlabel", "q": "m"}]
        neu = [{"k": 1, "ok": True, "p": [[x + 1e-7 for x in q] for q in DREIECK]},   # Rundung im Browser
               {"k": 2, "ok": True, "p": DREIECK, "a": "vorlabel", "q": "m"},       # Vorlabel bestätigt
               {"k": 3, "ok": True, "p": DREIECK}]
        k.herkunft_setzen(alt, neu, "felix")
        self.assertEqual([(o.get("a"), o.get("g")) for o in neu],
                         [("henri", None), ("vorlabel", "felix"), ("felix", None)])

    def test_alte_labels_ohne_herkunft_bleiben_ohne(self):
        neu = [{"k": 1, "ok": True, "p": DREIECK}]
        k.herkunft_setzen([{"k": 1, "ok": True, "p": DREIECK}], neu, "jan")
        self.assertNotIn("a", neu[0])

    def test_namen_werden_geprueft(self):
        o = k.objekte_pruefen([{"k": 1, "p": DREIECK, "a": "Henri; x", "g": "felix"}])[0]
        self.assertNotIn("a", o)
        self.assertEqual(o["g"], "felix")


class TestWeg(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.wurzel = Path(self.tmp.name)
        self.ordner = self.wurzel / "aufnahmen"
        (self.wurzel / ".venv" / "bin").mkdir(parents=True)
        python = self.wurzel / ".venv" / "bin" / "python"
        python.write_text(f'#!/bin/sh\nexec "{sys.executable}" "$@"\n')
        python.chmod(0o755)
        self.yolo("exit 0")
        self.server = s.server_bauen(self.ordner, "127.0.0.1", 0)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.werk = self.server.werk

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.tmp.cleanup()

    def yolo(self, ende):
        y = self.wurzel / ".venv" / "bin" / "yolo"
        (self.wurzel / "tabelle.txt").write_text(TABELLE + "\n")
        y.write_text(YOLO.replace("TABELLE", str(self.wurzel / "tabelle.txt")).replace("ENDE", ende)
                     .replace("AUFRUFE", str(self.wurzel / "aufrufe.txt")))
        os.chmod(y, 0o755)

    def ruf(self, weg, daten=None, kopf=True):
        c = http.client.HTTPConnection("localhost", self.server.server_address[1], timeout=20)
        c.request("GET" if daten is None else "POST", weg, None if daten is None else json.dumps(daten),
                  {"X-Aufnahme": "1"} if kopf else {})
        a = c.getresponse()
        roh = a.read()
        c.close()
        return a.status, json.loads(roh) if a.headers["Content-Type"].startswith("application/json") else roh

    def balken(self, seiten=("1",)):
        b = self.werk.balken_speichern({"laenge_mm": 295.0, "breite_mm": 200.0, "hoehe_mm": 135.0, "holzart": ""})
        bild = self.wurzel / "f.jpg"
        Image.new("RGB", (1600, 1200), (120, 90, 60)).save(bild)
        for x in seiten:
            self.werk.foto_ablegen(b["id"], x, 0, bild.read_bytes())
        return b["id"], [f["name"] for f in self.werk.kette.alle() if f["balken"] == b["id"]]

    def warte(self):
        for _ in range(200):
            st = self.ruf("/api/training")[1]["lauf"]
            if st["status"] not in k.LAUFEND:
                return st
            time.sleep(0.05)
        self.fail("Lauf endet nicht")

    def test_seiten_und_fremde(self):
        for weg in ("/", "/labeln", "/training", "/koerper", "/labeln.js", "/training.js", "/labeln-optik.js",
                    "/koerper.js", "/koerper.css"):
            self.assertEqual(self.ruf(weg)[0], 200, weg)
        self.assertEqual(self.ruf("/api/label", {"name": "x", "objekte": []}, kopf=False)[0], 403)
        self.assertEqual(self.ruf("/zuschnitt/gibtsnicht.jpg")[0], 404)
        self.assertEqual(self.ruf("/api/training", {})[0], 400)

    def test_koerper(self):
        b = self.werk.balken_speichern({"laenge_mm": 295.0, "breite_mm": 200.0, "hoehe_mm": 135.0, "holzart": ""})
        bild = Image.new("RGB", (1600, 1200), (18, 20, 30))
        bild.paste((190, 140, 80), (300, 400, 1300, 800))
        pfad = self.wurzel / "k.jpg"
        bild.save(pfad)
        self.werk.foto_ablegen(b["id"], "1", 0, pfad.read_bytes())
        status, k1 = self.ruf(f"/api/koerper?id={b['id']}")
        self.assertEqual(status, 200, k1)
        self.assertEqual(list(k1["seiten"]), ["1"])
        self.assertEqual(self.ruf(f"/koerper/{b['id']}/S1_k.jpg")[0], 200)
        status, roh = self.ruf(f"/koerper/{b['id']}/S1.jpg")
        self.assertEqual((status, roh[:3]), (200, b"\xff\xd8\xff"))
        self.assertEqual(self.ruf(f"/api/koerper?id={b['id']}")[1]["stand"], k1["stand"])   # nicht neu gerechnet
        self.assertEqual(self.ruf("/api/koerper?id=B999")[0], 400)
        self.assertEqual(self.ruf(f"/koerper/{b['id']}/S2.jpg")[0], 404)

    def test_umriss_umrechnen(self):
        alt, neu = [0.0, 0.0, 1.0, 1.0], [0.0, 0.1, 1.0, 0.8]
        p = k.umriss_umrechnen([[0.2, 0.2], [0.4, 0.2], [0.4, 0.5]], alt, neu)
        self.assertEqual(p, [[0.2, 0.125], [0.4, 0.125], [0.4, 0.5]])
        # halb im weggeschnittenen Rand: am neuen Rand abgeschnitten
        p = k.umriss_umrechnen([[0.2, 0.0], [0.4, 0.0], [0.4, 0.3], [0.2, 0.3]], alt, neu)
        self.assertEqual(sorted(p), sorted([[0.2, 0.0], [0.4, 0.0], [0.4, 0.25], [0.2, 0.25]]))
        self.assertIsNone(k.umriss_umrechnen([[0.2, 0.0], [0.4, 0.0], [0.3, 0.05]], alt, neu))   # ganz weg
        x = {"zuschnitt": None, "objekte": [{"k": 1, "ok": True, "p": [[0.2, 0.2], [0.4, 0.2], [0.4, 0.5]]},
                                            {"k": 2, "ok": True, "p": [[0.2, 0.95], [0.4, 0.95], [0.3, 1.0]]}]}
        y = k.label_umrechnen(x, neu)
        self.assertEqual((y["zuschnitt"], len(y["objekte"]), y["objekte"][0]["k"]), (neu, 1, 1))
        self.assertIs(k.label_umrechnen(y, neu), y)

    def test_rand(self):
        """Jan 27.11.2026: Alustangen oben und unten. Plan, Label, Zuschnitt und nächste Seiten folgen dem Rand."""
        i, namen = self.balken(("1",))
        n = namen[0]
        self.assertEqual(self.ruf("/api/label", {"name": n, "objekte": [
            {"k": 1, "ok": True, "p": [[0.2, 0.5], [0.4, 0.5], [0.3, 0.7]]},
            {"k": 1, "ok": True, "p": [[0.2, 0.0], [0.4, 0.0], [0.3, 0.02]]}]})[0], 200)
        self.assertEqual(self.ruf(f"/zuschnitt/{n}.jpg")[0], 200)
        z0 = self.werk.lesen(i)["seiten"]["1"]["plan"]["zuschnitt"]
        status, st = self.ruf("/api/rand", {"oben": 0.03, "unten": 0.07})
        self.assertEqual(status, 200, st)
        self.assertEqual(st["rand"], {"seiten": 1, "fotos": 1, "labels": 1, "objekte_weg": 1})
        z = self.werk.lesen(i)["seiten"]["1"]["plan"]["zuschnitt"]
        x0, y0, b0, h0 = z0 or (0, 0, 1, 1)
        self.assertEqual(z, [x0, max(y0, 0.03), b0, min(y0 + h0, 0.93) - max(y0, 0.03)])
        x = json.loads((self.ordner / i / "labels" / f"{n}.json").read_text())
        self.assertEqual((x["zuschnitt"], len(x["objekte"])), (z, 1))
        _, roh = self.ruf(f"/zuschnitt/{n}.jpg")
        from io import BytesIO
        self.assertEqual(Image.open(BytesIO(roh)).height, round(1200 * min(y0 + h0, 0.93)) - round(1200 * max(y0, 0.03)))
        self.assertEqual(self.werk.einst["zuschnitt"][1], max((self.werk.einst["zuschnitt"] or [0, 0])[1], 0.03))
        self.assertEqual(self.ruf("/api/rand", {"oben": 0.03, "unten": 0.07})[1]["rand"]["seiten"], 0)
        self.assertEqual(self.ruf("/api/rand", {"oben": "3", "unten": 0.07})[0], 400)

    def test_alter_plan_ohne_zuschnitt(self):
        """Wie B001 Seite 3: Plan aus einer älteren Fassung ohne "zuschnitt" -> ganzes Bild, kein Absturz."""
        b = self.werk.balken_speichern({"laenge_mm": 295.0, "breite_mm": 200.0, "hoehe_mm": 135.0, "holzart": ""})
        bild = Image.new("RGB", (1600, 1200), (18, 20, 30))
        bild.paste((190, 140, 80), (300, 400, 1300, 800))
        pfad = self.wurzel / "alt.jpg"
        bild.save(pfad)
        self.werk.foto_ablegen(b["id"], "3", 0, pfad.read_bytes())
        datei = self.ordner / b["id"] / "balken.json"
        roh = json.loads(datei.read_text())
        del roh["seiten"]["3"]["plan"]["zuschnitt"]
        datei.write_text(json.dumps(roh))
        name = next(f["name"] for f in self.werk.kette.alle() if f["balken"] == b["id"])
        status, z = self.ruf(f"/zuschnitt/{name}.jpg")
        self.assertEqual((status, z[:3]), (200, b"\xff\xd8\xff"))
        self.assertEqual(self.ruf(f"/api/koerper?id={b['id']}")[0], 200)
        self.assertEqual(self.ruf("/api/label", {"name": name, "objekte": []})[0], 200)

    def test_heic_ohne_sips_in_voller_aufloesung(self):
        """Server (B004 vom Mac): Original HEIC, kein sips -> bilder.py liest es mit pillow-heif, volle Größe."""
        import pillow_heif
        self.werk.einst["zuschnitt"] = [0.0, 0.0, 0.5, 1.0]
        kennung, namen = self.balken()
        datei = self.ordner / kennung / "balken.json"
        roh = json.loads(datei.read_text())
        foto = roh["seiten"]["1"]["fotos"]["0"]
        jpg = self.ordner / kennung / foto["datei"]
        heic = jpg.with_suffix(".heic")
        pillow_heif.from_pillow(Image.new("RGB", (1600, 1200), (120, 90, 60))).save(heic)
        jpg.unlink()
        foto["datei"] = heic.name
        datei.write_text(json.dumps(roh))
        with mock.patch.object(k.shutil, "which", return_value=None):
            status, roh = self.ruf(f"/zuschnitt/{heic.stem}.jpg")
        self.assertEqual((status, roh[:3]), (200, b"\xff\xd8\xff"))
        with Image.open(self.ordner / kennung / "zuschnitt" / f"{heic.stem}.jpg") as z:
            self.assertEqual(z.size, (800, 1200))

    def test_risse_als_linie_umwandeln(self):
        """Offener Riss-Umriss wird Linie, Label mit neuer Zeit und Verlauf; zweiter Lauf ändert nichts."""
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        import risse_als_linie as rl
        _, namen = self.balken()
        band = [[0.1, 0.48], [0.9, 0.48], [0.9, 0.52], [0.1, 0.52]]
        self.assertEqual(self.ruf("/api/label", {"name": namen[0], "objekte": [
            {"k": 4, "ok": False, "p": band}, {"k": 1, "ok": False, "p": DREIECK}]})[0], 200)
        self.assertEqual(rl.umwandeln(self.werk.kette)["umrisse"], 1)
        x = self.werk.kette.label(self.werk.kette.foto(namen[0]))
        self.assertEqual((x["von"], ["l" in o for o in x["objekte"]]), ("linien", [True, False]))
        self.assertEqual(rl.umwandeln(self.werk.kette)["umrisse"], 0)
        st, antwort = self.ruf("/api/label", {"name": namen[0], "objekte": x["objekte"], "stand": x["zeit"]})
        self.assertEqual(st, 200)                       # Browser speichert Linie zurück, l und w bleiben
        self.assertIn("l", self.werk.kette.label(self.werk.kette.foto(namen[0]))["objekte"][0])

    def test_galerie_und_zuordnen(self):
        alt, _ = self.balken(("1", "2"))
        neu = self.werk.balken_speichern({"laenge_mm": 4000.0, "breite_mm": 100.0, "hoehe_mm": 120.0, "holzart": "Eiche"})["id"]
        for weg in ("/galerie", "/galerie.js", "/galerie.css"):
            self.assertEqual(self.ruf(weg)[0], 200, weg)
        g = self.ruf("/api/galerie")[1]
        self.assertEqual([b["id"] for b in g], [neu, alt])                     # neueste zuerst
        self.assertEqual((g[1]["seiten"], g[1]["fotos"], g[1]["koerper"]), ({"1": 1, "2": 1, "3": 0, "4": 0}, 2, None))
        self.assertEqual((g[0]["bild"], g[0]["holzart"], g[0]["teil"]), (None, "Eiche", "val"))      # zweiter Balken: Prüfung (vorschlag)
        self.assertEqual(self.ruf("/api/teil", {"balken": alt, "teil": "test"})[0], 200)
        self.assertEqual(self.ruf("/api/galerie")[1][1]["teil"], "test")
        self.assertEqual(self.ruf("/api/teil", {"balken": alt, "teil": "irgendwo"})[0], 400)
        # raus (Jan 29.11.2026): bleibt in der Galerie, fehlt im Labeln, kommt zurück
        self.assertEqual(self.ruf("/api/teil", {"balken": alt, "teil": "raus"})[0], 200)
        self.assertEqual([self.ruf("/api/galerie")[1][1][x] for x in ("teil", "vorher")], ["raus", "test"])
        self.assertFalse([b for b in self.ruf("/api/bilder")[1] if b["balken"] == alt])
        self.ruf("/api/teil", {"balken": alt, "teil": "train"})
        self.assertEqual(len([b for b in self.ruf("/api/bilder")[1] if b["balken"] == alt]), 2)

    def test_labeln_liste_ohne_linienumriss_und_fertig_gemerkt(self):
        kennung, namen = self.balken(("1",))
        linie = {"k": 4, "ok": True, "p": DREIECK, "l": [[0.1, 0.2], [0.5, 0.25]], "w": 0.004}
        self.assertEqual(self.ruf("/api/galerie")[1][0]["fertig"], 0)
        self.assertEqual(self.ruf("/api/label", {"name": namen[0], "objekte": [{**linie, "ok": False}]})[0], 200)
        self.assertEqual(self.ruf("/api/galerie")[1][0]["fertig"], 0)
        x = self.ruf("/api/bilder")[1][0]
        self.assertNotIn("p", x["objekte"][0])
        # zurück ohne Umriss (Foto nie geöffnet): der Server nimmt den gespeicherten
        self.assertEqual(self.ruf("/api/label", {"name": namen[0], "stand": x["zeit"],
                                                 "objekte": [{**x["objekte"][0], "ok": True}]})[0], 200)
        f = self.werk.kette.foto(namen[0])
        self.assertEqual(self.werk.kette.label(f)["objekte"][0]["p"], DREIECK)
        self.assertEqual(self.ruf("/api/galerie")[1][0]["fertig"], 1)          # neuer Stand der Datei zählt
        # große Antworten gepackt, wenn der Browser es kann
        c = http.client.HTTPConnection("localhost", self.server.server_address[1], timeout=20)
        c.request("GET", "/labeln.js", headers={"Accept-Encoding": "gzip, br"})
        a = c.getresponse()
        roh = a.read()
        c.close()
        self.assertEqual(a.headers["Content-Encoding"], "gzip")
        self.assertEqual(__import__("gzip").decompress(roh), (Path(s.__file__).parent / "seite" / "labeln.js").read_bytes())
        self.assertEqual(self.ruf("/labeln.js")[1], (Path(s.__file__).parent / "seite" / "labeln.js").read_bytes())

    def test_auswahl_blendet_leere_und_doppelte_aus(self):
        kennung, namen = self.balken(("1", "2", "3"))
        kette = self.werk.kette
        (self.ordner / kennung / "koerper").mkdir()
        (self.ordner / kennung / "koerper" / "koerper.json").write_text(json.dumps({"seiten": {
            "1": {"auswahl": [{"name": namen[0], "wahl": "doppelt"}], "abweichung_prozent": {}},
            "2": {"auswahl": [{"name": namen[1], "wahl": "leer"}], "abweichung_prozent": {}},
            "3": {"auswahl": [{"name": namen[2], "wahl": "drin"}], "abweichung_prozent": {}}}}))
        self.assertEqual([b["name"] for b in self.ruf("/api/bilder")[1]], [namen[2]])
        g = self.ruf("/api/galerie")[1][0]
        self.assertEqual((g["fotos"], g["ausgeblendet"], g["seiten"]["1"]), (1, 2, 1))
        # Vorlabel allein holt ein Foto nicht zurück, ein bestätigtes Objekt schon
        f = kette.foto(namen[0])
        objekt = {"k": 0, "p": [[0.1, 0.1], [0.2, 0.1], [0.2, 0.2]], "ok": False}
        k.schreiben(kette.label_pfad(f), {"foto": f["datei"], "zeit": "2026-11-27T12:00:00", "von": "vorlabel",
                                          "objekte": [objekt]})
        self.assertEqual(len(kette.gezeigt(kette.lesen(kennung))), 1)
        k.schreiben(kette.label_pfad(f), {"foto": f["datei"], "zeit": "2026-11-27T12:01:00", "von": "jan",
                                          "objekte": [{**objekt, "ok": True}]})
        self.assertEqual(len(kette.gezeigt(kette.lesen(kennung))), 2)
        # Server: Auswahl vom Mac gilt, wenn neuer als koerper.json
        time.sleep(0.01)
        kette.auswahl_setzen(kennung, {namen[2]: "doppelt", "x": "quatsch"})
        self.assertEqual(kette.ausgeblendet(kennung), {namen[2]: "doppelt"})
        kette.auswahl_setzen("B999", {})                                    # unbekannter Balken: nichts
        self.assertFalse((self.ordner / "B999").exists())

    def test_koerper_veraltet(self):
        with tempfile.TemporaryDirectory() as t:
            o = Path(t)
            (o / "zuschnitt").mkdir()
            (o / "balken.json").write_text("{}")
            (o / "zuschnitt" / "a.jpg").write_text("")
            self.assertTrue(k.koerper_veraltet(o, ["a"]))                     # noch kein Körper
            (o / "koerper").mkdir()
            (o / "koerper" / "koerper.json").write_text("{}")
            self.assertTrue(k.koerper_veraltet(o, ["a"]))                     # keine kleinen Bilder
            (o / "koerper" / "S1_k.jpg").write_text("")
            jetzt = time.time()
            os.utime(o / "koerper" / "koerper.json", (jetzt, jetzt))
            for q in (o / "balken.json", o / "zuschnitt" / "a.jpg"):
                os.utime(q, (jetzt - 10, jetzt - 10))
            self.assertFalse(k.koerper_veraltet(o, ["a"]))
            self.assertTrue(k.koerper_veraltet(o, ["a", "b"]))                # neues Foto, Zuschnitt fehlt noch
            os.utime(o / "balken.json", (jetzt + 10, jetzt + 10))
            self.assertTrue(k.koerper_veraltet(o, ["a"]))                     # Maße geändert

    def test_durchlauf_vier_seiten_bis_training(self):
        self.werk.einst["zuschnitt"] = [0.0, 0.0, 0.5, 1.0]
        kennung, namen = self.balken(("1", "2", "3", "4"))
        self.assertEqual(len(namen), 4)
        status, roh = self.ruf(f"/zuschnitt/{namen[0]}.jpg")
        self.assertEqual((status, roh[:3]), (200, b"\xff\xd8\xff"))
        with Image.open(self.ordner / kennung / "zuschnitt" / f"{namen[0]}.jpg") as z:
            self.assertEqual(z.size, (800, 1200))
        with Image.open(next((self.ordner / kennung).glob("*_S1_*.jpg"))) as o:
            self.assertEqual(o.size, (1600, 1200))        # Original bleibt ganz
        for n in namen:
            self.assertEqual(self.ruf("/api/label", {"name": n, "objekte": [{"k": 10, "ok": True, "p": DREIECK}]})[0], 200)
        self.assertEqual(self.ruf("/api/bilder")[1][0]["objekte"][0]["k"], 10)
        st = self.ruf("/api/training")[1]
        self.assertEqual((st["altholz"], st["balken"][0]["fertig"]), ({"art": "seite", "fertig": 4, "train": 3, "val": 1}, 4))
        self.assertEqual(self.ruf("/api/training", {})[0], 200)
        lauf = self.warte()
        self.assertEqual((lauf["status"], lauf["epoche"], lauf["name"]), ("fertig", 2, "altholz-1"))
        d = self.wurzel / "datensaetze" / "altholz-1"
        self.assertIn("val: images/val", (d / "data.yaml").read_text())
        labels = {t: [z for p in (d / "labels" / t).glob("*.txt") for z in p.read_text().splitlines()] for t in ("train", "val")}
        self.assertEqual(([z.split()[0] for z in labels["train"]], [z.split()[0] for z in labels["val"]]), (["10"] * 3, ["10"]))
        val = {p.name.split("_x")[0] for p in (d / "images" / "val").iterdir()}
        self.assertFalse(val & {p.name.split("_x")[0] for p in (d / "images" / "train").iterdir()})
        self.assertEqual([n for n in namen if "_S4_" in n], sorted(val))
        self.assertFalse(self.werk.kette.teile()[kennung]["fest"])
        e = self.ruf("/api/training")[1]["ergebnis"]
        bericht = json.loads((d / "bericht.json").read_text())
        self.assertEqual((e["name"], e["probe"], e["pruefung"], e["beste"], e["gelaufen"], e["epochen"], e["sekunden"]),
                         ("altholz-1", None, "seite", 2, 2, 60, 121.0))
        self.assertEqual((e["train"], e["val"]), (bericht["kacheln"]["train"], bericht["kacheln"]["val"]))
        self.assertEqual((e["train"], e["val"]), (3, 1))
        self.assertEqual((e["modell"], e["imgsz"], e["batch"], e["saetze"]), ("yolo11n-seg", "1280", "2", ["altholz"]))
        self.assertIsNone(e["altholz"])          # nur Altholz: die Prüfung von ultralytics ist schon reines Altholz
        self.assertFalse((d / "altholz.yaml").exists())
        self.assertNotIn("segment val", (self.wurzel / "aufrufe.txt").read_text())
        self.assertEqual((e["gesamt"]["maske"]["map50"], [x["k"] for x in e["klassen"]]), (0.746, [0, 8]))
        self.ruf("/api/training", {})
        self.assertEqual(self.warte()["name"], "altholz-2")
        self.yolo("exit 1")
        self.ruf("/api/training", {})
        self.assertEqual(self.warte()["status"], "fehler")
        self.assertIsNone(self.ruf("/api/training")[1]["ergebnis"])
        self.werk.kette.lauf = None             # wie nach einem Neustart: letzter Lauf auf der Platte
        (self.ordner / "altholz-3.log").write_text("Epoche 1\nkaputt\n")
        self.assertIsNone(self.ruf("/api/training")[1]["ergebnis"])    # altholz-3 ohne Abschluss im Log
        (self.ordner / "altholz-3.log").unlink()
        shutil.rmtree(self.wurzel / "runs" / "segment" / "altholz-3")
        self.assertEqual(self.ruf("/api/training")[1]["ergebnis"]["name"], "altholz-2")

    def test_trennung_nach_balken_und_sperre(self):
        a, na = self.balken(("1", "2"))
        b, nb = self.balken(("1",))
        c, nc = self.balken(("1",))
        self.ruf("/api/teil", {"balken": c, "teil": "test"})
        for n in na + nb + nc:
            self.ruf("/api/label", {"name": n, "objekte": [{"k": 0, "ok": True, "p": DREIECK}]})
        self.assertEqual(self.ruf("/api/training", {})[1]["lauf"]["pruefung"], "balken")
        self.warte()
        d = self.wurzel / "datensaetze" / "altholz-1" / "images"
        self.assertEqual({p.name[:4] for p in (d / "train").iterdir()}, {a})
        self.assertEqual({p.name[:4] for p in (d / "val").iterdir()}, {b})
        self.assertEqual(self.ruf("/api/teil", {"balken": a, "teil": "val"})[0], 400)

    def test_haertetest_startmodell_und_register(self):
        a, na = self.balken(("1", "2"))
        b, nb = self.balken(("1",))
        c, nc = self.balken(("1",))
        self.ruf("/api/teil", {"balken": b, "teil": "val"})
        self.ruf("/api/teil", {"balken": c, "teil": "test"})
        for n in na + nb + nc:
            self.ruf("/api/label", {"name": n, "objekte": [{"k": 4, "ok": True, "p": DREIECK}]})
        self.assertEqual(self.ruf("/api/training", {"start": "gibtsnicht"})[0], 400)
        self.assertEqual(self.ruf("/api/training", {"epochen": 7})[0], 400)
        self.ruf("/api/training", {"start": "yolo11n-seg", "epochen": 150})
        self.assertEqual(self.warte()["status"], "fertig")
        d = self.wurzel / "datensaetze" / "altholz-1"
        self.assertEqual({p.name[:4] for p in (d / "images" / "test").iterdir()}, {c})   # Härtetest, nie im Training
        self.assertIn("val: images/test", (d / "haerte.yaml").read_text())
        aufrufe = (self.wurzel / "aufrufe.txt").read_text().splitlines()
        self.assertIn("model=yolo11n-seg.pt epochs=150", aufrufe[0])
        self.assertIn("patience=50", aufrufe[0])
        self.assertTrue(any("segment val" in z and "haerte.yaml" in z for z in aufrufe))
        self.assertTrue((self.ordner / "altholz-1-haerte.log").exists())
        lauf = self.wurzel / "runs" / "segment" / "altholz-1"
        (lauf / "weights").mkdir(exist_ok=True)
        (lauf / "weights" / "best.pt").write_bytes(b"x")
        m = self.ruf("/api/modelle")[1]["modelle"]
        self.assertEqual([e["name"] for e in m], ["altholz-1"])
        e = m[0]
        self.assertEqual({f: x["teil"] for f, x in e["stand"]["fotos"].items()},
                         {**{n: "train" for n in na}, **{n: "val" for n in nb}, **{n: "test" for n in nc}})
        self.assertEqual(e["vergleich"]["zahl"]["gleich"], 4)
        self.assertEqual(e["haerte"]["gesamt"]["map50"], 0.746)          # Tabelle aus altholz-1-haerte.log
        self.ruf("/api/label", {"name": na[0], "objekte": [{"k": 4, "ok": True, "p": [[0.5, 0.5], [0.6, 0.5], [0.6, 0.6]]}]})
        v = self.ruf("/api/modelle")[1]["modelle"][0]["vergleich"]
        self.assertEqual((v["fotos"][na[0]], v["zahl"]["gleich"]), ("geaendert", 3))
        dt = self.ruf("/api/daten")[1]
        self.assertEqual((dt["summen"]["train"], dt["summen"]["val"], dt["summen"]["test"]), ({"4": 2}, {"4": 1}, {"4": 1}))
        self.assertTrue(dt["haerte_id"])
        self.ruf("/api/training", {"start": "altholz-1", "epochen": 60})       # weitertrainieren
        self.assertEqual(self.warte()["name"], "altholz-2")
        zeile = (self.wurzel / "aufrufe.txt").read_text().splitlines()[-2]
        self.assertIn(f"model={lauf / 'weights' / 'best.pt'} epochs=60", zeile)
        self.assertNotIn("patience", zeile)

    def test_unfertige_und_fehler(self):
        _, namen = self.balken(("1", "2"))
        self.ruf("/api/label", {"name": namen[0], "objekte": [{"k": 1, "ok": False, "p": DREIECK}]})
        self.assertEqual(self.ruf("/api/training", {})[0], 400)
        self.ruf("/api/label", {"name": namen[0], "objekte": [{"k": 1, "ok": True, "p": DREIECK}]})
        status, antwort = self.ruf("/api/training", {})      # ein Foto: keine Prüfung möglich, kein Lauf
        self.assertEqual((status, antwort["fehler"]), (400, "Für die Prüfung fehlt ein zweites fertig gelabeltes Foto."))
        self.assertEqual(self.ruf("/api/training")[1]["altholz"], {"art": None, "fertig": 1, "train": 0, "val": 0})
        self.ruf("/api/label", {"name": namen[1], "objekte": [{"k": 1, "ok": True, "p": DREIECK}]})
        self.yolo("echo kaputt; exit 1")
        self.ruf("/api/training", {})
        lauf = self.warte()
        self.assertEqual((lauf["status"], lauf["fehler"]), ("fehler", "kaputt"))

    def test_abbrechen(self):
        _, namen = self.balken(("1", "2"))
        for n in namen:
            self.ruf("/api/label", {"name": n, "objekte": [{"k": 1, "ok": True, "p": DREIECK}]})
        self.yolo("sleep 30")
        self.ruf("/api/training", {})
        for _ in range(200):
            if self.ruf("/api/training")[1]["lauf"]["status"] == "training":
                break
            time.sleep(0.05)
        self.assertEqual(self.ruf("/api/training", {})[0], 400)
        self.assertEqual(self.ruf("/api/abbrechen", {})[1]["lauf"]["status"], "abgebrochen")
        self.werk.kette.prozess.wait(5)

    def kodytek(self, name="kodytek-seg-1", zahl=(6, 3)):
        d = self.wurzel / "datensaetze" / name
        for teil, n in zip(("train", "val", "test"), (*zahl, 2), strict=True):
            (d / "images" / teil).mkdir(parents=True)
            (d / "labels" / teil).mkdir(parents=True)
            for i in range(n):
                stamm = f"{teil}{i}"
                Image.new("RGB", (280, 102), (150, 120, 80)).save(d / "images" / teil / f"{stamm}.bmp")
                (d / "labels" / teil / f"{stamm}.txt").write_text("" if i == 1 else "1 0.1 0.1 0.3 0.1 0.2 0.4\n")
        (d / "data.yaml").write_text("path: x\ntrain: images/train\nval: images/val\ntest: images/test\nnames:\n" + "".join(
            f"  {i}: {n}\n" for i, n in enumerate(k.KLASSEN[:10])))
        return d

    def test_kodytek_ansehen_korrigieren_trainieren(self):
        d = self.kodytek()
        bilder = self.ruf("/api/bilder?satz=kodytek")[1]
        self.assertEqual(len(bilder), 9)
        self.assertFalse([b for b in bilder if "test" in b["name"]])
        eins = next(b for b in bilder if b["name"] == "kodytek_train0")
        self.assertEqual((eins["objekte"][0]["k"], eins["objekte"][0]["ok"]), (1, False))
        self.assertEqual(self.ruf("/zuschnitt/kodytek_train0.jpg")[1][:3], b"\xff\xd8\xff")
        self.assertEqual(self.ruf("/api/label", {"name": "kodytek_train0", "objekte": [{"k": 4, "ok": True, "p": DREIECK}]})[0], 200)
        st = self.ruf("/api/training")[1]["saetze"]
        self.assertEqual([(x["id"], x["train"], x["val"], x["fertig"]) for x in st],
                         [("kodytek", 6, 3, 1), ("kodytek-seg-1", 6, 3, None)])
        self.assertEqual(self.ruf("/api/training", {"saetze": ["kodytek"]})[0], 200)
        self.assertEqual(self.warte()["status"], "fertig")
        z = self.wurzel / "datensaetze" / "altholz-1"
        self.assertEqual((z / "labels/train/kodytek_train0.txt").read_text().split()[0], "4")
        self.assertEqual((z / "labels/train/kodytek_train2.txt").read_text(), (d / "labels/train/train2.txt").read_text())
        self.assertEqual((d / "labels/train/train0.txt").read_text().split()[0], "1")     # Original bleibt
        self.assertEqual(len(list((z / "images/val").iterdir())), 3)

    def test_datensaetze_verbinden(self):
        self.kodytek()
        zweiter = self.kodytek("extra", (2, 1))
        kaputt = self.kodytek("boxen", (1, 1))
        for p in (kaputt / "labels/train").iterdir():
            p.write_text("1 0.5 0.5 0.1 0.1\n")
        for p in (zweiter / "images").rglob("*.bmp"):
            p.rename(p.with_name("e_" + p.name))
        a, na = self.balken(("1", "2"))
        for n in na:
            self.ruf("/api/label", {"name": n, "objekte": [{"k": 10, "ok": True, "p": DREIECK}]})
        self.assertEqual([x["id"] for x in self.ruf("/api/training")[1]["saetze"]], ["kodytek", "extra", "kodytek-seg-1"])
        self.assertEqual(self.ruf("/api/training", {"saetze": ["boxen"]})[0], 400)
        self.assertEqual(self.ruf("/api/training", {"saetze": []})[0], 400)
        self.assertEqual(self.ruf("/api/training", {"saetze": ["altholz", "kodytek", "extra", "kodytek-seg-1"]})[1]["lauf"]["pruefung"], "seite")
        self.assertEqual(self.warte()["status"], "fertig")
        z = self.wurzel / "datensaetze" / "altholz-1"
        self.assertIn("train: train.txt\nval: val.txt", (z / "data.yaml").read_text())
        # zweite Prüfung von best.pt nur auf den Altholz-Kacheln (Seite 2), nicht auf Kodytek
        self.assertIn("val: val_altholz.txt", (z / "altholz.yaml").read_text())
        nur = [Path(x) for x in (z / "val_altholz.txt").read_text().splitlines()]
        self.assertEqual(sorted(p.name.split("_x")[0] for p in nur), [na[1]] * 2)
        self.assertTrue(all(p.exists() for p in nur))
        val = [x for x in (self.wurzel / "aufrufe.txt").read_text().splitlines() if x.startswith("segment val")]
        self.assertEqual(len(val), 1)
        self.assertIn(f"data={z / 'altholz.yaml'}", val[0])
        self.assertIn("altholz-1/weights/best.pt", val[0])
        e = self.ruf("/api/training")[1]["ergebnis"]
        self.assertEqual((e["altholz"]["gesamt"]["maske"]["map50"], [x["k"] for x in e["altholz"]["klassen"]]), (0.746, [0, 8]))
        self.assertEqual(json.loads((z / "bericht.json").read_text())["altholz_val"], 2)
        train = [Path(x) for x in (z / "train.txt").read_text().splitlines()]
        # Kodytek-Auswahl 6 + Altholz 2 Kacheln + extra 2, kodytek-seg-1 steckt schon ganz in der Auswahl
        self.assertEqual(len(train), 6 + 2 + 2)
        self.assertTrue(all(p.exists() for p in train))
        self.assertFalse([p for p in train if "/test/" in str(p) or "/val/" in str(p)])

    def test_fehlerfreies_altholz_mit_kodytek(self):
        self.kodytek()
        _, na = self.balken(("1", "2"))
        self.assertEqual(self.ruf("/api/training", {"saetze": ["altholz", "kodytek"]})[0], 400)
        self.ruf("/api/label", {"name": na[0], "objekte": []})
        self.assertEqual(self.ruf("/api/training", {"saetze": ["altholz", "kodytek"]})[0], 400)     # Altholz ohne Prüfung
        self.ruf("/api/label", {"name": na[1], "objekte": []})
        self.assertEqual(self.ruf("/api/training", {"saetze": ["altholz", "kodytek"]})[0], 200)
        self.assertEqual(self.warte()["status"], "fertig")
        val = self.wurzel / "datensaetze" / "altholz-1" / "images" / "val"
        self.assertEqual(sum(p.name.startswith(na[1]) for p in val.iterdir()), 2)     # Altholz wird mitgeprüft
        self.yolo('[ "$2" = val ] && { echo kaputt; exit 1; }; exit 0')     # Training gut, Altholz-Prüfung nicht
        self.ruf("/api/training", {"saetze": ["altholz", "kodytek"]})
        lauf = self.warte()
        self.assertEqual((lauf["status"], lauf["fehler"]), ("fertig", "Altholz-Prüfung ging nicht: kaputt"))
        self.assertEqual(self.ruf("/api/training")[1]["ergebnis"]["name"], "altholz-2")


class TestAuswahl(unittest.TestCase):
    def test_seltene_zuerst_und_wiederholbar(self):
        je = {f"b{i}": {0} for i in range(100)} | {"s1": {7}, "s2": {7, 0}}
        w = sa.ziehen(je, 10, 5)
        self.assertTrue({"s1", "s2"} <= set(w))
        self.assertEqual((len(w), len(set(w))), (10, 10))
        self.assertEqual(w, sa.ziehen(je, 10, 5))

    def test_umriss_hin_und_zurueck(self):
        o = sa.objekte_aus("3 0.1 0.2 0.3 0.4 0.5 0.6\n")
        self.assertEqual(sa.objekte_aus(sa.zeilen_aus(o)), o)


if __name__ == "__main__":
    unittest.main()
