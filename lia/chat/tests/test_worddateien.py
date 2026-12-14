"""Word-Dateien im Gespräch: Blöcke, Fassungen, Abholen von lia/schnell, Zurück (ohne claude, ohne lia/schnell-Lauf).

lia/schnell wird nur über seine Schnittstelle (Ordner im Temp) gespielt: Wünsche liegen dort, Antworten schreibt der
Test selbst."""

import json
import unittest
from datetime import timedelta
from pathlib import Path

import gespraechablage as ga
import schnittstelle as sch
import worddateien as wd
from tests.test_gespraech import REIHE, Basis, Fake

BLOCK = '```aenderung\n{"datei": "Blatt.docx", "wunsch": "Aufgabe 2 einfacher: „Nenne zwei Gründe.“"}\n```'


def setUpModule():
    global _AN
    _AN, wd.AN = wd.AN, True


def tearDownModule():
    wd.AN = _AN


class Bloecke(unittest.TestCase):
    def test_aus_bis_zur_anzeige(self):
        wd.AN = False
        try:
            g = {}
            wd.hochgeladen(g, "n1", ["Blatt.docx"])
            self.assertEqual(wd.prompt_teil(g["word"]), "")
        finally:
            wd.AN = True

    def test_heraus(self):
        text, bloecke, kaputt = wd.bloecke_heraus(f"Mache ich.\n\n{BLOCK}\n\nSonst noch was?")
        self.assertEqual(text, "Mache ich.\n\nSonst noch was?")
        self.assertEqual(bloecke, [{"datei": "Blatt.docx", "wunsch": "Aufgabe 2 einfacher: „Nenne zwei Gründe.“"}])
        self.assertEqual(kaputt, 0)

    def test_zurueck_und_kaputt(self):
        roh = ('A\n```aenderung\n{"datei": "B.docx", "zurueck_zu": 1}\n```\n'
               '```aenderung\nkein json\n```\n'
               '```aenderung\n{"datei": "B.docx", "wunsch": "x", "zurueck_zu": 1}\n```\n'
               '```aenderung\n{"datei": "B.docx", "zurueck_zu": true}\n```\n')
        text, bloecke, kaputt = wd.bloecke_heraus(roh)
        self.assertEqual((text, bloecke, kaputt), ("A", [{"datei": "B.docx", "zurueck_zu": 1}], 3))

    def test_andere_codebloecke_bleiben(self):
        roh = "```baustein merksatz\nStrafe soll vergelten.\n```"
        self.assertEqual(wd.bloecke_heraus(roh), (roh, [], 0))

    def test_prompt_teil(self):
        self.assertEqual(wd.prompt_teil([]), "")
        g = {}
        wd.hochgeladen(g, "n1", ["Blatt.docx", "Folien.pptx"])
        wd.bloecke_eintragen(g, "n2", [{"datei": "Blatt.docx", "wunsch": "kürzer"}])
        t = wd.prompt_teil(g["word"])
        self.assertIn("- Blatt.docx (aktuell: Fassung 0)", t)
        self.assertIn("Fassung 0 (fertig): von Lia hochgeladen.", t)
        self.assertIn("Fassung 1 (wartet): Wunsch: kürzer.", t)
        self.assertNotIn("Folien", t)
        self.assertIn("```aenderung", t)


class ImGespraech(Basis):
    def setUp(self):
        super().setUp()
        self.schnell = Path(self.tmp.name) / "schnell"
        self.alt_schnell, wd.SCHNELL_DATEN = wd.SCHNELL_DATEN, self.schnell
        import docx
        d = docx.Document()
        d.add_paragraph("Aufgabe 2: Begründe ausführlich.")
        d.save(str(self.upload / "Blatt.docx"))
        self.gid = sch.gespraech_anlegen("Blatt", REIHE, ordner=self.daten)

    def tearDown(self):
        wd.SCHNELL_DATEN = self.alt_schnell
        super().tearDown()

    def gordner(self):
        return ga.dateien_ordner(self.gid, self.daten)

    def wuensche(self):
        return sorted((self.schnell / "wuensche").glob("*.json")) if (self.schnell / "wuensche").exists() else []

    def schnell_fertig(self, inhalt=b"neu", text="Aufgabe 2 vereinfacht.", stand="fertig", ok=True):
        """Spielt lia/schnell: ältesten Wunsch beantworten wie agent.worddatei_wunsch."""
        pfad = self.wuensche()[0]
        w = json.loads(pfad.read_text())
        a = {"id": w["id"], "art": "worddatei", "ok": ok, "stand": stand, "text": text, "fehler": None,
             "datei": None, "pdf": None, "vorschau": [], "seiten": [1, 1]}
        if stand == "fertig":
            ziel = self.schnell / "worddateien" / w["id"]
            (ziel / "Blatt-vorschau").mkdir(parents=True)
            (ziel / "Blatt.docx").write_bytes(inhalt)
            (ziel / "Blatt-vorschau" / "Blatt.pdf").write_bytes(b"%PDF")
            (ziel / "Blatt-vorschau" / "Blatt-seite-01.png").write_bytes(b"png")
            a.update(datei=str(ziel / "Blatt.docx"), pdf=str(ziel / "Blatt-vorschau" / "Blatt.pdf"),
                     vorschau=[str(ziel / "Blatt-vorschau" / "Blatt-seite-01.png")])
        (self.schnell / "antworten").mkdir(parents=True, exist_ok=True)
        (self.schnell / "antworten" / f"{w['id']}.json").write_text(json.dumps(a))
        pfad.unlink()
        return w

    def test_aendern_abholen_zurueck(self):
        sch.nachricht(self.gid, "Aufgabe 2 einfacher", [("Blatt.docx", self.upload / "Blatt.docx")],
                      ordner=self.daten)
        fake = Fake(f"Ich mache Aufgabe 2 einfacher.\n\n{BLOCK}")
        self.abarbeiten(fake)
        self.assertIn("Word-Dateien in diesem Gespräch", fake.aufrufe[0]["prompt"])
        self.assertIn("- Blatt.docx (aktuell: Fassung 0)", fake.aufrufe[0]["prompt"])
        g = sch.gespraech(self.gid, self.daten)
        antwort = g["eintraege"][-1]
        self.assertEqual(antwort["text"], "Ich mache Aufgabe 2 einfacher.")
        self.assertEqual(antwort["fassungen"], [{"datei": "Blatt.docx", "n": 1}])
        f1 = g["word"][0]["fassungen"][1]
        self.assertEqual((f1["stand"], f1["wunsch"]), ("laeuft", "Aufgabe 2 einfacher: „Nenne zwei Gründe.“"))
        w = json.loads(self.wuensche()[0].read_text())
        self.assertEqual((w["art"], w["datei"], w["id"]), ("worddatei", "Blatt.docx", f1["schnell"]))
        # Lias Original liegt kopiert bei schnell, ihr Upload bleibt im Gespräch
        quelle = self.schnell / "dateien" / w["id"] / "Blatt.docx"
        self.assertEqual(quelle.read_bytes(), (self.gordner() / g["eintraege"][0]["id"] / "Blatt.docx").read_bytes())

        self.schnell_fertig(b"fassung1")
        g = sch.gespraech(self.gid, self.daten)
        f1 = g["word"][0]["fassungen"][1]
        self.assertEqual((f1["stand"], f1["text"], f1["seiten"]), ("fertig", "Aufgabe 2 vereinfacht.", [1, 1]))
        self.assertEqual(f1["datei"], "fassungen/Blatt/1/Blatt.docx")
        self.assertEqual((self.gordner() / f1["datei"]).read_bytes(), b"fassung1")
        self.assertEqual(f1["vorschau"], ["fassungen/Blatt/1/Blatt-seite-01.png"])
        self.assertEqual(f1["pdf"], "fassungen/Blatt/1/Blatt.pdf")

        # nächste Nachricht: Claude kennt Fassung 1, „nimm das zurück“ kopiert Fassung 0
        sch.nachricht(self.gid, "nimm das zurück", ordner=self.daten)
        fake = Fake('Gut, wieder wie vorher.\n```aenderung\n{"datei": "Blatt.docx", "zurueck_zu": 0}\n```')
        self.abarbeiten(fake)
        self.assertIn("Fassung 1 (fertig): Wunsch: Aufgabe 2 einfacher", fake.aufrufe[0]["prompt"])
        self.assertIn("aktuell: Fassung 1", fake.aufrufe[0]["prompt"])
        g = sch.gespraech(self.gid, self.daten)
        f2 = g["word"][0]["fassungen"][2]
        self.assertEqual((f2["art"], f2["stand"], f2["zurueck_zu"]), ("zurueck", "fertig", 0))
        self.assertEqual((self.gordner() / f2["datei"]).read_bytes(),
                         (self.gordner() / g["eintraege"][0]["id"] / "Blatt.docx").read_bytes())
        self.assertEqual(self.wuensche(), [])

    def test_zwei_wuensche_nacheinander(self):
        sch.nachricht(self.gid, "zwei Sachen", [("Blatt.docx", self.upload / "Blatt.docx")], ordner=self.daten)
        zwei = BLOCK + '\n```aenderung\n{"datei": "Blatt.docx", "wunsch": "Überschrift fett"}\n```'
        self.abarbeiten(Fake("Mache ich.\n" + zwei))
        self.assertEqual(len(self.wuensche()), 1)  # der zweite wartet auf den ersten
        self.assertEqual([f["stand"] for f in sch.gespraech(self.gid, self.daten)["word"][0]["fassungen"]],
                         ["fertig", "laeuft", "wartet"])
        self.schnell_fertig(b"fassung1")
        self.assertEqual([f["stand"] for f in sch.gespraech(self.gid, self.daten)["word"][0]["fassungen"]],
                         ["fertig", "fertig", "laeuft"])
        w = json.loads(self.wuensche()[0].read_text())
        self.assertEqual(w["text"], "Überschrift fett")
        self.assertEqual((self.schnell / "dateien" / w["id"] / "Blatt.docx").read_bytes(), b"fassung1")
        self.schnell_fertig(text="Das ist Layout.", stand="zu_gross")
        f = sch.gespraech(self.gid, self.daten)["word"][0]["fassungen"]
        self.assertEqual((f[2]["stand"], f[2]["text"], f[2]["datei"]), ("zu_gross", "Das ist Layout.", None))

    def test_unbekannte_datei_und_kaputter_block(self):
        sch.nachricht(self.gid, "ändere das", ordner=self.daten)
        self.abarbeiten(Fake('Klar.\n```aenderung\n{"datei": "Fremd.docx", "wunsch": "x"}\n```\n'
                             '```aenderung\n{"datei": 3}\n```'))
        g = sch.gespraech(self.gid, self.daten)
        self.assertEqual(g["eintraege"][-1]["text"], "Klar.\n\nDie Datei „Fremd.docx“ finde ich in diesem Gespräch "
                                                     "nicht. Die Änderung konnte ich nicht anstoßen.")
        self.assertEqual(g["eintraege"][-1]["fassungen"], [])
        self.assertNotIn("word", g)
        self.assertEqual(self.wuensche(), [])

    def test_ohne_dateien_kein_prompt_teil(self):
        sch.nachricht(self.gid, "Hallo", ordner=self.daten)
        fake = Fake("Hallo.")
        self.abarbeiten(fake)
        self.assertNotIn("```aenderung", fake.aufrufe[0]["prompt"])

    def test_verloren(self):
        sch.nachricht(self.gid, "x", [("Blatt.docx", self.upload / "Blatt.docx")], ordner=self.daten)
        self.abarbeiten(Fake("Gut.\n" + BLOCK))
        self.wuensche()[0].unlink()  # schnell hat den Wunsch verloren
        self.assertEqual(sch.gespraech(self.gid, self.daten)["word"][0]["fassungen"][1]["stand"], "laeuft")
        with ga.sperre(self.daten):
            g = ga.lesen(self.gid, self.daten)
            g["word"][0]["fassungen"][1]["zeit"] = (ga.jetzt() - timedelta(minutes=31)).isoformat(timespec="seconds")
            ga.schreiben(g, self.daten)
        f = sch.gespraech(self.gid, self.daten)["word"][0]["fassungen"][1]
        self.assertEqual((f["stand"], f["text"]), ("fehler", wd.TEXTE["verloren"]))
