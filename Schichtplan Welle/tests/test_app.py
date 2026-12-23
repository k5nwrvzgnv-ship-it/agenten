import json
import tempfile
import threading
import unittest
from http.client import HTTPConnection
from pathlib import Path

import app
import demo
import speicher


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
        cls.server = app.Server(("127.0.0.1", 0), cls.pfad, cls.schluessel, lambda: demo.JETZT)
        threading.Thread(target=cls.server.serve_forever, args=(0.02,), daemon=True).start()
        cls.addClassCleanup(cls.server.server_close)
        cls.addClassCleanup(cls.server.shutdown)

    def zugang(self, name, zweck="app", version=1):
        return speicher.zugang(self.schluessel, zweck, self.ids[name], version)

    def ruf(self, pfad, zugang="", daten=None):
        v = HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=5)
        try:
            v.request("GET" if daten is None else "POST", pfad, None if daten is None else json.dumps(daten), {"X-Zugang": zugang})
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

    def test_ohne_gueltigen_link_nichts(self):
        kaputt = ("", "1-", "1-ä", "99999-abc", self.zugang("Alma")[:-1] + "!", self.zugang("Alma", "kalender"), self.zugang("Alma", version=2))
        for zugang in kaputt:
            self.assertEqual(self.ruf("/api/ich", zugang.encode().decode("latin1"))[0], 401, zugang)
        for name in app.SCHREIBEN:
            self.assertEqual(self.ruf("/api/" + name, "", {})[0], 401, name)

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
        status, kalender, kopf = self.ruf(f"/kalender/{self.zugang(erste['name'], 'kalender')}.ics")
        self.assertEqual((status, kopf["Content-Type"]), (200, "text/calendar; charset=utf-8"))
        self.assertIn(f"UID:schicht-{frei['id']}@", kalender)
        self.assertEqual(self.ruf(f"/kalender/{self.zugang(erste['name'])}.ics")[0], 404)

    def test_unsinn_gibt_klare_fehler(self):
        chef = self.zugang("Leitung")
        for name, daten in (("schicht", {}), ("schicht", {"id": 1, "neu": []}), ("schicht/neu", {"betrieb": "cafe"}), ("schicht", [1]),
                            ("verfuegbar", {"eintraege": [{"tag": "31.2."}]}), ("schicht/neu", {"betrieb": "cafe", "tag": "2027-02-06", "name": "x", "von": "a", "bis": 3})):
            with self.subTest(name=name, daten=daten):
                self.assertEqual(self.ruf("/api/" + name, chef, daten)[0], 400)


if __name__ == "__main__":
    unittest.main()
