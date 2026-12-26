"""Prüfregeln für Schichten, reine Funktionen ohne Datenbank und Netz.

Quellen (gesetze-im-internet.de, gelesen 23.12.2026): ArbZG §§ 2-5, JArbSchG §§ 8, 13, 14, TzBfG § 12 Abs. 3,
SGB IV § 8. Schwere "sperre" verhindert das Einteilen, "warnung" zeigt nur an: Das letzte Wort hat die Leitung.
Vereinfachung: Als Arbeitstag zählt der Tag, an dem die Schicht beginnt. Jugendliche unter 16 sind nicht abgedeckt.
"""

import math
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

ZONE = ZoneInfo("Europe/Berlin")
UTC = ZoneInfo("UTC")

# Je Jahr: Mindestlohn (Cent), Minijob-Grenze (Euro), Aufschlag des Arbeitgebers auf den Lohn in Prozent.
# minijob 2027 laut Minijob-Zentrale: KV 17,5 + RV 15 + Steuer 2 + U1 0,8 + U2 0,22 + Insolvenz 0,12. Steuer 5 statt 2
# war am 23.12.2026 nur geplant. sv und werkstudent sind Schätzwerte, je Vertrag überschreibbar.
WERTE = {
    2026: {"mindestlohn": 1390, "minijob": 603, "aufschlag": {"minijob": 31.17, "sv": 22.0, "werkstudent": 11.0}},
    2027: {"mindestlohn": 1460, "minijob": 633, "aufschlag": {"minijob": 35.64, "sv": 22.0, "werkstudent": 11.0}},
}
ARTEN = ("minijob", "sv", "werkstudent")
WOCHEN_JE_MONAT = 13 / 3


def werte(tag: date) -> dict:
    """Werte des Jahres, sonst des nächsten bekannten Jahres."""
    return WERTE[min(max(tag.year, min(WERTE)), max(WERTE))]


@dataclass(frozen=True)
class Schicht:
    """von und bis in Minuten ab 0 Uhr des Tages, bis darf über Mitternacht (1440) gehen."""

    id: int
    tag: date
    von: int
    bis: int
    pause: int = 0
    gaststaette: bool = True
    lohn_minijob: int = 0  # Stundenlohn in Cent, falls der Vertrag dazu ein Minijob ist

    @property
    def beginn(self) -> datetime:
        return zeitpunkt(self.tag, self.von)

    @property
    def ende(self) -> datetime:
        return zeitpunkt(self.tag, self.bis)

    @property
    def minuten(self) -> int:
        return arbeitsminuten(self.tag, self.von, self.bis, self.pause)


def zeitpunkt(tag: date, minute: int) -> datetime:
    """Ortszeit nach UTC, damit Nächte mit Zeitumstellung stimmen."""
    tage, rest = divmod(minute, 1440)
    ort = datetime.combine(tag + timedelta(days=tage), time(rest // 60, rest % 60), ZONE)
    return ort.astimezone(UTC)


def arbeitsminuten(tag: date, von: int, bis: int, pause: int) -> int:
    dauer = (zeitpunkt(tag, bis) - zeitpunkt(tag, von)).total_seconds() / 60
    return max(0, round(dauer) - pause)


def pflichtpause(dauer: int) -> int:
    """§ 4 ArbZG: 30 Minuten ab mehr als 6, 45 ab mehr als 9 Stunden Arbeitszeit. dauer = Anwesenheit in Minuten."""
    if dauer - 30 > 540:
        return 45
    return 30 if dauer > 360 else 0


def hinweis(regel: str, schwere: str, text: str) -> dict:
    return {"regel": regel, "schwere": schwere, "text": text}


def stunden_text(minuten: float) -> str:
    return f"{minuten / 60:.2f}".rstrip("0").rstrip(".").replace(".", ",") + " h"


def _verfuegbar(schicht: Schicht, eintrag) -> list[dict]:
    if eintrag is None:
        return []
    von, bis = eintrag
    if von is None:
        return [hinweis("verfuegbar", "warnung", "kann nicht")]
    if schicht.von < von or (schicht.bis > bis and bis != 1440):  # bis 24 Uhr heißt: so lange wie nötig
        return [hinweis("verfuegbar", "warnung", f"kann {uhr(von)}–{uhr(bis)}")]
    return []


def uhr(minute: int) -> str:
    h, m = divmod(minute, 60)
    h = h if h <= 24 else h - 24
    return f"{h}:{m:02d}" if m else str(h)


def pruefe(schicht: Schicht, andere: list[Schicht], verfuegbar=None, volljaehrig_ab: date | None = None) -> list[dict]:
    """Was spricht dagegen, diese Schicht zusätzlich zu den anderen der Person zu arbeiten (beide Betriebe)?

    verfuegbar: None = kein Eintrag (kann), (None, None) = kann nicht, (von, bis) = nur in dieser Zeit.
    """
    andere = [s for s in andere if s.id != schicht.id]
    if any(s.beginn < schicht.ende and schicht.beginn < s.ende for s in andere):
        return [hinweis("doppelt", "sperre", "arbeitet schon")]
    funde = _verfuegbar(schicht, verfuegbar)
    jung = volljaehrig_ab is not None and schicht.tag < volljaehrig_ab

    heute = [s for s in andere if s.tag == schicht.tag] + [schicht]
    minuten = sum(s.minuten for s in heute)
    if minuten > (480 if jung else 600):
        funde.append(hinweis("tag", "sperre", f"{stunden_text(minuten)} am Tag"))

    # Ruhezeit: zwischen den Arbeitstagen davor und danach, geteilte Dienste am selben Tag zählen nicht
    davor = [s for s in andere if s.tag < schicht.tag]
    danach = [s for s in andere if s.tag > schicht.tag]
    luecken = []
    if davor:
        letzter = max(davor, key=lambda s: s.ende)
        luecken.append((min(s.beginn for s in heute) - letzter.ende, [letzter, *heute]))
    if danach:
        naechster = min(danach, key=lambda s: s.beginn)
        luecken.append((naechster.beginn - max(s.ende for s in heute), [naechster, *heute]))
    for luecke, beteiligt in luecken:
        ruhe = luecke.total_seconds() / 60
        kuerzbar = all(s.gaststaette for s in beteiligt) and not jung  # § 5 Abs. 2 ArbZG
        if ruhe < (720 if jung else 600 if kuerzbar else 660):
            funde.append(hinweis("ruhe", "sperre", f"{stunden_text(ruhe)} Ruhe"))
        elif ruhe < 660:
            funde.append(hinweis("ruhe", "warnung", f"{stunden_text(ruhe)} Ruhe, Ausgleich nötig"))

    if jung:
        grenze = 1320 if schicht.gaststaette else 1200
        if schicht.von < 360 or schicht.bis > grenze:
            funde.append(hinweis("jugend", "sperre", f"unter 18, nur 6–{uhr(grenze)}"))
    dauer = schicht.bis - schicht.von
    if schicht.pause < pflichtpause(dauer):
        funde.append(hinweis("pause", "warnung", f"Pause unter {pflichtpause(dauer)} min"))
    woche = sum(s.minuten for s in andere if s.tag.isocalendar()[:2] == schicht.tag.isocalendar()[:2])
    if woche + schicht.minuten > (2400 if jung else 2880):
        funde.append(hinweis("woche", "sperre" if jung else "warnung", f"{stunden_text(woche + schicht.minuten)} in der Woche"))
    # § 11 Abs. 3 ArbZG verlangt für Sonntagsarbeit einen Ersatzruhetag, ab dem siebten Tag am Stück wird es eng
    tage, reihe = {s.tag for s in andere}, 1
    for schritt in (-1, 1):
        n = 1
        while schicht.tag + timedelta(days=n * schritt) in tage:
            n, reihe = n + 1, reihe + 1
    if reihe > 6:
        funde.append(hinweis("reihe", "warnung", f"{reihe} Tage am Stück"))
    if schicht.lohn_minijob:
        monat = [s for s in andere if (s.tag.year, s.tag.month) == (schicht.tag.year, schicht.tag.month)]
        summe = sum(s.minuten * s.lohn_minijob for s in [*monat, schicht]) / 6000
        if summe > werte(schicht.tag)["minijob"]:
            funde.append(hinweis("minijob", "warnung", f"Minijob {math.ceil(summe)} von {werte(schicht.tag)['minijob']} €"))
    return funde


def kurzfristig(tag: date, heute: date) -> bool:
    """§ 12 Abs. 3 TzBfG: Einsatz mindestens vier Tage vorher mitteilen (der Tag der Mitteilung zählt nicht mit)."""
    return (tag - heute).days < 5


def kosten_cent(minuten: int, lohn_cent: int, art: str, tag: date, aufschlag: float | None = None) -> int:
    """Lohn plus Arbeitgeberanteil. Ohne Urlaub, Krankheit und Berufsgenossenschaft."""
    prozent = werte(tag)["aufschlag"][art] if aufschlag is None else aufschlag
    return round(minuten / 60 * lohn_cent * (1 + prozent / 100))
