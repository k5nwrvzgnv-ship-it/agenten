import json
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import belege
import grundlagen
from agentkit import sprache
from tests.test_lerntexte import wie_zentrale

JETZT = datetime(2026, 12, 29, 11, 40, tzinfo=ZoneInfo("Europe/Berlin"))
THEMEN = ["pilze", "faeule", "gk", "dach"]


def text(thema: str, vorher=(), begriffe: int = 4, fragen: int = 2, **mehr) -> dict:
    """Ein gültiger Text in der Länge der echten."""
    return {
        "thema": thema, "kurz": thema.capitalize(), "teaser": "4 % Masse weg. Was trägt das Holz noch?", "minuten": 5,
        "vorher": list(vorher), "blatt": None,
        "fall": {"text": "Holz mit Hausschwamm hat in einem Versuch 4 % seiner Masse verloren.",
                 "frage": "Wie viel Bruchlast fehlt?", "antworten": ["rund 4 %", "rund 10 %", "15 bis 28 %"],
                 "richtig": 2, "quellen": ["Skript S. 1"]},
        "aufloesung": {"text": "Der Pilz löst zuerst den Verbund der Zellen.\nMasse fehlt erst später.",
                       "quellen": ["Skript S. 1", "Skript S. 2"]},
        "wozu": {"text": "Am Fäuletyp hängt, wie ernst der Schaden ist.", "quellen": ["Skript S. 2"]},
        "prinzip": {"text": "Cellulose ist die Bewehrung.\nLignin steift aus.", "quellen": ["Skript S. 2"]},
        "begriffe": [{"begriff": f"Begriff {i}", "text": "meist an Nadelholz.", "quellen": ["Skript S. 1"]}
                     for i in range(begriffe)],
        "fragen": [{"frage": "Welche Seite ist kritischer?", "antwort": "Die linke. Der Verbund löst sich früh.",
                    "quellen": ["Skript S. 1"]} for _ in range(fragen)], **mehr}


class Ablage(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ordner = Path(tmp.name)

    def anlegen(self, *texte: dict) -> grundlagen.Grundlagen:
        (self.ordner / grundlagen.DATEI).write_text(json.dumps({"grundlagen": list(texte)}), encoding="utf-8")
        return grundlagen.Grundlagen(self.ordner)


class TestSperre(Ablage):
    def test_ohne_datei_ist_nichts_gesperrt(self):
        self.assertEqual(grundlagen.Grundlagen(self.ordner).gesperrt(THEMEN), frozenset())

    def test_karten_erst_wenn_die_grundlage_sitzt(self):
        g = self.anlegen(text("pilze"), text("gk"))
        self.assertEqual(g.gesperrt(THEMEN), set(THEMEN))  # auch Themen ohne Text: sonst kämen die unwichtigen zuerst
        g.abschliessen("pilze", "sitzt", JETZT)
        g.abschliessen("gk", "offen", JETZT)
        neu = grundlagen.Grundlagen(self.ordner)  # der Stand steht sofort auf der Platte
        self.assertEqual(neu.gesperrt(THEMEN), {"faeule", "gk", "dach"})
        self.assertEqual((neu.offen("pilze"), neu.offen("gk"), neu.offen("dach"), neu.offen(None)),
                         (False, True, False, False))
        self.assertEqual(neu.fertig_am(date(2026, 12, 29)), ["Pilze"])
        self.assertEqual(neu.fertig_am(date(2026, 12, 30)), [])

    def test_im_eingangstest_gekonnt_ist_frei(self):
        g = self.anlegen(text("pilze"))
        test = {"themen": [{"id": "pilze", "treffer": 2, "gesamt": 2}, {"id": "faeule", "treffer": 1, "gesamt": 1},
                           {"id": "gk", "treffer": 1, "gesamt": 2}]}
        self.assertEqual(g.gesperrt(THEMEN, test), {"faeule", "gk", "dach"})  # eine einzelne Frage reicht nicht

    def test_reihe_mit_voraussetzungen(self):
        g = self.anlegen(text("pilze", vorher=["faeule"]), text("faeule", vorher=["pilze"]), text("gk"))
        self.assertEqual(g.reihe(THEMEN), ["faeule", "pilze", "gk"])  # Kreis bricht ab, dach hat keinen Text
        g.abschliessen("faeule", "bekannt", JETZT)
        self.assertEqual(g.reihe(["gk", "pilze"]), ["gk", "pilze"])

    def test_heute_gezeigt(self):
        g = self.anlegen(text("pilze"))
        self.assertFalse(g.heute_gezeigt("pilze", JETZT.date()))
        g.gezeigt("pilze", JETZT)
        g.gezeigt("pilze", JETZT)
        self.assertTrue(g.heute_gezeigt("pilze", JETZT.date()))
        self.assertEqual(g.stand["pilze"]["gezeigt"], ["2026-12-29"])
        self.assertEqual(g.gesperrt(["pilze"]), {"pilze"})


class TestSchritte(unittest.TestCase):
    def test_reihenfolge_und_knoepfe(self):
        t = text("pilze")
        alle = grundlagen.schritte(t)
        self.assertEqual(alle, ["fall", "aufloesung", "prinzip", "begriffe-0", "begriffe-1", "frage-0", "antwort-0",
                                "frage-1", "antwort-1"])
        s, gesehen = "fall", ["fall"]
        while s:
            n = grundlagen.zeigen(t, s, "rund 4 %")
            s, status = grundlagen.weiter(t, s, n.knoepfe[0][0])
            gesehen += [s] if s else []
        self.assertEqual((gesehen, status), (alle, "sitzt"))

    def test_schaetzung(self):
        t = text("pilze")
        self.assertIn("Richtig ist: 15 bis 28 %. Dein Tipp war „rund 4 %“.", grundlagen.zeigen(t, "aufloesung", "rund 4 %").text)
        self.assertIn("Das war auch dein Tipp.", grundlagen.zeigen(t, "aufloesung", "15 bis 28 %").text)
        frei = grundlagen.zeigen(t, "aufloesung", "keine Ahnung").text  # getippt statt Knopf
        self.assertEqual(frei.splitlines()[0], "Richtig ist: 15 bis 28 %.")
        self.assertTrue(frei.endswith("Quelle: Skript S. 1; Skript S. 2"))
        self.assertEqual(grundlagen.weiter(t, "fall", "keine Ahnung"), ("aufloesung", None))

    def test_themenwahl(self):
        n, zuordnung = grundlagen.themenwahl([("hs", text(t)) for t in ("pilze", "gk")] + [("cp", text("stueck"))] * 3)
        self.assertEqual(zuordnung, {"Pilze": "hs:pilze", "Gk": "hs:gk", "Stueck": "cp:stueck"})
        self.assertIn("Pilze: 4 % Masse weg.", n.text)
        self.assertEqual(grundlagen.weiter(text("pilze"), "fall", "Anderes Thema"), ("themenwahl", None))

    def test_knopf_oder_frei_geschrieben(self):
        t = text("pilze")
        self.assertTrue(grundlagen.ist_knopf(t, "fall", "rund 4 %"))
        self.assertTrue(grundlagen.ist_knopf(t, "nachfrage", "ja, sitzt"))
        self.assertFalse(grundlagen.ist_knopf(t, "prinzip", "Was ist Lignin?"))

    def test_ende(self):
        t = text("pilze", fragen=1)
        self.assertEqual(grundlagen.weiter(t, "fall", "Kenne ich schon"), (None, "bekannt"))
        self.assertEqual(grundlagen.weiter(t, "antwort-0", "Noch nicht"), (None, "offen"))
        self.assertEqual(grundlagen.weiter(t, "antwort-0", "hä?"), ("antwort-0", None))
        self.assertEqual(grundlagen.weiter(t, "nachfrage", "Ja, sitzt"), (None, "sitzt"))
        self.assertEqual(grundlagen.weiter(t, "nachfrage", "hm"), ("nachfrage", None))

    def test_eigene_antwort_steht_daneben(self):
        n = grundlagen.zeigen(text("pilze"), "antwort-0", "Links, weil die Cellulose fehlt")
        self.assertIn("Deine Antwort: „Links, weil die Cellulose fehlt“", n.text)
        self.assertEqual(n.knoepfe, [["Weiter"]])
        self.assertIn("Sitzt die Grundlage?", grundlagen.zeigen(text("pilze"), "antwort-1").text)

    def test_begriffe_gleichmaessig(self):
        for n, groessen in ((2, [2]), (3, [3]), (4, [2, 2]), (5, [3, 2]), (6, [3, 3])):
            self.assertEqual([len(p) for p in grundlagen._paeckchen(list(range(n)))], groessen)


class TestPruefung(Ablage):
    def test_gut(self):
        self.assertEqual(grundlagen.pruefen(text("pilze"), lambda q: [] if q else ["keine Fundstelle"], THEMEN), [])

    def test_floskeln(self):
        for satz in ("Das ist spannend.", "Stell dir vor, du bist ein Pilz.", "Der Pilz ist schlau!", "Holz – der Stoff.",
                     "Es geht nicht nur um Holz.", "Genau das ist der Punkt.", "Die stumme Halle"):
            self.assertTrue(grundlagen.stil_pruefen(satz), satz)
        for satz in ("Die Schnittfläche wird getaucht.", "Larven fressen im Splint, nicht im Kern.", "Das kostet 480 €."):
            self.assertEqual(grundlagen.stil_pruefen(satz), [], satz)

    def test_fehler(self):
        t = text("wald", vorher=["wiese"])
        t["fall"]["antworten"][1] = t["fall"]["antworten"][0]
        t["prinzip"]["text"] = "\n".join(["Ein Absatz."] * 4)
        t["aufloesung"]["quellen"] = []
        fehler = " | ".join(grundlagen.pruefen(t, lambda q: [] if q else ["keine Fundstelle"], THEMEN))
        for teil in ("drei verschiedene Antworten", "prinzip: 4 Absätze", "aufloesung: keine Fundstelle",
                     "Thema wald", "Thema wiese"):
            self.assertIn(teil, fehler)
        self.assertIn("Aufbau", grundlagen.pruefen({"thema": "pilze"})[0])
        lang = text("pilze")
        lang["wozu"]["text"] = "Ein Satz mit Inhalt. " * 30
        self.assertIn("aufloesung", " ".join(grundlagen.pruefen(lang)))

    def test_ueber_belege(self):
        (self.ordner / "skript.txt").write_text("--- Seite 1\nA\n--- Seite 2\nB\n", encoding="utf-8")
        (self.ordner / "pruefungsplan.json").write_text(json.dumps({"themen": [{"id": "pilze"}]}), encoding="utf-8")
        t = text("pilze")
        t["wozu"]["quellen"] = ["Skript S. 9"]
        self.anlegen(t)
        reg = belege.Register({"Skript": "skript.txt"}, self.ordner)
        abgelehnt = belege.pruefen(reg, self.ordner / grundlagen.DATEI)
        self.assertEqual([a.grund for a in abgelehnt], ["wozu: Skript: Seite 9 gibt es nicht (Datei hat 2 Seiten)"])


class TestSprache(unittest.TestCase):
    def pruefen(self, n):
        self.assertEqual(sprache.pruefen(wie_zentrale(n.text), sprache.JAN), [], n.text)

    def test_rahmen(self):
        """Nur unsere festen Sätze; Fachtexte aus den Skripten liegen über der Lesbarkeitsgrenze."""
        t = text("pilze")
        self.pruefen(grundlagen.nachfrage(t))
        self.pruefen(grundlagen.themenwahl([("hs", t)])[0])
        ab = "die nächste Abfrage ist heute um 14:30 Uhr"
        for status in ("sitzt", "bekannt", "offen"):
            for blatt in (None, "data/lernen/holzschutz/blaetter/x.pdf"):
                n = grundlagen.abschluss(t, status, "nichts.", "jetzt Lernen Holzschutz.", ab, blatt)
                self.pruefen(n)
                self.assertEqual(n.dateien, [blatt] if blatt else [])


if __name__ == "__main__":
    unittest.main()
