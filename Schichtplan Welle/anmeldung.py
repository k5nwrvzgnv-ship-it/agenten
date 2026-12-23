"""Anmeldung: einmaliger Einladungslink, danach Passkey (Face ID, Fingerabdruck) oder Nutzername und Passwort.

Auf dem Server liegt nichts, womit man sich anmelden könnte: Einladung und Sitzung nur als Hash, Passwörter als scrypt,
von Passkeys nur der öffentliche Schlüssel. Die Unterschrift eines Passkeys prüft openssl, nicht eigener Code.
"""

import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import subprocess
import threading
import time
import unicodedata
from urllib.parse import urlsplit

import speicher
from plan import Fehler
from speicher import schreiben

TAG_S = 86400
EINLADUNG_S, SITZUNG_S, HOECHSTENS_S = 7 * TAG_S, 30 * TAG_S, 180 * TAG_S  # Sitzung: 30 Tage ab der letzten Nutzung, höchstens 180
FRAGE_S, FRISCH_S = 300, 600
VERSUCHE_NAME, VERSUCHE_IP, VERSUCHE_FENSTER_S = 10, 30, 900
MINDESTENS = 10  # Zeichen im Passwort
ANWESEND, GEPRUEFT, MIT_SCHLUESSEL = 0x01, 0x04, 0x40  # Merker in den Daten des Geräts (WebAuthn 6.1)

# Öffentliche Schlüssel nur in genau diesen beiden Formen: P-256 (iPhone, Android, Mac) und RSA 2048 (Windows Hello)
EC = bytes.fromhex("3059301306072a8648ce3d020106082a8648ce3d03010703420004")
RSA = bytes.fromhex("30820122300d06092a864886f70d01010105000382010f003082010a0282010100")

KOSTEN = (2**15, 8, 3)  # scrypt: 32 MB und rund eine Viertelsekunde je Rechnung
_rechnen = threading.BoundedSemaphore(2)


def b64(roh: bytes) -> str:
    return base64.urlsafe_b64encode(roh).rstrip(b"=").decode()


def aus64(text, hoechstens: int = 4096) -> bytes:
    if not isinstance(text, str) or not 0 < len(text) <= hoechstens or not re.fullmatch(r"[A-Za-z0-9_-]+", text) or len(text) % 4 == 1:
        raise Fehler("Anfrage ungültig", 400)
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


# --- Passwort und Nutzername ---------------------------------------------------------------------------------------


def _scrypt(passwort: str, salz: bytes, n: int, r: int, p: int) -> bytes:
    if not _rechnen.acquire(timeout=8):
        raise Fehler("Gerade zu viel los", 503)
    try:
        return hashlib.scrypt(unicodedata.normalize("NFC", passwort).encode(), salt=salz, n=n, r=r, p=p, maxmem=64 * 2**20, dklen=32)
    finally:
        _rechnen.release()


def passwort_hash(passwort: str) -> str:
    salz = secrets.token_bytes(16)
    return ",".join([*map(str, KOSTEN), salz.hex(), _scrypt(passwort, salz, *KOSTEN).hex()])


def passwort_stimmt(passwort: str, gespeichert: str) -> bool:
    n, r, p, salz, soll = gespeichert.split(",")
    return hmac.compare_digest(_scrypt(passwort, bytes.fromhex(salz), int(n), int(r), int(p)), bytes.fromhex(soll))


def nutzername(text) -> str:
    name = unicodedata.normalize("NFC", text).strip().casefold() if isinstance(text, str) else ""
    if not re.fullmatch(r"[\w.@+-]{3,60}", name):
        raise Fehler("Nutzername: mindestens 3 Zeichen, ohne Leerzeichen", 400)
    return name


def passwort_pruefen(passwort, name: str) -> str:
    if not isinstance(passwort, str) or len(passwort) < MINDESTENS:
        raise Fehler(f"Passwort: mindestens {MINDESTENS} Zeichen", 400)
    if len(passwort) > 200:
        raise Fehler("Passwort ist zu lang", 400)
    kern = re.sub(r"[\W\d_]", "", passwort.casefold())
    if len(set(passwort)) < 5 or name in passwort.casefold() or kern in ("", "passwort", "password", "schichtplan", "qwertz", "qwerty", "qwertzuiop", "qwertyuiop", "hallo"):
        raise Fehler("Passwort ist zu leicht zu erraten", 400)
    return passwort


# --- Passkey -------------------------------------------------------------------------------------------------------


def unterschrift_stimmt(schluessel: bytes, daten: bytes, unterschrift: bytes) -> bool:
    """SHA-256 mit ECDSA oder RSA, geprüft von openssl. Jeder Fehler zählt als ungültig."""
    pem = b"-----BEGIN PUBLIC KEY-----\n" + base64.encodebytes(schluessel) + b"-----END PUBLIC KEY-----\n"
    griffe = []
    try:
        for inhalt in (pem, unterschrift):
            griffe.append(os.memfd_create("passkey"))
            os.write(griffe[-1], inhalt)
        lauf = subprocess.run(["openssl", "dgst", "-sha256", "-verify", f"/proc/self/fd/{griffe[0]}", "-signature", f"/proc/self/fd/{griffe[1]}"],
                              input=daten, capture_output=True, pass_fds=griffe, timeout=10, check=False)
    finally:
        for griff in griffe:
            os.close(griff)
    return lauf.returncode == 0 and lauf.stdout.strip() == b"Verified OK"


def _schluessel_passt(schluessel: bytes, gemeldet: bytes) -> bool:
    """Bekannte Form, und derselbe Schlüssel steht auch in den Daten des Geräts."""
    if len(schluessel) == 91 and schluessel.startswith(EC):
        x, y = schluessel[27:59], schluessel[59:]
        return b"\x21\x58\x20" + x in gemeldet and b"\x22\x58\x20" + y in gemeldet
    if len(schluessel) == 294 and schluessel.startswith(RSA):
        return schluessel[33:289] in gemeldet
    return False


class Wache:
    """Gedächtnis des Servers über Anfragen hinweg: Fehlversuche und schon benutzte Passkey-Fragen. Nur im Arbeitsspeicher."""

    def __init__(self, uhr=time.time):
        self.uhr, self.sperre, self.versuche, self.benutzt = uhr, threading.Lock(), {}, {}

    def versuch(self, *grenzen: tuple[str, int]) -> None:
        """Zählt den Versuch schon vor der Prüfung, sonst käme man mit vielen gleichzeitigen Anfragen an der Grenze vorbei."""
        jetzt = self.uhr()
        with self.sperre:
            if len(self.versuche) > 5000:
                self.versuche = {k: v for k, v in self.versuche.items() if v[-1] > jetzt - VERSUCHE_FENSTER_S}
            for wer, _ in grenzen:
                self.versuche[wer] = [t for t in self.versuche.get(wer, []) if t > jetzt - VERSUCHE_FENSTER_S]
            voll = any(len(self.versuche[wer]) >= grenze for wer, grenze in grenzen)
            for wer, _ in grenzen:
                if not voll:
                    self.versuche[wer].append(jetzt)
                elif not self.versuche[wer]:
                    del self.versuche[wer]
        if voll:
            raise Fehler("Zu viele Versuche, in 15 Minuten wieder", 429)

    def gelungen(self, name: str, ip: str) -> None:
        with self.sperre:
            self.versuche.pop(name, None)
            if self.versuche.get(ip):
                self.versuche[ip].pop()

    def einmal(self, frage: bytes) -> bool:
        jetzt = self.uhr()
        with self.sperre:
            self.benutzt = {k: v for k, v in self.benutzt.items() if v > jetzt}
            if frage in self.benutzt:
                return False
            self.benutzt[frage] = jetzt + FRAGE_S
            return True


class Tuer:
    """Eine Anfrage an der Tür. Öffnet sich dabei eine Sitzung, steht ihr Geheimnis danach in `keks` ("" heißt abgemeldet)."""

    def __init__(self, db, adresse: str, schluessel: bytes, wache: Wache, ip: str = ""):
        self.db, self.adresse, self.schluessel, self.wache, self.ip = db, adresse, schluessel, wache, ip
        self.rp = urlsplit(adresse).hostname
        self.keks: str | None = None

    @property
    def jetzt(self) -> int:
        return int(self.wache.uhr())

    def _eins(self, sql: str, *werte):
        return self.db.execute(sql, werte).fetchone()

    # --- Sitzung ---

    def wer(self, geheimnis: str) -> int:
        z = self._eins("""SELECT s.*, p.aktiv FROM sitzung s JOIN person p ON p.id = s.person WHERE s.hash = ? AND s.ablauf > ? AND p.aktiv = 1""",
                       _hash(geheimnis), self.jetzt) if geheimnis else None
        if z is None:
            raise Fehler("Nicht angemeldet", 401)
        neu = min(self.jetzt + SITZUNG_S, z["am"] + HOECHSTENS_S)
        if neu - z["ablauf"] > TAG_S:
            self.db.execute("UPDATE sitzung SET ablauf = ? WHERE hash = ?", (neu, z["hash"]))
            self.keks = geheimnis
        return z["person"]

    def frisch(self, geheimnis: str) -> bool:
        z = self._eins("SELECT am FROM sitzung WHERE hash = ?", _hash(geheimnis))
        return z is not None and self.jetzt - z["am"] < FRISCH_S

    def _oeffne(self, person: int) -> None:
        """Innerhalb von schreiben() aufrufen."""
        self.keks = secrets.token_urlsafe(32)
        self.db.execute("DELETE FROM sitzung WHERE ablauf <= ?", (self.jetzt,))
        self.db.execute("INSERT INTO sitzung (hash, person, am, ablauf) VALUES (?,?,?,?)", (_hash(self.keks), person, self.jetzt, self.jetzt + SITZUNG_S))

    def beenden(self, geheimnis: str) -> None:
        self.db.execute("DELETE FROM sitzung WHERE hash = ?", (_hash(geheimnis),))

    def abmelden(self, geheimnis: str) -> None:
        self.beenden(geheimnis)
        self.keks = ""

    # --- Fragen: der Server merkt sich nichts, bis eine Antwort stimmt ---

    def _siegel(self, zweck: str, kopf: bytes) -> bytes:
        return hmac.new(self.schluessel, b"frage:" + zweck.encode() + b":" + kopf, hashlib.sha256).digest()[:16]

    def _frage(self, zweck: str) -> str:
        kopf = (self.jetzt + FRAGE_S).to_bytes(5, "big") + secrets.token_bytes(16)
        return b64(kopf + self._siegel(zweck, kopf))

    def _antwort(self, zweck: str, art: str, client: bytes, daten: bytes) -> None:
        """Gilt die Antwort dieser Seite, dieser Frage und hat das Gerät die Person geprüft (Gesicht, Finger, Code)?"""
        try:
            c = json.loads(client)
            frage = aus64(c["challenge"])
        except (ValueError, KeyError, TypeError):
            raise Fehler("Anfrage ungültig", 400) from None
        kopf, siegel = frage[:21], frage[21:]
        if not hmac.compare_digest(siegel, self._siegel(zweck, kopf)) or int.from_bytes(kopf[:5], "big") < self.jetzt:
            raise Fehler("Das hat zu lange gedauert, bitte noch einmal", 403)
        if c.get("type") != art or c.get("origin") != self.adresse or c.get("crossOrigin"):
            raise Fehler("Passkey passt nicht zu dieser Seite", 403)
        if len(daten) < 37 or daten[:32] != hashlib.sha256(self.rp.encode()).digest() or daten[32] & (ANWESEND | GEPRUEFT) != ANWESEND | GEPRUEFT:
            raise Fehler("Passkey passt nicht zu dieser Seite", 403)
        if not self.wache.einmal(frage):
            raise Fehler("Bitte noch einmal", 403)

    # --- Anmelden ---

    def frage_anmelden(self) -> dict:
        return {"frage": self._frage("anmelden"), "rp": self.rp}

    def mit_passkey(self, a: dict) -> None:
        client, daten = aus64(a["client"]), aus64(a["daten"])
        z = self._eins("SELECT k.*, p.aktiv FROM passkey k JOIN person p ON p.id = k.person WHERE k.kennung = ?", b64(aus64(a["id"])))
        if z is None or not z["aktiv"]:
            raise Fehler("Passkey unbekannt", 404)
        if not unterschrift_stimmt(z["schluessel"], daten + hashlib.sha256(client).digest(), aus64(a["signatur"])):
            raise Fehler("Passkey ungültig", 403)
        self._antwort("anmelden", "webauthn.get", client, daten)
        zaehler = int.from_bytes(daten[33:37], "big")
        if (zaehler or z["zaehler"]) and zaehler <= z["zaehler"]:  # läuft rückwärts: vermutlich eine Kopie des Geräts
            raise Fehler("Passkey ungültig", 403)
        with schreiben(self.db):
            self.db.execute("UPDATE passkey SET zaehler = ? WHERE kennung = ?", (zaehler, z["kennung"]))
            self._oeffne(z["person"])

    def mit_passwort(self, a: dict) -> None:
        name, passwort = a["name"], a["passwort"]
        if not isinstance(name, str) or not isinstance(passwort, str) or len(name) > 200 or len(passwort) > 200:
            raise Fehler("Nutzername oder Passwort falsch", 403)
        name = unicodedata.normalize("NFC", name).strip().casefold()
        marken = f"name:{name}", f"ip:{self.ip}"
        self.wache.versuch((marken[0], VERSUCHE_NAME), (marken[1], VERSUCHE_IP))
        z = self._eins("SELECT k.person, k.passwort, p.aktiv FROM konto k JOIN person p ON p.id = k.person WHERE k.name = ? AND k.passwort IS NOT NULL", name)
        # Rechnet auch bei unbekanntem Nutzernamen genauso lang, damit die Antwortzeit nichts verrät
        niemand = ",".join([*map(str, KOSTEN), "00" * 16, "00" * 32])
        if not passwort_stimmt(passwort, z["passwort"] if z else niemand) or z is None or not z["aktiv"]:
            raise Fehler("Nutzername oder Passwort falsch", 403)
        self.wache.gelungen(*marken)
        with schreiben(self.db):
            self._oeffne(z["person"])

    # --- Einladung: einmal nutzbar. Wer schon einen Zugang hatte, bekommt damit einen neuen, der alte endet ---

    def einladen(self, person: int) -> dict:
        """Rechte prüft Planer.einladen. Frühere, noch offene Links bleiben gültig, bis der erste benutzt ist."""
        code, bis = secrets.token_urlsafe(24), self.jetzt + EINLADUNG_S
        with schreiben(self.db):
            self.db.execute("DELETE FROM einladung WHERE ablauf <= ?", (self.jetzt,))
            self.db.execute("INSERT INTO einladung (hash, person, ablauf) VALUES (?,?,?)", (_hash(code), person, bis))
        return {"code": code, "bis": bis}

    def _eingeladen(self, code):
        z = self._eins("""SELECT p.id, p.name FROM einladung e JOIN person p ON p.id = e.person WHERE e.hash = ? AND e.ablauf > ? AND p.aktiv = 1""",
                       _hash(code), self.jetzt) if isinstance(code, str) else None
        if z is None:
            raise Fehler("Link ist abgelaufen oder schon benutzt", 404)
        return z

    def einladung(self, a: dict) -> dict:
        p = self._eingeladen(a["code"])
        betriebe = self.db.execute("""SELECT name FROM betrieb WHERE id IN (SELECT betrieb FROM vertrag WHERE person = ? AND aktiv = 1
                                      UNION SELECT betrieb FROM leitung WHERE person = ?) ORDER BY rowid""", (p["id"], p["id"]))
        return {"name": p["name"], "betriebe": [z["name"] for z in betriebe], "nutzer": self._vorschlag(p["id"], p["name"]),
                **self._frage_neu(p["id"], p["name"], [])}

    def _einloesen(self, code: str, person: int) -> None:
        """Innerhalb von schreiben(): Von zwei gleichzeitigen Versuchen gelingt nur einer."""
        if self.db.execute("DELETE FROM einladung WHERE hash = ? AND person = ? AND ablauf > ?", (_hash(code), person, self.jetzt)).rowcount != 1:
            raise Fehler("Link ist abgelaufen oder schon benutzt", 404)
        speicher.zugang_beenden(self.db, person)

    def einladung_passkey(self, a: dict) -> None:
        person = self._eingeladen(a["code"])["id"]
        neu = self._passkey_lesen(person, a)
        with schreiben(self.db):
            self._einloesen(a["code"], person)
            self._passkey_ablegen(person, neu)
            self._oeffne(person)

    def einladung_passwort(self, a: dict) -> None:
        person = self._eingeladen(a["code"])["id"]
        name = nutzername(a["name"])
        geheim = passwort_hash(passwort_pruefen(a["passwort"], name))
        with schreiben(self.db):
            self._einloesen(a["code"], person)
            self._passwort_ablegen(person, name, geheim)
            self._oeffne(person)

    # --- Eigener Zugang, wenn man angemeldet ist ---

    def konto(self, person: int, geheimnis: str) -> dict:
        k = self._eins("SELECT name, passwort FROM konto WHERE person = ?", person)
        mensch = self._eins("SELECT name FROM person WHERE id = ?", person)["name"]
        kennungen = [z["kennung"] for z in self.db.execute("SELECT kennung FROM passkey WHERE person = ?", (person,))]
        hat = bool(k and k["passwort"])
        return {"nutzer": k["name"] if hat else self._vorschlag(person, mensch), "passwort": hat, "passkeys": len(kennungen),
                "frisch": self.frisch(geheimnis), **self._frage_neu(person, mensch, kennungen)}

    def _nur_frisch(self, geheimnis: str) -> None:
        if not self.frisch(geheimnis):
            raise Fehler("Bitte noch einmal anmelden", 403)

    def konto_passkey(self, person: int, geheimnis: str, a: dict) -> None:
        self._nur_frisch(geheimnis)
        neu = self._passkey_lesen(person, a)
        with schreiben(self.db):
            self._passkey_ablegen(person, neu)

    def konto_passwort(self, person: int, geheimnis: str, a: dict) -> None:
        """Danach sind alle anderen Geräte abgemeldet."""
        self._nur_frisch(geheimnis)
        name = nutzername(a["name"])
        geheim = passwort_hash(passwort_pruefen(a["passwort"], name))
        with schreiben(self.db):
            self._passwort_ablegen(person, name, geheim)
            self.db.execute("DELETE FROM sitzung WHERE person = ? AND hash <> ?", (person, _hash(geheimnis)))

    # --- Bausteine ---

    def _vorschlag(self, person: int, name: str) -> str:
        kurz = name.casefold().translate(str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", " ": "."}))
        kurz = re.sub(r"[^a-z0-9.-]", "", unicodedata.normalize("NFKD", kurz)).strip(".-")
        kurz = kurz if len(kurz) >= 3 else f"{kurz}.team"
        for n in range(1, 100):
            wahl = kurz if n == 1 else f"{kurz}{n}"
            if not self._eins("SELECT 1 FROM konto WHERE name = ? AND person <> ?", wahl, person):
                return wahl
        return ""

    def _handle(self, person: int) -> bytes:
        """Feste, zufällige Kennung der Person für ihre Passkeys. Bleibt gleich, damit ein neuer den alten auf dem Gerät ersetzt."""
        self.db.execute("INSERT OR IGNORE INTO konto (person, handle) VALUES (?,?)", (person, secrets.token_bytes(16)))
        return self._eins("SELECT handle FROM konto WHERE person = ?", person)["handle"]

    def _frage_neu(self, person: int, name: str, vorhanden: list[str]) -> dict:
        return {"frage": self._frage(f"neu:{person}"), "rp": self.rp, "handle": b64(self._handle(person)), "anzeige": name, "vorhanden": vorhanden}

    def _passkey_lesen(self, person: int, a: dict) -> tuple[str, bytes, int]:
        kennung, schluessel, client, daten = aus64(a["id"]), aus64(a["schluessel"]), aus64(a["client"]), aus64(a["daten"])
        self._antwort(f"neu:{person}", "webauthn.create", client, daten)
        laenge = int.from_bytes(daten[53:55], "big")
        if not daten[32] & MIT_SCHLUESSEL or daten[55:55 + laenge] != kennung or not _schluessel_passt(schluessel, daten[55 + laenge:]):
            raise Fehler("Dieser Passkey wird nicht unterstützt", 400)
        return b64(kennung), schluessel, int.from_bytes(daten[33:37], "big")

    def _passkey_ablegen(self, person: int, neu: tuple[str, bytes, int]) -> None:
        if self._eins("SELECT 1 FROM passkey WHERE kennung = ?", neu[0]) or self._eins("SELECT COUNT(*) FROM passkey WHERE person = ?", person)[0] >= 10:
            raise Fehler("Passkey ist schon eingerichtet")
        self.db.execute("INSERT INTO passkey (kennung, person, schluessel, zaehler, am) VALUES (?,?,?,?,?)", (neu[0], person, neu[1], neu[2], self.jetzt))

    def _passwort_ablegen(self, person: int, name: str, geheim: str) -> None:
        if self._eins("SELECT 1 FROM konto WHERE name = ? AND person <> ?", name, person):
            raise Fehler("Nutzername ist vergeben")
        self._handle(person)
        self.db.execute("UPDATE konto SET name = ?, passwort = ? WHERE person = ?", (name, geheim, person))


def stand(db, jetzt: int) -> dict[int, str]:
    """Je Person: "da" (kann sich anmelden) oder "offen" (Einladung unterwegs)."""
    offen = {z["person"]: "offen" for z in db.execute("SELECT person FROM einladung WHERE ablauf > ?", (jetzt,))}
    return offen | {z["person"]: "da" for z in db.execute("SELECT person FROM passkey UNION SELECT person FROM konto WHERE passwort IS NOT NULL")}
