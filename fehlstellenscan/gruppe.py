"""Gruppen-Bot „Rüdiger“ (@nichtsotiefruedigerbot) für die Telegram-Gruppe des Forschungsprojekts (Jan 19.11.2026).

Dienst fehlstellenscan-gruppe.service, läuft dauerhaft (Long-Polling der Bot-API, nur Bordmittel).
- Fragen: Claude (agentkit.claude_lauf, Nur-Lesen-Lauf außerhalb des Repos) liest die Projektunterlagen
  (siehe LESE_ORDNER), sucht im Netz und antwortet als Text. Antwortet jemand auf Rüdiger, geht die Sitzung weiter.
- Mails: Claude meldet {"mail_auftrag": ...}. Python sucht Kontext im HNEE-Postfach (agentkit.mailauftrag),
  Claude schreibt den Entwurf, Python prüft ihn (agentkit.mail.pruefen), legt ihn in Jans Freigabe und zeigt ihn
  der Gruppe wie in der Zentrale. Antworten darauf sind Änderungswünsche (alle), Freigeben/Ablehnen per Knopf
  nur Jan (GRUPPE_JAN_ID), alternativ in der Zentrale. Nach der Freigabe sendet Python genau diesen Entwurf
  einmal und sagt der Gruppe das Ergebnis.
  „Ändern“ in der Zentrale kommt als Auftrag (quelle telegram-aendern) und wird hier überarbeitet.
- Vorbereitete Entwürfe (Jan 03.12.2026): data/gruppe/mailvorlagen/<name>.txt (Kopf An:/Kopie:/Betreff:, Leerzeile,
  Text). Die offenen stehen in jedem Prompt; „schick mir den Entwurf“ -> Claude meldet {"mail_vorlage": name},
  Python legt den Wortlaut ohne Claude in die Freigabe und zeigt ihn. Nach dem Senden nach mailvorlagen/gesendet/.
- Konstruktion (Jan 01.12.2026): Claude meldet {"konstruktion_auftrag": ...}. Ein zweiter Lauf macht daraus nur
  JSON (neue Werte oder ein Bauform-Wunsch). Python prüft Schlüssel, Grenzen und Kamerasicht
  (konstruktion.aenderungen), dann im Hintergrund (eigener Faden, Speicher-Scope) Kollisionen und Durchlauf
  (konstruktion.pruefung) und erzeugt den Satz neu (konstruktion.bauen --pruefen --ohne-step). Erst dann wird
  die Version in data/konstruktion/aenderungen.json eingetragen und PDF, Kosten und Werte gehen in die Gruppe.
  Bauform-Wünsche landen in data/konstruktion/wuensche.jsonl. /zurueck (nur Jan): vorige Version.
- Unbekannte Chats und Personen bekommen keine Antwort; ihre IDs stehen im Log und in data/gruppe/unbekannt.jsonl.
  Spricht jemand Rüdiger in der Projektgruppe an, der noch nicht eingetragen ist, bekommt Jan eine Meldung mit
  „Freischalten“ (einmal je Person). Sein Klick kommt als Auftrag zurück; freigeschaltet steht in
  data/gruppe/stand.json (freigeschaltet), zusätzlich zu GRUPPE_NUTZER_IDS.

Zugangsdaten in fehlstellenscan/.env: GRUPPE_BOT_TOKEN, GRUPPE_CHAT_ID, GRUPPE_NUTZER_IDS, GRUPPE_JAN_ID, HNEE_NUTZER,
HNEE_KENNWORT, IMAP_HOST, IMAP_PORT, MAIL_ABSENDER, MAIL_NAME.
"""

import imaplib
import json
import queue
import shutil
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import date, datetime
from pathlib import Path

from agentkit import auftraege, claude_lauf, config, freigabe, imap, log, mail, mailauftrag, meldungen

import gruppe_logik as gl
from konstruktion import aenderungen as ae
from konstruktion import hintergrund

AGENT = "fehlstellenscan"
HIER = Path(__file__).resolve().parent
WURZEL = HIER.parent
DATEN = HIER / "data" / "gruppe"
SPIEGEL = DATEN / "spiegel"            # Kopien von STATUS.md und Code, vor jedem Lauf neu (Code liegt sonst offen)
DATEIEN = DATEN / "dateien"            # Fotos und Dateien aus der Gruppe
STAND = DATEN / "stand.json"
VERLAUF = DATEN / "verlauf.jsonl"
UNBEKANNT = DATEN / "unbekannt.jsonl"
VORLAGEN = DATEN / "mailvorlagen"      # vorbereitete Mail-Entwürfe <name>.txt, nach dem Senden in gesendet/
GESENDET_ORDNER = "Gesendete Elemente"
KONSTRUKTION = HIER / "data" / "konstruktion"  # aenderungen.json, wuensche.jsonl, versionen/<Index>/
KONSTRUKTION_DOCS = HIER / "docs" / "konstruktion"  # Satz des Code-Stands (Index ae.CODE_INDEX)

LESE_ORDNER = gl.lese_ordner_karte(HIER, WURZEL)
SPIEGEL_DATEIEN = ("STATUS.md", "agent.py", "datensatz.py", "auswertung.py", "gruppe_logik.py", "requirements.txt")
POSTFACH = mailauftrag.Postfach(
    agent="Assistent der Projektgruppe Fehlstellen an Holz",
    beschreibung="Jans Hochschulpostfach an der HNE Eberswalde (Outlook): Prof. Böhme, Projektpartner, Hochschule",
    eingang=("INBOX", "Archive"), gesendet=GESENDET_ORDNER, max_tage_zurueck=1100, unterschrift=None)

cfg = config.lade_config(HIER, pflicht=("GRUPPE_BOT_TOKEN",))
logger = log.hole_logger(HIER, "gruppe")
API = f"https://api.telegram.org/bot{cfg['GRUPPE_BOT_TOKEN']}/"
DATEI_API = f"https://api.telegram.org/file/bot{cfg['GRUPPE_BOT_TOKEN']}/"
JAN_ID = int(cfg["GRUPPE_JAN_ID"]) if (cfg.get("GRUPPE_JAN_ID") or "").strip() else None  # nur er gibt frei
_schloss = threading.Lock()  # Stand und Verlauf: Poll-Schleife und Arbeiter schreiben beide


# ---------- Telegram ----------

class TelegramFehler(Exception):
    pass


def api(methode: str, zeit_s: float = 30, **werte):
    daten = json.dumps({k: v for k, v in werte.items() if v is not None}).encode()
    anfrage = urllib.request.Request(API + methode, data=daten, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(anfrage, timeout=zeit_s) as r:
            antwort = json.load(r)
    except urllib.error.HTTPError as f:
        try:
            text = json.load(f).get("description", "")
        except (ValueError, OSError):
            text = ""
        raise TelegramFehler(f"{methode}: HTTP {f.code} {text}") from None
    except (OSError, ValueError) as f:
        raise TelegramFehler(f"{methode}: {type(f).__name__}") from None
    if not antwort.get("ok"):
        raise TelegramFehler(f"{methode}: {antwort.get('description')}")
    return antwort["result"]


def senden(chat_id: int, text: str, antwort_auf: int | None = None) -> list[int]:
    """Klartext senden (geteilt, falls zu lang). Gibt die message_ids zurück."""
    ids = []
    for i, stueck in enumerate(gl.teilen(text)):
        m = api("sendMessage", chat_id=chat_id, text=stueck, link_preview_options={"is_disabled": True},
                reply_parameters={"message_id": antwort_auf, "allow_sending_without_reply": True}
                if antwort_auf and i == 0 else None)
        ids.append(m["message_id"])
    return ids


def antwort_senden(chat_id: int, text: str, antwort_auf: int | None = None) -> list[int]:
    """Claudes Antwort formatiert senden; lehnt Telegram das HTML ab, als Klartext ohne Markdown."""
    try:
        return senden_html(chat_id, gl.als_html(text), antwort_auf)
    except TelegramFehler as f:
        logger.warning("HTML abgelehnt, sende Klartext: %s", f)
        return senden(chat_id, gl.ohne_markdown(text), antwort_auf)


def senden_html(chat_id: int, teile: list[str], antwort_auf: int | None = None,
                knoepfe: dict | None = None) -> list[int]:
    """HTML-Teile senden (wie die Zentrale), Knöpfe unter dem letzten Teil. Gibt die message_ids zurück."""
    ids = []
    for i, stueck in enumerate(teile):
        m = api("sendMessage", chat_id=chat_id, text=stueck, parse_mode="HTML",
                link_preview_options={"is_disabled": True},
                reply_parameters={"message_id": antwort_auf, "allow_sending_without_reply": True}
                if antwort_auf and i == 0 else None,
                reply_markup=knoepfe if i == len(teile) - 1 else None)
        ids.append(m["message_id"])
    return ids


def dokument_senden(chat_id: int, pfad: Path, name: str | None = None, antwort_auf: int | None = None) -> int:
    """Datei per sendDocument (multipart), Rückgabe message_id."""
    grenze = uuid.uuid4().hex
    felder = {"chat_id": str(chat_id)}
    if antwort_auf:
        felder["reply_parameters"] = json.dumps({"message_id": antwort_auf, "allow_sending_without_reply": True})
    teile = [f"--{grenze}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode()
             for k, v in felder.items()]
    teile.append((f"--{grenze}\r\nContent-Disposition: form-data; name=\"document\"; "
                  f"filename=\"{name or pfad.name}\"\r\nContent-Type: application/octet-stream\r\n\r\n").encode()
                 + pfad.read_bytes() + b"\r\n")
    teile.append(f"--{grenze}--\r\n".encode())
    anfrage = urllib.request.Request(API + "sendDocument", data=b"".join(teile),
                                     headers={"Content-Type": f"multipart/form-data; boundary={grenze}"})
    try:
        with urllib.request.urlopen(anfrage, timeout=120) as r:
            antwort = json.load(r)
    except (OSError, ValueError) as f:
        raise TelegramFehler(f"sendDocument: {type(f).__name__} {f}") from None
    if not antwort.get("ok"):
        raise TelegramFehler(f"sendDocument: {antwort.get('description')}")
    return antwort["result"]["message_id"]


def datei_laden(d: dict, ziel: Path) -> Path | None:
    if d.get("groesse", 0) > gl.MAX_DATEI_BYTES:
        logger.info("Datei %s zu groß (%s Byte)", d["name"], d["groesse"])
        return None
    info = api("getFile", file_id=d["file_id"])
    ziel.mkdir(parents=True, exist_ok=True)
    pfad = ziel / d["name"]
    with urllib.request.urlopen(DATEI_API + urllib.parse.quote(info["file_path"]), timeout=60) as r, \
            open(pfad, "wb") as f:
        shutil.copyfileobj(r, f)
    return pfad


class Tippen:
    """„schreibt …“ in der Gruppe, solange Claude arbeitet (Telegram zeigt es je Aufruf etwa 5 s)."""

    def __init__(self, chat_id: int):
        self.chat_id, self.stopp = chat_id, threading.Event()

    def __enter__(self):
        def schleife():
            while not self.stopp.is_set():
                try:
                    api("sendChatAction", zeit_s=10, chat_id=self.chat_id, action="typing")
                except TelegramFehler:
                    pass
                self.stopp.wait(4.5)
        threading.Thread(target=schleife, daemon=True).start()
        return self

    def __exit__(self, *_):
        self.stopp.set()


# ---------- Stand und Verlauf ----------

def stand_lesen() -> dict:
    try:
        s = json.loads(STAND.read_text())
    except (OSError, ValueError):
        s = {}
    for k, v in (("offset", 0), ("sitzungen", {}), ("mails", {}), ("gemeldet", []), ("zeiten", {}),
                 ("angefragt", {}), ("freigeschaltet", {}), ("entwuerfe", {})):
        s.setdefault(k, v)
    return s


def stand_schreiben(s: dict) -> None:
    DATEN.mkdir(parents=True, exist_ok=True)
    s["sitzungen"] = dict(list(s["sitzungen"].items())[-500:])
    neu = STAND.with_suffix(".neu")
    neu.write_text(json.dumps(s, ensure_ascii=False, indent=1))
    neu.replace(STAND)


def verlauf_lesen() -> list[dict]:
    try:
        zeilen = VERLAUF.read_text().splitlines()[-gl.MAX_VERLAUF:]
    except OSError:
        return []
    return [json.loads(z) for z in zeilen if z.strip()]


def verlauf_merken(name: str, frage: str, antwort: str) -> None:
    DATEN.mkdir(parents=True, exist_ok=True)
    with open(VERLAUF, "a") as f:
        f.write(json.dumps({"zeit": datetime.now().isoformat(timespec="seconds"), "name": name, "frage": frage,
                            "antwort": antwort}, ensure_ascii=False) + "\n")


def spiegel_auffrischen() -> None:
    SPIEGEL.mkdir(parents=True, exist_ok=True)
    for name in SPIEGEL_DATEIEN:
        if (HIER / name).is_file():
            shutil.copyfile(HIER / name, SPIEGEL / name)


# ---------- Claude ----------

def lese_ordner() -> list[Path]:
    return [p for p in LESE_ORDNER if p.is_dir()]


def laufen(prompt: str, art: str = "anspruchsvoll", werkzeuge=None, suchen: bool = True,
           sitzung: str | None = None) -> claude_lauf.Ergebnis:
    """claude -p nur lesend, außerhalb des Repos (keine CLAUDE.md), mit Wiederholung, falls der Agent belegt ist."""
    for _ in range(20):
        try:
            return claude_lauf.laufen(AGENT, HIER, prompt, art=art, lese_ordner=lese_ordner(), suchen=suchen,
                                      werkzeuge=werkzeuge, ohne_projekt=True, sitzung_fortsetzen=sitzung)
        except claude_lauf.LaeuftSchon:
            time.sleep(15)
    raise claude_lauf.LaeuftSchon("fehlstellenscan blieb belegt")


def frage_bearbeiten(a: gl.Anfrage) -> None:
    spiegel_auffrischen()
    pfade = []
    for d in a.dateien:
        try:
            if p := datei_laden(d, DATEIEN / str(a.nachricht_id)):
                pfade.append(str(p))
        except (TelegramFehler, OSError) as f:
            logger.warning("Datei %s nicht geladen: %s", d["name"], f)
    verlauf = verlauf_lesen()
    with _schloss:
        sitzung = stand_lesen()["sitzungen"].get(str(a.antwort_auf)) if a.antwort_auf else None
    teil = gl.prompt_frage(a, [] if sitzung else verlauf, pfade, datetime.now(), gl.vorlagen_text(vorlagen_lesen()))
    rolle = gl.ROLLE.format(ordner=gl.ordner_text({str(p): w for p, w in LESE_ORDNER.items() if p.is_dir()}))
    prompt = teil if sitzung else rolle + "\n\n" + teil
    with Tippen(a.chat_id):
        e = laufen(prompt, sitzung=sitzung)
        if not e.ok:
            raise claude_lauf.LaufFehler(f"Lauf nicht ok: {e.text[:300]}")
        if wunsch := gl.mailauftrag_aus(e.text):
            eingereicht, ergebnis = mail_beginnen(a, wunsch, verlauf)
        elif vname := gl.vorlagenauftrag_aus(e.text):
            eingereicht, ergebnis = vorlage_beginnen(a, vname)
        elif kwunsch := gl.konstruktionsauftrag_aus(e.text):
            eingereicht, ergebnis = False, konstruktion_beginnen(a.name, a.chat_id, a.nachricht_id, kwunsch,
                                                                 verlauf + [{"name": a.name, "frage": a.text}])
        else:
            eingereicht, ergebnis = False, e.text
    if eingereicht:  # Antworten auf den Entwurf sind Änderungswünsche, keine Fortsetzung der Sitzung
        antwort, ids = entwurf_zeigen(ergebnis, a.chat_id, a.nachricht_id), []
    else:
        antwort, ids = gl.ohne_markdown(ergebnis), antwort_senden(a.chat_id, ergebnis, a.nachricht_id)
    with _schloss:
        s = stand_lesen()
        for i in ids:
            if e.sitzung:
                s["sitzungen"][str(i)] = e.sitzung
        stand_schreiben(s)
    verlauf_merken(a.name, a.text, antwort)
    logger.info("Antwort an %s (%d Zeichen, %d Schritte, %.2f USD)", a.name, len(antwort), e.schritte, e.usd)


# ---------- Mails ----------

def postfach_suchen(ordner: str, **kriterien) -> list[dict]:
    return imap.suchen(cfg["IMAP_HOST"], int(cfg.get("IMAP_PORT") or 993), cfg["HNEE_NUTZER"], cfg["HNEE_KENNWORT"],
                       ordner, **kriterien)


def mail_senden(daten: dict) -> str:
    vorgaben = {"MAIL_NUTZER": cfg.get("HNEE_NUTZER"), "MAIL_KENNWORT": cfg.get("HNEE_KENNWORT"),
                "GESENDET_ORDNER": GESENDET_ORDNER}
    return mail.senden({**vorgaben, **{k: v for k, v in cfg.items() if v}}, daten)


def entwurf_einreichen(antwort: str, kontext: dict, herkunft: dict,
                       vorgaenger: dict | None = None) -> tuple[bool, dict | str]:
    """Claudes Antwort lesen: Entwurf in die Freigabe (True, Entwurf) oder Rückfrage (False, Text)."""
    art, roh, original = mailauftrag.antwort_lesen(antwort, kontext)
    if art == "rueckfrage":
        return False, f"Für die Mail fehlt mir noch etwas: {roh}"
    daten = mail.pruefen(roh, original)
    if vorgaenger and not original:
        for feld in ("in_reply_to", "references", "antwort_auf", "antwort_auf_von", "antwort_auf_datum"):
            if vorgaenger["daten"].get(feld):
                daten[feld] = vorgaenger["daten"][feld]
    inhalt = mail.anzeige(daten) + f"\n\n(Gewünscht von {herkunft['name']} in der Projektgruppe)"
    fid = freigabe.neuer_entwurf(AGENT, gl.entwurf_titel(daten, herkunft["name"]), inhalt, typ="mail", daten=daten,
                                 vorgaenger=vorgaenger and vorgaenger["id"],
                                 anzeige=freigabe.GRUPPE)  # nur in der Gruppe, nicht in der Zentrale (Jan 19.11.)
    (DATEN / "mails").mkdir(parents=True, exist_ok=True)
    (DATEN / "mails" / f"{fid}.json").write_text(json.dumps({**herkunft, "kontext": kontext}, ensure_ascii=False))
    with _schloss:
        s = stand_lesen()
        s["mails"][fid] = herkunft
        stand_schreiben(s)
    logger.info("Mail-Entwurf %s für %s in der Freigabe", fid, herkunft["name"])
    return True, next(e for e in freigabe.offene(AGENT) if e["id"] == fid)


def entwurf_zeigen(entwurf: dict, chat_id: int, antwort_auf: int | None) -> str:
    """Entwurf wie in der Zentrale in die Gruppe, mit Freigeben/Ablehnen (wirkt nur für Jan). Merkt sich die
    Nachrichten (Antworten darauf sind Änderungswünsche) und den Fingerabdruck dessen, was die Gruppe sieht."""
    ids = senden_html(chat_id, gl.entwurf_fuer_gruppe(entwurf), antwort_auf, gl.entwurf_knoepfe(entwurf["id"]))
    with _schloss:
        s = stand_lesen()
        s["entwuerfe"][entwurf["id"]] = {"chat_id": chat_id, "nachrichten": ids, "fp": entwurf["fingerabdruck"]}
        s["entwuerfe"] = dict(list(s["entwuerfe"].items())[-200:])
        stand_schreiben(s)
    return mail.anzeige(entwurf["daten"])


def knoepfe_weg(fid: str) -> None:
    with _schloss:
        info = stand_lesen()["entwuerfe"].get(fid)
    if not info:
        return
    try:
        api("editMessageReplyMarkup", chat_id=info["chat_id"], message_id=info["nachrichten"][-1],
            reply_markup={"inline_keyboard": []})
    except TelegramFehler as f:
        logger.info("Knöpfe von %s nicht entfernt: %s", fid, f)


def mail_beginnen(a: gl.Anfrage, wunsch: str, verlauf: list[dict]) -> tuple[bool, dict | str]:
    text = gl.mail_text(wunsch, a.name, verlauf + [{"name": a.name, "frage": a.text}])
    heute = date.today()
    e = laufen(mailauftrag.prompt_suche(text, heute, POSTFACH), art="routine", werkzeuge=[], suchen=False)
    suche = mailauftrag.suche_lesen(e.text, POSTFACH)
    kontext = mailauftrag.kontext_sammeln(suche, postfach_suchen, None, heute, POSTFACH)
    e = laufen(mailauftrag.prompt_entwurf(text, kontext, heute, POSTFACH), werkzeuge=[], suchen=False)
    herkunft = {"chat_id": a.chat_id, "nachricht_id": a.nachricht_id, "name": a.name, "text": text}
    return entwurf_einreichen(e.text, kontext, herkunft)


def vorlagen_lesen() -> dict[str, dict]:
    """Offene vorbereitete Entwürfe {name: Entwurf}. Kaputte stehen im Log und fehlen in der Liste."""
    vorlagen = {}
    for pfad in sorted(VORLAGEN.glob("*.txt")):
        if not gl.VORLAGE_NAME.fullmatch(pfad.stem):
            logger.warning("Vorlage %s: Name nur aus Buchstaben, Ziffern, - und _", pfad.name)
            continue
        try:
            vorlagen[pfad.stem] = gl.vorlage_lesen(pfad.read_text())
        except (gl.LogikFehler, OSError, UnicodeDecodeError) as f:
            logger.warning("Vorlage %s: %s", pfad.name, f)
    return vorlagen


def vorlage_beginnen(a: gl.Anfrage, name: str) -> tuple[bool, dict | str]:
    """Vorbereiteten Entwurf wörtlich in die Freigabe, ohne Claude. Änderungswünsche laufen danach wie sonst."""
    entwurf = vorlagen_lesen().get(name)
    if entwurf is None:
        return False, f"Den vorbereiteten Entwurf „{name}“ finde ich nicht."
    kontext = {"suche": {"personen": [], "stichworte": [], "tage_zurueck": 0, "kalender_tage": 0},
               "mails": [], "stil": [], "termine": []}
    herkunft = {"chat_id": a.chat_id, "nachricht_id": a.nachricht_id, "name": a.name, "vorlage": name,
                "text": f"Vorbereiteter Entwurf „{name}“, Wortlaut unverändert lassen, außer jemand wünscht "
                        f"ausdrücklich eine Änderung."}
    logger.info("Vorlage %s für %s", name, a.name)
    try:
        return entwurf_einreichen(json.dumps({"entwurf": entwurf}, ensure_ascii=False), kontext, herkunft)
    except mail.MailFehler as f:
        logger.warning("Vorlage %s: %s", name, f)
        return False, f"Der vorbereitete Entwurf „{name}“ ist fehlerhaft ({f}), Jan muss ihn korrigieren."


def vorlage_ablegen(name: str) -> None:
    """Nach dem Senden: Vorlage nach gesendet/, damit sie nicht mehr angeboten wird."""
    pfad = VORLAGEN / f"{name}.txt"
    if not pfad.exists():
        return
    ziel = VORLAGEN / "gesendet"
    ziel.mkdir(exist_ok=True)
    pfad.rename(ziel / f"{datetime.now():%Y%m%d-%H%M%S}-{pfad.name}")
    logger.info("Vorlage %s gesendet und abgelegt", name)


def ueberarbeiten(kommentar: str, alt: dict) -> tuple[bool, dict | str, dict]:
    """Neuer Entwurf aus dem alten und dem Änderungswunsch: (eingereicht, Entwurf oder Rückfrage, herkunft)."""
    gespeichert = json.loads((DATEN / "mails" / f"{alt['id']}.json").read_text())
    herkunft = {k: gespeichert[k] for k in ("chat_id", "nachricht_id", "name", "text", "vorlage") if k in gespeichert}
    kontext = nachsuchen(kommentar, alt["daten"], gespeichert["kontext"])
    prompt = mailauftrag.prompt_aendern(kommentar, alt["daten"], herkunft["text"], kontext, date.today(), POSTFACH)
    e = laufen(prompt, werkzeuge=[], suchen=False)
    eingereicht, ergebnis = entwurf_einreichen(e.text, kontext, herkunft, vorgaenger=alt)
    if not eingereicht:  # Rückfrage: der alte ist schon „aendern“, also unverändert neu vorlegen (Fall 03.12.2026)
        rueckfrage = ergebnis
        ergebnis = wiedervorlegen(alt, kontext, herkunft)
        ergebnis["rueckfrage"] = rueckfrage
    return True, ergebnis, herkunft


def wiedervorlegen(alt: dict, kontext: dict, herkunft: dict) -> dict:
    """Den alten Entwurf unverändert als neuen in die Freigabe, damit man weiter darauf antworten kann."""
    roh = {k: alt["daten"].get(k) for k in ("an", "cc", "betreff", "text")}
    roh["begruendung"] = "Unverändert wieder vorgelegt, Rückfrage steht darüber."
    _, neu = entwurf_einreichen(json.dumps({"entwurf": roh}, ensure_ascii=False), kontext, herkunft, vorgaenger=alt)
    return neu


def nachsuchen(kommentar: str, daten: dict, kontext: dict) -> dict:
    """Vor jeder Änderung neu im Postfach suchen, was der Wunsch neu nennt (z. B. eine Person für die Kopie).
    Findet die Suche nichts oder geht sie schief, bleibt der alte Kontext (steht im Log)."""
    heute = date.today()
    try:
        e = laufen(mailauftrag.prompt_suche(gl.nachsuche_text(kommentar, daten), heute, POSTFACH),
                   art="routine", werkzeuge=[], suchen=False)
        suche = mailauftrag.suche_lesen(e.text, POSTFACH)
    except mailauftrag.AuftragFehler as f:
        logger.info("Nachsuche: nichts zu suchen (%s)", f)
        return kontext
    try:
        neu = mailauftrag.kontext_sammeln(suche, postfach_suchen, None, heute, POSTFACH)
    except (OSError, imaplib.IMAP4.error) as f:
        logger.warning("Nachsuche im Postfach fehlgeschlagen: %s", f)
        return kontext
    ergaenzt = gl.kontext_ergaenzen(kontext, neu)
    logger.info("Nachsuche %s: %d Mails dazu", suche["personen"] + suche["stichworte"],
                len(ergaenzt["mails"]) - len(kontext.get("mails", [])))
    return ergaenzt


def aenderung_bearbeiten(auftrag: dict, alt: dict) -> None:
    """„Ändern“ aus Jans Zentrale (Auftrag quelle telegram-aendern)."""
    try:
        eingereicht, ergebnis, herkunft = ueberarbeiten(auftrag["text"], alt)
        try:
            if eingereicht:
                if ergebnis.get("rueckfrage"):
                    senden(herkunft["chat_id"], ergebnis["rueckfrage"], herkunft["nachricht_id"])
                entwurf_zeigen(ergebnis, herkunft["chat_id"], herkunft["nachricht_id"])
            else:
                senden(herkunft["chat_id"], ergebnis, herkunft["nachricht_id"])
        except TelegramFehler as f:
            logger.warning("Überarbeitung %s nicht in der Gruppe: %s", auftrag["id"], f)
        auftraege.abschliessen(auftrag["id"], "Neuer Entwurf liegt in der Freigabe." if eingereicht else ergebnis)
    except (claude_lauf.LaufFehler, mailauftrag.AuftragFehler, mail.MailFehler) as f:
        logger.error("Änderung %s: %s", auftrag["id"], f)
        auftraege.abschliessen(auftrag["id"], f"Überarbeitung ging nicht: {f}", status="fehlgeschlagen")


def gruppe_aendern(a: gl.Anfrage, fid: str) -> None:
    """Jemand aus der Gruppe antwortet auf einen Entwurf: der alte ist erledigt (aendern), ein neuer kommt."""
    kommentar = gl.aenderung_kommentar(a.name, a.text)
    try:
        alt = freigabe.entscheide(fid, "aendern", kommentar)
    except freigabe.FreigabeFehler as f:
        logger.info("Änderung an %s von %s: %s", fid, a.name, f)
        senden(a.chat_id, gl.SCHON_ENTSCHIEDEN, a.nachricht_id)
        return
    with _schloss:
        s = stand_lesen()
        s["gemeldet"].append(fid)  # die Gruppe weiß es schon, kein „Jan lässt überarbeiten“
        stand_schreiben(s)
    knoepfe_weg(fid)
    logger.info("Änderung an %s von %s", fid, a.name)
    with Tippen(a.chat_id):
        eingereicht, ergebnis, _ = ueberarbeiten(kommentar, alt)
    if eingereicht:
        if frage := ergebnis.get("rueckfrage"):
            senden(a.chat_id, frage, a.nachricht_id)
        antwort = entwurf_zeigen(ergebnis, a.chat_id, a.nachricht_id)
        if frage:
            antwort = f"{frage}\n\n{antwort}"
    else:
        antwort = ergebnis
        senden(a.chat_id, ergebnis, a.nachricht_id)
    verlauf_merken(a.name, a.text, antwort)


def knopf_bearbeiten(klick: dict, zugang: gl.Zugang) -> bool:
    """Freigeben/Ablehnen unter einem Entwurf in der Gruppe. Nur Jans Klick zählt; freigegeben wird genau das, was
    die Gruppe gesehen hat (Fingerabdruck). True: freigegeben, gleich ausführen."""
    gelesen = gl.knopf_lesen(klick.get("data") or "")
    if not gelesen or not gl.freigabe_erlaubt(klick, zugang, JAN_ID):
        api("answerCallbackQuery", callback_query_id=klick["id"], text=gl.NUR_JAN)
        logger.info("Knopf von %s abgewiesen", (klick.get("from") or {}).get("id"))
        return False
    status, fid = gelesen
    with _schloss:
        info = stand_lesen()["entwuerfe"].get(fid)
    try:
        if not info:
            raise freigabe.FreigabeFehler(f"{fid} kenne ich nicht")
        freigabe.entscheide(fid, status, gesehen=info["fp"] if status == "freigegeben" else None)
    except freigabe.FreigabeFehler as f:
        logger.warning("Knopf %s für %s: %s", status, fid, f)
        api("answerCallbackQuery", callback_query_id=klick["id"], text=gl.SCHON_ENTSCHIEDEN)
        knoepfe_weg(fid)
        return False
    logger.info("Entwurf %s in der Gruppe: %s (Jan)", fid, status)
    api("answerCallbackQuery", callback_query_id=klick["id"],
        text="Freigegeben, geht gleich raus." if status == "freigegeben" else "Abgelehnt.")
    knoepfe_weg(fid)
    return status == "freigegeben"


def freigaben_pruefen(q: "queue.Queue", eingereiht: set) -> None:
    """Freigegebene Gruppen-Mails senden, Ergebnisse der Gruppe melden, Änderungswünsche einreihen (der Arbeiter
    überarbeitet sie, damit die Poll-Schleife nicht wartet)."""
    with _schloss:
        s = stand_lesen()
    for e in freigabe.zur_ausfuehrung(AGENT):
        if e["id"] not in s["mails"]:
            continue  # nicht aus der Gruppe (z. B. agent.py): nicht unsere Sache
        try:
            e = freigabe.ausfuehrung_beginnen(e["id"])
        except freigabe.FreigabeFehler as f:
            logger.error("Ausführung %s: %s", e["id"], f)
            continue
        try:
            ergebnis, ok = mail_senden(e["daten"]), True
        except (mail.MailFehler, OSError) as f:
            ergebnis, ok = f"Senden fehlgeschlagen: {f}", False
        freigabe.ausfuehrung_abschliessen(e["id"], ergebnis, ok)
        logger.info("Mail %s: %s", e["id"], ergebnis)
        if ok and (vname := s["mails"][e["id"]].get("vorlage")):
            vorlage_ablegen(vname)
    for e in freigabe.erledigte(AGENT):
        herkunft = s["mails"].get(e["id"])
        if not herkunft or e["id"] in s["gemeldet"] or not (text := gl.ergebnis_text(e)):
            continue
        try:
            senden(herkunft["chat_id"], text, herkunft["nachricht_id"])
        except TelegramFehler as f:
            logger.warning("Ergebnis %s nicht gemeldet: %s", e["id"], f)
            continue
        knoepfe_weg(e["id"])
        with _schloss:
            s2 = stand_lesen()
            s2["gemeldet"].append(e["id"])
            stand_schreiben(s2)
    meldung_zu = {v["meldung"]: uid for uid, v in s["angefragt"].items()}
    for a in auftraege.neue(AGENT):
        if a.get("meldung") in meldung_zu:
            freischalten_bearbeiten(a, meldung_zu[a["meldung"]])
            continue
        if a.get("quelle") == "telegram-aendern" and a.get("bezug") in s["mails"] and a["id"] not in eingereiht:
            alt = next((e for e in freigabe.erledigte(AGENT) if e["id"] == a["bezug"]), None)
            if alt:
                eingereiht.add(a["id"])
                q.put(("aendern", a, alt))


# ---------- Konstruktion ----------

_bau_q: "queue.Queue" = queue.Queue()  # eigener Faden: ein Neubau dauert Minuten, Fragen laufen weiter


def konstruktion_beginnen(name: str, chat_id: int, nachricht_id: int, wunsch: str, verlauf: list[dict],
                          ordner: Path = KONSTRUKTION, bau_q: "queue.Queue | None" = None) -> str:
    """Wunsch -> Claude (nur JSON) -> Prüfung ohne Modell. Bestanden: Bauauftrag in die Warteschlange.
    Gibt den Text für die Gruppe zurück."""
    daten = ae.lesen(ordner / "aenderungen.json")
    akt = ae.aktuell(daten)
    e = laufen(gl.prompt_konstruktion(wunsch, name, ae.werte_tabelle(akt["werte"]), akt["index"], verlauf),
               art="anspruchsvoll", werkzeuge=[], suchen=False)
    if not e.ok:
        raise claude_lauf.LaufFehler(f"Lauf nicht ok: {e.text[:300]}")
    try:
        art, inhalt = gl.konstruktion_lesen(e.text)
    except gl.LogikFehler as f:
        logger.warning("Konstruktion: Antwort unbrauchbar (%s): %s", f, e.text[:300])
        return "Daraus konnte ich keine Änderung machen. Beschreib bitte genauer, was anders werden soll."
    if art == "rueckfrage":
        return inhalt
    if art == "senden":
        (bau_q or _bau_q).put({"art": "senden", "von": name, "chat_id": chat_id, "nachricht_id": nachricht_id})
        logger.info("Konstruktion: %s will den Stand %s sehen", name, akt["index"])
        return f"Mach ich, Index {akt['index']} kommt gleich."
    if art == "wunsch":
        ordner.mkdir(parents=True, exist_ok=True)
        with open(ordner / "wuensche.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps({"zeit": datetime.now().isoformat(timespec="seconds"), "von": name,
                                "index": akt["index"], "anfrage": wunsch, **inhalt}, ensure_ascii=False) + "\n")
        logger.info("Konstruktion: Wunsch von %s notiert", name)
        return gl.wunsch_text(inhalt["wunsch"])
    werte = inhalt["werte"]
    if probleme := ae.pruefen(werte, akt["werte"]):
        logger.info("Konstruktion von %s abgewiesen: %s", name, probleme)
        return gl.pruef_fehler_text(probleme)
    liste = ae.geaendert(akt["werte"], {**akt["werte"], **ae.bereinigt(werte)})
    if not liste:
        return f"Das ist schon so (Index {akt['index']}), da ändert sich nichts."
    (bau_q or _bau_q).put({"art": "aendern", "werte": werte, "begruendung": inhalt["begruendung"], "von": name,
                           "chat_id": chat_id, "nachricht_id": nachricht_id})
    logger.info("Konstruktion: Bauauftrag von %s (%d Werte)", name, len(liste))
    return gl.bau_start_text(ae.aenderungen_text(liste), inhalt["begruendung"])


def _summen(ordner: Path) -> dict | None:
    try:
        return json.loads((ordner / "listen" / "summen.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _satz(ordner: Path, index: str) -> list[tuple[Path, str]]:
    return gl.satz_dateien(ordner, index)


def satz_ordner(index: str, ordner: Path = KONSTRUKTION, docs: Path = KONSTRUKTION_DOCS) -> Path:
    """Ordner mit Zeichnungssatz und Listen eines Index: versionen/<Index>, beim Code-Stand docs/konstruktion."""
    eigen = ordner / "versionen" / index
    return eigen if (eigen / "zeichnungssatz-scanner.pdf").is_file() or index != ae.CODE_INDEX else docs


def bau_ausfuehren(auftrag: dict, ordner: Path = KONSTRUKTION,
                   docs: Path = KONSTRUKTION_DOCS) -> tuple[str, list[tuple[Path, str]]]:
    """Einen Bauauftrag ausführen: ("aendern") prüfen, bauen, Version eintragen; ("zurueck") vorige Version;
    ("senden") aktuellen Satz ohne Änderung. Gibt (Text, Dateien als (Pfad, Name)) für die Gruppe zurück."""
    pfad = ordner / "aenderungen.json"
    versionen = ordner / "versionen"
    daten = ae.lesen(pfad)
    akt = ae.aktuell(daten)
    if auftrag["art"] == "senden":
        satz = satz_ordner(akt["index"], ordner, docs)
        if not (satz / "zeichnungssatz-scanner.pdf").is_file():
            logger.error("Konstruktion: kein Satz für Index %s in %s", akt["index"], satz)
            return gl.FEHLER, []
        dateien = _satz(satz, akt["index"])
        if satz == docs and (docs / "README.md").is_file():
            dateien.insert(2, (docs / "README.md", f"scanner-erlaeuterung-{akt['index']}.md"))
        return gl.stand_text(akt["index"], gl.kosten_text(_summen(satz) or {}, None)), dateien
    if auftrag["art"] == "zurueck":
        try:
            daten_neu, ziel = ae.zurueck(daten)
        except ae.KeineVorige as f:
            return str(f), []
        satz = versionen / ziel["index"]
        if not (satz / "zeichnungssatz-scanner.pdf").is_file():
            code, aus = hintergrund.bauen(ziel, satz, pruefen=False)
            if code != 0:
                logger.error("Konstruktion: Neubau %s fehlgeschlagen (%s): %s", ziel["index"], code, aus)
                return gl.FEHLER, []
        ae.schreiben(pfad, daten_neu)
        logger.info("Konstruktion: zurück von %s auf %s", akt["index"], ziel["index"])
        text = gl.zurueck_text(ziel["index"], ae.aenderungen_text(ae.geaendert(akt["werte"], ziel["werte"])))
        return text + "\n\n" + gl.kosten_text(_summen(satz) or {}, _summen(versionen / akt["index"])), \
            _satz(satz, ziel["index"])
    werte = auftrag["werte"]
    if probleme := ae.pruefen(werte, akt["werte"]):  # die Basis kann sich seit dem Einreihen geändert haben
        return gl.pruef_fehler_text(probleme), []
    _, neu = ae.neue_version(daten, werte, auftrag["von"], auftrag["begruendung"],
                             datetime.now().isoformat(timespec="seconds"))
    bau = versionen / f".bau-{neu['index']}"
    shutil.rmtree(bau, ignore_errors=True)
    code, aus = hintergrund.bauen(neu, bau, pruefen=True)
    if code == 3:
        try:
            probleme = json.loads((bau / "pruefung.json").read_text(encoding="utf-8"))["probleme"]
        except (OSError, ValueError, KeyError):
            probleme = [aus.strip().splitlines()[-1] if aus.strip() else "unbekannt"]
        shutil.rmtree(bau, ignore_errors=True)
        logger.info("Konstruktion %s fällt durch: %s", neu["index"], probleme)
        return gl.pruef_fehler_text(probleme, vor_dem_bau=False), []
    if code != 0:
        logger.error("Konstruktion: Bau %s fehlgeschlagen (%s): %s", neu["index"], code, aus)
        shutil.rmtree(bau, ignore_errors=True)
        return gl.FEHLER, []
    satz = versionen / neu["index"]
    shutil.rmtree(satz, ignore_errors=True)
    bau.rename(satz)
    daten = ae.lesen(pfad)  # frisch lesen, dann eintragen (nur dieser Faden schreibt)
    daten, neu = ae.neue_version(daten, werte, auftrag["von"], auftrag["begruendung"], neu["zeit"])
    ae.schreiben(pfad, daten)
    logger.info("Konstruktion: Index %s eingetragen (%s)", neu["index"], auftrag["von"])
    liste = ae.aenderungen_text(ae.geaendert(akt["werte"], neu["werte"]))
    kosten = gl.kosten_text(_summen(satz) or {}, _summen(versionen / akt["index"]))
    return gl.bau_ok_text(neu["index"], liste, kosten, auftrag["von"]), _satz(satz, neu["index"])


def bau_arbeiter() -> None:
    while True:
        auftrag = _bau_q.get()
        try:
            text, dateien = bau_ausfuehren(auftrag)
        except Exception as f:  # noqa: BLE001 – ein Bau darf den Bot nicht beenden; Jan sieht es im Log
            logger.exception("Konstruktion %s: %s", auftrag.get("art"), f)
            text, dateien = gl.FEHLER, []
        try:
            senden(auftrag["chat_id"], text, auftrag["nachricht_id"])
            for pfad, name in dateien:
                if pfad.is_file():
                    dokument_senden(auftrag["chat_id"], pfad, name)
        except TelegramFehler as f:
            logger.warning("Konstruktion: Ergebnis nicht gesendet: %s", f)
        finally:
            _bau_q.task_done()


def zurueck_anfragen(b: dict) -> None:
    if JAN_ID is None or b["nutzer_id"] != JAN_ID:
        senden(b["chat_id"], gl.NUR_JAN_ZURUECK, b["nachricht_id"])
        logger.info("/zurueck von %s abgewiesen", b["nutzer_id"])
        return
    _bau_q.put({"art": "zurueck", "chat_id": b["chat_id"], "nachricht_id": b["nachricht_id"], "von": b["name"]})
    logger.info("/zurueck von Jan eingereiht")


# ---------- Freischalten ----------

def freischalten_anfragen(u: dict, wer: dict, zugang: gl.Zugang) -> None:
    """Einmal je Person: Meldung an Jan mit Knopf, kurze Antwort in der Gruppe."""
    m = u["message"]
    with _schloss:
        s = stand_lesen()
        if str(wer["nutzer_id"]) in s["angefragt"]:
            return
        mid = meldungen.melden(AGENT, gl.freischalt_meldung(wer["name"], wer["nutzer_id"],
                                                             m["chat"].get("title") or "Gruppe"),
                               knoepfe=[[gl.FREISCHALTEN, gl.NICHT_FREISCHALTEN]])
        s["angefragt"][str(wer["nutzer_id"])] = {"meldung": mid, "name": wer["name"], "chat_id": m["chat"]["id"],
                                                 "nachricht_id": m["message_id"]}
        stand_schreiben(s)
    logger.info("Freischalten angefragt: %s (%s), Meldung %s", wer["name"], wer["nutzer_id"], mid)
    senden(m["chat"]["id"], gl.WARTET_AUF_JAN, m["message_id"])


def freischalten_bearbeiten(a: dict, uid: str) -> None:
    """Jans Klick (oder Antwort) auf die Meldung. Nur der Knopf „Freischalten“ schaltet frei."""
    with _schloss:
        s = stand_lesen()
        wer = s["angefragt"][uid]
        ja = a.get("quelle") == "knopf" and a.get("text") == gl.FREISCHALTEN
        if ja:
            s["freigeschaltet"][uid] = wer["name"]
        stand_schreiben(s)
    if ja:
        try:
            senden(wer["chat_id"], gl.FREIGESCHALTET, wer["nachricht_id"])
        except TelegramFehler as f:
            logger.warning("Freischalten melden: %s", f)
    auftraege.abschliessen(a["id"], f"{wer['name']} ist freigeschaltet." if ja else
                           f"{wer['name']} bleibt ohne Zugang.")
    logger.info("Freischalten %s (%s): %s", wer["name"], uid, ja)


# ---------- Schleife ----------

def arbeiter(q: "queue.Queue") -> None:
    """Nacheinander: ("frage", Anfrage), ("gruppe_aendern", Anfrage, Entwurfs-ID) oder ("aendern", Auftrag,
    alter Entwurf)."""
    while True:
        art, a, *rest = q.get()
        try:
            if art == "aendern":
                aenderung_bearbeiten(a, *rest)
                continue
            if art == "gruppe_aendern":
                gruppe_aendern(a, *rest)
            else:
                frage_bearbeiten(a)
        except claude_lauf.LimitErreicht:
            if art != "aendern":
                senden(a.chat_id, gl.LIMIT, a.nachricht_id)
        except Exception as f:  # noqa: BLE001 – eine Frage darf den Bot nicht beenden; Jan sieht es im Log
            if art == "aendern":
                logger.exception("Änderung %s: %s", a["id"], f)
                continue
            logger.exception("Frage von %s: %s", a.name, f)
            try:
                senden(a.chat_id, gl.FEHLER, a.nachricht_id)
            except TelegramFehler:
                pass
        finally:
            q.task_done()


def unbekannt_merken(update: dict) -> None:
    if h := gl.herkunft(update):
        logger.info("Nicht freigeschaltet: Chat %s (%s), Person %s (%s)", h["chat_id"], h["chat"], h["nutzer_id"],
                    h["name"])
        DATEN.mkdir(parents=True, exist_ok=True)
        with open(UNBEKANNT, "a") as f:
            f.write(json.dumps({"zeit": datetime.now().isoformat(timespec="seconds"), **h}, ensure_ascii=False) + "\n")


def main() -> int:
    ich = api("getMe")
    zugang = gl.zugang_aus_env(cfg, ich["id"], ich["username"])
    logger.info("Rüdiger gestartet als @%s, Gruppe %s, %d Personen", zugang.bot_name, zugang.chat_id,
                len(zugang.nutzer))
    try:  # /frage im Befehlsmenü der Gruppe, damit man ihn beim Tippen von / findet
        api("setMyCommands", commands=[{"command": gl.BEFEHL, "description": "Frage an Rüdiger"},
                                       {"command": gl.BEFEHL_ZURUECK,
                                        "description": "Konstruktion: vorige Version (nur Jan)"}],
            scope={"type": "all_group_chats"})
    except TelegramFehler as f:
        logger.warning("Befehlsmenü: %s", f)
    q: queue.Queue = queue.Queue()
    threading.Thread(target=arbeiter, args=(q,), daemon=True).start()
    threading.Thread(target=bau_arbeiter, daemon=True).start()
    naechste_pruefung, eingereiht = 0.0, set()
    while True:
        with _schloss:
            offset = stand_lesen()["offset"]
        try:
            updates = api("getUpdates", zeit_s=40, offset=offset, timeout=25,
                          allowed_updates=["message", "my_chat_member", "callback_query"])
        except TelegramFehler as f:
            logger.warning("getUpdates: %s", f)
            time.sleep(10)
            updates = []
        with _schloss:
            aktuell = gl.mit_nutzern(zugang, stand_lesen()["freigeschaltet"])
        for u in updates:
            a = gl.anfrage_aus(u, aktuell)
            if zur := gl.befehl_zurueck(u, aktuell):
                try:
                    zurueck_anfragen(zur)
                except TelegramFehler as f:
                    logger.warning("/zurueck: %s", f)
            elif klick := u.get("callback_query"):
                try:
                    if knopf_bearbeiten(klick, aktuell):
                        naechste_pruefung = 0.0
                except (TelegramFehler, OSError) as f:
                    logger.warning("Knopf: %s", f)
            elif a is None and (wer := gl.unbekannt_in_gruppe(u, aktuell)):
                unbekannt_merken(u)
                try:
                    freischalten_anfragen(u, wer, aktuell)
                except (TelegramFehler, meldungen.MeldungFehler) as f:
                    logger.warning("Freischalten anfragen: %s", f)
            elif a is None and gl.nur_befehl(u, aktuell):
                try:
                    senden(u["message"]["chat"]["id"], gl.WAS_WILLST_DU, u["message"]["message_id"])
                except TelegramFehler as f:
                    logger.warning("Nachfrage: %s", f)
            elif a is None:
                if gl.fremder_chat(u, aktuell):
                    unbekannt_merken(u)
            else:
                with _schloss:
                    s = stand_lesen()
                    zeiten = s["zeiten"].setdefault(str(a.nutzer_id), [])
                    erlaubt = gl.noch_erlaubt(zeiten, datetime.now())
                    if erlaubt:
                        zeiten.append(datetime.now().isoformat(timespec="seconds"))
                        del zeiten[:-gl.MAX_JE_TAG]
                    stand_schreiben(s)
                try:
                    if not erlaubt:
                        senden(a.chat_id, gl.ZU_VIEL, a.nachricht_id)
                    else:
                        if q.unfinished_tasks:
                            senden(a.chat_id, gl.BESCHAEFTIGT, a.nachricht_id)
                        with _schloss:
                            fid = gl.entwurf_zu(stand_lesen()["entwuerfe"], a.antwort_auf)
                        q.put(("gruppe_aendern", a, fid) if fid else ("frage", a))
                except TelegramFehler as f:
                    logger.warning("Senden: %s", f)
            with _schloss:
                s = stand_lesen()
                s["offset"] = u["update_id"] + 1
                stand_schreiben(s)
        if time.monotonic() >= naechste_pruefung:
            try:
                freigaben_pruefen(q, eingereiht)
            except Exception as f:  # noqa: BLE001 – Prüfung wiederholt sich in einer Minute
                logger.exception("Freigaben prüfen: %s", f)
            naechste_pruefung = time.monotonic() + 30


if __name__ == "__main__":
    sys.exit(main())
