import stat
import tempfile
import unittest
from datetime import date
from pathlib import Path

import fragen
import handbuch as hb

HEUTE = date(2026, 12, 25)


def fakt(d, text, bereich="kind", status="gesagt", **kw):
    return hb.fakt_eintragen(d, bereich, text, status, "Test", "Jan", HEUTE, **kw)


class TestFakten(unittest.TestCase):
    def setUp(self):
        self.d = hb.leer()

    def test_eintragen_doppelt_und_ersetzen(self):
        a = fakt(self.d, "Die Kita schließt um 16 Uhr.", "betreuung")
        self.assertIsNone(fakt(self.d, "die Kita schließt um 16 Uhr", "betreuung"))
        b = fakt(self.d, "Die Kita schließt um 17 Uhr.", "betreuung", ersetzt=a["id"])
        self.assertEqual([f["id"] for f in self.d["fakten"]], [b["id"]])
        self.assertEqual(self.d["alt"][0]["id"], a["id"])  # nichts geht verloren
        self.assertIn("17 Uhr", self.d["alt"][0]["grund"])

    def test_ungueltiges_wird_abgelehnt(self):
        for bereich, text, status in (("quatsch", "x", "gesagt"), ("kind", " ", "gesagt"), ("kind", "x", "sicher")):
            with self.assertRaises(hb.HandbuchFehler):
                fakt(self.d, text, bereich, status)
        self.assertEqual(self.d["fakten"], [])

    def test_privates_sieht_nur_die_person(self):
        geheim = fakt(self.d, "Lia bekommt zum Geburtstag ein Fahrrad.", "geld", nur="Jan")
        fakt(self.d, "Lia ist Lehrerin.", "personen")
        self.assertNotIn("Fahrrad", hb.fakten_text(self.d))
        self.assertNotIn("Fahrrad", hb.fakten_text(self.d, "Lia", mit_id=True))
        self.assertIn("Fahrrad", hb.fakten_text(self.d, "Jan"))
        for person in (None, "Lia"):  # auch nicht über die Kennung
            with self.assertRaises(hb.HandbuchFehler):
                hb.fakt_streichen(self.d, geheim["id"], person, HEUTE, "x")

    def test_status_steht_dabei(self):
        fakt(self.d, "Der Vertrag endet im Mai.", "vertraege", "vermutet")
        self.assertIn("vermutet, bitte prüfen", hb.fakten_text(self.d))


class TestFristen(unittest.TestCase):
    def setUp(self):
        self.d = hb.leer()

    def frist(self, was, bis, **kw):
        return hb.frist_eintragen(self.d, was, bis, "Test", "Jan", kw.pop("heute", HEUTE), **kw)

    def test_reihenfolge_faellig_erledigt(self):
        spaet, frueh = self.frist("Steuer", date(2027, 7, 31)), self.frist("BAföG", date(2026, 12, 31))
        self.assertEqual([f["id"] for f in hb.fristen(self.d)], [frueh["id"], spaet["id"]])
        self.assertEqual([f["id"] for f in hb.faellig(self.d, HEUTE, 30)], [frueh["id"]])
        self.assertIsNone(self.frist("bafög", date(2026, 12, 31)))
        hb.frist_erledigen(self.d, frueh["id"], None, HEUTE)
        self.assertEqual(hb.faellig(self.d, HEUTE, 30), [])
        with self.assertRaises(hb.HandbuchFehler):
            hb.frist_erledigen(self.d, frueh["id"], None, HEUTE)

    def test_erinnern_je_stufe_einmal(self):
        self.frist("Anmeldung", date(2027, 1, 5), heute=date(2026, 12, 20))
        tage = [t for t in range(20, 32) if hb.erinnern(self.d, date(2026, 12, t))]
        tage += [31 + t for t in range(1, 8) if hb.erinnern(self.d, date(2027, 1, t))]
        self.assertEqual(tage, [29, 35])  # 7 Tage und 1 Tag vorher

    def test_kurzfristige_frist_nur_eine_erinnerung(self):
        self.frist("Morgen abgeben", date(2026, 12, 27))
        self.assertEqual(hb.erinnern(self.d, HEUTE), [])  # gerade erst eingetragen
        self.assertEqual(len(hb.erinnern(self.d, date(2026, 12, 26))), 1)
        self.assertEqual(hb.erinnern(self.d, date(2026, 12, 27)), [])


class TestDatei(unittest.TestCase):
    def test_rechte_und_ausnahme_laesst_alte_fassung(self):
        datei = Path(tempfile.mkdtemp()) / "data" / "handbuch.json"
        with hb.bearbeiten(datei) as d:
            fakt(d, "Eins")
        self.assertEqual(stat.S_IMODE(datei.stat().st_mode), 0o600)
        with self.assertRaises(RuntimeError), hb.bearbeiten(datei) as d:
            fakt(d, "Zwei")
            raise RuntimeError
        self.assertEqual([f["text"] for f in hb.lesen(datei)["fakten"]], ["Eins"])


class TestFragen(unittest.TestCase):
    def test_katalog(self):
        self.assertEqual(len(fragen.NACH_SCHLUESSEL), len(fragen.FRAGEN))
        self.assertTrue(all(b in hb.BEREICHE for _, b, _ in fragen.FRAGEN))

    def test_naechste(self):
        self.assertEqual(fragen.naechste({})[0], "kind_alter")
        self.assertEqual(fragen.naechste({"kind_alter": "egal"})[0], "betreuung")
        self.assertIsNone(fragen.naechste(dict.fromkeys(fragen.NACH_SCHLUESSEL, "beantwortet")))

    def test_spaeter_und_egal(self):
        self.assertTrue(fragen.ist_spaeter("Später!") and fragen.ist_egal("egal"))
        self.assertFalse(fragen.ist_spaeter("später als 17 Uhr") or fragen.ist_egal("Keine Allergien bekannt"))


if __name__ == "__main__":
    unittest.main()
