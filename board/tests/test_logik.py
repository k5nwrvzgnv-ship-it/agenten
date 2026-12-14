import unittest

import logik


def zustand(**teile):
    z = logik.leerer_zustand()
    z.update(teile)
    return z


class TestProjekt(unittest.TestCase):
    def test_erstes_wort(self):
        self.assertEqual(logik.projekt_aus("uni Hausarbeit gliedern"), ("uni", "Hausarbeit gliedern"))
        self.assertEqual(logik.projekt_aus("Server: Backup prüfen"), ("server", "Backup prüfen"))

    def test_schreibweisen(self):
        for wort, projekt in [("geschäft", "geschaeft"), ("Geschaeft", "geschaeft"), ("kreta", "kreta-haus"),
                              ("Kreta-Haus", "kreta-haus"), ("LIA", "lia")]:
            self.assertEqual(logik.projekt_aus(f"{wort} x")[0], projekt, wort)

    def test_ohne_projekt(self):
        self.assertEqual(logik.projekt_aus("Backup prüfen"), (None, "Backup prüfen"))
        self.assertEqual(logik.projekt_aus("unix lernen")[0], None)

    def test_knoepfe_decken_alle_projekte(self):
        self.assertEqual(set(logik.KNOEPFE.values()), set(logik.PROJEKTE.values()))
        self.assertEqual(len(logik.KNOEPFE), 5)


class TestTitel(unittest.TestCase):
    def test_erster_satz(self):
        self.assertEqual(logik.titel_aus("Backup prüfen. Dann melden."), "Backup prüfen.")
        self.assertEqual(logik.titel_aus("Erste Zeile\nzweite"), "Erste Zeile")

    def test_hoechstens_80(self):
        titel = logik.titel_aus("a" * 200)
        self.assertEqual(len(titel), 80)
        self.assertTrue(titel.endswith("…"))

    def test_leer(self):
        self.assertEqual(logik.titel_aus(""), "Ohne Titel")


class TestEinordnen(unittest.TestCase):
    def test_mit_projekt_liefern(self):
        art, e = logik.einordnen({"id": "a1", "text": "uni Folien bauen. Bis Freitag."}, zustand(), 100)
        self.assertEqual(art, "liefern")
        self.assertEqual((e["projekt"], e["titel"], e["text"]), ("uni", "Folien bauen.", "Folien bauen. Bis Freitag."))
        self.assertEqual(e["erstellt"], 100)

    def test_ohne_projekt_rueckfrage(self):
        art, text, original = logik.einordnen({"id": "a1", "text": "Backup prüfen"}, zustand(), 0)
        self.assertEqual(art, "rueckfrage")
        self.assertIn("Backup prüfen", text)
        self.assertEqual(original, "Backup prüfen")

    def test_nur_projekt_ist_leer(self):
        self.assertEqual(logik.einordnen({"id": "a1", "text": "uni"}, zustand(), 0)[0], "leer")
        self.assertEqual(logik.einordnen({"id": "a1", "text": "  "}, zustand(), 0)[0], "leer")

    def test_knopf_auf_rueckfrage(self):
        z = zustand(offen={"alt": logik.warte_eintrag("m1", "Backup prüfen")}, rueckfragen={"m1": "alt"})
        art, alt_id, e = logik.einordnen({"id": "a2", "text": "Kreta-Haus", "meldung": "m1"}, z, 50)
        self.assertEqual((art, alt_id, e["projekt"], e["text"], e["erstellt"]),
                         ("gewaehlt", "alt", "kreta-haus", "Backup prüfen", 50))

    def test_textantwort_auf_rueckfrage(self):
        z = zustand(offen={"alt": logik.warte_eintrag("m1", "X")}, rueckfragen={"m1": "alt"})
        self.assertEqual(logik.einordnen({"id": "a2", "text": "server bitte", "meldung": "m1"}, z, 0)[0], "gewaehlt")
        self.assertEqual(logik.einordnen({"id": "a2", "text": "weiß nicht", "meldung": "m1"}, z, 0)[0], "leer")

    def test_rueckfrage_schon_gewaehlt(self):
        z = zustand(rueckfragen={"m1": "alt"})
        self.assertEqual(logik.einordnen({"id": "a2", "text": "Uni", "meldung": "m1"}, z, 0),
                         ("leer", "Das Projekt ist schon gewählt."))

    def test_antwort_auf_board_meldung_wird_nachtrag(self):
        bezug = {"projekt": "lia", "id": "t7", "titel": "Reihe planen", "link": "https://b/t7", "zeit": 0}
        z = zustand(meldungen={"m9": bezug})
        art, e = logik.einordnen({"id": "a3", "text": "Bitte mit Quiz", "meldung": "m9"}, z, 0)
        self.assertEqual((art, e["projekt"], e["titel"]), ("liefern", "lia", "Nachtrag: Reihe planen"))
        self.assertIn("Bitte mit Quiz", e["text"])
        self.assertIn("https://b/t7", e["text"])

    def test_antwort_auf_ergebnis_wird_nachtrag(self):
        bezug = {"projekt": "server", "id": "t1", "titel": "T" * 80, "link": "https://b/t1", "zeit": 0}
        z = zustand(angelegt={"a0": bezug})
        art, e = logik.einordnen({"id": "a4", "text": "noch was", "bezug": "a0"}, z, 0)
        self.assertEqual((art, e["projekt"]), ("liefern", "server"))
        self.assertLessEqual(len(e["titel"]), 80)
        self.assertTrue(e["titel"].startswith("Nachtrag: "))

    def test_unbekannte_meldung_wie_neuer_auftrag(self):
        self.assertEqual(logik.einordnen({"id": "a", "text": "uni x", "meldung": "m?"}, zustand(), 0)[0], "liefern")


class TestLiefernUndWarnen(unittest.TestCase):
    def test_nur_mit_projekt_aelteste_zuerst(self):
        z = zustand(offen={"b": logik.eintrag("uni", "B", 20), "a": logik.eintrag("lia", "A", 10),
                           "w": logik.warte_eintrag("m", "W")})
        self.assertEqual([x["auftrag_id"] for x in logik.zu_liefern(z)], ["a", "b"])
        self.assertEqual(set(logik.zu_liefern(z)[0]), {"auftrag_id", "projekt", "titel", "text"})

    def test_warnen_nach_zehn_minuten_einmal(self):
        z = zustand(offen={"a": logik.eintrag("uni", "A", 0), "w": logik.warte_eintrag("m", "W")})
        self.assertEqual(logik.zu_warnen(z, 599), [])
        self.assertEqual(logik.zu_warnen(z, 600), ["a"])
        z["offen"]["a"]["gewarnt"] = True
        self.assertEqual(logik.zu_warnen(z, 9999), [])


class TestEreignis(unittest.TestCase):
    def daten(self, **mehr):
        return {"art": "pruefen", "projekt": "uni", "id": "t1", "titel": "Folien", "link": "https://jan/t1", **mehr}

    def test_pruefen(self):
        e = logik.ereignis_pruefen(self.daten())
        self.assertEqual(logik.ereignis_text(e), "Uni: Folien wartet auf dich.\nhttps://jan/t1")

    def test_frage_mit_text(self):
        e = logik.ereignis_pruefen(self.daten(art="frage", text="Welche Farbe? " + "x" * 2000))
        text = logik.ereignis_text(e)
        self.assertIn("fragt:\nWelche Farbe?", text)
        self.assertLessEqual(len(e["text"]), logik.MAX_FRAGE)

    def test_stille_arten(self):
        for art in ("gemerged", "gestartet", "dispatched"):
            self.assertIsNone(logik.ereignis_pruefen(self.daten(art=art)))

    def test_fehler(self):
        for daten in (None, [], self.daten(titel=""), self.daten(link="javascript:x"), self.daten(id=None)):
            with self.assertRaises(logik.EingabeFehler, msg=repr(daten)):
                logik.ereignis_pruefen(daten)

    def test_zahl_als_id(self):
        self.assertEqual(logik.ereignis_pruefen(self.daten(id=42))["id"], "42")

    def test_doppelt(self):
        z = zustand()
        e = logik.ereignis_pruefen(self.daten())
        self.assertFalse(logik.ist_doppelt(z, e))
        z["zuletzt"]["t1"] = logik.ereignis_schluessel(e)
        self.assertTrue(logik.ist_doppelt(z, e))
        self.assertFalse(logik.ist_doppelt(z, logik.ereignis_pruefen(self.daten(art="frage", text="neu"))))


class TestAngelegtUndAufraeumen(unittest.TestCase):
    def test_angelegt_pruefen(self):
        self.assertEqual(logik.angelegt_pruefen({"auftrag_id": "a", "id": 5, "link": "http://x/5"}),
                         {"auftrag_id": "a", "id": "5", "link": "http://x/5"})
        with self.assertRaises(logik.EingabeFehler):
            logik.angelegt_pruefen({"auftrag_id": "a", "id": "5"})

    def test_aufraeumen(self):
        alt = {"projekt": "uni", "id": "t1", "titel": "T", "link": "l", "zeit": 0}
        neu = {**alt, "id": "t2", "zeit": logik.AUFHEBEN}
        z = zustand(meldungen={"m1": alt, "m2": neu}, angelegt={"a1": alt}, zuletzt={"t1": "x", "t2": "y"},
                    rueckfragen={"m3": "weg"})
        logik.aufraeumen(z, logik.AUFHEBEN + 1)
        self.assertEqual((list(z["meldungen"]), z["angelegt"], z["zuletzt"], z["rueckfragen"]),
                         (["m2"], {}, {"t2": "y"}, {}))


if __name__ == "__main__":
    unittest.main()
