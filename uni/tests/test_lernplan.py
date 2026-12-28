import sqlite3
import tempfile
import unittest
from datetime import date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import lernplan

Z = ZoneInfo("Europe/Berlin")
MONTAG = date(2026, 12, 28)

WOCHE = {"quelle": "Vorgabe", "morgen": "07:30", "abend": "20:30",
         "abfrage": {"zeiten": ["18:00", "12:30"], "minuten": 15, "bis": "22:00", "module": ["hs"]},
         "lernfenster": {"mo": [["09:00", "11:30"], ["14:00", "16:30"]], "di": [["09:00", "11:30"]],
                         "mi": [["09:00", "11:30"]], "do": [["09:00", "11:30"]], "fr": [["09:00", "11:30"]],
                         "sa": [["10:00", "12:00"]], "so": []},
         "puffer": 0.2, "max_bloecke": 3, "pause_minuten": 10}

PRUEFUNGEN = {"module": {
    "hs": {"name": "Holzschutz", "dabei": True, "pruefungen": [
        {"id": "hs-m", "art": "mündliche Prüfung", "beginn": "2027-01-28T11:00", "schwelle": 0.7}]},
    "cp": {"name": "Computerbasierte Planung", "kurz": "CP", "dabei": True, "pruefungen": [
        {"id": "cp-v", "art": "Vortrag", "beginn": "2027-01-27T08:00"},
        {"id": "cp-k", "art": "Klausur", "beginn": "2027-02-03T08:30", "abmeldefrist": "2027-01-20"},
        {"id": "cp-m", "art": "mündlich", "beginn": None, "termin": "3. Prüfungswoche"}]},
    "nh": {"name": "Nachhaltigkeit", "dabei": None, "pruefungen": [
        {"id": "nh-m", "art": "mündlich", "beginn": "2027-02-09T11:00"}]},
    "fp2": {"name": "FP2", "pruefungen": [
        {"id": "fp2-m", "art": "mündlich", "beginn": "2027-02-26"},
        {"id": "fp2-h", "art": "Hausarbeit", "beginn": "2027-02-28", "abgabe": True, "entscheiden": False}]}}}


def posten(id, modul, art, minuten, anzahl=1, frist=None, frueheste=None, **mehr):
    return {"id": id, "modul": modul, "art": art, "titel": id, "minuten": minuten, "anzahl": anzahl, "frist": frist,
            "frueheste": frueheste, "abhaengig_von": [], **mehr}


def immer(_p):
    return True


class TestDateien(unittest.TestCase):
    def test_woche(self):
        w = lernplan.woche_laden(WOCHE)
        self.assertEqual(w.abfrage_zeiten, [time(12, 30), time(18, 0)])  # sortiert
        self.assertEqual(w.lernfenster[0], [(time(9), time(11, 30)), (time(14), time(16, 30))])
        self.assertEqual(w.lernfenster[6], [])
        with self.assertRaises(lernplan.PlanFehler):
            lernplan.woche_laden({**WOCHE, "lernfenster": {"mo": [["12:00", "11:00"]]}})
        with self.assertRaises(lernplan.PlanFehler):
            lernplan.woche_laden({k: v for k, v in WOCHE.items() if k != "abfrage"})

    def test_kaputtes_json(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "x.json").write_text("{kaputt")
            with self.assertRaises(lernplan.PlanFehler):
                lernplan.lies(Path(d) / "x.json", {})
            self.assertEqual(lernplan.lies(Path(d) / "fehlt.json", {"a": 1}), {"a": 1})

    def test_abmeldefrist_und_entscheidungstag(self):
        p = lernplan.pruefungen_laden(PRUEFUNGEN)
        hs = p["hs"][0]
        self.assertEqual(hs.abmeldefrist, date(2027, 1, 21))  # 7 Kalendertage vor dem 28.01.
        self.assertEqual(hs.entscheidungstag, date(2027, 1, 19))
        self.assertEqual(p["cp"][1].abmeldefrist, date(2027, 1, 20))  # eigene Angabe (die frühere)
        self.assertIsNone(p["cp"][2].abmeldefrist)
        self.assertEqual(hs.schwelle, 0.7)
        self.assertEqual(p["cp"][0].schwelle, lernplan.SCHWELLE_VORGABE)
        self.assertTrue(p["fp2"][0].zeit_offen)
        self.assertTrue(p["fp2"][1].abgabe)

    def test_pruefungszeiten(self):
        zeiten = lernplan.pruefungszeiten(lernplan.pruefungen_laden(PRUEFUNGEN))
        self.assertIn((datetime(2027, 1, 28, 11, tzinfo=Z), datetime(2027, 1, 28, 14, tzinfo=Z)), zeiten)
        self.assertIn((datetime(2027, 2, 26, tzinfo=Z), datetime(2027, 2, 27, tzinfo=Z)), zeiten)  # ohne Uhrzeit
        self.assertFalse(any(a.date() == date(2027, 2, 28) for a, _ in zeiten))  # Abgabe belegt nichts


class TestJansWoche(unittest.TestCase):
    """Jan 27.12.2026: Montag Büro, Di bis Fr 10 bis 15 Uhr, Abfrage 10 und 14:30 Uhr, Wochenende frei."""

    def setUp(self):
        di_fr = {k: [["10:00", "15:00"]] for k in ("di", "mi", "do", "fr")}
        self.w = lernplan.woche_laden({"morgen": "08:00", "abend": "20:30",
                                       "abfrage": {"zeiten": ["10:00", "14:30"], "minuten": 15, "bis": "15:00",
                                                   "tage": ["di", "mi", "do", "fr"], "module": []},
                                       "lernfenster": {"mo": [], **di_fr, "sa": [], "so": []},
                                       "frei": ["2027-01-01"], "puffer": 0.2, "max_bloecke": 3})

    def test_tage(self):
        self.assertFalse(self.w.lerntag(MONTAG))
        self.assertFalse(self.w.abfragetag(MONTAG))
        self.assertTrue(self.w.lerntag(MONTAG + timedelta(days=1)))
        self.assertFalse(self.w.lerntag(date(2027, 1, 1)))  # Feiertag, ein Freitag
        self.assertFalse(self.w.abfragetag(date(2027, 1, 1)))
        self.assertFalse(self.w.lerntag(date(2027, 1, 2)))
        with self.assertRaises(lernplan.PlanFehler):
            lernplan.woche_laden({**WOCHE, "abfrage": {**WOCHE["abfrage"], "tage": ["montag"]}})

    def test_bloecke_nur_di_bis_fr_10_bis_15_ohne_abfragezeiten(self):
        liste = [posten(f"p{i}", "fp2", "schreiben", 60, 6, frist="2027-03-31") for i in range(4)]
        offene = lernplan.einheiten(liste, {}, immer, lernplan.pruefungen_laden({"module": {}}))
        belegt = lernplan.abfragezeiten(self.w, MONTAG, 14)
        self.assertEqual(len(belegt), 2 * 7)  # zwei Abfragen an Di, Mi, Do, Di, Mi, Do, Fr (01.01. frei)
        plan = lernplan.planen(MONTAG, self.w, offene, belegt, bis=MONTAG + timedelta(days=13))
        for tag, bloecke in plan.tage.items():
            self.assertIn(tag.weekday(), (1, 2, 3, 4))
            self.assertNotEqual(tag, date(2027, 1, 1))
            self.assertLessEqual(sum(b.minuten for b in bloecke), 0.8 * (300 - 30))
            for b in bloecke:
                self.assertGreaterEqual(b.beginn.time(), time(10, 15))
                self.assertLessEqual(b.ende.time(), time(15))
                self.assertFalse(b.beginn.time() < time(14, 45) and b.ende.time() > time(14, 30))
        self.assertEqual(sorted(plan.tage)[0], MONTAG + timedelta(days=1))


class TestEntscheidungen(unittest.TestCase):
    def setUp(self):
        self.p = lernplan.pruefungen_laden(PRUEFUNGEN)
        self.liste = [{"id": "nh-dabei", "art": "frage", "frage": "Dabei?", "knoepfe": ["Ja, dabei", "Nein, später"],
                       "frist": "2027-01-31", "zeigen_ab": "2026-12-28", "status": "offen", "gezeigt": [],
                       "wirkung": {"modul": "nh", "feld": "dabei", "werte": {"Ja, dabei": True, "Nein, später": False}}},
                      {"id": "ziel", "art": "frage", "frage": "Ziel?", "knoepfe": ["70 % passt", "60 %"],
                       "frist": "2027-01-18", "zeigen_ab": "2026-12-28", "status": "offen", "gezeigt": [],
                       "wirkung": {"modul": None, "feld": "schwelle", "werte": {"70 % passt": 0.7, "60 %": 0.6}}}]

    def test_entscheidungstage_anlegen_einmal(self):
        neu = lernplan.entscheidungen_ergaenzen(self.liste, self.p, {"hs": "Holzschutz"}, MONTAG)
        ids = {e["id"] for e in neu}
        self.assertEqual(ids, {"antreten-hs-m", "antreten-cp-v", "antreten-cp-k", "antreten-nh-m", "antreten-fp2-m"})
        hs = next(e for e in neu if e["id"] == "antreten-hs-m")
        self.assertEqual((hs["zeigen_ab"], hs["frist"]), ("2027-01-19", "2027-01-21"))
        self.assertEqual(hs["knoepfe"], [lernplan.ANTRETEN, lernplan.ABMELDEN, lernplan.MORGEN_NOCHMAL])
        self.assertEqual(lernplan.entscheidungen_ergaenzen(self.liste, self.p, {}, MONTAG), [])

    def test_dringendste_einmal_und_morgen_nochmal(self):
        lernplan.entscheidungen_ergaenzen(self.liste, self.p, {}, MONTAG)
        e = lernplan.dringendste(self.liste, MONTAG)
        self.assertEqual(e["id"], "ziel")  # früheste Frist; Entscheidungstage noch nicht dran
        lernplan.als_gezeigt(e, MONTAG)
        self.assertEqual(lernplan.dringendste(self.liste, MONTAG)["id"], "nh-dabei")
        lernplan.als_gezeigt(self.liste[0], MONTAG)
        self.assertIsNone(lernplan.dringendste(self.liste, MONTAG + timedelta(days=1)))  # Erinnerung genau einmal
        tag = date(2027, 1, 18)  # Entscheidungstag CP (Frist 20.01.)
        self.assertEqual(lernplan.dringendste(self.liste, tag)["id"], "antreten-cp-v")
        cp = next(x for x in self.liste if x["id"] == "antreten-cp-v")
        lernplan.als_gezeigt(cp, tag)
        jetzt = datetime(2027, 1, 18, 8, tzinfo=Z)
        self.assertTrue(lernplan.beantworten(cp, "morgen nochmal", jetzt))
        self.assertEqual(cp["status"], "offen")
        self.assertEqual(lernplan.dringendste(self.liste, tag + timedelta(days=1))["id"], "antreten-cp-v")
        self.assertFalse(lernplan.beantworten(cp, "vielleicht", jetzt))
        self.assertTrue(lernplan.beantworten(cp, lernplan.ABMELDEN, jetzt))
        self.assertTrue(lernplan.abgemeldet(self.liste, "cp-v"))
        self.assertFalse(lernplan.abgemeldet(self.liste, "cp-k"))

    def test_abmelden_nimmt_das_ganze_modul_aus_dem_plan(self):
        lernplan.entscheidungen_ergaenzen(self.liste, self.p, {}, MONTAG)
        cp = next(x for x in self.liste if x["id"] == "antreten-cp-v")
        jetzt = datetime(2027, 1, 18, 8, tzinfo=Z)
        lernplan.beantworten(cp, lernplan.ANTRETEN, jetzt)
        self.assertTrue(lernplan.dabei(PRUEFUNGEN, self.liste, "cp"))
        lernplan.beantworten(cp, lernplan.ABMELDEN, jetzt)
        self.assertFalse(lernplan.dabei(PRUEFUNGEN, self.liste, "cp"))  # Vortrag, Klausur und mündlich: ein Modul
        self.assertTrue(lernplan.dabei(PRUEFUNGEN, self.liste, "hs"))

    def test_abmeldung_nachfragen_morgen_und_am_fristtag(self):
        frist, heute = date(2027, 1, 20), date(2027, 1, 18)
        liste = []
        e = lernplan.abmeldung_nachfragen(liste, "cp", "Computerbasierte Planung", frist, heute)
        self.assertEqual(e["frage"], "Hast du dich in emma von Computerbasierte Planung abgemeldet?")
        self.assertIsNone(lernplan.abmeldung_nachfragen(liste, "cp", "CP", frist, heute))  # nur einmal
        self.assertIsNone(lernplan.abmeldung_nachfragen([], "cp", "CP", heute, heute))  # letzter Tag: nichts mehr
        self.assertIsNone(lernplan.dringendste(liste, heute))
        self.assertIs(lernplan.dringendste(liste, date(2027, 1, 19)), e)
        lernplan.als_gezeigt(e, date(2027, 1, 19))
        self.assertIsNone(lernplan.dringendste(liste, date(2027, 1, 19)))
        self.assertIs(lernplan.dringendste(liste, frist), e)  # am Tag der Frist noch einmal
        lernplan.als_gezeigt(e, frist)
        self.assertIsNone(lernplan.dringendste(liste, date(2027, 1, 21)))
        self.assertTrue(lernplan.beantworten(e, "abgemeldet", datetime(2027, 1, 20, 9, tzinfo=Z)))
        self.assertEqual(e["status"], "beantwortet")

    def test_fragen_mit_abmeldefrist_gehen_vor_und_kommen_alle(self):
        lernplan.entscheidungen_ergaenzen(self.liste, self.p, {}, MONTAG)
        k = lernplan.Konflikt("lernen-hs", "hs", "Lernen", date(2027, 1, 14), 18, 27, 90)
        lernplan.konflikte_als_entscheidung(self.liste, [k], date(2027, 1, 18), {}, lambda _k: self.p["hs"][0])
        lernplan.abmeldung_nachfragen(self.liste, "cp", "CP", date(2027, 1, 20), date(2027, 1, 18))
        ids = [e["id"] for e in lernplan.entscheidungen_heute(self.liste, date(2027, 1, 18))]
        self.assertEqual(ids, ["antreten-cp-v", "antreten-cp-k"])  # weder „ziel“ noch der ältere Konflikt
        for e in self.liste:
            if e["id"].startswith("antreten-cp"):
                e["status"] = "entfallen"
        ids = [e["id"] for e in lernplan.entscheidungen_heute(self.liste, date(2027, 1, 19))]
        self.assertEqual(ids, ["abgemeldet-cp", "antreten-hs-m"])
        self.assertTrue(lernplan.abgelaufen(self.liste[-1], date(2027, 1, 21)))
        # sonst höchstens eine am Tag, an freien Tagen keine
        self.assertEqual([e["id"] for e in lernplan.entscheidungen_heute(self.liste, MONTAG)], ["ziel"])
        self.assertEqual(lernplan.entscheidungen_heute(self.liste, MONTAG, frei=True), [])
        self.assertEqual(len(lernplan.entscheidungen_heute(self.liste, date(2027, 1, 19), frei=True)), 2)

    def test_ergebnis_einer_probe(self):
        def block(titel, tag, art="probeklausur"):
            b = datetime(2027, 1, tag, 10, tzinfo=Z)
            return lernplan.Block(f"202701{tag}-p-1", "p", "cp", art, titel, b, b + timedelta(minutes=90), 1, 1)

        liste = []
        self.assertIsNone(lernplan.ergebnis_erfragen(liste, block("Lernen", 12), None, date(2027, 1, 12)))
        e = lernplan.ergebnis_erfragen(liste, block("Probeklausur", 12), "prozent", date(2027, 1, 12))
        self.assertEqual(e["frage"], "Probeklausur: Wie viel Prozent der Punkte hattest du?")
        self.assertIsNone(lernplan.ergebnis_erfragen(liste, block("Probeklausur", 12), "prozent", date(2027, 1, 12)))
        self.assertEqual(lernplan.entscheidungen_heute(liste, date(2027, 1, 13)), [])  # fragt nicht noch einmal
        self.assertEqual(lernplan.proben(liste, "cp"), [])
        lernplan.beantworten(e, "60 bis 70 %", datetime(2027, 1, 12, 12, tzinfo=Z))
        v = lernplan.ergebnis_erfragen(liste, block("Vortrag üben", 15), "vortrag", date(2027, 1, 15))
        lernplan.beantworten(v, "9:30 bis 10:30", datetime(2027, 1, 15, 12, tzinfo=Z))
        self.assertEqual(lernplan.proben(liste, "cp"), [("Probeklausur", date(2027, 1, 12), "60 bis 70 %", 0.65),
                                                        ("Vortrag üben", date(2027, 1, 15), "9:30 bis 10:30", None)])
        self.assertEqual(lernplan.proben(liste, "hs"), [])

    def test_antreten_nach_der_frist_nicht_mehr(self):
        lernplan.entscheidungen_ergaenzen(self.liste, self.p, {}, MONTAG)
        for e in self.liste:
            if e["art"] == "frage":
                e["status"] = "beantwortet"
        spaet = [e["id"] for e in self.liste if e["status"] == "offen" and
                 lernplan.dringendste([e], date(2027, 1, 22)) is not None]
        self.assertNotIn("antreten-hs-m", spaet)

    def test_wirkung_dabei_und_schwelle(self):
        self.assertTrue(lernplan.dabei(PRUEFUNGEN, self.liste, "nh"))  # offen zählt als dabei
        self.assertTrue(lernplan.beantworten(self.liste[0], "Nein, später", datetime(2026, 12, 28, 8, tzinfo=Z)))
        self.assertFalse(lernplan.dabei(PRUEFUNGEN, self.liste, "nh"))
        hs = self.p["hs"][0]
        self.assertEqual(lernplan.schwelle(hs, self.liste), 0.7)
        lernplan.beantworten(self.liste[1], "60 %", datetime(2026, 12, 28, 8, tzinfo=Z))
        self.assertEqual(lernplan.schwelle(hs, self.liste), 0.6)

    def test_konflikt_als_entscheidung_einmal(self):
        k = lernplan.Konflikt("vortrag", "cp", "Vortrag üben", date(2027, 1, 25), 2, 3, 20)
        neu = lernplan.konflikte_als_entscheidung(self.liste, [k, k], MONTAG, {"cp": "CP"})
        self.assertEqual(len(neu), 1)
        self.assertEqual(neu[0]["frage"], "„Vortrag üben CP“ passt nicht mehr vor den 25.01. "
                                          "Es fehlen 2 von 3 Blöcken, etwa 40 Minuten.")
        self.assertEqual(lernplan.Konflikt("x", "hs", "Lernen", date(2027, 1, 26), 12, 27, 90).fehlstunden, 18)
        self.assertEqual(lernplan.stunden_text(18), "18 Stunden")
        self.assertEqual(neu[0]["knoepfe"], [lernplan.NACH_FRIST, lernplan.WEGLASSEN])
        self.assertEqual(lernplan.konflikte_als_entscheidung(self.liste, [k], MONTAG), [])


class TestKonfliktMitPruefung(unittest.TestCase):
    def setUp(self):
        self.hs = lernplan.pruefungen_laden(PRUEFUNGEN)["hs"][0]  # Abmeldefrist 21.01.
        self.k = lernplan.Konflikt("lernen-hs", "hs", "Lernen", date(2027, 1, 26), 18, 27, 90)

    def anlegen(self, liste, k=None, heute=MONTAG, vorlegen=None):
        return lernplan.konflikte_als_entscheidung(liste, [k or self.k], heute, {"hs": "Holzschutz"},
                                                   lambda _k: self.hs, vorlegen)

    def test_knoepfe_frist_und_wirkung(self):
        liste = []
        e = self.anlegen(liste)[0]
        self.assertEqual(e["knoepfe"], [lernplan.SOMMER, lernplan.ANTRETEN_PASST, lernplan.MORGEN_NOCHMAL])
        self.assertEqual((e["frist"], e["abmeldefrist"], e["pruefung"]), ("2027-01-21", "2027-01-21", "hs-m"))
        self.assertEqual(lernplan.konflikt_knoepfe(e, date(2027, 1, 20)), e["knoepfe"])
        self.assertEqual(lernplan.konflikt_knoepfe(e, date(2027, 1, 21)), [lernplan.SOMMER, lernplan.ANTRETEN_PASST])
        self.assertEqual(lernplan.konflikt_knoepfe(e, date(2027, 1, 22)), [lernplan.ANTRETEN_PASST])
        self.assertTrue(lernplan.dabei(PRUEFUNGEN, liste, "hs"))
        lernplan.beantworten(e, lernplan.SOMMER, datetime(2027, 1, 10, 8, tzinfo=Z))
        self.assertFalse(lernplan.dabei(PRUEFUNGEN, liste, "hs"))

    def test_ohne_pruefung_bisherige_knoepfe(self):
        liste = []
        k = lernplan.Konflikt("fp1", "fp1", "Schreiben", date(2027, 3, 1), 2, 4, 90)
        e = lernplan.konflikte_als_entscheidung(liste, [k], MONTAG, {}, lambda _k: None)[0]
        self.assertEqual(e["knoepfe"], [lernplan.NACH_FRIST, lernplan.WEGLASSEN])
        self.assertNotIn("wirkung", e)

    def test_antreten_mit_dem_was_passt_bis_sich_viel_aendert(self):
        liste = []
        e = self.anlegen(liste)[0]
        self.assertEqual(self.anlegen(liste), [])  # offen: nicht doppelt
        lernplan.beantworten(e, lernplan.ANTRETEN_PASST, datetime(2027, 1, 5, 8, tzinfo=Z))
        self.assertEqual(self.anlegen(liste), [])
        weniger = lernplan.Konflikt("lernen-hs", "hs", "Lernen", date(2027, 1, 26), 10, 27, 90)  # 15 h statt 27 h
        self.assertEqual(self.anlegen(liste, weniger), [])  # minus 44 %: gilt weiter
        viel = lernplan.Konflikt("lernen-hs", "hs", "Lernen", date(2027, 1, 26), 5, 27, 90)  # 7,5 h: minus 72 %
        neu = self.anlegen(liste, viel)
        self.assertEqual(neu[0]["id"], "konflikt-lernen-hs-2")
        lernplan.beantworten(neu[0], lernplan.SOMMER, datetime(2027, 1, 6, 8, tzinfo=Z))
        self.assertEqual(self.anlegen(liste, self.k), [])  # nach „Ins Sommersemester“ nie wieder

    def test_je_modul_ein_konflikt_mit_der_summe(self):
        liste = []
        probe = lernplan.Konflikt("probe-hs", "hs", "Mündliche Probe", date(2027, 1, 20), 2, 2, 30)
        neu = lernplan.konflikte_als_entscheidung(liste, [probe, self.k], MONTAG, {"hs": "Holzschutz"},
                                                  lambda _k: self.hs)
        self.assertEqual([(e["posten"], e["fehlstunden"]) for e in neu], [("lernen-hs", 28.0)])  # 27 h + 1 h
        lernplan.beantworten(neu[0], lernplan.ANTRETEN_PASST, datetime(2027, 1, 5, 8, tzinfo=Z))
        self.assertEqual(self.anlegen(liste, probe), [])  # der kleine Rest allein ist keine neue Entscheidung

    def test_kleine_luecke_und_nach_der_abmeldefrist_keine_entscheidung(self):
        klein = lernplan.Konflikt("lernen-hs", "hs", "Lernen", date(2027, 1, 26), 1, 27, 90)
        self.assertEqual(self.anlegen([], klein), [])
        self.assertEqual(self.anlegen([], heute=date(2027, 1, 22)), [])  # Abmeldefrist 21.01.
        self.assertEqual(len(self.anlegen([], heute=date(2027, 1, 21))), 1)
        ohne = lernplan.konflikte_als_entscheidung([], [klein], MONTAG, {}, lambda _k: None)
        self.assertIn("Es fehlt 1 von 27 Blöcken, etwa 90 Minuten.", ohne[0]["frage"])

    def test_zurueckhalten_und_letzte_antwort_gilt(self):
        liste = [{"id": "nh", "status": "beantwortet", "antwort": "Ja, dabei", "beantwortet_am": "2026-12-28T08:00",
                  "wirkung": {"modul": "hs", "feld": "dabei", "werte": {"Ja, dabei": True}}}]
        self.assertEqual(self.anlegen(liste, vorlegen=lambda k, p: False), [])
        e = self.anlegen(liste, vorlegen=lambda k, p: p is self.hs)[0]
        self.assertTrue(lernplan.dabei(PRUEFUNGEN, liste, "hs"))
        lernplan.beantworten(e, lernplan.SOMMER, datetime(2027, 1, 10, 8, tzinfo=Z))
        self.assertFalse(lernplan.dabei(PRUEFUNGEN, liste, "hs"))  # die spätere Antwort gilt


class TestPlaner(unittest.TestCase):
    def setUp(self):
        self.w = lernplan.woche_laden(WOCHE)
        self.p = lernplan.pruefungen_laden(PRUEFUNGEN)

    def plan(self, liste, stand=None, belegt=(), von=MONTAG, jetzt=None, bis=None):
        offene = lernplan.einheiten(liste, stand or {}, immer, self.p)
        return lernplan.planen(von, self.w, offene, list(belegt), jetzt=jetzt, bis=bis)

    def test_eingangstest_vor_allem_desselben_moduls(self):
        liste = [posten("vortrag", "cp", "vortrag", 20, 3, frist="2027-01-25"),
                 posten("et-cp", "cp", "eingangstest", 30, frueheste="2026-12-28"),
                 posten("fp", "fp2", "schreiben", 90, 2, frist="2027-02-28")]
        tag = self.plan(liste).tage[MONTAG]
        self.assertEqual([b.posten for b in tag], ["et-cp", "vortrag", "fp"])
        self.assertGreaterEqual(tag[1].beginn, tag[0].ende + timedelta(minutes=10))
        self.assertIsNone(tag[0].link)  # Start nur per Knopf: Auf der Übungsseite liefe er nicht als Test
        self.assertEqual(lernplan.link_fuer("cp", "karten", None), "https://uni.meldro.de/modul/cp/ueben")

    def test_hoechstens_drei_bloecke_und_einer_je_posten(self):
        liste = [posten(f"p{i}", "fp2", "schreiben", 20, 2, frist="2027-02-28") for i in range(5)]
        plan = self.plan(liste)
        self.assertEqual(len(plan.tage[MONTAG]), 3)
        self.assertEqual(len({b.posten for b in plan.tage[MONTAG]}), 3)
        self.assertEqual(sum(len(t) for t in plan.tage.values()), 10)

    def test_zweite_einheit_nur_in_zeit_die_sonst_frei_bliebe(self):
        # Montag: 300 Minuten frei, mit 20 % Puffer 240 nutzbar
        viel = posten("viel", "hs", "lernen", 60, 6, frist="2027-01-05", am_tag=2)
        tag = self.plan([viel]).tage[MONTAG]
        self.assertEqual([(b.posten, b.nr) for b in tag], [("viel", 1), ("viel", 2)])
        self.assertGreaterEqual(tag[1].beginn, tag[0].ende + timedelta(minutes=10))
        andere = [posten("a", "fp2", "schreiben", 60, 2, frist="2027-02-01"),
                  posten("b", "fp2", "schreiben", 60, 2, frist="2027-02-02")]
        tag = self.plan([viel, *andere]).tage[MONTAG]
        self.assertEqual({b.posten for b in tag}, {"viel", "a", "b"})  # erst jeder Posten einmal, höchstens drei
        ohne = posten("viel", "hs", "lernen", 60, 6, frist="2027-01-05")
        self.assertEqual(len(self.plan([ohne]).tage[MONTAG]), 1)

    def test_ziel_zieht_vor_und_wird_nachgeholt(self):
        liste = [posten("lernen", "hs", "lernen", 60, 2, frist="2027-01-20"),
                 posten("probe", "hs", "muendlich", 30, frist="2027-01-27", ziel="2027-01-05")]
        self.assertEqual(self.plan(liste).tage[MONTAG][0].posten, "probe")
        spaet = self.plan(liste, von=date(2027, 1, 11))  # Ziel vorbei: kommt sofort dran, kein Konflikt
        self.assertEqual(spaet.tage[date(2027, 1, 11)][0].posten, "probe")
        self.assertEqual(spaet.konflikte, [])

    def test_spaeter_eingangstest_haelt_das_modul_nicht_auf(self):
        liste = [posten("et-cp", "cp", "eingangstest", 30, frueheste="2026-12-28"),
                 posten("vortrag", "cp", "vortrag", 30, frist="2027-01-26", ziel="2027-01-14"),
                 posten("lernen-cp", "cp", "lernen", 60, 2, frist="2027-02-02")]
        plan = self.plan(liste, von=date(2027, 1, 18))  # Ziel 14.01. verpasst, Test noch offen
        self.assertEqual([b.posten for b in plan.tage[date(2027, 1, 18)]], ["et-cp", "vortrag", "lernen-cp"])
        plan = self.plan([liste[0], liste[2]], von=date(2027, 1, 28))  # sogar nach dem Vortrag am 27.01.
        self.assertIn("et-cp", [b.posten for t in plan.tage.values() for b in t])

    def test_puffer_bleibt_frei_und_nichts_wird_gequetscht(self):
        # Dienstag: 150 Minuten frei, mit 20 % Puffer 120 Minuten nutzbar
        liste = [posten("a", "fp2", "schreiben", 90, frist="2026-12-29"),
                 posten("b", "cp", "probeklausur", 60, frist="2026-12-29")]
        plan = self.plan(liste, von=date(2026, 12, 29))
        self.assertEqual([b.posten for b in plan.tage[date(2026, 12, 29)]], ["a"])  # 90 + 60 passt nicht in 120
        self.assertEqual([(k.posten, k.offen) for k in plan.konflikte], [("b", 1)])

    def test_frueheste_frist_zuerst_und_frueheste(self):
        liste = [posten("spaet", "fp2", "schreiben", 30, frist="2027-02-28"),
                 posten("frueh", "cp", "vortrag", 30, frist="2027-01-10"),
                 posten("ab", "hs", "muendlich", 30, frueheste="2026-12-30", frist="2027-01-05")]
        tag = self.plan(liste).tage[MONTAG]
        self.assertEqual([b.posten for b in tag], ["frueh", "spaet"])
        self.assertEqual(self.plan(liste).tage[date(2026, 12, 30)][0].posten, "ab")

    def test_ohne_frist_gilt_die_pruefung_des_moduls(self):
        liste = [posten("hs-frei", "hs", "muendlich", 30), posten("fp-frei", "fp1", "schreiben", 30)]
        offene = lernplan.einheiten(liste, {}, immer, self.p)
        fristen = {e.posten: e.frist for e in offene}
        self.assertEqual(fristen, {"hs-frei": date(2027, 1, 27), "fp-frei": None})

    def test_belegt_und_ab_jetzt(self):
        termin = (datetime(2026, 12, 28, 9, tzinfo=Z), datetime(2026, 12, 28, 11, tzinfo=Z))
        liste = [posten("a", "fp2", "schreiben", 60, frist="2027-02-28")]
        self.assertEqual(self.plan(liste, belegt=[termin]).tage[MONTAG][0].beginn, datetime(2026, 12, 28, 14, tzinfo=Z))
        jetzt = datetime(2026, 12, 28, 14, 3, tzinfo=Z)
        self.assertEqual(self.plan(liste, jetzt=jetzt).tage[MONTAG][0].beginn,
                         datetime(2026, 12, 28, 14, 5, tzinfo=Z))  # aufgerundet auf 5 Minuten

    def test_stand_weggelassen_nach_frist_und_taeglich(self):
        liste = [posten("a", "fp2", "schreiben", 30, 3, frist="2027-02-28"),
                 posten("b", "fp2", "schreiben", 30, frist="2026-12-27"),
                 posten("c", "fp2", "schreiben", 30), posten("k", "alle", "karten", 15, taeglich=True)]
        stand = {"erledigt": {"a": 2}, "weggelassen": ["c"], "nach_frist": ["b"]}
        offene = lernplan.einheiten(liste, stand, immer, self.p)
        self.assertEqual([(e.posten, e.nr) for e in offene], [("a", 3), ("b", 1)])
        self.assertIsNone(offene[1].frist)
        nur_dabei = lernplan.einheiten(liste, stand, lambda p: p["id"] != "a", self.p)
        self.assertEqual([e.posten for e in nur_dabei], ["b"])
        with self.assertRaises(lernplan.PlanFehler):
            lernplan.einheiten([posten("x", "hs", "basteln", 30)], {}, immer, self.p)

    def test_freie_zeiten(self):
        fenster = [(time(9), time(11, 30))]
        belegt = [(datetime(2026, 12, 28, 10, tzinfo=Z), datetime(2026, 12, 28, 10, 30, tzinfo=Z))]
        frei = lernplan.freie_zeiten(MONTAG, fenster, belegt)
        self.assertEqual([(a.time(), e.time()) for a, e in frei], [(time(9), time(10)), (time(10, 30), time(11, 30))])
        self.assertEqual(lernplan.freie_zeiten(MONTAG, fenster, [], ab=datetime(2026, 12, 28, 12, tzinfo=Z)), [])


class TestLernen(unittest.TestCase):
    def test_lernen_haengt_am_eingangstest_und_verlinkt_die_modulseite(self):
        p = lernplan.pruefungen_laden(PRUEFUNGEN)
        liste = [posten("lernen-hs", "hs", "lernen", 90, 5, frist="2027-01-26"),
                 posten("et-hs", "hs", "eingangstest", 30, frueheste="2026-12-28"),
                 posten("lernen-pm", "pm", "lernen", 90, 2, frist="2027-02-17", link=False,
                        notiz="Mit deinen Unterlagen.")]
        offene = lernplan.einheiten(liste, {}, immer, p)
        lernen_hs = next(e for e in offene if e.posten == "lernen-hs")
        self.assertIn("et-hs", lernen_hs.abhaengig_von)
        self.assertEqual(lernen_hs.link, "https://uni.meldro.de/modul/hs")
        pm = next(e for e in offene if e.posten == "lernen-pm")
        self.assertEqual((pm.link, pm.notiz), (None, "Mit deinen Unterlagen."))
        tag = lernplan.planen(MONTAG, lernplan.woche_laden(WOCHE), offene, []).tage[MONTAG]
        self.assertEqual([b.posten for b in tag][:2], ["et-hs", "lernen-hs"])
        self.assertEqual(next(b for b in tag if b.posten == "lernen-pm").notiz, "Mit deinen Unterlagen.")

    def test_blatt_zum_thema(self):
        dateien = ["CP Thema - Erzeugnisstruktur und Stücklisten.pdf", "CP Thema - Erzeugnisstruktur und Stücklisten.docx",
                   "CP Thema - Nummerung und Nummernsysteme.pdf",
                   "CP Prüfung - Vortragsgerüst - Erzeugnisstruktur und Stücklisten.pdf"]
        self.assertEqual(lernplan.blatt_fuer("Erzeugnisstruktur und Stücklisten", dateien), dateien[0])
        self.assertIsNone(lernplan.blatt_fuer("Agiles Projektmanagement mit Scrum", dateien))
        self.assertIsNone(lernplan.blatt_fuer("Stücklisten", dateien))  # ein Wort reicht nicht


class TestSchichtplan(unittest.TestCase):
    def test_nur_veroeffentlichte_schichten_der_person(self):
        with tempfile.TemporaryDirectory() as d:
            db = Path(d) / "plan.db"
            c = sqlite3.connect(db)
            c.executescript("""CREATE TABLE person (id INTEGER PRIMARY KEY, name TEXT, aktiv INTEGER);
                CREATE TABLE schicht (id INTEGER PRIMARY KEY, tag TEXT, von INTEGER, bis INTEGER, person INTEGER,
                  p_tag TEXT, p_von INTEGER, p_bis INTEGER, p_person INTEGER, p_weg INTEGER DEFAULT 0);
                INSERT INTO person VALUES (1, 'Jan', 1), (2, 'Lia', 1);
                INSERT INTO schicht VALUES (1, '2027-01-04', 600, 900, 1, '2027-01-04', 600, 900, 1, 0);
                INSERT INTO schicht VALUES (2, '2027-01-05', 1080, 1560, 1, '2027-01-05', 1080, 1560, 1, 0);
                INSERT INTO schicht VALUES (3, '2027-01-06', 600, 900, 1, NULL, NULL, NULL, NULL, 0);
                INSERT INTO schicht VALUES (4, '2027-01-07', 600, 900, 1, '2027-01-07', 600, 900, 1, 1);
                INSERT INTO schicht VALUES (5, '2027-01-08', 600, 900, 2, '2027-01-08', 600, 900, 2, 0);
                INSERT INTO schicht VALUES (6, '2026-12-01', 600, 900, 1, '2026-12-01', 600, 900, 1, 0);""")
            c.commit()
            c.close()
            zeiten = lernplan.schichten(db, "Jan", MONTAG, weg_minuten=30)
            self.assertEqual(zeiten, [
                (datetime(2027, 1, 4, 9, 30, tzinfo=Z), datetime(2027, 1, 4, 15, 30, tzinfo=Z)),
                (datetime(2027, 1, 5, 17, 30, tzinfo=Z), datetime(2027, 1, 6, 2, 30, tzinfo=Z))])  # nach Mitternacht
            with self.assertRaises(lernplan.PlanFehler):
                lernplan.schichten(db, "Niemand", MONTAG)
            with self.assertRaises(lernplan.PlanFehler):
                lernplan.schichten(Path(d) / "fehlt.db", "Jan", MONTAG)
            vorher = db.stat().st_mtime_ns
            lernplan.schichten(db, "Jan", MONTAG)
            self.assertEqual(db.stat().st_mtime_ns, vorher)  # nur lesend geöffnet


class TestKalenderdatei(unittest.TestCase):
    def test_eine_datei_mehrere_termine(self):
        b1 = lernplan.Block("1", "et", "hs", "eingangstest", "Eingangstest", datetime(2026, 12, 28, 9, tzinfo=Z),
                            datetime(2026, 12, 28, 9, 30, tzinfo=Z), 1, 1, "https://uni.meldro.de/modul/hs/ueben")
        b2 = lernplan.Block("2", "v", "cp", "vortrag", "Vortrag üben", datetime(2026, 12, 28, 14, tzinfo=Z),
                            datetime(2026, 12, 28, 14, 20, tzinfo=Z), 1, 3)
        text = lernplan.ics_tag([b1, b2], {"hs": "Holzschutz"}, datetime(2026, 12, 28, 7, tzinfo=Z))
        self.assertEqual(text.count("BEGIN:VCALENDAR"), 1)
        self.assertEqual(text.count("BEGIN:VEVENT"), 2)
        self.assertIn("DTSTART:20261228T080000Z", text)  # 9 Uhr Berlin im Winter
        self.assertIn("SUMMARY:Holzschutz: Eingangstest", text)
        self.assertIn("SUMMARY:cp: Vortrag üben", text)
        self.assertIn("METHOD:PUBLISH", text)
        self.assertTrue(text.endswith("END:VCALENDAR\r\n"))
        self.assertEqual(len({z for z in text.split("\r\n") if z.startswith("UID:")}), 2)


class TestTexte(unittest.TestCase):
    def test_zeiten(self):
        self.assertEqual(lernplan.uhr(time(14)), "14 Uhr")
        self.assertEqual(lernplan.uhr(time(9, 40)), "9:40 Uhr")
        self.assertEqual(lernplan.tag_text(MONTAG, MONTAG), "heute")
        self.assertEqual(lernplan.tag_text(MONTAG + timedelta(days=1), MONTAG), "morgen")
        self.assertEqual(lernplan.tag_text(date(2027, 1, 28), MONTAG), "Donnerstag, 28.01.")


if __name__ == "__main__":
    unittest.main()
