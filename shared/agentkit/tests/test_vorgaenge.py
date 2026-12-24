import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from agentkit import sprache, vorgaenge

TAG = datetime(2026, 12, 28, 10, 0).astimezone()


class VorgaengeTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.basis = Path(tmp.name) / "vorgaenge"
        self.post = []

    def stoerung(self, schluessel="pruefung:nacht", **kw):
        return vorgaenge.stoerung(schluessel, "Die Prüfung ist rot", "Ein Test klappt nicht.", basis=self.basis, **kw)

    def zustellen(self, jetzt=TAG):
        return vorgaenge.zustellen(jetzt, self.basis, self.post.append)

    def test_24_naechte_ein_vorgang_eine_meldung(self):
        for nacht in range(24):
            self.stoerung(details=f"Nacht {nacht}")
            self.zustellen(TAG + timedelta(hours=nacht / 10))
        self.assertEqual(len(vorgaenge.offene(self.basis)), 1)
        v = vorgaenge.finde("pruefung:nacht", self.basis)
        self.assertEqual((v["anzahl"], v["details"]), (24, "Nacht 23"))
        self.assertEqual(len(self.post), 1)

    def test_erinnerung_hoechstens_einmal_je_woche(self):
        self.stoerung()
        for tag in range(24):
            self.zustellen(TAG + timedelta(days=tag))
        self.assertEqual(len(self.post), 1 + 3)  # neu, dann nach 7, 14 und 21 Tagen
        self.assertIn("noch offen", self.post[1])

    def test_ruhezeit_wartet_bis_morgens(self):
        self.stoerung()
        self.assertEqual(self.zustellen(TAG.replace(hour=4)), 0)
        self.assertEqual(self.zustellen(TAG.replace(hour=23)), 0)
        self.assertEqual(self.zustellen(TAG.replace(hour=7)), 1)

    def test_ende_mit_nachweis_wird_einmal_gemeldet(self):
        self.stoerung()
        self.zustellen()
        vorgaenge.behoben("pruefung:nacht", "Alle Tests grün.", self.basis)
        self.zustellen()
        self.zustellen()
        self.assertEqual(len(self.post), 2)
        self.assertIn("Alle Tests grün.", self.post[1])
        self.assertEqual(vorgaenge.offene(self.basis), [])

    def test_nachts_gekommen_und_gegangen_bleibt_still(self):
        self.stoerung()
        vorgaenge.behoben("pruefung:nacht", "Zweiter Lauf grün.", self.basis)
        self.assertEqual(self.zustellen(), 0)
        self.assertEqual(self.post, [])

    def test_nach_dem_ende_beginnt_ein_neuer_vorgang(self):
        erster = self.stoerung()["id"]
        vorgaenge.behoben("pruefung:nacht", "grün", self.basis)
        self.assertNotEqual(self.stoerung()["id"], erster)

    def test_ohne_nachweis_kein_ende(self):
        self.stoerung()
        with self.assertRaises(vorgaenge.VorgangFehler):
            vorgaenge.behoben("pruefung:nacht", " ", self.basis)
        self.assertIsNone(vorgaenge.behoben("gibt:es:nicht", "grün", self.basis))

    def test_scheitert_die_meldung_kommt_sie_beim_naechsten_mal(self):
        self.stoerung()

        def kaputt(_):
            raise OSError("voll")
        with self.assertRaises(OSError):
            vorgaenge.zustellen(TAG, self.basis, kaputt)
        self.assertEqual(self.zustellen(), 1)

    def test_eingaben(self):
        for schluessel in ("", "../x", "Groß", "a b"):
            with self.assertRaises(vorgaenge.VorgangFehler):
                self.stoerung(schluessel)
        with self.assertRaises(vorgaenge.VorgangFehler):
            vorgaenge.aendern(self.stoerung()["id"], self.basis, quatsch=1)

    def test_sprache(self):
        self.stoerung(tun="Sieh dir den Vorschlag an.")
        self.zustellen()
        self.zustellen(TAG + timedelta(days=8))
        vorgaenge.behoben("pruefung:nacht", "Alle Tests sind wieder grün.", self.basis)
        self.zustellen(TAG + timedelta(days=9))
        for text in self.post:
            self.assertEqual(sprache.pruefen(text, sprache.JAN), [], text)


if __name__ == "__main__":
    unittest.main()
