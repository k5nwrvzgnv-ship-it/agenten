"""Ablauf des Schichtplans: Fenster, Einteilen, Veröffentlichen, Tausch. Einzige Stelle, die schreibt.

Verfügbarkeit: Fenster je Monat für beide Betriebe gemeinsam (bald, offen, zu). Mitarbeitende schreiben nur, solange
es offen ist, die Leitung immer. Kein Eintrag heißt "kann".
Plan: Die Leitung ändert die Arbeitsfassung, das Team sieht nur die veröffentlichte (Spalten p_*).
Tausch: angefragt -> zugesagt -> bestaetigt. Abgeben oder Schicht gegen Schicht (gegen). Bis zur Bestätigung bleibt alles, wie es ist.
"""

import csv
import io
import json
from calendar import monthrange
from datetime import date, datetime, timedelta

import regeln
from speicher import schreiben, zugang_beenden

MONATE = ("Januar Februar März April Mai Juni Juli August September Oktober November Dezember").split()
TAGE = ("Mo", "Di", "Mi", "Do", "Fr", "Sa", "So")
FELDER = ("tag", "name", "von", "bis", "pause", "person", "weg")

# (Zustand, Aktion) -> (neuer Zustand, wer darf). Alles andere ist verboten.
TAUSCH = {
    ("angefragt", "zusagen"): ("zugesagt", "an"),
    ("angefragt", "absagen"): ("abgesagt", "an"),
    ("angefragt", "zurueckziehen"): ("zurueckgezogen", "von"),
    ("zugesagt", "zurueckziehen"): ("zurueckgezogen", "von"),
    ("zugesagt", "bestaetigen"): ("bestaetigt", "leitung"),
    ("zugesagt", "ablehnen"): ("abgelehnt", "leitung"),
}
LAUFEND = ("angefragt", "zugesagt")
TAUSCH_TAGE = 28  # so weit darf die Gegenschicht höchstens entfernt liegen
GEGEN = "g.p_tag AS g_tag, g.p_von AS g_von, g.p_bis AS g_bis, g.p_name AS g_name"


class Fehler(Exception):
    def __init__(self, text: str, code: int = 409):
        super().__init__(text)
        self.code = code


def monat_von(tag: date) -> str:
    return f"{tag:%Y-%m}"


def monat_plus(monat: str, n: int) -> str:
    jahr, m = int(monat[:4]), int(monat[5:]) - 1 + n
    return f"{jahr + m // 12}-{m % 12 + 1:02d}"


def grenzen(monat: str) -> tuple[date, date]:
    jahr, m = int(monat[:4]), int(monat[5:])
    return date(jahr, m, 1), date(jahr, m, monthrange(jahr, m)[1])


def tag_text(tag: date) -> str:
    return f"{TAGE[tag.weekday()]} {tag.day}.{tag.month}."


def zeit_text(von: int, bis: int) -> str:
    return f"{regeln.uhr(von)}–{regeln.uhr(bis)}"


def standardfenster(monat: str) -> tuple[datetime, datetime]:
    """Zweite Woche des Vormonats: vom zweiten Montag bis Sonntagabend."""
    erster = grenzen(monat_plus(monat, -1))[0]
    montag = erster + timedelta(days=-erster.weekday() % 7 + 7)
    auf = datetime.combine(montag, datetime.min.time())
    return auf, auf + timedelta(days=6, hours=23, minutes=59)


def _tag(wert) -> date:
    try:
        tag = date.fromisoformat(wert)
    except (TypeError, ValueError):
        raise Fehler("Datum ungültig", 400) from None
    if tag.isoformat() != wert:  # auch 20270210 wäre ein Datum, sortiert in der Datenbank aber falsch
        raise Fehler("Datum ungültig", 400)
    return tag


def _monat(wert) -> str:
    _tag(f"{wert}-01")
    return wert


def _ganz(wert, von: int, bis: int, name: str) -> int:
    if not isinstance(wert, int) or isinstance(wert, bool) or not von <= wert <= bis:
        raise Fehler(f"{name} ungültig", 400)
    return wert


def _text(wert, name: str) -> str:
    wert = " ".join(wert.split()) if isinstance(wert, str) else ""
    if not 1 <= len(wert) <= 40:
        raise Fehler(f"{name} fehlt oder ist zu lang", 400)
    return wert


def _zeiten(von, bis, pause=None) -> tuple[int, int, int]:
    _ganz(von, 0, 1439, "Beginn")
    _ganz(bis, 0, 2880, "Ende")
    if bis <= von:
        bis += 1440
    if not 30 <= bis - von <= 960:
        raise Fehler("Dauer ungültig", 400)
    return von, bis, regeln.pflichtpause(bis - von) if pause is None else _ganz(pause, 0, 180, "Pause")


class Planer:
    def __init__(self, db, jetzt: datetime):
        self.db = db
        self.jetzt = jetzt.replace(tzinfo=None, microsecond=0)
        self.heute = self.jetzt.date()
        self.am = self.jetzt.isoformat()

    # --- Hilfen ---------------------------------------------------------------------------------------------------

    def _eins(self, sql: str, *werte):
        return self.db.execute(sql, werte).fetchone()

    def _alle(self, sql: str, *werte):
        return self.db.execute(sql, werte).fetchall()

    def leitet(self, wer: int, betrieb: str) -> bool:
        return self._eins("SELECT 1 FROM leitung WHERE person = ? AND betrieb = ?", wer, betrieb) is not None

    def _nur_leitung(self, wer: int, betrieb: str) -> None:
        if not self.leitet(wer, betrieb):
            raise Fehler("Kein Zugriff", 403)

    def _schicht(self, nummer) -> dict:
        zeile = self._eins("SELECT s.*, b.gaststaette FROM schicht s JOIN betrieb b ON b.id = s.betrieb WHERE s.id = ?", nummer)
        if zeile is None:
            raise Fehler("Schicht nicht gefunden", 404)
        return dict(zeile)

    def _protokoll(self, wer, betrieb, was, schicht=None, vorher=None, nachher=None, gruppe=None) -> int:
        return self.db.execute(
            "INSERT INTO protokoll (am, wer, betrieb, was, schicht, vorher, nachher, gruppe) VALUES (?,?,?,?,?,?,?,?)",
            (self.am, wer, betrieb, was, schicht, *(None if x is None else json.dumps(x) for x in (vorher, nachher)), gruppe),
        ).lastrowid

    def _regelschicht(self, z: dict, lohn_minijob: int) -> regeln.Schicht:
        return regeln.Schicht(z["id"], _tag(z["tag"]), z["von"], z["bis"], z["pause"], bool(z["gaststaette"]), lohn_minijob)

    def _belegung(self, von: date, bis: date) -> dict[int, list[regeln.Schicht]]:
        """Arbeitsfassung aller Personen in beiden Betrieben."""
        ergebnis: dict[int, list] = {}
        for z in self._alle(
            """SELECT s.*, b.gaststaette, CASE WHEN v.art = 'minijob' THEN v.lohn ELSE 0 END AS mini
               FROM schicht s JOIN betrieb b ON b.id = s.betrieb
               LEFT JOIN vertrag v ON v.person = s.person AND v.betrieb = s.betrieb
               WHERE s.weg = 0 AND s.person IS NOT NULL AND s.tag BETWEEN ? AND ?""", von.isoformat(), bis.isoformat()):
            ergebnis.setdefault(z["person"], []).append(self._regelschicht(z, z["mini"]))
        return ergebnis

    def _umfeld(self, tag: date) -> dict[int, list[regeln.Schicht]]:
        """Belegung im Monat des Tages und eine Woche davor und danach."""
        erster, letzter = grenzen(monat_von(tag))
        return self._belegung(erster - timedelta(days=7), letzter + timedelta(days=7))

    def _verfuegbar(self, von: date, bis: date) -> dict[tuple[int, str], tuple]:
        return {(z["person"], z["tag"]): (z["von"], z["bis"]) for z in self._alle(
            "SELECT * FROM verfuegbar WHERE tag BETWEEN ? AND ?", von.isoformat(), bis.isoformat())}

    def _pruefe(self, schicht: dict, person: int, belegung=None) -> list[dict]:
        tag = _tag(schicht["tag"])
        wer = self._eins(
            """SELECT p.volljaehrig_ab, v.art, v.lohn FROM person p JOIN vertrag v ON v.person = p.id
               WHERE p.id = ? AND v.betrieb = ? AND v.aktiv = 1 AND p.aktiv = 1""", person, schicht["betrieb"])
        if wer is None:
            raise Fehler("Person gehört nicht zum Team", 400)
        belegung = self._umfeld(tag) if belegung is None else belegung
        ab = _tag(wer["volljaehrig_ab"]) if wer["volljaehrig_ab"] else None
        return regeln.pruefe(
            self._regelschicht(schicht, wer["lohn"] if wer["art"] == "minijob" else 0),
            belegung.get(person, []), self._verfuegbar(tag, tag).get((person, schicht["tag"])), ab)

    @staticmethod
    def _rang(funde: list[dict]) -> int:
        """0 passt, 1 geht mit Hinweis, 2 gesperrt."""
        return 2 if any(h["schwere"] == "sperre" for h in funde) else 1 if any(h["regel"] != "kurzfristig" for h in funde) else 0

    def _ohne_sperre(self, schicht: dict, person: int, ohne: int | None = None) -> None:
        """ohne: Schicht, die die Person im selben Zug abgibt."""
        belegung = {person: [s for s in self._umfeld(_tag(schicht["tag"])).get(person, []) if s.id != ohne]}
        sperren = [h["text"] for h in self._pruefe(schicht, person, belegung) if h["schwere"] == "sperre"]
        if sperren:
            raise Fehler("Geht nicht: " + ", ".join(sperren))

    # --- Fenster und Verfügbarkeit --------------------------------------------------------------------------------

    def fenster(self, monat: str) -> dict:
        zeile = self._eins("SELECT oeffnet, schliesst FROM fenster WHERE monat = ?", monat)
        auf, zu = [x.isoformat(timespec="minutes") for x in standardfenster(monat)] if zeile is None else zeile
        jetzt = self.jetzt.isoformat(timespec="minutes")
        return {"monat": monat, "oeffnet": auf, "schliesst": zu, "zustand": "bald" if jetzt < auf else "zu" if jetzt > zu else "offen"}

    def fenster_setzen(self, wer: int, betrieb: str, monat: str, oeffnet: str, schliesst: str) -> None:
        self._nur_leitung(wer, betrieb)
        _monat(monat)
        try:
            auf, zu = [datetime.fromisoformat(x).replace(tzinfo=None) for x in (oeffnet, schliesst)]
        except (TypeError, ValueError):
            raise Fehler("Zeitpunkt ungültig", 400) from None
        if zu <= auf:
            raise Fehler("Ende liegt vor dem Anfang", 400)
        neu = [x.isoformat(timespec="minutes") for x in (auf, zu)]
        with schreiben(self.db):
            self._protokoll(wer, betrieb, "fenster", vorher=self.fenster(monat), nachher=neu)
            self.db.execute("INSERT OR REPLACE INTO fenster VALUES (?,?,?)", (monat, *neu))

    def verfuegbar_setzen(self, wer: int, person: int, eintraege: list[dict]) -> None:
        """Einträge: {tag, kann: bool, von, bis}. kann ohne Zeiten löscht den Eintrag."""
        leitung = self._eins("SELECT l.betrieb FROM leitung l JOIN vertrag v ON v.betrieb = l.betrieb WHERE l.person = ? AND v.person = ?",
                             wer, person)
        if wer != person and leitung is None:
            raise Fehler("Kein Zugriff", 403)
        if not isinstance(eintraege, list) or not 1 <= len(eintraege) <= 62:
            raise Fehler("Einträge ungültig", 400)
        with schreiben(self.db):
            for e in eintraege:
                tag = _tag(e.get("tag"))
                if leitung is None and self.fenster(monat_von(tag))["zustand"] != "offen":
                    raise Fehler("Das Fenster ist zu")
                alt = self._eins("SELECT von, bis, am FROM verfuegbar WHERE person = ? AND tag = ?", person, tag.isoformat())
                self.db.execute("DELETE FROM verfuegbar WHERE person = ? AND tag = ?", (person, tag.isoformat()))
                von = bis = None
                if e.get("kann") and e.get("von") is not None:
                    von, bis = _ganz(e["von"], 0, 1439, "Beginn"), _ganz(e.get("bis"), 1, 1440, "Ende")
                    if bis <= von:
                        if bis == von or bis > 360:
                            raise Fehler("Ende liegt vor dem Beginn", 400)
                        bis += 1440  # bis 2 Uhr nachts
                if not e.get("kann") or von is not None:
                    self.db.execute("INSERT INTO verfuegbar VALUES (?,?,?,?,?,?)", (person, tag.isoformat(), von, bis, self.am, wer))
                self._protokoll(wer, None, "verfuegbar", vorher=None if alt is None else [person, tag.isoformat(), *alt],
                                nachher=[person, tag.isoformat(), bool(e.get("kann")), von, bis])

    # --- Plan der Leitung -----------------------------------------------------------------------------------------

    def _fuellen(self, betrieb: str, monat: str, vorlage: int | None = None) -> None:
        for v in self._alle("SELECT * FROM vorlage WHERE betrieb = ? AND (? IS NULL OR id = ?)", betrieb, vorlage, vorlage):
            self._vorlage_anwenden(v, json.loads(v["bedarf"]), monat)

    def _vorlage_anwenden(self, v, bedarf: list[int], monat: str) -> None:
        """Bringt die Schichten einer Vorlage im Monat auf den Bedarf. Angefasst werden nur leere, die noch niemand geändert hat:
        Besetzte, verschobene und von Hand gelöschte zählen mit, bleiben aber, wie sie sind."""
        erster, letzter = grenzen(monat)
        da: dict[str, list] = {}
        for z in self._alle("""SELECT s.id, s.tag, s.person IS NULL AND s.weg = 0 AND s.p_tag IS NULL
                                      AND NOT EXISTS (SELECT 1 FROM protokoll p WHERE p.was = 'schicht' AND p.schicht = s.id) AS frei
                               FROM schicht s WHERE s.vorlage = ? AND s.tag BETWEEN ? AND ? ORDER BY s.id""", v["id"], erster.isoformat(), letzter.isoformat()):
            da.setdefault(z["tag"], []).append(z)
        for n in range(letzter.day):
            tag = erster + timedelta(days=n)
            if tag < self.heute:
                continue
            hier = da.get(tag.isoformat(), [])
            frei = [z["id"] for z in hier if z["frei"]]
            offen = max(0, bedarf[tag.weekday()] - (len(hier) - len(frei)))
            for nummer in frei[:offen]:
                self.db.execute("UPDATE schicht SET name = ?, von = ?, bis = ?, pause = ? WHERE id = ?", (v["name"], v["von"], v["bis"], v["pause"], nummer))
            for nummer in frei[offen:]:
                self.db.execute("DELETE FROM schicht WHERE id = ?", (nummer,))
            for _ in range(offen - len(frei)):
                self.db.execute("INSERT INTO schicht (betrieb, tag, name, von, bis, pause, vorlage) VALUES (?,?,?,?,?,?,?)",
                                (v["betrieb"], tag.isoformat(), v["name"], v["von"], v["bis"], v["pause"], v["id"]))

    def _offene_monate(self, betrieb: str) -> list[str]:
        return [z["monat"] for z in self._alle("SELECT monat FROM plan WHERE betrieb = ? AND veroeffentlicht IS NULL AND monat >= ?", betrieb, monat_von(self.heute))]

    def _monat_sicherstellen(self, wer: int, betrieb: str, monat: str) -> None:
        """Ein neuer Monat füllt sich beim ersten Ansehen selbst mit den leeren Schichten der Vorlagen."""
        if not monat_von(self.heute) <= monat <= monat_plus(monat_von(self.heute), 2):
            return
        if self._eins("SELECT 1 FROM plan WHERE betrieb = ? AND monat = ?", betrieb, monat):
            return
        if not self._eins("SELECT 1 FROM vorlage WHERE betrieb = ?", betrieb):
            return
        with schreiben(self.db):
            neu = self.db.execute("INSERT OR IGNORE INTO plan (betrieb, monat, gefuellt) VALUES (?,?,?)", (betrieb, monat, self.am))
            if neu.rowcount:
                self._fuellen(betrieb, monat)
                self._protokoll(wer, betrieb, "fuellen", nachher=monat)

    @staticmethod
    def _geaendert(z) -> bool:
        if z["p_tag"] is None or z["p_weg"]:
            return not z["weg"]
        return any(z[f] != z["p_" + f] for f in FELDER)

    def _veroeffentlicht(self, betrieb: str, monat: str) -> bool:
        return self._eins("SELECT 1 FROM plan WHERE betrieb = ? AND monat = ? AND veroeffentlicht IS NOT NULL", betrieb, monat) is not None

    def _aenderungen(self, betrieb: str, monat: str) -> list:
        """Was der Senden-Knopf mitnimmt: alles in veröffentlichten Monaten, dazu der gezeigte Monat."""
        zeilen = self._alle("SELECT * FROM schicht WHERE betrieb = ? AND (tag >= ? OR p_tag >= ?)", betrieb,
                            *[self.heute.isoformat()] * 2)
        fertig = {z["monat"] for z in self._alle("SELECT monat FROM plan WHERE betrieb = ? AND veroeffentlicht IS NOT NULL", betrieb)}
        fertig.add(monat)
        return [z for z in zeilen if self._geaendert(z) and {z["tag"][:7], (z["p_tag"] or z["tag"])[:7]} & fertig]

    def woche(self, wer: int, betrieb: str, montag: str) -> dict:
        self._nur_leitung(wer, betrieb)
        start = _tag(montag)
        start -= timedelta(days=start.weekday())
        ende, monat = start + timedelta(days=6), monat_von(start + timedelta(days=3))
        for m in sorted({monat_von(start), monat_von(ende)}):
            self._monat_sicherstellen(wer, betrieb, m)
        belegung = self._belegung(min(start, grenzen(monat)[0]) - timedelta(days=7), max(ende, grenzen(monat)[1]) + timedelta(days=7))
        fenster = self.fenster(monat)
        team = {}
        for z in self._alle("""SELECT p.id, p.name, p.gesehen, v.* FROM vertrag v JOIN person p ON p.id = v.person
                               WHERE v.betrieb = ? ORDER BY p.name COLLATE NOCASE""", betrieb):
            team[z["person"]] = {"id": z["person"], "name": z["name"], "minuten": 0, "soll": round(z["wochenstunden"] * regeln.WOCHEN_JE_MONAT * 60),
                                 "aktiv": z["aktiv"], "vertrag": z, "da": z["gesehen"] >= fenster["oeffnet"]}
        erster, letzter = grenzen(monat)
        for z in self._alle("SELECT * FROM schicht WHERE betrieb = ? AND weg = 0 AND person IS NOT NULL AND tag BETWEEN ? AND ?",
                            betrieb, erster.isoformat(), letzter.isoformat()):
            team[z["person"]]["minuten"] += regeln.arbeitsminuten(_tag(z["tag"]), z["von"], z["bis"], z["pause"])
        tage = [{"tag": (start + timedelta(days=n)).isoformat(), "schichten": [], "minuten": 0, "kosten": 0} for n in range(7)]
        for z in self._alle("""SELECT s.*, b.gaststaette FROM schicht s JOIN betrieb b ON b.id = s.betrieb
                               WHERE s.betrieb = ? AND s.weg = 0 AND s.tag BETWEEN ? AND ? ORDER BY s.von, s.bis, s.id""",
                            betrieb, start.isoformat(), ende.isoformat()):
            z, tag = dict(z), _tag(z["tag"])
            minuten = regeln.arbeitsminuten(tag, z["von"], z["bis"], z["pause"])
            ziel = tage[tag.weekday()]
            funde, passt = [], {}
            if tag >= self.heute:  # fürs Ziehen: wer passt hier nicht ohne Weiteres?
                for m in team.values():
                    if m["aktiv"] and m["id"] != z["person"]:
                        h = self._pruefe(z, m["id"], belegung)
                        if h:
                            passt[m["id"]] = [self._rang(h), ", ".join(x["text"] for x in h)]
            if z["person"] is not None:
                mensch = team[z["person"]]
                v = mensch["vertrag"]
                ziel["kosten"] += regeln.kosten_cent(minuten, v["lohn"], v["art"], tag, v["aufschlag"])
                if tag >= self.heute and mensch["aktiv"]:
                    funde = self._pruefe(z, z["person"], belegung)
            ziel["minuten"] += minuten if z["person"] is not None else 0
            ziel["schichten"].append({
                **{f: z[f] for f in ("id", "tag", "name", "von", "bis", "pause", "person")},
                "wer": team[z["person"]]["name"] if z["person"] is not None else None,
                "entwurf": self._geaendert(z), "neu": self._geaendert(z) and self._veroeffentlicht(betrieb, z["tag"][:7]), "hinweise": funde, "passt": passt})
        verfuegbar = self._verfuegbar(start, ende)
        for ziel in tage:
            ziel["vorschlaege"] = self._vorschlaege(ziel, [m for m in team.values() if m["aktiv"]], verfuegbar) if ziel["tag"] >= self.heute.isoformat() else []
        return {
            **self._stand(wer, betrieb, monat), "montag": start.isoformat(), "tage": tage,
            "team": [{k: m[k] for k in ("id", "name", "minuten", "soll", "da")} for m in team.values() if m["aktiv"]],
        }

    def _stand(self, wer: int, betrieb: str, monat: str) -> dict:
        """Was Woche und Monat der Leitung gemeinsam zeigen: Fenster, offene Änderungen, wartende Tausche und Nachrichten."""
        aenderungen, fertig, fenster = self._aenderungen(betrieb, monat), self._veroeffentlicht(betrieb, monat), self.fenster(monat)
        erster, letzter = grenzen(monat)
        return {
            "betrieb": betrieb, "monat": monat, "heute": self.heute.isoformat(),
            "fenster": fenster, "veroeffentlicht": fertig, "aenderungen": len(aenderungen) if fertig or fenster["zustand"] == "zu" else 0,
            "monat_offen": self._eins("SELECT COUNT(*) FROM schicht WHERE betrieb = ? AND weg = 0 AND person IS NULL AND tag BETWEEN ? AND ?",
                                      betrieb, max(erster, self.heute).isoformat(), letzter.isoformat())[0],
            "zurueck": bool(self._letzte(wer, betrieb)), "tausch": self._tausche(betrieb),
            "nachrichten": [dict(z) for z in self._alle(
                """SELECT n.id, n.text, p.name FROM nachricht n LEFT JOIN person p ON p.id = n.person
                   WHERE n.betrieb = ? AND n.erledigt IS NULL ORDER BY n.id""", betrieb)],
        }

    def monat(self, wer: int, betrieb: str, monat: str) -> dict:
        """Der ganze Monat auf einen Blick: je Tag die Schichten, besetzt oder offen."""
        self._nur_leitung(wer, betrieb)
        self._monat_sicherstellen(wer, betrieb, _monat(monat))
        erster, letzter = grenzen(monat)
        belegung = self._umfeld(erster)
        tage = [{"tag": (erster + timedelta(days=n)).isoformat(), "schichten": []} for n in range(letzter.day)]
        for z in self._alle("""SELECT s.*, b.gaststaette, p.name AS wer, p.aktiv AND v.aktiv AS im_team
                               FROM schicht s JOIN betrieb b ON b.id = s.betrieb LEFT JOIN person p ON p.id = s.person
                               LEFT JOIN vertrag v ON v.person = s.person AND v.betrieb = s.betrieb
                               WHERE s.betrieb = ? AND s.weg = 0 AND s.tag BETWEEN ? AND ? ORDER BY s.von, s.bis, s.id""",
                            betrieb, erster.isoformat(), letzter.isoformat()):
            z, tag = dict(z), _tag(z["tag"])
            pruefen = z["im_team"] and tag >= self.heute
            tage[tag.day - 1]["schichten"].append({
                **{f: z[f] for f in ("name", "von", "bis", "wer")}, "entwurf": self._geaendert(z),
                "hinweis": bool(pruefen and self._pruefe(z, z["person"], belegung))})
        return {**self._stand(wer, betrieb, monat), "tage": tage}

    @staticmethod
    def _vorschlaege(tag: dict, team: list[dict], verfuegbar: dict) -> list[dict]:
        """Wer kann an einem Tag mit offenen Schichten? Erst wer ohne Hinweis passt, darin die mit den meisten offenen Stunden."""
        offen = [s["passt"] for s in tag["schichten"] if s["person"] is None]
        liste = []
        for m in team:
            zeit = verfuegbar.get((m["id"], tag["tag"]))
            rang = min((passt.get(m["id"], [0])[0] for passt in offen), default=2)
            if rang < 2 and zeit != (None, None):
                liste.append({"id": m["id"], "zeit": zeit, "rang": rang, "voll": m["minuten"] / m["soll"]})
        liste.sort(key=lambda v: (v["rang"], v["voll"]))
        return [{k: v[k] for k in ("id", "zeit", "rang")} for v in liste]

    def kandidaten(self, wer: int, nummer: int) -> dict:
        """Wer kann diese Schicht übernehmen? Passende zuerst, darin die mit den meisten offenen Stunden."""
        schicht = self._schicht(nummer)
        self._nur_leitung(wer, schicht["betrieb"])
        tag = _tag(schicht["tag"])
        belegung, monat = self._umfeld(tag), grenzen(schicht["tag"][:7])
        minuten = regeln.arbeitsminuten(tag, schicht["von"], schicht["bis"], schicht["pause"])
        hier = {z["person"]: z["m"] for z in self._alle(
            "SELECT person, SUM(bis - von - pause) AS m FROM schicht WHERE betrieb = ? AND weg = 0 AND tag BETWEEN ? AND ? AND id != ? GROUP BY person",
            schicht["betrieb"], *[t.isoformat() for t in monat], nummer)}
        liste = []
        for v in self._alle("""SELECT v.*, p.name FROM vertrag v JOIN person p ON p.id = v.person
                               WHERE v.betrieb = ? AND v.aktiv = 1 AND p.aktiv = 1""", schicht["betrieb"]):
            funde = self._pruefe(schicht, v["person"], belegung)
            if regeln.kurzfristig(tag, self.heute) and v["person"] != schicht["p_person"]:
                funde.append(regeln.hinweis("kurzfristig", "warnung", "unter 4 Tagen"))
            soll = round(v["wochenstunden"] * regeln.WOCHEN_JE_MONAT * 60)
            liste.append({"id": v["person"], "name": v["name"], "minuten": hier.get(v["person"], 0), "soll": soll, "hinweise": funde, "rang": self._rang(funde),
                          "kosten": regeln.kosten_cent(minuten, v["lohn"], v["art"], tag, v["aufschlag"])})
        liste.sort(key=lambda k: (k["rang"], k["minuten"] / k["soll"] if k["soll"] else 1, k["name"].casefold()))
        return {"schicht": {f: schicht[f] for f in ("id", "tag", "name", "von", "bis", "pause", "person")}, "dauer": minuten, "personen": liste}

    def _setzen(self, nummer: int, werte: dict) -> None:
        self.db.execute(f"UPDATE schicht SET {', '.join(f + ' = ?' for f in FELDER)} WHERE id = ?", (*[werte[f] for f in FELDER], nummer))

    def anlegen(self, wer: int, betrieb: str, tag: str, name: str, von: int, bis: int, pause=None) -> int:
        self._nur_leitung(wer, betrieb)
        if _tag(tag) < self.heute:
            raise Fehler("Der Tag ist vorbei")
        zeiten = _zeiten(von, bis, pause)
        with schreiben(self.db):
            nummer = self.db.execute("INSERT INTO schicht (betrieb, tag, name, von, bis, pause) VALUES (?,?,?,?,?,?)",
                                     (betrieb, tag, _text(name, "Name"), *zeiten)).lastrowid
            z = self._schicht(nummer)
            nachher = {f: z[f] for f in FELDER}
            self._protokoll(wer, betrieb, "schicht", nummer, {**nachher, "weg": 1}, nachher)
        return nummer

    def aendern(self, wer: int, nummer: int, neu: dict, war: dict | None = None) -> dict:
        """Einteilen (person), Zeiten, Name, Tag oder löschen (weg). Nur die genannten Felder ändern sich. Gibt den neuen Stand zurück.
        war: was die Leitung vor sich sah. Hat inzwischen jemand anders daran geändert, passiert nichts."""
        with schreiben(self.db):
            z = self._schicht(nummer)
            self._nur_leitung(wer, z["betrieb"])
            if not isinstance(neu, dict) or not neu or set(neu) - set(FELDER):
                raise Fehler("Felder ungültig", 400)
            if z["weg"]:
                raise Fehler("Schicht ist gelöscht")
            if war is not None and any(z[f] != wert for f, wert in war.items() if f in FELDER):
                raise Fehler("Wurde gerade geändert")
            vorher = {f: z[f] for f in FELDER}
            if "tag" in neu:
                _tag(neu["tag"])
            if min(z["tag"], neu.get("tag", z["tag"])) < self.heute.isoformat():
                raise Fehler("Der Tag ist vorbei")
            if "name" in neu:
                neu["name"] = _text(neu["name"], "Name")
            if {"von", "bis", "pause"} & set(neu):
                # Neue Zeiten ohne Pause: gesetzliche Pause, sonst bleibt die eingetragene
                pause = neu.get("pause", None if {"von", "bis"} & set(neu) else z["pause"])
                neu["von"], neu["bis"], neu["pause"] = _zeiten(neu.get("von", z["von"]), neu.get("bis", z["bis"]), pause)
            nachher = {**vorher, **neu, "weg": int(bool(neu.get("weg")))}
            if nachher["person"] is not None and not nachher["weg"]:
                _ganz(nachher["person"], 1, 10**9, "Person")
                self._ohne_sperre({**z, **nachher}, nachher["person"])
            if nachher != vorher:
                self._setzen(nummer, nachher)
                self._protokoll(wer, z["betrieb"], "schicht", nummer, vorher, nachher)
        return nachher

    def umsetzen(self, wer: int, von: int, auf: int, war: list | None = None) -> None:
        """Schicht auf Schicht gezogen: Die Personen tauschen. Ist eine Schicht leer, wandert die Person dorthin."""
        with schreiben(self.db):
            a, b = self._schicht(von), self._schicht(auf)
            self._nur_leitung(wer, a["betrieb"])
            if war is not None and war != [a["person"], b["person"]]:
                raise Fehler("Wurde gerade geändert")
            if a["betrieb"] != b["betrieb"] or a["weg"] or b["weg"] or a["person"] == b["person"]:
                raise Fehler("Geht nicht")
            if min(a["tag"], b["tag"]) < self.heute.isoformat():
                raise Fehler("Der Tag ist vorbei")
            neu = [(z, {f: z[f] for f in FELDER}, {**{f: z[f] for f in FELDER}, "person": person}) for z, person in ((a, b["person"]), (b, a["person"]))]
            for z, _, nachher in neu:
                self._setzen(z["id"], nachher)
            for z, _, nachher in neu:  # erst prüfen, wenn beide umgesetzt sind
                if nachher["person"] is not None:
                    self._ohne_sperre({**z, **nachher}, nachher["person"])
            erste = None
            for z, vorher, nachher in neu:
                schritt = self._protokoll(wer, a["betrieb"], "schicht", z["id"], vorher, nachher, erste)
                erste = erste or schritt

    def _letzte(self, wer: int, betrieb: str) -> list:
        """Letzte eigene Änderung der vergangenen zwölf Stunden (mit allen Schritten), wenn seitdem niemand daran war."""
        p = self._eins("""SELECT * FROM protokoll WHERE was IN ('schicht', 'vorlage_weg', 'person_weg') AND wer = ? AND betrieb = ? AND zurueck = 0 AND am >= ?
                          ORDER BY id DESC LIMIT 1""", wer, betrieb, (self.jetzt - timedelta(hours=12)).isoformat())
        if p is None:
            return []
        if p["was"] == "vorlage_weg":
            return [] if self._eins("SELECT 1 FROM vorlage WHERE id = ?", json.loads(p["vorher"])["vorlage"]["id"]) else [p]
        if p["was"] == "person_weg":  # wieder angelegt, auch unter demselben Namen: dann bleibt es dabei
            nummer = json.loads(p["vorher"])["person"]
            name = self._eins("SELECT name FROM person WHERE id = ?", nummer)["name"].casefold()
            wieder = self._eins("SELECT 1 FROM vertrag WHERE person = ? AND betrieb = ? AND aktiv = 1", nummer, betrieb) or self.leitet(nummer, betrieb)
            return [] if wieder or any(z["name"].casefold() == name for z in self._alle("SELECT name FROM person WHERE aktiv = 1 AND id != ?", nummer)) else [p]
        schritte = [p] if p["gruppe"] is None else self._alle("SELECT * FROM protokoll WHERE id = ? OR gruppe = ? ORDER BY id DESC", p["gruppe"], p["gruppe"])
        for s in schritte:
            z = self._schicht(s["schicht"])
            if {f: z[f] for f in FELDER} != json.loads(s["nachher"]):
                return []
        return schritte

    def rueckgaengig(self, wer: int, betrieb: str) -> str | None:
        """Gibt den Tag zurück, an dem sich etwas getan hat. Bei Wochenschicht und Person gibt es keinen."""
        self._nur_leitung(wer, betrieb)
        with schreiben(self.db):
            schritte = self._letzte(wer, betrieb)
            if not schritte:
                raise Fehler("Nichts rückgängig zu machen")
            if schritte[0]["was"] != "schicht":
                self._zurueckholen(betrieb, schritte[0]["was"], json.loads(schritte[0]["vorher"]))
                self.db.execute("UPDATE protokoll SET zurueck = 1 WHERE id = ?", (schritte[0]["id"],))
                self._protokoll(wer, betrieb, "rueckgaengig", nachher=schritte[0]["id"])
                return None
            alte = [(s, json.loads(s["vorher"])) for s in schritte]
            for s, alt in alte:
                self._setzen(s["schicht"], alt)
            for s, alt in alte:
                if alt["person"] is not None and not alt["weg"]:
                    self._ohne_sperre({**self._schicht(s["schicht"]), **alt}, alt["person"])
                self.db.execute("UPDATE protokoll SET zurueck = 1 WHERE id = ?", (s["id"],))
                self._protokoll(wer, betrieb, "rueckgaengig", s["schicht"])
        return alte[-1][1]["tag"]

    def _zurueckholen(self, betrieb: str, was: str, alt: dict) -> None:
        if was == "vorlage_weg":
            self.db.execute("INSERT INTO vorlage (id, betrieb, name, von, bis, pause, bedarf) VALUES (:id, :betrieb, :name, :von, :bis, :pause, :bedarf)", alt["vorlage"])
            self.db.executemany("INSERT INTO schicht (betrieb, tag, name, von, bis, pause, vorlage) VALUES (?,?,?,?,?,?,?)", alt["schichten"])
            return
        # Vertrag und Einträge sind noch da. Der Zugang endete mit dem Entfernen, dafür braucht es eine neue Einladung
        self.db.execute("UPDATE person SET aktiv = 1 WHERE id = ?", (alt["person"],))
        if alt["vertrag"]:
            self.db.execute("UPDATE vertrag SET aktiv = 1 WHERE person = ? AND betrieb = ?", (alt["person"], betrieb))
        if alt["leitung"]:
            self.db.execute("INSERT OR IGNORE INTO leitung VALUES (?,?)", (alt["person"], betrieb))

    def veroeffentlichen(self, wer: int, betrieb: str, monat: str) -> int:
        self._nur_leitung(wer, betrieb)
        _monat(monat)
        with schreiben(self.db):
            erstmals = not self._veroeffentlicht(betrieb, monat)
            if erstmals and self.fenster(monat)["zustand"] != "zu":
                raise Fehler("Das Team kann noch eintragen")
            zeilen = self._aenderungen(betrieb, monat)
            post: dict[int, list[str]] = {}
            kurz: set[int] = set()
            for z in zeilen:
                sichtbar = z["p_tag"] is not None and not z["p_weg"]
                alt = z["p_person"] if sichtbar else None
                neu = None if z["weg"] else z["person"]
                # Der erste Plan eines Monats geht als eine Nachricht an alle, nicht als viele einzelne
                leise = erstmals and (z["p_tag"] or z["tag"])[:7] == monat == z["tag"][:7]
                gleich = alt == neu and all(z[f] == z["p_" + f] for f in ("tag", "von", "bis"))
                if not leise and not gleich:
                    jetzt = f"{tag_text(_tag(z['tag']))} {zeit_text(z['von'], z['bis'])} {z['name']}"
                    if alt is not None and alt == neu:
                        post.setdefault(neu, []).append(f"{tag_text(_tag(z['p_tag']))} {zeit_text(z['p_von'], z['p_bis'])} ist jetzt {jetzt}")
                    elif alt is not None:
                        post.setdefault(alt, []).append(f"{tag_text(_tag(z['p_tag']))} {zeit_text(z['p_von'], z['p_bis'])} {z['p_name']} entfällt")
                    if neu is not None and alt != neu:
                        post.setdefault(neu, []).append(f"{jetzt} kommt dazu")
                    if neu is not None and regeln.kurzfristig(_tag(z["tag"]), self.heute):
                        kurz.add(neu)
                if not gleich:
                    self._hinfaellig(z["id"])
                self.db.execute("""UPDATE schicht SET p_tag = tag, p_name = name, p_von = von, p_bis = bis, p_pause = pause, p_person = person,
                                   p_weg = weg, p_am = ?, folge = folge + 1 WHERE id = ?""", (self.am, z["id"]))
            if erstmals:
                self.db.execute("""INSERT INTO plan (betrieb, monat, gefuellt, veroeffentlicht) VALUES (?,?,?,?)
                                   ON CONFLICT (betrieb, monat) DO UPDATE SET veroeffentlicht = excluded.veroeffentlicht""",
                                (betrieb, monat, self.am, self.am))
                self._nachricht(betrieb, None, f"Der Plan für {MONATE[int(monat[5:]) - 1]} steht.")
            for person, saetze in post.items():
                frage = " Geht das bei dir?" if person in kurz else ""
                self._nachricht(betrieb, person, "Planänderung: " + "; ".join(saetze) + "." + frage)
            self._protokoll(wer, betrieb, "veroeffentlichen", nachher={"monat": monat, "schichten": [z["id"] for z in zeilen]})
        return len(zeilen)

    def _nachricht(self, betrieb: str, person: int | None, text: str) -> None:
        self.db.execute("INSERT INTO nachricht (betrieb, person, text, am) VALUES (?,?,?,?)", (betrieb, person, text, self.am))

    def nachricht_erledigt(self, wer: int, nummer: int) -> None:
        z = self._eins("SELECT betrieb FROM nachricht WHERE id = ?", nummer)
        if z is None:
            raise Fehler("Nachricht nicht gefunden", 404)
        self._nur_leitung(wer, z["betrieb"])
        with schreiben(self.db):
            self.db.execute("UPDATE nachricht SET erledigt = ? WHERE id = ? AND erledigt IS NULL", (self.am, nummer))

    # --- Tausch ---------------------------------------------------------------------------------------------------

    def _tausche(self, betrieb: str) -> list[dict]:
        return [dict(z) for z in self._alle(
            f"""SELECT t.id, s.p_tag AS tag, s.p_von AS von_zeit, s.p_bis AS bis_zeit, s.p_name AS name, a.name AS von, b.name AS an, {GEGEN}
                FROM tausch t JOIN schicht s ON s.id = t.schicht JOIN person a ON a.id = t.von JOIN person b ON b.id = t.an
                LEFT JOIN schicht g ON g.id = t.gegen
                WHERE s.betrieb = ? AND t.zustand = 'zugesagt' AND MIN(s.p_tag, COALESCE(g.p_tag, s.p_tag)) >= ?
                ORDER BY s.p_tag, s.p_von""", betrieb, self.heute.isoformat())]

    def _hinfaellig(self, schicht: int) -> None:
        self.db.execute("UPDATE tausch SET zustand = 'hinfaellig', geaendert = ? WHERE ? IN (schicht, gegen) AND zustand IN (?,?)", (self.am, schicht, *LAUFEND))

    def _im_tausch(self) -> set[int]:
        """Schichten, über die gerade verhandelt wird. Ist eine der beiden vorbei, ist es auch die Anfrage."""
        return {nummer for z in self._alle(
            """SELECT t.schicht, t.gegen FROM tausch t JOIN schicht s ON s.id = t.schicht LEFT JOIN schicht g ON g.id = t.gegen
               WHERE t.zustand IN (?,?) AND MIN(s.p_tag, COALESCE(g.p_tag, s.p_tag)) >= ?""", *LAUFEND, self.heute.isoformat())
            for nummer in z if nummer is not None}

    def _meine(self, person: int, nummer: int) -> dict:
        """Veröffentlichte, noch nicht begonnene eigene Schicht, so wie das Team sie sieht."""
        z = self._schicht(nummer)
        if z["p_person"] != person or z["p_weg"]:
            raise Fehler("Nicht deine Schicht", 403)
        beginn = regeln.zeitpunkt(_tag(z["p_tag"]), z["p_von"])
        if beginn <= self.jetzt.replace(tzinfo=regeln.ZONE):
            raise Fehler("Die Schicht hat schon begonnen")
        return z

    def kollegen(self, person: int, nummer: int) -> list[dict]:
        """Wer könnte die Schicht übernehmen (kann), und welche Schichten könnte man dafür bekommen, die nächsten zuerst?
        Gründe bleiben privat, gezeigt wird nur, was für beide passt."""
        z = self._meine(person, nummer)
        schicht, tag, rand = {**z, **{f: z["p_" + f] for f in FELDER}}, _tag(z["p_tag"]), timedelta(days=TAUSCH_TAGE)
        belegung = self._belegung(tag - rand - timedelta(days=38), tag + rand + timedelta(days=38))  # ganze Monate für die Minijob-Grenze

        def passt(was: dict, wer: int, ohne: int | None = None) -> bool:
            funde = self._pruefe(was, wer, {wer: [s for s in belegung.get(wer, []) if s.id != ohne]})
            return not any(h["schwere"] == "sperre" or h["regel"] == "verfuegbar" for h in funde)

        vergeben, jetzt = self._im_tausch(), self.jetzt.replace(tzinfo=regeln.ZONE)
        andere: dict[int, list[dict]] = {}
        for g in map(dict, self._alle(
                """SELECT s.*, b.gaststaette FROM schicht s JOIN betrieb b ON b.id = s.betrieb
                   WHERE s.betrieb = ? AND s.p_weg = 0 AND s.p_person != ? AND s.p_tag BETWEEN ? AND ?""",
                z["betrieb"], person, max(self.heute, tag - rand).isoformat(), (tag + rand).isoformat())):
            gleich = all(g["p_" + f] == schicht[f] for f in ("tag", "von", "bis", "name"))
            if g["id"] in vergeben or gleich or self._geaendert(g) or regeln.zeitpunkt(_tag(g["p_tag"]), g["p_von"]) <= jetzt:
                continue
            andere.setdefault(g["p_person"], []).append(g)
        liste = []
        for v in self._alle("""SELECT v.person, p.name FROM vertrag v JOIN person p ON p.id = v.person
                               WHERE v.betrieb = ? AND v.aktiv = 1 AND p.aktiv = 1 AND p.id != ? ORDER BY p.name COLLATE NOCASE""", z["betrieb"], person):
            dafuer = [g for g in andere.get(v["person"], []) if passt(schicht, v["person"], g["id"]) and passt(g, person, nummer)]
            dafuer.sort(key=lambda g: (abs((_tag(g["tag"]) - tag).days), g["tag"], g["von"]))
            kann = passt(schicht, v["person"])
            if kann or dafuer:
                liste.append({"id": v["person"], "name": v["name"], "kann": kann, "schichten": [{f: g[f] for f in ("id", "tag", "von", "bis", "name")} for g in dafuer]})
        return liste

    def tausch_anfragen(self, von: int, nummer: int, an: int, gegen: int | None = None) -> int:
        """Ohne gegen gibt man die Schicht nur ab."""
        with schreiben(self.db):
            z = self._meine(von, nummer)
            if self._geaendert(z):
                raise Fehler("Die Leitung ändert diese Schicht gerade")
            if nummer in self._im_tausch():
                raise Fehler("Es läuft schon eine Anfrage")
            k = next((k for k in self.kollegen(von, nummer) if k["id"] == an), None)
            if k is None or (gegen is None and not k["kann"]):
                raise Fehler("Diese Person kann nicht übernehmen")
            if gegen is not None and gegen not in {g["id"] for g in k["schichten"]}:
                raise Fehler("Diese Schicht geht gerade nicht")
            tausch = self.db.execute("INSERT INTO tausch (schicht, von, an, zustand, angefragt, geaendert, gegen) VALUES (?,?,?,'angefragt',?,?,?)",
                                     (nummer, von, an, self.am, self.am, gegen)).lastrowid
            self._protokoll(von, z["betrieb"], "tausch", nummer, nachher={"tausch": tausch, "an": an, "gegen": gegen, "zustand": "angefragt"})
        return tausch

    def tausch_aktion(self, wer: int, nummer: int, aktion: str) -> str:
        with schreiben(self.db):
            t = self._eins("SELECT * FROM tausch WHERE id = ?", nummer)
            if t is None:
                raise Fehler("Anfrage nicht gefunden", 404)
            z = self._schicht(t["schicht"])
            if (t["zustand"], aktion) not in TAUSCH:
                if wer not in (t["von"], t["an"]) and not self.leitet(wer, z["betrieb"]):
                    raise Fehler("Kein Zugriff", 403)
                raise Fehler("Die Anfrage ist schon erledigt")
            neu, rolle = TAUSCH[t["zustand"], aktion]
            if not (self.leitet(wer, z["betrieb"]) if rolle == "leitung" else wer == t[rolle]):
                raise Fehler("Kein Zugriff", 403)
            # Je Schicht: bei wem sie ist, wer sie bekommt und was diese Person dafür abgibt
            wege = [(t["schicht"], t["von"], t["an"], t["gegen"])]
            if t["gegen"] is not None:
                wege.append((t["gegen"], t["an"], t["von"], t["schicht"]))
            if aktion in ("zusagen", "bestaetigen"):
                for schicht, hat, bekommt, gibt in wege:
                    s = self._meine(hat, schicht)
                    if self._geaendert(s):
                        raise Fehler("Die Schicht hat sich geändert")
                    self._ohne_sperre(s, bekommt, gibt)
            if neu == "bestaetigt":
                for schicht, _, bekommt, _ in wege:
                    self.db.execute("UPDATE schicht SET person = ?, p_person = ?, p_am = ?, folge = folge + 1 WHERE id = ?",
                                    (bekommt, bekommt, self.am, schicht))
            if rolle == "leitung":
                namen = {i: self._eins("SELECT name FROM person WHERE id = ?", i)["name"] for i in (t["von"], t["an"])}
                saetze = []
                for schicht, hat, bekommt, _ in wege:
                    s = self._schicht(schicht)
                    wort = f"übernimmt {namen[bekommt]}" if neu == "bestaetigt" else f"bleibt bei {namen[hat]}"
                    saetze.append(f"{tag_text(_tag(s['p_tag']))} {zeit_text(s['p_von'], s['p_bis'])} {s['p_name']} {wort}")
                for person in namen:
                    self._nachricht(z["betrieb"], person, f"Tausch: {', '.join(saetze)}.")
            self.db.execute("UPDATE tausch SET zustand = ?, geaendert = ? WHERE id = ?", (neu, self.am, nummer))
            self._protokoll(wer, z["betrieb"], "tausch", z["id"], vorher=t["zustand"], nachher={"tausch": nummer, "zustand": neu})
        return neu

    # --- Sicht der Mitarbeitenden ---------------------------------------------------------------------------------

    def gesehen(self, person: int) -> None:
        with schreiben(self.db):
            self.db.execute("UPDATE person SET gesehen = ? WHERE id = ?", (self.am, person))

    def meine_schichten(self, person: int, ab: date, bis: date) -> list[dict]:
        return [dict(z) for z in self._alle(
            """SELECT s.id, s.p_tag AS tag, s.p_name AS name, s.p_von AS von, s.p_bis AS bis, s.p_pause AS pause, s.p_am AS am, s.folge, b.name AS betrieb
               FROM schicht s JOIN betrieb b ON b.id = s.betrieb WHERE s.p_person = ? AND s.p_weg = 0 AND s.p_tag BETWEEN ? AND ?
               ORDER BY s.p_tag, s.p_von""", person, ab.isoformat(), bis.isoformat())]

    def mein(self, wer: int, person: int, monat: str | None) -> dict:
        """Ein Monat mit eigenen Einträgen und Schichten. Ohne Angabe der Monat, bei dem gerade etwas zu tun ist."""
        mensch = self._eins("SELECT id, name, gesehen FROM person WHERE id = ?", person)
        if mensch is None or (wer != person and not self._eins(
                "SELECT 1 FROM leitung l JOIN vertrag v ON v.betrieb = l.betrieb WHERE l.person = ? AND v.person = ?", wer, person)):
            raise Fehler("Kein Zugriff", 403)
        dieser = monat_von(self.heute)
        if monat is None:
            offen = [m for m in (monat_plus(dieser, n) for n in range(3)) if self.fenster(m)["zustand"] == "offen"]
            monat = offen[0] if offen else dieser
        erster, letzter = grenzen(_monat(monat))
        kommende = self.meine_schichten(person, self.heute, self.heute + timedelta(days=62))
        # Beide sehen den laufenden Tausch an ihrer Schicht: mit wem, und welche Schicht dafür kommt
        laufend = {}
        for z in self._alle(
                f"""SELECT t.*, a.name AS von_name, b.name AS an_name, s.p_tag AS tag, s.p_von AS von_zeit, s.p_bis AS bis_zeit, {GEGEN}
                    FROM tausch t JOIN person a ON a.id = t.von JOIN person b ON b.id = t.an
                    JOIN schicht s ON s.id = t.schicht LEFT JOIN schicht g ON g.id = t.gegen
                    WHERE ? IN (t.von, t.an) AND t.zustand IN (?,?) AND MIN(s.p_tag, COALESCE(g.p_tag, s.p_tag)) >= ?""",
                person, *LAUFEND, self.heute.isoformat()):
            von_mir = z["von"] == person
            dafuer = [z["g_tag"], z["g_von"], z["g_bis"]] if von_mir else [z["tag"], z["von_zeit"], z["bis_zeit"]]
            laufend[z["schicht"] if von_mir else z["gegen"]] = {
                "id": z["id"], "zustand": z["zustand"], "von_mir": von_mir, "mit": z["an_name"] if von_mir else z["von_name"],
                "gegen": dafuer if z["gegen"] is not None else None}
        jetzt = self.jetzt.replace(tzinfo=regeln.ZONE)
        kommende = [{**s, "neu": s["am"] > mensch["gesehen"], "tausch": laufend.get(s["id"]),
                     "begonnen": regeln.zeitpunkt(_tag(s["tag"]), s["von"]) <= jetzt} for s in kommende]
        return {
            "id": person, "name": mensch["name"], "heute": self.heute.isoformat(), "monat": monat, "fenster": self.fenster(monat),
            "darf": self.fenster(monat)["zustand"] == "offen" or wer != person,
            "eintraege": {z["tag"]: [z["von"], z["bis"]] for z in self._alle(
                "SELECT tag, von, bis FROM verfuegbar WHERE person = ? AND tag BETWEEN ? AND ?", person, erster.isoformat(), letzter.isoformat())},
            "schichten": self.meine_schichten(person, erster, letzter), "kommende": kommende,
            "anfragen": [dict(z) for z in self._alle(
                f"""SELECT t.id, s.p_tag AS tag, s.p_von AS von_zeit, s.p_bis AS bis_zeit, s.p_name AS name, b.name AS betrieb, p.name AS von, {GEGEN}
                    FROM tausch t JOIN schicht s ON s.id = t.schicht JOIN betrieb b ON b.id = s.betrieb JOIN person p ON p.id = t.von
                    LEFT JOIN schicht g ON g.id = t.gegen
                    WHERE t.an = ? AND t.zustand = 'angefragt' AND MIN(s.p_tag, COALESCE(g.p_tag, s.p_tag)) >= ?
                    ORDER BY s.p_tag""", person, self.heute.isoformat())],
            "monate": [monat_plus(dieser, n) for n in range(4)],
        }

    # --- Team und Vorlagen ----------------------------------------------------------------------------------------

    def betriebe(self, wer: int) -> list[dict]:
        return [dict(z) for z in self._alle("SELECT b.* FROM betrieb b JOIN leitung l ON l.betrieb = b.id WHERE l.person = ? ORDER BY b.rowid", wer)]

    def team(self, wer: int, betrieb: str) -> dict:
        self._nur_leitung(wer, betrieb)
        return {
            "team": [dict(z) for z in self._alle(
                """SELECT p.id, p.name, p.volljaehrig_ab, v.art, v.wochenstunden, v.lohn, v.aufschlag, l.person IS NOT NULL AS leitung
                   FROM person p LEFT JOIN vertrag v ON v.person = p.id AND v.betrieb = ? AND v.aktiv = 1
                   LEFT JOIN leitung l ON l.person = p.id AND l.betrieb = ?
                   WHERE p.aktiv = 1 AND (v.person IS NOT NULL OR l.person IS NOT NULL) ORDER BY p.name COLLATE NOCASE""", betrieb, betrieb)],
            "bekannt": [z["name"] for z in self._alle(
                """SELECT name FROM person WHERE aktiv = 1 AND id NOT IN (SELECT person FROM vertrag WHERE betrieb = ? AND aktiv = 1)
                   ORDER BY name COLLATE NOCASE""", betrieb)],
            "mindestlohn": regeln.werte(self.heute)["mindestlohn"],
        }

    def person_speichern(self, wer: int, betrieb: str, d: dict) -> int:
        """Neu oder ändern. Wer im anderen Betrieb schon steht, wird über den Namen erkannt: eine Person, zwei Verträge."""
        self._nur_leitung(wer, betrieb)
        name = _text(d.get("name"), "Name")
        if d.get("art") not in regeln.ARTEN:
            raise Fehler("Vertragsart ungültig", 400)
        stunden = d.get("wochenstunden")
        if not isinstance(stunden, (int, float)) or isinstance(stunden, bool) or not 0 < stunden <= 48:
            raise Fehler("Wochenstunden ungültig", 400)
        mindest = regeln.werte(self.heute)["mindestlohn"]
        ab = _tag(d["volljaehrig_ab"]).isoformat() if d.get("volljaehrig_ab") else None
        # § 22 MiLoG nimmt Jugendliche ohne Berufsabschluss aus, darum gilt die Untergrenze nur für Erwachsene
        if _ganz(d.get("lohn"), 1, 20000, "Stundenlohn") < mindest and (ab is None or ab <= self.heute.isoformat()):
            raise Fehler(f"Mindestlohn ist {mindest // 100},{mindest % 100:02d} €", 400)
        aufschlag = d.get("aufschlag")
        if aufschlag is not None and (not isinstance(aufschlag, (int, float)) or not 0 <= aufschlag <= 100):
            raise Fehler("Aufschlag ungültig", 400)
        with schreiben(self.db):
            gleich = next((z for z in self._alle("SELECT id, name, volljaehrig_ab FROM person WHERE aktiv = 1") if z["name"].casefold() == name.casefold()), None)
            person = d.get("id")
            if person is None and gleich is not None:
                person = gleich["id"]
                if self._eins("SELECT 1 FROM vertrag WHERE person = ? AND betrieb = ? AND aktiv = 1", person, betrieb):
                    raise Fehler("Den Namen gibt es schon")
                ab = ab or gleich["volljaehrig_ab"]  # der Jugendschutz aus dem anderen Betrieb bleibt
            elif person is None:
                person = self.db.execute("INSERT INTO person (name) VALUES (?)", (name,)).lastrowid
            elif not self._eins("SELECT 1 FROM vertrag WHERE person = ? AND betrieb = ?", person, betrieb) and not self.leitet(person, betrieb):
                raise Fehler("Person gehört nicht zum Team", 404)
            elif gleich is not None and gleich["id"] != person:
                raise Fehler("Den Namen gibt es schon")
            self.db.execute("UPDATE person SET name = ?, volljaehrig_ab = ?, aktiv = 1 WHERE id = ?", (name, ab, person))
            self.db.execute("INSERT OR REPLACE INTO vertrag (person, betrieb, art, wochenstunden, lohn, aufschlag) VALUES (?,?,?,?,?,?)",
                            (person, betrieb, d["art"], stunden, d["lohn"], aufschlag))
            self._protokoll(wer, betrieb, "person", nachher={"person": person, "art": d["art"], "wochenstunden": stunden, "lohn": d["lohn"]})
        return person

    def person_entfernen(self, wer: int, betrieb: str, person: int) -> None:
        """Endet damit alles, was die Person hier hatte, ist sie sofort abgemeldet."""
        self._nur_leitung(wer, betrieb)
        if person == wer:
            raise Fehler("Das geht nicht bei dir selbst")
        with schreiben(self.db):
            if self._eins("SELECT 1 FROM schicht WHERE betrieb = ? AND tag >= ? AND weg = 0 AND person = ?", betrieb, self.heute.isoformat(), person):
                raise Fehler("Ist noch eingeteilt")
            vertrag = self._eins("SELECT 1 FROM vertrag WHERE betrieb = ? AND person = ? AND aktiv = 1", betrieb, person)
            leitung = self.leitet(person, betrieb)
            if not vertrag and not leitung:
                raise Fehler("Person gehört nicht zum Team", 404)
            self.db.execute("UPDATE vertrag SET aktiv = 0 WHERE betrieb = ? AND person = ?", (betrieb, person))
            self.db.execute("DELETE FROM leitung WHERE person = ? AND betrieb = ?", (person, betrieb))
            self._verabschieden(person)
            self._protokoll(wer, betrieb, "person_weg", vorher={"person": person, "vertrag": bool(vertrag), "leitung": leitung})

    def leitung_setzen(self, wer: int, betrieb: str, person: int, an: bool) -> None:
        """Wer leitet, plant, sieht Löhne und lädt ein. Sich selbst kann das niemand nehmen, so bleibt immer jemand übrig."""
        self._nur_leitung(wer, betrieb)
        if person == wer:
            raise Fehler("Das geht nicht bei dir selbst")
        with schreiben(self.db):
            if an:
                if not self._eins("SELECT 1 FROM vertrag v JOIN person p ON p.id = v.person WHERE v.person = ? AND v.betrieb = ? AND v.aktiv = 1 AND p.aktiv = 1", person, betrieb):
                    raise Fehler("Person gehört nicht zum Team", 404)
                self.db.execute("INSERT OR IGNORE INTO leitung VALUES (?,?)", (person, betrieb))
            else:
                self.db.execute("DELETE FROM leitung WHERE person = ? AND betrieb = ?", (person, betrieb))
                self._verabschieden(person)
            self._protokoll(wer, betrieb, "leitung", nachher={"person": person, "an": bool(an)})

    def leitung_ohne_vertrag(self, wer: int, betrieb: str, name: str, person: int | None = None) -> int:
        """Leitet, steht aber selbst nicht im Plan: kein Vertrag, keine Stunden, kein Lohn."""
        self._nur_leitung(wer, betrieb)
        name = _text(name, "Name")
        with schreiben(self.db):
            gleich = next((z["id"] for z in self._alle("SELECT id, name FROM person WHERE aktiv = 1") if z["name"].casefold() == name.casefold()), None)
            if person is not None:
                if not self.leitet(person, betrieb):
                    raise Fehler("Person gehört nicht zum Team", 404)
                if gleich not in (None, person):
                    raise Fehler("Den Namen gibt es schon")
                self.db.execute("UPDATE person SET name = ? WHERE id = ?", (name, person))
            else:
                person = gleich or self.db.execute("INSERT INTO person (name) VALUES (?)", (name,)).lastrowid
                self.db.execute("INSERT OR IGNORE INTO leitung VALUES (?,?)", (person, betrieb))
            self._protokoll(wer, betrieb, "leitung", nachher={"person": person, "an": True})
        return person

    def _verabschieden(self, person: int) -> None:
        """Ohne Vertrag und ohne Leitung ist niemand mehr dabei: sofort abgemeldet, Zugang gelöscht."""
        if self.db.execute("""UPDATE person SET aktiv = 0 WHERE id = ? AND id NOT IN (SELECT person FROM vertrag WHERE aktiv = 1)
                              AND id NOT IN (SELECT person FROM leitung)""", (person,)).rowcount:
            zugang_beenden(self.db, person)

    def einladbar(self, wer: int, person: int) -> bool:
        """Mit einer Einladung bekommt man den Zugang der Person. Darum nur, wer alles leitet, was die Person selbst leitet."""
        return person != wer and not self._eins(
            "SELECT 1 FROM leitung WHERE person = ? AND betrieb NOT IN (SELECT betrieb FROM leitung WHERE person = ?)", person, wer)

    def einladen(self, wer: int, betrieb: str, person: int) -> None:
        """Prüft die Rechte und hält die Einladung fest. Den Link selbst macht anmeldung.py."""
        self._nur_leitung(wer, betrieb)
        if not self._eins("""SELECT 1 FROM person WHERE id = ? AND aktiv = 1 AND id IN (SELECT person FROM vertrag WHERE betrieb = ? AND aktiv = 1
                             UNION SELECT person FROM leitung WHERE betrieb = ?)""", person, betrieb, betrieb):
            raise Fehler("Person gehört nicht zum Team", 404)
        if not self.einladbar(wer, person):
            raise Fehler("Kein Zugriff", 403)
        with schreiben(self.db):
            self._protokoll(wer, betrieb, "einladung", nachher=person)

    def vorlagen(self, wer: int, betrieb: str) -> list[dict]:
        self._nur_leitung(wer, betrieb)
        return [{**dict(z), "bedarf": json.loads(z["bedarf"])} for z in self._alle("SELECT * FROM vorlage WHERE betrieb = ? ORDER BY von, bis, id", betrieb)]

    def vorlage_speichern(self, wer: int, betrieb: str, d: dict) -> int:
        """Neu oder geändert: Wirkt auch in schon angelegten Monaten, solange sie nicht veröffentlicht sind."""
        self._nur_leitung(wer, betrieb)
        name, zeiten, bedarf = _text(d.get("name"), "Name"), _zeiten(d.get("von"), d.get("bis"), d.get("pause")), d.get("bedarf")
        if not isinstance(bedarf, list) or len(bedarf) != 7:
            raise Fehler("Bedarf ungültig", 400)
        for n in bedarf:
            _ganz(n, 0, 9, "Bedarf")
        with schreiben(self.db):
            if d.get("id") is None:
                # Nie die Nummer einer gelöschten: Deren besetzte Schichten würden sonst als Bedarf der neuen zählen
                nummer = self._eins("SELECT 1 + MAX(IFNULL((SELECT MAX(id) FROM vorlage), 0), IFNULL((SELECT MAX(vorlage) FROM schicht), 0))")[0]
                self.db.execute("INSERT INTO vorlage (id, betrieb, name, von, bis, pause, bedarf) VALUES (?,?,?,?,?,?,?)",
                                (nummer, betrieb, name, *zeiten, json.dumps(bedarf)))
            else:
                nummer = d["id"]
                self.db.execute("UPDATE vorlage SET name = ?, von = ?, bis = ?, pause = ?, bedarf = ? WHERE id = ? AND betrieb = ?",
                                (name, *zeiten, json.dumps(bedarf), nummer, betrieb))
            for monat in self._offene_monate(betrieb):
                self._fuellen(betrieb, monat, nummer)
            self._protokoll(wer, betrieb, "vorlage", nachher=[nummer, name, *zeiten, bedarf])
        return nummer

    def vorlage_loeschen(self, wer: int, betrieb: str, nummer: int) -> None:
        self._nur_leitung(wer, betrieb)
        with schreiben(self.db):
            v = self._eins("SELECT * FROM vorlage WHERE id = ? AND betrieb = ?", nummer, betrieb)
            if v is None:
                return
            vorher = self._alle("SELECT id, betrieb, tag, name, von, bis, pause, vorlage FROM schicht WHERE vorlage = ?", nummer)
            for monat in self._offene_monate(betrieb):
                self._vorlage_anwenden(v, [0] * 7, monat)
            noch = {z["id"] for z in self._alle("SELECT id FROM schicht WHERE vorlage = ?", nummer)}
            self.db.execute("DELETE FROM vorlage WHERE id = ?", (nummer,))
            self._protokoll(wer, betrieb, "vorlage_weg", vorher={"vorlage": dict(v), "schichten": [list(z)[1:] for z in vorher if z["id"] not in noch]})

    def export(self, wer: int, betrieb: str, monat: str) -> str:
        """Geplante Stunden je Person als CSV für die Buchhaltung (Excel: Semikolon, Dezimalkomma)."""
        self._nur_leitung(wer, betrieb)
        erster, letzter = grenzen(_monat(monat))
        summen: dict[int, list] = {}
        for z in self._alle("""SELECT s.*, v.art, v.lohn, v.aufschlag, p.name AS mensch FROM schicht s JOIN person p ON p.id = s.p_person
                               JOIN vertrag v ON v.person = s.p_person AND v.betrieb = s.betrieb
                               WHERE s.betrieb = ? AND s.p_weg = 0 AND s.p_tag BETWEEN ? AND ? ORDER BY p.name COLLATE NOCASE""",
                            betrieb, erster.isoformat(), letzter.isoformat()):
            minuten = regeln.arbeitsminuten(_tag(z["p_tag"]), z["p_von"], z["p_bis"], z["p_pause"])
            s = summen.setdefault(z["p_person"], [z["mensch"], z["art"], z["lohn"], 0, 0])
            s[3] += minuten
            s[4] += regeln.kosten_cent(minuten, z["lohn"], z["art"], _tag(z["p_tag"]), z["aufschlag"])
        haus = self._eins("SELECT name FROM betrieb WHERE id = ?", betrieb)["name"]
        aus = io.StringIO()
        tabelle = csv.writer(aus, delimiter=";", lineterminator="\r\n")
        tabelle.writerow(["Betrieb", "Monat", "Person", "Vertrag", "Stunden geplant", "Stundenlohn", "Lohn", "Kosten geschätzt"])
        for name, art, lohn, minuten, kosten in summen.values():
            name = "'" + name if name[0] in "=+-@" else name  # Excel soll Namen nie als Formel lesen
            tabelle.writerow([haus, monat, name, art, *(f"{x:.2f}".replace(".", ",") for x in (minuten / 60, lohn / 100, minuten * lohn / 6000, kosten / 100))])
        return aus.getvalue()
