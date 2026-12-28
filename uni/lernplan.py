"""Prüfungsphase: Dateien, Fristen, Entscheidungen, Planer und Kalenderdatei für uni-lernen (ohne Netz, getestet).

Alle Dateien liegen in data/lernen/ (nicht im Repo). Jan oder ein Chat pflegt sie von Hand, lernen.py liest sie bei
jedem Lauf neu. Uhrzeiten "HH:MM", Daten "JJJJ-MM-TT", Zeitpunkte "JJJJ-MM-TTTHH:MM" (Europe/Berlin).

woche.json – Jans typische Woche
  {"quelle": "Vorgabe, Jan noch nicht gefragt",
   "morgen": "07:30", "abend": "20:30",                    # Morgen- und Abendschleife
   "abfrage": {"zeiten": ["10:00", "14:30"],               # Kartenabfragen; jede gilt bis zur nächsten bzw. "bis"
               "minuten": 15, "bis": "15:00",
               "tage": ["di", "mi", "do", "fr"],           # ohne Angabe: jeden Tag
               "freie_tage": {"zeiten": ["18:00"], "bis": "20:15"},  # an allen anderen Tagen, nur wenn Jan die Frage
                                                           # danach mit Ja beantwortet (wirkung feld "freie_tage")
               "module": ["holzschutz", ...]},             # Module mit Karten, die abgefragt werden
   "lernfenster": {"mo": [["09:00", "11:30"], ["14:00", "16:30"]], "di": ..., "sa": [...], "so": []},
   "feiertage": "BB",                                      # Feiertage des Lands aus agentkit.termine: frei
   "frei": ["2027-01-01"],                                 # weitere freie Tage von Hand (kein Block, keine Abfrage)
   "puffer": 0.2,                                          # Anteil der freien Lernzeit, der frei bleibt
   "max_bloecke": 3, "pause_minuten": 10,                  # Blöcke am Tag, Abstand zwischen zwei Blöcken
   "schichtplan": {"person": "Jan", "weg_minuten": 30}}    # optional: veröffentlichte Schichten zählen als belegt

pruefungen.json – Prüfungen je Modul (RSPO § 12 Abs. 3: Abmeldung bis 7 Kalendertage vor Prüfungsbeginn)
  {"quelle": "...", "module": {"<modul>": {
       "name": "Holzschutz", "titel": "Fachplanung im Hochbau 2",
       "dabei": true | false | null,                       # null: offen (zählt wie dabei, bis Jan entscheidet)
       "karten": true,                                     # Modul hat Karten in data/lernen/<modul>/
       "pruefungen": [{"id": "hs-muendlich", "art": "mündliche Prüfung",
                       "beginn": "2027-01-28T11:00" | "2027-02-26" | null,   # nur Datum: Uhrzeit offen
                       "ende": "..." | null, "abgabe": false,  # abgabe: Frist, kein Termin (belegt keine Zeit)
                       "termin": "3. Prüfungswoche",       # Text, solange beginn fehlt
                       "quelle": "emma 22.11.2026",
                       "abmeldefrist": "2027-01-20",       # optional, sonst beginn minus 7 Tage
                       "abmeldefrist_quelle": "...",
                       "entscheiden": true,                # Entscheidungstag (Frist minus 2 Tage) mit Knöpfen
                       "schwelle": 0.7, "schwelle_quelle": "Vorgabe, mit Jan festlegen"}]}}}

arbeit.json – Arbeitsliste für den Planer
  {"quelle": "...", "posten": [{
       "id": "vortrag-cp", "modul": "computerbasierte-planung",
       "art": "eingangstest|karten|muendlich|probeklausur|vortrag|schreiben|lernen",
                                                           # lernen: Themen mit vorhandenem Material, je Block ein
                                                           # Thema (schwächste aus dem letzten Eingangstest zuerst)
       "titel": "Vortrag üben", "minuten": 20, "anzahl": 3,  # anzahl Einheiten zu je minuten
       "frist": "2027-01-25" | null, "frueheste": "2026-12-28" | null, "abhaengig_von": ["posten-id"],
       "ziel": "2027-01-15" | null,                        # optional: soll bis dahin fertig sein (z. B. Probe vor dem
                                                           # Entscheidungstag). Zählt nur für die Reihenfolge, danach
                                                           # rückt der Posten nach; Konflikt erst an der frist
       "link": "https://..." | null | false,               # null: Portal (Üben bzw. Modulseite), false: kein Link
       "notiz": "..." | null,                              # Satz für Jan, steht beim Block (z. B. „Gliederung …“)
       "blatt": "data/lernen/<modul>/blaetter/x.pdf" | null, # geht als Anhang mit dem Tagesplan
       "pruefung": "<prüfungs-id>" | null,                 # nach „Abmelden“ für diese Prüfung nicht mehr geplant
       "am_tag": 2,                                        # optional (Vorgabe 1): so viele Einheiten an einem Tag,
                                                           # die zweite nur in Zeit, die sonst frei bliebe
       "vorrang_bis": "2027-01-04",                        # nur Eingangstest: bis dahin kommen Karten des Moduls erst
                                                           # nach dem Test (er misst ohne Vorbereitung)
       "ergebnis": "prozent|rubrik|vortrag",               # optional: nach „Erledigt“ fragt uni nach dem Ergebnis
                                                           # der Probe (ERGEBNISSE), es steht am Entscheidungstag
       "taeglich": false}]}                                # taeglich: läuft über die Abfragezeiten, kein Block

arbeit_stand.json – Fortschritt (schreibt lernen.py)
  {"erledigt": {"<posten-id>": 2}, "weggelassen": ["<posten-id>"], "nach_frist": ["<posten-id>"]}

entscheidungen.json – offene Fragen an Jan (lernen.py ergänzt Entscheidungstage und Konflikte)
  {"entscheidungen": [{
       "id": "nachhaltigkeit-dabei", "art": "frage|antreten|konflikt|ergebnis", "frage": "...",
       "knoepfe": ["Ja, dabei", "Nein, später"], "frist": "2027-02-02" | null, "zeigen_ab": "2026-12-28",
       "wirkung": {"modul": "nachhaltigkeit" | null, "feld": "dabei|schwelle|...", "werte": {"Ja, dabei": true}},
       "modul": ..., "pruefung": ..., "posten": ...,       # je nach art
       "status": "offen|beantwortet|entfallen", "antwort": null,   # entfallen: Modul nicht dabei "beantwortet_am": null, "gezeigt": ["2026-12-28"],
       "quelle": "..."}]}
  Jede offene Entscheidung kommt höchstens einmal in der Morgenschleife (Feld gezeigt), "Morgen nochmal" setzt
  zeigen_ab auf morgen. Die Knöpfe der Nachricht wirken weiter, bis Jan antwortet. Mit "am_fristtag": true kommt sie
  am Tag der Frist noch einmal (nur „Hast du dich in emma abgemeldet?“, siehe abmeldung_nachfragen: sonst droht 5,0).
  „Abmelden“ am Entscheidungstag nimmt das ganze Modul aus dem Plan (emma führt eine Anmeldung je Modul).
  Fragen mit Abmeldefrist (antreten, abgemeldet?) kommen an ihrem Tag immer, auch mehrere; sonst höchstens eine
  Entscheidung am Tag (entscheidungen_heute). Konflikte mit Prüfung gibt es je Modul höchstens einen, erst ab
  MIN_FEHLSTUNDEN und nur vor der Abmeldefrist: Danach gibt es nichts mehr zu entscheiden, der Abend nennt sie weiter.

Planer (planen): Blöcke je Tag aus den Lernfenstern minus belegter Zeiten (Kalender, Schichten, Prüfungen), höchstens
max_bloecke, puffer der freien Zeit bleibt frei, je Posten eine Einheit am Tag (mehr nur mit am_tag, in Zeit, die
kein anderer Posten braucht). Reihenfolge nach der
wirksamen Frist (eigene Frist, sonst die früheste der abhängigen Posten, sonst Prüfungsbeginn des Moduls minus 1 Tag),
ein ziel zieht vor. Eingangstests kommen vor allem anderen desselben Moduls und haben selbst nur ein Ziel: Auch ein
später Test kommt noch in den Plan, sonst stünde das Modul still. Was nicht vor die Frist passt, wird nicht
gequetscht, sondern kommt als Konflikt zurück.
"""

import json
import re
import sqlite3
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from agentkit import kalender

ZONE = ZoneInfo("Europe/Berlin")
TAGE_KURZ = ("mo", "di", "mi", "do", "fr", "sa", "so")
WOCHENTAGE = ("Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag")
ARTEN = ("eingangstest", "karten", "muendlich", "probeklausur", "vortrag", "schreiben", "lernen")
ABMELDUNG_TAGE = 7           # RSPO § 12 Abs. 3
ENTSCHEIDUNG_VORLAUF = 2     # Entscheidungstag = Abmeldefrist minus 2 Tage
SCHWELLE_VORGABE = 0.7
HORIZONT_TAGE = 70           # so weit plant der Planer höchstens voraus
PORTAL = "https://uni.meldro.de"
ANTRETEN, ABMELDEN, MORGEN_NOCHMAL = "Antreten", "Abmelden", "Morgen nochmal"
NACH_FRIST, WEGLASSEN = "Nach der Frist planen", "Weglassen"           # Konflikt ohne Prüfung
SOMMER, ANTRETEN_PASST = "Ins Sommersemester", "Antreten mit dem, was passt"  # Konflikt mit Prüfung
ABGEMELDET = "Abgemeldet"  # Antwort auf die Nachfrage, ob die Abmeldung in emma erledigt ist
PRUEFUNGSARTEN = ("lernen", "muendlich", "vortrag", "probeklausur")  # hängen ohne Feld pruefung am Modul
VORLEGEN_TAGE = 10       # Konflikt vor dem Eingangstest nur, wenn die Abmeldefrist näher ist
AENDERUNG = 0.5          # „Antreten mit dem, was passt“ gilt, bis sich die Fehlstunden um mehr als 50 % ändern
MIN_FEHLSTUNDEN = 4      # fehlt einem Modul weniger, ist das keine Entscheidung über die Prüfung wert
# Ergebnis einer Probe: Frage und Knöpfe mit Wert (Anteil bzw. zu kurz, passt, zu lang)
PROZENT = {"unter 50 %": 0.4, "50 bis 60 %": 0.55, "60 bis 70 %": 0.65, "70 bis 80 %": 0.75, "über 80 %": 0.9}
ERGEBNISSE = {
    "prozent": ("Wie viel Prozent der Punkte hattest du?", PROZENT),
    "rubrik": ("Wie viel der Rubrik hast du erfüllt?", PROZENT),
    "vortrag": ("Wie lang war dein Vortrag? Ziel sind 10 Minuten.",
                {"unter 9:30": -1, "9:30 bis 10:30": 0, "über 10:30": 1}),
}


class PlanFehler(Exception):
    pass


def lies(pfad: Path, leer):
    if not pfad.exists():
        return leer
    try:
        return json.loads(pfad.read_text(encoding="utf-8"))
    except json.JSONDecodeError as f:
        raise PlanFehler(f"{pfad.name} ist kein gültiges JSON: {f}") from None


def schreibe(pfad: Path, daten) -> None:
    pfad.parent.mkdir(parents=True, exist_ok=True)
    tmp = pfad.with_suffix(pfad.suffix + ".tmp")
    tmp.write_text(json.dumps(daten, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(pfad)


def uhrzeit(text: str) -> time:
    try:
        return time.fromisoformat(text)
    except (TypeError, ValueError):
        raise PlanFehler(f"Ungültige Uhrzeit: {text!r}") from None


def zeitpunkt(text: str | None) -> datetime | None:
    if not text:
        return None
    try:
        t = datetime.fromisoformat(text)
    except ValueError:
        raise PlanFehler(f"Ungültiger Zeitpunkt: {text!r}") from None
    return t if t.tzinfo else t.replace(tzinfo=ZONE)


def datum(text: str | None) -> date | None:
    if not text:
        return None
    try:
        return date.fromisoformat(text[:10])
    except ValueError:
        raise PlanFehler(f"Ungültiges Datum: {text!r}") from None


# ---------- Texte für Zeiten (Sprachregel: „14 Uhr“, „morgen“, „Donnerstag, 28.01.“) ----------

def uhr(t: datetime | time) -> str:
    return f"{t.hour} Uhr" if t.minute == 0 else f"{t.hour}:{t.minute:02d} Uhr"


def tag_text(d: date, heute: date) -> str:
    if d == heute:
        return "heute"
    if d == heute + timedelta(days=1):
        return "morgen"
    return f"{WOCHENTAGE[d.weekday()]}, {d:%d.%m.}"


def prozent(anteil: float) -> str:
    return f"{round(anteil * 100)} %"


# ---------- woche.json ----------

TELEGRAM_LERNEN = ("ohne_anruf", "immer", "nie")


@dataclass
class Woche:
    morgen: time
    abend: time
    abfrage_zeiten: list[time]
    abfrage_minuten: int
    abfrage_bis: time
    abfrage_module: list[str]
    lernfenster: dict[int, list[tuple[time, time]]]  # Wochentag 0 = Montag
    puffer: float = 0.2
    max_bloecke: int = 3
    pause_minuten: int = 10
    schichtplan: dict | None = None
    quelle: str = ""
    abfrage_tage: frozenset = frozenset(range(7))   # Wochentage mit Abfrage, 0 = Montag
    frei: frozenset = frozenset()                   # freie Tage (von Hand und Feiertage, siehe Lauf)
    feiertage: str | None = None                    # Bundesland für agentkit.termine
    frei_zeiten: list[time] = field(default_factory=list)  # Abfragen an freien Tagen …
    frei_bis: time = time(20, 15)
    frei_aktiv: bool = False                        # … nur, wenn Jan sie will (setzt Lauf aus den Entscheidungen)
    freie_antworten: bool = False                   # was Jan frei schreibt, beantwortet tutor.py (kostet Rechenzeit)
    telegram_lernen: str = "ohne_anruf"             # wann Telegram Lerntexte, Tests und Karten schickt (anruf.py)

    def lerntag(self, tag: date) -> bool:
        return tag not in self.frei and bool(self.lernfenster.get(tag.weekday()))

    def _ueblich(self, tag: date) -> bool:
        return tag not in self.frei and tag.weekday() in self.abfrage_tage

    def zeiten_am(self, tag: date) -> list[time]:
        """Abfragezeiten dieses Tages (keine, wenn Jan nur im Gespräch lernt)."""
        if self.telegram_lernen == "nie":
            return []
        if self._ueblich(tag):
            return self.abfrage_zeiten
        return self.frei_zeiten if self.frei_aktiv else []

    def abfrage_ende(self, tag: date) -> time:
        return self.abfrage_bis if self._ueblich(tag) else self.frei_bis

    def abfragetag(self, tag: date) -> bool:
        return bool(self.zeiten_am(tag))

    def fenster(self, tag: date) -> list[tuple[time, time]]:
        return [] if tag in self.frei else self.lernfenster.get(tag.weekday(), [])


def woche_laden(roh: dict) -> Woche:
    try:
        fenster = {}
        for i, kurz in enumerate(TAGE_KURZ):
            fenster[i] = []
            for von, bis in roh["lernfenster"].get(kurz, []):
                a, b = uhrzeit(von), uhrzeit(bis)
                if a >= b:
                    raise PlanFehler(f"Lernfenster {kurz} {von}-{bis}: Ende vor Beginn")
                fenster[i].append((a, b))
        abfrage = roh["abfrage"]
        freie_tage = abfrage.get("freie_tage") or {}
        w = Woche(morgen=uhrzeit(roh["morgen"]), abend=uhrzeit(roh["abend"]),
                  abfrage_zeiten=sorted(uhrzeit(z) for z in abfrage["zeiten"]),
                  abfrage_minuten=int(abfrage.get("minuten", 15)), abfrage_bis=uhrzeit(abfrage.get("bis", "22:00")),
                  abfrage_module=list(abfrage["module"]), lernfenster=fenster,
                  puffer=float(roh.get("puffer", 0.2)), max_bloecke=int(roh.get("max_bloecke", 3)),
                  pause_minuten=int(roh.get("pause_minuten", 10)), schichtplan=roh.get("schichtplan"),
                  quelle=roh.get("quelle", ""),
                  abfrage_tage=frozenset(TAGE_KURZ.index(t) for t in abfrage.get("tage", TAGE_KURZ)),
                  frei=frozenset(datum(d) for d in roh.get("frei", [])), feiertage=roh.get("feiertage"),
                  frei_zeiten=sorted(uhrzeit(z) for z in freie_tage.get("zeiten", [])),
                  frei_bis=uhrzeit(freie_tage.get("bis", "20:15")),
                  freie_antworten=roh.get("freie_antworten") is True,
                  telegram_lernen=roh.get("telegram_lernen", "ohne_anruf"))
    except (KeyError, TypeError, ValueError) as f:
        raise PlanFehler(f"woche.json unvollständig: {f!r}") from None
    if not 0 <= w.puffer < 1 or w.max_bloecke < 1:
        raise PlanFehler("woche.json: puffer muss zwischen 0 und 1 liegen, max_bloecke mindestens 1")
    if w.telegram_lernen not in TELEGRAM_LERNEN:
        raise PlanFehler(f"woche.json: telegram_lernen ist {w.telegram_lernen!r}, möglich: {', '.join(TELEGRAM_LERNEN)}")
    return w


# ---------- pruefungen.json: Fristen und Entscheidungstage ----------

@dataclass
class Pruefung:
    id: str
    modul: str
    art: str
    beginn: datetime | None
    ende: datetime | None
    termin: str
    quelle: str
    abmeldefrist: date | None
    entscheiden: bool
    schwelle: float
    zeit_offen: bool = False
    abgabe: bool = False

    @property
    def entscheidungstag(self) -> date | None:
        return self.abmeldefrist - timedelta(days=ENTSCHEIDUNG_VORLAUF) if self.abmeldefrist else None


def pruefungen_laden(roh: dict) -> dict[str, list[Pruefung]]:
    """Prüfungen je Modul, mit Abmeldefrist (eigene Angabe, sonst Beginn minus 7 Kalendertage)."""
    ergebnis = {}
    for modul, m in roh.get("module", {}).items():
        liste = []
        for p in m.get("pruefungen", []):
            beginn = zeitpunkt(p.get("beginn"))
            frist = datum(p.get("abmeldefrist")) or (beginn.date() - timedelta(days=ABMELDUNG_TAGE) if beginn else None)
            liste.append(Pruefung(
                id=p["id"], modul=modul, art=p.get("art", "Prüfung"), beginn=beginn, ende=zeitpunkt(p.get("ende")),
                termin=p.get("termin", ""), quelle=p.get("quelle", ""), abmeldefrist=frist,
                entscheiden=bool(p.get("entscheiden", True)), schwelle=float(p.get("schwelle", SCHWELLE_VORGABE)),
                zeit_offen=bool(p.get("beginn")) and len(p["beginn"]) == 10, abgabe=bool(p.get("abgabe"))))
        ergebnis[modul] = liste
    return ergebnis


def modul_name(pruefungen_roh: dict, modul: str) -> str:
    return pruefungen_roh.get("module", {}).get(modul, {}).get("name", modul)


def naechste_pruefung(pruefungen: list[Pruefung], ab: datetime) -> Pruefung | None:
    kuenftige = [p for p in pruefungen if p.beginn and p.beginn >= ab]
    return min(kuenftige, key=lambda p: p.beginn) if kuenftige else None


def antwort_wert(entscheidungen: list[dict], feld: str, modul: str | None):
    """Wert, den Jans letzte Antwort auf eine Entscheidung mit dieser Wirkung setzt (None: keine Antwort)."""
    treffer = [e for e in entscheidungen if e.get("status") == "beantwortet"
               and (e.get("wirkung") or {}).get("feld") == feld and (e.get("wirkung") or {}).get("modul") in (modul, None)
               and e.get("antwort") in (e.get("wirkung") or {}).get("werte", {})]
    if not treffer:
        return None
    letzte = max(treffer, key=lambda e: (e.get("beantwortet_am") or "", entscheidungen.index(e)))
    return letzte["wirkung"]["werte"][letzte["antwort"]]


def dabei(pruefungen_roh: dict, entscheidungen: list[dict], modul: str) -> bool:
    """Ist das Modul dieses Semester dabei? Jans Antwort vor der Datei, offen (null) zählt als dabei."""
    wert = antwort_wert(entscheidungen, "dabei", modul)
    if wert is None:
        wert = pruefungen_roh.get("module", {}).get(modul, {}).get("dabei")
    return wert is not False


def schwelle(p: Pruefung, entscheidungen: list[dict]) -> float:
    wert = antwort_wert(entscheidungen, "schwelle", p.modul)
    return float(wert) if wert is not None else p.schwelle


def abgemeldet(entscheidungen: list[dict], pruefung_id: str) -> bool:
    return any(e.get("art") == "antreten" and e.get("pruefung") == pruefung_id and e.get("antwort") == ABMELDEN
               for e in entscheidungen)


# ---------- entscheidungen.json ----------

def entscheidungen_ergaenzen(entscheidungen: list[dict], pruefungen: dict[str, list[Pruefung]],
                             namen: dict[str, str], heute: date) -> list[dict]:
    """Fehlende Entscheidungstage anlegen (eine je Prüfung mit entscheiden und Frist ab heute). Gibt neue zurück."""
    vorhanden = {e["id"] for e in entscheidungen}
    neu = []
    for modul, liste in pruefungen.items():
        for p in liste:
            eid = f"antreten-{p.id}"
            if not p.entscheiden or not p.abmeldefrist or p.abmeldefrist < heute or eid in vorhanden:
                continue
            neu.append({"id": eid, "art": "antreten", "modul": modul, "pruefung": p.id,
                        "frage": f"Trittst du zur Prüfung {namen.get(modul, modul)} ({p.art}) an?",
                        "knoepfe": [ANTRETEN, ABMELDEN, MORGEN_NOCHMAL], "frist": p.abmeldefrist.isoformat(),
                        "zeigen_ab": p.entscheidungstag.isoformat(), "status": "offen", "antwort": None,
                        "beantwortet_am": None, "gezeigt": [],
                        "wirkung": {"modul": modul, "feld": "dabei", "werte": {ABMELDEN: False}},
                        "quelle": "RSPO § 12 Abs. 3: Abmeldefrist 7 Tage vor Beginn, Entscheidung 2 Tage davor"})
    entscheidungen.extend(neu)
    return neu


def ergebnis_erfragen(entscheidungen: list[dict], block: "Block", art: str | None, heute: date) -> dict | None:
    """Nach einer erledigten Probe nach dem Ergebnis fragen (einmal je Block). None: Posten ohne Feld ergebnis."""
    eid = f"ergebnis-{block.id}"
    if art not in ERGEBNISSE or any(e["id"] == eid for e in entscheidungen):
        return None
    frage, stufen = ERGEBNISSE[art]
    e = {"id": eid, "art": "ergebnis", "modul": block.modul, "posten": block.posten, "titel": block.titel,
         "ergebnis": art, "frage": f"{block.titel}: {frage}", "knoepfe": list(stufen), "frist": None,
         "zeigen_ab": heute.isoformat(), "gezeigt": [heute.isoformat()], "zuletzt_gezeigt": heute.isoformat(),
         "status": "offen", "antwort": None, "beantwortet_am": None, "quelle": "nach dem erledigten Block"}
    entscheidungen.append(e)
    return e


def proben(entscheidungen: list[dict], modul: str) -> list[tuple[str, date, str, float | None]]:
    """Ergebnisse der Proben eines Moduls, älteste zuerst: (Titel, Tag, Antwort, Anteil oder None beim Vortrag)."""
    treffer = [e for e in entscheidungen if e.get("art") == "ergebnis" and e.get("modul") == modul
               and e.get("status") == "beantwortet"]
    treffer.sort(key=lambda e: (e["gezeigt"][0], entscheidungen.index(e)))
    return [(e["titel"], datum(e["gezeigt"][0]), e["antwort"], PROZENT.get(e["antwort"])) for e in treffer]


def abmeldung_nachfragen(entscheidungen: list[dict], modul: str, name: str, frist: date | None, heute: date,
                         zeigen_ab: date | None = None, quelle: str = "") -> dict | None:
    """Nachfrage anlegen, ob Jan sich in emma abgemeldet hat: ab morgen (oder zeigen_ab), am Tag der Frist noch einmal.

    Ohne Abmeldung zählt ein Fehlen als 5,0 (RSPO § 17 Abs. 1). None: keine Frist mehr offen oder schon angelegt."""
    eid = f"abgemeldet-{modul}"
    if not frist or frist <= heute or any(e["id"] == eid for e in entscheidungen):
        return None
    e = {"id": eid, "art": "frage", "modul": modul, "frage": f"Hast du dich in emma von {name} abgemeldet?",
         "knoepfe": [ABGEMELDET, MORGEN_NOCHMAL], "frist": frist.isoformat(),
         "zeigen_ab": (zeigen_ab or heute + timedelta(days=1)).isoformat(), "am_fristtag": True,
         "warum": "Ohne Abmeldung zählt ein Fehlen als 5,0 (RSPO § 17 Abs. 1).",
         "status": "offen", "antwort": None, "beantwortet_am": None, "gezeigt": [],
         "quelle": quelle or "Nachfrage nach Jans Antwort"}
    entscheidungen.append(e)
    return e


def konflikte_als_entscheidung(entscheidungen: list[dict], konflikte: list["Konflikt"], heute: date,
                               kurz: dict[str, str] | None = None, pruefung_von=None, vorlegen=None) -> list[dict]:
    """Konflikte als offene Entscheidungen. Gibt die neuen zurück.

    pruefung_von(k): Prüfung, an der der Posten hängt (None: keine). Dann heißen die Knöpfe „Ins Sommersemester“,
    „Antreten mit dem, was passt“, „Morgen nochmal“, sonst „Nach der Frist planen“, „Weglassen“.
    vorlegen(k, pruefung): False hält den Konflikt zurück (z. B. vor dem Eingangstest des Moduls).
    Je Posten höchstens eine offene Entscheidung, bei Konflikten mit Prüfung je Modul: Entschieden wird über die
    Prüfung, nicht über einen Übungsblock. Gezeigt wird der größte Posten, fehlstunden ist die Summe des Moduls. Nach
    „Antreten mit dem, was passt“ erst wieder, wenn sie sich um mehr als AENDERUNG geändert hat; nach anderen
    Antworten nie wieder."""
    kurz = kurz or {}
    neu = []
    mit_pruefung = {id(k): pruefung_von(k) if pruefung_von else None for k in konflikte}
    summe: dict[str, float] = {}
    for k in {k.posten: k for k in konflikte if mit_pruefung[id(k)]}.values():
        summe[k.modul] = summe.get(k.modul, 0) + k.fehlstunden
    for k in sorted(konflikte, key=lambda k: -k.fehlstunden):
        p = mit_pruefung[id(k)]
        if vorlegen and not vorlegen(k, p):
            continue
        fehlstunden = summe[k.modul] if p else k.fehlstunden
        if p and (fehlstunden < MIN_FEHLSTUNDEN or (p.abmeldefrist and p.abmeldefrist < heute)):
            continue
        frueher = [e for e in entscheidungen + neu if e.get("art") == "konflikt"
                   and (e.get("posten") == k.posten or (p and e.get("pruefung") and e.get("modul") == k.modul))]
        if frueher:
            letzte = frueher[-1]
            if letzte.get("status") == "offen" or letzte.get("antwort") != ANTRETEN_PASST:
                continue
            alt = float(letzte.get("fehlstunden") or 0)
            if alt and abs(fehlstunden - alt) / alt <= AENDERUNG:
                continue
        eid = f"konflikt-{k.posten}" + (f"-{len(frueher) + 1}" if frueher else "")
        frage = (f"„{k.titel} {kurz.get(k.modul, k.modul)}“ passt nicht mehr vor den {k.frist:%d.%m.} "
                 + ("Er ist noch nicht erledigt." if k.anzahl == 1 else
                    f"Es {'fehlt' if k.offen == 1 else 'fehlen'} {k.offen} von {k.anzahl} Blöcken, "
                    f"etwa {stunden_text(k.fehlstunden)}."))
        eintrag = {"id": eid, "art": "konflikt", "posten": k.posten, "modul": k.modul, "frage": frage,
                   "knoepfe": [NACH_FRIST, WEGLASSEN], "frist": k.frist.isoformat(), "posten_frist": k.frist.isoformat(),
                   "fehlstunden": round(fehlstunden, 1), "zeigen_ab": heute.isoformat(), "status": "offen",
                   "antwort": None, "beantwortet_am": None, "gezeigt": [], "quelle": "Planer"}
        if p is not None:
            eintrag.update(knoepfe=[SOMMER, ANTRETEN_PASST, MORGEN_NOCHMAL], pruefung=p.id,
                           abmeldefrist=p.abmeldefrist.isoformat() if p.abmeldefrist else None,
                           wirkung={"modul": k.modul, "feld": "dabei", "werte": {SOMMER: False}})
            if p.abmeldefrist and p.abmeldefrist >= heute:
                eintrag["frist"] = min(p.abmeldefrist, k.frist).isoformat()  # dringend ist, was zuerst abläuft
        neu.append(eintrag)
    entscheidungen.extend(neu)
    return neu


def konflikt_knoepfe(e: dict, heute: date) -> list[str]:
    """Knöpfe eines Konflikts für heute: nach der Abmeldefrist kein „Ins Sommersemester“, ab dem Fristtag kein
    „Morgen nochmal“ (wie bei den Entscheidungstagen)."""
    knoepfe = list(e.get("knoepfe", []))
    frist = datum(e.get("abmeldefrist"))
    if frist and frist < heute and SOMMER in knoepfe:
        knoepfe.remove(SOMMER)
    if frist and heute >= frist and MORGEN_NOCHMAL in knoepfe:
        knoepfe.remove(MORGEN_NOCHMAL)
    return knoepfe


def mit_abmeldefrist(e: dict) -> bool:
    """Entscheidungstag oder Nachfrage „abgemeldet?“: Nach der Frist ist es zu spät, also kein Aufschub."""
    return e.get("art") == "antreten" or bool(e.get("am_fristtag"))


def abgelaufen(e: dict, heute: date) -> bool:
    return mit_abmeldefrist(e) and bool(datum(e.get("frist"))) and datum(e["frist"]) < heute


def entscheidungen_heute(entscheidungen: list[dict], heute: date, frei: bool = False) -> list[dict]:
    """Was die Morgenschleife heute vorlegt: fällig, noch nicht gezeigt. Alle Fragen mit Abmeldefrist, sonst die eine
    mit der frühesten Frist. An freien Tagen (Wochenende, Feiertag) nur die mit Abmeldefrist."""
    kandidaten = [e for e in entscheidungen if e.get("status") == "offen"
                  and datum(e.get("zeigen_ab") or heute.isoformat()) <= heute
                  and (e.get("zeigen_ab") or "") not in e.get("gezeigt", []) and not abgelaufen(e, heute)]
    kandidaten.sort(key=lambda e: (e.get("frist") or "9999", entscheidungen.index(e)))
    return [e for e in kandidaten if mit_abmeldefrist(e)] or ([] if frei else kandidaten[:1])


def dringendste(entscheidungen: list[dict], heute: date) -> dict | None:
    """Die erste Entscheidung für heute (siehe entscheidungen_heute)."""
    return next(iter(entscheidungen_heute(entscheidungen, heute)), None)


def als_gezeigt(e: dict, heute: date) -> None:
    """Gezeigt wird je zeigen_ab genau einmal (Schlüssel zeigen_ab; fehlt es, nur ein einziges Mal). Mit am_fristtag
    folgt danach nur noch der Tag der Frist."""
    e.setdefault("gezeigt", []).append(e.get("zeigen_ab") or "")
    e["zuletzt_gezeigt"] = heute.isoformat()
    frist = datum(e.get("frist"))
    if e.get("am_fristtag") and frist and heute < frist:
        e["zeigen_ab"] = frist.isoformat()


def beantworten(e: dict, antwort: str, jetzt: datetime) -> bool:
    """Antwort eintragen. "Morgen nochmal" verschiebt nur. Gibt False zurück, wenn antwort kein Knopf ist."""
    treffer = next((k for k in e.get("knoepfe", []) if k.lower() == antwort.strip().lower()), None)
    if treffer is None:
        return False
    if treffer == MORGEN_NOCHMAL:
        e["zeigen_ab"] = (jetzt.date() + timedelta(days=1)).isoformat()
        return True
    e.update(status="beantwortet", antwort=treffer, beantwortet_am=jetzt.isoformat(timespec="minutes"))
    return True


# ---------- Planer ----------

@dataclass
class Einheit:
    posten: str
    modul: str
    art: str
    titel: str
    minuten: int
    nr: int          # 1-basiert innerhalb des Postens
    anzahl: int
    frist: date | None
    frueheste: date | None
    abhaengig_von: list[str]
    link: str | None = None
    blatt: str | None = None
    ohne_frist: bool = False  # nach der Frist eingeplant (Jans Entscheidung): keine Frist mehr ableiten
    notiz: str | None = None
    am_tag: int = 1           # höchstens so viele Einheiten des Postens an einem Tag
    ziel: date | None = None  # soll bis dahin fertig sein (nur Reihenfolge)

    @property
    def rang(self) -> date:
        """Reihenfolge im Plan: das frühere von Ziel und Frist."""
        return min(x for x in (self.ziel, self.frist, date.max) if x)


@dataclass
class Block:
    id: str
    posten: str
    modul: str
    art: str
    titel: str
    beginn: datetime
    ende: datetime
    nr: int
    anzahl: int
    link: str | None = None
    blatt: str | None = None
    status: str = "offen"
    thema: str | None = None   # Lernblöcke: Titel des Themas
    thema_id: str | None = None
    grundlage: str | None = None   # Kurztitel, solange die Grundlage des Themas offen ist (grundlagen.py)
    notiz: str | None = None

    @property
    def minuten(self) -> int:
        return round((self.ende - self.beginn).total_seconds() / 60)

    def als_dict(self) -> dict:
        return {"id": self.id, "posten": self.posten, "modul": self.modul, "art": self.art, "titel": self.titel,
                "beginn": self.beginn.isoformat(timespec="minutes"), "ende": self.ende.isoformat(timespec="minutes"),
                "minuten": self.minuten, "nr": self.nr, "anzahl": self.anzahl, "link": self.link,
                "blatt": self.blatt, "status": self.status, "thema": self.thema, "notiz": self.notiz,
                "thema_id": self.thema_id, "grundlage": self.grundlage}

    @staticmethod
    def aus_dict(d: dict) -> "Block":
        return Block(id=d["id"], posten=d["posten"], modul=d["modul"], art=d["art"], titel=d["titel"],
                     beginn=zeitpunkt(d["beginn"]), ende=zeitpunkt(d["ende"]), nr=d.get("nr", 1),
                     anzahl=d.get("anzahl", 1), link=d.get("link"), blatt=d.get("blatt"),
                     status=d.get("status", "offen"), thema=d.get("thema"), notiz=d.get("notiz"),
                     thema_id=d.get("thema_id"), grundlage=d.get("grundlage"))


@dataclass
class Konflikt:
    posten: str
    modul: str
    titel: str
    frist: date
    offen: int
    anzahl: int
    minuten: int = 0   # je Einheit

    @property
    def fehlstunden(self) -> float:
        return self.offen * self.minuten / 60


@dataclass
class Plan:
    tage: dict[date, list[Block]] = field(default_factory=dict)
    konflikte: list[Konflikt] = field(default_factory=list)


def einheiten(posten: list[dict], stand: dict, aktiv, pruefungen: dict[str, list[Pruefung]]) -> list[Einheit]:
    """Offene Einheiten aller Posten, die noch anstehen (ohne weggelassene und ohne die, für die aktiv(posten)
    False sagt, z. B. Modul nicht dabei oder Prüfung abgemeldet)."""
    erledigt = stand.get("erledigt", {})
    weg, nach_frist = set(stand.get("weggelassen", [])), set(stand.get("nach_frist", []))
    ergebnis = []
    for p in posten:
        if p.get("taeglich") or p["id"] in weg or not aktiv(p):
            continue
        if p.get("art") not in ARTEN:
            raise PlanFehler(f"Posten {p['id']}: unbekannte Art {p.get('art')!r}")
        anzahl = int(p.get("anzahl", 1))
        frist = None if p["id"] in nach_frist else datum(p.get("frist"))
        for nr in range(int(erledigt.get(p["id"], 0)) + 1, anzahl + 1):
            ergebnis.append(Einheit(p["id"], p["modul"], p["art"], p.get("titel", p["id"]), int(p["minuten"]), nr,
                                    anzahl, frist, datum(p.get("frueheste")), list(p.get("abhaengig_von", [])),
                                    link_fuer(p["modul"], p["art"], p.get("link")), p.get("blatt"),
                                    p["id"] in nach_frist, p.get("notiz"), int(p.get("am_tag") or 1),
                                    None if p["id"] in nach_frist else datum(p.get("ziel"))))
    _abhaengigkeiten_ergaenzen(ergebnis, posten, stand)
    _fristen_wirksam(ergebnis, pruefungen)
    return ergebnis


def _abhaengigkeiten_ergaenzen(einheiten_: list[Einheit], posten: list[dict], stand: dict) -> None:
    """Eingangstest vor allem anderen desselben Moduls (solange er nicht erledigt ist)."""
    erledigt = stand.get("erledigt", {})
    tests = {p["modul"]: p["id"] for p in posten if p.get("art") == "eingangstest"
             and int(erledigt.get(p["id"], 0)) < int(p.get("anzahl", 1))}
    for e in einheiten_:
        test = tests.get(e.modul)
        if test and e.art != "eingangstest" and test not in e.abhaengig_von:
            e.abhaengig_von.append(test)


def _fristen_wirksam(einheiten_: list[Einheit], pruefungen: dict[str, list[Pruefung]]) -> None:
    """Ohne eigene Frist: früheste Frist der abhängigen Posten, sonst Tag vor der ersten Prüfung des Moduls. Beim
    Eingangstest ist das nur ein Ziel. Worauf andere warten, das rückt mit ihnen vor (Ziel)."""
    for _ in range(len(einheiten_)):  # Ketten auflösen
        geaendert = False
        for e in einheiten_:
            if e.ohne_frist:
                continue
            wartende = [x for x in einheiten_ if e.posten in x.abhaengig_von]
            erste = [p.beginn.date() - timedelta(days=1) for p in pruefungen.get(e.modul, []) if p.beginn]
            if not e.frist and e.art != "eingangstest":
                kandidaten = [x.frist for x in wartende if x.frist] + erste
                if kandidaten:
                    e.frist = min(kandidaten)
                    geaendert = True
            vor = min([x.rang for x in wartende] + (erste if e.art == "eingangstest" else []), default=date.max)
            if vor < e.rang:
                e.ziel = vor
                geaendert = True
        if not geaendert:
            break


def freie_zeiten(tag: date, fenster: list[tuple[time, time]], belegt: list[tuple[datetime, datetime]],
                 ab: datetime | None = None) -> list[tuple[datetime, datetime]]:
    """Lernfenster eines Tages ohne belegte Zeiten (und ohne die Zeit vor ab)."""
    frei = []
    for von, bis in fenster:
        teile = [(datetime.combine(tag, von, ZONE), datetime.combine(tag, bis, ZONE))]
        for b_von, b_bis in belegt:
            neu = []
            for a, e in teile:
                if b_bis <= a or b_von >= e:
                    neu.append((a, e))
                    continue
                if b_von > a:
                    neu.append((a, b_von))
                if b_bis < e:
                    neu.append((b_bis, e))
            teile = neu
        frei += teile
    if ab:
        frei = [(max(a, _aufrunden(ab)), e) for a, e in frei if e > ab]
    return sorted((a, e) for a, e in frei if e > a)


def _aufrunden(t: datetime, minuten: int = 5) -> datetime:
    rest = (t.minute % minuten) * 60 + t.second + t.microsecond / 1e6
    return t if rest == 0 else t + timedelta(seconds=minuten * 60 - rest)


def planen(von: date, woche: Woche, offene: list[Einheit], belegt: list[tuple[datetime, datetime]],
           jetzt: datetime | None = None, bis: date | None = None) -> Plan:
    """Blöcke je Tag ab von (reine Funktion). jetzt: am ersten Tag erst danach planen."""
    plan = Plan()
    rest = sorted(offene, key=lambda e: (e.rang, e.posten, e.nr))
    fertig_bis: dict[str, datetime] = {}       # Posten -> Ende der letzten geplanten Einheit
    offen_je_posten: dict[str, int] = {}
    for e in rest:
        offen_je_posten[e.posten] = offen_je_posten.get(e.posten, 0) + 1
    letzte_frist = max((e.frist for e in rest if e.frist), default=von)
    bis = bis or max(letzte_frist, von + timedelta(days=HORIZONT_TAGE // 2))
    bis = min(bis, von + timedelta(days=HORIZONT_TAGE))
    tag = von
    while tag <= bis and rest:
        frei = freie_zeiten(tag, woche.fenster(tag), belegt,
                            ab=jetzt if jetzt and jetzt.date() == tag else None)
        kapazitaet = sum((e - a).total_seconds() / 60 for a, e in frei) * (1 - woche.puffer)
        genutzt, bloecke, heute_posten = 0.0, [], {}
        # Runde 1: je Posten eine Einheit. Weitere Runden füllen übrige Zeit mit Posten, die am_tag > 1 erlauben.
        for runde in range(1, max(e.am_tag for e in rest) + 1):
            for einheit in list(rest):
                if len(bloecke) >= woche.max_bloecke:
                    break
                if heute_posten.get(einheit.posten, 0) >= min(runde, einheit.am_tag):
                    continue
                if (einheit.frueheste and einheit.frueheste > tag) or (einheit.frist and einheit.frist < tag):
                    continue
                if genutzt + einheit.minuten > kapazitaet:
                    continue
                beginn = _platz(frei, einheit, fertig_bis, offen_je_posten, woche.pause_minuten)
                if beginn is None:
                    continue
                ende = beginn + timedelta(minutes=einheit.minuten)
                frei = _belegen(frei, beginn, ende + timedelta(minutes=woche.pause_minuten))
                bloecke.append(Block(f"{tag:%Y%m%d}-{einheit.posten}-{einheit.nr}", einheit.posten, einheit.modul,
                                     einheit.art, einheit.titel, beginn, ende, einheit.nr, einheit.anzahl,
                                     einheit.link, einheit.blatt, notiz=einheit.notiz))
                genutzt += einheit.minuten
                heute_posten[einheit.posten] = heute_posten.get(einheit.posten, 0) + 1
                rest.remove(einheit)
                offen_je_posten[einheit.posten] -= 1
                fertig_bis[einheit.posten] = max(fertig_bis.get(einheit.posten, ende), ende)
        if bloecke:
            plan.tage[tag] = sorted(bloecke, key=lambda b: b.beginn)
        tag += timedelta(days=1)
    gesehen = set()
    for e in rest:
        if e.frist and e.frist < bis + timedelta(days=1) and e.posten not in gesehen:
            gesehen.add(e.posten)
            plan.konflikte.append(Konflikt(e.posten, e.modul, e.titel, e.frist,
                                           sum(1 for x in rest if x.posten == e.posten), e.anzahl, e.minuten))
    return plan


def _platz(frei, einheit: Einheit, fertig_bis, offen_je_posten, pause: int) -> datetime | None:
    """Frühester Beginn in den freien Zeiten, an dem die Einheit ganz passt und ihre Abhängigkeiten fertig sind."""
    for abh in einheit.abhaengig_von:
        if offen_je_posten.get(abh, 0) > 0:
            return None  # Abhängigkeit hat noch ungeplante Einheiten
    frueheste_zeit = max((fertig_bis[a] + timedelta(minutes=pause) for a in einheit.abhaengig_von if a in fertig_bis),
                         default=None)
    for a, e in frei:
        beginn = max(a, frueheste_zeit) if frueheste_zeit else a
        if beginn + timedelta(minutes=einheit.minuten) <= e:
            return beginn
    return None


def _belegen(frei, beginn: datetime, ende: datetime):
    neu = []
    for a, e in frei:
        if ende <= a or beginn >= e:
            neu.append((a, e))
            continue
        if beginn > a:
            neu.append((a, beginn))
        if ende < e:
            neu.append((ende, e))
    return neu


def abfragezeiten(woche: Woche, von: date, tage: int = HORIZONT_TAGE) -> list[tuple[datetime, datetime]]:
    """Die Abfragen sind belegt: kein Lernblock darüber (je abfrage_minuten ab der Uhrzeit)."""
    zeiten = []
    for i in range(tage + 1):
        tag = von + timedelta(days=i)
        for z in woche.zeiten_am(tag):
            beginn = datetime.combine(tag, z, ZONE)
            zeiten.append((beginn, beginn + timedelta(minutes=woche.abfrage_minuten)))
    return zeiten


def pruefungszeiten(pruefungen: dict[str, list[Pruefung]]) -> list[tuple[datetime, datetime]]:
    """Prüfungen sind belegt (ohne Ende 3 Stunden, ohne Uhrzeit der ganze Tag). Abgaben belegen nichts."""
    zeiten = []
    for liste in pruefungen.values():
        for p in liste:
            if not p.beginn or p.abgabe:
                continue
            if p.zeit_offen:
                zeiten.append((p.beginn, p.beginn + timedelta(days=1)))
            else:
                zeiten.append((p.beginn, p.ende or p.beginn + timedelta(hours=3)))
    return zeiten


# ---------- Schichtplan (nur lesend) ----------

def schichten(db: Path, person: str, ab: date, weg_minuten: int = 30) -> list[tuple[datetime, datetime]]:
    """Veröffentlichte Schichten der Person ab dem Tag als belegte Zeiten (plus Weg davor und danach).

    Die Datenbank wird nur lesend geöffnet (mode=ro). Veröffentlicht heißt: p_tag gesetzt und p_weg = 0; von/bis sind
    Minuten ab Mitternacht (über 1440 = nach Mitternacht). Gibt es die Person nicht genau einmal: PlanFehler."""
    if not db.exists():
        raise PlanFehler("Schichtplan nicht gefunden")
    try:
        verbindung = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=5)
        try:
            personen = verbindung.execute("SELECT id FROM person WHERE name = ? AND aktiv = 1", (person,)).fetchall()
            if len(personen) != 1:
                raise PlanFehler(f"Person im Schichtplan nicht eindeutig ({len(personen)} Treffer)")
            zeilen = verbindung.execute(
                "SELECT p_tag, p_von, p_bis FROM schicht WHERE p_person = ? AND p_weg = 0 AND p_tag IS NOT NULL "
                "AND p_tag >= ? ORDER BY p_tag, p_von", (personen[0][0], ab.isoformat())).fetchall()
        finally:
            verbindung.close()
    except sqlite3.Error as f:
        raise PlanFehler(f"Schichtplan nicht lesbar: {f}") from None
    weg = timedelta(minutes=weg_minuten)
    ergebnis = []
    for tag, von, bis in zeilen:
        mitternacht = datetime.combine(date.fromisoformat(tag), time(0), ZONE)
        ergebnis.append((mitternacht + timedelta(minutes=von) - weg, mitternacht + timedelta(minutes=bis) + weg))
    return ergebnis


# ---------- Kalenderdatei ----------

def ics_tag(bloecke: list[Block], namen: dict[str, str], jetzt: datetime | None = None) -> str:
    """Alle Blöcke eines Tages als EINE .ics-Datei (mehrere VEVENT), gebaut mit agentkit.kalender.ics."""
    events = []
    for b in bloecke:
        titel = f"{namen.get(b.modul, b.modul)}: {b.titel}" + (f" – {b.thema}" if b.thema else "")
        beschreibung = "\n".join([f"Lernblock {b.nr} von {b.anzahl}" if b.anzahl > 1 else "Lernblock"]
                                  + ([b.notiz] if b.notiz else []))
        text = kalender.ics(titel, b.beginn, b.ende, kalender.feste_uid(titel, b.beginn, "uni-lernen"),
                            beschreibung=beschreibung, link=b.link or "", jetzt=jetzt)
        zeilen = text.split("\r\n")
        events += zeilen[zeilen.index("BEGIN:VEVENT"):zeilen.index("END:VEVENT") + 1]
    kopf = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//agenten//uni-lernen//DE", "METHOD:PUBLISH"]
    return "\r\n".join(kopf + events + ["END:VCALENDAR"]) + "\r\n"


def link_fuer(modul: str, art: str, link: str | bool | None) -> str | None:
    """Link zum Material: eigener Link des Postens; false heißt keiner; sonst bei Karten die Übungsseite im Portal,
    bei Lernblöcken die Modulseite. Der Eingangstest startet per Knopf: Auf der Übungsseite liefe er nicht als Test."""
    if link is False:
        return None
    if link:
        return link
    if art == "karten":
        return f"{PORTAL}/modul/{modul}/ueben"
    if art == "lernen":
        return f"{PORTAL}/modul/{modul}"
    return None


def stunden_text(stunden: float) -> str:
    """Dauer in Worten: bis anderthalb Stunden in Minuten, sonst gerundete Stunden."""
    if stunden <= 1.5:
        return f"{round(stunden * 60)} Minuten"
    return f"{round(stunden)} Stunden"


WORT = re.compile(r"[a-zäöüß0-9]{4,}")
NICHT_ALS_BLATT = ("vortragsgerüst", "folien", "probeklausur")  # Gliederung macht Jan selbst, Prüfungsstücke nicht


def blatt_fuer(titel: str, dateien: list) -> str | None:
    """Höchstens ein Blatt (PDF) zu einem Thema: die Datei mit den meisten gemeinsamen Wörtern (mindestens 2).

    Gleichstand: keins, damit nichts Falsches mitkommt."""
    woerter = set(WORT.findall(titel.lower()))
    wertung = []
    for d in dateien:
        name = Path(d).name.lower()
        if not name.endswith(".pdf") or any(w in name for w in NICHT_ALS_BLATT):
            continue
        wertung.append((len(woerter & set(WORT.findall(name))), str(d)))
    wertung.sort(reverse=True)
    if not wertung or wertung[0][0] < 2 or (len(wertung) > 1 and wertung[1][0] == wertung[0][0]):
        return None
    return wertung[0][1]
