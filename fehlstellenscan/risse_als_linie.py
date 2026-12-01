"""Offene Riss-Vorlabel (Umrisse) in Linien umwandeln (Jan 28.11.2026, aufnahme/linien.py).

Je Foto: offene Objekte der Linienklassen (Riss Lamelle, Riss Klebefuge, Fuge) ohne Linie werden zu Mittellinien mit
Breite, an Gabelungen getrennt. Bestätigte bleiben, wie sie sind. Schreibt das Label mit neuer Zeit (wer das Foto
gerade offen hat, bekommt beim Speichern den Hinweis „inzwischen gespeichert“) und hängt den Stand an den Verlauf.
Zweimal laufen ändert nichts. Ohne Claude, nur auf Auftrag.

  .venv/bin/python risse_als_linie.py [--balken B004 B005] [--probe]"""

import argparse
import json
from datetime import datetime
from pathlib import Path

from PIL import Image

from aufnahme import kette as k
from aufnahme import linien

HIER = Path(__file__).resolve().parent
ORDNER = HIER / "data" / "neurolign" / "aufnahmen"


def kette_bauen(ordner: Path = ORDNER) -> k.Kette:
    def lesen(b):
        return json.loads((ordner / b / "balken.json").read_text(encoding="utf-8"))
    kette = k.Kette(ordner, lesen, lambda: sorted(p.parent.name for p in ordner.glob("B*/balken.json")))
    kette.python = HIER / ".venv" / "bin" / "python"       # Zuschnitt rechnen wie der Dienst
    return kette


def umwandeln(kette: k.Kette, balken: list[str] | None = None, probe: bool = False) -> dict:
    d = kette.klassen()
    ids = {x["id"] for x in d["klassen"] if x["aktiv"] and x["schluessel"] in linien.LINIEN_SCHLUESSEL}
    zahl = {"fotos": 0, "umrisse": 0, "linien": 0}
    for f in kette.alle():
        if balken and f["balken"] not in balken:
            continue
        x = kette.label(f)
        if not x or not any(o["k"] in ids and not o.get("ok") and not o.get("l") for o in x["objekte"]):
            continue
        with Image.open(kette.zuschnitt(f["name"])) as z:
            breite, hoehe = z.size
        neu, n = linien.umwandeln(x["objekte"], breite, hoehe, ids)
        if not n:
            continue
        zahl["fotos"] += 1
        zahl["umrisse"] += n
        zahl["linien"] += len(neu) - len(x["objekte"]) + n
        print(f"{f['name']}: {n} Umrisse -> {len(neu) - len(x['objekte']) + n} Linien")
        if probe:
            continue
        with kette.schloss:
            zeit = datetime.now().isoformat(timespec="seconds")
            zuschnitt = f["plan"].get("zuschnitt")
            k.schreiben(kette.label_pfad(f), {**x, "foto": f["datei"], "zuschnitt": zuschnitt, "zeit": zeit,
                                              "objekte": neu, "von": "linien"})
            k.verlauf_anhaengen(kette.label_pfad(f), {"zeit": zeit, "von": "linien", "zuschnitt": zuschnitt,
                                                      "objekte": neu})
    return zahl


def main() -> None:
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("--balken", nargs="*", help="nur diese Balken (sonst alle)")
    a.add_argument("--probe", action="store_true", help="nur zählen, nichts schreiben")
    w = a.parse_args()
    print(umwandeln(kette_bauen(), w.balken, w.probe))


if __name__ == "__main__":
    main()
