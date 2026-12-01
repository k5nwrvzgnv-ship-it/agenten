"""Neubau des Zeichnungssatzes für Rüdiger (gruppe.py), Jan 01.12.2026: im eigenen Speicher-Scope, ohne STEP.

Einziger Prozessaufruf des Gruppen-Bots: fester Befehl (systemd-run ... -m konstruktion.bauen), ohne Shell. Aus
der Gruppe kommt nur die Version (geprüfte Zahlen) als JSON-Datei im Zielordner, nichts davon steht im Befehl.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

HIER = Path(__file__).resolve().parents[1]
SPEICHER = "2500M"
ZEIT_S = 45 * 60


def befehl(ziel: Path, pruefen: bool) -> list[str]:
    return (["systemd-run", "--user", "--scope", "-q", "-p", f"MemoryMax={SPEICHER}",
             str(HIER / ".venv" / "bin" / "python"), "-m", "konstruktion.bauen", "--ohne-step",
             "--werte", str(ziel / "version.json"), "--aus", str(ziel)] + (["--pruefen"] if pruefen else []))


def bauen(version: dict, ziel: Path, pruefen: bool) -> tuple[int, str]:
    """Version nach ziel/version.json, dann konstruktion.bauen. Rückgabe (Code, letzte Ausgabe); 3 = Prüfung
    durchgefallen (ziel/pruefung.json), -1 = Zeit abgelaufen."""
    ziel.mkdir(parents=True, exist_ok=True)
    (ziel / "version.json").write_text(json.dumps(version, ensure_ascii=False, indent=1), encoding="utf-8")
    umgebung = {**os.environ, "XDG_RUNTIME_DIR": os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}"}
    try:
        r = subprocess.run(befehl(ziel, pruefen), cwd=HIER, capture_output=True, text=True, timeout=ZEIT_S,
                           env=umgebung)
    except subprocess.TimeoutExpired:
        return -1, f"nach {ZEIT_S // 60} Minuten abgebrochen"
    return r.returncode, (r.stdout + r.stderr)[-2000:]
