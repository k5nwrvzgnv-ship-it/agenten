"""Agent board: Brücke zwischen Jans Board (jan.meldro.de) und der Zentrale. Bauplan: uni/board-bruecke-plan.md.

Läuft dauerhaft (board.service) und hört nur auf 127.0.0.1:8799. Das Board-Plugin „Zentrale“ fragt hier ab, weil
das Board keine POST-Anfragen an Plugin-Adressen annimmt. Jede Anfrage braucht die Kopfzeile X-Zentrale-Schluessel
mit BOARD_SCHLUESSEL aus board/.env, sonst 403.
- POST /ereignis  {art, projekt, id, titel, link, text}: pruefen/frage -> Meldung an Jan mit Link
- GET  /auftraege -> [{auftrag_id, projekt, titel, text}]: Jans /board-Aufträge, die ins Board sollen
- POST /angelegt  {auftrag_id, id, link}: Aufgabe steht im Board -> Auftrag erledigt, Ergebnis mit Link an Jan
Alle 30 Sekunden (und vor jedem GET) holt der Agent neue Aufträge aus shared/auftraege/ und ordnet sie ein
(logik.einordnen). Kein Claude.
"""

import hmac
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import logik
from agentkit import auftraege, config, log, meldungen

AGENT = "board"
HIER = Path(__file__).resolve().parent
ZUSTAND = HIER / "data" / "zustand.json"
ADRESSE = ("127.0.0.1", 8799)
TAKT = 30  # Sekunden zwischen zwei Durchgängen
MAX_KOERPER = 64 * 1024
logger = log.hole_logger(HIER, AGENT)


# ---------- Zustand ----------

def zustand_laden(pfad: Path = ZUSTAND) -> dict:
    zustand = logik.leerer_zustand()
    if pfad.exists():
        zustand.update(json.loads(pfad.read_text(encoding="utf-8")))
    return zustand


def zustand_speichern(zustand: dict, pfad: Path = ZUSTAND) -> None:
    pfad.parent.mkdir(parents=True, exist_ok=True)
    tmp = pfad.with_name(f".{pfad.name}.tmp")
    tmp.write_text(json.dumps(zustand, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, pfad)


# ---------- Durchgang: Aufträge einordnen, warnen ----------

def durchgang(zustand: dict, jetzt: float | None = None, basis: Path | None = None,
              meldungs_basis: Path | None = None) -> None:
    """Neue Aufträge an board einordnen, Fehlendes vergessen, nach 10 Minuten warnen. Ändert zustand."""
    jetzt = logik.jetzt() if jetzt is None else jetzt
    offen_ids, geschlossen = set(), set()
    for a in auftraege.neue(AGENT, basis=basis):
        if a["id"] in geschlossen:  # in diesem Durchgang schon aufgegangen (Projekt gewählt)
            continue
        offen_ids.add(a["id"])
        if a["id"] in zustand["offen"]:
            continue
        ergebnis = logik.einordnen(a, zustand, jetzt)
        art = ergebnis[0]
        if art == "liefern":
            zustand["offen"][a["id"]] = ergebnis[1]
            logger.info("Auftrag %s ans Board (%s)", a["id"], ergebnis[1]["projekt"])
        elif art == "rueckfrage":
            mid = meldungen.melden(AGENT, ergebnis[1], knoepfe=[list(logik.KNOEPFE)], dienst=AGENT,
                                   basis=meldungs_basis)
            zustand["offen"][a["id"]] = logik.warte_eintrag(mid, ergebnis[2])
            zustand["rueckfragen"][mid] = a["id"]
            logger.info("Auftrag %s: Projekt fehlt, Rückfrage %s", a["id"], mid)
        elif art == "gewaehlt":
            alt_id, neu = ergebnis[1], ergebnis[2]
            # Der alte Auftrag geht in diesem auf: still schließen (zurueckgezogen meldet die Zentrale nicht)
            auftraege.abschliessen(alt_id, f"Weiter in {a['id']}", "zurueckgezogen", basis=basis)
            zustand["offen"].pop(alt_id, None)
            zustand["rueckfragen"].pop(a.get("meldung"), None)
            zustand["offen"][a["id"]] = neu
            offen_ids.discard(alt_id)
            geschlossen.add(alt_id)
            logger.info("Auftrag %s: Projekt %s gewählt, ans Board", a["id"], neu["projekt"])
        else:
            auftraege.abschliessen(a["id"], ergebnis[1], basis=basis)
            logger.info("Auftrag %s: %s", a["id"], ergebnis[1])
    # Von Jan zurückgezogene oder anderswo abgeschlossene Aufträge vergessen
    for aid in [aid for aid in zustand["offen"] if aid not in offen_ids]:
        zustand["offen"].pop(aid)
    for aid in logik.zu_warnen(zustand, jetzt):
        meldungen.melden(AGENT, logik.warn_text(zustand["offen"][aid]), basis=meldungs_basis)
        zustand["offen"][aid]["gewarnt"] = True
        logger.warning("Auftrag %s seit 10 Minuten nicht im Board angelegt", aid)
    logik.aufraeumen(zustand, jetzt)


# ---------- Anfragen vom Board ----------

def ereignis(zustand: dict, daten, jetzt: float | None = None, meldungs_basis: Path | None = None) -> dict:
    """POST /ereignis. Gibt die Antwort ans Board zurück."""
    e = logik.ereignis_pruefen(daten)
    if e is None:
        return {"ok": True, "gemeldet": False}
    if logik.ist_doppelt(zustand, e):
        logger.info("Ereignis %s zu %s doppelt, still", e["art"], e["id"])
        return {"ok": True, "gemeldet": False}
    mid = meldungen.melden(AGENT, logik.ereignis_text(e), dienst=AGENT, basis=meldungs_basis)
    zustand["meldungen"][mid] = {"projekt": e["projekt"], "id": e["id"], "titel": e["titel"], "link": e["link"],
                                 "zeit": logik.jetzt() if jetzt is None else jetzt}
    zustand["zuletzt"][e["id"]] = logik.ereignis_schluessel(e)
    logger.info("Ereignis %s zu %s gemeldet (%s)", e["art"], e["id"], mid)
    return {"ok": True, "gemeldet": True}


class NichtGefunden(Exception):
    pass


def angelegt(zustand: dict, daten, jetzt: float | None = None, basis: Path | None = None) -> dict:
    """POST /angelegt: Auftrag abschließen, das Ergebnis mit Link geht an Jan."""
    d = logik.angelegt_pruefen(daten)
    aid = d["auftrag_id"]
    if aid in zustand["angelegt"]:
        return {"ok": True, "schon": True}
    e = zustand["offen"].get(aid)
    if not e or "projekt" not in e:
        raise NichtGefunden(f"Kein offener Auftrag {aid}")
    auftraege.abschliessen(aid, logik.angelegt_text(e["titel"], d["link"]), basis=basis,
                           daten={"knoepfe": "nur_antwort"})
    zustand["offen"].pop(aid)
    zustand["angelegt"][aid] = {"projekt": e["projekt"], "id": d["id"], "titel": e["titel"], "link": d["link"],
                                "zeit": logik.jetzt() if jetzt is None else jetzt}
    logger.info("Auftrag %s im Board angelegt: %s", aid, d["id"])
    return {"ok": True}


def handler_fuer(schluessel: str, zustand: dict, speichern=zustand_speichern):
    """Handler-Klasse für http.server mit Schlüssel und Zustand."""

    class Handler(BaseHTTPRequestHandler):
        server_version = "board"

        def log_message(self, fmt, *args):  # das Plugin fragt alle 30 s, das gehört nicht ins Log
            pass

        def _antwort(self, code: int, daten) -> None:
            roh = json.dumps(daten, ensure_ascii=False).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(roh)))
            self.end_headers()
            self.wfile.write(roh)

        def _erlaubt(self) -> bool:
            gegeben = self.headers.get("X-Zentrale-Schluessel", "")
            if hmac.compare_digest(gegeben.encode(), schluessel.encode()):
                return True
            logger.warning("%s %s ohne gültigen Schlüssel", self.command, self.path)
            self._antwort(403, {"fehler": "Schlüssel fehlt oder falsch"})
            return False

        def _koerper(self):
            laenge = int(self.headers.get("Content-Length") or 0)
            if laenge > MAX_KOERPER:
                raise logik.EingabeFehler("Anfrage zu groß")
            try:
                return json.loads(self.rfile.read(laenge) or b"null")
            except (json.JSONDecodeError, UnicodeDecodeError) as f:
                raise logik.EingabeFehler(f"Kein gültiges JSON: {f}") from f

        def _ausfuehren(self, tun) -> None:
            try:
                antwort = tun()
            except logik.EingabeFehler as f:
                logger.warning("%s %s: %s", self.command, self.path, f)
                self._antwort(400, {"fehler": str(f)})
                return
            except NichtGefunden as f:
                logger.warning("%s %s: %s", self.command, self.path, f)
                self._antwort(404, {"fehler": str(f)})
                return
            except Exception as f:  # noqa: BLE001 – ins Log und als 500 ans Plugin, der Dienst läuft weiter
                logger.exception("%s %s fehlgeschlagen", self.command, self.path)
                self._antwort(500, {"fehler": type(f).__name__})
                return
            speichern(zustand)
            self._antwort(200, antwort)

        def do_GET(self):  # noqa: N802 – Name von http.server vorgegeben
            if not self._erlaubt():
                return
            if self.path != "/auftraege":
                self._antwort(404, {"fehler": "unbekannte Adresse"})
                return

            def tun():
                durchgang(zustand)  # frische Aufträge sofort mitgeben
                return logik.zu_liefern(zustand)
            self._ausfuehren(tun)

        def do_POST(self):  # noqa: N802
            if not self._erlaubt():
                return
            wege = {"/ereignis": ereignis, "/angelegt": angelegt}
            if self.path not in wege:
                self._antwort(404, {"fehler": "unbekannte Adresse"})
                return
            self._ausfuehren(lambda: wege[self.path](zustand, self._koerper()))

    return Handler


def main() -> int:
    try:
        cfg = config.lade_config(HIER, pflicht=("BOARD_SCHLUESSEL",))
    except config.ConfigFehler as f:
        logger.error("%s", f)
        return 1
    zustand = zustand_laden()
    server = HTTPServer(ADRESSE, handler_fuer(cfg["BOARD_SCHLUESSEL"], zustand))
    server.timeout = 5
    logger.info("Hört auf %s:%d", *ADRESSE)
    letzter, fehler_gemeldet = 0.0, False
    while True:
        server.handle_request()
        if logik.jetzt() - letzter < TAKT:
            continue
        letzter = logik.jetzt()
        try:
            durchgang(zustand)
            zustand_speichern(zustand)
        except Exception as f:  # noqa: BLE001 – Dienst läuft weiter, Jan erfährt es einmal je Start
            logger.exception("Durchgang fehlgeschlagen")
            if not fehler_gemeldet:
                fehler_gemeldet = True
                try:
                    meldungen.melden(AGENT, f"Fehler im Board-Agenten: {type(f).__name__}: {f}. Details im Log.")
                except Exception:  # noqa: BLE001
                    logger.exception("Meldung über den Fehler ging nicht")


if __name__ == "__main__":
    sys.exit(main())
