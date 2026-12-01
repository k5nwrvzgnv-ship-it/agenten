"""Anmeldung ohne Caddy-Passwort: Passwort (scrypt), Sitzungen, Passkeys (WebAuthn, ES256 und RS256).

Die Proben unten stammen aus echten Schlüsseln (P-256 und RSA 2048), signiert mit der Bibliothek cryptography des
System-Pythons (01.12.2026), damit die eigene Prüfung gegen eine fremde Umsetzung getestet ist."""

import json
import os
import tempfile
import unittest
from pathlib import Path

from aufnahme import anmeldung as a

PROBEN = json.loads(r'''{"rp_id": "neurolign.meldro.de", "herkunft": "https://neurolign.meldro.de", "es256": {"id": "mATmlhgsoafsa0Gq5kSXfJMvEZQ", "h_neu": "m4kHN9oNcEV2LzE7dfqherrx4DPeLai5bRgq9Dzef0A", "h_an": "XeCN5SSPYjjaWtQQUUuQklHTg_YliMkzQ48bGh_s29g", "neu": {"id": "mATmlhgsoafsa0Gq5kSXfJMvEZQ", "clientDataJSON": "eyJ0eXBlIjogIndlYmF1dGhuLmNyZWF0ZSIsICJjaGFsbGVuZ2UiOiAibTRrSE45b05jRVYyTHpFN2RmcWhlcnJ4NERQZUxhaTViUmdxOUR6ZWYwQSIsICJvcmlnaW4iOiAiaHR0cHM6Ly9uZXVyb2xpZ24ubWVsZHJvLmRlIiwgImNyb3NzT3JpZ2luIjogZmFsc2V9", "attestationObject": "o2NmbXRkbm9uZWdhdHRTdG10oGhhdXRoRGF0YViYF0VVcm-ah6Hl0r4SO0tTLVbVu9mtvlBKdkLKJqEPSudFAAAAAAAAAAAAAAAAAAAAAAAAAAAAFJgE5pYYLKGn7GtBquZEl3yTLxGUpQECAyYgASFYIBblkAK1g6yQ1dClhthfNHRR9ngw6MCufzPe7BOllSmOIlggPezbw3tvNTxYm5GHUeNVob3uw9s7wDK7i9nDPRLZczo"}, "an": {"id": "mATmlhgsoafsa0Gq5kSXfJMvEZQ", "clientDataJSON": "eyJ0eXBlIjogIndlYmF1dGhuLmdldCIsICJjaGFsbGVuZ2UiOiAiWGVDTjVTU1BZamphV3RRUVVVdVFrbEhUZ19ZbGlNa3pRNDhiR2hfczI5ZyIsICJvcmlnaW4iOiAiaHR0cHM6Ly9uZXVyb2xpZ24ubWVsZHJvLmRlIn0", "authenticatorData": "F0VVcm-ah6Hl0r4SO0tTLVbVu9mtvlBKdkLKJqEPSucFAAAABw", "signature": "MEUCIBFTx-3x6wsvORzgI5eyoDsYMBSH9JkEcrkcbpHPQ3cAAiEA912crtoSFIOgmeH8HKPX1lLhFOpYm1fqZf9y6inkO8o"}}, "rs256": {"id": "yelOAfAE5-BR0wCxG2wtxJCgqTE", "h_neu": "5ian2uhdVSPT-CisX5r7VTxyXKTpQIHH3y24L5J_hvA", "h_an": "IP9zCFiLniqv7IV09KWeQZLAwxlUuWvXGcd6485D6SY", "neu": {"id": "yelOAfAE5-BR0wCxG2wtxJCgqTE", "clientDataJSON": "eyJ0eXBlIjogIndlYmF1dGhuLmNyZWF0ZSIsICJjaGFsbGVuZ2UiOiAiNWlhbjJ1aGRWU1BULUNpc1g1cjdWVHh5WEtUcFFJSEgzeTI0TDVKX2h2QSIsICJvcmlnaW4iOiAiaHR0cHM6Ly9uZXVyb2xpZ24ubWVsZHJvLmRlIiwgImNyb3NzT3JpZ2luIjogZmFsc2V9", "attestationObject": "o2NmbXRkbm9uZWdhdHRTdG10oGhhdXRoRGF0YVkBWxdFVXJvmoeh5dK-EjtLUy1W1bvZrb5QSnZCyiahD0rnRQAAAAAAAAAAAAAAAAAAAAAAAAAAABTJ6U4B8ATn4FHTALEbbC3EkKCpMaQBAwM5AQAgWQEAje3QnWIuyxoaiLVsFYz-TqEY7PMSLMqwRxi-2AtZOaSUoxIwgHp1SG4w0xdgCwp3Cv3Z8sgA2IAPAVs7ujUX63i1bs7jROnMrfXilNtATme4U2P9_VIKyBLjleythqDWqqm1yU9j9g6-inG9GiKZnJLXwJ8GGku60-zXNfrlxJEsVTLI7LeTTWR7H7eHuB_QTEvFF7cGKc6viTTBlGlLCXoXO035Zbg77tCqfwLRVXH91_Rou-iyAp6NHJfIj65OSCpTYOPZxW8wFi2lweexEe0hfipZ9g9ux6_rUUJTDTeRmiOEQ3wK12o1Ch9I1HvbYy3D0uLFPV2VktGWP0r6OSFDAQAB"}, "an": {"id": "yelOAfAE5-BR0wCxG2wtxJCgqTE", "clientDataJSON": "eyJ0eXBlIjogIndlYmF1dGhuLmdldCIsICJjaGFsbGVuZ2UiOiAiSVA5ekNGaUxuaXF2N0lWMDlLV2VRWkxBd3hsVXVXdlhHY2Q2NDg1RDZTWSIsICJvcmlnaW4iOiAiaHR0cHM6Ly9uZXVyb2xpZ24ubWVsZHJvLmRlIn0", "authenticatorData": "F0VVcm-ah6Hl0r4SO0tTLVbVu9mtvlBKdkLKJqEPSucFAAAABw", "signature": "ig9kR91J0OX653XWdsOp3ZgtUgVqOyeqWLQ_QSf_msApxlaFVQmqWxXNyUDily5yTR7s-vXWlFhgSP0Onb4f2yMDiECVCkS1klBjCMexcvBnjMOv71jxqbNa--vjcN5Vjq1FsmmBpCVxBklWoXE_xoHOG8bKiAZR9dclxspz0Ek9yv_HoG9phhbd4Jw4eD_szwBKct0AUX-dpW8l7tmcYXNrHbuE8WfD-kTd1-dU8CnXo47-HSUhVA9qdr68c0nda9Kt0IiS7yudRTsC7kywha83M5jGoXl_kRMbFb2MYR_ZOo1tus0EueLF2D3K5y41Pp0VNAjRQQnPkqD1_QwO6A"}}}''')
RP, HER = PROBEN["rp_id"], PROBEN["herkunft"]


def kipp(s: str, stelle: int = -3) -> str:
    """base64url-Wert mit einem gekippten Bit."""
    b = bytearray(a.unb64u(s))
    b[stelle] ^= 1
    return a.b64u(bytes(b))


class Uhr:
    def __init__(self):
        self.t = 1_800_000_000.0

    def __call__(self):
        return self.t


class Cbor(unittest.TestCase):
    def test_grundtypen(self):
        self.assertEqual(a.cbor_ganz(bytes([0xa2, 0x01, 0x02, 0x20, 0x43, 1, 2, 3])), {1: 2, -1: b"\x01\x02\x03"})
        self.assertEqual(a.cbor_ganz(bytes([0x82, 0x63]) + b"abc" + bytes([0xf5])), ["abc", True])
        self.assertEqual(a.cbor_ganz(bytes([0x19, 0x01, 0x00])), 256)

    def test_kaputt(self):
        for roh in (b"", bytes([0x5f]), bytes([0x43, 1]), bytes([0x01, 0x02]), bytes([0xa1, 0x80, 0x01]),
                    bytes([0x81] * 20 + [0x01])):
            with self.assertRaises(a.Abgelehnt):
                a.cbor_ganz(roh)


class Signaturen(unittest.TestCase):
    def test_der_streng(self):
        with self.assertRaises(a.Abgelehnt):
            a.der_signatur(bytes([0x30, 0x06, 0x02, 0x01, 0x80, 0x02, 0x01, 0x01]))    # negative Zahl
        with self.assertRaises(a.Abgelehnt):
            a.der_signatur(bytes([0x30, 0x07, 0x02, 0x02, 0x00, 0x01, 0x02, 0x01, 0x01]))  # unnötige Null
        self.assertEqual(a.der_signatur(bytes([0x30, 0x06, 0x02, 0x01, 0x05, 0x02, 0x01, 0x07])), (5, 7))

    def test_punkt_nicht_auf_kurve(self):
        self.assertTrue(a.auf_kurve(a.G))
        self.assertFalse(a.auf_kurve((a.G[0], a.G[1] + 1)))
        self.assertFalse(a.es256_pruefen((a.G[0], a.G[1] + 1), b"x", bytes([0x30, 0x06, 2, 1, 1, 2, 1, 1])))

    def test_r_s_ausserhalb(self):
        n = a.N.to_bytes(32, "big")
        sig = bytes([0x30, 0x26, 0x02, 0x21, 0]) + n + bytes([0x02, 0x01, 0x01])
        self.assertFalse(a.es256_pruefen(a.G, b"x", sig))

    def test_rsa_zu_kurz(self):
        self.assertFalse(a.rs256_pruefen((1 << 1023) + 1, 65537, b"x", bytes(128)))


class WebAuthn(unittest.TestCase):
    def registriert(self, art):
        x = PROBEN[art]
        return a.registrierung_pruefen(x["neu"], a.unb64u(x["h_neu"]), HER, RP)

    def test_registrieren_und_anmelden_beide_verfahren(self):
        for art, alg in (("es256", -7), ("rs256", -257)):
            with self.subTest(art):
                r = self.registriert(art)
                self.assertEqual((r["id"], r["schluessel"]["alg"], r["zaehler"]), (PROBEN[art]["id"], alg, 0))
                x = PROBEN[art]
                self.assertEqual(a.anmeldung_pruefen(x["an"], r["schluessel"], 0, a.unb64u(x["h_an"]), HER, RP), 7)

    def test_falsche_herausforderung_adresse_rp(self):
        x, r = PROBEN["es256"], self.registriert("es256")
        h = a.unb64u(x["h_an"])
        for args in ((os.urandom(32), HER, RP), (h, "https://boese.example", RP), (h, HER, "boese.example")):
            with self.assertRaises(a.Abgelehnt):
                a.anmeldung_pruefen(x["an"], r["schluessel"], 0, *args)
        with self.assertRaises(a.Abgelehnt):          # Registrierung als Anmeldung ausgeben
            a.registrierung_pruefen(x["neu"] | {"clientDataJSON": x["an"]["clientDataJSON"]}, h, HER, RP)

    def test_manipuliert(self):
        for art in ("es256", "rs256"):
            x, r = PROBEN[art], self.registriert(art)
            h = a.unb64u(x["h_an"])
            for feld in ("authenticatorData", "signature", "clientDataJSON"):
                with self.subTest(art=art, feld=feld), self.assertRaises(a.Abgelehnt):
                    a.anmeldung_pruefen(x["an"] | {feld: kipp(x["an"][feld], 10)}, r["schluessel"], 0, h, HER, RP)

    def test_fremder_schluessel(self):
        x, r = PROBEN["es256"], self.registriert("rs256")
        with self.assertRaises(a.Abgelehnt):
            a.anmeldung_pruefen(x["an"], r["schluessel"], 0, a.unb64u(x["h_an"]), HER, RP)

    def test_zaehler_rueckwaerts(self):
        x, r = PROBEN["es256"], self.registriert("es256")
        with self.assertRaises(a.Abgelehnt):
            a.anmeldung_pruefen(x["an"], r["schluessel"], 7, a.unb64u(x["h_an"]), HER, RP)

    def test_ohne_bestaetigung_am_geraet(self):
        """UV fehlt (nur angetippt, kein Face ID / PIN): abgelehnt, auch mit gültiger Signatur wäre es abgelehnt."""
        roh = bytearray(a.unb64u(PROBEN["es256"]["an"]["authenticatorData"]))
        roh[32] &= ~a.UV
        with self.assertRaises(a.Abgelehnt):
            a.auth_daten(bytes(roh), RP)


class ZugangTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ordner = Path(self.tmp.name) / "zugang"
        env = Path(self.tmp.name) / ".env"
        env.write_text("NEUROLIGN_PASSWORT_JAN=geheim-jan\nNEUROLIGN_PASSWORT_HENRI='geheim henri'\n"
                       "NEUROLIGN_PASSWORT_MALLORY=x\nANDERES=1\n", encoding="utf-8")
        self.uhr = Uhr()
        self.z = a.Zugang(self.ordner, RP, HER, env, self.uhr)

    def tearDown(self):
        self.tmp.cleanup()

    def test_konten_aus_env_ohne_klartext(self):
        self.assertEqual(sorted(self.z.konten), ["henri", "jan"])
        roh = (self.ordner / "konten.json").read_text(encoding="utf-8")
        self.assertNotIn("geheim", roh)
        self.assertEqual(os.stat(self.ordner / "konten.json").st_mode & 0o777, 0o600)
        self.assertEqual(os.stat(self.ordner).st_mode & 0o777, 0o700)

    def test_env_ueberschreibt_kein_geaendertes_konto(self):
        alt = self.z.konten["jan"]["pw"]
        z2 = a.Zugang(self.ordner, RP, HER, Path(self.tmp.name) / ".env", self.uhr)
        self.assertEqual(z2.konten["jan"]["pw"], alt)

    def test_passwort(self):
        self.assertEqual(self.z.passwort(" Jan ", "geheim-jan", "1.2.3.4"), "jan")
        self.assertEqual(self.z.passwort("henri", "geheim henri", "1.2.3.4"), "henri")
        for name, pw in (("jan", "falsch"), ("felix", "x"), ("", ""), (None, None)):
            with self.assertRaises(a.Abgelehnt):
                self.z.passwort(name, pw, "1.2.3.4")

    def test_sperre_nach_fehlversuchen(self):
        for _ in range(a.FEHLVERSUCHE):
            with self.assertRaises(a.Abgelehnt):
                self.z.passwort("jan", "falsch", "5.5.5.5")
        with self.assertRaisesRegex(a.Abgelehnt, "Zu viele"):
            self.z.passwort("jan", "geheim-jan", "6.6.6.6")     # Name gesperrt, auch von anderer Adresse
        self.uhr.t += a.FEHL_FENSTER_S + 1
        self.assertEqual(self.z.passwort("jan", "geheim-jan", "6.6.6.6"), "jan")

    def test_sitzung(self):
        t = self.z.sitzung_neu("jan", "passwort")
        self.assertEqual(self.z.wer(t), "jan")
        self.assertIsNone(self.z.wer(t + "x"))
        self.assertIsNone(self.z.wer(None))
        self.assertNotIn(t, (self.ordner / "sitzungen.json").read_text(encoding="utf-8"))
        # neu geladen (Dienst-Neustart): Sitzung gilt weiter
        self.assertEqual(a.Zugang(self.ordner, RP, HER, None, self.uhr).wer(t), "jan")
        self.uhr.t += a.SITZUNG_S - 10
        self.assertEqual(self.z.wer(t), "jan")                  # verlängert
        self.uhr.t += a.SITZUNG_S - 10
        self.assertEqual(self.z.wer(t), "jan")
        self.uhr.t += a.SITZUNG_S + 1
        self.assertIsNone(self.z.wer(t))
        t2 = self.z.sitzung_neu("henri", "passwort")
        self.z.abmelden(t2)
        self.assertIsNone(self.z.wer(t2))

    def mit_herausforderung(self, roh: str, zweck: str, name):
        self.z.offen[roh] = {"zweck": zweck, "name": name, "bis": self.uhr.t + 60}

    def test_passkey_einrichten_anmelden_entfernen(self):
        x = PROBEN["es256"]
        opt = self.z.einrichten_optionen("jan")
        self.assertEqual(opt["rp"]["id"], RP)
        self.assertEqual(opt["user"]["id"], self.z.konten["jan"]["handle"])
        self.mit_herausforderung(x["h_neu"], "neu", "jan")
        liste = self.z.einrichten("jan", x["neu"], "iPhone · Safari")
        self.assertEqual([(p["id"], p["geraet"]) for p in liste], [(x["id"], "iPhone · Safari")])
        with self.assertRaises(a.Abgelehnt):                    # Herausforderung nur einmal
            self.z.einrichten("jan", x["neu"], "iPhone")
        self.mit_herausforderung(x["h_neu"], "neu", "jan")
        with self.assertRaisesRegex(a.Abgelehnt, "schon"):
            self.z.einrichten("jan", x["neu"], "iPhone")
        self.assertEqual(self.z.anmelden_optionen()["rpId"], RP)
        self.mit_herausforderung(x["h_an"], "an", None)
        self.assertEqual(self.z.anmelden(x["an"] | {"userHandle": self.z.konten["jan"]["handle"]}), "jan")
        self.assertEqual(self.z.konten["jan"]["passkeys"][0]["zaehler"], 7)
        self.assertEqual(self.z.passkey_weg("jan", x["id"]), [])
        self.mit_herausforderung(x["h_an"], "an", None)
        with self.assertRaisesRegex(a.Abgelehnt, "kennt"):
            self.z.anmelden(x["an"])
        # Rückgängig statt Nachfragen: das zuletzt entfernte kommt zurück, nur einmal, nur eine Stunde lang
        self.assertEqual([p["id"] for p in self.z.passkey_zurueck("jan")], [x["id"]])
        with self.assertRaises(a.Abgelehnt):
            self.z.passkey_zurueck("jan")
        self.z.passkey_weg("jan", x["id"])
        self.uhr.t += 3601
        with self.assertRaises(a.Abgelehnt):
            self.z.passkey_zurueck("jan")

    def test_herausforderung_fremde_person_und_abgelaufen(self):
        x = PROBEN["es256"]
        self.mit_herausforderung(x["h_neu"], "neu", "henri")
        with self.assertRaises(a.Abgelehnt):
            self.z.einrichten("jan", x["neu"], "Mac")
        self.mit_herausforderung(x["h_neu"], "neu", "jan")
        self.uhr.t += 61
        with self.assertRaisesRegex(a.Abgelehnt, "abgelaufen"):
            self.z.einrichten("jan", x["neu"], "Mac")
        self.mit_herausforderung(x["h_neu"], "an", None)          # falscher Zweck
        with self.assertRaises(a.Abgelehnt):
            self.z.einrichten("jan", x["neu"], "Mac")

    def test_fremdes_userhandle(self):
        x = PROBEN["rs256"]
        self.mit_herausforderung(x["h_neu"], "neu", "jan")
        self.z.einrichten("jan", x["neu"], "Windows")
        self.mit_herausforderung(x["h_an"], "an", None)
        with self.assertRaises(a.Abgelehnt):
            self.z.anmelden(x["an"] | {"userHandle": self.z.konten["henri"]["handle"]})

    def test_viele_offene_anfragen_sperren_niemanden(self):
        for _ in range(500):
            self.z.anmelden_optionen()
        self.assertLessEqual(len(self.z.offen), 200)
        x = PROBEN["es256"]
        self.mit_herausforderung(x["h_neu"], "neu", "jan")      # die neueste bleibt einlösbar
        self.assertEqual(len(self.z.einrichten("jan", x["neu"], "Mac")), 1)

    def test_geraet_name(self):
        ua = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 Version/18.0 Mobile Safari/604.1"
        self.assertEqual(a.geraet_name(ua), "iPhone · Safari")
        self.assertEqual(a.geraet_name("Mozilla/5.0 (Windows NT 10.0) Chrome/130 Safari/537 Edg/130"), "Windows · Edge")
        self.assertEqual(a.geraet_name(None), "Gerät")


class Hilfen(unittest.TestCase):
    def test_b64u(self):
        for b in (b"", b"\xff", os.urandom(33)):
            self.assertEqual(a.unb64u(a.b64u(b)), b)
        self.assertNotIn("=", a.b64u(b"ab"))

    def test_pw_hash_format(self):
        h = a.pw_hash("abc")
        self.assertTrue(h.startswith("scrypt$16384$8$1$"))
        self.assertTrue(a.pw_ok("abc", h))
        self.assertFalse(a.pw_ok("abd", h))
        self.assertFalse(a.pw_ok("abc", "md5$x"))
        self.assertFalse(a.pw_ok("abc", "kaputt"))


if __name__ == "__main__":
    unittest.main()
