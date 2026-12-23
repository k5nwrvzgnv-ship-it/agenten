"""Kalender-Abo je Person nach RFC 5545, nur lesend."""

from datetime import date, datetime

import regeln


def _text(wert: str) -> str:
    for zeichen, ersatz in (("\\", "\\\\"), (";", "\\;"), (",", "\\,"), ("\r", ""), ("\n", "\\n")):
        wert = wert.replace(zeichen, ersatz)
    return wert


def _falten(zeile: str) -> str:
    """Höchstens 75 Bytes je Zeile, nie mitten in einem Zeichen getrennt."""
    teile, rest = [], ""
    for zeichen in zeile:
        if len((rest + zeichen).encode()) > (75 if not teile else 74):
            teile.append(rest)
            rest = ""
        rest += zeichen
    return "\r\n ".join([*teile, rest])


def _utc(tag: str, minute: int) -> str:
    return f"{regeln.zeitpunkt(date.fromisoformat(tag), minute):%Y%m%dT%H%M%SZ}"


def ics(schichten: list[dict]) -> str:
    zeilen = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Schichtplan//DE", "CALSCALE:GREGORIAN", "METHOD:PUBLISH", "X-WR-CALNAME:Schichten",
              "REFRESH-INTERVAL;VALUE=DURATION:PT1H", "X-PUBLISHED-TTL:PT1H"]
    for s in schichten:
        stand = datetime.fromisoformat(s["am"]).replace(tzinfo=regeln.ZONE).astimezone(regeln.UTC)
        zeilen += ["BEGIN:VEVENT", f"UID:schicht-{s['id']}@schichtplan", f"DTSTAMP:{stand:%Y%m%dT%H%M%SZ}", f"SEQUENCE:{s['folge']}",
                   f"DTSTART:{_utc(s['tag'], s['von'])}", f"DTEND:{_utc(s['tag'], s['bis'])}",
                   f"SUMMARY:{_text(s['name'])}", f"LOCATION:{_text(s['betrieb'])}", "END:VEVENT"]
    return "\r\n".join(_falten(z) for z in [*zeilen, "END:VCALENDAR"]) + "\r\n"
