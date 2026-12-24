"""Vorgänge: eine Störung von der ersten Beobachtung bis zum Nachweis (docs/selbstpflege-plan.md).

Warum: Bis 24.12.2026 endete die Kette bei der Meldung. Die Nachtprüfung meldete 24 Nächte lang denselben Fehler,
der abgelaufene Claude-Zugang kam fünf Tage lang jeden Morgen als neue Zeile.

shared/vorgaenge/offen/ und erledigt/, eine JSON-Datei je Vorgang, für alle Instanzen gemeinsam (Störungen
gehen an Jan, auch die von Lias Agenten).
- stoerung(schluessel, ...): gleicher Schlüssel = derselbe Vorgang, nur der Zähler steigt.
- behoben(schluessel, nachweis): schließt ihn. Ohne Nachweis geht das nicht.
- zustellen(): schreibt die Meldungen an Jan, genau eine bei: neu, erledigt. Dazu höchstens eine Erinnerung je Woche.
  In der Ruhezeit wartet alles bis zum Morgen. Ruft shared/pflege auf, sonst niemand.

Wer eine Störung bemerkt, ruft nur stoerung() und behoben() auf und schickt selbst keine Meldung.
titel, was und tun liest Jan (docs/sprache/sprachregel.md), details nur Claude und ein Chat am Server.
"""

import fcntl
import os
import re
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path

from . import _ablage, meldungen
from .config import KONTINGENT_DIR

# AGENTKIT_VORGAENGE_DIR: anderer Ordner, in pruefen.sh, damit Tests nie einen echten Vorgang anlegen
BASIS = Path(os.environ.get("AGENTKIT_VORGAENGE_DIR") or KONTINGENT_DIR / "vorgaenge")
MELDUNGEN = KONTINGENT_DIR / "meldungen"
ABSENDER = "zentrale"
SCHLUESSEL = re.compile(r"[a-z0-9][a-z0-9:@._-]{0,99}")
MAX_DETAILS = 12_000  # Zeichen, das Ende zählt (dort steht bei Testläufen der Fehler)
RUHE_AB, RUHE_BIS = 22, 7
ERINNERN_TAGE = 7


class VorgangFehler(Exception):
    pass


@contextmanager
def _sperre(basis: Path):
    """Lesen, Ändern und Schreiben gehören zusammen: Zwei Dienste können dieselbe Störung gleichzeitig bemerken."""
    basis.mkdir(parents=True, exist_ok=True)
    with open(basis / ".sperre", "a") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield


def offene(basis: Path | None = None) -> list[dict]:
    return _ablage.liste(_ablage.ordner(basis or BASIS, "offen"))


def erledigte(basis: Path | None = None) -> list[dict]:
    return _ablage.liste(_ablage.ordner(basis or BASIS, "erledigt"))


def finde(schluessel: str, basis: Path | None = None) -> dict | None:
    """Der offene Vorgang zu diesem Schlüssel."""
    return next((v for v in offene(basis) if v["schluessel"] == schluessel), None)


def _schreibe(basis: Path, v: dict) -> None:
    _ablage.schreibe(_ablage.ordner(basis, "offen") / f"{v['id']}.json", v)


def _kuerzen(details: str) -> str:
    """Erste Zeile (nennt den Teil) und das Ende behalten."""
    if len(details) <= MAX_DETAILS:
        return details
    kopf = details.partition("\n")[0][:300] + "\n[gekürzt]\n"
    return kopf + details[-(MAX_DETAILS - len(kopf)):]


def stoerung(schluessel: str, titel: str, was: str, tun: str = "", details: str = "", diagnose: bool = False,
             basis: Path | None = None) -> dict:
    """Störung festhalten. Gibt es zum Schlüssel schon einen offenen Vorgang, wird nur er fortgeschrieben.

    tun: was Jan tun kann (leer: nichts). diagnose=True: Claude darf Ursache und Reparatur vorschlagen."""
    if not SCHLUESSEL.fullmatch(schluessel):
        raise VorgangFehler(f"Ungültiger Schlüssel: {schluessel!r}")
    if not titel.strip() or not was.strip():
        raise VorgangFehler("Titel und Beschreibung sind Pflicht")
    basis = basis or BASIS
    with _sperre(basis):
        v = finde(schluessel, basis) or {
            "id": _ablage.neue_id("vorgang"), "schluessel": schluessel, "status": "offen", "erstellt": _ablage.jetzt(),
            "anzahl": 0, "gemeldet": None, "erinnert": None, "diagnosen": [], "freigabe": None, "nachweis": "",
            "erledigt": None, "ende_gemeldet": None}
        v.update(titel=titel.strip(), was=was.strip(), tun=tun.strip(), details=_kuerzen(details),
                 diagnose=diagnose, anzahl=v["anzahl"] + 1, zuletzt=_ablage.jetzt())
        _schreibe(basis, v)
    return v


def aendern(vorgang_id: str, basis: Path | None = None, **felder) -> dict:
    """Felder eines offenen Vorgangs ändern (z. B. freigabe, diagnosen)."""
    _ablage.pruefe_id(vorgang_id)
    basis = basis or BASIS
    with _sperre(basis):
        pfad = _ablage.ordner(basis, "offen") / f"{vorgang_id}.json"
        if not pfad.exists():
            raise VorgangFehler(f"{vorgang_id} ist nicht (mehr) offen")
        v = _ablage.lies(pfad)
        if fremd := set(felder) - set(v):
            raise VorgangFehler(f"Unbekannte Felder: {', '.join(sorted(fremd))}")
        v.update(felder)
        _schreibe(basis, v)
    return v


def behoben(schluessel: str, nachweis: str, basis: Path | None = None) -> dict | None:
    """Schließt den offenen Vorgang zum Schlüssel. None, wenn es keinen gibt (der Normalfall bei jedem guten Lauf)."""
    if not nachweis.strip():
        raise VorgangFehler("Ohne Nachweis bleibt ein Vorgang offen")
    basis = basis or BASIS
    with _sperre(basis):
        if (v := finde(schluessel, basis)) is None:
            return None
        return _ablage.abschliessen(_ablage.ordner(basis, "offen"), _ablage.ordner(basis, "erledigt"), v["id"],
                                    {"status": "erledigt", "erledigt": _ablage.jetzt(), "nachweis": nachweis.strip()})


def ist_ruhe(jetzt: datetime) -> bool:
    return jetzt.hour >= RUHE_AB or jetzt.hour < RUHE_BIS


def _tage(seit: str, jetzt: datetime) -> int:
    return max(0, (jetzt - datetime.fromisoformat(seit)).days)


def text_neu(v: dict) -> str:
    return "\n".join(t for t in (v["titel"], v["was"], v["tun"]) if t)


def text_erinnerung(alte: list[dict], jetzt: datetime) -> str:
    zeilen = []
    for v in sorted(alte, key=lambda v: v["erstellt"]):
        tage = _tage(v["erstellt"], jetzt)
        zeilen.append(f"- {v['titel']}, seit {tage} {'Tag' if tage == 1 else 'Tagen'}. {v['tun']}".rstrip())
    return "\n".join(["Das ist noch offen:", *zeilen])


def zustellen(jetzt: datetime | None = None, basis: Path | None = None, melden=None) -> int:
    """Fällige Meldungen an Jan schreiben. Gibt zurück, wie viele es waren.

    Reihenfolge je Vorgang: erst melden, dann vermerken. Bricht es dazwischen ab, kommt eine Meldung doppelt statt gar
    nicht. War ein Vorgang vor der ersten Meldung schon wieder erledigt (z. B. nachts), erfährt Jan nichts davon."""
    jetzt = jetzt or datetime.now().astimezone()
    if ist_ruhe(jetzt):
        return 0
    basis = basis or BASIS
    melden = melden or (lambda text: meldungen.melden(ABSENDER, text, basis=MELDUNGEN))
    anzahl = 0
    for v in offene(basis):
        if v["gemeldet"] is None:
            melden(text_neu(v))
            aendern(v["id"], basis, gemeldet=jetzt.isoformat(timespec="seconds"))
            anzahl += 1
    grenze = jetzt - timedelta(days=ERINNERN_TAGE)
    alte = [v for v in offene(basis) if datetime.fromisoformat(v["erinnert"] or v["gemeldet"]) <= grenze]
    if alte:
        melden(text_erinnerung(alte, jetzt))
        for v in alte:
            aendern(v["id"], basis, erinnert=jetzt.isoformat(timespec="seconds"))
        anzahl += 1
    for v in erledigte(basis):
        if v["ende_gemeldet"] is None and v["gemeldet"] is not None:
            melden(f"Wieder in Ordnung: {v['titel']}\n{v['nachweis']}")
            anzahl += 1
        if v["ende_gemeldet"] is None:
            v["ende_gemeldet"] = jetzt.isoformat(timespec="seconds")
            _ablage.schreibe(_ablage.ordner(basis, "erledigt") / f"{v['id']}.json", v)
    return anzahl
