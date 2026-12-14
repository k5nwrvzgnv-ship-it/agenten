"""Reine Logik des Agenten board (ohne Netz, ohne Dateien): Projekt erkennen, Aufträge einordnen, Ereignisse prüfen.

Der Zustand ist ein dict (agent.py speichert ihn als data/zustand.json):
- offen:      {auftrag_id: {projekt, titel, text, erstellt, gewarnt}} oder {wartet: meldung_id, text} (Rückfrage)
- rueckfragen: {meldung_id: auftrag_id}   Projekt-Rückfrage mit fünf Knöpfen
- meldungen:  {meldung_id: {projekt, id, titel, link, zeit}}   Board-Meldungen, auf die Jan antworten kann
- angelegt:   {auftrag_id: {projekt, id, titel, link, zeit}}   im Board angelegte Aufgaben (Antwort aufs Ergebnis)
- zuletzt:    {board_id: schluessel}   letztes gemeldetes Ereignis je Aufgabe (doppelte bleiben still)
"""

import re
import time

PROJEKTE = {"uni": "uni", "lia": "lia", "geschaeft": "geschaeft", "geschäft": "geschaeft",
            "kreta": "kreta-haus", "kreta-haus": "kreta-haus", "server": "server"}
# Beschriftung der Knöpfe bei der Rückfrage -> Projekt
KNOEPFE = {"Uni": "uni", "Lia": "lia", "Geschäft": "geschaeft", "Kreta-Haus": "kreta-haus", "Server": "server"}
ANZEIGE = {p: k for k, p in KNOEPFE.items()}
MAX_TITEL = 80
MAX_FRAGE = 800
MAX_FELD = 300
WARNEN_NACH = 10 * 60  # Sekunden ohne Anlegen im Board bis zur Meldung
AUFHEBEN = 30 * 24 * 3600  # so lange bleiben Meldungen und angelegte Aufgaben beantwortbar
ARTEN = ("pruefen", "frage")  # alles andere (gemerged, gestartet) bleibt still


class EingabeFehler(ValueError):
    """Ungültige Daten vom Board (Antwort 400)."""


def leerer_zustand() -> dict:
    return {"offen": {}, "rueckfragen": {}, "meldungen": {}, "angelegt": {}, "zuletzt": {}}


def projekt_name(wort: str) -> str | None:
    """Projekt zu einem Wort (Groß/Klein egal, Satzzeichen am Ende egal), sonst None."""
    return PROJEKTE.get(wort.strip().strip(":,.;!?").lower())


def projekt_aus(text: str) -> tuple[str | None, str]:
    """Projekt aus dem ersten Wort und der Rest des Texts. Ohne Treffer: (None, ganzer Text)."""
    teile = text.strip().split(maxsplit=1)
    if teile and (projekt := projekt_name(teile[0])):
        return projekt, teile[1].strip() if len(teile) > 1 else ""
    return None, text.strip()


def titel_aus(text: str) -> str:
    """Erster Satz (bis . ! ? oder Zeilenende), höchstens MAX_TITEL Zeichen."""
    zeile = text.strip().splitlines()[0].strip() if text.strip() else ""
    satz = re.split(r"(?<=[.!?])\s", zeile, maxsplit=1)[0].strip()
    return kuerzen(satz or "Ohne Titel", MAX_TITEL)


def kuerzen(text: str, laenge: int) -> str:
    text = " ".join(text.split())
    return text if len(text) <= laenge else text[:laenge - 1].rstrip() + "…"


def eintrag(projekt: str, text: str, erstellt: float, titel: str | None = None) -> dict:
    return {"projekt": projekt, "titel": titel or titel_aus(text), "text": text.strip(), "erstellt": erstellt,
            "gewarnt": False}


def rueckfrage_text(text: str) -> str:
    return f"Für welches Projekt im Board? {kuerzen(text, MAX_TITEL)}"


def einordnen(auftrag: dict, zustand: dict, jetzt: float) -> tuple:
    """Was mit einem neuen Auftrag an board geschieht. Ergebnis:
    ("liefern", eintrag)                    ans Board geben (offen)
    ("rueckfrage", meldungstext, text)      Projekt fehlt: Meldung mit Knöpfen, Auftrag wartet (warte_eintrag)
    ("gewaehlt", alter_auftrag, eintrag)    Projekt zur Rückfrage gewählt: alter Auftrag still zu, dieser liefert
    ("leer", grund)                         nichts zu tun, Auftrag mit grund abschließen
    """
    text = (auftrag.get("text") or "").strip()
    mid = auftrag.get("meldung")
    if mid and mid in zustand["rueckfragen"]:
        alt_id = zustand["rueckfragen"][mid]
        alt = zustand["offen"].get(alt_id, {})
        if "wartet" not in alt:
            return ("leer", "Das Projekt ist schon gewählt.")
        projekt = KNOEPFE.get(text) or projekt_aus(text)[0]
        if projekt is None:
            return ("leer", "Kein Projekt erkannt. Bitte einen der Knöpfe wählen.")
        return ("gewaehlt", alt_id, eintrag(projekt, alt["text"], jetzt))
    bezug = (mid and zustand["meldungen"].get(mid)) or zustand["angelegt"].get(auftrag.get("bezug") or "")
    if bezug:
        if not text:
            return ("leer", "Nachtrag ohne Text, nichts angelegt.")
        nachtrag = f"{text}\n\nBezug: {bezug['titel']} {bezug['link']}"
        return ("liefern", eintrag(bezug["projekt"], nachtrag, jetzt,
                                   kuerzen(f"Nachtrag: {bezug['titel']}", MAX_TITEL)))
    projekt, rest = projekt_aus(text)
    if not text or (projekt and not rest):
        return ("leer", "Kein Text für die Aufgabe, nichts angelegt.")
    if projekt is None:
        return ("rueckfrage", rueckfrage_text(text), text)
    return ("liefern", eintrag(projekt, rest, jetzt))


def warte_eintrag(meldung_id: str, text: str) -> dict:
    return {"wartet": meldung_id, "text": text}


def zu_liefern(zustand: dict) -> list[dict]:
    """Antwort auf GET /auftraege: offene Aufträge mit Projekt, älteste zuerst."""
    offen = [(aid, e) for aid, e in zustand["offen"].items() if "projekt" in e]
    offen.sort(key=lambda p: p[1]["erstellt"])
    return [{"auftrag_id": aid, "projekt": e["projekt"], "titel": e["titel"], "text": e["text"]} for aid, e in offen]


def zu_warnen(zustand: dict, jetzt: float) -> list[str]:
    """Aufträge, die seit WARNEN_NACH nicht im Board angelegt wurden und noch nicht gemeldet sind."""
    return [aid for aid, e in zustand["offen"].items()
            if "projekt" in e and not e["gewarnt"] and jetzt - e["erstellt"] >= WARNEN_NACH]


def warn_text(e: dict) -> str:
    return f"Board antwortet nicht: „{e['titel']}“ ist seit 10 Minuten nicht angelegt. Läuft das Plugin Zentrale?"


def _feld(daten: dict, name: str, pflicht: bool = True, laenge: int = MAX_FELD) -> str:
    wert = daten.get(name)
    if wert is None and not pflicht:
        return ""
    if isinstance(wert, int) and not isinstance(wert, bool):
        wert = str(wert)
    if not isinstance(wert, str) or (pflicht and not wert.strip()):
        raise EingabeFehler(f"Feld {name} fehlt oder ist kein Text")
    return kuerzen(wert, laenge) if name != "text" else wert.strip()[:laenge]


def link_pruefen(link: str) -> str:
    if not re.fullmatch(r"https?://\S+", link) or len(link) > MAX_FELD:
        raise EingabeFehler("Feld link ist keine http(s)-Adresse")
    return link


def ereignis_pruefen(daten) -> dict | None:
    """POST /ereignis prüfen. None: Art bleibt still. Sonst {art, projekt, id, titel, link, text}."""
    if not isinstance(daten, dict):
        raise EingabeFehler("Erwartet ein JSON-Objekt")
    art = _feld(daten, "art")
    if art not in ARTEN:
        return None
    return {"art": art, "projekt": _feld(daten, "projekt"), "id": _feld(daten, "id"),
            "titel": _feld(daten, "titel", laenge=MAX_TITEL), "link": link_pruefen(_feld(daten, "link")),
            "text": _feld(daten, "text", pflicht=False, laenge=MAX_FRAGE)}


def projekt_anzeige(projekt: str) -> str:
    return ANZEIGE.get(projekt, projekt)


def ereignis_text(e: dict) -> str:
    kopf = f"{projekt_anzeige(e['projekt'])}: {e['titel']}"
    if e["art"] == "frage" and e["text"]:
        return f"{kopf} fragt:\n{e['text']}\n{e['link']}"
    return f"{kopf} wartet auf dich.\n{e['link']}"


def ereignis_schluessel(e: dict) -> str:
    return f"{e['art']}|{e['text']}"


def ist_doppelt(zustand: dict, e: dict) -> bool:
    """Gleiches Ereignis zur selben Aufgabe wie zuletzt: still."""
    return zustand["zuletzt"].get(e["id"]) == ereignis_schluessel(e)


def angelegt_pruefen(daten) -> dict:
    """POST /angelegt prüfen: {auftrag_id, id, link}."""
    if not isinstance(daten, dict):
        raise EingabeFehler("Erwartet ein JSON-Objekt")
    return {"auftrag_id": _feld(daten, "auftrag_id"), "id": _feld(daten, "id"),
            "link": link_pruefen(_feld(daten, "link"))}


def angelegt_text(titel: str, link: str) -> str:
    return f"Angelegt: {titel}\n{link}"


def aufraeumen(zustand: dict, jetzt: float) -> None:
    """Alte beantwortbare Einträge vergessen (älter als AUFHEBEN)."""
    for name in ("meldungen", "angelegt"):
        zustand[name] = {k: v for k, v in zustand[name].items() if jetzt - v.get("zeit", jetzt) < AUFHEBEN}
    gueltig = {e["id"] for e in zustand["meldungen"].values()}
    zustand["zuletzt"] = {k: v for k, v in zustand["zuletzt"].items() if k in gueltig}
    offen = set(zustand["offen"])
    zustand["rueckfragen"] = {m: a for m, a in zustand["rueckfragen"].items() if a in offen}


def jetzt() -> float:
    return time.time()
