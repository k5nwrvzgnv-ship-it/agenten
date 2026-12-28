"""Befehle für das Lernen im Gespräch. Der Stand ist derselbe wie in Telegram, und nichts geht dorthin."""

import contextlib
import io
import json
import unittest
from unittest import mock

import anruf
import eingangstest
import schleifen
import unterricht
from tests.test_grundlagen import text as grundlage
from tests.test_lernen import Ablage, zeit


class Anruf(Ablage):
    def setUp(self):
        super().setUp()
        for modul, texte in (("hs", [grundlage("pilze", kurz="Hausfäulepilze"), grundlage("gk", kurz="Gebrauchsklassen")]),
                             ("cp", [grundlage("stueck", kurz="Stücklisten")])):
            (self.lernen / modul / "grundlagen.json").write_text(json.dumps({"grundlagen": texte}))
        self.schritt("2026-12-28T07:30")  # Plan: 9 Uhr Test cp, Vortrag üben cp, Test hs
        self.vorher = len(self.gemeldet)

    def tearDown(self):
        self.assertEqual(len(self.gemeldet), self.vorher, "im Gespräch geht nichts nach Telegram")

    def sag(self, jetzt: str, befehl: str, *args: str) -> str:
        g = unterricht.Gespraech(self.lernen, zeit(jetzt), basis=self.lernen.parent, belegt=lambda j: False,
                                 termine=lambda a, b: [], melden=self.melden, entwuerfe=lambda: [])
        return unterricht.ausfuehren(g, befehl, list(args))

    def grundlage_sitzt(self, *woerter: str) -> str:
        self.sag("2026-12-28T09:00", "thema", *woerter)
        return self.sag("2026-12-28T09:10", "sitzt")


class TestStart(Anruf):
    def test_nennt_was_dran_ist_mit_befehl(self):
        text = self.sag("2026-12-28T09:00", "start")
        self.assertIn("Montag, 28.12.2026, 09:00 Uhr", text)
        self.assertIn("1. 9 Uhr Eingangstest Computerbasierte Planung, 30 Minuten, offen", text)
        self.assertIn("1. Eingangstest Computerbasierte Planung, 2 Fragen, etwa 2 Minuten -> ./lernen.sh test cp", text)
        self.assertIn("mündliche Prüfung Holzschutz am 28.01., in 31 Tagen", text)
        self.assertIn("OFFENE GRUNDLAGEN Holzschutz (0 von 2 sitzen): Hausfäulepilze, Gebrauchsklassen", text)

    def test_ohne_plan_kommt_erst_der_test(self):
        text = self.sag("2027-01-03T11:00", "start")  # Sonntag, kein Lernfenster
        self.assertNotIn("PLAN HEUTE", text)
        self.assertIn("ALS NÄCHSTES:\n1. Holzschutz, Grundlage Hausfäulepilze", text)

    def test_wuensche_gelten_fuer_alle_gespraeche(self):
        self.assertIn("GEHT GERADE NICHT", self.sag("2026-12-28T09:00", "merken"))
        self.sag("2026-12-28T09:00", "merken", "Beispiele", "aus", "der", "Praxis")
        self.assertIn("JANS WÜNSCHE:\n- Beispiele aus der Praxis", self.sag("2026-12-30T09:00", "start"))


class TestEingangstest(Anruf):
    def test_nach_dem_plan_der_reihe_nach_mit_ergebnis(self):
        text = self.sag("2026-12-28T09:00", "test")
        self.assertIn("EINGANGSTEST Computerbasierte Planung: noch 2 von 2 Fragen", text)
        self.assertIn("Antwort: A s1", text)
        self.assertIn("Es fehlt Frage 1", self.sag("2026-12-28T09:05", "bewerten", "2=gut"))
        self.assertIn("bis Frage 1 von 2", self.sag("2026-12-28T09:05", "bewerten", "1=gut"))
        ergebnis = self.sag("2026-12-28T09:06", "bewerten", "1=nochmal", "2=nochmal")  # 1 ist schon gespeichert
        self.assertIn("TEST FERTIG: 1 von 2 gewusst, 50 Prozent.", ergebnis)
        self.assertIn("Am schwächsten: Stücklisten.", ergebnis)
        self.assertEqual(eingangstest.ergebnisse(self.lernen / "cp")[0]["grund"], "fertig")
        self.assertEqual(self.json("arbeit_stand.json")["erledigt"], {"et-cp": 1})
        self.assertIn("Eingangstest Computerbasierte Planung, 30 Minuten, erledigt", self.sag("2026-12-28T09:07", "start"))

    def test_in_telegram_begonnen_im_gespraech_fertig(self):
        self.klick("2026-12-28T09:00", "Starten: Eingangstest CP", self.gemeldet[0]["id"])
        self.klick("2026-12-28T09:01", "Antwort zeigen")
        self.klick("2026-12-28T09:01", "Gut")
        self.vorher = len(self.gemeldet)
        text = self.sag("2026-12-28T09:03", "test")
        self.assertIn("noch 1 von 2 Fragen", text)
        self.assertNotIn("1. Stücklisten", text)
        self.assertIn("2 von 2 gewusst", self.sag("2026-12-28T09:04", "bewerten", "2=leicht"))

    def test_abbruch_zaehlt_nur_mit_antworten(self):
        self.sag("2026-12-28T09:00", "test", "holzschutz")
        self.assertIn("noch ohne Antwort", self.sag("2026-12-28T09:01", "test-ende"))
        self.assertEqual(eingangstest.ergebnisse(self.lernen / "hs"), [])
        self.sag("2026-12-28T09:02", "test", "holzschutz")
        self.sag("2026-12-28T09:03", "bewerten", "1=nicht")
        self.assertIn("0 von 1 gewusst", self.sag("2026-12-28T09:04", "test-ende"))
        self.assertIn("kein Eingangstest", self.sag("2026-12-28T09:05", "test-ende"))

    def test_waehrend_des_tests_keine_karten(self):
        self.sag("2026-12-28T09:00", "test")
        self.assertIn("Erst der Eingangstest", self.sag("2026-12-28T09:01", "karten"))


class TestGrundlage(Anruf):
    def test_stoff_auf_einmal_dann_sitzt_und_karten(self):
        text = self.sag("2026-12-28T09:00", "thema", "Gebrauchs", "Klassen")
        self.assertIn("THEMA Gebrauchsklassen", text)
        for teil in ("FALL:", "RICHTIG: 15 bis 28 %", "WARUM:", "WOFÜR:", "PRINZIP:", "BEGRIFFE:", "Erwartet: Die linke."):
            self.assertIn(teil, text)
        self.assertIn("Karten dazu: ./lernen.sh karten 8 gk (1 sind jetzt frei)", self.sag("2026-12-28T09:10", "sitzt"))
        self.assertEqual(self.json("hs/grundlagen_stand.json")["themen"]["gk"]["status"], "sitzt")
        self.assertIn("KARTEN: 1.", self.sag("2026-12-28T09:11", "karten", "5", "gebrauchsklassen"))

    def test_offen_bleibt_offen(self):
        self.sag("2026-12-28T09:00", "thema", "pilze")
        self.assertIn("bleibt offen", self.sag("2026-12-28T09:05", "offen"))
        self.assertIn("nach der Grundlage", self.sag("2026-12-28T09:06", "karten", "pilze"))

    def test_gesprochene_woerter_finden_das_thema(self):
        g = unterricht.Gespraech(self.lernen, zeit("2026-12-28T09:00"), melden=self.melden, entwuerfe=lambda: [])
        for gesagt, thema in (("Hausfäule Pilze", ("hs", "pilze")), ("die stückliste", ("cp", "stueck")), ("hs:gk", ("hs", "gk"))):
            self.assertEqual(g.thema_aus(gesagt), thema)
        with self.assertRaises(unterricht.Rueckfrage) as f:
            g.thema_aus("Quantenphysik")
        self.assertIn("Hausfäulepilze", str(f.exception))

    def test_ohne_thema_sagt_was_fehlt(self):
        self.assertIn("Noch kein Thema gewählt", self.sag("2026-12-28T09:00", "sitzt"))


class TestKarten(Anruf):
    def test_bewerten_mit_bereichen_und_nur_einmal(self):
        self.grundlage_sitzt("pilze")
        text = self.sag("2026-12-28T12:35", "karten", "pilze")
        self.assertIn("1. Hausfäulepilze: F p1\n   Antwort: A p1 [q]", text)
        self.assertIn("Am Ende noch einmal fragen, ohne neu zu bewerten: 1. Offen: 2.",
                      self.sag("2026-12-28T12:36", "bewerten", "1=nochmal"))
        self.assertIn("Heute im Gespräch: 2 Karten, 1 gewusst.", self.sag("2026-12-28T12:37", "bewerten", "1-2=gut"))
        zeilen = [json.loads(z) for z in (self.lernen / "hs" / "verlauf.jsonl").read_text().splitlines()]
        self.assertEqual([(z["karte"], z["bewertung"], z["weg"]) for z in zeilen], [("p1", 1, "anruf"), ("p2", 3, "anruf")])
        self.assertIn("12:30", self.json("schleifen.json")["tage"]["2026-12-28"]["abfrage"])  # zählt als Abfrage

    def test_karten_kommen_zuerst_auch_wenn_die_uhrzeit_noch_nicht_ran_ist(self):
        self.grundlage_sitzt("pilze")
        self.sag("2026-12-28T12:35", "karten", "pilze")
        self.sag("2026-12-28T12:37", "bewerten", "1=nochmal", "2=leicht")
        self.assertNotIn("abfragen", self.sag("2026-12-28T12:40", "start"))  # am selben Tag nicht noch einmal
        text = self.sag("2026-12-29T09:00", "start")
        self.assertIn("ALS NÄCHSTES:\n1. 1 Karte abfragen, etwa 1 Minute -> ./lernen.sh karten 1\n2. ", text)
        self.assertIn("KARTEN HEUTE: 1 zum Wiederholen, 0 neue", text)
        self.assertIn("F p1", self.sag("2026-12-29T09:01", "karten", "1"))
        self.sag("2026-12-29T09:02", "bewerten", "1=gut")
        self.assertNotIn("abfragen", self.sag("2026-12-29T09:03", "start"))

    def test_neue_karten_sitzender_themen_gehen_nicht_verloren(self):
        self.grundlage_sitzt("pilze")
        self.sag("2026-12-28T12:35", "karten", "1", "pilze")  # nach einer Karte aufgelegt
        self.sag("2026-12-28T12:37", "bewerten", "1=nochmal")
        self.assertIn("1. 2 Karten abfragen, davon 1 zum Wiederholen, etwa 2 Minuten -> ./lernen.sh karten 2",
                      self.sag("2026-12-29T09:00", "start"))

    def test_viele_karten_in_runden(self):
        g = unterricht.Gespraech(self.lernen, zeit("2026-12-28T09:00"), melden=self.melden, entwuerfe=lambda: [])
        with mock.patch.object(g, "freie_karten", return_value=40), mock.patch.object(g, "faellige_karten", return_value=30):
            self.assertEqual(g.dran()[0], ("40 Karten abfragen, davon 30 zum Wiederholen, erste Runde etwa 11 Minuten", "karten 15"))

    def test_wenn_alles_sitzt_bleibt_die_pruefung(self):
        for thema in ("pilze", "gk", "stueck"):
            self.grundlage_sitzt(thema)
        (self.lernen / "arbeit.json").write_text(json.dumps({"posten": []}))
        g = unterricht.Gespraech(self.lernen, zeit("2027-01-03T11:00"), melden=self.melden, entwuerfe=lambda: [])
        with mock.patch.object(g, "freie_karten", return_value=0):
            self.assertEqual(g.dran(), [("mündliche Prüfung Holzschutz üben, etwa 24 Minuten", "pruefung hs")])

    def test_ohne_freie_karten_sagt_es_wie_es_weitergeht(self):
        self.assertIn("Gerade ist keine Karte frei", self.sag("2026-12-28T09:00", "karten"))

    def test_falsche_eingaben(self):
        self.assertIn("keine Fragenliste", self.sag("2026-12-28T09:00", "bewerten", "1=gut"))
        self.grundlage_sitzt("pilze")
        self.sag("2026-12-28T09:12", "karten", "pilze")
        self.assertIn("nur 2 Fragen", self.sag("2026-12-28T09:13", "bewerten", "3=gut"))
        self.assertIn("verstehe ich nicht", self.sag("2026-12-28T09:13", "bewerten", "1=super"))

    def test_bild_kommt_vor_der_frage(self):
        karten = json.loads((self.lernen / "hs" / "karten.json").read_text())
        karten[0]["bild"] = "lernen/hs/pilz.jpg"
        (self.lernen / "hs" / "karten.json").write_text(json.dumps(karten))
        self.grundlage_sitzt("pilze")
        self.assertIn(f"ERST ZEIGEN: {self.lernen.parent}/lernen/hs/pilz.jpg", self.sag("2026-12-28T09:12", "karten", "pilze"))

    def test_kasten_zeigt_das_ganze_foto_mit_markierung(self):
        g = unterricht.Gespraech(self.lernen, zeit("2026-12-28T09:00"), basis=self.lernen, melden=self.melden, entwuerfe=lambda: [])
        self.assertEqual(g.zeigbild("hs", "hs/kasten-14-frage.jpg"), f"{self.lernen}/hs/kasten-14-frage.jpg")
        fotos = self.lernen / "hs" / "seiten" / "fotos"
        fotos.mkdir(parents=True)
        (fotos / "kasten-14.jpg").write_bytes(b"x")
        self.assertEqual(g.zeigbild("hs", "hs/kasten-14-frage.jpg"), str(fotos / "kasten-14.jpg"))


class TestPruefungUndPlan(Anruf):
    def test_muendliche_fragen_werden_vermerkt(self):
        text = self.sag("2026-12-28T09:00", "pruefung", "holzschutz")
        self.assertIn("Wie erkennst du Hausschwamm?\n   Musterantwort: An Strängen und Geruch. Gewusst heißt: Stränge, Geruch.", text)
        self.sag("2026-12-28T09:05", "bewerten", "1=teilweise")
        zeile = json.loads((self.lernen / "hs" / "verlauf.jsonl").read_text())
        self.assertEqual((zeile["typ"], zeile["art"], zeile["bewertung"]), ("muendlich", "muendlich", 2))
        self.assertIn("Für welches Fach", self.sag("2026-12-29T09:00", "pruefung"))

    def test_abhaken_nur_was_begonnen_hat_und_nie_den_test(self):
        self.assertIn("Welcher Block? Abhaken lassen sich: 2 Vortrag üben", self.sag("2026-12-28T09:00", "abhaken"))
        self.assertIn("erst, wenn er gemacht ist", self.sag("2026-12-28T09:00", "abhaken", "1"))
        self.assertIn("ABGEHAKT: Vortrag üben", self.sag("2026-12-28T09:00", "abhaken", "2"))
        self.assertEqual(self.json("arbeit_stand.json")["erledigt"], {"vortrag": 1})

    def test_ende_fasst_zusammen_und_legt_das_gespraech_ab(self):
        self.grundlage_sitzt("pilze")
        self.sag("2026-12-28T09:15", "karten", "pilze")
        self.sag("2026-12-28T09:20", "bewerten", "1-2=gut")
        text = self.sag("2026-12-28T09:30", "ende")
        self.assertIn("GESPRÄCH: 30 Minuten, sitzt: Hausfäulepilze, 2 Karten, 2 gewusst.", text)
        self.assertIn("Beim nächsten Mal: Eingangstest Computerbasierte Planung", text)
        buch = anruf.lesen(self.lernen)
        self.assertIsNone(buch["gespraech"])
        self.assertEqual(buch["tage"]["2026-12-28"]["karten"], 2)
        self.assertFalse(schleifen.abfrage_gelaufen(self.json("schleifen.json"), zeit("2026-12-28T09:30").date(), "12:30"))


class TestUnterlagen(Anruf):
    def test_bilder_und_textstellen_mit_thema_und_pfad(self):
        treffer = [{"quelle": "Folien S. 3", "datei": "lernen/hs/seiten/3.jpg", "titel": "Würfelbruch", "auszug": "reißt in Würfel", "bild": True}]
        self.sag("2026-12-28T09:00", "thema", "pilze")
        with mock.patch.object(unterricht.seiten, "laden", return_value=[{"art": "seite"}, {"art": "foto"}]), \
                mock.patch.object(unterricht.seiten, "suchen", return_value=treffer) as suchen:
            text = self.sag("2026-12-28T09:01", "bild", "Würfelbruch")
            self.assertIn(f"1. {self.lernen.parent}/lernen/hs/seiten/3.jpg\n   Würfelbruch [Folien S. 3] reißt in Würfel", text)
            self.assertEqual(suchen.call_args.args[1:4], ("Würfelbruch", 3, True))
            self.assertIn("[Folien S. 3] Würfelbruch", self.sag("2026-12-28T09:02", "suche", "Würfelbruch"))
            self.assertEqual(suchen.call_args.args[0], [{"art": "seite"}])  # Fotos nur bei Bildern
            text = self.sag("2026-12-28T09:03", "thema", "pilze")  # je Begriff eine Suche, dasselbe Bild nur einmal
            self.assertEqual(text.count("seiten/3.jpg | Würfelbruch [Folien S. 3]"), 1)

    def test_kein_treffer_sagt_was_stattdessen_geht(self):
        with mock.patch.object(unterricht.seiten, "suchen", return_value=[]):
            self.assertIn("Zeichne ein Schema", self.sag("2026-12-28T09:01", "bild", "Einhorn"))
            self.assertIn("allgemeinem Wissen", self.sag("2026-12-28T09:01", "suche", "Einhorn"))
        self.assertIn("Wonach", self.sag("2026-12-28T09:01", "bild"))

    def test_stellen_einzeln_aufgeloest(self):
        g = unterricht.Gespraech(self.lernen, zeit("2026-12-28T09:00"), melden=self.melden, entwuerfe=lambda: [])
        self.assertEqual(g.stellen("hs", "pilze"), frozenset({"Skript S. 1", "Skript S. 2"}))


class TestAufruf(unittest.TestCase):
    def test_hilfe_und_unbekannter_befehl(self):
        for argv, code, erwartet in ((["hilfe"], 0, "  start "), (["tanzen"], 1, "gibt es nicht")):
            aus = io.StringIO()
            with contextlib.redirect_stdout(aus):
                self.assertEqual(unterricht.main(argv), code)
            self.assertIn(erwartet, aus.getvalue())
            self.assertIn("bewerten 1=gut", aus.getvalue())

    def test_jeder_befehl_steht_in_der_hilfe_und_ist_gebaut(self):
        for befehl, methode in unterricht.BEFEHLE.items():
            self.assertRegex(unterricht.__doc__, rf"(?m)^  (?:\S+ \| |\S+ \S+ \| )?{befehl}\b|\| {befehl}\b")
            self.assertTrue(callable(getattr(unterricht.Gespraech, methode)))

    def test_noten(self):
        self.assertEqual(unterricht.noten(["1=gut,", "2-4=nochmal"]), {1: 3, 2: 1, 3: 1, 4: 1})
        with self.assertRaises(unterricht.Rueckfrage):
            unterricht.noten([])
