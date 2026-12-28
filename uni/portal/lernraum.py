"""Lernen im Browser: Themenwahl und Grundlagen Schritt für Schritt (Jan 28.12.2026). Reine Logik, ohne Netz.

Der Inhalt und der Stand („sitzt“) gehören uni/grundlagen.py, gemeinsam mit Telegram. Nur wo Jan auf der Seite gerade
steht, merkt sich das Portal selbst: portal/data/grundlage_<modul>.json {thema: {"schritt", "tipp", "zeit"}}.
Was er frei schreibt, legt gespraeche.py ab. Die Antwort kommt aus dem Dienst uni-tutor, das Portal ruft Claude nicht auf.
"""

import re
from datetime import datetime
from pathlib import Path

import eingangstest
import gespraeche
import grundlagen
import lernmodell

FERTIG = "fertig"
MAX_WARTEND = 5  # so viele offene Fragen nimmt die Seite an, dann erst antworten lassen
ZUSAMMEN = re.compile(r"(?<=\d) (?=x \d|(?:%|°C|cm|mm|m|km|kg|g|h|Jahre|Uhr|€|Euro|N/mm²|m²|m³)(?!\w))|(?<=\d x) (?=\d)")


# ---------- Wo Jan gerade steht ----------

def stand_lesen(daten: Path, modul: str) -> dict:
    return lernmodell.lies_json(daten / f"grundlage_{modul}.json", {})


def stand_setzen(daten: Path, modul: str, thema: str, jetzt: datetime, **felder) -> dict:
    daten.mkdir(mode=0o700, exist_ok=True)
    alle = stand_lesen(daten, modul)
    alle[thema] = {"schritt": "fall", **alle.get(thema, {}), **felder, "zeit": jetzt.isoformat(timespec="seconds")}
    lernmodell.schreibe_json(daten / f"grundlage_{modul}.json", alle)
    return alle[thema]


def seiten_schritte(g: dict) -> list[str]:
    """Wie grundlagen.schritte, aber alle Begriffe auf einmal: Auf der Seite ist Platz."""
    return [s for s in grundlagen.schritte(g) if not s.startswith("begriffe-") or s == "begriffe-0"] + [FERTIG]


def naechster(g: dict, schritt: str) -> str:
    alle = seiten_schritte(g)
    return alle[min(alle.index(schritt) + 1, len(alle) - 1)] if schritt in alle else alle[0]


# ---------- Ansicht ----------

def lesbar(text: str) -> str:
    """Zahl und Einheit nicht am Zeilenende trennen."""
    return ZUSAMMEN.sub("\u00a0", text)


def _absaetze(text: str) -> list[str]:
    return [lesbar(z) for z in text.splitlines() if z.strip()]


def _bild(teil: dict) -> dict:
    return {"bild": bool(teil.get("bild")), "bild_text": teil.get("bild_text")}


def _teil(g: dict, schritt: str, stand: dict) -> dict:
    """Inhalt eines Schritts für die Vorlage."""
    art, _, nr = schritt.partition("-")
    f = g["fall"]
    if art == "fall":
        return {"titel": None, "absaetze": _absaetze(f["text"]), "frage": f["frage"], "antworten": f["antworten"],
                "tipp": stand.get("tipp"), "quellen": [], **_bild(f)}
    if art == "aufloesung":
        richtig, tipp = f["antworten"][f["richtig"]], stand.get("tipp")
        zum_tipp = "Das war auch dein Tipp." if tipp == richtig else f"Dein Tipp war „{tipp}“." if tipp else ""
        a = g["aufloesung"]
        return {"titel": f"Richtig ist: {richtig}", "zum_tipp": zum_tipp, **_bild(a),
                "absaetze": _absaetze(a["text"]) + _absaetze(g["wozu"]["text"]),
                "quellen": list(dict.fromkeys(f["quellen"] + a["quellen"] + g["wozu"]["quellen"]))}
    if art == "prinzip":
        p = g["prinzip"]
        return {"titel": "Das Prinzip", "absaetze": _absaetze(p["text"]), "quellen": p["quellen"], **_bild(p)}
    if art == "begriffe":
        return {"titel": "Die Begriffe dazu", "absaetze": [], "begriffe": g["begriffe"], "bild": False,
                "quellen": list(dict.fromkeys(q for b in g["begriffe"] for q in b["quellen"]))}
    if art == "frage":
        return {"titel": "Erklär es selbst", "absaetze": [], "frage": g["fragen"][int(nr)]["frage"], "quellen": [], "bild": False}
    if art == "antwort":
        a = g["fragen"][int(nr)]
        return {"titel": "Musterantwort", "absaetze": _absaetze(a["antwort"]), "quellen": a["quellen"], "bild": False,
                "letzte": int(nr) == len(g["fragen"]) - 1}
    return {"titel": f"{g['kurz']} sitzt", "absaetze": ["Karten zu diesem Thema sind jetzt frei."], "quellen": [], "bild": False}


def ansicht(g: dict, stand: dict, gespraech: list[dict]) -> list[dict]:
    """Alle Schritte bis zum aktuellen, mit dem, was Jan dazu geschrieben hat."""
    alle = seiten_schritte(g)
    aktuell = stand.get("schritt", "fall")
    aktuell = aktuell if aktuell in alle else "fall"
    zeilen = []
    for s in alle[: alle.index(aktuell) + 1]:
        art = s.partition("-")[0]
        dazu = [e for e in gespraech if e["schritt"] == s or (art == "begriffe" and e["schritt"].startswith("begriffe"))]
        zeilen.append({"name": s, "art": art, "aktuell": s == aktuell, "gespraech": dazu, **_teil(g, s, stand)})
    return zeilen


def bild_eintrag(g: dict, schritt: str) -> str | None:
    """Pfad des Bildes zu einem Schritt, nur aus dem Text. Die Adresse nennt nie einen Pfad."""
    return g[schritt].get("bild") if schritt in ("fall", "aufloesung", "prinzip") else None


# ---------- Themenwahl ----------

def letzter_test(ordner: Path) -> dict | None:
    tests = eingangstest.ergebnisse(ordner)
    return tests[-1] if tests else None


def themen(m: lernmodell.Modul) -> dict:
    """Grundlagen eines Moduls: offene in der Reihenfolge, in der sie dran sind, dahinter die fertigen."""
    g = grundlagen.Grundlagen(m.ordner)
    reihe = eingangstest.lernthemen(m.themen, letzter_test(m.ordner))
    offen = [g.texte[t] for t in g.reihe(reihe)]
    fertig = [x for t, x in g.texte.items() if g.fertig(t)]
    return {"offen": offen, "fertig": fertig}


def vorschlaege(je_modul: dict[str, dict], anzahl: int = 3) -> list[tuple[str, dict]]:
    """Abwechselnd aus den Modulen, je das nächste offene Thema."""
    liste, runde = [], 0
    while len(liste) < anzahl and any(len(t["offen"]) > runde for t in je_modul.values()):
        liste += [(m, t["offen"][runde]) for m, t in je_modul.items() if len(t["offen"]) > runde]
        runde += 1
    return liste[:anzahl]


def sperren(m: lernmodell.Modul) -> lernmodell.Modul:
    """Karten erst nach der Grundlage, wie in Telegram (lernen.py)."""
    m.gesperrt = grundlagen.Grundlagen(m.ordner).gesperrt(m.themen, letzter_test(m.ordner))
    return m


def darf_fragen(lernen: Path) -> bool:
    return len(gespraeche.wartende(lernen)) < MAX_WARTEND


def freie_antworten(lernen: Path) -> bool:
    return lernmodell.lies_json(lernen / "woche.json", {}).get("freie_antworten") is True
