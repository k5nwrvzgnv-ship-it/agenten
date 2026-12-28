"""Gemeinsame Hilfen für die datei-basierten Warteschlangen (ein JSON pro Eintrag).

Schreiben läuft immer über eine temporäre Datei und os.replace, damit nie eine
halb geschriebene Datei gelesen wird. Verschieben nach erledigt/ läuft über
os.rename: Das klappt nur einmal, ein Eintrag kann also nicht doppelt
abgeschlossen werden.
"""

import json
import logging
import os
import re
import secrets
from datetime import datetime
from pathlib import Path

ID_MUSTER = re.compile(r"^\d{8}-\d{6}-[a-z]+-[0-9a-f]{6}$")
AGENT_MUSTER = re.compile(r"^[a-z]+$")
MAX_ANHANG_BYTES = 50 * 1024 * 1024  # mehr nimmt die Bot-Schnittstelle von Telegram nicht an
MELDER = "zentrale"  # Absender der Meldung über einen unlesbaren Eintrag (Systemnachricht)
logger = logging.getLogger("agentkit.ablage")


class AblageFehler(Exception):
    pass


def jetzt() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def neue_id(agent: str) -> str:
    """JJJJMMTT-HHMMSS-<agent>-<6 Hexziffern>. Die ersten fünf sind die Mikrosekunden: Einträge desselben Agenten aus
    derselben Sekunde behalten so ihre Reihenfolge (die Warteschlangen sortieren nach dem Namen). Die letzte ist Zufall."""
    pruefe_agent(agent)
    zeit = datetime.now()
    return f"{zeit:%Y%m%d-%H%M%S}-{agent}-{zeit.microsecond:05x}{secrets.token_hex(1)[0]}"


def pruefe_agent(agent: str) -> None:
    if not AGENT_MUSTER.match(agent):
        raise AblageFehler(f"Ungültiger Agent-Name: {agent!r}")


def pruefe_id(eintrag_id: str) -> None:
    # IDs kommen später auch aus Telegram-Knöpfen: nur das bekannte Format zulassen,
    # damit niemand Pfade wie ../../ unterschieben kann.
    if not ID_MUSTER.match(eintrag_id):
        raise AblageFehler(f"Ungültige ID: {eintrag_id!r}")


def pruefe_dienst(agent: str, dienst: str | None) -> None:
    """Dienst eines Agenten: <agent> oder <agent>-<wort> (z. B. uni-lernen), die Zentrale startet ihn."""
    if dienst is not None and not re.fullmatch(rf"{re.escape(agent)}(-[a-z]+)?", dienst):
        raise AblageFehler(f"Ungültiger Dienst für {agent}: {dienst!r}")


def ordner(basis: Path, name: str) -> Path:
    pfad = basis / name
    pfad.mkdir(parents=True, exist_ok=True)
    return pfad


def schreibe(pfad: Path, daten: dict) -> None:
    tmp = pfad.with_name(f".{pfad.name}.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(daten, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, pfad)


def lies(pfad: Path) -> dict:
    return json.loads(pfad.read_text(encoding="utf-8"))


def liste(verzeichnis: Path, agent: str | None = None) -> list[dict]:
    """Alle Einträge eines Ordners, älteste zuerst, optional nur für einen Agenten.

    Eine unlesbare Datei hält die Warteschlange nicht an: Sie wird nach kaputt/ gelegt und einmal gemeldet
    (siehe beiseitelegen). Eine Datei, die zwischen Auflisten und Lesen verschoben wurde, zählt nicht mehr.
    """
    eintraege = []
    for pfad in sorted(verzeichnis.glob("*.json")):
        try:
            daten = lies(pfad)
            if not isinstance(daten, dict):
                raise ValueError("kein JSON-Objekt")
        except FileNotFoundError:
            continue  # gerade von einem anderen Prozess abgeschlossen
        except (ValueError, OSError) as f:  # JSONDecodeError und UnicodeDecodeError sind ValueError
            beiseitelegen(pfad, f)
            continue
        if agent is None or daten.get("agent") == agent:
            eintraege.append(daten)
    return eintraege


def beiseitelegen(pfad: Path, grund: Exception) -> None:
    """Unlesbaren Eintrag nach <ordner>/kaputt/ verschieben und Jan einmal melden (nur Dateiname, kein Inhalt).

    Das Verschieben klappt nur einmal, darum gibt es auch nur eine Meldung. Die Meldung geht in die Meldungen
    derselben Instanz (<instanz>/meldungen neben <instanz>/<warteschlange>/<ordner>).
    """
    ziel = pfad.parent / "kaputt"
    try:
        ziel.mkdir(exist_ok=True)
        os.rename(pfad, ziel / pfad.name)
    except FileNotFoundError:
        return  # ein anderer Prozess war schneller und meldet
    except OSError as f:
        logger.error("Unlesbarer Eintrag %s ließ sich nicht beiseitelegen: %s", pfad, f)
        return
    logger.error("Unlesbarer Eintrag %s nach kaputt/ gelegt: %s", pfad, grund)
    schlange = f"{pfad.parent.parent.name}/{pfad.parent.name}"
    try:
        eintrag_id = neue_id(MELDER)
        schreibe(ordner(pfad.parent.parent.parent / "meldungen", "neu") / f"{eintrag_id}.json", {
            "id": eintrag_id, "agent": MELDER,
            "text": f"In der Warteschlange {schlange} lag ein Eintrag, den ich nicht lesen konnte. Ich habe ihn "
                    f"beiseitegelegt, alles andere läuft weiter. Die Datei {pfad.name} liegt am PC im Ordner kaputt.",
            "dateien": [], "knoepfe": [], "dienst": None, "erstellt": jetzt(), "gesendet": None,
        })
    except OSError as f:
        logger.error("Meldung zum unlesbaren Eintrag %s nicht angelegt: %s", pfad.name, f)


def abschliessen(von: Path, nach: Path, eintrag_id: str, aenderungen: dict) -> dict:
    """Verschiebt einen Eintrag von `von` nach `nach` und ergänzt `aenderungen`."""
    pruefe_id(eintrag_id)
    quelle = von / f"{eintrag_id}.json"
    zwischen = nach / f".{eintrag_id}.json.inarbeit"
    try:
        os.rename(quelle, zwischen)
    except FileNotFoundError:
        raise AblageFehler(f"{eintrag_id} ist nicht (mehr) offen") from None
    daten = lies(zwischen)
    daten.update(aenderungen)
    schreibe(nach / f"{eintrag_id}.json", daten)
    zwischen.unlink()
    return daten


def anhaenge_pruefen(agent_dir: Path, dateien) -> list[str]:
    """Dateien, die ein Agent Jan schicken will: Pfade relativ zum Agent-Ordner.

    Nur echte Dateien im eigenen Agent-Ordner, nichts Verstecktes (.env, .venv/),
    höchstens MAX_ANHANG_BYTES. Die Zentrale prüft vor dem Senden noch einmal.
    """
    wurzel = agent_dir.resolve()
    pfade = []
    for datei in map(Path, dateien):
        pfad = (agent_dir / datei).resolve()  # absolute Pfade bleiben absolut
        if not pfad.is_relative_to(wurzel):
            raise AblageFehler(f"Datei liegt nicht im Agent-Ordner: {datei}")
        relativ = pfad.relative_to(wurzel)
        if any(teil.startswith(".") for teil in relativ.parts):
            raise AblageFehler(f"Versteckte Datei: {datei}")
        if not pfad.is_file():
            raise AblageFehler(f"Datei fehlt: {datei}")
        if pfad.stat().st_size > MAX_ANHANG_BYTES:
            raise AblageFehler(f"Datei größer als {MAX_ANHANG_BYTES // 2**20} MB: {datei}")
        pfade.append(relativ.as_posix())
    return pfade
