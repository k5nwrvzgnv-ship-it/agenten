"""Nächtlicher voller Prüflauf (Jan 28.11.2026).

Der Git-Hook testet nur die Bereiche der Dateien im Commit (auswahl.py). Was dabei durchrutscht (ein Ordner
lädt Code aus einem anderen, unzuverlässige Tests), fängt dieser Lauf: ./pruefen.sh ohne Angaben, mit derselben
Sperre wie commit.sh, damit nie zwei Prüfläufe gleichzeitig Speicher fressen. Nicht grün -> Meldung an Jan
mit den Fehlerzeilen. Aufruf (Timer pruefung.timer, oder von Hand): python3 shared/pruefung/nacht.py
"""

import fcntl
import subprocess
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parent))  # agentkit liegt in shared/

from agentkit import log, meldungen  # noqa: E402

AGENT = "pruefung"
REPO = HIER.parent.parent
SPERRE = REPO / ".git" / "commit.sperre"
ZEITLIMIT_S = 30 * 60
MAX_ZEICHEN = 3000  # passt sicher in eine Telegram-Nachricht
logger = log.hole_logger(HIER, AGENT)


def fehlerauszug(ausgabe: str, max_zeichen: int = MAX_ZEICHEN) -> str:
    """Alles außer den ok-Zeilen (Fehler mit ihren Details), gekürzt auf max_zeichen."""
    zeilen = [z for z in ausgabe.splitlines() if not z.startswith("ok ") and z.strip()]
    text = "\n".join(zeilen)
    if len(text) > max_zeichen:
        text = text[:max_zeichen].rsplit("\n", 1)[0] + "\n[gekürzt, ganzer Lauf im Log]"
    return text


def pruefen(repo: Path = REPO, laufen=subprocess.run) -> tuple[bool, str]:
    """Voller Lauf von pruefen.sh: (grün?, Ausgabe)."""
    try:
        ergebnis = laufen([str(repo / "pruefen.sh")], cwd=repo, capture_output=True, text=True,
                          timeout=ZEITLIMIT_S)
    except subprocess.TimeoutExpired:
        return False, f"pruefen.sh nach {ZEITLIMIT_S // 60} Minuten abgebrochen"
    return ergebnis.returncode == 0, ergebnis.stdout + ergebnis.stderr


def main(melden=meldungen.melden, laufen=subprocess.run, sperre: Path = SPERRE) -> int:
    with open(sperre, "a") as datei:
        fcntl.flock(datei, fcntl.LOCK_EX)  # wartet, bis ein laufender Commit fertig ist
        gruen, ausgabe = pruefen(laufen=laufen)
    if gruen:
        logger.info("Nachtlauf: alles grün")
        return 0
    logger.error("Nachtlauf nicht grün:\n%s", ausgabe)
    melden(AGENT, "Nächtliche Prüfung nicht grün:\n" + fehlerauszug(ausgabe))
    return 0  # Jan ist informiert; ein Fehler hier (Meldung nicht möglich) fällt an ausfall@


if __name__ == "__main__":
    sys.exit(main())
