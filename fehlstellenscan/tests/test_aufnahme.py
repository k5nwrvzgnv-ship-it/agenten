"""Tests für die Fotobox-Aufnahme: Rechnung, Ablage, Auslösen über den echten Server auf localhost."""

import http.client
import json
import tempfile
import threading
import time
import unittest
from pathlib import Path

from aufnahme import logik as l
from aufnahme import server as s

JPG = b"\xff\xd8\xff" + b"x" * 200
DNG = b"II*\x00" + b"r" * 300
BALKEN = {"laenge_mm": 2000.0, "breite_mm": 120.0, "hoehe_mm": 200.0}


class TestLogik(unittest.TestCase):
    def test_abstand_haengt_von_der_seite_ab(self):
        self.assertEqual(l.plan(BALKEN, "1", 600, 0.7)["abstand_mm"], 480)
        self.assertEqual(l.plan(BALKEN, "2", 600, 0.7)["abstand_mm"], 400)
        self.assertEqual(l.plan(BALKEN, "1", 600, 0.7)["flaeche_mm"], 200)
        self.assertEqual(l.seite_info(120, 120, "2")["art"], "Seite")

    def test_abschnitte_decken_alles_ab(self):
        for laenge in (300, 577, 700, 2000, 5130):
            for abstand in (150, 300, 480, 560):
                feld = l.bildfeld(abstand, l.FAKTOR_START)[0]
                mitten = l.mitten(laenge, feld, l.schritt_vorschlag(feld))
                self.assertLessEqual(mitten[0] - feld / 2, 0)
                self.assertGreaterEqual(mitten[-1] + feld / 2, laenge)
                for a, b in zip(mitten, mitten[1:], strict=False):
                    self.assertLessEqual(b - a, feld * 0.75 + 0.01)

    def test_luecke_und_zu_hoch(self):
        self.assertTrue(l.plan(BALKEN, "2", 500, 0.7, 500)["luecke"])
        with self.assertRaises(ValueError):
            l.plan(BALKEN, "2", 220, 0.7)

    def test_messung_gibt_faktor_zurueck(self):
        feld = l.bildfeld(400, 0.72)[0]
        self.assertAlmostEqual(l.faktor_aus_messung(200 / feld, 200, 400), 0.72)
        with self.assertRaises(ValueError):
            l.faktor_aus_messung(0.001, 200, 400)

    def test_kontrolle(self):
        k = l.kontrolle(163 / 600, 600, 160)
        self.assertEqual(k["foto_mm"], 163.0)
        self.assertAlmostEqual(k["abweichung"], 1.88)
        with self.assertRaises(ValueError):
            l.kontrolle(0.0001, 600, 160)
        self.assertIsNone(l.kontrollen_mittel([]))
        m = l.kontrollen_mittel([{"abweichung": 1.0}, {"abweichung": -3.0}])
        self.assertEqual((m["anzahl"], m["mittel"], m["min"], m["max"]), (2, -1.0, -3.0, 1.0))

    def test_neu_skalieren(self):
        p = l.plan(BALKEN, "1", 600, 0.7)
        neu = l.neu_skalieren(p, 0.75)
        frisch = l.plan(BALKEN, "1", 600, 0.75, p["schritt_mm"])
        for feld in ("laengs_mm", "quer_mm", "voll_mm"):
            self.assertAlmostEqual(neu[feld], frisch[feld])
        self.assertEqual((neu["mitten_mm"], neu["faktor"]), (p["mitten_mm"], 0.75))

    def test_zuschnitt(self):
        voll = l.plan(BALKEN, "1", 600, 0.7)
        eng = l.plan(BALKEN, "1", 600, 0.7, None, [0.1, 0.0, 0.8, 0.9])
        self.assertAlmostEqual(eng["laengs_mm"], voll["laengs_mm"] * 0.8)
        self.assertAlmostEqual(eng["voll_mm"], voll["laengs_mm"])
        self.assertGreater(len(eng["mitten_mm"]), len(voll["mitten_mm"]) - 1)
        for schlecht in ([0, 0, 0.05, 1], [0.5, 0, 0.6, 1], [0, 0, 1], "x", [0, 0, float("nan"), 1]):
            with self.assertRaises(ValueError):
                l.zuschnitt_pruefen(schlecht)

    def test_richtung_kurz(self):
        lang = l.plan(BALKEN, "1", 600, 0.7)
        kurz = l.plan(BALKEN, "1", 600, 0.7, None, None, "kurz")
        self.assertEqual((kurz["laengs_mm"], kurz["quer_mm"]), (lang["laengs_mm"], lang["quer_mm"]))
        self.assertAlmostEqual(kurz["feld_mm"], lang["quer_mm"])
        self.assertAlmostEqual(lang["feld_mm"], lang["laengs_mm"])
        self.assertGreater(len(kurz["mitten_mm"]), len(lang["mitten_mm"]))
        self.assertLess(kurz["schritt_mm"], kurz["feld_mm"])
        self.assertAlmostEqual(l.neu_skalieren(kurz, 0.75)["feld_mm"], l.plan(BALKEN, "1", 600, 0.75, None, None, "kurz")["feld_mm"])
        with self.assertRaises(ValueError):
            l.richtung_pruefen("quer")

    def test_abstand_aus_zwei_hoehen(self):
        # echte Box: Linse bis Rolle 583 mm, Faktor 0,75; Bildseite auf der Fläche = (583 - h) / 0,75
        def q(h):
            return (583 - h) / 0.75
        rolle, faktor = l.abstand_aus_zwei_hoehen(100, q(100), 230, q(230))
        self.assertAlmostEqual(rolle, 583)
        self.assertAlmostEqual(faktor, 0.75)
        with self.assertRaises(ValueError):
            l.abstand_aus_zwei_hoehen(100, q(100), 110, q(110))
        with self.assertRaises(ValueError):
            l.abstand_aus_zwei_hoehen(100, q(100), 230, q(100) + 50)

    def test_rand_klemmen_und_plan(self):
        self.assertEqual(l.rand_klemmen([0.1856, 0.0, 0.6317, 1.0], 0.03, 0.07), [0.1856, 0.03, 0.6317, 0.9])
        self.assertEqual(l.rand_klemmen(None, 0.03, 0.07), [0.0, 0.03, 1.0, 0.9])
        innen = [0.1, 0.2, 0.5, 0.5]
        self.assertIs(l.rand_klemmen(innen, 0.03, 0.07), innen)          # schon innen: bleibt
        z = l.rand_klemmen(None, 0.03, 0.07)
        self.assertEqual(l.rand_klemmen(z, 0.03, 0.07), z)               # zweimal = einmal
        for z, schlecht in ((None, (0.5, 0)), (None, (-0.1, 0)), ([0.0, 0.5, 1.0, 0.15], (0.0, 0.44))):
            with self.assertRaises(ValueError):
                l.rand_klemmen(z, *schlecht)
        b = {"laenge_mm": 1000.0, "breite_mm": 200.0, "hoehe_mm": 100.0}
        p = l.plan(b, "1", 600, l.FAKTOR_START, None, [0.1, 0.0, 0.8, 1.0], "kurz")
        n = l.plan_rand(p, 0.03, 0.07)
        self.assertAlmostEqual(n["quer_mm"], p["quer_mm"] * 0.9)
        self.assertAlmostEqual(n["feld_mm"], n["quer_mm"])                 # Schieberichtung kurz = quer
        self.assertEqual(n["mitten_mm"], p["mitten_mm"])
        self.assertIs(l.plan_rand(n, 0.03, 0.07), n)

    def test_zuschnitt_aus_mass(self):
        # Mitte bleibt, Größe folgt den cm; voll 800 mm längs, also 600 mm quer
        z = l.zuschnitt_aus_mass([0.1, 0.0, 0.8, 1.0], 800, 400, 300)
        self.assertEqual(z, [0.25, 0.25, 0.5, 0.5])
        # am Rand rückt er nach innen, zu groß wird ganz
        self.assertEqual(l.zuschnitt_aus_mass([0.0, 0.0, 0.2, 0.2], 800, 400, 900), [0.0, 0.0, 0.5, 1.0])
        self.assertIsNone(l.zuschnitt_aus_mass(None, 800, 900, 900))
        for schlecht in ((None, 300), ("40", 300), (True, 300), (5, 300), (400, 50)):
            with self.assertRaises(ValueError):
                l.zuschnitt_aus_mass(None, 800, *schlecht)

    def test_id_kommt_nie_wieder(self):
        self.assertEqual(l.neue_id(7, ["B002"]), ("B008", 8))
        self.assertEqual(l.neue_id(0, ["B011"]), ("B012", 12))

    def test_eingaben(self):
        for wert in (None, "12", True, -1, float("nan")):
            with self.assertRaises(ValueError):
                l.masse_pruefen({**BALKEN, "breite_mm": wert})

    def test_endung(self):
        self.assertEqual(l.endung_von(JPG), ".jpg")
        self.assertEqual(l.endung_von(b"\0\0\0\x18ftypheic0000"), ".heic")
        self.assertTrue(l.ist_dng(DNG) and l.ist_dng(b"MM\x00*xyz"))
        self.assertFalse(l.ist_dng(JPG) or l.ist_dng(b"II"))
        self.assertEqual(l.roh_name("B004_S1_00_0150_20261204-101010-123.heic"), "B004_S1_00_0150_20261204-101010-123.dng")
        with self.assertRaises(ValueError):
            l.endung_von(b"<html>")


class TestRasterFuersHandy(unittest.TestCase):
    def test_raster(self):
        self.assertEqual(l.raster_fuers_handy({"r": "0.12500", "w": "50", "g": "1"}),
                         {"anteil": 0.125, "text": "Raster 5 cm"})
        self.assertEqual(l.raster_fuers_handy({"r": "0.25", "w": "15", "g": "0"})["text"], "Raster etwa 1,5 cm")
        for q in ({}, {"r": "x", "w": "50"}, {"r": "0", "w": "50"}, {"r": "0.1", "w": "-5"}, {"r": "nan", "w": "50"}):
            self.assertIsNone(l.raster_fuers_handy(q))


class TestServer(unittest.TestCase):
    def setUp(self):
        self.ordner = tempfile.TemporaryDirectory()
        self.server = s.server_bauen(Path(self.ordner.name), "127.0.0.1", 0)
        self.port = self.server.server_address[1]
        self.server.werk.port = self.port
        self.faden = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.faden.start()
        self.code = self.server.werk.einst["code"]

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.ordner.cleanup()

    def ruf(self, weg, daten=None, kopf=True, host=None):
        v = http.client.HTTPConnection("127.0.0.1", self.port, timeout=15)
        koepfe = {"X-Aufnahme": "1"} if kopf else {}
        if host:
            koepfe["Host"] = host
        body = daten if isinstance(daten, bytes) else None if daten is None else json.dumps(daten).encode()
        v.request("GET" if daten is None else "POST", weg, body=body, headers=koepfe)
        a = v.getresponse()
        inhalt = a.read()
        v.close()
        return a.status, json.loads(inhalt) if inhalt[:1] in (b"{", b"[") else inhalt

    def balken(self):
        return self.ruf("/api/balken", BALKEN)[1]["id"]

    def handy(self, antwort=JPG):
        """Wie der Kurzbefehl: warten, Foto machen, hochladen."""
        def lauf():
            self.ruf(f"/h/{self.code}/warten")
            self.ruf(f"/h/{self.code}/foto", antwort)
        f = threading.Thread(target=lauf, daemon=True)
        f.start()
        for _ in range(100):
            if self.server.werk.handy_da():
                return f
            time.sleep(0.02)
        self.fail("Handy nicht verbunden")

    def test_ausloesen_und_wiederholen(self):
        b = self.balken()
        for mal in (1, 2):
            f = self.handy()
            status, antwort = self.ruf("/api/ausloesen", {"balken": b, "seite": "2", "nr": 0})
            f.join(5)
            self.assertEqual(status, 200, antwort)
            foto = antwort["balken"]["seiten"]["2"]["fotos"]["0"]
            self.assertTrue((Path(self.ordner.name) / b / foto["datei"]).is_file())
            self.assertEqual(len(list((Path(self.ordner.name) / b / "verworfen").glob("*.jpg"))), mal - 1)
            time.sleep(1.1)

    def test_ohne_handy(self):
        self.assertEqual(self.ruf("/api/ausloesen", {"balken": self.balken(), "seite": "1", "nr": 0})[0], 409)

    def test_kein_foto_bricht_ab(self):
        b = self.balken()
        self.handy(b"<html>")
        status, antwort = self.ruf("/api/ausloesen", {"balken": b, "seite": "1", "nr": 0})
        self.assertEqual(status, 400)
        self.assertIn("kein Foto", antwort["fehler"])

    def test_foto_ohne_auftrag_geht_nicht_verloren(self):
        self.ruf(f"/h/{self.code}/foto", JPG)
        self.assertEqual(len(list((Path(self.ordner.name) / "unzugeordnet").iterdir())), 1)

    def test_plan_bleibt_nach_erstem_foto(self):
        b = self.balken()
        self.ruf(f"/api/datei?balken={b}&seite=1&nr=0", JPG)
        self.ruf("/api/einstellungen", {"kamera_rolle_mm": 700})
        stand = self.ruf("/api/stand")[1]["balken"][0]
        self.assertEqual(stand["seiten"]["1"]["plan"]["abstand_mm"], 480)
        self.assertEqual(stand["seiten"]["2"]["plan"]["abstand_mm"], 500)
        self.assertEqual(self.ruf("/api/vorschub", {"balken": b, "seite": "1", "mm": 300})[0], 400)

    def test_masse_aendern_behaelt_fotos(self):
        b = self.balken()
        self.ruf(f"/api/datei?balken={b}&seite=1&nr=0", JPG)
        self.ruf(f"/api/datei?balken={b}&seite=1&nr=2", JPG)
        self.ruf("/api/kontrolle", {"balken": b, "seite": "1", "nr": 0, "anteil": 0.1, "zollstock_mm": 50})
        self.ruf("/api/loeschen", {"balken": b, "seite": "1", "nr": 2})
        vorher = self.ruf("/api/stand")[1]["balken"][0]
        p0 = vorher["seiten"]["1"]["plan"]
        # Höhe der Seite 1 (kurze Seite) 12 -> 10 cm, länger 200 -> 300 cm, mit Name
        status, b2 = self.ruf("/api/balken", {**BALKEN, "breite_mm": 100.0, "laenge_mm": 3000.0, "id": b,
                                              "name": "  Eiche   vom Dach "})
        self.assertEqual(status, 200, b2)
        self.assertEqual((b2["laenge_mm"], b2["name"]), (3000.0, "Eiche vom Dach"))
        p1 = b2["seiten"]["1"]["plan"]
        self.assertEqual(p1["abstand_mm"], p0["abstand_mm"] + 20)
        self.assertAlmostEqual(p1["voll_mm"] / p0["voll_mm"], p1["abstand_mm"] / p0["abstand_mm"])
        self.assertEqual(p1["mitten_mm"][:3], p0["mitten_mm"][:3])
        self.assertGreater(len(p1["mitten_mm"]), len(p0["mitten_mm"]))
        self.assertGreaterEqual(p1["mitten_mm"][-1] + p1["laengs_mm"] / 2, 3000)
        self.assertEqual(list(b2["seiten"]["1"]["fotos"]), ["0"])
        k = b2["kontrollen"][0]
        self.assertEqual(k["foto_mm"], round(0.1 * p0["voll_mm"] * p1["voll_mm"] / p0["voll_mm"], 1))
        self.assertEqual(self.ruf("/api/zurueck", {"balken": b, "seite": "1", "nr": 2})[0], 200)
        # kürzer: nur leere Abschnitte am Ende fallen weg, das Foto bei 2 bleibt
        b3 = self.ruf("/api/balken", {**BALKEN, "laenge_mm": 600.0, "id": b})[1]
        self.assertEqual(sorted(b3["seiten"]["1"]["fotos"]), ["0", "2"])
        self.assertEqual(len(b3["seiten"]["1"]["plan"]["mitten_mm"]), 3)
        self.assertEqual(b3["name"], "")

    def test_masse_die_nicht_passen_aendern_nichts(self):
        self.ruf("/api/einstellungen", {"kamera_rolle_mm": 300})
        b = self.balken()
        self.ruf(f"/api/datei?balken={b}&seite=1&nr=0", JPG)
        self.assertEqual(self.ruf("/api/balken", {**BALKEN, "breite_mm": 290.0, "hoehe_mm": 290.0, "id": b})[0], 400)
        self.assertEqual(self.ruf("/api/stand")[1]["balken"][0]["breite_mm"], 120.0)

    def test_balken_in_den_papierkorb_und_zurueck(self):
        a, b = self.balken(), self.balken()
        self.ruf(f"/api/datei?balken={b}&seite=1&nr=0", JPG)
        self.server.werk.kette.teil_setzen({"balken": b, "teil": "test"})
        ordner = Path(self.ordner.name)
        (ordner / b / "labels").mkdir()
        (ordner / b / "labels" / "x.json").write_text("{}")
        self.assertEqual(self.ruf("/api/balken-weg", {"balken": b}), (200, {"weg": b}))
        self.assertEqual([x["id"] for x in self.ruf("/api/stand")[1]["balken"]], [a])
        self.assertEqual([x["id"] for x in self.ruf("/api/galerie")[1]], [a])
        self.assertTrue((ordner / "papierkorb" / b / "labels" / "x.json").exists())
        self.assertEqual(self.ruf("/api/balken-weg", {"balken": b})[0], 400)
        self.assertNotEqual(self.ruf("/api/balken", BALKEN)[1]["id"], b)     # ID kommt nie wieder
        status, zurueck = self.ruf("/api/balken-zurueck", {"balken": b})
        self.assertEqual(status, 200, zurueck)
        self.assertEqual(list(zurueck["seiten"]["1"]["fotos"]), ["0"])
        self.assertEqual({x["id"]: x["teil"] for x in self.ruf("/api/galerie")[1]}[b], "test")
        self.assertEqual(self.ruf("/api/balken-zurueck", {"balken": b})[0], 400)
        self.assertEqual(self.ruf("/api/balken-zurueck", {"balken": "../x"})[0], 400)
        # alter Rest gleicher ID im Papierkorb: bleibt daneben liegen
        (ordner / "papierkorb" / b).mkdir()
        self.ruf("/api/balken-weg", {"balken": b})
        self.assertEqual(len(list((ordner / "papierkorb").iterdir())), 2)
        self.assertTrue((ordner / "papierkorb" / b / "balken.json").exists())

    def test_kontrolle_speichern_und_zuruecknehmen(self):
        b = self.balken()
        weg = {"balken": b, "seite": "1", "nr": 0, "anteil": 0.1, "zollstock_mm": 50}
        self.assertEqual(self.ruf("/api/kontrolle", weg)[0], 400)
        self.ruf(f"/api/datei?balken={b}&seite=1&nr=0", JPG)
        faktor = self.server.werk.einst["faktor"]
        status, antwort = self.ruf("/api/kontrolle", weg)
        self.assertEqual(status, 200, antwort)
        voll = antwort["seiten"]["1"]["plan"]["voll_mm"]
        k = antwort["kontrollen"][0]
        self.assertEqual((k["seite"], k["foto_mm"]), ("1", round(0.1 * voll, 1)))
        self.assertEqual(antwort["pruefung"]["anzahl"], 1)
        self.assertEqual(self.server.werk.einst["faktor"], faktor)
        antwort = self.ruf("/api/kontrolle", {"balken": b, "weg": True})[1]
        self.assertEqual((antwort["kontrollen"], antwort["pruefung"]), ([], None))
        self.assertEqual(self.ruf("/api/kontrolle", {"balken": b, "weg": True})[0], 400)

    def test_form_speichern_und_leeren(self):
        b = self.balken()
        form = {"balken": b, "querschnitte": {"anfang": {"breite_mm": 98, "hoehe_mm": ""}, "mitte": {}},
                "kanten_mm": {"12": 1590, "23": None}}
        status, antwort = self.ruf("/api/form", form)
        self.assertEqual(status, 200, antwort)
        self.assertEqual(antwort["form"], {"querschnitte": {"anfang": {"breite_mm": 98.0}}, "kanten_mm": {"12": 1590.0}})
        status, antwort = self.ruf("/api/form", {**form, "kanten_mm": {"12": 5}})
        self.assertEqual((status, antwort["fehler"]), (400, "Kante 1|2: bitte 5 bis 2000 cm eingeben."))
        antwort = self.ruf("/api/form", {"balken": b})[1]
        self.assertNotIn("form", antwort)

    def test_mac_wege_auch_im_servermodus(self):
        # Ein neuer Weg am Mac muss in zugang.POST_WEGE stehen, sonst meldet Neurolign "Gibt es hier nicht."
        from aufnahme import zugang as z
        mac = set(s.mac_wege(s.Werk(Path(tempfile.mkdtemp()))))
        self.assertEqual(mac - set(z.POST_WEGE), {"/api/serie"})

    def test_massstab_gilt_fuer_gemachte_fotos(self):
        b = self.balken()
        self.ruf(f"/api/datei?balken={b}&seite=1&nr=0", JPG)
        vorher = self.ruf("/api/stand")[1]["balken"][0]["seiten"]["1"]["plan"]
        status, antwort = self.ruf("/api/massstab", {"balken": b, "seite": "1", "anteil": 0.5, "strecke_mm": 300})
        self.assertEqual(status, 200, antwort)
        nachher = antwort["balken"][0]["seiten"]["1"]["plan"]
        self.assertAlmostEqual(nachher["faktor"], antwort["einstellungen"]["faktor"])
        self.assertAlmostEqual(nachher["voll_mm"] * 0.5, 300)
        self.assertEqual(nachher["mitten_mm"], vorher["mitten_mm"])

    def test_massstab_im_livebild(self):
        b = self.balken()
        status, antwort = self.ruf("/api/massstab", {"balken": b, "seite": "2", "anteil": 0.5, "strecke_mm": 300})
        self.assertEqual(status, 200, antwort)
        self.assertTrue(antwort["einstellungen"]["faktor_gemessen"])
        self.assertAlmostEqual(antwort["balken"][0]["seiten"]["2"]["plan"]["voll_mm"] * 0.5, 300)

    def test_richtung_einstellen(self):
        b = self.balken()
        self.ruf(f"/api/datei?balken={b}&seite=1&nr=0", JPG)
        status, antwort = self.ruf("/api/einstellungen", {"richtung": "kurz"})
        self.assertEqual(status, 200, antwort)
        seiten = antwort["balken"][0]["seiten"]
        self.assertEqual(seiten["2"]["plan"]["richtung"], "kurz")
        self.assertNotEqual(seiten["1"]["plan"].get("richtung", "lang"), "kurz")   # Seite mit Foto bleibt
        self.assertEqual(self.ruf("/api/einstellungen", {"richtung": "x"})[0], 400)

    def test_serie(self):
        b = self.balken()
        status, antwort = self.ruf("/api/serie", {"balken": b, "seite": "1", "an": True})
        self.assertEqual(status, 200, antwort)
        self.assertEqual(len(antwort["seiten"]["1"]["plan"]["mitten_mm"]), 1)
        for nr in range(3):
            f = self.handy()
            status, antwort = self.ruf("/api/ausloesen", {"balken": b, "seite": "1", "nr": nr})
            f.join(5)
            self.assertEqual(status, 200, antwort)
            time.sleep(1.1)
        seite = antwort["balken"]["seiten"]["1"]
        self.assertEqual(sorted(seite["fotos"]), ["0", "1", "2"])
        self.assertEqual(len(seite["plan"]["mitten_mm"]), 4)
        self.assertTrue(seite["plan"]["serie"])
        self.assertEqual(self.ruf("/api/serie", {"balken": b, "seite": "1", "an": False})[0], 400)
        # ganze Serie verwerfen und neu: Seite leer, bleibt Serie, Dateien in verworfen/, Rückgängig holt alles
        status, antwort = self.ruf("/api/serie-neu", {"balken": b, "seite": "1"})
        self.assertEqual(status, 200, antwort)
        seite_neu = antwort["balken"]["seiten"]["1"]
        self.assertEqual(seite_neu["fotos"], {})
        self.assertTrue(seite_neu["plan"]["serie"])
        self.assertEqual(len(seite_neu["plan"]["mitten_mm"]), 1)
        self.assertEqual(self.ruf("/api/serie-neu", {"balken": b, "seite": "1"})[0], 400)
        status, antwort = self.ruf("/api/serie-zurueck", {"balken": b, "seite": "1"})
        self.assertEqual(status, 200, antwort)
        self.assertEqual(antwort["balken"]["seiten"]["1"]["fotos"], seite["fotos"])
        self.assertEqual(self.ruf("/api/serie-zurueck", {"balken": b, "seite": "1"})[0], 400)

    def test_zwei_hoehen_ergeben_abstand(self):
        b = self.balken()            # BALKEN: Breit- und Schmalseite liegen verschieden hoch
        self.ruf(f"/api/datei?balken={b}&seite=1&nr=0", JPG)
        stand = self.ruf("/api/stand")[1]["balken"][0]["seiten"]
        echt_rolle, echt_faktor = 583.0, 0.75
        for seite in ("1", "2"):
            h = stand[seite]["plan"]["hoch_mm"]
            voll = (echt_rolle - h) / echt_faktor          # so groß ist die lange Bildseite wirklich
            status, antwort = self.ruf("/api/massstab", {"balken": b, "seite": seite, "anteil": 0.5, "strecke_mm": voll / 2})
            self.assertEqual(status, 200, antwort)
        e = antwort["einstellungen"]
        self.assertAlmostEqual(e["kamera_rolle_mm"], echt_rolle, delta=0.2)
        self.assertAlmostEqual(e["faktor"], echt_faktor, places=3)
        self.assertIn("zwei Höhen", antwort["hinweis"])
        p1 = antwort["balken"][0]["seiten"]["1"]["plan"]      # Seite mit Foto ist mitgerechnet
        self.assertAlmostEqual(p1["voll_mm"], (echt_rolle - p1["hoch_mm"]) / echt_faktor, delta=0.5)
        self.ruf("/api/einstellungen", {"kamera_rolle_mm": 600})
        self.assertEqual(self.server.werk.einst["messungen"], [])

    def test_bildfeld_von_hand(self):
        b = self.balken()
        voll = self.ruf("/api/stand")[1]["balken"][0]["seiten"]["2"]["plan"]["voll_mm"]
        status, antwort = self.ruf("/api/zuschnitt", {"balken": b, "seite": "2", "bildfeld_mm": [voll / 2, 200]})
        self.assertEqual(status, 200, antwort)
        plan = antwort["balken"][0]["seiten"]["2"]["plan"]
        self.assertAlmostEqual(plan["laengs_mm"], voll / 2, delta=0.5)
        self.assertAlmostEqual(plan["quer_mm"], 200, delta=0.5)
        self.assertAlmostEqual(antwort["einstellungen"]["zuschnitt"][0], 0.25, places=3)
        # Seite mit Foto: eingefroren, nichts ändert sich
        self.ruf(f"/api/datei?balken={b}&seite=1&nr=0", JPG)
        vorher = self.server.werk.einst["zuschnitt"]
        status, antwort = self.ruf("/api/zuschnitt", {"balken": b, "seite": "1", "bildfeld_mm": [300, 200]})
        self.assertEqual(status, 400)
        self.assertIn("ohne Fotos", antwort["fehler"])
        self.assertEqual(self.server.werk.einst["zuschnitt"], vorher)
        self.assertEqual(self.ruf("/api/zuschnitt", {"balken": b, "seite": "2", "bildfeld_mm": 300})[0], 400)

    def test_einzelaufnahmen(self):
        status, b = self.ruf("/api/balken", {"laenge_mm": None, "breite_mm": None, "hoehe_mm": None})
        self.assertEqual(status, 200, b)
        self.assertTrue(b["einzeln"])
        self.assertEqual(b["name"], "Einzelaufnahmen")
        self.assertIsNone(b["laenge_mm"])
        self.assertEqual(b["seiten"]["1"]["plan"]["mitten_mm"], [0.0])
        for nr in range(3):
            f = self.handy()
            status, antwort = self.ruf("/api/ausloesen", {"balken": b["id"], "seite": "1", "nr": nr})
            f.join(5)
            self.assertEqual(status, 200, antwort)
        s1 = antwort["balken"]["seiten"]["1"]
        self.assertEqual(len(s1["fotos"]), 3)
        self.assertEqual(len(s1["plan"]["mitten_mm"]), 4)          # immer ein Platz frei
        self.assertIn("_einzeln_", s1["fotos"]["2"]["datei"])
        self.assertEqual(self.ruf("/api/ausloesen", {"balken": b["id"], "seite": "2", "nr": 0})[0], 400)
        self.assertEqual(self.ruf("/api/serie", {"balken": b["id"], "seite": "1", "an": True})[0], 400)
        # Name ändern geht, Maße bleiben leer
        status, neu = self.ruf("/api/balken", {"id": b["id"], "name": "Spannende Äste"})
        self.assertEqual((status, neu["name"], neu["laenge_mm"]), (200, "Spannende Äste", None))
        # Teilweise ausgefüllte Maße sind weiter ein Fehler
        self.assertEqual(self.ruf("/api/balken", {"laenge_mm": 1000.0})[0], 400)
        # Löschen und Zurückholen wie bei hochgeladenen Fotos
        self.assertEqual(self.ruf("/api/loeschen", {"balken": b["id"], "seite": "1", "nr": 2})[0], 200)
        self.assertEqual(self.ruf("/api/zurueck", {"balken": b["id"], "seite": "1", "nr": 2})[0], 200)
        # Galerie: immer Training, kein Körper
        werk = self.server.werk
        self.ruf("/api/balken", BALKEN)
        teile = werk.kette.teile()
        self.assertEqual(teile[b["id"]]["teil"], "train")
        with self.assertRaises(ValueError):
            werk.kette.koerper(b["id"])

    def test_einzelaufnahmen_zuschnitt_und_massstab(self):
        b = self.ruf("/api/balken", {"laenge_mm": None, "breite_mm": None, "hoehe_mm": None})[1]["id"]
        # Zuschnitt und Maßstab im Livebild gelten fürs nächste Foto
        self.assertEqual(self.ruf("/api/zuschnitt", {"balken": b, "zuschnitt": [0.1, 0.1, 0.5, 0.5]})[0], 200)
        status, st = self.ruf("/api/massstab", {"balken": b, "seite": "1", "anteil": 0.5, "strecke_mm": 200})
        self.assertEqual(status, 200, st)
        plan = st["balken"][0]["seiten"]["1"]["plan"]
        self.assertEqual((plan["zuschnitt"], plan["voll_mm"], plan["laengs_mm"]), ([0.1, 0.1, 0.5, 0.5], 400.0, 200.0))
        self.ruf(f"/api/datei?balken={b}&seite=1&nr=0", JPG)
        foto = self.server.werk.lesen(b)["seiten"]["1"]["fotos"]["0"]
        self.assertEqual((foto["plan"]["zuschnitt"], foto["plan"]["voll_mm"]), ([0.1, 0.1, 0.5, 0.5], 400.0))
        # Je Foto nachmessen und neu zuschneiden; der Fotobox-Zuschnitt bleibt unberührt
        self.ruf("/api/massstab", {"balken": b, "seite": "1", "nr": 0, "anteil": 0.25, "strecke_mm": 50})
        self.assertEqual(self.ruf("/api/zuschnitt", {"balken": b, "nr": 0, "zuschnitt": [0, 0, 0.4, 0.4]})[0], 200)
        foto = self.server.werk.lesen(b)["seiten"]["1"]["fotos"]["0"]
        self.assertEqual((foto["plan"]["zuschnitt"], foto["plan"]["voll_mm"]), ([0, 0, 0.4, 0.4], 200.0))
        self.assertIsNone(self.server.werk.einst["zuschnitt"])
        f = self.server.werk.kette.foto(Path(foto["datei"]).stem)
        self.assertEqual(f["plan"]["zuschnitt"], [0, 0, 0.4, 0.4])
        self.assertEqual(self.ruf("/api/zuschnitt", {"balken": b, "nr": 5, "zuschnitt": None})[0], 400)

    def test_loeschen_und_zurueck(self):
        b = self.balken()
        ziel = {"balken": b, "seite": "1", "nr": 0}
        self.ruf(f"/api/datei?balken={b}&seite=1&nr=0", JPG)
        ordner = Path(self.ordner.name) / b
        self.assertEqual(self.ruf("/api/loeschen", ziel)[1]["balken"]["seiten"]["1"]["fotos"], {})
        self.assertEqual(len(list(ordner.glob("*.jpg"))), 0)
        self.assertEqual(self.ruf("/api/loeschen", ziel)[0], 400)
        self.assertEqual(self.ruf("/api/zurueck", ziel)[0], 200)
        self.assertEqual(len(list(ordner.glob("*.jpg"))), 1)
        self.ruf("/api/loeschen", ziel)
        self.ruf(f"/api/datei?balken={b}&seite=1&nr=0", JPG)
        self.assertEqual(self.ruf("/api/zurueck", ziel)[0], 400)

    def handyruf(self, was, daten=None, **koepfe):
        v = http.client.HTTPConnection("127.0.0.1", self.port, timeout=15)
        v.request("GET" if daten is None else "POST", f"/h/{self.code}/{was}", body=daten,
                  headers={k.replace("_", "-"): w for k, w in koepfe.items()})
        a = v.getresponse()
        return a.status, a.read()

    def test_app_befehle_und_foto(self):
        self.assertEqual(self.ruf("/api/kamera", {"art": "einmessen"})[0], 409)
        self.handyruf("live", JPG, X_Zustand='{"iso": 50}')
        self.assertEqual(self.ruf("/live.jpg?1&r=0.1&w=100&g=1")[1], JPG)
        def app():
            return json.loads(self.handyruf("live", JPG, X_Zustand='{"iso": 50}')[1])["raster"]
        self.assertEqual(app(), {"anteil": 0.1, "text": "Raster 10 cm"})
        self.ruf("/live.jpg?2")
        self.assertIsNone(app())
        self.assertEqual(self.ruf("/api/stand")[1]["app"], {"iso": 50})
        self.assertEqual(self.ruf("/api/kamera", {"art": "ev", "wert": 9})[0], 400)
        self.assertEqual(self.ruf("/api/kamera", {"art": "ev", "wert": -0.5})[0], 200)
        self.assertEqual(json.loads(self.handyruf("warten", X_App="1")[1]), {"art": "ev", "wert": -0.5})
        b, antwort = self.balken(), []
        f = threading.Thread(target=lambda: antwort.append(
            self.ruf("/api/ausloesen", {"balken": b, "seite": "1", "nr": 0})))
        f.start()
        befehl = json.loads(self.handyruf("warten", X_App="1")[1])
        self.assertEqual((befehl["art"], befehl["fokus"]), ("foto", f"{b}-1-0-{befehl['id']}"))   # jedes Foto neu scharf
        self.handyruf("foto", JPG, X_Auftrag="alt")            # verspätet: darf nicht zugeordnet werden
        self.handyruf("foto", JPG, X_Auftrag=befehl["id"], X_Foto='{"iso": 55}')
        f.join(5)
        self.assertEqual(antwort[0][1]["balken"]["seiten"]["1"]["fotos"]["0"]["kamera"], {"iso": 55})
        self.assertEqual(len(list((Path(self.ordner.name) / "unzugeordnet").iterdir())), 1)

    def test_app_roh_neben_foto(self):
        self.handyruf("live", JPG, X_Zustand='{"modus": "roh", "roh": true}')
        self.assertEqual(self.ruf("/api/kamera", {"art": "modus", "wert": "roh"})[0], 200)
        self.assertEqual(json.loads(self.handyruf("warten", X_App="1")[1]), {"art": "modus", "wert": "roh"})
        b, antwort = self.balken(), []
        f = threading.Thread(target=lambda: antwort.append(
            self.ruf("/api/ausloesen", {"balken": b, "seite": "1", "nr": 0})))
        f.start()
        befehl = json.loads(self.handyruf("warten", X_App="1")[1])
        self.handyruf("foto", JPG, X_Auftrag=befehl["id"])
        f.join(5)
        self.assertEqual(self.handyruf("roh", JPG, X_Auftrag=befehl["id"])[0], 400)    # kein DNG
        self.assertEqual(self.handyruf("roh", DNG, X_Auftrag=befehl["id"])[0], 200)
        ordner = Path(self.ordner.name) / b
        foto = self.server.werk.lesen(b)["seiten"]["1"]["fotos"]["0"]
        self.assertEqual(foto["roh"], foto["datei"].rsplit(".", 1)[0] + ".dng")
        self.assertEqual((ordner / foto["roh"]).read_bytes(), DNG)
        # Zweites DNG zum selben Auftrag passt zu nichts mehr
        self.handyruf("roh", DNG, X_Auftrag=befehl["id"])
        self.assertEqual(len(list((Path(self.ordner.name) / "unzugeordnet").glob("*.dng"))), 1)
        # Verwerfen nimmt das DNG mit, Zurück bringt es wieder
        ziel = {"balken": b, "seite": "1", "nr": 0}
        self.ruf("/api/loeschen", ziel)
        self.assertEqual(list(ordner.glob("*.dng")), [])
        self.ruf("/api/zurueck", ziel)
        self.assertEqual(len(list(ordner.glob("*.dng"))), 1)

    def test_app_fehler_bricht_ab(self):
        self.handyruf("live", JPG)
        b, antwort = self.balken(), []
        f = threading.Thread(target=lambda: antwort.append(
            self.ruf("/api/ausloesen", {"balken": b, "seite": "1", "nr": 0})))
        f.start()
        befehl = json.loads(self.handyruf("warten", X_App="1")[1])
        self.handyruf("fehler", b"Kamera belegt", X_Auftrag=befehl["id"])
        f.join(5)
        self.assertEqual(antwort[0][0], 400)

    def test_zugang(self):
        self.assertEqual(self.ruf("/h/falsch/warten")[0], 403)
        self.assertEqual(self.ruf("/api/balken", BALKEN, kopf=False)[0], 403)
        self.assertEqual(self.ruf("/api/stand", host="boese.example")[0], 403)
        self.assertEqual(self.ruf("/foto/../einstellungen.json")[0], 404)
        self.assertEqual(self.ruf("/api/datei?balken=../x&seite=1&nr=0", JPG)[0], 400)

    def test_neustart_behaelt_alles(self):
        b = self.balken()
        neu = s.Werk(Path(self.ordner.name))
        self.assertEqual(neu.stand()["balken"][0]["id"], b)
        self.assertEqual(neu.einst["code"], self.code)


if __name__ == "__main__":
    unittest.main()
