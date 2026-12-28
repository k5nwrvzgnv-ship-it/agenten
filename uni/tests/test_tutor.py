"""Lernhilfe und Gesprächsablage. Claude wird nie gestartet: fragen= ist immer eine Attrappe."""

import json
import logging
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import gespraeche
import grundlagen
import tutor
from agentkit import claude_lauf
from tests.test_grundlagen import text as grundlage

JETZT = datetime(2026, 12, 29, 11, 40, tzinfo=ZoneInfo("Europe/Berlin"))
BLATT = {"untertitel": "Score 5. Folie = Skript, Transkript = Alt", "bloecke": [
    {"typ": "ueberschrift", "text": "Abbau"},
    {"typ": "hinweis", "text": "Feuchte begrenzt den Abbau.", "quellen": [{"art": "folie", "stelle": "85"}]},
    {"typ": "tabelle", "titel": "Fäulen", "kopf": ["", "Braun"], "zeilen": [["Abgebaut", "Cellulose"]], "quellen": []},
    {"typ": "liste", "punkte": ["ohne Quelle", {"text": "Lignin bleibt.", "quellen": [{"art": "norm", "stelle": "Skript S. 2"}]}]}]}


def setUpModule():
    logging.disable(logging.CRITICAL)  # die Fehlerfälle sind gewollt


def tearDownModule():
    logging.disable(logging.NOTSET)


class Aufbau(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.basis = Path(tmp.name)
        self.lernen = self.basis / "lernen"
        self.modul = self.lernen / "hs"
        self.modul.mkdir(parents=True)
        (self.basis / "skript.txt").write_text("--- Seite 1\nA\n--- Seite 2\nB\n", encoding="utf-8")
        (self.basis / "blatt.json").write_text(json.dumps(BLATT), encoding="utf-8")
        self.schreiben("quellen_register.json", {"Skript": "skript.txt"})
        self.schreiben("pruefungsplan.json", {"modul": "Holzschutz", "themen": [
            {"id": "pilze", "titel": "Pilze bestimmen", "lernziele": [{"text": "Fäulen abgrenzen"}]}]})
        self.schreiben("karten.json", [{"id": "k1", "thema": "pilze", "frage": "Was baut Braunfäule ab?",
                                        "antwort": "Cellulose,\nLignin bleibt.", "quelle": "Skript S. 1"},
                                       {"id": "k2", "thema": "gk", "frage": "Andere?", "antwort": "x", "quelle": "y"}])
        self.schreiben("grundlagen.json", {"grundlagen": [grundlage("pilze", blatt_quelle="blatt.json")]})
        self.prompts, self.geloescht = [], []

    def schreiben(self, name, daten):
        (self.modul / name).write_text(json.dumps(daten, ensure_ascii=False), encoding="utf-8")

    def frage(self, text="Was heißt Fasersättigung?", schritt="prinzip", weg="telegram") -> dict:
        kennung = gespraeche.anlegen(self.lernen, "hs", "pilze", schritt, text, weg, JETZT)
        return {"id": kennung, "modul": "hs", "thema": "pilze"}

    def antworten(self, auftrag, *texte, **felder):
        folge = list(texte) or [json.dumps({"antwort": "Die Zellwand ist voll Wasser.", **felder})]

        def fragen(prompt, sitzung=None):
            self.prompts.append((prompt, sitzung))
            t = folge.pop(0)
            if isinstance(t, Exception):
                raise t
            return claude_lauf.Ergebnis(text=t, sitzung=f"s{len(self.prompts)}", ok=True)
        return tutor.beantworten(auftrag, self.lernen, fragen, self.geloescht.append, JETZT, self.basis)


class TestGespraeche(Aufbau):
    def test_anlegen_und_ergaenzen(self):
        a = self.frage("  Warum?  ")
        self.assertRegex(a["id"], gespraeche.ID)
        self.assertEqual([p.stem for p in gespraeche.wartende(self.lernen)], [a["id"]])
        e = gespraeche.eintrag(self.lernen, "hs", "pilze", a["id"])
        self.assertEqual((e["text"], e["stand"], e["schritt"]), ("Warum?", "wartet", "prinzip"))
        gespraeche.ergaenzen(self.lernen, "hs", "pilze", a["id"], stand="fertig", antwort="Darum.")
        self.assertEqual(gespraeche.lesen(self.lernen, "hs", "pilze")[0]["antwort"], "Darum.")
        self.assertIsNone(gespraeche.ergaenzen(self.lernen, "hs", "pilze", "20260101-000000-abcdef", stand="x"))
        self.assertEqual(gespraeche.lesen(self.lernen, "hs", "anderes"), [])


class TestAntwort(Aufbau):
    def test_prompt_enthaelt_alles_noetige(self):
        self.antworten(self.frage("Erste Frage"))
        tutor.merken(self.lernen, "kürzer schreiben", "zu lang", JETZT)
        self.antworten(self.frage("Zweite Frage"))
        prompt = self.prompts[-1][0]
        for teil in ("„Holzschutz“", "Pilze bestimmen", "Das Prinzip\nCellulose ist die Bewehrung.", "- Fäulen abgrenzen",
                     "Was baut Braunfäule ab? -> Cellulose, Lignin bleibt. [Skript S. 1]", "Lignin bleibt. [Skript S. 2]",
                     "Feuchte begrenzt den Abbau. [Skript S. 85]", "Abgebaut | Cellulose", "- kürzer schreiben",
                     "Jan: Erste Frage\nDu: Die Zellwand ist voll Wasser.", "Zweite Frage"):
            self.assertIn(teil, prompt)
        self.assertNotIn("Andere?", prompt)  # Karten anderer Themen
        self.assertEqual(self.geloescht, ["s1", "s2"])  # Claudes eigene Kopie bleibt nicht liegen

    def test_quellen_werden_geprueft(self):
        e = self.antworten(self.frage(), quellen=["Skript S. 2", "Skript S. 9", "Erfunden S. 1"])
        self.assertEqual((e["stand"], e["quellen"], e["aktion"]), ("fertig", ["Skript S. 2"], "keine"))

    def test_ungueltiges_json_eine_nachfrage(self):
        e = self.antworten(self.frage(), "Gern, hier:", "```json\n{\"antwort\": \"Geht.\"}\n```")
        self.assertEqual(e["antwort"], "Geht.")
        self.assertEqual(self.prompts[1][1], "s1")  # gleiche Sitzung
        e = self.antworten(self.frage(), "nichts", "{\"antwort\": \"\"}")
        self.assertEqual(e["stand"], "fehler")
        self.assertIn("hat nicht geklappt", e["antwort"])

    def test_rechenzeit_aufgebraucht(self):
        e = self.antworten(self.frage(), claude_lauf.LimitErreicht(JETZT.timestamp()))
        self.assertEqual(e["stand"], "fehler")
        self.assertIn("Rechenzeit ist aufgebraucht", e["antwort"])
        self.assertIn("Knöpfe gehen weiter", e["antwort"])

    def test_saeubern_und_kuerzen(self):
        self.assertEqual(tutor.saeubern("Gut! Holz – der Stoff.\n\n\nEnde\U0001F600"), "Gut. Holz, der Stoff.\nEnde")
        lang = tutor.lesen(json.dumps({"antwort": "Ein Satz mit Inhalt. " * 80}))["antwort"]
        self.assertLessEqual(len(lang), tutor.MAX_ZEICHEN + 1)
        self.assertTrue(lang.endswith("Inhalt."))
        self.assertEqual(tutor.lesen("{\"antwort\": \"a\", \"aktion\": \"löschen\", \"quellen\": \"x\"}"),
                         {"antwort": "a", "quellen": [], "aktion": "keine", "text_neu": None, "merken": None})


    def test_kuerzel(self):
        self.assertEqual(tutor.kuerzel(BLATT, {"transkript": "Transkript 17.11."}), {"folie": "Skript", "transkript": "Transkript 17.11."})
        (self.basis / "blatt.belege.json").write_text(json.dumps({"folie": "IHS Folien"}))
        self.assertEqual(tutor.blatt_lesen(self.basis / "blatt.json")["kuerzel"], {"folie": "IHS Folien"})
        self.assertIsNone(tutor.blatt_lesen(self.basis / "fehlt.json"))


class TestWirkung(Aufbau):
    def text(self) -> dict:
        return grundlagen.Grundlagen(self.modul).texte["pilze"]

    def test_text_wird_geaendert_und_alter_bleibt(self):
        e = self.antworten(self.frage("Zu trocken, mach es kürzer"), text_neu="Cellulose hält, Lignin steift aus.",
                           merken="kurze Absätze")
        self.assertTrue(e["geaendert"])
        neu = self.text()
        self.assertEqual(neu["prinzip"]["text"], "Cellulose hält, Lignin steift aus.")
        self.assertEqual(neu["prinzip"]["quellen"], ["Skript S. 2"])
        self.assertEqual(neu["geaendert"][0]["vorher"]["prinzip"]["text"], "Cellulose ist die Bewehrung.\nLignin steift aus.")
        self.assertEqual(tutor.vorlieben(self.lernen), ["kurze Absätze"])

    def test_unpassender_text_wird_nur_gezeigt(self):
        e = self.antworten(self.frage("anders"), text_neu="Das ist spannend.")
        self.assertFalse(e["geaendert"])
        self.assertIn("Das ist spannend.", e["antwort"])
        self.assertNotIn("geaendert", self.text())

    def test_begriffe_und_fragen(self):
        g = grundlage("pilze")
        neu = tutor.text_ersetzen(g, "begriffe-1", "Rot: a.\n- Blau: b: c.")
        self.assertEqual([(b["begriff"], b["text"]) for b in neu["begriffe"][2:]], [("Rot", "a."), ("Blau", "b: c.")])
        self.assertEqual(g["begriffe"][2]["begriff"], "Begriff 2")  # das Original bleibt
        self.assertIsNone(tutor.text_ersetzen(g, "begriffe-1", "nur eine Zeile"))
        self.assertIsNone(tutor.text_ersetzen(g, "nachfrage", "x"))
        self.assertEqual(tutor.text_ersetzen(g, "antwort-0", "Neu.")["fragen"][0]["antwort"], "Neu.")

    def test_sitzt(self):
        self.antworten(self.frage("Das weiß ich alles schon"), aktion="sitzt")
        self.assertTrue(grundlagen.Grundlagen(self.modul).fertig("pilze"))

    def test_abarbeiten(self):
        self.frage("a", weg="telegram")
        self.frage("b", weg="portal")
        (self.lernen / gespraeche.WARTESCHLANGE / "20260101-000000-abcdef.json").write_text("{}")
        gesendet = []
        n = tutor.abarbeiten(self.lernen, lambda a, e: gesendet.append(e["text"]), jetzt=JETZT, basis=self.basis,
                             loeschen=lambda s: None,
                             fragen=lambda p, s=None: claude_lauf.Ergebnis(text="{\"antwort\": \"Ja.\"}", sitzung="s", ok=True))
        self.assertEqual((n, gesendet), (2, ["a"]))
        self.assertEqual(gespraeche.wartende(self.lernen), [])
        self.assertEqual({e["stand"] for e in gespraeche.lesen(self.lernen, "hs", "pilze")}, {"fertig"})

    def test_ohne_werkzeuge(self):
        cfg = tutor.lauf_einstellungen({"werkzeuge": {"standard": ["Read"]}, "lauf": {}})
        self.assertEqual(cfg["werkzeuge"][tutor.AGENT], [""])


if __name__ == "__main__":
    unittest.main()
