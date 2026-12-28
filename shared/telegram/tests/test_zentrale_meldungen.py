"""Meldungen in etwa einer Sekunde und Gespräche beim Lernen (Jan 28.12.2026: „schnell auf Feedback reagieren“).

Ausgangslage: Meldungen gingen nur in der 30-Sekunden-Runde raus (im Median 18 s Warten je Lernkarte), getippter Text
ohne „Antworten“ landete bei „An wen geht das?“, und jede Antwort bekam „Uni ist dran.“. Attrappen statt Telegram.
"""

import asyncio
import json
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from agentkit import _ablage, auftraege, freigabe, meldungen
from logik import Eingang, Gemeldet

with (mock.patch("agentkit.config.lade_config", return_value={"TELEGRAM_BOT_TOKEN": "t", "TELEGRAM_CHAT_ID": "1"}),
      mock.patch("agentkit.log.hole_logger")):
    import zentrale


class Bot:
    """Telegram-Attrappe: merkt sich jede Nachricht, Senden dauert `dauer` Sekunden (await-Punkt wie im Netz)."""

    def __init__(self):
        self.texte, self.aktionen, self.dauer, self.fehler, self.nummer = [], [], 0.0, None, 0
        self.send_message = mock.AsyncMock(side_effect=self._senden)
        self.send_document = mock.AsyncMock(side_effect=self._senden)
        self.send_chat_action = mock.AsyncMock(side_effect=self._tippen)
        self.tipp_fehler = None

    async def _senden(self, chat, text=None, **kwargs):
        if self.dauer:
            await asyncio.sleep(self.dauer)
        if self.fehler:
            raise self.fehler
        self.nummer += 1
        self.texte.append(text if text is not None else kwargs.get("caption"))
        return SimpleNamespace(message_id=self.nummer)

    async def _tippen(self, chat, aktion):
        self.aktionen.append(aktion)
        if self.tipp_fehler:
            raise self.tipp_fehler


class Grundlage(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.bot = Bot()
        self.context = SimpleNamespace(bot=self.bot, chat_data={})
        self.gemeldet = Gemeldet(self.tmp / "gemeldet.json")
        self.starts = mock.AsyncMock()
        self.warnung = mock.Mock()
        for ziel, name, neu in ((freigabe, "BASIS", self.tmp / "freigabe"), (auftraege, "BASIS", self.tmp / "auftraege"),
                                (meldungen, "BASIS", self.tmp / "meldungen"), (freigabe, "_ereignis", mock.Mock()),
                                (zentrale, "gemeldet", self.gemeldet), (zentrale, "agent_starten", self.starts),
                                (zentrale, "eingang", Eingang(self.tmp / "eingang")),
                                (zentrale, "aktuelle_stufe", lambda: (None, "normal")),
                                (zentrale, "sendesperre", asyncio.Lock()), (zentrale, "schnell", {"pause": False}),
                                (zentrale, "tippt", {}), (zentrale.logger, "warning", self.warnung)):
            patcher = mock.patch.object(ziel, name, neu)
            patcher.start()
            self.addCleanup(patcher.stop)

    def melden(self, text: str, sekunde: int = 0, **felder) -> str:
        """Meldung mit fester Zeit in der ID (melden() vergibt sie nach der Uhr, gleiche Sekunde = Zufallsreihenfolge)."""
        mid = f"20261228-1000{sekunde:02d}-uni-{'f' * 6 if sekunde % 2 == 0 else '0' * 6}"
        daten = {"id": mid, "agent": "uni", "text": text, "dateien": [], "knoepfe": [], "dienst": None,
                 "gespraech": False, "erstellt": _ablage.jetzt(), "gesendet": None, **felder}
        _ablage.schreibe(_ablage.ordner(meldungen.BASIS, "neu") / f"{mid}.json", daten)
        return mid

    def gesendete_texte(self) -> list[str]:
        return [t.split("\n", 1)[1] for t in self.bot.texte]


class SchnellerTakt(Grundlage):
    def test_leerlauf_liest_nichts_und_sendet_nichts(self):
        with mock.patch.object(meldungen, "neue", side_effect=AssertionError("im Leerlauf nichts lesen")):
            asyncio.run(zentrale.meldungen_schnell(self.context))
        self.assertEqual(self.bot.texte, [])

    def test_meldung_geht_im_schnellen_takt(self):
        self.melden("Karte 1")
        asyncio.run(zentrale.meldungen_schnell(self.context))
        self.assertEqual(self.gesendete_texte(), ["Karte 1"])
        self.assertEqual(meldungen.neue(), [])

    def test_reihenfolge(self):
        for i, text in enumerate(["eins", "zwei", "drei", "vier"]):
            self.melden(text, sekunde=i)  # Zufallsteil der ID absichtlich gegenläufig
        asyncio.run(zentrale.meldungen_schnell(self.context))
        self.assertEqual(self.gesendete_texte(), ["eins", "zwei", "drei", "vier"])

    def ueberlappend(self):
        """Zwei Runden und mehrere schnelle Takte zugleich, Senden dauert (wie eine große Datei)."""
        self.bot.dauer = 0.01

        async def ablauf():
            takte = [zentrale.meldungen_schnell(self.context) for _ in range(5)]
            await asyncio.gather(zentrale.meldungen_senden(self.context), *takte,
                                 zentrale.meldungen_senden(self.context))
        for i in range(4):
            self.melden(f"Karte {i}", sekunde=i)
        asyncio.run(ablauf())

    def test_ueberlappende_laeufe_senden_jede_meldung_genau_einmal(self):
        self.ueberlappend()
        self.assertEqual(self.gesendete_texte(), ["Karte 0", "Karte 1", "Karte 2", "Karte 3"])
        self.assertEqual(len(list((meldungen.BASIS / "gesendet").glob("*.json"))), 4)

    def test_ohne_sperre_ginge_es_doppelt(self):
        """Gegenprobe: Der Test oben fände den Fehler wirklich."""
        self.bot.dauer = 0.01
        self.melden("Karte 0")

        async def ablauf():
            await asyncio.gather(self.ohne_sperre(), self.ohne_sperre())
        asyncio.run(ablauf())
        self.assertEqual(self.gesendete_texte(), ["Karte 0", "Karte 0"])

    async def ohne_sperre(self):
        # dieselbe Schleife wie meldungen_senden, nur ohne Sperre (so sah sie in pruefen bis 28.12.2026 aus)
        for m in meldungen.neue():
            await zentrale.meldung_schicken(self.context, m)
            try:
                meldungen.als_gesendet(m["id"])
            except meldungen.MeldungFehler:
                pass

    def test_runde_und_schneller_takt_zugleich(self):
        self.bot.dauer = 0.01
        for i in range(3):
            self.melden(f"Karte {i}", sekunde=i)

        async def ablauf():
            async def takte():
                for _ in range(20):
                    await zentrale.meldungen_schnell(self.context)
                    await asyncio.sleep(0.002)
            await asyncio.gather(zentrale.pruefen(self.context), takte())
        asyncio.run(ablauf())
        self.assertEqual(self.gesendete_texte(), ["Karte 0", "Karte 1", "Karte 2"])

    def test_nach_sendefehler_erst_die_naechste_runde(self):
        self.melden("Karte 1")
        self.bot.fehler = RuntimeError("Netz weg")
        asyncio.run(zentrale.meldungen_schnell(self.context))
        self.assertTrue(zentrale.schnell["pause"])
        self.warnung.assert_called_once()  # eine Zeile ins Log
        versuche = self.bot.send_message.await_count
        for _ in range(5):  # die nächsten Sekunden: kein Versuch
            asyncio.run(zentrale.meldungen_schnell(self.context))
        self.assertEqual(self.bot.send_message.await_count, versuche)
        self.assertEqual(len(meldungen.neue()), 1)
        self.bot.fehler = None
        asyncio.run(zentrale.pruefen(self.context))  # 30-Sekunden-Runde
        self.assertEqual(self.gesendete_texte(), ["Karte 1"])
        self.assertFalse(zentrale.schnell["pause"])
        self.melden("Karte 2", sekunde=5)
        asyncio.run(zentrale.meldungen_schnell(self.context))
        self.assertEqual(self.gesendete_texte(), ["Karte 1", "Karte 2"])

    def test_fehler_in_der_runde_haelt_den_takt_an_und_geht_nach_oben(self):
        self.melden("Karte 1")
        self.bot.fehler = RuntimeError("Netz weg")
        with self.assertRaises(RuntimeError):
            asyncio.run(zentrale.pruefen(self.context))
        self.assertTrue(zentrale.schnell["pause"])
        self.assertEqual(len(meldungen.neue()), 1)

    def test_schon_gesendetes_bleibt_gemerkt_nach_fehler(self):
        self.melden("Karte 1", knoepfe=[["Gut"]], dienst="uni-lernen")
        self.melden("Karte 2", sekunde=1)
        fehler_ab_zweiter = [None, RuntimeError("Netz weg")]

        async def senden(chat, text=None, **kwargs):
            if f := fehler_ab_zweiter.pop(0):
                raise f
            return SimpleNamespace(message_id=41)
        self.bot.send_message.side_effect = senden
        asyncio.run(zentrale.meldungen_schnell(self.context))
        self.assertEqual(Gemeldet(self.tmp / "gemeldet.json").meldung_zu(41), "20261228-100000-uni-ffffff")

    def test_job_einstellungen(self):
        self.assertEqual(zentrale.MELDUNG_INTERVALL, 1)
        self.assertEqual(zentrale.MELDUNG_JOB, {"max_instances": 2, "coalesce": True, "misfire_grace_time": None})


class Gespraech(Grundlage):
    def setUp(self):
        super().setUp()
        for name, wert in (("TIPPEN_TAKT", 0.01), ("TIPPEN_MAX", 0.2)):
            patcher = mock.patch.object(zentrale, name, wert)
            patcher.start()
            self.addCleanup(patcher.stop)

    def karte(self, text="Karte 1", sekunde=0, gespraech=True, **felder) -> str:
        felder.setdefault("dienst", "uni-lernen")
        mid = self.melden(text, sekunde=sekunde, gespraech=gespraech, **felder)
        asyncio.run(zentrale.meldungen_senden(self.context))
        return mid

    def tippen(self, text: str, antwort_auf=None, danach: float = 0.0):
        update = mock.Mock()
        update.message.text = text
        update.message.reply_to_message = antwort_auf
        update.message.reply_text = mock.AsyncMock()

        async def ablauf():
            await zentrale.text_ohne_befehl(update, self.context)
            await asyncio.sleep(danach)
        asyncio.run(ablauf())
        return update

    def an_wen(self) -> bool:
        return zentrale.AN_WEN in self.bot.texte

    def test_text_ohne_bezug_geht_an_die_letzte_gespraechsmeldung(self):
        self.karte("Karte 1")
        mid = self.karte("Karte 2", sekunde=1)
        self.karte("Frist morgen", sekunde=2, gespraech=False, dienst=None)  # zählt nicht
        self.tippen("weiß ich nicht", danach=0.001)
        [a] = auftraege.neue()
        self.assertEqual((a["agent"], a["text"], a["quelle"], a["meldung"], a["dienst"]),
                         ("uni", "weiß ich nicht", "antwort", mid, "uni-lernen"))
        self.starts.assert_awaited_once_with("uni", "uni-lernen")
        self.assertFalse(self.an_wen())
        self.assertNotIn("Uni ist dran.", self.bot.texte)
        self.assertEqual(self.bot.aktionen[0], "typing")

    def test_zu_alt_fragt_an_wen(self):
        self.karte()
        self.gemeldet.gespraech["gesendet"] = (datetime.now().astimezone() - timedelta(minutes=21)).isoformat()
        self.tippen("weiß ich nicht")
        self.assertTrue(self.an_wen())
        self.assertEqual(auftraege.neue(), [])

    def test_ohne_gespraech_fragt_an_wen(self):
        self.karte("Frist morgen", gespraech=False, knoepfe=[["Gut"]])
        self.tippen("hallo")
        self.assertTrue(self.an_wen())
        self.assertEqual(auftraege.neue(), [])

    def test_uebersteht_neustart(self):
        mid = self.karte()
        neu = Gemeldet(self.tmp / "gemeldet.json")
        with mock.patch.object(zentrale, "gemeldet", neu):
            self.tippen("weiter")
        self.assertEqual(auftraege.neue()[0]["meldung"], mid)

    def test_ausdrueckliche_ziele_gehen_vor(self):
        self.karte()
        faelle = {
            "aendern": ({"aendern": "E1"}, "aenderung_eintragen"),
            "feedback": ({"feedback": {"bezug": "A1", "k": "frei"}}, "feedback_anlegen"),
            "menue": ({"panel_agent": ("dokumente", "erledigen")}, "auftrag_zurueckhalten"),
        }
        for fall, (chat_data, funktion) in faelle.items():
            with self.subTest(fall=fall), mock.patch.object(zentrale, funktion, mock.AsyncMock(return_value="ok")) as f, \
                    mock.patch.object(zentrale, "knoepfe_weg", mock.AsyncMock()):
                self.context.chat_data = dict(chat_data)
                self.tippen("so bitte")
                f.assert_awaited_once()
                self.assertEqual(auftraege.neue(), [])
        self.assertEqual(self.bot.aktionen, [])

    def test_antworten_funktion_geht_vor(self):
        self.karte()
        with mock.patch.object(zentrale, "beantworteter_agent", return_value="dokumente"):
            self.tippen("das ist für Dokumente", antwort_auf=SimpleNamespace(message_id=999, text=None, caption=None))
        [a] = auftraege.neue()
        self.assertEqual((a["agent"], a.get("meldung")), ("dokumente", None))

    def test_antwort_per_funktion_auf_gespraech_tippt_statt_bestaetigung(self):
        mid = self.karte()
        with mock.patch.object(zentrale, "beantwortete_meldung", return_value=meldungen.gesendete(mid)):
            self.tippen("Holz schwindet", antwort_auf=SimpleNamespace(message_id=999, text=None, caption=None), danach=0.001)
        self.assertEqual(auftraege.neue()[0]["meldung"], mid)
        self.assertNotIn("Uni ist dran.", self.bot.texte)
        self.assertIn("typing", self.bot.aktionen)

    def test_andere_meldung_bestaetigt_wie_bisher(self):
        mid = self.karte("Frist morgen", gespraech=False)
        with mock.patch.object(zentrale, "beantwortete_meldung", return_value=meldungen.gesendete(mid)):
            self.tippen("ok", antwort_auf=SimpleNamespace(message_id=999, text=None, caption=None), danach=0.001)
        self.assertIn("Uni ist dran.", self.bot.texte)
        self.assertEqual(self.bot.aktionen, [])

    def knopf(self, mid: str):
        q = mock.AsyncMock()
        q.data = f"m:{mid}:0:0"
        update = SimpleNamespace(callback_query=q, effective_chat=SimpleNamespace(id=zentrale.JAN))

        async def ablauf():
            await zentrale.knopf(update, self.context)
            await asyncio.sleep(0.001)
        asyncio.run(ablauf())
        return q

    def test_knopf_im_gespraech_tippt_statt_gewaehlt(self):
        mid = self.karte(knoepfe=[["Gut", "Schwer"]])
        q = self.knopf(mid)
        q.message.reply_text.assert_not_awaited()
        self.assertIn("typing", self.bot.aktionen)
        self.assertEqual(auftraege.neue()[0]["text"], "Gut")

    def test_knopf_sonst_wie_bisher(self):
        mid = self.karte(gespraech=False, knoepfe=[["Gut", "Schwer"]])
        q = self.knopf(mid)
        q.message.reply_text.assert_awaited_once_with("Gewählt: Gut")
        self.assertEqual(self.bot.aktionen, [])

    def test_tippen_bis_zur_naechsten_meldung(self):
        self.karte()

        async def ablauf():
            update = mock.Mock()
            update.message.text = "weiß nicht"
            update.message.reply_to_message = None
            await zentrale.text_ohne_befehl(update, self.context)
            await asyncio.sleep(0.045)  # gut vier Takte
            self.assertGreaterEqual(len(self.bot.aktionen), 2)
            self.melden("Karte 2", sekunde=7, gespraech=True)
            await zentrale.meldungen_schnell(self.context)
            await asyncio.sleep(0.001)
            vorher = len(self.bot.aktionen)
            await asyncio.sleep(0.05)
            self.assertEqual(len(self.bot.aktionen), vorher)  # Schluss mit der nächsten Meldung
            self.assertEqual(zentrale.tippt, {})
        asyncio.run(ablauf())

    def test_tippen_hoechstens_bis_zur_grenze(self):
        async def ablauf():
            zentrale.tippen_starten(self.bot, "uni")
            await asyncio.sleep(0.3)  # TIPPEN_MAX ist im Test 0.2
            gezaehlt = len(self.bot.aktionen)
            self.assertLessEqual(gezaehlt, 21)
            await asyncio.sleep(0.05)
            self.assertEqual(len(self.bot.aktionen), gezaehlt)
            self.assertEqual(zentrale.tippt, {})
        asyncio.run(ablauf())

    def test_fehler_beim_tippen_nur_im_log(self):
        self.karte()
        self.bot.tipp_fehler = RuntimeError("Netz weg")
        self.tippen("weiß nicht", danach=0.05)
        self.assertEqual(len(auftraege.neue()), 1)
        self.assertGreaterEqual(len(self.bot.aktionen), 2)  # versucht es weiter, nichts bricht ab
        self.assertTrue(any("Tipp-Anzeige" in c.args[0] for c in self.warnung.call_args_list))

    def test_gespraech_bleibt_sichtbar(self):
        text = "Frage\n- a\n- b\n- c\n- d\n\nHintergrund"
        self.karte(text)
        self.assertIn("• d", self.bot.texte[0].split("<blockquote")[0])
        self.melden(text, sekunde=3, dienst="uni-lernen")
        asyncio.run(zentrale.meldungen_senden(self.context))
        self.assertNotIn("• d", self.bot.texte[1].split("<blockquote")[0])  # normale Meldung: Signal-Filter

    def test_gemeldet_datei_bleibt_lesbar(self):
        self.karte()
        daten = json.loads((self.tmp / "gemeldet.json").read_text())
        self.assertEqual(set(daten["gespraech"]), {"meldung", "gesendet"})


if __name__ == "__main__":
    unittest.main()
