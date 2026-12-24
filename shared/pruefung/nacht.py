"""Nächtlicher voller Prüflauf (Jan 28.11.2026).

Der Git-Hook testet nur die Bereiche der Dateien im Commit (auswahl.py). Was dabei durchrutscht (ein Ordner
lädt Code aus einem anderen, unzuverlässige Tests), fängt dieser Lauf: ./pruefen.sh ohne Angaben, mit derselben
Sperre wie commit.sh, damit nie zwei Prüfläufe gleichzeitig Speicher fressen. Je rotem Teil ein Vorgang
(agentkit.vorgaenge): Bis 24.12.2026 kam jede Nacht dieselbe gekürzte Meldung, drei neue Fehler gingen darin unter. Aufruf (Timer pruefung.timer, oder von Hand): python3 shared/pruefung/nacht.py
"""

import fcntl
import re
import subprocess
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parent))  # agentkit liegt in shared/

from agentkit import log, vorgaenge  # noqa: E402

AGENT = "pruefung"
REPO = HIER.parent.parent
SPERRE = REPO / ".git" / "commit.sperre"
ZEITLIMIT_S = 30 * 60
ABBRUCH = "pruefung:abbruch"
UMLAUTE = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"})
logger = log.hole_logger(HIER, AGENT)


def schluessel(teil: str) -> str:
    """'Tests lia/chat' -> 'pruefung:tests-lia-chat'"""
    return "pruefung:" + re.sub(r"[^a-z0-9]+", "-", teil.lower().translate(UMLAUTE)).strip("-")[:80]


def rote_teile(ausgabe: str) -> dict[str, str]:
    """{'Tests lia/chat': Ausgabe bis zum nächsten Teil}. Leer, wenn keine FEHLER-Zeile vorkommt."""
    teile, aktuell = {}, None
    for zeile in ausgabe.splitlines():
        if zeile.startswith("FEHLER  "):
            aktuell = zeile[8:].strip()
            teile[aktuell] = [zeile]
        elif re.match(r"ok {6}|NICHT GRÜN|ALLES GRÜN", zeile):
            aktuell = None
        elif aktuell:
            teile[aktuell].append(zeile)
    return {name: "\n".join(zeilen) for name, zeilen in teile.items()}


def festhalten(gruen: bool, ausgabe: str, basis: Path | None = None) -> None:
    """Je rotem Teil ein Vorgang. Jeder Teil, der wieder grün ist, schließt seinen."""
    rot = {} if gruen else rote_teile(ausgabe)
    if not gruen and not rot:
        vorgaenge.stoerung(ABBRUCH, "Die nächtliche Prüfung ist nicht fertig geworden",
                           "Ob alles in Ordnung ist, weiß ich deshalb gerade nicht.", "Heute Nacht prüfe ich erneut.",
                           details=ausgabe, basis=basis)
        return  # nichts geprüft, also auch nichts als behoben schließen
    for teil, auszug in rot.items():
        name = teil.removeprefix("Tests ")
        vorgaenge.stoerung(schluessel(teil), f"Die nächtliche Prüfung findet ein Problem bei „{name}“",
                           "Im Alltag merkst du davon meist nichts, aber eine Änderung passt dort nicht.",
                           "Ich suche die Ursache und schicke dir einen Vorschlag.", details=auszug, diagnose=True,
                           basis=basis)
    noch_rot = {schluessel(teil) for teil in rot}
    for v in vorgaenge.offene(basis):
        if v["schluessel"].startswith("pruefung:") and v["schluessel"] not in noch_rot:
            vorgaenge.behoben(v["schluessel"], "Die nächtliche Prüfung ist dort wieder grün.", basis)


def pruefen(repo: Path = REPO, laufen=subprocess.run) -> tuple[bool, str]:
    """Voller Lauf von pruefen.sh: (grün?, Ausgabe)."""
    try:
        ergebnis = laufen([str(repo / "pruefen.sh")], cwd=repo, capture_output=True, text=True,
                          timeout=ZEITLIMIT_S)
    except subprocess.TimeoutExpired:
        return False, f"pruefen.sh nach {ZEITLIMIT_S // 60} Minuten abgebrochen"
    return ergebnis.returncode == 0, ergebnis.stdout + ergebnis.stderr


def main(laufen=subprocess.run, sperre: Path = SPERRE, basis: Path | None = None) -> int:
    with open(sperre, "a") as datei:
        fcntl.flock(datei, fcntl.LOCK_EX)  # wartet, bis ein laufender Commit fertig ist
        gruen, ausgabe = pruefen(laufen=laufen)
    if gruen:
        logger.info("Nachtlauf: alles grün")
    else:
        logger.error("Nachtlauf nicht grün:\n%s", ausgabe)
    festhalten(gruen, ausgabe, basis)
    return 0  # der Vorgang ist angelegt; ein Fehler hier fällt an ausfall@


if __name__ == "__main__":
    sys.exit(main())
