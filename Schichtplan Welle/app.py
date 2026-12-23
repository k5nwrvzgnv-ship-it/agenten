"""Schichtplan als Web-App, nur Python-Bordmittel, hört nur auf 127.0.0.1.

Start: .venv/bin/python app.py            echte Daten in data/schichtplan.db
       .venv/bin/python app.py --demo     erfundene Daten in data/demo.db, bei jedem Start neu

Zugang ist der persönliche Link /#<zugang>. Der Teil hinter # geht nie an den Server oder in Logs, die Seite
schickt ihn als Kopfzeile X-Zugang (kein Cookie, darum auch keine fremden Formulare möglich).
"""

import argparse
import json
import logging
import os
import re
from datetime import datetime, timedelta
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import kalender
import regeln
import speicher
from plan import Fehler, Planer

HIER = Path(__file__).resolve().parent
DATEN = HIER / "data"
STATISCH = {"index.html": "text/html", "stil.css": "text/css", "app.js": "text/javascript", "inter.woff2": "font/woff2", "zeichen.svg": "image/svg+xml"}
log = logging.getLogger("schichtplan")


def _team(p, wer, a, app):
    ergebnis = p.team(wer, a["betrieb"])
    for m in ergebnis["team"]:
        m["zugang"] = speicher.zugang(app.schluessel, "app", m["id"], m.pop("link"))
    return ergebnis


def _ich(p, wer, a, app):
    person = p._eins("SELECT * FROM person WHERE id = ?", wer)
    return {"id": wer, "name": person["name"], "leitet": p.betriebe(wer), "kalender": speicher.zugang(app.schluessel, "kalender", wer, person["link"])}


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
    "schicht": lambda p, wer, a: p.aendern(wer, _zahl(a, "id"), a["neu"]),
    "schicht/umsetzen": lambda p, wer, a: p.umsetzen(wer, _zahl(a, "von"), _zahl(a, "auf")),
    "rueckgaengig": lambda p, wer, a: p.rueckgaengig(wer, a["betrieb"]),
    "veroeffentlichen": lambda p, wer, a: p.veroeffentlichen(wer, a["betrieb"], a["monat"]),
    "nachricht": lambda p, wer, a: p.nachricht_erledigt(wer, _zahl(a, "id")),
    "tausch/neu": lambda p, wer, a: p.tausch_anfragen(wer, _zahl(a, "schicht"), _zahl(a, "an")),
    "tausch": lambda p, wer, a: p.tausch_aktion(wer, _zahl(a, "id"), a["aktion"]),
    "fenster": lambda p, wer, a: p.fenster_setzen(wer, a["betrieb"], a["monat"], a["oeffnet"], a["schliesst"]),
    "person": lambda p, wer, a: p.person_speichern(wer, a["betrieb"], a),
    "person/entfernen": lambda p, wer, a: p.person_entfernen(wer, a["betrieb"], _zahl(a, "id")),
    "person/link": lambda p, wer, a: p.link_erneuern(wer, a["betrieb"], _zahl(a, "id")),
    "vorlage": lambda p, wer, a: p.vorlage_speichern(wer, a["betrieb"], a),
    "vorlage/entfernen": lambda p, wer, a: p.vorlage_loeschen(wer, a["betrieb"], _zahl(a, "id")),
}


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, adresse, pfad: Path, schluessel: bytes, jetzt):
        super().__init__(adresse, Anfrage)
        self.pfad, self.schluessel, self.jetzt = pfad, schluessel, jetzt


class Anfrage(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version, sys_version = "Schichtplan", ""
    timeout = 30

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
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(inhalt)

    def _json(self, wert, code: int = 200) -> None:
        self._antwort(code, json.dumps(wert, ensure_ascii=False).encode(), "application/json")

    def _bearbeiten(self, arbeit) -> None:
        db = None
        try:
            db = speicher.oeffne(self.server.pfad)
            arbeit(db, Planer(db, self.server.jetzt()))
        except Fehler as f:
            self._json({"fehler": str(f)}, f.code)
        except (KeyError, TypeError, ValueError, AttributeError):
            log.warning("Ungültige Anfrage an %s", self.path.partition("?")[0].partition("/kalender/")[0], exc_info=True)
            self._json({"fehler": "Anfrage ungültig"}, 400)
        except Exception:
            log.exception("Fehler bei einer Anfrage")
            self._json({"fehler": "Interner Fehler"}, 500)
        finally:
            if db is not None:
                db.close()

    def _wer(self, db) -> int:
        person = speicher.person_zu(db, self.server.schluessel, "app", self.headers.get("X-Zugang", ""))
        if person is None:
            raise Fehler("Link ungültig", 401)
        return person["id"]

    def do_GET(self) -> None:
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
        person = speicher.person_zu(db, self.server.schluessel, "kalender", zugang)
        if person is None:
            raise Fehler("Nicht gefunden", 404)
        schichten = p.meine_schichten(person["id"], p.heute - timedelta(days=60), p.heute + timedelta(days=120))
        self._antwort(200, kalender.ics(schichten).encode(), "text/calendar")

    def do_POST(self) -> None:
        laenge = self.headers.get("Content-Length", "")
        if not laenge.isdigit() or int(laenge) > 65536:
            self.close_connection = True
            return self._json({"fehler": "Anfrage zu groß"}, HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
        rohdaten = self.rfile.read(int(laenge))
        name = self.path.removeprefix("/api/")
        if name == self.path or name not in SCHREIBEN:
            return self._json({"fehler": "Nicht gefunden"}, 404)

        def arbeit(db, p):
            wer = self._wer(db)
            angaben = json.loads(rohdaten or b"{}")
            if not isinstance(angaben, dict):
                raise Fehler("Anfrage ungültig", 400)
            self._json({"ergebnis": SCHREIBEN[name](p, wer, angaben)})

        return self._bearbeiten(arbeit)


def ortszeit() -> datetime:
    return datetime.now(regeln.ZONE).replace(tzinfo=None)


def main() -> None:
    os.umask(0o077)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    argumente = argparse.ArgumentParser()
    argumente.add_argument("--demo", action="store_true")
    argumente.add_argument("--port", type=int, default=8798)
    a = argumente.parse_args()
    DATEN.mkdir(mode=0o700, exist_ok=True)
    schluessel = speicher.geheimnis(DATEN / ("demo.schluessel" if a.demo else "schluessel"))
    pfad, jetzt = DATEN / ("demo.db" if a.demo else "schichtplan.db"), ortszeit
    if a.demo:
        import demo

        start = datetime.now()
        jetzt = lambda: demo.JETZT + (datetime.now() - start)  # noqa: E731
        for name, person in demo.anlegen(pfad).items():
            print(f"{name:8} http://localhost:{a.port}/#{speicher.zugang(schluessel, 'app', person, 1)}", flush=True)
    else:
        speicher.einrichten(pfad).close()
    server = Server(("127.0.0.1", a.port), pfad, schluessel, jetzt)
    log.info("Schichtplan auf http://127.0.0.1:%s", a.port)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
