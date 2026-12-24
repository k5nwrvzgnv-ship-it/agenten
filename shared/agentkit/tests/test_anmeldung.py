import json
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from agentkit import anmeldung, sprache, vorgaenge

ABGELAUFEN = "Failed to authenticate: OAuth session expired and could not be refreshed"
GESPERRT = "Your organization has disabled Claude subscription access for Claude Code"


class AnmeldungTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.neben = {"datei": self.tmp / "anmeldung.json", "basis": self.tmp / "vorgaenge"}

    def test_erkennt_beide_echten_ausfaelle(self):
        self.assertTrue(anmeldung.ist_fehler(False, 0, ABGELAUFEN))
        self.assertTrue(anmeldung.ist_fehler(False, 0, GESPERRT))

    def test_antwort_ueber_anmeldung_ist_kein_fehler(self):
        self.assertFalse(anmeldung.ist_fehler(True, 500, "Bitte neu anmelden: OAuth session expired"))
        self.assertFalse(anmeldung.ist_fehler(False, 500, ABGELAUFEN))  # Claude hat gearbeitet
        self.assertFalse(anmeldung.ist_fehler(False, 0, "Zeitlimit überschritten"))

    def test_abstand_waechst_bis_eine_stunde(self):
        jetzt, abstaende = 1000.0, []
        for _ in range(7):
            naechster = anmeldung.misslungen("login", ABGELAUFEN, jetzt, **self.neben)
            abstaende.append((naechster - jetzt) / 60)
            jetzt = naechster
        self.assertEqual(abstaende, [5, 10, 20, 40, 60, 60, 60])

    def test_fuenf_tage_ausfall_kosten_rund_120_versuche_und_einen_vorgang(self):
        # Vom 09. bis 14.12.2026 waren es 3.101 Versuche. Takt wie kleinanzeigen: alle 5 Minuten.
        versuche, jetzt = 0, 0.0
        while jetzt < 5 * 86400:
            if anmeldung.pausiert_bis("login", jetzt + 1, self.neben["datei"]) is None:
                anmeldung.misslungen("login", ABGELAUFEN, jetzt + 1, **self.neben)
                versuche += 1
            jetzt += 300
        self.assertLess(versuche, 125)
        self.assertEqual(len(vorgaenge.offene(self.neben["basis"])), 1)

    def test_kontowechsel_hebt_die_pause_auf(self):
        anmeldung.misslungen("login", ABGELAUFEN, 1000.0, **self.neben)
        self.assertIsNotNone(anmeldung.pausiert_bis("login", 1001.0, self.neben["datei"]))
        self.assertIsNone(anmeldung.pausiert_bis("token", 1001.0, self.neben["datei"]))

    def test_geklappt_schliesst_den_vorgang(self):
        anmeldung.geklappt("login", **self.neben)  # ohne Störung: nichts
        anmeldung.misslungen("login", ABGELAUFEN, 1000.0, **self.neben)
        anmeldung.geklappt("login", **self.neben)
        self.assertIsNone(anmeldung.pausiert_bis("login", 1001.0, self.neben["datei"]))
        self.assertEqual(vorgaenge.offene(self.neben["basis"]), [])

    def test_ende_lesen(self):
        login = self.tmp / "login.json"
        login.write_text(json.dumps({"claudeAiOauth": {"refreshTokenExpiresAt": 1799747477972}}))
        self.assertEqual(anmeldung.ende("login", login).year, 2027)
        env = self.tmp / "env"
        env.write_text("CLAUDE_TOKEN_BIS=2027-12-25\n")
        env.chmod(0o600)
        self.assertEqual(anmeldung.ende("token", env_datei=env).date().isoformat(), "2027-12-25")
        login.write_text("kaputt")
        self.assertIsNone(anmeldung.ende("login", login))
        self.assertIsNone(anmeldung.ende("token", env_datei=self.tmp / "fehlt"))

    def test_warnung_14_tage_vorher(self):
        bis = datetime(2027, 1, 12, 10, 51).astimezone()
        basis = self.neben["basis"]
        self.assertFalse(anmeldung.ablauf_pruefen("login", bis - timedelta(days=15), bis, basis))
        self.assertTrue(anmeldung.ablauf_pruefen("login", bis - timedelta(days=13), bis, basis))
        self.assertIn("12.01. um 10:51", vorgaenge.finde(anmeldung.ABLAUF, basis)["titel"])
        self.assertFalse(anmeldung.ablauf_pruefen("login", bis, bis + timedelta(days=365), basis))
        self.assertIsNone(vorgaenge.finde(anmeldung.ABLAUF, basis))

    def test_sprache(self):
        anmeldung.misslungen("login", ABGELAUFEN, 1000.0, **self.neben)
        bis = datetime(2027, 1, 12, 10, 51).astimezone()
        anmeldung.ablauf_pruefen("login", bis - timedelta(days=3), bis, self.neben["basis"])
        for v in vorgaenge.offene(self.neben["basis"]):
            self.assertEqual(sprache.pruefen(vorgaenge.text_neu(v), sprache.JAN), [], v["titel"])


if __name__ == "__main__":
    unittest.main()
