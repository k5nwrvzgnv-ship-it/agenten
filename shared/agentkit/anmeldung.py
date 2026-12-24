"""Zustand der Claude-Anmeldung, über die alle Agenten laufen ([konto] quelle in einstellungen.toml).

Anlass: Vom 09. bis 14.12.2026 war die Anmeldung abgelaufen. Jeder Lauf scheiterte sofort, kleinanzeigen versuchte es
3.101-mal, und niemand sagte Jan, was zu tun ist.

claude_lauf ruft auf:
- pausiert_bis(konto): Steht die Anmeldung still? Dann starten zeitgesteuerte Läufe nicht. Der Abstand zwischen zwei
  Versuchen wächst von 5 Minuten bis 1 Stunde. Aufträge von Jan und Lia laufen immer an und zählen als Versuch.
- misslungen(konto, grund) und geklappt(konto): führen den Stand in verbrauch/anmeldung.json und den Vorgang.
shared/pflege ruft ablauf_pruefen() auf: Der Vorgang entsteht 14 Tage bevor der Zugang endet.

Hier werden nie Zugangsdaten gelesen oder geschrieben, nur das Ablaufdatum daneben.
"""

import json
import logging
import re
import time
from datetime import datetime
from pathlib import Path

from . import _ablage, config, verbrauch, vorgaenge

logger = logging.getLogger("agentkit.anmeldung")
DATEI = verbrauch.DATEI.with_name("anmeldung.json")
LOGIN_DATEI = Path.home() / ".claude" / ".credentials.json"
ENV_DATEI = config.KONTINGENT_DIR / ".env"
TOKEN_BIS = "CLAUDE_TOKEN_BIS"  # in shared/.env, JJJJ-MM-TT: Ende des Tokens aus `claude setup-token`
MUSTER = re.compile(r"OAuth session expired|Failed to authenticate|disabled Claude subscription access|Invalid API key"
                    r"|Login expired|Login reached its time limit|Please run /login|OAuth token (?:has expired|revoked)"
                    r"|authentication_error", re.IGNORECASE)
ERSTER_ABSTAND_S, MAX_ABSTAND_S = 300, 3600
WARNEN_TAGE = 14
GESCHEITERT, ABLAUF = "claude:anmeldung", "claude:ablauf"
TUN = "Melde dich neu an. Den Befehl dafür gibt dir ein Chat am PC."


def ist_fehler(ok: bool, tokens: int, text: str) -> bool:
    """Ist dieser Lauf an der Anmeldung gescheitert? Nur ohne verbrauchte Tokens: Sonst hat Claude gearbeitet und der
    Text stammt aus einer Antwort."""
    return not ok and not tokens and bool(MUSTER.search(text or ""))


def _lies(datei: Path) -> dict:
    try:
        stand = json.loads(datei.read_text(encoding="utf-8"))
        return stand if isinstance(stand, dict) else {}
    except (OSError, ValueError):
        return {}


def pausiert_bis(konto: str, jetzt: float | None = None, datei: Path | None = None) -> float | None:
    """Zeitpunkt des nächsten Versuchs, solange er in der Zukunft liegt. Der Stand eines anderen Kontos zählt nicht."""
    stand = _lies(datei or DATEI)
    bis = stand.get("naechster") if stand.get("konto") == konto else None
    return bis if bis and bis > (jetzt or time.time()) else None


def misslungen(konto: str, grund: str, jetzt: float | None = None, datei: Path | None = None,
               basis: Path | None = None) -> float:
    """Fehlversuch festhalten. Gibt den Zeitpunkt des nächsten Versuchs zurück."""
    jetzt, datei = jetzt or time.time(), datei or DATEI
    alt = _lies(datei)
    if alt.get("konto") != konto:
        alt = {}
    versuche = alt.get("versuche", 0) + 1
    naechster = jetzt + min(ERSTER_ABSTAND_S * 2 ** min(versuche - 1, 10), MAX_ABSTAND_S)
    datei.parent.mkdir(parents=True, exist_ok=True)
    _ablage.schreibe(datei, {"konto": konto, "seit": alt.get("seit", jetzt), "versuche": versuche,
                             "naechster": naechster})
    vorgaenge.stoerung(GESCHEITERT, "Claude nimmt die Anmeldung nicht mehr an",
                       "Alles, was Claude braucht, steht still. Mails und Suchen warten, es geht nichts verloren.",
                       TUN, details=f"Konto {konto}, Versuch {versuche}: {grund[:300]}", basis=basis)
    return naechster


def geklappt(konto: str, datei: Path | None = None, basis: Path | None = None) -> None:
    """Nach jedem guten Lauf. Tut nur etwas, wenn vorher etwas stand."""
    datei = datei or DATEI
    if not datei.exists():
        return
    datei.unlink(missing_ok=True)
    vorgaenge.behoben(GESCHEITERT, "Claude arbeitet wieder.", basis=basis)


def ende(konto: str, login_datei: Path | None = None, env_datei: Path | None = None) -> datetime | None:
    """Wann endet der Zugang? None, wenn es nicht bekannt ist."""
    try:
        if konto == "login":
            ms = _lies(login_datei or LOGIN_DATEI).get("claudeAiOauth", {}).get("refreshTokenExpiresAt")
            return datetime.fromtimestamp(ms / 1000).astimezone() if ms else None
        wert = config.lies_env(env_datei or ENV_DATEI).get(TOKEN_BIS, "")
        return datetime.fromisoformat(wert).astimezone() if wert else None
    except (TypeError, ValueError, AttributeError, config.ConfigFehler) as f:
        logger.warning("Ende der Anmeldung (%s) nicht lesbar: %s", konto, type(f).__name__)
        return None


def ablauf_pruefen(konto: str, jetzt: datetime | None = None, bis: datetime | None = None,
                   basis: Path | None = None) -> bool:
    """Vorgang öffnen, wenn der Zugang in höchstens WARNEN_TAGE endet, sonst schließen. True: Es ist bald so weit."""
    jetzt = jetzt or datetime.now().astimezone()
    bis = bis or ende(konto)
    if bis is None:
        return False
    if (bis - jetzt).days >= WARNEN_TAGE:
        vorgaenge.behoben(ABLAUF, f"Die Anmeldung gilt jetzt bis {bis:%d.%m.%Y}.", basis=basis)
        return False
    vorgaenge.stoerung(ABLAUF, f"Die Anmeldung bei Claude endet am {bis:%d.%m.} um {bis:%H:%M} Uhr",
                       "Danach steht alles still, was Claude braucht.", TUN, details=f"Konto {konto}", basis=basis)
    return True
