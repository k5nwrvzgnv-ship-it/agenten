"""Tests für konstruktion/aenderungen.py: Schlüssel, Grenzen, Anwenden, Versionen, Auswahl der Kollisionspaare.
Ohne build123d."""

import tempfile
import unittest
from pathlib import Path

from konstruktion import aenderungen as ae
from konstruktion.auslegung import Bahn, Balken, Station


class Grundwerte(unittest.TestCase):
    def test_grundwerte_decken_alle_schluessel(self):
        self.assertEqual(set(ae.grundwerte()), set(ae.SCHLUESSEL))

    def test_grundwerte_bestehen_die_pruefung(self):
        # jeder Grundwert einzeln gesetzt ist erlaubt (Grenzen umschließen den Code-Stand)
        for k, v in ae.grundwerte().items():
            self.assertEqual(ae.pruefen({k: v}), [], k)

    def test_ohne_abweichung_wie_im_code(self):
        st = ae.anwenden({})
        self.assertEqual(st.station, Station())
        self.assertEqual(st.balken, Balken())
        self.assertEqual(st.bahn, Bahn())

    def test_henris_bereich(self):
        w = ae.grundwerte()
        self.assertEqual((w["balken.b_max"], w["balken.h_max"], w["balken.laenge_max"], w["balken.masse_max"]),
                         (240.0, 180.0, 2500.0, 70.0))


class Pruefen(unittest.TestCase):
    def test_unbekannter_schluessel(self):
        p = ae.pruefen({"station.innen_y1": 400})
        self.assertEqual(len(p), 1)
        self.assertIn("station.innen_y1", p[0])
        self.assertTrue(ae.pruefen({"boecke.3600": [-1200, 1200]}))  # Rollenböcke gibt es nicht mehr

    def test_leer(self):
        self.assertEqual(ae.pruefen({}), ["keine Werte angegeben"])

    def test_grenzen_und_art(self):
        self.assertTrue(ae.pruefen({"station.z0_welt": 1500}))
        self.assertTrue(ae.pruefen({"station.z0_welt": "800"}))
        self.assertTrue(ae.pruefen({"station.z0_welt": True}))
        self.assertTrue(ae.pruefen({"station.z0_welt": float("nan")}))
        self.assertTrue(ae.pruefen({"bahn.rollen": 4.5}))
        self.assertTrue(ae.pruefen({"bahn.segment": 2400}))  # länger als eine Kantholzstange
        self.assertEqual(ae.pruefen({"station.z0_welt": 850}), [])
        self.assertEqual(ae.pruefen({"bahn.rollen": 5.0}), [])

    def test_listen(self):
        self.assertTrue(ae.pruefen({"bahn.stuetzen": 300}))
        self.assertTrue(ae.pruefen({"bahn.stuetzen": [100, 500, 900, 1300, 1700]}))  # zu viele
        self.assertTrue(ae.pruefen({"bahn.fuss": [-300]}))
        self.assertEqual(ae.pruefen({"bahn.stuetzen": [1700, 300]}), [])

    def test_balkenbereich_min_max(self):
        self.assertTrue(any("b_min" in p for p in ae.pruefen({"balken.b_min": 280})))
        self.assertTrue(any("h_min" in p for p in ae.pruefen({"balken.h_min": 190})))
        self.assertTrue(any("laenge_min" in p for p in ae.pruefen({"balken.laenge_min": 2800})))

    def test_rollenluecke_gegen_kuerzesten_balken(self):
        self.assertTrue(any("Rollenlücke" in p for p in ae.pruefen({"bahn.rollen": 3})))  # 850 > 700
        self.assertTrue(any("Rollenlücke" in p for p in ae.pruefen({"balken.laenge_min": 1200})))
        self.assertTrue(any("Rollenlücke" in p for p in ae.pruefen({"station.joch_x": 450})))  # Joche 900

    def test_langer_balken_braucht_laengere_bahn(self):
        p = ae.pruefen({"balken.laenge_max": 3600})
        self.assertTrue(any("Startlage" in x for x in p))
        self.assertTrue(ae.pruefen({"bahn.segment": 1500}))

    def test_boecke_der_bahn(self):
        self.assertTrue(any("neben einer Bodenrolle" in p for p in ae.pruefen({"bahn.stuetzen": [150, 1700]})))
        self.assertTrue(any("innerhalb" in p for p in ae.pruefen({"bahn.segment": 1600, "bahn.stuetzen": [300, 1590]})))
        self.assertTrue(any("kippt" in p for p in ae.pruefen({"bahn.fuss": [-300, 400]})))
        self.assertEqual(ae.pruefen({"bahn.fuss": [-350, 600]}), [])

    def test_sichtpruefung_wird_angewendet(self):
        # Kamera seitlich zu nah: Bildfeld quer kleiner als 180
        p = ae.pruefen({"station.abstand_anschlag": 220})
        self.assertTrue(p)
        self.assertTrue(all(x.startswith("Sichtprüfung") for x in p))

    def test_basis_zaehlt_mit(self):
        basis = {"balken.laenge_min": 1800}
        self.assertEqual(ae.pruefen({"bahn.rollen": 3}, basis), [])
        self.assertTrue(ae.pruefen({"bahn.rollen": 3}))


class Anwenden(unittest.TestCase):
    def test_werte_landen_im_stand(self):
        st = ae.anwenden({"station.joch_x": 330, "balken.h_max": 160, "bahn.rollen": 5,
                          "bahn.stuetzen": [1700, 300], "bahn.fuss": [-350, 600]})
        self.assertEqual(st.station.joch_x, 330.0)
        self.assertEqual(st.station.z0_welt, Station().z0_welt)
        self.assertEqual(st.balken.h_max, 160.0)
        self.assertEqual(st.bahn.rollen, 5)
        self.assertIsInstance(st.bahn.rollen, int)
        self.assertEqual(st.bahn.stuetzen, (300.0, 1700.0))
        self.assertEqual(st.bahn.fuss, (-350.0, 600.0))
        self.assertEqual(st.bahn.segment, Bahn().segment)

    def test_bereinigt(self):
        self.assertEqual(ae.bereinigt({"station.z0_welt": 850.0, "bahn.stuetzen": [1700.0, 300, 900.5]}),
                         {"station.z0_welt": 850, "bahn.stuetzen": [300, 900.5, 1700]})

    def test_geaendert_und_text(self):
        liste = ae.geaendert({}, {"station.z0_welt": 850, "bahn.stuetzen": [300, 1600]})
        self.assertEqual(liste, [("station.z0_welt", 750.0, 850), ("bahn.stuetzen", [300.0, 1700.0],
                                                                    [300, 1600])])
        text = ae.aenderungen_text(liste)
        self.assertIn("- station.z0_welt: 750 -> 850", text)
        self.assertIn("[300, 1700] -> [300, 1600]", text)
        self.assertEqual(ae.aenderungen_text([]), "- (keine)")

    def test_werte_tabelle(self):
        t = ae.werte_tabelle({"station.z0_welt": 850})
        self.assertIn("- station.z0_welt = 850 (", t)
        self.assertEqual(len(t.splitlines()), len(ae.SCHLUESSEL))


class Versionen(unittest.TestCase):
    def test_index_buchstabe(self):
        self.assertEqual([ae.index_buchstabe(n) for n in (0, 1, 25, 26, 27)], ["A", "B", "Z", "AA", "AB"])

    def test_neue_version_und_zurueck(self):
        d = ae.leer()
        d, b = ae.neue_version(d, {"station.z0_welt": 850.0}, "Henri", "höher", "2026-12-01T18:00:00")
        self.assertEqual(d["versionen"][0]["index"], "B")  # Code-Stand: Henris Bauform
        self.assertEqual((b["index"], b["basis"], b["werte"]), ("C", 0, {"station.z0_welt": 850}))
        d, c = ae.neue_version(d, {"station.joch_x": 400}, "Felix", "", "t")
        self.assertEqual(c["werte"], {"station.z0_welt": 850, "station.joch_x": 400})
        self.assertEqual(ae.aktuell(d)["index"], "D")
        d, v = ae.zurueck(d)
        self.assertEqual(v["index"], "C")
        d, e = ae.neue_version(d, {"station.joch_x": 380}, "Jan", "", "t")
        self.assertEqual((e["index"], e["basis"]), ("E", 1))  # neuer Buchstabe, Basis C
        d, v = ae.zurueck(d)
        self.assertEqual(v["index"], "C")  # zurück auf die Basis, nicht auf D
        d, v = ae.zurueck(d)
        self.assertEqual(v["index"], "B")
        with self.assertRaises(ae.KeineVorige):
            ae.zurueck(d)
        self.assertEqual(len(d["versionen"]), 4)  # Verlauf bleibt

    def test_zurueck_auf_grundwert_entfernt_abweichung(self):
        d, _ = ae.neue_version(ae.leer(), {"station.z0_welt": 850}, "Henri", "", "t")
        d, v = ae.neue_version(d, {"station.z0_welt": 750}, "Henri", "", "t")
        self.assertEqual(v["werte"], {})

    def test_lesen_schreiben(self):
        with tempfile.TemporaryDirectory() as tmp:
            pfad = Path(tmp) / "k" / "aenderungen.json"
            self.assertEqual(ae.lesen(pfad), ae.leer())
            d, _ = ae.neue_version(ae.leer(), {"station.z0_welt": 850}, "Henri", "", "t")
            ae.schreiben(pfad, d)
            self.assertEqual(ae.lesen(pfad), d)
            pfad.write_text("{}")
            with self.assertRaises(ValueError):
                ae.lesen(pfad)


class Kollisionspaare(unittest.TestCase):
    def box(self, x0, x1, y0=0, y1=10, z0=0, z1=10):
        return ((x0, y0, z0), (x1, y1, z1))

    def test_ueberlappen_beruehren_nicht(self):
        self.assertTrue(ae.ueberlappen(self.box(0, 10), self.box(5, 15)))
        self.assertFalse(ae.ueberlappen(self.box(0, 10), self.box(10, 20)))  # berühren
        self.assertFalse(ae.ueberlappen(self.box(0, 10), self.box(5, 15, 20, 30)))

    def test_paare_ohne_gewollte(self):
        boxen = [self.box(0, 10), self.box(5, 15), self.box(8, 12), self.box(100, 110)]
        namen = ["Aluprofil", "LED-Leiste", "Linienlaser 650", "Messrad"]
        self.assertEqual(ae.paare(boxen, namen), [(0, 1), (0, 2), (1, 2)])
        namen[0] = "Laserhalter (3D-Druck)"
        self.assertEqual(ae.paare(boxen, namen), [(0, 1), (1, 2)])

    def test_paare_nur_mit(self):
        boxen = [self.box(0, 10), self.box(5, 15), self.box(8, 12)]
        self.assertEqual(ae.paare(boxen, ["a", "b", "c"], nur_mit={2}), [(0, 2), (1, 2)])

    def test_gewollt_beide_richtungen(self):
        self.assertTrue(ae.gewollt("Federarm Messrad", "Messrad Ø65"))
        self.assertTrue(ae.gewollt("Messrad Ø65", "Federarm Messrad"))
        self.assertFalse(ae.gewollt("Messrad Ø65", "Aluprofil"))

    def test_funde_text(self):
        t = ae.funde_text([("Profil", "LED-Leiste", 10.0), ("Profil", "LED-Leiste", 30.0), ("A", "B", 2.0)],
                          "schneidet")
        self.assertEqual(t, ["Profil schneidet LED-Leiste (2x, bis 30 mm³)", "A schneidet B (2 mm³)"])
        self.assertEqual(ae.kurzname("Aluprofil 40x40 leicht I-Typ Nut 8, Zuschnitt"), "Aluprofil 40x40 leicht I-Typ Nut 8")
        self.assertEqual(ae.kurzname("LED-Leiste: Alu-Profil 16x12"), "LED-Leiste")
        self.assertEqual(ae.kurzname("Rundrohr Alu 40x1,5 eloxiert, Zuschnitt"), "Rundrohr Alu 40x1,5 eloxiert")


if __name__ == "__main__":
    unittest.main()
