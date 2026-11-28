"""Welche Testbereiche muss ein Commit prüfen? (Jan 28.11.2026)

Der Git-Hook übergibt die Dateien des Commits, pruefen.sh die Testbereiche aus seiner Liste TESTS
(Bereich = Ordner, in dem der Testordner liegt, z. B. "uni/portal", "shared/agentkit").
Ergebnis: die Bereiche, deren Tests laufen müssen, oder ALLE.

Regeln:
- .md-Dateien brauchen keine Tests (Linter und claude-Spur prüft pruefen.sh trotzdem immer).
- Gemeinsam genutzter Code (BASIS) oder eine Datei außerhalb jedes Bereichs -> ALLE (sicher statt schnell).
- Sonst der Bereich der Datei (längster passender) und alle Bereiche darunter (uni -> auch uni/portal),
  dazu bekannte Nutzer aus NUTZER (shared/webapp lädt Code aus lia/chat).
Was hier fehlt, fängt der volle Lauf in der Nacht (nacht.py) ab.

Aufruf: printf '%s\\0' datei ... | python3 auswahl.py bereich ...   (Ausgabe: ALLE oder ein Bereich je Zeile)
"""

import sys

ALLE = "ALLE"
# Von vielen Ordnern genutzt: jede Änderung prüft alles
BASIS = ("shared/agentkit/", "shared/renderer/", "shared/pruefung/", "githooks/")
# Bereich -> Bereiche, die seinen Code laden
NUTZER = {"lia/chat": ("shared/webapp",)}


def _bereich_der_datei(datei: str, bereiche: list[str]) -> str | None:
    passend = [b for b in bereiche if datei.startswith(b + "/")]
    return max(passend, key=len) if passend else None


def auswahl(dateien: list[str], bereiche: list[str]) -> list[str] | str:
    """Bereiche, deren Tests laufen müssen (Reihenfolge wie in bereiche), oder ALLE."""
    gewaehlt = set()
    for datei in dateien:
        datei = datei.strip().removeprefix("./")
        if not datei or datei.endswith(".md"):
            continue
        if datei.startswith(BASIS):
            return ALLE
        bereich = _bereich_der_datei(datei, bereiche)
        if bereich is None:
            return ALLE
        gewaehlt.update(b for b in bereiche if b == bereich or b.startswith(bereich + "/"))
        gewaehlt.update(b for b in NUTZER.get(bereich, ()) if b in bereiche)
    return [b for b in bereiche if b in gewaehlt]


def main(argv: list[str], eingabe: bytes) -> int:
    dateien = [d for d in eingabe.decode("utf-8", "surrogateescape").split("\0") if d]
    ergebnis = auswahl(dateien, argv)
    print(ergebnis if ergebnis == ALLE else "\n".join(ergebnis))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:], sys.stdin.buffer.read()))
