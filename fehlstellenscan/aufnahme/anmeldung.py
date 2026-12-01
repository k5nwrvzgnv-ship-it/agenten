"""Anmeldung für Neurolign ohne Caddy-Passwortfenster (Jan 01.12.2026: „Face Scanner als Log-in“). Reine Logik, nur
Bordmittel, getestet in tests/test_anmeldung.py.

Zwei Wege:
- Passwort je Person (scrypt), Startwerte aus der .env (NEUROLIGN_PASSWORT_JAN, _HENRI, _FELIX), also dieselben
  Passwörter wie bisher bei Caddy.
- Passkey (WebAuthn) mit dem Gerät: Face ID am iPhone, Touch ID am Mac, Windows Hello. Das Gesicht verlässt das Gerät
  nie, der Server kennt nur den öffentlichen Schlüssel. Eingerichtet wird er nach einer Anmeldung mit Passwort.
  Geprüft werden ES256 (P-256, Apple, Android, Chrome) und RS256 (Windows Hello), beides hier von Hand, weil das
  Bordmittel-Python keine Signaturprüfung hat. Nur Prüfen, nie Signieren: keine geheimen Schlüssel im Spiel.

Sitzung: Zufallswert im Cookie, gespeichert wird nur sein SHA-256. 30 Tage, verlängert sich bei Benutzung.
Ablage: ein Ordner mit konten.json und sitzungen.json (beide 0600), nie im Repo."""

import base64
import hashlib
import hmac
import json
import os
import secrets
import threading
import time
from pathlib import Path

NUTZER = ("jan", "henri", "felix")
COOKIE = "nl_sitzung"
SITZUNG_S = 30 * 24 * 3600
VERLAENGERN_S = 24 * 3600                  # erst nach einem Tag neu schreiben, sonst schreibt jede Anfrage die Datei
HERAUSFORDERUNG_S = 180
FEHLVERSUCHE = 8                           # je Name und je Adresse in FEHL_FENSTER_S
FEHL_FENSTER_S = 15 * 60
SCRYPT = {"n": 2 ** 14, "r": 8, "p": 1}

# Flags in authenticatorData (WebAuthn §6.1)
UP, UV, AT = 0x01, 0x04, 0x40


class Abgelehnt(ValueError):
    """Anmeldung oder Passkey abgelehnt. Der Text geht so an die Seite."""


# ---------------------------------------------------------------- base64url
def b64u(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def unb64u(s: str) -> bytes:
    if not isinstance(s, str) or len(s) > 20000:
        raise Abgelehnt("Daten nicht lesbar.")
    try:
        return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))
    except (ValueError, TypeError) as e:
        raise Abgelehnt("Daten nicht lesbar.") from e


# ---------------------------------------------------------------- CBOR (nur was WebAuthn braucht, RFC 8949)
def cbor_lesen(daten: bytes, pos: int = 0, tiefe: int = 0):
    """(Wert, neue Position). Ganzzahlen, Bytes, Text, Listen, Maps, true/false/null. Sonst Abgelehnt."""
    if tiefe > 8:
        raise Abgelehnt("CBOR zu tief.")
    if pos >= len(daten):
        raise Abgelehnt("CBOR zu kurz.")
    kopf = daten[pos]
    art, info = kopf >> 5, kopf & 31
    pos += 1
    if info < 24:
        wert = info
    elif info in (24, 25, 26, 27):
        n = 1 << (info - 24)
        if pos + n > len(daten):
            raise Abgelehnt("CBOR zu kurz.")
        wert = int.from_bytes(daten[pos:pos + n], "big")
        pos += n
    else:
        raise Abgelehnt("CBOR mit unbestimmter Länge wird nicht gelesen.")
    if art == 0:
        return wert, pos
    if art == 1:
        return -1 - wert, pos
    if art in (2, 3):
        if pos + wert > len(daten):
            raise Abgelehnt("CBOR zu kurz.")
        roh = daten[pos:pos + wert]
        pos += wert
        if art == 2:
            return roh, pos
        try:
            return roh.decode("utf-8"), pos
        except UnicodeDecodeError as e:
            raise Abgelehnt("CBOR-Text kaputt.") from e
    if art == 4:
        if wert > 1000:
            raise Abgelehnt("CBOR-Liste zu lang.")
        liste = []
        for _ in range(wert):
            x, pos = cbor_lesen(daten, pos, tiefe + 1)
            liste.append(x)
        return liste, pos
    if art == 5:
        if wert > 1000:
            raise Abgelehnt("CBOR-Map zu lang.")
        m = {}
        for _ in range(wert):
            s, pos = cbor_lesen(daten, pos, tiefe + 1)
            if isinstance(s, (list, dict)):
                raise Abgelehnt("CBOR-Schlüssel nicht erlaubt.")
            m[s], pos = cbor_lesen(daten, pos, tiefe + 1)
        return m, pos
    if art == 7 and info in (20, 21, 22):
        return {20: False, 21: True, 22: None}[info], pos
    raise Abgelehnt("CBOR-Typ nicht unterstützt.")


def cbor_ganz(daten: bytes):
    wert, pos = cbor_lesen(daten)
    if pos != len(daten):
        raise Abgelehnt("CBOR mit Rest.")
    return wert


# ---------------------------------------------------------------- P-256 (ES256), nur Prüfen
P = 0xffffffff00000001000000000000000000000000ffffffffffffffffffffffff
A = P - 3
B = 0x5ac635d8aa3a93e7b3ebbd55769886bc651d06b0cc53b0f63bce3c3e27d2604b
N = 0xffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551
G = (0x6b17d1f2e12c4247f8bce6e563a440f277037d812deb33a0f4a13945d898c296,
     0x4fe342e2fe1a7f9b8ee7eb4a7c0f9e162bce33576b315ececbb6406837bf51f5)


def auf_kurve(q) -> bool:
    x, y = q
    return 0 <= x < P and 0 <= y < P and (y * y - (x * x * x + A * x + B)) % P == 0


# Jacobi-Koordinaten (X, Y, Z), Unendlich = Z 0: ohne Kehrwert je Schritt
def _dop(q):
    x, y, z = q
    if z == 0 or y == 0:
        return (1, 1, 0)
    yy = y * y % P
    s = 4 * x * yy % P
    zz = z * z % P
    m = 3 * (x - zz) * (x + zz) % P               # a = -3
    x3 = (m * m - 2 * s) % P
    return x3, (m * (s - x3) - 8 * yy * yy) % P, 2 * y * z % P


def _add(q, r):
    if q[2] == 0:
        return r
    if r[2] == 0:
        return q
    x1, y1, z1 = q
    x2, y2, z2 = r
    z1z1, z2z2 = z1 * z1 % P, z2 * z2 % P
    u1, u2 = x1 * z2z2 % P, x2 * z1z1 % P
    s1, s2 = y1 * z2 * z2z2 % P, y2 * z1 * z1z1 % P
    if u1 == u2:
        return _dop(q) if s1 == s2 else (1, 1, 0)
    h, rr = (u2 - u1) % P, (s2 - s1) % P
    hh = h * h % P
    hhh = h * hh % P
    v = u1 * hh % P
    x3 = (rr * rr - hhh - 2 * v) % P
    return x3, (rr * (v - x3) - s1 * hhh) % P, h * z1 * z2 % P


def _mal2(k1: int, q1, k2: int, q2):
    """k1*q1 + k2*q2 (Shamir), Punkte affin. Ergebnis affin oder None (Unendlich)."""
    j1, j2 = (q1[0], q1[1], 1), (q2[0], q2[1], 1)
    beide = _add(j1, j2)
    r = (1, 1, 0)
    for i in range(max(k1.bit_length(), k2.bit_length()) - 1, -1, -1):
        r = _dop(r)
        b1, b2 = (k1 >> i) & 1, (k2 >> i) & 1
        if b1 and b2:
            r = _add(r, beide)
        elif b1:
            r = _add(r, j1)
        elif b2:
            r = _add(r, j2)
    if r[2] == 0:
        return None
    zi = pow(r[2], -1, P)
    return r[0] * zi * zi % P, r[1] * zi * zi * zi % P


def der_signatur(sig: bytes) -> tuple[int, int]:
    """ECDSA-Signatur in DER (SEQUENCE aus zwei INTEGER), streng gelesen."""
    def integer(pos):
        if pos + 2 > len(sig) or sig[pos] != 0x02:
            raise Abgelehnt("Signatur nicht lesbar.")
        n = sig[pos + 1]
        if n == 0 or n > 33 or pos + 2 + n > len(sig):
            raise Abgelehnt("Signatur nicht lesbar.")
        roh = sig[pos + 2:pos + 2 + n]
        if roh[0] & 0x80 or (n > 1 and roh[0] == 0 and not roh[1] & 0x80):
            raise Abgelehnt("Signatur nicht lesbar.")
        return int.from_bytes(roh, "big"), pos + 2 + n
    if len(sig) < 8 or sig[0] != 0x30 or sig[1] != len(sig) - 2:
        raise Abgelehnt("Signatur nicht lesbar.")
    r, pos = integer(2)
    s, pos = integer(pos)
    if pos != len(sig):
        raise Abgelehnt("Signatur nicht lesbar.")
    return r, s


def es256_pruefen(q: tuple[int, int], nachricht: bytes, sig: bytes) -> bool:
    if not auf_kurve(q):
        return False
    try:
        r, s = der_signatur(sig)
    except Abgelehnt:
        return False
    if not (1 <= r < N and 1 <= s < N):
        return False
    e = int.from_bytes(hashlib.sha256(nachricht).digest(), "big")
    w = pow(s, -1, N)
    x = _mal2(e * w % N, G, r * w % N, q)
    return x is not None and x[0] % N == r


# ---------------------------------------------------------------- RSA PKCS#1 v1.5 mit SHA-256 (RS256), nur Prüfen
SHA256_INFO = bytes.fromhex("3031300d060960864801650304020105000420")


def rs256_pruefen(n: int, e: int, nachricht: bytes, sig: bytes) -> bool:
    k = (n.bit_length() + 7) // 8
    if n.bit_length() < 2048 or e < 3 or e % 2 == 0 or len(sig) != k:
        return False
    s = int.from_bytes(sig, "big")
    if s >= n:
        return False
    t = SHA256_INFO + hashlib.sha256(nachricht).digest()
    erwartet = b"\x00\x01" + b"\xff" * (k - len(t) - 3) + b"\x00" + t
    return hmac.compare_digest(pow(s, e, n).to_bytes(k, "big"), erwartet)


# ---------------------------------------------------------------- COSE-Schlüssel und WebAuthn
def cose_schluessel(m) -> dict:
    """COSE-Map -> gespeicherter Schlüssel {"alg": -7, "x", "y"} oder {"alg": -257, "n", "e"} (Zahlen als Hex)."""
    if not isinstance(m, dict):
        raise Abgelehnt("Schlüssel nicht lesbar.")
    if m.get(1) == 2 and m.get(3) == -7 and m.get(-1) == 1:
        x, y = m.get(-2), m.get(-3)
        if not (isinstance(x, bytes) and isinstance(y, bytes) and len(x) == len(y) == 32):
            raise Abgelehnt("Schlüssel nicht lesbar.")
        q = (int.from_bytes(x, "big"), int.from_bytes(y, "big"))
        if not auf_kurve(q):
            raise Abgelehnt("Schlüssel liegt nicht auf der Kurve.")
        return {"alg": -7, "x": format(q[0], "x"), "y": format(q[1], "x")}
    if m.get(1) == 3 and m.get(3) == -257:
        n, e = m.get(-1), m.get(-2)
        if not (isinstance(n, bytes) and isinstance(e, bytes)) or len(n) < 256 or len(e) > 8:
            raise Abgelehnt("Schlüssel nicht lesbar.")
        return {"alg": -257, "n": n.hex(), "e": int.from_bytes(e, "big")}
    raise Abgelehnt("Dieses Gerät nutzt ein Verfahren, das Neurolign nicht kennt.")


def signatur_ok(schluessel: dict, nachricht: bytes, sig: bytes) -> bool:
    if schluessel.get("alg") == -7:
        return es256_pruefen((int(schluessel["x"], 16), int(schluessel["y"], 16)), nachricht, sig)
    if schluessel.get("alg") == -257:
        return rs256_pruefen(int(schluessel["n"], 16), int(schluessel["e"]), nachricht, sig)
    return False


def client_daten(roh: bytes, art: str, herausforderung: bytes, herkunft: str) -> None:
    try:
        c = json.loads(roh)
    except (ValueError, UnicodeDecodeError) as e:
        raise Abgelehnt("Antwort des Geräts nicht lesbar.") from e
    if not isinstance(c, dict) or c.get("type") != art:
        raise Abgelehnt("Falsche Art der Antwort.")
    if not hmac.compare_digest(str(c.get("challenge", "")).encode(), b64u(herausforderung).encode()):
        raise Abgelehnt("Anfrage abgelaufen, bitte neu.")
    if c.get("origin") != herkunft:
        raise Abgelehnt("Falsche Adresse.")
    if c.get("crossOrigin"):
        raise Abgelehnt("Falsche Adresse.")


def auth_daten(roh: bytes, rp_id: str) -> dict:
    """authenticatorData lesen und prüfen: gehört zu dieser Adresse, Person anwesend und am Gerät bestätigt."""
    if len(roh) < 37:
        raise Abgelehnt("Antwort des Geräts zu kurz.")
    if not hmac.compare_digest(roh[:32], hashlib.sha256(rp_id.encode()).digest()):
        raise Abgelehnt("Passkey gehört zu einer anderen Adresse.")
    flags = roh[32]
    if not flags & UP or not flags & UV:
        raise Abgelehnt("Gerät hat die Person nicht bestätigt (Face ID, Touch ID oder PIN).")
    d = {"flags": flags, "zaehler": int.from_bytes(roh[33:37], "big")}
    if flags & AT:
        if len(roh) < 55:
            raise Abgelehnt("Antwort des Geräts zu kurz.")
        n = int.from_bytes(roh[53:55], "big")
        if n == 0 or n > 1023 or len(roh) < 55 + n + 1:
            raise Abgelehnt("Kennung des Passkeys nicht lesbar.")
        d["id"] = roh[55:55 + n]
        schluessel, _ = cbor_lesen(roh, 55 + n)
        d["schluessel"] = cose_schluessel(schluessel)
    return d


def registrierung_pruefen(antwort: dict, herausforderung: bytes, herkunft: str, rp_id: str) -> dict:
    """Antwort von navigator.credentials.create (Felder base64url). Ergebnis: {"id", "schluessel", "zaehler"}.
    Bescheinigung (attestation) wird nicht verlangt ("none"): wir vertrauen dem Gerät der angemeldeten Person."""
    if not isinstance(antwort, dict):
        raise Abgelehnt("Antwort des Geräts nicht lesbar.")
    client_daten(unb64u(antwort.get("clientDataJSON", "")), "webauthn.create", herausforderung, herkunft)
    obj = cbor_ganz(unb64u(antwort.get("attestationObject", "")))
    if not isinstance(obj, dict) or not isinstance(obj.get("authData"), bytes):
        raise Abgelehnt("Antwort des Geräts nicht lesbar.")
    d = auth_daten(obj["authData"], rp_id)
    if "id" not in d:
        raise Abgelehnt("Gerät hat keinen Passkey angelegt.")
    if antwort.get("id") and unb64u(antwort["id"]) != d["id"]:
        raise Abgelehnt("Kennung des Passkeys passt nicht.")
    return {"id": b64u(d["id"]), "schluessel": d["schluessel"], "zaehler": d["zaehler"]}


def anmeldung_pruefen(antwort: dict, schluessel: dict, zaehler_alt: int, herausforderung: bytes, herkunft: str,
                      rp_id: str) -> int:
    """Antwort von navigator.credentials.get prüfen. Ergebnis: neuer Zähler. Ein Zähler, der nicht steigt (außer 0 bei
    Geräten ohne Zähler wie iCloud-Passkeys), deutet auf einen kopierten Schlüssel: abgelehnt."""
    if not isinstance(antwort, dict):
        raise Abgelehnt("Antwort des Geräts nicht lesbar.")
    roh_client = unb64u(antwort.get("clientDataJSON", ""))
    client_daten(roh_client, "webauthn.get", herausforderung, herkunft)
    roh_auth = unb64u(antwort.get("authenticatorData", ""))
    d = auth_daten(roh_auth, rp_id)
    if not signatur_ok(schluessel, roh_auth + hashlib.sha256(roh_client).digest(), unb64u(antwort.get("signature", ""))):
        raise Abgelehnt("Signatur stimmt nicht.")
    if (d["zaehler"] or zaehler_alt) and d["zaehler"] <= zaehler_alt:
        raise Abgelehnt("Passkey-Zähler läuft rückwärts. Passkey neu einrichten.")
    return d["zaehler"]


# ---------------------------------------------------------------- Passwörter
def pw_hash(pw: str, salz: bytes | None = None) -> str:
    salz = salz or secrets.token_bytes(16)
    h = hashlib.scrypt(pw.encode(), salt=salz, dklen=32, maxmem=64 * 1024 * 1024, **SCRYPT)
    return f"scrypt${SCRYPT['n']}${SCRYPT['r']}${SCRYPT['p']}${b64u(salz)}${b64u(h)}"


def pw_ok(pw: str, gespeichert: str) -> bool:
    try:
        art, n, r, p, salz, h = gespeichert.split("$")
        if art != "scrypt":
            return False
        neu = hashlib.scrypt(pw.encode(), salt=unb64u(salz), n=int(n), r=int(r), p=int(p), dklen=32,
                             maxmem=64 * 1024 * 1024)
    except (ValueError, Abgelehnt):
        return False
    return hmac.compare_digest(neu, unb64u(h))


_ERSATZ: list[str] = []


def _ersatz() -> str:
    """Fester Hash für unbekannte Namen, einmal berechnet: gleich viel Rechenzeit wie ein echtes Konto."""
    if not _ERSATZ:
        _ERSATZ.append(pw_hash("ersatz", b"0" * 16))
    return _ERSATZ[0]


def passwoerter_aus_env(env: Path | None) -> dict[str, str]:
    """NEUROLIGN_PASSWORT_<NAME>=... aus der .env, nur bekannte Namen."""
    if env is None or not env.is_file():
        return {}
    erg = {}
    for zeile in env.read_text(encoding="utf-8").splitlines():
        name, gleich, wert = zeile.strip().partition("=")
        if gleich and name.strip().startswith("NEUROLIGN_PASSWORT_"):
            wer = name.strip()[len("NEUROLIGN_PASSWORT_"):].lower()
            wert = wert.strip().strip("'\"")
            if wer in NUTZER and wert:
                erg[wer] = wert
    return erg


def geraet_name(agent: str | None) -> str:
    """Kurzer Name fürs Gerät aus dem User-Agent (nur zur Anzeige in der Passkey-Liste)."""
    a = agent or ""
    for muster, name in (("iPhone", "iPhone"), ("iPad", "iPad"), ("Android", "Android"), ("Macintosh", "Mac"),
                         ("Windows", "Windows"), ("Linux", "Linux")):
        if muster in a:
            for b, bn in (("Edg/", "Edge"), ("Firefox/", "Firefox"), ("Chrome/", "Chrome"), ("Safari/", "Safari")):
                if b in a:
                    return f"{name} · {bn}"
            return name
    return "Gerät"


# ---------------------------------------------------------------- Ablage
def _schreiben(pfad: Path, daten) -> None:
    tmp = pfad.with_name(pfad.name + ".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(daten, f, ensure_ascii=False, indent=1)
    os.replace(tmp, pfad)


class Zugang:
    """Konten, Passkeys, Sitzungen und offene Herausforderungen. Threadsicher. uhr ist für Tests austauschbar."""

    def __init__(self, ordner: Path, rp_id: str, herkunft: str, env: Path | None = None, uhr=time.time):
        self.ordner, self.rp_id, self.herkunft, self.uhr = ordner, rp_id, herkunft, uhr
        self.schloss = threading.RLock()
        ordner.mkdir(parents=True, exist_ok=True)
        os.chmod(ordner, 0o700)
        self.konten_pfad, self.sitzungen_pfad = ordner / "konten.json", ordner / "sitzungen.json"
        self.konten = json.loads(self.konten_pfad.read_text(encoding="utf-8")) if self.konten_pfad.exists() else {}
        neu = False
        for name, pw in passwoerter_aus_env(env).items():   # nur fehlende Konten aus der .env, nie überschreiben
            if name not in self.konten:
                self.konten[name] = {"pw": pw_hash(pw), "handle": b64u(secrets.token_bytes(16)), "passkeys": []}
                neu = True
        if neu or not self.konten_pfad.exists():
            _schreiben(self.konten_pfad, self.konten)
        self.sitzungen = (json.loads(self.sitzungen_pfad.read_text(encoding="utf-8"))
                          if self.sitzungen_pfad.exists() else {})
        self.offen: dict[str, dict] = {}                     # Herausforderung (b64u) -> {zweck, name, bis}
        self.fehl: dict[str, list[float]] = {}

    # ------------------------------------------------ Sitzungen
    @staticmethod
    def _schl(token: str) -> str:
        return hashlib.sha256(token.encode()).hexdigest()

    def sitzung_neu(self, name: str, wie: str, geraet: str = "") -> str:
        token = secrets.token_urlsafe(32)
        jetzt = self.uhr()
        with self.schloss:
            self.sitzungen = {k: v for k, v in self.sitzungen.items() if v["bis"] > jetzt}
            self.sitzungen[self._schl(token)] = {"name": name, "wie": wie, "geraet": geraet, "seit": int(jetzt),
                                                 "bis": int(jetzt + SITZUNG_S)}
            _schreiben(self.sitzungen_pfad, self.sitzungen)
        return token

    def wer(self, token: str | None) -> str | None:
        """Name zur Sitzung oder None. Verlängert eine benutzte Sitzung höchstens einmal am Tag."""
        if not token or len(token) > 100:
            return None
        jetzt = self.uhr()
        with self.schloss:
            s = self.sitzungen.get(self._schl(token))
            if not s or s["bis"] <= jetzt or s["name"] not in self.konten:
                return None
            if s["bis"] - jetzt < SITZUNG_S - VERLAENGERN_S:
                s["bis"] = int(jetzt + SITZUNG_S)
                _schreiben(self.sitzungen_pfad, self.sitzungen)
            return s["name"]

    def abmelden(self, token: str | None) -> None:
        with self.schloss:
            if token and self.sitzungen.pop(self._schl(token), None):
                _schreiben(self.sitzungen_pfad, self.sitzungen)

    # ------------------------------------------------ Passwort
    def _zu_viele(self, schluessel: str) -> bool:
        jetzt = self.uhr()
        liste = [t for t in self.fehl.get(schluessel, []) if t > jetzt - FEHL_FENSTER_S]
        self.fehl[schluessel] = liste
        return len(liste) >= FEHLVERSUCHE

    def passwort(self, name, pw, adresse: str) -> str:
        """Name bei richtigem Passwort, sonst Abgelehnt. Gesperrt nach FEHLVERSUCHE je Name oder Adresse."""
        name = str(name or "").strip().lower()
        with self.schloss:
            if self._zu_viele("n:" + name) or self._zu_viele("a:" + adresse):
                raise Abgelehnt("Zu viele Versuche. In 15 Minuten wieder.")
            konto = self.konten.get(name)
        # Rechnen außerhalb des Schlosses; unbekannte Namen rechnen genauso lange (kein Rückschluss auf Namen)
        ok = pw_ok(str(pw or ""), konto["pw"] if konto else _ersatz()) and konto is not None
        if not ok:
            with self.schloss:
                for s in ("n:" + name, "a:" + adresse):
                    self.fehl.setdefault(s, []).append(self.uhr())
            raise Abgelehnt("Name oder Passwort stimmt nicht.")
        return name

    # ------------------------------------------------ Herausforderungen
    def _herausforderung(self, zweck: str, name: str | None) -> bytes:
        h = secrets.token_bytes(32)
        jetzt = self.uhr()
        with self.schloss:
            self.offen = {k: v for k, v in self.offen.items() if v["bis"] > jetzt}
            while len(self.offen) >= 200:            # voll (jemand ruft massenhaft ab): die älteste fällt weg,
                self.offen.pop(next(iter(self.offen)))   # statt alle Anmeldungen zu sperren
            self.offen[b64u(h)] = {"zweck": zweck, "name": name, "bis": jetzt + HERAUSFORDERUNG_S}
        return h

    def _einloesen(self, antwort: dict, zweck: str) -> tuple[bytes, dict]:
        """Herausforderung aus clientDataJSON holen und genau einmal verbrauchen."""
        try:
            c = json.loads(unb64u((antwort or {}).get("clientDataJSON", "")))
            h = str(c.get("challenge", ""))
        except (ValueError, AttributeError, UnicodeDecodeError) as e:
            raise Abgelehnt("Antwort des Geräts nicht lesbar.") from e
        with self.schloss:
            e = self.offen.pop(h, None)
        if not e or e["bis"] <= self.uhr() or e["zweck"] != zweck:
            raise Abgelehnt("Anfrage abgelaufen, bitte neu.")
        return unb64u(h), e

    # ------------------------------------------------ Passkey einrichten (angemeldet)
    def einrichten_optionen(self, name: str) -> dict:
        k = self.konten[name]
        return {"challenge": b64u(self._herausforderung("neu", name)),
                "rp": {"id": self.rp_id, "name": "Neurolign"},
                "user": {"id": k["handle"], "name": name, "displayName": name.capitalize()},
                "pubKeyCredParams": [{"type": "public-key", "alg": -7}, {"type": "public-key", "alg": -257}],
                "authenticatorSelection": {"authenticatorAttachment": "platform", "userVerification": "required",
                                           "residentKey": "required", "requireResidentKey": True},
                "excludeCredentials": [{"type": "public-key", "id": p["id"]} for p in k["passkeys"]],
                "attestation": "none", "timeout": HERAUSFORDERUNG_S * 1000}

    def einrichten(self, name: str, antwort: dict, geraet: str) -> dict:
        h, e = self._einloesen(antwort, "neu")
        if e["name"] != name:
            raise Abgelehnt("Anfrage gehört zu jemand anderem.")
        neu = registrierung_pruefen(antwort, h, self.herkunft, self.rp_id)
        with self.schloss:
            if any(p["id"] == neu["id"] for k in self.konten.values() for p in k["passkeys"]):
                raise Abgelehnt("Diesen Passkey gibt es schon.")
            eintrag = neu | {"geraet": geraet, "seit": int(self.uhr()), "zuletzt": None}
            self.konten[name]["passkeys"].append(eintrag)
            _schreiben(self.konten_pfad, self.konten)
        return self.passkeys(name)

    def passkeys(self, name: str) -> list[dict]:
        return [{"id": p["id"], "geraet": p.get("geraet") or "Gerät", "seit": p["seit"], "zuletzt": p.get("zuletzt")}
                for p in self.konten[name]["passkeys"]]

    def passkey_weg(self, name: str, pid: str) -> list[dict]:
        """Entfernen; das zuletzt entfernte merkt sich das Konto (passkey_zurueck), Rückgängig statt Nachfragen."""
        with self.schloss:
            vorher = self.konten[name]["passkeys"]
            weg = [p for p in vorher if p["id"] == pid]
            if not weg:
                raise Abgelehnt("Diesen Passkey gibt es nicht.")
            self.konten[name]["passkeys"] = [p for p in vorher if p["id"] != pid]
            self.konten[name]["entfernt"] = weg[0] | {"weg_seit": int(self.uhr())}
            _schreiben(self.konten_pfad, self.konten)
        return self.passkeys(name)

    def passkey_zurueck(self, name: str) -> list[dict]:
        """Zuletzt entfernten Passkey zurückholen, höchstens eine Stunde danach."""
        with self.schloss:
            p = self.konten[name].pop("entfernt", None)
            if not p or p["weg_seit"] < self.uhr() - 3600:
                _schreiben(self.konten_pfad, self.konten)
                raise Abgelehnt("Nichts zum Zurückholen.")
            p.pop("weg_seit")
            self.konten[name]["passkeys"].append(p)
            _schreiben(self.konten_pfad, self.konten)
        return self.passkeys(name)

    # ------------------------------------------------ Mit Passkey anmelden (ohne Namen: das Gerät weiß, wer)
    def anmelden_optionen(self) -> dict:
        return {"challenge": b64u(self._herausforderung("an", None)), "rpId": self.rp_id,
                "userVerification": "required", "allowCredentials": [], "timeout": HERAUSFORDERUNG_S * 1000}

    def anmelden(self, antwort: dict) -> str:
        h, _ = self._einloesen(antwort, "an")
        pid = str((antwort or {}).get("id", ""))
        with self.schloss:
            treffer = [(n, p) for n, k in self.konten.items() for p in k["passkeys"] if p["id"] == pid]
        if not treffer:
            raise Abgelehnt("Diesen Passkey kennt Neurolign nicht (mehr). Mit Passwort anmelden.")
        name, p = treffer[0]
        handle = (antwort or {}).get("userHandle")
        if handle and handle != self.konten[name]["handle"]:
            raise Abgelehnt("Passkey passt nicht zum Konto.")
        zaehler = anmeldung_pruefen(antwort, p["schluessel"], p.get("zaehler", 0), h, self.herkunft, self.rp_id)
        with self.schloss:
            p["zaehler"], p["zuletzt"] = zaehler, int(self.uhr())
            _schreiben(self.konten_pfad, self.konten)
        return name
