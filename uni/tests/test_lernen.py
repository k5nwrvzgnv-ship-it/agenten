"""Ablauf von uni-lernen über mehrere Läufe: Schleifen, Klick-Routing, Sitzungen, stilles Abschließen, Probe.

Nichts geht nach außen: Meldungen landen in self.gemeldet (meldungen.melden ist zusätzlich gesperrt), Kalender und
Entwürfe sind Attrappen, Aufträge werden nicht in shared/auftraege/ angelegt."""

import json
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path
from unittest import mock
from zoneinfo import ZoneInfo

import gespraeche
import lernen
import lernplan
import schleifen
from tests.test_grundlagen import text as grundlage
from tests.test_lernmodell import anlegen

Z = ZoneInfo("Europe/Berlin")

WOCHE = {"quelle": "Vorgabe", "morgen": "07:30", "abend": "20:30",
         "abfrage": {"zeiten": ["12:30", "18:00"], "minuten": 15, "bis": "22:00", "module": ["hs", "cp"]},
         "lernfenster": {k: [["09:00", "11:30"], ["14:00", "16:30"]] for k in ("mo", "di", "mi", "do", "fr")}
         | {"sa": [["10:00", "12:00"]], "so": []},
         "puffer": 0.2, "max_bloecke": 3, "pause_minuten": 10}
PRUEFUNGEN = {"module": {
    "hs": {"name": "Holzschutz", "kurz": "Holzschutz", "dabei": True, "pruefungen": [
        {"id": "hs-m", "art": "mündliche Prüfung", "beginn": "2027-01-28T11:00"}]},
    "cp": {"name": "Computerbasierte Planung", "kurz": "CP", "dabei": True, "pruefungen": [
        {"id": "cp-v", "art": "Vortrag", "beginn": "2027-01-27T08:00"}]}}}
ARBEIT = {"posten": [
    {"id": "et-hs", "modul": "hs", "art": "eingangstest", "titel": "Eingangstest", "minuten": 30,
     "frueheste": "2026-12-28"},
    {"id": "et-cp", "modul": "cp", "art": "eingangstest", "titel": "Eingangstest", "minuten": 30,
     "frueheste": "2026-12-28"},
    {"id": "vortrag", "modul": "cp", "art": "vortrag", "titel": "Vortrag üben", "minuten": 20, "anzahl": 3,
     "frist": "2027-01-25", "pruefung": "cp-v"}]}
ENTSCHEIDUNGEN = {"entscheidungen": [
    {"id": "ziel", "art": "frage", "frage": "Ab welcher Trefferquote trittst du an? Vorschlag: 70 %.",
     "knoepfe": ["70 % passt", "60 %"], "frist": "2027-01-18", "zeigen_ab": "2026-12-28", "status": "offen",
     "gezeigt": [], "wirkung": {"modul": None, "feld": "schwelle", "werte": {"70 % passt": 0.7, "60 %": 0.6}}}]}
MUENDLICH = {"fragen": [{"id": "pilze-m1", "thema": "pilze", "frage": "Wie erkennst du Hausschwamm?",
                         "musterantwort": "An Strängen und Geruch.", "quellen": ["Folie 2"],
                         "bewertung": {"rubrik": ["r1"], "erfuellt": "Stränge, Geruch"}}]}


def zeit(text: str) -> datetime:
    return datetime.fromisoformat(text).replace(tzinfo=Z)


class Ablage(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.lernen = Path(self._tmp.name) / "lernen"
        for name, karten, themen in (("hs", [("p1", "pilze"), ("p2", "pilze"), ("g1", "gk")], {"pilze": 5, "gk": 4}),
                                     ("cp", [("s1", "stueck"), ("s2", "stueck")], {"stueck": 5})):
            (self.lernen / name).mkdir(parents=True)
            anlegen(self.lernen / name, karten, themen)
        (self.lernen / "hs" / "muendlich.json").write_text(json.dumps(MUENDLICH))
        (self.lernen / "hs" / "rubrik.json").write_text(json.dumps({"punkte": [{"id": "r1", "titel": "Erkennen"}]}))
        for name, daten in (("woche", WOCHE), ("pruefungen", PRUEFUNGEN), ("arbeit", ARBEIT),
                            ("entscheidungen", ENTSCHEIDUNGEN)):
            (self.lernen / f"{name}.json").write_text(json.dumps(daten, ensure_ascii=False))
        self.gemeldet, self.belegt_wert, self.entwuerfe = [], False, []
        sperre = mock.patch.object(lernen.meldungen, "melden", side_effect=AssertionError("echte Meldung"))
        sperre.start()
        self.addCleanup(sperre.stop)

    def melden(self, agent, text, dateien=None, knoepfe=None, dienst=None, gespraech=False):
        self.assertEqual(agent, "uni")
        self.assertEqual(dienst, "uni-lernen" if knoepfe else None)
        self.gemeldet.append({"id": f"m{len(self.gemeldet) + 1}", "text": text, "dateien": dateien or [],
                              "knoepfe": knoepfe or [], "gespraech": gespraech})
        return self.gemeldet[-1]["id"]

    def lauf(self, jetzt: str) -> lernen.Lauf:
        return lernen.Lauf(self.lernen, zeit(jetzt), belegt=lambda j: self.belegt_wert, termine=lambda a, b: [],
                           melden=self.melden, entwuerfe=lambda: self.entwuerfe)

    def schritt(self, jetzt: str) -> list[dict]:
        vorher = len(self.gemeldet)
        lauf = self.lauf(jetzt)
        lauf.zeitschritt()
        lauf.speichern()
        return self.gemeldet[vorher:]

    def klick(self, jetzt: str, text: str, meldung: str | None = None) -> tuple[str, list[dict]]:
        vorher = len(self.gemeldet)
        lauf = self.lauf(jetzt)
        zeile = lauf.klick({"id": "a1", "meldung": meldung or self.gemeldet[-1]["id"], "text": text})
        lauf.speichern()
        return zeile, self.gemeldet[vorher:]

    def json(self, name: str):
        return json.loads((self.lernen / name).read_text())


class TestMorgen(Ablage):
    def test_einmal_mit_plan_kalenderdatei_und_entscheidung(self):
        neu = self.schritt("2026-12-28T07:30")
        self.assertEqual(len(neu), 2)
        plan, entscheidung = neu
        self.assertIn("Dein Plan für heute: 3 Blöcke, 80 Minuten.", plan["text"])
        self.assertIn("Erledigt: gestern keine Karte bewertet.", plan["text"])
        self.assertIn("Wartet auf dich: 1 Entscheidung", plan["text"])
        self.assertIn("Als Nächstes: um 9 Uhr Eingangstest CP.", plan["text"])
        # Vortrag hat die frühere Frist, kommt aber erst nach dem Eingangstest seines Moduls
        self.assertEqual(plan["knoepfe"], [["Starten: Eingangstest CP"], ["Erledigt: Vortrag üben CP"],
                                           ["Starten: Eingangstest Holzschutz"], ["Plan ändern"]])
        ics = [Path(d) for d in plan["dateien"] if str(d).endswith(".ics")]
        self.assertEqual(len(ics), 1)
        self.assertEqual(ics[0].read_text().count("BEGIN:VEVENT"), 3)
        self.assertIn("Trefferquote", entscheidung["text"])
        self.assertEqual(entscheidung["knoepfe"], [["70 % passt", "60 %"]])
        zuordnung = self.json("meldungen.json")["meldungen"]
        self.assertEqual(zuordnung[plan["id"]]["art"], "plan")
        self.assertEqual(zuordnung[entscheidung["id"]]["daten"], {"id": "ziel"})
        self.assertEqual(self.json("entscheidungen.json")["entscheidungen"][0]["gezeigt"], ["2026-12-28"])
        self.assertTrue(schleifen.gelaufen(self.json("schleifen.json"), date(2026, 12, 28), "morgen"))
        self.assertEqual(self.schritt("2026-12-28T07:45"), [])  # nur einmal am Tag
        self.assertEqual(self.schritt("2026-12-29T07:30")[1:], [])  # Entscheidung kommt nicht noch einmal

    def test_vor_der_uhrzeit_nichts(self):
        self.assertEqual(self.schritt("2026-12-28T07:00"), [])


class TestJansWoche(Ablage):
    def setUp(self):
        super().setUp()
        woche = {**WOCHE, "quelle": "Jan 27.12.2026", "morgen": "08:00", "feiertage": "BB",
                 "abfrage": {**WOCHE["abfrage"], "zeiten": ["10:00", "14:30"], "bis": "15:00",
                             "tage": ["di", "mi", "do", "fr"]},
                 "lernfenster": {"mo": [], "di": [["10:00", "15:00"]], "mi": [["10:00", "15:00"]],
                                 "do": [["10:00", "15:00"]], "fr": [["10:00", "15:00"]], "sa": [], "so": []}}
        (self.lernen / "woche.json").write_text(json.dumps(woche))

    def test_montag_nur_die_entscheidung(self):
        neu = self.schritt("2026-12-28T08:00")
        self.assertEqual(len(neu), 1)
        self.assertIn("Trefferquote", neu[0]["text"])
        self.assertTrue(schleifen.gelaufen(self.json("schleifen.json"), date(2026, 12, 28), "morgen"))
        self.assertEqual(self.schritt("2026-12-28T10:00"), [])  # Montag keine Abfrage

    def test_montag_ohne_entscheidung_still(self):
        stand = self.json("entscheidungen.json")
        stand["entscheidungen"][0]["status"] = "beantwortet"
        (self.lernen / "entscheidungen.json").write_text(json.dumps(stand))
        self.assertEqual(self.schritt("2026-12-28T08:00"), [])

    def test_dienstag_plan_und_abfrage_um_10(self):
        self.schritt("2026-12-28T08:00")
        neu = self.schritt("2026-12-29T08:00")
        self.assertIn("Dein Plan für heute", neu[0]["text"])
        self.assertIn("Karten kommen um 10 Uhr und 14:30 Uhr", neu[0]["text"])
        bloecke = self.json("plaene/2026-12-29.json")["bloecke"]
        self.assertTrue(bloecke)
        for b in bloecke:
            self.assertGreaterEqual(b["beginn"], "2026-12-29T10:15")
            self.assertLessEqual(b["ende"], "2026-12-29T15:00")
        neu = self.schritt("2026-12-29T10:00")
        self.assertTrue(any(m["text"].startswith("Abfrage:") for m in neu))

    def test_feiertag_kein_block_keine_abfrage(self):
        lauf = self.lauf("2027-01-01T08:00")
        self.assertIn(date(2027, 1, 1), lauf.woche.frei)  # Neujahr aus agentkit (ferien.json, Brandenburg)
        stand = self.json("entscheidungen.json")
        stand["entscheidungen"][0]["status"] = "beantwortet"
        (self.lernen / "entscheidungen.json").write_text(json.dumps(stand))
        self.assertEqual(self.schritt("2027-01-01T08:00"), [])
        self.assertEqual(self.schritt("2027-01-01T10:00"), [])
        self.assertEqual(self.json("plaene/2027-01-01.json")["bloecke"], [])

    def test_vor_der_pruefung_auch_am_freien_tag(self):
        stand = self.json("entscheidungen.json")
        stand["entscheidungen"][0]["status"] = "beantwortet"
        (self.lernen / "entscheidungen.json").write_text(json.dumps(stand))
        neu = self.schritt("2027-01-03T08:00")  # Sonntag, nichts steht an: kein Plan
        self.assertFalse(any("kein Lerntag" in m["text"] for m in neu))
        daten = json.loads(json.dumps(PRUEFUNGEN))
        daten["module"]["hs"]["pruefungen"][0]["beginn"] = "2027-01-11T11:00"
        (self.lernen / "pruefungen.json").write_text(json.dumps(daten))
        neu = self.schritt("2027-01-10T08:00")  # Sonntag vor der Prüfung am Montag
        plan = next(m for m in neu if "kein Lerntag" in m["text"])
        self.assertIn("Als Nächstes: Morgen um 11 Uhr ist mündliche Prüfung Holzschutz.", plan["text"])

    def test_karten_an_freien_tagen_erst_nach_jans_ja(self):
        woche = self.json("woche.json")
        woche["abfrage"]["freie_tage"] = {"zeiten": ["18:00"], "bis": "20:15"}
        (self.lernen / "woche.json").write_text(json.dumps(woche))
        frage = {"id": "freie-tage", "art": "frage", "frage": "Auch am Wochenende Karten?", "knoepfe": ["Ja", "Nein"],
                 "zeigen_ab": "2026-12-28", "status": "offen", "gezeigt": [],
                 "wirkung": {"modul": None, "feld": "freie_tage", "werte": {"Ja": True, "Nein": False}}}
        (self.lernen / "entscheidungen.json").write_text(json.dumps({"entscheidungen": [frage]}))
        neu = self.schritt("2026-12-28T08:00")  # Montag
        self.assertEqual(self.lauf("2026-12-28T18:00").aktueller_slot(), None)
        self.klick("2026-12-28T08:05", "Ja", meldung=neu[0]["id"])
        self.assertEqual(self.lauf("2026-12-28T17:59").aktueller_slot(), None)
        self.assertTrue(any(m["text"].startswith("Abfrage:") for m in self.schritt("2026-12-28T18:00")))
        self.assertEqual(self.lauf("2026-12-28T20:15").aktueller_slot(), None)
        self.assertEqual(self.lauf("2026-12-29T10:00").aktueller_slot(), "10:00")  # Lerntage wie bisher
        self.assertEqual(self.lauf("2026-12-29T18:00").aktueller_slot(), None)
        abend = self.schritt("2026-12-28T20:30")[0]["text"]
        self.assertIn("Ohne Ausfall: 1 Tag am Stück.", abend)

    def test_probe_am_montag_zeigt_dienstag(self):
        lauf = self.lauf("2026-12-28T08:00")
        lauf.probe("morgen")
        self.assertIn("Dein Plan für morgen", self.gemeldet[0]["text"])


class TestKonflikte(Ablage):
    def setUp(self):
        super().setUp()
        daten = json.loads(json.dumps(PRUEFUNGEN))
        daten["sommersemester"] = {"anmeldung_bis": "2027-05-17"}
        (self.lernen / "pruefungen.json").write_text(json.dumps(daten))
        arbeit = json.loads(json.dumps(ARBEIT))
        arbeit["posten"] += [
            {"id": "lernen-hs", "modul": "hs", "art": "lernen", "titel": "Lernen", "minuten": 90, "anzahl": 40,
             "frist": "2027-01-08"},
            {"id": "fp1", "modul": "fp1", "art": "schreiben", "titel": "Schreiben", "minuten": 90, "anzahl": 40,
             "frist": "2027-01-08"}]
        (self.lernen / "arbeit.json").write_text(json.dumps(arbeit))
        stand = self.json("entscheidungen.json")
        stand["entscheidungen"][0]["status"] = "beantwortet"
        (self.lernen / "entscheidungen.json").write_text(json.dumps(stand))

    def konflikte(self):
        return {e["posten"]: e for e in self.json("entscheidungen.json")["entscheidungen"] if e["art"] == "konflikt"}

    def test_erst_messen_dann_vorlegen_und_ins_sommersemester(self):
        self.schritt("2026-12-28T07:30")
        self.assertEqual(set(self.konflikte()), {"fp1"})  # Holzschutz: Eingangstest fehlt noch
        self.assertEqual(self.konflikte()["fp1"]["knoepfe"], [lernplan.NACH_FRIST, lernplan.WEGLASSEN])
        abend = self.schritt("2026-12-28T20:30")[0]["text"]
        self.assertIn("„Lernen Holzschutz“ passt nicht mehr vor den 08.01.", abend)  # zugeklappt im Abend
        stand = self.json("arbeit_stand.json")
        stand["erledigt"]["et-hs"] = 1
        (self.lernen / "arbeit_stand.json").write_text(json.dumps(stand))
        neu = self.schritt("2026-12-29T07:30")
        self.assertIn("lernen-hs", self.konflikte())
        e = next(m for m in neu if "Lernen Holzschutz" in m["text"] and m["text"].startswith("Entscheidung"))
        self.assertEqual(e["knoepfe"], [[lernplan.SOMMER, lernplan.ANTRETEN_PASST, lernplan.MORGEN_NOCHMAL]])
        self.assertIn("spätestens bis Donnerstag, 21.01.", e["text"])
        zeile, antwort = self.klick("2026-12-29T08:00", lernplan.SOMMER, meldung=e["id"])
        text = antwort[0]["text"]
        self.assertIn("Holzschutz ist aus dem Plan. Der Freiversuch für das Modul geht verloren (RSPO § 16 Abs. 8).",
                      text)
        self.assertIn("Melde dich selbst in emma ab, spätestens bis Donnerstag, 21.01.", text)
        self.assertIn("neu an, bis 17.05.2027.", text)
        lauf = self.lauf("2026-12-29T09:00")
        self.assertFalse(lauf.dabei("hs"))
        offene = lernplan.einheiten(lauf.arbeit["posten"], lauf.stand, lauf.posten_aktiv, lauf.pruefungen)
        self.assertNotIn("hs", {x.modul for x in offene})
        self.assertNotIn("hs", lauf.abfragemodule())

    def test_kurz_vor_der_abmeldefrist_auch_ohne_eingangstest(self):
        self.schritt("2027-01-12T07:30")  # Abmeldefrist Holzschutz 21.01.: 9 Tage
        self.assertIn("lernen-hs", self.konflikte())

    def test_nach_der_abmeldefrist_keine_entscheidung_mehr(self):
        (self.lernen / "arbeit_stand.json").write_text(json.dumps({"erledigt": {"et-hs": 1, "et-cp": 1},
                                                                   "weggelassen": ["fp1"]}))
        arbeit = self.json("arbeit.json")
        next(p for p in arbeit["posten"] if p["id"] == "lernen-hs")["frist"] = "2027-01-27"
        (self.lernen / "arbeit.json").write_text(json.dumps(arbeit))
        neu = self.schritt("2027-01-22T07:30")
        self.assertFalse(any(m["text"].startswith("Entscheidung") for m in neu))  # es gäbe nur noch einen Knopf
        self.assertIn("„Lernen Holzschutz“ passt nicht mehr vor den 27.01.", self.schritt("2027-01-22T20:30")[0]["text"])

    def test_entscheidungstag_geht_vor_konflikt(self):
        (self.lernen / "arbeit_stand.json").write_text(json.dumps({"erledigt": {"et-hs": 1, "et-cp": 1}}))
        neu = self.schritt("2027-01-18T07:30")  # Montag: Konflikte Holzschutz und FP1 sind älter
        self.assertTrue({"lernen-hs", "fp1"} <= set(self.konflikte()))
        fragen = [m["text"].splitlines()[0] for m in neu[1:]]
        self.assertEqual(fragen, ["Entscheidung heute: Trittst du in Computerbasierte Planung an? Vortrag Mittwoch, "
                                  "27.01., 8 Uhr."])
        neu = self.schritt("2027-01-19T07:30")
        self.assertIn("Mündliche Prüfung Donnerstag, 28.01., 11 Uhr.", neu[1]["text"])

    def test_alter_knopf_nach_der_frist(self):
        (self.lernen / "arbeit_stand.json").write_text(json.dumps({"weggelassen": ["fp1"]}))  # sonst käme FP1 zuerst
        self.schritt("2027-01-12T07:30")
        e = next(m for m in self.gemeldet if m["text"].startswith("Entscheidung: „Lernen Holzschutz“"))
        zeile, antwort = self.klick("2027-01-25T08:00", lernplan.SOMMER, meldung=e["id"])
        self.assertIn("Die Abmeldefrist war am 21.01. Abmelden geht nicht mehr.", antwort[0]["text"])
        self.assertEqual(self.konflikte()["lernen-hs"]["antwort"], lernplan.ANTRETEN_PASST)
        self.assertTrue(self.lauf("2027-01-25T09:00").dabei("hs"))


class TestNachDerPruefung(Ablage):
    def test_posten_einer_vergangenen_pruefung_fallen_weg(self):
        vortrag = next(p for p in self.lauf("2027-01-27T07:30").arbeit["posten"] if p["id"] == "vortrag")
        test = next(p for p in self.lauf("2027-01-27T07:30").arbeit["posten"] if p["id"] == "et-cp")
        self.assertTrue(self.lauf("2027-01-27T07:30").posten_aktiv(vortrag))
        self.assertFalse(self.lauf("2027-01-27T20:30").posten_aktiv(vortrag, date(2027, 1, 28)))  # Plan für morgen
        self.assertFalse(self.lauf("2027-01-28T07:30").posten_aktiv(test))  # einzige Prüfung des Moduls vorbei
        self.schritt("2027-01-28T07:30")
        self.assertNotIn("vortrag", {b["posten"] for b in self.json("plaene/2027-01-28.json")["bloecke"]})

    def test_waehrend_der_pruefung_keine_karten(self):
        daten = json.loads(json.dumps(PRUEFUNGEN))
        daten["module"]["cp"]["pruefungen"][0].update(beginn="2027-01-27T12:00", ende="2027-01-27T14:00")
        (self.lernen / "pruefungen.json").write_text(json.dumps(daten))
        self.schritt("2027-01-27T07:30")
        self.assertEqual(self.schritt("2027-01-27T12:30"), [])
        self.assertTrue(any(m["text"].startswith("Abfrage:") for m in self.schritt("2027-01-27T14:00")))


class TestProben(Ablage):
    def test_ergebnis_nach_dem_block_und_am_entscheidungstag(self):
        arbeit = json.loads(json.dumps(ARBEIT))
        arbeit["posten"] += [{"id": "klausur", "modul": "cp", "art": "probeklausur", "titel": "Probeklausur",
                              "minuten": 60, "frist": "2027-01-15", "ergebnis": "prozent"}]
        (self.lernen / "arbeit.json").write_text(json.dumps(arbeit))
        (self.lernen / "arbeit_stand.json").write_text(json.dumps({"erledigt": {"et-hs": 1, "et-cp": 1, "vortrag": 3}}))
        stand = self.json("entscheidungen.json")
        stand["entscheidungen"][0]["status"] = "beantwortet"
        (self.lernen / "entscheidungen.json").write_text(json.dumps(stand))
        plan = self.schritt("2027-01-12T07:30")[0]
        _, neu = self.klick("2027-01-12T11:00", "Erledigt: Probeklausur CP", meldung=plan["id"])
        self.assertIn("Probeklausur: Wie viel Prozent der Punkte hattest du?", neu[1]["text"])
        self.assertEqual([len(z) for z in neu[1]["knoepfe"]], [2, 2, 1])
        _, antwort = self.klick("2027-01-12T11:01", "60 bis 70 %")
        self.assertIn("Eingetragen: „60 bis 70 %“.", antwort[0]["text"])
        e = next(m for m in self.schritt("2027-01-18T07:30") if m["text"].startswith("Entscheidung heute"))
        self.assertIn("Probeklausur am 12.01.: 60 bis 70 %. Das liegt unter deinem Ziel von 70 %.", e["text"])

    def test_zwei_gleiche_bloecke_haben_zwei_knoepfe(self):
        arbeit = {"posten": [{"id": "lernen", "modul": "hs", "art": "lernen", "titel": "Lernen", "minuten": 60,
                              "anzahl": 4, "frist": "2027-01-20", "am_tag": 2}]}
        (self.lernen / "arbeit.json").write_text(json.dumps(arbeit))
        plan = self.schritt("2026-12-28T07:30")[0]
        self.assertEqual(plan["knoepfe"][:-1], [["Erledigt: Lernen Holzschutz"], ["Erledigt: Lernen Holzschutz (2. Mal)"]])
        self.klick("2026-12-28T12:00", "Erledigt: Lernen Holzschutz (2. Mal)", meldung=plan["id"])
        self.assertEqual([b["status"] for b in self.json("plaene/2026-12-28.json")["bloecke"]], ["offen", "erledigt"])

    def test_am_wochenende_nur_fragen_mit_abmeldefrist(self):
        self.assertFalse(any("Trefferquote" in m["text"] for m in self.schritt("2027-01-02T07:30")))  # Samstag
        self.assertTrue(any("Trefferquote" in m["text"] for m in self.schritt("2027-01-04T07:30")))


class TestLernblock(Ablage):
    def test_thema_aus_dem_eingangstest_und_blatt(self):
        (self.lernen / "hs" / "pruefungsplan.json").write_text(json.dumps({"themen": [
            {"id": "pilze", "titel": "Hausfäulepilze bestimmen", "score": 5},
            {"id": "gk", "titel": "Gebrauchsklassen und Holzartenwahl", "score": 4}]}))
        blaetter = self.lernen / "hs" / "blaetter"
        blaetter.mkdir()
        (blaetter / "HS Thema - Gebrauchsklassen und Holzartenwahl.pdf").write_bytes(b"%PDF")
        arbeit = json.loads(json.dumps(ARBEIT))
        arbeit["posten"].append({"id": "lernen-hs", "modul": "hs", "art": "lernen", "titel": "Lernen", "minuten": 90,
                                 "anzahl": 10, "frist": "2027-01-26"})
        (self.lernen / "arbeit.json").write_text(json.dumps(arbeit))
        (self.lernen / "arbeit_stand.json").write_text(json.dumps({"erledigt": {"et-hs": 1, "et-cp": 1}}))
        test = self.lernen / "hs" / "eingangstest"
        test.mkdir()
        (test / "2026-12-27.json").write_text(json.dumps({"themen": [
            {"id": "pilze", "quote": 0.8, "score": 5}, {"id": "gk", "quote": 0.2, "score": 4}]}))
        plan = self.schritt("2026-12-28T07:30")[0]
        block = next(b for b in self.json("plaene/2026-12-28.json")["bloecke"] if b["posten"] == "lernen-hs")
        self.assertEqual(block["thema"], "Gebrauchsklassen und Holzartenwahl")  # schwächstes Thema zuerst
        self.assertEqual(block["link"], "https://uni.meldro.de/modul/hs")
        self.assertTrue(block["blatt"].endswith("HS Thema - Gebrauchsklassen und Holzartenwahl.pdf"))
        self.assertIn("Lernen: „Gebrauchsklassen und Holzartenwahl“ (1 von 10), 90 Minuten · Blatt im Anhang",
                      plan["text"])
        self.assertTrue(any(str(d).endswith("Holzartenwahl.pdf") for d in plan["dateien"]))
        self.assertIn(["Erledigt: Lernen Holzschutz"], plan["knoepfe"])


class TestAbfrageUndRouting(Ablage):
    def test_slot_nur_ohne_termin_und_einmal(self):
        self.schritt("2026-12-28T07:30")
        self.belegt_wert = True
        self.assertEqual(self.schritt("2026-12-28T12:30"), [])
        self.belegt_wert = False
        neu = self.schritt("2026-12-28T12:45")
        self.assertEqual(len(neu), 1)
        self.assertIn("Abfrage: 5 Karten aus 2 Modulen", neu[0]["text"])
        self.assertIn("Computerbasierte Planung", neu[0]["text"])  # Kartenkopf nennt das Modul
        self.assertEqual(self.schritt("2026-12-28T13:00"), [])
        self.assertEqual(self.json("schleifen.json")["tage"]["2026-12-28"]["abfrage"], ["12:30"])

    def test_nur_die_letzte_abfrage_meldung_zaehlt(self):
        self.schritt("2026-12-28T07:30")
        plan = self.gemeldet[0]["id"]
        erste = self.schritt("2026-12-28T12:30")[0]["id"]
        zeile, neu = self.klick("2026-12-28T12:31", "Antwort zeigen")
        self.assertEqual(zeile, "Abfrage weiter")
        zeile, neu = self.klick("2026-12-28T12:31", "Gut", meldung=erste)
        self.assertTrue(zeile.startswith("ignoriert"))
        self.assertEqual(neu, [])
        zeile, _ = self.klick("2026-12-28T12:31", "Gut")
        self.assertEqual(zeile, "Abfrage weiter")
        zeile, _ = self.klick("2026-12-28T12:32", "Erledigt: Vortrag üben CP", meldung=plan)  # Plan parallel
        self.assertEqual(zeile, "Block erledigt")
        self.assertEqual(self.json("arbeit_stand.json")["erledigt"], {"vortrag": 1})
        self.assertTrue(self.klick("2026-12-28T12:32", "Gut", meldung="unbekannt")[0].startswith("ignoriert"))

    def test_abfrage_bis_zum_ende_mit_bilanz(self):
        self.schritt("2026-12-28T07:30")
        self.schritt("2026-12-28T12:30")
        for _ in range(5):
            self.klick("2026-12-28T12:31", "Antwort zeigen")
            zeile, neu = self.klick("2026-12-28T12:31", "Leicht")
        self.assertEqual(zeile, "Abfrage fertig")
        self.assertIn("Abfrage fertig: 5 von 5 gewusst.", neu[0]["text"])
        self.assertIn("Als Nächstes: Karten um 18 Uhr.", neu[0]["text"])
        self.assertIn("Wartet auf dich: 3 Blöcke von heute und 1 Entscheidung.", neu[0]["text"])
        self.assertIsNone(self.json("sitzung.json")["aktiv"])
        verlauf = (self.lernen / "cp" / "verlauf.jsonl").read_text().splitlines()
        self.assertEqual(len(verlauf), 2)


class TestErstMessen(Ablage):
    def test_karten_erst_nach_dem_eingangstest(self):
        arbeit = json.loads(json.dumps(ARBEIT))
        for p in arbeit["posten"][:2]:
            p["vorrang_bis"] = "2027-01-04"
        (self.lernen / "arbeit.json").write_text(json.dumps(arbeit))
        plan = self.schritt("2026-12-28T07:30")[0]
        self.assertIn("Zu einem Modul kommen die Karten erst nach seinem Eingangstest.", plan["text"])
        self.assertEqual(self.schritt("2026-12-28T12:30"), [])  # beide Tests offen: keine Karten, Lauf vermerkt
        self.assertTrue(schleifen.abfrage_gelaufen(self.json("schleifen.json"), date(2026, 12, 28), "12:30"))
        (self.lernen / "arbeit_stand.json").write_text(json.dumps({"erledigt": {"et-hs": 1}}))
        self.assertEqual(self.lauf("2026-12-28T18:00").abfragemodule(), ["hs"])
        self.assertEqual(self.lauf("2027-01-05T12:30").abfragemodule(), ["hs", "cp"])  # Vorrang vorbei
        lauf = self.lauf("2026-12-28T18:00")
        lauf.probe("abfrage")
        self.assertIn("Karte 1/", self.gemeldet[-1]["text"])  # die Probe zeigt trotzdem Karten


class TestPlanAendern(Ablage):
    def setUp(self):
        super().setUp()
        arbeit = {"posten": [{"id": f"lernen-{m}", "modul": m, "art": "lernen", "titel": "Lernen", "minuten": 60,
                               "anzahl": 5, "frist": f} for m, f in (("hs", "2027-01-20"), ("cp", "2027-01-25"))]}
        (self.lernen / "arbeit.json").write_text(json.dumps(arbeit))

    def aendern(self, jetzt: str, plan: dict, wahl: str) -> dict:
        self.assertEqual(plan["knoepfe"][-1], ["Plan ändern"])
        self.klick(jetzt, "Plan ändern", meldung=plan["id"])
        self.assertIn(["Zuerst Holzschutz", "Zuerst CP"], self.gemeldet[-1]["knoepfe"])
        self.klick(jetzt, wahl)
        return self.gemeldet[-1]

    def test_weniger_nur_karten_und_zurueck(self):
        plan = self.schritt("2026-12-29T07:30")[0]
        self.assertIn("2 Blöcke", plan["text"])
        neu = self.aendern("2026-12-29T07:40", plan, "Nur ein Block")
        self.assertIn("Dein Plan für heute: 1 Block, 60 Minuten.", neu["text"])
        neu = self.aendern("2026-12-29T07:41", neu, "Nur Karten")
        self.assertIn("kein Lernblock geplant", neu["text"])
        self.assertEqual(self.json("tageswunsch.json"), {"2026-12-29": {"bloecke": 0}})
        self.klick("2026-12-29T07:42", "Plan ändern", meldung=plan["id"])
        self.klick("2026-12-29T07:42", "Wie geplant")
        self.assertIn("2 Blöcke", self.gemeldet[-1]["text"])

    def test_modul_zuerst_und_abends_fuer_morgen(self):
        self.schritt("2026-12-29T07:30")
        abend = next(m for m in self.schritt("2026-12-29T20:30") if m["text"].startswith("Rückblick"))
        neu = self.aendern("2026-12-29T20:40", abend, "Zuerst CP")
        self.assertIn("Als Nächstes: um 9 Uhr Lernen CP.", neu["text"])
        self.assertIn("um 9 Uhr Lernen CP.", self.schritt("2026-12-30T07:30")[0]["text"])  # gilt auch am Morgen
        self.assertIn("um 9 Uhr Lernen Holzschutz.", self.schritt("2026-12-31T07:30")[0]["text"])  # nur dieser Tag

    def test_ganz_frei(self):
        plan = self.schritt("2026-12-29T07:30")[0]
        neu = self.aendern("2026-12-29T07:40", plan, "Ganz frei")
        self.assertIn("Heute ist kein Lerntag.", neu["text"])
        self.assertEqual(self.schritt("2026-12-29T12:30"), [])  # auch keine Karten
        self.assertIn("2 Blöcke", self.schritt("2026-12-30T07:30")[0]["text"])


class TestGrundlagen(Ablage):
    """Erst verstehen, dann Karten: Dienstag mit einem Lernblock je Modul, die Tests sind schon gemacht."""

    def setUp(self):
        super().setUp()
        arbeit = {"posten": [{"id": f"lernen-{m}", "modul": m, "art": "lernen", "titel": "Lernen", "minuten": 90,
                               "anzahl": 5} for m in ("hs", "cp")]}
        (self.lernen / "arbeit.json").write_text(json.dumps(arbeit))
        self.texte("hs", grundlage("pilze", vorher=["gk"], fragen=1), grundlage("gk", fragen=1))
        self.texte("cp", grundlage("stueck", fragen=1))

    def texte(self, modul: str, *texte: dict) -> None:
        (self.lernen / modul / "grundlagen.json").write_text(json.dumps({"grundlagen": list(texte)}))

    def durchlaufen(self, jetzt: str, meldung: str, ende: str = "Ja, sitzt") -> list[str]:
        """Vom ersten Schritt bis zum Ende tippen, immer auf die zuletzt gesendete Meldung."""
        zeilen = [self.klick(jetzt, "rund 4 %", meldung=meldung)[0]]
        while "Sitzt die Grundlage?" not in self.gemeldet[-1]["text"]:
            zeilen.append(self.klick(jetzt, self.gemeldet[-1]["knoepfe"][0][0])[0])
        return [*zeilen, self.klick(jetzt, ende)[0]]

    def test_lernblock_beginnt_mit_der_grundlage(self):
        plan = self.schritt("2026-12-29T07:30")[0]
        self.assertIn("beginnt mit der Grundlage", plan["text"])
        self.assertIn("Karten zu einem Thema kommen erst, wenn seine Grundlage sitzt.", plan["text"])
        self.assertIn(["Starten: Grundlage Gk"], plan["knoepfe"])  # Voraussetzung vor „Pilze“
        beginn = {b["modul"]: b["beginn"][:16] for b in self.json("plaene/2026-12-29.json")["bloecke"]}
        neu = self.schritt(beginn["hs"])
        self.assertEqual(neu[0]["text"].splitlines()[0], "Grundlage Gk, etwa 5 Minuten")
        self.assertEqual([m for m in self.schritt(beginn["hs"][:-2] + "40") if "Gk" in m["text"]], [])  # nur einmal
        zeilen = self.durchlaufen(beginn["hs"], neu[0]["id"])
        self.assertEqual((zeilen[0], zeilen[-1]), ("Grundlage gk: aufloesung", "Grundlage gk: sitzt"))
        self.assertIn("Karten zu dem Thema sind frei, die nächste Abfrage ist heute um 18 Uhr.",
                      self.gemeldet[-1]["text"])
        stand = self.json("hs/grundlagen_stand.json")["themen"]["gk"]
        self.assertEqual((stand["status"], stand["tipp"], stand["tipp_richtig"]), ("sitzt", "rund 4 %", False))
        karten = self.schritt("2026-12-29T18:00")
        self.assertIn("Abfrage: 1 Karte", karten[-1]["text"])  # nur die Karte zu gk, Pilze und CP noch gesperrt
        abend = self.schritt("2026-12-29T20:30")[-1]
        self.assertIn("Grundlage: Gk.", abend["text"])
        self.assertNotIn(["Starten: Grundlage Gk"], abend["knoepfe"])  # ist fertig

    def test_statt_leerer_abfrage_kommt_eine_grundlage(self):
        (self.lernen / "arbeit.json").write_text(json.dumps({"posten": []}))
        erste = self.schritt("2026-12-29T12:30")[-1]
        self.assertEqual(erste["text"].splitlines()[0], "Grundlage Stueck, etwa 5 Minuten")  # CP-Vortrag ist näher
        self.assertEqual(self.schritt("2026-12-29T12:45"), [])
        zweite = self.schritt("2026-12-29T18:00")[-1]
        self.assertIn("Grundlage Gk", zweite["text"])  # jetzt das andere Modul
        self.assertEqual(self.klick("2026-12-29T18:01", "Kenne ich schon", meldung=zweite["id"])[0],
                         "Grundlage gk: bekannt")
        self.assertEqual(self.lauf("2026-12-29T18:02").modul("hs").gesperrt, {"pilze"})

    def test_noch_nicht_und_weiter_am_naechsten_tag(self):
        (self.lernen / "arbeit.json").write_text(json.dumps({"posten": []}))
        self.texte("hs")
        erste = self.schritt("2026-12-29T12:30")[-1]
        self.klick("2026-12-29T12:31", "rund 10 %", meldung=erste["id"])
        mitte = self.gemeldet[-1]["id"]
        zeile, neu = self.klick("2026-12-30T09:00", "Weiter", meldung=mitte)  # keine Sitzung, die ablaufen kann
        self.assertEqual((zeile, neu[0]["text"].splitlines()[0]), ("Grundlage stueck: prinzip", "Das Prinzip"))
        self.assertEqual(self.durchlaufen("2026-12-30T09:01", erste["id"], "Noch nicht")[-1], "Grundlage stueck: offen")
        self.assertIn("bleibt offen", self.gemeldet[-1]["text"])
        self.assertIn("Grundlage Stueck", self.schritt("2026-12-31T12:30")[-1]["text"])

    def test_block_erledigt_ohne_grundlage_fragt_nach(self):
        plan = self.schritt("2026-12-29T07:30")[0]
        zeile, neu = self.klick("2026-12-29T11:00", "Erledigt: Lernen Holzschutz", meldung=plan["id"])
        self.assertEqual(zeile, "Block erledigt")
        self.assertIn("Sitzt die Grundlage zu Gk?", neu[-1]["text"])
        self.assertEqual(self.klick("2026-12-29T11:01", "Ja, sitzt")[0], "Grundlage gk: sitzt")
        morgen = self.lauf("2026-12-29T20:00").plan_bauen(date(2026, 12, 30), None)[0]
        self.assertEqual({b.modul: b.thema_id for b in morgen}["hs"], "pilze")

    def test_anderes_thema(self):
        plan = self.schritt("2026-12-29T07:30")[0]
        self.klick("2026-12-29T08:00", "Starten: Grundlage Gk", meldung=plan["id"])
        self.klick("2026-12-29T08:01", "Anderes Thema")
        self.assertEqual(self.gemeldet[-1]["knoepfe"], [["Pilze"], ["Stueck"]])  # ohne das gerade gezeigte
        zeile, neu = self.klick("2026-12-29T08:02", "Stueck")
        self.assertEqual((zeile, neu[0]["text"].splitlines()[0]), ("Thema gewählt", "Grundlage Stueck, etwa 5 Minuten"))

    def lernhilfe_an(self) -> str:
        (self.lernen / "woche.json").write_text(json.dumps({**WOCHE, "freie_antworten": True}))
        plan = self.schritt("2026-12-29T07:30")[0]
        self.klick("2026-12-29T08:00", "Starten: Grundlage Gk", meldung=plan["id"])
        self.klick("2026-12-29T08:01", "rund 4 %")
        self.klick("2026-12-29T08:01", "Weiter")  # jetzt beim Prinzip
        return self.gemeldet[-1]["id"]

    def test_frei_geschrieben_geht_an_die_lernhilfe(self):
        self.lernhilfe_an()
        zeile, neu = self.klick("2026-12-29T08:02", "Was heißt aussteifen?")
        self.assertEqual((neu, "Lernhilfe" in zeile), ([], True))
        e = gespraeche.lesen(self.lernen, "hs", "gk")[0]
        self.assertEqual((e["text"], e["schritt"], e["weg"]), ("Was heißt aussteifen?", "prinzip", "telegram"))
        self.assertEqual(len(gespraeche.wartende(self.lernen)), 1)
        self.assertEqual([m["gespraech"] for m in self.gemeldet], [False, False, True, True, True])  # Plan und Entscheidung nicht
        self.assertEqual(self.klick("2026-12-29T08:03", "weiter", meldung=self.gemeldet[-1]["id"])[0],
                         "Grundlage gk: begriffe-0")  # Knöpfe laufen ohne Lernhilfe

    def test_antwort_der_lernhilfe(self):
        self.lernhilfe_an()
        basis = {"id": "x", "text": "Was heißt aussteifen?", "schritt": "prinzip", "stand": "fertig",
                 "antwort": "Es knickt nicht aus.", "quellen": ["Skript S. 1"], "aktion": "keine"}

        def antwort(**mehr) -> list[dict]:
            vorher, lauf = len(self.gemeldet), self.lauf("2026-12-29T08:03")
            lauf.tutor_antwort("hs", "gk", {**basis, **mehr})
            lauf.speichern()
            return self.gemeldet[vorher:]

        neu = antwort()
        self.assertEqual(neu[0]["text"], "Zu „Was heißt aussteifen?“\nEs knickt nicht aus.\n\nQuelle: Skript S. 1")
        self.assertEqual(neu[0]["knoepfe"], [["Weiter"]])  # weiter, wo er war
        self.assertEqual(self.klick("2026-12-29T08:04", "Weiter")[0], "Grundlage gk: begriffe-0")
        self.assertEqual(antwort(aktion="weiter")[1]["text"].splitlines()[0], "Die Begriffe dazu (1 von 2)")
        self.assertEqual(antwort(aktion="anderes_thema")[1]["text"].splitlines()[0], "Womit fängst du an?")
        geaendert = antwort(geaendert=True, gemerkt="kürzer")
        self.assertIn("Gemerkt für alle Themen: kürzer", geaendert[0]["text"])
        self.assertEqual(geaendert[1]["text"].splitlines()[0], "Das Prinzip")
        self.assertEqual(antwort(stand="fehler", aktion=None, quellen=[])[0]["knoepfe"], [["Weiter"]])
        self.assertIn("Grundlage Gk ist fertig.", antwort(aktion="sitzt")[1]["text"])

    def test_start_aus_dem_plan_und_probe(self):
        plan = self.schritt("2026-12-29T07:30")[0]
        zeile, neu = self.klick("2026-12-29T08:00", "Starten: Grundlage Gk", meldung=plan["id"])
        self.assertEqual((zeile, neu[0]["text"].splitlines()[0]), ("Grundlage gestartet", "Grundlage Gk, etwa 5 Minuten"))
        lauf = self.lauf("2026-12-29T08:01")
        lauf.probe("grundlage")
        self.assertTrue(self.gemeldet[-1]["text"].startswith("Probe · Grundlage Gk"))
        lauf = self.lauf("2026-12-29T08:02")
        lauf.probe("abfrage")
        self.assertIn("Karte 1/3", self.gemeldet[-1]["text"])  # die Probe zeigt Karten auch ohne Grundlage


class TestEingangstest(Ablage):
    def test_teststart_parkt_abfrage_und_danach_weiter(self):
        self.schritt("2026-12-28T07:30")
        plan = self.gemeldet[0]["id"]
        self.schritt("2026-12-28T12:30")
        self.klick("2026-12-28T12:31", "Antwort zeigen")
        zeile, neu = self.klick("2026-12-28T12:32", "Starten: Eingangstest Holzschutz", meldung=plan)
        self.assertEqual(zeile, "Test gestartet")
        self.assertIn("Eingangstest Holzschutz · Frage 1/4", neu[0]["text"])
        sitzung = self.json("sitzung.json")
        self.assertEqual((sitzung["aktiv"]["art"], sitzung["geparkt"]["art"]), ("eingangstest", "abfrage"))
        self.assertEqual(self.schritt("2026-12-28T12:40"), [])  # während des Tests keine Abfrage, keine Einladung
        self.klick("2026-12-28T12:41", "Antwort zeigen")
        self.klick("2026-12-28T12:41", "Gut")
        self.klick("2026-12-28T12:42", "Antwort zeigen")
        self.klick("2026-12-28T12:42", "Nochmal")
        zeile, neu = self.klick("2026-12-28T12:43", "Test abbrechen")
        self.assertEqual(zeile, "Test beendet: abgebrochen")
        self.assertEqual(len(neu), 2)
        self.assertIn("Eingangstest Holzschutz: 1 von 2 gewusst, also 50 %.", neu[0]["text"])
        self.assertEqual(neu[0]["knoepfe"], [["Starten: Eingangstest CP"], ["Erledigt: Vortrag üben CP"]])
        self.assertIn("Weiter mit der Abfrage von vorhin.", neu[1]["text"])
        self.assertEqual(neu[1]["knoepfe"], [["Antwort zeigen", "Später"]])
        ergebnis = json.loads(next((self.lernen / "hs" / "eingangstest").glob("*.json")).read_text())
        self.assertEqual((ergebnis["beantwortet"], ergebnis["grund"]), (2, "abgebrochen"))
        self.assertEqual(self.json("arbeit_stand.json")["erledigt"]["et-hs"], 1)
        bloecke = self.json("plaene/2026-12-28.json")["bloecke"]
        self.assertEqual({b["posten"]: b["status"] for b in bloecke}["et-hs"], "erledigt")
        verlauf = [json.loads(z) for z in (self.lernen / "hs" / "verlauf.jsonl").read_text().splitlines()]
        self.assertEqual([v.get("art") for v in verlauf], ["eingangstest", "eingangstest"])
        sitzung = self.json("sitzung.json")
        self.assertEqual((sitzung["aktiv"]["art"], sitzung["geparkt"]), ("abfrage", None))

    def test_einladung_zum_geplanten_block(self):
        self.schritt("2026-12-28T07:30")
        neu = self.schritt("2026-12-28T09:00")
        self.assertEqual(len(neu), 1)
        self.assertIn("Eingangstest Computerbasierte Planung: ca. 2 Minuten, ohne Vorbereitung.", neu[0]["text"])
        self.assertEqual(self.schritt("2026-12-28T09:15"), [])  # nur einmal
        zeile, neu = self.klick("2026-12-28T09:16", "Heute nicht")
        self.assertEqual((zeile, neu), ("Test nicht gestartet", []))

    def test_liegen_gebliebener_test_wird_beendet(self):
        self.schritt("2026-12-28T07:30")
        self.klick("2026-12-28T10:00", "Starten: Eingangstest Holzschutz", meldung=self.gemeldet[0]["id"])
        self.klick("2026-12-28T10:01", "Antwort zeigen")
        self.klick("2026-12-28T10:01", "Leicht")
        neu = self.schritt("2026-12-28T11:15")
        self.assertIn("Eingangstest Holzschutz: 1 von 1 gewusst", neu[0]["text"])
        self.assertIsNone(self.json("sitzung.json")["aktiv"])


class TestEntscheidungen(Ablage):
    def test_entscheidungstag_mit_messung_und_abmelden(self):
        stand = self.json("entscheidungen.json")
        stand["entscheidungen"][0]["status"] = "beantwortet"
        (self.lernen / "entscheidungen.json").write_text(json.dumps(stand))
        neu = self.schritt("2027-01-18T07:30")  # Vortrag CP: Frist 20.01., Entscheidungstag 18.01.
        e = neu[1]
        self.assertIn("Entscheidung heute: Trittst du in Computerbasierte Planung an?", e["text"])
        self.assertIn("erst 0 Bewertungen", e["text"])
        self.assertIn("spätestens bis Mittwoch, 20.01.", e["text"])
        self.assertIn("Freiversuch verloren (RSPO § 16 Abs. 8)", e["text"])
        self.assertEqual(e["knoepfe"], [[lernplan.ANTRETEN, lernplan.ABMELDEN, lernplan.MORGEN_NOCHMAL]])
        zeile, antwort = self.klick("2027-01-18T07:40", "Abmelden")
        self.assertEqual(zeile, "Entscheidung antreten-cp-v: Abmelden")
        self.assertIn("Melde dich selbst in emma ab, spätestens bis Mittwoch, 20.01.", antwort[0]["text"])
        self.assertIn("Freiversuch", antwort[0]["text"])
        gespeichert = {x["id"]: x for x in self.json("entscheidungen.json")["entscheidungen"]}
        self.assertEqual(gespeichert["antreten-cp-v"]["antwort"], "Abmelden")
        lauf = self.lauf("2027-01-18T08:00")
        offene = lernplan.einheiten(lauf.arbeit["posten"], lauf.stand, lauf.posten_aktiv, lauf.pruefungen)
        self.assertNotIn("vortrag", {x.posten for x in offene})  # abgemeldet: wird nicht mehr geplant
        self.assertFalse(lauf.dabei("cp"))
        self.assertNotIn("cp", lauf.abfragemodule())

    def test_nach_dem_abmelden_nachfragen_ob_es_in_emma_steht(self):
        stand = self.json("entscheidungen.json")
        stand["entscheidungen"][0]["status"] = "beantwortet"
        (self.lernen / "entscheidungen.json").write_text(json.dumps(stand))
        self.schritt("2027-01-18T07:30")
        _, antwort = self.klick("2027-01-18T07:40", "Abmelden")
        self.assertIn("Morgen früh frage ich nach, ob es geklappt hat.", antwort[0]["text"])

        def nachfragen(jetzt):
            return [m for m in self.schritt(jetzt) if "abgemeldet?" in m["text"]]

        frage = nachfragen("2027-01-19T07:30")[0]
        self.assertIn("Hast du dich in emma von Computerbasierte Planung abgemeldet?", frage["text"])
        self.assertIn("zählt ein Fehlen als 5,0 (RSPO § 17 Abs. 1)", frage["text"])
        self.assertEqual(frage["knoepfe"], [[lernplan.ABGEMELDET, lernplan.MORGEN_NOCHMAL]])
        letzte = nachfragen("2027-01-20T07:30")[0]  # Tag der Frist: noch einmal, ohne Aufschub
        self.assertEqual(letzte["knoepfe"], [[lernplan.ABGEMELDET]])
        self.klick("2027-01-20T08:00", lernplan.ABGEMELDET, meldung=frage["id"])  # der alte Knopf gilt weiter
        self.assertEqual(nachfragen("2027-01-21T07:30"), [])

    def test_pruefung_eines_verschobenen_moduls_belegt_keine_lernzeit(self):
        lauf = self.lauf("2027-01-18T07:30")
        beginn = lauf.pruefung("cp-v").beginn
        self.assertIn(beginn, [a for a, _ in lauf.belegte_zeiten(lauf.heute, [])])
        lauf.pruefungen_roh["module"]["cp"]["dabei"] = False
        self.assertNotIn(beginn, [a for a, _ in lauf.belegte_zeiten(lauf.heute, [])])

    def test_kein_entscheidungstag_wenn_modul_nicht_dabei(self):
        daten = json.loads(json.dumps(PRUEFUNGEN))
        daten["module"]["cp"]["dabei"] = False
        (self.lernen / "pruefungen.json").write_text(json.dumps(daten))
        stand = self.json("entscheidungen.json")
        stand["entscheidungen"][0]["status"] = "beantwortet"
        (self.lernen / "entscheidungen.json").write_text(json.dumps(stand))
        neu = self.schritt("2027-01-18T07:30")
        self.assertEqual(len(neu), 1)  # nur der Plan
        status = {e["id"]: e["status"] for e in self.json("entscheidungen.json")["entscheidungen"]}
        self.assertEqual(status["antreten-cp-v"], "entfallen")
        self.assertEqual(status["antreten-hs-m"], "offen")

    def test_alter_knopf_einer_erledigten_frage_bekommt_eine_antwort(self):
        frage = self.schritt("2026-12-28T07:30")[1]
        stand = self.json("entscheidungen.json")
        stand["entscheidungen"][0] |= {"status": "entfallen", "grund": "Karten machst du im Gespräch."}
        (self.lernen / "entscheidungen.json").write_text(json.dumps(stand))
        _, neu = self.klick("2026-12-28T08:00", "60 %", frage["id"])
        self.assertEqual([m["text"] for m in neu], ["Diese Frage hat sich erledigt.\nKarten machst du im Gespräch."])
        self.assertIsNone(self.json("entscheidungen.json")["entscheidungen"][0].get("antwort"))

    def test_abmelden_nach_der_frist_wird_nicht_still_verschluckt(self):
        stand = self.json("entscheidungen.json")
        stand["entscheidungen"][0]["status"] = "beantwortet"
        (self.lernen / "entscheidungen.json").write_text(json.dumps(stand))
        frage = self.schritt("2027-01-18T07:30")[1]
        self.schritt("2027-01-21T07:30")  # Frist war der 20.01.
        _, neu = self.klick("2027-01-21T08:00", "Abmelden", frage["id"])
        self.assertEqual(neu[0]["text"], "Diese Frage hat sich erledigt.\nDie Frist dafür ist vorbei.")

    def test_antwort_ohne_knopf_zeigt_frage_neu(self):
        self.schritt("2026-12-28T07:30")
        zeile, neu = self.klick("2026-12-28T08:00", "weiß nicht")
        self.assertEqual(zeile, "Antwort ohne Knopf")
        self.assertEqual(len(neu), 2)
        self.assertEqual(neu[1]["knoepfe"], [["70 % passt", "60 %"]])
        zeile, neu = self.klick("2026-12-28T08:01", "60 %")
        self.assertIn("Eingetragen: „60 %“.", neu[0]["text"])
        lauf = self.lauf("2026-12-28T08:02")
        self.assertEqual(lernplan.schwelle(lauf.pruefung("hs-m"), lauf.entscheidungen), 0.6)


class TestAbend(Ablage):
    def test_rueckblick_herzschlag_und_entwuerfe(self):
        self.entwuerfe = ["Mail an Herrn Baier"]
        self.schritt("2026-12-28T07:30")
        self.schritt("2026-12-28T12:30")
        self.klick("2026-12-28T12:31", "Antwort zeigen")
        self.klick("2026-12-28T12:31", "Gut")
        neu = self.schritt("2026-12-28T20:30")
        text = neu[0]["text"]
        self.assertIn("Rückblick auf heute: 0 von 3 Blöcken sind fertig, 1 Karte hast du bewertet.", text)
        self.assertIn("Erledigt: 1 Karte, 1 davon gewusst.", text)
        plan = next(m for m in self.gemeldet if m["text"].startswith("Dein Plan"))
        self.klick("2026-12-28T20:31", plan["knoepfe"][1][0], meldung=plan["id"])
        self.assertIn("1 von 3 Blöcken ist fertig", self._abend_noch_einmal())
        self.assertIn("3 Blöcke rücken nach.", text)
        self.assertIn("Heute gelaufen: Plan am Morgen, 1 Abfrage und Rückblick.", text)
        self.assertIn("Ohne Ausfall: 1 Tag am Stück.", text)
        self.assertIn("„Mail an Herrn Baier“", text)
        self.assertIn("im Menü unter „Entwürfe“", text)
        self.assertIn("Plan für morgen:", text)
        self.assertEqual(neu[0]["knoepfe"][0], ["Starten: Eingangstest CP"])  # heute Offenes noch abhaken

    def _abend_noch_einmal(self) -> str:
        lauf = self.lauf("2026-12-28T20:45")
        lauf.abend(probe=True)
        return self.gemeldet[-1]["text"]

    def test_tage_am_stueck(self):
        herz = {"tage": {}}
        for tag in ("2026-12-26", "2026-12-27", "2026-12-28"):
            for s in ("morgen", "abend"):
                schleifen.herzschlag(herz, s, zeit(f"{tag}T08:00"))
            schleifen.herzschlag(herz, "abfrage", zeit(f"{tag}T12:30"), "12:30")
        del herz["tage"]["2026-12-26"]["abend"]
        self.assertEqual(schleifen.am_stueck(herz, date(2026, 12, 28)), 2)
        schleifen.herzschlag(herz, "morgen", zeit("2026-12-29T07:30"), probe=True)
        self.assertNotIn("2026-12-29", herz["tage"])
        self.assertIn("Nicht gelaufen: Abfrage und Rückblick.", schleifen.schleifen_text(
            {"tage": {"2026-12-29": {"morgen": "07:30"}}}, date(2026, 12, 29)))

    def test_tage_ohne_abfrage_brechen_die_reihe_nicht(self):
        woche = lernplan.woche_laden({**WOCHE, "abfrage": {**WOCHE["abfrage"], "tage": ["di", "mi", "do", "fr"]}})
        herz = {"tage": {}}
        for tag in range(8, 13):  # Freitag 08.01. bis Dienstag 12.01.2027
            for s in ("morgen", "abend"):
                schleifen.herzschlag(herz, s, zeit(f"2027-01-{tag:02d}T08:00"))
            if tag in (8, 12):
                schleifen.herzschlag(herz, "abfrage", zeit(f"2027-01-{tag:02d}T12:30"), "12:30")
        self.assertEqual(schleifen.am_stueck(herz, date(2027, 1, 12), woche), 5)
        sonntag = schleifen.schleifen_text(herz, date(2027, 1, 10), woche)
        self.assertEqual(sonntag, "Heute gelaufen: Plan am Morgen und Rückblick. Karten gab es heute nicht. "
                                  "Ohne Ausfall: 3 Tage am Stück.")
        woche.frei_zeiten, woche.frei_aktiv = [woche.abfrage_zeiten[0]], True  # ab jetzt auch an freien Tagen
        self.assertEqual(schleifen.am_stueck(herz, date(2027, 1, 12), woche), 1)  # ohne „dran“ zählte es rückwirkend
        for tag in ("2027-01-09", "2027-01-10", "2027-01-11"):
            herz["tage"][tag]["dran"] = ["morgen", "abend"]
        self.assertEqual(schleifen.am_stueck(herz, date(2027, 1, 12), woche), 5)
        woche.frei_aktiv = False
        del herz["tage"]["2027-01-12"]["abfrage"]  # an einem Lerntag fehlt sie
        self.assertEqual(schleifen.am_stueck(herz, date(2027, 1, 12), woche), 0)


class TestProbe(Ablage):
    def test_proben_schicken_sofort_und_zaehlen_nicht(self):
        lauf = self.lauf("2026-12-28T21:00")
        lauf.probe("morgen")
        lauf.speichern()
        self.assertIn("Dein Plan für morgen", self.gemeldet[0]["text"])  # abends: Plan für morgen
        self.assertEqual(self.json("entscheidungen.json")["entscheidungen"][0]["gezeigt"], [])
        for art in ("abfrage", "abend", "test"):
            lauf = self.lauf("2026-12-28T21:05")
            lauf.probe(art)
            lauf.speichern()
        texte = [m["text"] for m in self.gemeldet]
        self.assertTrue(all(t.startswith("Probe · ") for t in texte))  # am Handy als Probe erkennbar
        self.assertTrue(any(t.startswith("Probe · Abfrage: 3 Karten") for t in texte))  # von 5, der Test misst danach noch
        abend = next(t for t in texte if t.startswith("Probe · Rückblick auf heute"))
        self.assertNotIn("gelaufen", abend)  # eine Probe sagt nichts über Ausfälle
        self.assertTrue(any(t.startswith("Probe · Eingangstest Holzschutz") for t in texte))
        self.klick("2026-12-28T21:06", "Antwort zeigen", meldung=next(
            m["id"] for m in self.gemeldet if "Karte 1/3" in m["text"]))
        self.assertTrue(self.gemeldet[-1]["text"].startswith("Antwort zu Karte 1/3"))  # die Knöpfe wirken echt
        herz = self.json("schleifen.json")
        self.assertEqual(herz["tage"], {})
        self.assertEqual([p["art"] for p in herz["proben"]], ["morgen", "abfrage", "abend", "test"])

    def test_main_mit_probe(self):
        lauf = self.lauf("2026-12-28T10:00")
        with mock.patch.object(lernen, "LERNEN", self.lernen), \
                mock.patch.object(lernen, "Lauf", lambda lernen_, jetzt: lauf), \
                mock.patch.object(lernen.auftraege, "neue", return_value=[]), mock.patch("builtins.print") as ausgabe:
            lernen.main(["--probe", "test"])
        ausgabe.assert_called_once()
        self.assertIn("Eingangstest Holzschutz", self.gemeldet[0]["text"])


class TestAlteSchnittstelle(Ablage):
    def test_zeitschritt_fuer_das_portal(self):
        m = lernen.lernmodell.Modul(self.lernen / "hs")
        self.assertEqual(lernen.zeitschritt(None, m, zeit("2026-12-28T17:00"), lambda: False), (None, None))
        self.assertEqual(lernen.zeitschritt(None, m, zeit("2026-12-28T18:00"), lambda: True), (None, None))
        s, n = lernen.zeitschritt(None, m, zeit("2026-12-28T18:00"), lambda: False)
        self.assertEqual(sorted(s["warteschlange"]), ["g1", "p1", "p2"])
        self.assertIsNotNone(n)
        self.assertEqual(lernen.zeitschritt(s, m, zeit("2026-12-28T18:15"), lambda: False), (s, None))


class TestAuftraegeAbschliessen(Ablage):
    def test_klicks_still_fehler_nicht_still(self):
        lauf = self.lauf("2026-12-28T08:00")
        abgeschlossen = []
        auftraege = [{"id": "20261228-080000-uni-aaaaaa", "meldung": "x", "text": "Gut"},
                     {"id": "20261228-080000-uni-bbbbbb", "meldung": "y", "text": "kaputt"}]

        def klick(a):
            if a["text"] == "kaputt":
                raise RuntimeError("kaputt")
            return "ignoriert: Meldung unbekannt"

        with mock.patch.object(lernen.auftraege, "neue", return_value=auftraege) as neue, \
                mock.patch.object(lernen.auftraege, "abschliessen",
                                  side_effect=lambda i, e="", **kw: abgeschlossen.append((i, e, kw))), \
                mock.patch.object(lauf, "klick", side_effect=klick), self.assertLogs(lernen.logger, "ERROR"):
            lernen.auftraege_verarbeiten(lauf)
        neue.assert_called_once_with("uni", dienst="uni-lernen")
        self.assertEqual(abgeschlossen[0][2], {"daten": {"nur_freigabe": True}})
        self.assertEqual(abgeschlossen[1][2], {"status": "fehlgeschlagen"})
        self.assertIn("nicht verarbeiten", abgeschlossen[1][1])

    def test_getippt_nach_dem_ende_bleibt_nicht_ohne_antwort(self):
        lauf = self.lauf("2026-12-28T08:00")
        auftraege = [{"id": "20261228-080000-uni-aaaaaa", "meldung": "x", "text": "Noch eine Frage", "quelle": "antwort"},
                     {"id": "20261228-080000-uni-bbbbbb", "meldung": "x", "text": "Gut", "quelle": "knopf"}]
        with mock.patch.object(lernen.auftraege, "neue", return_value=auftraege), \
                mock.patch.object(lernen.auftraege, "abschliessen"):
            lernen.auftraege_verarbeiten(lauf)
        self.assertEqual(len(self.gemeldet), 1)  # nur die getippte, ein alter Knopf bleibt still
        self.assertIn("läuft gerade keine Frage mehr", self.gemeldet[0]["text"])


if __name__ == "__main__":
    unittest.main()
