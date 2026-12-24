"""Nächtliche Sicherung: Programme auf Jans privates GitHub-Repo (Jan 27.10.2026), Daten verschlüsselt auf den
Projektserver (daten.py, Jan 24.12.2026). Beide laufen unabhängig voneinander.

Schiebt main zum Remote „sicherung“ (Deploy-Key ~/.ssh/github_sicherung, Host-Alias github-sicherung) und prüft,
dass GitHub danach denselben Stand hat. Schlägt etwas fehl, entsteht ein Vorgang (agentkit.vorgaenge).
Nur committete Stände werden gesichert; data/ und .env sind nicht im Repo und gehen nie nach GitHub.
Aufruf (Timer sicherung.timer, oder von Hand): python3 /home/agent/agenten/shared/sicherung/sicherung.py
"""

import json
import subprocess
import sys
import time
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parent))  # agentkit liegt in shared/

from agentkit import _ablage, log, vorgaenge  # noqa: E402
from sicherung import daten  # noqa: E402

AGENT = "sicherung"
REPO = HIER.parent.parent
REMOTE = "sicherung"
ZWEIG = "main"
ZEITLIMIT_S = 300
STAND = HIER / "stand.json"  # Zeitpunkt der letzten geglückten Sicherung je Art, shared/pflege prüft das Alter
logger = log.hole_logger(HIER, AGENT)


def _git(repo: Path, *args: str, laufen=subprocess.run) -> subprocess.CompletedProcess:
    return laufen(["git", "-C", str(repo), *args], capture_output=True, text=True, timeout=ZEITLIMIT_S)


def sichern(repo: Path = REPO, laufen=subprocess.run) -> tuple[bool, str]:
    """Push nach GitHub und Abgleich. Rückgabe (ok, Text für Log bzw. Meldung)."""
    try:
        lokal = _git(repo, "rev-parse", ZWEIG, laufen=laufen)
        if lokal.returncode != 0:
            return False, f"Lokaler Stand von {ZWEIG} nicht lesbar: {lokal.stderr.strip()}"
        stand = lokal.stdout.strip()
        push = _git(repo, "push", "--porcelain", REMOTE, f"{ZWEIG}:{ZWEIG}", laufen=laufen)
        if push.returncode != 0:
            return False, f"git push fehlgeschlagen: {(push.stderr or push.stdout).strip()[-500:]}"
        fern = _git(repo, "ls-remote", REMOTE, f"refs/heads/{ZWEIG}", laufen=laufen)
        if fern.returncode != 0:
            return False, f"Abgleich mit GitHub fehlgeschlagen: {fern.stderr.strip()[-500:]}"
        fern_stand = fern.stdout.split()[0] if fern.stdout.split() else ""
        if fern_stand != stand:
            return False, f"GitHub hat {fern_stand[:7] or 'nichts'}, der Server {stand[:7]}"
    except subprocess.TimeoutExpired:
        return False, f"Zeitüberschreitung nach {ZEITLIMIT_S} s"
    except OSError as e:
        return False, f"git nicht ausführbar: {e}"
    return True, f"GitHub auf Stand {stand[:7]}"


def vermerken(art: str, stand_datei: Path | None = None, jetzt: float | None = None) -> None:
    """Zeitpunkt einer geglückten Sicherung festhalten (art: 'github', 'daten', 'rueckspielprobe')."""
    stand_datei = stand_datei or STAND
    try:
        stand = json.loads(stand_datei.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        stand = {}
    _ablage.schreibe(stand_datei, {**stand, art: jetzt or time.time()})


TEXTE = {  # Art -> (Titel, was fehlt) bei einem Fehlschlag
    "github": ("Die Sicherung der Programme hat nicht geklappt", "Auf dem Server ist alles da, es fehlt nur die neueste Kopie."),
    "daten": ("Die Sicherung der Daten hat nicht geklappt", "Auf dem Server ist alles da, es fehlt nur die neueste Kopie."),
}


def main(basis: Path | None = None, stand_datei: Path | None = None, arten=None) -> int:
    for art, sicherer in (arten or (("github", sichern), ("daten", daten.sichern))):
        ok, text = sicherer()
        if ok:
            logger.info("Sicherung %s ok: %s", art, text)
            vermerken(art, stand_datei)
            vorgaenge.behoben(f"sicherung:{art}", "Die Sicherung hat wieder geklappt.", basis)
            continue
        logger.error("Sicherung %s fehlgeschlagen: %s", art, text)
        titel, was = TEXTE[art]
        vorgaenge.stoerung(f"sicherung:{art}", titel, was, "Ich versuche es in der nächsten Nacht wieder.",
                           details=text, basis=basis)
    return 0  # die Vorgänge sind angelegt; ein Fehler hier fällt an ausfall@


if __name__ == "__main__":
    sys.exit(main())
