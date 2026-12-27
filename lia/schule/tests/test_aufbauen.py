"""Aufbau von Lias Schulordner: Namen, Orte, Regeln, Stand.md, Kopieren. Ohne ihre echten Dateien."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

HIER = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HIER))
import aufbauen  # noqa: E402
from agentkit import struktur  # noqa: E402

TOML = """
[[fach]]
id = "ethik"
name = "Ethik"
[[klasse]]
id = "ethik-8"
fach = "ethik"
name = "8"
schuljahr = "2026/27"
[[klasse]]
id = "ethik-7"
fach = "ethik"
name = "7"
schuljahr = "2025/26"
archiviert = "2026-10-30"
[[reihe]]
id = "ethik-8-helfen"
klasse = "ethik-8"
titel = "Helfen: nah / fern"
reihenfrage = "Muss ich Fremden helfen?"
notizen = "Walzer verworfen."
[[reihe.stunde]]
id = "s-1"
thema = "Singer erarbeiten"
marke = "UB"
"""


class TestOrte(unittest.TestCase):
    def setUp(self):
        self.s = struktur.aus_text(TOML)

    def test_ordner(self):
        for id_, soll in (("ethik", "Ethik"), ("ethik-8", "Ethik/Klasse 8"), ("ethik-7", "Ethik/Klasse 7 (2025-26)"),
                          ("ethik-8-helfen", "Ethik/Klasse 8/Helfen nah fern"),
                          ("s-1", "Ethik/Klasse 8/Helfen nah fern"), ("gibt-es-nicht", "Referendariat"),
                          (None, "Referendariat")):
            with self.subTest(id_):
                self.assertEqual(aufbauen.ort_ordner(self.s, id_), soll)

    def test_stand(self):
        t = aufbauen.stand_text(self.s.reihe("ethik-8-helfen"), {"s-1": ["2026-09-18 Singer.md"]})
        for teil in ("Reihenfrage: Muss ich Fremden helfen?", "1. Singer erarbeiten [UB]",
                     "(<Gespräche/2026-09-18 Singer.md>)", "Walzer verworfen."):
            self.assertIn(teil, t)


class TestNamen(unittest.TestCase):
    def test_mac_zip_umlaute(self):
        kaputt = "Erkl\u0061\u0308rung.pdf".encode().decode("cp437")
        self.assertEqual(aufbauen.name_heilen(kaputt), "Erklärung.pdf")
        self.assertEqual(aufbauen.name_heilen("AB_1.docx"), "AB_1.docx")


class TestRegeln(unittest.TestCase):
    def test_folgezeilen_und_ohne_anlass(self):
        text = ("# X\n## Offene Punkte\n- nicht das\n## Gelernte Regeln\n- 01.11.2026: Keine Zitate, nur\n  Stichpunkte.\n"
                "- 08.11.2026: Eigene Geschichten. (Feedback 20261108-143254-feedback-c0)\n"
                "- 24.10.2026: Kurz (eine Seite). (Anlass: Auswertung (Regel 9); von Lia)\n")
        self.assertEqual(aufbauen.regel_zeilen(text), ["01.11.2026: Keine Zitate, nur Stichpunkte.",
                                                       "08.11.2026: Eigene Geschichten.",
                                                       "24.10.2026: Kurz (eine Seite)."])

    def test_echte_regeln_vollstaendig(self):
        """Jede Zeile, die in den Quellen mit „- “ beginnt, kommt als Regel an."""
        for datei in [aufbauen.LIA / "instanz" / "regeln.md"] + [aufbauen.LIA / a / "STATUS.md"
                                                                  for a in aufbauen.REGEL_QUELLEN]:
            text = datei.read_text(encoding="utf-8")
            teil = text.split("Regeln\n")[-1]
            self.assertEqual(len(aufbauen.regel_zeilen(text)), sum(z.startswith("- ") for z in teil.splitlines()),
                             datei)


    def test_jede_regel_fuer_lia_kommt_an(self):
        """Bekommt ein weiterer Agent von Lia gelernte Regeln, muss er in REGEL_QUELLEN (Jan 27.12.2026: alle gelten für sie)."""
        for datei in sorted(aufbauen.LIA.glob("*/STATUS.md")):
            text = datei.read_text(encoding="utf-8")
            if "\n## Gelernte Regeln" in text and aufbauen.regel_zeilen(text):
                self.assertIn(datei.parent.name, aufbauen.REGEL_QUELLEN)


class TestKopierer(unittest.TestCase):
    def test_gleicher_inhalt_einmal_gleicher_name_beide(self):
        with tempfile.TemporaryDirectory() as t:
            q, z = Path(t) / "q", Path(t) / "z"
            for name, inhalt in (("a/AB.docx", "eins"), ("b/AB.docx", "zwei"), ("c/Kopie.docx", "eins"),
                                 ("d/.DS_Store", "x"), ("d/AB.docx.txt", "y")):
                (q / name).parent.mkdir(parents=True, exist_ok=True)
                (q / name).write_text(inhalt)
            k = aufbauen.Kopierer(z)
            for p in aufbauen.alle_dateien(q):
                k(p, "Ethik")
            self.assertEqual(sorted(p.name for p in (z / "Ethik").iterdir()), ["AB (2).docx", "AB.docx"])


class TestWerkzeug(unittest.TestCase):
    def test_vollstaendig_und_lias_dateien_bleiben(self):
        with tempfile.TemporaryDirectory() as t:
            z = Path(t)
            (z / "Regeln.md").write_text("von Lia ergänzt")
            aufbauen.werkzeug_kopieren(z)
            self.assertEqual((z / "Regeln.md").read_text(), "von Lia ergänzt")
            for p in ("CLAUDE.md", ".claude/settings.json", ".claude/skills/word-aendern/SKILL.md",
                      ".claude/skills/material/format.md", ".claude/agents/bauer.md",
                      ".claude/agents/rechercheur.md", ".claude/skills/theater/SKILL.md",
                      ".claude/skills/recherche/SKILL.md", ".claude/skills/recherche/faelle.md", ".claude/skills/material/seminar.md",
                      "werkzeug/schule", "werkzeug/worddatei.py",
                      "werkzeug/renderer/__init__.py", "werkzeug/renderer/icons", "werkzeug/profil.toml"):
                self.assertTrue((z / p).exists(), p)
            self.assertFalse(list((z / "werkzeug").rglob(".env")))
            rechte = json.loads((z / ".claude" / "settings.json").read_text())["permissions"]
            self.assertNotIn("ask", rechte)  # Nachfragen halten den bauer im Hintergrund an (Jan 27.12.2026: keine Bremsen)
            for ordner in (z / ".claude/skills").iterdir():  # Name im Kopf = Ordner, sonst findet Claude den Skill nicht
                self.assertTrue((ordner / "SKILL.md").read_text().startswith(f"---\nname: {ordner.name}\n"), ordner)
            skill = (z / ".claude/skills/material/SKILL.md").read_text()
            self.assertTrue(skill.startswith("---\nname: material\n"))
            self.assertIn("## Lernerfolgskontrolle", skill)

    def test_format_ohne_jans_arten(self):
        with tempfile.TemporaryDirectory() as t:
            aufbauen.werkzeug_kopieren(Path(t))
            text = (Path(t) / ".claude/skills/material/format.md").read_text()
            self.assertIn("## Arbeitsblatt", text)
            self.assertNotIn("## Exposé", text)


if __name__ == "__main__":
    unittest.main()
