import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

from agentkit import ausfall, vorgaenge

TAG = datetime(2026, 12, 28, 10, 0).astimezone()


class TestAusfall(unittest.TestCase):
    def setUp(self):
        self.basis = Path(tempfile.mkdtemp()) / "vorgaenge"
        self.env = {"TELEGRAM_BOT_TOKEN": "123:geheim", "TELEGRAM_CHAT_ID": "42"}
        befehl = mock.patch.object(ausfall, "_befehl", side_effect=lambda *a: "oom-kill" if a[0] == "systemctl"
                                   else "Zeile 1\nFehler mit 123:geheim")
        befehl.start()
        self.addCleanup(befehl.stop)

    def test_agent_aus_unit(self):
        self.assertEqual(ausfall.agent_aus_unit("uni-transkript.service"), "uni")
        self.assertEqual(ausfall.agent_aus_unit("uni.service"), "uni")
        self.assertEqual(ausfall.agent_aus_unit("agentenzentrale.service"), "agentenzentrale")
        self.assertEqual(ausfall.agent_aus_unit("Komisch_1.service"), "ausfall")

    def test_text_in_worten(self):
        self.assertEqual(ausfall.text("uni-transkript.service", "oom-kill"),
                         "Uni (transkript) ist ausgefallen: zu wenig Arbeitsspeicher.\n"
                         "Mehr steht am PC. Ich sage Bescheid, wenn es wieder geht.")
        self.assertIn("ausgefallen: aus unbekanntem Grund.", ausfall.text("uni.service", "komisch"))
        self.assertIn("ausgefallen: aus unbekanntem Grund.", ausfall.text("uni.service", ""))

    def test_ein_ausfall_eine_nachricht(self):
        gesendet = []
        senden = lambda token, chat, text: gesendet.append((token, chat, text))  # noqa: E731
        self.assertEqual(ausfall.melden("uni.service", TAG, self.basis, senden, self.env), "telegram")
        token, chat, text = gesendet[0]
        self.assertEqual((token, chat), ("123:geheim", "42"))
        self.assertTrue(text.startswith("<b>Zentrale</b> · Störung\nUni ist ausgefallen: zu wenig Arbeitsspeicher."))
        self.assertNotIn("geheim", text)  # keine Journal-Zeilen mehr
        # derselbe Dienst fällt alle 15 Minuten aus: ein Vorgang, keine weitere Nachricht, auch nicht nach 6 Stunden
        for viertel in range(1, 30):
            self.assertEqual(ausfall.melden("uni.service", TAG + timedelta(minutes=15 * viertel), self.basis, senden,
                                            self.env), "bekannt")
        self.assertEqual(ausfall.melden("uni-lernen.service", TAG, self.basis, senden, self.env), "telegram")
        self.assertEqual(len(gesendet), 2)
        self.assertEqual(vorgaenge.finde("dienst:uni.service", self.basis)["anzahl"], 30)
        # nach dem Ende zählt der nächste Ausfall wieder als neu
        vorgaenge.behoben("dienst:uni.service", "lief um 12 Uhr", self.basis)
        self.assertEqual(ausfall.melden("uni.service", TAG, self.basis, senden, self.env), "telegram")

    def test_nachts_nur_die_zentrale(self):
        gesendet = []
        senden = lambda token, chat, text: gesendet.append(text)  # noqa: E731
        nachts = TAG.replace(hour=3)
        self.assertEqual(ausfall.melden("uni.service", nachts, self.basis, senden, self.env), "wartet bis morgens")
        self.assertIsNone(vorgaenge.finde("dienst:uni.service", self.basis)["gemeldet"])  # Pflege stellt es zu
        self.assertEqual(ausfall.melden("agentenzentrale.service", nachts, self.basis, senden, self.env), "telegram")
        self.assertEqual(len(gesendet), 1)

    def test_ersatzweg_warteschlange(self):
        def kaputt(*_):
            raise OSError("kein Netz")
        with mock.patch.object(ausfall.meldungen, "melden") as melden:
            self.assertEqual(ausfall.melden("uni-transkript.service", TAG, self.basis, kaputt, self.env),
                             "warteschlange")
        agent, text = melden.call_args.args
        self.assertEqual(agent, "uni")
        self.assertIn("Uni (transkript) ist ausgefallen", text)
        self.assertNotIn("<b>", text)  # die Zentrale setzt den Absender selbst
        self.assertEqual(ausfall.melden("uni-transkript.service", TAG, self.basis, kaputt, self.env), "bekannt")

    def test_kaputter_vorgang(self):
        (self.basis / "offen").mkdir(parents=True)
        (self.basis / "offen" / "20261228-100000-vorgang-abcdef.json").write_text("{kaputt")
        with mock.patch("agentkit._ablage.beiseitelegen"):
            self.assertEqual(ausfall.melden("uni.service", TAG, self.basis, lambda *a: None, self.env), "telegram")
