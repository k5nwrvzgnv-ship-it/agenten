"""Literatursuche (literatursuche.py) und ihr Auftrag (agent.literatur_auftrag), ohne Netz und ohne echtes Claude."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import agent
import arten
import karten
import literatur
import literatursuche as ls
from agentkit import abruf
from agentkit.claude_lauf import Ergebnis
from tests.test_arten import ID, Ablauf, daten_von

PLAN = {"modul": "Computerbasierte Planung", "themen": [
    {"id": "stueckliste", "titel": "Erzeugnisstruktur und Stücklisten", "score": 5,
     "quellen": ["BP3a Stücklisten S. 1-40", "BFH DL 260921 S. 3-9", "Buch AuD S. 12"],
     "lernziele": [{"text": "Baukasten- und Strukturstückliste unterscheiden"}]},
    {"id": "maschinenfeedback", "titel": "Maschinenfeedback, Datenintegration und Vernetzung", "score": 4,
     "quellen": ["HB3 Maschinenfeedback S. 1-30"], "lernziele": ["Rückmeldung der Maschine an die AV"]},
    {"id": "vision", "titel": "Vision und Perspektiven", "score": 3, "quellen": []},
    {"id": "scrum", "titel": "Agiles Projektmanagement mit Scrum", "score": 1, "quellen": []}]}

BUCH = {"themen": ["stueckliste"], "art": "buch", "titel": "Produktionsplanung und -steuerung", "autoren": ["Schuh, G."],
        "jahr": 2012, "verlag": "Springer Vieweg", "buch": "", "doi": "https://doi.org/10.1007/978-3-642-25427-7",
        "isbn": "", "url": "", "kapitel": "Kap. 3", "nutzen": "Stücklistenarten mit Beispielen.", "zugang": "verlag"}
PAPER = {"themen": ["maschinenfeedback"], "art": "artikel", "titel": "Machine data feedback in timber prefabrication",
         "autoren": ["Muster, A.", "Beispiel, B."], "jahr": 2022, "verlag": "Automation in Construction", "buch": "",
         "doi": "10.1016/j.autcon.2022.1", "isbn": "", "url": "", "kapitel": "", "nutzen": "Rückmeldeschleife.",
         "zugang": "verlag"}
HANSER = {"themen": ["maschinenfeedback", "vision"], "art": "buch", "titel": "Digitaler Holzbau", "autoren": ["Holz, H."],
          "jahr": 2020, "verlag": "Hanser", "buch": "", "doi": "", "isbn": "978-3-446-12345-6", "url": "",
          "kapitel": "S. 40-60", "nutzen": "Grundlagen.", "zugang": "bibliothek"}
META = {"10.1007/978-3-642-25427-7": {"titel": "Produktionsplanung und -steuerung", "jahr": 2012, "nachnamen": ["Schuh"],
                                      "verlag": "Springer", "pdf_url": "", "frei": False},
        "10.1016/j.autcon.2022.1": {"titel": "Machine data feedback in timber prefabrication", "jahr": 2022,
                                    "nachnamen": ["Muster"], "verlag": "Elsevier",
                                    "pdf_url": "https://zenodo.org/x.pdf", "frei": True}}


def metadaten(doi):
    if doi not in META:
        raise abruf.AbrufFehler("404")
    return META[doi]


class TestLogik(unittest.TestCase):
    def test_luecken_sortiert_nach_prio(self):
        th = ls.luecken(PLAN)
        self.assertEqual([t["id"] for t in th], ["maschinenfeedback", "stueckliste", "vision"])  # scrum unter 3
        mf = th[0]
        self.assertFalse(mf["aufnahme"])
        self.assertEqual(mf["prio"], 8 + 2 + 1)
        self.assertEqual(th[1]["prio"], 10)  # mit Aufnahme, drei Quellen
        self.assertEqual(mf["lernziele"], ["Rückmeldung der Maschine an die AV"])

    def test_luecken_auswahl_ohne_scoregrenze(self):
        self.assertEqual([t["id"] for t in ls.luecken(PLAN, themen={"scrum"})], ["scrum"])

    def test_themen_aus_hinweis(self):
        self.assertEqual(ls.themen_aus_hinweis("Vortrag Thema 13 Maschinenfeedback", PLAN["themen"]),
                         {"maschinenfeedback"})
        self.assertIsNone(ls.themen_aus_hinweis("alles für die Klausur", PLAN["themen"]))

    def test_runde_fehler(self):
        ids = {"stueckliste"}
        self.assertEqual(ls.runde_fehler({"treffer": [BUCH]}, ids), [])
        kaputt = {**BUCH, "themen": ["statik"], "art": "film", "doi": "abc", "isbn": "12", "zugang": "?"}
        f = ls.runde_fehler({"treffer": [kaputt]}, ids)
        self.assertEqual(len(f), 5, f)
        ohne = {**BUCH, "doi": "", "isbn": "", "url": ""}
        self.assertIn("DOI, ISBN oder Adresse", ls.runde_fehler({"treffer": [ohne]}, ids)[0])
        self.assertTrue(ls.runde_fehler([], ids))

    def test_verifizieren(self):
        b = ls.verifizieren(BUCH, metadaten)
        self.assertEqual(b["doi"], "10.1007/978-3-642-25427-7")
        self.assertEqual(b["pruefung"]["status"], "bestanden")
        self.assertEqual(b["zugang"], "springer")  # Springer-DOI, nicht frei
        p = ls.verifizieren(PAPER, metadaten)
        self.assertEqual((p["zugang"], p["pdf_url"]), ("frei", "https://zenodo.org/x.pdf"))
        falsch = ls.verifizieren({**PAPER, "titel": "Etwas ganz anderes über Brücken"}, metadaten)
        self.assertEqual(falsch["pruefung"]["status"], "durchgefallen")
        weg = ls.verifizieren({**PAPER, "doi": "10.9999/gibtsnicht"}, metadaten)
        self.assertEqual(weg["pruefung"]["status"], "durchgefallen")
        h = ls.verifizieren(HANSER, metadaten)
        self.assertEqual((h["pruefung"]["status"], h["isbn"]), ("ungeprueft", "9783446123456"))
        self.assertTrue(ls.gilt(h))
        self.assertFalse(ls.gilt(ls.verifizieren({**HANSER, "isbn": "", "url": "https://x.de"}, metadaten)))

    def test_vergleich_nachsichtig(self):
        meta = {"titel": "Edge Computing und Industrie 4.0: Anwendungsbereiche in der Schweizer Fertigungsindustrie",
                "jahr": 2022, "nachnamen": ["Appius"]}
        q = {"titel": "Edge Computing und Industrie 4.0", "jahr": 2021, "autoren": ["Appius, Dominik"]}
        self.assertEqual(ls.vergleichen(q, meta)["status"], "bestanden")
        self.assertEqual(ls.vergleichen({**q, "jahr": 2019}, meta)["status"], "durchgefallen")
        self.assertEqual(ls.vergleichen({**q, "titel": "Brückenbau aus Beton"}, meta)["status"], "durchgefallen")

    def test_kapitel_mit_buchtitel(self):
        kap = {**BUCH, "art": "kapitel", "titel": "Stücklistenwesen", "buch": "Produktionsplanung und -steuerung"}
        self.assertEqual(ls.verifizieren(kap, metadaten)["pruefung"]["status"], "bestanden")

    def test_zusammenfuehren_und_offen(self):
        a = ls.verifizieren(HANSER, metadaten)
        b = ls.verifizieren({**HANSER, "themen": ["stueckliste"], "isbn": "978-3-446-12345-6"}, metadaten)
        t = ls.zusammenfuehren([[a], [b]])
        self.assertEqual(len(t), 1)
        self.assertEqual(t[0]["themen"], ["maschinenfeedback", "stueckliste", "vision"])
        offen = ls.offene_themen(ls.luecken(PLAN), t, ziel=1)
        self.assertEqual(offen, [])
        self.assertEqual(len(ls.offene_themen(ls.luecken(PLAN), t, ziel=2)), 3)

    def test_dateiname_und_bestellzettel(self):
        b = ls.verifizieren(BUCH, metadaten)
        self.assertEqual(ls.dateiname(b), "Schuh_2012_Produktionsplanung-und-steuerung.pdf")
        zettel = ls.bestellzettel_md("CP", [b, ls.verifizieren(PAPER, metadaten)], ls.luecken(PLAN))
        self.assertIn("https://doi.org/10.1007/978-3-642-25427-7", zettel)
        self.assertIn("Dateiname: Schuh_2012_Produktionsplanung-und-steuerung.pdf", zettel)
        self.assertNotIn("Machine data", zettel)  # frei, gehört nicht auf den Zettel
        self.assertIn("nicht weitergeben", zettel)

    def test_quellen_ergaenzen_laesst_altes(self):
        with tempfile.TemporaryDirectory() as tmp:
            lit = Path(tmp)
            (lit / "quellen.json").write_text(json.dumps({"springer/Schuh_2012_Produktionsplanung-und-steuerung.pdf":
                                                          {"quelle": "alt"}}))
            b = ls.verifizieren(BUCH, metadaten)
            neu = ls.quellen_eintraege([b], {}, "21.12.2026")
            self.assertEqual(ls.quellen_ergaenzen(lit, neu), 0)
            self.assertEqual(json.loads((lit / "quellen.json").read_text())[
                "springer/Schuh_2012_Produktionsplanung-und-steuerung.pdf"]["quelle"], "alt")


class TestDurchfuehren(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.hier = Path(self._tmp.name)
        self.ordner = self.hier / "data" / ls.ORDNER / ID
        self.literatur = self.hier / "data" / "literatur"
        self.literatur.mkdir(parents=True)
        self.prompts = []

    def laufen_mit(self, runden_daten):
        def laufen(agent_name, hier, prompt, **kw):
            self.prompts.append(prompt)
            n = len([p for p in self.prompts if p.startswith("Literatursuche")])
            if prompt.startswith("Literatursuche"):
                (self.ordner / f"runde_{n}.json").write_text(json.dumps(runden_daten[n - 1]))
            return Ergebnis(text="ok", sitzung="s", ok=True, usd=1.5)
        return laufen

    def test_hartnaeckig_bis_ziel(self):
        runde1 = {"treffer": [BUCH, PAPER], "erfolglos": [{"thema": "vision", "gesucht": "Holzbau Vision 2040"}]}
        runde2 = {"treffer": [HANSER, {**BUCH, "themen": ["vision"], "titel": "Produktionsplanung und -steuerung"}],
                  "erfolglos": []}
        runde3 = {"treffer": [{**PAPER, "doi": "10.1016/j.autcon.2022.1", "themen": ["stueckliste"]}], "erfolglos": []}
        pdf = mock.MagicMock(return_value=b"%PDF-1.7 inhalt")
        th = ls.luecken(PLAN)
        erg = ls.durchfuehren(self.hier, self.ordner, {"id": ID}, "CP", th, self.laufen_mit([runde1, runde2, runde3]),
                              metadaten, pdf_laden=pdf, literatur=self.literatur, heute="21.12.2026")
        such = [p for p in self.prompts if p.startswith("Literatursuche")]
        self.assertEqual(len(such), 3)
        self.assertIn("Runde 2 von 3", such[1])
        self.assertIn("Holzbau Vision 2040", such[1])  # erfolglose Suche geht in die nächste Runde
        self.assertNotIn("- stueckliste:", such[1].split("Schon gefunden")[0].split("Such für diese Themen")[0])
        self.assertIn("- vision:", such[1])
        self.assertEqual(erg.usd, 4.5)
        pdf.assert_called_once_with("https://zenodo.org/x.pdf")
        geladen = self.literatur / "open_access" / "Muster_2022_Machine-data-feedback-in-timber-prefabrication.pdf"
        self.assertTrue(geladen.exists())
        quellen = json.loads((self.literatur / "quellen.json").read_text())
        self.assertIn("open_access/" + geladen.name, quellen)
        self.assertIn("springer/Schuh_2012_Produktionsplanung-und-steuerung.pdf", quellen)
        liste = (self.ordner / "Literaturliste.md").read_text()
        self.assertLess(liste.index("## Maschinenfeedback"), liste.index("## Erzeugnisstruktur"))
        self.assertIn("Liegt als PDF vor", liste)
        self.assertEqual([p.name for p in erg.dateien], ["Literaturliste.md", "Springer-Bestellzettel.md"])

    def test_setzt_fort_ohne_doppelte_kosten(self):
        th = ls.luecken(PLAN, themen={"stueckliste"})
        self.ordner.mkdir(parents=True)
        b = ls.verifizieren(BUCH, metadaten)
        h = ls.verifizieren({**HANSER, "themen": ["stueckliste"]}, metadaten)
        (self.ordner / "runde_1.geprueft.json").write_text(json.dumps({"treffer": [b, h], "erfolglos": []}))
        (self.ordner / "stand.json").write_text(json.dumps({"usd": 3.0, "runden": 1}))
        laufen = mock.MagicMock()
        erg = ls.durchfuehren(self.hier, self.ordner, {"id": ID}, "CP", th, laufen, metadaten)
        laufen.assert_not_called()  # Ziel schon erreicht
        self.assertEqual((erg.usd, len(erg.treffer)), (3.0, 2))

    def test_ungueltig_eine_nachbesserung_dann_verworfen(self):
        th = ls.luecken(PLAN, themen={"stueckliste"})
        kaputt = {"treffer": [{**BUCH, "art": "film"}]}
        laufen = self.laufen_mit([kaputt])
        with self.assertRaises(ls.SuchFehler):
            ls.durchfuehren(self.hier, self.ordner, {"id": ID}, "CP", th, laufen, metadaten, runden=1)
        self.assertTrue(self.prompts[1].startswith(str(Path("data") / ls.ORDNER / ID / "runde_1.json")))

    def test_kostengrenze(self):
        th = ls.luecken(PLAN, themen={"vision"})
        laufen = self.laufen_mit([{"treffer": [{**HANSER, "themen": ["vision"]}]}] * 3)
        erg = ls.durchfuehren(self.hier, self.ordner, {"id": ID}, "CP", th, laufen, metadaten, grenze_usd=5.0)
        self.assertEqual(len([p for p in self.prompts if p.startswith("Literatursuche")]), 1)
        self.assertTrue(any("Kostengrenze" in z for z in erg.zeilen))


class TestAuftrag(Ablauf):
    def setUp(self):
        super().setUp()
        lernen = self.hier / "data" / "lernen"
        (lernen / "computerbasierte-planung").mkdir(parents=True)
        (lernen / "computerbasierte-planung" / "pruefungsplan.json").write_text(json.dumps(PLAN))
        for p in (mock.patch.object(karten, "LERNEN", lernen),
                  mock.patch.object(literatur, "ORDNER", self.hier / "data" / "literatur")):
            p.start()
            self.addCleanup(p.stop)

    def test_telegram_mit_schwerpunkt(self):
        a = {"id": ID, "text": "Literatur: computerbasierte; Vortrag Thema 13 Maschinenfeedback", "modus": "erledigen"}
        with mock.patch.object(agent.literatursuche, "durchfuehren",
                               return_value=ls.Ergebnis(zeilen=["z"], luecken=[], usd=2.0)) as d:
            self.assertTrue(agent.auftrag_bearbeiten(a))
        self.assertEqual([t["id"] for t in d.call_args.args[4]], ["maschinenfeedback"])
        self.assertEqual(d.call_args.args[3], "Computerbasierte Planung")
        self.assertEqual(d.call_args.kwargs["hinweis"], "Vortrag Thema 13 Maschinenfeedback")
        self.assertEqual(daten_von(self.abschliessen)["titel"],
                         "Literatur Computerbasierte Planung (Vortrag Thema 13 Maschinenfeedback)")

    def test_arbeitsplatz_unbekanntes_modul(self):
        agent.art_auftrag(self.auftrag("literatur", {"Modul": "Statik"}))
        self.assertEqual(self.abschliessen.call_args.kwargs["status"], "fehlgeschlagen")
        self.assertIn("unbekannt", self.abschliessen.call_args.args[1])

    def test_gescheitert(self):
        with mock.patch.object(agent.literatursuche, "durchfuehren", side_effect=ls.SuchFehler("nichts")):
            agent.art_auftrag(self.auftrag("literatur", {"Modul": "Computerbasierte Planung"}))
        self.assertEqual(self.abschliessen.call_args.kwargs["status"], "fehlgeschlagen")


class TestArten(unittest.TestCase):
    def test_felder_und_modul(self):
        self.assertEqual(arten.literatur_felder("Literatur: Holzschutz; Bekämpfung"),
                         {"Modul": "Holzschutz", "Hinweis": "Bekämpfung"})
        self.assertEqual(arten.literatur_felder("literatursuche: Holzschutz"), {"Modul": "Holzschutz"})
        self.assertFalse(arten.ist_literaturauftrag("Literatur zu Holzschutz bitte"))
        module = {"holzschutz": "Holzschutz und Sanierung", "nachhaltigkeit": "Nachhaltigkeit"}
        self.assertEqual(arten.modul_suchen("sanierung", module), "holzschutz")
        with self.assertRaises(arten.ArtFehler):
            arten.modul_suchen("a", module)  # mehrdeutig


if __name__ == "__main__":
    unittest.main()
