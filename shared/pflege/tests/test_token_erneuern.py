"""Token erneuern mit einem nachgebauten `claude`: Link zeigen, Code annehmen, prüfen, eintragen. Das echte läuft hier nie."""

import contextlib
import io
import os
import tempfile
import tomllib
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

from pflege import token_erneuern as t

TOKEN = "sk-ant-oat01-" + "aB3_-" * 19
LINK = "https://claude.com/cai/oauth/authorize?code=true&client_id=1&state=" + "x" * 300
CLAUDE = f'''#!/usr/bin/python3
import json, os, sys, time, tty
if sys.argv[1] == "-p":
    gut = os.environ.get("CLAUDE_CODE_OAUTH_TOKEN") == "{TOKEN}" and "ANTHROPIC_API_KEY" not in os.environ
    print(json.dumps({{"is_error": not gut or os.path.exists(__file__ + ".gesperrt"), "result": "OK"}}))
    sys.exit()
tty.setraw(0)
link = "{LINK}"
aus = lambda s: (sys.stdout.write(s), sys.stdout.flush())
aus("\\x1b7\\x1b[2mBrowser\\x1b[1Cdidn't\\x1b[1Copen?\\x1b[0m\\r\\n\\x1b]8;id=1;" + link + "\\x1b\\\\" + link[:90] + "\\r\\n" + link[90:]
    + "\\x1b]8;;\\x1b\\\\\\r\\n\\x1b[1mPaste\\x1b[1Ccode\\x1b[1Chere\\x1b[0m > ")
code = ""
while not code.endswith("\\r"):
    code += os.read(0, 1000).decode()
if code != "\\x1b[200~gut#stand\\x1b[201~\\r":
    aus("OAuth error: Request failed with status code 400\\r\\n\\r\\nPress\\x1b[1CEnter\\x1b[1Cto\\x1b[1Cretry.")
    time.sleep(20)
aus("\\x1b[32mLong-lived authentication token created successfully!\\x1b[39m\\r\\n\\r\\n\\x1b[33m{TOKEN}\\x1b[39m\\r\\n\\r\\nStore it.")
'''
EINSTELLUNGEN = '''# Kopf
[konto]
# "login" oder "token"
quelle = "login"  # heute
api_monatslimit_usd = 25

[konto.agenten]
familie = "api"

[andere]
quelle = "bleibt"
'''


class TokenErneuern(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.shared = Path(tmp.name)
        self.claude = self.shared / "claude"
        self.claude.write_text(CLAUDE)
        self.claude.chmod(0o755)
        self.env, self.einstellungen = self.shared / ".env", self.shared / "einstellungen.toml"
        self.env.write_text("# Kommentar\nA=1\nCLAUDE_CODE_OAUTH_TOKEN=alt\nB=2\n")
        self.einstellungen.write_text(EINSTELLUNGEN)
        for was in (mock.patch.object(t, "PAUSE_S", 0.05), mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "fremd"})):
            was.start()
            self.addCleanup(was.stop)

    def lauf(self, *codes: str) -> tuple[int, str]:
        eingaben, aus = iter(codes), io.StringIO()
        with contextlib.redirect_stdout(aus):
            ergebnis = t.main(self.claude, self.shared, lambda _: next(eingaben))
        self.assertEqual(list(eingaben), [], "alle Eingaben gebraucht")
        self.assertNotIn(TOKEN, aus.getvalue())
        return ergebnis, aus.getvalue()

    def unveraendert(self) -> None:
        self.assertIn("CLAUDE_CODE_OAUTH_TOKEN=alt", self.env.read_text())
        self.assertEqual(self.einstellungen.read_text(), EINSTELLUNGEN)

    def test_nach_einem_falschen_code_klappt_es_und_ist_eingeschaltet(self):
        ergebnis, text = self.lauf("falsch#stand", "nur-die-haelfte", " gut#\nstand ")
        self.assertEqual(ergebnis, 0)
        self.assertEqual(text.count(LINK), 2)  # nach dem Fehler ein neuer Link, nach der Hälfte nicht
        self.assertIn("OAuth error: Request failed with status code 400", text)
        self.assertIn("Das ist nicht der ganze Code", text)
        self.assertIn("Fertig.", text)
        bis = date.today() + timedelta(days=364)
        self.assertEqual(self.env.read_text(), f"# Kommentar\nA=1\nB=2\nCLAUDE_CODE_OAUTH_TOKEN={TOKEN}\nCLAUDE_TOKEN_BIS={bis}\n")
        self.assertEqual(self.env.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.einstellungen.read_text(), EINSTELLUNGEN.replace('quelle = "login"', 'quelle = "token"'))

    def test_dreimal_falsch_laesst_alles_wie_es_war(self):
        ergebnis, text = self.lauf("a#b", "c#d", "e#f")
        self.assertEqual(ergebnis, 1)
        self.assertIn("Es hat sich nichts geändert", text)
        self.unveraendert()

    def test_gescheiterter_probelauf_laesst_alles_wie_es_war(self):
        (self.shared / "claude.gesperrt").touch()
        ergebnis, text = self.lauf("gut#stand")
        self.assertEqual(ergebnis, 1)
        self.assertIn("Der Probelauf ist gescheitert", text)
        self.unveraendert()

    def test_einschalten_aendert_nur_diese_eine_stelle(self):
        t.einschalten(self.einstellungen)
        t.einschalten(self.einstellungen)  # schon eingeschaltet: bleibt so
        self.assertEqual(tomllib.loads(self.einstellungen.read_text())["andere"]["quelle"], "bleibt")
        self.einstellungen.write_text('[konto]\napi_monatslimit_usd = 25\n[andere]\nquelle = "bleibt"\n')
        with self.assertRaises(t.Abbruch):
            t.einschalten(self.einstellungen)

    def test_adresse_aus_der_anmeldung_oder_allgemein(self):
        konto = self.shared / "konto.json"
        self.assertIn("Konto", t.adresse(konto))
        konto.write_text('{"oauthAccount": {"emailAddress": "jan@example.org"}}')
        self.assertEqual(t.adresse(konto), "jan@example.org")


if __name__ == "__main__":
    unittest.main()
