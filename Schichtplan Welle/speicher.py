"""Datenbank (SQLite in data/, nie im Repo), tägliche Sicherung und Kalender-Links."""

import base64
import hashlib
import hmac
import os
import secrets
import sqlite3
from contextlib import contextmanager
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS betrieb (id TEXT PRIMARY KEY, name TEXT NOT NULL, gaststaette INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS person (id INTEGER PRIMARY KEY, name TEXT NOT NULL, aktiv INTEGER NOT NULL DEFAULT 1,
  volljaehrig_ab TEXT, link INTEGER NOT NULL DEFAULT 1, gesehen TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS leitung (person INTEGER NOT NULL REFERENCES person, betrieb TEXT NOT NULL REFERENCES betrieb,
  PRIMARY KEY (person, betrieb));
CREATE TABLE IF NOT EXISTS vertrag (person INTEGER NOT NULL REFERENCES person, betrieb TEXT NOT NULL REFERENCES betrieb,
  art TEXT NOT NULL, wochenstunden REAL NOT NULL, lohn INTEGER NOT NULL, aufschlag REAL,
  aktiv INTEGER NOT NULL DEFAULT 1, PRIMARY KEY (person, betrieb));
CREATE TABLE IF NOT EXISTS vorlage (id INTEGER PRIMARY KEY, betrieb TEXT NOT NULL REFERENCES betrieb, name TEXT NOT NULL,
  von INTEGER NOT NULL, bis INTEGER NOT NULL, pause INTEGER NOT NULL, bedarf TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS fenster (monat TEXT PRIMARY KEY, oeffnet TEXT NOT NULL, schliesst TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS verfuegbar (person INTEGER NOT NULL REFERENCES person, tag TEXT NOT NULL, von INTEGER, bis INTEGER,
  am TEXT NOT NULL, wer INTEGER NOT NULL, PRIMARY KEY (person, tag));
CREATE TABLE IF NOT EXISTS plan (betrieb TEXT NOT NULL REFERENCES betrieb, monat TEXT NOT NULL, gefuellt TEXT NOT NULL,
  veroeffentlicht TEXT, PRIMARY KEY (betrieb, monat));
-- Arbeitsfassung (tag bis person) und daneben, was das Team sieht (p_*). p_tag leer: nie veröffentlicht.
CREATE TABLE IF NOT EXISTS schicht (id INTEGER PRIMARY KEY, betrieb TEXT NOT NULL REFERENCES betrieb,
  tag TEXT NOT NULL, name TEXT NOT NULL, von INTEGER NOT NULL, bis INTEGER NOT NULL, pause INTEGER NOT NULL,
  person INTEGER REFERENCES person, weg INTEGER NOT NULL DEFAULT 0, vorlage INTEGER,  -- vorlage: woraus sie entstand
  p_tag TEXT, p_name TEXT, p_von INTEGER, p_bis INTEGER, p_pause INTEGER, p_person INTEGER REFERENCES person,
  p_weg INTEGER NOT NULL DEFAULT 0, p_am TEXT NOT NULL DEFAULT '', folge INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS schicht_tag ON schicht (tag);
CREATE TABLE IF NOT EXISTS tausch (id INTEGER PRIMARY KEY, schicht INTEGER NOT NULL REFERENCES schicht,
  von INTEGER NOT NULL REFERENCES person, an INTEGER NOT NULL REFERENCES person, zustand TEXT NOT NULL,
  angefragt TEXT NOT NULL, geaendert TEXT NOT NULL,
  gegen INTEGER REFERENCES schicht);  -- gegen: Schicht, die man dafür bekommt. Leer heißt nur abgeben
CREATE TABLE IF NOT EXISTS nachricht (id INTEGER PRIMARY KEY, betrieb TEXT NOT NULL REFERENCES betrieb,
  person INTEGER REFERENCES person, text TEXT NOT NULL, am TEXT NOT NULL, erledigt TEXT);
CREATE TABLE IF NOT EXISTS protokoll (id INTEGER PRIMARY KEY, am TEXT NOT NULL, wer INTEGER, betrieb TEXT, was TEXT NOT NULL,
  schicht INTEGER, vorher TEXT, nachher TEXT, zurueck INTEGER NOT NULL DEFAULT 0,
  gruppe INTEGER);  -- gruppe: Schritte, die zusammen zurückgenommen werden (Personen tauschen)
-- Anmeldung (anmeldung.py). Zeiten hier als Unix-Sekunden, unabhängig von der Demo-Uhr
CREATE TABLE IF NOT EXISTS konto (person INTEGER PRIMARY KEY REFERENCES person, handle BLOB NOT NULL, name TEXT UNIQUE, passwort TEXT);
CREATE TABLE IF NOT EXISTS passkey (kennung TEXT PRIMARY KEY, person INTEGER NOT NULL REFERENCES person, schluessel BLOB NOT NULL,
  zaehler INTEGER NOT NULL, am INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS einladung (hash TEXT PRIMARY KEY, person INTEGER NOT NULL REFERENCES person, ablauf INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS sitzung (hash TEXT PRIMARY KEY, person INTEGER NOT NULL REFERENCES person, am INTEGER NOT NULL, ablauf INTEGER NOT NULL);
"""


def oeffne(pfad: Path | str) -> sqlite3.Connection:
    if str(pfad) != ":memory:":
        Path(pfad).parent.mkdir(mode=0o700, exist_ok=True)
        if not Path(pfad).exists():
            os.close(os.open(pfad, os.O_CREAT | os.O_WRONLY, 0o600))
    db = sqlite3.connect(pfad, isolation_level=None, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def einrichten(pfad: Path | str) -> sqlite3.Connection:
    db = oeffne(pfad)
    if str(pfad) != ":memory:":
        db.execute("PRAGMA journal_mode = WAL")
    db.executescript(SCHEMA)
    if "gegen" not in {z["name"] for z in db.execute("PRAGMA table_info(tausch)")}:  # Datenbank von vor dem 24.12.2026
        db.execute("ALTER TABLE tausch ADD COLUMN gegen INTEGER REFERENCES schicht")
    return db


@contextmanager
def schreiben(db: sqlite3.Connection):
    """Alles oder nichts, und immer nur einer zur Zeit."""
    db.execute("BEGIN IMMEDIATE")
    try:
        yield
    except BaseException:
        db.execute("ROLLBACK")
        raise
    db.execute("COMMIT")


def zugang_beenden(db: sqlite3.Connection, person: int) -> None:
    """Nimmt einer Person alles, womit sie hineinkommt: Passkeys, Passwort, Sitzungen, offene Einladungen, Kalender-Link."""
    hatte = db.execute("SELECT 1 FROM passkey WHERE person = ? UNION SELECT 1 FROM konto WHERE person = ? AND passwort IS NOT NULL", (person, person)).fetchone()
    for tabelle in ("passkey", "sitzung", "einladung"):
        db.execute(f"DELETE FROM {tabelle} WHERE person = ?", (person,))
    db.execute("UPDATE konto SET name = NULL, passwort = NULL WHERE person = ?", (person,))
    if hatte:
        db.execute("UPDATE person SET link = link + 1 WHERE id = ?", (person,))


def sichern(pfad: Path, tag: str, behalten: int = 30) -> Path | None:
    """Vollständige Kopie der Datenbank je Tag in data/sicherung/. Gibt es die von heute schon, passiert nichts."""
    ordner = pfad.parent / "sicherung"
    ordner.mkdir(mode=0o700, exist_ok=True)
    ziel, halb = ordner / f"{pfad.stem}-{tag}.db", ordner / f"{pfad.stem}-{tag}.halb"
    if ziel.exists():
        return None
    halb.unlink(missing_ok=True)
    db = oeffne(pfad)
    try:
        db.execute("VACUUM INTO ?", (str(halb),))
    finally:
        db.close()
    kopie = sqlite3.connect(halb)
    try:
        if kopie.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise sqlite3.DatabaseError("Sicherung ist nicht lesbar")
    finally:
        kopie.close()
    halb.chmod(0o600)
    halb.rename(ziel)
    for alt in sorted(ordner.glob(f"{pfad.stem}-*.db"))[:-behalten]:
        alt.unlink()
    return ziel


def geheimnis(pfad: Path) -> bytes:
    """Schlüssel für Kalender-Links und Passkey-Fragen, wird beim ersten Start angelegt (chmod 600, liegt in data/)."""
    try:
        with os.fdopen(os.open(pfad, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w") as f:
            f.write(secrets.token_hex(32))
    except FileExistsError:
        pass
    return bytes.fromhex(pfad.read_text().strip())


def kalender_link(schluessel: bytes, person: int, version: int) -> str:
    """Kalender-Programme können sich nicht anmelden, darum ein eigener Link je Person. Er öffnet nur den Kalender."""
    mac = hmac.new(schluessel, f"kalender:{person}:{version}".encode(), hashlib.sha256).digest()[:18]
    return f"{person}-{base64.urlsafe_b64encode(mac).decode()}"


def person_zum_kalender(db: sqlite3.Connection, schluessel: bytes, text: str) -> sqlite3.Row | None:
    nummer = text.partition("-")[0]
    if not (nummer.isascii() and nummer.isdigit() and len(nummer) < 10):
        return None
    person = db.execute("SELECT * FROM person WHERE id = ? AND aktiv = 1", (int(nummer),)).fetchone()
    if person and hmac.compare_digest(kalender_link(schluessel, person["id"], person["link"]).encode(), text.encode()):
        return person
    return None
