#!/usr/bin/python3
"""Neues Claude-Token für alle Agenten holen, prüfen, eintragen und einschalten. Für Jan, am Mac im Terminal:

    ssh -t agents-user agenten/shared/pflege/token_erneuern.py

Startet `claude setup-token` in einem eigenen, unsichtbaren Terminal. Jan sieht nur den Link zum Anmelden und fügt den Code
von der Seite ein. Das Token wird nie angezeigt: erst ein kurzer Probelauf damit, dann steht es in shared/.env
(CLAUDE_CODE_OAUTH_TOKEN, dazu CLAUDE_TOKEN_BIS), und [konto] quelle in shared/einstellungen.toml wird "token". Geht
vorher etwas schief, bleibt alles, wie es war. Das Token gilt ein Jahr, agentkit.anmeldung erinnert 14 Tage vorher.
"""

import fcntl
import json
import os
import pty
import re
import select
import signal
import struct
import subprocess
import sys
import termios
import time
import tomllib
from datetime import date, timedelta
from pathlib import Path

SHARED = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SHARED))  # agentkit liegt in shared/

from agentkit import claude_lauf  # noqa: E402

CLAUDE = Path.home() / ".local" / "bin" / "claude"
KONTO = Path.home() / ".claude.json"  # hier steht, mit welcher Adresse der Server heute angemeldet ist
VERSUCHE = 3
GILT_TAGE = 364  # ein Jahr, ein Tag Luft
ZEILE_BREIT = 4000  # Link und Token sollen im unsichtbaren Terminal nicht umbrechen
PAUSE_S = 0.5  # so lange kommt nach einem Fund noch der Rest der Ausgabe
STEUERZEICHEN = re.compile(r"\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b\[[0-?]*[ -/]*[@-~]|\x1b[ -/]*[0-~]")
LINK_ZIEL = re.compile(r"\x1b\]8;[^;\x07\x1b]*;(https://[^\x07\x1b]+)")
LINK_TEXT = re.compile(r"https://\S+/oauth/authorize\?\S+")
TOKEN = re.compile(r"sk-ant-oat\d\d-[A-Za-z0-9_-]{60,}")
FEHLER = re.compile(r"(?:OAuth\s*error|Invalid\s*code|Error)[^\n]*|[^\n]*Press\s*Enter\s*to\s*retry", re.IGNORECASE)


class Abbruch(Exception):
    """Es geht nicht weiter. Der Text sagt Jan, warum."""


class Fenster:
    """Ein Programm in einem eigenen Terminal, dessen Ausgabe niemand sieht."""

    def __init__(self, befehl: list[str]):
        self.pid, self.fd = pty.fork()
        if self.pid == 0:
            fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack("HHHH", 60, ZEILE_BREIT, 0, 0))
            os.execvpe(befehl[0], befehl, {**os.environ, "TERM": "xterm-256color"})
        self.roh, self.offen = b"", True

    def lesen(self, sekunden: float) -> None:
        """Alles aufnehmen, was in dieser Zeit kommt."""
        ende = time.monotonic() + sekunden
        while self.offen and (rest := ende - time.monotonic()) > 0:
            if select.select([self.fd], [], [], rest)[0]:
                try:
                    teil = os.read(self.fd, 65536)
                except OSError:  # das Programm ist zu Ende
                    teil = b""
                self.offen = bool(teil)
                self.roh += teil

    def warten(self, finden, sekunden: float):
        """Lesen, bis finden(roh, text) etwas liefert. Danach kurz weiterlesen, damit nichts abgeschnitten ist."""
        ende = time.monotonic() + sekunden
        while True:
            self.lesen(0.2)
            if finden(*self.stand()):
                self.lesen(PAUSE_S)
                return finden(*self.stand())
            if not self.offen or time.monotonic() > ende:
                return None

    def stand(self) -> tuple[str, str]:
        roh = self.roh.decode("utf-8", "replace")
        return roh, STEUERZEICHEN.sub("", roh).replace("\r", "\n")

    def einfuegen(self, text: str) -> None:
        """Wie Einfügen aus der Zwischenablage, danach Enter."""
        os.write(self.fd, b"\x1b[200~" + text.encode() + b"\x1b[201~")
        self.lesen(PAUSE_S)
        self.roh = b""  # ab hier zählt nur die Antwort
        os.write(self.fd, b"\r")

    def schliessen(self) -> None:
        try:
            os.kill(self.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        os.waitpid(self.pid, 0)
        os.close(self.fd)


def link_aus(roh: str, text: str) -> str | None:
    treffer = LINK_ZIEL.findall(roh) or LINK_TEXT.findall(text)
    return max(treffer, key=len) if treffer else None


def token_aus(_: str, text: str) -> str | None:
    treffer = TOKEN.findall(text)
    return max(treffer, key=len) if treffer else None


def adresse(datei: Path = KONTO) -> str:
    try:
        return json.loads(datei.read_text(encoding="utf-8"))["oauthAccount"]["emailAddress"]
    except (OSError, ValueError, KeyError, TypeError):
        return "dem Konto, über das die Agenten laufen"


def code_fragen(fragen=input) -> str:
    while True:
        code = "".join(fragen("3. Code hier einfügen und Enter drücken: ").split())
        if re.fullmatch(r"[^#]+#[^#]+", code):
            return code
        print("   Das ist nicht der ganze Code. Er hat in der Mitte ein #. Bitte noch einmal kopieren.")


def token_holen(claude: Path = CLAUDE, fragen=input) -> str:
    """Einmal durch `claude setup-token`. Gibt das Token zurück."""
    fenster = Fenster([str(claude), "setup-token"])
    try:
        link = fenster.warten(link_aus, 40)
        if not link:
            raise Abbruch("Claude hat keinen Link zum Anmelden gezeigt.")
        fenster.warten(lambda roh, text: re.search(r"Paste\s*code\s*here", text), 10)
        print(f"\n1. Diesen Link im Browser öffnen (Befehlstaste halten und doppelt anklicken, oder kopieren):\n\n{link}\n\n"
              f"2. Mit {adresse()} anmelden, zustimmen und den Code kopieren, den die Seite zeigt.\n", flush=True)
        fenster.einfuegen(code_fragen(fragen))
        print("\nEinen Moment ...", flush=True)
        fenster.warten(lambda roh, text: token_aus(roh, text) or FEHLER.search(text), 90)
        token = token_aus(*fenster.stand())
        if token:
            return token
        fehler = FEHLER.search(fenster.stand()[1])
        raise Abbruch("Claude hat den Code nicht angenommen" + (f" ({fehler.group(0).strip()[:120]})." if fehler else "."))
    finally:
        fenster.schliessen()


def probelauf(token: str, claude: Path = CLAUDE) -> bool:
    """Ein kurzer Lauf, der nur mit diesem Token angemeldet ist."""
    env = {k: v for k, v in os.environ.items() if k not in claude_lauf.FREMDE_ZUGAENGE} | {"CLAUDE_CODE_OAUTH_TOKEN": token}
    try:
        lauf = subprocess.run([str(claude), "-p", "Antworte nur mit dem Wort OK.", "--model", "haiku", "--output-format", "json",
                               "--tools", ""], env=env, cwd="/tmp", capture_output=True, text=True, timeout=180)
        return lauf.returncode == 0 and json.loads(lauf.stdout).get("is_error") is False
    except (ValueError, AttributeError, subprocess.TimeoutExpired):
        return False


def _ablegen(datei: Path, text: str, rechte: int) -> None:
    neu = datei.with_name(datei.name + ".neu")
    with os.fdopen(os.open(neu, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, rechte), "w", encoding="utf-8") as f:
        f.write(text)
    os.chmod(neu, rechte)
    os.replace(neu, datei)


def eintragen(token: str, datei: Path, bis: date) -> None:
    """Token und Ablauf in die .env, jede andere Zeile bleibt."""
    werte = {"CLAUDE_CODE_OAUTH_TOKEN": token, "CLAUDE_TOKEN_BIS": bis.isoformat()}
    zeilen = datei.read_text(encoding="utf-8").splitlines() if datei.exists() else []
    bleibt = [z for z in zeilen if z.split("=", 1)[0].removeprefix("export ").strip() not in werte]
    _ablegen(datei, "\n".join(bleibt + [f"{k}={v}" for k, v in werte.items()]) + "\n", 0o600)


def einschalten(datei: Path) -> None:
    """[konto] quelle = "token", alles andere bleibt."""
    text = datei.read_text(encoding="utf-8")
    neu = re.sub(r'(?m)^(\[konto\]\n(?:(?!\[).*\n)*?quelle\s*=\s*)"[^"]*"', r'\1"token"', text, count=1)
    if tomllib.loads(neu) != (soll := tomllib.loads(text)) | {"konto": soll["konto"] | {"quelle": "token"}}:
        raise Abbruch("[konto] quelle in einstellungen.toml ließ sich nicht umstellen. Das Token ist eingetragen.")
    _ablegen(datei, neu, datei.stat().st_mode & 0o777)


def main(claude: Path = CLAUDE, shared: Path = SHARED, fragen=input) -> int:
    print("Neues Token für die Agenten. Es gilt ein Jahr und wird hier nie angezeigt.")
    for versuch in range(1, VERSUCHE + 1):
        try:
            token = token_holen(claude, fragen)
            break
        except Abbruch as grund:
            print(f"\n{grund}" + (" Es geht von vorn los, mit einem neuen Link." if versuch < VERSUCHE else ""))
    else:
        print("Es hat sich nichts geändert, die Agenten laufen weiter wie bisher. Kopier diese Ausgabe in die Aufgabe im Board.")
        return 1
    print("Das Token ist da. Probelauf ...", flush=True)
    if not probelauf(token, claude):
        print("Der Probelauf ist gescheitert. Es hat sich nichts geändert, die Agenten laufen weiter wie bisher.")
        return 1
    bis = date.today() + timedelta(days=GILT_TAGE)
    try:
        eintragen(token, shared / ".env", bis)
        einschalten(shared / "einstellungen.toml")
    except Abbruch as grund:
        print(grund)
        return 1
    print(f"\nFertig. Die Agenten laufen jetzt über das neue Token, bis {bis:%d.%m.%Y}. Du kannst das Fenster schließen.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (KeyboardInterrupt, EOFError):
        print("\nAbgebrochen. Es hat sich nichts geändert.")
        sys.exit(1)
