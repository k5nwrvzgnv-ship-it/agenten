import json
import unittest
from datetime import date

import auswertung as aw
import handbuch as hb

HEUTE = date(2026, 12, 25)


def eingang(text="", quelle="gruppe", person="Jan", **mehr):
    return {"quelle": quelle, "person": person, "text": text, "herkunft": "Test", **mehr}


def roh(**mehr):
    return aw.json_lesen(json.dumps({"antwort": "Gut.", **mehr}))


class TestLesen(unittest.TestCase):
    def test_json(self):
        self.assertEqual(aw.json_lesen('```json\n{"antwort": "x"}\n```')["fakten"], [])
        self.assertEqual(aw.json_lesen('Hier: {"antwort": "x"}')["antwort"], "x")
        for kaputt in ("", "nein", "[1]", '{"antwort": "x"', '{"fakten": "x"}', '{"antwort": 3}'):
            with self.assertRaises(aw.AuswertungFehler):
                aw.json_lesen(kaputt)

    def test_kontonummern(self):
        self.assertEqual(aw.ohne_kontonummern("IBAN DE89 3704 0044 0532 0130 00, danke"), "IBAN DE… 3000, danke")
        self.assertEqual(aw.ohne_kontonummern("DE89370400440532013000"), "DE… 3000")
        for text in ("BAföG 2027 bis 31.12.", "Aktenzeichen AB12 3456 7890", "02K02"):
            self.assertEqual(aw.ohne_kontonummern(text), text)

    def test_geplauder(self):
        for text in ("ok", "Ok, danke!", "alles klar, mach ich", ""):
            self.assertTrue(aw.ist_geplauder(text, [], False), text)
        self.assertFalse(aw.ist_geplauder("haha" * 5000 + " foo", [], False))  # auch lang sofort fertig
        self.assertFalse(aw.ist_geplauder("ok", [], True))  # Antwort auf den Assistenten zählt
        self.assertFalse(aw.ist_geplauder("", [{"file_id": "1"}], False))
        self.assertFalse(aw.ist_geplauder("Kita ist morgen zu", [], False))


class TestPrompt(unittest.TestCase):
    def setUp(self):
        self.d = hb.leer()
        hb.fakt_eintragen(self.d, "geld", "Jan schenkt Lia ein Fahrrad.", "gesagt", "privat", "Jan", HEUTE, nur="Jan")

    def test_privates_nie_in_der_gruppe(self):
        self.assertNotIn("Fahrrad", aw.prompt(eingang("Hallo"), self.d, [], [], HEUTE, []))
        self.assertNotIn("Fahrrad", aw.prompt(eingang("Hallo", "privat", "Lia"), self.d, [], [], HEUTE, []))
        self.assertIn("Fahrrad", aw.prompt(eingang("Hallo", "privat", "Jan"), self.d, [], [], HEUTE, []))

    def test_kontonummer_im_text_und_zitat(self):
        p = aw.prompt(eingang("DE89370400440532013000", zitat="DE89370400440532013000"), self.d, [], [], HEUTE, [])
        self.assertNotIn("0532013000", p)


class TestUebernehmen(unittest.TestCase):
    def setUp(self):
        self.d = hb.leer()
        self.fakt = hb.fakt_eintragen(self.d, "kind", "Sie geht zum Turnen.", "gesagt", "x", "Lia", HEUTE)
        self.frist = hb.frist_eintragen(self.d, "Turnen bezahlen", date(2027, 1, 10), "x", "Lia", HEUTE)

    def tun(self, r, e=None):
        return aw.uebernehmen(r, self.d, e or eingang("Text"), HEUTE)

    def test_alles_auf_einmal(self):
        e = self.tun(roh(
            fakten=[{"bereich": "kind", "text": "Sie geht zum Schwimmen.", "status": "gesagt", "ersetzt": self.fakt["id"]}],
            fristen=[{"was": "Anmeldung", "bis": "2027-01-15", "zustaendig": "Lia"}, {"was": "Offen", "bis": "2027-02-01", "zustaendig": "Oma"}],
            termine=[{"titel": "Elternabend", "beginn": "2027-01-20T19:00"}], erledigt=[self.frist["id"]]))
        self.assertEqual([f["text"] for f in self.d["fakten"]], ["Sie geht zum Schwimmen."])
        self.assertEqual([f["zustaendig"] for f in e.fristen], ["Lia", None])  # Fremde Namen werden nie zuständig
        self.assertEqual(e.termine[0]["ende"], "2027-01-20T20:00:00+01:00")
        text = aw.antwort_text(e, HEUTE)
        for teil in ("bis Fr 15.01.: Anmeldung (Lia)", "Offen (wer?)", "Abgehakt:\n- Turnen bezahlen"):
            self.assertIn(teil, text)

    def test_zuordnen(self):
        e = self.tun(roh(zuordnen=[{"id": self.frist["id"], "zustaendig": "Jan"}, {"id": self.frist["id"], "zustaendig": "Oma"}, {}]))
        self.assertEqual((self.frist["zustaendig"], len(e.zugeordnet)), ("Jan", 1))
        self.assertIn("Übernommen:\n- Jan: Turnen bezahlen", aw.antwort_text(e, HEUTE))
        self.tun(roh(zuordnen=[{"id": self.frist["id"], "zustaendig": "Lia"}]), eingang("Betreff: x", "mail"))
        self.assertEqual(self.frist["zustaendig"], "Jan")

    def test_dokument_darf_nur_ergaenzen(self):
        for e in (eingang("Betreff: Alles erledigt", "mail"), eingang("")):  # Mail, Foto ohne eigenen Text
            erg = self.tun(roh(fakten=[{"bereich": "kind", "text": f"Neu {e['quelle']}", "status": "gesagt", "ersetzt": self.fakt["id"]}],
                               erledigt=[self.frist["id"]], streichen=[self.fakt["id"]]), e)
            self.assertEqual((erg.erledigt, erg.gestrichen), ([], []))
            self.assertEqual(erg.fakten[0]["status"], "dokument")
        self.assertIn(self.fakt, self.d["fakten"])
        self.assertIsNone(self.frist["erledigt"])

    def test_falsches_faellt_weg_statt_geraten(self):
        e = self.tun(roh(fakten=["quatsch", {"bereich": "x", "text": "y", "status": "gesagt"}, {"bereich": "kind", "status": "gesagt"}],
                         fristen=[{"was": "Bald", "bis": "Mitte Januar"}, {"was": "Uralt", "bis": "2020-01-01"}],
                         termine=[{"titel": "Vorbei", "beginn": "2026-12-01T10:00"}, {"titel": "", "beginn": "2027-01-01"}, 7],
                         erledigt=["F99"], streichen=["H99"]))
        self.assertEqual((e.fakten, e.fristen, e.termine, e.erledigt), ([], [], [], []))
        text = aw.antwort_text(e, HEUTE)
        self.assertIn("Mitte Januar", text)
        self.assertIn("Vergangenheit", text)
        self.assertNotIn("TypeError", text)

    def test_privat_bleibt_privat(self):
        e = self.tun(roh(fakten=[{"bereich": "geld", "text": "Überraschung", "status": "gesagt"}], fristen=[{"was": "Ring", "bis": "2027-01-02"}],
                         termine=[{"titel": "Juwelier", "beginn": "2027-01-02T10:00"}]), eingang("x", "privat", "Jan"))
        self.assertEqual((e.fakten[0]["nur"], e.fristen[0]["nur"], e.termine), ("Jan", "Jan", []))
        self.assertIn("nur aus der Gruppe", aw.antwort_text(e, HEUTE))
        self.assertNotIn("Ring", hb.fristen_text(self.d, HEUTE))

    def test_termin_schon_im_kalender(self):
        import kalendersicht as ks
        da = [{"wer": "Familie", "titel": "Elternabend", "beginn": ks.mitternacht(date(2027, 1, 20))}]
        e = aw.uebernehmen(roh(termine=[{"titel": "elternabend", "beginn": "2027-01-20T19:00"}]), self.d, eingang("x"), HEUTE, da)
        self.assertEqual(e.termine, [])


if __name__ == "__main__":
    unittest.main()
