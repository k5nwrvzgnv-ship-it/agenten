"""Lernen im Browser: Themenwahl, Grundlage Schritt für Schritt, Fragen an die Lernhilfe, gesperrte Karten."""

import json
import re
import unittest
from datetime import datetime
from pathlib import Path

import app
import gespraeche
import grundlagen
import lernraum

from tests.hilfe import KOEDER, Aufbau

BILD = "data/lernen/holzschutz/bilder/pilz-1-frage.jpg"


def text(thema: str, **mehr) -> dict:
    return {"thema": thema, "kurz": thema.capitalize(), "teaser": f"Warum <{thema}>?", "minuten": 5, "vorher": [],
            "blatt": "data/lernen/holzschutz/blaetter/Blatt.pdf",
            "fall": {"text": "4 % Masse fehlen.", "frage": "Wie viel Last?", "antworten": ["rund 4 %", "rund 10 %", "15 bis 28 %"],
                     "richtig": 2, "quellen": ["Skript S. 1"]},
            "aufloesung": {"text": "Der Verbund löst sich.", "quellen": ["Skript S. 1", "Skript S. 2"], "bild": BILD},
            "wozu": {"text": "Danach fragt die Prüfung.", "quellen": ["Skript S. 3"]},
            "prinzip": {"text": "Cellulose hält.\nLignin steift aus.", "quellen": ["Skript S. 2"]},
            "begriffe": [{"begriff": f"Begriff {i}", "text": "meist an Nadelholz.", "quellen": ["Skript S. 1"]} for i in range(4)],
            "fragen": [{"frage": "Welche Seite?", "antwort": "Die linke.", "quellen": ["Skript S. 1"]}], **mehr}


class LernAufbau(Aufbau):
    def setUp(self):
        super().setUp()
        (self.modul / "blaetter").mkdir()
        (self.modul / "blaetter" / "Blatt.pdf").write_bytes(b"%PDF-BLATT")
        self.texte(text("pilze"), text("faeule"))
        self.lernen = self.uni / "data" / "lernen"

    def texte(self, *texte):
        (self.modul / "grundlagen.json").write_text(json.dumps({"grundlagen": list(texte)}), encoding="utf-8")

    def hilfe_an(self):
        (self.lernen / "woche.json").write_text(json.dumps({"freie_antworten": True}), encoding="utf-8")

    def tippen(self, schritt: str, wahl: str, thema="pilze", htmx=True, **felder):
        kopf = {"HX-Request": "true"} if htmx else {}
        antwort, inhalt = self.senden_an(f"/modul/holzschutz/grundlage/{thema}", schritt=schritt, wahl=wahl, kopf=kopf, **felder)
        return antwort, inhalt.decode("utf-8")

    def stand(self) -> dict:
        return grundlagen.Grundlagen(self.modul).stand


class Themenwahl(LernAufbau):
    def test_seite(self):
        html = self.text("/lernen")
        self.assertIn("Womit fängst du an?", html)
        self.assertIn("Warum &lt;pilze&gt;?", html)  # aus der Datei, also escapt
        self.assertLess(html.index("/grundlage/pilze"), html.index("/grundlage/faeule"))  # Score 5 vor 3
        self.assertIn("0 von 2 Grundlagen sitzen. Karten jetzt dran: 0.", html)
        self.assertIn('href="/lernen" aria-current="page"', html)

    def test_ohne_grundlagen(self):
        (self.modul / "grundlagen.json").unlink()
        self.assertIn("Es gibt noch keine Grundlagen.", self.text("/lernen"))
        self.assertEqual(self.holen("/modul/holzschutz/grundlage/pilze")[0].status, 404)


class Ablauf(LernAufbau):
    def test_von_vorn_bis_sitzt(self):
        html = self.text("/modul/holzschutz/grundlage/pilze")
        self.assertIn("Wie viel Last?", html)
        self.assertNotIn("Richtig ist", html)
        self.assertNotIn("Frag nach", html)  # Lernhilfe ist aus
        antwort, html = self.tippen("fall", "rund 4 %")
        self.assertEqual(antwort.status, 200)
        self.assertNotIn("<html", html)  # nur die Schritte
        for teil in ("Richtig ist: 15 bis 28 %", "Dein Tipp war „rund 4 %“.", "Danach fragt die Prüfung.",
                     "/modul/holzschutz/grundlage/pilze/bild/aufloesung", "Skript S. 1; Skript S. 2; Skript S. 3"):
            self.assertIn(teil, html)
        self.assertEqual((self.stand()["pilze"]["tipp"], self.stand()["pilze"]["tipp_richtig"]), ("rund 4 %", False))
        self.tippen("aufloesung", "weiter")
        _, html = self.tippen("prinzip", "weiter")
        self.assertEqual(html.count("<dt>"), 4)  # alle Begriffe auf einmal
        _, html = self.tippen("begriffe-0", "weiter")
        self.assertIn("Erklär es selbst", html)
        self.assertNotIn("Abschicken", html)
        _, html = self.tippen("frage-0", "weiter")
        self.assertIn("Sitzt die Grundlage?", html)
        _, html = self.tippen("antwort-0", "ja")
        for teil in ("Karten zu diesem Thema sind jetzt frei.", "Karten üben (1)", "/grundlage/pilze/blatt", "Weiter mit", "/grundlage/faeule"):
            self.assertIn(teil, html)
        self.assertEqual(self.stand()["pilze"]["status"], "sitzt")

    def test_doppelklick_und_altes_fenster(self):
        self.tippen("fall", "15 bis 28 %")
        _, html = self.tippen("fall", "rund 4 %")  # noch einmal vom alten Stand
        self.assertIn("Das war auch dein Tipp.", html)
        antwort, html = self.tippen("aufloesung", "weiter", token="alt")
        self.assertIn("nicht mehr aktuell", html)
        self.assertEqual(self.tippen("aufloesung", "löschen")[0].status, 400)
        self.assertEqual(self.tippen("aufloesung", "weiter", kopf_falsch=1)[0].status, 200)

    def test_fremde_seite(self):
        antwort, _ = self.senden_an("/modul/holzschutz/grundlage/pilze", schritt="fall", wahl="kenne", kopf={"Origin": "https://boese.de"})
        self.assertEqual(antwort.status, 403)
        self.assertEqual(self.stand(), {})

    def test_ohne_javascript(self):
        antwort, _ = self.tippen("fall", "rund 4 %", htmx=False)
        self.assertEqual((antwort.status, antwort.getheader("location")), (303, "/modul/holzschutz/grundlage/pilze#aktuell"))

    def test_kenne_ich_noch_nicht_und_von_vorn(self):
        _, html = self.tippen("fall", "kenne")
        self.assertIn("Karten üben", html)
        self.assertEqual(self.stand()["pilze"]["status"], "bekannt")
        _, html = self.tippen("fertig", "neu")
        self.assertNotIn("Richtig ist", html)
        for schritt, wahl in (("fall", "rund 10 %"), ("aufloesung", "weiter"), ("prinzip", "weiter"), ("begriffe-0", "weiter"), ("frage-0", "weiter")):
            self.tippen(schritt, wahl)
        _, html = self.tippen("antwort-0", "nein")
        self.assertIn("erklärt es ausführlicher", html)
        self.assertEqual(self.stand()["pilze"]["status"], "offen")

    def test_in_telegram_fertig_zeigt_alles(self):
        grundlagen.Grundlagen(self.modul).abschliessen("pilze", "sitzt", app._jetzt())
        html = self.text("/modul/holzschutz/grundlage/pilze")
        for teil in ("Richtig ist: 15 bis 28 %", "Das Prinzip", "Musterantwort", "jetzt frei"):
            self.assertIn(teil, html)

    def test_bild_und_blatt(self):
        self.assertEqual(self.holen("/modul/holzschutz/grundlage/pilze/bild/aufloesung")[1], b"JPG-FRAGE")
        for falsch in ("prinzip", "wozu", "..%2f..%2f.env"):
            self.assertEqual(self.holen(f"/modul/holzschutz/grundlage/pilze/bild/{falsch}")[0].status, 404, falsch)
        antwort, inhalt = self.holen("/modul/holzschutz/grundlage/pilze/blatt")
        self.assertEqual((antwort.getheader("content-type"), inhalt), ("application/pdf", b"%PDF-BLATT"))
        self.texte(text("pilze", blatt="data/mails/1.json"))
        self.assertEqual(self.holen("/modul/holzschutz/grundlage/pilze/blatt")[0].status, 404)

    def test_keine_fremden_quellen_und_kein_inline(self):
        self.hilfe_an()
        for pfad in ("/lernen", "/modul/holzschutz/grundlage/pilze"):
            html = self.text(pfad)
            self.assertNotRegex(html, r'(src|href)="https?:')
            self.assertNotRegex(html, r"style=|onclick=|hx-on|<script>")
            self.assertLessEqual(html.count("<script"), 1)


class Lernhilfe(LernAufbau):
    def setUp(self):
        super().setUp()
        self.hilfe_an()

    def fragen(self, text="Was heißt aussteifen?", schritt="fall", thema="pilze"):
        antwort, inhalt = self.senden_an(f"/modul/holzschutz/grundlage/{thema}/frage", schritt=schritt, text=text, kopf={"HX-Request": "true"})
        return antwort, inhalt.decode("utf-8")

    def antwort_da(self, **felder) -> str:
        e = gespraeche.lesen(self.lernen, "holzschutz", "pilze")[-1]
        gespraeche.ergaenzen(self.lernen, "holzschutz", "pilze", e["id"], **{"stand": "fertig", "antwort": "Es knickt nicht <aus>.", "aktion": "keine", **felder})
        return e["id"]

    def test_frage_und_antwort(self):
        antwort, html = self.fragen()
        self.assertEqual(antwort.status, 200)
        self.assertIn("Antwort kommt gleich.", html)
        kennung = re.search(r"/frage/([\w-]+)", html).group(1)
        adresse = f"/modul/holzschutz/grundlage/pilze/frage/{kennung}"
        self.assertEqual(self.holen(adresse)[0].status, 204)
        self.assertEqual(len(gespraeche.wartende(self.lernen)), 1)
        self.antwort_da(quellen=["Skript S. 1"])
        antwort, inhalt = self.holen(adresse)
        self.assertEqual((antwort.status, antwort.getheader("hx-refresh")), (200, None))
        self.assertIn("Es knickt nicht &lt;aus&gt;.", inhalt.decode())
        self.assertIn("Quelle: Skript S. 1", self.text("/modul/holzschutz/grundlage/pilze"))
        for falsch in ("x", "20260101-000000-abcdef", "..%2f..%2fmails"):
            self.assertEqual(self.holen(f"/modul/holzschutz/grundlage/pilze/frage/{falsch}")[0].status, 404)

    def test_antwort_bewegt_die_seite(self):
        self.tippen("fall", "rund 4 %")
        for aktion, kopf, wert in (("weiter", "hx-refresh", "true"), ("anderes_thema", "hx-redirect", "/lernen"), ("sitzt", "hx-refresh", "true")):
            self.fragen(schritt="aufloesung")
            kennung = self.antwort_da(aktion=aktion)
            self.assertEqual(self.holen(f"/modul/holzschutz/grundlage/pilze/frage/{kennung}")[0].getheader(kopf), wert)
            wo = lernraum.stand_lesen(self.daten, "holzschutz")["pilze"]["schritt"]
            self.assertEqual(wo, "fertig" if aktion == "sitzt" else "prinzip")

    def test_eigene_erklaerung(self):
        for schritt, wahl in (("fall", "rund 10 %"), ("aufloesung", "weiter"), ("prinzip", "weiter"), ("begriffe-0", "weiter")):
            self.tippen(schritt, wahl)
        _, html = self.tippen("frage-0", "erklaert", text="Links, weil Cellulose fehlt")
        self.assertIn("Links, weil Cellulose fehlt", html)
        self.assertIn("Musterantwort zeigen", html)  # er bleibt beim Schritt und wartet auf die Antwort
        self.assertEqual(gespraeche.lesen(self.lernen, "holzschutz", "pilze")[0]["schritt"], "frage-0")
        _, html = self.tippen("frage-0", "erklaert", text="  ")
        self.assertIn("Sitzt die Grundlage?", html)  # leer: weiter zur Musterantwort

    def test_grenzen(self):
        for _ in range(lernraum.MAX_WARTEND):
            self.fragen()
        self.assertEqual(self.fragen()[0].status, 429)
        self.assertEqual(self.fragen(schritt="gibtsnicht")[0].status, 400)
        (self.lernen / "woche.json").write_text("{}")
        self.assertEqual(self.fragen()[0].status, 400)


class GesperrteKarten(LernAufbau):
    def test_karten_erst_nach_der_grundlage(self):
        html = self.text("/modul/holzschutz/ueben")
        self.assertIn("deren Grundlage sitzt", html)
        self.assertNotIn("Antwort zeigen", html)
        grundlagen.Grundlagen(self.modul).abschliessen("faeule", "sitzt", app._jetzt())
        self.assertIn("Was ist Braunfäule?", self.text("/modul/holzschutz/ueben"))


class Logik(unittest.TestCase):
    def test_vorschlaege_abwechselnd(self):
        je = {"a": {"offen": [1, 2, 3]}, "b": {"offen": [4]}}
        self.assertEqual(lernraum.vorschlaege(je), [("a", 1), ("b", 4), ("a", 2)])
        self.assertEqual(lernraum.vorschlaege({"a": {"offen": []}}), [])

    def test_schritte_der_seite(self):
        g = text("pilze")
        self.assertEqual(lernraum.seiten_schritte(g), ["fall", "aufloesung", "prinzip", "begriffe-0", "frage-0", "antwort-0", "fertig"])
        self.assertEqual(lernraum.naechster(g, "fertig"), "fertig")
        zeilen = lernraum.ansicht(g, {"schritt": "begriffe-0"}, [{"schritt": "begriffe-1", "id": "x"}])
        self.assertEqual(zeilen[-1]["gespraech"][0]["id"], "x")  # in Telegram beim zweiten Teil gefragt
        self.assertEqual(lernraum.ansicht(g, {"schritt": "alt"}, [])[-1]["name"], "fall")

    def test_zahl_und_einheit_bleiben_zusammen(self):
        self.assertEqual(lernraum.lesbar("8 x 12 cm, 4 % in 60 Jahren"), "8 x 12 cm, 4 % in 60 Jahren")

    def test_stand(self):
        import tempfile
        with tempfile.TemporaryDirectory() as t:
            jetzt = datetime(2026, 12, 29, 10, 0)
            lernraum.stand_setzen(Path(t), "m", "pilze", jetzt, tipp="a")
            lernraum.stand_setzen(Path(t), "m", "faeule", jetzt, schritt="prinzip")
            self.assertEqual({k: v["schritt"] for k, v in lernraum.stand_lesen(Path(t), "m").items()}, {"pilze": "fall", "faeule": "prinzip"})
        self.assertNotIn(KOEDER, "")


if __name__ == "__main__":
    unittest.main()
