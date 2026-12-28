"""Lernen im Gespräch: was dabei passiert ist und wann Telegram deshalb still bleibt (Teil von uni-lernen, ohne Netz, getestet).

Jan lernt lieber im Gespräch (Jan 28.12.2026: „ich würde lieber mit Claude Code telefonieren und auf Anfrage dann auch
Schemas oder Bilder bekommen“). Er telefoniert in Claude Code mit dem Chat im Ordner telefon/, dessen Befehle stehen in
unterricht.py. Anruf und Telegram schreiben denselben Lernstand, hier steht nur das Drumherum.

data/lernen/telefon.json:
  {"gespraech": {"beginn", "zuletzt", "thema": "modul:thema" oder null, "liste": letzte Fragenliste oder null,
                 "karten", "gewusst", "muendlich": Anzahlen, "themen": [Kurztitel], "tests": [Modul]} oder null,
   "tage": {"2026-12-29": {"minuten", "karten", "gewusst", "muendlich", "themen", "tests"}}}

woche.json "telegram_lernen": Wann Telegram von selbst Lerntexte, Tests und Karten schickt.
  "ohne_anruf"  nur an Tagen ohne Gespräch (Vorgabe)
  "immer"       auch nach einem Gespräch, nur nicht währenddessen
  "nie"         nur Plan, Rückblick und Entscheidungen, dazu Antworten auf Jans Tippen (Jans Wahl vom 28.12.2026)
"""

from datetime import date, datetime, timedelta
from pathlib import Path

import lernplan

DATEI = "telefon.json"
OHNE_ANRUF, IMMER, NIE = lernplan.TELEGRAM_LERNEN
PAUSE = timedelta(minutes=30)  # so lange ohne Befehl: Das Gespräch ist vorbei, auch ohne Verabschiedung
AUFHEBEN_TAGE = 120
ZAHLEN, LISTEN = ("karten", "gewusst", "muendlich"), ("themen", "tests")


def lesen(lernen: Path) -> dict:
    return lernplan.lies(Path(lernen) / DATEI, {"gespraech": None, "tage": {}})


def schreiben(lernen: Path, daten: dict) -> None:
    lernplan.schreibe(Path(lernen) / DATEI, daten)


def _leer() -> dict:
    return {**dict.fromkeys(ZAHLEN, 0), **{k: [] for k in LISTEN}}


def laeuft(daten: dict, jetzt: datetime) -> bool:
    g = daten.get("gespraech")
    return bool(g) and jetzt - datetime.fromisoformat(g["zuletzt"]) < PAUSE


def gespraech(daten: dict, jetzt: datetime) -> dict:
    """Das laufende Gespräch. Ist keins offen, beginnt eins (ein altes ohne Verabschiedung wird vorher abgelegt)."""
    if not laeuft(daten, jetzt):
        beenden(daten)
        daten["gespraech"] = {"beginn": jetzt.isoformat(timespec="seconds"), "thema": None, "liste": None, **_leer()}
    daten["gespraech"]["zuletzt"] = jetzt.isoformat(timespec="seconds")
    return daten["gespraech"]


def minuten(g: dict) -> int:
    dauer = datetime.fromisoformat(g["zuletzt"]) - datetime.fromisoformat(g["beginn"])
    return round(dauer.total_seconds() / 60)


def beenden(daten: dict) -> dict | None:
    """Gespräch in den Tag übernehmen. Gibt es zurück, None ohne offenes Gespräch."""
    g = daten.get("gespraech")
    if not g:
        return None
    tag = daten.setdefault("tage", {}).setdefault(g["beginn"][:10], {"minuten": 0, **_leer()})
    tag["minuten"] += minuten(g)
    for k in ZAHLEN:
        tag[k] += g[k]
    for k in LISTEN:
        tag[k] += [x for x in g[k] if x not in tag[k]]
    grenze = (datetime.fromisoformat(g["zuletzt"]).date() - timedelta(days=AUFHEBEN_TAGE)).isoformat()
    daten["tage"] = {t: v for t, v in daten["tage"].items() if t >= grenze}
    daten["gespraech"] = None
    return g


def des_tages(daten: dict, tag: date) -> dict:
    """Alles vom Tag, auch das noch offene Gespräch."""
    summe = {"minuten": 0, **_leer()}
    g = daten.get("gespraech")
    teile = [daten.get("tage", {}).get(tag.isoformat())]
    if g and g["beginn"][:10] == tag.isoformat():
        teile.append({**g, "minuten": minuten(g)})
    for t in filter(None, teile):
        for k in ("minuten", *ZAHLEN):
            summe[k] += t[k]
        for k in LISTEN:
            summe[k] += [x for x in t[k] if x not in summe[k]]
    return summe


def gelernt(daten: dict, tag: date) -> bool:
    """Hat Jan an diesem Tag im Gespräch etwas geschafft? Nur anrufen und auflegen zählt nicht."""
    d = des_tages(daten, tag)
    return any(d[k] for k in (*ZAHLEN, *LISTEN))


def still(daten: dict, jetzt: datetime, modus: str) -> bool:
    """Schickt Telegram gerade von selbst nichts zum Lernen?"""
    return modus == NIE or laeuft(daten, jetzt) or (modus == OHNE_ANRUF and gelernt(daten, jetzt.date()))
