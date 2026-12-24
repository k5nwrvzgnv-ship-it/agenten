"""Bremse für einen Agenten, dessen zeitgesteuerte Läufe immer wieder scheitern (docs/selbstpflege-plan.md).

Die ersten zwei Fehlläufe in Folge gelten als Zufall. Ab dem dritten wächst der Abstand: 15 Minuten, 30, 60 ... bis
24 Stunden. Dann ist der Agent praktisch abgeschaltet: ein Versuch am Tag, damit er nach einer Reparatur von selbst
wieder anläuft. Dazu gibt es genau einen Vorgang. Aufträge von Jan und Lia bremst hier nichts.
Probleme mit der Anmeldung bei Claude betreffen alle Agenten, die behandelt agentkit.anmeldung.
"""

import fcntl
import json
import time
from pathlib import Path

from . import _ablage, verbrauch, vorgaenge

DATEI = verbrauch.DATEI.with_name("bremse.json")
FREI = 2  # so viele Fehlläufe in Folge bleiben ohne Folgen
ERSTER_ABSTAND_S, MAX_ABSTAND_S = 900, 86400


def _lies(datei: Path) -> dict:
    try:
        stand = json.loads(datei.read_text(encoding="utf-8"))
        return stand if isinstance(stand, dict) else {}
    except (OSError, ValueError):
        return {}


def pausiert_bis(wer: str, jetzt: float | None = None, datei: Path | None = None) -> float | None:
    """Zeitpunkt des nächsten erlaubten Versuchs, solange er in der Zukunft liegt. wer: 'uni', 'lia/recherche'."""
    bis = _lies(datei or DATEI).get(wer, {}).get("naechster")
    return bis if bis and bis > (jetzt or time.time()) else None


def vermerken(wer: str, ok: bool, grund: str = "", jetzt: float | None = None, datei: Path | None = None,
              basis: Path | None = None) -> None:
    """Ergebnis eines Laufs festhalten. Ein guter Lauf löst die Bremse und schließt den Vorgang."""
    jetzt, datei = jetzt or time.time(), datei or DATEI
    if ok and wer not in _lies(datei):
        return  # Normalfall, ohne Sperre
    datei.parent.mkdir(parents=True, exist_ok=True)
    with open(datei.with_suffix(".sperre"), "a") as sperre:
        fcntl.flock(sperre, fcntl.LOCK_EX)
        stand = _lies(datei)
        alt = stand.pop(wer, {})
        fehler = 0 if ok else alt.get("fehler", 0) + 1
        if fehler:
            abstand = min(ERSTER_ABSTAND_S * 2 ** min(fehler - FREI - 1, 12), MAX_ABSTAND_S) if fehler > FREI else 0
            stand[wer] = {"fehler": fehler, "seit": alt.get("seit", jetzt), "naechster": jetzt + abstand}
        _ablage.schreibe(datei, stand)
    schluessel, name = f"laeufe:{wer.replace('/', '.')}", anzeige(wer)
    if ok:
        vorgaenge.behoben(schluessel, f"{name} arbeitet wieder.", basis=basis)
    elif fehler > FREI:
        vorgaenge.stoerung(schluessel, f"{name} kommt nicht weiter",
                           f"Es hat {fehler}-mal nacheinander nicht geklappt. Ich versuche es jetzt immer seltener.",
                           "Sieh es dir mit einem Chat am PC an.", details=grund, basis=basis)


def anzeige(wer: str) -> str:
    instanz, _, name = wer.rpartition("/")
    return f"{name[:1].upper()}{name[1:]}" + (f" ({instanz[:1].upper()}{instanz[1:]})" if instanz else "")
