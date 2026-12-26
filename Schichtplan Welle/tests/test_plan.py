import tempfile
import unittest
from datetime import datetime, timedelta

import kalender
import speicher
from plan import LAUFEND, TAUSCH, Fehler, Planer, standardfenster

CHEF, MIRA, JONAS, NELE, FREMD = 1, 2, 3, 4, 5
IM_FENSTER, NACHHER = datetime(2027, 1, 13, 10), datetime(2027, 1, 20, 10)


class Fall(unittest.TestCase):
    def setUp(self):
        self.db = speicher.einrichten(":memory:")
        self.addCleanup(self.db.close)
        self.db.executemany("INSERT INTO betrieb VALUES (?,?,?)", [("cafe", "Café", 1), ("halle", "Halle", 0)])
        self.db.execute("INSERT INTO person (id, name) VALUES (1, 'Chefin')")
        self.db.execute("INSERT INTO leitung VALUES (1, 'cafe')")
        self.db.execute("INSERT INTO person (id, name) VALUES (9, 'Hallenchef')")
        self.db.execute("INSERT INTO leitung VALUES (9, 'halle')")
        for nr, name, betriebe in ((MIRA, "Mira", ["cafe", "halle"]), (JONAS, "Jonas", ["cafe"]), (NELE, "Nele", ["cafe"]), (FREMD, "Fred", ["halle"])):
            self.db.execute("INSERT INTO person (id, name) VALUES (?,?)", (nr, name))
            for b in betriebe:
                self.db.execute("INSERT INTO vertrag (person, betrieb, art, wochenstunden, lohn) VALUES (?,?,'werkstudent',15,1500)", (nr, b))
        self.p = self.um(NACHHER)

    def um(self, wann):
        return Planer(self.db, wann)

    def schicht(self, tag="2027-02-06", von=960, bis=1320, person=MIRA, fest=True):
        nr = self.p.anlegen(CHEF, "cafe", tag, "Bar", von, bis)
        if person:
            self.p.aendern(CHEF, nr, {"person": person})
        if fest:
            self.p.veroeffentlichen(CHEF, "cafe", tag[:7])
        return nr

    def zeile(self, nr):
        return self.db.execute("SELECT * FROM schicht WHERE id = ?", (nr,)).fetchone()

    def scheitert(self, code, f, *a):
        with self.assertRaises(Fehler) as e:
            f(*a)
        self.assertEqual(e.exception.code, code, str(e.exception))


class Fenster(Fall):
    def test_standard_ist_zweite_woche_des_vormonats(self):
        for monat, auf in (("2027-01", "2026-12-14"), ("2027-02", "2027-01-11"), ("2027-03", "2027-02-08"), ("2027-04", "2027-03-08")):
            start, ende = standardfenster(monat)
            self.assertEqual(start.date().isoformat(), auf)
            self.assertEqual((start.weekday(), ende.weekday()), (0, 6))

    def test_kann_bis_nach_mitternacht(self):
        p = self.um(IM_FENSTER)
        p.verfuegbar_setzen(MIRA, MIRA, [{"tag": "2027-02-06", "kann": True, "von": 1080, "bis": 120}])
        self.assertEqual(p.mein(MIRA, MIRA, "2027-02")["eintraege"], {"2027-02-06": [1080, 1560]})
        for bis, hinweis in ((1560, False), (1620, True)):
            nr = self.p.anlegen(CHEF, "cafe", "2027-02-06", "Bar", 1080, bis)
            mira = next(k for k in self.p.kandidaten(CHEF, nr)["personen"] if k["id"] == MIRA)
            self.assertEqual("kann 18–2" in [h["text"] for h in mira["hinweise"]], hinweis)
        for von, bis in ((1080, 720), (600, 600)):
            self.scheitert(400, p.verfuegbar_setzen, MIRA, MIRA, [{"tag": "2027-02-06", "kann": True, "von": von, "bis": bis}])

    def test_datum_nur_in_einer_schreibweise(self):
        for tag in ("20270210", "2027-W06-3", "2027-2-1", None):
            self.scheitert(400, self.p.anlegen, CHEF, "cafe", tag, "Bar", 1080, 1320)

    def test_eintragen_nur_solange_offen(self):
        eintrag = [{"tag": "2027-02-06", "kann": False}]
        self.scheitert(409, self.um(datetime(2027, 1, 10, 23, 59)).verfuegbar_setzen, MIRA, MIRA, eintrag)
        self.um(datetime(2027, 1, 17, 23, 59)).verfuegbar_setzen(MIRA, MIRA, eintrag)
        self.scheitert(409, self.um(datetime(2027, 1, 18, 0, 0)).verfuegbar_setzen, MIRA, MIRA, [{"tag": "2027-02-06", "kann": True}])
        self.assertEqual(self.p.mein(MIRA, MIRA, "2027-02")["eintraege"], {"2027-02-06": [None, None]})

    def test_vorfall_urlaub_nach_dem_einteilen(self):
        """Aus dem Gespräch: erst eingeteilt, dann stellt sich jemand auf nicht verfügbar."""
        nr = self.schicht()
        self.scheitert(409, self.p.verfuegbar_setzen, MIRA, MIRA, [{"tag": "2027-02-06", "kann": False}])
        self.assertEqual(self.zeile(nr)["p_person"], MIRA)
        self.p.verfuegbar_setzen(CHEF, MIRA, [{"tag": "2027-02-06", "kann": False}])  # die Leitung darf immer
        letzter = self.db.execute("SELECT wer, am FROM protokoll WHERE was = 'verfuegbar' ORDER BY id DESC").fetchone()
        self.assertEqual(tuple(letzter), (CHEF, NACHHER.isoformat()))

    def test_ein_gemischter_eintrag_schreibt_nichts(self):
        self.scheitert(409, self.um(IM_FENSTER).verfuegbar_setzen, MIRA, MIRA, [{"tag": "2027-02-27", "kann": False}, {"tag": "2027-03-01", "kann": False}])
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM verfuegbar").fetchone()[0], 0)

    def test_fremde_verfuegbarkeit(self):
        p = self.um(IM_FENSTER)
        self.scheitert(403, p.verfuegbar_setzen, JONAS, MIRA, [{"tag": "2027-02-06", "kann": False}])
        self.scheitert(403, p.verfuegbar_setzen, CHEF, FREMD, [{"tag": "2027-02-06", "kann": False}])
        self.scheitert(403, p.mein, JONAS, MIRA, "2027-02")

    def test_leitung_verschiebt_das_fenster(self):
        self.p.fenster_setzen(CHEF, "cafe", "2027-02", "2027-01-11T00:00", "2027-01-24T20:00")
        self.assertEqual(self.p.fenster("2027-02")["zustand"], "offen")
        self.scheitert(409, self.p.veroeffentlichen, CHEF, "cafe", "2027-02")
        self.scheitert(403, self.p.fenster_setzen, MIRA, "cafe", "2027-02", "2027-01-11T00:00", "2027-03-24T20:00")


class Planen(Fall):
    def test_team_sieht_nur_veroeffentlichtes(self):
        nr = self.schicht(fest=False)
        self.assertEqual(self.p.mein(MIRA, MIRA, "2027-02")["schichten"], [])
        self.p.veroeffentlichen(CHEF, "cafe", "2027-02")
        self.assertEqual([s["id"] for s in self.p.mein(MIRA, MIRA, "2027-02")["schichten"]], [nr])
        self.p.aendern(CHEF, nr, {"person": JONAS})
        self.assertEqual(len(self.p.mein(MIRA, MIRA, "2027-02")["schichten"]), 1)
        self.p.veroeffentlichen(CHEF, "cafe", "2027-02")
        self.assertEqual(self.p.mein(MIRA, MIRA, "2027-02")["schichten"], [])
        self.assertEqual(len(self.p.mein(JONAS, JONAS, "2027-02")["schichten"]), 1)

    def test_nachrichten_nur_an_betroffene(self):
        nr = self.schicht()
        texte = lambda: [(z["person"], z["text"]) for z in self.db.execute("SELECT person, text FROM nachricht ORDER BY id")]  # noqa: E731
        self.assertEqual(texte(), [(None, "Der Plan für Februar steht.")])
        self.p.aendern(CHEF, nr, {"person": JONAS})
        self.assertEqual(self.p.veroeffentlichen(CHEF, "cafe", "2027-02"), 1)
        self.assertEqual(texte()[1:], [(MIRA, "Planänderung: Sa 6.2. 16–22 Bar entfällt."), (JONAS, "Planänderung: Sa 6.2. 16–22 Bar kommt dazu.")])
        self.p.aendern(CHEF, nr, {"von": 1020})
        self.p.veroeffentlichen(CHEF, "cafe", "2027-02")
        self.assertEqual(texte()[-1], (JONAS, "Planänderung: Sa 6.2. 16–22 ist jetzt Sa 6.2. 17–22 Bar."))
        self.assertEqual(self.p.veroeffentlichen(CHEF, "cafe", "2027-02"), 0)

    def test_kurzfristig_wird_gefragt(self):
        self.schicht("2027-01-31", person=None)
        self.schicht("2027-01-22", person=JONAS)
        self.assertTrue(self.db.execute("SELECT text FROM nachricht WHERE person = ?", (JONAS,)).fetchone()["text"].endswith("Geht das bei dir?"))

    def test_hin_und_zurueck_ist_keine_aenderung(self):
        nr = self.schicht()
        self.p.aendern(CHEF, nr, {"person": JONAS})
        self.p.aendern(CHEF, nr, {"person": MIRA})
        self.assertEqual(self.p.woche(CHEF, "cafe", "2027-02-01")["aenderungen"], 0)

    def test_rueckgaengig_mehrfach(self):
        nr = self.schicht(person=None, fest=False)
        self.p.aendern(CHEF, nr, {"person": MIRA})
        self.p.aendern(CHEF, nr, {"weg": True})
        self.p.rueckgaengig(CHEF, "cafe")
        self.assertEqual((self.zeile(nr)["weg"], self.zeile(nr)["person"]), (0, MIRA))
        self.p.rueckgaengig(CHEF, "cafe")
        self.assertIsNone(self.zeile(nr)["person"])
        self.p.rueckgaengig(CHEF, "cafe")
        self.assertEqual(self.zeile(nr)["weg"], 1)
        self.scheitert(409, self.p.rueckgaengig, CHEF, "cafe")

    def test_umsetzen_tauscht_und_geht_in_einem_schritt_zurueck(self):
        a, b, leer = self.schicht(fest=False), self.schicht("2027-02-07", 540, 900, JONAS, fest=False), self.schicht("2027-02-09", person=None, fest=False)
        wer = lambda: [self.zeile(n)["person"] for n in (a, b, leer)]  # noqa: E731
        self.p.umsetzen(CHEF, a, b)
        self.assertEqual(wer(), [JONAS, MIRA, None])
        self.p.umsetzen(CHEF, b, leer)
        self.assertEqual(wer(), [JONAS, None, MIRA])
        self.p.rueckgaengig(CHEF, "cafe")
        self.assertEqual(wer(), [JONAS, MIRA, None])
        self.p.rueckgaengig(CHEF, "cafe")
        self.assertEqual(wer(), [MIRA, JONAS, None])
        self.scheitert(403, self.p.umsetzen, 9, a, b)
        self.scheitert(409, self.p.umsetzen, CHEF, a, a)

    def test_umsetzen_prueft_beide_und_laesst_sonst_alles(self):
        a, b = self.schicht("2027-02-06", 540, 900, MIRA, fest=False), self.schicht("2027-02-09", 540, 900, JONAS, fest=False)
        self.schicht("2027-02-05", 1080, 1440, JONAS, fest=False)  # Jonas hätte vor a nur neun Stunden Ruhe
        self.scheitert(409, self.p.umsetzen, CHEF, a, b)
        self.assertEqual([self.zeile(n)["person"] for n in (a, b)], [MIRA, JONAS])

    def test_woche_zeigt_was_das_team_noch_nicht_weiss(self):
        self.schicht(fest=False)
        stand = lambda: [(s["entwurf"], s["neu"]) for s in self.p.woche(CHEF, "cafe", "2027-02-01")["tage"][5]["schichten"]]  # noqa: E731
        self.assertEqual(stand(), [(True, False)])
        self.p.veroeffentlichen(CHEF, "cafe", "2027-02")
        self.assertEqual(stand(), [(False, False)])
        self.p.aendern(CHEF, self.p.woche(CHEF, "cafe", "2027-02-01")["tage"][5]["schichten"][0]["id"], {"person": JONAS})
        self.assertEqual(stand(), [(True, True)])

    def test_woche_sagt_wer_wo_nicht_passt(self):
        self.um(IM_FENSTER).verfuegbar_setzen(NELE, NELE, [{"tag": "2027-02-06", "kann": False}])
        self.schicht("2027-02-05", 1080, 1440, JONAS, fest=False)
        self.schicht("2027-02-06", 540, 900, None, fest=False)
        self.assertEqual(self.p.woche(CHEF, "cafe", "2027-02-01")["tage"][5]["schichten"][0]["passt"], {JONAS: [2, "9 h Ruhe"], NELE: [1, "kann nicht"]})

    def test_vorschlaege_unter_dem_tag(self):
        tag = lambda n=5: [(v["id"], v["zeit"], v["rang"]) for v in self.p.woche(CHEF, "cafe", "2027-02-01")["tage"][n]["vorschlaege"]]  # noqa: E731
        offen = self.schicht("2027-02-06", 540, 900, None, fest=False)
        self.assertEqual({v[0] for v in tag()}, {MIRA, JONAS, NELE})
        self.um(IM_FENSTER).verfuegbar_setzen(NELE, NELE, [{"tag": "2027-02-06", "kann": False}])
        self.um(IM_FENSTER).verfuegbar_setzen(MIRA, MIRA, [{"tag": "2027-02-06", "kann": True, "von": 960, "bis": 1440}])
        self.assertEqual(tag(), [(JONAS, None, 0), (MIRA, (960, 1440), 1)])  # Nele kann nicht, Mira erst ab 16 Uhr
        self.schicht("2027-02-05", 1080, 1440, JONAS, fest=False)  # zu wenig Ruhe bis zur Frühschicht
        self.assertEqual([v[0] for v in tag()], [MIRA])
        self.p.aendern(CHEF, offen, {"person": MIRA})
        self.assertEqual((tag(), tag(0)), ([], []))  # nichts offen, nichts vorzuschlagen

    def test_ruhezeit_ueber_beide_betriebe(self):
        """Spät in der Halle, früh im Café: Das sieht nur ein gemeinsames Programm."""
        abend = self.p.anlegen(9, "halle", "2027-02-05", "Abend", 960, 1380)
        self.p.aendern(9, abend, {"person": MIRA})
        frueh = self.p.anlegen(CHEF, "cafe", "2027-02-06", "Früh", 540, 900)
        self.scheitert(409, self.p.aendern, CHEF, frueh, {"person": MIRA})
        mira = next(k for k in self.p.kandidaten(CHEF, frueh)["personen"] if k["id"] == MIRA)
        self.assertEqual((mira["rang"], mira["hinweise"][0]["text"]), (2, "10 h Ruhe"))
        self.p.aendern(CHEF, frueh, {"person": JONAS})

    def test_nur_der_eigene_betrieb(self):
        nr = self.schicht()
        for f, *a in ((self.p.woche, 9, "cafe", "2027-02-01"), (self.p.aendern, 9, nr, {"person": None}), (self.p.kandidaten, MIRA, nr),
                      (self.p.team, MIRA, "cafe"), (self.p.export, 9, "cafe", "2027-02"), (self.p.veroeffentlichen, MIRA, "cafe", "2027-02"),
                      (self.p.anlegen, MIRA, "cafe", "2027-02-06", "Bar", 960, 1320), (self.p.rueckgaengig, 9, "cafe")):
            self.scheitert(403, f, *a)
        self.scheitert(400, self.p.aendern, CHEF, nr, {"person": FREMD})
        self.scheitert(400, self.p.aendern, CHEF, nr, {"p_person": JONAS})

    def test_vergangenes_bleibt(self):
        nr = self.schicht()
        spaeter = self.um(datetime(2027, 2, 7, 9))
        self.scheitert(409, spaeter.aendern, CHEF, nr, {"person": JONAS})
        self.scheitert(409, spaeter.anlegen, CHEF, "cafe", "2027-02-06", "Bar", 960, 1320)

    def test_monat_fuellt_sich_einmal(self):
        self.p.vorlage_speichern(CHEF, "cafe", {"name": "Früh", "von": 540, "bis": 900, "bedarf": [1, 1, 1, 1, 1, 2, 0]})
        zahl = lambda: self.db.execute("SELECT COUNT(*) FROM schicht WHERE tag LIKE '2027-02%'").fetchone()[0]  # noqa: E731
        self.p.woche(CHEF, "cafe", "2027-02-08")
        self.p.woche(CHEF, "cafe", "2027-02-08")
        self.assertEqual(zahl(), 28)
        self.p.vorlage_speichern(CHEF, "cafe", {"name": "Bar", "von": 1080, "bis": 60, "bedarf": [0, 0, 0, 0, 0, 1, 0]})
        self.assertEqual(zahl(), 32)

    def test_wochenuebersicht(self):
        self.schicht()
        w = self.p.woche(CHEF, "cafe", "2027-02-03")
        self.assertEqual(w["montag"], "2027-02-01")
        self.assertEqual((w["tage"][5]["minuten"], w["tage"][5]["kosten"]), (360, 9990))
        self.assertEqual([m["name"] for m in w["team"]], ["Jonas", "Mira", "Nele"])

    def test_monat_auf_einen_blick(self):
        self.schicht(fest=False)
        self.schicht("2027-02-06", 540, 900, None, fest=False)
        self.schicht("2027-02-28", 540, 900, JONAS, fest=False)
        self.schicht("2027-03-01", 540, 900, JONAS, fest=False)
        self.um(IM_FENSTER).verfuegbar_setzen(JONAS, JONAS, [{"tag": "2027-02-28", "kann": False}])
        m = self.p.monat(CHEF, "cafe", "2027-02")
        self.assertEqual((len(m["tage"]), sum(len(t["schichten"]) for t in m["tage"]), m["monat_offen"]), (28, 3, 1))
        self.assertEqual([(s["wer"], s["entwurf"], s["hinweis"]) for s in m["tage"][5]["schichten"]], [(None, True, False), ("Mira", True, False)])
        self.assertEqual([(s["wer"], s["hinweis"]) for s in m["tage"][27]["schichten"]], [("Jonas", True)])
        self.scheitert(403, self.p.monat, MIRA, "cafe", "2027-02")
        self.scheitert(400, self.p.monat, CHEF, "cafe", "2027-13")

    def test_monat_und_woche_haben_denselben_stand(self):
        self.schicht(fest=False)
        w, m = self.p.woche(CHEF, "cafe", "2027-02-01"), self.p.monat(CHEF, "cafe", "2027-02")
        gemeinsam = set(w) & set(m) - {"tage"}
        self.assertLessEqual({"fenster", "aenderungen", "monat_offen", "tausch", "nachrichten", "zurueck"}, gemeinsam)
        self.assertEqual({k: w[k] for k in gemeinsam}, {k: m[k] for k in gemeinsam})

    def test_team_pflegen(self):
        neu = {"name": "Olga", "art": "minijob", "wochenstunden": 10, "lohn": 1460}
        spaeter = self.um(datetime(2027, 2, 1, 9))
        self.scheitert(400, spaeter.person_speichern, CHEF, "cafe", {**neu, "lohn": 1459})
        nr = spaeter.person_speichern(CHEF, "cafe", neu)
        self.scheitert(409, spaeter.person_speichern, CHEF, "cafe", {**neu, "name": "olga"})
        self.assertEqual(spaeter.person_speichern(9, "halle", neu), nr)  # gleiche Person, zweiter Vertrag
        self.scheitert(404, spaeter.person_speichern, CHEF, "cafe", {**neu, "name": "Fredi", "id": FREMD})
        spaeter.person_entfernen(CHEF, "cafe", nr)
        self.assertEqual(self.db.execute("SELECT aktiv FROM person WHERE id = ?", (nr,)).fetchone()[0], 1)
        spaeter.person_entfernen(9, "halle", nr)
        self.assertEqual(self.db.execute("SELECT aktiv FROM person WHERE id = ?", (nr,)).fetchone()[0], 0)
        self.schicht()
        self.scheitert(409, self.p.person_entfernen, CHEF, "cafe", MIRA)

    def test_jugendschutz_bleibt_im_zweiten_betrieb(self):
        d = {"art": "minijob", "wochenstunden": 5, "lohn": 1460}
        jung = self.p.person_speichern(CHEF, "cafe", {"name": "Juna", **d, "volljaehrig_ab": "2027-09-01"})
        self.assertEqual(jung, self.p.person_speichern(9, "halle", {"name": "juna", **d}))
        self.assertEqual("2027-09-01", self.db.execute("SELECT volljaehrig_ab FROM person WHERE id = ?", (jung,)).fetchone()[0])
        self.p.person_speichern(CHEF, "cafe", {"id": jung, "name": "Juna", **d})  # beim Ändern der Person selbst darf es weg
        self.assertIsNone(self.db.execute("SELECT volljaehrig_ab FROM person WHERE id = ?", (jung,)).fetchone()[0])

    def test_zwei_leitungen_ueberschreiben_sich_nicht(self):
        nr, zweite = self.schicht(person=None, fest=False), self.schicht(tag="2027-02-08", person=NELE, fest=False)
        self.p.aendern(CHEF, nr, {"person": MIRA}, {"person": None})
        with self.assertRaisesRegex(Fehler, "gerade geändert"):
            self.p.aendern(CHEF, nr, {"person": JONAS}, {"person": None})
        with self.assertRaisesRegex(Fehler, "gerade geändert"):
            self.p.umsetzen(CHEF, zweite, nr, [NELE, None])
        self.assertEqual(MIRA, self.zeile(nr)["person"])
        self.p.aendern(CHEF, nr, {"name": "Tresen"}, {"name": "Bar"})  # anderes Feld, kein Streit
        self.p.umsetzen(CHEF, zweite, nr, [NELE, MIRA])
        self.assertEqual((NELE, MIRA), (self.zeile(nr)["person"], self.zeile(zweite)["person"]))

    def vorlage(self, name, von=540, bis=900):
        return self.p.vorlage_speichern(CHEF, "cafe", {"name": name, "von": von, "bis": bis, "bedarf": [1] * 7})

    def offen(self, name):
        return [z["tag"] for z in self.db.execute("SELECT tag FROM schicht WHERE name = ? AND weg = 0 AND person IS NULL AND tag LIKE '2027-02%'", (name,))]

    def test_neue_wochenschicht_nach_geloeschter_fuellt_jeden_tag(self):
        self.p.vorlagen(CHEF, "cafe")
        alt = self.vorlage("Küche")
        self.p.monat(CHEF, "cafe", "2027-02")
        nr = self.db.execute("SELECT id FROM schicht WHERE vorlage = ? AND tag = '2027-02-09'", (alt,)).fetchone()["id"]
        self.p.aendern(CHEF, nr, {"person": MIRA})
        self.p.vorlage_loeschen(CHEF, "cafe", alt)
        self.assertNotEqual(self.vorlage("Terrasse", 1020, 1260), alt)
        self.assertEqual(len(self.offen("Terrasse")), 28)

    def test_geloeschte_wochenschicht_kommt_zurueck(self):
        nummer = self.vorlage("Küche")
        self.p.monat(CHEF, "cafe", "2027-02")
        nr = self.db.execute("SELECT id FROM schicht WHERE vorlage = ? AND tag = '2027-02-09'", (nummer,)).fetchone()["id"]
        self.p.aendern(CHEF, nr, {"person": MIRA})
        vorher = self.p.vorlagen(CHEF, "cafe")
        self.p.vorlage_loeschen(CHEF, "cafe", nummer)
        self.assertEqual(self.offen("Küche"), [])
        self.assertTrue(self.p.woche(CHEF, "cafe", "2027-02-08")["zurueck"])
        self.assertIsNone(self.p.rueckgaengig(CHEF, "cafe"))
        self.assertEqual(self.p.vorlagen(CHEF, "cafe"), vorher)
        self.assertEqual(len(self.offen("Küche")), 27)  # der besetzte Tag war nie weg
        self.p.rueckgaengig(CHEF, "cafe")  # danach geht es mit der Schicht davor weiter
        self.assertIsNone(self.zeile(nr)["person"])

    def test_entfernte_person_kommt_zurueck(self):
        self.um(IM_FENSTER).verfuegbar_setzen(NELE, NELE, [{"tag": "2027-02-06", "kann": False}])
        self.p.leitung_setzen(CHEF, "cafe", NELE, True)
        self.p.person_entfernen(CHEF, "cafe", NELE)
        self.scheitert(404, self.p.person_entfernen, CHEF, "cafe", NELE)
        self.p.rueckgaengig(CHEF, "cafe")
        nele = next(m for m in self.p.team(CHEF, "cafe")["team"] if m["id"] == NELE)
        self.assertEqual((nele["lohn"], nele["leitung"]), (1500, 1))
        self.assertEqual(self.p.mein(NELE, NELE, "2027-02")["eintraege"], {"2027-02-06": [None, None]})

    def test_entfernte_person_kommt_nicht_zurueck_wenn_es_den_namen_wieder_gibt(self):
        self.p.person_entfernen(CHEF, "cafe", NELE)
        self.p.person_speichern(CHEF, "cafe", {"name": "nele", "art": "sv", "wochenstunden": 10, "lohn": 1500})
        self.scheitert(409, self.p.rueckgaengig, CHEF, "cafe")

    def test_vorlage_aendern_wirkt_im_offenen_monat(self):
        tag, je_tag = "2027-02-06", lambda: [(z["name"], z["von"], z["person"]) for z in self.db.execute(  # noqa: E731
            "SELECT * FROM schicht WHERE tag = '2027-02-06' AND weg = 0 ORDER BY id")]
        v = {"name": "Schicht", "von": 540, "bis": 900, "bedarf": [0] * 7}
        v["id"] = self.p.vorlage_speichern(CHEF, "cafe", v)
        self.p.woche(CHEF, "cafe", tag)  # legt den Monat an, noch ohne Bedarf
        self.assertEqual(je_tag(), [])
        for n in (1, 2, 3, 0, 2):  # wie beim Durchtippen
            self.p.vorlage_speichern(CHEF, "cafe", {**v, "bedarf": [n] * 7})
            self.assertEqual(len(je_tag()), n)
        erste, zweite = [z["id"] for z in self.db.execute("SELECT id FROM schicht WHERE tag = ? ORDER BY id", (tag,))]
        self.p.aendern(CHEF, erste, {"person": MIRA})
        self.p.vorlage_speichern(CHEF, "cafe", {**v, "name": "Früh", "von": 480, "bedarf": [2] * 7})
        self.assertEqual(je_tag(), [("Schicht", 540, MIRA), ("Früh", 480, None)])  # die besetzte bleibt, wie sie ist
        self.p.aendern(CHEF, zweite, {"weg": True})
        self.p.vorlage_speichern(CHEF, "cafe", {**v, "name": "Früh", "von": 480, "bis": 840, "bedarf": [2] * 7})
        self.assertEqual(je_tag(), [("Schicht", 540, MIRA)])  # von Hand gelöscht heißt gelöscht
        self.p.rueckgaengig(CHEF, "cafe")
        self.p.veroeffentlichen(CHEF, "cafe", "2027-02")
        vorher = je_tag()
        self.p.vorlage_speichern(CHEF, "cafe", {**v, "bedarf": [4] * 7})
        self.assertEqual(je_tag(), vorher)
        self.p.woche(CHEF, "cafe", "2027-03-03")
        maerz = lambda: self.db.execute("SELECT COUNT(*) FROM schicht WHERE tag LIKE '2027-03-%'").fetchone()[0]  # noqa: E731
        self.assertEqual(maerz(), 31 * 4)
        self.p.vorlage_loeschen(CHEF, "cafe", v["id"])
        self.assertEqual((maerz(), je_tag()), (0, vorher))

    def test_leitung_vergeben_und_nehmen(self):
        self.scheitert(403, self.p.leitung_setzen, MIRA, "cafe", JONAS, True)
        self.scheitert(404, self.p.leitung_setzen, CHEF, "cafe", FREMD, True)
        self.p.leitung_setzen(CHEF, "cafe", MIRA, True)
        self.assertTrue(self.p.leitet(MIRA, "cafe"))
        self.assertFalse(self.p.leitet(MIRA, "halle"))
        self.assertEqual({m["name"] for m in self.p.team(MIRA, "cafe")["team"] if m["leitung"]}, {"Chefin", "Mira"})
        self.scheitert(409, self.p.leitung_setzen, MIRA, "cafe", MIRA, False)
        self.scheitert(409, self.p.person_entfernen, MIRA, "cafe", MIRA)
        self.p.leitung_setzen(CHEF, "cafe", MIRA, False)
        self.scheitert(403, self.p.team, MIRA, "cafe")
        self.assertEqual(self.db.execute("SELECT aktiv FROM person WHERE id = ?", (MIRA,)).fetchone()[0], 1)

    def test_leitung_ohne_vertrag(self):
        nr = self.p.leitung_ohne_vertrag(CHEF, "cafe", "Olga")
        self.assertEqual([(m["art"], m["leitung"]) for m in self.p.team(CHEF, "cafe")["team"] if m["id"] == nr], [(None, 1)])
        self.assertNotIn("Olga", [m["name"] for m in self.p.woche(CHEF, "cafe", "2027-02-01")["team"]])
        self.scheitert(409, self.p.leitung_ohne_vertrag, CHEF, "cafe", "mira", nr)
        self.p.person_entfernen(CHEF, "cafe", nr)
        self.assertEqual(self.db.execute("SELECT aktiv FROM person WHERE id = ?", (nr,)).fetchone()[0], 0)

    def test_einladen_nur_wen_man_ganz_leitet(self):
        self.p.einladen(CHEF, "cafe", MIRA)
        self.scheitert(403, self.p.einladen, MIRA, "cafe", JONAS)
        self.scheitert(404, self.p.einladen, CHEF, "cafe", FREMD)
        self.scheitert(403, self.p.einladen, CHEF, "cafe", CHEF)
        # Mira leitet die Halle: Die Café-Leitung käme über eine Einladung an deren Löhne
        self.um(NACHHER).leitung_setzen(9, "halle", MIRA, True)
        self.scheitert(403, self.p.einladen, CHEF, "cafe", MIRA)

    def test_export(self):
        self.schicht()
        self.schicht("2027-02-07", person=None)
        self.assertEqual(self.p.export(CHEF, "cafe", "2027-02").splitlines()[1:], ["Café;2027-02;Mira;werkstudent;6,00;15,00;90,00;99,90"])


class Tausch(Fall):
    def anfrage(self):
        nr = self.schicht()
        return nr, self.p.tausch_anfragen(MIRA, nr, JONAS)

    def zustand(self, t):
        return self.db.execute("SELECT zustand FROM tausch WHERE id = ?", (t,)).fetchone()[0]

    def test_ganzer_weg(self):
        nr, t = self.anfrage()
        self.p.tausch_aktion(JONAS, t, "zusagen")
        self.assertEqual(self.zeile(nr)["p_person"], MIRA)  # bis zur Bestätigung bleibt Mira dran
        self.p.tausch_aktion(CHEF, t, "bestaetigen")
        self.assertEqual((self.zeile(nr)["person"], self.zeile(nr)["p_person"]), (JONAS, JONAS))
        self.assertEqual(self.p.woche(CHEF, "cafe", "2027-02-01")["aenderungen"], 0)

    def test_jeder_schritt_nur_von_der_richtigen_person(self):
        """Alle Zustände mal alle Aktionen mal alle Beteiligten: erlaubt ist genau, was in TAUSCH steht."""
        nr, t = self.anfrage()
        rollen = {"von": MIRA, "an": JONAS, "leitung": CHEF, "niemand": NELE, "andere leitung": 9}
        aktionen = {a for _, a in TAUSCH}
        for zustand in (*LAUFEND, "abgesagt", "zurueckgezogen", "abgelehnt", "bestaetigt", "hinfaellig"):
            for aktion in aktionen:
                for rolle, wer in rollen.items():
                    with self.subTest(zustand=zustand, aktion=aktion, rolle=rolle):
                        self.db.execute("UPDATE tausch SET zustand = ? WHERE id = ?", (zustand, t))
                        self.db.execute("UPDATE schicht SET person = ?, p_person = ? WHERE id = ?", (MIRA, MIRA, nr))
                        ziel, darf = TAUSCH.get((zustand, aktion), (None, None))
                        if rolle == darf:
                            self.p.tausch_aktion(wer, t, aktion)
                            self.assertEqual(self.zustand(t), ziel)
                        else:
                            with self.assertRaises(Fehler):
                                self.p.tausch_aktion(wer, t, aktion)
                            self.assertEqual(self.zustand(t), zustand)

    def test_vorfall_selbst_austragen(self):
        """Aus dem Gespräch: Leute haben sich nach dem Einteilen einfach ausgetragen."""
        nr = self.schicht()
        self.scheitert(403, self.p.aendern, MIRA, nr, {"person": None})
        self.scheitert(403, self.p.aendern, MIRA, nr, {"weg": True})
        self.assertEqual(self.zeile(nr)["p_person"], MIRA)

    def test_nur_eigene_kuenftige_schichten_und_eine_anfrage(self):
        nr, _ = self.anfrage()
        self.scheitert(409, self.p.tausch_anfragen, MIRA, nr, NELE)
        self.scheitert(403, self.p.tausch_anfragen, JONAS, nr, NELE)
        self.scheitert(409, self.um(datetime(2027, 2, 6, 16, 0)).kollegen, MIRA, nr)

    def test_kollegen_ohne_gruende(self):
        self.um(IM_FENSTER).verfuegbar_setzen(NELE, NELE, [{"tag": "2027-02-06", "kann": False}])
        nr = self.schicht()
        self.assertEqual(self.p.kollegen(MIRA, nr), [{"id": JONAS, "name": "Jonas", "kann": True, "schichten": []}])
        self.scheitert(409, self.p.tausch_anfragen, MIRA, nr, NELE)

    def test_aenderung_der_leitung_beendet_die_anfrage(self):
        nr, t = self.anfrage()
        self.p.tausch_aktion(JONAS, t, "zusagen")
        self.p.aendern(CHEF, nr, {"person": NELE})
        self.scheitert(409, self.p.tausch_aktion, CHEF, t, "bestaetigen")
        self.p.veroeffentlichen(CHEF, "cafe", "2027-02")
        self.assertEqual(self.zustand(t), "hinfaellig")

    def gegen(self, tag="2027-02-09", von=960, bis=1320):
        """Mira hat Sa 6.2. 16–22, Jonas die Gegenschicht."""
        return self.schicht(), self.schicht(tag, von, bis, JONAS)

    def test_schicht_gegen_schicht(self):
        a, b = self.gegen()
        self.assertEqual(self.p.kollegen(MIRA, a)[0]["schichten"], [{"id": b, "tag": "2027-02-09", "von": 960, "bis": 1320, "name": "Bar"}])
        t = self.p.tausch_anfragen(MIRA, a, JONAS, b)
        self.assertEqual(self.p.mein(JONAS, JONAS, "2027-02")["anfragen"][0]["g_tag"], "2027-02-09")
        self.p.tausch_aktion(JONAS, t, "zusagen")
        self.assertEqual((self.zeile(a)["p_person"], self.zeile(b)["p_person"]), (MIRA, JONAS))  # bis zur Bestätigung bleibt alles
        sicht = {wer: self.p.mein(wer, wer, "2027-02")["kommende"][0]["tausch"] for wer in (MIRA, JONAS)}
        self.assertEqual([(x["mit"], x["von_mir"], x["gegen"][0]) for x in sicht.values()], [("Jonas", True, "2027-02-09"), ("Mira", False, "2027-02-06")])
        self.assertEqual(self.p.woche(CHEF, "cafe", "2027-02-01")["tausch"][0]["g_tag"], "2027-02-09")
        self.p.tausch_aktion(CHEF, t, "bestaetigen")
        for nr, wer in ((a, JONAS), (b, MIRA)):
            self.assertEqual((self.zeile(nr)["person"], self.zeile(nr)["p_person"]), (wer, wer))
        self.assertEqual(self.p.woche(CHEF, "cafe", "2027-02-01")["aenderungen"], 0)
        texte = {z["text"] for z in self.db.execute("SELECT text FROM nachricht WHERE person IN (?,?) AND text LIKE 'Tausch%'", (MIRA, JONAS))}
        self.assertEqual(texte, {"Tausch: Sa 6.2. 16–22 Bar übernimmt Jonas, Di 9.2. 16–22 Bar übernimmt Mira."})

    def test_tausch_am_selben_tag_geht_auch_wenn_uebernehmen_nicht_geht(self):
        a, b = self.gegen("2027-02-06", 540, 1020)  # überschneidet sich, beide zusammen kann niemand arbeiten
        k = self.p.kollegen(MIRA, a)
        self.assertEqual([(x["id"], x["kann"], [g["id"] for g in x["schichten"]]) for x in k], [(JONAS, False, [b]), (NELE, True, [])])
        self.scheitert(409, self.p.tausch_anfragen, MIRA, a, JONAS)
        t = self.p.tausch_anfragen(MIRA, a, JONAS, b)
        self.p.tausch_aktion(JONAS, t, "zusagen")
        self.p.tausch_aktion(CHEF, t, "bestaetigen")
        self.assertEqual((self.zeile(a)["p_person"], self.zeile(b)["p_person"]), (JONAS, MIRA))

    def test_gegenschicht_nur_wenn_sie_fuer_beide_passt(self):
        a, b = self.gegen()
        fremd = self.schicht("2027-02-10", person=NELE)
        entwurf = self.p.anlegen(CHEF, "cafe", "2027-02-11", "Bar", 960, 1320)
        self.p.aendern(CHEF, entwurf, {"person": JONAS})
        for nr in (fremd, entwurf, a, 999):  # gehört ihm nicht, noch nicht veröffentlicht, die eigene, gibt es nicht
            self.scheitert(409, self.p.tausch_anfragen, MIRA, a, JONAS, nr)
        for wer, tag in ((MIRA, "2027-02-09"), (JONAS, "2027-02-06")):
            with self.subTest(wer=wer):
                self.um(IM_FENSTER).verfuegbar_setzen(wer, wer, [{"tag": tag, "kann": False}])
                self.assertEqual([k["schichten"] for k in self.p.kollegen(MIRA, a) if k["id"] == JONAS and k["schichten"]], [])
                self.um(IM_FENSTER).verfuegbar_setzen(wer, wer, [{"tag": tag, "kann": True}])

    def test_gegenschicht_ist_solange_vergeben(self):
        a, b = self.gegen()
        nele = self.schicht("2027-02-12", person=NELE)
        t = self.p.tausch_anfragen(MIRA, a, JONAS, b)
        self.scheitert(409, self.p.tausch_anfragen, JONAS, b, NELE)
        self.scheitert(409, self.p.tausch_anfragen, NELE, nele, JONAS, b)
        self.p.tausch_aktion(JONAS, t, "absagen")
        self.p.tausch_anfragen(NELE, nele, JONAS, b)

    def test_aendert_die_leitung_die_gegenschicht_endet_die_anfrage(self):
        a, b = self.gegen()
        t = self.p.tausch_anfragen(MIRA, a, JONAS, b)
        self.p.tausch_aktion(JONAS, t, "zusagen")
        self.p.aendern(CHEF, b, {"von": 900})
        self.scheitert(409, self.p.tausch_aktion, CHEF, t, "bestaetigen")
        self.assertEqual((self.zeile(a)["p_person"], self.zeile(b)["p_person"]), (MIRA, JONAS))
        self.p.veroeffentlichen(CHEF, "cafe", "2027-02")
        self.assertEqual(self.zustand(t), "hinfaellig")

    def test_bestaetigen_prueft_beide_seiten(self):
        a, b = self.gegen()
        t = self.p.tausch_anfragen(MIRA, a, JONAS, b)
        self.p.tausch_aktion(JONAS, t, "zusagen")
        self.p.aendern(CHEF, self.p.anlegen(CHEF, "cafe", "2027-02-09", "Tresen", 1200, 1440), {"person": MIRA})
        self.scheitert(409, self.p.tausch_aktion, CHEF, t, "bestaetigen")
        self.assertEqual((self.zeile(a)["p_person"], self.zeile(b)["p_person"]), (MIRA, JONAS))

    def test_ist_eine_schicht_vorbei_ist_es_auch_die_anfrage(self):
        a, b = self.gegen()
        t = self.p.tausch_anfragen(MIRA, a, JONAS, b)
        danach = self.um(datetime(2027, 2, 7, 9))
        self.assertEqual((danach.mein(JONAS, JONAS, "2027-02")["anfragen"], danach._im_tausch()), ([], set()))
        self.scheitert(409, danach.tausch_aktion, JONAS, t, "zusagen")
        danach.tausch_anfragen(JONAS, b, NELE)

    def test_alte_datenbank_bekommt_die_spalte(self):
        with tempfile.TemporaryDirectory() as ordner:
            pfad = f"{ordner}/alt.db"
            alt = speicher.einrichten(pfad)
            alt.execute("ALTER TABLE tausch DROP COLUMN gegen")
            alt.execute("INSERT INTO person (id, name) VALUES (1, 'Mira')")
            alt.close()
            for _ in range(2):  # zweimal starten schadet nicht
                neu = speicher.einrichten(pfad)
                self.assertIn("gegen", [z["name"] for z in neu.execute("PRAGMA table_info(tausch)")])
                self.assertEqual(neu.execute("SELECT name FROM person").fetchone()["name"], "Mira")
                neu.close()

    def test_bestaetigen_prueft_noch_einmal(self):
        nr, t = self.anfrage()
        self.p.tausch_aktion(JONAS, t, "zusagen")
        self.p.aendern(CHEF, self.p.anlegen(CHEF, "cafe", "2027-02-06", "Tresen", 1200, 1440), {"person": JONAS})
        self.scheitert(409, self.p.tausch_aktion, CHEF, t, "bestaetigen")
        self.assertEqual(self.zeile(nr)["p_person"], MIRA)


class Kalender(Fall):
    def test_ics(self):
        nr = self.schicht(von=1080, bis=1500)
        text = kalender.ics(self.p.meine_schichten(MIRA, self.p.heute, self.p.heute + timedelta(days=60)))
        self.assertIn(f"UID:schicht-{nr}@schichtplan\r\n", text)
        self.assertIn("DTSTART:20270206T170000Z\r\nDTEND:20270207T000000Z\r\n", text)
        self.assertTrue(all(len(z.encode()) <= 75 for z in text.split("\r\n")))
        self.assertTrue(text.startswith("BEGIN:VCALENDAR\r\n") and text.endswith("END:VCALENDAR\r\n"))

    def test_zeichen(self):
        eintrag = {"id": 1, "am": "2027-01-20T10:00:00", "folge": 2, "tag": "2027-07-01", "von": 540, "bis": 900, "name": "Früh; Bar, " + "ä" * 60, "betrieb": "A\\B"}
        text = kalender.ics([eintrag])
        self.assertIn("DTSTART:20270701T070000Z", text)  # Sommerzeit
        self.assertIn("LOCATION:A\\\\B", text)
        self.assertIn("SUMMARY:Früh\\; Bar\\, " + "ä" * 60, text.replace("\r\n ", ""))


if __name__ == "__main__":
    unittest.main()
