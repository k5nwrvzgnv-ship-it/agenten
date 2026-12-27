"""Gemeinsame Textbausteine für uni-lernen: Nachricht und der feste Aufbau jeder Ergebnis-Nachricht.

Sprachregel für Jan (docs/sprache/sprachregel.md): Den Absender „Uni“ setzt die Zentrale fett davor. Sichtbar sind
die erste Zeile und drei Punkte (Signal-Filter der Zentrale), der Rest kommt zugeklappt. Darum steht in jeder
Ergebnis-Nachricht oben eine Kopfzeile, dann genau „Erledigt“, „Wartet auf dich“, „Als Nächstes“, dann Einzelheiten.
Nicht verwenden: „Schwelle“, „bestanden/durchgefallen“, Dateinamen, Pfade, IDs, Agentennamen klein.
"""

import re
from dataclasses import dataclass, field

DATUM_PUNKT = re.compile(r"(\d{2}\.\d{2}\.)\.(?=\s|$)")


@dataclass
class Nachricht:
    text: str
    knoepfe: list[list[str]] = field(default_factory=list)
    dateien: list[str] = field(default_factory=list)   # relativ zum Agent-Ordner

    def __post_init__(self):
        self.text = DATUM_PUNKT.sub(r"\1", self.text)  # „bis 18.01..“ am Satzende -> „bis 18.01.“


def ergebnis(kopf: str, erledigt: str, wartet: str, naechstes: str, einzelheiten: str = "") -> str:
    """Kopfzeile, die drei festen Zeilen, Einzelheiten (zugeklappt)."""
    text = f"{kopf}\nErledigt: {erledigt}\nWartet auf dich: {wartet}\nAls Nächstes: {naechstes}"
    return text + (f"\n\n{einzelheiten.strip()}" if einzelheiten.strip() else "")


def mehrzahl(n: int, eins: str, viele: str) -> str:
    return f"{n} {eins if n == 1 else viele}"


def gewusst(richtig: int, gesamt: int) -> str:
    return f"{richtig} von {gesamt} gewusst"


def aufzaehlen(teile: list[str]) -> str:
    teile = [t for t in teile if t]
    if len(teile) <= 1:
        return "".join(teile)
    return ", ".join(teile[:-1]) + " und " + teile[-1]


def kuerzen(text: str, laenge: int) -> str:
    return text if len(text) <= laenge else text[: laenge - 1].rstrip() + "…"
