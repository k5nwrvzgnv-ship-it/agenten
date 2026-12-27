"""Nächtliche Sicherung der Daten, die nicht im Git liegen: verschlüsselt mit restic auf den Projektserver
(Jan 24.12.2026, docs/selbstpflege-plan.md B).

restic verschlüsselt schon hier. Auf dem Projektserver liegen nur unlesbare Blöcke. Das Kennwort steht in
shared/sicherung/.env (chmod 600) und muss zusätzlich bei Jan liegen: Ohne Kennwort ist die Sicherung wertlos.

Nicht dabei: Zugangsdaten (.env, die erneuert man nach einem Verlust), virtuelle Umgebungen, Modelle und
Kursmaterial aus Moodle (beides ladbar), der umgezogene Ordner fehlstellenscan, Vinted und kcalbot (Tabu).
Aufruf: über sicherung.py. Von Hand: python3 shared/sicherung/daten.py
"""

import json
import os
import subprocess
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parent))  # agentkit liegt in shared/

from agentkit import config  # noqa: E402

HAUPT = HIER.parent.parent
HEIM = Path.home()
LIA = HEIM / "Lia"  # Lias Arbeitsordner für Claude Code, gebaut von lia/schule (Jans Okay 27.12.2026)
RESTIC = HEIM / ".local" / "bin" / "restic"
ZIEL = "sftp:neurolign-neu:sicherung-agenten"
KENNWORT = "RESTIC_PASSWORD"
QUELLEN = (HAUPT, LIA, HEIM / ".claude" / "projects" / "-home-agent-agenten" / "memory",
           *sorted(p for p in (HEIM / ".config" / "systemd" / "user").glob("*.*") if "vinted" not in p.name and p.is_file()))
OHNE = (".env", ".env.*", "credentials*.json", "token*.json", "cookies*", "browser-profile", "*.pem", "*.key",
        ".venv", "node_modules", "__pycache__", "*.pyc", ".ruff_cache", "*.lock", "*.sperre",
        "*.gguf", "*.safetensors", "*.onnx", "*.pt",
        f"{HAUPT}/.git", f"{HAUPT}/fehlstellenscan", f"{HAUPT}/uni/data/kurse", f"{HAUPT}/uni/data/modelle",
        f"{HAUPT}/.claude/worktrees")  # lia/.claude/worktrees bleibt drin: dort liegt Arbeit, die nicht in main ist
# Ausnahme von *.key: Bei Lia sind das Keynote-Präsentationen vom Mac, keine Schlüssel. Muss nach OHNE stehen.
DOCH = (f"!{LIA}/**/*.key",)
BEHALTEN = ("--keep-daily", "7", "--keep-weekly", "4", "--keep-monthly", "6",
            "--keep-tag", "rueckspielprobe")  # diesen Stand holt rueckspielprobe.sh auf dem Mac
ZEITLIMIT_S = 1500


class SicherungFehler(Exception):
    pass


def umgebung(env_datei: Path | None = None) -> dict[str, str]:
    kennwort = config.lies_env(env_datei or HIER / ".env").get(KENNWORT, "")
    if len(kennwort) < 20:
        raise SicherungFehler(f"{KENNWORT} fehlt in shared/sicherung/.env")
    # GOMAXPROCS und GOGC halten restic klein, der Server hat keinen Platz für einen Speicherberg
    return {**os.environ, KENNWORT: kennwort, "RESTIC_REPOSITORY": ZIEL, "GOMAXPROCS": "2", "GOGC": "20"}


def restic(*args: str, env: dict | None = None, laufen=subprocess.run) -> str:
    r = laufen([str(RESTIC), *args], env=env or umgebung(), capture_output=True, text=True, timeout=ZEITLIMIT_S)
    if r.returncode != 0:
        raise SicherungFehler(f"restic {args[0]}: Code {r.returncode}: {(r.stderr or r.stdout).strip()[-400:]}")
    return r.stdout


def ausschluesse() -> list[str]:
    return [teil for muster in (*OHNE, *DOCH) for teil in ("--exclude", muster)]


def sichern(laufen=restic) -> tuple[bool, str]:
    """Sichern, alte Stände ausdünnen, Stichprobe zurücklesen. Rückgabe (ok, Text für Log bzw. Vorgang)."""
    try:
        aus = laufen("backup", "--json", "--quiet", "--host", "agenten", "--tag", "nacht", *ausschluesse(),
                     *(str(q) for q in QUELLEN if q.exists()))
        ende = json.loads(aus.strip().splitlines()[-1])
        laufen("forget", "--tag", "nacht", *BEHALTEN, "--prune")
        laufen("check", "--read-data-subset=5%")
        return True, f"{ende['total_files_processed']} Dateien, {ende['data_added'] / 1e6:.0f} MB neu, geprüft"
    except (SicherungFehler, config.ConfigFehler, OSError, subprocess.TimeoutExpired) as f:
        return False, f"{type(f).__name__}: {f}"
    except (ValueError, KeyError, IndexError) as f:
        return False, f"Antwort von restic nicht verstanden: {type(f).__name__}"


if __name__ == "__main__":
    ok, text = sichern()
    print(text)
    sys.exit(0 if ok else 1)
