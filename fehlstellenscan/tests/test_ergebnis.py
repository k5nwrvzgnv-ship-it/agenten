"""Tests für das Ergebnis als Bild (aufnahme/ergebnis.py) und den Weg dazu in aufnahme/versuche.py."""

import json
import tempfile
import unittest
from pathlib import Path

from aufnahme import ergebnis as e
from aufnahme import versuche as v

NAMEN = ["live_knot", "crack"]
# Foto 200 x 100 aus zwei Kacheln 120 x 100, Überlappung x 80..120
KACHELN = [("F_x00000_y00000", 0, 0, 120, 100), ("F_x00080_y00000", 80, 0, 120, 100)]


def zeile(k, punkte_px, b=120, h=100, c=None):
    werte = [f"{x / b:.6f} {y / h:.6f}" for x, y in punkte_px]
    return f"{k} " + " ".join(werte) + (f" {c}" if c is not None else "")


def kasten(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


class Markierung(unittest.TestCase):
    def test_objekt_ueber_zwei_kacheln_wird_eins(self):
        # Ast 60..160 x 20..60 im Foto: links bis zum Kachelrand 120 abgeschnitten, rechts ab 80
        texte = {"F_x00000_y00000": zeile(0, kasten(60, 20, 119, 60)),
                 "F_x00080_y00000": zeile(0, kasten(0, 20, 80, 60))}
        aus = e.markierung(KACHELN, texte, NAMEN, 200, 100)
        self.assertEqual(len(aus), 1)
        self.assertEqual(aus[0]["k"], "live_knot")
        xs = [x for x, _ in aus[0]["p"]]
        self.assertAlmostEqual(min(xs), 0.30, places=2)
        self.assertAlmostEqual(max(xs), 0.80, places=2)

    def test_klassen_bleiben_getrennt_und_kleinstes_faellt_weg(self):
        texte = {"F_x00000_y00000": zeile(0, kasten(10, 10, 30, 30)) + "\n" + zeile(1, kasten(10, 10, 30, 30))
                 + "\n" + zeile(1, kasten(50, 50, 51, 51))}
        aus = e.markierung(KACHELN, texte, NAMEN, 200, 100)
        self.assertEqual(sorted(o["k"] for o in aus), ["crack", "live_knot"])


class Vorhersage(unittest.TestCase):
    def test_doppelt_aus_ueberlappung_faellt_weg_konfidenz_bleibt(self):
        # links am Kachelrand abgeschnitten (kleiner), rechts ganz: das größere bleibt
        texte = {"F_x00000_y00000": zeile(1, kasten(85, 10, 119, 30), c=0.4),
                 "F_x00080_y00000": zeile(1, kasten(4, 10, 36, 42), c=0.7) + "\n" + zeile(0, kasten(60, 60, 90, 90), c=0.2)}
        aus = e.vorhersage(KACHELN, texte, NAMEN, 200, 100)
        self.assertEqual([(o["k"], o["c"]) for o in aus], [("crack", 0.7), ("live_knot", 0.2)])
        xs = [x for x, _ in aus[0]["p"]]
        self.assertAlmostEqual(min(xs), 0.42, places=2)            # Kachel x 80 + 4 px -> 84 / 200

    def test_leere_kachel(self):
        self.assertEqual(e.vorhersage(KACHELN, {}, NAMEN, 200, 100), [])


class LaufBauen(unittest.TestCase):
    def ablage(self, t: Path) -> Path:
        lauf = t / "nacht-n150"
        (lauf / "haerte" / "markierung").mkdir(parents=True)
        (lauf / "haerte" / "vorhersage" / "labels").mkdir(parents=True)
        (lauf / "data.yaml").write_text("names:\n  0: live_knot\n  1: crack\n", encoding="utf-8")
        stems = {"B023_S1_001_x00000_y00000": [120, 100], "B023_S1_001_x00080_y00000": [120, 100],
                 "B099_S1_001_x00000_y00000": [120, 100]}
        (lauf / "haerte" / "groessen.json").write_text(json.dumps(stems), encoding="utf-8")
        (lauf / "haerte" / "markierung" / "B023_S1_001_x00000_y00000.txt").write_text(zeile(1, kasten(5, 5, 50, 9)))
        (lauf / "haerte" / "vorhersage" / "labels" / "B023_S1_001_x00000_y00000.txt").write_text(
            zeile(1, kasten(5, 5, 50, 10), c=0.33))
        return lauf

    def test_foto_mit_passender_groesse_und_ohne(self):
        with tempfile.TemporaryDirectory() as t:
            lauf = self.ablage(Path(t))
            d = e.lauf_bauen(lauf, lambda foto: (200, 100) if foto == "B023_S1_001" else (50, 50))
            self.assertEqual(list(d), ["haerte"])
            self.assertEqual(list(d["haerte"]), ["B023_S1_001"])      # B099 passt nicht zu den Kacheln
            f = d["haerte"]["B023_S1_001"]
            self.assertEqual((f["w"], f["h"], len(f["markiert"]), f["modell"][0]["c"]), (200, 100, 1, 0.33))

    def test_versuche_liefert_umrisse_nur_nach_muster(self):
        with tempfile.TemporaryDirectory() as t:
            lauf = self.ablage(Path(t))
            (lauf / e.DATEI).write_text('{"haerte":{}}', encoding="utf-8")
            self.assertEqual(v.umrisse("nacht-n150", Path(t)), b'{"haerte":{}}')
            self.assertEqual(v.zusammenfassung(Path(t))["umrisse"], ["nacht-n150"])
            for falsch in ("../nacht-n150", "kreuz-alle", "Nacht"):
                with self.assertRaises(ValueError):
                    v.umrisse(falsch, Path(t))


if __name__ == "__main__":
    unittest.main()
