"""Dienst uni-lernen: tägliche Lernschleifen der Prüfungsphase über Telegram, ohne Claude.

Ein Dienst, ein Timer (alle 15 Minuten), ein Einstieg. Die Zentrale startet den Dienst auch nach jedem Klick.
Jeder Lauf verarbeitet erst Jans Klicks und Antworten (Aufträge mit dienst "uni-lernen"), dann den Zeitschritt:
1. Morgenschleife (woche.json "morgen", Vorgabe 7:30): Tagesplan mit höchstens drei Blöcken, Knopf je Block, die
   Blöcke als eine Kalenderdatei, Blätter als Anhang; dazu höchstens eine Entscheidung des Tages als eigene Meldung
   (Fragen mit Abmeldefrist kommen an ihrem Tag immer).
2. Kartenabfrage zu den Abfragezeiten (Vorgabe 12:30 und 18 Uhr, je höchstens 15 Minuten) über alle Module aus
   woche.json, nur wenn kein Kalendertermin läuft (abfrage.py).
3. Einladung zum Eingangstest, wenn ein geplanter Testblock beginnt (eingangstest.py). Start per Knopf.
   Beginnt ein Lernblock, kommt die Grundlage seines Themas (grundlagen.py). Karten zu einem Thema gibt es erst,
   wenn sie sitzt; ist noch keins frei, kommt zur Abfragezeit statt Karten die nächste Grundlage.
4. Abendschleife (Vorgabe 20:30): Rückblick aus den Daten, Plan für morgen, offene Entscheidungen und Entwürfe.
Formate der Dateien: lernplan.py (woche, pruefungen, arbeit, entscheidungen), schleifen.py (Herzschlag, Zuordnung).

Schreibt Jan zu einer Grundlage frei etwas, geht es an die Lernhilfe (gespraeche.py, tutor.py), wenn woche.json
"freie_antworten": true hat. Der Dienst uni-tutor antwortet über tutor_antwort_senden mit den Knöpfen des Schritts.

Jan lernt auch im Gespräch mit Claude Code (Ordner telefon/, unterricht.py, gleicher Lernstand). Solange das Gespräch läuft,
kommen hier keine Texte, Tests und Karten, an dem Tag danach auch nicht mehr. Bei woche.json "telegram_lernen": "nie" (so seit
28.12.2026) schickt der Dienst von selbst nur Plan, Rückblick und die Fragen der Entscheidungstage (anruf.still).

Klick-Routing: data/lernen/meldungen.json ordnet jede Meldung mit Knöpfen ihrem Zweck zu (Plan, Entscheidung,
Einladung, Grundlage, Abfrage, Test). Für Abfrage und Test zählt nur die zuletzt gesendete Meldung der laufenden Sitzung.
Es läuft höchstens eine Sitzung (sitzung.json "aktiv"); ein Teststart während einer Abfrage parkt sie ("geparkt"),
nach dem Test geht die Abfrage weiter.

Probe für die Abnahme: lernen.py --probe morgen|abfrage|abend|test|grundlage schickt die Nachricht sofort mit echten Daten.
Proben zählen nicht als Herzschlag der Schleife und verbrauchen die Entscheidung des Tages nicht. Sie beginnen mit
„Probe“, und die Probe-Abfrage hat nur PROBE_KARTEN Karten, damit der Eingangstest danach noch misst.
"""

import argparse
import fcntl
from datetime import date, datetime, timedelta
from itertools import zip_longest
from pathlib import Path
from zoneinfo import ZoneInfo

from agentkit import auftraege, freigabe, kalender, log, meldungen
from agentkit import termine as schultermine

import abfrage
import anruf
import eingangstest
import gespraeche
import grundlagen
import lernmodell
import lernplan
import schleifen
from lerntexte import Nachricht, kuerzen, mehrzahl

AGENT = "uni"
DIENST = "uni-lernen"
HIER = Path(__file__).resolve().parent
LERNEN = HIER / "data" / "lernen"
SCHICHTPLAN = HIER.parent / "Schichtplan Welle" / "data" / "schichtplan.db"
ZONE = ZoneInfo("Europe/Berlin")
TEST_LIEGT = timedelta(minutes=60)  # so lange nach Beginn wird ein liegen gebliebener Test beendet
PROBEN = ("morgen", "abfrage", "abend", "test", "grundlage")
PROBE_KARTEN = 3
ANRUFEN = f"Zum Lernen kannst du auch anrufen: {schleifen.ANRUF_WEG}."
# Zwecke, bei denen getippter Text ohne „Antworten“ zur letzten Meldung gehört (agentkit.meldungen, gespraech)
GESPRAECH = ("grundlage", "abfrage", "test", "einladung", "wunsch", grundlagen.THEMENWAHL)
logger = log.hole_logger(HIER, DIENST)


class Lauf:
    """Alles, was ein Lauf liest und schreibt. speichern() schreibt die geänderten Dateien zurück.

    belegt(jetzt) fragt, ob gerade ein Termin läuft; termine(von, bis) liefert Kalendertermine für den Planer;
    melden ist meldungen.melden (Tests ersetzen alle drei, damit nichts nach außen geht)."""

    def __init__(self, lernen: Path, jetzt: datetime, belegt=None, termine=None, melden=None, entwuerfe=None,
                 schichtplan: Path | None = None):
        self.lernen, self.jetzt = Path(lernen), jetzt
        roh = lernplan.lies(self.lernen / "woche.json", None)
        if roh is None:
            raise lernplan.PlanFehler("woche.json fehlt")
        self.woche = lernplan.woche_laden(roh)
        self.hinweise: list[str] = []
        if self.woche.feiertage:  # Feiertage des Lands sind freie Tage (agentkit.termine, ferien.json)
            try:
                feiertage = schultermine.kalender(self.woche.feiertage).feiertage
                self.woche.frei = self.woche.frei | {d for d, _ in feiertage}
            except schultermine.TermineFehler as f:
                logger.warning("Feiertage nicht lesbar: %s", f)
                self.hinweise.append("Die Feiertage konnte ich nicht lesen. Der Plan beachtet sie diesmal nicht.")
        self.pruefungen_roh = lernplan.lies(self.lernen / "pruefungen.json", {"module": {}})
        self.pruefungen = lernplan.pruefungen_laden(self.pruefungen_roh)
        self.e_datei = lernplan.lies(self.lernen / "entscheidungen.json", {"entscheidungen": []})
        self.entscheidungen = self.e_datei.setdefault("entscheidungen", [])
        self.wuensche = lernplan.lies(self.lernen / "tageswunsch.json", {})  # {Tag: {"bloecke", "frei", "zuerst"}}
        self.woche.frei = self.woche.frei | {date.fromisoformat(t) for t, w in self.wuensche.items() if w.get("frei")}
        self.woche.frei_aktiv = lernplan.antwort_wert(self.entscheidungen, "freie_tage", None) is True
        self.arbeit = lernplan.lies(self.lernen / "arbeit.json", {"posten": []})
        self.stand = lernplan.lies(self.lernen / "arbeit_stand.json", {})
        for k, leer in (("erledigt", {}), ("weggelassen", []), ("nach_frist", [])):
            self.stand.setdefault(k, leer)
        self.sitzung = lernplan.lies(self.lernen / "sitzung.json", {})
        if "aktiv" not in self.sitzung:  # leer oder altes Format (eine Abfrage ohne Hülle): neu beginnen
            self.sitzung = {"aktiv": None, "geparkt": None}
        self.zuordnung = lernplan.lies(self.lernen / "meldungen.json", {"meldungen": {}})
        self.herz = lernplan.lies(self.lernen / "schleifen.json", {"tage": {}, "proben": []})
        module = self.pruefungen_roh.get("module", {})
        self.namen = {m: v.get("name", m) for m, v in module.items()}
        self.kurz = {m: v.get("kurz", self.namen[m]) for m, v in module.items()}
        self._belegt, self._termine = belegt or _belegt, termine or kalender.termine
        self._melden = melden or meldungen.melden
        self._entwuerfe = entwuerfe or _entwuerfe
        self.schichtplan = schichtplan or SCHICHTPLAN
        self._module: dict[str, lernmodell.Modul] = {}
        self._grundlagen: dict[str, grundlagen.Grundlagen] = {}
        self._belegt_wert: bool | None = None
        self.probelauf = False  # Nachrichten einer Probe beginnen mit „Probe“

    # ---------- Hilfen ----------

    @property
    def heute(self) -> date:
        return self.jetzt.date()

    def speichern(self) -> None:
        for name, daten in (("entscheidungen.json", self.e_datei), ("arbeit_stand.json", self.stand),
                            ("sitzung.json", self.sitzung), ("meldungen.json", self.zuordnung),
                            ("schleifen.json", self.herz)):
            lernplan.schreibe(self.lernen / name, daten)

    def modul(self, name: str) -> lernmodell.Modul:
        if name not in self._module:
            m = self._module[name] = lernmodell.Modul(self.lernen / name)
            m.gesperrt = self.grundlagen(name).gesperrt(m.themen, self.letzter_test(name))
        return self._module[name]

    def grundlagen(self, modul: str) -> grundlagen.Grundlagen:
        if modul not in self._grundlagen:
            self._grundlagen[modul] = grundlagen.Grundlagen(self.lernen / modul)
        return self._grundlagen[modul]

    def letzter_test(self, modul: str) -> dict | None:
        tests = eingangstest.ergebnisse(self.lernen / modul)
        return tests[-1] if tests else None

    def themen_reihe(self, modul: str) -> list[str]:
        """Themen in der Reihenfolge, in der sie dran sind: schwächste aus dem letzten Test zuerst."""
        return eingangstest.lernthemen(self.modul(modul).themen, self.letzter_test(modul))

    def name(self, modul: str) -> str:
        return self.namen.get(modul, modul)

    def dabei(self, modul: str) -> bool:
        return lernplan.dabei(self.pruefungen_roh, self.entscheidungen, modul)

    def kartenmodule(self) -> list[str]:
        """Module mit Karten (für Rückblick und Messung), auch die, die gerade nicht abgefragt werden."""
        return [p.name for p in sorted(self.lernen.iterdir()) if (p / "karten.json").exists()] \
            if self.lernen.is_dir() else []

    def wartet_auf_test(self, modul: str) -> bool:
        """Erst messen: Der Eingangstest ist offen und hat noch Vorrang vor den Karten (vorrang_bis)."""
        return any(p["modul"] == modul and p.get("art") == "eingangstest" and p.get("vorrang_bis")
                   and self.heute <= lernplan.datum(p["vorrang_bis"])
                   and int(self.stand["erledigt"].get(p["id"], 0)) < int(p.get("anzahl", 1))
                   for p in self.arbeit.get("posten", []))

    def abfragemodule(self, auch_wartende: bool = False) -> list[str]:
        return [m for m in self.woche.abfrage_module if self.dabei(m) and (self.lernen / m / "karten.json").exists()
                and (auch_wartende or not self.wartet_auf_test(m))]

    def belegt(self) -> bool:
        """Läuft gerade ein Termin oder eine Prüfung? Dann keine Karten und keine Einladung."""
        if self._belegt_wert is None:
            self._belegt_wert = any(a <= self.jetzt < b for a, b in self.pruefungszeiten()) or self._belegt(self.jetzt)
        return self._belegt_wert

    def pruefungszeiten(self) -> list[tuple[datetime, datetime]]:
        """Zeiten der Prüfungen, die dabei sind."""
        return lernplan.pruefungszeiten({m: p for m, p in self.pruefungen.items() if self.dabei(m)})

    def senden(self, n: Nachricht | None, art: str | None = None, daten: dict | None = None) -> str | None:
        """Meldung ablegen (die Zentrale schickt sie). Mit Knöpfen wird sie für das Klick-Routing gemerkt."""
        if n is None:
            return None
        dateien = [HIER / d for d in n.dateien] or None
        text = f"Probe · {n.text}" if self.probelauf else n.text
        mid = self._melden(AGENT, text, dateien=dateien, knoepfe=n.knoepfe or None,
                           dienst=DIENST if n.knoepfe else None, gespraech=art in GESPRAECH)
        if n.knoepfe and art:
            schleifen.merken(self.zuordnung, mid, art, daten or {}, self.jetzt)
        return mid

    def relativ(self, pfad: Path) -> str:
        try:
            return str(pfad.resolve().relative_to(HIER))
        except ValueError:
            return str(pfad)

    # ---------- Plan ----------

    def plan_pfad(self, tag: date) -> Path:
        return self.lernen / "plaene" / f"{tag.isoformat()}.json"

    def plan_laden(self, tag: date) -> list[lernplan.Block]:
        daten = lernplan.lies(self.plan_pfad(tag), {"bloecke": []})
        bloecke = [lernplan.Block.aus_dict(b) for b in daten.get("bloecke", [])]
        for b in bloecke:  # seit dem Planen kann die Grundlage fertig sein, dann fällt ihr Knopf weg
            if b.grundlage and not self.grundlagen(b.modul).offen(b.thema_id):
                b.grundlage = None
        return bloecke

    def plan_schreiben(self, tag: date, bloecke: list[lernplan.Block], konflikte=(), eingeladen=None) -> None:
        alt = lernplan.lies(self.plan_pfad(tag), {})
        lernplan.schreibe(self.plan_pfad(tag), {
            "datum": tag.isoformat(), "erstellt": alt.get("erstellt") or self.jetzt.isoformat(timespec="seconds"),
            "geaendert": self.jetzt.isoformat(timespec="seconds"),
            "bloecke": [b.als_dict() for b in sorted(bloecke, key=lambda b: b.beginn)],
            "konflikte": [k.__dict__ | {"frist": k.frist.isoformat()} for k in konflikte] or alt.get("konflikte", []),
            "eingeladen": eingeladen if eingeladen is not None else alt.get("eingeladen", [])})

    def posten_aktiv(self, p: dict, tag: date | None = None) -> bool:
        """Steht der Posten ab tag (Vorgabe heute) noch an? Nicht bei verschobenem Modul, nach dem Abmelden und nach
        der Prüfung, für die er da ist (ohne Feld pruefung: nach allen Prüfungen des Moduls, Schreiben läuft weiter)."""
        if not self.dabei(p["modul"]):
            return False
        if p.get("pruefung"):
            if lernplan.abgemeldet(self.entscheidungen, p["pruefung"]):
                return False
            fuer = [x for x in [self.pruefung(p["pruefung"])] if x]
        else:
            fuer = [] if p.get("art") == "schreiben" else self.pruefungen.get(p["modul"], [])
        return not fuer or not all(x.beginn and x.beginn.date() < (tag or self.heute) for x in fuer)

    def belegte_zeiten(self, von: date, hinweise: list[str]) -> list[tuple[datetime, datetime]]:
        beginn = datetime.combine(von, datetime.min.time(), ZONE)
        belegt = self.pruefungszeiten() + lernplan.abfragezeiten(self.woche, von)
        try:
            belegt += [(t.beginn, t.ende) for t in self._termine(beginn, beginn + timedelta(days=lernplan.HORIZONT_TAGE))
                       if not t.ganztags]
        except kalender.KalenderFehler as f:
            logger.warning("Kalender für den Plan nicht lesbar: %s", f)
            hinweise.append("Den Kalender konnte ich nicht lesen. Der Plan beachtet deine Termine diesmal nicht.")
        sp = self.woche.schichtplan
        if sp:
            try:
                belegt += lernplan.schichten(self.schichtplan, sp.get("person", "Jan"), von,
                                             int(sp.get("weg_minuten", 30)))
            except lernplan.PlanFehler as f:
                logger.warning("Schichtplan nicht berücksichtigt: %s", f)
                hinweise.append("Deine Schichten konnte ich nicht lesen. Der Plan beachtet sie diesmal nicht.")
        return belegt

    def plan_bauen(self, tag: date, ab: datetime | None) -> tuple[list[lernplan.Block], list, list[str]]:
        """Plan ab tag neu rechnen; schon erledigte Blöcke des Tages bleiben stehen. Gibt (Blöcke des Tages,
        Konflikte, Hinweise) zurück und schreibt den Tag nach data/lernen/plaene/."""
        hinweise: list[str] = list(self.hinweise)
        offene = lernplan.einheiten(self.arbeit.get("posten", []), self.stand, lambda p: self.posten_aktiv(p, tag),
                                    self.pruefungen)
        wunsch = self.wuensche.get(tag.isoformat(), {})
        for e in offene:
            if e.modul == wunsch.get("zuerst"):
                e.ziel = tag
        plan = lernplan.planen(tag, self.woche, offene, self.belegte_zeiten(tag, hinweise), jetzt=ab)
        erledigt = [b for b in self.plan_laden(tag) if b.status == "erledigt"]
        hoechstens = min(self.woche.max_bloecke, wunsch.get("bloecke", self.woche.max_bloecke))
        neu = plan.tage.get(tag, [])[: max(0, hoechstens - len(erledigt))]
        vergeben = {(b.modul, b.thema_id) for b in erledigt}
        for b in neu:
            if b.art == "lernen":
                self.lernblock_fuellen(b, vergeben)
                vergeben.add((b.modul, b.thema_id))
        bloecke = sorted(erledigt + neu, key=lambda b: b.beginn)
        self.plan_schreiben(tag, bloecke, plan.konflikte)
        return bloecke, plan.konflikte, hinweise

    def lernblock_fuellen(self, b: lernplan.Block, vergeben=frozenset()) -> None:
        """Thema des Lernblocks und höchstens ein passendes Blatt aus blaetter/. Zuerst Themen mit offener Grundlage
        (schwächste aus dem Test zuerst, Voraussetzungen davor), sonst das nächste der Reihe. vergeben: (Modul,
        Thema) der anderen Blöcke dieses Tages."""
        if not (self.lernen / b.modul / "pruefungsplan.json").exists():
            return
        m, g = self.modul(b.modul), self.grundlagen(b.modul)
        reihe = self.themen_reihe(b.modul)
        if not reihe:
            return
        offen = [t for t in g.reihe(reihe) if (b.modul, t) not in vergeben]
        thema = offen[0] if offen else reihe[(b.nr - 1) % len(reihe)]
        b.thema, b.thema_id = m.themen[thema].get("titel", thema), thema
        text = g.texte.get(thema, {})
        b.grundlage = text.get("kurz") if g.offen(thema) else None
        if not b.blatt and text.get("blatt") and (HIER / text["blatt"]).is_file():
            b.blatt = text["blatt"]
        ordner = self.lernen / b.modul / "blaetter"
        if not b.blatt and ordner.is_dir():
            blatt = lernplan.blatt_fuer(b.thema, sorted(ordner.iterdir()))
            b.blatt = self.relativ(Path(blatt)) if blatt else None

    def ics_schreiben(self, tag: date, bloecke: list[lernplan.Block]) -> Path:
        pfad = self.lernen / "plaene" / f"Lernplan-{tag.isoformat()}.ics"
        pfad.parent.mkdir(parents=True, exist_ok=True)
        pfad.write_text(lernplan.ics_tag(bloecke, self.namen, self.jetzt), encoding="utf-8")
        return pfad

    def block_erledigen(self, tag: date, block_id: str) -> lernplan.Block | None:
        bloecke = self.plan_laden(tag)
        treffer = next((b for b in bloecke if b.id == block_id), None)
        if treffer is None or treffer.status == "erledigt":
            return treffer
        treffer.status = "erledigt"
        self.stand["erledigt"][treffer.posten] = self.stand["erledigt"].get(treffer.posten, 0) + 1
        self.plan_schreiben(tag, bloecke)
        return treffer

    # ---------- Textteile ----------

    def offene_entscheidungen(self) -> list[dict]:
        """Offene, die Jan schon gesehen hat (die Knöpfe ihrer Meldung gelten noch)."""
        return [e for e in self.entscheidungen if e.get("status") == "offen" and e.get("zuletzt_gezeigt")]

    def wartet(self) -> str:
        offen = [b for b in self.plan_laden(self.heute) if b.status == "offen" and b.beginn <= self.jetzt]
        return schleifen.wartet_text(len(self.offene_entscheidungen()), len(offen), len(self._entwuerfe()))

    def naechstes(self) -> str:
        offen = [z for z in self.abfragezeiten(self.heute)
                 if not schleifen.abfrage_gelaufen(self.herz, self.heute, z.strftime("%H:%M"))]
        return schleifen.naechstes_text(self.jetzt, self.woche, self.plan_laden(self.heute), self.kurz, offen)

    def abfragezeiten(self, tag: date) -> list:
        return self.woche.zeiten_am(tag)

    def anstehend(self, tag: date) -> list[str]:
        """Prüfungen heute und morgen (Module, die dabei sind), als Sätze für die Morgennachricht."""
        saetze = []
        for modul, liste in self.pruefungen.items():
            for p in liste:
                if p.beginn and not p.abgabe and self.dabei(modul) and 0 <= (p.beginn.date() - tag).days <= 1 \
                        and not lernplan.abgemeldet(self.entscheidungen, p.id):
                    uhr = "" if p.zeit_offen else f" um {lernplan.uhr(p.beginn)}"
                    saetze.append(f"{lernplan.tag_text(p.beginn.date(), tag).capitalize()}{uhr} ist "
                                  f"{p.art} {self.name(modul)}.")
        return saetze

    def posten(self, posten_id: str) -> dict | None:
        return next((p for p in self.arbeit.get("posten", []) if p["id"] == posten_id), None)

    def konflikt_pruefung(self, k: lernplan.Konflikt) -> lernplan.Pruefung | None:
        """Prüfung, an der ein Posten hängt: sein Feld pruefung, sonst bei Lern- und Übungsarten die Prüfung des
        Moduls mit der frühesten Abmeldefrist. Schreibposten ohne pruefung (FP1, Exkursionsbericht) hängen an keiner."""
        p = self.posten(k.posten) or {}
        if p.get("pruefung"):
            return self.pruefung(p["pruefung"])
        if p.get("art") not in lernplan.PRUEFUNGSARTEN:
            return None
        mit_frist = [x for x in self.pruefungen.get(k.modul, []) if x.abmeldefrist]
        return min(mit_frist, key=lambda x: x.abmeldefrist) if mit_frist else None

    def konflikt_vorlegen(self, k: lernplan.Konflikt, p: lernplan.Pruefung | None) -> bool:
        """Erst messen: vor dem Eingangstest des Moduls nur, wenn die Abmeldefrist weniger als 10 Tage entfernt ist."""
        tests = [x for x in self.arbeit.get("posten", []) if x["modul"] == k.modul and x.get("art") == "eingangstest"
                 and int(self.stand["erledigt"].get(x["id"], 0)) < int(x.get("anzahl", 1))]
        if not tests:
            return True
        return bool(p and p.abmeldefrist and (p.abmeldefrist - self.heute).days < lernplan.VORLEGEN_TAGE)

    def messung(self, modul: str) -> tuple[int, int] | None:
        if not (self.lernen / modul / "karten.json").exists():
            return None
        return self.modul(modul).trefferquote(seit=self.jetzt - timedelta(days=schleifen.MESSZEIT_TAGE))

    def pruefung(self, pruefung_id: str | None) -> lernplan.Pruefung | None:
        return next((p for liste in self.pruefungen.values() for p in liste if p.id == pruefung_id), None)

    # ---------- Schleifen ----------

    def morgen(self, probe: bool = False) -> None:
        tag = self.heute
        if probe:  # Probe: der nächste Tag mit freier Lernzeit (am Abend oder am freien Tag also ein späterer)
            for _ in range(8):
                if lernplan.freie_zeiten(tag, self.woche.fenster(tag), [], ab=self.jetzt if tag == self.heute else None):
                    break
                tag += timedelta(days=1)
        lernplan.entscheidungen_ergaenzen(self.entscheidungen, self.pruefungen, self.namen, self.heute)
        for e in self.entscheidungen:  # Modul nicht dabei oder Abmeldefrist vorbei: nichts mehr zu entscheiden
            if e.get("status") == "offen" and (lernplan.abgelaufen(e, self.heute) or (
                    e.get("art") in ("antreten", "konflikt") and not self.dabei(e.get("modul", "")))):
                e["status"] = "entfallen"
                e["grund"] = ("Die Frist dafür ist vorbei." if lernplan.abgelaufen(e, self.heute)
                              else "Das Modul ist dieses Semester nicht dabei.")
        bloecke, konflikte, hinweise = self.plan_bauen(tag, self.jetzt if tag == self.heute else None)
        lernplan.konflikte_als_entscheidung(self.entscheidungen, konflikte, self.heute, self.kurz,
                                            self.konflikt_pruefung, self.konflikt_vorlegen)
        dateien = [b.blatt for b in bloecke if b.blatt and (HIER / b.blatt).is_file() and b.status == "offen"]
        for b in bloecke:
            if b.blatt and b.blatt not in dateien and b.status == "offen":
                logger.warning("Blatt für Block %s fehlt", b.id)
        if bloecke:
            dateien.append(self.relativ(self.ics_schreiben(tag, bloecke)))
        if self.abfragezeiten(tag) and any(self.wartet_auf_test(m) for m in self.abfragemodule(auch_wartende=True)):
            hinweise = [*hinweise, "Zu einem Modul kommen die Karten erst nach seinem Eingangstest."]
        if self.abfragezeiten(tag) and any(self.modul(m).gesperrt for m in self.abfragemodule(auch_wartende=True)):
            hinweise = [*hinweise, "Karten zu einem Thema kommen erst, wenn seine Grundlage sitzt."]
        if bloecke and self.woche.telegram_lernen != anruf.NIE:  # sonst steht der Weg schon bei den Karten
            hinweise = [*hinweise, ANRUFEN]
        gestern = schleifen.karten_heute({m: self.modul(m) for m in self.kartenmodule()}, tag - timedelta(days=1))
        frei = self.heute.weekday() >= 5 or self.heute in self.woche.frei
        vorlegen = lernplan.entscheidungen_heute(self.entscheidungen, self.heute, frei and not probe)
        anstehend = self.anstehend(tag)
        # Tag ohne Lernfenster (z. B. Montag, Wochenende, Feiertag): Plan nur, wenn eine Prüfung ansteht
        if probe or bloecke or self.woche.lerntag(tag) or anstehend:
            n, zuordnung = schleifen.morgen_nachricht(tag, self.heute, bloecke, self.namen, self.kurz, gestern,
                                                      len(vorlegen), self.woche, hinweise, dateien,
                                                      self.abfragezeiten(tag), anstehend)
            self.mit_aendern(n, zuordnung, tag, bloecke)
            self.senden(n, "plan", {"datum": tag.isoformat(), "knoepfe": zuordnung})
        for e in vorlegen:
            self.entscheidung_senden(e)
            if not probe:
                lernplan.als_gezeigt(e, self.heute)
        schleifen.herzschlag(self.herz, "morgen", self.jetzt, probe=probe, woche=self.woche)
        logger.info("Morgen%s: %d Blöcke, Entscheidungen: %s", " (Probe)" if probe else "", len(bloecke),
                    ", ".join(e["id"] for e in vorlegen) or "keine")

    # ---------- Plan ändern ----------

    @staticmethod
    def mit_aendern(n: Nachricht, zuordnung: dict, tag: date, bloecke: list) -> None:
        """Knopf „Plan ändern“ unter einen Plan mit offenen Blöcken."""
        if any(b.status == "offen" for b in bloecke):
            n.knoepfe = [*n.knoepfe, [schleifen.PLAN_AENDERN]]
            zuordnung[schleifen.PLAN_AENDERN] = f"{schleifen.AENDERN}{tag.isoformat()}"

    def aendern_fragen(self, tag: date) -> None:
        lernen = {p["modul"] for p in self.arbeit.get("posten", []) if p.get("art") == "lernen" and self.posten_aktiv(p, tag)}
        n, wahl = schleifen.aendern_frage(tag, self.heute, {m: self.kurz.get(m, m) for m in self.woche.abfrage_module if m in lernen})
        self.senden(n, "wunsch", {"datum": tag.isoformat(), "wahl": wahl})

    def _wunsch_klick(self, daten: dict, text: str) -> str:
        wunsch = next((w for k, w in daten["wahl"].items() if k.lower() == text.lower()), None)
        tag = date.fromisoformat(daten["datum"])
        if wunsch is None or tag < self.heute:
            return "ignoriert: kein Wunsch oder Tag vorbei"
        alt = self.wuensche.get(daten["datum"], {}) if wunsch else {}  # „Wie geplant“ nimmt alles zurück
        self.wuensche = {t: w for t, w in {**self.wuensche, daten["datum"]: {**alt, **wunsch}}.items() if t >= self.heute.isoformat()}
        lernplan.schreibe(self.lernen / "tageswunsch.json", self.wuensche)
        if wunsch.get("frei"):
            self.woche.frei = self.woche.frei | {tag}
        elif not wunsch:
            self.woche.frei = self.woche.frei - {tag}
        bloecke, _, hinweise = self.plan_bauen(tag, self.jetzt if tag == self.heute else None)
        dateien = [self.relativ(self.ics_schreiben(tag, bloecke))] if bloecke else []
        gestern = schleifen.karten_heute({m: self.modul(m) for m in self.kartenmodule()}, tag - timedelta(days=1))
        n, zuordnung = schleifen.morgen_nachricht(tag, self.heute, bloecke, self.namen, self.kurz, gestern, 0, self.woche,
                                                  hinweise, dateien, self.abfragezeiten(tag), self.anstehend(tag))
        self.mit_aendern(n, zuordnung, tag, bloecke)
        self.senden(n, "plan", {"datum": tag.isoformat(), "knoepfe": zuordnung})
        return f"Plan geändert: {text}"

    def entscheidung_senden(self, e: dict) -> None:
        p = self.pruefung(e.get("pruefung"))
        messung = self.messung(p.modul) if p else None
        ziel = lernplan.schwelle(p, self.entscheidungen) if p else None
        proben = lernplan.proben(self.entscheidungen, p.modul) if p else []
        n = schleifen.entscheidung_nachricht(e, self.heute, p, messung, ziel, self.namen, proben)
        self.senden(n, "entscheidung", {"id": e["id"]})
        e["zuletzt_gezeigt"] = self.heute.isoformat()

    def abend(self, probe: bool = False) -> None:
        if not probe:
            schleifen.herzschlag(self.herz, "abend", self.jetzt)
        bloecke = self.plan_laden(self.heute)
        module = {m: self.modul(m) for m in self.kartenmodule()}
        karten = schleifen.karten_heute(module, self.heute)
        tests = [(m, e) for m in module for e in eingangstest.ergebnisse(self.lernen / m, self.heute.isoformat())]
        morgen, konflikte, hinweise = self.plan_bauen(self.heute + timedelta(days=1), None)
        lernplan.konflikte_als_entscheidung(self.entscheidungen, konflikte, self.heute + timedelta(days=1),
                                            self.kurz, self.konflikt_pruefung, self.konflikt_vorlegen)
        geredet = anruf.des_tages(anruf.lesen(self.lernen), self.heute)["minuten"]
        if geredet:
            hinweise = [f"Im Gespräch gelernt: {mehrzahl(geredet, 'Minute', 'Minuten')}.", *hinweise]
        n, zuordnung = schleifen.abend_nachricht(
            self.heute, bloecke, karten, tests, morgen, konflikte, self.offene_entscheidungen(), self._entwuerfe(),
            self.namen, self.kurz, "" if probe else schleifen.schleifen_text(self.herz, self.heute, self.woche), hinweise,
            [k for m in module for k in self.grundlagen(m).fertig_am(self.heute)])
        self.mit_aendern(n, zuordnung, self.heute + timedelta(days=1), morgen)
        self.senden(n, "plan", {"datum": self.heute.isoformat(), "knoepfe": zuordnung})
        if probe:
            schleifen.herzschlag(self.herz, "abend", self.jetzt, probe=True)
        logger.info("Abend%s: %d Karten, %d Blöcke morgen", " (Probe)" if probe else "",
                    sum(x[1] for x in karten.values()), len(morgen))

    def abfrage_starten(self, slot: str, probe: bool = False) -> None:
        module = {m: self.modul(m) for m in self.abfragemodule(auch_wartende=probe)}
        if probe:  # Die Probe zeigt den Ablauf, auch wenn noch keine Grundlage sitzt
            for m in module.values():
                m.gesperrt = frozenset()
        tage = {}
        for m in module:
            p = lernplan.naechste_pruefung(self.pruefungen.get(m, []), self.jetzt)
            tage[m] = (p.beginn.date() - self.heute).days if p else None
        max_karten = PROBE_KARTEN if probe else self.woche.abfrage_minuten * 60 // lernmodell.SEKUNDEN_PRO_KARTE
        s, n = abfrage.starten(module, tage, self.jetzt, slot, max_karten, self.namen)
        schleifen.herzschlag(self.herz, "abfrage", self.jetzt, slot, probe=probe)
        self.sitzung["aktiv"] = s
        if n is None:
            logger.info("Abfrage %s: nichts fällig", slot)
            if probe:
                self.senden(Nachricht("Gerade ist keine Karte fällig. Die nächste Abfrage kommt zur gewohnten Zeit."))
            else:
                self.grundlage_statt_karten(tage)
            return
        s["meldung"] = self.senden(n, "abfrage", {"slot": slot})
        logger.info("Abfrage %s: %d Karten", slot, len(s["warteschlange"]))

    # ---------- Grundlagen ----------

    def grundlage_senden(self, modul: str, thema: str, schritt: str = "fall", eingabe: str = "") -> None:
        g = self.grundlagen(modul)
        if schritt == "fall":
            g.gezeigt(thema, self.jetzt)
        self.senden(grundlagen.zeigen(g.texte[thema], schritt, eingabe), "grundlage",
                    {"modul": modul, "thema": thema, "schritt": schritt})

    def grundlage_statt_karten(self, tage: dict[str, int | None]) -> bool:
        """Zur Abfragezeit ist keine Karte frei: die nächste offene Grundlage, jedes Thema höchstens einmal am Tag. Das
        Modul, zu dem heute noch keine kam, geht vor, dann die nähere Prüfung."""
        def rang(modul: str) -> tuple:
            g = self.grundlagen(modul)
            return (sum(g.heute_gezeigt(t, self.heute) for t in g.texte), 999 if tage[modul] is None else tage[modul])

        for modul in sorted(tage, key=rang):
            g = self.grundlagen(modul)
            thema = next((t for t in g.reihe(self.themen_reihe(modul)) if not g.heute_gezeigt(t, self.heute)), None)
            if thema:
                self.grundlage_senden(modul, thema)
                logger.info("Statt Karten: Grundlage %s/%s", modul, thema)
                return True
        return False

    def themenwahl(self, modul: str | None = None, ohne: str | None = None) -> None:
        """Offene Grundlagen zur Wahl: zwei aus dem Modul, in dem Jan gerade ist, dann abwechselnd aus den anderen."""
        module = self.abfragemodule(auch_wartende=True)
        module.sort(key=lambda m: m != modul)
        je = {m: [(m, self.grundlagen(m).texte[t]) for t in self.grundlagen(m).reihe(self.themen_reihe(m))
                  if (m, t) != (modul, ohne)] for m in module}
        liste = je[modul][:2] if modul in je else []
        rest = [je[m][2:] if m == modul else je[m] for m in module]
        rest.sort(key=len, reverse=True)
        liste += [x for runde in zip_longest(*rest) for x in runde if x][: grundlagen.MAX_WAHL - len(liste)]
        if not liste:
            self.senden(Nachricht("Du hast alle Grundlagen durch. Weiter geht es mit den Karten."))
            return
        n, zuordnung = grundlagen.themenwahl(liste)
        self.senden(n, grundlagen.THEMENWAHL, {"knoepfe": zuordnung})

    def karten_ab(self) -> str:
        """Wann die nächste Abfrage kommt, als Satzteil."""
        if self.woche.telegram_lernen == anruf.NIE:
            return "du übst sie im Gespräch"
        for i in range(8):
            tag = self.heute + timedelta(days=i)
            for z in self.abfragezeiten(tag):
                if datetime.combine(tag, z, ZONE) > self.jetzt:
                    return f"die nächste Abfrage ist {lernplan.tag_text(tag, self.heute)} um {lernplan.uhr(z)}"
        return "sie kommen mit der nächsten Abfrage"

    def _grundlage_klick(self, daten: dict, text: str) -> str:
        modul, thema, schritt = daten["modul"], daten["thema"], daten["schritt"]
        g = self.grundlagen(modul)
        t = g.texte.get(thema)
        if t is None:
            return "ignoriert: Grundlage gibt es nicht mehr"
        if self.woche.freie_antworten and not grundlagen.ist_knopf(t, schritt, text):
            gespraeche.anlegen(self.lernen, modul, thema, schritt, text, "telegram", self.jetzt)
            return f"Grundlage {thema}: frei geschrieben, geht an die Lernhilfe"
        naechster, status = grundlagen.weiter(t, schritt, text)
        if schritt == "fall" and text in t["fall"]["antworten"]:
            richtig = text == t["fall"]["antworten"][t["fall"]["richtig"]]
            g.vermerken(thema, self.jetzt, tipp=text, tipp_richtig=richtig)
        if naechster:
            if naechster == grundlagen.THEMENWAHL:
                self.themenwahl(modul, thema)
            elif naechster == "nachfrage":
                self.senden(grundlagen.nachfrage(t), "grundlage", {**daten, "schritt": "nachfrage"})
            else:
                self.grundlage_senden(modul, thema, naechster, text)
            return f"Grundlage {thema}: {naechster}"
        self.grundlage_abschliessen(modul, thema, status)
        return f"Grundlage {thema}: {status}"

    def grundlage_abschliessen(self, modul: str, thema: str, status: str) -> None:
        g = self.grundlagen(modul)
        t = g.texte[thema]
        g.abschliessen(thema, status, self.jetzt)
        self._module.pop(modul, None)  # die Sperre der Karten gilt jetzt anders
        bloecke = self.plan_laden(self.heute)
        blatt = t.get("blatt")
        if blatt and (any(b.blatt == blatt for b in bloecke) or not (HIER / blatt).is_file()):
            blatt = None  # hängt schon am Plan von heute
        self.senden(grundlagen.abschluss(t, status, self.wartet(), self.naechstes(), self.karten_ab(), blatt))

    def tutor_antwort(self, modul: str, thema: str, e: dict) -> None:
        """Antwort der Lernhilfe mit den Knöpfen des Schritts, bei dem Jan war. Danach, was er wollte: den geänderten
        Schritt, den nächsten, ein anderes Thema oder den Abschluss."""
        t = self.grundlagen(modul).texte[thema]
        schritt, aktion = e["schritt"], e.get("aktion") or "keine"
        gemerkt = f"\nGemerkt für alle Themen: {e['gemerkt']}" if e.get("gemerkt") else ""
        quelle = f"\n\nQuelle: {'; '.join(e['quellen'])}" if e.get("quellen") else ""
        n = Nachricht(f"Zu „{kuerzen(e['text'], 70)}“\n{e['antwort']}{gemerkt}{quelle}")
        if e.get("geaendert"):
            self.senden(n)
            self.grundlage_senden(modul, thema, schritt)
            return
        if aktion == "keine" or e["stand"] == "fehler":
            schritte = grundlagen.schritte(t)
            n.knoepfe = (grundlagen.zeigen(t, schritt) if schritt in schritte else grundlagen.nachfrage(t)).knoepfe
            self.senden(n, "grundlage", {"modul": modul, "thema": thema, "schritt": schritt})
            return
        self.senden(n)
        if aktion == "anderes_thema":
            self.themenwahl(modul, thema)
        elif aktion == "sitzt":
            self.grundlage_abschliessen(modul, thema, "sitzt")
        else:
            naechster, _ = grundlagen.weiter(t, schritt, grundlagen.WEITER)
            self.grundlage_senden(modul, thema, naechster or schritt)

    def aktueller_slot(self) -> str | None:
        zeiten = self.abfragezeiten(self.heute)
        for i, z in enumerate(zeiten):
            beginn = datetime.combine(self.heute, z, ZONE)
            ende = datetime.combine(self.heute, zeiten[i + 1] if i + 1 < len(zeiten) else
                                    self.woche.abfrage_ende(self.heute), ZONE)
            if beginn <= self.jetzt < ende:
                return z.strftime("%H:%M")
        return None

    def zeitschritt(self) -> None:
        a = self.sitzung.get("aktiv")
        if a and a["art"] == "eingangstest" and self.jetzt > datetime.fromisoformat(a["beginn"]) + TEST_LIEGT:
            self.test_beenden("zeit_um")
        morgen = datetime.combine(self.heute, self.woche.morgen, ZONE)
        abend = datetime.combine(self.heute, self.woche.abend, ZONE)
        if morgen <= self.jetzt < abend and not schleifen.gelaufen(self.herz, self.heute, "morgen"):
            self.morgen()
        if self.jetzt >= abend and not schleifen.gelaufen(self.herz, self.heute, "abend"):
            self.abend()
        a = self.sitzung.get("aktiv")
        buch = anruf.lesen(self.lernen)
        still = anruf.still(buch, self.jetzt, self.woche.telegram_lernen)
        if a and a["art"] == "abfrage" and a["phase"] == "pause" and not still \
                and self.jetzt >= datetime.fromisoformat(a["pause_bis"]) \
                and self.jetzt.time() < self.woche.abfrage_ende(self.heute) and a["datum"] == self.heute.isoformat():
            n = abfrage.frage(a, self._abfrage_module(a), self.namen)
            a["meldung"] = self.senden(n, "abfrage", {"slot": a["slot"]})
        test_laeuft = bool(a) and a["art"] == "eingangstest"
        if not test_laeuft and not still:
            self.einladen()
        slot = self.aktueller_slot()
        test_laeuft = bool(self.sitzung.get("aktiv")) and self.sitzung["aktiv"]["art"] == "eingangstest"
        if slot and not test_laeuft and not schleifen.abfrage_gelaufen(self.herz, self.heute, slot):
            if still:
                if self.woche.telegram_lernen != anruf.IMMER and anruf.gelernt(buch, self.heute):
                    schleifen.herzschlag(self.herz, "abfrage", self.jetzt, slot)  # kein Ausfall: gelernt wird im Gespräch
            elif not self.belegt():
                self.abfrage_starten(slot)

    def einladen(self) -> None:
        """Beginnt ein geplanter Eingangstest-Block, kommt die Einladung mit [Test starten] [Heute nicht]. Beginnt ein
        Lernblock mit offener Grundlage, kommt ihr erster Schritt."""
        daten = lernplan.lies(self.plan_pfad(self.heute), {})
        eingeladen = daten.get("eingeladen", [])
        for b in self.plan_laden(self.heute):
            if b.art not in ("eingangstest", "lernen") or b.status != "offen" or b.id in eingeladen:
                continue
            if not b.beginn <= self.jetzt < b.ende or self.belegt():
                continue
            if b.art == "lernen":
                g = self.grundlagen(b.modul)
                if not g.offen(b.thema_id) or g.heute_gezeigt(b.thema_id, self.heute):
                    continue
                self.grundlage_senden(b.modul, b.thema_id)
                self.plan_schreiben(self.heute, self.plan_laden(self.heute), eingeladen=eingeladen + [b.id])
            elif self.einladung_senden(b.modul, b.id):
                self.plan_schreiben(self.heute, self.plan_laden(self.heute), eingeladen=eingeladen + [b.id])
            return

    def einladung_senden(self, modul: str, block_id: str | None) -> bool:
        fragen = eingangstest.auswahl(self.modul(modul), self._muendlich(modul))
        if not fragen:
            logger.warning("Eingangstest %s: keine Karten", modul)
            return False
        self.senden(eingangstest.einladung(self.name(modul), fragen), "einladung",
                    {"modul": modul, "block": block_id})
        return True

    # ---------- Sitzungen ----------

    def _abfrage_module(self, s: dict) -> dict[str, lernmodell.Modul]:
        return {m: self.modul(m) for m in {x[0] for x in s["warteschlange"] + s["wiederholt"]} | set(s["je_modul"])}

    def _muendlich(self, modul: str) -> list[dict]:
        return lernplan.lies(self.lernen / modul / "muendlich.json", {"fragen": []}).get("fragen", [])

    def _rubrik(self, modul: str) -> dict:
        return lernplan.lies(self.lernen / modul / "rubrik.json", {})

    def test_starten(self, modul: str, block_id: str | None) -> None:
        a = self.sitzung.get("aktiv")
        if a and a["art"] == "eingangstest":  # läuft schon: dort weitermachen
            a["meldung"] = self.senden(eingangstest.frage(a, self.modul(a["modul"]), self._muendlich(a["modul"]),
                                                          self.name(a["modul"])), "test", {"modul": a["modul"]})
            return
        fragen = eingangstest.auswahl(self.modul(modul), self._muendlich(modul))
        if not fragen:
            self.senden(Nachricht(f"Für {self.name(modul)} habe ich keine Karten für einen Eingangstest."))
            return
        if a and a["art"] == "abfrage" and a["phase"] in ("frage", "antwort", "pause"):
            self.sitzung["geparkt"] = a
        s = eingangstest.starten(modul, fragen, self.jetzt, block_id)
        self.sitzung["aktiv"] = s
        s["meldung"] = self.senden(eingangstest.frage(s, self.modul(modul), self._muendlich(modul), self.name(modul)),
                                   "test", {"modul": modul})
        logger.info("Eingangstest %s gestartet: %d Fragen", modul, len(fragen))

    def test_beenden(self, grund: str) -> None:
        s = self.sitzung["aktiv"]
        modul = s["modul"]
        m = self.modul(modul)
        e = eingangstest.auswerten(s, m, grund, self.jetzt)
        if e["beantwortet"]:  # Teilergebnis zählt: der Eingangstest des Moduls ist erledigt
            eingangstest.ablegen(m.ordner, e)
            tests = {p["id"]: int(p.get("anzahl", 1)) for p in self.arbeit.get("posten", [])
                     if p["modul"] == modul and p.get("art") == "eingangstest"}
            self.stand["erledigt"].update(tests)
            bloecke = self.plan_laden(self.heute)
            for b in bloecke:
                if b.posten in tests and b.status == "offen":
                    b.status = "erledigt"
            self.plan_schreiben(self.heute, bloecke)
        schleifen.herzschlag(self.herz, "test", self.jetzt, modul)
        geparkt = self.sitzung.get("geparkt")
        self.sitzung["aktiv"], self.sitzung["geparkt"] = None, None
        bloecke = self.plan_laden(self.heute)
        knoepfe, zuordnung = schleifen.plan_knoepfe(bloecke, self.kurz)
        if grund != "zeit_um" or s.get("meldung"):  # im Gespräch begonnen und liegen geblieben: steht im Rückblick
            n = eingangstest.ergebnis_nachricht(e, self.kurz.get(modul, self.name(modul)), self.wartet(), self.naechstes())
            n.knoepfe = knoepfe
            self.senden(n, "plan", {"datum": self.heute.isoformat(), "knoepfe": zuordnung})
        logger.info("Eingangstest %s beendet (%s): %d von %d", modul, grund, e["treffer"], e["beantwortet"])
        if geparkt and geparkt["datum"] == self.heute.isoformat() and geparkt["warteschlange"]:
            self.sitzung["aktiv"] = geparkt
            geparkt["phase"] = "frage"
            n = abfrage.frage(geparkt, self._abfrage_module(geparkt), self.namen)
            n.text = "Weiter mit der Abfrage von vorhin.\n" + n.text
            geparkt["meldung"] = self.senden(n, "abfrage", {"slot": geparkt["slot"]})

    # ---------- Klicks ----------

    def klick(self, a: dict) -> str:
        """Einen Klick oder eine Antwort verarbeiten. Gibt eine Zeile fürs Log zurück."""
        z = schleifen.zweck(self.zuordnung, a.get("meldung"))
        text = (a.get("text") or "").strip()
        if z is None:
            return "ignoriert: Meldung unbekannt"
        art, daten = z["art"], z["daten"]
        aktiv = self.sitzung.get("aktiv")
        if art in ("abfrage", "test"):
            if not aktiv or aktiv["art"] != ("abfrage" if art == "abfrage" else "eingangstest") \
                    or aktiv.get("meldung") != a["meldung"]:
                return "ignoriert: nicht die zuletzt gesendete Meldung der Sitzung"
            return self._abfrage_klick(aktiv, text) if art == "abfrage" else self._test_klick(aktiv, text)
        if art == "einladung":
            if text.lower() == eingangstest.STARTEN.lower():
                self.test_starten(daten["modul"], daten.get("block"))
                return "Test gestartet"
            return "Test nicht gestartet"
        if art == "plan":
            return self._plan_klick(daten, text)
        if art == "grundlage":
            return self._grundlage_klick(daten, text)
        if art == "wunsch":
            return self._wunsch_klick(daten, text)
        if art == grundlagen.THEMENWAHL:
            wahl = next((w for k, w in daten["knoepfe"].items() if k.lower() == text.lower()), None)
            if wahl is None:
                return "ignoriert: kein Thema der Auswahl"
            self.grundlage_senden(*wahl.split(":", 1))
            return "Thema gewählt"
        if art == "entscheidung":
            return self._entscheidung_klick(daten["id"], text)
        return f"ignoriert: unbekannte Art {art}"

    def _abfrage_klick(self, s: dict, text: str) -> str:
        module = self._abfrage_module(s)
        s, n = abfrage.weiter(s, module, text, self.jetzt, self.namen)
        if s["phase"] == "fertig" and n is None:
            self.sitzung["aktiv"] = None
            self.senden(abfrage.bilanz(s, self.namen, self.wartet(), self.naechstes()))
            return "Abfrage fertig"
        mid = self.senden(n, "abfrage", {"slot": s["slot"]})
        if n is not None and n.knoepfe:
            s["meldung"] = mid
        return "Abfrage weiter"

    def _test_klick(self, s: dict, text: str) -> str:
        modul = s["modul"]
        s, n, ende = eingangstest.weiter(s, self.modul(modul), self._muendlich(modul), self._rubrik(modul), text,
                                         self.jetzt, self.name(modul))
        if ende:
            self.test_beenden(ende)
            return f"Test beendet: {ende}"
        s["meldung"] = self.senden(n, "test", {"modul": modul})
        return "Test weiter"

    def _plan_klick(self, daten: dict, text: str) -> str:
        block_id = next((i for k, i in daten.get("knoepfe", {}).items() if k.lower() == text.lower()), None)
        if block_id is None:
            return "ignoriert: kein Knopf des Plans"
        if block_id.startswith(schleifen.AENDERN):
            self.aendern_fragen(date.fromisoformat(block_id.removeprefix(schleifen.AENDERN)))
            return "Plan ändern: gefragt"
        if block_id.startswith(schleifen.GRUNDLAGE):
            modul, thema = block_id.removeprefix(schleifen.GRUNDLAGE).split(":", 1)
            if not self.grundlagen(modul).offen(thema):
                return "ignoriert: Grundlage schon fertig"
            self.grundlage_senden(modul, thema)
            return "Grundlage gestartet"
        tag = date.fromisoformat(daten["datum"])
        block = next((b for b in self.plan_laden(tag) if b.id == block_id), None)
        if block is None:
            return "ignoriert: Block nicht mehr im Plan"
        if text.startswith(schleifen.STARTEN_VOR):
            self.test_starten(block.modul, block.id)
            return "Test gestartet"
        self.block_erledigen(tag, block_id)
        bloecke = self.plan_laden(tag)
        n, zuordnung = schleifen.block_nachricht(block, bloecke, self.kurz, self.wartet(), self.naechstes())
        self.senden(n, "plan", {"datum": tag.isoformat(), "knoepfe": zuordnung})
        frage = lernplan.ergebnis_erfragen(self.entscheidungen, block, (self.posten(block.posten) or {}).get("ergebnis"),
                                           self.heute)
        if frage:
            self.entscheidung_senden(frage)
        if block.art == "lernen" and self.grundlagen(block.modul).offen(block.thema_id):
            self.senden(grundlagen.nachfrage(self.grundlagen(block.modul).texte[block.thema_id]), "grundlage",
                        {"modul": block.modul, "thema": block.thema_id, "schritt": "nachfrage"})
        return "Block erledigt"

    def _entscheidung_klick(self, eid: str, text: str) -> str:
        e = next((x for x in self.entscheidungen if x["id"] == eid), None)
        if e is not None and e.get("status") == "entfallen":  # alter Knopf: ohne Antwort hielte Jan die Wahl für gültig
            self.senden(Nachricht(f"Diese Frage hat sich erledigt.\n{e.get('grund') or 'Es ändert sich nichts.'}"))
            return f"Entscheidung {eid}: entfallen, Jan hat eine Antwort"
        if e is None or e.get("status") != "offen":
            return "ignoriert: Entscheidung nicht offen"
        if not lernplan.beantworten(e, text, self.jetzt):
            self.senden(Nachricht("Deine Antwort konnte ich keinem Knopf zuordnen. Hier die Frage noch einmal."))
            self.entscheidung_senden(e)
            return "Antwort ohne Knopf"
        zu_spaet = False
        if e.get("art") == "konflikt" and e.get("antwort") == lernplan.SOMMER:
            frist = lernplan.datum(e.get("abmeldefrist"))
            if frist and frist < self.heute:  # alter Knopf nach der Abmeldefrist: Abmelden geht nicht mehr
                e["antwort"], zu_spaet = lernplan.ANTRETEN_PASST, True
        if e.get("art") == "konflikt" and e.get("antwort") in (lernplan.NACH_FRIST, lernplan.WEGLASSEN):
            liste = "nach_frist" if e["antwort"] == lernplan.NACH_FRIST else "weggelassen"
            if e["posten"] not in self.stand[liste]:
                self.stand[liste].append(e["posten"])
        nachfrage = None
        if e.get("antwort") in (lernplan.ABMELDEN, lernplan.SOMMER):  # emma zeigt es erst, wenn Jan es dort tut
            frist = lernplan.datum(e.get("abmeldefrist") or e.get("frist"))
            nachfrage = lernplan.abmeldung_nachfragen(self.entscheidungen, e["modul"], self.name(e["modul"]), frist,
                                                      self.heute)
        sommer = lernplan.datum((self.pruefungen_roh.get("sommersemester") or {}).get("anmeldung_bis"))
        n = schleifen.antwort_nachricht(e, e.get("antwort") or lernplan.MORGEN_NOCHMAL, self.heute,
                                        self.pruefung(e.get("pruefung")), self.wartet(), self.naechstes(),
                                        self.name(e.get("modul", "")), sommer, zu_spaet, nachfrage is not None)
        self.senden(n)
        return f"Entscheidung {eid}: {e.get('antwort') or 'morgen nochmal'}"

    def probe(self, art: str) -> None:
        self.probelauf = True
        if art == "morgen":
            self.morgen(probe=True)
        elif art == "abend":
            self.abend(probe=True)
        elif art == "abfrage":
            a = self.sitzung.get("aktiv")
            if a and a["art"] == "eingangstest":
                raise lernplan.PlanFehler("Gerade läuft ein Eingangstest, keine Probe-Abfrage")
            self.abfrage_starten("probe", probe=True)
        elif art == "test":
            modul = self.naechster_test()
            if modul is None or not self.einladung_senden(modul, None):
                raise lernplan.PlanFehler("Kein Modul mit Karten für einen Eingangstest")
            schleifen.herzschlag(self.herz, "test", self.jetzt, probe=True)
        elif art == "grundlage":
            offen = [(m, t) for m in self.woche.abfrage_module if self.dabei(m)
                     for t in self.grundlagen(m).reihe(self.themen_reihe(m))[:1]]
            if not offen:
                raise lernplan.PlanFehler("Keine offene Grundlage")
            self.grundlage_senden(*offen[0])
            schleifen.herzschlag(self.herz, "grundlage", self.jetzt, probe=True)

    def naechster_test(self) -> str | None:
        """Modul des ersten offenen Eingangstests aus der Arbeitsliste, sonst das erste Abfragemodul."""
        for p in self.arbeit.get("posten", []):
            if p.get("art") == "eingangstest" and self.posten_aktiv(p) \
                    and int(self.stand["erledigt"].get(p["id"], 0)) < int(p.get("anzahl", 1)) \
                    and (self.lernen / p["modul"] / "karten.json").exists():
                return p["modul"]
        module = self.abfragemodule(auch_wartende=True)
        return module[0] if module else None


def zeitschritt(s: dict | None, m: lernmodell.Modul, jetzt: datetime, belegt) -> tuple[dict | None, Nachricht | None]:
    """Alte Schnittstelle (ein Modul, ab 18 Uhr, Warteschlange als Karten-IDs). Nur noch für den Verträglichkeitstest
    des Portals (portal/tests/test_app.py); der Dienst selbst nutzt Lauf.zeitschritt."""
    if s and s.get("datum") == jetzt.date().isoformat():
        return s, None
    if not 18 <= jetzt.hour < 22 or belegt():
        return s, None
    neu, n = abfrage.starten({m.ordner.name: m}, {}, jetzt, "18:00", lernmodell.MAX_KARTEN, {})
    return neu | {"warteschlange": [i for _, i in neu["warteschlange"]]}, n


def _belegt(jetzt: datetime) -> bool:
    try:
        return any(not t.ganztags and t.beginn <= jetzt + timedelta(minutes=15) and t.ende > jetzt
                   for t in kalender.termine(jetzt, jetzt + timedelta(minutes=30)))
    except kalender.KalenderFehler as f:
        logger.warning("Kalender nicht lesbar, frage trotzdem: %s", f)
        return False


def _entwuerfe() -> list[str]:
    """Titel offener Uni-Entwürfe, die Jan in der Zentrale sieht (nur lesen, nie entscheiden)."""
    return [e.get("titel", "") for e in freigabe.offene(AGENT) if freigabe.in_der_zentrale(e)]


def tutor_antwort_senden(auftrag: dict, eintrag: dict) -> None:
    """Aufruf aus tutor.py: Antwort als Meldung, unter derselben Sperre wie jeder Lauf."""
    with open(LERNEN / ".lock", "w") as sperre:
        fcntl.flock(sperre, fcntl.LOCK_EX)
        lauf = Lauf(LERNEN, datetime.now(ZONE))
        lauf.tutor_antwort(auftrag["modul"], auftrag["thema"], eintrag)
        lauf.speichern()


def auftraege_verarbeiten(lauf: Lauf) -> int:
    neue = auftraege.neue(AGENT, dienst=DIENST)
    for a in neue:
        try:
            zeile = lauf.klick(a)
        except Exception:  # noqa: BLE001 – ein kaputter Klick soll die anderen nicht aufhalten
            logger.exception("Klick %s nicht verarbeitet", a["id"])
            # Nicht still: die Zentrale meldet fehlgeschlagene Aufträge mit diesem Text
            auftraege.abschliessen(a["id"], "Deinen Klick konnte ich nicht verarbeiten. Einzelheiten am PC.",
                                   status="fehlgeschlagen")
            continue
        # Still abschließen: Die Zentrale schickt Ergebnisse mit daten.nur_freigabe (status erledigt, ohne Dateien)
        # nicht (shared/telegram/logik.py, nur_freigabe_verweis). Die Antwort auf den Klick ist unsere eigene
        # Meldung; sonst käme nach jedem Knopfdruck eine zusätzliche Nachricht (../STATUS.md, Punkt 6).
        auftraege.abschliessen(a["id"], zeile, daten={"nur_freigabe": True})
        if zeile.startswith("ignoriert") and a.get("quelle") == "antwort":  # getippt, aber die Frage ist schon vorbei
            lauf.senden(Nachricht("Dazu läuft gerade keine Frage mehr. Meintest du etwas anderes, geht es über das Menü."))
        logger.info("Klick %s (%s): %s", a["id"], (a.get("text") or "")[:30], zeile)
        lauf.speichern()
    return len(neue)


def main(argv: list[str] | None = None) -> None:
    teile = argparse.ArgumentParser(description="uni-lernen: Lernschleifen der Prüfungsphase")
    teile.add_argument("--probe", choices=PROBEN, help="Nachricht sofort schicken (Abnahme am Handy)")
    args = teile.parse_args(argv)
    LERNEN.mkdir(parents=True, exist_ok=True)
    with open(LERNEN / ".lock", "w") as sperre:
        fcntl.flock(sperre, fcntl.LOCK_EX)  # Timer, Klick und Probe können gleichzeitig starten
        lauf = Lauf(LERNEN, datetime.now(ZONE))
        auftraege_verarbeiten(lauf)
        if args.probe:
            lauf.probe(args.probe)
            print(f"Probe {args.probe}: Meldung abgelegt, die Zentrale schickt sie gleich.")
        else:
            lauf.zeitschritt()
        lauf.speichern()
        while auftraege_verarbeiten(lauf):  # Klicks während dieses Laufs: systemd startet einen laufenden Dienst nicht neu
            pass


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa: BLE001 – Fehler loggen, Dienst als fehlgeschlagen markieren
        logger.exception("uni-lernen fehlgeschlagen")
        raise
