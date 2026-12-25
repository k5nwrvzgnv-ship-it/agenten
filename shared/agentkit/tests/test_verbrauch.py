import json
import tempfile
import time
import unittest
from pathlib import Path

from agentkit import einstellungen, verbrauch

CFG = einstellungen.lade()


def stand(h5, d7, status="allowed", reset=None):
    return {"status": status, "5h": h5, "7d": d7, "reset_5h": reset, "reset_7d": reset, "reset_status": reset}


class TestVerbrauch(unittest.TestCase):
    def setUp(self):
        self.datei = Path(tempfile.mkdtemp()) / "v" / "laeufe.jsonl"

    def test_stufen(self):
        self.assertEqual(verbrauch.stufe(None, CFG), "normal")
        self.assertEqual(verbrauch.stufe(stand(0.1, 0.38), CFG), "normal")
        self.assertEqual(verbrauch.stufe(stand(0.5, 0.1), CFG), "sparen")
        self.assertEqual(verbrauch.stufe(stand(0.1, 0.7), CFG), "sparen")
        self.assertEqual(verbrauch.stufe(stand(0.8, 0.1), CFG), "nur_auftraege")
        self.assertEqual(verbrauch.stufe(stand(0.1, 0.95), CFG), "nur_auftraege")
        self.assertEqual(verbrauch.stufe(stand(1.0, 0.5, status="rejected"), CFG), "limit")

    def test_warnung_ist_kein_limit(self):
        # Fall 25.10.: allowed_warning bei 7d 76 %, 5h 21 % sperrte alle Läufe
        self.assertEqual(verbrauch.stufe(stand(0.21, 0.76, status="allowed_warning"), CFG), "sparen")
        self.assertEqual(verbrauch.stufe(stand(0.1, 0.1, status="allowed_warning"), CFG), "normal")
        self.assertTrue(verbrauch.gesperrt("rejected"))
        self.assertFalse(verbrauch.gesperrt("allowed_warning"))

    def test_event_umwandeln(self):
        info = {"status": "allowed", "resetsAt": 100, "unifiedWindows": {
            "five_hour": {"utilization": 0, "resetsAt": 100}, "seven_day": {"utilization": 0.38, "resetsAt": 200}}}
        a = verbrauch.auslastung_aus_event(info)
        self.assertEqual((a["5h"], a["7d"], a["reset_7d"]), (0, 0.38, 200))

    def test_letzter_stand_und_ablauf(self):
        self.assertIsNone(verbrauch.letzter_stand(self.datei))
        jetzt = time.time()
        verbrauch.protokollieren({"agent": "uni", "auslastung": stand(0.9, 0.2, reset=jetzt + 3600)}, self.datei)
        verbrauch.protokollieren({"agent": "uni", "ok": False}, self.datei)  # ohne Auslastung
        self.assertEqual(verbrauch.letzter_stand(self.datei)["5h"], 0.9)
        # nach dem Reset zählt das Fenster als 0, ein altes Limit gilt nicht mehr
        verbrauch.protokollieren({"agent": "uni", "auslastung": stand(1.0, 0.2, "rejected", reset=jetzt - 1)}, self.datei)
        s = verbrauch.letzter_stand(self.datei)
        self.assertEqual((s["5h"], s["status"]), (0.0, "allowed"))
        self.assertEqual(verbrauch.stufe(s, CFG), "normal")

    def test_stand_je_konto(self):
        jetzt = time.time()
        verbrauch.protokollieren({"agent": "uni", "auslastung": stand(1.0, 0.5, "rejected", reset=jetzt + 3600)},
                                 self.datei)  # alter Eintrag ohne Konto zählt als ALT_KONTO
        verbrauch.protokollieren({"agent": "uni", "konto": "login", "auslastung": stand(0.1, 0.3, reset=jetzt + 3600)},
                                 self.datei)
        verbrauch.protokollieren({"agent": "vinted", "konto": "login", "ok": True}, self.datei)  # ohne Auslastung
        self.assertEqual(verbrauch.letzter_stand(self.datei, konto="login")["5h"], 0.1)
        self.assertEqual(verbrauch.letzter_stand(self.datei, konto="token")["status"], "rejected")
        self.assertEqual(verbrauch.letzter_stand(self.datei)["5h"], 0.1)  # ohne konto: letzter überhaupt
        self.assertIsNone(verbrauch.letzter_stand(self.datei, konto="anderes"))
        self.assertEqual(verbrauch.konto_aus({"konto": {"quelle": "login"}}), "login")
        self.assertEqual(verbrauch.konto_aus({}), "token")
        je_agent = {"konto": {"quelle": "login", "agenten": {"familie": "api"}}}
        self.assertEqual([verbrauch.konto_aus(je_agent, a) for a in ("familie", "uni", None)], ["api", "login", "login"])

    def test_monat_usd(self):
        dezember = time.mktime((2026, 12, 25, 12, 0, 0, 0, 0, -1))
        for agent, konto, zeit, usd in (("familie", "api", dezember, 0.5), ("familie", "api", dezember - 40 * 86400, 9),
                                        ("familie", "login", dezember, 9), ("uni", "api", dezember, 9)):
            verbrauch.protokollieren({"agent": agent, "konto": konto, "usd": usd, "zeit": zeit}, self.datei)
        self.assertEqual(verbrauch.monat_usd("familie", "api", self.datei, dezember), 0.5)
        self.assertEqual(time.localtime(verbrauch.naechster_monat(dezember))[:4], (2027, 1, 1, 0))

    def test_heute_und_kaputte_zeile(self):
        verbrauch.protokollieren({"agent": "uni", "ok": True, "tokens": 100, "dauer_s": 60, "usd": 0.1}, self.datei)
        verbrauch.protokollieren({"agent": "uni", "ok": False, "tokens": 50, "dauer_s": 30, "usd": 0.05}, self.datei)
        with open(self.datei, "a") as f:
            f.write("{kaputt\n")
        h = verbrauch.heute(self.datei)["uni"]
        self.assertEqual((h["laeufe"], h["tokens"], h["fehler"]), (2, 150, 1))
        self.assertAlmostEqual(h["minuten"], 1.5)

    def test_woche_je_agent(self):
        jetzt = 1_800_000_000.0
        self.datei.parent.mkdir(parents=True, exist_ok=True)
        with open(self.datei, "w") as f:
            for zeit, agent, instanz, usd in ((jetzt - 8 * 86400, "uni", None, 5.0), (jetzt - 6 * 86400, "uni", None, 1.5),
                                              (jetzt - 60, "uni", None, 0.25), (jetzt - 3600, "theater", "lia", 7.0),
                                              (jetzt - 3600, "uni", None, None)):
                f.write(json.dumps({"zeit": zeit, "agent": agent, "instanz": instanz, "usd": usd, "ok": True}) + "\n")
        w = verbrauch.woche(self.datei, jetzt)
        self.assertEqual(set(w), {"uni", "lia/theater"})
        self.assertEqual((w["uni"]["laeufe"], w["uni"]["usd"]), (3, 1.75))  # der 8 Tage alte Lauf zählt nicht
        self.assertEqual(w["lia/theater"]["usd"], 7.0)

    def test_kosten_je_auftrag(self):
        self.assertIsNone(verbrauch.kosten("a1", self.datei))
        verbrauch.protokollieren({"agent": "uni", "auftrag": "a1", "usd": 0.25}, self.datei)
        verbrauch.protokollieren({"agent": "uni", "auftrag": "a1", "usd": 0.5}, self.datei)
        verbrauch.protokollieren({"agent": "uni", "auftrag": "a2", "usd": 3}, self.datei)
        self.assertEqual(verbrauch.kosten("a1", self.datei), 0.75)
        self.assertEqual(verbrauch.kosten_je({"a1", "a2", "a9"}, self.datei), {"a1": 0.75, "a2": 3})

    def test_letzte_je_instanz(self):
        for i in range(4):
            verbrauch.protokollieren({"agent": "uni", "auftrag": f"a{i}", "usd": i, "ok": True}, self.datei)
        verbrauch.protokollieren({"agent": "unterricht", "instanz": "lia", "auftrag": "l1", "usd": 9}, self.datei)
        letzte = verbrauch.letzte(3, datei=self.datei)
        self.assertEqual([e["auftrag"] for e in letzte], ["a3", "a2", "a1"])
        self.assertEqual([e["auftrag"] for e in verbrauch.letzte(5, "lia", self.datei)], ["l1"])


class TestEinstellungen(unittest.TestCase):
    def test_kein_bash(self):
        cfg = {"werkzeuge": {"standard": ["Read"], "boese": ["Read", "Bash"]}}
        with self.assertRaises(ValueError):
            einstellungen.werkzeuge(cfg, "boese")
        self.assertEqual(einstellungen.werkzeuge(cfg, "unbekannt"), ["Read"])


class InstanzVerbrauchTest(unittest.TestCase):
    def test_heute_trennt_instanzen(self):
        with tempfile.TemporaryDirectory() as d:
            datei = Path(d) / "laeufe.jsonl"
            verbrauch.protokollieren({"agent": "uni", "instanz": None, "ok": True, "tokens": 10}, datei)
            verbrauch.protokollieren({"agent": "unterricht", "instanz": "lia", "ok": True, "tokens": 5}, datei)
            verbrauch.protokollieren({"agent": "uni", "ok": False, "tokens": 1}, datei)  # alter Eintrag ohne Feld
            heute = verbrauch.heute(datei)
            self.assertEqual(set(heute), {"uni", "lia/unterricht"})
            self.assertEqual(heute["uni"]["laeufe"], 2)


class EinstellungenInstanzTest(unittest.TestCase):
    def test_instanz_ergaenzt_nur_werkzeuge(self):
        with tempfile.TemporaryDirectory() as d:
            basis, eigen = Path(d) / "basis.toml", Path(d) / "eigen.toml"
            basis.write_text('[parallel]\nnormal = 2\n[werkzeuge]\nstandard = ["Read"]\n')
            cfg = einstellungen.lade(basis, eigen)  # ohne eigene Datei
            self.assertEqual(cfg["werkzeuge"], {"standard": ["Read"]})
            eigen.write_text('[werkzeuge]\nunterricht = ["Read", "WebSearch"]\n')
            cfg = einstellungen.lade(basis, eigen)
            self.assertEqual(cfg["werkzeuge"]["unterricht"], ["Read", "WebSearch"])
            self.assertEqual(cfg["parallel"]["normal"], 2)
            eigen.write_text("[parallel]\nnormal = 9\n")
            with self.assertRaises(ValueError):
                einstellungen.lade(basis, eigen)

    def test_webfetch_domains(self):
        cfg = {"webfetch": {"recherche": ["BPB.de", " archive.org"], "leer": [], "boese": ["https://x.de"]}}
        self.assertEqual(einstellungen.webfetch_domains(cfg, "recherche"), ["bpb.de", "archive.org"])
        self.assertIsNone(einstellungen.webfetch_domains(cfg, "uni"))
        self.assertIsNone(einstellungen.webfetch_domains({}, "uni"))
        for agent in ("leer", "boese"):
            with self.assertRaises(ValueError):
                einstellungen.webfetch_domains(cfg, agent)
        for falsch in ["*.bpb.de", "bpb.de/pfad", "bpb.de:443", "localhost", "bpb", ""]:
            with self.assertRaises(ValueError, msg=falsch):
                einstellungen.webfetch_domains({"webfetch": {"a": [falsch]}}, "a")

    def test_webfetch_aus_der_instanz(self):
        with tempfile.TemporaryDirectory() as d:
            basis, eigen = Path(d) / "basis.toml", Path(d) / "eigen.toml"
            basis.write_text('[werkzeuge]\nstandard = ["Read"]\n[webfetch]\nrecherche = ["bpb.de"]\n')
            self.assertEqual(einstellungen.lade(basis, eigen)["webfetch"], {"recherche": ["bpb.de"]})
            eigen.write_text('[webfetch]\nrecherche = ["zdf.de"]\n')
            self.assertEqual(einstellungen.webfetch_domains(einstellungen.lade(basis, eigen), "recherche"), ["zdf.de"])

    def test_echte_einstellungen_gueltig(self):
        cfg = einstellungen.lade()
        for agent in cfg.get("webfetch", {}):
            self.assertIn("WebFetch", einstellungen.werkzeuge(cfg, agent))
            self.assertTrue(einstellungen.webfetch_domains(cfg, agent))

    def test_weitergabe_nur_aus_der_eigenen_instanz(self):
        with tempfile.TemporaryDirectory() as d:
            basis, eigen = Path(d) / "basis.toml", Path(d) / "eigen.toml"
            basis.write_text('[werkzeuge]\nstandard = ["Read"]\n[weitergabe]\nuni = ["dokumente"]\n')
            self.assertTrue(einstellungen.weitergabe_erlaubt(einstellungen.lade(basis, basis), "uni", "dokumente"))
            self.assertFalse(einstellungen.weitergabe_erlaubt(einstellungen.lade(basis, basis), "dokumente", "uni"))
            cfg = einstellungen.lade(basis, eigen)  # andere Instanz ohne eigene Datei: keine Weitergabe
            self.assertFalse(einstellungen.weitergabe_erlaubt(cfg, "uni", "dokumente"))
            eigen.write_text('[weitergabe]\nunterricht = ["material"]\n')
            cfg = einstellungen.lade(basis, eigen)
            self.assertTrue(einstellungen.weitergabe_erlaubt(cfg, "unterricht", "material"))
            self.assertFalse(einstellungen.weitergabe_erlaubt(cfg, "uni", "dokumente"))

if __name__ == "__main__":
    unittest.main()
