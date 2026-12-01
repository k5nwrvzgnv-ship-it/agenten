"""Training vom Server aus, gerechnet auf Jans Mac (Jan 26.11.2026). Nur Bordmittel, läuft auf beiden Seiten.

Der Mac baut einen SSH-Tunnel zum Server auf (mac/neurolign_dienst.sh): Port 8797 auf dem Server führt zu Port 8766
auf dem Mac. Dort hört Neurolign (Mac-Modus) mit einem zweiten, schmalen Eingang, der nur die Trainingswege kennt und
nur Anfragen mit dem gemeinsamen Schlüssel annimmt (NEUROLIGN_TUNNEL_SCHLUESSEL in der .env auf beiden Seiten).
Der Server reicht /api/training, /api/modelle (Register), /api/abbrechen, /api/teil und /api/vorlabeln (Vorlabeln, docs/plan-vorlabeln.md)
dorthin weiter. Ist der Mac nicht da, antwortet er 503
mit {"mac": false}."""

import hmac
import http.client
import threading
import time
from pathlib import Path

SERVER_PORT = 8797          # auf dem Server, nur 127.0.0.1, Ende des Tunnels
MAC_PORT = 8766             # auf dem Mac, nur 127.0.0.1, schmaler Eingang
SCHLUESSEL_NAME = "NEUROLIGN_TUNNEL_SCHLUESSEL"
KOPF = "X-Tunnel"

# Wege, die durch den Tunnel dürfen: (Methode, Weg)
WEGE = {("GET", "/api/training"), ("GET", "/api/modelle"), ("POST", "/api/training"), ("POST", "/api/abbrechen"), ("POST", "/api/teil"),
        ("GET", "/api/vorlabeln"), ("POST", "/api/vorlabeln"), ("POST", "/api/vorlabeln-ab"),
        ("POST", "/api/vorlabeln-abbrechen")}


def schluessel_aus(env: Path | None) -> str | None:
    """Schlüssel aus einer .env-Datei (Zeile NAME=wert). None, wenn Datei oder Zeile fehlt oder der Wert zu kurz ist."""
    if env is None or not env.is_file():
        return None
    for zeile in env.read_text(encoding="utf-8").splitlines():
        name, gleich, wert = zeile.strip().partition("=")
        if gleich and name.strip() == SCHLUESSEL_NAME:
            wert = wert.strip().strip("'\"")
            return wert if len(wert) >= 20 else None
    return None


def erlaubt(methode: str, weg: str, kopf: str | None, schluessel: str | None) -> bool:
    """Für den Eingang auf dem Mac: nur bekannte Wege und nur mit dem richtigen Schlüssel."""
    if not schluessel or not kopf or (methode, weg) not in WEGE:
        return False
    return hmac.compare_digest(kopf.encode(), schluessel.encode())


# Schläft der Mac, hält sshd den Port oft noch offen: Verbindungen gehen auf, eine Antwort kommt nie. Ohne Merker
# wartete so jede Seite 15 s (Ladezeiten, Jan 01.12.2026). Nach einem Fehlschlag gilt der Mac als weg; ein Faden
# fragt alle PROBE_S im Hintergrund nach, bis er wieder antwortet. Seiten bekommen solange sofort 503. Spätestens nach
# MERKEN_S ohne Probe (Faden hängt) darf wieder eine echte Anfrage es versuchen.
MERKEN_S = 120
PROBE_S = 15
LESEN_S = 8                 # GET (Stand, Modelle) antwortet der Mac sonst in unter 2 s
_weg_bis: dict[int, float] = {}
_probe: set[int] = set()
_weg_schloss = threading.Lock()
NICHT_DA = b'{"fehler": "Mac nicht erreichbar.", "mac": false}'


def mac_weg(port: int = SERVER_PORT, uhr=time.monotonic) -> bool:
    with _weg_schloss:
        return _weg_bis.get(port, 0) > uhr()


def _merken(port: int, weg: bool, uhr=time.monotonic, schluessel: str | None = None) -> None:
    with _weg_schloss:
        if not weg:
            _weg_bis.pop(port, None)
            return
        _weg_bis[port] = uhr() + MERKEN_S
        if schluessel is None or port in _probe:
            return
        _probe.add(port)
    threading.Thread(target=_proben, args=(port, schluessel), daemon=True).start()


def _proben(port: int, schluessel: str) -> None:
    try:
        while mac_weg(port):
            time.sleep(PROBE_S)
            v = http.client.HTTPConnection("127.0.0.1", port, timeout=LESEN_S)
            try:
                v.request("GET", "/api/training", headers={"Host": "localhost", KOPF: schluessel, "X-Nutzer": "server"})
                v.getresponse().read()
                _merken(port, False)
            except (OSError, http.client.HTTPException):
                with _weg_schloss:
                    _weg_bis[port] = time.monotonic() + MERKEN_S
            finally:
                v.close()
    finally:
        with _weg_schloss:
            _probe.discard(port)


def weiterreichen(methode: str, weg: str, koerper: bytes | None, schluessel: str | None, nutzer: str,
                  port: int = SERVER_PORT, zeit: float | None = None) -> tuple[int, bytes]:
    """Anfrage an den Mac weitergeben. (Status, JSON-Körper). Mac nicht erreichbar: 503, sofort, solange der letzte
    Fehlschlag keine MERKEN_S her ist."""
    if not schluessel:
        return 503, b'{"fehler": "Tunnel zum Mac nicht eingerichtet.", "mac": false}'
    if mac_weg(port):
        return 503, NICHT_DA
    v = http.client.HTTPConnection("127.0.0.1", port, timeout=zeit or (LESEN_S if methode == "GET" else 15))
    try:
        v.request(methode, weg, body=koerper, headers={
            "Host": "localhost", KOPF: schluessel, "X-Aufnahme": "1", "X-Nutzer": nutzer,
            "Content-Type": "application/json"})
        a = v.getresponse()
        antwort = a.status, a.read()
        _merken(port, False)
        return antwort
    except (OSError, http.client.HTTPException):
        _merken(port, True, schluessel=schluessel)
        return 503, NICHT_DA
    finally:
        v.close()
