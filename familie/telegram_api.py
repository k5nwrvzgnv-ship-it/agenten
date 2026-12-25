"""Dünner Zugang zur Bot-API von Telegram, nur Bordmittel (Vorbild: fehlstellenscan/gruppe.py)."""

import json
import shutil
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

MAX_ZEICHEN = 3900  # Telegram erlaubt 4096
MAX_DATEI_BYTES = 20 * 1024 * 1024  # mehr gibt getFile nicht her


class TelegramFehler(Exception):
    pass


def teilen(text: str, laenge: int = MAX_ZEICHEN) -> list[str]:
    """Lange Nachricht an Absätzen oder Zeilen teilen. Auszeichnungen gehen nie über eine Zeile, darum bricht kein Tag."""
    text, stuecke = text.strip(), []
    while len(text) > laenge:
        schnitt = max(text.rfind("\n\n", 0, laenge), text.rfind("\n", 0, laenge))
        schnitt = schnitt if schnitt > 0 else laenge
        stuecke.append(text[:schnitt].rstrip())
        text = text[schnitt:].lstrip()
    return [*stuecke, text] if text else stuecke


class Telegram:
    def __init__(self, token: str):
        self._basis = f"https://api.telegram.org/bot{token}/"
        self._dateien = f"https://api.telegram.org/file/bot{token}/"

    def api(self, methode: str, zeit_s: float = 30, **werte):
        """Ein Aufruf. Fehlertexte enthalten nie die Adresse, denn darin steht der Token."""
        daten = json.dumps({k: v for k, v in werte.items() if v is not None}).encode()
        anfrage = urllib.request.Request(self._basis + methode, data=daten, headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(anfrage, timeout=zeit_s) as r:
                antwort = json.load(r)
        except urllib.error.HTTPError as f:
            try:
                text = json.load(f).get("description", "")
            except (ValueError, OSError):
                text = ""
            raise TelegramFehler(f"{methode}: HTTP {f.code} {text}") from None
        except (OSError, ValueError) as f:
            raise TelegramFehler(f"{methode}: {type(f).__name__}") from None
        if not antwort.get("ok"):
            raise TelegramFehler(f"{methode}: {antwort.get('description')}")
        return antwort["result"]

    def senden(self, chat_id: int, html: str, antwort_auf: int | None = None, knoepfe: list | None = None) -> list[int]:
        """HTML senden, geteilt, falls zu lang; Knöpfe unter dem letzten Teil. Gibt die Nachrichten-IDs zurück."""
        ids, teile = [], teilen(html)
        for nr, teil in enumerate(teile):
            m = self.api("sendMessage", chat_id=chat_id, text=teil, parse_mode="HTML",
                         link_preview_options={"is_disabled": True},
                         reply_parameters={"message_id": antwort_auf, "allow_sending_without_reply": True}
                         if antwort_auf and nr == 0 else None,
                         reply_markup={"inline_keyboard": knoepfe} if knoepfe and nr == len(teile) - 1 else None)
            ids.append(m["message_id"])
        return ids

    def datei_laden(self, file_id: str, ziel: Path) -> None:
        info = self.api("getFile", file_id=file_id)
        ziel.parent.mkdir(parents=True, exist_ok=True)
        try:
            with urllib.request.urlopen(self._dateien + urllib.parse.quote(info["file_path"]), timeout=60) as r, \
                    open(ziel, "wb") as f:
                shutil.copyfileobj(r, f)
        except (OSError, KeyError) as f:
            raise TelegramFehler(f"Datei laden: {type(f).__name__}") from None
