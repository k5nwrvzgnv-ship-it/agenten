"""Meldung an Jan, wenn ein systemd-Dienst fehlschlägt.

Jede Unit trägt `OnFailure=ausfall@%n.service`. systemd startet dann
`python3 -m agentkit.ausfall <unit>` (Dienstvorlage shared/systemd/ausfall@.service).

- Schickt direkt über die Telegram-Schnittstelle (nur Bordmittel, Token aus shared/.env), damit
  die Meldung auch ankommt, wenn die Zentrale selbst ausgefallen ist. Linkvorschau aus.
- Klappt das nicht, landet die Meldung in shared/meldungen/, die Zentrale schickt sie später.
- Jeder Ausfall ist ein Vorgang (agentkit.vorgaenge, Schlüssel dienst:<unit>). Nur der erste schickt eine Nachricht,
  weitere zählen mit. shared/pflege schließt ihn, sobald die Unit wieder sauber gelaufen ist. Bis 24.12.2026 kam
  stattdessen alle 6 Stunden dieselbe Meldung.
- Nachts wartet die Nachricht bis zum Morgen. Ausnahme ist die Zentrale: Fällt sie aus, meldet sonst niemand etwas.
- Kurz und ohne Technik (Jan 22.10.): "Zentrale · Störung" (Absender wie alle Systemnachrichten), welcher Dienst,
  Grund in Worten, was zu tun ist. Journal-Zeilen
  stehen nicht in der Meldung, die liest ein Chat am Server (journalctl --user -u <unit>).
- Sprachregel (docs/sprache/sprachregel.md): Befunde von agentkit.sprache ohne Inhalt ins Journal.

Grenze: Dienste mit Restart=on-failure (agentenzentrale) gelten erst als fehlgeschlagen, wenn
systemd das Neustarten aufgibt. Einzelne Abstürze mit erfolgreichem Neustart meldet das nicht.
"""

import json
import subprocess
import sys
import urllib.parse
import urllib.request
from datetime import datetime
from html import escape
from pathlib import Path

from . import _ablage, meldungen, sprache, vorgaenge
from .config import SHARED_DIR, lies_env

ZENTRALE_UNIT = "agentenzentrale.service"
KOPF = "<b>Zentrale</b> · Störung\n"
GRUENDE = {
    "oom-kill": "zu wenig Arbeitsspeicher",
    "timeout": "hat zu lange gebraucht",
    "exit-code": "mit einem Fehler beendet",
    "signal": "abgebrochen",
    "core-dump": "abgestürzt",
    "watchdog": "reagiert nicht mehr",
    "start-limit-hit": "startet immer wieder neu und wurde angehalten",
    "resources": "konnte nicht starten",
}


def agent_aus_unit(unit: str) -> str:
    """'uni-transkript.service' -> 'uni', 'agentenzentrale.service' -> 'agentenzentrale'."""
    name = unit.split(".", 1)[0].split("-", 1)[0].split("@", 1)[0]
    return name if _ablage.AGENT_MUSTER.match(name) else "ausfall"


def text(unit: str, ergebnis: str) -> str:
    """'uni-transkript.service', 'oom-kill' -> 'Uni (transkript) ist ausgefallen: zu wenig Arbeitsspeicher. ...'"""
    teile = unit.split(".", 1)[0].split("@", 1)[0].split("-")
    name = teile[0][:1].upper() + teile[0][1:] + (f" ({' '.join(teile[1:])})" if teile[1:] else "")
    grund = GRUENDE.get(ergebnis, "aus unbekanntem Grund")
    return f"{name} ist ausgefallen: {grund}.\nMehr steht am PC. Ich sage Bescheid, wenn es wieder geht."


def _befehl(*args: str) -> str:
    try:
        return subprocess.run(args, capture_output=True, text=True, timeout=30).stdout.strip()
    except (OSError, subprocess.SubprocessError) as f:
        return f"({args[0]} nicht lesbar: {f})"


def telegram_senden(token: str, chat_id: str, nachricht: str) -> None:
    daten = urllib.parse.urlencode({"chat_id": chat_id, "text": nachricht, "parse_mode": "HTML",
                                    "disable_web_page_preview": "true"}).encode()
    with urllib.request.urlopen(f"https://api.telegram.org/bot{token}/sendMessage", daten, timeout=20) as r:
        if not json.loads(r.read()).get("ok"):
            raise OSError("Telegram hat die Nachricht nicht angenommen")


def melden(unit: str, jetzt: datetime | None = None, basis: Path | None = None,
           senden=telegram_senden, env: dict | None = None) -> str:
    """Hält den Ausfall einer Unit fest und meldet den ersten. Gibt zurück, was passiert ist (für Log und Tests)."""
    jetzt = jetzt or datetime.now().astimezone()
    ergebnis = _befehl("systemctl", "--user", "show", "-p", "Result", "--value", unit)
    print(f"Ausfall {unit}: Result={ergebnis or '?'}", file=sys.stderr)  # der genaue Grund steht nur im Journal
    nachricht = text(unit, ergebnis)
    titel, _, rest = nachricht.partition("\n")
    vorgang = vorgaenge.stoerung(f"dienst:{unit.lower()}", titel, rest, details=f"Result={ergebnis}", basis=basis)
    if vorgang["gemeldet"]:
        return "bekannt"
    if vorgaenge.ist_ruhe(jetzt) and unit != ZENTRALE_UNIT:
        return "wartet bis morgens"
    if befunde := sprache.pruefen(nachricht, sprache.JAN):
        print(f"Sprache sendMessage (Störung): {sprache.log_text(befunde)}", file=sys.stderr)
    token = ""
    try:
        env = lies_env(SHARED_DIR / ".env") if env is None else env
        token = env.get("TELEGRAM_BOT_TOKEN", "")
        senden(token, env.get("TELEGRAM_CHAT_ID", ""), KOPF + escape(nachricht, False))
        weg = "telegram"
    except Exception as f:  # noqa: BLE001 – dann eben über die Zentrale
        grund = str(f).replace(token, "<token>") if token else str(f)
        print(f"Direktversand fehlgeschlagen: {type(f).__name__}: {grund}", file=sys.stderr)  # landet im Journal
        meldungen.melden(agent_aus_unit(unit), nachricht)
        weg = "warteschlange"
    vorgaenge.aendern(vorgang["id"], basis, gemeldet=jetzt.isoformat(timespec="seconds"))
    return weg


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Aufruf: python3 -m agentkit.ausfall <unit>")
    print(melden(sys.argv[1]))
