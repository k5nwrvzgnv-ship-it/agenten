"""KI-Sicht: Vorlabeln mit Claude auf dem Server, ohne Mac (Jan 28.11.2026). In der Oberfläche heißt es nur
„KI-Sicht“. Gerechnet wird in vorlabel_claude.py --auftrag (eigener Prozess in einem systemd-Scope mit
Speichergrenze, Claude über Jans Login nur für diesen Lauf). Hier: Auswahl der Fotos, Kostenschätzung, Start nach
Bestätigung, Stand für die Seite, Einfügen fertiger Balken (Kette.vorlabel_einfuegen) und Abbrechen. Nur Bordmittel
(server.py lädt das Modul auch auf dem Mac). Getestet in tests/test_kisicht.py.

Ablage je Lauf: <ausgabe>/<id>/auftrag.json (vom Server), stand.json (vom Rechenprozess), ergebnis/<Balken>.json
(vom Rechenprozess), eingefuegt.json (vom Server: Balken -> neue Objekte). So geht nach einem Neustart des Diensts
nichts doppelt hinein und ein noch laufender Prozess wird weiter abgeholt."""

import json
import os
import re
import signal
import subprocess
import threading
import time
from datetime import datetime
from pathlib import Path

if __package__:
    from . import kacheln as kc
    from . import klassen as kl
    from . import vorlabeln as vl
else:
    import kacheln as kc
    import klassen as kl
    import vorlabeln as vl

NAME = "KI-Sicht"
QUELLE = "ki-sicht"                   # q der Vorlabel
USD_JE_FOTO = 0.08                    # Startwert, bis es eigene Läufe gibt (4 Fotos je claude-Lauf, Opus)
USD_JE_FOTO_KACHELN = 0.25            # mit Kacheln für Risse (29.11.2026 gemessen: 0,08 ganzes Foto + 0,17 Kacheln)
TOLERANZ = 0.05                       # so viel darf die neue Schätzung über der bestätigten liegen
SPEICHER = "1500M"                    # Grenze des Rechenprozesses (claude -p und opencv)
LAUFEND = ("rechnen",)
ABHOLEN_S = 3
MAX_FOTOS = 2000


def lebt(pid) -> bool:
    if not isinstance(pid, int) or pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def lesen(pfad: Path, vorgabe=None):
    try:
        return json.loads(pfad.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return vorgabe


def schreiben(pfad: Path, daten) -> None:
    tmp = pfad.with_name(pfad.name + ".tmp")
    tmp.write_text(json.dumps(daten, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, pfad)


def je_foto(ausgabe: Path, kacheln: bool = False) -> float:
    """Kosten je Foto aus fertigen Läufen gleicher Art (stand.json: usd, fotos_fertig, kacheln), sonst Startwert.
    Läufe mit und ohne Kacheln kosten verschieden und zählen getrennt."""
    usd = fotos = 0.0
    for p in ausgabe.glob("*/stand.json"):
        s = lesen(p, {})
        if (isinstance(s, dict) and bool(s.get("kacheln")) == kacheln
                and (s.get("fotos_fertig") or 0) > 0 and (s.get("usd") or 0) > 0):
            usd, fotos = usd + float(s["usd"]), fotos + s["fotos_fertig"]
    return round(usd / fotos, 4) if fotos else (USD_JE_FOTO_KACHELN if kacheln else USD_JE_FOTO)


def mit_kacheln(klassen: dict, auftrag: dict) -> bool:
    """Wird in diesem Lauf nach Rissen mit Kacheln gesucht (Rissklasse aktiv und gewählt)?"""
    return kc.riss_gewaehlt(klassen, auftrag.get("klassen"))


def eingaben_pruefen(daten: dict, aktive: set[int]) -> dict:
    """Balken, Fotos, Prüfbalken und die Menü-Einstellungen (vorlabeln.einstellungen_pruefen)."""
    if not isinstance(daten, dict):
        raise ValueError("Eingabe nicht lesbar.")
    balken, namen = daten.get("balken"), daten.get("fotos") or []
    if not isinstance(balken, list) or not 1 <= len(balken) <= 200 or not all(
            isinstance(b, str) and re.fullmatch(r"B\d{3,6}", b) for b in balken):
        raise ValueError("Welche Balken?")
    if not isinstance(namen, list) or len(namen) > MAX_FOTOS or not all(isinstance(n, str) for n in namen):
        raise ValueError("Welche Fotos?")
    return {"balken": list(dict.fromkeys(balken)), "fotos": namen,
            **vl.einstellungen_pruefen(daten, aktive)}


def auswahl(kette, auftrag: dict) -> dict[str, dict]:
    """Je Balken: Status (wartet, leer, fehler) und Fotonamen, wie beim Modell-Vorlabeln: alle Balken, auch Prüf- und
    Testbalken (Jan 28.11.2026), Fotos wie im Labeln gezeigt (ohne leere und doppelte)."""
    ids = set(kette.ids())
    ergebnis = {}
    for b in auftrag["balken"]:
        if b not in ids:
            ergebnis[b] = {"status": "fehler", "fehler": "Diesen Balken gibt es nicht.", "fotos": []}
            continue
        fs = [f["name"] for f in kette.gezeigt(kette.lesen(b))
              if not auftrag["fotos"] or f["name"] in auftrag["fotos"]]
        ergebnis[b] = {"status": "wartet" if fs else "leer", "fotos": fs}
    return ergebnis


def schaetzung(wahl: dict[str, dict], usd_je_foto: float) -> dict:
    n = sum(len(e["fotos"]) for e in wahl.values())
    return {"fotos": n, "usd": round(n * usd_je_foto, 2), "je_foto": usd_je_foto}


def befehl(python: Path, skript: Path, ordner: Path, scope: bool = True) -> list[str]:
    """Rechenprozess, mit scope in einem eigenen systemd-Scope mit Speichergrenze (stirbt allein, wenn zu groß)."""
    roh = [str(python), str(skript), "--auftrag", str(ordner)]
    if not scope:
        return roh
    return ["systemd-run", "--user", "--scope", "--quiet", "--collect", f"--unit=fehlstellenscan-kisicht-{ordner.name}",
            "-p", f"MemoryMax={SPEICHER}", "-p", "MemorySwapMax=0", *roh]


def fuer_seite(auftrag: dict, stand: dict | None, eingefuegt: dict, lebendig: bool) -> dict:
    """Lauf im Format des Modell-Vorlabelns (vorlabeln.js): fertig heißt eingefügt."""
    stand = stand or {}
    status = stand.get("status", "rechnen")
    if status in LAUFEND and not lebendig:
        status, stand = "fehler", {**stand, "fehler": stand.get("fehler") or "Rechenprozess beendet."}
    balken = {}
    for b, e in auftrag["wahl"].items():
        s = {**e, **(stand.get("balken") or {}).get(b, {})}
        x = {"status": s["status"]}
        if s.get("fehler"):
            x["fehler"] = str(s["fehler"])[-300:]
        if s["status"] == "fertig":
            if b in eingefuegt:
                x["neu"] = eingefuegt[b]
            else:
                x["status"], x["n"], x["m"] = "rechnen", len(e["fotos"]), len(e["fotos"])
        elif s["status"] == "rechnen":
            x["n"], x["m"] = s.get("n", 0), s.get("m", len(e["fotos"]))
        if status not in LAUFEND and s["status"] in ("wartet", "rechnen"):
            x["status"] = "abgebrochen" if status == "abgebrochen" else "fehler"
        balken[b] = x
    if status == "fertig" and any(x["status"] == "rechnen" for x in balken.values()):
        status = "rechnen"                      # noch nicht alles eingefügt
    return {"id": auftrag["id"], "modell": NAME, "ki": True, "status": status, "fehler": stand.get("fehler", ""),
            "usd": round(float(stand.get("usd") or 0), 2), "schaetzung": auftrag["schaetzung"], "balken": balken}


def starten_mit_log(b: list[str], log: Path) -> subprocess.Popen:
    with open(log, "ab") as f:
        return subprocess.Popen(b, stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                start_new_session=True)


class KiSicht:
    """Ein Lauf auf einmal. starter(befehl, log) -> Popen (für Tests ersetzbar), log: Datei für die Ausgabe."""

    def __init__(self, kette, ausgabe: Path, python: Path, skript: Path, scope: bool = True, starter=None):
        self.kette, self.ausgabe, self.python, self.skript, self.scope = kette, ausgabe, python, skript, scope
        self.starter = starter or starten_mit_log
        self.schloss = threading.RLock()
        self.prozess: subprocess.Popen | None = None
        self.ordner: Path | None = None
        self.abholt = False
        self._fortsetzen()

    # ------------------------------------------------------ Lauf und Ablage
    def _fortsetzen(self) -> None:
        """Nach einem Neustart: letzten Lauf wieder aufnehmen und, wenn er noch rechnet, weiter abholen."""
        laeufe = sorted(p.parent for p in self.ausgabe.glob("*/auftrag.json")) if self.ausgabe.exists() else []
        if laeufe:
            self.ordner = laeufe[-1]
            if self._laeuft():
                self._abholen_starten()

    def _auftrag(self) -> dict | None:
        return lesen(self.ordner / "auftrag.json") if self.ordner else None

    def _stand(self) -> dict:
        return lesen(self.ordner / "stand.json", {}) if self.ordner else {}

    def _eingefuegt(self) -> dict:
        return lesen(self.ordner / "eingefuegt.json", {}) if self.ordner else {}

    def _lebendig(self) -> bool:
        if self.prozess is not None:
            return self.prozess.poll() is None
        return lebt(self._stand().get("pid"))

    def _laeuft(self) -> bool:
        if not self.ordner:
            return False
        s = self._stand()
        if s.get("status", "rechnen") in LAUFEND and self._lebendig():
            return True
        a, e = self._auftrag() or {}, self._eingefuegt()
        return s.get("status") == "fertig" and any(
            (s.get("balken") or {}).get(b, {}).get("status") == "fertig" and b not in e for b in a.get("wahl", {}))

    def lauf(self) -> dict | None:
        with self.schloss:
            a = self._auftrag()
            if not a:
                return None
            return fuer_seite(a, self._stand(), self._eingefuegt(), self._lebendig())

    # ------------------------------------------------------ Wege
    def schaetzen(self, daten: dict) -> dict:
        auftrag = eingaben_pruefen(daten, kl.aktive_ids(self.kette.klassen()))
        wahl = auswahl(self.kette, auftrag)
        kacheln = mit_kacheln(self.kette.klassen(), auftrag)
        return schaetzung(wahl, je_foto(self.ausgabe, kacheln)) | {"balken": {b: len(e["fotos"]) for b, e in wahl.items()}}

    def starten(self, daten: dict, von: str | None = None) -> dict:
        """Nur mit bestätigter Schätzung (usd aus schaetzen): liegt die neue höher, startet nichts."""
        bestaetigt = daten.get("usd") if isinstance(daten, dict) else None
        if isinstance(bestaetigt, bool) or not isinstance(bestaetigt, (int, float)):
            raise ValueError("Kosten erst bestätigen.")
        with self.schloss:
            if self._laeuft():
                raise ValueError("Es läuft schon ein Vorlabeln mit KI-Sicht.")
            auftrag = eingaben_pruefen(daten, kl.aktive_ids(self.kette.klassen()))
            wahl = auswahl(self.kette, auftrag)
            kacheln = mit_kacheln(self.kette.klassen(), auftrag)
            s = schaetzung(wahl, je_foto(self.ausgabe, kacheln))
            if not s["fotos"]:
                raise ValueError("Keine Fotos zum Vorlabeln.")
            if s["usd"] > bestaetigt * (1 + TOLERANZ) + 0.01:
                raise ValueError(f"Die Schätzung ist inzwischen höher ({s['usd']:.2f} $), bitte neu bestätigen.")
            lauf_id = datetime.now().strftime("%Y%m%d-%H%M%S")
            ordner = self.ausgabe / lauf_id
            ordner.mkdir(parents=True, exist_ok=False)
            schreiben(ordner / "auftrag.json", {**auftrag, "id": lauf_id, "von": von, "schaetzung": s,
                                                "bestaetigt_usd": bestaetigt, "quelle": QUELLE, "wahl": wahl})
            schreiben(ordner / "stand.json", {"status": "rechnen", "usd": 0, "fotos_fertig": 0, "kacheln": kacheln,
                                              "balken": {}})
            schreiben(ordner / "eingefuegt.json", {})
            self.ordner = ordner
            self.prozess = self.starter(befehl(self.python, self.skript, ordner, self.scope), ordner / "lauf.log")
            self._abholen_starten()
            return self.lauf()

    def abbrechen(self, daten: dict | None = None) -> dict:
        with self.schloss:
            if not self.ordner or self._stand().get("status", "rechnen") not in LAUFEND or not self._lebendig():
                raise ValueError("Es läuft kein Vorlabeln mit KI-Sicht.")
            pid = self.prozess.pid if self.prozess else self._stand().get("pid")
            try:
                os.killpg(pid, signal.SIGTERM)
            except (ProcessLookupError, PermissionError, TypeError):
                pass
            if self.prozess:
                try:
                    self.prozess.wait(10)
                except subprocess.TimeoutExpired:
                    os.killpg(pid, signal.SIGKILL)
            schreiben(self.ordner / "stand.json", {**self._stand(), "status": "abgebrochen"})
            return self.lauf()

    # ------------------------------------------------------ Einfügen fertiger Balken
    def abholen(self) -> int:
        """Fertige, noch nicht eingefügte Balken in die Labels. Gibt die Zahl eingefügter Balken zurück."""
        with self.schloss:
            if not self.ordner:
                return 0
            s, e, a = self._stand(), self._eingefuegt(), self._auftrag() or {}
            zahl = 0
            for b in a.get("wahl", {}):
                if (s.get("balken") or {}).get(b, {}).get("status") != "fertig" or b in e:
                    continue
                ergebnis = lesen(self.ordner / "ergebnis" / f"{b}.json")
                try:
                    e[b] = self.kette.vorlabel_einfuegen(ergebnis, "vorlabel", a.get("klassen"))["neu"]
                except (ValueError, OSError) as x:
                    print(f"KI-Sicht {b} nicht eingefügt: {x}", flush=True)
                    s["balken"][b] = {**s["balken"][b], "status": "fehler", "fehler": f"Einfügen ging nicht: {x}"}
                    schreiben(self.ordner / "stand.json", s)
                    continue
                schreiben(self.ordner / "eingefuegt.json", e)
                zahl += 1
            return zahl

    def _abholen_starten(self) -> None:
        if self.abholt:
            return
        self.abholt = True

        def schleife():
            try:
                while True:
                    time.sleep(ABHOLEN_S)
                    self.abholen()
                    with self.schloss:
                        if not self._laeuft():
                            if self.prozess is not None and self.prozess.poll() is None:
                                continue
                            self.abholen()
                            break
            finally:
                self.abholt = False
        threading.Thread(target=schleife, daemon=True).start()
