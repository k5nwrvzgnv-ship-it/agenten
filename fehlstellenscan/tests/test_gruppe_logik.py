"""Tests für gruppe_logik.py (Gruppen-Bot Rüdiger), ohne Netz und ohne Telegram."""

import sys
import unittest
from datetime import datetime, timedelta
from pathlib import Path

HIER = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HIER))

import gruppe_logik as gl  # noqa: E402

GRUPPE, JAN, HENRI, FREMD, BOT = -100123, 11, 22, 99, 9271126195
ZUGANG = gl.Zugang(GRUPPE, frozenset({JAN, HENRI}), BOT, "nichtsotiefruedigerbot")


def nachricht(text="@nichtsotiefruedigerbot Wie funktioniert die Kamera?", chat=GRUPPE, von=HENRI, **mehr):
    m = {"message_id": 5, "chat": {"id": chat, "type": "supergroup", "title": "Holz"},
         "from": {"id": von, "first_name": "Henri"}, "text": text, **mehr}
    if text and text.startswith("@nichtsotiefruedigerbot"):
        m["entities"] = [{"type": "mention", "offset": 0, "length": 23}]
    return {"update_id": 1, "message": m}


class TestZugang(unittest.TestCase):
    def test_aus_env(self):
        z = gl.zugang_aus_env({"GRUPPE_CHAT_ID": "-100123", "GRUPPE_NUTZER_IDS": "11, 22 33"}, BOT, "@rbot")
        self.assertEqual((z.chat_id, z.nutzer, z.bot_name), (-100123, frozenset({11, 22, 33}), "rbot"))
        leer = gl.zugang_aus_env({}, BOT, "rbot")
        self.assertEqual((leer.chat_id, leer.nutzer), (None, frozenset()))
        with self.assertRaises(gl.LogikFehler):
            gl.zugang_aus_env({"GRUPPE_CHAT_ID": "abc"}, BOT, "rbot")

    def test_erwaehnung_in_der_gruppe(self):
        a = gl.anfrage_aus(nachricht(), ZUGANG)
        self.assertEqual((a.text, a.name, a.nutzer_id, a.antwort_auf), ("Wie funktioniert die Kamera?", "Henri",
                                                                          HENRI, None))

    def test_nur_eine_gruppe_und_bekannte_personen(self):
        self.assertIsNone(gl.anfrage_aus(nachricht(chat=-100999), ZUGANG))
        self.assertIsNone(gl.anfrage_aus(nachricht(von=FREMD), ZUGANG))
        self.assertIsNone(gl.anfrage_aus(nachricht(chat=HENRI), ZUGANG))  # Privatchat
        ohne_gruppe = gl.Zugang(None, frozenset({HENRI}), BOT, "nichtsotiefruedigerbot")
        self.assertIsNone(gl.anfrage_aus(nachricht(), ohne_gruppe))
        bot = nachricht()
        bot["message"]["from"]["is_bot"] = True
        self.assertIsNone(gl.anfrage_aus(bot, ZUGANG))

    def test_ohne_erwaehnung_nichts(self):
        self.assertIsNone(gl.anfrage_aus(nachricht("Wie funktioniert die Kamera?"), ZUGANG))
        # Erwähnung eines anderen Bots zählt nicht
        anders = nachricht("@anderbot Hallo")
        anders["message"]["entities"] = [{"type": "mention", "offset": 0, "length": 9}]
        self.assertIsNone(gl.anfrage_aus(anders, ZUGANG))
        self.assertIsNone(gl.anfrage_aus({"update_id": 2, "edited_message": nachricht()["message"]}, ZUGANG))

    def test_antwort_auf_den_bot(self):
        u = nachricht("Und in Laufrichtung?", reply_to_message={"message_id": 40, "from": {"id": BOT},
                                                               "text": "Es ist eine Zeilenkamera."})
        a = gl.anfrage_aus(u, ZUGANG)
        self.assertEqual((a.antwort_auf, a.zitat), (40, "Es ist eine Zeilenkamera."))
        # Antwort auf Jan ohne Erwähnung: nicht für den Bot
        u = nachricht("Stimmt", reply_to_message={"message_id": 41, "from": {"id": JAN}, "text": "x"})
        self.assertIsNone(gl.anfrage_aus(u, ZUGANG))

    def test_foto_mit_beschriftung_und_zitiertes_foto(self):
        u = nachricht(None, caption="@nichtsotiefruedigerbot Ist das ein Durchfallast?",
                      caption_entities=[{"type": "mention", "offset": 0, "length": 23}],
                      photo=[{"file_id": "klein", "file_size": 100}, {"file_id": "gross", "file_size": 9000}])
        del u["message"]["text"]
        a = gl.anfrage_aus(u, ZUGANG)
        self.assertEqual(a.text, "Ist das ein Durchfallast?")
        self.assertEqual([d["file_id"] for d in a.dateien], ["gross"])
        # Erwähnung als Antwort auf Henris Foto: das Foto gehört dazu
        u = nachricht("@nichtsotiefruedigerbot was ist das?", von=JAN,
                      reply_to_message={"message_id": 7, "from": {"id": HENRI},
                                        "document": {"file_id": "d1", "file_name": "../böse name.pdf"}})
        a = gl.anfrage_aus(u, ZUGANG)
        self.assertEqual(a.dateien[0]["file_id"], "d1")
        self.assertNotIn("/", a.dateien[0]["name"])
        self.assertIsNone(a.antwort_auf)

    def test_nur_erwaehnung_ohne_inhalt(self):
        self.assertIsNone(gl.anfrage_aus(nachricht("@nichtsotiefruedigerbot"), ZUGANG))

    def test_herkunft_fuer_ids(self):
        h = gl.herkunft(nachricht(von=FREMD))
        self.assertEqual((h["chat_id"], h["nutzer_id"], h["chat"]), (GRUPPE, FREMD, "Holz"))
        self.assertIsNone(gl.herkunft({"update_id": 3}))


class TestFreischalten(unittest.TestCase):
    def test_unbekannt_in_der_gruppe(self):
        wer = gl.unbekannt_in_gruppe(nachricht(von=FREMD), ZUGANG)
        self.assertEqual(wer, {"nutzer_id": FREMD, "name": "Henri"})
        self.assertIsNone(gl.unbekannt_in_gruppe(nachricht(von=HENRI), ZUGANG))  # schon frei
        self.assertIsNone(gl.unbekannt_in_gruppe(nachricht(von=FREMD, chat=-100999), ZUGANG))  # andere Gruppe
        self.assertIsNone(gl.unbekannt_in_gruppe(nachricht("ohne Erwähnung", von=FREMD), ZUGANG))
        antwort = nachricht("und?", von=FREMD, reply_to_message={"message_id": 3, "from": {"id": BOT}, "text": "x"})
        self.assertEqual(gl.unbekannt_in_gruppe(antwort, ZUGANG)["nutzer_id"], FREMD)

    def test_ungetaggt_in_der_gruppe_wird_nicht_notiert(self):
        self.assertFalse(gl.fremder_chat(nachricht("ohne Erwähnung", von=FREMD), ZUGANG))
        self.assertFalse(gl.fremder_chat(nachricht("ohne Erwähnung", von=HENRI), ZUGANG))
        self.assertTrue(gl.fremder_chat(nachricht(von=FREMD, chat=-100999), ZUGANG))
        self.assertFalse(gl.fremder_chat({"update_id": 3}, ZUGANG))

    def test_befehl_frage(self):
        for text in ("/frage Wie hoch hängt die Kamera?", "/frage@nichtsotiefruedigerbot Wie hoch hängt die Kamera?",
                     "/FRAGE@NichtSoTiefRuedigerBot  Wie hoch hängt die Kamera?"):
            a = gl.anfrage_aus(nachricht(text), ZUGANG)
            self.assertEqual(a.text, "Wie hoch hängt die Kamera?", text)
        self.assertIsNone(gl.anfrage_aus(nachricht("/frage@anderer_bot Wie hoch?"), ZUGANG))
        self.assertIsNone(gl.anfrage_aus(nachricht("/fragen sind gut"), ZUGANG))
        self.assertIsNone(gl.anfrage_aus(nachricht("/frage"), ZUGANG))  # ohne Text keine Anfrage
        foto = nachricht(None, photo=[{"file_id": "f", "file_size": 10}], caption="/frage was ist das?")
        self.assertEqual(gl.anfrage_aus(foto, ZUGANG).text, "was ist das?")
        self.assertEqual(gl.unbekannt_in_gruppe(nachricht("/frage hallo", von=FREMD), ZUGANG)["nutzer_id"], FREMD)

    def test_befehl_ohne_text_fragt_nach(self):
        self.assertTrue(gl.nur_befehl(nachricht("/frage@nichtsotiefruedigerbot"), ZUGANG))
        self.assertTrue(gl.nur_befehl(nachricht("/frage"), ZUGANG))
        self.assertFalse(gl.nur_befehl(nachricht("/frage wie hoch?"), ZUGANG))
        self.assertFalse(gl.nur_befehl(nachricht("/frage", von=FREMD), ZUGANG))
        self.assertFalse(gl.nur_befehl(nachricht("/frage@anderer_bot"), ZUGANG))
        self.assertFalse(gl.nur_befehl(nachricht("hallo"), ZUGANG))

    def test_rolle_sagt_was_ruediger_mitbekommt(self):
        self.assertIn("nur\n  Nachrichten, die mit /frage anfangen", gl.ROLLE)
        self.assertIn("keine anderen Gruppennachrichten", gl.ROLLE)

    def test_mit_nutzern(self):
        z = gl.mit_nutzern(ZUGANG, {"99": "Felix"})
        self.assertIn(FREMD, z.nutzer)
        self.assertIsNotNone(gl.anfrage_aus(nachricht(von=FREMD), z))
        self.assertNotIn(FREMD, ZUGANG.nutzer)  # Zugang selbst bleibt unverändert
        self.assertIn("ID 99", gl.freischalt_meldung("Felix", 99, "Lamellen-Scan"))


class TestStil(unittest.TestCase):
    def test_stilproben_aus_der_gruppe(self):
        verlauf = [{"name": "Henri", "frage": "nimmt die kamera immer ein paar cm auf?", "antwort": "Zeilenkamera"},
                   {"name": "Felix", "frage": "ok", "antwort": "x"},
                   {"name": "Felix", "frage": "nimmt die kamera immer ein paar cm auf?", "antwort": "y"}]
        proben = gl.stilproben(verlauf, "zitat hier", "und wie schnell?")
        self.assertEqual(proben, ["nimmt die kamera immer ein paar cm auf?", "zitat hier", "und wie schnell?"])
        self.assertNotIn("Zeilenkamera", proben)  # Rüdigers eigene Antworten sind kein Vorbild
        self.assertEqual(len(gl.stilproben([{"frage": f"frage {i}"} for i in range(30)])), gl.MAX_STILPROBEN)

    def test_prompt_hat_stil(self):
        a = gl.Anfrage(GRUPPE, 5, HENRI, "Henri", "safe ne zeilenkamera oder?")
        p = gl.prompt_frage(a, [], [], datetime(2026, 11, 19, 12, 0))
        self.assertIn("Stilproben", p)
        self.assertIn("- safe ne zeilenkamera oder?", p)
        self.assertIn("per Du", gl.ROLLE)
        self.assertIn("Keine ungefragten Abstecher", gl.ROLLE)
        self.assertIn("keine internen Ordner", gl.ROLLE.replace("Nenn keine internen Ordner", "keine internen Ordner"))

    def test_leere_nachricht_ohne_datei(self):
        heute = datetime(2026, 11, 23, 9, 15)
        a = gl.Anfrage(GRUPPE, 6, HENRI, "Jan", "", zitat="Laser von Felix?")
        p = gl.prompt_frage(a, [], [], heute)
        self.assertNotIn("(nur Datei)", p)
        self.assertIn("ohne Datei", p)
        self.assertNotIn("(nur Datei)", gl.prompt_frage(gl.Anfrage(GRUPPE, 7, HENRI, "Jan", ""), [], [], heute))
        self.assertIn("(nur Datei)", gl.prompt_frage(gl.Anfrage(GRUPPE, 8, HENRI, "Jan", ""), [], ["/x/a.pdf"], heute))


class TestGrenzen(unittest.TestCase):
    def test_tageslimit(self):
        jetzt = datetime(2026, 11, 19, 12, 0)
        alt = [(jetzt - timedelta(hours=25)).isoformat()] * 50
        frisch = [(jetzt - timedelta(hours=1)).isoformat()] * 3
        self.assertTrue(gl.noch_erlaubt(alt + frisch, jetzt, 4))
        self.assertFalse(gl.noch_erlaubt(frisch + frisch[:1], jetzt, 4))
        self.assertTrue(gl.noch_erlaubt(["kaputt"], jetzt, 1))

    def test_lese_ordner_nie_andere_agenten(self):
        wurzel = HIER.parent
        karte = gl.lese_ordner_karte(HIER, wurzel)
        for pfad in karte:
            teile = pfad.relative_to(wurzel).parts
            self.assertIn(teile[0], ("fehlstellenscan", "holzbalkenscan", "uni"))
            self.assertNotIn(teile[0], gl.NIE_LESEN)
            self.assertNotEqual(pfad, HIER)  # nie der ganze Agent-Ordner (claude_lauf lehnt das ab)
            self.assertNotEqual(pfad, HIER / "data")  # data/gruppe/mails hält Mails aus Jans Postfach
            self.assertFalse(str(pfad.relative_to(HIER)).startswith("data/gruppe/mails")
                             if pfad.is_relative_to(HIER) else False)

    def test_neurolign_anleitung_lesbar(self):
        # Rüdiger beantwortet Fragen zur Bedienung von Neurolign aus docs/ (Jan 28.11.2026)
        karte = gl.lese_ordner_karte(HIER, HIER.parent)
        self.assertIn("neurolign-anleitung.md", karte[HIER / "docs"])
        self.assertTrue((HIER / "docs" / "neurolign-anleitung.md").is_file())
        self.assertIn("Neurolign-Anleitung", gl.ROLLE)
        self.assertNotIn("NEUROLIGN_PASSWORT", (HIER / "docs" / "neurolign-anleitung.md").read_text())


class TestText(unittest.TestCase):
    def test_teilen(self):
        text = ("Absatz eins. " * 30 + "\n\n") * 5
        stuecke = gl.teilen(text, 500)
        self.assertTrue(all(len(s) <= 500 for s in stuecke))
        self.assertEqual("".join(stuecke).replace(" ", "").replace("\n", ""),
                         text.replace(" ", "").replace("\n", ""))
        self.assertEqual(gl.teilen("x" * 1200, 500), ["x" * 500, "x" * 500, "x" * 200])
        self.assertEqual(gl.teilen(""), ["(leer)"])

    def test_ohne_markdown(self):
        self.assertEqual(gl.ohne_markdown("## Kamera\n**Zeilenkamera** mit `66 kHz`"),
                         "Kamera\nZeilenkamera mit 66 kHz")

    def test_als_html(self):
        text = "## **Kamera**\nNimm die **Zeilenkamera** mit `66 kHz`.\n\n- Pixel < 5 µm & 10 Bit\n  * Objektiv"
        self.assertEqual(gl.als_html(text), ["<b>Kamera</b>\nNimm die <b>Zeilenkamera</b> mit <code>66 kHz</code>."
                                             "\n\n• Pixel &lt; 5 µm &amp; 10 Bit\n  • Objektiv"])
        self.assertEqual(gl.als_html("a*b*c und 3 * 4"), ["a*b*c und 3 * 4"])

    def test_als_html_teilt_ohne_tags_zu_brechen(self):
        text = ("Satz mit **fett** und <Klammer>. " * 20 + "\n\n") * 10
        teile = gl.als_html(text, 600)
        self.assertGreater(len(teile), 1)
        for t in teile:
            self.assertEqual(t.count("<b>"), t.count("</b>"))
            self.assertLessEqual(len(t), 4096)
        self.assertIn("Formatierung", gl.ROLLE)

    def test_mailauftrag_erkennen(self):
        self.assertEqual(gl.mailauftrag_aus('{"mail_auftrag": "Jan an Böhme:  Termin  Dienstag"}'),
                         "Jan an Böhme: Termin Dienstag")
        self.assertEqual(gl.mailauftrag_aus('```json\n{"mail_auftrag": "x an y"}\n```'), "x an y")
        for kein in ("Die Kamera ist eine Zeilenkamera.", '{"mail_auftrag": ""}', '{"anderes": 1}', "{kaputt}",
                     'Text {"mail_auftrag": "x"}'):
            self.assertIsNone(gl.mailauftrag_aus(kein), kein)

    def test_kontext_ergaenzen(self):
        alt = {"suche": {}, "mails": [{"message_id": "<a>", "schluessel": "m1"}], "stil": [], "termine": []}
        neu = {"mails": [{"message_id": "<a>", "schluessel": "m1"}, {"message_id": "<b>", "schluessel": "m1"},
                         {"ordner": "INBOX", "uid": 7, "schluessel": "m2"}], "stil": [{"message_id": "<s>"}]}
        k = gl.kontext_ergaenzen(alt, neu)
        self.assertEqual([(m.get("message_id"), m["schluessel"]) for m in k["mails"]],
                         [("<a>", "m1"), ("<b>", "m2"), (None, "m3")])
        self.assertEqual(k["stil"], [{"message_id": "<s>"}])
        self.assertEqual(alt["mails"], [{"message_id": "<a>", "schluessel": "m1"}])  # Original unverändert
        viele = {"mails": [{"message_id": f"<{i}>"} for i in range(30)]}
        self.assertEqual(len(gl.kontext_ergaenzen(alt, viele)["mails"]), 1 + gl.MAX_NACHSUCHE)
        text = gl.nachsuche_text("in den cc noch prof böhme", {"an": ["m@hnee.de"], "cc": ["h@hnee.de"],
                                                               "betreff": "Labor"})
        self.assertIn("m@hnee.de, h@hnee.de", text)
        self.assertIn("prof böhme", text)

    def test_vorlage_erkennen(self):
        self.assertEqual(gl.vorlagenauftrag_aus('{"mail_vorlage": "mueller-ki-labor"}'), "mueller-ki-labor")
        for kein in ('{"mail_vorlage": "../stand"}', '{"mail_vorlage": "a b"}', '{"mail_vorlage": ""}',
                     "Text", '{"mail_auftrag": "x"}'):
            self.assertIsNone(gl.vorlagenauftrag_aus(kein), kein)

    def test_vorlage_lesen(self):
        text = ("An: a@hnee.de\nKopie: b@hnee.de, c@hnee.de\nBetreff: Labor  Zugang\n\n"
                "Sehr geehrter Herr Müller,\n\nerster Absatz.\n\nGrüße\nJan, Henri und Felix\n")
        v = gl.vorlage_lesen(text)
        self.assertEqual((v["an"], v["cc"], v["betreff"]), (["a@hnee.de"], ["b@hnee.de", "c@hnee.de"], "Labor  Zugang"))
        self.assertEqual(v["text"], "Sehr geehrter Herr Müller,\n\nerster Absatz.\n\nGrüße\nJan, Henri und Felix")
        self.assertIn("Kopie", gl.vorlage_lesen("An: a@x.de\nBetreff: b\n\nKopie: steht im Text\n")["text"])
        for kaputt in ("An: a@x.de\nBetreff: b\nText ohne Leerzeile", "Von: a@x.de\n\nText"):
            with self.assertRaises(gl.LogikFehler):
                gl.vorlage_lesen(kaputt)
        self.assertEqual(gl.vorlagen_text({"m": v}), "- m: Labor  Zugang (an a@hnee.de)")

    def test_prompt_mit_vorlagen(self):
        a = gl.Anfrage(GRUPPE, 5, JAN, "Jan", "schick mir den Entwurf")
        ohne = gl.prompt_frage(a, [], [], datetime(2026, 12, 3, 12, 0))
        self.assertNotIn("Vorbereitete Mail-Entwürfe", ohne)
        mit = gl.prompt_frage(a, [], [], datetime(2026, 12, 3, 12, 0), vorlagen="- m: Labor (an a@hnee.de)")
        self.assertLess(mit.index("- m: Labor"), mit.index("«schick mir den Entwurf»"))
        self.assertIn("mail_vorlage", gl.ROLLE)

    def test_prompt_und_verlauf(self):
        a = gl.Anfrage(GRUPPE, 5, HENRI, "Henri", "Und die Belichtung?", zitat="Zeilenkamera")
        verlauf = [{"zeit": "2026-11-19T10:00:00", "name": "Henri", "frage": "Kamera?", "antwort": "Zeile"}]
        p = gl.prompt_frage(a, verlauf, ["/x/foto.jpg"], datetime(2026, 11, 19, 12, 0))
        for teil in ("Henri: Kamera?", "Rüdiger: Zeile", "«Zeilenkamera»", "/x/foto.jpg", "«Und die Belichtung?»"):
            self.assertIn(teil, p)
        self.assertIn("(noch kein Verlauf)", gl.verlauf_text([]))
        self.assertIn("mail_auftrag", gl.ROLLE)
        self.assertIn("{ordner}", gl.ROLLE)
        gl.ROLLE.format(ordner="x")  # keine offenen Klammern

    def test_mail_text_und_titel(self):
        t = gl.mail_text("an Prof. Böhme wegen Termin", "Henri", [])
        self.assertIn("als Jan", t)
        self.assertIn("Henri", t)
        self.assertEqual(gl.entwurf_titel({"betreff": "Termin"}, "Henri"), "Mail aus der Projektgruppe (Henri): Termin")

    def test_entwurf_wie_in_der_zentrale(self):
        from agentkit.entwurfsanzeige import entwurf_als_text
        e = {"id": "20261119-140000-fehlstellenscan-abc123", "agent": "fehlstellenscan", "typ": "mail", "titel": "x",
             "inhalt": "x", "daten": {"an": ["boehme@hnee.de"], "cc": [], "betreff": "Termin",
                                      "text": "Hallo, passt Dienstag?", "begruendung": "b", "pruefen": "Uhrzeit"}}
        teile = gl.entwurf_fuer_gruppe(e)
        self.assertEqual(teile[0], entwurf_als_text(e)[0] + "\n\n<i>" + gl.ENTWURF_HINWEIS + "</i>")
        self.assertIn("Hallo, passt Dienstag?", teile[0])

    def test_knoepfe_und_knopf_lesen(self):
        fid = "20261119-140000-fehlstellenscan-abc123"
        k = gl.entwurf_knoepfe(fid)["inline_keyboard"][0]
        self.assertEqual([b["text"] for b in k], [gl.FREIGEBEN, gl.ABLEHNEN])
        self.assertEqual(gl.knopf_lesen(k[0]["callback_data"]), ("freigegeben", fid))
        self.assertEqual(gl.knopf_lesen(k[1]["callback_data"]), ("abgelehnt", fid))
        self.assertTrue(all(len(b["callback_data"].encode()) <= 64 for b in k))  # Telegram-Grenze
        for falsch in ("", "f:", "x:" + fid, "f:../etwas", "c:" + fid):
            self.assertIsNone(gl.knopf_lesen(falsch))

    def test_freigeben_nur_jan_in_der_gruppe(self):
        z = gl.Zugang(-100, frozenset({1, 2}), 99, "rbot")
        klick = lambda von, chat=-100: {"from": {"id": von}, "message": {"chat": {"id": chat}}}  # noqa: E731
        self.assertTrue(gl.freigabe_erlaubt(klick(1), z, 1))
        self.assertFalse(gl.freigabe_erlaubt(klick(2), z, 1))          # freigeschaltet, aber nicht Jan
        self.assertFalse(gl.freigabe_erlaubt(klick(1, chat=555), z, 1))  # anderer Chat
        self.assertFalse(gl.freigabe_erlaubt(klick(1), z, None))         # ohne GRUPPE_JAN_ID niemand

    def test_entwurf_zu_antwort(self):
        entwuerfe = {"A": {"nachrichten": [10, 11]}, "B": {"nachrichten": [20]}}
        self.assertEqual(gl.entwurf_zu(entwuerfe, 11), "A")
        self.assertEqual(gl.entwurf_zu(entwuerfe, 20), "B")
        self.assertIsNone(gl.entwurf_zu(entwuerfe, 30))
        self.assertIsNone(gl.entwurf_zu(entwuerfe, None))
        self.assertIn("Henri", gl.aenderung_kommentar("Henri", "lieber Mittwoch"))

    def test_ergebnis_text(self):
        d = {"an": ["boehme@hnee.de"], "betreff": "Termin"}
        self.assertIn("ist raus", gl.ergebnis_text({"daten": d, "ausgefuehrt": "x", "erfolgreich": True}))
        self.assertIn("ging nicht raus", gl.ergebnis_text({"daten": d, "ausgefuehrt": "x", "erfolgreich": False}))
        self.assertIn("nicht freigegeben", gl.ergebnis_text({"daten": d, "status": "abgelehnt"}))
        self.assertIn("abgelaufen", gl.ergebnis_text({"daten": d, "status": "abgelaufen"}))
        self.assertIn("überarbeiten", gl.ergebnis_text({"daten": d, "status": "aendern"}))
        self.assertIsNone(gl.ergebnis_text({"daten": d, "status": "freigegeben"}))  # wartet auf Ausführung
        self.assertIsNone(gl.ergebnis_text({"daten": d, "status": "offen"}))


class TestGeruestGruppe(unittest.TestCase):
    def test_kein_bash_und_kein_torch(self):
        quelle = (HIER / "gruppe.py").read_text()
        for verboten in ("import torch", "import ultralytics", "subprocess", '"Bash"'):
            self.assertNotIn(verboten, quelle)
        self.assertIn("anzeige=freigabe.GRUPPE", quelle)  # Entwürfe nur in der Gruppe, nicht in der Zentrale
        self.assertIn("ohne_projekt=True", quelle)  # nie im Repo, also ohne CLAUDE.md
        self.assertIn("werkzeuge=[]", quelle)  # Mail-Läufe ohne Netz

    def test_neubau_nur_fester_befehl(self):
        """Einziger Prozessaufruf (Jan 01.12.2026): konstruktion.hintergrund, fester Befehl ohne Shell."""
        quelle = (HIER / "konstruktion" / "hintergrund.py").read_text()
        self.assertEqual(quelle.count("subprocess.run("), 1)
        self.assertNotIn("shell=True", quelle)
        self.assertNotIn("os.system", quelle)
        sys.path.insert(0, str(HIER))
        from konstruktion import hintergrund
        b = hintergrund.befehl(Path("/x/v"), True)
        self.assertEqual(b[:4], ["systemd-run", "--user", "--scope", "-q"])
        self.assertIn("MemoryMax=2500M", b)
        self.assertEqual(b[b.index("-m") + 1], "konstruktion.bauen")
        self.assertIn("--ohne-step", b)
        self.assertEqual(b[-1], "--pruefen")
        self.assertNotIn("--pruefen", hintergrund.befehl(Path("/x/v"), False))


class TestKonstruktion(unittest.TestCase):
    def test_satz_dateien_mit_ansichten_und_modell(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            ordner = Path(d)
            for pfad in ("zeichnungssatz-scanner.pdf", "listen/uebersicht.md", "ansichten/anlage-isometrie.png",
                         "modell3d/scanner.usdz"):
                (ordner / pfad).parent.mkdir(parents=True, exist_ok=True)
                (ordner / pfad).write_text("x")
            namen = [n for _, n in gl.satz_dateien(ordner, "C")]
        # fehlende Dateien (Station-Bild, GLB) fallen weg, Reihenfolge PDF, Kosten, Bilder, Modell
        self.assertEqual(namen, ["scanner-zeichnungssatz-C.pdf", "scanner-kosten-C.md", "scanner-anlage-C.png",
                                 "scanner-3d-C.usdz"])

    def test_auftrag_aus_antwort(self):
        self.assertEqual(gl.konstruktionsauftrag_aus('{"konstruktion_auftrag": "  Station 100 mm  höher "}'),
                         "Station 100 mm höher")
        self.assertEqual(gl.konstruktionsauftrag_aus('```json\n{"konstruktion_auftrag": "x"}\n```'), "x")
        self.assertIsNone(gl.konstruktionsauftrag_aus('{"mail_auftrag": "x"}'))
        self.assertIsNone(gl.konstruktionsauftrag_aus("Die Station ist 750 hoch."))
        self.assertIsNone(gl.mailauftrag_aus('{"konstruktion_auftrag": "x"}'))
        self.assertIn("konstruktion_auftrag", gl.ROLLE)

    def test_konstruktion_lesen(self):
        art, inhalt = gl.konstruktion_lesen('{"werte": {"station.z0_welt": 850}, "begruendung": "höher"}')
        self.assertEqual((art, inhalt), ("werte", {"werte": {"station.z0_welt": 850}, "begruendung": "höher"}))
        art, inhalt = gl.konstruktion_lesen('{"wunsch": "Untergestell aus Holz", "begruendung": "neue Bauform"}')
        self.assertEqual((art, inhalt["wunsch"]), ("wunsch", "Untergestell aus Holz"))
        self.assertEqual(gl.konstruktion_lesen('{"rueckfrage": "Wie hoch?"}'), ("rueckfrage", "Wie hoch?"))
        self.assertEqual(gl.konstruktion_lesen('{"senden": true, "begruendung": "nur zeigen"}'),
                         ("senden", {"begruendung": "nur zeigen"}))
        # Rüdiger 01.12.: "hau die neue Version raus" kam als leere Werte, das heißt ebenfalls senden
        self.assertEqual(gl.konstruktion_lesen('{"werte": {}, "begruendung": "schon Index B"}')[0], "senden")
        self.assertIn('"senden": true', gl.prompt_konstruktion("schick raus", "Jan", "- x", "B", []))
        self.assertIn("aktuellen Stand schicken", gl.ROLLE)
        t = gl.stand_text("B", "Kosten brutto je Variante:\n- C: 662 EUR, t")
        self.assertIn("Index B", t)
        self.assertIn("662 EUR", t)
        for schlecht in ("Text", '{"senden": "ja"}', '{"werte": [1]}', '{"etwas": 1}', "[1, 2]"):
            with self.assertRaises(gl.LogikFehler, msg=schlecht):
                gl.konstruktion_lesen(schlecht)

    def test_prompt_enthaelt_tabelle_und_wunsch(self):
        p = gl.prompt_konstruktion("100 höher", "Henri", "- station.z0_welt = 750 (...)", "B",
                                   [{"name": "Henri", "frage": "geht das höher?"}])
        for teil in ("100 höher", "Henri", "station.z0_welt = 750", "Index B", '"werte"', '"wunsch"',
                     '"rueckfrage"', "geht das höher?"):
            self.assertIn(teil, p)

    def test_texte(self):
        self.assertIn("- a: 1 -> 2", gl.bau_start_text("- a: 1 -> 2", "weil"))
        t = gl.pruef_fehler_text([f"p{i}" for i in range(15)])
        self.assertIn("- p11", t)
        self.assertNotIn("- p12", t)
        self.assertIn("3 weitere", t)
        self.assertIn("nichts geändert", gl.pruef_fehler_text(["x"], vor_dem_bau=False))
        ok = gl.bau_ok_text("B", "- a: 1 -> 2", "Kosten", "Henri")
        self.assertIn("Index B", ok)
        self.assertIn("/zurueck", ok)
        self.assertIn("Untergestell aus Holz", gl.wunsch_text("Untergestell aus Holz"))

    def test_kosten_text(self):
        neu = {"varianten": {"A1": {"summe": 1234.4, "text": "t"}, "B1": {"summe": 500.0, "text": "u"}}}
        alt = {"varianten": {"A1": {"summe": 1200.0, "text": "t"}, "B1": {"summe": 500.2, "text": "u"}}}
        t = gl.kosten_text(neu, alt)
        self.assertIn("- A1: 1.234 EUR (+34), t", t)
        self.assertIn("- B1: 500 EUR, u", t)
        self.assertNotIn("(+34)", gl.kosten_text(neu, None))
        self.assertIn("keine Übersicht", gl.kosten_text({}, None))

    def test_befehl_zurueck(self):
        b = gl.befehl_zurueck(nachricht("/zurueck", von=JAN), ZUGANG)
        self.assertEqual((b["nutzer_id"], b["chat_id"], b["nachricht_id"]), (JAN, GRUPPE, 5))
        self.assertIsNotNone(gl.befehl_zurueck(nachricht("/zurueck@nichtsotiefruedigerbot", von=JAN), ZUGANG))
        self.assertIsNotNone(gl.befehl_zurueck(nachricht("/zurueck", von=FREMD), ZUGANG))  # Jan prüft gruppe.py
        self.assertIsNone(gl.befehl_zurueck(nachricht("/zurueck@anderbot", von=JAN), ZUGANG))
        self.assertIsNone(gl.befehl_zurueck(nachricht("/zurueck bitte", von=JAN), ZUGANG))
        self.assertIsNone(gl.befehl_zurueck(nachricht("/zurueck", chat=-100999, von=JAN), ZUGANG))
        self.assertIsNone(gl.befehl_zurueck(nachricht("/frage zurueck", von=JAN), ZUGANG))


if __name__ == "__main__":
    unittest.main()
