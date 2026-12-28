"""Gesprächsbuch und Stille in Telegram: während eines Anrufs und danach kommt von selbst nichts zum Lernen."""

import json
import unittest
from datetime import date

import anruf
import lernplan
import schleifen
import unterricht
from tests.test_grundlagen import text as grundlage
from tests.test_lernen import WOCHE, Ablage, zeit


class TestBuch(unittest.TestCase):
    def setUp(self):
        self.buch = {"gespraech": None, "tage": {}}

    def test_gespraech_beginnt_laeuft_weiter_und_endet(self):
        g = anruf.gespraech(self.buch, zeit("2026-12-29T10:00"))
        g["karten"], g["gewusst"], g["themen"] = 5, 4, ["Fäuletypen"]
        self.assertIs(anruf.gespraech(self.buch, zeit("2026-12-29T10:20")), g)
        self.assertEqual(anruf.minuten(anruf.beenden(self.buch)), 20)
        self.assertIsNone(self.buch["gespraech"])
        self.assertEqual(self.buch["tage"]["2026-12-29"], {
            "minuten": 20, "karten": 5, "gewusst": 4, "muendlich": 0, "themen": ["Fäuletypen"], "tests": []})
        self.assertIsNone(anruf.beenden(self.buch))

    def test_ohne_verabschiedung_endet_es_mit_dem_letzten_befehl(self):
        anruf.gespraech(self.buch, zeit("2026-12-29T10:00"))["karten"] = 3
        anruf.gespraech(self.buch, zeit("2026-12-29T10:15"))
        self.assertTrue(anruf.laeuft(self.buch, zeit("2026-12-29T10:44")))
        self.assertFalse(anruf.laeuft(self.buch, zeit("2026-12-29T10:45")))
        neu = anruf.gespraech(self.buch, zeit("2026-12-29T14:00"))
        self.assertEqual((neu["beginn"][11:16], neu["karten"]), ("14:00", 0))
        self.assertEqual(self.buch["tage"]["2026-12-29"]["minuten"], 15)
        neu["karten"] = 2
        self.assertEqual(anruf.des_tages(self.buch, date(2026, 12, 29))["karten"], 5)

    def test_nur_angerufen_ist_nicht_gelernt(self):
        anruf.gespraech(self.buch, zeit("2026-12-29T10:00"))
        self.assertFalse(anruf.gelernt(self.buch, date(2026, 12, 29)))
        self.assertTrue(anruf.still(self.buch, zeit("2026-12-29T10:10"), anruf.OHNE_ANRUF))
        self.assertFalse(anruf.still(self.buch, zeit("2026-12-29T11:00"), anruf.OHNE_ANRUF))

    def test_still_je_nach_einstellung(self):
        anruf.gespraech(self.buch, zeit("2026-12-29T10:00"))["muendlich"] = 1
        spaeter = zeit("2026-12-29T14:00")
        self.assertTrue(anruf.still(self.buch, spaeter, anruf.OHNE_ANRUF))
        self.assertFalse(anruf.still(self.buch, spaeter, anruf.IMMER))
        self.assertTrue(anruf.still({"gespraech": None, "tage": {}}, spaeter, anruf.NIE))
        self.assertFalse(anruf.still(self.buch, zeit("2026-12-30T10:00"), anruf.OHNE_ANRUF))


class TestTelegramStill(Ablage):
    def setUp(self):
        super().setUp()
        for modul, texte in (("hs", [grundlage("pilze"), grundlage("gk")]), ("cp", [grundlage("stueck")])):
            (self.lernen / modul / "grundlagen.json").write_text(json.dumps({"grundlagen": texte}))
        self.schritt("2026-12-28T07:30")

    def woche(self, **mehr):
        (self.lernen / "woche.json").write_text(json.dumps(WOCHE | mehr, ensure_ascii=False))

    def angerufen(self, von: str, bis: str, **was) -> None:
        buch = anruf.lesen(self.lernen)
        anruf.gespraech(buch, zeit(von)).update(was)
        anruf.gespraech(buch, zeit(bis))
        anruf.schreiben(self.lernen, buch)

    def test_waehrend_des_anrufs_kommt_nichts(self):
        self.angerufen("2026-12-28T08:50", "2026-12-28T09:00")
        self.assertEqual(self.schritt("2026-12-28T09:01"), [])  # sonst käme die Einladung zum Test
        self.assertEqual(len(self.schritt("2026-12-28T09:29")), 0)

    def test_nur_kurz_probiert_dann_geht_telegram_weiter(self):
        self.angerufen("2026-12-28T08:30", "2026-12-28T08:31")
        self.assertIn("Eingangstest", self.schritt("2026-12-28T09:02")[0]["text"])

    def test_nach_dem_lernen_im_gespraech_still_und_kein_ausfall(self):
        self.angerufen("2026-12-28T10:00", "2026-12-28T10:25", karten=6)
        self.assertEqual(self.schritt("2026-12-28T12:30"), [])
        self.assertTrue(schleifen.abfrage_gelaufen(self.json("schleifen.json"), date(2026, 12, 28), "12:30"))
        abend = self.schritt("2026-12-28T20:30")[0]["text"]
        self.assertIn("Im Gespräch gelernt: 25 Minuten.", abend)
        self.assertNotIn("Nicht gelaufen", abend)

    def test_am_naechsten_tag_ohne_anruf_kommt_wieder_etwas(self):
        self.angerufen("2026-12-28T10:00", "2026-12-28T10:25", karten=6)
        self.schritt("2026-12-29T07:30")
        self.assertTrue(self.schritt("2026-12-29T09:00"))

    def test_immer_heisst_nur_waehrend_des_anrufs_still(self):
        self.woche(telegram_lernen="immer")
        self.angerufen("2026-12-28T12:10", "2026-12-28T12:25", karten=6)
        self.assertEqual(self.schritt("2026-12-28T12:30"), [])
        self.assertTrue(self.schritt("2026-12-28T13:00"))

    def test_nie_heisst_nur_plan_und_rueckblick(self):
        self.woche(telegram_lernen="nie")
        plan = self.schritt("2026-12-29T07:30")
        self.assertIn("Tests, Grundlagen und Karten machst du im Gespräch: Claude-App am Rechner", plan[0]["text"])
        self.assertNotIn("kannst du auch anrufen", plan[0]["text"])
        for uhr in ("09:00", "12:30", "14:00", "18:00"):
            self.assertEqual(self.schritt(f"2026-12-29T{uhr}"), [])
        abend = self.schritt("2026-12-29T20:30")
        self.assertEqual(len(abend), 1)
        self.assertNotIn("Karten gab es heute nicht", abend[0]["text"])

    def test_nie_was_jan_antippt_bekommt_eine_antwort(self):
        self.woche(telegram_lernen="nie")
        plan = self.schritt("2026-12-29T07:30")[0]
        self.assertIn("Test starten", self.klick("2026-12-29T09:00", "Starten: Eingangstest CP", plan["id"])[0].replace("gestartet", "starten"))
        for _ in range(2):
            self.klick("2026-12-29T09:01", "Antwort zeigen")
            neu = self.klick("2026-12-29T09:02", "Gut")[1]
        self.assertIn("Eingangstest CP: 2 von 2 gewusst", neu[0]["text"])
        lauf = self.lauf("2026-12-29T10:00")
        lauf.grundlage_abschliessen("cp", "stueck", "sitzt")
        self.assertIn("Karten zu dem Thema sind frei, du übst sie im Gespräch.", self.gemeldet[-1]["text"])

    def test_im_gespraech_liegen_gebliebener_test_steht_nur_im_rueckblick(self):
        self.woche(telegram_lernen="nie")
        g = unterricht.Gespraech(self.lernen, zeit("2026-12-28T09:00"), belegt=lambda j: False, termine=lambda a, b: [],
                                 melden=self.melden, entwuerfe=lambda: [])
        unterricht.ausfuehren(g, "test", ["cp"])
        unterricht.ausfuehren(g, "bewerten", ["1=gut"])
        for uhr in ("09:30", "10:15"):  # eine Stunde nach Beginn zählt das Teilergebnis
            self.assertEqual(self.schritt(f"2026-12-28T{uhr}"), [])
        self.assertIsNone(self.json("sitzung.json")["aktiv"])
        self.assertIn("Test CP: 1 von 1 gewusst", self.schritt("2026-12-28T20:30")[0]["text"])

    def test_unbekannte_einstellung_faellt_auf(self):
        with self.assertRaises(lernplan.PlanFehler):
            lernplan.woche_laden(WOCHE | {"telegram_lernen": "manchmal"})

    def test_plan_nennt_den_anruf(self):
        self.assertIn("Zum Lernen kannst du auch anrufen", self.gemeldet[0]["text"])
