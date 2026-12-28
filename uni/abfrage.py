"""Kartenabfrage über alle Module (Teil von uni-lernen, ohne Netz, getestet).

Eine Abfrage hat höchstens woche.abfrage_minuten (Vorgabe 15 Minuten, 45 Sekunden je Karte). Die Karten kommen aus
mehreren Modulen: Der Anteil eines Moduls richtet sich nach der Nähe seiner nächsten Prüfung und dem Score der
Karten, die anstehen (gewicht); innerhalb eines Moduls wählt lernmodell.Modul.auswahl (fällige vor neuen, über
Themen gemischt). Die Module kommen nacheinander, das mit dem größten Gewicht zuerst. Bewertet wird wie bisher über
lernmodell.Modul.bewerten. „Nochmal“ stellt die Karte am Ende einmal neu, „Später“ pausiert eine Stunde.

Sitzung (in sitzung.json unter "aktiv"):
  {"art": "abfrage", "datum", "slot": "12:30", "warteschlange": [[modul, karte], ...], "wiederholt": [...],
   "phase": "frage|antwort|pause|fertig", "meldung", "erledigt", "richtig", "pause_bis", "je_modul": {m: [n, r]}}
"""

from datetime import datetime, timedelta

import lernmodell
from lerntexte import Nachricht, aufzaehlen, ergebnis, gewusst, mehrzahl

ZEIGEN, SPAETER = "Antwort zeigen", "Später"
FRAGE_KNOEPFE = [[ZEIGEN, SPAETER]]
BEWERTEN_KNOEPFE = [list(lernmodell.BEWERTUNGEN)]
PAUSE = timedelta(hours=1)
NAH_TAGE = 3       # näher als 3 Tage zählt wie 3 Tage
OHNE_TERMIN_TAGE = 60


def gewicht(m: lernmodell.Modul, ids: list[str], tage_bis_pruefung: int | None) -> float:
    """Mittlerer Score der anstehenden Karten geteilt durch die Tage bis zur nächsten Prüfung."""
    if not ids:
        return 0.0
    score = sum(max(1, m.score(m.karten[i]["thema"])) for i in ids) / len(ids)
    tage = OHNE_TERMIN_TAGE if tage_bis_pruefung is None else max(NAH_TAGE, tage_bis_pruefung)
    return score / tage


def anteile(gewichte: dict[str, float], verfuegbar: dict[str, int], gesamt: int) -> dict[str, int]:
    """gesamt Plätze nach Gewicht verteilen (größter Rest), nie mehr als verfügbar; Übriges geht an die anderen."""
    ergebnis = {m: 0 for m in gewichte}
    frei = min(gesamt, sum(verfuegbar.get(m, 0) for m in gewichte))
    while frei > 0:
        offen = {m: g for m, g in gewichte.items() if g > 0 and ergebnis[m] < verfuegbar.get(m, 0)}
        if not offen:
            break
        summe = sum(offen.values())
        roh = {m: frei * g / summe for m, g in offen.items()}
        zuteilung = {m: min(int(r), verfuegbar[m] - ergebnis[m]) for m, r in roh.items()}
        rest = frei - sum(zuteilung.values())
        for m in sorted(offen, key=lambda x: (-(roh[x] - int(roh[x])), -offen[x])):
            if rest and ergebnis[m] + zuteilung[m] < verfuegbar[m]:
                zuteilung[m] += 1
                rest -= 1
        if not sum(zuteilung.values()):
            break
        for m, n in zuteilung.items():
            ergebnis[m] += n
            frei -= n
    return ergebnis


def auswahl(module: dict[str, lernmodell.Modul], tage: dict[str, int | None], jetzt: datetime,
            max_karten: int) -> list[list[str]]:
    """[[modul, karte], ...] für eine Abfrage."""
    verfuegbar = {name: m.auswahl(jetzt, max_karten=max_karten) for name, m in module.items()}
    gewichte = {name: gewicht(m, verfuegbar[name], tage.get(name)) for name, m in module.items()}
    zahl = anteile(gewichte, {n: len(v) for n, v in verfuegbar.items()}, max_karten)
    reihenfolge = sorted(module, key=lambda n: -gewichte[n])
    return [[n, i] for n in reihenfolge if zahl[n] for i in module[n].auswahl(jetzt, max_karten=zahl[n])]


def starten(module: dict[str, lernmodell.Modul], tage: dict[str, int | None], jetzt: datetime, slot: str,
            max_karten: int, namen: dict[str, str]) -> tuple[dict, Nachricht | None]:
    s = {"art": "abfrage", "datum": jetzt.date().isoformat(), "slot": slot,
         "warteschlange": auswahl(module, tage, jetzt, max_karten), "wiederholt": [], "phase": "fertig",
         "meldung": None, "erledigt": 0, "richtig": 0, "pause_bis": None, "je_modul": {}}
    if not s["warteschlange"]:
        return s, None
    return s, frage(s, module, namen)


def frage(s: dict, module: dict[str, lernmodell.Modul], namen: dict[str, str]) -> Nachricht:
    modul, karte_id = s["warteschlange"][0]
    m = module[modul]
    k = m.karten[karte_id]
    gesamt = s["erledigt"] + len(s["warteschlange"])
    titel = m.themen.get(k["thema"], {}).get("titel", k["thema"])
    kopf = ""
    if s["erledigt"] == 0 and s["phase"] != "pause":
        minuten = max(1, round(gesamt * lernmodell.SEKUNDEN_PRO_KARTE / 60))
        anzahl_module = len({x[0] for x in s["warteschlange"]})
        aus = f" aus {anzahl_module} Modulen" if anzahl_module > 1 else ""
        kopf = f"Abfrage: {mehrzahl(gesamt, 'Karte', 'Karten')}{aus}, ca. {mehrzahl(minuten, 'Minute', 'Minuten')}.\n"
    s["phase"] = "frage"
    text = (f"{kopf}Karte {s['erledigt'] + 1}/{gesamt} · {namen.get(modul, modul)} · {titel} "
            f"(Wichtigkeit {m.score(k['thema'])}/5)\n{k['frage']}\n"
            "Erst selbst antworten, im Kopf oder als Antwort hier. Dann aufdecken.")
    return Nachricht(text, FRAGE_KNOEPFE, [k["bild"]] if k.get("bild") else [])


def weiter(s: dict, module: dict[str, lernmodell.Modul], text: str, jetzt: datetime,
           namen: dict[str, str]) -> tuple[dict, Nachricht | None]:
    """Jans Klick oder Antwort auf die zuletzt gesendete Abfrage-Meldung. Am Ende phase "fertig" (Bilanz macht
    der Aufrufer mit bilanz(), weil er weiß, was als Nächstes kommt)."""
    text = text.strip()
    if s["phase"] == "pause":  # Jan meldet sich vor Ablauf der Pause
        return s, frage(s, module, namen)
    if s["phase"] == "frage":
        if text == SPAETER:
            s["phase"], s["pause_bis"] = "pause", (jetzt + PAUSE).isoformat()
            return s, Nachricht(f"In Ordnung, ich frage um {jetzt + PAUSE:%H:%M} Uhr wieder.")
        modul, karte_id = s["warteschlange"][0]
        k = module[modul].karten[karte_id]
        eigene = f"\nDeine Antwort: „{text}“" if text != ZEIGEN else ""
        s["phase"] = "antwort"
        gesamt = s["erledigt"] + len(s["warteschlange"])
        return s, Nachricht(f"Antwort zu Karte {s['erledigt'] + 1}/{gesamt}:\n{k['antwort']}\nQuelle: {k['quelle']}"
                            f"{eigene}\nWie gut wusstest du es?", BEWERTEN_KNOEPFE)
    if s["phase"] == "antwort":
        bewertung = next((w for b, w in lernmodell.BEWERTUNGEN.items() if b.lower() == text.lower()), None)
        if bewertung is None:
            return s, Nachricht("Bitte bewerte mit einem der Knöpfe.", BEWERTEN_KNOEPFE)
        modul, karte_id = s["warteschlange"].pop(0)
        module[modul].bewerten(karte_id, bewertung, jetzt)
        richtig = bewertung >= lernmodell.RICHTIG_AB
        s["erledigt"] += 1
        s["richtig"] += richtig
        n, r = s["je_modul"].get(modul, [0, 0])
        s["je_modul"][modul] = [n + 1, r + richtig]
        if bewertung == 1 and [modul, karte_id] not in s["wiederholt"]:
            s["warteschlange"].append([modul, karte_id])
            s["wiederholt"].append([modul, karte_id])
        if s["warteschlange"]:
            return s, frage(s, module, namen)
        s["phase"] = "fertig"
        return s, None
    return s, None


def je_modul_text(je_modul: dict[str, list[int]], namen: dict[str, str]) -> str:
    return aufzaehlen([f"{namen.get(m, m)} {r} von {n}" for m, (n, r) in je_modul.items()])


def bilanz(s: dict, namen: dict[str, str], wartet: str, naechstes: str) -> Nachricht:
    s["phase"] = "fertig"
    kopf = f"Abfrage fertig: {gewusst(s['richtig'], s['erledigt'])}."
    erledigt = f"{mehrzahl(s['erledigt'], 'Karte', 'Karten')} bewertet, {s['richtig']} gewusst."
    teile = je_modul_text(s["je_modul"], namen)
    return Nachricht(ergebnis(kopf, erledigt, wartet, naechstes, f"Je Modul: {teile}." if teile else ""))
