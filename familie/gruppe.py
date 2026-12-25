"""Familien-Bot: eine Telegram-Gruppe für Jan, Lia und den Assistenten (Dienst familie-gruppe, läuft dauerhaft).

- Gruppe: Jede Nachricht, jedes Foto, jedes PDF von Jan oder Lia ist ein Eingang. Claude wertet ihn aus (auswertung.py,
  Nur-Lesen-Lauf ohne Netz), Python trägt Fakten und Fristen ins Handbuch ein und antwortet.
- Termine sind Entwürfe in der Freigabe (typ "termin", anzeige "gruppe"). ✓ und ✗ gelten für Jan und Lia gleich,
  geprüft über Telegram-ID und Fingerabdruck. Eine Antwort auf den Vorschlag ändert ihn.
  Nur Termine: Mails, Käufe und alles andere nach außen gibt es hier nicht.
- Privat: Schreibt eine Person dem Bot direkt, bleibt es bei ihr. Die Gruppe und die andere Person sehen es nie.
- Befehle: /fragen, /handbuch, /fristen, /briefing. Unbekannte Chats und Personen bekommen keine Antwort.
- Kann Claude gerade nicht, bleibt der Eingang liegen und wird nachgeholt. Im Log stehen nur Kennungen, keine Inhalte.

Zugangsdaten in familie/.env (einrichten.py legt sie an): FAMILIE_BOT_TOKEN, FAMILIE_CHAT_ID, FAMILIE_NUTZER ("Jan:1,Lia:2").
"""

import json
import sys
import threading
import time
from datetime import datetime, timedelta
from html import escape
from pathlib import Path

from agentkit import claude_lauf, config, freigabe, log, vorgaenge

import auswertung as aw
import briefing
import eingaenge
import fragen
import handbuch as hb
import kalendersicht as ks
from telegram_api import MAX_DATEI_BYTES, Telegram, TelegramFehler

AGENT = "familie"
HIER = Path(__file__).resolve().parent
DATA = HIER / "data"
KALENDER_TAGE = 56  # so weit sieht Claude alle Kalender, danach nur den der Familie
KALENDER_JAHR = 370
ALBUM_WARTEN_S = 5
NEUER_VERSUCH_S = 600
MAX_VERSUCHE = 3
WARTEN = (claude_lauf.LimitErreicht, claude_lauf.KeinPlatz, claude_lauf.LaeuftSchon, claude_lauf.Pausiert)
BEFEHLE = {"fragen": "Fragen fürs Handbuch", "handbuch": "Was ich über euch weiß", "fristen": "Offene Fristen",
           "briefing": "Die nächste Woche"}

FEHLER = "Das konnte ich nicht auswerten. Schick es bitte noch einmal, gern als PDF oder schärferes Foto."
UNLESBAR = "Diese Datei kann ich nicht lesen. Schick bitte ein Foto oder ein PDF."
KEINE_STIMME = "Sprachnachrichten verstehe ich noch nicht. Schreib es bitte kurz."
PAUSE = "Ich kann das gerade nicht lesen. Es bleibt liegen, ich hole es nach."
PAUSE_MONAT = "Mein Geld für diesen Monat ist aufgebraucht. Es bleibt liegen, ich hole es ab dem {tag} nach. Erinnerungen kommen weiter."
KEIN_ZUGANG = "Mir fehlt gerade der Zugang zu Claude. Jan weiß Bescheid. Es bleibt liegen, ich hole es nach."
ENTSCHIEDEN = "Darüber ist schon entschieden."
ALLES_GEFRAGT = "Ich habe keine Fragen mehr. Neues könnt ihr mir jederzeit schreiben."
SPAETER = "Gut, wir machen später weiter. Mit /fragen geht es los."
NUR_GRUPPE = "Die Fragen stelle ich in der Gruppe, damit ihr beide die Antworten seht."
VORSCHLAG = "In den Kalender? ✓ heißt ja, ✗ heißt nein. Passt etwas nicht? Dann antworte hier."


def nutzer_lesen(wert: str) -> dict[int, str]:
    """'Jan:1,Lia:2' -> {1: 'Jan', 2: 'Lia'}. Nur bekannte Namen."""
    nutzer = {}
    for teil in (wert or "").split(","):
        name, _, nummer = teil.strip().partition(":")
        if name in ks.PERSONEN and nummer.strip().isdigit():
            nutzer[int(nummer)] = name
    return nutzer


def offene_entwuerfe(basis: Path | None = None) -> list[dict]:
    return [e for e in freigabe.offene(AGENT, basis) if e["typ"] == "termin"]


class Bot:
    def __init__(self, cfg: dict, tg, daten: Path = DATA, laufen=claude_lauf.laufen, laden=ks.laden,
                 eintragen=ks.eintragen, jetzt=datetime.now, freigabe_basis: Path | None = None, logger=None):
        self.cfg, self.tg, self.daten, self.laden, self.trage, self.jetzt = cfg, tg, daten, laden, eintragen, jetzt
        self._laufen, self.fbasis = laufen, freigabe_basis
        self.nutzer = nutzer_lesen(cfg.get("FAMILIE_NUTZER", ""))
        self.eingang, self.handbuch, self.stand_datei = daten / "eingang", daten / "handbuch.json", daten / "stand.json"
        self.logger = logger or log.hole_logger(HIER, "gruppe")
        self.schloss = threading.RLock()  # Poll-Schleife und Arbeiter teilen Stand und Eingänge
        self.briefing_fuer: int | None = None

    # ---------- Stand ----------

    def stand(self) -> dict:
        try:
            s = json.loads(self.stand_datei.read_text())
        except (OSError, ValueError):
            s = {}
        for k, v in (("offset", 0), ("nachrichten", {}), ("entwuerfe", {}), ("fragen", {}), ("pause", False)):
            s.setdefault(k, v)
        return s

    def stand_aendern(self, tun) -> None:
        with self.schloss:
            s = self.stand()
            tun(s)
            for k in ("nachrichten", "entwuerfe", "fragen"):
                s[k] = dict(list(s[k].items())[-500:])
            self.daten.mkdir(parents=True, exist_ok=True)
            neu = self.stand_datei.with_suffix(".neu")
            neu.write_text(json.dumps(s, ensure_ascii=False, indent=1))
            neu.replace(self.stand_datei)

    @property
    def gruppe(self) -> int | None:
        wert = self.stand().get("chat_id") or self.cfg.get("FAMILIE_CHAT_ID")
        return int(wert) if wert else None

    # ---------- Annehmen (Poll-Schleife) ----------

    def update(self, u: dict) -> None:
        if klick := u.get("callback_query"):
            return self.knopf(klick)
        m = u.get("message")
        if not isinstance(m, dict):
            return None
        chat, von = m.get("chat") or {}, m.get("from") or {}
        if m.get("migrate_to_chat_id") and chat.get("id") == self.gruppe:  # Telegram gibt der Gruppe eine neue Nummer
            return self.stand_aendern(lambda s: s.update(chat_id=m["migrate_to_chat_id"]))
        person = self.nutzer.get(von.get("id"))
        privat = chat.get("type") == "private"
        if person is None or not (privat or chat.get("id") == self.gruppe):
            self.logger.info("Nachricht von Unbekannt ignoriert (Chat %s, Person %s)", chat.get("id"), von.get("id"))
            return None
        text = (m.get("text") or m.get("caption") or "").strip()
        if text.startswith("/"):
            return self.befehl(text[1:].split("@")[0].split()[0].lower() if text[1:].strip() else "", chat["id"], person, privat)
        return self.nachricht(m, text, chat["id"], person, privat)

    def nachricht(self, m: dict, text: str, chat_id: int, person: str, privat: bool) -> None:
        if m.get("voice") or m.get("audio") or m.get("video_note"):
            self.tg.senden(chat_id, KEINE_STIMME, m["message_id"])
            return
        anhang = self._anhang(m)
        bezug = m.get("reply_to_message") or {}
        s, bezug_id = self.stand(), str(bezug.get("message_id"))
        schluessel = f"{chat_id}:{bezug_id}"
        frage = s["fragen"].get(schluessel)
        an_bot = bool((bezug.get("from") or {}).get("is_bot"))
        if frage and (fragen.ist_spaeter(text) or fragen.ist_egal(text)):
            if fragen.ist_spaeter(text):
                self.tg.senden(chat_id, SPAETER)
            else:
                self.frage_abhaken(frage, "egal")
                self.frage_stellen(chat_id)
            return
        if not text and not anhang or aw.ist_geplauder(text, anhang, an_bot):
            return
        with self.schloss:
            if (album := m.get("media_group_id")) and (e := self._album(album)):
                e["telegram"] += anhang
                e["text"] = e["text"] or text
                e["ab"] = time.time() + ALBUM_WARTEN_S
                eingaenge.speichern(self.eingang, e)
                return
            eingaenge.anlegen(
                self.eingang, "privat" if privat else "gruppe", person, text, chat_id=chat_id, nachricht_id=m["message_id"],
                telegram=anhang, album=m.get("media_group_id"), frage=frage, zitat=(bezug.get("text") or bezug.get("caption") or ""),
                bezug=s["nachrichten"].get(schluessel), entwurf=(s["entwuerfe"].get(schluessel) or {}).get("fid"), an_bot=an_bot,
                herkunft=f"{person} in der Gruppe" if not privat else f"{person} privat")
            if album:
                e = self._album(album)
                e["ab"] = time.time() + ALBUM_WARTEN_S
                eingaenge.speichern(self.eingang, e)

    def _album(self, album: str) -> dict | None:
        return next((e for e in eingaenge.wartende(self.eingang, float("inf")) if e.get("album") == album
                     and e["status"] == "offen"), None)

    @staticmethod
    def _anhang(m: dict) -> list[dict]:
        funde = []
        if m.get("photo"):
            groesstes = max(m["photo"], key=lambda p: p.get("file_size") or p.get("width", 0) * p.get("height", 0))
            funde.append({"file_id": groesstes["file_id"], "name": f"foto_{m['message_id']}.jpg", "groesse": 0})
        if d := m.get("document"):
            funde.append({"file_id": d["file_id"], "name": eingaenge.sicherer_name(d.get("file_name"), f"datei_{m['message_id']}"),
                          "groesse": d.get("file_size") or 0})
        return funde

    def befehl(self, name: str, chat_id: int, person: str, privat: bool) -> None:
        sicht, d, heute = person if privat else None, hb.lesen(self.handbuch), self.jetzt().date()
        if name == "fragen" and privat:
            self.tg.senden(chat_id, NUR_GRUPPE)
        elif name == "fragen":
            self.frage_stellen(chat_id)
        elif name == "handbuch":
            self.tg.senden(chat_id, escape(hb.fakten_text(d, sicht), False)
                           or "Das Handbuch ist noch leer. Mit /fragen füllen wir es zusammen.")
        elif name == "fristen":
            self.tg.senden(chat_id, escape(hb.fristen_text(d, heute, sicht), False) or "Gerade ist keine Frist offen.")
        elif name == "briefing":
            self.briefing_fuer = chat_id
        else:
            self.tg.senden(chat_id, "Schick mir Briefe, Fotos, PDFs oder Fragen. Ich merke mir Termine und Fristen.\n\n"
                           + "\n".join(f"/{b} {t}" for b, t in BEFEHLE.items()))

    # ---------- Fragen ----------

    def frage_stellen(self, chat_id: int) -> None:
        dran = fragen.naechste(hb.lesen(self.handbuch)["fragen"])
        if dran is None:
            self.tg.senden(chat_id, ALLES_GEFRAGT)
            return
        ids = self.tg.senden(chat_id, f"{escape(dran[1], False)}\n\n<i>Antworte auf diese Nachricht. „egal“ überspringt, "
                                      "„später“ hört auf.</i>")
        self.stand_aendern(lambda s: s["fragen"].update({f"{chat_id}:{ids[-1]}": dran[0]}))

    def frage_abhaken(self, schluessel: str, wert: str) -> None:
        with hb.bearbeiten(self.handbuch) as d:
            d["fragen"][schluessel] = wert

    # ---------- Auswerten (Arbeiter) ----------

    def laufen(self, prompt: str, ordner: list[Path]) -> str:
        """Ein Nur-Lesen-Lauf ohne Netz, außerhalb des Repos. Gibt den Text zurück, LaufFehler, wenn er nicht ok ist."""
        e = self._laufen(AGENT, HIER, prompt, art="routine", lese_ordner=ordner, werkzeuge=["Read"], ohne_projekt=True)
        if not e.ok:
            raise claude_lauf.LaufFehler(f"Lauf nicht ok ({e.schritte} Schritte)")
        self.logger.info("Lauf ok: %d Schritte, %.3f USD, %.0f s", e.schritte, e.usd, e.dauer_s)
        return e.text

    def arbeiten(self) -> bool:
        """Den nächsten Eingang verarbeiten. False: nichts zu tun oder Claude kann gerade nicht."""
        with self.schloss:
            dran = next(iter(eingaenge.wartende(self.eingang)), None)
            if dran is None:
                return False
            if dran.get("album"):  # ab jetzt vollständig: spätere Fotos werden ein eigener Eingang
                dran["album"] = None
                eingaenge.speichern(self.eingang, dran)
        try:
            if dran["status"] == "offen":
                self.auswerten(dran)
            if dran["status"] == "senden":
                self.zustellen(dran)
            return True
        except (*WARTEN, claude_lauf.KeinKonto) as f:
            self.pausieren(dran, f)
            return False
        except TelegramFehler as f:
            self.logger.warning("Eingang %s: %s", dran["id"], f)
            dran["ab"] = time.time() + 30
        except Exception as f:  # noqa: BLE001 - ein kaputter Eingang darf die anderen nicht aufhalten
            self.logger.exception("Eingang %s: %s", dran["id"], type(f).__name__)
            dran["versuche"] += 1
            dran["ab"] = time.time() + 30
            if dran["versuche"] >= MAX_VERSUCHE:
                dran["status"] = "fehler"
                self._sagen(dran, FEHLER)
        eingaenge.speichern(self.eingang, dran)
        return True

    def _sagen(self, e: dict, text: str) -> None:
        try:
            self.tg.senden(self._ziel(e), text, e.get("nachricht_id"))
        except TelegramFehler as f:
            self.logger.warning("Nicht zugestellt: %s", f)

    def _ziel(self, e: dict) -> int:
        return e["chat_id"] if e["quelle"] == "privat" else self.gruppe

    def pausieren(self, e: dict, grund: Exception) -> None:
        self.logger.info("Eingang %s wartet: %s", e["id"], type(grund).__name__)
        e["ab"] = time.time() + (60 if isinstance(grund, claude_lauf.LaeuftSchon) else NEUER_VERSUCH_S)
        eingaenge.speichern(self.eingang, e)
        if isinstance(grund, claude_lauf.LaeuftSchon) or self.stand()["pause"]:
            return
        text = PAUSE
        if isinstance(grund, claude_lauf.KeinKonto):
            text = KEIN_ZUGANG
            vorgaenge.stoerung("familie:konto", "Der Familienassistent hat keinen Zugang zu Claude",
                               "Neue Briefe und Fragen in der Familiengruppe bleiben liegen.",
                               "Den Schlüssel mit einrichten.py eintragen.", details=str(grund))
        elif isinstance(grund, claude_lauf.LimitErreicht) and self.jetzt().month != datetime.fromtimestamp(grund.reset or 0).month:
            text = PAUSE_MONAT.format(tag=f"{datetime.fromtimestamp(grund.reset):%d.%m.}")
        self._sagen(e, text)
        self.stand_aendern(lambda s: s.update(pause=True))

    def auswerten(self, e: dict) -> None:
        ordner = eingaenge.ordner(self.eingang, e["id"])
        for nr, a in enumerate(e.get("telegram") or [], 1):
            ziel = ordner / f"{nr:02d}_{a['name']}"
            if not ziel.exists() and ziel.suffix.lower() in eingaenge.LESBAR and a["groesse"] <= MAX_DATEI_BYTES:
                self.tg.datei_laden(a["file_id"], ziel)
        dateien = eingaenge.dateien(self.eingang, e["id"])
        if (e.get("telegram") or e.get("anhaenge_fehlen")) and not dateien and not e["text"]:
            e.update(status="senden", senden=UNLESBAR)
            return eingaenge.speichern(self.eingang, e)
        lesen = [ordner]
        if (alt := e.get("bezug") and eingaenge.lesen(self.eingang, e["bezug"])) and self._ziel(alt) == self._ziel(e):
            dateien += eingaenge.dateien(self.eingang, alt["id"])
            lesen.append(eingaenge.ordner(self.eingang, alt["id"]))

        heute = self.jetzt().date()
        person = e["person"] if e["quelle"] == "privat" else None
        termine, fehlt = self.laden(self.cfg, heute, heute + timedelta(days=KALENDER_JAHR), person)
        sicht = ks.fuer_prompt(termine, heute + timedelta(days=KALENDER_TAGE)) + ks.vorgeschlagen(
            offene_entwuerfe(self.fbasis), heute, heute + timedelta(days=KALENDER_JAHR))
        frage = fragen.NACH_SCHLUESSEL.get(e.get("frage"), ("", ""))[1]
        alter = self._entwurf(e.get("entwurf"))
        fehler = ""
        for _ in range(2):
            d = hb.lesen(self.handbuch)
            text = self.laufen(aw.prompt(e, d, sicht, fehlt, heute, [str(p) for p in dateien], frage,
                                         alter and alter["daten"]["termine"], fehler), lesen)
            try:
                roh = aw.json_lesen(text)
                break
            except aw.AuswertungFehler as f:
                fehler = str(f)
        else:
            raise aw.AuswertungFehler(fehler)
        if self.stand()["pause"]:
            self.stand_aendern(lambda s: s.update(pause=False))
            vorgaenge.behoben("familie:konto", "Der Zugang geht wieder, der nächste Eingang wurde ausgewertet.")

        with hb.bearbeiten(self.handbuch) as d:
            erg = aw.uebernehmen(roh, d, e, heute, termine)
            if e.get("frage"):
                d["fragen"][e["frage"]] = "beantwortet"
        for h in erg.hinweise + erg.intern:
            self.logger.info("Eingang %s: etwas ausgelassen (%s)", e["id"], h.split(":")[0])
        gespeichert = erg.fakten or erg.fristen or erg.zugeordnet or erg.erledigt or erg.gestrichen or erg.termine
        still = erg.still and not gespeichert and e["quelle"] == "gruppe" and not dateien and not e.get("an_bot")
        e.update(status="fertig" if still else "senden", senden=aw.antwort_text(erg, heute), termine=erg.termine)
        eingaenge.speichern(self.eingang, e)

    # ---------- Antworten und Termine ----------

    def zustellen(self, e: dict) -> None:
        ziel, merken = self._ziel(e), []
        if e.get("senden"):
            merken = self.tg.senden(ziel, escape(e["senden"], False), e.get("nachricht_id"))
            e["senden"] = ""
            eingaenge.speichern(self.eingang, e)
        if e.get("termine"):
            alter = self._entwurf(e.get("entwurf"))
            if alter:
                freigabe.entscheide(alter["id"], "aendern", e["text"] or "geändert", basis=self.fbasis)
            merken += self.vorschlagen(e["termine"], alter and alter["id"])
            e["termine"] = []
        e["status"] = "fertig"
        eingaenge.speichern(self.eingang, e)
        self.stand_aendern(lambda s: s["nachrichten"].update({f"{ziel}:{i}": e["id"] for i in merken}))
        if e.get("frage"):
            self.frage_stellen(ziel)

    def _entwurf(self, fid: str | None) -> dict | None:
        return next((e for e in offene_entwuerfe(self.fbasis) if e["id"] == fid), None) if fid else None

    def vorschlagen(self, termine: list[dict], vorgaenger: str | None = None, vorspann: str = "") -> list[int]:
        """Termine als Entwurf in die Freigabe legen und in der Gruppe mit ✓ und ✗ zeigen."""
        inhalt = "\n".join(ks.entwurf_zeile(t, self.jetzt().date()) for t in termine)
        fid = freigabe.neuer_entwurf(AGENT, f"{len(termine)} Termine" if len(termine) > 1 else termine[0]["titel"], inhalt,
                                     typ="termin", daten={"termine": termine}, vorgaenger=vorgaenger, basis=self.fbasis,
                                     anzeige=freigabe.GRUPPE)
        entwurf = self._entwurf(fid)
        text = "\n".join(f"<b>{escape(z, False)}</b>" for z in inhalt.splitlines())
        try:
            ids = self.tg.senden(self.gruppe, f"{escape(vorspann, False)}\n\n{text}\n\n{VORSCHLAG}".strip(), knoepfe=[[
                {"text": "✓", "callback_data": f"f:{fid}"}, {"text": "✗", "callback_data": f"a:{fid}"}]])
        except TelegramFehler:  # niemand hat ihn gesehen: schließen, der nächste Versuch legt einen neuen an
            freigabe.entscheide(fid, "abgelehnt", "nicht zugestellt", basis=self.fbasis)
            raise
        self.stand_aendern(lambda s: s["entwuerfe"].update(
            {f"{self.gruppe}:{ids[-1]}": {"fid": fid, "abdruck": entwurf["fingerabdruck"]}}))
        return ids

    def knopf(self, klick: dict) -> None:
        def melden(text):
            try:
                self.tg.api("answerCallbackQuery", callback_query_id=klick["id"], text=text)
            except TelegramFehler as f:  # nur die kurze Einblendung: darf das Eintragen nicht verhindern
                self.logger.info("Einblendung: %s", f)
        m = klick.get("message") or {}
        person = self.nutzer.get((klick.get("from") or {}).get("id"))
        if person is None or (m.get("chat") or {}).get("id") != self.gruppe:
            return melden("Das dürfen nur Jan und Lia.")
        art, _, fid = str(klick.get("data") or "").partition(":")
        gezeigt = self.stand()["entwuerfe"].get(f"{self.gruppe}:{m.get('message_id')}") or {}
        entwurf = self._entwurf(fid)
        if art not in ("f", "a") or gezeigt.get("fid") != fid or entwurf is None:
            return melden(ENTSCHIEDEN)
        try:
            freigabe.entscheide(fid, "freigegeben" if art == "f" else "abgelehnt", f"von {person}", gezeigt["abdruck"], self.fbasis)
        except freigabe.FreigabeFehler as f:
            self.logger.warning("Entscheidung nicht angenommen: %s", f)
            return melden(ENTSCHIEDEN)
        melden("Wird eingetragen" if art == "f" else "Verworfen")
        if art == "a":
            return self._abschluss(m, entwurf, f"✗ Verworfen von {person}.")
        ergebnis = self.ausfuehren(fid)
        self._abschluss(m, entwurf, f"✓ {person}: {ergebnis}")
        return None

    def _abschluss(self, m: dict, entwurf: dict, zeile: str) -> None:
        """Knöpfe weg, Ergebnis unter den Vorschlag."""
        self.tg.api("editMessageText", chat_id=self.gruppe, message_id=m["message_id"], parse_mode="HTML",
                    text=f"{escape(entwurf['inhalt'], False)}\n\n{escape(zeile, False)}")

    def ausfuehren(self, fid: str) -> str:
        """Genau den freigegebenen Entwurf einmal eintragen. Klappt es nicht, kommt er als neuer Vorschlag wieder."""
        try:
            entwurf = freigabe.ausfuehrung_beginnen(fid, basis=self.fbasis)
        except freigabe.FreigabeFehler as f:
            self.logger.warning("Nicht ausgeführt: %s", f)
            return ENTSCHIEDEN
        try:
            ergebnis = self.trage(entwurf["daten"]["termine"], self.cfg)
            freigabe.ausfuehrung_abschliessen(fid, ergebnis, True, self.fbasis)
            return ergebnis
        except Exception as f:  # noqa: BLE001 - jeder Fehler wird vermerkt und gesagt
            self.logger.warning("Eintragen von %s: %s", fid, type(f).__name__)
            freigabe.ausfuehrung_abschliessen(fid, f"{type(f).__name__}: {f}", False, self.fbasis)
            grund = str(f) if isinstance(f, ks.TerminFehler) else "Der Kalender antwortet nicht."
            self.vorschlagen(entwurf["daten"]["termine"], fid, f"Das hat nicht geklappt. {grund} ✓ versucht es noch einmal.")
            return "Hat nicht geklappt, siehe neuer Vorschlag."

    def offene_ausfuehren(self) -> None:
        """Nach einem Neustart: freigegeben, aber noch nicht begonnen."""
        for e in freigabe.zur_ausfuehrung(AGENT, self.fbasis):
            if e["typ"] == "termin":
                self.tg.senden(self.gruppe, escape(self.ausfuehren(e["id"]), False))

    # ---------- Briefing ----------

    def briefing_text(self, mit_frage: bool = True) -> str:
        heute, d = self.jetzt().date(), hb.lesen(self.handbuch)
        s = briefing.sammeln(d, self.cfg, heute, self.laden, offene_entwuerfe(self.fbasis))
        frage = (fragen.naechste(d["fragen"]) or ("", ""))[1] if mit_frage else ""
        if briefing.ist_leer(s):
            return briefing.schlicht(s, frage, heute)
        leer = self.daten / "leer"
        leer.mkdir(parents=True, exist_ok=True)
        fehler = ""
        for _ in range(2):
            try:
                b, raus = briefing.pruefen(self.laufen(briefing.prompt(s, heute, fehler), [leer]), s)
            except aw.AuswertungFehler as f:
                fehler = str(f)
                continue
            except claude_lauf.LaufFehler as f:
                self.logger.warning("Briefing ohne Claude: %s", type(f).__name__)
                break
            for grund in raus:
                self.logger.info("Briefing, Zeile verworfen: %s", grund)
            return briefing.html(b, s, frage)
        return briefing.schlicht(s, frage, heute)

    def arbeiter(self) -> None:
        while True:
            try:
                if self.briefing_fuer is not None:
                    ziel, self.briefing_fuer = self.briefing_fuer, None
                    self.tg.senden(ziel, self.briefing_text(mit_frage=False))
                elif not self.arbeiten():
                    time.sleep(2)
            except Exception as f:  # noqa: BLE001 - der Arbeiter darf nie sterben
                self.logger.exception("Arbeiter: %s", type(f).__name__)
                time.sleep(10)


def main() -> int:
    cfg = config.lade_config(HIER, pflicht=("FAMILIE_BOT_TOKEN", "FAMILIE_CHAT_ID", "FAMILIE_NUTZER"))
    bot = Bot(cfg, Telegram(cfg["FAMILIE_BOT_TOKEN"]))
    ich = bot.tg.api("getMe")
    bot.logger.info("Familien-Bot @%s gestartet, %d Personen", ich["username"], len(bot.nutzer))
    try:
        bot.tg.api("setMyCommands", commands=[{"command": b, "description": t} for b, t in BEFEHLE.items()])
        bot.offene_ausfuehren()
    except TelegramFehler as f:
        bot.logger.warning("Start: %s", f)
    threading.Thread(target=bot.arbeiter, daemon=True).start()
    while True:
        try:
            updates = bot.tg.api("getUpdates", zeit_s=40, offset=bot.stand()["offset"], timeout=25,
                                 allowed_updates=["message", "callback_query"])
        except TelegramFehler as f:
            bot.logger.warning("%s", f)
            time.sleep(10)
            continue
        for u in updates:
            try:
                bot.update(u)
            except Exception as f:  # noqa: BLE001 - eine Nachricht darf die Schleife nicht beenden
                bot.logger.exception("Nachricht: %s", type(f).__name__)
            bot.stand_aendern(lambda s, u=u: s.update(offset=u["update_id"] + 1))


if __name__ == "__main__":
    sys.exit(main())
