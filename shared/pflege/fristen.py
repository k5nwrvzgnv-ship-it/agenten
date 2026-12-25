"""Aufräumen nach festen Fristen, einmal am Tag, nur Python (docs/selbstpflege-plan.md D).

Zwei Riegel:
- Solange keine Rückspielprobe der Datensicherung geglückt ist (shared/sicherung/stand.json, Feld rueckspielprobe),
  wird nichts gelöscht.
- Gelöscht wird nur, was in ARTEN steht. Eine neue Art oder eine kürzere Frist braucht Jans Okay.
"""

import json
import logging
import os
import re
import shutil
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

HIER = Path(__file__).resolve().parent
SICHERUNG_STAND = HIER.parent / "sicherung" / "stand.json"
GELAUFEN = HIER / "data" / "fristen.json"
MAX_SEKUNDEN = 600  # je Durchgang, der Rest folgt am nächsten Tag
logger = logging.getLogger("pflege")


@dataclass(frozen=True)
class Art:
    name: str
    ordner: Path
    muster: str  # regulärer Ausdruck für den ganzen Namen, nur direkt in ordner
    tage: float
    nur: Callable[[Path], bool] | None = None  # zusätzliche Prüfung des Inhalts


def nur_agentenlauf(datei: Path) -> bool:
    """Protokoll eines Laufs von claude_lauf. Jans eigene Chats liegen im selben Ordner (entrypoint claude-desktop,
    cli) und bleiben, ebenso alles ohne Angabe."""
    try:
        return set(re.findall(rb'"entrypoint":\s*"([^"]*)"', datei.read_bytes())) == {b"sdk-cli"}
    except OSError:
        return False


PROJEKTE = Path.home() / ".claude" / "projects"
ARTEN = (
    # Namen, wie sie Pythons tempfile vergibt: Reste aus Testläufen (bis 24.12.2026 je Lauf 469 Stück)
    Art("Testreste", Path("/tmp"), r"tmp[a-z0-9_]{8}", 1),
    # Kennzahlen jedes Laufs stehen in verbrauch/laeufe.jsonl
    Art("Protokolle kleinanzeigen", PROJEKTE / "-home-agent-agenten-kleinanzeigen", r"[0-9a-f-]{36}\.jsonl", 14,
        nur_agentenlauf),
    Art("Arbeitsbäume der Pflege", Path.home() / ".cache" / "agenten-pflege", r"[0-9]{8}-[0-9]{6}-vorgang-[0-9a-f]{6}", 1),
)


def in_benutzung() -> set[str]:
    """Pfade, die ein eigener Prozess gerade offen hat oder in denen er steht."""
    offen = set()
    for proc in Path("/proc").glob("[0-9]*"):
        for verweis in ("cwd", *(f"fd/{n}" for n in _namen(proc / "fd"))):
            try:
                offen.add(os.readlink(proc / verweis))
            except OSError:
                pass
    return offen


def _namen(ordner: Path) -> list[str]:
    try:
        return os.listdir(ordner)
    except OSError:
        return []


def faellig(art: Art, jetzt: float, offen: set[str]):
    """Einträge einer Art, deren Frist um ist: eigene, kein Verweis, von niemandem benutzt."""
    if not art.ordner.is_dir():
        return
    benutzt = {str(art.ordner / Path(p).relative_to(art.ordner).parts[0]) for p in offen
               if p.startswith(f"{art.ordner}/")}
    with os.scandir(art.ordner) as eintraege:
        for e in eintraege:
            if not re.fullmatch(art.muster, e.name) or e.is_symlink() or e.path in benutzt:
                continue
            s = e.stat(follow_symlinks=False)
            if s.st_uid != os.getuid() or jetzt - s.st_mtime <= art.tage * 86400:
                continue
            if art.nur is None or art.nur(Path(e.path)):
                yield Path(e.path)


def aufraeumen(arten=ARTEN, jetzt: float | None = None, stand_datei: Path = SICHERUNG_STAND, gelaufen: Path = GELAUFEN,
               offen=in_benutzung, max_sekunden: float = MAX_SEKUNDEN) -> dict[str, int] | None:
    """Einmal am Tag. Rückgabe: gelöschte Einträge je Art, None wenn heute nichts zu tun oder noch gesperrt ist."""
    jetzt = jetzt or time.time()
    if not _lies(stand_datei).get("rueckspielprobe"):
        logger.info("Aufräumen gesperrt: noch keine geglückte Rückspielprobe")
        return None
    if jetzt - _lies(gelaufen).get("zeit", 0) < 20 * 3600:
        return None
    ende, benutzt, anzahl = time.monotonic() + max_sekunden, offen(), {}
    for art in arten:
        for pfad in faellig(art, jetzt, benutzt):
            if time.monotonic() > ende:
                break
            if pfad.is_dir():
                shutil.rmtree(pfad, ignore_errors=True)
            else:
                pfad.unlink(missing_ok=True)
            anzahl[art.name] = anzahl.get(art.name, 0) + 1
    gelaufen.parent.mkdir(parents=True, exist_ok=True)
    gelaufen.write_text(json.dumps({"zeit": jetzt, "anzahl": anzahl}, ensure_ascii=False), encoding="utf-8")
    logger.info("Aufgeräumt: %s", anzahl or "nichts fällig")
    return anzahl


def _lies(datei: Path) -> dict:
    try:
        return json.loads(datei.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
