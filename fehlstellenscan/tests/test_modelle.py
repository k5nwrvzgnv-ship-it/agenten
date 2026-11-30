"""Tests des Modellregisters und der Aufteilungshilfe (aufnahme/modelle.py)."""

import os
import tempfile
import unittest
from pathlib import Path

from aufnahme import modelle as mo

DREIECK = [[0.1, 0.1], [0.3, 0.1], [0.2, 0.4]]
KOPF = ("                 Class     Images  Instances      Box(P          R      mAP50  mAP50-95)     Mask(P          R"
        "      mAP50  mAP50-95): 100% 2/2")


def tabelle(alle: float, riss: float) -> str:
    return (f"{KOPF}\n                   all         10         40      0.5      0.4      0.4      0.2      0.5      {alle}"
            f"      0.4      0.2\n                 crack         10         30      0.5      0.4      0.4      0.2      0.6"
            f"      {riss}      0.4      0.2\n")


class TestFingerabdruck(unittest.TestCase):
    def test_reihenfolge_und_bestaetigt_egal_umriss_nicht(self):
        a = [{"k": 4, "ok": True, "p": DREIECK, "a": "felix"}, {"k": 0, "p": [[0.5, 0.5], [0.6, 0.5], [0.6, 0.6]]}]
        b = [{"k": 0, "ok": False, "p": [[0.50001, 0.5], [0.6, 0.5], [0.6, 0.6]]}, {"k": 4, "p": DREIECK, "g": "jan"}]
        self.assertEqual(mo.fingerabdruck(a), mo.fingerabdruck(b))
        self.assertNotEqual(mo.fingerabdruck(a), mo.fingerabdruck([{**a[0], "k": 1}, a[1]]))
        self.assertNotEqual(mo.fingerabdruck(a), mo.fingerabdruck(a[:1]))
        self.assertNotEqual(mo.fingerabdruck([]), mo.fingerabdruck(a))

    def test_vergleich_zustaende(self):
        stand = {"fotos": {"B1_a": {"teil": "train", "fa": "x"}, "B1_b": {"teil": "train", "fa": "y"},
                           "B2_a": {"teil": "val", "fa": "z"}, "B3_a": {"teil": "train", "fa": "w"},
                           "B4_a": {"teil": "train", "fa": None}}}
        jetzt = {"B1_a": {"teil": "train", "fa": "x"}, "B1_b": {"teil": "train", "fa": "neu"},
                 "B2_a": {"teil": "train", "fa": "z"}, "B4_a": {"teil": "train", "fa": "q"},
                 "B5_a": {"teil": "test", "fa": "v"}}
        v = mo.vergleich(stand, jetzt)
        self.assertEqual(v["fotos"], {"B1_a": "gleich", "B1_b": "geaendert", "B2_a": "teil", "B3_a": "weg",
                                      "B4_a": "unbekannt", "B5_a": "neu"})
        self.assertEqual(v["zahl"], {"gleich": 1, "geaendert": 1, "teil": 1, "weg": 1, "neu": 1, "unbekannt": 1})

    def test_stand_zur_zeit(self):
        v = [{"zeit": "2026-11-29T10:00:00", "objekte": []}, {"zeit": "2026-11-29T12:00:00", "objekte": [1]}]
        self.assertEqual(mo.stand_zur_zeit(v, "2026-11-29T11:00:00")["objekte"], [])
        self.assertEqual(mo.stand_zur_zeit(v, "2026-11-30T00:00:00")["objekte"], [1])
        self.assertIsNone(mo.stand_zur_zeit(v, "2026-11-28T00:00:00"))


class TestLesen(unittest.TestCase):
    def test_tabellen_training_und_haertetest(self):
        log = ("Epoch 1/2 ...\n" + KOPF + "\n                   all         10         40      0.1      0.1      0.1      0.1"
               "      0.1      0.1      0.1      0.1\n" + tabelle(0.41, 0.52) + "Speed: x\nnoch mehr\n" + tabelle(0.16, 0.21))
        t = mo.tabellen(log)
        self.assertEqual(len(t), 2)                     # Zwischenstand nur mit "all" zählt nicht
        self.assertEqual((t[0][0]["maske"]["r"], t[0][1]["maske"]["r"], t[1][1]["maske"]["r"]), (0.41, 0.52, 0.21))
        self.assertEqual(mo.ergebnis(t[1])["klassen"]["crack"]["objekte"], 30)

    def test_menge_und_eltern(self):
        m = mo.menge(["/d/B023_S1_001_x_x00000_y00000.jpg", "/d/B023_S1_001_x_x01024_y00000.jpg",
                      "/d/B025_S1_002_y_x00000_y00000.jpg", "/k/kodytek_100000001.bmp"])
        self.assertEqual((m["fotos"], m["balken"], m["fremde"]), (["B023_S1_001_x", "B025_S1_002_y"], ["B023", "B025"], 1))
        self.assertEqual(m["id"], mo.menge(["B025_S1_002_y", "B023_S1_001_x"])["id"])
        self.assertIsNone(mo.menge([]))
        self.assertEqual(mo.eltern_von("/Users/jan/fehlstellenscan/runs/segment/nacht-n150/weights/best.pt"), "nacht-n150")
        self.assertEqual(mo.eltern_von("yolo11n-seg.pt"), "yolo11n-seg")

    def test_eintrag_kreuzlauf_mit_haertetest_und_verlauf(self):
        with tempfile.TemporaryDirectory() as t:
            w = Path(t)
            pl = w / "datensaetze" / "kreuz-1" / "plaene"
            (pl / "kreuz-g1").mkdir(parents=True)
            (pl / "kreuz-g1" / "train.txt").write_text("/x/B001_S1_01_a_x00000_y00000.jpg\n/x/B001_S1_01_a_x01024_y00000.jpg\n")
            (pl / "kreuz-g1" / "val.txt").write_text("/x/B002_S1_01_b_x00000_y00000.jpg\n")
            (pl / "haerte.txt").write_text("/x/B009_S1_01_c_x00000_y00000.jpg\n")
            namen = "names:\n  0: live_knot\n  1: crack\n"
            (pl / "kreuz-g1" / "data.yaml").write_text(f"path: x\ntrain: {pl / 'kreuz-g1' / 'train.txt'}\n"
                                                      f"val: {pl / 'kreuz-g1' / 'val.txt'}\n{namen}")
            (pl / "haerte.yaml").write_text(f"path: x\ntrain: {pl / 'haerte.txt'}\nval: {pl / 'haerte.txt'}\n{namen}")
            lauf = w / "runs" / "segment" / "kreuz-g1"
            (lauf / "weights").mkdir(parents=True)
            (lauf / "weights" / "best.pt").write_bytes(b"x")
            (lauf / "args.yaml").write_text(f"model: /m/runs/segment/kodytek-seg1-n1280/weights/best.pt\n"
                                            f"data: {pl / 'kreuz-g1' / 'data.yaml'}\nepochs: 40\npatience: 100\n")
            (lauf / "results.csv").write_text("epoch, metrics/mAP50-95(M)\n1, 0.1\n2, 0.3\n3, 0.2\n")
            (pl / "kreuz-g1.log").write_text(tabelle(0.4, 0.3) + tabelle(0.2, 0.25))
            e = mo.eintrag(lauf, [w / "fehlt.log", pl / "kreuz-g1.log"], None)
            self.assertEqual((e["eltern"], e["epochen"], e["gelaufen"], e["beste"], e["art"]),
                             ("kodytek-seg1-n1280", 40, 3, 2, "kreuz"))
            self.assertEqual((e["pruef"]["gesamt"]["r"], e["haerte"]["klassen"]["crack"]["r"]), (0.4, 0.25))
            self.assertEqual((e["pruefmenge"]["balken"], e["haertemenge"]["balken"]), (["B002"], ["B009"]))
            self.assertEqual({n: f["teil"] for n, f in e["stand"]["fotos"].items()},
                             {"B001_S1_01_a": "train", "B002_S1_01_b": "val", "B009_S1_01_c": "test"})
            self.assertIsNone(e["stand"]["quelle"])
            verlauf = {"B001_S1_01_a": [{"zeit": "2026-11-29T10:00:00", "objekte": [{"k": 1, "p": DREIECK}]},
                                        {"zeit": "2026-11-30T10:00:00", "objekte": []}]}
            mo.stand_ergaenzen(e, "2026-11-29T18:00:00", lambda n: verlauf.get(n, []))
            self.assertEqual(e["stand"]["quelle"], "verlauf")
            self.assertEqual(e["stand"]["fotos"]["B001_S1_01_a"]["fa"], mo.fingerabdruck([{"k": 1, "p": DREIECK}]))
            self.assertIsNone(e["stand"]["fotos"]["B002_S1_01_b"]["fa"])
            os.utime(lauf / "weights" / "best.pt", (0, 1_000_000))
            self.assertEqual(mo.eintrag(lauf, [pl / "kreuz-g1.log"], None)["zeit"], 1_000_000)

    def test_stand_aus_auftrag(self):
        a = {"bilder": [{"name": "B001_x", "balken": "B001", "teil": "train", "objekte": [{"k": 0, "p": DREIECK}]},
                        {"name": "B009_y", "balken": "B009", "teil": "test", "objekte": []}],
             "ganze": [{"name": "kodytek_1"}], "dazu": {"train": ["a", "b"], "val": []}}
        s = mo.stand_aus_auftrag(a)
        self.assertEqual((s["quelle"], s["fremde"], s["fotos"]["B009_y"]["teil"], s["fotos"]["B001_x"]["objekte"]),
                         ("auftrag", 3, "test", 1))


def balken(i, teil, objekte, fest=False, offen=0):
    return {"id": i, "teil": teil, "fest": fest, "objekte": objekte, "fertig": 1, "offen": offen}


class TestAufteilung(unittest.TestCase):
    NAMEN = {0: "Ast", 4: "Riss"}

    def test_hinweise(self):
        b = [balken("B1", "train", {4: 80, 0: 12}), balken("B2", "train", {4: 20}, offen=5), balken("B3", "raus", {4: 9}, offen=3)]
        h = mo.hinweise(b, self.NAMEN)
        texte = [x["text"] for x in h]
        self.assertEqual(h[0]["stufe"], "warn")
        self.assertIn("Kein Härtetest: Modelle sind untereinander nicht vergleichbar", texte)
        self.assertIn("Fehlt in der Prüfung: Riss, Ast", texte)
        self.assertIn("Unter 30 im Training, kaum lernbar: Ast 12", texte)
        self.assertEqual([x["stufe"] for x in h], ["warn", "warn", "warn", "info"])   # wichtigstes zuerst
        b[1]["teil"] = "val"
        self.assertIn({"stufe": "ok", "text": "Prüfung 18 % der Objekte (Ziel um 20 %)"}, mo.hinweise(b, self.NAMEN))

    def test_vorschlag_trifft_ziel_und_laesst_feste(self):
        b = [balken(f"B{i:02d}", "train", {4: n, 0: m}) for i, (n, m) in
             enumerate([(40, 5), (30, 10), (20, 2), (25, 8), (15, 4), (35, 6), (10, 1), (30, 9), (22, 3), (18, 7)])]
        b.append(balken("B90", "test", {4: 30, 0: 6}))
        b.append(balken("B91", "train", {4: 60, 0: 10}, fest=True))
        v = mo.vorschlag(b)
        self.assertNotIn("B90", v)
        self.assertNotIn("B91", v)
        self.assertTrue(set(v.values()) <= {"val"})
        teile = {x["id"]: v.get(x["id"], x["teil"]) for x in b}
        riss = sum(x["objekte"][4] for x in b if teile[x["id"]] == "val") / sum(
            x["objekte"][4] for x in b if teile[x["id"]] in ("train", "val"))
        self.assertTrue(0.15 <= riss <= 0.25, riss)
        self.assertEqual(mo.vorschlag([{**x, "teil": teile[x["id"]]} for x in b]), {})   # zweimal ändert nichts

    def test_vorschlag_zieht_haertetest_wenn_keiner_da(self):
        b = [balken(f"B{i}", "train", {4: 10 + i}) for i in range(8)]
        v = mo.vorschlag(b)
        self.assertIn("test", v.values())
        self.assertIn("val", v.values())
        self.assertEqual(mo.vorschlag([balken("B1", "train", {4: 5}), balken("B2", "train", {})]), {})


if __name__ == "__main__":
    unittest.main()
