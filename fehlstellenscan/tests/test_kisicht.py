"""KI-Sicht (aufnahme/kisicht.py, vorlabel_claude.auftrag_rechnen): Schätzung, Start nur mit bestätigten Kosten,
Stand für die Seite, Einfügen fertiger Balken, Abbrechen. Claude wird nie aufgerufen (fragen ist ersetzt)."""

import json
import math
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

import claudelabel as cl
import vorlabel_claude as vc
from agentkit import claude_lauf
from aufnahme import kisicht as ki
from aufnahme import klassen as kl
from aufnahme import server as s
from tests import test_neurolign_server as ns


class Logik(unittest.TestCase):
    def test_je_foto_aus_laeufen_sonst_startwert(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            self.assertEqual(ki.je_foto(d), ki.USD_JE_FOTO)
            for name, usd, n in (("a", 1.0, 10), ("b", 0.0, 4), ("c", 2.0, 30)):
                (d / name).mkdir()
                (d / name / "stand.json").write_text(json.dumps({"usd": usd, "fotos_fertig": n}))
            self.assertEqual(ki.je_foto(d), 0.075)              # 3 USD / 40 Fotos, Lauf ohne Kosten zählt nicht

    def test_auswahl_auch_pruefbalken(self):
        class Kette:                                        # Jan 28.11.2026: Prüf- und Testbalken nicht gesperrt
            def ids(self): return ["B001", "B002"]
            def teile(self): return {"B001": {"teil": "val"}, "B002": {"teil": "test"}}
            def lesen(self, b): return b
            def gezeigt(self, b): return [{"name": b + "_a"}] if b == "B001" else []
        a = ki.auswahl(Kette(), {"balken": ["B001", "B002", "B009"], "fotos": []})
        self.assertEqual(a["B001"], {"status": "wartet", "fotos": ["B001_a"]})
        self.assertEqual(a["B002"], {"status": "leer", "fotos": []})
        self.assertEqual(a["B009"]["status"], "fehler")

    def test_schaetzung(self):
        wahl = {"B001": {"status": "wartet", "fotos": ["a", "b", "c"]}, "B002": {"status": "gesperrt", "fotos": []}}
        self.assertEqual(ki.schaetzung(wahl, 0.1), {"fotos": 3, "usd": 0.3, "je_foto": 0.1})

    def test_eingaben(self):
        a = ki.eingaben_pruefen({"balken": ["B001", "B001"], "konf": 0.5, "genau": "fein", "klassen": [1]}, {1, 2})
        self.assertEqual(a, {"balken": ["B001"], "fotos": [], "konf": 0.5, "klassen": [1],
                             "genau": "fein"})
        for falsch in ({"balken": []}, {"balken": ["x"]}, {"balken": ["B001"], "konf": 2}, ["B001"]):
            with self.assertRaises(ValueError):
                ki.eingaben_pruefen(falsch, {1})

    def test_befehl_mit_speichergrenze(self):
        b = ki.befehl(Path("/py"), Path("/v.py"), Path("/x/20261128-1"))
        self.assertEqual(b[:4], ["systemd-run", "--user", "--scope", "--quiet"])
        self.assertIn(f"MemoryMax={ki.SPEICHER}", b)
        self.assertEqual(b[-4:], ["/py", "/v.py", "--auftrag", "/x/20261128-1"])
        self.assertEqual(ki.befehl(Path("/py"), Path("/v.py"), Path("/x/1"), scope=False)[0], "/py")

    def test_fuer_seite(self):
        auftrag = {"id": "1", "schaetzung": {"fotos": 4, "usd": 0.4},
                   "wahl": {"B1": {"status": "wartet", "fotos": ["a", "b"]}, "B2": {"status": "wartet", "fotos": ["c"]},
                            "B3": {"status": "gesperrt", "fotos": []}}}
        st = {"status": "rechnen", "usd": 0.123, "balken": {"B1": {"status": "fertig", "n": 2, "m": 2},
                                                             "B2": {"status": "rechnen", "n": 0, "m": 1}}}
        x = ki.fuer_seite(auftrag, st, {}, True)
        self.assertEqual((x["modell"], x["status"], x["usd"]), (ki.NAME, "rechnen", 0.12))
        self.assertEqual(x["balken"]["B1"], {"status": "rechnen", "n": 2, "m": 2})       # fertig erst nach Einfügen
        self.assertEqual(x["balken"]["B3"], {"status": "gesperrt"})
        self.assertEqual(ki.fuer_seite(auftrag, st, {"B1": 5}, True)["balken"]["B1"], {"status": "fertig", "neu": 5})
        tot = ki.fuer_seite(auftrag, st, {"B1": 5}, False)                              # Prozess gestorben
        self.assertEqual(tot["status"], "fehler")
        self.assertEqual(tot["balken"]["B2"]["status"], "fehler")
        fertig = ki.fuer_seite(auftrag, {**st, "status": "fertig"}, {}, False)
        self.assertEqual(fertig["status"], "rechnen")                                    # noch nicht eingefügt


class Einstellungen(unittest.TestCase):
    def test_nur_gewaehlt_und_konfidenz(self):
        d = kl.standard()
        kl.gruppenklassen(d)
        ids = {k["schluessel"]: k["id"] for k in d["klassen"]}
        g = cl.nur_gewaehlt(d, [ids["crack"]])
        self.assertEqual([k["schluessel"] for k in g["klassen"] if k["aktiv"]], ["crack"])
        self.assertIs(cl.nur_gewaehlt(d, None), d)
        p = cl.prompt([{"name": "F", "datei": "/F.jpg", "breite_mm": 1, "hoehe_mm": 1, "holz": "Holz"}], g)
        self.assertIn("- crack:", p)
        self.assertNotIn("- nagelloch:", p)
        funde = [{"k": "crack", "box": [0, 0, 1, 1], "s": 0.3}, {"k": "crack", "box": [0, 0, 1, 1], "s": 0.6}]
        self.assertEqual([f["s"] for f in cl.nach_konfidenz(funde, 0.5)], [0.6])

    def test_vereinfacht_mit_stufe(self):
        kreis = [[0.5 + 0.3 * math.cos(i / 50), 0.5 + 0.3 * math.sin(i / 50)] for i in range(314)]
        linie = {"k": 4, "p": kreis[:5], "l": [[0, 0], [1, 1]], "w": 0.01}
        aus = cl.vereinfacht([{"k": 1, "p": kreis}, linie], 1000, 1000, "grob")
        self.assertLess(len(aus[0]["p"]), 40)
        self.assertEqual(aus[0]["v"], "grob")
        self.assertEqual(aus[1]["p"], linie["p"])                                         # Linien bleiben
        lang = cl.vereinfacht([{**linie, "p": [[i / 3000, 0.5] for i in range(3000)]}], 1000, 1000, "grob")[0]
        self.assertLessEqual(len(lang["p"]), 200)                         # Umriss eines langen Risses ausgedünnt
        self.assertEqual(lang["l"], linie["l"])


class Prozess:
    """Wie Popen, rechnet aber auftrag_rechnen im selben Prozess mit ersetztem Claude."""

    def __init__(self, ordner: Path, fragen):
        self.pid = 999999
        self.t = threading.Thread(target=vc.auftrag_rechnen, args=(ordner, 4, fragen), daemon=True)
        self.t.start()

    def poll(self):
        return None if self.t.is_alive() else 0

    def wait(self, zeit=None):
        self.t.join(zeit)
        return 0


class ImServer(unittest.TestCase):
    """Ganzer Weg im Servermodus: schätzen, bestätigen, rechnen (ohne Claude), einfügen."""

    ruf, balken = ns.Servermodus.ruf, ns.Servermodus.balken

    def setUp(self):
        self.prozesse = []
        self.kachelaufrufe = 0
        self.kacheln_stumm = False

        def fragen(text, lese, cfg):
            self.assertEqual(cfg["konto"], {"quelle": "login"})                        # Jans Login nur hier
            namen = [p.stem for p in lese.glob("*.jpg")]
            if lese.parent.name == "kacheln":                       # Kachelrunde: nur Risse, je Kachel einer
                self.kachelaufrufe += 1
                if self.kacheln_stumm:
                    return claude_lauf.Ergebnis("kein JSON", None, True, usd=0.05)
                funde = {n: [{"k": "crack", "box": [40, 10, 45, 90], "s": 0.9}] for n in namen if n in text}
            else:                                                   # ganzes Foto: Loch, Abplatzung, ein Riss
                funde = {n: [{"k": "nagelloch", "box": [40, 40, 45, 46], "s": 0.9},
                             {"k": "abplatzung", "box": [10, 10, 30, 30], "s": 0.2},
                             {"k": "crack", "box": [60, 10, 65, 90], "s": 0.9}] for n in namen if n in text}
            return claude_lauf.Ergebnis(json.dumps({"fotos": funde}), None, True, usd=0.05)

        def starter(befehl, log):
            p = Prozess(Path(befehl[-1]), fragen)
            self.prozesse.append(p)
            return p

        self.pause, vc.PAUSE_S = vc.PAUSE_S, 0
        self.ordner = tempfile.TemporaryDirectory()
        self.ablage = Path(self.ordner.name) / "aufnahmen"
        self.server = s.server_bauen(self.ablage, "127.0.0.1", 0, True, Path(sys.executable), ki_starter=starter)
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.ki_abholen, ki.ABHOLEN_S = ki.ABHOLEN_S, 0.05

    def tearDown(self):
        vc.PAUSE_S, ki.ABHOLEN_S = self.pause, self.ki_abholen
        for p in self.prozesse:
            p.wait(20)
        self.server.shutdown()
        self.server.server_close()
        self.ordner.cleanup()

    def test_ohne_mac_mit_ki_sicht(self):
        st, j = self.ruf("/api/vorlabeln")
        self.assertEqual(st, 200)
        self.assertIs(j["mac"], False)
        self.assertEqual(j["ki"], {"name": "KI-Sicht", "lauf": None})

    def test_schaetzen_bestaetigen_rechnen_einfuegen(self):
        b = self.balken()
        for farbe in ((120, 90, 60), (90, 70, 50)):
            self.ruf(f"/api/hochladen?balken={b}&seite=1", roh=ns.jpeg(farbe, (400, 300)))
        d = {"balken": [b], "konf": 0.5, "genau": "mittel"}
        st, sch = self.ruf("/api/kisicht-schaetzen", d)
        self.assertEqual(st, 200, sch)
        self.assertEqual((sch["fotos"], sch["usd"], sch["balken"]), (2, round(2 * ki.USD_JE_FOTO_KACHELN, 2), {b: 2}))   # Risse sind gewählt: mit Kacheln
        st, f = self.ruf("/api/kisicht", d)
        self.assertEqual(st, 400)                                            # ohne bestätigte Kosten kein Start
        st, f = self.ruf("/api/kisicht", d | {"usd": 0.01})
        self.assertEqual(st, 400)
        self.assertIn("neu bestätigen", f["fehler"])
        st, lauf = self.ruf("/api/kisicht", d | {"usd": sch["usd"]}, wer="felix")
        self.assertEqual(st, 200, lauf)
        self.assertEqual(lauf["modell"], "KI-Sicht")
        self.assertEqual(self.ruf("/api/kisicht", d | {"usd": sch["usd"]})[0], 400)   # einer auf einmal
        self.prozesse[0].wait(20)
        for _ in range(400):
            lauf = self.ruf("/api/vorlabeln")[1]["ki"]["lauf"]
            if lauf["status"] != "rechnen":
                break
            time.sleep(0.05)
        self.assertEqual(lauf["status"], "fertig", lauf)
        self.assertEqual(lauf["balken"][b], {"status": "fertig", "neu": 10})
        self.assertEqual(lauf["usd"], 0.15)                                  # 1 Lauf ganze Fotos, 2 Läufe Kacheln
        self.assertEqual(self.kachelaufrufe, 2)                              # 8 Kacheln, je 4 in einem Lauf
        ordner = self.ablage.parent / "ki-sicht" / lauf["id"]
        self.assertEqual(json.loads((ordner / "auftrag.json").read_text())["von"], "felix")
        labels = [json.loads(p.read_text()) for p in (self.ablage / b / "labels").glob("*.json")]
        objekte = [o for x in labels for o in x["objekte"]]
        klasse = {k["schluessel"]: k["id"] for k in self.server.werk.kette.klassen()["klassen"]}
        self.assertEqual(sum(o["k"] == klasse["nagelloch"] for o in objekte), 2)    # Abplatzung unter 50 % fällt weg
        # Risse: 4 Kacheln je Foto; die 2 Risse vom ganzen Foto sind ersetzt (sonst wären es 10)
        self.assertEqual(sum(o["k"] == klasse["crack"] for o in objekte), 8)
        self.assertEqual(len(objekte), 10)
        self.assertTrue(all(o["q"] == "ki-sicht" and o["v"] == "mittel" and not o["ok"] for o in objekte))
        # Nach Neustart des Diensts: nichts doppelt
        neu = ki.KiSicht(self.server.werk.kette, self.ablage.parent / "ki-sicht", Path(sys.executable), Path("x"))
        self.assertEqual(neu.abholen(), 0)
        self.assertEqual(neu.lauf()["balken"][b], {"status": "fertig", "neu": 10})
        self.assertEqual(ki.je_foto(self.ablage.parent / "ki-sicht"), ki.USD_JE_FOTO)    # Läufe ohne Kacheln: keine vorhanden
        self.assertEqual(ki.je_foto(self.ablage.parent / "ki-sicht", True), 0.075)   # 0,15 USD für 2 Fotos

    def laufen(self, d: dict) -> tuple[dict, list[dict]]:
        """Zwei Fotos hochladen, schätzen, starten, abwarten. Gibt Schätzung, Lauf und eingefügte Objekte zurück."""
        b = self.balken()
        for farbe in ((120, 90, 60), (90, 70, 50)):
            self.ruf(f"/api/hochladen?balken={b}&seite=1", roh=ns.jpeg(farbe, (400, 300)))
        st, sch = self.ruf("/api/kisicht-schaetzen", {**d, "balken": [b]})
        self.assertEqual(st, 200, sch)
        st, lauf = self.ruf("/api/kisicht", {**d, "balken": [b], "usd": sch["usd"]})
        self.assertEqual(st, 200, lauf)
        self.prozesse[0].wait(20)
        for _ in range(400):
            lauf = self.ruf("/api/vorlabeln")[1]["ki"]["lauf"]
            if lauf["status"] != "rechnen":
                break
            time.sleep(0.05)
        self.assertEqual(lauf["status"], "fertig", lauf)
        labels = [json.loads(p.read_text()) for p in (self.ablage / b / "labels").glob("*.json")]
        return sch, lauf, [o for x in labels for o in x["objekte"]]

    def klasse(self, schluessel: str) -> int:
        return {k["schluessel"]: k["id"] for k in self.server.werk.kette.klassen()["klassen"]}[schluessel]

    def test_ohne_rissklasse_keine_kacheln(self):
        sch, lauf, objekte = self.laufen({"konf": 0.5, "genau": "mittel", "klassen": [self.klasse("nagelloch")]})
        self.assertEqual(sch["usd"], round(2 * ki.USD_JE_FOTO, 2))
        self.assertEqual(self.kachelaufrufe, 0)
        self.assertEqual(lauf["usd"], 0.05)
        self.assertEqual([o["k"] for o in objekte], [self.klasse("nagelloch")] * 2)

    def test_kacheln_ohne_antwort_behalten_die_risse_vom_ganzen_foto(self):
        self.kacheln_stumm = True
        sch, lauf, objekte = self.laufen({"konf": 0.5, "genau": "mittel"})
        self.assertEqual(self.kachelaufrufe, 2)
        self.assertEqual(sum(o["k"] == self.klasse("crack") for o in objekte), 2)     # je Foto der eine vom ganzen Foto
        self.assertEqual(sum(o["k"] == self.klasse("nagelloch") for o in objekte), 2)

    def test_herkunft_und_anmeldung(self):
        self.assertEqual(self.ruf("/api/kisicht", {"balken": ["B501"]}, wer=None)[0], 403)
        self.assertEqual(self.ruf("/api/kisicht", {"balken": ["B501"]}, herkunft="https://boese.example")[0], 403)
        self.assertEqual(self.ruf("/api/kisicht-abbrechen", {})[0], 400)


class Abbrechen(unittest.TestCase):
    def test_echter_prozess_wird_beendet(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)

            class Kette:
                def klassen(self):
                    x = kl.standard()
                    kl.gruppenklassen(x)
                    return x

                def ids(self):
                    return ["B001"]

                def teile(self):
                    return {"B001": {"teil": "train"}}

                def lesen(self, b):
                    return {"id": b}

                def gezeigt(self, b):
                    return [{"name": "B001_S1_0"}]

            def starter(befehl, log):
                return subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"],
                                        start_new_session=True)
            k = ki.KiSicht(Kette(), d, Path(sys.executable), Path("x"), starter=starter)
            lauf = k.starten({"balken": ["B001"], "usd": 1})
            self.assertEqual(lauf["status"], "rechnen")
            self.assertEqual(lauf["balken"]["B001"], {"status": "wartet"})
            x = k.abbrechen()
            self.assertEqual(x["status"], "abgebrochen")
            self.assertEqual(x["balken"]["B001"]["status"], "abgebrochen")
            self.assertIsNotNone(k.prozess.poll())
            with self.assertRaises(ValueError):
                k.abbrechen()


if __name__ == "__main__":
    unittest.main()
