"""Einrichten Schritt für Schritt: fragt nach den Zugängen, prüft jeden sofort und schreibt sie nach familie/.env (chmod 600).

Aufruf auf dem Server:  cd ~/agenten/familie && .venv/bin/python einrichten.py
Beliebig oft wiederholbar. Enter überspringt einen Schritt und behält den alten Wert. Geheimes erscheint nicht am Bildschirm.
Installiert nichts und startet nichts.
"""

import getpass
import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import date, timedelta
from pathlib import Path

from agentkit import config, imap, kalender

import kalendersicht as ks
from telegram_api import Telegram, TelegramFehler

HIER = Path(__file__).resolve().parent
ENV = HIER / ".env"
WURZEL = HIER.parent


def speichern(werte: dict[str, str], pfad: Path = ENV) -> None:
    """Alle Werte schreiben, Rechte von Anfang an 600. Zeilenumbrüche in Werten sind nicht erlaubt."""
    if any("\n" in w for w in werte.values()):
        raise ValueError("Zeilenumbruch in einem Wert")
    neu = pfad.with_name(".env.neu")
    with open(os.open(neu, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
        f.write("# Angelegt von einrichten.py, Bedeutung siehe .env.example\n" + "".join(f"{k}={w}\n" for k, w in werte.items()))
    neu.replace(pfad)


def fragen(text: str, geheim: bool = False) -> str:
    return (getpass.getpass if geheim else input)(f"{text}: ").strip()


def schritt(titel: str) -> None:
    print(f"\n== {titel}")


def telegram(werte: dict) -> None:
    schritt("1. Telegram")
    print("In Telegram @BotFather öffnen: /newbot anlegen, dann /setprivacy, den neuen Bot wählen, Disable.\n"
          "Ohne Disable sieht er in der Gruppe keine Fotos.")
    if token := fragen("Token des neuen Bots (Enter: behalten)", geheim=True):
        ich = Telegram(token).api("getMe")
        if not ich.get("can_read_all_group_messages"):
            print("Achtung: /setprivacy steht noch auf Enable. Bitte umstellen, sonst sieht er die Fotos nicht.")
        werte["FAMILIE_BOT_TOKEN"] = token
        print(f"Gefunden: @{ich['username']}")
    if not werte.get("FAMILIE_BOT_TOKEN"):
        return
    ids = {"Jan": config.lies_env(WURZEL / "shared" / ".env").get("TELEGRAM_CHAT_ID"),
           "Lia": config.lies_env(WURZEL / "lia" / "instanz" / ".env").get("TELEGRAM_CHAT_ID")}
    werte["FAMILIE_NUTZER"] = ",".join(f"{n}:{i}" for n, i in ids.items() if i)
    print(f"Freigeschaltet: {', '.join(n for n, i in ids.items() if i)} (Nummern aus euren beiden Zentralen)")
    if werte.get("FAMILIE_CHAT_ID") and not fragen("Gruppe ist eingetragen. Neu suchen? (j/Enter)"):
        return
    fragen("Jetzt eine Gruppe mit euch beiden und dem Bot anlegen, dort „Hallo“ schreiben, dann hier Enter")
    tg, bekannt = Telegram(werte["FAMILIE_BOT_TOKEN"]), {int(i) for i in ids.values() if i}
    for _ in range(12):
        for u in tg.api("getUpdates", timeout=5, zeit_s=15):
            m = u.get("message") or {}
            if (m.get("chat") or {}).get("type") in ("group", "supergroup") and (m.get("from") or {}).get("id") in bekannt:
                werte["FAMILIE_CHAT_ID"] = str(m["chat"]["id"])
                print(f"Gruppe gefunden: {m['chat'].get('title')}")
                return
        time.sleep(1)
    print("Keine Nachricht gefunden. Ist der Bot in der Gruppe? Danach dieses Programm noch einmal starten.")


def claude(werte: dict) -> None:
    schritt("2. Claude")
    print("Auf platform.claude.com ein Konto mit Guthaben, dort einen eigenen Schlüssel „familie“ anlegen.\n"
          "Dort auch ein Ausgabenlimit setzen. Hier gilt zusätzlich das Monatslimit aus shared/einstellungen.toml.")
    if not (key := fragen("API-Schlüssel (Enter: behalten)", geheim=True)):
        return
    anfrage = urllib.request.Request("https://api.anthropic.com/v1/models?limit=1",
                                     headers={"x-api-key": key, "anthropic-version": "2023-06-01"})
    try:
        with urllib.request.urlopen(anfrage, timeout=30) as r:
            json.load(r)
    except urllib.error.HTTPError as f:
        print(f"Der Schlüssel wird nicht angenommen (HTTP {f.code}), nicht gespeichert.")
        return
    werte["ANTHROPIC_API_KEY"] = key
    print("Schlüssel geht.")


def kalender_lesen(werte: dict) -> None:
    schritt("3. Kalender lesen")
    print("iPhone, Kalender-App: Kalender „Familie“ anlegen und für die andere Person freigeben. Dann über das i neben dem\n"
          "Kalender „Öffentlicher Kalender“ einschalten und den Link kopieren. Wer den Link hat, kann mitlesen: nicht weitergeben.")
    for wer, schluessel in (("Familie", "KALENDER_FAMILIE"), ("Lia", "KALENDER_LIA"), ("Jan", "KALENDER_JAN")):
        zusatz = " oder Enter: der aus deiner Zentrale" if wer == "Jan" else ""
        if not (link := fragen(f"Link Kalender {wer} (Enter: behalten{zusatz})", geheim=True)):
            continue
        heute = date.today()
        try:
            n = len(kalender.termine(ks.mitternacht(heute), ks.mitternacht(heute + timedelta(days=60)), [link]))
        except Exception as f:  # noqa: BLE001 - jeder Grund heißt: Link nicht speichern
            print(f"Nicht lesbar ({type(f).__name__}), nicht gespeichert.")
            continue
        werte[schluessel] = link
        print(f"Geht, {n} Termine in den nächsten 60 Tagen.")
    print("Aus euren eigenen Kalendern zeigt der Assistent der anderen Person nur „belegt“.")
    if titel := fragen("Wessen Titel dürfen beide sehen? Zum Beispiel Jan,Lia (Enter: behalten, keine)"):
        werte["KALENDER_TITEL"] = titel
    werte.setdefault("BUNDESLAND", "BE")
    if land := fragen(f"Bundesland für Ferien und Feiertage (Enter: {werte['BUNDESLAND']})"):
        werte["BUNDESLAND"] = land.upper()


def kalender_schreiben(werte: dict) -> None:
    schritt("4. In den Familienkalender eintragen")
    print("Auf account.apple.com unter „App-spezifische Passwörter“ eins namens „familie“ erzeugen.")
    if not (apple := fragen("Apple-Adresse (Enter: behalten)")):
        return
    kennwort = fragen("App-spezifisches Passwort", geheim=True)
    name = fragen("Name des Kalenders (Enter: Familie)") or "Familie"
    try:
        kalender.kalender_finden((apple, kennwort), name)
    except kalender.KalenderFehler as f:
        print(f"Geht nicht: {f}")
        return
    werte.update(ICLOUD_APPLE_ID=apple, ICLOUD_APP_PASSWORT=kennwort, ICLOUD_KALENDER=name)
    print(f"Kalender „{name}“ gefunden.")


def postfach(werte: dict) -> None:
    schritt("5. Familienpostfach (kann warten)")
    print("Bei All-Inkl ein neues Postfach nur für den Assistenten anlegen. Dorthin leitet ihr Mails weiter.")
    if not (nutzer := fragen("Adresse des Postfachs (Enter: überspringen)")):
        return
    host, kennwort = fragen("IMAP-Server (steht im KAS)"), fragen("Kennwort", geheim=True)
    try:
        imap.suchen(host, 993, nutzer, kennwort, "INBOX", max_mails=1)
    except Exception as f:  # noqa: BLE001 - jeder Grund heißt: nicht speichern
        print(f"Anmeldung geht nicht ({type(f).__name__}), nicht gespeichert.")
        return
    werte.update(IMAP_HOST=host, IMAP_PORT="993", IMAP_NUTZER=nutzer, IMAP_KENNWORT=kennwort)
    print("Anmeldung geht. Von welchen Adressen darf ich lesen? Alles andere bleibt ungelesen.")
    if von := fragen("Zum Beispiel jan@x.de=Jan, lia@y.de=Lia, @kita-z.de=Kita"):
        werte["FAMILIE_MAIL_VON"] = von


def main() -> int:
    werte = config.lies_env(ENV)
    for teil in (telegram, claude, kalender_lesen, kalender_schreiben, postfach):
        try:
            teil(werte)
        except TelegramFehler as f:
            print(f"Telegram: {f}")
        finally:
            speichern(werte)  # nach jedem Schritt, ein Abbruch verliert nichts
    fehlt = [k for k in ("FAMILIE_BOT_TOKEN", "FAMILIE_CHAT_ID", "FAMILIE_NUTZER", "ANTHROPIC_API_KEY") if not werte.get(k)]
    print("\nFehlt noch: " + ", ".join(fehlt) if fehlt else "\nAlles Nötige ist da. Sag im Chat Bescheid, dann starte ich die Dienste.")
    return 1 if fehlt else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (KeyboardInterrupt, EOFError):
        print("\nAbgebrochen. Was schon geprüft war, ist gespeichert.")
