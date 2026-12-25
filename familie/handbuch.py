"""Familienhandbuch: das gemeinsame Gedächtnis (Fakten und Fristen) in data/handbuch.json, chmod 600, nie im Repo.

Claude schreibt hier nie selbst. Er schlägt JSON vor (auswertung.py), Python prüft und trägt ein.

Fakt   {"id": "H12", "bereich", "text", "status", "quelle", "von", "datum", "nur", "wiedervorlage"}
  status: "gesagt" (Jan oder Lia hat es geschrieben), "dokument" (steht in einem Brief, Foto oder einer Mail) oder
  "vermutet". So wird nie eine Vermutung zur Tatsache.
  wiedervorlage: ab diesem Tag fragt das Sonntagsbriefing, ob es noch stimmt (z. B. Vertragsende).
Frist  {"id": "F3", "was", "bis", "schritt", "zustaendig", "quelle", "von", "datum", "nur", "erledigt", "erinnert"}
  zustaendig: "Jan", "Lia" oder None (offen). Nie geraten, nur wenn es jemand gesagt hat.
nur: None = beide sehen es, sonst der Name der Person (privater Chat). Gruppe und Briefing zeigen Privates nie.

Ersetzte und gestrichene Fakten wandern mit Datum nach "alt", es geht nichts verloren.
Zwei Programme schreiben (Bot und Timer-Lauf): bearbeiten() hält dafür eine Sperre.
"""

import fcntl
import json
import os
import re
from contextlib import contextmanager
from datetime import date, timedelta
from pathlib import Path

BEREICHE = {
    "personen": "Wer wir sind",
    "kind": "Unsere Tochter",
    "betreuung": "Kita, Schule, Betreuung",
    "gesundheit": "Gesundheit",
    "zustaendig": "Wer macht was",
    "rhythmus": "Unsere Woche",
    "behoerden": "Behörden",
    "vertraege": "Verträge und Versicherungen",
    "geld": "Geld und Steuer",
    "wohnen": "Wohnen",
    "sonstiges": "Sonstiges",
}
STATUS = ("gesagt", "dokument", "vermutet")
STATUS_ZEICHEN = {"gesagt": "", "dokument": " (laut Dokument)", "vermutet": " (vermutet, bitte prüfen)"}
MAX_TEXT = 400


class HandbuchFehler(Exception):
    pass


def leer() -> dict:
    return {"zaehler": {"H": 0, "F": 0}, "fakten": [], "fristen": [], "alt": [], "fragen": {}}


def lesen(datei: Path) -> dict:
    if not datei.exists():
        return leer()
    return {**leer(), **json.loads(datei.read_text(encoding="utf-8"))}


@contextmanager
def bearbeiten(datei: Path):
    """Lesen, ändern, schreiben unter einer Sperre. Bei einer Ausnahme bleibt die alte Fassung."""
    datei.parent.mkdir(parents=True, exist_ok=True)
    with open(datei.with_suffix(".sperre"), "w") as sperre:
        fcntl.flock(sperre, fcntl.LOCK_EX)
        d = lesen(datei)
        yield d
        neu = datei.with_suffix(".neu")
        with open(os.open(neu, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=1)
            f.flush()
            os.fsync(f.fileno())
        neu.replace(datei)


def _id(d: dict, art: str) -> str:
    d["zaehler"][art] = d["zaehler"].get(art, 0) + 1
    return f"{art}{d['zaehler'][art]}"


def _gleich(a: str, b: str) -> bool:
    return re.sub(r"\W+", " ", a).strip().lower() == re.sub(r"\W+", " ", b).strip().lower()


def _text(wert: str, was: str) -> str:
    text = " ".join(str(wert or "").split())
    if not text:
        raise HandbuchFehler(f"{was} ohne Text")
    return text[:MAX_TEXT]


def _sieht(eintrag: dict, person: str | None) -> bool:
    return eintrag.get("nur") in (None, person)


def fakten(d: dict, person: str | None = None) -> list[dict]:
    """Fakten, die diese Person sehen darf. person=None: nur Gemeinsames (Gruppe, Briefing, Mails)."""
    return [f for f in d["fakten"] if _sieht(f, person)]


def fristen(d: dict, person: str | None = None, offen: bool = True) -> list[dict]:
    """Fristen in Sicht der Person, früheste zuerst."""
    return sorted((f for f in d["fristen"] if _sieht(f, person) and not (offen and f.get("erledigt"))),
                  key=lambda f: (f["bis"], f["id"]))


def fakt_eintragen(d: dict, bereich: str, text: str, status: str, quelle: str, von: str, heute: date,
                   nur: str | None = None, wiedervorlage: date | None = None, ersetzt: str | None = None) -> dict | None:
    """Neuer Fakt, gibt ihn zurück. None, wenn er in dieser Sicht schon genau so dasteht.

    ersetzt: ID eines sichtbaren Fakts, der damit veraltet ist. Aus der Gruppe lässt sich so nichts Privates
    ersetzen (HandbuchFehler).
    """
    if bereich not in BEREICHE:
        raise HandbuchFehler(f"Bereich {bereich!r} gibt es nicht")
    if status not in STATUS:
        raise HandbuchFehler(f"Status {status!r} gibt es nicht")
    text = _text(text, "Fakt")
    if ersetzt:
        fakt_streichen(d, ersetzt, nur, heute, f"ersetzt durch: {text}")
    elif any(_gleich(f["text"], text) and f.get("nur") == nur for f in d["fakten"]):
        return None
    fakt = {"id": _id(d, "H"), "bereich": bereich, "text": text, "status": status, "quelle": quelle, "von": von,
            "datum": heute.isoformat(), "nur": nur, "wiedervorlage": wiedervorlage and wiedervorlage.isoformat()}
    d["fakten"].append(fakt)
    return fakt


def fakt_streichen(d: dict, fakt_id: str, person: str | None, heute: date, grund: str) -> dict:
    fakt = next((f for f in fakten(d, person) if f["id"] == fakt_id), None)
    if fakt is None:
        raise HandbuchFehler(f"{fakt_id} steht nicht im Handbuch")
    d["fakten"].remove(fakt)
    d["alt"].append({**fakt, "weg_seit": heute.isoformat(), "grund": grund[:MAX_TEXT]})
    return fakt


def frist_eintragen(d: dict, was: str, bis: date, quelle: str, von: str, heute: date, schritt: str = "",
                    zustaendig: str | None = None, nur: str | None = None) -> dict | None:
    """Neue Frist, gibt sie zurück. None, wenn dieselbe am selben Tag schon offen ist."""
    was = _text(was, "Frist")
    if any(f["bis"] == bis.isoformat() and _gleich(f["was"], was) and f.get("nur") == nur
           for f in d["fristen"] if not f.get("erledigt")):
        return None
    frist = {"id": _id(d, "F"), "was": was, "bis": bis.isoformat(), "schritt": " ".join((schritt or "").split())[:MAX_TEXT],
             "zustaendig": zustaendig, "quelle": quelle, "von": von, "datum": heute.isoformat(), "nur": nur,
             "erledigt": None, "erinnert": []}
    d["fristen"].append(frist)
    return frist


def frist_erledigen(d: dict, frist_id: str, person: str | None, heute: date) -> dict:
    frist = next((f for f in fristen(d, person) if f["id"] == frist_id), None)
    if frist is None:
        raise HandbuchFehler(f"{frist_id} ist keine offene Frist")
    frist["erledigt"] = heute.isoformat()
    return frist


def frist_zuordnen(d: dict, frist_id: str, wer: str, person: str | None) -> dict:
    """Wer übernimmt eine offene Frist. Was jemand zuletzt sagt, gilt."""
    frist = next((f for f in fristen(d, person) if f["id"] == frist_id), None)
    if frist is None:
        raise HandbuchFehler(f"{frist_id} ist keine offene Frist")
    frist["zustaendig"] = wer
    return frist


def faellig(d: dict, heute: date, tage: int, person: str | None = None) -> list[dict]:
    """Offene Fristen bis in tage Tagen, auch überfällige."""
    grenze = (heute + timedelta(days=tage)).isoformat()
    return [f for f in fristen(d, person) if f["bis"] <= grenze]


def wiedervorlagen(d: dict, bis: date, person: str | None = None) -> list[dict]:
    return [f for f in fakten(d, person) if f.get("wiedervorlage") and f["wiedervorlage"] <= bis.isoformat()]


ERINNERN_TAGE = (7, 1)  # so viele Tage vorher, je einmal


def erinnern(d: dict, heute: date) -> list[dict]:
    """Fristen (auch private), an die heute zu erinnern ist. Vermerkt die Stufe, damit es bei einem Mal bleibt."""
    dran = []
    for f in d["fristen"]:
        rest = (date.fromisoformat(f["bis"]) - heute).days
        if f.get("erledigt") or rest < 0:
            continue
        stufen = [s for s in ERINNERN_TAGE if rest <= s and s not in f["erinnert"]]
        # Am Tag des Eintragens nicht: Die Frist stand gerade erst in der Antwort
        if stufen and f["datum"] != heute.isoformat():
            f["erinnert"] = sorted({*f["erinnert"], *stufen}, reverse=True)
            dran.append(f)
    return dran


def tag_text(iso: str, heute: date | None = None) -> str:
    """'2027-01-15' -> 'Fr 15.01.' (mit Jahr, wenn es nicht das laufende oder der nahe Jahreswechsel ist)."""
    t = date.fromisoformat(iso)
    jahr = f"{t.year}" if heute and abs((t - heute).days) > 300 else ""
    return f"{('Mo', 'Di', 'Mi', 'Do', 'Fr', 'Sa', 'So')[t.weekday()]} {t:%d.%m.}{jahr}"


def fakten_text(d: dict, person: str | None = None, mit_id: bool = False) -> str:
    """Handbuch als Text, nach Bereichen. mit_id für Claude (dann mit Quelle und Datum), sonst für Menschen."""
    teile = []
    for bereich, name in BEREICHE.items():
        eigene = [f for f in fakten(d, person) if f["bereich"] == bereich]
        if not eigene:
            continue
        zeilen = []
        for f in eigene:
            privat = " [privat]" if f.get("nur") else ""
            if mit_id:
                zeilen.append(f"[{f['id']}] {f['text']} (Status {f['status']}, {f['quelle']}, {f['datum']}){privat}")
            else:
                zeilen.append(f"- {f['text']}{STATUS_ZEICHEN[f['status']]}{privat}")
        teile.append(f"{name}{f' ({bereich})' if mit_id else ''}\n" + "\n".join(zeilen))
    return "\n\n".join(teile)


def fristen_text(d: dict, heute: date, person: str | None = None, mit_id: bool = False) -> str:
    zeilen = []
    for f in fristen(d, person):
        wer = f["zustaendig"] or "offen"
        vorbei = " (überfällig)" if f["bis"] < heute.isoformat() else ""
        kopf = f"[{f['id']}] {f['bis']}" if mit_id else f"- {tag_text(f['bis'], heute)}"
        zeilen.append(f"{kopf}{vorbei}: {f['was']}" + (f". Nächster Schritt: {f['schritt']}" if f["schritt"] else "")
                      + f" ({wer})")
    return "\n".join(zeilen)
