import unittest
from datetime import date

import regeln
from regeln import Schicht, pruefe


def s(nr, tag, von, bis, pause=0, **mehr):
    return Schicht(nr, date(2027, 2, tag), von * 60, bis * 60, pause, **mehr)


def arten(funde):
    return {(f["regel"], f["schwere"]) for f in funde}


class Regeln(unittest.TestCase):
    def test_ohne_befund(self):
        self.assertEqual(pruefe(s(1, 2, 9, 15), [s(2, 1, 9, 15)]), [])

    def test_ueberschneidung_auch_ueber_mitternacht(self):
        self.assertEqual(arten(pruefe(s(1, 2, 0, 2), [s(2, 1, 18, 25)])), {("doppelt", "sperre")})
        self.assertNotIn(("doppelt", "sperre"), arten(pruefe(s(1, 2, 15, 18), [s(2, 2, 9, 15)])))

    def test_ruhezeit_cafe(self):
        spaet = s(2, 1, 15, 23)
        self.assertEqual(arten(pruefe(s(1, 2, 8, 12), [spaet])), {("ruhe", "sperre")})  # 9 h
        self.assertEqual(arten(pruefe(s(1, 2, 9, 12), [spaet])), {("ruhe", "warnung")})  # 10 h, § 5 Abs. 2
        self.assertEqual(pruefe(s(1, 2, 10, 12), [spaet]), [])  # 11 h

    def test_ruhezeit_mit_der_halle_nicht_kuerzbar(self):
        halle = s(2, 1, 16, 23, 30, gaststaette=False)
        self.assertEqual(arten(pruefe(s(1, 2, 9, 12), [halle])), {("ruhe", "sperre")})

    def test_ruhezeit_nach_hinten(self):
        self.assertEqual(arten(pruefe(s(1, 1, 18, 25, 30), [s(2, 2, 9, 12)])), {("ruhe", "sperre")})

    def test_geteilter_dienst_braucht_keine_ruhezeit_dazwischen(self):
        self.assertEqual(pruefe(s(1, 1, 17, 21), [s(2, 1, 9, 13)]), [])

    def test_zeitumstellung(self):
        # Nacht auf den 28.3.2027 hat eine Stunde weniger: 23 bis 10 Uhr sind nur 10 Stunden
        abend, frueh = Schicht(1, date(2027, 3, 27), 1080, 1380), Schicht(2, date(2027, 3, 28), 600, 840)
        self.assertEqual(arten(pruefe(frueh, [abend])), {("ruhe", "warnung")})

    def test_zehn_stunden_am_tag(self):
        self.assertEqual(pruefe(s(1, 1, 15, 19), [s(2, 1, 8, 14)]), [])  # genau 10
        self.assertIn(("tag", "sperre"), arten(pruefe(s(1, 1, 15, 20), [s(2, 1, 8, 14)])))

    def test_pause(self):
        self.assertEqual([regeln.pflichtpause(m) for m in (360, 361, 570, 571)], [0, 30, 30, 45])
        self.assertIn(("pause", "warnung"), arten(pruefe(s(1, 1, 9, 16), [])))
        self.assertEqual(pruefe(s(1, 1, 9, 16, 30), []), [])

    def test_unter_18(self):
        ab = date(2027, 9, 1)
        self.assertEqual(pruefe(s(1, 1, 16, 22), [], None, ab), [])
        self.assertIn(("jugend", "sperre"), arten(pruefe(s(1, 1, 17, 23), [], None, ab)))
        self.assertIn(("jugend", "sperre"), arten(pruefe(s(1, 1, 16, 21, gaststaette=False), [], None, ab)))
        self.assertIn(("ruhe", "sperre"), arten(pruefe(s(1, 2, 9, 12), [s(2, 1, 18, 22)], None, ab)))  # 11 h statt 12
        self.assertEqual(pruefe(s(1, 1, 17, 23), [], None, date(2027, 2, 1)), [])  # wird an dem Tag 18

    def test_minijob_ueber_beide_betriebe(self):
        mini = [s(n, n, 9, 15, lohn_minijob=1460, gaststaette=n % 4 == 0) for n in range(2, 15, 2)]  # 7 x 87,60 = 613,20
        self.assertEqual(pruefe(s(1, 16, 9, 10, lohn_minijob=1460), mini), [])  # 627,80
        self.assertEqual(arten(pruefe(s(1, 16, 9, 11, lohn_minijob=1460), mini)), {("minijob", "warnung")})  # 642,40

    def test_grenze_folgt_aus_dem_mindestlohn(self):
        """§ 8 Abs. 1a SGB IV: Mindestlohn mal 130 durch 3, auf volle Euro aufgerundet."""
        for jahr, w in regeln.WERTE.items():
            self.assertEqual(-(-w["mindestlohn"] * 130 // 300), w["minijob"], jahr)

    def test_verfuegbarkeit_warnt_nur(self):
        self.assertEqual(arten(pruefe(s(1, 1, 9, 15), [], (None, None))), {("verfuegbar", "warnung")})
        self.assertEqual(arten(pruefe(s(1, 1, 9, 15), [], (600, 1440))), {("verfuegbar", "warnung")})
        self.assertEqual(pruefe(s(1, 1, 18, 25, 30), [], (840, 1440)), [])  # bis 24 Uhr heißt offenes Ende

    def test_ankuendigung(self):
        self.assertTrue(regeln.kurzfristig(date(2027, 2, 5), date(2027, 2, 1)))
        self.assertFalse(regeln.kurzfristig(date(2027, 2, 6), date(2027, 2, 1)))

    def test_siebter_tag_am_stueck(self):
        reihe = [s(n, n, 9, 12) for n in (1, 2, 3, 5, 6)]
        self.assertEqual(pruefe(s(9, 4, 9, 12), reihe), [])
        self.assertEqual(arten(pruefe(s(9, 4, 9, 12), [*reihe, s(7, 7, 9, 12)])), {("reihe", "warnung")})

    def test_kosten(self):
        self.assertEqual(regeln.kosten_cent(360, 1460, "minijob", date(2027, 2, 1)), 11882)
        self.assertEqual(regeln.kosten_cent(60, 2000, "sv", date(2027, 2, 1), 0), 2000)


if __name__ == "__main__":
    unittest.main()
