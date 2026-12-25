"""Agent familie, Timer-Lauf (familie.service, 8, 13 und 19 Uhr). Der Bot selbst ist gruppe.py.

Ein Lauf: 1. Aufträge aus Jans Zentrale (/familie) an die Gruppe weiterreichen, 2. neue Mails aus dem Familienpostfach
als Eingänge ablegen, 3. an Fristen erinnern (7 Tage und 1 Tag vorher, ohne Claude), 4. sonntags ab 18 Uhr das Briefing.
Eingänge wertet nur der Bot aus. So schreibt immer derselbe Prozess die Antworten.
"""

import json
import shutil
import sys
import time
from datetime import datetime
from email.utils import parseaddr
from html import escape

from agentkit import auftraege, config, imap, log

import briefing
import eingaenge
import handbuch as hb
from gruppe import AGENT, HIER, Bot
from telegram_api import Telegram, TelegramFehler

MAIL = ("IMAP_HOST", "IMAP_NUTZER", "IMAP_KENNWORT")
MAX_FREMDE = 5  # so viele unbekannte Absender nennt eine Nachricht
logger = log.hole_logger(HIER, AGENT)


def absender_lesen(wert: str) -> list[tuple[str, str]]:
    """'jan@x.de=Jan, @kita.de=Kita' -> [('jan@x.de', 'Jan'), ('@kita.de', 'Kita')], alles klein."""
    paare = (teil.strip().partition("=") for teil in (wert or "").split(","))
    return [(a.strip().lower(), name.strip()) for a, _, name in paare if "@" in a and name.strip()]


def absender_name(von: str, erlaubt: list[tuple[str, str]]) -> str | None:
    adresse = parseaddr(von)[1].lower()
    return next((name for muster, name in erlaubt
                 if adresse == muster or (muster.startswith("@") and adresse.endswith(muster))), None)


def zentrale_auftraege(bot: Bot, neue=lambda: auftraege.neue(AGENT), abschliessen=auftraege.abschliessen) -> None:
    for a in neue():
        e = eingaenge.anlegen(bot.eingang, "zentrale", "Jan", a["text"], herkunft="Jan über die Zentrale", ab=time.time() + 120)
        for pfad in a.get("dateien") or []:
            quelle = HIER / pfad
            if quelle.suffix.lower() in eingaenge.LESBAR:
                shutil.copy2(quelle, eingaenge.ordner(bot.eingang, e["id"]) / eingaenge.sicherer_name(quelle.name, "datei"))
        eingaenge.speichern(bot.eingang, {**e, "ab": 0})  # jetzt sieht ihn der Bot, mit allen Dateien (nach einem Absturz spätestens nach 2 Minuten)
        abschliessen(a["id"], "Liegt in der Familiengruppe. Die Antwort kommt dort, damit Lia sie auch sieht.")


def mails_holen(bot: Bot, holen=imap.neue_mails) -> None:
    """Weitergeleitete Mails werden Eingänge. Unbekannte Absender liest niemand aus, die Gruppe erfährt nur, dass etwas da ist."""
    if not all(bot.cfg.get(k) for k in MAIL):
        return
    erlaubt, fremd = absender_lesen(bot.cfg.get("FAMILIE_MAIL_VON", "")), []
    for m in holen(bot.cfg["IMAP_HOST"], int(bot.cfg.get("IMAP_PORT") or 993), bot.cfg["IMAP_NUTZER"],
                   bot.cfg["IMAP_KENNWORT"], bot.daten / "postfach.json", mit_roh=True):
        name = absender_name(m["von"], erlaubt)
        if name is None:
            fremd.append(f"{parseaddr(m['von'])[1]}: {m['betreff'][:80]}")
            continue
        e = eingaenge.anlegen(bot.eingang, "mail", name, f"Betreff: {m['betreff']}\n\n{m['wortlaut']}",
                              herkunft=f"Mail „{m['betreff'][:60]}“ vom {m['datum'][:10]}", ab=time.time() + 120)
        geholt = imap.anhaenge_speichern(m["roh"], eingaenge.ordner(bot.eingang, e["id"]), eingaenge.LESBAR)
        eingaenge.speichern(bot.eingang, {**e, "ab": 0})
        logger.info("Mail als Eingang %s, %d von %d Anhängen", e["id"], len(geholt), len(m["anhaenge"]))
    if fremd:
        mehr = f"\nund {len(fremd) - MAX_FREMDE} weitere" if len(fremd) > MAX_FREMDE else ""
        bot.tg.senden(bot.gruppe, "Im Familienpostfach liegt Post von Absendern, die ich nicht kenne. Ich habe sie nicht gelesen.\n"
                      + escape("\n".join(f"- {f}" for f in fremd[:MAX_FREMDE]) + mehr, False))


def erinnern(bot: Bot) -> None:
    """Gemeinsames in die Gruppe, Privates nur an die Person. Klappt das Senden nicht, gilt es als nicht erinnert."""
    heute = bot.jetzt().date()
    person_id = {name: nr for nr, name in bot.nutzer.items()}
    with hb.bearbeiten(bot.handbuch) as d:
        dran = hb.erinnern(d, heute)
        for nur in dict.fromkeys(f["nur"] for f in dran):
            zeilen = [f"- {hb.tag_text(f['bis'], heute)}: {f['was']}" + (f". {f['schritt']}" if f["schritt"] else "")
                      + f" ({f['zustaendig'] or 'wer?'})" for f in dran if f["nur"] == nur]
            text = "Das ist bald fällig:\n" + escape("\n".join(zeilen), False) + "\n\nErledigt? Antworte einfach kurz."
            bot.tg.senden(person_id[nur] if nur else bot.gruppe, text)
            logger.info("Erinnert an %d Fristen", len(zeilen))


def briefing_senden(bot: Bot) -> None:
    datei = bot.daten / "briefing.json"
    letztes = json.loads(datei.read_text())["sonntag"] if datei.exists() else None
    if not briefing.dran(bot.jetzt(), letztes):
        return
    bot.tg.senden(bot.gruppe, bot.briefing_text())
    datei.write_text(json.dumps({"sonntag": briefing.sonntag_zu(bot.jetzt())}))
    logger.info("Briefing gesendet")


def main() -> int:
    cfg = config.lade_config(HIER, pflicht=("FAMILIE_BOT_TOKEN", "FAMILIE_CHAT_ID", "FAMILIE_NUTZER"))
    bot = Bot(cfg, Telegram(cfg["FAMILIE_BOT_TOKEN"]), logger=logger, jetzt=datetime.now)
    fehler = 0
    for schritt in (zentrale_auftraege, mails_holen, erinnern, briefing_senden):
        try:
            schritt(bot)
        except TelegramFehler as f:
            logger.warning("%s: %s", schritt.__name__, f)  # nächster Lauf versucht es wieder
            fehler += 1
        except Exception:  # noqa: BLE001 - ein Schritt soll die anderen nicht aufhalten
            logger.exception("Schritt %s", schritt.__name__)
            fehler += 1
    return 1 if fehler else 0  # Fehler: ausfall@ meldet es Jan


if __name__ == "__main__":
    sys.exit(main())
