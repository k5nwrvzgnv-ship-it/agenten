import io
import sys
import tempfile
import unicodedata
import unittest
import zipfile
from pathlib import Path

import nachreichen as n
import uebernahme as u
from tests.test_uebernahme import WURZEL, chat, nachricht


def _datei_block(name):
    return {"type": "tool_use", "name": "SendUserFile", "input": {"files": [f"/home/claude/{name}"]}}


class TestSchluessel(unittest.TestCase):
    def test_vergleich(self):
        self.assertEqual(n.schluessel("Ordner/AB_5 (1).docx"), n.schluessel("ab_5.docx"))
        self.assertEqual(n.schluessel(unicodedata.normalize("NFD", "Auslöser  Karten.pdf")), "auslöser karten.pdf")
        self.assertNotEqual(n.schluessel("AB_5.docx"), n.schluessel("AB_5.pdf"))

    def test_art(self):
        self.assertEqual([n.art(x) for x in ("a.PNG", "b.docx", "c.py")], ["foto", "dokument", "sonst"])

    def test_endungen_wie_lia_chat(self):
        sys.path.insert(0, str(u.LIA / "chat"))
        import schnittstelle
        self.assertEqual(n.CHAT_DATEI, set(schnittstelle.ENDUNGEN))
        self.assertEqual(n.FOTO, set(schnittstelle.FOTO_ENDUNGEN))


class TestFehlende(unittest.TestCase):
    def setUp(self):
        self.c = chat([
            nachricht("f1", WURZEL, "human", "Lies das", files=[{"file_name": "Entwurf.docx"}, {"file_name": "x.png"}],
                      zeit="2026-11-01T10:00:00Z"),
            nachricht("a1", "f1", "assistant", "", content=[{"type": "text", "text": "Hier"}, _datei_block("AB_1.docx")],
                      zeit="2026-11-01T10:01:00Z"),
            nachricht("f2", "a1", "human", "Noten", files=[{"file_name": "Noten.docx"}], zeit="2026-11-02T10:00:00Z"),
            nachricht("a2", "f2", "assistant", "Ok", zeit="2026-11-02T10:01:00Z"),
        ])
        self.ort = {"ebene": "stunde", "id": "s-1"}

    def test_ganz(self):
        liste = n.fehlende({"c-1": self.c}, {"c-1": {"ort": self.ort}})
        self.assertEqual([(f["rolle"], f["name"], f["art"]) for f in liste],
                         [("lia", "Entwurf.docx", "dokument"), ("lia", "x.png", "foto"), ("claude", "AB_1.docx", "dokument"),
                          ("lia", "Noten.docx", "dokument")])
        g = u.gespraech_bauen(self.c, self.ort)
        self.assertEqual({f["gespraech"] for f in liste}, {g["id"]})
        self.assertEqual(liste[2]["eintrag"], g["eintraege"][1]["id"])
        self.assertEqual(liste[0]["ort"], self.ort)

    def test_teile_und_weg(self):
        z = {"c-1": {"teile": [{"ab": 1, "ort": self.ort}, {"ab": 2, "weg": "Noten"}]}}
        liste = n.fehlende({"c-1": self.c}, z)
        self.assertEqual([f["name"] for f in liste], ["Entwurf.docx", "x.png", "AB_1.docx"])
        self.assertEqual(liste[0]["gespraech"], u.gespraech_id("c-1#1"))
        self.assertEqual(n.fehlende({"c-1": self.c}, {"c-1": {"weg": "leer"}}), [])

    def test_markdown(self):
        liste = n.fehlende({"c-1": self.c}, {"c-1": {"ort": self.ort}})
        t = n.liste_md(liste, {"s-1": "Ethik 8 › Helfen › Stunde 1"}, {"entwurf.docx": ["theater/data/Entwurf.docx"]},
                       ["claude.ai/artifact/abc"])
        self.assertIn("## Ethik 8 › Helfen › Stunde 1", t)
        self.assertIn("Von Claude erstellt:\n- AB_1.docx", t)
        self.assertIn("- Entwurf.docx (Definition Statuswechsel, 2026-11-01) – auf dem Server: theater/data/Entwurf.docx", t)
        self.assertIn("Fotos und Bildschirmfotos von Lia: 1", t)
        self.assertIn("https://claude.ai/artifact/abc", t)


class TestHinweis(unittest.TestCase):
    def test_lia_und_claude(self):
        t = "Text\n\n[In claude.ai angehängt, hier nicht vorhanden: a.docx, b.pdf]"
        self.assertEqual(n.hinweis_aendern(t, "lia", "a.docx", ""),
                         "Text\n\n[In claude.ai angehängt, hier nicht vorhanden: b.pdf]\n[In claude.ai angehängt, nachgereicht: a.docx]")
        t = "Fertig.\n\n[In claude.ai erstellt, hier nicht vorhanden: AB.docx]"
        self.assertEqual(n.hinweis_aendern(t, "claude", "AB.docx", " (in der Ablage)"),
                         "Fertig.\n\n[In claude.ai erstellt, nachgereicht in die Ablage: AB.docx (in der Ablage)]")
        self.assertEqual(n.hinweis_aendern(t, "claude", "fremd.docx", ""), t)


class TestEinspielen(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = Path(self.tmp.name)
        self.instanz, self.daten, self.ein = t / "instanz", t / "chat", t / "ein"
        self.ein.mkdir()
        self.ga, self.ablage = u._module()
        c = chat([
            nachricht("f1", WURZEL, "human", "Lies", files=[{"file_name": "Entwurf.docx"}], zeit="2026-11-01T10:00:00Z"),
            nachricht("a1", "f1", "assistant", "", content=[{"type": "text", "text": "Hier"}, _datei_block("AB_1.docx")],
                      zeit="2026-11-01T10:01:00Z"),
            nachricht("f2", "a1", "human", "Neu", files=[{"file_name": "Entwurf.docx"}], zeit="2026-11-03T10:00:00Z"),
            nachricht("a2", "f2", "assistant", "Ok", zeit="2026-11-03T10:01:00Z"),
        ])
        self.ort = {"ebene": "stunde", "id": "s-1"}
        self.g = u.gespraech_bauen(c, self.ort)
        with self.ga.sperre(self.daten):
            self.ga.schreiben(self.g, self.daten)
        self.liste = n.fehlende({"c-1": c}, {"c-1": {"ort": self.ort}})

    def tearDown(self):
        self.tmp.cleanup()

    def _datei(self, name, inhalt=b"x"):
        p = self.ein / name
        p.write_bytes(inhalt)
        return p

    def test_probe_schreibt_nichts(self):
        zeilen = n.einspielen([self._datei("AB_1.docx")], self.liste, self.instanz, self.daten, self.ga, self.ablage, True)
        self.assertIn("in die Ablage", zeilen[0])
        self.assertEqual(self.ablage.liste(self.instanz, "s-1"), [])
        self.assertEqual(self.ga.lesen(self.g["id"], self.daten), self.g)

    def test_jungste_stelle_ablage_und_gespraech(self):
        dateien = [self._datei("Entwurf (1).docx", b"neu"), self._datei("AB_1.docx"), self._datei("Fremd.docx")]
        zeilen = n.einspielen(dateien, self.liste, self.instanz, self.daten, self.ga, self.ablage, False)
        self.assertIn("kein passender Name", zeilen[-1])
        self.assertEqual(sorted(d["name"] for d in self.ablage.liste(self.instanz, "s-1")), ["AB_1.docx", "Entwurf.docx"])
        g = self.ga.lesen(self.g["id"], self.daten)
        e = g["eintraege"]
        self.assertEqual((e[0]["dateien"], e[2]["dateien"]), ([], ["Entwurf.docx"]))  # nur die jüngste Stelle
        self.assertEqual((self.ga.dateien_ordner(g["id"], self.daten) / e[2]["id"] / "Entwurf.docx").read_bytes(), b"neu")
        self.assertIn("[In claude.ai angehängt, nachgereicht: Entwurf.docx]", e[2]["text"])
        self.assertIn("nachgereicht in die Ablage: AB_1.docx (in der Ablage)", e[1]["text"])
        self.assertNotIn("hier nicht vorhanden", e[1]["text"])

    def test_vorhandene_datei_bleibt(self):
        self.ablage.ablegen(self.instanz, "s-1", "AB_1.docx", io.BytesIO(b"von Lia"))
        zeilen = n.einspielen([self._datei("AB_1.docx", b"anders")], self.liste, self.instanz, self.daten, self.ga,
                              self.ablage, False)
        self.assertIn("gleicher Name schon da", zeilen[0])
        self.assertEqual(self.ablage.pfad(self.instanz, "s-1", "AB_1.docx").read_bytes(), b"von Lia")

    def test_name_doppelt(self):
        a = self.ein / "a"
        a.mkdir()
        (a / "AB_1.docx").write_bytes(b"1")
        treffer, rest = n.zuordnen([a / "AB_1.docx", self._datei("AB_1.docx")], self.liste)
        self.assertEqual((len(treffer), len(rest)), (1, 1))

    def test_zip(self):
        z = self.ein / "lia.zip"
        with zipfile.ZipFile(z, "w") as f:
            f.writestr("Downloads/AB_1.docx", b"x")
            f.writestr("__MACOSX/Downloads/._AB_1.docx", b"y")
        dateien = n._dateien_aus(z, Path(self.tmp.name) / "zip")
        self.assertEqual([d.name for d in dateien], ["AB_1.docx"])


if __name__ == "__main__":
    unittest.main()
