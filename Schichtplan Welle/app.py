"""Schichtplan als Web-App, nur Python-Bordmittel, hört nur auf 127.0.0.1.

Start: .venv/bin/python app.py            echte Daten in data/schichtplan.db
       .venv/bin/python app.py --demo     erfundene Daten in data/demo.db, bei jedem Start neu

       .venv/bin/python app.py --einladen NAME    Link für die erste Leitung, oder wenn eine Leitung nicht mehr hineinkommt

Hinein kommt man über einen einmaligen Einladungslink /#e=<code>, danach mit Passkey oder Passwort (anmeldung.py).
Der Teil hinter # geht nie an den Server oder in Logs. Die Sitzung liegt in einem Cookie, das Skripte nicht lesen können.
Schreiben darf nur die eigene Seite (Origin), sonst könnte eine andere Seite unter meldro.de im Namen der Person handeln.
"""

import argparse
import base64
import hashlib
import hmac
import json
import logging
import os
import re
import sqlite3
import sys
import threading
from datetime import datetime, timedelta
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import kalender
import regeln
import speicher
from anmeldung import SITZUNG_S, Tuer, Wache, passwort_hash, stand
from plan import Fehler, Planer

HIER = Path(__file__).resolve().parent
DATEN = HIER / "data"
STATISCH = {"index.html": "text/html", "stil.css": "text/css", "app.js": "text/javascript", "inter.woff2": "font/woff2", "zeichen.svg": "image/svg+xml"}
ADRESSE = "https://schicht.jan.meldro.de"  # Passkeys hängen daran: Zieht die Seite um, braucht jede Person einen neuen
KEKS = "__Host-sitzung"
log = logging.getLogger("schichtplan")


def _team(p, wer, a, app):
    ergebnis = p.team(wer, a["betrieb"])
    zugang = stand(p.db, int(app.wache.uhr()))
    for m in ergebnis["team"]:
        m |= {"zugang": zugang.get(m["id"], ""), "einladbar": p.einladbar(wer, m["id"]), "ich": m["id"] == wer}
    return ergebnis


def _ich(p, wer, a, app):
    person = p._eins("SELECT * FROM person WHERE id = ?", wer)
    return {"id": wer, "name": person["name"], "leitet": p.betriebe(wer), "kalender": speicher.kalender_link(app.schluessel, wer, person["link"]),
            "vertrag": p._eins("SELECT 1 FROM vertrag WHERE person = ? AND aktiv = 1", wer) is not None}


def _zahl(a, name):
    try:
        return int(a[name])
    except (KeyError, TypeError, ValueError):
        raise Fehler(f"{name} fehlt", 400) from None


LESEN = {
    "ich": _ich,
    "mein": lambda p, wer, a, app: p.mein(wer, _zahl(a, "person") if "person" in a else wer, a.get("monat")),
    "woche": lambda p, wer, a, app: p.woche(wer, a["betrieb"], a["montag"]),
    "monat": lambda p, wer, a, app: p.monat(wer, a["betrieb"], a["monat"]),
    "kandidaten": lambda p, wer, a, app: p.kandidaten(wer, _zahl(a, "schicht")),
    "kollegen": lambda p, wer, a, app: p.kollegen(wer, _zahl(a, "schicht")),
    "team": _team,
    "vorlagen": lambda p, wer, a, app: p.vorlagen(wer, a["betrieb"]),
    "export": lambda p, wer, a, app: {"csv": p.export(wer, a["betrieb"], a["monat"])},
}
SCHREIBEN = {
    "gesehen": lambda p, wer, a: p.gesehen(wer),
    "verfuegbar": lambda p, wer, a: p.verfuegbar_setzen(wer, a.get("person", wer), a["eintraege"]),
    "schicht/neu": lambda p, wer, a: p.anlegen(wer, a["betrieb"], a["tag"], a["name"], a["von"], a["bis"], a.get("pause")),
    "schicht": lambda p, wer, a: p.aendern(wer, _zahl(a, "id"), a["neu"], a.get("war")),
    "schicht/umsetzen": lambda p, wer, a: p.umsetzen(wer, _zahl(a, "von"), _zahl(a, "auf"), a.get("war")),
    "rueckgaengig": lambda p, wer, a: p.rueckgaengig(wer, a["betrieb"]),
    "veroeffentlichen": lambda p, wer, a: p.veroeffentlichen(wer, a["betrieb"], a["monat"]),
    "nachricht": lambda p, wer, a: p.nachricht_erledigt(wer, _zahl(a, "id")),
    "tausch/neu": lambda p, wer, a: p.tausch_anfragen(wer, _zahl(a, "schicht"), _zahl(a, "an"), _zahl(a, "gegen") if a.get("gegen") is not None else None),
    "tausch": lambda p, wer, a: p.tausch_aktion(wer, _zahl(a, "id"), a["aktion"]),
    "fenster": lambda p, wer, a: p.fenster_setzen(wer, a["betrieb"], a["monat"], a["oeffnet"], a["schliesst"]),
    "person": lambda p, wer, a: p.person_speichern(wer, a["betrieb"], a),
    "person/entfernen": lambda p, wer, a: p.person_entfernen(wer, a["betrieb"], _zahl(a, "id")),
    "person/leitung": lambda p, wer, a: p.leitung_setzen(wer, a["betrieb"], _zahl(a, "id"), a["an"] is True),
    "person/nurleitung": lambda p, wer, a: p.leitung_ohne_vertrag(wer, a["betrieb"], a["name"], _zahl(a, "id") if a.get("id") is not None else None),
    "vorlage": lambda p, wer, a: p.vorlage_speichern(wer, a["betrieb"], a),
    "vorlage/entfernen": lambda p, wer, a: p.vorlage_loeschen(wer, a["betrieb"], _zahl(a, "id")),
}

# Ohne Anmeldung erreichbar
TUER = {
    "anmelden/frage": lambda t, a: t.frage_anmelden(),
    "anmelden/passkey": lambda t, a: t.mit_passkey(a),
    "anmelden/passwort": lambda t, a: t.mit_passwort(a),
    "einladung": lambda t, a: t.einladung(a),
    "einladung/passkey": lambda t, a: t.einladung_passkey(a),
    "einladung/passwort": lambda t, a: t.einladung_passwort(a),
}


def _einladen(t, p, wer, sitzung, a):
    p.einladen(wer, a["betrieb"], _zahl(a, "id"))
    return t.einladen(_zahl(a, "id"))


# Der eigene Zugang, angemeldet
KONTO = {
    "konto": lambda t, p, wer, sitzung, a: t.konto(wer, sitzung),
    "konto/passkey": lambda t, p, wer, sitzung, a: t.konto_passkey(wer, sitzung, a),
    "konto/passwort": lambda t, p, wer, sitzung, a: t.konto_passwort(wer, sitzung, a),
    "abmelden": lambda t, p, wer, sitzung, a: t.abmelden(sitzung),
    "person/einladen": _einladen,
}


class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 64

    def __init__(self, stelle, pfad: Path, schluessel: bytes, jetzt, adresse: str):
        super().__init__(stelle, Anfrage)
        self.pfad, self.schluessel, self.jetzt, self.adresse, self.wache = pfad, schluessel, jetzt, adresse, Wache()

    def handle_error(self, request, client_address) -> None:
        if not isinstance(sys.exc_info()[1], ConnectionError | TimeoutError):
            log.exception("Fehler in einer Verbindung")


class Anfrage(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version, sys_version = "Schichtplan", ""
    timeout = 30
    keks: str | None = None

    def log_message(self, *_):
        """Keine Zugriffslogs: Im Kalender-Pfad steht ein Zugang."""

    def _antwort(self, code: int, inhalt: bytes, art: str) -> None:
        self.send_response(code)
        for name, wert in (
            ("Content-Type", art if art.startswith("font/") else art + "; charset=utf-8"), ("Content-Length", str(len(inhalt))),
            ("Cache-Control", "max-age=86400" if art.startswith("font/") else "no-store"), ("X-Content-Type-Options", "nosniff"),
            ("Referrer-Policy", "no-referrer"),
            ("Content-Security-Policy", "default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; img-src 'self'; "
                                        "connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"),
        ):
            self.send_header(name, wert)
        if self.keks is not None:  # leer heißt abgemeldet
            self.send_header("Set-Cookie", f"{KEKS}={self.keks}; Path=/; Max-Age={SITZUNG_S if self.keks else 0}; Secure; HttpOnly; SameSite=Strict")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(inhalt)

    def _json(self, wert, code: int = 200) -> None:
        self._antwort(code, json.dumps(wert, ensure_ascii=False).encode(), "application/json")

    def _bearbeiten(self, arbeit) -> None:
        db, self.keks = None, None
        try:
            db = speicher.oeffne(self.server.pfad)
            arbeit(db, Planer(db, self.server.jetzt()))
        except Fehler as f:
            self._json({"fehler": str(f)}, f.code)
        except ConnectionError:  # Seite geschlossen, bevor die Antwort da war
            self.close_connection = True
        except (KeyError, TypeError, ValueError, AttributeError, OverflowError, RecursionError, sqlite3.ProgrammingError):
            log.warning("Ungültige Anfrage an %s", self.path.partition("?")[0].partition("/kalender/")[0], exc_info=True)
            self._json({"fehler": "Anfrage ungültig"}, 400)
        except Exception:
            log.exception("Fehler bei einer Anfrage")
            self._json({"fehler": "Interner Fehler"}, 500)
        finally:
            if db is not None:
                db.close()

    def _tuer(self, db) -> Tuer:
        # Caddy trägt die Adresse des Geräts als letzte ein, was davor steht, kann jeder erfinden
        ip = self.headers.get("X-Forwarded-For", "").split(",")[-1].strip() or self.client_address[0]
        ip = ":".join(ip.split(":")[:4]) if ":" in ip else ip  # IPv6: ein Anschluss hat viele Adressen
        return Tuer(db, self.server.adresse, self.server.schluessel, self.server.wache, ip)

    def _sitzung(self) -> str:
        treffer = re.search(rf"(?:^|;\s*){KEKS}=([\w-]{{20,80}})(?:;|$)", self.headers.get("Cookie", ""))
        return treffer[1] if treffer else ""

    def _wer(self, db) -> int:
        tuer = self._tuer(db)
        wer = tuer.wer(self._sitzung())
        self.keks = tuer.keks
        return wer

    def do_GET(self) -> None:
        self.keks = None
        ziel = urlsplit(self.path)
        name = ziel.path.lstrip("/") or "index.html"
        if name in STATISCH:
            return self._antwort(200, (HIER / "statisch" / name).read_bytes(), STATISCH[name])
        if treffer := re.fullmatch(r"kalender/([\w-]{5,60})\.ics", name):
            return self._bearbeiten(lambda db, p: self._kalender(db, p, treffer[1]))
        if name.startswith("api/") and name[4:] in LESEN:
            angaben = {k: v[-1] for k, v in parse_qs(ziel.query).items()}
            return self._bearbeiten(lambda db, p: self._json(LESEN[name[4:]](p, self._wer(db), angaben, self.server)))
        return self._json({"fehler": "Nicht gefunden"}, 404)

    do_HEAD = do_GET

    def _kalender(self, db, p: Planer, zugang: str) -> None:
        person = speicher.person_zum_kalender(db, self.server.schluessel, zugang)
        if person is None:
            raise Fehler("Nicht gefunden", 404)
        schichten = p.meine_schichten(person["id"], p.heute - timedelta(days=60), p.heute + timedelta(days=120))
        self._antwort(200, kalender.ics(schichten).encode(), "text/calendar")

    def do_POST(self) -> None:
        self.keks = None
        laenge = self.headers.get("Content-Length", "")
        if not laenge.isdigit() or int(laenge) > 65536:
            self.close_connection = True
            return self._json({"fehler": "Anfrage zu groß"}, HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
        rohdaten = self.rfile.read(int(laenge))
        name = self.path.removeprefix("/api/")
        if name == self.path or not any(name in art for art in (SCHREIBEN, KONTO, TUER)):
            return self._json({"fehler": "Nicht gefunden"}, 404)
        if self.headers.get("Origin") != self.server.adresse:
            return self._json({"fehler": "Fremde Seite"}, 403)

        def arbeit(db, p):
            wer = None if name in TUER else self._wer(db)
            angaben = json.loads(rohdaten or b"{}")
            if not isinstance(angaben, dict):
                raise Fehler("Anfrage ungültig", 400)
            if name in SCHREIBEN:
                return self._json({"ergebnis": SCHREIBEN[name](p, wer, angaben)})
            tuer = self._tuer(db)
            ergebnis = TUER[name](tuer, angaben) if name in TUER else KONTO[name](tuer, p, wer, self._sitzung(), angaben)
            if tuer.keks is not None:
                self.keks = tuer.keks
                if name in TUER:  # neu angemeldet: Die Sitzung davor auf diesem Gerät ist damit vorbei
                    tuer.beenden(self._sitzung())
            return self._json({"ergebnis": ergebnis})

        return self._bearbeiten(arbeit)


def ortszeit() -> datetime:
    return datetime.now(regeln.ZONE).replace(tzinfo=None)


def erste_leitung(db, name: str) -> int:
    """Eine Leitung mit diesem Namen, in einer leeren Datenbank die erste, dann gleich für beide Betriebe."""
    vorhanden = db.execute("SELECT p.id, p.name FROM person p WHERE p.aktiv = 1 AND p.id IN (SELECT person FROM leitung)").fetchall()
    if treffer := [z["id"] for z in vorhanden if z["name"].casefold() == name.strip().casefold()]:
        return treffer[0]
    if vorhanden:
        raise Fehler(f"{name} leitet nichts. Es leiten: {', '.join(z['name'] for z in vorhanden)}", 404)
    if not name.strip():
        raise Fehler("Name fehlt", 400)
    with speicher.schreiben(db):
        db.executemany("INSERT OR IGNORE INTO betrieb VALUES (?,?,?)", [("cafe", "Café", 1), ("halle", "Halle", 0)])
        person = db.execute("INSERT INTO person (name) VALUES (?)", (name.strip(),)).lastrowid
        db.executemany("INSERT INTO leitung VALUES (?,?)", [(person, "cafe"), (person, "halle")])
    return person


def taeglich_sichern(pfad: Path, halt: threading.Event) -> None:
    """Jede Stunde nachsehen, ob es die Sicherung von heute schon gibt. Klappt sie nicht, bekommt Jan einmal am Tag eine Meldung."""
    gemeldet = ""
    while True:
        tag = ortszeit().date().isoformat()
        try:
            if speicher.sichern(pfad, tag):
                log.info("Sicherung %s angelegt", tag)
        except Exception as e:
            log.exception("Sicherung fehlgeschlagen")
            if gemeldet != tag:
                gemeldet = tag
                try:
                    sys.path.insert(0, str(HIER.parent / "shared"))
                    from agentkit import meldungen

                    meldungen.melden("schichtplan", f"Die tägliche Sicherung des Schichtplans ist fehlgeschlagen: {type(e).__name__}")
                except Exception:
                    log.exception("Meldung an Jan nicht möglich")
        if halt.wait(3600):
            return


def main() -> None:
    os.umask(0o077)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    argumente = argparse.ArgumentParser()
    argumente.add_argument("--demo", action="store_true")
    argumente.add_argument("--port", type=int, default=8798)
    argumente.add_argument("--adresse", help="wie der Browser die Seite aufruft, ohne Schrägstrich am Ende")
    argumente.add_argument("--einladen", metavar="NAME")
    a = argumente.parse_args()
    adresse = a.adresse or (f"http://localhost:{a.port}" if a.demo else ADRESSE)
    DATEN.mkdir(mode=0o700, exist_ok=True)
    schluessel = speicher.geheimnis(DATEN / ("demo.schluessel" if a.demo else "schluessel"))
    pfad, jetzt = DATEN / ("demo.db" if a.demo else "schichtplan.db"), ortszeit
    if a.einladen is not None:
        db = speicher.einrichten(pfad)
        try:
            code = Tuer(db, adresse, schluessel, Wache()).einladen(erste_leitung(db, a.einladen))["code"]
        except Fehler as f:
            sys.exit(str(f))
        finally:
            db.close()
        print(f"{adresse}/#e={code}")
        return
    if a.demo:
        import demo

        start = datetime.now()
        jetzt = lambda: demo.JETZT + (datetime.now() - start)  # noqa: E731
        passwort = "demo-" + base64.b32encode(hmac.new(schluessel, b"demo", hashlib.sha256).digest()).decode()[:8].lower()
        namen = [name.casefold() for name in demo.anlegen(pfad, passwort_hash(passwort)) if name not in demo.OHNE_ZUGANG]
        print(f"{adresse}\nNutzername {', '.join(namen)}\nPasswort {passwort}", flush=True)
    else:
        speicher.einrichten(pfad).close()
        threading.Thread(target=taeglich_sichern, args=(pfad, threading.Event()), daemon=True).start()
    server = Server(("127.0.0.1", a.port), pfad, schluessel, jetzt, adresse)
    log.info("Schichtplan auf http://127.0.0.1:%s, erreichbar als %s", a.port, adresse)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
