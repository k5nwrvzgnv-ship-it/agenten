"""Eingangstest je Modul: misst ohne Vorbereitung, was Jan schon weiß, bevor neues Material kommt (ohne Netz, getestet).

Höchstens MAX_MINUTEN (30), aus vorhandenen Karten (karten.json, je ca. 45 Sekunden) und mündlichen Fragen
(muendlich.json, je ca. 3 Minuten). Themen mit Score 5 zuerst, dann 4 und 3; jedes Thema kommt einmal, bevor eines
doppelt kommt. Mündliche Fragen sind eingestreut (nach je einigen Karten), damit auch ein früher Abbruch beides misst.
Karten: Frage, dann Antwort mit den vier Knöpfen (Treffer = Gut oder Leicht). Mündlich: Frage, Jan antwortet im Kopf
oder per Antwort, dann Musterantwort und Punkte aus rubrik.json, Selbsteinschätzung (Treffer = Gewusst).
Abbrechen geht jederzeit, das Teilergebnis zählt. Jede Bewertung landet in verlauf.jsonl mit "art": "eingangstest"
(Karten über Modul.bewerten, mündliche über Modul.vermerken).

Ergebnis in data/lernen/<modul>/eingangstest/<datum>.json (zweiter Test am selben Tag: <datum>-2.json):
  {"modul", "datum", "beginn", "ende", "grund": "fertig|abgebrochen|zeit_um", "geplant", "beantwortet", "treffer",
   "quote", "themen": [{"id", "titel", "score", "treffer", "gesamt", "quote"}], "schwaechste": [thema, ...],
   "fragen": [{"typ", "id", "thema", "bewertung"}]}

Sitzung (sitzung.json unter "aktiv"):
  {"art": "eingangstest", "modul", "datum", "beginn", "fragen": [{"typ": "karte|muendlich", "id", "thema"}],
   "pos", "phase": "frage|antwort", "meldung", "antworten": [...], "block": Plan-Block oder null}
"""

from datetime import datetime, timedelta
from pathlib import Path

import lernmodell
from lerntexte import Nachricht, aufzaehlen, ergebnis, gewusst, kuerzen, mehrzahl

MAX_MINUTEN = 30
KARTEN, MUENDLICH = 20, 4
SEKUNDEN_MUENDLICH = 180
MIN_SCORE = 3
STARTEN, NICHT_HEUTE = "Test starten", "Heute nicht"
EINLADUNG_KNOEPFE = [[STARTEN, NICHT_HEUTE]]
ZEIGEN, MUSTER, ABBRECHEN = "Antwort zeigen", "Musterantwort zeigen", "Test abbrechen"
SELBST = {"Gewusst": 3, "Teilweise": 2, "Nicht gewusst": 1}


def minuten(n_karten: int, n_muendlich: int) -> int:
    return round((n_karten * lernmodell.SEKUNDEN_PRO_KARTE + n_muendlich * SEKUNDEN_MUENDLICH) / 60)


def themen_reihenfolge(m: lernmodell.Modul) -> list[str]:
    """Themen mit Score ab 3, höchster Score zuerst, sonst Reihenfolge des Prüfungsplans."""
    reihe = list(m.themen)
    return sorted([t for t in reihe if m.score(t) >= MIN_SCORE], key=lambda t: (-m.score(t), reihe.index(t)))


def reihum(gruppen: dict[str, list], themen: list[str], anzahl: int) -> list:
    """Erst je Thema eins (in Themenreihenfolge), dann die zweite Runde, bis anzahl erreicht ist."""
    ergebnis_, runde = [], 0
    while len(ergebnis_) < anzahl and any(len(gruppen.get(t, [])) > runde for t in themen):
        for t in themen:
            if len(ergebnis_) < anzahl and len(gruppen.get(t, [])) > runde:
                ergebnis_.append(gruppen[t][runde])
        runde += 1
    return ergebnis_


def auswahl(m: lernmodell.Modul, muendlich: list[dict], n_karten: int = KARTEN,
            n_muendlich: int = MUENDLICH) -> list[dict]:
    """Fragen des Tests: Karten und mündliche Fragen reihum über die Themen, mündliche eingestreut."""
    themen = themen_reihenfolge(m)
    karten = {}
    for i, k in m.karten.items():  # ungesehene Karten zuerst, sonst Reihenfolge der Datei
        karten.setdefault(k["thema"], []).append(i)
    for t in karten:
        karten[t].sort(key=lambda i: i in m.zustand)
    fragen_m = {}
    for f in muendlich:
        fragen_m.setdefault(f.get("thema"), []).append(f["id"])
    k_liste = [{"typ": "karte", "id": i, "thema": m.karten[i]["thema"]} for i in reihum(karten, themen, n_karten)]
    thema_m = {f["id"]: f.get("thema") for f in muendlich}
    m_liste = [{"typ": "muendlich", "id": i, "thema": thema_m[i]} for i in reihum(fragen_m, themen, n_muendlich)]
    if not m_liste:
        return k_liste
    abstand = max(1, -(-len(k_liste) // (len(m_liste) + 1))) if k_liste else 1
    gemischt = []
    for nr, k in enumerate(k_liste, 1):
        gemischt.append(k)
        if nr % abstand == 0 and m_liste:
            gemischt.append(m_liste.pop(0))
    return gemischt + m_liste


def einladung(name: str, fragen: list[dict]) -> Nachricht:
    n_k = sum(1 for f in fragen if f["typ"] == "karte")
    n_m = len(fragen) - n_k
    teile = aufzaehlen([mehrzahl(n_k, "Karte", "Karten") if n_k else "",
                        mehrzahl(n_m, "mündliche Frage", "mündliche Fragen") if n_m else ""])
    text = (f"Eingangstest {name}: ca. {minuten(n_k, n_m)} Minuten, ohne Vorbereitung.\n"
            "Ich prüfe, was du schon weißt. Danach kommt je Thema erst die Grundlage, dann die Karten.\n"
            f"Es kommen {teile}.\n"
            "Du kannst jederzeit aufhören, das Ergebnis bis dahin zählt.")
    return Nachricht(text, EINLADUNG_KNOEPFE)


def starten(modul: str, fragen: list[dict], jetzt: datetime, block: dict | None = None) -> dict:
    return {"art": "eingangstest", "modul": modul, "datum": jetzt.date().isoformat(),
            "beginn": jetzt.isoformat(timespec="seconds"), "fragen": fragen, "pos": 0, "phase": "frage",
            "meldung": None, "antworten": [], "block": block}


def _muendlich(muendlich: list[dict], frage_id: str) -> dict:
    return next(f for f in muendlich if f["id"] == frage_id)


def frage(s: dict, m: lernmodell.Modul, muendlich: list[dict], name: str) -> Nachricht:
    f = s["fragen"][s["pos"]]
    s["phase"] = "frage"
    titel = m.themen.get(f["thema"], {}).get("titel", f["thema"])
    nr = f"Frage {s['pos'] + 1}/{len(s['fragen'])}"
    if f["typ"] == "karte":
        k = m.karten[f["id"]]
        return Nachricht(f"Eingangstest {name} · {nr} · {titel}\n{k['frage']}\n"
                         "Antworte im Kopf oder als Antwort hier. Dann aufdecken.",
                         [[ZEIGEN, ABBRECHEN]], [k["bild"]] if k.get("bild") else [])
    q = _muendlich(muendlich, f["id"])
    return Nachricht(f"Eingangstest {name} · {nr} · mündlich, ca. 3 Minuten · {titel}\n{q['frage']}\n"
                     "Antworte laut, im Kopf oder als Antwort hier. Dann kommt die Musterantwort.",
                     [[MUSTER, ABBRECHEN]])


def _aufdecken(s: dict, m: lernmodell.Modul, muendlich: list[dict], rubrik: dict, eigene: str) -> Nachricht:
    f = s["fragen"][s["pos"]]
    nr = f"Frage {s['pos'] + 1}/{len(s['fragen'])}"
    deine = f"\nDeine Antwort: „{kuerzen(eigene, 200)}“" if eigene else ""
    s["phase"] = "antwort"
    if f["typ"] == "karte":
        k = m.karten[f["id"]]
        return Nachricht(f"Antwort zu {nr}:\n{k['antwort']}\nQuelle: {k['quelle']}{deine}\nWie gut wusstest du es?",
                         [list(lernmodell.BEWERTUNGEN), [ABBRECHEN]])
    q = _muendlich(muendlich, f["id"])
    bewertung = q.get("bewertung", {})
    punkte = {p["id"]: p.get("titel", p["id"]) for p in rubrik.get("punkte", [])}
    rubrik_text = aufzaehlen([punkte.get(r, r) for r in bewertung.get("rubrik", [])])
    darauf = f"\nDarauf kommt es an: {bewertung['erfuellt']}." if bewertung.get("erfuellt") else ""
    teilweise = f"\nTeilweise heißt: {bewertung['teilweise']}." if bewertung.get("teilweise") else ""
    quellen = "; ".join(q.get("quellen", []))
    return Nachricht(f"Musterantwort zu {nr}:{darauf}\nWie gut war deine Antwort?{deine}\n\n{q['musterantwort']}"
                     f"{teilweise}" + (f"\nPunkte der Bewertung: {rubrik_text}." if rubrik_text else "")
                     + (f"\nQuellen: {quellen}" if quellen else ""),
                     [list(SELBST), [ABBRECHEN]])


def werten(s: dict, m: lernmodell.Modul, bewertung: int, jetzt: datetime) -> None:
    """Die offene Frage bewerten und eine weitergehen (Knöpfe in weiter, Gespräch in unterricht.py)."""
    f = s["fragen"][s["pos"]]
    zusatz = {"art": "eingangstest"}
    if f["typ"] == "karte":
        m.bewerten(f["id"], bewertung, jetzt, zusatz)
    else:
        m.vermerken(f["id"], f["thema"], bewertung, jetzt, zusatz)
    s["antworten"].append({**f, "bewertung": bewertung})
    s["pos"], s["phase"] = s["pos"] + 1, "frage"


def weiter(s: dict, m: lernmodell.Modul, muendlich: list[dict], rubrik: dict, text: str, jetzt: datetime,
           name: str) -> tuple[dict, Nachricht | None, str | None]:
    """Klick oder Antwort. Gibt (Sitzung, nächste Nachricht, Ende) zurück; Ende ist None, solange der Test läuft,
    sonst "fertig", "abgebrochen" oder "zeit_um" (dann baut der Aufrufer das Ergebnis)."""
    text = text.strip()
    if text.lower() == ABBRECHEN.lower():
        return s, None, "abgebrochen"
    f = s["fragen"][s["pos"]]
    if s["phase"] == "frage":
        return s, _aufdecken(s, m, muendlich, rubrik, "" if text in (ZEIGEN, MUSTER) else text), None
    knoepfe = lernmodell.BEWERTUNGEN if f["typ"] == "karte" else SELBST
    bewertung = next((w for b, w in knoepfe.items() if b.lower() == text.lower()), None)
    if bewertung is None:
        return s, Nachricht("Bitte bewerte mit einem der Knöpfe.", [list(knoepfe), [ABBRECHEN]]), None
    werten(s, m, bewertung, jetzt)
    if s["pos"] >= len(s["fragen"]):
        return s, None, "fertig"
    if jetzt >= datetime.fromisoformat(s["beginn"]) + timedelta(minutes=MAX_MINUTEN):
        return s, None, "zeit_um"
    return s, frage(s, m, muendlich, name), None


def auswerten(s: dict, m: lernmodell.Modul, grund: str, jetzt: datetime) -> dict:
    themen = {}
    for a in s["antworten"]:
        t = themen.setdefault(a["thema"], {"id": a["thema"], "titel": m.themen.get(a["thema"], {}).get(
            "titel", a["thema"]), "score": m.score(a["thema"]), "treffer": 0, "gesamt": 0})
        t["gesamt"] += 1
        t["treffer"] += a["bewertung"] >= lernmodell.RICHTIG_AB
    for t in themen.values():
        t["quote"] = round(t["treffer"] / t["gesamt"], 2)
    liste = sorted(themen.values(), key=lambda t: (-t["score"], t["id"]))
    schwach = sorted((t for t in liste if t["quote"] < 1), key=lambda t: (t["quote"], -t["score"]))[:3]
    treffer = sum(t["treffer"] for t in liste)
    n = len(s["antworten"])
    return {"modul": s["modul"], "datum": s["datum"], "beginn": s["beginn"],
            "ende": jetzt.isoformat(timespec="seconds"), "grund": grund, "geplant": len(s["fragen"]),
            "beantwortet": n, "treffer": treffer, "quote": round(treffer / n, 2) if n else None, "themen": liste,
            "schwaechste": [t["id"] for t in schwach], "fragen": s["antworten"]}


def ablegen(ordner: Path, ergebnis_: dict) -> Path:
    ziel = ordner / "eingangstest"
    ziel.mkdir(parents=True, exist_ok=True)
    pfad, nr = ziel / f"{ergebnis_['datum']}.json", 2
    while pfad.exists():
        pfad, nr = ziel / f"{ergebnis_['datum']}-{nr}.json", nr + 1
    lernmodell.schreibe_json(pfad, ergebnis_)
    return pfad


def ergebnisse(ordner: Path, datum: str | None = None) -> list[dict]:
    """Abgelegte Ergebnisse eines Moduls (optional nur eines Tages), älteste zuerst."""
    ziel = ordner / "eingangstest"
    if not ziel.is_dir():
        return []
    dateien = sorted(ziel.glob(f"{datum or ''}*.json"))
    return [lernmodell.lies_json(p, {}) for p in dateien]


def lernthemen(themen: dict[str, dict], letztes: dict | None) -> list[str]:
    """Reihenfolge der Themen für Lernblöcke: schwächste aus dem letzten Eingangstest zuerst (Quote, dann Score),
    danach die übrigen ab Score 3 nach Score. Ohne Test: Score 5 zuerst, dann 4 und 3."""
    reihe = list(themen)
    nach_score = sorted([t for t in reihe if themen[t].get("score", 0) >= MIN_SCORE],
                        key=lambda t: (-themen[t].get("score", 0), reihe.index(t)))
    if not letztes or not letztes.get("themen"):
        return nach_score
    getestet = sorted((t for t in letztes["themen"] if t["id"] in themen and t["quote"] < 1),
                      key=lambda t: (t["quote"], -t.get("score", 0)))
    zuerst = [t["id"] for t in getestet]
    return zuerst + [t for t in nach_score if t not in zuerst]


GRUND_TEXT = {"fertig": "", "abgebrochen": "Abgebrochen nach {n} von {g} Fragen.",
              "zeit_um": "Die 30 Minuten waren um, nach {n} von {g} Fragen."}


def ergebnis_nachricht(e: dict, name: str, wartet: str, naechstes: str) -> Nachricht:
    n, g = e["beantwortet"], e["geplant"]
    if not n:
        return Nachricht(ergebnis(f"Eingangstest {name} abgebrochen, noch ohne Antwort.",
                                  "noch nichts, der Test zählt nicht.", wartet, naechstes))
    titel = {t["id"]: t["titel"] for t in e["themen"]}
    schwach = aufzaehlen([f"„{titel[t]}“" for t in e["schwaechste"]])
    kopf = f"Eingangstest {name}: {gewusst(e['treffer'], n)}, also {round(e['quote'] * 100)} %."
    grund = GRUND_TEXT[e["grund"]].format(n=n, g=g)
    erledigt = f"{mehrzahl(n, 'Frage', 'Fragen')} beantwortet, {e['treffer']} davon gewusst."
    zeilen = [f"{t['titel']}: {t['treffer']} von {t['gesamt']}" for t in e["themen"]]
    einzelheiten = "\n".join(([f"Am schwächsten: {schwach}."] if schwach else []) + ([grund] if grund else [])
                             + ["Je Thema:"] + zeilen)
    return Nachricht(ergebnis(kopf, erledigt, wartet, naechstes, einzelheiten))
