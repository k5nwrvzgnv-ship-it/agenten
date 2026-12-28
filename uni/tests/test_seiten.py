import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

import seiten


def eintrag(quelle, titel, text, bild=False, datei=None):
    kuerzel, seite = quelle.rsplit(" S. ", 1) if " S. " in quelle else (quelle, None)
    return {"quelle": quelle, "kuerzel": kuerzel, "seite": int(seite) if seite else None, "datei": datei,
            "titel": titel, "text": text, "bild": bild}


EINTRAEGE = [
    eintrag("IHS Folien S. 86", "Holzzerstörende Pilze – Aufbau",
            "Sporen, Hyphen, Mycel, Fruchtkörper. Strangmycel dient dem Transport der Nährstoffe.", True, "a/86.jpg"),
    eintrag("IHS Folien S. 90", "Echter Hausschwamm",
            "Die Stränge des Echten Hausschwamms werden bis daumendick und leiten Wasser über Meter.", True, "a/90.jpg"),
    eintrag("Bestimmungskasten Nr. 14", "Braunfäule mit Würfelbruch",
            "Cellulose abgebaut, Lignin bleibt; das Holz zerfällt in Würfel.", True, "f/14.jpg"),
    eintrag("SHB 01 S. 12", "Braunfäule und Weißfäule",
            "Bei Braunfäule entsteht ein Würfelbruch, Weißfäule macht das Holz hell und faserig.", False, "s/12.jpg"),
    eintrag("BP3a Stücklisten S. 30", "Strukturstückliste",
            "Die Strukturstückliste zeigt alle Baugruppen und Teile mit ihren Fertigungsstufen.", True, "b/30.jpg"),
    eintrag("BP3a Stücklisten S. 31", "Mengenübersichtsstückliste",
            "Die Mengenübersichtsstückliste listet jedes Teil nur einmal mit der Gesamtmenge.", False, "b/31.jpg"),
    eintrag("CAM Kette S. 5", "Wandelemente im CAD",
            "Jedes Wandelement bekommt Layer für Beplankung, Ständer und Dämmung.", True, "c/5.jpg"),
    eintrag("BP1 Organisation S. 40", "Matrixorganisation",
            "In der Matrixorganisation kreuzen sich Funktionen und Projekte.", True, "o/40.jpg"),
    eintrag("BP1 Organisation S. 41", "Linienorganisation",
            "Jede Stelle hat genau einen Vorgesetzten. Anders als die Matrixorganisation.", True, "o/41.jpg"),
    eintrag("BFH DL 260914 S. 3", "Also heute geht es um Organisation",
            "Also heute geht es um Organisation, die Matrixorganisation kommt später, ähm, nächste Woche.", False),
]


class TestWortformen(unittest.TestCase):
    def test_stamm_und_umlaute(self):
        self.assertEqual(seiten.woerter("Stränge"), seiten.woerter("Strang"))
        self.assertEqual(seiten.woerter("Hausschwamms"), seiten.woerter("hausschwamm"))
        self.assertEqual(seiten.woerter("Stücklisten"), seiten.woerter("STÜCKLISTE"))
        self.assertEqual(seiten.woerter("Zapfens"), seiten.woerter("Zapfen"))
        self.assertEqual(seiten.woerter("Holz"), ["holz"])

    def test_kurzname_und_kuerzel(self):
        self.assertEqual(seiten.kurzname("BP3a Stücklisten"), "bp3a-stuecklisten")
        self.assertEqual(seiten.kurzname("DIN EN 1995-1-1/NA"), "din-en-1995-1-1-na")
        self.assertEqual(seiten.kuerzel_schluessel("SHB_01"), seiten.kuerzel_schluessel("SHB 01"))

    def test_stellen_aufloesen(self):
        self.assertEqual(seiten.stellen_aufloesen("IHS Folien S. 86-87; DIN 68800-4 S. 12, Abschn. 8"),
                         ["IHS Folien S. 86", "IHS Folien S. 87", "DIN 68800-4 S. 12"])
        register = {"shb 01": "SHB 01"}
        self.assertEqual(seiten.stellen_aufloesen(["SHB_01 S. 19", "Unbekannt S. 3", "Lösungsblatt"], register),
                         ["SHB 01 S. 19"])


class TestSuche(unittest.TestCase):
    def ersten(self, anfrage, **kw):
        treffer = seiten.suchen(EINTRAEGE, anfrage, **kw)
        return treffer[0]["quelle"] if treffer else None

    def test_treffer_aufbau(self):
        t = seiten.suchen(EINTRAEGE, "Hausschwamm Stränge")[0]
        self.assertEqual(set(t), {"quelle", "datei", "titel", "auszug", "bild"})
        self.assertEqual(t["quelle"], "IHS Folien S. 90")
        self.assertEqual(t["datei"], "a/90.jpg")
        self.assertTrue(t["bild"])

    def test_wortformen_und_fuellwoerter(self):
        self.assertEqual(self.ersten("zeig mir mal ein Bild von den Strängen vom Hausschwamm"), "IHS Folien S. 90")
        self.assertEqual(self.ersten("wie sieht ein WÜRFELBRUCH aus", nur_bilder=True), "Bestimmungskasten Nr. 14")
        self.assertEqual(self.ersten("wurfelbruch", nur_bilder=True), "Bestimmungskasten Nr. 14")

    def test_zusammengesetzte_woerter_und_englisch(self):
        # Anfragewort in einem längeren Wort des Textes
        self.assertEqual(self.ersten("Stückliste mit Stufen"), "BP3a Stücklisten S. 30")
        # Kompositum der Anfrage, das so im Text nicht steht
        self.assertEqual(self.ersten("die Layer beim Wandelement"), "CAM Kette S. 5")
        self.assertEqual(self.ersten("Schichten Wandelement"), "CAM Kette S. 5")

    def test_hoerfehler(self):
        self.assertEqual(self.ersten("Matrixorganisatoin"), "BP1 Organisation S. 40")

    def test_nur_bilder(self):
        alle = seiten.suchen(EINTRAEGE, "Matrixorganisation", anzahl=5)
        self.assertIn("BFH DL 260914 S. 3", [t["quelle"] for t in alle])
        bilder = seiten.suchen(EINTRAEGE, "Matrixorganisation", anzahl=5, nur_bilder=True)
        self.assertTrue(bilder and all(t["bild"] for t in bilder))
        self.assertNotIn("BFH DL 260914 S. 3", [t["quelle"] for t in bilder])

    def test_norm_nur_wenn_die_tabelle_gefragt_ist(self):
        seiten_ = [eintrag("DIN 68800-1 S. 16", "Splintholz und Kernholz", "Splintholz Kernholz Tabelle", True, "n/16.jpg"),
                   eintrag("IHS Folien S. 22", "Verkernung", "Splintholz und Kernholz im Querschnitt", True, "a/22.jpg")]
        self.assertEqual(seiten.suchen(seiten_, "Splintholz und Kernholz", nur_bilder=True)[0]["quelle"], "IHS Folien S. 22")
        self.assertEqual(seiten.suchen(seiten_, "Tabelle Splintholz Kernholz", nur_bilder=True)[0]["quelle"], "DIN 68800-1 S. 16")

    def test_titelfolie_kommt_nach_der_inhaltsfolie(self):
        lang = "Die Multifunktionsbrücke fährt über dem Tisch. " * 5
        seiten_ = [eintrag("Tische S. 1", "Multifunktionsbrücke", "Montagetische, Multifunktionsbrücken", True, "t/1.jpg"),
                   eintrag("CAM S. 11", "Maschinen für Elementbau", lang, True, "c/11.jpg")]
        self.assertEqual(seiten.suchen(seiten_, "Multifunktionsbrücke", nur_bilder=True)[0]["quelle"], "CAM S. 11")

    def test_gesprochenes_wort_statt_fachwort(self):
        seiten_ = [eintrag("Kasten Nr. 22", "Nagekäfer", "Runde Larvengänge im Splint", True, "f/22.jpg")]
        self.assertEqual(seiten.suchen(seiten_, "Fraßgänge vom Nagekäfer unter der Lupe", nur_bilder=True)[0]["quelle"], "Kasten Nr. 22")

    def test_vorrang_der_themenstellen(self):
        ohne = seiten.suchen(EINTRAEGE, "Braunfäule Würfelbruch", anzahl=2)
        self.assertEqual(ohne[0]["quelle"], "Bestimmungskasten Nr. 14")
        mit = seiten.suchen(EINTRAEGE, "Braunfäule Würfelbruch", anzahl=2, stellen=frozenset({"SHB 01 S. 12"}))
        self.assertEqual(mit[0]["quelle"], "SHB 01 S. 12")
        # Ein klar besserer Treffer bleibt vorn
        mit = seiten.suchen(EINTRAEGE, "Matrixorganisation", stellen=frozenset({"IHS Folien S. 86"}))
        self.assertEqual(mit[0]["quelle"], "BP1 Organisation S. 40")
        self.assertNotIn("IHS Folien S. 86", [t["quelle"] for t in mit])

    def test_leeres_ergebnis(self):
        self.assertEqual(seiten.suchen(EINTRAEGE, "Quantencomputer"), [])
        self.assertEqual(seiten.suchen(EINTRAEGE, "zeig mir mal ein Bild"), [])
        self.assertEqual(seiten.suchen(EINTRAEGE, ""), [])
        self.assertEqual(seiten.suchen([], "Hausschwamm"), [])
        self.assertEqual(seiten.suchen(EINTRAEGE, "Hausschwamm", nur_bilder=True,
                                       stellen=frozenset({"X S. 1"}))[0]["quelle"], "IHS Folien S. 90")

    def test_auszug(self):
        lang = eintrag("Transkript S. 1", "Einleitung", "Wort " * 200 + "Hier kommt der Hausbock vor. " + "Rest " * 200)
        t = seiten.suchen([lang, *EINTRAEGE], "Hausbock")[0]
        self.assertLessEqual(len(t["auszug"]), 300)
        self.assertIn("Hausbock", t["auszug"])
        self.assertTrue(t["auszug"].startswith("…") and t["auszug"].endswith("…"))

    def test_laden(self):
        with tempfile.TemporaryDirectory() as tmp:
            lernen = Path(tmp)
            self.assertEqual(seiten.laden(lernen, "holzschutz"), [])
            (lernen / "holzschutz" / "seiten").mkdir(parents=True)
            (lernen / "holzschutz" / "seiten" / "index.json").write_text(
                json.dumps({"version": 1, "eintraege": EINTRAEGE[:2]}), encoding="utf-8")
            geladen = seiten.laden(lernen, "holzschutz")
            self.assertEqual(len(geladen), 2)
            self.assertEqual(seiten.suchen(geladen, "Hausschwamm")[0]["quelle"], "IHS Folien S. 90")


class TestTitel(unittest.TestCase):
    def test_kopfzeilen_und_titel(self):
        kopf_text = "Seite {n}Hochschule für nachhaltige Entwicklung Eberswalde ∙ Schicklerstraße 5 ∙ 16225 Eberswalde"
        themen = ["Einleitung", "Holzarten", "Kernholz", "Splint", "Jahrringe", "", "", "", "Bläue", "Moderfäule"]
        dokument = [f"{kopf_text.format(n=n)}\n{themen[n - 1]}\n• Punkt\n{n}" for n in range(1, 11)]
        dokument[3] = f"{kopf_text.format(n=4)}\nÜbung 1\n4"
        dokument[5] = f"{kopf_text.format(n=6)}\nHolzzerstörende Pilze\n• Aufbau\nSporen der Verbreitung\n6"
        dokument[6] = f"{kopf_text.format(n=7)}\nHolzzerstörende Pilze\n• Fäuletypen\n7"
        dokument[7] = f"{kopf_text.format(n=8)}\nHolzzerstörende Pilze\n• Hausschwamm\n8"
        kopf, mehrfach = seiten.wiederholte_zeilen(dokument)
        zeilen = seiten.seite_bereinigen(dokument[5], kopf)
        self.assertEqual(zeilen, ["Holzzerstörende Pilze", "• Aufbau", "Sporen der Verbreitung"])
        self.assertEqual(seiten.titel_finden(zeilen, mehrfach), "Holzzerstörende Pilze – Aufbau")
        self.assertEqual(seiten.titel_finden(seiten.seite_bereinigen(dokument[0], kopf), mehrfach), "Einleitung")
        # Eine Zahl im Titel ist keine Seitenzahl, wenn sie nicht zur Seite passt
        self.assertEqual(seiten.seite_bereinigen(dokument[3], kopf), ["Übung 1"])

    def test_seitenangabe_ohne_wiederholung(self):
        zeilen = seiten.seite_bereinigen("Seite 86Hochschule für nachhaltige Entwicklung\nPilze\nSeite 3\n12")
        self.assertEqual(zeilen, ["Pilze"])

    def test_titel_ohne_bildnachweis_und_gekuerzt(self):
        self.assertEqual(seiten.titel_finden(["•", "Quelle: [Tho-04]", "Was ist Organisation?"]),
                         "Was ist Organisation?")
        lang = seiten.titel_finden(["Also " + "sehr " * 40 + "lang"])
        self.assertLessEqual(len(lang), 100)
        self.assertTrue(lang.endswith("…"))

    def test_silbentrennung(self):
        self.assertEqual(seiten.seite_bereinigen("Holz-\nschutz und Frühholz-/Spätholz-\nUnterschied"),
                         ["Holzschutz und Frühholz-/Spätholz-", "Unterschied"])


def objekt(art, kennung, box):
    return {"art": art, "kennung": kennung, "box": box}


class TestAbbildung(unittest.TestCase):
    def dokument(self, eigene):
        logo = objekt("bild", "logo", (0.05, 0.9, 0.2, 0.98))
        kopfbalken = objekt("pfad", "balken", (0.0, 0.8, 1.0, 0.85))
        fusslinie = objekt("pfad", "linie", (0.05, 0.05, 0.95, 0.05))
        seiten_ = [[logo, kopfbalken, fusslinie] for _ in range(10)]
        for nr, objekte in eigene.items():
            seiten_[nr] += objekte
        return seiten.abbildungen_einordnen(seiten_)

    def test_nur_logo_und_zierlinien(self):
        self.assertEqual(self.dokument({}), [""] * 10)

    def test_foto(self):
        self.assertEqual(self.dokument({2: [objekt("bild", "foto", (0.5, 0.2, 0.9, 0.7))]})[2], "bild")

    def test_kleines_bild_zaehlt_nicht(self):
        self.assertEqual(self.dokument({2: [objekt("bild", "icon", (0.5, 0.5, 0.55, 0.55))]})[2], "")

    def test_zeichnung_aus_pfaden(self):
        striche = [objekt("pfad", f"p{i}", (0.2 + i * 0.05, 0.2, 0.25 + i * 0.05, 0.6)) for i in range(10)]
        self.assertEqual(self.dokument({4: striche})[4], "grafik")
        self.assertEqual(self.dokument({4: striche[:3]})[4], "")

    def test_wiederholtes_bild_ist_hintergrund(self):
        hintergrund = objekt("bild", "hg", (0, 0, 1, 1))
        self.assertEqual(self.dokument({i: [hintergrund] for i in range(10)}), [""] * 10)

    def test_gleiche_abbildung_auf_wenigen_folien_zaehlt(self):
        bild = objekt("bild", "schnitt", (0.6, 0.2, 0.9, 0.6))
        self.assertEqual(self.dokument({3: [bild], 4: [bild]})[3:5], ["bild", "bild"])

    def test_scan(self):
        streifen = [objekt("bild", f"s{i}", (0, i / 10, 1, (i + 1) / 10)) for i in range(10)]
        self.assertEqual(self.dokument({1: streifen})[1], "scan")

    def test_scan_pixel(self):
        text = Image.new("RGB", (400, 560), "white")
        zeichnen = ImageDraw.Draw(text)
        for y in range(40, 520, 16):
            zeichnen.line((40, y, 360, y), fill="black", width=2)
        self.assertFalse(seiten.scan_ist_abbildung(text))
        foto = Image.new("RGB", (400, 560), (120, 90, 60))
        ImageDraw.Draw(foto).ellipse((50, 50, 350, 350), fill=(200, 160, 40))
        self.assertTrue(seiten.scan_ist_abbildung(foto))


class TestQuellen(unittest.TestCase):
    def test_quellenart(self):
        self.assertEqual(seiten.quellenart("IHS Folien", "x/Holzkunde.pdf", 100, 30000), "alle")
        self.assertEqual(seiten.quellenart("DIN 68800-4", "x/DIN.pdf", 32, 88000), "zitiert")
        self.assertEqual(seiten.quellenart("TRGS 523", "x/TRGS-523.pdf", 20, 34000), "zitiert")
        self.assertEqual(seiten.quellenart("Modulhandbuch", "x/Modulhandbuch.pdf", 52, 90000), "zitiert")
        self.assertEqual(seiten.quellenart("Buch AuD", "x/Automatisierung.pdf", 102, 146000), "zitiert")
        self.assertEqual(seiten.quellenart("IDH R05T02F02", "x/R05.pdf", 92, 247000), "alle")
        self.assertEqual(seiten.quellenart("Transkript 20.10.", "x/Transkribt_20-10-26.pdf", 40, 1), "text")
        self.assertEqual(seiten.quellenart("BFH DL 260914", "x/Aufzeichnung.mp4", 14, 1), "text")

    def test_originaldatei(self):
        self.assertEqual(seiten.originaldatei(Path("a/v.mp4.seiten.txt")), Path("a/v.mp4"))
        self.assertEqual(seiten.originaldatei(Path("a/f.pdf.txt")), Path("a/f.pdf"))
        self.assertEqual(seiten.originaldatei(Path("a/f.pdf")), Path("a/f.pdf"))

    def test_zitierte_seiten(self):
        with tempfile.TemporaryDirectory() as tmp:
            ordner = Path(tmp)
            (ordner / "karten.json").write_text(json.dumps([{"quelle": "DIN 68800-4 S. 12-13; SHB_01 S. 2"}]))
            (ordner / "grundlagen.json").write_text(json.dumps(
                {"grundlagen": [{"fall": {"quellen": ["DIN 68800-4 S. 14"]}, "begriffe": [{"quellen": ["X S. 1"]}]}]}))
            (ordner / "muendlich.json").write_text(json.dumps({"fragen": [{"quellen": ["HBB 04 Folie 3"]}]}))
            register = {"din 68800-4": "DIN 68800-4", "shb 01": "SHB 01", "hbb 04": "HBB 04"}
            self.assertEqual(seiten.zitierte_seiten(ordner, register),
                             {"DIN 68800-4": {12, 13, 14}, "SHB 01": {2}, "HBB 04": {3}})


class TestFotos(unittest.TestCase):
    def test_foto_angaben(self):
        quelle, titel, text = seiten.foto_angaben("k/kasten-16-frage.jpg", [
            "Kasten Nr. 16: Echter Hausschwamm, Stränge.\nFruchtkörper zimtbraun.", "Stränge des Hausschwamms"])
        self.assertEqual((quelle, titel), ("Bestimmungskasten Nr. 16", "Echter Hausschwamm, Stränge"))
        self.assertIn("Fruchtkörper zimtbraun.", text)
        self.assertIn("Stränge des Hausschwamms", text)
        self.assertEqual(seiten.foto_angaben("k/kasten-trotzkopf-frage.jpg", ["Vitrine: Trotzkopf, Käfer."])[:2],
                         ("Bestimmungskasten (Vitrine)", "Trotzkopf, Käfer"))

    def test_ausschnitt_finden(self):
        ganz = Image.new("RGB", (240, 160), "white")
        zeichnen = ImageDraw.Draw(ganz)
        for i in range(0, 240, 20):
            zeichnen.line((i, 0, 240 - i, 160), fill=(i, 80, 200 - i // 2), width=3)
        zeichnen.ellipse((150, 40, 200, 90), fill=(200, 30, 30))
        teil = ganz.crop((140, 30, 210, 100))
        x, y, abweichung = seiten.ausschnitt_finden(ganz, teil)
        self.assertEqual((x, y), (140, 30))
        self.assertLess(abweichung, 1)
        self.assertIsNone(seiten.ausschnitt_finden(ganz, Image.new("RGB", (40, 40), (0, 255, 0))))


if __name__ == "__main__":
    unittest.main()
