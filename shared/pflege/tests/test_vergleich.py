import unittest

from pflege import vergleich


def e(i, status, vorgaenger=None):
    return {"id": i, "status": status, "vorgaenger": vorgaenger}


class VergleichTest(unittest.TestCase):
    def test_eine_kette_zaehlt_einmal(self):
        entwuerfe = [e("a", "freigegeben"), e("b", "aendern"), e("c", "aendern", "b"), e("d", "freigegeben", "c"),
                     e("e", "abgelehnt"), e("f", "abgelaufen")]
        self.assertEqual(vergleich.korrekturfrei(entwuerfe), (1, 3))


if __name__ == "__main__":
    unittest.main()
