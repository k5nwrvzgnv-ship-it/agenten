"""Fragen und Rückmeldungen beim Lernen: Ablage ohne Netz und ohne agentkit, denn auch das Portal benutzt sie.

Jan schreibt zu einem Schritt der Grundlage frei etwas (Frage, eigene Erklärung, Kritik). Der Eintrag kommt ins Gespräch
des Themas und als Auftrag in die Warteschlange. Der Dienst uni-tutor (tutor.py) beantwortet ihn dort.

data/lernen/<modul>/gespraeche/<thema>.json:
  {"eintraege": [{"id", "zeit", "weg": "telegram|portal", "schritt", "text", "stand": "wartet|fertig|fehler", "antwort",
                  "quellen": [...], "aktion"}]}
data/lernen/tutor/warteschlange/<id>.json: {"id", "modul", "thema"}; uni-tutor.path startet damit den Dienst.
"""

import fcntl
import re
import secrets
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

import lernmodell

ORDNER, WARTESCHLANGE = "gespraeche", "tutor/warteschlange"
ID = re.compile(r"^\d{8}-\d{6}-[0-9a-f]{6}$")
MAX_TEXT = 4000
AUFHEBEN = 60  # Einträge je Thema


@contextmanager
def sperre(ordner: Path):
    """Portal und Lernhilfe schreiben dieselbe Datei, nie gleichzeitig."""
    ordner.mkdir(parents=True, exist_ok=True)
    with open(ordner / ".lock", "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield


def _datei(lernen: Path, modul: str, thema: str) -> Path:
    return Path(lernen) / modul / ORDNER / f"{thema}.json"


def lesen(lernen: Path, modul: str, thema: str) -> list[dict]:
    return lernmodell.lies_json(_datei(lernen, modul, thema), {"eintraege": []}).get("eintraege", [])


def eintrag(lernen: Path, modul: str, thema: str, kennung: str) -> dict | None:
    return next((e for e in lesen(lernen, modul, thema) if e["id"] == kennung), None)


def anlegen(lernen: Path, modul: str, thema: str, schritt: str, text: str, weg: str, jetzt: datetime) -> str:
    """Eintrag und Auftrag anlegen, gibt die ID zurück. modul und thema prüft der Aufrufer."""
    kennung = f"{jetzt:%Y%m%d-%H%M%S}-{secrets.token_hex(3)}"
    datei = _datei(lernen, modul, thema)
    with sperre(datei.parent):
        alle = lesen(lernen, modul, thema)
        alle.append({"id": kennung, "zeit": jetzt.isoformat(timespec="seconds"), "weg": weg, "schritt": schritt,
                     "text": text.strip()[:MAX_TEXT], "stand": "wartet", "antwort": None, "quellen": [], "aktion": None})
        lernmodell.schreibe_json(datei, {"eintraege": alle[-AUFHEBEN:]})
    schlange = Path(lernen) / WARTESCHLANGE
    schlange.mkdir(parents=True, exist_ok=True)
    lernmodell.schreibe_json(schlange / f"{kennung}.json", {"id": kennung, "modul": modul, "thema": thema})
    return kennung


def ergaenzen(lernen: Path, modul: str, thema: str, kennung: str, **felder) -> dict | None:
    datei = _datei(lernen, modul, thema)
    with sperre(datei.parent):
        alle = lesen(lernen, modul, thema)
        treffer = next((e for e in alle if e["id"] == kennung), None)
        if treffer is not None:
            treffer.update(felder)
            lernmodell.schreibe_json(datei, {"eintraege": alle})
    return treffer


def wartende(lernen: Path) -> list[Path]:
    return sorted(p for p in (Path(lernen) / WARTESCHLANGE).glob("*.json") if ID.match(p.stem))
