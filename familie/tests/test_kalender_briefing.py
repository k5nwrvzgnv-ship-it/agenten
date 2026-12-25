import json
import unittest
from datetime import date, datetime

from agentkit import kalender
from agentkit.kalender import ZONE, Termin

import briefing
import handbuch as hb
import kalendersicht as ks

HEUTE = date(2026, 12, 27)  # Sonntag
CFG = {"KALENDER_FAMILIE": "fam", "KALENDER_ICS_URLS": "jan", "KALENDER_LIA": "lia", "BUNDESLAND": "BE"}


def t(titel, tag, von, bis, ganztags=False):
    return Termin(datetime(2026, 12, tag, von, tzinfo=ZONE), datetime(2026, 12, tag, bis, tzinfo=ZONE), titel, "Ort", ganztags, titel)


KALENDER = {"fam": [t("Kinderarzt", 29, 9, 10)], "jan": [t("Therapie", 28, 14, 16)], "lia": [t("Konferenz", 28, 15, 18)]}


def holen(von, bis, links):
    return KALENDER[links[0]]


def laden(cfg, von, bis, person=None):
    return ks.laden(cfg, von, bis, person, holen)


class TestKalender(unittest.TestCase):
    def test_eigene_titel_bleiben_verborgen(self):
        titel = {x["wer"]: x["titel"] for x in laden(CFG, HEUTE, HEUTE)[0]}
        self.assertEqual(titel, {"Familie": "Kinderarzt", "Jan": "belegt", "Lia": "belegt"})
        self.assertEqual({x["wer"]: x["titel"] for x in laden(CFG, HEUTE, HEUTE, "Jan")[0]}["Lia"], "belegt")
        self.assertEqual({x["wer"]: x["titel"] for x in laden(CFG, HEUTE, HEUTE, "Jan")[0]}["Jan"], "Therapie")
        offen = {**CFG, "KALENDER_TITEL": "Lia"}
        self.assertEqual({x["wer"]: x["titel"] for x in laden(offen, HEUTE, HEUTE)[0]}["Lia"], "Konferenz")

    def test_kaputter_kalender_wird_genannt(self):
        def kaputt(von, bis, links):
            if links == ["lia"]:
                raise kalender.KalenderFehler("weg")
            return holen(von, bis, links)
        termine, fehlt = ks.laden({**CFG, "KALENDER_FAMILIE": ""}, HEUTE, HEUTE, None, kaputt)
        self.assertEqual((len(termine), fehlt), (1, ["Familie", "Lia"]))

    def test_beide_belegt(self):
        b = ks.beide_belegt(laden(CFG, HEUTE, HEUTE)[0])
        self.assertEqual([ks.zeit_text(x) for x in b], ["Mo 28.12. 15:00–16:00"])

    def test_jahr_bleibt_ueberschaubar(self):
        alle = [{"wer": w, "titel": x, "beginn": datetime(2027, m, 1, tzinfo=ZONE)} for w, x, m in
                (("Jan", "belegt", 1), ("Familie", "Zu", 7), ("Jan", "belegt", 7), *(("Familie", "Turnen", m) for m in range(3, 12)))]
        self.assertEqual([t["titel"] for t in ks.fuer_prompt(alle, date(2027, 2, 1))], ["belegt", "Zu"] + ["Turnen"] * 3)

    def test_eintragen(self):
        da, cfg = [], {"ICLOUD_KALENDER": "Familie"}

        def trage(titel, beginn, ende, **kw):
            if titel == "Kaputt":
                raise kalender.KalenderFehler("HTTP 500")
            if titel in da:
                raise kalender.TerminSchonDa("x")
            da.append(titel)
            self.assertIs(kw["config"], cfg)
        lesen = [ks.termin_lesen({"titel": x, "beginn": "2027-01-04", "ganztags": True}, HEUTE) for x in ("Zu", "Kaputt")]
        self.assertEqual(ks.eintragen(lesen[:1], cfg, trage), "Steht im Kalender.")
        with self.assertRaises(ks.TerminFehler) as f:
            ks.eintragen(lesen, cfg, trage)  # "Zu" steht schon: kein Fehler, kein zweiter Eintrag
        self.assertIn("1 von 2", str(f.exception))
        self.assertEqual(da, ["Zu"])
        self.assertEqual(ks.entwurf_zeile(lesen[0], HEUTE), "Mo 04.01.2027 Zu")


class TestBriefing(unittest.TestCase):
    def setUp(self):
        self.d = hb.leer()
        self.frist = hb.frist_eintragen(self.d, "Zahlen & prüfen", date(2026, 12, 31), "x", "Jan", HEUTE, zustaendig="Jan")
        self.geheim = hb.frist_eintragen(self.d, "Geschenk", date(2026, 12, 30), "x", "Jan", HEUTE, nur="Jan")
        self.wer = hb.fakt_eintragen(self.d, "zustaendig", "Lia macht Arzttermine.", "gesagt", "x", "Lia", HEUTE)
        self.s = briefing.sammeln(self.d, CFG, HEUTE, laden)

    def zeile(self, wer="offen", *beleg, text="Etwas"):
        return {"text": text, "wer": wer, "beleg": list(beleg)}

    def test_ohne_privates(self):
        self.assertNotIn("Geschenk", briefing.prompt(self.s, HEUTE) + briefing.schlicht(self.s, "", HEUTE))
        self.assertNotIn("Therapie", briefing.prompt(self.s, HEUTE))

    def test_unbestaetigter_schliesstag_steht_im_briefing(self):
        entwurf = {"daten": {"termine": [ks.termin_lesen({"titel": x, "beginn": b, "ganztags": True}, HEUTE)
                                         for x, b in (("Kita zu", "2026-12-29"), ("Sommer", "2027-07-19"))]}}
        s = briefing.sammeln(hb.leer(), {}, HEUTE, lambda *a: ([], []), [entwurf])
        self.assertIn("[V1] Di 29.12. Kita zu [noch nicht bestätigt]", briefing.prompt(s, HEUTE))
        self.assertIn("Kita zu [noch", briefing.schlicht(s, "", HEUTE))
        self.assertNotIn("Sommer", briefing.prompt(s, HEUTE))
        self.assertIn("V1", briefing.kennungen(s))

    def test_nur_belegte_zeilen(self):
        b, raus = briefing.pruefen(json.dumps({"lage": "Ruhig.", "woche": [
            self.zeile("offen", "T3"), self.zeile("offen"), self.zeile("offen", "T99"), "x"]}), self.s)
        self.assertEqual((len(b["woche"]), len(raus)), (1, 3))

    def test_zustaendig_nur_mit_grundlage(self):
        b, _ = briefing.pruefen(json.dumps({"lage": "x", "vorbereiten": [
            self.zeile("Jan", self.frist["id"]), self.zeile("Lia", self.frist["id"]), self.zeile("Lia", "T3"),
            self.zeile("Lia", "T3", self.wer["id"])]}), self.s)
        self.assertEqual([z["wer"] for z in b["vorbereiten"]], ["Jan", "offen", "offen", "Lia"])

    def test_beide_nur_beim_absprechen(self):
        b, _ = briefing.pruefen(json.dumps({"lage": "x", "woche": [self.zeile("beide", "S1")], "entscheiden": [self.zeile("beide", "S1")]}), self.s)
        self.assertEqual((b["woche"][0]["wer"], b["entscheiden"][0]["wer"]), ("offen", "beide"))

    def test_html_maskiert(self):
        b, _ = briefing.pruefen(json.dumps({"lage": "A < B", "vorbereiten": [self.zeile("Jan", self.frist["id"], text="<b>x")]}), self.s)
        text = briefing.html(b, self.s, "Wie heißt sie?")
        self.assertIn("A &lt; B", text)
        self.assertIn("• &lt;b&gt;x <i>Jan</i>", text)
        self.assertIn("Eure Woche 28.12. bis 03.01.", text)

    def test_schlicht_ohne_claude(self):
        text = briefing.schlicht(self.s, "", HEUTE)
        for teil in ("Kinderarzt", "15:00–16:00", "Zahlen &amp; prüfen", "Neujahr"):
            self.assertIn(teil, text)

    def test_wann(self):
        def dran(tag, stunde, letztes=None):
            return briefing.dran(datetime(2026, 12, tag, stunde), letztes)
        self.assertTrue(dran(27, 19) and dran(28, 8) and dran(27, 19, "2026-12-20"))
        self.assertFalse(dran(27, 13) or dran(28, 13) or dran(26, 19) or dran(27, 19, "2026-12-27") or dran(28, 8, "2026-12-27"))
        self.assertEqual({briefing.sonntag_zu(datetime(2026, 12, t, 9)) for t in (27, 28)}, {"2026-12-27"})


if __name__ == "__main__":
    unittest.main()
