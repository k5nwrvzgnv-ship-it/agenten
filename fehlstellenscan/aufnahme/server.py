"""Fotobox-Aufnahme: kleiner Webserver auf dem Mac. Oberfläche im Browser (nur von diesem Rechner), das iPhone holt
sich den Auslöser per Kurzbefehl über das Netz und schickt das Foto zurück. Nur Bordmittel.

Kurzbefehl: Wiederholen { GET /h/<code>/warten ; Foto aufnehmen ; POST /h/<code>/foto }. „warten“ hält die
Verbindung mit Leerzeichen offen (gegen die Zeitgrenze von iOS) und endet erst beim Auslösen sauber. Bricht sie ab,
endet die Antwort unvollständig, der Kurzbefehl bricht ab und macht kein Foto.

iPhone-App (aufnahme/app): gleiche Wege mit Kopfzeile X-App. „warten“ antwortet dann mit einem Befehl als JSON
(foto, einmessen, ev, modus), dazu schickt die App laufend POST live (kleines JPEG, X-Zustand) und POST fehler.
Im Modus „roh“ (Jan 03.12.2026) schickt sie nach dem Foto POST roh (Bayer-RAW als DNG, gleiche X-Auftrag); das DNG
liegt neben dem Foto (logik.roh_name), im Foto-Eintrag unter „roh“, und bleibt auf dem Mac (Abgleich ohne *.dng).

Servermodus (--server, Jan 26.11.2026): läuft auf dem Server hinter Caddy (neurolign.meldro.de), nur 127.0.0.1.
Dieselben Seiten wie auf dem Mac (Jan 26.11.2026: „einfach ein Klon“), nur ohne iPhone: Auslösen meldet „nicht
verbunden“, ein Foto kommt über „Foto vom Mac“ (···) in den Abschnitt. Wer was darf, steht in zugang.py. Training rechnet
Jans Mac: der Server reicht die Trainingswege durch einen SSH-Tunnel an den Mac weiter (tunnel.py), der Mac öffnet
dafür einen zweiten, schmalen Eingang (--tunnel-port) und holt vor jedem Start die Labels vom Server (--abgleich)."""

import argparse
import gzip
import hashlib
import hmac
import json
import re
import secrets
import shutil
import socket
import subprocess
import sys
import threading
import time
import traceback
from datetime import datetime
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlsplit

if __package__:
    from . import anmeldung as an
    from . import kette as k
    from . import kisicht as ki
    from . import logik as l
    from . import modelle as mo
    from . import tunnel as t
    from . import zugang as z
else:
    import anmeldung as an
    import kette as k
    import kisicht as ki
    import logik as l
    import modelle as mo
    import tunnel as t
    import zugang as z

SEITE = Path(__file__).resolve().parent / "seite"
TYPEN = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
         ".css": "text/css; charset=utf-8", ".woff2": "font/woff2", ".jpg": "image/jpeg", ".png": "image/png",
         ".heic": "image/heic"}
FOTO_WARTEN_S = 25
MAX_FOTO = 150_000_000
MAX_LABEL = 8_000_000                            # ein Foto mit vielen Rissen lag am 02.12.2026 schon bei 0,5 MB
ERSTE_SERVER_NR = 500                            # Servermodus vergibt B501, B502, ...
MAX_HOCHLADEN = 40_000_000                       # je Foto im Servermodus, Caddy lässt 50 MB durch
ABGLEICH_S = 300                                 # Labels vom Server holen vor dem Training, höchstens
ABHOLEN_S = 3                                    # Server fragt so oft nach fertigen Vorlabeln


class Konflikt(Exception):
    """Geht gerade nicht (z. B. iPhone nicht verbunden)."""


def schreiben(pfad: Path, daten: dict) -> None:
    neu = pfad.with_suffix(".neu")
    neu.write_text(json.dumps(daten, ensure_ascii=False, indent=1), encoding="utf-8")
    neu.replace(pfad)


def etag_passt(kopf: str | None, etag: str) -> bool:
    """If-None-Match enthält den ETag (auch als W/ von Caddy nach dem Packen) oder *."""
    if not kopf:
        return False
    teile = [t.strip().removeprefix("W/") for t in kopf.split(",")]
    return "*" in teile or etag in teile


def datei_etag(pfad: Path) -> str:
    st = pfad.stat()
    return f'"{st.st_mtime_ns:x}-{st.st_size:x}"'


_GEPACKT: dict[bytes, bytes] = {}
_GEPACKT_SCHLOSS = threading.Lock()


def gepackt(daten: bytes) -> bytes:
    """gzip; kleine Dateien (Skripte, Stile) nur einmal packen, große Listen jedes Mal (ändern sich ohnehin)."""
    if len(daten) > 400_000:
        return gzip.compress(daten, 5)
    schluessel = hashlib.blake2b(daten, digest_size=16).digest()
    with _GEPACKT_SCHLOSS:
        if schluessel in _GEPACKT:
            return _GEPACKT[schluessel]
    roh = gzip.compress(daten, 9)
    with _GEPACKT_SCHLOSS:
        if len(_GEPACKT) > 200:
            _GEPACKT.clear()
        _GEPACKT[schluessel] = roh
    return roh


def befehl(*teile: str) -> str:
    try:
        return subprocess.run(teile, capture_output=True, text=True, timeout=30, check=True).stdout
    except (OSError, subprocess.SubprocessError) as e:
        print(f"Befehl {teile[0]} ging nicht: {e}", file=sys.stderr)
        return ""


def netzadresse() -> str:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as so:
        try:
            so.connect(("192.0.2.1", 9))          # schickt nichts, bestimmt nur die eigene Adresse
            return so.getsockname()[0]
        except OSError:
            return "127.0.0.1"


def freier_plan() -> dict:
    """Plan einer Seite mit hochgeladenen Fotos: keine Abschnitte, kein Zuschnitt, Maße nur in Pixeln."""
    return {"frei": True, "zuschnitt": None, "faktor": l.FAKTOR_START, "laengs_mm": None, "mitten_mm": []}


class Werk:
    def __init__(self, ordner: Path, python: Path | None = None):
        self.ordner = ordner
        ordner.mkdir(parents=True, exist_ok=True)
        self.port = 8765
        self.schloss = threading.Condition(threading.RLock())
        self.kette = k.Kette(ordner, self.lesen, self.ids)
        if python:
            self.kette.python = python            # Servermodus: Pillow und opencv aus der .venv von fehlstellenscan
        self.abgleich: Path | None = None         # Mac: Skript, das vor dem Training die Labels vom Server holt
        self.warter: object | None = None         # der eine wartende Kurzbefehl
        self.auftrag: dict | None = None
        self.hinweis = ""
        self.befehle: list[dict] = []             # an die App: einmessen, ev, modus
        self.live = b""
        self.live_zeit = -1e9
        self.raster: dict | None = None           # Raster der Mac-Seite, geht mit jeder Live-Antwort an die App
        self.zustand: dict = {}                   # was die App zuletzt über die Kamera gemeldet hat
        self.abgelegt: dict = {}                  # letztes App-Foto: Auftrag -> (Balken, Seite, Nr, Datei), fürs DNG
        self.name = befehl("scutil", "--get", "LocalHostName").strip() if sys.platform == "darwin" else ""
        datei = ordner / "einstellungen.json"
        self.einst = {"kamera_rolle_mm": 600.0, "abstand_gemessen": False, "faktor": l.FAKTOR_START,
                      "faktor_gemessen": False, "zuschnitt": None, "letzte_nr": 0, "code": secrets.token_hex(4)}
        if datei.exists():
            self.einst |= json.loads(datei.read_text(encoding="utf-8"))
        schreiben(datei, self.einst)
        datei.chmod(0o600)

    def sichern(self) -> None:
        datei = self.ordner / "einstellungen.json"
        schreiben(datei, self.einst)
        datei.chmod(0o600)

    # ---------------------------------------------------------- Balken
    def ids(self) -> list[str]:
        return sorted(p.parent.name for p in self.ordner.glob("B*/balken.json"))

    def lesen(self, kennung) -> dict:
        if not isinstance(kennung, str) or not re.fullmatch(r"B\d{3,6}", kennung):
            raise ValueError("Unbekannter Balken.")
        pfad = self.ordner / kennung / "balken.json"
        if not pfad.exists():
            raise ValueError("Unbekannter Balken.")
        return json.loads(pfad.read_text(encoding="utf-8"))

    def ablegen(self, b: dict) -> None:
        (self.ordner / b["id"]).mkdir(exist_ok=True)
        schreiben(self.ordner / b["id"] / "balken.json", b)

    def seite(self, b: dict, seite) -> dict:
        if seite not in l.SEITEN:
            raise ValueError("Unbekannte Seite.")
        return b["seiten"].setdefault(seite, {"schritt_mm": None, "plan": None, "fotos": {}})

    def plan(self, b: dict, seite: str) -> dict:
        """Steht ein Foto, gilt der eingefrorene Plan, sonst der aus den aktuellen Einstellungen."""
        s = self.seite(b, seite)
        if b.get("einzeln"):
            if seite != "1":
                raise ValueError("Einzelaufnahmen haben nur eine Seite.")
            return l.einzeln_plan(max((int(k) for k in s["fotos"]), default=-1) + 2,
                                  self.einst.get("zuschnitt_einzeln"), b.get("mm_lang"))
        p = s["plan"] if s["fotos"] else l.plan(b, seite, self.einst["kamera_rolle_mm"], self.einst["faktor"],
                                                 s["schritt_mm"], self.einst["zuschnitt"], self.einst.get("richtung", "lang"))
        if s.get("serie"):
            p = l.serie_plan(p, max((int(k) for k in s["fotos"]), default=-1) + 2)
        return p

    def serie(self, daten: dict) -> dict:
        """Seite auf Serie stellen oder zurück, nur solange sie keine Fotos hat."""
        with self.schloss:
            b = self.lesen(daten.get("balken"))
            s = self.seite(b, daten.get("seite"))
            an = daten.get("an") is True
            if an and b.get("einzeln"):
                raise ValueError("Einzelaufnahmen haben keine Serie.")
            if bool(s.get("serie")) != an:
                if s["fotos"]:
                    raise ValueError("Diese Seite hat schon Fotos, die Art bleibt.")
                s["serie"] = an
                self.ablegen(b)
            return self.mit_plan(b)

    def serie_neu(self, daten: dict) -> dict:
        """Ganze Serie einer Seite verwerfen, damit sie neu aufgenommen werden kann (Jan 27.11.2026). Alle Fotos
        gehen nach verworfen/, die Seite bleibt Serie. serie_weg merkt sich die Fotos für Rückgängig."""
        with self.schloss:
            if self.auftrag:
                raise Konflikt("Es wird gerade ausgelöst.")
            b = self.lesen(daten.get("balken"))
            s = self.seite(b, daten.get("seite"))
            if not s.get("serie"):
                raise ValueError("Diese Seite ist keine Serie.")
            if not s["fotos"]:
                raise ValueError("Diese Serie hat keine Fotos.")
            ordner = self.ordner / b["id"]
            for f in s["fotos"].values():
                self.verschieben(f, ordner, ordner / "verworfen")
            s["serie_weg"] = {"fotos": s["fotos"], "plan": s["plan"]}
            s["fotos"], s["plan"] = {}, None
            self.ablegen(b)
            return {"balken": self.mit_plan(b)}

    def serie_zurueck(self, daten: dict) -> dict:
        """Verworfene Serie zurückholen, solange die Seite noch keine neuen Fotos hat."""
        with self.schloss:
            if self.auftrag:
                raise Konflikt("Es wird gerade ausgelöst.")
            b = self.lesen(daten.get("balken"))
            s = self.seite(b, daten.get("seite"))
            alt = s.get("serie_weg")
            if not alt:
                raise ValueError("Nichts zum Zurückholen.")
            if s["fotos"]:
                raise ValueError("Die Seite hat schon neue Fotos.")
            ordner = self.ordner / b["id"]
            for f in alt["fotos"].values():
                self.verschieben(f, ordner / "verworfen", ordner)
            s["fotos"], s["plan"], s["serie"] = alt["fotos"], alt["plan"], True
            del s["serie_weg"]
            self.ablegen(b)
            return {"balken": self.mit_plan(b)}

    def mit_plan(self, b: dict) -> dict:
        for seite in l.SEITEN:
            s = self.seite(b, seite)
            if b.get("einzeln"):
                s["plan"], s["fehler"] = (self.plan(b, seite), "") if seite == "1" else (None, "")
                continue
            if s["fotos"] and (s.get("plan") or {}).get("frei"):
                s["plan"], s["fehler"] = None, "Hochgeladen, ohne Abschnitte."   # Fotobox lässt diese Seite in Ruhe
                continue
            try:
                s["plan"], s["fehler"] = self.plan(b, seite), ""
            except ValueError as e:
                s["plan"], s["fehler"] = None, str(e)
        b["pruefung"] = l.kontrollen_mittel(b.get("kontrollen", []))
        return b

    def stand(self, server: bool = False) -> dict:
        """Stand für die Seiten. Im Servermodus ohne iPhone-Adressen (das iPhone spricht nur mit dem Mac)."""
        with self.schloss:
            namen = [] if server else ([f"http://{self.name}.local:{self.port}"] if self.name else []) + [
                f"http://{netzadresse()}:{self.port}"]
            return {"einstellungen": {k: v for k, v in self.einst.items() if k != "code"}, "handy": self.handy_da(), "app": self.zustand if self.app_da() else None,
                    "hinweis": self.hinweis, "ordner": str(self.ordner),
                    "adressen": [f"{n}/h/{self.einst['code']}" for n in namen],
                    "balken": [self.mit_plan(self.lesen(i)) for i in self.ids()]}

    def lamelle_setzen(self, daten: dict) -> dict:
        """Lamellendicke (None entfernt sie) und, wenn mitgeschickt, Ausrichtung der Fugen eines Balkens merken.
        Antwort: der vorige Wert der Dicke."""
        mm = k.fu.lamelle_pruefen(daten.get("lamelle_mm"))
        winkel = k.fu.winkel_pruefen(daten.get("winkel"))
        with self.schloss:
            b = self.lesen(daten.get("balken"))
            vorher = b.get("lamelle_mm")
            if mm is None:
                b.pop("lamelle_mm", None)
            else:
                b["lamelle_mm"] = mm
            if winkel is not None:
                b["fugen_winkel"] = winkel
            self.ablegen(b)
        return {"lamelle_mm": mm, "vorher": vorher}

    def balken_speichern(self, daten: dict, von: str | None = None) -> dict:
        """Ohne alle drei Maße entstehen Einzelaufnahmen (logik.einzeln_gewuenscht), die keine Maße bekommen."""
        einzeln = l.einzeln_gewuenscht(daten)
        if daten.get("id"):
            einzeln = bool(self.lesen(daten["id"]).get("einzeln"))
        if einzeln:
            masse = {"laenge_mm": None, "breite_mm": None, "hoehe_mm": None,
                     "holzart": str(daten.get("holzart") or "").strip()[:60],
                     "name": l.name_pruefen(daten.get("name")) or l.EINZELN_NAME}
        else:
            masse = l.masse_pruefen(daten) | {"name": l.name_pruefen(daten.get("name"))}
        with self.schloss:
            if daten.get("id"):
                b = self.lesen(daten["id"])
                if self.auftrag and self.auftrag["balken"] == b["id"]:
                    raise Konflikt("Es wird gerade ausgelöst.")
                if einzeln:
                    b |= masse
                else:
                    self.masse_aendern(b, masse)
            else:
                kennung, nr = l.neue_id(self.einst["letzte_nr"], self.ids())
                self.einst["letzte_nr"] = nr
                self.sichern()
                b = {"id": kennung, "angelegt": datetime.now().isoformat(timespec="seconds"), **masse, "seiten": {}}
                if einzeln:
                    b["einzeln"] = True
                if von:
                    b["von"] = von
            self.ablegen(b)
            return self.mit_plan(b)

    def masse_aendern(self, b: dict, masse: dict) -> None:
        """Neue Maße übernehmen, ohne ein Foto zu verwerfen. Seiten mit Fotobox-Fotos behalten ihre Abschnitte, nur
        Abstand und Maßstab folgen den neuen Maßen (logik.plan_anpassen), dazu px/mm je Foto und die Prüfmessungen
        dieser Seite. Labels stehen in Anteilen des Zuschnitts und bleiben gültig, der Körper rechnet neu.
        Geht eine Seite mit den neuen Maßen nicht in die Box, bleibt alles, wie es war."""
        neu = {**b, **masse}
        plaene = {}
        for n, s in b["seiten"].items():
            p = s.get("plan")
            if s["fotos"] and p and not p.get("frei"):
                plaene[n] = l.plan_anpassen(p, neu, n, [int(i) for i in s["fotos"]])
        b |= masse
        for n, p in plaene.items():
            s, alt = b["seiten"][n], b["seiten"][n]["plan"]
            voll_alt = alt.get("voll_mm") or alt["laengs_mm"]
            s["plan"] = p
            for f in s["fotos"].values():
                if f.get("breite_px"):
                    f["px_je_mm"] = round(l.px_je_mm(max(f["breite_px"], f["hoehe_px"]), p["voll_mm"]), 2)
            for g in s.get("geloescht", {}).values():
                if g.get("plan") == alt:
                    g["plan"] = p                # Rückgängig beim Foto-Papierkorb geht weiter
            for km in b.get("kontrollen", []):
                if km["seite"] == n:
                    km["foto_mm"] = round(km["foto_mm"] * p["voll_mm"] / voll_alt, 1)
                    km["abweichung"] = round((km["foto_mm"] / km["zollstock_mm"] - 1) * 100, 2)

    def papierkorb(self) -> Path:
        return self.ordner / "papierkorb"

    def balken_weg(self, daten: dict) -> dict:
        """Balken mit allem (Fotos, Zuschnitte, Labels, Körper) nach papierkorb/<ID>/ legen, nicht löschen. Der Teil
        in teile.json bleibt stehen, so kommt er beim Zurückholen in dieselbe Gruppe. IDs werden nie neu vergeben."""
        with self.schloss:
            b = self.lesen(daten.get("balken"))
            if self.auftrag and self.auftrag["balken"] == b["id"]:
                raise Konflikt("Es wird gerade ausgelöst.")
            if self.kette.lauf and self.kette.lauf["status"] in k.LAUFEND:
                raise Konflikt("Es läuft ein Training. Danach löschen.")
            ziel = self.papierkorb() / b["id"]
            if ziel.exists():                     # alter Rest gleicher ID: beiseite, nichts überschreiben
                ziel.rename(ziel.with_name(f"{b['id']}-{datetime.now():%Y%m%d-%H%M%S}"))
            ziel.parent.mkdir(exist_ok=True)
            (self.ordner / b["id"]).rename(ziel)
            return {"weg": b["id"]}

    def balken_zurueck(self, daten: dict) -> dict:
        kennung = daten.get("balken")
        if not isinstance(kennung, str) or not re.fullmatch(r"B\d{3,6}", kennung):
            raise ValueError("Unbekannter Balken.")
        with self.schloss:
            quelle, ziel = self.papierkorb() / kennung, self.ordner / kennung
            if not (quelle / "balken.json").exists():
                raise ValueError("Diesen Balken gibt es im Papierkorb nicht.")
            if ziel.exists():
                raise ValueError(f"{kennung} gibt es schon.")
            quelle.rename(ziel)
            return self.mit_plan(self.lesen(kennung))

    def vorschub(self, daten: dict) -> dict:
        with self.schloss:
            b = self.lesen(daten.get("balken"))
            s = self.seite(b, daten.get("seite"))
            if s["fotos"]:
                raise ValueError("Diese Seite hat schon Fotos, der Vorschub bleibt.")
            s["schritt_mm"] = l.zahl(daten, "mm", 10, 2000, "Vorschub") if daten.get("mm") else None
            self.ablegen(b)
            return self.mit_plan(b)

    def einstellen(self, daten: dict) -> dict:
        """Abstand Linse bis Rolle oder (nur mit richtung) die Schieberichtung im Bild, gilt für Seiten ohne Fotos."""
        with self.schloss:
            if "richtung" in daten:
                self.einst["richtung"] = l.richtung_pruefen(daten["richtung"])
            else:
                self.einst["kamera_rolle_mm"] = l.zahl(daten, "kamera_rolle_mm", 150, 2000, "Abstand")
                self.einst["messungen"] = []      # von Hand gemessen: alte Zollstock-Messungen rechnen nicht mehr mit
                self.einst["abstand_gemessen"] = True
            self.sichern()
        return self.stand()

    def zuschneiden(self, daten: dict) -> dict:
        """Gilt für alle Seiten ohne Fotos. Die Originale bleiben ganz, der Ausschnitt steht im Plan der Seite.
        Mit bildfeld_mm [längs, quer] statt eines Rechtecks: Größe von Hand, gerechnet auf der Seite balken/seite."""
        with self.schloss:
            if daten.get("balken") and self.lesen(daten["balken"]).get("einzeln"):
                return self.einzeln_zuschneiden(daten)
            if "bildfeld_mm" in daten:
                b = self.mit_plan(self.lesen(daten.get("balken")))
                s = self.seite(b, daten.get("seite"))
                if s["fotos"] or not s["plan"] or not s["plan"].get("voll_mm"):
                    raise ValueError("Das Bildfeld lässt sich nur auf einer Seite ohne Fotos ändern.")
                werte = daten["bildfeld_mm"]
                if not isinstance(werte, list) or len(werte) != 2:
                    raise ValueError("Bildfeld nicht lesbar.")
                self.einst["zuschnitt"] = l.zuschnitt_aus_mass(self.einst["zuschnitt"], s["plan"]["voll_mm"], *werte)
            else:
                self.einst["zuschnitt"] = l.zuschnitt_pruefen(daten.get("zuschnitt"))
            self.sichern()
        return self.stand()

    def einzeln_zuschneiden(self, daten: dict) -> dict:
        """Einzelaufnahmen: mit nr den Zuschnitt dieses Fotos (nur ohne Labels, die stehen in Anteilen des
        Zuschnitts), sonst den für die nächsten Fotos. Ein neuer Zuschnitt gilt auch als nächster."""
        b = self.lesen(daten.get("balken"))
        z = l.zuschnitt_pruefen(daten.get("zuschnitt"))
        if daten.get("nr") is not None:
            foto = self.einzeln_foto(b, daten.get("nr"))
            name = Path(foto["datei"]).stem
            x = self.kette.label({"balken": b["id"], "name": name})
            if x and x.get("objekte"):
                raise ValueError("Dieses Foto ist schon gelabelt, der Zuschnitt bleibt.")
            p = foto.get("plan") or {}
            foto["plan"] = {k: v for k, v in l.einzeln_plan(1, z, p.get("voll_mm")).items() if k != "mitten_mm"}
            for n in (f"{name}.jpg", f"{name}_k.jpg"):
                (self.ordner / b["id"] / "zuschnitt" / n).unlink(missing_ok=True)
            self.ablegen(b)
        self.einst["zuschnitt_einzeln"] = z
        self.sichern()
        return self.stand()

    def rand(self, daten: dict) -> dict:
        """Oben und unten Anteile des ganzen Bildes weglassen, für alle Fotos und die nächsten (Jan 27.11.2026:
        Alustangen der Fotobox im Bild). Pläne, Labels (umgerechnet, am Rand abgeschnitten) und die nächsten
        Zuschnitte; die zugeschnittenen Bilder entstehen beim nächsten Abruf neu. Originale bleiben."""
        oben, unten = daten.get("oben"), daten.get("unten")
        if any(isinstance(w, bool) or not isinstance(w, (int, float)) for w in (oben, unten)):
            raise ValueError("Rand nicht lesbar.")
        zahl = {"seiten": 0, "fotos": 0, "labels": 0, "objekte_weg": 0}
        with self.schloss:
            for i in self.ids():
                b = self.lesen(i)
                vorher = json.dumps(b, sort_keys=True)
                for s in b["seiten"].values():
                    if s.get("plan"):
                        neu = l.plan_rand(s["plan"], oben, unten)
                        zahl["seiten"] += neu is not s["plan"]
                        s["plan"] = neu
                    for f in s["fotos"].values():
                        if f.get("plan"):
                            f["plan"] = l.plan_rand(f["plan"], oben, unten)
                if json.dumps(b, sort_keys=True) == vorher:
                    continue
                self.ablegen(b)
                for f in k.fotos(b):
                    zahl["fotos"] += 1
                    pfad = self.kette.label_pfad(f)
                    if pfad.exists():
                        alt = json.loads(pfad.read_text(encoding="utf-8"))
                        x = self.kette.label(f)
                        if x is not alt and x != alt:
                            k.schreiben(pfad, x)
                            zahl["labels"] += 1
                            zahl["objekte_weg"] += len(alt.get("objekte", [])) - len(x.get("objekte", []))
            self.einst["zuschnitt"] = l.rand_klemmen(self.einst.get("zuschnitt"), oben, unten)
            if self.einst.get("zuschnitt_einzeln"):
                self.einst["zuschnitt_einzeln"] = l.rand_klemmen(self.einst["zuschnitt_einzeln"], oben, unten)
            self.sichern()
        print(f"Rand oben {oben}, unten {unten}: {zahl}", file=sys.stderr)
        return {**self.stand(), "rand": zahl}

    def massstab(self, daten: dict) -> dict:
        with self.schloss:
            b = self.lesen(daten.get("balken"))
            if b.get("einzeln"):
                return self.einzeln_massstab(b, daten)
            self.seite(b, daten.get("seite"))
            try:
                plan = self.plan(b, daten["seite"])
            except ValueError:
                plan = None
            if not plan or plan.get("frei"):
                raise ValueError("Diese Seite hat keinen Plan, Maßstab geht hier nicht.")   # auch im Livebild
            anteil = daten.get("anteil")
            if isinstance(anteil, bool) or not isinstance(anteil, (int, float)):
                raise ValueError("Zwei Punkte im Foto anklicken.")
            strecke = l.zahl(daten, "strecke_mm", 10, 2000, "Strecke")
            faktor = l.faktor_aus_messung(anteil, strecke, plan["abstand_mm"])
            # Zwei Höhen (Jan 27.11.2026): liegt eine Messung auf anderer Höhe vor, ergeben beide zusammen auch den
            # Abstand Linse bis Rolle. Je Höhe zählt die letzte Messung.
            rolle, h, q = plan["kamera_rolle_mm"], plan["hoch_mm"], strecke / anteil
            alte = [m for m in self.einst.get("messungen", []) if abs(m["h"] - h) >= 5]
            self.einst["messungen"] = (alte + [{"h": h, "q": q}])[-4:]
            andere_hoehe = [m for m in alte if abs(m["h"] - h) >= 30]
            self.hinweis = ""
            if andere_hoehe:
                try:
                    rolle, faktor = l.abstand_aus_zwei_hoehen(andere_hoehe[-1]["h"], andere_hoehe[-1]["q"], h, q)
                    rolle = round(rolle, 1)
                    self.einst["kamera_rolle_mm"], self.einst["abstand_gemessen"] = rolle, True
                    self.hinweis = f"Aus zwei Höhen: Linse bis Rolle {rolle / 10:.1f} cm."
                except ValueError as e:
                    self.hinweis = f"{e} Maßstab nur aus dieser Messung."
            self.einst["faktor"], self.einst["faktor_gemessen"] = faktor, True
            self.sichern()
            # Fotos dieses Balkens gelten ab jetzt mit dem gemessenen Maßstab (Labeln rechnet mit dem Plan der Seite)
            for nr_seite, andere in b["seiten"].items():
                p_alt = andere.get("plan")
                if andere["fotos"] and p_alt and not p_alt.get("frei") and (
                        p_alt["faktor"] != faktor or p_alt["kamera_rolle_mm"] != rolle):
                    andere["plan"] = l.plan_anpassen({**p_alt, "faktor": faktor, "kamera_rolle_mm": rolle}, b, nr_seite,
                                                     [int(k) for k in andere["fotos"]])
                    andere["plan"]["mitten_mm"] = p_alt["mitten_mm"]     # die Lage der Abschnitte bleibt, wie fotografiert
                    for f in andere["fotos"].values():
                        if f.get("breite_px"):
                            f["px_je_mm"] = round(l.px_je_mm(max(f["breite_px"], f["hoehe_px"]),
                                                             andere["plan"].get("voll_mm") or andere["plan"]["laengs_mm"]), 2)
            self.ablegen(b)
        return self.stand()

    def einzeln_massstab(self, b: dict, daten: dict) -> dict:
        """Einzelaufnahmen: Zollstock mit echter Länge. Mit nr gilt er für dieses Foto, und immer für die nächsten
        (gleicher Aufbau, Höhe des Holzes unbekannt, darum je Foto nachmessbar). anteil = Strecke / lange Bildseite."""
        anteil = daten.get("anteil")
        if isinstance(anteil, bool) or not isinstance(anteil, (int, float)) or not 0.02 <= anteil <= 1.3:
            raise ValueError("Zollstock länger ziehen.")
        mm_lang = l.zahl(daten, "strecke_mm", 1, 2000, "Strecke") / anteil
        if not 20 <= mm_lang <= 5000:
            raise ValueError("Das Maß passt nicht zum Bild.")
        b["mm_lang"] = round(mm_lang, 2)
        if daten.get("nr") is not None:
            foto = self.einzeln_foto(b, daten.get("nr"))
            foto["plan"] = {k: v for k, v in l.einzeln_plan(1, (foto.get("plan") or {}).get("zuschnitt"),
                                                            b["mm_lang"]).items() if k != "mitten_mm"}
            self.ablegen(b)
            self.einzeln_einmessen(b, foto)
        else:
            self.ablegen(b)
        self.hinweis = ""
        return self.stand()

    def form_speichern(self, daten: dict) -> dict:
        """Handmaße der echten Form (logik.form_pruefen) an einem Balken mit Maßen; ohne Werte fällt "form" weg."""
        form = l.form_pruefen(daten)
        with self.schloss:
            b = self.lesen(daten.get("balken"))
            if b.get("einzeln"):
                raise ValueError("Einzelaufnahmen haben keine Maße.")
            if form:
                b["form"] = form
            else:
                b.pop("form", None)
            self.ablegen(b)
            return self.mit_plan(b)

    def kontrolle(self, daten: dict) -> dict:
        """Prüfmessung an einem Foto speichern (Strecke im Foto gegen Zollstock), mit weg=True die letzte zurücknehmen.
        Der Maßstab bleibt dabei, wie er ist."""
        with self.schloss:
            b = self.lesen(daten.get("balken"))
            liste = b.setdefault("kontrollen", [])
            if daten.get("weg"):
                if not liste:
                    raise ValueError("Es gibt keine Prüfmessung zum Zurücknehmen.")
                liste.pop()
            else:
                seite = daten.get("seite")
                s = self.seite(b, seite)
                nr = str(daten.get("nr"))
                if nr not in s["fotos"]:
                    raise ValueError("Zu diesem Abschnitt gibt es kein Foto.")
                p = s["plan"]
                if not p or p.get("frei"):
                    raise ValueError("Diese Seite hat keinen Maßstab.")
                k = l.kontrolle(daten.get("anteil"), p.get("voll_mm") or p["laengs_mm"],
                                l.zahl(daten, "zollstock_mm", 1, 2000, "Zollstock"))
                liste.append({"seite": seite, "foto": s["fotos"][nr]["datei"], **k,
                              "zeit": datetime.now().isoformat(timespec="seconds")})
            self.ablegen(b)
            return self.mit_plan(b)

    def abschnitt(self, kennung, seite, nr) -> tuple[dict, dict, dict]:
        b = self.lesen(kennung)
        s = self.seite(b, seite)
        p = self.plan(b, seite)
        if isinstance(nr, bool) or not isinstance(nr, int) or not 0 <= nr < len(p["mitten_mm"]):
            raise ValueError("Unbekannter Abschnitt.")
        return b, s, p

    # ---------------------------------------------------------- Fotos
    def foto_ablegen(self, kennung, seite, nr, daten: bytes, kamera: dict | None = None) -> dict:
        with self.schloss:
            b, s, p = self.abschnitt(kennung, seite, nr)
            endung = l.endung_von(daten)
            jetzt = datetime.now()
            ordner = self.ordner / kennung
            ordner.mkdir(exist_ok=True)
            zeit = jetzt.strftime("%Y%m%d-%H%M%S-%f")[:-3]
            if b.get("einzeln"):
                mitte, name = None, l.einzeln_name(kennung, nr, zeit, endung)
            else:
                mitte = p["mitten_mm"][nr]
                name = l.foto_name(kennung, seite, nr, mitte, zeit, endung)
            ziel = ordner / name
            ziel.write_bytes(daten)
            foto = {"datei": name, "vorschau": name, "zeit": jetzt.isoformat(timespec="seconds"), "mitte_mm": mitte,
                    "mb": round(len(daten) / 1e6, 1), "breite_px": None, "hoehe_px": None, "px_je_mm": None, "kamera": kamera or {}}
            if b.get("einzeln"):
                foto["plan"] = {k: v for k, v in p.items() if k != "mitten_mm"}
                self.vermessen(ziel, foto, {})
            else:
                self.vermessen(ziel, foto, p)
            alt = s["fotos"].get(str(nr))
            s["plan"] = p
            s["fotos"][str(nr)] = foto
            self.ablegen(b)
            if alt:
                self.verschieben(alt, ordner, ordner / "verworfen")
            if b.get("einzeln"):
                self.einzeln_einmessen(b, foto)
            return self.mit_plan(b)

    def einzeln_einmessen(self, b: dict, foto: dict) -> None:
        """Maßstab eines Einzelfotos fürs Labeln (einmessung.json, mm je Pixel des Zuschnitts = des Originals).
        Ohne Maßstab oder ohne Pixelmaß (nur der Mac kennt es, sips) wird eine alte Einmessung entfernt."""
        mm = (foto.get("plan") or {}).get("voll_mm")
        lang = max(foto.get("breite_px") or 0, foto.get("hoehe_px") or 0)
        self.kette.foto_massstab({"name": Path(foto["datei"]).stem, "mm_je_px": mm / lang if mm and lang else None})

    def einzeln_foto(self, b: dict, nr) -> dict:
        s = self.seite(b, "1")
        if isinstance(nr, bool) or not isinstance(nr, int) or str(nr) not in s["fotos"]:
            raise ValueError("Zu dieser Nummer gibt es kein Foto.")
        return s["fotos"][str(nr)]

    def verschieben(self, foto: dict, von: Path, nach: Path) -> None:
        nach.mkdir(exist_ok=True)
        for n in {foto["datei"], foto["vorschau"], foto.get("roh") or foto["datei"]}:
            if (von / n).exists():
                shutil.move(von / n, nach / n)

    def loeschen(self, daten: dict) -> dict:
        """Foto nach verworfen/ legen. Der Eintrag bleibt für Rückgängig in geloescht."""
        with self.schloss:
            if self.auftrag:
                raise Konflikt("Es wird gerade ausgelöst.")
            b = self.frei_weg(daten, "mac") if self.ist_frei(daten) else self.fotobox_weg(daten, "mac")
            return {"balken": self.mit_plan(b)}

    def fotobox_weg(self, daten: dict, von: str) -> dict:
        """Fotobox-Foto nach verworfen/ legen, mit dem Plan der Seite für Rückgängig. Seit Jan 28.11.2026 auch im
        Browser auf dem Server (z. B. Fotos, die nur schwarzen Hintergrund zeigen)."""
        b, s, p = self.abschnitt(daten.get("balken"), daten.get("seite"), daten.get("nr"))
        foto = s["fotos"].pop(str(daten["nr"]), None)
        if foto is None:
            raise ValueError("Hier gibt es kein Foto.")
        s.setdefault("geloescht", {})[str(daten["nr"])] = {"foto": foto, "plan": p, "von": von,
                                                          "zeit": datetime.now().isoformat(timespec="seconds")}
        ordner = self.ordner / b["id"]
        self.verschieben(foto, ordner, ordner / "verworfen")
        self.ablegen(b)
        return b

    def zurueckholen(self, daten: dict) -> dict:
        with self.schloss:
            if self.auftrag:
                raise Konflikt("Es wird gerade ausgelöst.")
            b = self.frei_zurueck(daten) if self.ist_frei(daten) else self.fotobox_zurueck(daten)
            return {"balken": self.mit_plan(b)}

    def fotobox_zurueck(self, daten: dict) -> dict:
        b = self.lesen(daten.get("balken"))
        s = self.seite(b, daten.get("seite"))
        nr = str(daten.get("nr"))
        alt = s.get("geloescht", {}).get(nr)
        if alt is None:
            raise ValueError("Nichts zum Zurückholen.")
        if nr in s["fotos"]:
            raise ValueError("Hier gibt es schon ein neues Foto.")
        if s["fotos"] and not l.gleicher_plan(s["plan"], alt["plan"]):
            raise ValueError("Die Seite wurde inzwischen mit anderen Werten fotografiert.")
        del s["geloescht"][nr]
        s["plan"], s["fotos"][nr] = alt["plan"], alt["foto"]
        ordner = self.ordner / b["id"]
        self.verschieben(alt["foto"], ordner / "verworfen", ordner)
        self.ablegen(b)
        return b

    def vermessen(self, ziel: Path, foto: dict, p: dict) -> None:
        """Größe und JPEG-Vorschau per sips (macOS), auf dem Server per bilder.py. HEIC zeigen nicht alle Browser."""
        vorschau = ziel.with_name(ziel.stem + "_vorschau.jpg")
        if sys.platform != "darwin":
            try:
                g = json.loads(subprocess.run([str(self.kette.umgebung()), str(k.HIER / "bilder.py"), "vorschau", str(ziel),
                                               str(vorschau)], check=True, capture_output=True, timeout=120).stdout)
            except (OSError, ValueError, subprocess.SubprocessError) as e:
                print(f"Vorschau {ziel.name} ging nicht: {e}", file=sys.stderr)
                return
            foto["breite_px"], foto["hoehe_px"], foto["vorschau"] = g["breite"], g["hoehe"], vorschau.name
            if p.get("voll_mm") or p.get("laengs_mm"):
                foto["px_je_mm"] = round(l.px_je_mm(max(g["breite"], g["hoehe"]), p.get("voll_mm", p["laengs_mm"])), 2)
            return
        g = re.findall(r"pixel(?:Width|Height): (\d+)", befehl("sips", "-g", "pixelWidth", "-g", "pixelHeight", str(ziel)))
        if len(g) == 2:
            foto["breite_px"], foto["hoehe_px"] = int(g[0]), int(g[1])
        if len(g) == 2 and (p.get("voll_mm") or p.get("laengs_mm")):
            foto["px_je_mm"] = round(l.px_je_mm(max(int(g[0]), int(g[1])), p.get("voll_mm", p["laengs_mm"])), 2)
        befehl("sips", "-s", "format", "jpeg", "-s", "formatOptions", "85", "-Z", "2400", str(ziel), "--out", str(vorschau))
        if vorschau.exists():
            foto["vorschau"] = vorschau.name

    # ---------------------------------------------------------- Servermodus
    def stand_server(self, nutzer: str) -> dict:
        """Für die Seite Hochladen: Balken mit Maßen und Fotos je Seite, dazu wer man ist und was man darf."""
        with self.schloss:
            balken = []
            for i in self.ids():
                b = self.lesen(i)
                seiten = {}
                for n in l.SEITEN:
                    s = b["seiten"].get(n) or {"fotos": {}, "plan": None}
                    seiten[n] = {"frei": not s["fotos"] or bool((s.get("plan") or {}).get("frei")),
                                 "fotos": [{"nr": int(nr), "datei": f["datei"], "von": f.get("von"), "zeit": f.get("zeit")}
                                           for nr, f in sorted(s["fotos"].items(), key=lambda x: int(x[0]))]}
                balken.append({"id": i, "laenge_mm": b["laenge_mm"], "breite_mm": b["breite_mm"],
                               "hoehe_mm": b["hoehe_mm"], "holzart": b.get("holzart", ""), "von": b.get("von"),
                               "seiten": seiten})
            return {"ich": nutzer, "verwalten": z.darf(nutzer, z.VERWALTEN), "balken": balken}

    def hochladen(self, kennung, seite, daten: bytes, von: str) -> dict:
        """Foto als nächstes Bild einer Seite ablegen. Seiten mit Fotobox-Fotos bleiben, wie sie sind."""
        endung = l.endung_von(daten)
        with self.schloss:
            b = self.lesen(kennung)
            s = self.seite(b, seite)
            if b.get("einzeln") and seite != "1":
                raise ValueError("Einzelaufnahmen haben nur eine Seite.")
            if s["fotos"] and not (s.get("plan") or {}).get("frei"):
                raise ValueError("Diese Seite ist mit der Fotobox aufgenommen. Eine andere Seite wählen.")
            s["plan"] = freier_plan()
            nr = max((int(n) for n in s["fotos"]), default=-1) + 1
            jetzt = datetime.now()
            name = f"{kennung}_S{seite}_{nr + 1:02d}_hoch_{jetzt.strftime('%Y%m%d-%H%M%S-%f')[:-3]}{endung}"
            (self.ordner / kennung).mkdir(exist_ok=True)
            (self.ordner / kennung / name).write_bytes(daten)
            s["fotos"][str(nr)] = {"datei": name, "vorschau": name, "zeit": jetzt.isoformat(timespec="seconds"),
                                   "mitte_mm": None, "mb": round(len(daten) / 1e6, 1), "breite_px": None,
                                   "hoehe_px": None, "px_je_mm": None, "kamera": {}, "von": von, "quelle": "hochgeladen"}
            self.vermessen(self.ordner / kennung / name, s["fotos"][str(nr)], {})
            self.ablegen(b)
            return self.stand_server(von)

    def ist_frei(self, daten: dict) -> bool:
        s = self.seite(self.lesen(daten.get("balken")), daten.get("seite"))
        return bool((s.get("plan") or {}).get("frei"))

    def frei_weg(self, daten: dict, von: str) -> dict:
        """Hochgeladenes Foto nach verworfen/ legen. Labels bleiben liegen und zählen wieder nach dem Zurückholen."""
        b = self.lesen(daten.get("balken"))
        s = self.seite(b, daten.get("seite"))
        nr = str(daten.get("nr"))
        if not (s.get("plan") or {}).get("frei"):
            raise ValueError("Fotobox-Fotos werden auf dem Mac verwaltet.")
        foto = s["fotos"].pop(nr, None)
        if foto is None:
            raise ValueError("Hier gibt es kein Foto.")
        s.setdefault("geloescht", {})[nr] = {"foto": foto, "von": von,
                                             "zeit": datetime.now().isoformat(timespec="seconds")}
        ordner = self.ordner / b["id"]
        self.verschieben(foto, ordner, ordner / "verworfen")
        self.ablegen(b)
        return b

    def frei_zurueck(self, daten: dict) -> dict:
        """Verworfenes hochgeladenes Foto an seinen Platz zurück (gleiche Nummer, gleiche Labels)."""
        b = self.lesen(daten.get("balken"))
        s = self.seite(b, daten.get("seite"))
        nr = str(daten.get("nr"))
        alt = s.get("geloescht", {}).get(nr)
        if alt is None:
            raise ValueError("Nichts zum Zurückholen.")
        if nr in s["fotos"]:
            raise ValueError("Hier gibt es schon ein neues Foto.")
        if s["fotos"] and not (s.get("plan") or {}).get("frei"):
            raise ValueError("Die Seite ist inzwischen mit der Fotobox aufgenommen.")
        ordner = self.ordner / b["id"]
        if not (ordner / "verworfen" / alt["foto"]["datei"]).exists():
            raise ValueError("Das Foto liegt nicht mehr im Papierkorb.")
        del s["geloescht"][nr]
        s["plan"] = s.get("plan") or freier_plan()
        s["fotos"][nr] = alt["foto"]
        self.verschieben(alt["foto"], ordner / "verworfen", ordner)
        self.ablegen(b)
        return b

    def foto_weg(self, daten: dict, von: str) -> dict:
        """Servermodus: Foto verwerfen, hochgeladen oder aus der Fotobox (alle mit Recht verwalten). Der Server ist
        die Hauptablage, der Abgleich runter bringt es auf den Mac."""
        with self.schloss:
            self.frei_weg(daten, von) if self.ist_frei(daten) else self.fotobox_weg(daten, von)
            return self.stand_server(von)

    def foto_zurueck(self, daten: dict, von: str) -> dict:
        with self.schloss:
            self.frei_zurueck(daten) if self.ist_frei(daten) else self.fotobox_zurueck(daten)
            return self.stand_server(von)

    def handy_da(self) -> bool:
        return self.warter is not None or self.app_da()

    def app_da(self) -> bool:
        return time.monotonic() - self.live_zeit < 3

    def kamera(self, daten: dict) -> dict:
        art, wert = daten.get("art"), daten.get("wert")
        if art not in ("einmessen", "ev", "modus") or (art == "modus" and wert not in ("fest", "fein", "roh")) or (
                art == "ev" and (isinstance(wert, bool) or not isinstance(wert, (int, float)) or not -2 <= wert <= 2)):
            raise ValueError("Unbekannter Befehl.")
        with self.schloss:
            if not self.app_da():
                raise Konflikt("iPhone-App nicht verbunden.")
            self.befehle.append({"art": art, "wert": wert})
            self.schloss.notify_all()
        return {"ok": True}

    def live_vom_handy(self, daten: bytes, zustand: str) -> None:
        if l.endung_von(daten) != ".jpg":
            raise ValueError("Live-Bild ist kein JPEG.")
        neu = json.loads(zustand or "{}")
        with self.schloss:
            self.live, self.live_zeit = daten, time.monotonic()
            self.zustand = neu if isinstance(neu, dict) else {}

    def fehler_vom_handy(self, text: str, kennung: str | None) -> None:
        with self.schloss:
            self.hinweis = f"iPhone: {text[:200]}"
            auftrag = self.auftrag
            if auftrag and kennung == auftrag["id"]:
                self.auftrag = None
                auftrag["fehler"], auftrag["fertig"] = self.hinweis, True
                self.schloss.notify_all()

    def naechster_befehl(self, app: bool) -> bytes | None:
        """Was der wartende Kurzbefehl oder die App jetzt tun soll."""
        if app and self.befehle:
            return json.dumps(self.befehle.pop(0)).encode()
        a = self.auftrag
        if a and not a["abgeholt"]:
            a["abgeholt"] = True
            return json.dumps({"art": "foto", "id": a["id"], "fokus": f"{a['balken']}-{a['seite']}-{a['nr']}-{a['id']}"}).encode() if app else b"foto"
        return None

    def ausloesen(self, daten: dict) -> dict:
        with self.schloss:
            self.abschnitt(daten.get("balken"), daten.get("seite"), daten.get("nr"))
            if self.auftrag:
                raise Konflikt("Es wird gerade schon ausgelöst.")
            if not self.handy_da():
                raise Konflikt("iPhone nicht verbunden. Kurzbefehl auf dem iPhone starten.")
            auftrag = {"balken": daten["balken"], "seite": daten["seite"], "nr": daten["nr"], "balken_neu": None,
                       "fehler": None, "fertig": False,
                       "abgeholt": False, "id": secrets.token_hex(4)}
            self.auftrag, self.hinweis = auftrag, ""
            self.schloss.notify_all()
            ende = time.monotonic() + FOTO_WARTEN_S
            while not auftrag["fertig"] and time.monotonic() < ende:
                self.schloss.wait(max(0.01, ende - time.monotonic()))
            if self.auftrag is auftrag:
                self.auftrag = None
        if auftrag["fehler"]:
            raise ValueError(auftrag["fehler"])
        if not auftrag["fertig"]:
            raise Konflikt("Kein Foto angekommen. Auf dem iPhone nachsehen und den Kurzbefehl neu starten.")
        return {"balken": auftrag["balken_neu"]}

    def foto_vom_handy(self, daten: bytes, kennung: str | None = None, kamera: str = "") -> None:
        werte = json.loads(kamera or "{}")
        with self.schloss:
            auftrag = self.auftrag
            if auftrag and kennung and kennung != auftrag["id"]:
                auftrag = None                   # verspätetes Foto eines früheren Auslösens
            if auftrag:
                self.auftrag = None
            if auftrag is None:
                endung = l.endung_von(daten)
                weg = self.ordner / "unzugeordnet"
                weg.mkdir(exist_ok=True)
                name = datetime.now().strftime("%Y%m%d-%H%M%S-%f") + endung
                (weg / name).write_bytes(daten)
                self.hinweis = f"Ein Foto kam ohne Auslöser an: unzugeordnet/{name}"
                return
            try:
                ort = auftrag["balken"], auftrag["seite"], auftrag["nr"]
                auftrag["balken_neu"] = self.foto_ablegen(*ort, daten, werte)
                if kennung:
                    self.abgelegt = {kennung: (*ort, self.abschnitt(*ort)[1]["fotos"][str(ort[2])]["datei"])}
            except (ValueError, OSError) as e:
                auftrag["fehler"] = str(e)
            finally:
                auftrag["fertig"] = True
                self.schloss.notify_all()


    def roh_vom_handy(self, daten: bytes, kennung: str | None) -> None:
        """DNG zum eben abgelegten Foto desselben Auftrags. Passt es zu keinem (Foto inzwischen ersetzt, Mac neu
        gestartet), landet es in unzugeordnet/ wie ein Foto ohne Auslöser."""
        if not l.ist_dng(daten):
            raise ValueError("Vom iPhone kam kein DNG.")
        with self.schloss:
            ort = self.abgelegt.pop(kennung, None) if kennung else None
            if ort:
                b, s, _ = self.abschnitt(*ort[:3])
                foto = s["fotos"].get(str(ort[2]))
                if foto and foto["datei"] == ort[3]:
                    name = l.roh_name(foto["datei"])
                    (self.ordner / ort[0] / name).write_bytes(daten)
                    foto["roh"], foto["roh_mb"] = name, round(len(daten) / 1e6, 1)
                    self.ablegen(b)
                    return
            weg = self.ordner / "unzugeordnet"
            weg.mkdir(exist_ok=True)
            name = datetime.now().strftime("%Y%m%d-%H%M%S-%f") + ".dng"
            (weg / name).write_bytes(daten)
            self.hinweis = f"Ein RAW kam ohne passendes Foto an: unzugeordnet/{name}"


def abgleich_runter(werk: Werk) -> None:
    """Mac: Balken und Labels vom Server holen (neurolign_abgleich.sh runter), wenn eingerichtet."""
    if werk.abgleich:
        try:
            r = subprocess.run(["bash", str(werk.abgleich), "runter"], capture_output=True, text=True,
                               timeout=ABGLEICH_S)
        except (OSError, subprocess.SubprocessError) as e:
            raise ValueError(f"Labels vom Server holen ging nicht: {e}") from e
        if r.returncode:
            letzte = (r.stderr or r.stdout).strip().splitlines()[-1:] or ["ohne Meldung"]
            raise ValueError(f"Labels vom Server holen ging nicht: {letzte[0]}")


def modelle_server(server, werk: Werk, ich: str) -> dict:
    """Server: Register vom Mac (Modelle liegen dort), zuletzt gesehener Stand in aufnahmen/modelle-mac.json, damit
    die Seite die Modelle auch ohne Mac zeigt. Verglichen wird mit den Labels hier (Hauptablage)."""
    ablage = werk.kette.ordner / "modelle-mac.json"
    status, inhalt = t.weiterreichen("GET", "/api/modelle", None, server.schluessel, ich, server.mac_port)
    mac = False
    try:
        j = json.loads(inhalt) if status == 200 else None
    except json.JSONDecodeError:
        j = None
    if isinstance(j, dict) and isinstance(j.get("modelle"), list):
        mac = True
        k.schreiben(ablage, {"zeit": datetime.now().isoformat(timespec="seconds"), "modelle": j["modelle"]})
    elif ablage.exists():
        j = json.loads(ablage.read_text(encoding="utf-8"))
    else:
        j = {"modelle": []}
    return {"mac": mac, "stand_vom": None if mac else j.get("zeit"),
            "modelle": mo.mit_vergleich(j["modelle"], werk.kette.daten()["jetzt"])}


def training_starten(werk: Werk, daten: dict) -> dict:
    """Mac: erst die Labels vom Server holen (wenn eingerichtet), dann das Training starten. Scheitert der Abgleich,
    startet nichts: sonst trainiert der Mac auf altem Stand."""
    abgleich_runter(werk)
    return werk.kette.starten(daten)


def vorlabeln_fern(werk: Werk, daten: dict) -> dict:
    """Mac, Auftrag vom Server: Fotos holt der Lauf selbst im Hintergrund (Abgleich), dann rechnet er."""
    return werk.kette.vorlabeln_starten(daten, True, (lambda: abgleich_runter(werk)) if werk.abgleich else None)


def vorlabel_abholen(server, inhalt: bytes) -> bytes:
    """Server: fertige Balken aus dem Stand des Macs in die eigenen Labels einfügen und dem Mac melden. Unter einem
    Schloss, damit Seite und Abholer nichts doppelt einfügen."""
    try:
        stand = json.loads(inhalt)
    except json.JSONDecodeError:
        return inhalt
    lauf = (stand or {}).get("lauf") if isinstance(stand, dict) else None
    if not lauf:
        return inhalt
    with server.abhol_schloss:
        for b, e in lauf.get("balken", {}).items():
            if "ergebnis" not in e:
                continue
            schon = server.abgeholt.get((lauf["id"], b))
            if schon is None:
                try:
                    schon = server.werk.kette.vorlabel_einfuegen(e["ergebnis"], "vorlabel", lauf.get("klassen"))["neu"]
                except (ValueError, OSError) as x:
                    print(f"Vorlabel {b} nicht eingefügt: {x}", file=sys.stderr)
                    e["status"], e["fehler"] = "fehler", f"Einfügen ging nicht: {x}"
                    del e["ergebnis"]
                    continue
                server.abgeholt[(lauf["id"], b)] = schon
                try:
                    server.werk.kette.auswahl_setzen(b, e.get("ausgeblendet"))
                except OSError as x:
                    print(f"Auswahl {b} nicht abgelegt: {x}", file=sys.stderr)
            del e["ergebnis"]
            e["neu"] = schon
            t.weiterreichen("POST", "/api/vorlabeln-ab", json.dumps({"lauf": lauf["id"], "balken": b, "neu": schon}).encode(),
                            server.schluessel, "server", server.mac_port)
    return json.dumps(stand, ensure_ascii=False).encode()


def vorlabel_stand(server, status: int, inhalt: bytes) -> dict:
    """Server: Stand fürs Vorlabeln aus Mac (Modelle, Lauf) und KI-Sicht (hier). Ohne Mac: mac false und der Grund,
    KI-Sicht geht trotzdem."""
    try:
        j = json.loads(inhalt)
    except json.JSONDecodeError:
        j = {}
    if status != 200 or not isinstance(j, dict):
        j = {"mac": False, "fehler": (j or {}).get("fehler") if isinstance(j, dict) else None, "modell": None,
             "modelle": [], "lauf": None, "teile": {i: x["teil"] for i, x in server.werk.kette.teile().items()}}
        j["fehler"] = j["fehler"] or "Mac nicht erreichbar."
    return j | {"ki": {"name": ki.NAME, "lauf": server.ki.lauf()}, "vorgelabelt": server.werk.kette.vorgelabelt()}


def abholer(server) -> None:
    """Server: solange auf dem Mac ein Vorlabeln läuft, alle 3 s abholen, auch ohne offene Seite. Höchstens einer."""
    with server.abhol_schloss:
        if server.abholt:
            return
        server.abholt = True

    def schleife():
        weg = 0
        try:
            while weg < 100:
                time.sleep(ABHOLEN_S)
                status, inhalt = t.weiterreichen("GET", "/api/vorlabeln", None, server.schluessel, "server",
                                                 server.mac_port)
                if status != 200:
                    weg += 1
                    continue
                weg = 0
                lauf = json.loads(vorlabel_abholen(server, inhalt)).get("lauf")
                if not lauf or lauf["status"] not in k.VLAUFEND:
                    break
        finally:
            server.abholt = False
    threading.Thread(target=schleife, daemon=True).start()


class Anfrage(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 60

    def log_message(self, muster, *teile):
        pass                                     # Adressen enthalten den Code, Fehler melden wir selbst

    def antwort(self, status: int, inhalt, typ: str = "application/json; charset=utf-8", kopf: dict | None = None,
                etag: str | None = None) -> None:
        """Antwort senden. GET mit 200 trägt einen ETag (aus der Datei oder dem Inhalt); kennt der Browser ihn schon,
        geht nur 304 ohne Inhalt zurück (Ladezeiten, Jan 01.12.2026). Gespeichert wird nur im Browser (private) und
        immer erst nachgefragt (no-cache): nichts Veraltetes, aber unveränderte Fotos und Listen kosten kaum etwas."""
        daten = inhalt if isinstance(inhalt, bytes) else json.dumps(inhalt, ensure_ascii=False).encode()
        merken = status == 200 and self.command == "GET"
        if merken and etag is None:
            etag = '"' + hashlib.blake2b(daten, digest_size=12).hexdigest() + '"'
        if merken and etag_passt(self.headers.get("If-None-Match"), etag):
            self.send_response(304)
            self.send_header("ETag", etag)
            self.send_header("Cache-Control", "private, no-cache")
            for name, wert in (kopf or {}).items():
                self.send_header(name, wert)
            self.end_headers()
            return
        packen = (len(daten) > 1024 and typ.startswith(("application/json", "text/"))
                  and "gzip" in (self.headers.get("Accept-Encoding") or ""))
        if packen:                               # Listen wie /api/bilder sind mehrere MB, gepackt etwa ein Drittel
            daten = gepackt(daten)
        self.send_response(status)
        self.send_header("Content-Type", typ)
        if packen:
            self.send_header("Content-Encoding", "gzip")
            self.send_header("Vary", "Accept-Encoding")
        self.send_header("Content-Length", str(len(daten)))
        if merken:
            self.send_header("ETag", etag)
            self.send_header("Cache-Control", "private, no-cache")
        else:
            self.send_header("Cache-Control", "no-store")
        for name, wert in (kopf or {}).items():
            self.send_header(name, wert)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "same-origin")
        if status >= 400:
            self.send_header("Connection", "close")  # ein ungelesener Körper darf nicht als Anfrage gelten
            self.close_connection = True
        self.end_headers()
        self.wfile.write(daten)

    def vom_mac(self) -> bool:
        host = (self.headers.get("Host") or "").rsplit(":", 1)[0]
        return self.client_address[0] == "127.0.0.1" and host in ("localhost", "127.0.0.1")

    def handy_weg(self, weg: str) -> str | None:
        """Pfad hinter /h/<code>/, wenn der Code stimmt."""
        teile = weg.split("/")
        if len(teile) == 4 and teile[1] == "h" and hmac.compare_digest(teile[2].encode(), self.server.werk.einst["code"].encode()):
            return teile[3]
        return None

    def nutzer(self) -> str | None:
        if self.server.zugang is not None:           # eigene Anmeldung: Kopfzeile X-Nutzer zählt nicht
            return self.server.zugang.wer(self.sitzung())
        return z.nutzer_aus(self.client_address[0], self.headers.get("Host"), self.headers.get("X-Nutzer"),
                            self.server.host)

    def koerper(self, grenze: int = MAX_FOTO) -> bytes:
        if "chunked" in (self.headers.get("Transfer-Encoding") or "").lower():
            teile, gesamt = [], 0
            while True:
                n = int(self.rfile.readline(100).split(b";")[0], 16)
                if n < 0 or (gesamt := gesamt + n) > grenze:
                    raise ValueError("Datei zu groß.")
                teil = self.rfile.read(n)
                self.rfile.readline(100)
                if n == 0:
                    return b"".join(teile)
                if len(teil) != n:
                    raise ValueError("Übertragung abgebrochen.")
                teile.append(teil)
        n = int(self.headers.get("Content-Length") or 0)
        if not 0 <= n <= grenze:
            raise ValueError("Datei zu groß.")
        daten = self.rfile.read(n)
        if len(daten) != n:
            raise ValueError("Übertragung abgebrochen.")
        return daten

    def datei_senden(self, weg: str, werk: Werk) -> None:
        """Seiten, Schrift, Skripte, Fotos und Zuschnitte, gleich in beiden Modi."""
        if z_ := re.fullmatch(r"/zuschnitt/([A-Za-z0-9_-]+?)(_k)?\.jpg", weg):
            try:
                return self.datei_antwort(werk.kette.zuschnitt(z_[1], bool(z_[2])), "image/jpeg")
            except ValueError as e:
                return self.antwort(404, {"fehler": str(e)})
        datei = None
        if weg == "/":
            datei = SEITE / "index.html"
        elif weg in ("/labeln", "/training", "/koerper", "/galerie", "/anmelden"):
            datei = SEITE / f"{weg[1:]}.html"
        elif re.fullmatch(r"/[a-z-]+\.(css|js|woff2)", weg):
            datei = SEITE / weg[1:]
        elif re.fullmatch(r"/foto/B\d{3,6}/[A-Za-z0-9_-]+\.(jpg|png|heic)", weg):
            datei = werk.ordner / weg[6:]
        elif kz := re.fullmatch(r"/koerper/(B\d{3,6})/(S[1-4](?:_k|_\d{1,2})?\.jpg)", weg):
            datei = werk.ordner / kz[1] / "koerper" / kz[2]
        if datei is None or not datei.is_file():
            return self.antwort(404, {"fehler": "Gibt es nicht."})
        return self.datei_antwort(datei, TYPEN[datei.suffix])

    def datei_antwort(self, datei: Path, typ: str) -> None:
        """Datei mit ETag aus Zeit und Größe: ist sie unverändert, wird sie gar nicht erst gelesen."""
        etag = datei_etag(datei)
        if etag_passt(self.headers.get("If-None-Match"), etag):
            return self.antwort(200, b"", typ, etag=etag)
        return self.antwort(200, datei.read_bytes(), typ, etag=etag)

    def fugen_senden(self, werk: Werk) -> None:
        try:
            return self.antwort(200, werk.kette.fugen(parse_qs(urlsplit(self.path).query).get("name", [""])[0]))
        except ValueError as e:
            return self.antwort(400, {"fehler": str(e)})

    def koerper_senden(self, werk: Werk) -> None:
        try:
            return self.antwort(200, werk.kette.koerper(parse_qs(urlsplit(self.path).query).get("id", [""])[0]))
        except ValueError as e:
            return self.antwort(400, {"fehler": str(e)})
        except Exception as e:                      # Meldung in den Browser statt abgebrochener Verbindung
            traceback.print_exc()
            return self.antwort(500, {"fehler": f"Körper ging nicht: {type(e).__name__}: {e}"})

    # ------------------------------------------------------ eigene Anmeldung (anmeldung.py, --anmeldung)
    def sitzung(self) -> str | None:
        try:
            c = SimpleCookie(self.headers.get("Cookie") or "")
        except CookieError:
            return None
        m = c.get(self.server.cookie)
        return m.value if m else None

    def adresse(self) -> str:
        """Wer fragt (für die Sperre nach Fehlversuchen): hinter Caddy der letzte Eintrag in X-Forwarded-For."""
        fwd = (self.headers.get("X-Forwarded-For") or "").split(",")[-1].strip()
        return fwd if self.client_address[0] == "127.0.0.1" and fwd else self.client_address[0]

    def keks(self, token: str | None) -> dict:
        sicher = self.server.herkunft.startswith("https://")
        wert = f"{token}; Max-Age={an.SITZUNG_S}" if token else "; Max-Age=0"
        return {"Set-Cookie": f"{self.server.cookie}={wert}; Path=/; HttpOnly; SameSite=Lax" + ("; Secure" if sicher else "")}

    def weiter(self) -> str:
        w = parse_qs(urlsplit(self.path).query).get("weiter", ["/"])[0]
        # nur eigene Wege, keine Steuerzeichen (sonst könnte %0d%0a Kopfzeilen in die Antwort schreiben)
        return w if w.startswith("/") and not w.startswith(("//", "/\\")) and w.isprintable() else "/"

    def anmeldung_get(self, weg: str) -> bool:
        """Seiten ohne Anmeldung: Anmeldeseite, ihre Dateien, Schrift. True, wenn beantwortet."""
        if weg in ("/anmelden.js", "/anmelden.css", "/familjen-grotesk.woff2", "/sitzung.js"):
            self.datei_senden(weg, self.server.werk)
            return True
        if weg == "/anmelden":
            if self.nutzer():
                self.antwort(303, b"", "text/plain", {"Location": self.weiter()})
            else:
                self.datei_senden(weg, self.server.werk)
            return True
        return False

    def anmeldung_post(self, weg: str) -> bool:
        """POST /api/anmelden/... und /api/abmelden. True, wenn beantwortet."""
        zg = self.server.zugang
        if weg == "/api/abmelden":
            self.koerper(100_000)                    # Körper lesen, sonst gilt er als nächste Anfrage (keep-alive)
            zg.abmelden(self.sitzung())
            self.antwort(200, {"ok": True}, kopf=self.keks(None))
            return True
        if not weg.startswith("/api/anmelden/"):
            return False
        daten = json.loads(self.koerper(100_000) or b"{}")
        if not isinstance(daten, dict):
            raise ValueError("Eingabe nicht lesbar.")
        if weg == "/api/anmelden/optionen":
            self.antwort(200, zg.anmelden_optionen())
            return True
        if weg == "/api/anmelden/passwort":
            name, wie = zg.passwort(daten.get("name"), daten.get("passwort"), self.adresse()), "passwort"
        elif weg == "/api/anmelden/passkey":
            name, wie = zg.anmelden(daten.get("antwort")), "passkey"
        else:
            self.antwort(404, {"fehler": "Gibt es hier nicht."})
            return True
        geraet = an.geraet_name(self.headers.get("User-Agent"))
        token = zg.sitzung_neu(name, wie, geraet)
        print(f"Anmeldung {name} ({wie}, {geraet})", file=sys.stderr, flush=True)
        self.antwort(200, {"name": name, "passkeys": len(zg.passkeys(name))}, kopf=self.keks(token))
        return True

    def konto_post(self, weg: str, ich: str) -> bool:
        zg = self.server.zugang
        tun = {"/api/konto/passkey-optionen": lambda d: zg.einrichten_optionen(ich),
               "/api/konto/passkey": lambda d: {"passkeys": zg.einrichten(
                   ich, d.get("antwort"), an.geraet_name(self.headers.get("User-Agent")))},
               "/api/konto/passkey-weg": lambda d: {"passkeys": zg.passkey_weg(ich, str(d.get("id", "")))},
               "/api/konto/passkey-zurueck": lambda d: {"passkeys": zg.passkey_zurueck(ich)}}
        if weg not in tun:
            return False
        daten = json.loads(self.koerper(100_000) or b"{}")
        if not isinstance(daten, dict):
            raise ValueError("Eingabe nicht lesbar.")
        self.antwort(200, tun[weg](daten))
        return True

    def nicht_angemeldet(self, weg: str) -> None:
        if self.server.zugang is None:
            return self.antwort(403, {"fehler": "Nicht angemeldet."})
        if weg in ("/", "/labeln", "/training", "/koerper", "/galerie"):
            ziel = urlsplit(self.path)
            zurueck = ziel.path + (f"?{ziel.query}" if ziel.query else "")
            return self.antwort(303, b"", "text/plain",
                                {"Location": "/anmelden" + ("" if zurueck == "/" else "?weiter=" + quote(zurueck, safe=""))})
        return self.antwort(401, {"fehler": "Nicht angemeldet.", "anmelden": True})

    def get_server(self, weg: str, werk: Werk) -> None:
        if self.server.zugang is not None and self.anmeldung_get(weg):
            return None
        if (ich := self.nutzer()) is None:
            return self.nicht_angemeldet(weg)
        if weg == "/api/konto":
            if self.server.zugang is None:
                return self.antwort(404, {"fehler": "Anmeldung über Caddy."})
            return self.antwort(200, {"name": ich, "passkeys": self.server.zugang.passkeys(ich)})
        if weg == "/api/stand":
            return self.antwort(200, werk.stand(server=True) | {"ich": ich})
        if weg == "/api/galerie":
            return self.antwort(200, werk.kette.galerie())
        if weg == "/api/koerper":
            return self.koerper_senden(werk)
        if weg == "/api/bilder":
            kodytek = parse_qs(urlsplit(self.path).query).get("satz") == ["kodytek"]
            return self.antwort(200, werk.kette.kodytek_bilder() if kodytek else werk.kette.bilder())
        if weg == "/api/fugen":
            return self.fugen_senden(werk)
        if weg == "/api/klassen":
            return self.antwort(200, werk.kette.klassen_stand(ich))
        if weg == "/api/saetze":                         # Kodytek-Auswahl kommt per neurolign_abgleich.sh hoch
            return self.antwort(200, {"kodytek": len(werk.kette.kodytek())})
        if weg == "/api/training":
            return self.zum_mac("GET", weg, None, ich)
        if weg == "/api/daten":                          # Daten heute: der Server ist die Hauptablage der Labels
            return self.antwort(200, werk.kette.daten())
        if weg == "/api/modelle":
            return self.antwort(200, modelle_server(self.server, werk, ich))
        if weg == "/api/vorlabeln":
            status, inhalt = t.weiterreichen("GET", weg, None, self.server.schluessel, ich, self.server.mac_port)
            if status == 200:
                inhalt = vorlabel_abholen(self.server, inhalt)
                if (json.loads(inhalt).get("lauf") or {}).get("status") in k.VLAUFEND:
                    abholer(self.server)
            return self.antwort(200, vorlabel_stand(self.server, status, inhalt))
        if weg == "/api/versuche" or weg.startswith("/versuch/"):
            return self.versuche_senden(weg)
        if weg.startswith(("/api/", "/h/")) or weg == "/live.jpg":
            return self.antwort(404, {"fehler": "Gibt es hier nicht."})
        return self.datei_senden(weg, werk)

    def versuche_senden(self, weg: str) -> None:
        """Riss-Vergleich für die Trainingsseite (versuche.py): /api/versuche und /versuch/<Lauf>/<Foto>.jpg. Nur
        auf dem Server, dort liegen die Auswertungen. Erst hier geladen, weil riss_pixel opencv braucht."""
        if __package__:
            from . import versuche as ve
        else:
            import versuche as ve
        if weg == "/api/versuche":
            return self.antwort(200, ve.zusammenfassung())
        if u := re.fullmatch(r"/versuch/([^/]+)/umrisse\.json", weg):
            try:
                return self.antwort(200, ve.umrisse(u[1]), "application/json; charset=utf-8")
            except ValueError as e:
                return self.antwort(404, {"fehler": str(e)})
        if b := re.fullmatch(r"/versuch/([^/]+)/([^/]+)\.jpg", weg):
            try:
                return self.antwort(200, ve.bild(b[1], b[2]).read_bytes(), "image/jpeg")
            except ValueError as e:
                return self.antwort(404, {"fehler": str(e)})
        return self.antwort(404, {"fehler": "Gibt es nicht."})

    def post_server(self, weg: str, query: str, werk: Werk) -> None:
        if not z.herkunft_ok(self.headers.get("Origin"), self.headers.get("Referer"), self.server.herkunft) \
                or self.headers.get("X-Aufnahme") != "1":
            return self.antwort(403, {"fehler": "Fremde Herkunft."})
        if self.server.zugang is not None and self.anmeldung_post(weg):
            return None
        ich = self.nutzer()
        if ich is None:
            return self.nicht_angemeldet(weg)
        if self.server.zugang is not None and self.konto_post(weg, ich):
            return None
        if nein := z.post_erlaubt(ich, weg):
            return self.antwort(nein[0], {"fehler": nein[1]})
        if weg == "/api/teil":                       # gilt auf dem Mac (Training), die Galerie hier zeigt es auch
            koerper = self.koerper(1_000_000)
            status, inhalt = t.weiterreichen("POST", weg, koerper, self.server.schluessel, ich, self.server.mac_port)
            if status == 200:
                try:
                    werk.kette.teil_setzen(json.loads(koerper))
                except ValueError as e:              # Balken nur auf dem Mac: dort gilt es trotzdem
                    print(f"Teil nur auf dem Mac gesetzt: {e}", file=sys.stderr)
            return self.antwort(status, inhalt)
        if weg == "/api/kisicht-schaetzen":
            return self.antwort(200, self.server.ki.schaetzen(json.loads(self.koerper(1_000_000))))
        if weg == "/api/kisicht":
            return self.antwort(200, self.server.ki.starten(json.loads(self.koerper(1_000_000)), ich))
        if weg == "/api/kisicht-abbrechen":
            return self.antwort(200, self.server.ki.abbrechen())
        if weg in ("/api/training", "/api/abbrechen", "/api/vorlabeln-abbrechen"):
            return self.zum_mac("POST", weg, self.koerper(1_000_000), ich)
        if weg == "/api/vorlabeln":
            koerper = self.koerper(1_000_000)
            status, inhalt = t.weiterreichen("GET", weg, None, self.server.schluessel, ich, self.server.mac_port)
            if status == 200:
                vorlabel_abholen(self.server, inhalt)      # Rest des letzten Laufs zuerst
            status, inhalt = t.weiterreichen("POST", weg, koerper, self.server.schluessel, ich, self.server.mac_port)
            if status == 200:
                abholer(self.server)
            return self.antwort(status, inhalt)
        if weg == "/api/hochladen":
            q = {k: v[0] for k, v in parse_qs(query).items()}
            return self.antwort(200, werk.hochladen(q.get("balken"), q.get("seite"), self.koerper(MAX_HOCHLADEN), ich))
        if weg == "/api/datei":
            q = {k: v[0] for k, v in parse_qs(query).items()}
            return self.antwort(200, {"balken": werk.foto_ablegen(q.get("balken"), q.get("seite"),
                                                                   int(q.get("nr", "-1")), self.koerper())})
        daten = json.loads(self.koerper(MAX_LABEL if weg == "/api/label" else 1_000_000))
        if not isinstance(daten, dict):
            raise ValueError("Eingabe nicht lesbar.")
        if weg == "/api/balken":
            if daten.get("id") and not z.darf(ich, z.VERWALTEN):
                raise ValueError("Maße ändern nicht erlaubt.")
            return self.antwort(200, werk.balken_speichern(daten, ich))
        if weg == "/api/label":
            return self.antwort(200, werk.kette.speichern(daten, ich))
        if weg == "/api/klassen":
            return self.antwort(200, werk.kette.klassen_aendern(daten, ich))
        if weg == "/api/foto-massstab":
            return self.antwort(200, werk.kette.foto_massstab(daten, ich))
        if weg == "/api/foto-zurueck":
            return self.antwort(200, werk.foto_zurueck(daten, ich))
        if weg == "/api/foto-weg":
            return self.antwort(200, werk.foto_weg(daten, ich))
        return self.antwort(200, mac_wege(werk)[weg](daten))       # übrige Wege wie am Mac (zugang.POST_WEGE)

    def zum_mac(self, methode: str, weg: str, koerper: bytes | None, ich: str) -> None:
        """Servermodus: Trainingsweg durch den Tunnel an den Mac. Start dauert länger (Abgleich der Labels)."""
        zeit = ABGLEICH_S + 60 if (methode, weg) == ("POST", "/api/training") else None
        status, inhalt = t.weiterreichen(methode, weg, koerper, self.server.schluessel, ich, self.server.mac_port, zeit)
        return self.antwort(status, inhalt)

    def tunnel_anfrage(self, methode: str) -> None:
        """Mac: schmaler Eingang für den Tunnel. Nur Trainingswege, nur mit Schlüssel."""
        weg, werk = urlsplit(self.path).path, self.server.werk
        if not t.erlaubt(methode, weg, self.headers.get(t.KOPF), self.server.schluessel):
            return self.antwort(403, {"fehler": "Nicht erlaubt."})
        try:
            if methode == "GET":
                if weg == "/api/modelle":
                    return self.antwort(200, {"modelle": werk.kette.register()})
                return self.antwort(200, werk.kette.vorlabeln_stand(True) if weg == "/api/vorlabeln"
                                    else werk.kette.stand())
            daten = json.loads(self.koerper(1_000_000))
            if not isinstance(daten, dict):
                raise ValueError("Eingabe nicht lesbar.")
            tun = {"/api/training": lambda d: training_starten(werk, d), "/api/abbrechen": werk.kette.abbrechen,
                   "/api/teil": werk.kette.teil_setzen, "/api/vorlabeln": lambda d: vorlabeln_fern(werk, d),
                   "/api/vorlabeln-ab": werk.kette.vorlabeln_ab,
                   "/api/vorlabeln-abbrechen": werk.kette.vorlabeln_abbrechen}[weg]
            return self.antwort(200, tun(daten))
        except (ValueError, json.JSONDecodeError) as e:
            return self.antwort(400, {"fehler": str(e)})
        except OSError as e:
            print(f"Fehler: {e}", file=sys.stderr)
            return self.antwort(500, {"fehler": f"Speichern ging nicht: {e}"})

    def do_GET(self):
        weg = urlsplit(self.path).path
        werk = self.server.werk
        if self.server.nur_tunnel:
            return self.tunnel_anfrage("GET")
        if self.server.modus_server:
            return self.get_server(weg, werk)
        if weg.startswith("/h/"):
            if self.handy_weg(weg) == "warten":
                return self.warten(werk)
            return self.antwort(403, {"fehler": "Adresse im Kurzbefehl prüfen."})
        if not self.vom_mac():
            return self.antwort(403, {"fehler": "Nur auf diesem Rechner."})
        if weg == "/api/stand":
            return self.antwort(200, werk.stand())
        if weg == "/api/bilder":
            kodytek = parse_qs(urlsplit(self.path).query).get("satz") == ["kodytek"]
            return self.antwort(200, werk.kette.kodytek_bilder() if kodytek else werk.kette.bilder())
        if weg == "/api/saetze":
            return self.antwort(200, {"kodytek": len(werk.kette.kodytek())})
        if weg == "/api/fugen":
            return self.fugen_senden(werk)
        if weg == "/api/klassen":
            return self.antwort(200, werk.kette.klassen_stand())
        if weg == "/api/training":
            return self.antwort(200, werk.kette.stand())
        if weg == "/api/daten":
            return self.antwort(200, werk.kette.daten())
        if weg == "/api/modelle":
            return self.antwort(200, {"mac": True, "modelle": mo.mit_vergleich(werk.kette.register(),
                                                                                werk.kette.daten()["jetzt"])})
        if weg == "/api/vorlabeln":
            return self.antwort(200, werk.kette.vorlabeln_stand())
        if weg == "/api/galerie":
            return self.antwort(200, werk.kette.galerie())
        if weg == "/api/koerper":
            return self.koerper_senden(werk)
        if weg == "/live.jpg":
            werk.raster = l.raster_fuers_handy({k: v[0] for k, v in parse_qs(urlsplit(self.path).query).items()})
        if weg == "/live.jpg" and werk.app_da():
            return self.antwort(200, werk.live, "image/jpeg")
        if weg == "/api/versuche" or weg.startswith("/versuch/"):    # am Mac meist leer: Auswertung liegt am Server
            return self.versuche_senden(weg)
        return self.datei_senden(weg, werk)

    def warten(self, werk: Werk) -> None:
        ich, app = object(), self.headers.get("X-App") == "1"
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Transfer-Encoding", "chunked")
        self.end_headers()
        self.close_connection = True
        with werk.schloss:
            werk.warter = ich
            werk.schloss.notify_all()
        try:
            while True:
                with werk.schloss:
                    if werk.warter is not ich:
                        return                   # neuer Kurzbefehl hat übernommen: unvollständig enden
                    befehl = werk.naechster_befehl(app)
                    if befehl is not None:
                        self.wfile.write(b"%x\r\n%s\r\n0\r\n\r\n" % (len(befehl), befehl))
                        return
                    self.wfile.write(b"1\r\n \r\n")
                    werk.schloss.wait(2)
        except OSError:
            pass                                 # iPhone weg, zeigt die Oberfläche als „nicht verbunden“
        finally:
            with werk.schloss:
                if werk.warter is ich:
                    werk.warter = None

    def do_POST(self):
        teile = urlsplit(self.path)
        weg, werk = teile.path, self.server.werk
        if self.server.nur_tunnel:
            return self.tunnel_anfrage("POST")
        try:
            if self.server.modus_server:
                return self.post_server(weg, teile.query, werk)
            if weg.startswith("/h/"):
                was, kennung = self.handy_weg(weg), self.headers.get("X-Auftrag")
                if was == "foto":
                    werk.foto_vom_handy(self.koerper(), kennung, self.headers.get("X-Foto", ""))
                elif was == "roh":
                    werk.roh_vom_handy(self.koerper(), kennung)
                elif was == "live":
                    werk.live_vom_handy(self.koerper(), self.headers.get("X-Zustand", ""))
                    return self.antwort(200, {"ok": True, "raster": werk.raster})
                elif was == "fehler":
                    werk.fehler_vom_handy(self.koerper().decode("utf-8", "replace"), kennung)
                else:
                    return self.antwort(403, {"fehler": "Adresse im Kurzbefehl prüfen."})
                return self.antwort(200, {"ok": True})
            if not self.vom_mac() or self.headers.get("X-Aufnahme") != "1":
                return self.antwort(403, {"fehler": "Nur auf diesem Rechner."})
            roh = self.koerper()
            if weg == "/api/datei":
                q = {k: v[0] for k, v in parse_qs(teile.query).items()}
                return self.antwort(200, {"balken": werk.foto_ablegen(q.get("balken"), q.get("seite"), int(q.get("nr", "-1")), roh)})
            wege = mac_wege(werk) | {"/api/label": werk.kette.speichern, "/api/klassen": werk.kette.klassen_aendern,
                                    "/api/foto-massstab": werk.kette.foto_massstab, "/api/teil": werk.kette.teil_setzen,
                                    "/api/training": lambda d: training_starten(werk, d), "/api/abbrechen": werk.kette.abbrechen,
                                    "/api/vorlabeln": werk.kette.vorlabeln_starten,
                                    "/api/vorlabeln-abbrechen": werk.kette.vorlabeln_abbrechen}
            if weg not in wege:
                return self.antwort(404, {"fehler": "Gibt es nicht."})
            daten = json.loads(roh)
            if not isinstance(daten, dict):
                raise ValueError("Eingabe nicht lesbar.")
            return self.antwort(200, wege[weg](daten))
        except Konflikt as e:
            return self.antwort(409, {"fehler": str(e)})
        except (ValueError, json.JSONDecodeError) as e:
            return self.antwort(400, {"fehler": str(e)})
        except OSError as e:
            print(f"Fehler: {e}", file=sys.stderr)
            return self.antwort(500, {"fehler": f"Speichern ging nicht: {e}"})


def mac_wege(werk: Werk) -> dict:
    """POST-Wege der Aufnahme und Galerie, gleich auf dem Mac und auf dem Server (Jan 26.11.2026: die Domain ist ein
    Klon der Mac-Oberfläche). Auslösen und Kamera antworten auf dem Server mit „iPhone nicht verbunden“."""
    return {"/api/balken": werk.balken_speichern, "/api/vorschub": werk.vorschub, "/api/ausloesen": werk.ausloesen,
            "/api/einstellungen": werk.einstellen, "/api/massstab": werk.massstab, "/api/kontrolle": werk.kontrolle, "/api/form": werk.form_speichern,
            "/api/kamera": werk.kamera, "/api/zuschnitt": werk.zuschneiden, "/api/rand": werk.rand, "/api/serie": werk.serie,
            "/api/serie-neu": werk.serie_neu, "/api/serie-zurueck": werk.serie_zurueck, "/api/loeschen": werk.loeschen,
            "/api/zurueck": werk.zurueckholen, "/api/balken-weg": werk.balken_weg, "/api/lamelle": werk.lamelle_setzen,
            "/api/balken-zurueck": werk.balken_zurueck}


class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 64                      # Galerie und Bilderleiste holen viele Bilder auf einmal (vorher 5)
    modus_server = nur_tunnel = False
    schluessel: str | None = None
    mac_port = t.SERVER_PORT
    abholt = False
    zugang: "an.Zugang | None" = None              # eigene Anmeldung statt Caddy-Passwort (--anmeldung)
    cookie = "nl_sitzung"

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.abhol_schloss = threading.Lock()
        self.abgeholt: dict = {}                 # (Lauf, Balken) -> neue Objekte, schon eingefügt


def server_bauen(ordner: Path, adresse: str, port: int, modus_server: bool = False, python: Path | None = None,
                 host: str = z.HOST, schluessel: str | None = None, mac_port: int = t.SERVER_PORT,
                 ki_starter=None, anmeldung: Path | None = None, env: Path | None = None,
                 herkunft: str | None = None) -> Server:
    """anmeldung: Ordner für Konten und Sitzungen; dann meldet Neurolign selbst an (Passwort, Passkey) und glaubt
    X-Nutzer nicht mehr. Caddy darf dann kein basicauth mehr davor haben (docs/neurolign-anmeldung.md)."""
    server = Server((adresse, port), Anfrage)
    server.modus_server, server.host, server.schluessel, server.mac_port = modus_server, host, schluessel, mac_port
    server.herkunft = herkunft or f"https://{host}"
    if modus_server and anmeldung is not None:
        server.zugang = an.Zugang(anmeldung, host, server.herkunft, env)
        server.cookie = "__Host-nl" if server.herkunft.startswith("https://") else "nl_sitzung"
    server.werk = Werk(ordner, python)
    server.werk.port = server.server_address[1]
    if modus_server:                             # KI-Sicht rechnet hier, Ablage neben den Aufnahmen
        server.ki = ki.KiSicht(server.werk.kette, ordner.parent / "ki-sicht", python or Path(sys.executable),
                               Path(__file__).resolve().parent.parent / "vorlabel_claude.py", starter=ki_starter)
    if modus_server and server.werk.einst["letzte_nr"] < ERSTE_SERVER_NR:
        # Balken vom Server ab B501, die Fotobox auf dem Mac zählt ab B001: gleiche ID heißt nie zwei Balken
        server.werk.einst["letzte_nr"] = ERSTE_SERVER_NR
        server.werk.sichern()
    return server


def tunnel_eingang_bauen(werk: Werk, port: int, schluessel: str) -> Server:
    """Mac: zweiter Eingang nur auf 127.0.0.1 für den Tunnel vom Server, gleiche Ablage und gleiches Training."""
    eingang = Server(("127.0.0.1", port), Anfrage)
    eingang.nur_tunnel, eingang.schluessel, eingang.werk = True, schluessel, werk
    return eingang


def main() -> None:
    a = argparse.ArgumentParser(description="Neurolign: Aufnahme, Labeln, Training")
    a.add_argument("ordner", nargs="?", help="Ablage (Mac-Modus), Vorgabe ~/fehlstellenscan/aufnahmen")
    a.add_argument("--server", action="store_true", help="Servermodus hinter Caddy, nur 127.0.0.1")
    a.add_argument("--port", type=int)
    a.add_argument("--python", help="Python mit Pillow und opencv für den Zuschnitt")
    a.add_argument("--env", help=f".env mit {t.SCHLUESSEL_NAME} (Server und Mac)")
    a.add_argument("--anmeldung", action="store_true",
                   help="Server: eigene Anmeldung (Passwort, Passkey) statt Caddy-basicauth, Ablage neben den Aufnahmen")
    a.add_argument("--mac-port", type=int, default=t.SERVER_PORT, help="Server: Ende des Tunnels zum Mac")
    a.add_argument("--tunnel-port", type=int, help="Mac: Eingang für den Tunnel öffnen (Vorgabe aus, sonst 8766)")
    a.add_argument("--abgleich", help="Mac: Abgleichskript, holt vor jedem Training die Labels vom Server")
    a.add_argument("--still", action="store_true", help="Mac: keinen Browser öffnen (Start als Dienst)")
    w = a.parse_args()
    ordner = Path(w.ordner).expanduser() if w.ordner else Path.home() / "fehlstellenscan" / "aufnahmen"
    schluessel = t.schluessel_aus(Path(w.env).expanduser()) if w.env else None
    python = Path(w.python) if w.python else None
    if w.server:
        server = server_bauen(ordner, "127.0.0.1", w.port or 8796, True, python, schluessel=schluessel,
                              mac_port=w.mac_port, anmeldung=(ordner.parent / "zugang") if w.anmeldung else None,
                              env=Path(w.env).expanduser() if w.env else None)
        print(f"Neurolign (Server) auf 127.0.0.1:{server.werk.port}, Ablage {ordner}, Mac über "
              f"127.0.0.1:{w.mac_port}{'' if schluessel else ' (ohne Schlüssel: Training aus)'}", flush=True)
    else:
        server = server_bauen(ordner, "0.0.0.0", w.port or 8765, python=python)
        if w.abgleich:
            server.werk.abgleich = Path(w.abgleich).expanduser()
        print(f"Aufnahme läuft: http://localhost:{server.werk.port}\nFotos: {ordner}\nBeenden mit Strg+C", flush=True)
        if w.tunnel_port:
            if not schluessel:
                sys.exit(f"--tunnel-port braucht {t.SCHLUESSEL_NAME} in --env")
            eingang = tunnel_eingang_bauen(server.werk, w.tunnel_port, schluessel)
            threading.Thread(target=eingang.serve_forever, daemon=True).start()
            print(f"Eingang für den Server: 127.0.0.1:{w.tunnel_port}", flush=True)
        if sys.platform == "darwin" and not w.still:
            subprocess.Popen(["open", f"http://localhost:{server.werk.port}"])
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nBeendet.")


if __name__ == "__main__":
    main()
