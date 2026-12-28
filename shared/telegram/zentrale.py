"""Telegram-Zentrale: einziger Kontakt zwischen Jan und den Agenten.

- /start oder /menue: Menü-Nachricht mit Knöpfen (Agenten, „Entwürfe (n)“ nur wenn welche offen sind),
  die sich beim Tippen ändert (panel.py, Ansichten in logik.py). Agent antippen, dann ist die
  nächste Nachricht der Auftrag. /status, /verbrauch, /hilfe gibt es als Befehl.
- Reagiert nur auf Jans Chat-ID (TELEGRAM_CHAT_ID).
- Zeigt neue Entwürfe aus shared/freigabe/offen/ mit Knöpfen an.
- /uni ..., /unilern ... usw. werden zu Aufträgen in shared/auftraege/neu/.
- Meldet ausgeführte Entwürfe, unklare Fälle und erledigte Aufträge.
- Antwortet Jan auf die Meldung eines Auftrags, wird daraus ein neuer Auftrag in
  derselben Claude-Sitzung. Still weiter angenommen, aber in Hilfe und Menü nicht genannt: /pc, /weiter,
  /verwerfen und der Lernmodus /<agent>lern.
- Verschickt Meldungen der Agenten aus shared/meldungen/neu/ (Fristen, wichtige Mails ...), in etwa einer Sekunde
  (eigener schneller Takt, meldungen_schnell). Schlägt das Senden fehl, versucht es erst die 30-Sekunden-Runde wieder.
  Meldungen mit gespraech=True (Lernen, Jan 28.12.2026): getippter Text ohne „Antworten“ geht an die letzte
  von ihnen (höchstens 20 Minuten alt), statt einer Bestätigung zeigt die Zentrale „schreibt …“ (agentkit.meldungen).
  Hat eine Meldung Knöpfe, wird ein Klick (einmal je Meldung) oder Jans Antwort darauf ein
  Auftrag an den Agenten, danach startet <dienst>.service der Meldung (siehe agentkit.meldungen).
  Ergebnisdateien von Aufträgen und Meldungen (bis 50 MB) kommen als Dokument, der Text steht
  möglichst als Beschriftung darunter (eine Nachricht statt zwei). Gibt es eine gleichnamige PDF,
  kommt nur sie (docx bleibt auf dem Server).
- Nachrichten an Jan bleiben kurz: Absender fett, Ergebnis, nichts Technisches (IDs, Pfade,
  Stufen). Meldungen und Ergebnisse ohne Vorlage laufen durch den Signal-Filter (logik.signal_html): Kopfzeile und
  höchstens drei Punkte sichtbar, der Rest zugeklappt. Entwürfe zur Freigabe bleiben ungekürzt. Stufenwechsel nur bei Limit und danach, Weitergaben nur, wenn der Auftrag liegen bleibt.
  Sprachregel docs/sprache/sprachregel.md: jede ausgehende Nachricht wird geprüft (sprachpruefung.py), Befunde
  ohne Inhalt als Warnung ins Log.
- Feedback (CLAUDE.md, "Lernen aus Feedback"): Jan korrigiert per Antwort auf das Ergebnis. Die Knöpfe unter
  Ergebnissen (vorlagen.py: Passt, Zu lang, Falscher Fokus, Feedback schreiben) nur mit logik.FEEDBACK_KNOEPFE,
  alte Knöpfe wirken weiter. Feedback wird ein Auftrag an "feedback" (bezug = Ergebnis), danach
  startet feedback.service (shared/feedback). Dessen Zusammenfassung kommt als Meldung mit Stopp-Knopf (auch für
  Lias Feedback); der Klick geht wie jeder Meldungsknopf an feedback.service. Eine Antwort auf das Ergebnis setzt
  weiter die Sitzung fort.
  Ergebnisse, die nur auf einen Entwurf in der Freigabe verweisen, kommen nicht (logik.nur_freigabe_verweis):
  Feedback dazu läuft über Ändern/Ablehnen am Entwurf.
- Nimmt Dateien und Fotos an (bis 20 MB). Mit /agent in der Bildunterschrift oder als Antwort auf
  eine Meldung gehen sie sofort an den Auftrag, sonst warten sie in data/eingang/ auf den nächsten
  Auftrag. agentkit.auftraege legt sie dann in <agent>/data/eingang/<auftrag-id>/ ab.
  Eine weitergeleitete Datei mit Kommentar schickt Telegram als zwei Nachrichten, erst den Text, dann die Datei.
  Deshalb wird ein Auftrag erst AUFTRAG_WARTEN Sekunden nach dem Text oder der letzten Datei angelegt.

Start: .venv/bin/python zentrale.py
"""

import asyncio
import logging
import time
from datetime import datetime
from pathlib import Path

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, LinkPreviewOptions, Update
from telegram.constants import ChatAction, ParseMode
from telegram.error import TelegramError
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from agentkit import auftraege, config, einstellungen, freigabe, log, meldungen, sprache, verbrauch
from agentkit._ablage import AblageFehler, anhaenge_pruefen, pruefe_dienst
from logik import (
    AN_WEN,
    ERINNERUNG_KNOEPFE,
    ZENTRALE,
    absender_aus_text,
    agenten_finden,
    agenten_setzen,
    ist_netzfehler,
    DATEI_NICHT_GELADEN,
    DATEI_ZUM_ENTWURF,
    DATEI_ZU_GROSS,
    KNOPF_ALT,
    MAX_DATEI_BYTES,
    NICHT_ANGELEGT,
    NOTIERT,
    UNBEKANNT,
    TEXT_WEG,
    ZURUECK,
    Eingang,
    Gemeldet,
    ansicht_agent,
    ansicht_entwuerfe,
    ansicht_home,
    ansicht_text,
    anzeigename,
    auftrag_nachricht,
    aufteilen,
    befehl_auswerten,
    bestaetigung,
    aenderung_weiter,
    datei_gehoert_zum_auftrag,
    dateien_auswaehlen,
    dateien_verworfen,
    dateien_warten,
    datei_nicht_gesendet,
    entwurf_als_text,
    ergebnis_knoepfe as ergebnis_knoepfe_daten,
    erinnerung_text,
    freigabe_antwort,
    freigabe_fehler,
    gespraech_meldung,
    hilfe_text,
    home_zeilen,
    knopf_auswerten,
    knopf_beschriftung,
    meldung_knoepfe,
    mit_absender,
    nur_freigabe_verweis,
    panel_auswerten,
    passt_als_beschriftung,
    status_text,
    stufe_text,
    unklar_text,
    verbrauch_text,
    verfall_text,
    weitergabe_beachten,
    weitergabe_text,
)
import panel
import sprachpruefung
import vorlagen as v

HIER = Path(__file__).resolve().parent
FEEDBACK = "feedback"  # Feedback-Dienst (shared/feedback), kein Agent mit Befehl
UNIT_DIR = Path.home() / ".config" / "systemd" / "user"
AGENTEN_DIR = auftraege.AGENTEN_DIR
PRUEF_INTERVALL = 30  # Sekunden
MELDUNG_INTERVALL = 1  # Sekunden, nur shared/meldungen/neu/ (meldungen_schnell)
# Schneller Takt in der JobQueue: Er kehrt sofort zurück, wenn gerade gesendet wird (Sperre belegt). Darum laufen
# höchstens zwei zugleich (einer sendet, einer schaut kurz): max_instances=2 vermeidet die Warnung „maximum number of
# running instances“. coalesce und misfire_grace_time=None: Verpasste Takte (Ereignisschleife kurz belegt) laufen
# einmal nach, ohne Warnung „missed“.
MELDUNG_JOB = {"max_instances": 2, "coalesce": True, "misfire_grace_time": None}
TIPPEN_TAKT = 4  # Sekunden, so lange zeigt Telegram „schreibt …“ nach einem send_chat_action
TIPPEN_MAX = 60  # Sekunden, danach Schluss, auch wenn keine Meldung kam
PFLEGE_INTERVALL = 3600
# Stündliche Kontrolle (shared/pflege): eigene, einmalige Unit mit Speichergrenze, damit ein Testlauf darin nie die
# Zentrale mitreißt. Der feste Name verhindert zwei Läufe zugleich, --collect räumt auch einen gescheiterten weg.
PFLEGE_BEFEHL = ("systemd-run", "--user", "--unit=pflege", "--collect", "--quiet", "-p", "MemoryMax=1500M", "-p", "Nice=10",
                 "-p", "RuntimeMaxSec=90min", "-p", "OnFailure=ausfall@pflege.service.service",
                 "/usr/bin/python3", str(config.KONTINGENT_DIR / "pflege" / "pflege.py"))
ALBUM_WARTEN = 3  # Sekunden nach der letzten Datei eines Albums, dann wird zugeordnet
AUFTRAG_WARTEN = 3  # Sekunden nach Auftragstext oder letzter Datei, dann wird der Auftrag angelegt

cfg = config.lade_config(HIER, pflicht=("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"))
JAN = int(cfg["TELEGRAM_CHAT_ID"])
logger = log.hole_logger(HIER, "zentrale")
# httpx loggt Anfrage-Adressen, und die enthalten den Bot-Token: nur Warnungen zulassen.
logging.getLogger("httpx").setLevel(logging.WARNING)
gemeldet = Gemeldet(HIER / "data" / "gemeldet.json")
eingang = Eingang(HIER / "data" / "eingang")
# Meldungen senden der schnelle Takt und die 30-Sekunden-Runde. Die Sperre hält sie auseinander: Senden hat
# await-Punkte, ohne Sperre könnte dieselbe Meldung zweimal rausgehen. Pause: Senden schlug fehl, dann versucht es nur
# die 30-Sekunden-Runde wieder.
sendesperre = asyncio.Lock()
schnell = {"pause": False}
tippt: dict[str, asyncio.Event] = {}  # Agent -> Ende-Signal der laufenden „schreibt …“-Anzeige
_tipp_aufgaben: set[asyncio.Task] = set()  # Verweise halten, sonst räumt Python laufende Aufgaben ab

# Agentenliste aus Ordnern und Diensten (einmal beim Start; ein neuer Dienst braucht einen Neustart der Zentrale)
AGENTEN = agenten_setzen(agenten_finden(AGENTEN_DIR, UNIT_DIR))
HILFE = hilfe_text(AGENTEN)


async def senden(context: ContextTypes.DEFAULT_TYPE, text: str | list[str], knoepfe=None) -> list:
    """Klartext (wird aufgeteilt) oder fertige HTML-Stücke aus mit_absender (Liste)."""
    stuecke, modus = (text, ParseMode.HTML) if isinstance(text, list) else (aufteilen(text), None)
    gesendet = []
    for i, stueck in enumerate(stuecke):
        letzte = i == len(stuecke) - 1
        gesendet.append(await context.bot.send_message(JAN, stueck, parse_mode=modus,
                                                       reply_markup=knoepfe if letzte else None))
    return gesendet


async def dateien_senden(context: ContextTypes.DEFAULT_TYPE, agent: str, dateien: list[str],
                         beschriftung: str | None = None, knoepfe=None) -> list:
    """Schickt Ergebnisdateien eines Agenten, beschriftung (HTML) unter der letzten.

    Ein Fehler betrifft nur die eine Datei, Jan erfährt davon. Scheitert die beschriftete Datei,
    kommt die Beschriftung als eigene Nachricht, damit der Text nicht verloren geht.
    """
    gesendet = []
    for i, datei in enumerate(dateien):
        text = beschriftung if i == len(dateien) - 1 else None
        try:
            # noch einmal prüfen: zwischen Ablage und Senden kann sich die Datei geändert haben
            pfad = AGENTEN_DIR / agent / anhaenge_pruefen(AGENTEN_DIR / agent, [datei])[0]
            with open(pfad, "rb") as f:
                gesendet.append(await context.bot.send_document(
                    JAN, f, filename=pfad.name, write_timeout=120, caption=text, parse_mode=ParseMode.HTML,
                    reply_markup=knoepfe if i == len(dateien) - 1 else None))
        except (AblageFehler, OSError, TelegramError) as f:
            logger.error("Datei %s von %s nicht gesendet: %s", datei, agent, f)
            if text:
                gesendet += await senden(context, [text], knoepfe)
            await senden(context, mit_absender(agent, datei_nicht_gesendet(datei)))
    return gesendet


async def mit_dateien(context: ContextTypes.DEFAULT_TYPE, agent: str, stuecke: list[str], dateien: list[str],
                      knoepfe=None) -> list:
    """Text (HTML-Stücke aus mit_absender) und Dateien so knapp wie möglich: kurzer Text steht mit den
    Knöpfen unter der Datei, sonst kommt er vorher als eigene Nachricht."""
    dateien = dateien_auswaehlen(dateien)
    if dateien and passt_als_beschriftung(stuecke):
        return await dateien_senden(context, agent, dateien, stuecke[0], knoepfe)
    return await senden(context, stuecke, knoepfe) + await dateien_senden(context, agent, dateien)


async def agent_starten(agent: str, dienst: str | None = None) -> None:
    """Startet <dienst>.service (ohne dienst: <agent>.service), falls es ihn gibt.

    --no-block: nicht auf das Ende warten.
    """
    dienst = dienst or agent
    try:
        pruefe_dienst(agent, dienst)
    except AblageFehler as f:
        logger.error("Dienst nicht gestartet: %s", f)
        return
    if agent not in (*AGENTEN, FEEDBACK) or not (UNIT_DIR / f"{dienst}.service").exists():
        logger.info("Kein Dienst %s.service, Auftrag wartet auf den nächsten Lauf", dienst)
        return
    proc = await asyncio.create_subprocess_exec(
        "systemctl", "--user", "start", "--no-block", f"{dienst}.service",
        stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.PIPE,
    )
    _, err = await proc.communicate()
    if proc.returncode != 0:
        logger.error("Start von %s.service fehlgeschlagen: %s", dienst, err.decode().strip())
    else:
        logger.info("%s.service gestartet", dienst)


def agenten_mit_dienst() -> list[str]:
    """Nur Agenten, die einen Dienst haben, bekommen Knöpfe (sonst bliebe der Auftrag still liegen)."""
    return [a for a in AGENTEN if (UNIT_DIR / f"{a}.service").exists()] or list(AGENTEN)


def offene_fuer_jan() -> list[dict]:
    """Offene Entwürfe, die die Zentrale zeigt. Entwürfe aus Rüdigers Projektgruppe (anzeige "gruppe") zeigt,
    entscheidet und meldet die Gruppe selbst (Jan 19.11.2026)."""
    return [e for e in freigabe.offene() if freigabe.in_der_zentrale(e)]


# ---------- Menü-Nachricht (Panel) ----------

def status_zeilen() -> str:
    return status_text({"offen": len(offene_fuer_jan()), "ausfuehrung": len(freigabe.zur_ausfuehrung()),
                        "unklar": len(freigabe.unklare()), "auftraege": len(auftraege.neue()),
                        "am_pc": len(gemeldet.listen["am_pc"]), "dateien": len(eingang.wartende())})


def home(hinweis: str = "") -> tuple[str, list]:
    _, stufe = aktuelle_stufe()
    entwuerfe = len(offene_fuer_jan())
    zeilen = home_zeilen(stufe, len(eingang.wartende()))
    return ansicht_home(zeilen, agenten_mit_dienst(), entwuerfe, hinweis)


def ist_abgelaufen(eid: str) -> bool:
    return any(e["id"] == eid for e in freigabe.abgelaufene())


async def panel_zeigen(bot, chat_data: dict, ansicht: tuple[str, list], neu: bool = False) -> None:
    await panel.zeigen(bot, JAN, chat_data, *ansicht, neu=neu)


async def panel_knopf(q, context: ContextTypes.DEFAULT_TYPE) -> None:
    await q.answer()
    z = context.chat_data
    z["panel"] = q.message.message_id  # die angetippte Nachricht ist das Panel
    ausgewertet = panel_auswerten(q.data)
    neu = False
    if ausgewertet is None:
        z.pop("panel_agent", None)
        await panel_zeigen(context.bot, z, home(KNOPF_ALT))
        return
    aktion, agent, modus = ausgewertet
    z.pop("panel_agent", None)
    if aktion == "agent":
        z["panel_agent"] = (agent, modus)  # die nächste Nachricht ist der Auftrag
        ansicht = ansicht_agent(agent, modus)
    elif aktion == "entwuerfe":
        offene = offene_fuer_jan()
        ansicht = ansicht_entwuerfe(offene, {e["id"]: freigabe.alter_stunden(e) for e in offene})
    elif aktion == "entwurf":  # ein Entwurf aus der Liste: mit Knöpfen zeigen
        e = next((e for e in offene_fuer_jan() if e["id"] == agent), None)
        if e is None:
            ansicht = home(freigabe_fehler("nicht (mehr) offen", abgelaufen=ist_abgelaufen(agent)))
        else:
            await entwurf_zeigen(context.bot, e)
            gemeldet.speichern()
            ansicht, neu = home("Der Entwurf steht oben."), True
    elif aktion == "zeigen":
        for e in offene_fuer_jan():
            await entwurf_zeigen(context.bot, e)
        gemeldet.speichern()
        ansicht, neu = home("Die offenen Entwürfe stehen oben."), True
    elif aktion == "verbrauch":
        stand, stufe = aktuelle_stufe()
        ansicht = ansicht_text("Verbrauch", verbrauch_text(stand, stufe, verbrauch.heute(), verbrauch.zeit_text, verbrauch.woche()))
    elif aktion == "status":
        ansicht = ansicht_text("Status", status_zeilen())
    elif aktion == "hilfe":
        ansicht = (HILFE, ZURUECK)
    else:  # home, neu
        ansicht = home()
    await panel_zeigen(context.bot, z, ansicht, neu=neu)


# ---------- Eingang: Nachrichten von Jan ----------

async def fremd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    u = update.effective_user
    logger.warning("Nachricht von fremder ID ignoriert: chat=%s user=%s",
                   update.effective_chat.id if update.effective_chat else "?", u.username if u else "?")


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/start, /menue: Menü-Nachricht unten im Chat."""
    context.chat_data.pop("panel_agent", None)
    await panel_zeigen(context.bot, context.chat_data, home(), neu=True)


async def hilfe(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(HILFE)


async def status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(status_zeilen())


def aktuelle_stufe() -> tuple[dict | None, str]:
    cfg = einstellungen.lade()
    stand = verbrauch.letzter_stand(konto=verbrauch.konto_aus(cfg))
    return stand, verbrauch.stufe(stand, cfg)


async def verbrauch_befehl(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    stand, stufe = aktuelle_stufe()
    await update.message.reply_text(verbrauch_text(stand, stufe, verbrauch.heute(), verbrauch.zeit_text, verbrauch.woche()))


async def auftrag_befehl(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    ergebnis = befehl_auswerten(update.message.text)
    if ergebnis is None:
        await update.message.reply_text(UNBEKANNT)
        return
    agent, modus, text = ergebnis
    if not text:
        await update.message.reply_text(f"Schreib den Auftrag dazu, zum Beispiel /{agent} Fristen prüfen.")
        return
    await auftrag_zurueckhalten(context, agent, modus, text)


async def auftrag_zurueckhalten(context: ContextTypes.DEFAULT_TYPE, agent: str, modus: str, text: str,
                                im_menue: bool = False) -> None:
    """Auftragstext kurz zurückhalten, damit eine nachkommende Datei mit in den Auftrag geht. Liegt schon einer
    bereit, geht er vorher los. Ein Neustart in diesen Sekunden verliert den Text, wie bei einem Album."""
    await wartenden_auftrag_anlegen(context.bot, context.chat_data)
    context.chat_data["wartender_auftrag"] = {"agent": agent, "modus": modus, "text": text, "im_menue": im_menue}
    wartezeit_starten(context)


def wartezeit_starten(context: ContextTypes.DEFAULT_TYPE) -> None:
    context.chat_data["wartender_auftrag"]["job"] = context.job_queue.run_once(wartezeit_um, AUFTRAG_WARTEN,
                                                                                chat_id=JAN)


def wartezeit_anhalten(wartend: dict) -> None:
    if job := wartend.pop("job", None):
        job.schedule_removal()


async def wartezeit_um(context: ContextTypes.DEFAULT_TYPE) -> None:
    if wartend := context.chat_data.get("wartender_auftrag"):
        wartend.pop("job", None)  # läuft gerade, lässt sich nicht mehr entfernen
    await wartenden_auftrag_anlegen(context.bot, context.chat_data)


async def wartenden_auftrag_anlegen(bot, chat_data: dict) -> None:
    wartend = chat_data.pop("wartender_auftrag", None)
    if wartend is None:
        return
    wartezeit_anhalten(wartend)
    agent, modus, text, im_menue = (wartend[k] for k in ("agent", "modus", "text", "im_menue"))
    if await auftrag_anlegen(bot, agent, modus, text, bestaetigen=not im_menue) and im_menue:
        await panel_zeigen(bot, chat_data, home(bestaetigung(agent, modus, [])), neu=True)


async def auftrag_anlegen(bot, agent: str, modus: str, text: str, bezug: str | None = None,
                          sitzung: str | None = None, quelle: str = "telegram", meldung: str | None = None,
                          dienst: str | None = None, bestaetigen: bool = True) -> bool:
    """Legt den Auftrag an, hängt alle wartenden Dateien an und startet den Agenten (bzw. dienst)."""
    dateien = eingang.wartende()
    try:
        aid = auftraege.neuer_auftrag(agent, text, quelle=quelle, modus=modus, bezug=bezug, sitzung=sitzung,
                                      dateien=dateien, meldung=meldung, dienst=dienst)
    except auftraege.AuftragFehler as e:
        logger.error("Auftrag an %s nicht angelegt: %s", agent, e)
        await bot.send_message(JAN, NICHT_ANGELEGT)
        return False
    eingang.aufraeumen()
    logger.info("Auftrag %s angelegt (%s, %s, Quelle %s, Sitzung %s, Meldung %s, Dienst %s, %d Dateien)",
                aid, agent, modus, quelle, sitzung, meldung, dienst, len(dateien))
    if bestaetigen or dateien:
        await bot.send_message(JAN, bestaetigung(agent, modus, [d.name for d in dateien]))
    await agent_starten(agent, dienst)
    return True


def beantworteter_auftrag(update: Update) -> dict | None:
    """Der abgeschlossene Auftrag, auf dessen Meldung Jan geantwortet hat, sonst None."""
    bezug = update.message.reply_to_message
    aid = bezug and gemeldet.nachrichten.get(str(bezug.message_id))
    if not aid:
        return None
    try:
        return auftraege.erledigter(aid)
    except auftraege.AuftragFehler:
        return None


def beantwortete_meldung(update: Update) -> dict | None:
    """Die Meldung mit Rückfrage (Knöpfe oder Dienst), auf die Jan geantwortet hat, sonst None."""
    bezug = update.message.reply_to_message
    mid = bezug and gemeldet.meldung_zu(bezug.message_id)
    if not mid:
        return None
    try:
        m = meldungen.gesendete(mid)
    except meldungen.MeldungFehler:
        return None
    return m if meldungen.nimmt_antwort(m) else None


def beantworteter_entwurf(update: Update) -> str | None:
    """ID des Entwurfs, auf den Jan geantwortet hat, sonst None."""
    bezug = update.message.reply_to_message
    return gemeldet.entwurf_zu(bezug.message_id) if bezug else None


def beantworteter_agent(update: Update) -> str | None:
    """Agent, von dem die beantwortete Nachricht stammt (Kopfzeile), sonst None."""
    bezug = update.message.reply_to_message
    if bezug is None:
        return None
    text = bezug.text if isinstance(bezug.text, str) else bezug.caption
    return absender_aus_text(text if isinstance(text, str) else None, agenten_mit_dienst())


async def meldung_beantworten(bot, m: dict, text: str, quelle: str, bestaetigen: bool = True) -> bool:
    """Auftrag aus Jans Antwort. Bei einer Gesprächs-Meldung statt der Bestätigung die Tipp-Anzeige."""
    gespraech = meldungen.ist_gespraech(m)
    angelegt = await auftrag_anlegen(bot, m["agent"], "erledigen", text, quelle=quelle, meldung=m["id"],
                                     dienst=m.get("dienst"), bestaetigen=bestaetigen and not gespraech)
    if angelegt and gespraech:
        tippen_starten(bot, m["agent"])
    return angelegt


def laufendes_gespraech() -> dict | None:
    """Die letzte gesendete Meldung mit gespraech=True, wenn sie höchstens 20 Minuten alt ist, sonst None."""
    mid = gespraech_meldung(gemeldet.gespraech, datetime.now().astimezone())
    if mid is None:
        return None
    try:
        return meldungen.gesendete(mid)
    except meldungen.MeldungFehler as f:
        logger.warning("Gespräch %s: %s", mid, f)
        return None


def tippen_starten(bot, agent: str) -> None:
    """„schreibt …“ zeigen, bis die nächste Meldung von agent gesendet ist (tippen_beenden), höchstens TIPPEN_MAX."""
    tippen_beenden(agent)
    ende = tippt[agent] = asyncio.Event()
    aufgabe = asyncio.get_running_loop().create_task(tippen_lassen(bot, agent, ende))
    _tipp_aufgaben.add(aufgabe)
    aufgabe.add_done_callback(_tipp_aufgaben.discard)


def tippen_beenden(agent: str) -> None:
    if ende := tippt.pop(agent, None):
        ende.set()


async def tippen_lassen(bot, agent: str, ende: asyncio.Event) -> None:
    """Alle TIPPEN_TAKT Sekunden send_chat_action. Fehler nur ins Log, der Auftrag ist längst angelegt."""
    schluss = time.monotonic() + TIPPEN_MAX
    try:
        while not ende.is_set() and (rest := schluss - time.monotonic()) > 0:
            try:
                await bot.send_chat_action(JAN, ChatAction.TYPING)
            except Exception as f:  # Netz oder Telegram: nur die Anzeige fehlt
                logger.warning("Tipp-Anzeige für %s: %s", agent, str(f)[:200])
            try:
                await asyncio.wait_for(ende.wait(), min(TIPPEN_TAKT, rest))
            except TimeoutError:
                pass
    finally:
        if tippt.get(agent) is ende:
            del tippt[agent]


async def antwort_weitergeben(bot, alt: dict, text: str) -> None:
    if not alt.get("sitzung"):  # kein Gespräch zum Fortsetzen: neuer Auftrag an denselben Agenten
        await auftrag_anlegen(bot, alt["agent"], "erledigen", text, bezug=alt["id"])
        return
    if alt["sitzung"] in gemeldet.listen["am_pc"]:
        await bot.send_message(JAN, "Das Gespräch liegt am PC. Schick nach dem Beenden /weiter.")
        return
    await auftrag_anlegen(bot, alt["agent"], alt["modus"], text, bezug=alt["id"], sitzung=alt["sitzung"])


async def pc(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    alt = beantworteter_auftrag(update)
    if alt is None or not alt.get("sitzung"):
        await update.message.reply_text("Schick /pc als Antwort auf ein Ergebnis.")
        return
    sitzung = alt["sitzung"]
    if any(a.get("sitzung") == sitzung for a in auftraege.neue()):
        await update.message.reply_text(f"{anzeigename(alt['agent'])} arbeitet gerade in diesem Gespräch. "
                                        "Warte die Antwort ab.")
        return
    gemeldet.listen["am_pc"].add(sitzung)
    gemeldet.speichern()
    logger.info("Sitzung %s liegt am PC", sitzung)
    with sprachpruefung.ausnahmen("pfad", "bezeichner", "id", "glossar"):  # Befehl zum Kopieren
        await update.message.reply_text(
            f"Das Gespräch liegt jetzt am PC. Dort eingeben:\n\ncd ~/agenten/{alt['agent']} && claude --resume {sitzung}"
            "\n\nDanach den PC-Chat beenden und hier /weiter schicken.")


async def weiter(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not gemeldet.listen["am_pc"]:
        await update.message.reply_text("Am PC liegt gerade kein Gespräch.")
        return
    logger.info("Sitzungen zurück vom PC: %s", sorted(gemeldet.listen["am_pc"]))
    gemeldet.listen["am_pc"].clear()
    gemeldet.speichern()
    await update.message.reply_text("Zurück in Telegram. Antworte auf das letzte Ergebnis.")


async def text_ohne_befehl(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = update.message.text
    alt = beantworteter_auftrag(update)
    if alt is not None:
        await antwort_weitergeben(context.bot, alt, text)
        return
    m = beantwortete_meldung(update)
    if m is not None:
        await meldung_beantworten(context.bot, m, text, "antwort")
        return
    if (eid := beantworteter_entwurf(update)) is not None:  # Antwort auf einen Entwurf = Ändern
        context.chat_data.pop("aendern", None)
        await aenderung_eintragen(context.bot, eid, text)
        return
    if (agent := beantworteter_agent(update)) is not None:  # Antwort auf irgendeine Nachricht eines Agenten
        await auftrag_anlegen(context.bot, agent, "erledigen", text)
        return
    # Wartet ein Feedback ("Falscher Fokus", "Feedback schreiben") auf Jans Text?
    fb = context.chat_data.pop("feedback", None)
    if fb:
        await update.message.reply_text(await feedback_anlegen(fb["bezug"], fb["k"], text))
        await knoepfe_weg(context.bot, fb.get("nachricht"))
        return
    # Wartet ein "Ändern" auf Jans Kommentar?
    aendern_id = context.chat_data.pop("aendern", None)
    if aendern_id:
        await aenderung_eintragen(context.bot, aendern_id, text)
        return
    # Im Menü einen Agenten gewählt? Dann ist dieser Text der Auftrag.
    ziel = context.chat_data.pop("panel_agent", None)
    if ziel:
        agent, modus = ziel
        await auftrag_zurueckhalten(context, agent, modus, text, im_menue=True)
        return
    # Läuft ein Gespräch (Meldung mit gespraech=True, höchstens 20 Minuten alt)? Dann ist der Text die Antwort darauf.
    if (m := laufendes_gespraech()) is not None:
        await meldung_beantworten(context.bot, m, text, "antwort")
        return
    await agent_fragen(context.bot, context.chat_data, text)


async def agent_fragen(bot, chat_data: dict, text: str) -> None:
    chat_data["wartender_text"] = text
    knoepfe = InlineKeyboardMarkup(
        [[InlineKeyboardButton(anzeigename(a), callback_data=f"z:{a}")] for a in agenten_mit_dienst()]
        + [[InlineKeyboardButton("Verwerfen", callback_data="z:-")]]
    )
    await bot.send_message(JAN, AN_WEN, reply_markup=knoepfe)


async def aenderung_eintragen(bot, eid: str, kommentar: str) -> None:
    """Ändern-Auftrag an den Agenten des Entwurfs, mit allen wartenden Dateien (z. B. ein Foto als Anhang)."""
    try:
        entwurf = freigabe.entscheide(eid, "aendern", kommentar)
    except freigabe.FreigabeFehler as e:
        logger.warning("Änderung für %s: %s", eid, e)
        await bot.send_message(JAN, freigabe_fehler(str(e), abgelaufen=ist_abgelaufen(eid)))
        return
    dateien = eingang.wartende()
    auftraege.neuer_auftrag(entwurf["agent"], kommentar, quelle="telegram-aendern", bezug=eid, dateien=dateien)
    eingang.aufraeumen()
    logger.info("Entwurf %s: Änderung gewünscht (%d Dateien)", eid, len(dateien))
    await bot.send_message(JAN, aenderung_weiter(entwurf["agent"], len(dateien)))
    await agent_starten(entwurf["agent"])


# ---------- Feedback ----------

async def feedback_anlegen(bezug: str, k: str, eingabe: str = "") -> str:
    """Feedback als Auftrag an feedback.service (ohne wartende Dateien). Gibt die Antwort an Jan zurück."""
    try:
        fid = auftraege.neuer_auftrag(FEEDBACK, v.feedback_text(k, eingabe), quelle="feedback", bezug=bezug)
    except auftraege.AuftragFehler as e:
        logger.error("Feedback zu %s nicht angelegt: %s", bezug, e)
        return "Feedback nicht angelegt. Schick es noch einmal."
    logger.info("Feedback %s zu %s angelegt (%s)", fid, bezug, k)
    await agent_starten(FEEDBACK)
    return NOTIERT


async def knoepfe_weg(bot, nachricht_id: int | None) -> None:
    if nachricht_id:
        try:
            await bot.edit_message_reply_markup(JAN, nachricht_id, reply_markup=None)
        except TelegramError as e:
            logger.info("Knöpfe nicht entfernt: %s", e)


def ergebnis_knoepfe(a: dict) -> InlineKeyboardMarkup | None:
    """Feedback-Knöpfe unter erledigten Aufträgen (nur mit Schalter logik.FEEDBACK_KNOEPFE, siehe dort)."""
    knoepfe = ergebnis_knoepfe_daten(a, FEEDBACK)
    return panel.markup(knoepfe) if knoepfe else None


async def feedback_knopf(q, context: ContextTypes.DEFAULT_TYPE, aid: str, k: str) -> None:
    await q.answer()
    try:
        a = auftraege.erledigter(aid)
    except auftraege.AuftragFehler:
        await q.edit_message_reply_markup(None)
        return
    logger.info("Feedback-Knopf %s zu %s", k, aid)
    if k == "lang":
        await q.edit_message_reply_markup(panel.markup(v.laenge_knoepfe("", aid)))
    elif k == "zu":  # alter Knopf: zurück zu den Feedback-Knöpfen, auch wenn der Schalter aus ist
        await q.edit_message_reply_markup(panel.markup(v.feedback_knoepfe("", a["id"])))
    elif k in ("fokus", "frei"):
        context.chat_data["feedback"] = {"bezug": aid, "k": k, "nachricht": q.message.message_id}
        await q.message.reply_text(v.FB_FRAGE[k])
    else:  # ok, lh, li
        if aid in gemeldet.listen["geklickt"]:
            return  # Doppelklick
        gemeldet.geklickt(aid)
        gemeldet.speichern()
        await q.edit_message_reply_markup(None)
        await q.message.reply_text(NOTIERT if k == "ok" else await feedback_anlegen(aid, k))


# ---------- Dateien ----------

async def datei_empfangen(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    m = update.message
    if m.document:
        datei, name = m.document, m.document.file_name
    else:  # Foto: größte Fassung nehmen
        datei, name = m.photo[-1], f"foto-{datetime.now():%Y%m%d-%H%M%S}.jpg"
    if datei.file_size and datei.file_size > MAX_DATEI_BYTES:
        await m.reply_text(DATEI_ZU_GROSS)
        return
    wartend = context.chat_data.get("wartender_auftrag")
    zum_auftrag = wartend is not None and datei_gehoert_zum_auftrag(m.caption, m.forward_origin is not None,
                                                                    m.reply_to_message is not None)
    if zum_auftrag:  # die Uhr steht während des Downloads, die Datei wäre sonst noch nicht da
        wartezeit_anhalten(wartend)
    elif wartend is not None:  # die Datei bringt ihren eigenen Auftrag mit, der wartende gehört nicht dazu
        await wartenden_auftrag_anlegen(context.bot, context.chat_data)
    pfad = eingang.neuer_platz(name or "datei")
    try:
        await (await datei.get_file()).download_to_drive(pfad)
    except Exception as e:  # Netz oder Telegram: Jan soll es wissen und neu schicken können
        logger.error("Download von %s fehlgeschlagen: %s", name, e)
        pfad.unlink(missing_ok=True)
        eingang.aufraeumen()
        await m.reply_text(DATEI_NICHT_GELADEN)
        if zum_auftrag:
            wartezeit_starten(context)
        return
    logger.info("Datei empfangen: %s (%d Bytes)", pfad.name, pfad.stat().st_size)
    if zum_auftrag:
        wartezeit_starten(context)
        return
    if m.media_group_id is None:
        await dateien_zuordnen(context.bot, context.chat_data, m.caption, beantworteter_auftrag(update),
                               beantworteter_agent(update), beantworteter_entwurf(update))
        return
    # Album: Telegram schickt jede Datei als eigene Nachricht, die Bildunterschrift nur bei einer.
    # Erst ALBUM_WARTEN Sekunden nach der letzten Datei zuordnen, damit alle am Auftrag hängen.
    alben = context.chat_data.setdefault("alben", {})
    album = alben.setdefault(m.media_group_id, {"caption": None, "alt": None, "agent": None, "entwurf": None,
                                                "job": None})
    album["caption"] = album["caption"] or m.caption
    album["alt"] = album["alt"] or beantworteter_auftrag(update)
    album["agent"] = album["agent"] or beantworteter_agent(update)
    album["entwurf"] = album["entwurf"] or beantworteter_entwurf(update)
    if album["job"]:
        album["job"].schedule_removal()
    album["job"] = context.job_queue.run_once(album_fertig, ALBUM_WARTEN, data=m.media_group_id, chat_id=JAN)


async def album_fertig(context: ContextTypes.DEFAULT_TYPE) -> None:
    album = context.chat_data.get("alben", {}).pop(context.job.data, None)
    if album:
        await dateien_zuordnen(context.bot, context.chat_data, album["caption"], album["alt"], album.get("agent"),
                               album.get("entwurf"))


async def dateien_zuordnen(bot, chat_data: dict, caption: str | None, alt: dict | None,
                           agent: str | None = None, entwurf: str | None = None) -> None:
    """Wartende Dateien weitergeben: Antwort auf eine Meldung, Änderung eines Entwurfs (Antwort auf ihn oder nach
    "Ändern"), /agent ... als Bildunterschrift, Text ohne Befehl (Agent per Knopf wählen), sonst bis zum nächsten
    Auftrag warten."""
    text = (caption or "").strip()
    if alt is not None:
        await antwort_weitergeben(bot, alt, text or "Siehe angehängte Dateien.")
        return
    if not text.startswith("/") and (eid := entwurf or chat_data.get("aendern")):
        if text:  # Bildunterschrift = Kommentar zur Änderung, die Dateien gehen mit
            chat_data.pop("aendern", None)
            await aenderung_eintragen(bot, eid, text)
        else:  # erst der nächste Text sagt, was sich ändern soll (text_ohne_befehl nimmt die Dateien mit)
            chat_data["aendern"] = eid
            await bot.send_message(JAN, DATEI_ZUM_ENTWURF)
        return
    if agent is not None and not text.startswith("/"):  # Antwort auf eine Nachricht dieses Agenten
        await auftrag_anlegen(bot, agent, "erledigen", text or "Siehe angehängte Dateien.")
        return
    if text and not text.startswith("/"):
        await agent_fragen(bot, chat_data, text)
        return
    ergebnis = befehl_auswerten(text) if text else None
    if ergebnis and ergebnis[2]:
        await auftrag_anlegen(bot, *ergebnis)
        return
    beispiel = f"/{ergebnis[0]} und dein Text" if ergebnis else "/uni Fasse das zusammen"
    await bot.send_message(JAN, dateien_warten(len(eingang.wartende()), beispiel, bool(text and not ergebnis)))


async def verwerfen(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    anzahl = eingang.verwerfen()
    logger.info("%d wartende Dateien verworfen", anzahl)
    await update.message.reply_text(dateien_verworfen(anzahl))


# ---------- Knöpfe ----------

async def knopf(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    if update.effective_chat is None or update.effective_chat.id != JAN:
        await fremd(update, context)
        await q.answer()
        return
    art, _, wert = q.data.partition(":")

    if art == "u":  # Menü-Nachricht
        await panel_knopf(q, context)
        return

    if (fb := v.feedback_auswerten(q.data, "")) is not None:  # Knopf unter einem Ergebnis
        await feedback_knopf(q, context, *fb)
        return

    if art == "m":  # Knopf unter einer Meldung
        await meldung_knopf(q, context)
        return

    if art == "z":  # Agent für Text ohne Befehl gewählt
        text = context.chat_data.pop("wartender_text", None)
        await q.answer()
        if wert == "-" or text is None:
            await q.edit_message_text("Verworfen." if text else TEXT_WEG)
            return
        await q.edit_message_reply_markup(None)
        await auftrag_anlegen(context.bot, wert, "erledigen", text)
        return

    eid = wert
    try:
        if art == "f":
            gesehen = gemeldet.angezeigt.get(eid)
            entwurf = freigabe.entscheide(eid, "freigegeben", gesehen=gesehen)
            antwort = freigabe_antwort("freigegeben", entwurf["agent"])
        elif art == "a":
            entwurf = freigabe.entscheide(eid, "abgelehnt")
            antwort = freigabe_antwort("abgelehnt", entwurf["agent"])
        elif art == "c":
            context.chat_data["aendern"] = eid
            await q.answer()
            await q.message.reply_text(freigabe_antwort("aendern", ""))
            return
        else:
            await q.answer("Dieser Knopf ist veraltet.")
            return
    except freigabe.FreigabeFehler as e:
        logger.warning("Knopf %s für %s: %s", art, eid, e)
        await q.answer()
        await q.edit_message_reply_markup(None)
        await q.message.reply_text(freigabe_fehler(str(e), abgelaufen=ist_abgelaufen(eid)))
        return
    logger.info("Entwurf %s: %s", eid, antwort)
    await q.answer()
    await q.edit_message_reply_markup(None)
    await q.message.reply_text(antwort)
    if art == "f":
        await agent_starten(entwurf["agent"])


async def meldung_knopf(q, context: ContextTypes.DEFAULT_TYPE) -> None:
    ausgewertet = knopf_auswerten(q.data)
    m, beschriftung = None, None
    if ausgewertet:
        mid, zeile, spalte = ausgewertet
        try:
            m = meldungen.gesendete(mid)
            beschriftung = knopf_beschriftung(m, zeile, spalte)
        except meldungen.MeldungFehler as f:
            logger.warning("Knopf %s: %s", q.data, f)
    if m is None or beschriftung is None:
        await q.answer("Dieser Knopf ist veraltet.")
        return
    if m["id"] in gemeldet.listen["geklickt"]:
        await q.answer("Schon erledigt.")
        await q.edit_message_reply_markup(None)
        return
    gemeldet.geklickt(m["id"])  # vor dem Anlegen merken: ein schneller Doppelklick zählt nur einmal
    gemeldet.speichern()
    await q.answer()
    await q.edit_message_reply_markup(None)
    if await meldung_beantworten(context.bot, m, beschriftung, "knopf", bestaetigen=False):
        if not meldungen.ist_gespraech(m):  # im Gespräch zeigt die Tipp-Anzeige, dass es weitergeht
            await q.message.reply_text(f"Gewählt: {beschriftung}")
    else:  # Klick ist nicht angekommen: wieder freigeben, Jan kann es noch einmal versuchen
        gemeldet.listen["geklickt"].discard(m["id"])
        gemeldet.speichern()
        await q.edit_message_reply_markup(knopf_leiste(m))


def knopf_leiste(m: dict) -> InlineKeyboardMarkup | None:
    knoepfe = meldung_knoepfe(m)
    if not knoepfe:
        return None
    return InlineKeyboardMarkup([[InlineKeyboardButton(t, callback_data=d) for t, d in zeile] for zeile in knoepfe])


# ---------- Ausgang: regelmäßige Prüfung ----------

async def entwurf_zeigen(bot, e: dict) -> None:
    """Entwurf mit Knöpfen senden und merken, welcher Stand gezeigt wurde (Fingerabdruck)."""
    knoepfe = InlineKeyboardMarkup([[
        InlineKeyboardButton("Freigeben", callback_data=f"f:{e['id']}"),
        InlineKeyboardButton("Ändern", callback_data=f"c:{e['id']}"),
        InlineKeyboardButton("Ablehnen", callback_data=f"a:{e['id']}"),
    ]])
    with sprachpruefung.ausnahmen("laenge"):  # freigegeben wird genau der angezeigte Text
        for i, stueck in enumerate(stuecke := entwurf_als_text(e)):
            n = await bot.send_message(JAN, stueck, parse_mode=ParseMode.HTML,
                                       link_preview_options=LinkPreviewOptions(is_disabled=True),
                                       reply_markup=knoepfe if i == len(stuecke) - 1 else None)
            gemeldet.entwurf_merken(n.message_id, e["id"])
    gemeldet.angezeigt[e["id"]] = e["fingerabdruck"]


async def pruefen(context: ContextTypes.DEFAULT_TYPE) -> None:
    geaendert = False

    # Verfall zuerst: Was abgelaufen ist, wird nicht mehr gezeigt und nie ausgeführt. Gemeldet wird aus erledigt/
    # (nicht aus dem Rückgabewert), damit die Meldung nach einem Netzfehler in der nächsten Runde nachkommt.
    freigabe.verfallen_lassen()
    neu_abgelaufen = [e for e in freigabe.abgelaufene() if e["id"] not in gemeldet.listen["abgelaufen"]]
    if neu_abgelaufen:
        await senden(context, mit_absender(ZENTRALE, verfall_text(neu_abgelaufen, freigabe.VERFALL_TAGE)))
        for e in neu_abgelaufen:
            gemeldet.listen["abgelaufen"].add(e["id"])
            gemeldet.angezeigt.pop(e["id"], None)
        geaendert = True

    offene = offene_fuer_jan()
    for e in offene:
        if e["id"] in gemeldet.angezeigt:
            continue
        await entwurf_zeigen(context.bot, e)
        geaendert = True

    jetzt = datetime.now().astimezone()
    if text := erinnerung_text([freigabe.alter_stunden(e, jetzt) for e in offene], jetzt, gemeldet.erinnert,
                               freigabe.VERFALL_TAGE):
        await senden(context, mit_absender(ZENTRALE, text), knoepfe=InlineKeyboardMarkup(
            [[InlineKeyboardButton(b, callback_data=d) for b, d in zeile] for zeile in ERINNERUNG_KNOEPFE]))
        gemeldet.erinnert = jetzt.date().isoformat()
        geaendert = True

    for e in freigabe.erledigte():
        if e.get("ausgefuehrt") and e["id"] not in gemeldet.listen["ausgefuehrt"] and freigabe.in_der_zentrale(e):
            wort = "Ausgeführt" if e.get("erfolgreich") else "Hat nicht geklappt"
            await senden(context, mit_absender(e["agent"], f"{wort}: {e['titel']}\n{e.get('ausfuehrung', '')}"))
            gemeldet.listen["ausgefuehrt"].add(e["id"])
            geaendert = True

    for e in freigabe.unklare():
        if e["id"] not in gemeldet.listen["unklar"]:
            logger.warning("Unklare Ausführung %s (%s)", e["id"], e["agent"])
            await senden(context, mit_absender(e["agent"], unklar_text(e["titel"])))
            gemeldet.listen["unklar"].add(e["id"])
            geaendert = True

    for a in auftraege.neue():  # Aufträge von Agent an Agent: Jan Bescheid geben, Empfänger starten
        if weitergabe_beachten(a) and a["id"] not in gemeldet.listen["weitergaben"]:
            dienst_da = a["agent"] in AGENTEN and (UNIT_DIR / f"{a['agent']}.service").exists()
            logger.info("Weitergabe %s: %s -> %s (Dienst da: %s)", a["id"], a["von"], a["agent"], dienst_da)
            if text := weitergabe_text(a, dienst_da):
                await senden(context, text)
            await agent_starten(a["agent"])
            gemeldet.listen["weitergaben"].add(a["id"])
            geaendert = True

    for a in auftraege.erledigte():
        if a["id"] not in gemeldet.listen["auftraege"]:
            # Feedback: die Zusammenfassung kommt als Meldung; Zurückgezogenes: Jan hat selbst gestoppt
            if (a["agent"] == FEEDBACK and a.get("quelle") == "feedback" and a["status"] == "erledigt") \
                    or a["status"] == "zurueckgezogen":
                gemeldet.listen["auftraege"].add(a["id"])
                geaendert = True
                continue
            if nur_freigabe_verweis(a):  # der Entwurf kommt selbst, mit Freigeben/Ändern/Ablehnen (Jan, 28.10.)
                logger.info("Ergebnis %s nicht gesendet, verweist nur auf die Freigabe", a["id"])
                gemeldet.listen["auftraege"].add(a["id"])
                geaendert = True
                continue
            nachrichten = await mit_dateien(context, a["agent"], auftrag_nachricht(a), a.get("ergebnis_dateien", []),
                                            ergebnis_knoepfe(a))
            for n in nachrichten:  # auch eine Antwort auf die Datei setzt die Sitzung fort
                gemeldet.nachricht_merken(n.message_id, a["id"])
            gemeldet.listen["auftraege"].add(a["id"])
            geaendert = True

    await meldungen_senden(context)
    schnell["pause"] = False  # die Runde kam durch: der schnelle Takt darf wieder

    stand, stufe = aktuelle_stufe()
    if stufe != gemeldet.stufe:
        if text := stufe_text(gemeldet.stufe, stufe, stand, verbrauch.zeit_text):
            await senden(context, text)
        logger.info("Stufe %s -> %s", gemeldet.stufe, stufe)
        gemeldet.stufe = stufe
        geaendert = True

    if geaendert:
        gemeldet.speichern()


async def meldungen_senden(context: ContextTypes.DEFAULT_TYPE) -> None:
    """Alle Meldungen aus neu/, älteste zuerst, unter der Sendesperre (beide Takte rufen das auf).

    Erst nach erfolgreichem Senden nach gesendet/, sonst nächster Versuch. Ein Fehler geht nach oben und hält den
    schnellen Takt an, bis die 30-Sekunden-Runde wieder durchkommt (schnell["pause"])."""
    async with sendesperre:
        geaendert = False
        try:
            for m in meldungen.neue():
                gespraech = meldungen.ist_gespraech(m)
                if gespraech:  # Lernkarten sind länger als drei Punkte (Jan 28.12.2026, logik.gespraech_html)
                    with sprachpruefung.ausnahmen("laenge"):
                        nachrichten = await meldung_schicken(context, m)
                else:
                    nachrichten = await meldung_schicken(context, m)
                gesendet = meldungen.als_gesendet(m["id"])
                tippen_beenden(m["agent"])
                if meldungen.nimmt_antwort(m):
                    for n in nachrichten:
                        gemeldet.meldung_merken(n.message_id, m["id"])
                    geaendert = True
                if gespraech:
                    gemeldet.gespraech_merken(m["id"], gesendet["gesendet"])
                    geaendert = True
        except Exception:
            schnell["pause"] = True
            raise
        finally:  # auch nach einem Fehler: was schon gesendet ist, bleibt gemerkt
            if geaendert:
                gemeldet.speichern()


async def meldung_schicken(context: ContextTypes.DEFAULT_TYPE, m: dict) -> list:
    stuecke = mit_absender(m["agent"], m["text"], gespraech=meldungen.ist_gespraech(m))
    return await mit_dateien(context, m["agent"], stuecke, m.get("dateien", []), knopf_leiste(m))


async def meldungen_schnell(context: ContextTypes.DEFAULT_TYPE) -> None:
    """Schneller Takt (MELDUNG_INTERVALL): im Leerlauf nur ein Blick in neu/. Sendet gerade jemand, nichts tun."""
    if schnell["pause"] or sendesperre.locked() or not meldungen.wartet():
        return
    try:
        await meldungen_senden(context)
    except Exception as f:  # eine Zeile ins Log; die 30-Sekunden-Runde versucht es wieder und meldet wie bisher
        logger.warning("Meldung im schnellen Takt nicht gesendet, nächster Versuch in der 30-Sekunden-Runde: %s",
                       str(f)[:200])


async def pflegen(context: ContextTypes.DEFAULT_TYPE) -> None:
    """Stößt die stündliche Kontrolle an und wartet nicht auf ihr Ende."""
    proc = await asyncio.create_subprocess_exec(*PFLEGE_BEFEHL, stdout=asyncio.subprocess.DEVNULL,
                                                stderr=asyncio.subprocess.PIPE)
    _, err = await proc.communicate()
    if proc.returncode != 0:  # meist: der letzte Lauf arbeitet noch
        logger.warning("Pflege nicht gestartet: %s", err.decode(errors="replace").strip()[:200])


async def fehler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    if ist_netzfehler(context.error):  # die Bibliothek wiederholt selbst: eine Zeile, kein Traceback
        logger.warning("Netzfehler: %s", str(context.error)[:200])
        return
    logger.error("Fehler: %s", context.error, exc_info=context.error)


def main() -> None:
    app = (Application.builder().token(cfg["TELEGRAM_BOT_TOKEN"])
           .rate_limiter(sprachpruefung.Sprachpruefung(sprache.JAN, logger)).build())
    jan = filters.Chat(chat_id=JAN)
    app.add_handler(MessageHandler(~jan, fremd))
    app.add_handler(CommandHandler(["start", "menue", "menu"], start, filters=jan))
    app.add_handler(CommandHandler("hilfe", hilfe, filters=jan))
    app.add_handler(CommandHandler("status", status, filters=jan))
    app.add_handler(CommandHandler("verbrauch", verbrauch_befehl, filters=jan))
    app.add_handler(CommandHandler("pc", pc, filters=jan))
    app.add_handler(CommandHandler("weiter", weiter, filters=jan))
    app.add_handler(CommandHandler("verwerfen", verwerfen, filters=jan))
    app.add_handler(MessageHandler(jan & (filters.Document.ALL | filters.PHOTO), datei_empfangen))
    app.add_handler(MessageHandler(jan & filters.COMMAND, auftrag_befehl))
    app.add_handler(MessageHandler(jan & filters.TEXT, text_ohne_befehl))
    app.add_handler(CallbackQueryHandler(knopf))
    app.add_error_handler(fehler)
    app.job_queue.run_repeating(pruefen, interval=PRUEF_INTERVALL, first=5)
    app.job_queue.run_repeating(meldungen_schnell, interval=MELDUNG_INTERVALL, first=10, job_kwargs=MELDUNG_JOB)
    app.job_queue.run_repeating(pflegen, interval=PFLEGE_INTERVALL, first=60)
    logger.info("Zentrale startet")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
