import json
import logging
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from agentkit import claude_lauf, freigabe, sprache

import agent
import eingaenge
import fragen
import gruppe
import handbuch as hb
import kalendersicht as ks
from telegram_api import TelegramFehler, teilen

JAN, LIA, FREMD, GRUPPE = 11, 22, 99, -500
SONNTAG = datetime(2026, 12, 27, 19, 0)


class FalschesTelegram:
    """Merkt sich, was wohin gesendet wurde. kaputt=True: jede Nachricht scheitert."""

    def __init__(self):
        self.gesendet, self.aufrufe, self.kaputt, self.nr = [], [], False, 1000

    def senden(self, chat_id, html, antwort_auf=None, knoepfe=None):
        if self.kaputt:
            raise TelegramFehler("sendMessage: HTTP 502")
        self.nr += 1
        self.gesendet.append((chat_id, html, knoepfe))
        return [self.nr]

    def api(self, methode, **werte):
        self.aufrufe.append((methode, werte))

    def datei_laden(self, file_id, ziel):
        ziel.parent.mkdir(parents=True, exist_ok=True)
        ziel.write_bytes(b"x")


class Fall(unittest.TestCase):
    def setUp(self):
        self.ordner = Path(tempfile.mkdtemp())
        self.tg, self.antworten, self.laeufe, self.eingetragen = FalschesTelegram(), [], [], []
        self.zeit, self.nr = SONNTAG, 0
        still = logging.getLogger("familie.test")
        still.addHandler(logging.NullHandler())
        still.propagate = False
        for ziel in ("stoerung", "behoben"):
            p = mock.patch.object(gruppe.vorgaenge, ziel)
            setattr(self, ziel, p.start())
            self.addCleanup(p.stop)
        self.bot = gruppe.Bot(
            {"FAMILIE_CHAT_ID": str(GRUPPE), "FAMILIE_NUTZER": f"Jan:{JAN},Lia:{LIA}"}, self.tg, self.ordner / "data",
            laufen=self.lauf, laden=lambda *a: ([], []), eintragen=self.trage, jetzt=lambda: self.zeit,
            freigabe_basis=self.ordner / "freigabe", logger=still)

    def lauf(self, agent_name, hier, prompt, **kw):
        self.laeufe.append((prompt, kw))
        a = self.antworten.pop(0)
        if isinstance(a, Exception):
            raise a
        return SimpleNamespace(ok=True, text=a if isinstance(a, str) else json.dumps({"antwort": "Gut.", **a}),
                               schritte=1, usd=0.01, dauer_s=1)

    def trage(self, termine, cfg):
        self.eingetragen.append([t["titel"] for t in termine])
        return "Steht im Kalender."

    def schreiben(self, text="", von=JAN, chat=GRUPPE, **mehr):
        self.nr += 1
        self.bot.update({"update_id": self.nr, "message": {
            "message_id": self.nr, "chat": {"id": chat, "type": "private" if chat > 0 else "group"}, "from": {"id": von}, "text": text, **mehr}})

    def druecken(self, art, von=LIA, chat=GRUPPE):
        fid = freigabe.offene("familie", self.ordner / "freigabe")[0]["id"] if not hasattr(self, "fid") else self.fid
        self.bot.update({"callback_query": {"id": "1", "from": {"id": von}, "data": f"{art}:{fid}",
                                            "message": {"message_id": self.tg.nr, "chat": {"id": chat}}}})
        return self.tg.aufrufe[-1]

    def alle(self):
        while self.bot.arbeiten():
            pass

    def eingaenge(self):
        return [eingaenge.lesen(self.bot.eingang, p.name) for p in sorted(self.bot.eingang.glob("*"))]


class TestAnnehmen(Fall):
    def test_fremde_werden_ignoriert(self):
        self.schreiben("Hallo", von=FREMD)
        self.schreiben("Hallo", von=FREMD, chat=FREMD)
        self.schreiben("Hallo", von=JAN, chat=-7)  # andere Gruppe
        self.assertEqual((self.eingaenge(), self.tg.gesendet), ([], []))

    def test_geplauder_kostet_nichts(self):
        self.schreiben("ok danke")
        self.schreiben("danke dir, Kita ist morgen zu")
        self.assertEqual([e["text"] for e in self.eingaenge()], ["danke dir, Kita ist morgen zu"])

    def test_album_ist_ein_eingang(self):
        for n in range(3):
            self.schreiben(caption="Brief" if n == 0 else "", media_group_id="a", photo=[{"file_id": f"f{n}", "file_size": 5}])
        alle = self.eingaenge()
        self.assertEqual((len(alle), len(alle[0]["telegram"]), alle[0]["text"]), (1, 3, "Brief"))
        self.assertFalse(self.bot.arbeiten())  # wartet noch auf weitere Fotos

    def test_reihenfolge_auch_in_derselben_sekunde(self):
        for n in range(50):
            self.schreiben(f"Nachricht {n}")
        self.assertEqual([e["text"] for e in eingaenge.wartende(self.bot.eingang)], [f"Nachricht {n}" for n in range(50)])

    def test_neue_gruppennummer(self):
        self.schreiben(migrate_to_chat_id=-900)
        self.assertEqual(self.bot.gruppe, -900)

    def test_sprachnachricht(self):
        self.schreiben(voice={"file_id": "x"})
        self.assertEqual((self.eingaenge(), self.tg.gesendet[0][1]), ([], gruppe.KEINE_STIMME))


class TestAuswerten(Fall):
    def test_foto_wird_frist(self):
        self.antworten = [{"fristen": [{"was": "Formular abgeben", "bis": "2027-01-15"}]}]
        self.schreiben(caption="Von der Kita", photo=[{"file_id": "f"}])
        self.alle()
        prompt, kw = self.laeufe[0]
        self.assertEqual((kw["werkzeuge"], kw["ohne_projekt"], len(kw["lese_ordner"])), (["Read"], True, 1))
        self.assertIn("foto_1.jpg", prompt)
        self.assertEqual(kw["lese_ordner"][0].name, "dateien")
        self.assertIn("Formular abgeben (wer?)", self.tg.gesendet[0][1])
        self.assertEqual(self.eingaenge()[0]["status"], "fertig")

    def test_privat_bleibt_privat(self):
        self.antworten = [{"fakten": [{"bereich": "geld", "text": "Fahrrad für Lia", "status": "gesagt"}]}]
        self.schreiben("Lia bekommt ein Fahrrad", chat=JAN)
        self.alle()
        self.assertEqual({c for c, _, _ in self.tg.gesendet}, {JAN})
        self.schreiben("/handbuch", von=LIA)
        self.schreiben("/handbuch", von=LIA, chat=LIA)
        self.assertFalse(any("Fahrrad" in t for c, t, _ in self.tg.gesendet if c != JAN))

    def test_ungueltige_antwort_einmal_wiederholt(self):
        self.antworten = ["kein json", {"antwort": "Jetzt."}]
        self.schreiben("Was steht an?")
        self.alle()
        self.assertIn("nicht brauchbar", self.laeufe[1][0])
        self.assertEqual(self.tg.gesendet[-1][1], "Jetzt.")

    def test_still_wenn_es_den_assistenten_nichts_angeht(self):
        self.antworten = [{"still": True, "antwort": "x"}]
        self.schreiben("Bringst du Brot mit?")
        self.alle()
        self.assertEqual(self.tg.gesendet, [])

    def test_dreimal_kaputt_wird_gesagt(self):
        self.antworten = [ValueError("x")] * 3
        self.schreiben("Hallo du")
        with mock.patch("time.time", side_effect=range(0, 10**6, 1000)):
            self.alle()
        self.assertEqual((self.eingaenge()[0]["status"], self.tg.gesendet[-1][1]), ("fehler", gruppe.FEHLER))

    def test_monatslimit_bleibt_liegen_und_meldet_sich_einmal(self):
        reset = datetime(2027, 1, 1).timestamp()
        self.antworten = [claude_lauf.LimitErreicht(reset), claude_lauf.LimitErreicht(reset)]
        self.schreiben("Eins bitte")
        self.schreiben("Zwei bitte")
        self.assertFalse(self.bot.arbeiten())
        self.assertFalse(self.bot.arbeiten())
        self.assertEqual([t for _, t, _ in self.tg.gesendet], [gruppe.PAUSE_MONAT.format(tag="01.01.")])
        self.assertEqual({e["status"] for e in self.eingaenge()}, {"offen"})

    def test_kein_zugang_wird_eine_stoerung(self):
        self.antworten = [claude_lauf.KeinKonto("fehlt")]
        self.schreiben("Eins bitte")
        self.bot.arbeiten()
        self.stoerung.assert_called_once()

    def test_absturz_beim_senden_wertet_nicht_doppelt_aus(self):
        self.antworten = [{"fakten": [{"bereich": "kind", "text": "Sie mag Turnen.", "status": "gesagt"}]}]
        self.schreiben("Sie mag Turnen")
        self.tg.kaputt = True
        self.bot.arbeiten()
        self.tg.kaputt = False
        with mock.patch("time.time", return_value=9e12):
            self.alle()
        self.assertEqual((len(self.laeufe), len(self.tg.gesendet)), (1, 1))


class TestFragen(Fall):
    def test_kette(self):
        self.schreiben("/fragen")
        self.assertIn(fragen.NACH_SCHLUESSEL["kind_alter"][1][:20], self.tg.gesendet[0][1])
        self.antworten = [{"fakten": [{"bereich": "kind", "text": "Sie ist 3.", "status": "gesagt"}]}]
        self.schreiben("Sie ist 3", von=LIA, reply_to_message={"message_id": self.tg.nr, "from": {"is_bot": True}, "text": "?"})
        self.alle()
        self.assertEqual(hb.lesen(self.bot.handbuch)["fragen"], {"kind_alter": "beantwortet"})
        self.assertIn("Antworte auf diese Nachricht", self.tg.gesendet[-1][1])  # nächste Frage
        self.schreiben("egal", reply_to_message={"message_id": self.tg.nr, "from": {"is_bot": True}})
        self.schreiben("später", reply_to_message={"message_id": self.tg.nr, "from": {"is_bot": True}})
        self.assertEqual((hb.lesen(self.bot.handbuch)["fragen"]["betreuung"], self.tg.gesendet[-1][1]), ("egal", gruppe.SPAETER))


class TestTermine(Fall):
    def vorschlag(self):
        self.antworten = [{"termine": [{"titel": "Elternabend", "beginn": "2027-01-20T19:00"}]}]
        self.schreiben("Elternabend am 20.1. um 19 Uhr")
        self.alle()
        self.assertEqual([k["text"] for k in self.tg.gesendet[-1][2][0]], ["✓", "✗"])
        self.assertEqual(self.eingetragen, [])  # nichts ohne ✓

    def test_beide_duerfen_freigeben_genau_einmal(self):
        self.vorschlag()
        self.fid = freigabe.offene("familie", self.ordner / "freigabe")[0]["id"]
        self.druecken("f", FREMD)
        self.druecken("f", LIA, chat=LIA)
        self.assertEqual(self.eingetragen, [])
        self.assertIn("✓ Lia: Steht im Kalender.", self.druecken("f", LIA)[1]["text"])
        self.assertEqual(self.druecken("f", JAN)[1]["text"], gruppe.ENTSCHIEDEN)
        self.assertEqual(self.eingetragen, [["Elternabend"]])

    def test_eintragen_auch_wenn_die_einblendung_scheitert(self):
        self.vorschlag()
        echt = self.tg.api

        def api(methode, **werte):
            if methode == "answerCallbackQuery":
                raise TelegramFehler("query is too old")
            echt(methode, **werte)
        self.tg.api = api
        self.druecken("f")
        self.assertEqual(self.eingetragen, [["Elternabend"]])

    def test_ablehnen(self):
        self.vorschlag()
        self.assertIn("✗ Verworfen von Jan", self.druecken("a", JAN)[1]["text"])
        self.assertEqual((self.eingetragen, gruppe.offene_entwuerfe(self.ordner / "freigabe")), ([], []))

    def test_andere_nachricht_gibt_nichts_frei(self):
        self.vorschlag()
        self.tg.nr += 1  # Knopf unter einer Nachricht, die diesen Entwurf nicht zeigt
        self.assertEqual(self.druecken("f")[1]["text"], gruppe.ENTSCHIEDEN)
        self.assertEqual(self.eingetragen, [])

    def test_antwort_aendert_den_vorschlag(self):
        self.vorschlag()
        self.antworten = [{"termine": [{"titel": "Elternabend", "beginn": "2027-01-21T19:00"}]}]
        self.schreiben("Donnerstag", reply_to_message={"message_id": self.tg.nr, "from": {"is_bot": True}})
        self.alle()
        self.assertIn("GEÄNDERT", self.laeufe[-1][0])
        offen = gruppe.offene_entwuerfe(self.ordner / "freigabe")
        self.assertEqual([e["daten"]["termine"][0]["beginn"][:10] for e in offen], ["2027-01-21"])

    def test_kalender_kaputt_kommt_als_neuer_vorschlag(self):
        self.vorschlag()
        self.bot.trage = mock.Mock(side_effect=ks.TerminFehler("0 von 1 stehen im Kalender."))
        self.druecken("f")
        self.assertEqual(len(gruppe.offene_entwuerfe(self.ordner / "freigabe")), 1)
        self.assertIn("nicht geklappt", self.tg.gesendet[-1][1])


class TestTimerlauf(Fall):
    def test_mails(self):
        self.bot.cfg.update(IMAP_HOST="h", IMAP_NUTZER="n", IMAP_KENNWORT="k", FAMILIE_MAIL_VON="lia@x.de=Lia, @kita.de=Kita")
        mails = [{"von": v, "betreff": "Schließtage", "wortlaut": "Text", "datum": "2026-12-27T10:00", "roh": b"", "anhaenge": []}
                 for v in ("Lia <LIA@x.de>", "buero@kita.de", "Betrug <x@boese-kita.de>", "lia@x.de.boese.com")]
        with mock.patch.object(agent.imap, "anhaenge_speichern", return_value=[]):
            agent.mails_holen(self.bot, lambda *a, **kw: mails)
        self.assertEqual([e["person"] for e in self.eingaenge()], ["Lia", "Kita"])
        self.assertIn("boese", self.tg.gesendet[0][1])
        self.assertEqual({e["quelle"] for e in self.eingaenge()}, {"mail"})

    def test_erinnern_privates_nur_an_die_person(self):
        with hb.bearbeiten(self.bot.handbuch) as d:
            hb.frist_eintragen(d, "Kita-Formular", datetime(2027, 1, 2).date(), "x", "Lia", datetime(2026, 12, 1).date())
            hb.frist_eintragen(d, "Ring abholen", datetime(2027, 1, 2).date(), "x", "Jan", datetime(2026, 12, 1).date(), nur="Jan")
        self.tg.kaputt = True
        with self.assertRaises(TelegramFehler):
            agent.erinnern(self.bot)
        self.tg.kaputt = False
        agent.erinnern(self.bot)  # nicht zugestellt gilt als nicht erinnert
        agent.erinnern(self.bot)
        self.assertEqual({c: "Ring" in t for c, t, _ in self.tg.gesendet}, {GRUPPE: False, JAN: True})
        self.assertEqual(len(self.tg.gesendet), 2)

    def test_briefing_einmal_und_auch_ohne_claude(self):
        with hb.bearbeiten(self.bot.handbuch) as d:
            hb.frist_eintragen(d, "Formular", datetime(2027, 1, 2).date(), "x", "Lia", datetime(2026, 12, 1).date())
        self.antworten = [claude_lauf.LaufFehler("weg")]
        agent.briefing_senden(self.bot)
        agent.briefing_senden(self.bot)
        self.assertEqual(len(self.tg.gesendet), 1)
        self.assertIn("Formular", self.tg.gesendet[0][1])

    def test_auftrag_aus_der_zentrale(self):
        fertig = []
        agent.zentrale_auftraege(self.bot, lambda: [{"id": "a1", "text": "Was steht an?"}], lambda i, t: fertig.append(i))
        self.assertEqual((fertig, self.eingaenge()[0]["quelle"]), (["a1"], "zentrale"))


class TestTexte(unittest.TestCase):
    def test_feste_texte_sind_lia_tauglich(self):
        texte = [gruppe.FEHLER, gruppe.UNLESBAR, gruppe.KEINE_STIMME, gruppe.PAUSE, gruppe.PAUSE_MONAT.format(tag="01.01."),
                 gruppe.KEIN_ZUGANG, gruppe.ENTSCHIEDEN, gruppe.ALLES_GEFRAGT, gruppe.SPAETER, gruppe.VORSCHLAG, gruppe.NUR_GRUPPE]
        for text in texte:
            self.assertEqual(sprache.pruefen(text, "lia", ("Claude",)), [], text)

    def test_teilen(self):
        self.assertEqual(teilen("a" * 5 + "\n" + "b" * 5, 8), ["aaaaa", "bbbbb"])
        self.assertEqual(teilen(""), [])

    def test_nutzer(self):
        self.assertEqual(gruppe.nutzer_lesen("Jan:1, Lia:2,Oma:3,Jan:x"), {1: "Jan", 2: "Lia"})


if __name__ == "__main__":
    unittest.main()
