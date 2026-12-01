"""Maße der Konstruktion als Daten: Überschreibdatei data/konstruktion/aenderungen.json (Jan 01.12.2026).

Ohne CAD und ohne Netz, getestet in tests/test_konstruktion_aenderungen.py. Rüdiger (gruppe.py) setzt hier
Änderungswünsche aus der Projektgruppe um, bauen.py liest die aktuelle Version.

Werte stehen unter Schlüsseln wie "station.joch_x" oder "bahn.3600.rollen" (SCHLUESSEL: erlaubte Schlüssel mit
Grenzen). Eine Version speichert nur die Abweichungen vom Code (werte), dazu Index, Basis, Herkunft und
Begründung. Index CODE_INDEX (B, Henris Bauform) ist der Stand des Codes ohne Abweichungen, jede neue Version bekommt
den nächsten Buchstaben. Index A war die erste Fassung mit Rollenböcken (Archiv in data/konstruktion/).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, replace
from pathlib import Path

from .auslegung import Bahn, Balken, Station, bahn_probleme, sichtpruefung

CODE_INDEX = "B"  # Stand des Codes: Henris Bauform (01.12.2026); Index A war die Fassung mit Rollenböcken


@dataclass(frozen=True)
class Feld:
    text: str
    min: float
    max: float
    art: str = "zahl"  # zahl | ganz | liste
    anzahl: tuple[int, int] = (1, 1)  # bei Listen: wie viele Einträge


_STATION = {
    "abstand_unten": Feld("Kamera unten: Objektiv bis Unterseite des Balkens, mm", 200, 600),
    "abstand_anschlag": Feld("Kamera Anschlagseite: Objektiv bis Anschlagfläche, mm", 150, 500),
    "abstand_oben_min": Feld("Kamera oben: Objektiv bis Oberseite des höchsten Balkens, mm", 200, 600),
    "abstand_frei_min": Feld("Kamera freie Seite: Objektiv bis freie Seite des breitesten Balkens, mm", 150, 500),
    "z0_welt": Feld("Bezugshöhe: Unterkante Anschlag/Unterseite über dem Boden, mm", 500, 1100),
    "joch_x": Feld("Joche bei x = ±joch_x um die Kameraebene (halber Jochabstand), mm", 250, 600),
}
_BALKEN = {
    "b_min": Feld("Balkenbereich: kleinste Breite (liegend, Unterseite), mm", 80, 300),
    "b_max": Feld("Balkenbereich: größte Breite, mm", 80, 290),
    "h_min": Feld("Balkenbereich: kleinste Höhe (Anschlagseite), mm", 40, 200),
    "h_max": Feld("Balkenbereich: größte Höhe, mm", 40, 200),
    "laenge_min": Feld("Balkenbereich: kürzester Balken, mm (Rollenlücken höchstens die Hälfte)", 600, 3000),
    "laenge_max": Feld("Balkenbereich: längster Balken, mm (Ein-/Auslauf tragen ihn über den Schwerpunkt)",
                       1000, 4000),
    "masse_max": Feld("Auslegungslast: Masse des schwersten Balkens, kg", 10, 150),
}
_BAHN = {
    "segment": Feld("Ein-/Auslauf: Länge eines Segments (Kantholzschiene, höchstens 2000 = ganze Stange), mm",
                    600, 2000),
    "rollen": Feld("Ein-/Auslauf: Bodenrollen je Segment (Kaufrolle EL 300)", 2, 20, "ganz"),
    "stuetzen": Feld("Ein-/Auslauf: x der Böcke ab der Stirnseite zur Station, mm", 30, 1970, "liste", (1, 4)),
    "fuss": Feld("Ein-/Auslauf: Fußtraverse des Bocks von/bis Welt-Y (quer, 0 = Anschlag), mm", -1000, 1500,
                 "liste", (2, 2)),
}

SCHLUESSEL: dict[str, Feld] = {
    **{f"station.{k}": f for k, f in _STATION.items()},
    **{f"balken.{k}": f for k, f in _BALKEN.items()},
    **{f"bahn.{k}": f for k, f in _BAHN.items()},
}


# ---------------------------------------------------------------- Grundwerte und Stand


def grundwerte() -> dict:
    """Alle einstellbaren Werte, wie sie im Code stehen (Index CODE_INDEX)."""
    s, bl, ba = Station(), Balken(), Bahn()
    w: dict = {}
    for k in _STATION:
        w[f"station.{k}"] = getattr(s, k)
    for k in _BALKEN:
        w[f"balken.{k}"] = getattr(bl, k)
    for k in _BAHN:
        v = getattr(ba, k)
        w[f"bahn.{k}"] = list(v) if isinstance(v, tuple) else v
    return w


def gesamt(abweichungen: dict) -> dict:
    """Grundwerte mit den Abweichungen einer Version."""
    return {**grundwerte(), **abweichungen}


@dataclass(frozen=True)
class Stand:
    station: Station
    balken: Balken
    bahn: Bahn


def anwenden(abweichungen: dict) -> Stand:
    """Station, Balken und Bahn mit den Abweichungen (vorher pruefen)."""
    w = gesamt(abweichungen)
    station = replace(Station(), **{k: float(w[f"station.{k}"]) for k in _STATION})
    balken = replace(Balken(), **{k: float(w[f"balken.{k}"]) for k in _BALKEN})
    bahn = Bahn(segment=float(w["bahn.segment"]), rollen=int(w["bahn.rollen"]),
                stuetzen=tuple(sorted(float(x) for x in w["bahn.stuetzen"])),
                fuss=tuple(sorted(float(x) for x in w["bahn.fuss"])))
    return Stand(station, balken, bahn)


# ---------------------------------------------------------------- Prüfen


def _zahl_ok(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and x == x and abs(x) != float("inf")


def _wert_pruefen(schluessel: str, wert) -> list[str]:
    f = SCHLUESSEL[schluessel]
    if f.art == "liste":
        if not isinstance(wert, list) or not all(_zahl_ok(x) for x in wert):
            return [f"{schluessel}: erwartet eine Liste von Zahlen"]
        if not f.anzahl[0] <= len(wert) <= f.anzahl[1]:
            return [f"{schluessel}: {len(wert)} Einträge, erlaubt {f.anzahl[0]} bis {f.anzahl[1]}"]
        return [f"{schluessel}: {_fmt(x)} außerhalb {_fmt(f.min)} bis {_fmt(f.max)}" for x in wert
                if not f.min <= x <= f.max]
    if not _zahl_ok(wert):
        return [f"{schluessel}: erwartet eine Zahl"]
    if f.art == "ganz" and int(wert) != wert:
        return [f"{schluessel}: erwartet eine ganze Zahl"]
    if not f.min <= wert <= f.max:
        return [f"{schluessel}: {_fmt(wert)} außerhalb {_fmt(f.min)} bis {_fmt(f.max)}"]
    return []


def _zusammen_pruefen(w: dict) -> list[str]:
    """Bedingungen zwischen Werten (auf dem Gesamtstand)."""
    p = []
    for k in ("b", "h", "laenge"):
        if w[f"balken.{k}_min"] > w[f"balken.{k}_max"]:
            p.append(f"balken: {k}_min größer als {k}_max")
    if p:
        return p
    st = anwenden(w)
    return bahn_probleme(st.station, st.balken, st.bahn)


def pruefen(neu: dict, basis: dict | None = None) -> list[str]:
    """Schlüssel, Art und Grenzen der neuen Werte, dann die Bedingungen auf dem Gesamtstand (Grundwerte + basis
    + neu) und die Sichtprüfung der Kameras. Leer = in Ordnung."""
    if not isinstance(neu, dict) or not neu:
        return ["keine Werte angegeben"]
    probleme = []
    for k, v in neu.items():
        if k not in SCHLUESSEL:
            probleme.append(f"{k}: diesen Wert kann ich nicht einstellen")
        else:
            probleme += _wert_pruefen(k, v)
    if probleme:
        return probleme
    abw = {**(basis or {}), **neu}
    probleme = _zusammen_pruefen(gesamt(abw))
    if probleme:
        return probleme
    st = anwenden(abw)
    return [f"Sichtprüfung {p}" for p in sichtpruefung(st.station, st.balken)]


def bereinigt(neu: dict) -> dict:
    """Werte in der gespeicherten Form: ganze Zahlen als int, Listen sortiert."""
    aus = {}
    for k, v in neu.items():
        if SCHLUESSEL[k].art == "liste":
            aus[k] = sorted(_rund(x) for x in v)
        else:
            aus[k] = _rund(v)
    return aus


def _rund(x):
    return int(x) if float(x).is_integer() else round(float(x), 2)


def _fmt(x) -> str:
    if isinstance(x, list):
        return "[" + ", ".join(_fmt(v) for v in x) + "]"
    return str(int(x)) if float(x).is_integer() else f"{x:.1f}".replace(".", ",")


def geaendert(alt: dict, neu: dict) -> list[tuple[str, object, object]]:
    """(Schlüssel, alt, neu) für jeden Wert, der sich zwischen zwei Abweichungs-Sätzen unterscheidet."""
    ga, gn = gesamt(alt), gesamt(neu)
    return [(k, ga[k], gn[k]) for k in SCHLUESSEL if ga[k] != gn[k]]


def aenderungen_text(liste: list[tuple[str, object, object]]) -> str:
    return "\n".join(f"- {k}: {_fmt(a)} -> {_fmt(n)}" for k, a, n in liste) or "- (keine)"


def werte_tabelle(abweichungen: dict) -> str:
    """Alle einstellbaren Werte mit Bedeutung, Grenzen und aktuellem Wert, für Claudes Prompt."""
    w = gesamt(abweichungen)
    zeilen = []
    for k, f in SCHLUESSEL.items():
        art = {"zahl": "Zahl", "ganz": "ganze Zahl",
               "liste": f"Liste mit {f.anzahl[0]} bis {f.anzahl[1]} Zahlen"}[f.art]
        zeilen.append(f"- {k} = {_fmt(w[k])} ({f.text}; {art}, {_fmt(f.min)} bis {_fmt(f.max)})")
    return "\n".join(zeilen)


# ---------------------------------------------------------------- Versionen


def index_buchstabe(n: int) -> str:
    """0 -> A, 25 -> Z, 26 -> AA."""
    s = ""
    n += 1
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


_VERSATZ = ord(CODE_INDEX) - ord("A")


def leer() -> dict:
    return {"aktuell": 0, "versionen": [{"index": CODE_INDEX, "werte": {}, "basis": None, "von": "Konstruktion im Code",
                                         "begruendung": "Ausgangsstand", "zeit": ""}]}


def aktuell(daten: dict) -> dict:
    return daten["versionen"][daten["aktuell"]]


def neue_version(daten: dict, neu: dict, von: str, begruendung: str, zeit: str) -> tuple[dict, dict]:
    """Neue Version auf Basis der aktuellen (neu = gewünschte Werte, schon geprüft). Gibt (daten, version)."""
    basis = aktuell(daten)
    v = {"index": index_buchstabe(len(daten["versionen"]) + _VERSATZ), "werte": {**basis["werte"], **bereinigt(neu)},
         "basis": daten["aktuell"], "von": von, "begruendung": begruendung, "zeit": zeit}
    v["werte"] = {k: x for k, x in v["werte"].items() if grundwerte()[k] != x}
    daten = {**daten, "versionen": daten["versionen"] + [v], "aktuell": len(daten["versionen"])}
    return daten, v


class KeineVorige(Exception):
    pass


def zurueck(daten: dict) -> tuple[dict, dict]:
    """Zur Basis der aktuellen Version zurück (die Versionen bleiben im Verlauf). Gibt (daten, version)."""
    basis = aktuell(daten).get("basis")
    if basis is None:
        raise KeineVorige(f"Das ist schon der Ausgangsstand (Index {CODE_INDEX}).")
    daten = {**daten, "aktuell": basis}
    return daten, aktuell(daten)


def lesen(pfad: Path) -> dict:
    """Die Überschreibdatei; fehlt sie, der Ausgangsstand."""
    try:
        daten = json.loads(pfad.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return leer()
    if not isinstance(daten, dict) or not daten.get("versionen"):
        raise ValueError(f"{pfad}: keine Versionen")
    return daten


def schreiben(pfad: Path, daten: dict) -> None:
    pfad.parent.mkdir(parents=True, exist_ok=True)
    neu = pfad.with_suffix(".neu")
    neu.write_text(json.dumps(daten, ensure_ascii=False, indent=1), encoding="utf-8")
    neu.replace(pfad)


# ---------------------------------------------------------------- Kollisionen (Auswahl der Paare, ohne CAD)

# Gewollte Überschneidungen: Teile, die ineinander sitzen (Namensanfänge, je Paar)
GEWOLLT = (("Linienlaser", "Laserhalter"), ("Messrad", "Federarm"), ("Messrad", "Inkrementalgeber"),
           ("Inkrementalgeber", "Federarm"))


def gewollt(a: str, b: str) -> bool:
    return any((a.startswith(x) and b.startswith(y)) or (a.startswith(y) and b.startswith(x)) for x, y in GEWOLLT)


def ueberlappen(a, b, toleranz: float = 0.01) -> bool:
    """Bounding-Boxen ((xmin, ymin, zmin), (xmax, ymax, zmax)) überlappen um mehr als toleranz in jeder Achse."""
    return all(min(a[1][i], b[1][i]) - max(a[0][i], b[0][i]) > toleranz for i in range(3))


def paare(boxen: list, namen: list[str], nur_mit: set[int] | None = None) -> list[tuple[int, int]]:
    """Paare (i, j), deren Bounding-Boxen überlappen und die nicht gewollt ineinander sitzen. nur_mit: nur Paare,
    an denen mindestens ein Teil aus dieser Menge beteiligt ist (z. B. Ein-/Auslauf gegen Station)."""
    reihenfolge = sorted(range(len(boxen)), key=lambda i: boxen[i][0][0])
    aus = []
    for n, i in enumerate(reihenfolge):
        for j in reihenfolge[n + 1:]:
            if boxen[j][0][0] >= boxen[i][1][0]:
                break
            if nur_mit is not None and i not in nur_mit and j not in nur_mit:
                continue
            if ueberlappen(boxen[i], boxen[j]) and not gewollt(namen[i], namen[j]):
                aus.append((min(i, j), max(i, j)))
    return sorted(aus)


def kurzname(name: str) -> str:
    """Stücklistenname ohne Zusatz nach Komma, Doppelpunkt oder Klammer (für Meldungen in der Gruppe)."""
    for z in (", ", ": ", " ("):  # nicht am Dezimalkomma (40x1,5)
        name = name.split(z)[0]
    return name.strip()


def funde_text(funde: list[tuple[str, str, float]], verb: str) -> list[str]:
    """Gleiche Paare zusammenfassen: "A schneidet B (3x, bis 120 mm³)"."""
    sammel: dict[tuple[str, str], list[float]] = {}
    for a, b, v in funde:
        sammel.setdefault((a, b), []).append(v)
    aus = []
    for (a, b), vs in sammel.items():
        anzahl = f"{len(vs)}x, bis " if len(vs) > 1 else ""
        aus.append(f"{a} {verb} {b} ({anzahl}{max(vs):.0f} mm³)")
    return aus
