import json
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path

import eingangstest
import lernmodell
from tests.test_lernmodell import JETZT, anlegen

MUENDLICH = [{"id": f"{t}-m{i}", "thema": t, "frage": f"M {t} {i}", "musterantwort": f"MA {t} {i}",
              "quellen": ["Folie 3"], "bewertung": {"rubrik": ["r1"], "erfuellt": "Ursache und Folge",
                                                     "teilweise": "nur Ursache", "nicht": "nichts"}}
             for t in ("pilze", "dach", "gk") for i in (1, 2)]
RUBRIK = {"punkte": [{"id": "r1", "titel": "Schäden erklären"}]}


class TestAuswahl(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ordner = Path(self.tmp.name)
        anlegen(self.ordner, [("p1", "pilze"), ("p2", "pilze"), ("p3", "pilze"), ("g1", "gk"), ("g2", "gk"),
                              ("d1", "dach"), ("x1", "klein")], {"dach": 3, "pilze": 5, "gk": 4, "klein": 2})
        self.m = lernmodell.Modul(self.ordner)

    def tearDown(self):
        self.tmp.cleanup()

    def test_score_reihenfolge_jedes_thema_einmal_zuerst(self):
        self.assertEqual(eingangstest.themen_reihenfolge(self.m), ["pilze", "gk", "dach"])  # Score 2 fehlt
        fragen = eingangstest.auswahl(self.m, [], n_karten=5, n_muendlich=0)
        self.assertEqual([f["id"] for f in fragen], ["p1", "g1", "d1", "p2", "g2"])

    def test_ungesehene_karten_zuerst(self):
        self.m.bewerten("p1", 3, JETZT)
        fragen = eingangstest.auswahl(self.m, [], n_karten=1, n_muendlich=0)
        self.assertEqual(fragen[0]["id"], "p2")

    def test_muendliche_eingestreut(self):
        fragen = eingangstest.auswahl(self.m, MUENDLICH, n_karten=6, n_muendlich=2)
        self.assertEqual([f["typ"][0] for f in fragen], list("kkmkkmkk"))
        self.assertEqual(sum(f["typ"] == "muendlich" for f in fragen), 2)
        self.assertEqual(sum(f["typ"] == "karte" for f in fragen), 6)
        erste_m = next(f for f in fragen if f["typ"] == "muendlich")
        self.assertEqual(erste_m["id"], "pilze-m1")  # höchster Score zuerst
        self.assertLess(fragen.index(erste_m), 6)
        self.assertEqual(eingangstest.minuten(20, 4), 27)  # passt in 30 Minuten


class TestDurchlauf(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ordner = Path(self.tmp.name)
        anlegen(self.ordner, [("p1", "pilze"), ("g1", "gk")], {"pilze": 5, "gk": 4})
        self.m = lernmodell.Modul(self.ordner)
        self.fragen = [{"typ": "karte", "id": "p1", "thema": "pilze"},
                       {"typ": "muendlich", "id": "gk-m1", "thema": "gk"},
                       {"typ": "karte", "id": "g1", "thema": "gk"}]
        self.s = eingangstest.starten("hs", self.fragen, JETZT)

    def tearDown(self):
        self.tmp.cleanup()

    def weiter(self, text, jetzt=JETZT):
        self.s, n, ende = eingangstest.weiter(self.s, self.m, MUENDLICH, RUBRIK, text, jetzt, "Holzschutz")
        return n, ende

    def test_ganzer_test_mit_karte_und_muendlich(self):
        n = eingangstest.frage(self.s, self.m, MUENDLICH, "Holzschutz")
        self.assertIn("Eingangstest Holzschutz · Frage 1/3 · pilze", n.text)
        self.assertEqual(n.knoepfe, [[eingangstest.ZEIGEN, eingangstest.ABBRECHEN]])
        n, _ = self.weiter(eingangstest.ZEIGEN)
        self.assertIn("A p1", n.text)
        n, _ = self.weiter("Leicht")
        self.assertIn("mündlich, ca. 3 Minuten", n.text)
        self.assertEqual(n.knoepfe, [[eingangstest.MUSTER, eingangstest.ABBRECHEN]])
        n, _ = self.weiter("Gebrauchsklasse 3, weil ...")  # eigene Antwort statt Knopf
        self.assertIn("Deine Antwort: „Gebrauchsklasse 3, weil ...“", n.text)
        self.assertIn("MA gk 1", n.text)
        self.assertIn("Darauf kommt es an: Ursache und Folge.", n.text)
        self.assertIn("Punkte der Bewertung: Schäden erklären.", n.text)
        self.assertEqual(n.knoepfe[0], list(eingangstest.SELBST))
        n, _ = self.weiter("Gut")  # gilt hier nicht
        self.assertIn("Bitte bewerte", n.text)
        n, _ = self.weiter("teilweise")
        n, _ = self.weiter(eingangstest.ZEIGEN)
        n, ende = self.weiter("Nochmal")
        self.assertEqual((n, ende), (None, "fertig"))
        e = eingangstest.auswerten(self.s, self.m, ende, JETZT)
        self.assertEqual((e["beantwortet"], e["treffer"], e["quote"]), (3, 1, 0.33))
        self.assertEqual(e["schwaechste"], ["gk"])
        self.assertEqual({t["id"]: (t["treffer"], t["gesamt"]) for t in e["themen"]}, {"pilze": (1, 1), "gk": (0, 2)})
        verlauf = [json.loads(z) for z in (self.ordner / "verlauf.jsonl").read_text().splitlines()]
        self.assertEqual([v["art"] for v in verlauf], ["eingangstest"] * 3)
        self.assertEqual(verlauf[1]["typ"], "muendlich")
        self.assertEqual(verlauf[1]["bewertung"], 2)
        neu = lernmodell.Modul(self.ordner)
        self.assertNotIn("gk-m1", neu.zustand)  # mündliche Fragen haben keinen FSRS-Stand
        self.assertEqual(neu.neue_heute(JETZT), 2)
        pfad = eingangstest.ablegen(self.ordner, e)
        self.assertEqual(pfad.name, "2026-10-20.json")
        self.assertEqual(eingangstest.ablegen(self.ordner, e).name, "2026-10-20-2.json")
        self.assertEqual(len(eingangstest.ergebnisse(self.ordner, "2026-10-20")), 2)
        text = eingangstest.ergebnis_nachricht(e, "Holzschutz", "nichts.", "Rückblick um 20:30 Uhr.").text
        self.assertIn("Eingangstest Holzschutz: 1 von 3 gewusst, also 33 %.", text)
        self.assertIn("Am schwächsten: „gk“.", text)

    def test_abbrechen_teilergebnis_zaehlt(self):
        self.weiter(eingangstest.ZEIGEN)
        self.weiter("Gut")
        self.weiter(eingangstest.MUSTER)
        n, ende = self.weiter("Test abbrechen")
        self.assertEqual(ende, "abgebrochen")
        e = eingangstest.auswerten(self.s, self.m, ende, JETZT)
        self.assertEqual((e["beantwortet"], e["geplant"], e["treffer"]), (1, 3, 1))
        text = eingangstest.ergebnis_nachricht(e, "Holzschutz", "nichts.", "x.").text
        self.assertIn("Abgebrochen nach 1 von 3 Fragen.", text)

    def test_abbrechen_ohne_antwort(self):
        _, ende = self.weiter(eingangstest.ABBRECHEN)
        e = eingangstest.auswerten(self.s, self.m, ende, JETZT)
        self.assertIsNone(e["quote"])
        self.assertIn("noch ohne Antwort", eingangstest.ergebnis_nachricht(e, "Holzschutz", "nichts.", "x.").text)

    def test_nach_30_minuten_ist_schluss(self):
        self.weiter(eingangstest.ZEIGEN)
        n, ende = self.weiter("Gut", JETZT + timedelta(minutes=31))
        self.assertEqual((n, ende), (None, "zeit_um"))

    def test_einladung(self):
        n = eingangstest.einladung("Holzschutz", self.fragen)
        self.assertIn("ohne Vorbereitung", n.text)
        self.assertIn("2 Karten und 1 mündliche Frage", n.text)
        self.assertEqual(n.knoepfe, eingangstest.EINLADUNG_KNOEPFE)


class TestLernthemen(unittest.TestCase):
    THEMEN = {"a": {"titel": "A", "score": 3}, "b": {"titel": "B", "score": 5}, "c": {"titel": "C", "score": 5},
              "d": {"titel": "D", "score": 4}, "e": {"titel": "E", "score": 1}}

    def test_ohne_test_score_zuerst(self):
        self.assertEqual(eingangstest.lernthemen(self.THEMEN, None), ["b", "c", "d", "a"])

    def test_schwaechste_aus_dem_test_zuerst(self):
        letztes = {"themen": [{"id": "c", "quote": 1.0, "score": 5}, {"id": "a", "quote": 0.0, "score": 3},
                              {"id": "d", "quote": 0.5, "score": 4}, {"id": "b", "quote": 0.5, "score": 5}]}
        self.assertEqual(eingangstest.lernthemen(self.THEMEN, letztes), ["a", "b", "d", "c"])


if __name__ == "__main__":
    unittest.main()
