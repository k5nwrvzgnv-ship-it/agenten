#!/usr/bin/env python3
"""RL/JB abhaken als Werkzeug für die Kommandozeile, ohne eigene Oberfläche (für den Scan-Assistenten).

  python rljb.py vorschlagen  --liste L.xlsx --export TC.xlsx --export CC.xlsx [--jahr 2026] [--aus v.json]
  python rljb.py anwenden     (gleiche Eingaben) --stand <aus vorschlagen> [--auswahl a.json]
  python rljb.py vergleich    (gleiche Eingaben)   Vorschläge gegen die Haken, die schon in der Liste stehen
  python rljb.py rueckgaengig --liste L.xlsx --sicherung <Pfad aus anwenden>
  python rljb.py mandanten    --liste L.xlsx --mandanten mandanten.csv [--export ...] [--jahr 2026]
                              Übersicht gegen den Scan-Assistenten: wer fehlt wo, wer steht im falschen Blatt
  python rljb.py aufnehmen    --liste L.xlsx --auswahl a.json   ({"aufnehmen": {"Name Vorname 01.02.1960": 0}})
                              Mandanten ohne Dokument in die Übersicht eintragen (Blattindex wie listenblaetter)
  python rljb.py probe        Läuft alles? Schreibt und liest eine kleine Excel-Datei im Temp-Ordner.

Weitere Eingaben: --einstellungen e.json ({"regeln": [...], "zuordnung": {...}, "spalten": {...}}, wie app.py),
--auswahl a.json ({"auslassen": ["0:5:RL", ...], "aufnehmen": {"Name aus dem Export": Blattindex}}).
Ausgabe immer JSON (UTF-8), bei --aus in die Datei: {"ok": true, ...} oder {"ok": false, "fehler": "..."}, dann
Rückgabewert 1. „stand“ ist ein Fingerabdruck von Liste, Exporten, Jahr und Einstellungen: anwenden schreibt nur,
wenn er noch stimmt, also genau das, was als Vorschlag gezeigt wurde.
"""

import argparse
import hashlib
import json
import shutil
import sys
import traceback
from datetime import date
from pathlib import Path

import kern


class Fehler(Exception):
    pass


def json_lesen(pfad):
    if not pfad:
        return {}
    try:
        return json.loads(Path(pfad).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as e:
        raise Fehler(f"{pfad} lässt sich nicht lesen: {e}") from e


def stand_von(args, einstellungen):
    h = hashlib.sha256()
    for p in [args.liste, *args.export]:
        h.update(Path(p).name.encode() + b"\0" + Path(p).read_bytes() + b"\0")
    h.update(f"{args.jahr}\0".encode())
    h.update(json.dumps(einstellungen, sort_keys=True, ensure_ascii=False).encode())
    return h.hexdigest()[:16]


def laden(args):
    for p in [args.liste, *args.export]:
        if not Path(p).is_file():
            raise Fehler(f"Datei nicht gefunden: {p}")
    if not args.export:
        raise Fehler("Kein Export angegeben (--export).")
    einstellungen = json_lesen(args.einstellungen)
    auswahl = json_lesen(args.auswahl)
    liste = kern.Mandantenliste(Path(args.liste))
    liste.neue_spalten = liste.spalten_ergaenzen()  # AB, VV, SB fehlen: werden beim Eintragen mit angelegt
    exporte = [kern.Export(Path(p).read_bytes(), Path(p).name) for p in args.export]
    ergebnis = kern.abgleichen(exporte, liste, args.jahr, einstellungen.get("regeln"), einstellungen.get("zuordnung"),
                               einstellungen.get("spalten"), auswahl.get("aufnehmen"))
    return liste, ergebnis, auswahl, stand_von(args, einstellungen)


def vorschlaege(ergebnis):
    """Flache Liste der neuen Haken, je einer mit id „<Zeile>:<RL|JB>“ und Begründung."""
    aus = []
    for e in ergebnis["zeilen"]:
        for art in kern.ZIELE:
            f = e[art]
            if not f or f["zustand"] != "neu":
                continue
            aus.append({"id": f"{e['zeile']}:{art}", "zeile": e["zeile"], "blatt": e["blatt"],
                        "betreuung": e["betreuung"], "art": art, "neu_anlegen": bool(e.get("neu_anlegen")),
                        "vorher": f["vorher"], "eintrag": f["wert"], "notiz": f["notiz"], "dokument": f["dokument"],
                        "datum": f["datum"], "status": f["status"], "status_offen": f["status_offen"],
                        "warum": f["warum"]})
    return aus


def cmd_vorschlagen(args):
    liste, ergebnis, _, stand = laden(args)
    v = vorschlaege(ergebnis)
    return {"stand": stand, "jahr": args.jahr, "liste": str(liste.pfad), "liste_offen": kern.excel_offen(liste.pfad),
            "listenblaetter": liste.titel, "export_blaetter": ergebnis["export_blaetter"],
            "spalten": ergebnis["spalten"],
            "regeln": [{k: r[k] for k in ("spalte", "text", "ziel", "anzahl")} for r in ergebnis["regeln"]],
            "vorschlaege": v,
            "schon_eingetragen": sum(1 for e in ergebnis["zeilen"] for a in kern.ZIELE
                                     if e[a] and e[a]["zustand"] == "vorhanden"),
            "unbekannt": ergebnis["unbekannt"], "ohne_spalte": ergebnis["ohne_spalte"],
            "neue_spalten": [{"blatt": b, "spalte": a} for b, a in liste.neue_spalten]}


def cmd_anwenden(args):
    liste, ergebnis, auswahl, stand = laden(args)
    if args.stand != stand:
        raise Fehler("Liste, Export oder Einstellungen haben sich seit dem Vorschlag geändert. "
                     "Bitte neu vorschlagen lassen.")
    ausgelassen = []
    for i in auswahl.get("auslassen") or []:
        zeile, _, art = str(i).rpartition(":")
        ausgelassen.append((zeile, art))
    try:
        anzahl, sicherung = kern.eintragen(liste, ergebnis, ausgelassen)
    except PermissionError as e:
        raise Fehler("Die Mandantenliste lässt sich nicht speichern, vermutlich ist sie auf einem PC in Excel "
                     "geöffnet. Bitte dort schließen und erneut versuchen.") from e
    return {"eingetragen": anzahl, "sicherung": str(sicherung) if sicherung else None, "liste": str(liste.pfad),
            "neue_spalten": [{"blatt": b, "spalte": a} for b, a in liste.neue_spalten] if anzahl else []}


def cmd_vergleich(args):
    liste, ergebnis, _, stand = laden(args)
    v = kern.vergleichen(liste, ergebnis)
    return {"stand": stand, "jahr": args.jahr, "anzahl": {k: len(x) for k, x in v.items()}, **v}


def cmd_mandanten(args):
    for p in [args.liste, args.mandanten, *args.export]:
        if not Path(p).is_file():
            raise Fehler(f"Datei nicht gefunden: {p}")
    liste = kern.Mandantenliste(Path(args.liste))
    mandanten = kern.mandanten_lesen(Path(args.mandanten).read_bytes(), Path(args.mandanten).name)
    exporte = [kern.Export(Path(p).read_bytes(), Path(p).name) for p in args.export]
    return {"listenblaetter": liste.titel, **kern.mandanten_abgleichen(liste, mandanten, exporte, args.jahr)}


def cmd_aufnehmen(args):
    if not Path(args.liste).is_file():
        raise Fehler(f"Datei nicht gefunden: {args.liste}")
    namen = json_lesen(args.auswahl).get("aufnehmen") or {}
    if not namen:
        raise Fehler("Niemand zum Aufnehmen angegeben (--auswahl mit \"aufnehmen\").")
    liste = kern.Mandantenliste(Path(args.liste))
    try:
        neu, sicherung = kern.aufnehmen(liste, namen)
    except PermissionError as e:
        raise Fehler("Die Mandantenliste lässt sich nicht speichern, vermutlich ist sie auf einem PC in Excel "
                     "geöffnet. Bitte dort schließen und erneut versuchen.") from e
    return {"aufgenommen": [{"name": n, "blatt": b} for n, b in neu],
            "sicherung": str(sicherung) if sicherung else None, "liste": str(liste.pfad)}


def cmd_rueckgaengig(args):
    ziel, sicherung = Path(args.liste), Path(args.sicherung)
    if not sicherung.is_file():
        raise Fehler(f"Sicherung nicht gefunden: {sicherung}")
    if kern.excel_offen(ziel):
        raise Fehler("Die Mandantenliste ist in Excel geöffnet. Bitte dort schließen.")
    shutil.copy2(sicherung, ziel)
    return {"liste": str(ziel), "wiederhergestellt_aus": str(sicherung)}


def cmd_probe(args):
    import platform
    import tempfile

    import openpyxl
    with tempfile.TemporaryDirectory() as ordner:
        pfad = Path(ordner) / "probe.xlsx"
        wb = openpyxl.Workbook()
        wb.active.append(["Betreuung", "RL", "JB"])
        wb.active.append(["Probe Karl 05.06.1945", None, "x"])
        wb.save(pfad)
        liste = kern.Mandantenliste(pfad)
        gelesen = liste.zeilen == {"0:2": "Probe Karl 05.06.1945"}
    return {"python": platform.python_version(), "system": platform.platform(), "openpyxl": openpyxl.__version__,
            "excel_lesen_schreiben": gelesen, "ordner": str(Path(__file__).resolve().parent)}


def parser():
    p = argparse.ArgumentParser(prog="rljb", description="RL/JB in der Mandantenliste abhaken")
    unter = p.add_subparsers(dest="befehl", required=True)
    for name in ("vorschlagen", "anwenden", "vergleich"):
        u = unter.add_parser(name)
        u.add_argument("--liste", required=True)
        u.add_argument("--export", action="append", default=[])
        u.add_argument("--jahr", type=int, default=date.today().year)
        u.add_argument("--einstellungen")
        u.add_argument("--auswahl")
        u.add_argument("--aus")
        if name == "anwenden":
            u.add_argument("--stand", required=True)
    u = unter.add_parser("mandanten")
    u.add_argument("--liste", required=True)
    u.add_argument("--mandanten", required=True)
    u.add_argument("--export", action="append", default=[])
    u.add_argument("--jahr", type=int, default=date.today().year)
    u.add_argument("--aus")
    u = unter.add_parser("aufnehmen")
    u.add_argument("--liste", required=True)
    u.add_argument("--auswahl", required=True)
    u.add_argument("--aus")
    unter.add_parser("probe").add_argument("--aus")
    u = unter.add_parser("rueckgaengig")
    u.add_argument("--liste", required=True)
    u.add_argument("--sicherung", required=True)
    u.add_argument("--aus")
    return p


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        antwort = {"ok": True, **globals()["cmd_" + args.befehl](args)}
    except (Fehler, ValueError, RuntimeError) as e:
        antwort = {"ok": False, "fehler": str(e)}
    except Exception as e:  # unerwartet: lesbar melden, Einzelheiten auf stderr
        traceback.print_exc()
        antwort = {"ok": False, "fehler": f"Unerwarteter Fehler: {type(e).__name__}: {e}"}
    text = json.dumps(antwort, ensure_ascii=False, indent=1, default=str)
    if args.aus:
        Path(args.aus).write_text(text, encoding="utf-8")
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        print(text)
    return 0 if antwort["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
