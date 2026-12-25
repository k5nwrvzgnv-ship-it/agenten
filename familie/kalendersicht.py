"""Kalender der Familie: lesen (Familie, Jan, Lia), Überschneidungen finden, freigegebene Termine eintragen.

Gelesen wird über die geheimen iCloud-Links in familie/.env: KALENDER_FAMILIE, KALENDER_JAN, KALENDER_LIA (für Jan sonst
KALENDER_ICS_URLS aus shared/.env). Eingetragen wird nur in den Familienkalender (ICLOUD_KALENDER) und nur nach ✓ in
der Gruppe (agentkit.kalender.eintragen: legt neu an, ändert und löscht nie).

Aus Jans und Lias eigenen Kalendern sieht die Gruppe nur „belegt“, auch Claude bekommt keine Titel. Wer seine
Titel zeigen will, steht in KALENDER_TITEL (z. B. "Jan,Lia"). Im privaten Chat sieht jede Person ihre eigenen Titel.
"""

import logging
from datetime import date, datetime, time, timedelta

from agentkit import kalender
from agentkit import termine as schultermine
from agentkit.kalender import ZONE

PERSONEN = ("Jan", "Lia")
FAMILIE = "Familie"
QUELLEN = {FAMILIE: ("KALENDER_FAMILIE",), "Jan": ("KALENDER_JAN", "KALENDER_ICS_URLS"), "Lia": ("KALENDER_LIA",)}
TAG_VON, TAG_BIS = time(7), time(20)  # nur in dieser Zeit zählt „beide belegt“
MIN_UEBERSCHNEIDUNG = timedelta(minutes=30)
MAX_TERMINE = 40  # je Entwurf
TAGE = ("Mo", "Di", "Mi", "Do", "Fr", "Sa", "So")
logger = logging.getLogger("familie.kalender")


class TerminFehler(Exception):
    pass


def mitternacht(tag: date) -> datetime:
    return datetime.combine(tag, time(0), ZONE)


def _links(cfg: dict, wer: str) -> list[str]:
    for schluessel in QUELLEN[wer]:
        if links := [u.strip() for u in (cfg.get(schluessel) or "").split(",") if u.strip()]:
            return links
    return []


def laden(cfg: dict, von: date, bis: date, person: str | None = None, holen=kalender.termine) -> tuple[list[dict], list[str]]:
    """Termine ab von bis vor bis und die Namen der Kalender, die fehlen oder gerade nicht lesbar sind.

    person: wer fragt (privater Chat), sonst None (Gruppe, Briefing).
    """
    offen_fuer = {FAMILIE, person, *(n.strip() for n in (cfg.get("KALENDER_TITEL") or "").split(","))}
    termine, fehlt = [], []
    for wer in QUELLEN:
        links = _links(cfg, wer)
        if not links:
            fehlt.append(wer)
            continue
        try:
            gefunden = holen(mitternacht(von), mitternacht(bis), links)
        except Exception as f:  # noqa: BLE001 - ein kaputter Kalender darf die anderen nicht verdecken
            logger.warning("Kalender %s nicht lesbar: %s", wer, type(f).__name__)
            fehlt.append(wer)
            continue
        for t in gefunden:
            zeigen = wer in offen_fuer
            termine.append({"wer": wer, "titel": t.titel if zeigen else "belegt", "ort": t.ort if zeigen else "",
                            "beginn": t.beginn.astimezone(ZONE), "ende": t.ende.astimezone(ZONE), "ganztags": t.ganztags})
    termine.sort(key=lambda t: (t["beginn"], t["wer"]))
    for nr, t in enumerate(termine, 1):
        t["id"] = f"T{nr}"
    return termine, fehlt


def zeit_text(t: dict, mit_jahr: bool = False) -> str:
    """'Mo 28.12. 14:00–15:30', mit_jahr 'Mo 28.12.2026 …', ganztägig 'Mo 28.12.' oder 'Mo 28.12. bis Mi 30.12.' (Ende ist bei gelesenen
    ganztägigen Terminen der Tag danach, 0 Uhr)."""
    b, e = t["beginn"], t["ende"]
    tag = f"{TAGE[b.weekday()]} {b:%d.%m.}" + (str(b.year) if mit_jahr else "")
    if t["ganztags"]:
        letzter = max(e - timedelta(minutes=1), b)
        return tag if letzter.date() == b.date() else f"{tag} bis {TAGE[letzter.weekday()]} {letzter:%d.%m.}"
    if e.date() != b.date():
        return f"{tag} {b:%H:%M} bis {TAGE[e.weekday()]} {e:%d.%m.} {e:%H:%M}"
    return f"{tag} {b:%H:%M}–{e:%H:%M}"


def termin_text(t: dict, mit_id: bool = False) -> str:
    wer = "" if t["wer"] == FAMILIE else f"{t['wer']}: "
    return (f"[{t['id']}] " if mit_id else "") + f"{zeit_text(t)} {wer}{t['titel']}" + (f" ({t['ort']})" if t["ort"] else "")


def beide_belegt(termine: list[dict]) -> list[dict]:
    """Zeiten zwischen 7 und 20 Uhr, in denen Jan und Lia beide einen Termin mit Uhrzeit haben (ab 30 Minuten)."""
    je = {p: [t for t in termine if t["wer"] == p and not t["ganztags"]] for p in PERSONEN}
    funde = []
    for a in je[PERSONEN[0]]:
        for b in je[PERSONEN[1]]:
            tag = max(a["beginn"], b["beginn"]).date()
            von = max(a["beginn"], b["beginn"], datetime.combine(tag, TAG_VON, ZONE))
            bis = min(a["ende"], b["ende"], datetime.combine(tag, TAG_BIS, ZONE))
            if bis - von >= MIN_UEBERSCHNEIDUNG:
                funde.append((von, bis))
    zusammen: list[list[datetime]] = []
    for von, bis in sorted(funde):
        if zusammen and von <= zusammen[-1][1]:
            zusammen[-1][1] = max(zusammen[-1][1], bis)
        else:
            zusammen.append([von, bis])
    return [{"id": f"B{nr}", "beginn": v, "ende": b, "ganztags": False} for nr, (v, b) in enumerate(zusammen, 1)]


def schulfrei(cfg: dict, von: date, bis: date) -> list[str]:
    """Ferien und Feiertage im Zeitraum (BUNDESLAND in familie/.env), als Text. Ohne Eintrag leer."""
    land = (cfg.get("BUNDESLAND") or "").strip().upper()
    if not land:
        return []
    k = schultermine.kalender(land)
    texte = [(d, f"{TAGE[d.weekday()]} {d:%d.%m.} {name}") for d, name in k.feiertage if von <= d < bis]
    texte += [(a, f"{name} {a:%d.%m.} bis {b:%d.%m.}") for a, b, name in k.ferien if a < bis and b >= von]
    return [t for _, t in sorted(texte)]


# ---------- Neue Termine: Entwurf und Eintragen ----------

def _zeitpunkt(wert, ganztags: bool, was: str) -> date | datetime:
    try:
        if ganztags:
            return date.fromisoformat(str(wert)[:10])
        t = datetime.fromisoformat(str(wert))
    except ValueError:
        raise TerminFehler(f"{was} {wert!r} ist kein Datum im Format 2027-01-15 oder 2027-01-15T14:00") from None
    return t.replace(tzinfo=ZONE) if t.tzinfo is None else t.astimezone(ZONE)


def termin_lesen(roh: dict, heute: date) -> dict:
    """Ein Termin aus Claudes JSON, geprüft und als JSON-taugliches dict für den Entwurf. Sonst TerminFehler."""
    if not isinstance(roh, dict):
        raise TerminFehler("Termin ist kein Objekt")
    titel = " ".join(str(roh.get("titel") or "").split())[:120]
    ganztags = roh.get("ganztags") is True
    beginn = _zeitpunkt(roh.get("beginn"), ganztags, f"Beginn von {titel!r}")
    ende = roh.get("ende")
    ende = _zeitpunkt(ende, ganztags, f"Ende von {titel!r}") if ende else beginn if ganztags else beginn + timedelta(hours=1)
    try:
        kalender.termin_pruefen(titel, beginn, ende, ganztags, ())
    except kalender.KalenderFehler as f:
        raise TerminFehler(f"{titel!r}: {f}") from None
    letzter = ende if ganztags else ende.date()
    if letzter < heute:
        raise TerminFehler(f"{titel!r} liegt in der Vergangenheit")
    if letzter > heute + timedelta(days=3 * 366):
        raise TerminFehler(f"{titel!r} liegt mehr als drei Jahre in der Zukunft")
    return {"titel": titel, "beginn": beginn.isoformat(), "ende": ende.isoformat(), "ganztags": ganztags,
            "ort": " ".join(str(roh.get("ort") or "").split())[:200],
            "notiz": " ".join(str(roh.get("notiz") or "").split())[:400]}


def _aus_entwurf(t: dict) -> tuple[date | datetime, date | datetime]:
    lesen = date.fromisoformat if t["ganztags"] else datetime.fromisoformat
    return lesen(t["beginn"]), lesen(t["ende"])


def entwurf_zeile(t: dict, heute: date) -> str:
    """Ein vorgeschlagener Termin für die Gruppe, mit Jahr, wenn es nicht das laufende ist."""
    b, e = _aus_entwurf(t)
    if t["ganztags"]:
        zeit = {"beginn": mitternacht(b), "ende": mitternacht(e + timedelta(days=1)), "ganztags": True}
    else:
        zeit = {"beginn": b, "ende": e, "ganztags": False}
    return f"{zeit_text(zeit, b.year != heute.year)} {t['titel']}" + (f" ({t['ort']})" if t["ort"] else "")


def vorgeschlagen(entwuerfe: list[dict], von: date, bis: date) -> list[dict]:
    """Termine aus offenen Vorschlägen, ab von bis vor bis: Ein Schließtag soll auch ohne ✓ niemanden überraschen."""
    funde = []
    for t in (t for e in entwuerfe for t in e["daten"]["termine"]):
        b, e = _aus_entwurf(t)
        if t["ganztags"]:
            b, e = mitternacht(b), mitternacht(e + timedelta(days=1))
        if b < mitternacht(bis) and e > mitternacht(von):
            funde.append({"wer": FAMILIE, "titel": f"{t['titel']} [noch nicht bestätigt]", "ort": t["ort"], "beginn": b, "ende": e,
                          "ganztags": t["ganztags"]})
    return [{**t, "id": f"V{nr}"} for nr, t in enumerate(sorted(funde, key=lambda t: t["beginn"]), 1)]


def fuer_prompt(termine: list[dict], grenze: date) -> list[dict]:
    """Bis grenze alles, danach nur der Familienkalender und Wiederholtes höchstens dreimal: Das Jahr bleibt überschaubar."""
    zahl, raus = {}, []
    for t in termine:
        if t["beginn"] >= mitternacht(grenze):
            zahl[t["titel"]] = zahl.get(t["titel"], 0) + 1
            if t["wer"] != FAMILIE or zahl[t["titel"]] > 3:
                continue
        raus.append(t)
    return raus


def schon_da(t: dict, vorhandene: list[dict]) -> bool:
    """Steht derselbe Titel am selben Tag schon im Familienkalender?"""
    tag = t["beginn"][:10]
    return any(v["wer"] == FAMILIE and v["beginn"].date().isoformat() == tag
               and v["titel"].strip().lower() == t["titel"].lower() for v in vorhandene)


def eintragen(termine: list[dict], cfg: dict, trage=kalender.eintragen) -> str:
    """Genau die freigegebenen Termine eintragen. Text für die Gruppe, TerminFehler, wenn einer nicht klappt.

    Ein zweiter Versuch schadet nicht: Die Kennung hängt an Titel und Beginn, was schon steht, bleibt stehen.
    """
    fehler = []
    for t in termine:
        b, e = _aus_entwurf(t)
        try:
            trage(t["titel"], b, e, agent="familie", ort=t["ort"], notiz=t["notiz"], ganztags=t["ganztags"],
                  erinnerungen=() if t["ganztags"] else (60,), config=cfg)
        except kalender.TerminSchonDa:
            continue
        except kalender.KalenderFehler as f:
            logger.warning("Termin nicht eingetragen: %s", f)
            fehler.append(t["titel"])
    if fehler:
        raise TerminFehler(f"{len(termine) - len(fehler)} von {len(termine)} stehen im Kalender. "
                           f"Es fehlt: {', '.join(fehler)}")
    return "Steht im Kalender." if len(termine) == 1 else f"Alle {len(termine)} Termine stehen im Kalender."
