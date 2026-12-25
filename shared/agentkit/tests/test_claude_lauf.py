import copy
import json
import os
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from agentkit import auftraege, claude_lauf, einstellungen, ereignis, verbrauch, vorgaenge

CFG = einstellungen.lade()
TOKEN_CFG = {**CFG, "konto": {"quelle": "token"}}

# Nachgebautes claude: schreibt seine Argumente in args.json und gibt stream-json aus.
FAKE = """#!/usr/bin/env python3
import json, os, sys, time
json.dump(sys.argv[1:], open("args.json", "w"))
json.dump({k: os.environ.get(k) for k in ("CLAUDE_CODE_OAUTH_TOKEN", "ANTHROPIC_API_KEY")}, open("env.json", "w"))
modus = os.environ.get("FAKE_MODUS", "ok")
if modus == "langsam":
    time.sleep(5)
if modus == "abgelaufen":
    print(json.dumps({"type": "result", "subtype": "success", "is_error": True, "num_turns": 1, "duration_ms": 900,
        "result": "Failed to authenticate: OAuth session expired and could not be refreshed", "usage": {}}))
    sys.exit(1)
print(json.dumps({"type": "assistant", "message": {"content": [
    {"type": "text", "text": "Ich lese"}, {"type": "tool_use", "name": "Read", "input": {"file_path": "geheim.txt"}}]}}))
sys.stdout.flush()
if modus == "kind":
    import subprocess
    kind = subprocess.Popen(["sleep", "30"])
    open("kind.pid", "w").write(str(kind.pid))
    time.sleep(30)
status = {"limit": "rejected", "warnung": "allowed_warning"}.get(modus, "allowed")
print(json.dumps({"type": "rate_limit_event", "rate_limit_info": {"status": status, "resetsAt": 4102444800,
    "unifiedWindows": {"five_hour": {"utilization": 0.2, "resetsAt": 4102444800},
                       "seven_day": {"utilization": 0.4, "resetsAt": 4102444800}}}}))
print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": "Fertig",
    "session_id": "sitzung-1", "num_turns": 3, "duration_ms": 1500, "total_cost_usd": 0.05,
    "usage": {"input_tokens": 10, "output_tokens": 20, "cache_creation_input_tokens": 100,
              "cache_read_input_tokens": 1000}, "permission_denials": []}))
"""


class TestClaudeLauf(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.fake = self.tmp / "claude"
        self.fake.write_text(FAKE)
        self.fake.chmod(0o755)
        self.agent_dir = self.tmp / "uni"
        self.agent_dir.mkdir()
        (self.agent_dir / "STATUS.md").write_text("## Gelernte Regeln\n- 16.10.2026: Quellen mit Seite\n")
        self.protokoll = self.tmp / "v" / "laeufe.jsonl"
        self.slots = self.tmp / "plaetze"
        p = mock.patch.object(claude_lauf, "CLAUDE_BIN", str(self.fake))
        p.start()
        self.addCleanup(p.stop)
        self.konto_env = self.tmp / "konto.env"
        self.konto_env.write_text("CLAUDE_CODE_OAUTH_TOKEN=token-agentenkonto\n")
        self.konto_env.chmod(0o600)
        p = mock.patch.object(claude_lauf, "KONTO_ENV", self.konto_env)
        p.start()
        self.addCleanup(p.stop)
        os.environ.pop("FAKE_MODUS", None)
        self.ereignis_dir = self.tmp / "ereignisse"
        p = mock.patch.object(ereignis, "ORDNER", self.ereignis_dir)
        p.start()
        self.addCleanup(p.stop)

    def lauf(self, cfg=CFG, **kw):
        return claude_lauf.laufen("uni", self.agent_dir, "Prüfe Fristen", cfg=cfg,
                                  slot_dir=self.slots, protokoll=self.protokoll, **kw)

    def args(self):
        return json.loads((self.agent_dir / "args.json").read_text())

    def test_normaler_lauf(self):
        e = self.lauf(auftrag_id="a1")
        self.assertTrue(e.ok)
        self.assertEqual((e.text, e.sitzung, e.schritte, e.tokens), ("Fertig", "sitzung-1", 3, 1130))
        a = self.args()
        tools = a[a.index("--tools") + 1: a.index("--strict-mcp-config")]
        self.assertEqual(tools, einstellungen.werkzeuge(CFG, "uni"))
        self.assertNotIn("Bash", tools)
        self.assertEqual(a[a.index("--model") + 1], "sonnet")
        self.assertEqual(a[a.index("--permission-mode") + 1], "acceptEdits")
        rechte = json.loads(a[a.index("--settings") + 1])["permissions"]
        self.assertIn("Read(**/.env)", rechte["deny"])
        for geschuetzt in ("Edit(**/*.py)", "Write(**/*.py)", "Edit(**/STATUS.md)", "Write(**/.venv/**)"):
            self.assertIn(geschuetzt, rechte["deny"])
        # uni hat WebSearch und WebFetch nur auf [webfetch] uni (02.11.2026); Write/Edit nie pauschal erlaubt
        self.assertEqual(rechte["allow"][0], "WebSearch")
        self.assertIn("WebFetch(domain:doi.org)", rechte["allow"])
        self.assertTrue(all(r.startswith("WebFetch(domain:") for r in rechte["allow"][1:]))
        system = a[a.index("--append-system-prompt") + 1]
        self.assertIn("nie selbst nach außen", system)
        self.assertIn("Quellen mit Seite", system)
        eintrag = json.loads(self.protokoll.read_text().splitlines()[-1])
        self.assertEqual((eintrag["agent"], eintrag["auftrag"], eintrag["tokens"]), ("uni", "a1", 1130))
        self.assertEqual(eintrag["auslastung"]["7d"], 0.4)

    def test_jans_login(self):
        cfg = copy.deepcopy(CFG)
        cfg["konto"] = {"quelle": "login"}
        with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "fremd", "CLAUDE_CODE_OAUTH_TOKEN": "alt"}):
            self.lauf(cfg)
        env = json.loads((self.agent_dir / "env.json").read_text())
        self.assertEqual(env, {"CLAUDE_CODE_OAUTH_TOKEN": None, "ANTHROPIC_API_KEY": None})
        self.konto_env.unlink()  # Login braucht keinen Token
        self.assertTrue(self.lauf(cfg).ok)

    def test_unbekannte_quelle(self):
        cfg = copy.deepcopy(CFG)
        cfg["konto"] = {"quelle": "geraten"}
        with self.assertRaises(claude_lauf.KeinKonto):
            self.lauf(cfg)

    def test_api_schluessel_nur_fuer_den_eingetragenen_agenten(self):
        cfg = copy.deepcopy(CFG)
        cfg["konto"] = {"quelle": "login", "api_monatslimit_usd": 1, "agenten": {"uni": "api"}}
        with self.assertRaises(claude_lauf.KeinKonto):  # kein Schlüssel: kein Rückfall auf Jans Login
            self.lauf(cfg)
        self.assertFalse((self.agent_dir / "args.json").exists())
        (self.agent_dir / ".env").write_text("ANTHROPIC_API_KEY=sk-probe\n")
        (self.agent_dir / ".env").chmod(0o600)
        self.assertTrue(self.lauf(cfg).ok)
        env = json.loads((self.agent_dir / "env.json").read_text())
        self.assertEqual(env, {"CLAUDE_CODE_OAUTH_TOKEN": None, "ANTHROPIC_API_KEY": "sk-probe"})
        self.assertNotIn("sk-probe", self.protokoll.read_text())
        self.assertEqual(json.loads(self.protokoll.read_text().splitlines()[-1])["konto"], "api")
        cfg["konto"]["agenten"] = {"familie": "api"}  # andere Agenten bleiben beim allgemeinen Konto
        self.lauf(cfg)
        self.assertEqual(json.loads((self.agent_dir / "env.json").read_text())["ANTHROPIC_API_KEY"], None)

    def test_api_monatslimit(self):
        cfg = copy.deepcopy(CFG)
        cfg["konto"] = {"quelle": "login", "agenten": {"uni": "api"}}
        (self.agent_dir / ".env").write_text("ANTHROPIC_API_KEY=sk-probe\n")
        (self.agent_dir / ".env").chmod(0o600)
        with self.assertRaises(claude_lauf.KeinKonto):  # ohne Obergrenze kein Lauf
            self.lauf(cfg)
        cfg["konto"]["api_monatslimit_usd"] = 0.09
        self.lauf(cfg)  # 0,05 USD
        self.lauf(cfg)  # 0,10 USD
        with self.assertRaises(claude_lauf.LimitErreicht) as f:
            self.lauf(cfg)
        self.assertGreater(f.exception.reset, time.time())

    def test_token_des_agentenkontos(self):
        cfg = copy.deepcopy(CFG)
        cfg["konto"] = {"quelle": "token"}
        with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "fremd"}):
            self.lauf(cfg)
        env = json.loads((self.agent_dir / "env.json").read_text())
        self.assertEqual(env, {"CLAUDE_CODE_OAUTH_TOKEN": "token-agentenkonto", "ANTHROPIC_API_KEY": None})
        self.assertNotIn("CLAUDE_CODE_OAUTH_TOKEN", os.environ)  # nur für claude -p gesetzt
        self.assertNotIn("token-agentenkonto", self.protokoll.read_text())

    def test_ohne_token_kein_lauf(self):
        for inhalt in ("PERSON=Jan\n", "CLAUDE_CODE_OAUTH_TOKEN=\n", None):
            if inhalt is None:
                self.konto_env.unlink()
            else:
                self.konto_env.write_text(inhalt)
            with self.assertRaises(claude_lauf.KeinKonto) as fehler:
                self.lauf(TOKEN_CFG)
            self.assertIn("CLAUDE_CODE_OAUTH_TOKEN fehlt", str(fehler.exception))
            self.assertFalse((self.agent_dir / "args.json").exists())  # claude nie gestartet
        self.konto_env.write_text("CLAUDE_CODE_OAUTH_TOKEN=x\n")
        self.konto_env.chmod(0o644)
        with self.assertRaises(claude_lauf.KeinKonto):  # falsche Rechte: auch kein Lauf
            self.lauf(TOKEN_CFG)

    def test_lernsitzung_und_fortsetzen(self):
        self.lauf(art="anspruchsvoll", lernsitzung=True)
        a = self.args()
        self.assertEqual(a[a.index("--model") + 1], "opus")
        self.assertIn("--session-id", a)
        self.lauf(sitzung_fortsetzen="abc")
        a = self.args()
        self.assertEqual(a[a.index("--resume") + 1], "abc")
        self.assertNotIn("--session-id", a)

    def test_webfetch_nur_freigegebene_domains(self):
        rechte = claude_lauf.rechte(["Read", "WebSearch", "WebFetch"], ["bpb.de", "archive.org"])["permissions"]
        self.assertEqual(rechte["allow"], ["WebSearch", "WebFetch(domain:bpb.de)", "WebFetch(domain:*.bpb.de)",
                                           "WebFetch(domain:archive.org)", "WebFetch(domain:*.archive.org)"])
        self.assertNotIn("WebFetch", rechte["allow"])
        # ohne Liste wie bisher, ohne WebFetch in den Werkzeugen bleibt es aus
        self.assertEqual(claude_lauf.rechte(["WebFetch"])["permissions"]["allow"], ["WebFetch"])
        self.assertEqual(claude_lauf.rechte(["Read"], ["bpb.de"])["permissions"]["allow"], [])

    def test_webfetch_liste_im_lauf(self):
        cfg = copy.deepcopy(CFG)
        cfg["werkzeuge"]["uni"] = ["Read", "WebFetch"]
        cfg["webfetch"] = {"uni": ["gesetze-im-internet.de"]}
        self.lauf(cfg=cfg)
        a = self.args()
        self.assertEqual(a[a.index("--tools") + 1: a.index("--strict-mcp-config")], ["Read", "WebFetch"])
        rechte = json.loads(a[a.index("--settings") + 1])["permissions"]
        self.assertEqual(rechte["allow"], ["WebFetch(domain:gesetze-im-internet.de)",
                                           "WebFetch(domain:*.gesetze-im-internet.de)"])

    def test_nur_lesen_rechte(self):
        o = Path("/srv/a/fotos")
        r = claude_lauf.rechte(["Read", "Write"], None, [o])["permissions"]
        self.assertEqual(r["allow"], ["Read(//srv/a/fotos/**)"])  # // = absoluter Pfad in Rechte-Regeln
        for w in ("Bash", "Edit", "Write", "Grep", "Glob", "WebFetch", "WebSearch"):
            self.assertIn(w, r["deny"])
        # Netz-Werkzeuge aus den Einstellungen bleiben (WebFetch nur auf die Domains), dann nicht in deny
        n = claude_lauf.rechte(["Read", "Write", "WebSearch", "WebFetch"], ["bpb.de"], [o])["permissions"]
        self.assertEqual(n["allow"], ["Read(//srv/a/fotos/**)", "WebSearch", "WebFetch(domain:bpb.de)",
                                      "WebFetch(domain:*.bpb.de)"])
        self.assertNotIn("WebFetch", n["deny"])
        self.assertNotIn("WebSearch", n["deny"])
        self.assertIn("Write", n["deny"])
        self.assertIn("Read(//srv/a/fotos/**/.env)", n["deny"])
        # .env bleibt auch im erlaubten Ordner gesperrt (die relative Regel allein reicht dort nicht)
        self.assertIn("Read(**/.env)", r["deny"])
        self.assertIn("Read(//srv/a/fotos/**/.env)", r["deny"])
        self.assertIn("Read(//srv/a/fotos/**/.env.*)", r["deny"])

    def test_nur_lesen_rechte_mit_suchen(self):
        o, p = Path("/srv/a/fotos"), Path("/srv/b")
        r = claude_lauf.rechte(["Read", "WebSearch"], None, [o, p], suchen=True)["permissions"]
        self.assertEqual(r["allow"], ["Read(//srv/a/fotos/**)", "Read(//srv/b/**)", "Grep(//srv/a/fotos/**)",
                                      "Grep(//srv/b/**)", "Glob(//srv/a/fotos/**)", "Glob(//srv/b/**)", "WebSearch"])
        for w in ("Grep", "Glob", "WebSearch"):  # deny ginge vor allow
            self.assertNotIn(w, r["deny"])
        for w in ("Bash", "Edit", "Write", "NotebookEdit", "WebFetch"):
            self.assertIn(w, r["deny"])
        for o_ in ("//srv/a/fotos", "//srv/b"):
            for w in ("Read", "Grep"):
                for m in (".env", ".env.*"):
                    self.assertIn(f"{w}({o_}/**/{m})", r["deny"])
        # ohne suchen wie bisher: Grep und Glob gesperrt, nur Read frei
        ohne = claude_lauf.rechte(["Read"], None, [o])["permissions"]
        self.assertEqual(ohne["allow"], ["Read(//srv/a/fotos/**)"])
        self.assertIn("Grep", ohne["deny"])
        self.assertIn("Glob", ohne["deny"])
        with self.assertRaises(ValueError):
            claude_lauf.rechte(["Read"], None, None, suchen=True)

    def test_nur_lesen_lauf_mit_suchen(self):
        ort = self.agent_dir / "data" / "ort"
        ort.mkdir(parents=True)
        cfg = copy.deepcopy(CFG)
        cfg["werkzeuge"]["uni"] = ["Read", "Write", "WebSearch"]
        cwd = self.agent_dir / "data" / "nur_lesen"
        self.assertTrue(self.lauf(cfg=cfg, lese_ordner=[ort], suchen=True).ok)
        a = json.loads((cwd / "args.json").read_text())
        self.assertEqual(a[a.index("--tools") + 1: a.index("--strict-mcp-config")],
                         ["Read", "Glob", "Grep", "WebSearch"])
        self.assertEqual(a[a.index("--permission-mode") + 1], "dontAsk")
        rechte = json.loads(a[a.index("--settings") + 1])["permissions"]
        self.assertIn(f"Grep(/{ort.resolve()}/**)", rechte["allow"])
        self.assertIn(f"Glob(/{ort.resolve()}/**)", rechte["allow"])
        self.assertIn(f"Grep(/{ort.resolve()}/**/.env)", rechte["deny"])
        for f in cwd.iterdir():
            f.unlink()
        # suchen ohne lese_ordner: kein Lauf
        with self.assertRaises(ValueError):
            self.lauf(cfg=cfg, suchen=True)
        self.assertFalse((self.agent_dir / "args.json").exists())

    def test_nur_lesen_ohne_projekt(self):
        # Gruppen-Bot (19.11.2026): claude läuft außerhalb des Repos, damit es keine CLAUDE.md lädt
        ort = self.agent_dir / "data" / "ort"
        ort.mkdir(parents=True)
        aussen = self.tmp / "cache" / "nur_lesen"
        with mock.patch.object(claude_lauf, "NUR_LESEN_AUSSEN", aussen):
            self.assertTrue(self.lauf(lese_ordner=[ort], suchen=True, ohne_projekt=True).ok)
            self.assertTrue((aussen / "uni" / "args.json").exists())
            self.assertFalse((self.agent_dir / "data" / "nur_lesen").exists())
            with self.assertRaises(claude_lauf.LaufFehler):  # Arbeitsordner muss leer sein
                self.lauf(lese_ordner=[ort], ohne_projekt=True)
            with self.assertRaises(ValueError):  # nur mit lese_ordner
                self.lauf(ohne_projekt=True)
            with self.assertRaises(ValueError):
                claude_lauf.nur_lesen_cwd(self.agent_dir, True, "../x")
        self.assertFalse((self.agent_dir / "args.json").exists())

    def test_nur_lesen_ordner_pruefen(self):
        fotos = self.agent_dir / "data" / "gespraeche" / "g1"
        fotos.mkdir(parents=True)
        ablage = self.tmp / "ablage" / "ort-1"
        ablage.mkdir(parents=True)
        self.assertEqual(claude_lauf.lese_ordner_pruefen([fotos, ablage], self.agent_dir),
                         [fotos.resolve(), ablage.resolve()])
        # Symlink auf einen Ordner wird aufgelöst und dann wie das Ziel geprüft
        (self.tmp / "link").symlink_to(self.agent_dir)
        schlecht = [Path("data/gespraeche/g1"), self.tmp / "fehlt", self.agent_dir, self.tmp, Path("/"),
                    self.tmp / "link", fotos / ".." / ".." / ".."]
        stern = self.tmp / "a*b"
        stern.mkdir()
        schlecht.append(stern)
        for o in schlecht:
            with self.subTest(o=o), self.assertRaises(ValueError):
                claude_lauf.lese_ordner_pruefen([o], self.agent_dir)
        with self.assertRaises(ValueError):
            claude_lauf.lese_ordner_pruefen([], self.agent_dir)

    def test_nur_lesen_lauf(self):
        fotos = self.agent_dir / "data" / "gespraeche" / "g1"
        fotos.mkdir(parents=True)
        cfg = copy.deepcopy(CFG)
        cfg["werkzeuge"]["uni"] = ["Read", "Write", "Edit", "Glob", "Grep"]
        cwd = self.agent_dir / "data" / "nur_lesen"
        self.assertTrue(self.lauf(cfg=cfg, lese_ordner=[fotos]).ok)
        a = json.loads((cwd / "args.json").read_text())  # das Fake schreibt in seinen Arbeitsordner
        self.assertEqual(a[a.index("--tools") + 1: a.index("--strict-mcp-config")], ["Read"])
        self.assertEqual(a[a.index("--permission-mode") + 1], "dontAsk")
        rechte = json.loads(a[a.index("--settings") + 1])["permissions"]
        self.assertEqual(rechte["allow"], [f"Read(/{fotos.resolve()}/**)"])
        # liegt etwas im Arbeitsordner (hier vom Fake), startet kein weiterer Lauf
        with self.assertRaises(claude_lauf.LaufFehler):
            self.lauf(cfg=cfg, lese_ordner=[fotos])
        for f in cwd.iterdir():
            f.unlink()
        with self.assertRaises(ValueError):
            self.lauf(cfg=cfg, lese_ordner=[self.agent_dir])
        self.assertFalse(any(cwd.iterdir()))
        # mit Netz-Werkzeugen in den Einstellungen: Read plus diese, WebFetch nur auf [webfetch]
        cfg["werkzeuge"]["uni"] += ["WebSearch", "WebFetch"]
        cfg["webfetch"] = {"uni": ["bpb.de"]}
        self.lauf(cfg=cfg, lese_ordner=[fotos])
        a = json.loads((cwd / "args.json").read_text())
        self.assertEqual(a[a.index("--tools") + 1: a.index("--strict-mcp-config")], ["Read", "WebSearch", "WebFetch"])
        rechte = json.loads(a[a.index("--settings") + 1])["permissions"]
        self.assertIn("WebFetch(domain:bpb.de)", rechte["allow"])
        self.assertNotIn("WebFetch", rechte["allow"])
        for f in cwd.iterdir():
            f.unlink()
        # ohne lese_ordner unverändert
        self.lauf(cfg=cfg)
        a = self.args()
        self.assertEqual(a[a.index("--permission-mode") + 1], "acceptEdits")
        self.assertIn("Write", a[a.index("--tools") + 1: a.index("--strict-mcp-config")])

    def test_werkzeuge_je_aufruf(self):
        """Untersuchung 11/2026, B13: Ein Aufruf kann weniger Werkzeuge bekommen als eingestellt, nie mehr."""
        ohne_netz = claude_lauf.werkzeuge_ohne_netz("uni", CFG)
        self.assertEqual(ohne_netz, ["Read", "Write", "Edit", "Glob", "Grep"])
        self.assertTrue(self.lauf(werkzeuge=ohne_netz).ok)
        a = self.args()
        self.assertEqual(a[a.index("--tools") + 1: a.index("--strict-mcp-config")], ohne_netz)
        rechte = json.loads(a[a.index("--settings") + 1])["permissions"]
        self.assertEqual(rechte["allow"], [])  # weder WebSearch noch WebFetch erlaubt
        self.assertIn("Edit(**/*.py)", rechte["deny"])  # der Schreibschutz bleibt
        # keines: --tools ""
        self.lauf(werkzeuge=[])
        a = self.args()
        self.assertEqual(a[a.index("--tools") + 1: a.index("--strict-mcp-config")], [""])
        # ohne Angabe wie eingestellt
        self.lauf()
        a = self.args()
        self.assertEqual(a[a.index("--tools") + 1: a.index("--strict-mcp-config")], einstellungen.werkzeuge(CFG, "uni"))

    def test_werkzeuge_je_aufruf_nie_mehr_als_eingestellt(self):
        cfg = copy.deepcopy(CFG)
        cfg["werkzeuge"]["uni"] = ["Read"]
        for mehr in (["Read", "Write"], ["WebFetch"], ["Bash"]):
            with self.assertRaises(ValueError):
                self.lauf(cfg=cfg, werkzeuge=mehr)
        self.assertEqual(claude_lauf.werkzeuge_waehlen(["Read", "Write", "WebSearch"], ["WebSearch", "Read"]),
                         ["Read", "WebSearch"])
        self.assertEqual(claude_lauf.werkzeuge_waehlen(["Read"], None), ["Read"])

    def test_limit_erreicht(self):
        os.environ["FAKE_MODUS"] = "limit"
        with self.assertRaises(claude_lauf.LimitErreicht):
            self.lauf()
        os.environ.pop("FAKE_MODUS")
        # danach wird gar nicht erst gestartet
        (self.agent_dir / "args.json").unlink()
        with self.assertRaises(claude_lauf.LimitErreicht):
            self.lauf()
        self.assertFalse((self.agent_dir / "args.json").exists())

    def test_limit_des_alten_kontos_gilt_nicht(self):
        # Fall 23.11.: Agenten-Konto abgewiesen, Wechsel auf Jans Login, alle Läufe blieben auf "limit"
        login_cfg = {**CFG, "konto": {"quelle": "login"}}
        os.environ["FAKE_MODUS"] = "limit"
        with self.assertRaises(claude_lauf.LimitErreicht):
            self.lauf(cfg=TOKEN_CFG)
        os.environ.pop("FAKE_MODUS")
        self.assertEqual(verbrauch._eintraege(self.protokoll)[-1]["konto"], "token")
        (self.agent_dir / "args.json").unlink()
        self.assertEqual(self.lauf(cfg=login_cfg).text, "Fertig")
        self.assertTrue((self.agent_dir / "args.json").exists())
        self.assertEqual(verbrauch._eintraege(self.protokoll)[-1]["konto"], "login")
        with self.assertRaises(claude_lauf.LimitErreicht):  # zurück aufs alte Konto: dessen Limit gilt wieder
            self.lauf(cfg=TOKEN_CFG)

    def test_anmeldung_abgelaufen_haelt_zeitgesteuerte_laeufe_an(self):
        vorgaenge_dir = self.protokoll.with_name("vorgaenge")
        os.environ["FAKE_MODUS"] = "abgelaufen"
        with self.assertRaises(claude_lauf.Pausiert) as f:  # so fangen es alle Agenten ab, die Pausiert kennen
            self.lauf(zeitgesteuert=True)
        self.assertIsInstance(f.exception, claude_lauf.AnmeldungUngueltig)
        (self.agent_dir / "args.json").unlink()
        with self.assertRaises(claude_lauf.AnmeldungUngueltig):
            self.lauf(zeitgesteuert=True)
        self.assertFalse((self.agent_dir / "args.json").exists())  # claude startet gar nicht erst
        self.assertFalse(self.lauf().ok)  # ein Auftrag versucht es trotzdem und bekommt wie bisher ok=False
        self.assertEqual([v["anzahl"] for v in vorgaenge.offene(vorgaenge_dir)], [2])
        os.environ.pop("FAKE_MODUS")
        self.assertTrue(self.lauf().ok)  # Anmeldung erneuert: der erste gute Lauf hebt die Pause auf
        self.assertTrue(self.lauf(zeitgesteuert=True).ok)
        self.assertEqual(vorgaenge.offene(vorgaenge_dir), [])

    def test_warnung_kein_limit(self):
        os.environ["FAKE_MODUS"] = "warnung"
        self.assertEqual(self.lauf().text, "Fertig")
        os.environ.pop("FAKE_MODUS")
        self.lauf()  # der nächste Lauf startet auch

    def test_stufen(self):
        verbrauch.protokollieren({"konto": verbrauch.konto_aus(CFG), "auslastung": {"status": "allowed", "5h": 0.6, "7d": 0.1,
                                                 "reset_5h": time.time() + 999, "reset_7d": time.time() + 999}},
                                 self.protokoll)
        os.environ["FAKE_MODUS"] = "ok"
        # Fake meldet danach 0.2/0.4 -> wieder normal; hier zählt der Stand VOR dem Lauf
        self.lauf()
        self.assertEqual(self.args()[self.args().index("--model") + 1], "haiku")
        verbrauch.protokollieren({"konto": verbrauch.konto_aus(CFG), "auslastung": {"status": "allowed", "5h": 0.85, "7d": 0.1,
                                                 "reset_5h": time.time() + 999, "reset_7d": time.time() + 999}},
                                 self.protokoll)
        with self.assertRaises(claude_lauf.Pausiert):
            self.lauf(zeitgesteuert=True)
        self.lauf()  # Jans Aufträge laufen weiter

    def test_zeitlimit(self):
        os.environ["FAKE_MODUS"] = "langsam"
        cfg = copy.deepcopy(CFG)
        cfg["lauf"]["max_minuten"] = 0.02
        with self.assertRaises(claude_lauf.Zeitueberschreitung):
            self.lauf(cfg=cfg)
        self.assertFalse(json.loads(self.protokoll.read_text().splitlines()[-1])["ok"])

    def test_zurueckgezogen_beendet_lauf(self):
        os.environ["FAKE_MODUS"] = "kind"
        basis = self.tmp / "auftraege"
        aid = auftraege.neuer_auftrag("uni", "Fristen", basis=basis)
        threading.Timer(0.3, auftraege.zurueckziehen, (aid, "", basis)).start()
        start = time.monotonic()
        with mock.patch.object(claude_lauf, "PRUEF_S", 0.1), self.assertRaises(claude_lauf.Zurueckgezogen):
            self.lauf(auftrag_id=aid, auftrag_basis=basis)
        self.assertLess(time.monotonic() - start, 10)
        self.assertEqual(self.ereignisse()[-1]["daten"], {"grund": "zurueckgezogen"})
        self.assertFalse(json.loads(self.protokoll.read_text().splitlines()[-1])["ok"])
        # Der Agent schließt danach ab: nichts ändert sich, kein Fehler
        a = auftraege.abschliessen(aid, "fertig", basis=basis)
        self.assertEqual((a["status"], a["ergebnis"]), ("zurueckgezogen", ""))

    def test_offener_auftrag_laeuft_durch(self):
        basis = self.tmp / "auftraege"
        aid = auftraege.neuer_auftrag("uni", "Fristen", basis=basis)
        with mock.patch.object(claude_lauf, "PRUEF_S", 0.05):
            self.assertTrue(self.lauf(auftrag_id=aid, auftrag_basis=basis).ok)

    def test_sperren(self):
        with claude_lauf._sperre(self.agent_dir / "data" / "lauf.lock", RuntimeError()):
            with self.assertRaises(claude_lauf.LaeuftSchon):
                self.lauf()
        cfg = copy.deepcopy(CFG)
        cfg["lauf"]["warten_minuten"] = 0
        with claude_lauf._platz(2, 0, self.slots):
            with claude_lauf._platz(2, 0, self.slots):
                with self.assertRaises(claude_lauf.KeinPlatz):
                    self.lauf(cfg=cfg)
            self.lauf(cfg=cfg)  # ein Platz wieder frei

    def ereignisse(self):
        return ereignis.lesen(ordner=self.ereignis_dir)

    def test_ereignisse_eines_laufs(self):
        e = self.lauf(auftrag_id="a1")
        ev = self.ereignisse()
        self.assertEqual([x["typ"] for x in ev], ["lauf.gestartet", "werkzeug", "lauf.beendet"])
        self.assertEqual({x["lauf"] for x in ev}, {e.lauf})
        self.assertEqual({x["auftrag"] for x in ev}, {"a1"})
        self.assertEqual(ev[1]["daten"], {"name": "Read"})  # nur der Name, kein Pfad
        self.assertNotIn("geheim", json.dumps(ev))
        self.assertEqual(ev[0]["daten"]["konto"], CFG["konto"]["quelle"])
        b = ev[2]["daten"]
        self.assertEqual((b["ok"], b["tokens"], b["schritte"], b["auslastung_5h"]), (True, 1130, 3, 0.2))

    def test_ereignis_bei_limit(self):
        os.environ["FAKE_MODUS"] = "limit"
        with self.assertRaises(claude_lauf.LimitErreicht):
            self.lauf()
        ev = self.ereignisse()
        self.assertEqual(ev[-1]["typ"], "lauf.fehler")
        self.assertEqual(ev[-1]["daten"], {"grund": "limit"})

    def test_zeitlimit_beendet_auch_kindprozesse(self):
        os.environ["FAKE_MODUS"] = "kind"
        cfg = copy.deepcopy(CFG)
        cfg["lauf"]["max_minuten"] = 0.03
        with self.assertRaises(claude_lauf.Zeitueberschreitung):
            self.lauf(cfg=cfg)
        kind = int((self.agent_dir / "kind.pid").read_text())
        time.sleep(0.2)
        with self.assertRaises(ProcessLookupError):
            os.kill(kind, 0)
        self.assertEqual(self.ereignisse()[-1]["daten"], {"grund": "zeit"})

    def test_ereignis_fehler_beendet_lauf_nicht(self):
        with mock.patch.object(ereignis, "ORDNER", self.tmp / "STATUS.md" / "x"), self.assertLogs("agentkit.ereignis"):
            (self.tmp / "STATUS.md").write_text("")
            self.assertTrue(self.lauf().ok)

    def test_werkzeuge_aus_zeile(self):
        self.assertEqual(claude_lauf.werkzeuge_aus_zeile("kein json"), [])
        self.assertEqual(claude_lauf.werkzeuge_aus_zeile('{"type": "result"}'), [])
        self.assertEqual(claude_lauf.werkzeuge_aus_zeile('[1]'), [])
        zeile = json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Write"},
                                                                         {"type": "tool_use", "name": "Grep"}]}})
        self.assertEqual(claude_lauf.werkzeuge_aus_zeile(zeile), ["Write", "Grep"])


class GrundregelTest(unittest.TestCase):
    def test_jan_unveraendert_lia_mit_namen(self):
        self.assertIn("in Jans Agenten-System", claude_lauf.GRUNDREGEL)
        self.assertEqual(claude_lauf.grundregel(), claude_lauf.GRUNDREGEL)
        self.assertIn("in Lias Agenten-System", claude_lauf.grundregel("Lia"))


if __name__ == "__main__":
    unittest.main()
