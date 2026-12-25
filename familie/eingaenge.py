"""Ablage der Eingänge: data/eingang/<id>/eingang.json, Anhänge daneben in dateien/. Nichts geht bei einem Absturz verloren.

Status: "offen" (noch nicht ausgewertet) -> "senden" (im Handbuch, Antwort steht fest) -> "fertig", oder "fehler".
Der Bot verarbeitet alle, auch die, die der Timer-Lauf aus Mails anlegt.
"""

import json
import os
import re
import time
from datetime import datetime
from pathlib import Path

ID = re.compile(r"\d{8}-\d{6}-\d{6}")  # Zeit bis zur Mikrosekunde: Namen sortiert = Reihenfolge des Eingangs
LESBAR = (".jpg", ".jpeg", ".png", ".webp", ".gif", ".pdf", ".txt")


def anlegen(basis: Path, quelle: str, person: str, text: str = "", **mehr) -> dict:
    while True:
        jetzt = datetime.now()
        e = {"id": f"{jetzt:%Y%m%d-%H%M%S-%f}", "quelle": quelle, "person": person, "text": text, "status": "offen",
             "versuche": 0, "ab": 0, "erstellt": jetzt.isoformat(timespec="seconds"), **mehr}
        try:
            ordner(basis, e["id"]).mkdir(parents=True)
        except FileExistsError:  # Bot und Timer-Lauf in derselben Mikrosekunde
            continue
        speichern(basis, e)
        return e


def ordner(basis: Path, eingang_id: str) -> Path:
    """Ordner der Anhänge. Nur ihn darf Claude lesen, nicht eingang.json (dort stehen ungekürzte Kontonummern)."""
    if not ID.fullmatch(eingang_id):
        raise ValueError(f"ungültige Kennung {eingang_id!r}")
    return basis / eingang_id / "dateien"


def speichern(basis: Path, e: dict) -> None:
    ziel = ordner(basis, e["id"]).parent / "eingang.json"
    neu = ziel.with_suffix(".neu")
    with open(os.open(neu, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
        json.dump(e, f, ensure_ascii=False, indent=1)
    neu.replace(ziel)


def lesen(basis: Path, eingang_id: str) -> dict | None:
    try:
        return json.loads((ordner(basis, eingang_id).parent / "eingang.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def wartende(basis: Path, jetzt: float | None = None) -> list[dict]:
    """Offene und noch nicht zugestellte Eingänge, die dran sind (ab), älteste zuerst."""
    jetzt = time.time() if jetzt is None else jetzt
    alle = (lesen(basis, p.name) for p in sorted(basis.glob("*")) if ID.fullmatch(p.name))
    return [e for e in alle if e and e["status"] in ("offen", "senden") and e.get("ab", 0) <= jetzt]


def dateien(basis: Path, eingang_id: str) -> list[Path]:
    o = ordner(basis, eingang_id)
    return sorted(p for p in o.iterdir() if p.suffix.lower() in LESBAR) if o.is_dir() else []


def sicherer_name(name: str, ersatz: str) -> str:
    return re.sub(r"[^\w.\-]", "_", Path(name or "").name).lstrip(".")[-100:] or ersatz
