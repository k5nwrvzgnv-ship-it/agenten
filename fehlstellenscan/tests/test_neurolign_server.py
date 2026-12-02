"""Neurolign im Servermodus (neurolign.meldro.de): Zugang, Rechte, Hochladen, Labeln mit Namen."""

import http.client
import io
import json
import sys
import tempfile
import threading
import unittest
from pathlib import Path

from PIL import Image

from aufnahme import server as s
from aufnahme import tunnel as t
from aufnahme import zugang as z

HOST = "neurolign.meldro.de"


def jpeg(farbe=(120, 90, 60), groesse=(64, 48)) -> bytes:
    puffer = io.BytesIO()
    Image.new("RGB", groesse, farbe).save(puffer, "JPEG")
    return puffer.getvalue()


class Zugang(unittest.TestCase):
    def test_nutzer_nur_von_caddy_mit_host(self):
        self.assertEqual(z.nutzer_aus("127.0.0.1", HOST, "henri"), "henri")
        self.assertEqual(z.nutzer_aus("127.0.0.1", HOST + ":443", "Felix "), "felix")
        self.assertIsNone(z.nutzer_aus("192.168.1.5", HOST, "jan"))
        self.assertIsNone(z.nutzer_aus("127.0.0.1", "localhost", "jan"))
        self.assertIsNone(z.nutzer_aus("127.0.0.1", HOST, "mallory"))
        self.assertIsNone(z.nutzer_aus("127.0.0.1", HOST, None))
        self.assertIsNone(z.nutzer_aus("127.0.0.1", f"[::1]:{HOST}", "jan"))

    def test_rechte(self):
        # Henri und Felix sind vollwertige Kollegen (Jan 26.11.2026)
        for wer in ("jan", "henri", "felix"):
            for recht in (z.ANSEHEN, z.HOCHLADEN, z.LABELN, z.VERWALTEN):
                self.assertTrue(z.darf(wer, recht), (wer, recht))
            self.assertIsNone(z.post_erlaubt(wer, "/api/foto-weg"))
        self.assertFalse(z.darf(None, z.ANSEHEN))
        self.assertFalse(z.darf("mallory", z.ANSEHEN))
        for weg in ("/api/loeschen", "/api/ausloesen", "/api/einstellungen", "/api/zuschnitt", "/api/balken-weg"):
            self.assertIsNone(z.post_erlaubt("henri", weg))       # dieselbe Oberfläche wie am Mac
        self.assertEqual(z.post_erlaubt("jan", "/h/abc/foto")[0], 404)
        self.assertIsNone(z.post_erlaubt("henri", "/api/hochladen"))

    def test_herkunft(self):
        self.assertTrue(z.herkunft_ok("https://neurolign.meldro.de", None))
        self.assertTrue(z.herkunft_ok(None, "https://neurolign.meldro.de/labeln"))
        self.assertFalse(z.herkunft_ok("https://boese.example", "https://neurolign.meldro.de/"))
        self.assertFalse(z.herkunft_ok("http://neurolign.meldro.de", None))
        self.assertFalse(z.herkunft_ok(None, None))


class Servermodus(unittest.TestCase):
    def setUp(self):
        self.ordner = tempfile.TemporaryDirectory()
        self.ablage = Path(self.ordner.name) / "aufnahmen"
        self.server = s.server_bauen(self.ablage, "127.0.0.1", 0, True, Path(sys.executable))
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.ordner.cleanup()

    def ruf(self, weg, daten=None, wer="henri", herkunft=f"https://{HOST}", host=HOST, roh=None):
        v = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        kopf = {"Host": host}
        if wer:
            kopf["X-Nutzer"] = wer
        if daten is None and roh is None:
            v.request("GET", weg, headers=kopf)
        else:
            kopf |= {"X-Aufnahme": "1"} | ({"Origin": herkunft} if herkunft else {})
            v.request("POST", weg, body=roh if roh is not None else json.dumps(daten), headers=kopf)
        a = v.getresponse()
        inhalt = a.read()
        v.close()
        try:
            return a.status, json.loads(inhalt)
        except ValueError:
            return a.status, inhalt

    def balken(self, wer="henri"):
        st, b = self.ruf("/api/balken", {"laenge_mm": 1200, "breite_mm": 120, "hoehe_mm": 100, "holzart": "Fichte"}, wer)
        self.assertEqual(st, 200, b)
        return b["id"]

    def test_ohne_anmeldung_nichts(self):
        self.assertEqual(self.ruf("/", wer=None)[0], 403)
        self.assertEqual(self.ruf("/api/stand", host="localhost")[0], 403)
        self.assertEqual(self.ruf("/api/balken", {"laenge_mm": 1}, wer=None)[0], 403)

    def test_dieselben_seiten_wie_am_mac(self):
        # Jan 26.11.2026: die Domain ist ein Klon der Mac-Oberfläche
        for weg, datei in (("/", "index.html"), ("/galerie", "galerie.html"), ("/koerper", "koerper.html"),
                           ("/labeln", "labeln.html"), ("/training", "training.html")):
            st, html = self.ruf(weg)
            self.assertEqual(st, 200, weg)
            self.assertEqual(html, (s.SEITE / datei).read_bytes(), weg)
        for weg in ("/live.jpg", "/h/abc/warten"):
            self.assertEqual(self.ruf(weg)[0], 404, weg)
        self.assertEqual(self.ruf("/api/saetze")[1], {"kodytek": 0})
        st, stand = self.ruf("/api/stand")
        self.assertEqual((st, stand["adressen"], stand["app"], stand["ich"]), (200, [], None, "henri"))

    def test_kodytek_auswahl_aus_dem_abgleich(self):
        # neurolign_abgleich.sh hoch legt die Bilder unter kodytek/quelle/ ab, auswahl.json nennt noch die Mac-Pfade
        quelle = self.ablage / "kodytek" / "quelle"
        for teil, n in (("train", "a"), ("val", "v")):
            (quelle / "images" / teil).mkdir(parents=True)
            (quelle / "labels" / teil).mkdir(parents=True)
            Image.new("RGB", (64, 48), (90, 70, 50)).save(quelle / "images" / teil / f"{n}.bmp")
            (quelle / "labels" / teil / f"{n}.txt").write_text("0 0.1 0.1 0.3 0.1 0.2 0.3\n")
        mac = "/Users/jan/fehlstellenscan/datensaetze/kodytek-seg-1/images"
        auswahl = [{"name": "kodytek_a", "teil": "train", "bild": f"{mac}/train/a.bmp"},
                   {"name": "kodytek_v", "teil": "val", "bild": f"{mac}/val/v.bmp"},
                   {"name": "kodytek_x", "teil": "train", "bild": f"{mac}/train/x.bmp"}]   # nicht angekommen
        (self.ablage / "kodytek" / "auswahl.json").write_text(json.dumps(auswahl))
        self.assertEqual(self.ruf("/api/saetze")[1], {"kodytek": 2})
        bilder = self.ruf("/api/bilder?satz=kodytek")[1]
        self.assertEqual([b["name"] for b in bilder], ["kodytek_a", "kodytek_v"])
        self.assertEqual(len(bilder[0]["objekte"]), 1)
        self.assertEqual(self.ruf("/zuschnitt/kodytek_a_k.jpg")[0], 200)
        umriss = {"k": 0, "ok": True, "p": [[0.1, 0.1], [0.3, 0.1], [0.2, 0.3]]}
        self.assertEqual(self.ruf("/api/label", {"name": "kodytek_a", "stand": None, "objekte": [umriss]})[0], 200)
        self.assertTrue((self.ablage / "kodytek" / "labels" / "kodytek_a.json").exists())

    def test_aufnahme_wege_wie_am_mac(self):
        kennung = self.balken()
        st, b = self.ruf(f"/api/datei?balken={kennung}&seite=1&nr=0", roh=jpeg())
        self.assertEqual(st, 200, b)
        self.assertEqual(list(b["balken"]["seiten"]["1"]["fotos"]), ["0"])
        self.assertEqual(self.ruf("/api/ausloesen", {"balken": kennung, "seite": "1", "nr": 1})[0], 409)
        self.assertEqual(self.ruf("/api/loeschen", {"balken": kennung, "seite": "1", "nr": 0})[0], 200)
        self.assertEqual(self.ruf("/api/zurueck", {"balken": kennung, "seite": "1", "nr": 0})[0], 200)
        self.assertEqual([x["id"] for x in self.ruf("/api/galerie")[1]], [kennung])
        self.assertEqual(self.ruf("/api/balken-weg", {"balken": kennung})[0], 200)
        self.assertEqual(self.ruf("/api/galerie")[1], [])
        self.assertEqual(self.ruf("/api/balken-zurueck", {"balken": kennung})[0], 200)

    def test_fremde_herkunft_abgelehnt(self):
        self.assertEqual(self.ruf("/api/balken", {"laenge_mm": 1200}, herkunft="https://boese.example")[0], 403)
        self.assertEqual(self.ruf("/api/balken", {"laenge_mm": 1200}, herkunft=None)[0], 403)

    def test_hochladen_labeln_mit_namen(self):
        kennung = self.balken("felix")
        st, stand = self.ruf(f"/api/hochladen?balken={kennung}&seite=1", roh=jpeg(), wer="felix")
        self.assertEqual(st, 200, stand)
        self.ruf(f"/api/hochladen?balken={kennung}&seite=1", roh=jpeg((10, 10, 10)), wer="henri")
        self.assertEqual(kennung, "B501")
        b = next(x for x in self.ruf("/api/stand")[1]["balken"] if x["id"] == kennung)
        self.assertEqual(b["von"], "felix")
        self.assertEqual([f["von"] for f in b["seiten"]["1"]["fotos"].values()], ["felix", "henri"])
        self.assertTrue((self.ablage / kennung / b["seiten"]["1"]["fotos"]["0"]["datei"]).exists())

        bilder = self.ruf("/api/bilder")[1]
        self.assertEqual(len(bilder), 2)
        name = bilder[0]["name"]
        st, inhalt = self.ruf(f"/zuschnitt/{name}_k.jpg")
        self.assertEqual(st, 200, inhalt)
        umriss = {"k": 0, "ok": True, "p": [[0.1, 0.1], [0.3, 0.1], [0.2, 0.3]]}
        st, a = self.ruf("/api/label", {"name": name, "stand": None, "objekte": [umriss]}, wer="henri")
        self.assertEqual(st, 200, a)
        label = json.loads((self.ablage / kennung / "labels" / f"{name}.json").read_text())
        self.assertEqual(label["von"], "henri")
        # Felix hatte das Foto vor Henris Speichern geladen: sein Stand ist alt, kein stilles Überschreiben
        st, f = self.ruf("/api/label", {"name": name, "stand": None, "objekte": []}, wer="felix")
        self.assertEqual(st, 400)
        self.assertIn("henri", f["fehler"])
        st, _ = self.ruf("/api/label", {"name": name, "stand": a["zeit"], "objekte": []}, wer="felix")
        self.assertEqual(st, 200)

    def test_grosses_label_geht_durch(self):
        """Viele lange Risse: über 1 MB Anfrage, das Speichern darf nicht an der Grenze scheitern (02.12.2026)."""
        kennung = self.balken()
        self.ruf(f"/api/hochladen?balken={kennung}&seite=1", roh=jpeg(), wer="henri")
        name = self.ruf("/api/bilder")[1][0]["name"]
        umriss = [[round(0.1 + 0.8 * i / 1999, 6), round(0.2 + 0.1 * (i % 7) / 7, 6)] for i in range(2000)]
        objekte = [{"k": 0, "ok": True, "p": umriss} for _ in range(30)]
        self.assertGreater(len(json.dumps(objekte)), 1_000_000)
        st, a = self.ruf("/api/label", {"name": name, "stand": None, "objekte": objekte}, wer="felix")
        self.assertEqual(st, 200, a)

    def test_labels_zeigen_wer_angelegt_und_geaendert_hat(self):
        kennung = self.balken()
        self.ruf(f"/api/hochladen?balken={kennung}&seite=1", roh=jpeg(), wer="henri")
        name = self.ruf("/api/bilder")[1][0]["name"]
        ast = {"k": 0, "ok": False, "p": [[0.1, 0.1], [0.3, 0.1], [0.2, 0.3]]}
        riss = {"k": 0, "ok": True, "p": [[0.5, 0.5], [0.7, 0.5], [0.6, 0.7]]}
        st, a = self.ruf("/api/label", {"name": name, "stand": None, "objekte": [ast, riss]}, wer="henri")
        self.assertEqual(st, 200, a)
        geladen = self.ruf("/api/bilder")[1][0]["objekte"]
        self.assertEqual([(o["a"], o.get("g")) for o in geladen], [("henri", None), ("henri", None)])
        # Felix bestätigt den Ast (wie der Browser: Objekt mit a zurück), lässt den Riss, legt einen neuen an
        neu = {"k": 0, "ok": True, "p": [[0.8, 0.1], [0.9, 0.1], [0.85, 0.2]]}
        st, b = self.ruf("/api/label", {"name": name, "stand": a["zeit"],
                                        "objekte": [{**geladen[0], "ok": True}, geladen[1], neu]}, wer="felix")
        self.assertEqual(st, 200, b)
        objekte = json.loads((self.ablage / kennung / "labels" / f"{name}.json").read_text())["objekte"]
        self.assertEqual([(o["a"], o.get("g")) for o in objekte],
                         [("henri", "felix"), ("henri", None), ("felix", None)])
        verlauf = (self.ablage / kennung / "labels" / f"{name}.verlauf.jsonl").read_text().splitlines()
        self.assertEqual([json.loads(z)["von"] for z in verlauf], ["henri", "felix"])
        self.assertEqual(len(json.loads(verlauf[0])["objekte"]), 2)

    def test_foto_massstab_einmessen(self):
        kennung = self.balken()
        self.ruf(f"/api/hochladen?balken={kennung}&seite=1", roh=jpeg(), wer="henri")
        name = self.ruf("/api/bilder")[1][0]["name"]
        self.assertIsNone(self.ruf("/api/bilder")[1][0]["mm_je_px"])
        st, a = self.ruf("/api/foto-massstab", {"name": name, "mm_je_px": 0.25}, wer="felix")
        self.assertEqual(st, 200, a)
        self.assertEqual(a, {"mm_je_px": 0.25, "vorher": None})
        self.assertEqual(self.ruf("/api/bilder")[1][0]["mm_je_px"], 0.25)
        e = json.loads((self.ablage / kennung / "einmessung.json").read_text())
        self.assertEqual(e[name]["von"], "felix")
        # Rückgängig: vorigen Wert (hier keinen) zurückschreiben
        st, a = self.ruf("/api/foto-massstab", {"name": name, "mm_je_px": None})
        self.assertEqual(a["vorher"], 0.25)
        self.assertIsNone(self.ruf("/api/bilder")[1][0]["mm_je_px"])
        for falsch in (0, -1, "0.3", True, 1000):
            self.assertEqual(self.ruf("/api/foto-massstab", {"name": name, "mm_je_px": falsch})[0], 400, falsch)
        self.assertEqual(self.ruf("/api/foto-massstab", {"name": "gibtsnicht", "mm_je_px": 0.2})[0], 400)
        self.assertEqual(self.ruf("/api/foto-massstab", {"name": name, "mm_je_px": 0.2}, herkunft=None)[0], 403)
        self.assertEqual(self.ruf("/api/foto-massstab", {"name": name, "mm_je_px": 0.2}, wer=None)[0], 403)

    def test_henri_verwaltet_wie_jan(self):
        kennung = self.balken("jan")
        st, b = self.ruf("/api/balken", {"id": kennung, "laenge_mm": 900, "breite_mm": 100, "hoehe_mm": 100})
        self.assertEqual(st, 200, b)
        self.ruf(f"/api/hochladen?balken={kennung}&seite=2", roh=jpeg())
        st, stand = self.ruf("/api/foto-weg", {"balken": kennung, "seite": "2", "nr": 0}, wer="felix")
        self.assertEqual(st, 200, stand)
        self.assertEqual(stand["balken"][0]["seiten"]["2"]["fotos"], [])
        self.assertTrue(stand["verwalten"])

    def test_foto_weg_und_zurueck_mit_labels(self):
        kennung = self.balken()
        for farbe in ((10, 10, 10), (20, 20, 20), (30, 30, 30)):
            self.ruf(f"/api/hochladen?balken={kennung}&seite=1", roh=jpeg(farbe))
        bilder = self.ruf("/api/bilder")[1]
        self.assertTrue(all(b["frei"] for b in bilder))
        name = bilder[1]["name"]
        umriss = {"k": 0, "ok": True, "p": [[0.1, 0.1], [0.3, 0.1], [0.2, 0.3]]}
        self.assertEqual(self.ruf("/api/label", {"name": name, "stand": None, "objekte": [umriss]})[0], 200)
        st, stand = self.ruf("/api/foto-weg", {"balken": kennung, "seite": "1", "nr": 1}, wer="felix")
        self.assertEqual(st, 200, stand)
        self.assertEqual([f["nr"] for f in stand["balken"][0]["seiten"]["1"]["fotos"]], [0, 2])
        self.assertNotIn(name, [b["name"] for b in self.ruf("/api/bilder")[1]])
        self.assertTrue(any((self.ablage / kennung / "verworfen").iterdir()))
        st, stand = self.ruf("/api/foto-zurueck", {"balken": kennung, "seite": "1", "nr": 1}, wer="jan")
        self.assertEqual(st, 200, stand)
        self.assertEqual([f["nr"] for f in stand["balken"][0]["seiten"]["1"]["fotos"]], [0, 1, 2])
        bild = next(b for b in self.ruf("/api/bilder")[1] if b["name"] == name)
        self.assertEqual(len(bild["objekte"]), 1)
        self.assertFalse(any((self.ablage / kennung / "verworfen").iterdir()))
        # zweimal zurück geht nicht, auch nicht über den Mac-Weg /api/zurueck
        self.assertEqual(self.ruf("/api/foto-zurueck", {"balken": kennung, "seite": "1", "nr": 1})[0], 400)
        self.assertEqual(self.ruf("/api/zurueck", {"balken": kennung, "seite": "1", "nr": 1})[0], 400)
        self.assertEqual(self.ruf("/api/foto-zurueck", {"balken": kennung, "seite": "1", "nr": 1}, wer=None)[0], 403)

    def test_fotobox_foto_im_browser_verwerfen_und_zurueck(self):
        """Jan 28.11.2026: auch Fotobox-Fotos im Browser verwerfen (z. B. nur schwarzer Hintergrund)."""
        kennung = self.balken()
        w = self.server.werk
        w.foto_ablegen(kennung, "1", 0, jpeg((5, 5, 5)))
        w.foto_ablegen(kennung, "1", 1, jpeg((90, 70, 50)))
        self.assertFalse(w.ist_frei({"balken": kennung, "seite": "1"}))
        st, stand = self.ruf("/api/foto-weg", {"balken": kennung, "seite": "1", "nr": 0}, wer="felix")
        self.assertEqual(st, 200, stand)
        self.assertEqual([f["nr"] for f in stand["balken"][0]["seiten"]["1"]["fotos"]], [1])
        self.assertEqual(w.lesen(kennung)["seiten"]["1"]["geloescht"]["0"]["von"], "felix")
        self.assertTrue(any((self.ablage / kennung / "verworfen").iterdir()))
        self.assertEqual(self.ruf("/api/foto-weg", {"balken": kennung, "seite": "1", "nr": 0})[0], 400)
        st, stand = self.ruf("/api/foto-zurueck", {"balken": kennung, "seite": "1", "nr": 0}, wer="jan")
        self.assertEqual(st, 200, stand)
        self.assertEqual([f["nr"] for f in stand["balken"][0]["seiten"]["1"]["fotos"]], [0, 1])
        self.assertFalse(any((self.ablage / kennung / "verworfen").iterdir()))

    def test_serienfoto_verwerfen_und_zurueck(self):
        """Jan 01.12.2026: In einer Serie wächst die Zahl der Platzhalter mit den Fotos; Rückgängig ging trotzdem."""
        kennung = self.balken()
        w = self.server.werk
        w.serie({"balken": kennung, "seite": "1", "an": True})
        for nr in range(3):
            w.foto_ablegen(kennung, "1", nr, jpeg((90, 70, 50 + nr)))
        self.assertEqual(self.ruf("/api/foto-weg", {"balken": kennung, "seite": "1", "nr": 1}, wer="jan")[0], 200)
        st, stand = self.ruf("/api/foto-zurueck", {"balken": kennung, "seite": "1", "nr": 1}, wer="jan")
        self.assertEqual(st, 200, stand)
        self.assertEqual([f["nr"] for f in stand["balken"][0]["seiten"]["1"]["fotos"]], [0, 1, 2])

    def test_lamelle_und_fugen_vorschlag(self):
        kennung = self.balken()
        st, a = self.ruf("/api/lamelle", {"balken": kennung, "lamelle_mm": 38.5}, wer="felix")
        self.assertEqual((st, a["lamelle_mm"]), (200, 38.5))
        self.assertEqual(self.ruf("/api/lamelle", {"balken": kennung, "lamelle_mm": 0})[0], 400)
        self.assertEqual(self.ruf("/api/lamelle", {"balken": kennung, "lamelle_mm": 40}, wer=None)[0], 403)
        self.ruf(f"/api/hochladen?balken={kennung}&seite=1", roh=jpeg())
        bild = self.ruf("/api/bilder")[1][0]
        self.assertEqual((bild["lamelle_mm"], bild["bsh"]), (38.5, False))
        st, f = self.ruf("/api/fugen?name=" + bild["name"])
        self.assertEqual(st, 200, f)
        self.assertEqual((f["lamelle_mm"], f["vorschlag"]), (38.5, None))   # einfarbig: keine Fugen
        self.assertEqual(self.ruf("/api/fugen?name=gibtsnicht")[0], 400)

    def test_hochladen_prueft_eingaben(self):
        kennung = self.balken()
        self.assertEqual(self.ruf(f"/api/hochladen?balken={kennung}&seite=1", roh=b"kein bild")[0], 400)
        import pillow_heif                                   # HEIC vom iPhone: angenommen, JPG-Vorschau für den Browser
        heic = io.BytesIO()
        pillow_heif.from_pillow(Image.new("RGB", (640, 480), (120, 90, 60))).save(heic)
        self.assertEqual(self.ruf(f"/api/hochladen?balken={kennung}&seite=1", roh=heic.getvalue())[0], 200)
        foto = json.loads((self.ablage / kennung / "balken.json").read_text())["seiten"]["1"]["fotos"]["0"]
        self.assertEqual((foto["datei"][-5:], foto["breite_px"], foto["hoehe_px"]), (".heic", 640, 480))
        with Image.open(self.ablage / kennung / foto["vorschau"]) as v:
            self.assertEqual((v.format, v.size), ("JPEG", (640, 480)))
        for q in ("balken=../x&seite=1", f"balken={kennung}&seite=5", "balken=B999&seite=1"):
            self.assertEqual(self.ruf(f"/api/hochladen?{q}", roh=jpeg())[0], 400, q)
        self.assertEqual(self.ruf("/foto/B001/..%2F..%2Feinstellungen.json")[0], 404)

    def test_fotobox_seite_bleibt(self):
        kennung = self.balken()
        b = json.loads((self.ablage / kennung / "balken.json").read_text())
        b["seiten"]["3"] = {"schritt_mm": None, "plan": {"zuschnitt": None, "faktor": 1, "laengs_mm": 300,
                                                         "mitten_mm": [150]}, "fotos": {"0": {"datei": "x.jpg"}}}
        (self.ablage / kennung / "balken.json").write_text(json.dumps(b))
        st, f = self.ruf(f"/api/hochladen?balken={kennung}&seite=3", roh=jpeg())
        self.assertEqual(st, 400)
        self.assertIn("Fotobox", f["fehler"])


SCHLUESSEL = "k" * 32


class EigeneAnmeldung(unittest.TestCase):
    """--anmeldung (Jan 01.12.2026): Neurolign meldet selbst an, Caddy ohne basicauth. X-Nutzer zählt dann nicht."""

    def setUp(self):
        self.ordner = tempfile.TemporaryDirectory()
        d = Path(self.ordner.name)
        (d / ".env").write_text("NEUROLIGN_PASSWORT_HENRI=pw-henri\n", encoding="utf-8")
        self.server = s.server_bauen(d / "aufnahmen", "127.0.0.1", 0, True, Path(sys.executable),
                                     anmeldung=d / "zugang", env=d / ".env")
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.ordner.cleanup()

    def ruf(self, weg, daten=None, keks=None, kopf=None, v=None):
        eigen = v is None
        v = v or http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        k = {"Host": HOST} | ({"Cookie": keks} if keks else {}) | (kopf or {})
        if daten is None:
            v.request("GET", weg, headers=k)
        else:
            v.request("POST", weg, body=json.dumps(daten), headers=k | {"X-Aufnahme": "1", "Origin": f"https://{HOST}"})
        a = v.getresponse()
        inhalt = a.read()
        if eigen:
            v.close()
        return a.status, dict(a.getheaders()), inhalt

    def anmelden(self):
        st, kopf, inhalt = self.ruf("/api/anmelden/passwort", {"name": "Henri", "passwort": "pw-henri"})
        self.assertEqual(st, 200, inhalt)
        self.assertEqual(json.loads(inhalt), {"name": "henri", "passkeys": 0})
        c = kopf["Set-Cookie"]
        for teil in ("__Host-nl=", "HttpOnly", "Secure", "SameSite=Lax", "Path=/"):
            self.assertIn(teil, c)
        return c.split(";")[0]

    def test_ohne_sitzung_umleiten_oder_401(self):
        st, kopf, _ = self.ruf("/labeln?balken=B501")
        self.assertEqual((st, kopf["Location"]), (303, "/anmelden?weiter=%2Flabeln%3Fbalken%3DB501"))
        self.assertEqual(self.ruf("/")[1]["Location"], "/anmelden")
        st, _, inhalt = self.ruf("/api/stand")
        self.assertEqual((st, json.loads(inhalt)["anmelden"]), (401, True))
        self.assertEqual(self.ruf("/stil.css")[0], 401)
        for weg in ("/anmelden", "/anmelden.js", "/anmelden.css", "/sitzung.js", "/familjen-grotesk.woff2"):
            self.assertEqual(self.ruf(weg)[0], 200, weg)

    def test_x_nutzer_zaehlt_nicht(self):
        self.assertEqual(self.ruf("/api/stand", kopf={"X-Nutzer": "henri"})[0], 401)
        self.assertEqual(self.ruf("/api/balken", {"laenge_mm": 1}, kopf={"X-Nutzer": "henri"})[0], 401)

    def test_passwort_sitzung_abmelden(self):
        self.assertEqual(self.ruf("/api/anmelden/passwort", {"name": "henri", "passwort": "falsch"})[0], 400)
        keks = self.anmelden()
        st, _, inhalt = self.ruf("/api/stand", keks=keks)
        self.assertEqual((st, json.loads(inhalt)["ich"]), (200, "henri"))
        self.assertEqual(json.loads(self.ruf("/api/konto", keks=keks)[2]), {"name": "henri", "passkeys": []})
        st, kopf, _ = self.ruf("/anmelden?weiter=/galerie", keks=keks)
        self.assertEqual((st, kopf["Location"]), (303, "/galerie"))
        self.assertEqual(self.ruf("/anmelden?weiter=//boese.example", keks=keks)[1]["Location"], "/")
        st, kopf, _ = self.ruf("/anmelden?weiter=/x%0d%0aSet-Cookie:%20boese=1", keks=keks)
        self.assertEqual((kopf["Location"], "boese" in str(kopf)), ("/", False))
        # Abmelden auf einer gehaltenen Verbindung: der Körper darf nicht als nächste Anfrage gelten
        v = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        st, kopf, _ = self.ruf("/api/abmelden", {}, keks=keks, v=v)
        self.assertEqual(st, 200)
        self.assertIn("Max-Age=0", kopf["Set-Cookie"])
        self.assertEqual(self.ruf("/api/stand", keks=keks, v=v)[0], 401)
        v.close()

    def test_fremde_herkunft(self):
        v = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        v.request("POST", "/api/anmelden/passwort", body=json.dumps({"name": "henri", "passwort": "pw-henri"}),
                  headers={"Host": HOST, "X-Aufnahme": "1", "Origin": "https://boese.example"})
        self.assertEqual(v.getresponse().status, 403)
        v.close()

    def test_passkey_optionen(self):
        keks = self.anmelden()
        o = json.loads(self.ruf("/api/konto/passkey-optionen", {}, keks=keks)[2])
        self.assertEqual((o["rp"]["id"], o["user"]["name"]), (HOST, "henri"))
        self.assertEqual(o["authenticatorSelection"]["userVerification"], "required")
        o = json.loads(self.ruf("/api/anmelden/optionen", {})[2])
        self.assertEqual((o["rpId"], o["allowCredentials"]), (HOST, []))
        self.assertEqual(self.ruf("/api/konto/passkey-optionen", {})[0], 401)


class Zwischenspeicher(unittest.TestCase):
    """ETag und 304 (Ladezeiten, Jan 01.12.2026): unveränderte Dateien und Listen gehen nicht noch mal über die Leitung."""

    setUp, tearDown = Servermodus.setUp, Servermodus.tearDown

    def bedingt(self, weg, etag):
        v = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        v.request("GET", weg, headers={"Host": HOST, "X-Nutzer": "jan", "If-None-Match": etag})
        a = v.getresponse()
        inhalt = a.read()
        v.close()
        return a.status, a.getheader("ETag"), inhalt

    def test_datei_und_liste_304(self):
        for weg in ("/labeln.js", "/api/stand"):
            st, etag, inhalt = self.bedingt(weg, '"nichts"')
            self.assertEqual(st, 200)
            self.assertTrue(etag and inhalt)
            st, etag2, inhalt = self.bedingt(weg, etag)
            self.assertEqual((st, etag2, inhalt), (304, etag, b""), weg)
            self.assertEqual(self.bedingt(weg, "W/" + etag)[0], 304)     # Caddy macht den ETag beim Packen schwach

    def test_post_ohne_etag(self):
        v = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        v.request("POST", "/api/balken", body=json.dumps({"laenge_mm": 1200, "breite_mm": 120, "hoehe_mm": 100}),
                  headers={"Host": HOST, "X-Nutzer": "jan", "X-Aufnahme": "1", "Origin": f"https://{HOST}"})
        a = v.getresponse()
        a.read()
        self.assertEqual((a.status, a.getheader("ETag"), a.getheader("Cache-Control")), (200, None, "no-store"))
        v.close()


class Tunnel(unittest.TestCase):
    """Training über neurolign.meldro.de, gerechnet auf dem Mac: Server reicht durch, Mac-Eingang prüft den Schlüssel."""

    def setUp(self):
        self.ordner = tempfile.TemporaryDirectory()
        d = Path(self.ordner.name)
        self.mac = s.server_bauen(d / "mac", "127.0.0.1", 0)
        self.eingang = s.tunnel_eingang_bauen(self.mac.werk, 0, SCHLUESSEL)
        self.server = s.server_bauen(d / "server", "127.0.0.1", 0, True, Path(sys.executable), schluessel=SCHLUESSEL,
                                     mac_port=self.eingang.server_address[1])
        for x in (self.mac, self.eingang, self.server):
            threading.Thread(target=x.serve_forever, daemon=True).start()

    def tearDown(self):
        for x in (self.mac, self.eingang, self.server):
            x.shutdown()
            x.server_close()
        self.ordner.cleanup()

    def ruf(self, port, methode, weg, daten=None, kopf=None):
        v = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        v.request(methode, weg, body=None if daten is None else json.dumps(daten), headers=kopf or {})
        a = v.getresponse()
        inhalt = json.loads(a.read())
        v.close()
        return a.status, inhalt

    def vom_server(self, methode, weg, daten=None, wer="felix"):
        kopf = {"Host": HOST, "X-Nutzer": wer}
        if methode == "POST":
            kopf |= {"X-Aufnahme": "1", "Origin": f"https://{HOST}"}
        return self.ruf(self.server.server_address[1], methode, weg, daten, kopf)

    def test_stand_kommt_vom_mac(self):
        b = self.mac.werk.balken_speichern({"laenge_mm": 1200, "breite_mm": 120, "hoehe_mm": 100})
        st, stand = self.vom_server("GET", "/api/training")
        self.assertEqual(st, 200, stand)
        self.assertEqual([x["id"] for x in stand["balken"]], [b["id"]])
        st, f = self.vom_server("POST", "/api/training", {"saetze": ["altholz"]})
        self.assertEqual(st, 400)
        self.assertIn("gelabelt", f["fehler"])         # Fehler des Macs kommt durch

    def test_ohne_anmeldung_kein_weiterreichen(self):
        self.assertEqual(self.ruf(self.server.server_address[1], "GET", "/api/training", None, {"Host": HOST})[0], 403)

    def test_eingang_nur_mit_schluessel_und_nur_training(self):
        port = self.eingang.server_address[1]
        self.assertEqual(self.ruf(port, "GET", "/api/training")[0], 403)
        self.assertEqual(self.ruf(port, "GET", "/api/training", kopf={t.KOPF: "falsch" * 8})[0], 403)
        self.assertEqual(self.ruf(port, "GET", "/api/training", kopf={t.KOPF: SCHLUESSEL})[0], 200)
        for methode, weg in (("GET", "/api/stand"), ("POST", "/api/loeschen"), ("POST", "/api/ausloesen")):
            self.assertEqual(self.ruf(port, methode, weg, {}, {t.KOPF: SCHLUESSEL})[0], 403, weg)

    def test_mac_aus(self):
        self.eingang.shutdown()
        self.eingang.server_close()
        st, f = self.vom_server("GET", "/api/training")
        self.assertEqual(st, 503)
        self.assertIs(f["mac"], False)
        self.eingang = s.tunnel_eingang_bauen(self.mac.werk, 0, SCHLUESSEL)   # für tearDown
        threading.Thread(target=self.eingang.serve_forever, daemon=True).start()

    def test_modelle_vom_mac_bleiben_sichtbar_ohne_mac(self):
        lauf = self.mac.werk.kette.wurzel / "runs" / "segment" / "nacht-n150"
        (lauf / "weights").mkdir(parents=True)
        (lauf / "weights" / "best.pt").write_bytes(b"x")
        (lauf / "args.yaml").write_text("model: yolo11n-seg.pt\nepochs: 150\n")
        st, m = self.vom_server("GET", "/api/modelle")
        self.assertEqual((st, m["mac"], [e["name"] for e in m["modelle"]]), (200, True, ["nacht-n150"]))
        self.assertIn("vergleich", m["modelle"][0])
        self.assertEqual(self.vom_server("GET", "/api/daten")[1]["balken"], [])     # Daten vom Server selbst
        self.eingang.shutdown()
        self.eingang.server_close()
        st, m = self.vom_server("GET", "/api/modelle")
        self.assertEqual((st, m["mac"], [e["name"] for e in m["modelle"]]), (200, False, ["nacht-n150"]))
        self.assertTrue(m["stand_vom"])
        self.eingang = s.tunnel_eingang_bauen(self.mac.werk, 0, SCHLUESSEL)   # für tearDown
        threading.Thread(target=self.eingang.serve_forever, daemon=True).start()

    def test_abgleich_scheitert_dann_kein_start(self):
        skript = Path(self.ordner.name) / "abgleich.sh"
        skript.write_text("echo 'ssh: keine Verbindung' >&2; exit 255\n")
        self.mac.werk.abgleich = skript
        st, f = self.vom_server("POST", "/api/training", {"saetze": ["altholz"]})
        self.assertEqual(st, 400)
        self.assertIn("keine Verbindung", f["fehler"])
        self.assertIsNone(self.mac.werk.kette.lauf)

    def test_schluessel_aus_env(self):
        with tempfile.TemporaryDirectory() as d:
            env = Path(d) / ".env"
            self.assertIsNone(t.schluessel_aus(env))
            env.write_text(f"ANDERES=1\n{t.SCHLUESSEL_NAME}={SCHLUESSEL}\n")
            self.assertEqual(t.schluessel_aus(env), SCHLUESSEL)
            env.write_text(f"{t.SCHLUESSEL_NAME}=kurz\n")
            self.assertIsNone(t.schluessel_aus(env))
        self.assertEqual(t.weiterreichen("GET", "/api/training", None, None, "jan")[0], 503)


class MacSchlaeft(unittest.TestCase):
    """Schläft der Mac, hält sshd den Tunnel-Port offen und antwortet nie. Nur die erste Anfrage wartet (Jan 01.12.2026:
    Ladezeiten), danach meldet der Server MERKEN_S lang sofort „Mac nicht erreichbar“."""

    def test_nur_einmal_warten(self):
        import socket
        import time
        horch = socket.socket()
        horch.bind(("127.0.0.1", 0))
        horch.listen(8)                              # nimmt an, antwortet nie
        port = horch.getsockname()[1]
        alt = t.LESEN_S, t.PROBE_S
        t.LESEN_S, t.PROBE_S = 0.5, 0.2
        try:
            beginn = time.monotonic()
            self.assertEqual(t.weiterreichen("GET", "/api/modelle", None, "s" * 24, "jan", port)[0], 503)
            self.assertGreaterEqual(time.monotonic() - beginn, 0.4)
            beginn = time.monotonic()
            for _ in range(5):
                self.assertEqual(t.weiterreichen("GET", "/api/training", None, "s" * 24, "jan", port)[0], 503)
            self.assertLess(time.monotonic() - beginn, 0.1)
            self.assertTrue(t.mac_weg(port))
            self.assertFalse(t.mac_weg(port, uhr=lambda: time.monotonic() + t.MERKEN_S + 1))
            # Mac wacht auf: die Probe im Hintergrund merkt es, ohne dass eine Seite wartet
            horch.close()
            mac = s.server_bauen(Path(tempfile.mkdtemp()), "127.0.0.1", 0)
            eingang = s.tunnel_eingang_bauen(mac.werk, port, "s" * 24)
            threading.Thread(target=eingang.serve_forever, daemon=True).start()
            for _ in range(60):
                if not t.mac_weg(port):
                    break
                time.sleep(0.05)
            self.assertFalse(t.mac_weg(port))
            self.assertEqual(t.weiterreichen("GET", "/api/training", None, "s" * 24, "jan", port)[0], 200)
            eingang.shutdown()
            eingang.server_close()
            mac.server_close()
        finally:
            t.LESEN_S, t.PROBE_S = alt
            t._merken(port, False)
            horch.close()


class MacModusUnveraendert(unittest.TestCase):
    def test_hochgeladene_seite_stoert_die_fotobox_nicht(self):
        with tempfile.TemporaryDirectory() as d:
            w = s.Werk(Path(d))
            b = w.balken_speichern({"laenge_mm": 1200, "breite_mm": 120, "hoehe_mm": 100})
            w.hochladen(b["id"], "1", jpeg(), "henri")
            st = w.stand()
            seite = st["balken"][0]["seiten"]["1"]
            self.assertIsNone(seite["plan"])
            self.assertEqual(len(seite["fotos"]), 1)
            self.assertIsNotNone(st["balken"][0]["seiten"]["2"]["plan"])
            with self.assertRaises(ValueError):
                w.foto_ablegen(b["id"], "1", 0, jpeg())

    def test_mac_misst_foto_ein(self):
        with tempfile.TemporaryDirectory() as d:
            w = s.Werk(Path(d))
            b = w.balken_speichern({"laenge_mm": 1200, "breite_mm": 120, "hoehe_mm": 100})
            w.hochladen(b["id"], "1", jpeg(), "felix")
            name = w.kette.bilder()[0]["name"]
            self.assertEqual(w.kette.foto_massstab({"name": name, "mm_je_px": 0.5})["vorher"], None)
            self.assertEqual(w.kette.foto_massstab({"name": name, "mm_je_px": 0.4})["vorher"], 0.5)
            self.assertEqual(w.kette.bilder()[0]["mm_je_px"], 0.4)
            self.assertEqual(w.kette.einmessungen(b["id"])[name]["von"], "mac")

    def test_mac_loescht_hochgeladene_fotos_und_holt_sie_zurueck(self):
        with tempfile.TemporaryDirectory() as d:
            w = s.Werk(Path(d))
            b = w.balken_speichern({"laenge_mm": 1200, "breite_mm": 120, "hoehe_mm": 100})
            w.hochladen(b["id"], "1", jpeg(), "felix")
            w.hochladen(b["id"], "1", jpeg((5, 5, 5)), "felix")
            w.loeschen({"balken": b["id"], "seite": "1", "nr": 0})
            self.assertEqual(list(w.lesen(b["id"])["seiten"]["1"]["fotos"]), ["1"])
            self.assertEqual(w.lesen(b["id"])["seiten"]["1"]["geloescht"]["0"]["von"], "mac")
            w.zurueckholen({"balken": b["id"], "seite": "1", "nr": 0})
            self.assertEqual(sorted(w.lesen(b["id"])["seiten"]["1"]["fotos"]), ["0", "1"])
            with self.assertRaises(ValueError):
                w.zurueckholen({"balken": b["id"], "seite": "1", "nr": 0})


if __name__ == "__main__":
    unittest.main()
