import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import HTTPServer
from pathlib import Path

from agentkit import auftraege, meldungen

import agent
import logik


class Basis(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        wurzel = Path(self.tmp.name)
        self.ab, self.mb = wurzel / "auftraege", wurzel / "meldungen"
        self.z = logik.leerer_zustand()

    def tearDown(self):
        self.tmp.cleanup()

    def auftrag(self, text, **kw):
        return auftraege.neuer_auftrag("board", text, basis=self.ab, **kw)

    def durchgang(self, jetzt=1000.0):
        agent.durchgang(self.z, jetzt, basis=self.ab, meldungs_basis=self.mb)


class TestDurchgang(Basis):
    def test_auftrag_mit_projekt_wird_geliefert(self):
        aid = self.auftrag("uni Folien bauen")
        self.durchgang()
        self.assertEqual(logik.zu_liefern(self.z)[0]["auftrag_id"], aid)
        self.assertEqual(meldungen.neue(basis=self.mb), [])

    def test_rueckfrage_und_knopf(self):
        alt = self.auftrag("Backup prüfen")
        self.durchgang()
        m = meldungen.neue(basis=self.mb)[0]
        self.assertEqual((m["knoepfe"], m["dienst"]), ([list(logik.KNOEPFE)], "board"))
        self.assertEqual(logik.zu_liefern(self.z), [])
        neu = self.auftrag("Server", quelle="knopf", meldung=m["id"], dienst="board")
        self.durchgang()
        self.assertEqual(logik.zu_liefern(self.z),
                         [{"auftrag_id": neu, "projekt": "server", "titel": "Backup prüfen", "text": "Backup prüfen"}])
        self.assertEqual(auftraege.erledigter(alt, basis=self.ab)["status"], "zurueckgezogen")  # still
        self.assertEqual(self.z["rueckfragen"], {})

    def test_leer_wird_abgeschlossen(self):
        aid = self.auftrag("lia")
        self.durchgang()
        self.assertEqual(auftraege.erledigter(aid, basis=self.ab)["status"], "erledigt")

    def test_zurueckgezogen_wird_vergessen(self):
        aid = self.auftrag("uni x")
        self.durchgang()
        auftraege.zurueckziehen(aid, basis=self.ab)
        self.durchgang()
        self.assertEqual(self.z["offen"], {})

    def test_warnung_nach_zehn_minuten_einmal(self):
        self.auftrag("uni x")
        self.durchgang(1000)
        self.durchgang(1000 + logik.WARNEN_NACH)
        self.durchgang(1000 + 2 * logik.WARNEN_NACH)
        texte = [m["text"] for m in meldungen.neue(basis=self.mb)]
        self.assertEqual(len(texte), 1)
        self.assertIn("Board antwortet nicht", texte[0])


class TestAnfragen(Basis):
    def test_ereignis_meldet_mit_dienst_und_doppelt_still(self):
        daten = {"art": "pruefen", "projekt": "lia", "id": "t1", "titel": "Reihe", "link": "https://b/t1"}
        self.assertTrue(agent.ereignis(self.z, daten, 5, meldungs_basis=self.mb)["gemeldet"])
        self.assertFalse(agent.ereignis(self.z, daten, 6, meldungs_basis=self.mb)["gemeldet"])
        self.assertFalse(agent.ereignis(self.z, {**daten, "art": "gemerged"}, meldungs_basis=self.mb)["gemeldet"])
        m = meldungen.neue(basis=self.mb)
        self.assertEqual(len(m), 1)
        self.assertEqual(m[0]["dienst"], "board")
        self.assertEqual(self.z["meldungen"][m[0]["id"]]["link"], "https://b/t1")

    def test_antwort_auf_meldung_wird_nachtrag(self):
        daten = {"art": "frage", "projekt": "uni", "id": "t1", "titel": "Gliederung", "link": "https://b/t1",
                 "text": "Kapitel 3 kürzen?"}
        agent.ereignis(self.z, daten, 5, meldungs_basis=self.mb)
        mid = meldungen.neue(basis=self.mb)[0]["id"]
        aid = self.auftrag("Ja, kürzen", quelle="antwort", meldung=mid, dienst="board")
        self.durchgang()
        self.assertEqual(logik.zu_liefern(self.z)[0]["titel"], "Nachtrag: Gliederung")
        self.assertEqual(logik.zu_liefern(self.z)[0]["auftrag_id"], aid)

    def test_angelegt_schliesst_ab(self):
        aid = self.auftrag("uni Folien bauen")
        self.durchgang()
        antwort = agent.angelegt(self.z, {"auftrag_id": aid, "id": "t9", "link": "https://b/t9"}, 7, basis=self.ab)
        self.assertEqual(antwort, {"ok": True})
        a = auftraege.erledigter(aid, basis=self.ab)
        self.assertEqual(a["ergebnis"], "Angelegt: Folien bauen\nhttps://b/t9")
        self.assertEqual(a["daten"], {"knoepfe": "nur_antwort"})
        self.assertEqual(logik.zu_liefern(self.z), [])
        # zweites Mal: ohne Fehler
        self.assertTrue(agent.angelegt(self.z, {"auftrag_id": aid, "id": "t9", "link": "https://b/t9"},
                                       basis=self.ab)["schon"])
        # Antwort aufs Ergebnis wird Nachtrag
        self.auftrag("noch Folie 3", quelle="antwort", bezug=aid)
        self.durchgang()
        self.assertEqual(logik.zu_liefern(self.z)[0]["titel"], "Nachtrag: Folien bauen")

    def test_angelegt_unbekannt(self):
        with self.assertRaises(agent.NichtGefunden):
            agent.angelegt(self.z, {"auftrag_id": "x", "id": "1", "link": "https://b/1"}, basis=self.ab)


class TestServer(unittest.TestCase):
    """Echter http.server auf einem freien Port, ohne Warteschlangen (Handler mit eigenem Zustand)."""

    def setUp(self):
        self.gespeichert = []
        self.z = logik.leerer_zustand()
        self.z["offen"]["a1"] = logik.eintrag("uni", "Folien", 1)
        alt = agent.durchgang
        agent.durchgang = lambda z: None  # nicht die echte Warteschlange lesen
        self.addCleanup(setattr, agent, "durchgang", alt)
        self.server = HTTPServer(("127.0.0.1", 0), agent.handler_fuer("geheim", self.z, self.gespeichert.append))
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.url = f"http://127.0.0.1:{self.server.server_port}"

    def anfrage(self, weg, schluessel=None, daten=None, roh=None):
        kopf = {"X-Zentrale-Schluessel": schluessel} if schluessel else {}
        koerper = roh if roh is not None else (json.dumps(daten).encode() if daten is not None else None)
        req = urllib.request.Request(self.url + weg, data=koerper, headers=kopf,
                                     method="POST" if koerper is not None else "GET")
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as f:
            return f.code, json.loads(f.read())

    def test_ohne_oder_falscher_schluessel_403(self):
        self.assertEqual(self.anfrage("/auftraege")[0], 403)
        self.assertEqual(self.anfrage("/auftraege", "falsch")[0], 403)
        self.assertEqual(self.anfrage("/ereignis", daten={})[0], 403)

    def test_auftraege_liste(self):
        code, liste = self.anfrage("/auftraege", "geheim")
        self.assertEqual((code, [a["auftrag_id"] for a in liste]), (200, ["a1"]))

    def test_fehlerhafte_anfragen(self):
        self.assertEqual(self.anfrage("/gibts-nicht", "geheim")[0], 404)
        self.assertEqual(self.anfrage("/ereignis", "geheim", roh=b"{kaputt")[0], 400)
        self.assertEqual(self.anfrage("/ereignis", "geheim", daten={"art": "pruefen"})[0], 400)
        self.assertEqual(self.anfrage("/angelegt", "geheim",
                                      daten={"auftrag_id": "x", "id": "1", "link": "https://b/1"})[0], 404)
        self.assertEqual(self.gespeichert, [])

    def test_stilles_ereignis_speichert(self):
        code, antwort = self.anfrage("/ereignis", "geheim", daten={"art": "gemerged"})
        self.assertEqual((code, antwort["gemeldet"]), (200, False))
        self.assertEqual(len(self.gespeichert), 1)


class TestZustandDatei(unittest.TestCase):
    def test_speichern_und_laden(self):
        with tempfile.TemporaryDirectory() as tmp:
            pfad = Path(tmp) / "data" / "zustand.json"
            self.assertEqual(agent.zustand_laden(pfad), logik.leerer_zustand())
            z = logik.leerer_zustand()
            z["offen"]["a"] = logik.eintrag("uni", "x", 1)
            agent.zustand_speichern(z, pfad)
            self.assertEqual(agent.zustand_laden(pfad), z)


if __name__ == "__main__":
    unittest.main()
