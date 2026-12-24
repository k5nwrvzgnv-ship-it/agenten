"""Stündlicher Pflege-Lauf: findet, was still stehen geblieben ist, und stellt Vorgänge zu (docs/selbstpflege-plan.md).

Die Zentrale startet ihn jede Stunde (shared/telegram/zentrale.py), von Hand: python3 shared/pflege/pflege.py
Jeder Schritt läuft für sich, ein Fehler in einem hält die anderen nicht auf und wird selbst ein Vorgang.

Was nicht hier steht: Fehler, die ein Programm selbst bemerkt. Die melden Nachtprüfung, ausfall@, claude_lauf und
Sicherung direkt an agentkit.vorgaenge. Hier geht es um das Ausbleiben: Ein Zeitgeber, der nicht mehr feuert, meldet
nichts. Dass die Pflege selbst ausbleibt, merkt nur ein Dienst außerhalb des Servers (lebenszeichen).
Vinted und kcalbot werden nicht angesehen (CLAUDE.md, Tabus).
"""

import json
import re
import subprocess
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parent))  # agentkit liegt in shared/

from agentkit import _ablage, anmeldung, config, einstellungen, log, verbrauch, vorgaenge  # noqa: E402

UNIT_DIR = Path.home() / ".config" / "systemd" / "user"
TABU = re.compile(r"vinted|kcalbot")
SICHERUNG_STAND = HIER.parent / "sicherung" / "stand.json"
SICHERUNG_MAX_H = 26  # läuft jede Nacht, zwei Stunden Luft
SICHERUNGEN = {"github": "Die Sicherung der Programme", "daten": "Die Sicherung der Daten"}
WARTESCHLANGEN = {"Jan": config.KONTINGENT_DIR, "Lia": config.KONTINGENT_DIR.parent / "lia" / "instanz"}
MAX_AUFTRAEGE, MAX_AUFTRAG_H = 25, 24
MAX_MELDUNG_H = 1
RUHIG_S = 600  # so lange muss ein Dauerdienst wieder laufen, bevor sein Ausfall als behoben gilt
LEBENSZEICHEN = "LEBENSZEICHEN_URL"  # in shared/.env
logger = log.hole_logger(HIER, "pflege")


def unit_werte(unit: str) -> dict[str, str]:
    """Zustand einer Unit. Zeiten als Unix-Sekunden ('@1798...'), leer = nie."""
    felder = "LoadState,ActiveState,SubState,Result,ActiveEnterTimestamp,InactiveEnterTimestamp"
    aus = subprocess.run(["systemctl", "--user", "show", "--timestamp=unix", "-p", felder, unit],
                         capture_output=True, text=True, timeout=30, check=True).stdout
    return dict(z.split("=", 1) for z in aus.splitlines() if "=" in z)


def _zeit(wert: str) -> float:
    return float(wert[1:]) if wert.startswith("@") else 0.0


def zeitgeber(unit_dir: Path = UNIT_DIR, werte=unit_werte, basis: Path | None = None) -> list[str]:
    """Eingeschaltete Zeitgeber, die nicht mehr warten. Ausgeschaltet (kein Link in timers.target.wants) = gewollt."""
    steht = []
    for name in sorted(p.name for p in (unit_dir / "timers.target.wants").glob("*.timer")):
        if TABU.search(name) or not (unit_dir / name).exists():
            continue
        w = werte(name)
        schluessel, kurz = f"zeitgeber:{name.lower()}", name.removesuffix(".timer")
        if w.get("ActiveState") == "active" and w.get("SubState") in ("waiting", "running"):
            vorgaenge.behoben(schluessel, "Der Zeitplan läuft wieder.", basis)
            continue
        steht.append(name)
        vorgaenge.stoerung(schluessel, f"Der Zeitplan für „{kurz}“ steht still",
                           "Was dort regelmäßig von selbst läuft, startet gerade nicht mehr.",
                           "Sag einem Chat am PC, er soll ihn wieder anstellen.",
                           details=f"{name}: {w.get('ActiveState')}/{w.get('SubState')}", basis=basis)
    return steht


def dienste(werte=unit_werte, jetzt: float | None = None, basis: Path | None = None) -> None:
    """Ausfälle schließen, sobald die Unit nach dem letzten Ausfall wieder sauber gelaufen ist."""
    jetzt = jetzt or time.time()
    for v in vorgaenge.offene(basis):
        if not v["schluessel"].startswith("dienst:"):
            continue
        w = werte(v["schluessel"].removeprefix("dienst:"))
        ausfall = datetime.fromisoformat(v["zuletzt"]).timestamp()
        laeuft_seit, zuletzt_fertig = _zeit(w.get("ActiveEnterTimestamp", "")), _zeit(w.get("InactiveEnterTimestamp", ""))
        if w.get("LoadState") == "not-found":
            nachweis = "Diesen Dienst gibt es nicht mehr."
        elif w.get("SubState") == "running" and laeuft_seit > ausfall and jetzt - laeuft_seit >= RUHIG_S:
            nachweis = f"Läuft wieder seit {verbrauch.zeit_text(laeuft_seit)}."
        elif w.get("ActiveState") == "inactive" and w.get("Result") == "success" and zuletzt_fertig > ausfall:
            nachweis = f"Der Durchgang um {verbrauch.zeit_text(zuletzt_fertig)} hat geklappt."
        else:
            continue
        vorgaenge.behoben(v["schluessel"], nachweis, basis)


def _alter_h(eintrag: dict, jetzt: datetime) -> float:
    return (jetzt - datetime.fromisoformat(eintrag["erstellt"])).total_seconds() / 3600


def warteschlangen(orte: dict[str, Path] | None = None, jetzt: datetime | None = None, basis: Path | None = None) -> None:
    """Staut sich etwas? Offene Entwürfe zählen nicht, daran erinnert die Zentrale selbst."""
    jetzt = jetzt or datetime.now().astimezone()
    for wer, ort in (orte or WARTESCHLANGEN).items():
        # Ordner nur ansehen, nie anlegen: _ablage.ordner() würde bei einem Tippfehler einen neuen erzeugen
        auftraege = _ablage.liste(ort / "auftraege" / "neu") if (ort / "auftraege" / "neu").is_dir() else []
        alt = [a for a in auftraege if _alter_h(a, jetzt) > MAX_AUFTRAG_H]
        schluessel = f"warteschlange:auftraege-{wer.lower()}"
        if len(auftraege) > MAX_AUFTRAEGE or alt:
            agenten = sorted({a["agent"] for a in (alt or auftraege)})
            vorgaenge.stoerung(schluessel, f"Bei {wer} stauen sich {len(auftraege)} Wünsche" if len(auftraege) != 1
                               else f"Bei {wer} liegt ein Wunsch schon über einen Tag",
                               "Sie sind angekommen, aber niemand arbeitet sie gerade ab.",
                               "Sieh es dir mit einem Chat am PC an.",
                               details=f"{len(auftraege)} offen, {len(alt)} älter als {MAX_AUFTRAG_H} h, Agenten: "
                                       f"{', '.join(agenten)}", basis=basis)
        else:
            vorgaenge.behoben(schluessel, "Es wartet nichts mehr zu lange.", basis)
        meldungen = _ablage.liste(ort / "meldungen" / "neu") if (ort / "meldungen" / "neu").is_dir() else []
        schluessel = f"warteschlange:meldungen-{wer.lower()}"
        if haengt := [m for m in meldungen if _alter_h(m, jetzt) > MAX_MELDUNG_H]:
            vorgaenge.stoerung(schluessel, f"{len(haengt)} Nachrichten an {wer} kommen nicht an",
                               "Sie liegen auf dem Server und gehen nicht verloren.",
                               "Sieh es dir mit einem Chat am PC an.", details=f"{len(haengt)} Meldungen", basis=basis)
        else:
            vorgaenge.behoben(schluessel, "Alle Nachrichten sind angekommen.", basis)


def sicherungen(stand_datei: Path = SICHERUNG_STAND, jetzt: float | None = None, basis: Path | None = None) -> list[str]:
    """Sicherungen, die ausgeblieben sind. Schlägt eine fehl, meldet sie sich selbst unter demselben Schlüssel."""
    jetzt = jetzt or time.time()
    try:
        stand = json.loads(stand_datei.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []  # noch nie gesichert: eingerichtet wird das von Hand, nicht hier
    alt = []
    for art, name in SICHERUNGEN.items():
        if art in stand and jetzt - stand[art] > SICHERUNG_MAX_H * 3600:
            alt.append(art)
            vorgaenge.stoerung(f"sicherung:{art}", f"{name} ist ausgeblieben",
                               f"Die letzte ist von {verbrauch.zeit_text(stand[art])}.",
                               "Sieh es dir mit einem Chat am PC an.", basis=basis)
    return alt


def lebenszeichen(env: dict | None = None, oeffnen=urllib.request.urlopen) -> bool:
    """Meldet einem Dienst außerhalb, dass der Server lebt. Geschickt wird nur der Aufruf selbst, keine Daten."""
    url = (config.lies_env(config.KONTINGENT_DIR / ".env") if env is None else env).get(LEBENSZEICHEN, "")
    if not url:
        logger.info("Kein Lebenszeichen: %s fehlt in shared/.env", LEBENSZEICHEN)
        return False
    if not url.startswith("https://"):
        raise ValueError(f"{LEBENSZEICHEN} muss mit https:// beginnen")
    with oeffnen(url, timeout=20) as r:
        r.read(100)
    return True


def _anmeldung() -> None:
    anmeldung.ablauf_pruefen(verbrauch.konto_aus(einstellungen.lade()))


def _reparieren() -> None:
    from pflege import reparatur  # erst hier: Ein Fehler dort darf die übrigen Schritte nicht verhindern
    reparatur.runde()


def _aufraeumen() -> None:
    from pflege import fristen
    fristen.aufraeumen()


SCHRITTE = (("anmeldung", _anmeldung), ("zeitgeber", zeitgeber), ("dienste", dienste),
            ("warteschlangen", warteschlangen), ("sicherungen", sicherungen), ("aufraeumen", _aufraeumen),
            ("reparieren", _reparieren), ("zustellen", vorgaenge.zustellen),
            ("lebenszeichen", lebenszeichen))


def main(schritte=SCHRITTE, basis: Path | None = None) -> int:
    for name, schritt in schritte:
        try:
            schritt()
            vorgaenge.behoben(f"pflege:{name}", "Beim nächsten Mal hat es geklappt.", basis)
        except Exception as f:  # noqa: BLE001 - die anderen Schritte laufen weiter
            logger.exception("Schritt %s gescheitert", name)
            vorgaenge.stoerung(f"pflege:{name}", "Meine stündliche Kontrolle klappt nur zum Teil",
                               "Ein Teil davon fällt gerade aus, der Rest läuft weiter.",
                               "Sieh es dir mit einem Chat am PC an.", details=f"{name}: {type(f).__name__}: {f}",
                               basis=basis)
    return 0


if __name__ == "__main__":
    sys.exit(main())
