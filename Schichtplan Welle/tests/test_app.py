import json
import tempfile
import threading
import unittest
from http.client import HTTPConnection
from pathlib import Path

import app
import demo
import speicher
from anmeldung import Tuer

SEITE = "http://localhost"


class Web(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ordner = tempfile.TemporaryDirectory()
        cls.addClassCleanup(ordner.cleanup)
        app.log.disabled = True  # die absichtlich falschen Anfragen nicht in der Testausgabe
        cls.addClassCleanup(setattr, app.log, "disabled", False)
        cls.pfad = Path(ordner.name) / "test.db"
        cls.ids = demo.anlegen(cls.pfad)
        cls.schluessel = speicher.geheimnis(Path(ordner.name) / "schluessel")
        cls.server = app.Server(("127.0.0.1", 0), cls.pfad, cls.schluessel, lambda: demo.JETZT, SEITE)
        threading.Thread(target=cls.server.serve_forever, args=(0.02,), daemon=True).start()
        cls.addClassCleanup(cls.server.server_close)
        cls.addClassCleanup(cls.server.shutdown)

    def tuer(self):
        db = speicher.oeffne(self.pfad)
        self.addCleanup(db.close)
        return Tuer(db, SEITE, self.schluessel, self.server.wache)

    def zugang(self, name):
        """Eine offene Sitzung, ohne den Umweg über die Anmeldung."""
        tuer = self.tuer()
        tuer._oeffne(self.ids[name])
        return tuer.keks

    def ruf(self, pfad, zugang="", daten=None, herkunft=SEITE):
        v = HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=5)
        try:
            v.request("GET" if daten is None else "POST", pfad, None if daten is None else json.dumps(daten), {"Cookie": f"a=1; {app.KEKS}={zugang}; b=2", "Origin": herkunft})
            a = v.getresponse()
            inhalt = a.read()
            return a.status, json.loads(inhalt) if a.headers["Content-Type"].startswith("application/json") else inhalt.decode(errors="replace"), a.headers
        finally:
            v.close()

    def test_seite_und_schutz(self):
        status, _, kopf = self.ruf("/")
        self.assertEqual(status, 200)
        self.assertIn("default-src 'none'", kopf["Content-Security-Policy"])
        for pfad in ("/data/test.db", "/../app.py", "/statisch/../app.py", "/api/", "/api/person", "/kalender/x"):
            self.assertEqual(self.ruf(pfad)[0], 404, pfad)

    def test_ohne_sitzung_nichts(self):
        kaputt = ("", "1-", "1-ä", "x" * 43, self.zugang("Alma")[:-1] + "!", speicher.kalender_link(self.schluessel, self.ids["Alma"], 1))
        for zugang in kaputt:
            self.assertEqual(self.ruf("/api/ich", zugang.encode().decode("latin1"))[0], 401, zugang)
        for name in [*app.SCHREIBEN, *app.KONTO]:
            self.assertEqual(self.ruf("/api/" + name, "", {})[0], 401, name)

    def test_schreiben_nur_von_der_eigenen_seite(self):
        chef = self.zugang("Leitung")
        for name in [*app.SCHREIBEN, *app.KONTO, *app.TUER]:
            for herkunft in ("https://uni.jan.meldro.de", "null", ""):
                self.assertEqual(self.ruf("/api/" + name, chef, {}, herkunft)[0], 403, name)
        self.assertEqual(self.ruf("/api/ich", chef)[0], 200)

    def test_einladen_einrichten_anmelden_abmelden(self):
        chef = self.zugang("Leitung")
        emil = next(m for m in self.ruf("/api/team?betrieb=cafe", chef)[1]["team"] if m["name"] == "Emil")
        self.assertEqual((emil["zugang"], emil["einladbar"]), ("", True))
        code = self.ruf("/api/person/einladen", chef, {"betrieb": "cafe", "id": emil["id"]})[1]["ergebnis"]["code"]
        gast = self.ruf("/api/einladung", "", {"code": code})[1]["ergebnis"]
        self.assertEqual((gast["name"], gast["betriebe"], gast["nutzer"]), ("Emil", ["Café"], "emil"))
        neu = {"code": code, "name": "Emil", "passwort": "kaffee-und-kreide"}
        status, _, kopf = self.ruf("/api/einladung/passwort", "", neu)
        self.assertEqual(status, 200)
        for teil in ("__Host-sitzung=", "Path=/;", "Secure", "HttpOnly", "SameSite=Strict"):
            self.assertIn(teil, kopf["Set-Cookie"])
        sitzung = kopf["Set-Cookie"].split(";")[0].split("=")[1]
        self.assertEqual(self.ruf("/api/ich", sitzung)[1]["name"], "Emil")
        self.assertEqual(self.ruf("/api/einladung/passwort", "", neu)[0], 404)
        self.assertEqual(self.ruf("/api/anmelden/passwort", "", {"name": "emil", "passwort": "kaffee-und-kreise"})[0], 403)
        status, _, kopf = self.ruf("/api/anmelden/passwort", "", {"name": " EMIL ", "passwort": "kaffee-und-kreide"})
        self.assertEqual(status, 200)
        zweite = kopf["Set-Cookie"].split(";")[0].split("=")[1]
        kopf = self.ruf("/api/anmelden/passwort", zweite, {"name": "emil", "passwort": "kaffee-und-kreide"})[2]
        self.assertEqual(self.ruf("/api/ich", zweite)[0], 401)  # auf demselben Gerät neu angemeldet, die alte Sitzung ist vorbei
        zweite = kopf["Set-Cookie"].split(";")[0].split("=")[1]
        kopf = self.ruf("/api/abmelden", zweite, {})[2]
        self.assertIn("__Host-sitzung=; Path=/; Max-Age=0", kopf["Set-Cookie"])
        self.assertEqual((self.ruf("/api/ich", zweite)[0], self.ruf("/api/ich", sitzung)[0]), (401, 200))
        self.assertEqual(self.ruf("/api/team?betrieb=cafe", chef)[1]["team"][4]["zugang"], "da")

    def test_geheimnisse_stehen_nur_als_hash_in_der_datenbank(self):
        chef = self.zugang("Leitung")
        code = self.ruf("/api/person/einladen", chef, {"betrieb": "cafe", "id": self.ids["Alma"]})[1]["ergebnis"]["code"]
        inhalt = b"".join(p.read_bytes() for p in Path(self.pfad).parent.glob("test.db*"))
        for geheim in (chef, code):
            self.assertNotIn(geheim.encode(), inhalt)

    def test_mitarbeitende_kommen_nicht_an_die_leitung(self):
        alma = self.zugang("Alma")
        for pfad in ("woche?betrieb=cafe&montag=2027-02-01", "monat?betrieb=cafe&monat=2027-02", "team?betrieb=cafe", "vorlagen?betrieb=cafe", "export?betrieb=cafe&monat=2027-01",
                     f"mein?person={self.ids['Bruno']}"):
            self.assertEqual(self.ruf("/api/" + pfad, alma)[0], 403, pfad)
        text = json.dumps(self.ruf("/api/mein", alma)[1]) + json.dumps(self.ruf("/api/ich", alma)[1])
        self.assertNotIn("lohn", text)
        self.assertNotIn("kosten", text)

    def test_leitung_plant_und_team_sieht_es(self):
        chef = self.zugang("Leitung")
        woche = self.ruf("/api/woche?betrieb=cafe&montag=2027-02-08", chef)[1]
        frei = woche["tage"][0]["schichten"][0]
        erste = self.ruf(f"/api/kandidaten?schicht={frei['id']}", chef)[1]["personen"][0]
        self.assertEqual(self.ruf("/api/schicht", chef, {"id": frei["id"], "neu": {"person": erste["id"]}})[0], 200)
        self.assertEqual(self.ruf("/api/veroeffentlichen", chef, {"betrieb": "cafe", "monat": "2027-02"})[0], 200)
        status, kalender, kopf = self.ruf(f"/kalender/{speicher.kalender_link(self.schluessel, erste['id'], 1)}.ics")
        self.assertEqual((status, kopf["Content-Type"]), (200, "text/calendar; charset=utf-8"))
        self.assertIn(f"UID:schicht-{frei['id']}@", kalender)
        self.assertEqual(self.ruf(f"/kalender/{speicher.kalender_link(self.schluessel, erste['id'], 2)}.ics")[0], 404)

    def test_unsinn_gibt_klare_fehler(self):
        chef = self.zugang("Leitung")
        for name, daten in (("schicht", {}), ("schicht", {"id": 1, "neu": []}), ("schicht/neu", {"betrieb": "cafe"}), ("schicht", [1]),
                            ("verfuegbar", {"eintraege": [{"tag": "31.2."}]}), ("schicht/neu", {"betrieb": "cafe", "tag": "2027-02-06", "name": "x", "von": "a", "bis": 3})):
            with self.subTest(name=name, daten=daten):
                self.assertEqual(self.ruf("/api/" + name, chef, daten)[0], 400)


if __name__ == "__main__":
    unittest.main()
