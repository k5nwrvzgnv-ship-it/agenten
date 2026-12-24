"""Erfundene Daten zum Ausprobieren und für Tests. Keine echten Personen."""

import secrets
from datetime import date, datetime, timedelta
from pathlib import Path

import speicher
from plan import Fehler, Planer

JETZT = datetime(2027, 1, 20, 10, 0)  # Fenster Februar ist zu, Januar läuft

TEAM = [  # Name, Betriebe, Vertrag, Wochenstunden, Lohn in Cent, volljährig ab
    ("Alma", ("cafe",), "sv", 30, 1750, None),
    ("Bruno", ("cafe",), "sv", 25, 1600, None),
    ("Carla", ("cafe", "halle"), "werkstudent", 9, 1520, None),
    ("Deniz", ("cafe",), "minijob", 10, 1460, None),
    ("Emil", ("cafe",), "minijob", 9, 1460, "2027-09-01"),
    ("Finja", ("cafe",), "werkstudent", 18, 1550, None),
    ("Goran", ("halle",), "sv", 35, 1700, None),
    ("Hanne", ("halle",), "minijob", 9, 1480, None),
    ("Ivo", ("halle",), "werkstudent", 16, 1500, None),
]


OHNE_ZUGANG = ("Emil", "Hanne")  # zum Ausprobieren der Einladung


def anlegen(pfad: Path, geheim: str | None = None) -> dict[str, int]:
    """geheim: Hash des Passworts, mit dem sich alle bis auf OHNE_ZUGANG anmelden können, Nutzername ist der Vorname."""
    for endung in ("", "-wal", "-shm"):
        Path(str(pfad) + endung).unlink(missing_ok=True)
    db = speicher.einrichten(pfad)
    ids = fuellen(db)
    if geheim:
        for name, person in ids.items():
            if name not in OHNE_ZUGANG:
                db.execute("INSERT INTO konto (person, handle, name, passwort) VALUES (?,?,?,?)", (person, secrets.token_bytes(16), name.casefold(), geheim))
    db.close()
    return ids


def fuellen(db) -> dict[str, int]:
    db.executemany("INSERT INTO betrieb VALUES (?,?,?)", [("cafe", "Café", 1), ("halle", "Halle", 0)])
    chef = db.execute("INSERT INTO person (name) VALUES ('Leitung')").lastrowid
    db.executemany("INSERT INTO leitung VALUES (?,?)", [(chef, "cafe"), (chef, "halle")])
    ids = {"Leitung": chef}
    frueher = Planer(db, datetime(2026, 12, 1, 9))
    for name, betriebe, art, stunden, lohn, ab in TEAM:
        for betrieb in betriebe:
            ids[name] = frueher.person_speichern(chef, betrieb, {"name": name, "art": art, "wochenstunden": stunden, "lohn": lohn, "volljaehrig_ab": ab})
    alle, wochenende = [1] * 7, [0, 0, 0, 0, 1, 1, 1]
    for betrieb, name, von, bis, bedarf in (
        ("cafe", "Früh", 540, 900, alle), ("cafe", "Tresen", 720, 1080, wochenende), ("cafe", "Spät", 900, 1320, alle), ("cafe", "Bar", 1080, 1500, wochenende),
        ("halle", "Empfang", 600, 960, alle), ("halle", "Abend", 960, 1380, alle),
    ):
        frueher.vorlage_speichern(chef, betrieb, {"name": name, "von": von, "bis": bis, "bedarf": bedarf})

    # Verfügbarkeit im Fenster eingetragen (14.-20.12. für Januar, 11.-17.1. für Februar)
    def nicht(person, wann, erster, tage, **zeit):
        eintraege = [{"tag": (erster + timedelta(days=n)).isoformat(), "kann": bool(zeit), **zeit} for n in tage]
        Planer(db, wann).verfuegbar_setzen(ids[person], ids[person], eintraege)

    nicht("Bruno", datetime(2026, 12, 15, 18), date(2027, 1, 23), range(2))
    nicht("Finja", datetime(2027, 1, 12, 20), date(2027, 2, 8), range(14))
    nicht("Deniz", datetime(2027, 1, 13, 9), date(2027, 2, 1), range(0, 28, 7))
    nicht("Carla", datetime(2027, 1, 13, 12), date(2027, 2, 2), range(0, 28, 7), von=840, bis=1440)
    nicht("Alma", datetime(2027, 1, 14, 8), date(2027, 2, 6), range(1), von=840, bis=1440)
    nicht("Bruno", datetime(2027, 1, 14, 9), date(2027, 2, 7), range(1), von=0, bis=1080)
    nicht("Deniz", datetime(2027, 1, 14, 9), date(2027, 2, 5), range(1))
    for name in ("Alma", "Bruno", "Carla", "Deniz", "Finja", "Goran", "Ivo"):
        Planer(db, datetime(2027, 1, 14, 12)).gesehen(ids[name])

    # Januar: die Leitung hat am 21.12. geplant und veröffentlicht, immer die erste passende Person
    planer = Planer(db, datetime(2026, 12, 21, 9))
    for betrieb in ("cafe", "halle"):
        for monat in ("2026-12", "2027-01"):
            planer._monat_sicherstellen(chef, betrieb, monat)
        einteilen(planer, chef, betrieb, "2026-12-21", "2027-01-31")
        for monat in ("2026-12", "2027-01"):
            planer.veroeffentlichen(chef, betrieb, monat)
    # Februar: erste Woche schon eingeteilt, Rest offen
    planer = Planer(db, datetime(2027, 1, 18, 9))
    for betrieb in ("cafe", "halle"):
        planer._monat_sicherstellen(chef, betrieb, "2027-02")
        einteilen(planer, chef, betrieb, "2027-02-01", "2027-02-04")
    db.execute("UPDATE nachricht SET erledigt = '2026-12-21T09:05:00'")

    # Für März ist das Eintragen offen, damit man beides ausprobieren kann: Planen (Februar) und Eintragen (März)
    Planer(db, JETZT).fenster_setzen(chef, "cafe", "2027-03", "2027-01-18T00:00", "2027-01-24T23:59")

    # Ein Tausch wartet auf die Leitung, einer auf die Kollegin
    jetzt, fertig, gefragt = Planer(db, JETZT), 0, set()
    for z in db.execute("SELECT id, p_person FROM schicht WHERE betrieb = 'cafe' AND p_tag BETWEEN '2027-01-22' AND '2027-01-31' ORDER BY p_tag, p_von").fetchall():
        frei = [k for k in (jetzt.kollegen(z["p_person"], z["id"]) if z["p_person"] else []) if k["kann"] and k["id"] not in gefragt]
        if frei and fertig < 2:
            tausch = jetzt.tausch_anfragen(z["p_person"], z["id"], frei[0]["id"])
            if fertig == 0:
                jetzt.tausch_aktion(frei[0]["id"], tausch, "zusagen")
            fertig += 1
            gefragt.add(frei[0]["id"])
    # Und Finja wird gefragt, ob sie Schicht gegen Schicht tauscht
    finja = db.execute("SELECT id FROM person WHERE name = 'Finja'").fetchone()["id"]
    for z in db.execute("SELECT id, p_person FROM schicht WHERE betrieb = 'cafe' AND p_tag BETWEEN '2027-01-22' AND '2027-01-31' AND p_person != ? ORDER BY p_tag, p_von", (finja,)).fetchall():
        dafuer = next((k["schichten"] for k in jetzt.kollegen(z["p_person"], z["id"]) if k["id"] == finja), [])
        if dafuer and z["id"] not in jetzt._im_tausch():
            jetzt.tausch_anfragen(z["p_person"], z["id"], finja, dafuer[0]["id"])
            break
    return ids


def einteilen(planer: Planer, wer: int, betrieb: str, von: str, bis: str) -> None:
    for z in planer.db.execute("SELECT id FROM schicht WHERE betrieb = ? AND tag BETWEEN ? AND ? AND person IS NULL ORDER BY tag, von", (betrieb, von, bis)).fetchall():
        passend = [p for p in planer.kandidaten(wer, z["id"])["personen"] if p["rang"] == 0 and p["minuten"] < p["soll"]]
        if passend:
            try:
                planer.aendern(wer, z["id"], {"person": passend[0]["id"]})
            except Fehler:
                continue
