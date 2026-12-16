#!/usr/bin/env python3
"""RL/JB abhaken – startet die Maske im Browser (nur auf diesem Rechner, ohne Internet).

Start: Doppelklick auf "RL-JB abhaken.command" oder  python3 app.py
"""

import json
import shutil
import subprocess
import sys
import threading
import time
import webbrowser
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

try:
    import anonym
    import kern
except ImportError as fehler:
    sys.exit(f"{fehler}\nEinmalig installieren mit:  pip3 install openpyxl")

HIER = Path(__file__).resolve().parent
EINSTELLUNGEN = Path.home() / ".rl_jb_abhaken.json"

zustand = {"exporte": [], "sicherung": None, "ping": time.time()}


def einstellungen():
    try:
        return json.loads(EINSTELLUNGEN.read_text())
    except (OSError, ValueError):
        return {}


def einstellung_speichern(**werte):
    e = einstellungen()
    e.update(werte)
    EINSTELLUNGEN.write_text(json.dumps(e, ensure_ascii=False, indent=1))


def liste_laden():
    pfad = einstellungen().get("liste")
    if not pfad or not Path(pfad).exists():
        return None
    return kern.Mandantenliste(Path(pfad))


def datei_waehlen():
    """Öffnet den Finder-Dialog (macOS) und gibt den Pfad zurück."""
    skript = ('POSIX path of (choose file with prompt "Mandantenliste" '
              'of type {"xlsx", "xlsm", "org.openxmlformats.spreadsheetml.sheet"})')
    try:
        r = subprocess.run(["osascript", "-e", skript], capture_output=True, text=True, timeout=600)
    except FileNotFoundError:
        return None
    return r.stdout.strip() or ""


class Antwort(Exception):
    def __init__(self, status, text):
        self.status, self.text = status, text


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def senden(self, status, daten, typ="application/json"):
        roh = daten if isinstance(daten, bytes) else json.dumps(daten, ensure_ascii=False, default=str).encode()
        self.send_response(status)
        self.send_header("Content-Type", typ + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(roh)

    def koerper(self):
        return self.rfile.read(int(self.headers.get("Content-Length") or 0))

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self.senden(200, (HIER / "maske.html").read_bytes(), "text/html")
        else:
            self.senden(404, {"fehler": "nicht gefunden"})

    def do_POST(self):
        url = urlparse(self.path)
        try:
            weg = getattr(self, "api_" + url.path.strip("/").replace("api/", ""), None)
            if not weg:
                raise Antwort(404, "unbekannt")
            self.senden(200, weg(url))
        except Antwort as a:
            self.senden(a.status, {"fehler": a.text})
        except Exception as e:  # Fehler lesbar an die Maske geben
            self.senden(400, {"fehler": str(e)})

    # ----------------------------------------------------------------- API
    def api_ping(self, url):
        zustand["ping"] = time.time()
        return {}

    def api_stand(self, url):
        e = einstellungen()
        p = e.get("liste")
        ok = bool(p and Path(p).exists())
        return {"liste": {"pfad": p, "name": Path(p).name, "offen": kern.excel_offen(Path(p))} if ok else None,
                "jahr": date.today().year,
                "sicherung": bool(zustand["sicherung"]),
                "regeln": e.get("regeln"), "zuordnung": e.get("zuordnung") or {}, "spalten": e.get("spalten") or {}}

    def api_liste(self, url):
        daten = json.loads(self.koerper() or b"{}")
        pfad = daten.get("pfad") or datei_waehlen()
        if pfad is None:
            raise Antwort(501, "Dateiauswahl nicht verfügbar")
        if not pfad:
            return self.api_stand(url)  # im Finder abgebrochen
        pfad = str(Path(pfad.strip().strip('"').strip("'")).expanduser())
        kern.Mandantenliste(Path(pfad))  # prüft den Aufbau
        einstellung_speichern(liste=pfad)
        return self.api_stand(url)

    def api_export(self, url):
        """Ein Export (z. B. TC). Mit ?dazu=1 kommt er zu den schon geladenen (z. B. CC), sonst ersetzt er sie."""
        q = parse_qs(url.query)
        name = unquote(q.get("name", ["export.csv"])[0])
        export = kern.Export(self.koerper(), name)
        if q.get("dazu", ["0"])[0] != "1":
            zustand["exporte"] = []
        zustand["exporte"] = [e for e in zustand["exporte"] if e.dateiname != name] + [export]
        return {"namen": [e.dateiname for e in zustand["exporte"]]}

    def abgleich(self, daten):
        if not zustand["exporte"]:
            raise Antwort(409, "Noch kein Export geladen.")
        liste = liste_laden()
        if not liste:
            raise Antwort(409, "Keine Mandantenliste gewählt.")
        # Regeln, Blattzuordnung und Spalten gelten auch beim nächsten Start (in ~/.rl_jb_abhaken.json)
        merken = {k: daten[k] for k in ("regeln", "zuordnung", "spalten") if daten.get(k) is not None}
        if merken:
            einstellung_speichern(**merken)
        e = einstellungen()
        return liste, kern.abgleichen(zustand["exporte"], liste, int(daten.get("jahr") or date.today().year),
                                      e.get("regeln"), e.get("zuordnung"), e.get("spalten"), daten.get("aufnehmen"))

    def api_analyse(self, url):
        liste, ergebnis = self.abgleich(json.loads(self.koerper() or b"{}"))
        ergebnis["exporte"] = [e.dateiname for e in zustand["exporte"]]
        ergebnis["liste_offen"] = kern.excel_offen(liste.pfad)
        return ergebnis

    def api_abhaken(self, url):
        daten = json.loads(self.koerper() or b"{}")
        liste, ergebnis = self.abgleich(daten)
        anzahl, sicherung = kern.eintragen(liste, ergebnis, [tuple(a) for a in daten.get("ausgelassen", [])])
        if sicherung:
            zustand["sicherung"] = (str(sicherung), str(liste.pfad))
        return {"anzahl": anzahl}

    def api_rueckgaengig(self, url):
        if not zustand["sicherung"]:
            raise Antwort(409, "Nichts rückgängig zu machen.")
        sicherung, ziel = zustand["sicherung"]
        if kern.excel_offen(Path(ziel)):
            raise Antwort(409, "Die Mandantenliste ist in Excel geöffnet. Bitte dort schließen.")
        shutil.copy2(sicherung, ziel)
        zustand["sicherung"] = None
        return {}

    def api_sicherungen(self, url):
        p = einstellungen().get("liste")
        if not p:
            raise Antwort(409, "Keine Mandantenliste gewählt.")
        ordner = Path(p).parent / "Sicherungen"
        ordner.mkdir(exist_ok=True)
        subprocess.run(["open", str(ordner)], check=False)
        return {}


    def api_anonym(self, url):
        """Anonymisierte Kopien von Liste und Exporten in den Ordner „Anonym“ neben der Liste, dann im Finder zeigen."""
        p = einstellungen().get("liste")
        if not p or not zustand["exporte"]:
            raise Antwort(409, "Erst Mandantenliste und Export laden.")
        ordner = Path(p).parent / "Anonym"
        pfade = anonym.speichern(zustand["exporte"], Path(p), ordner)
        subprocess.run(["open", str(ordner)], check=False)
        return {"dateien": [x.name for x in pfade]}


def waechter(server):
    """Beendet das Programm, wenn das Browserfenster eine Minute lang zu ist."""
    while True:
        time.sleep(15)
        if time.time() - zustand["ping"] > 60:
            server.shutdown()
            return


def main():
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    adresse = f"http://127.0.0.1:{server.server_address[1]}/"
    print(f"RL/JB abhaken läuft: {adresse}\nBeendet sich selbst, sobald das Browserfenster zu ist.")
    threading.Thread(target=waechter, args=(server,), daemon=True).start()
    if "--kein-browser" not in sys.argv:
        webbrowser.open(adresse)
    server.serve_forever()


if __name__ == "__main__":
    main()
