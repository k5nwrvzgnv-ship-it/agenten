import base64
import hashlib
import json
import subprocess
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

import anmeldung
import app
import speicher
from anmeldung import TAG_S, Tuer, Wache, b64
from plan import Fehler, Planer

SEITE, RP = "https://plan.example", "plan.example"


class Geraet:
    """Ein nachgebautes Handy mit Passkey. Unterschreibt mit openssl, wie es auch der Server prüft."""

    def __init__(self, ordner, art="ec"):
        self.pem = Path(ordner) / f"geraet-{id(self)}.pem"
        wie = ["-algorithm", "EC", "-pkeyopt", "ec_paramgen_curve:P-256"] if art == "ec" else ["-algorithm", "RSA", "-pkeyopt", "rsa_keygen_bits:2048"]
        subprocess.run(["openssl", "genpkey", *wie, "-out", self.pem], check=True, capture_output=True)
        self.schluessel = subprocess.run(["openssl", "pkey", "-in", self.pem, "-pubout", "-outform", "DER"], check=True, capture_output=True).stdout
        if art == "ec":
            self.cose = b"\xa5\x01\x02\x03\x26\x20\x01\x21\x58\x20" + self.schluessel[27:59] + b"\x22\x58\x20" + self.schluessel[59:]
        else:
            self.cose = b"\xa4\x01\x03\x03\x39\x01\x00\x20\x59\x01\x00" + self.schluessel[33:289] + b"\x21\x43\x01\x00\x01"
        self.kennung, self.zaehler = hashlib.sha256(self.schluessel).digest(), 0

    def client(self, art, frage, seite=SEITE, **mehr):
        return json.dumps({"type": art, "challenge": frage, "origin": seite, "crossOrigin": False, **mehr}).encode()

    def daten(self, merker, rp=RP):
        return hashlib.sha256(rp.encode()).digest() + bytes([merker]) + self.zaehler.to_bytes(4, "big")

    def neu(self, frage, merker=0x45, rp=RP, **mehr):
        daten = self.daten(merker, rp) + bytes(16) + len(self.kennung).to_bytes(2, "big") + self.kennung + self.cose
        return {"id": b64(self.kennung), "schluessel": b64(self.schluessel), "client": b64(self.client("webauthn.create", frage, **mehr)), "daten": b64(daten)}

    def anmelden(self, frage, merker=0x05, rp=RP, art="webauthn.get", **mehr):
        client, daten = self.client(art, frage, **mehr), self.daten(merker, rp)
        signatur = subprocess.run(["openssl", "dgst", "-sha256", "-sign", self.pem], input=daten + hashlib.sha256(client).digest(), check=True, capture_output=True).stdout
        return {"id": b64(self.kennung), "client": b64(client), "daten": b64(daten), "signatur": b64(signatur)}


class Fall(unittest.TestCase):
    def setUp(self):
        ordner = tempfile.TemporaryDirectory()
        self.addCleanup(ordner.cleanup)
        self.ordner = Path(ordner.name)
        self.db = speicher.einrichten(":memory:")
        self.addCleanup(self.db.close)
        self.db.execute("INSERT INTO betrieb VALUES ('cafe','Café',1)")
        self.db.executemany("INSERT INTO person (id, name) VALUES (?,?)", [(1, "Chefin"), (2, "Jörg Öz"), (3, "Mira")])
        self.db.execute("INSERT INTO leitung VALUES (1,'cafe')")
        self.db.executemany("INSERT INTO vertrag (person, betrieb, art, wochenstunden, lohn) VALUES (?,'cafe','minijob',9,1500)", [(2,), (3,)])
        self.addCleanup(setattr, anmeldung, "KOSTEN", anmeldung.KOSTEN)
        anmeldung.KOSTEN = (2**10, 8, 1)  # nur damit die Tests schnell sind
        self.zeit = 1_800_000_000
        self.wache = Wache(lambda: self.zeit)

    def tuer(self, ip="1.2.3.4"):
        return Tuer(self.db, SEITE, b"schluessel", self.wache, ip)

    def scheitert(self, code, f, *a):
        with self.assertRaises(Fehler) as e:
            f(*a)
        self.assertEqual(e.exception.code, code, str(e.exception))

    def mit_passkey(self, person=2, art="ec"):
        geraet, tuer, code = Geraet(self.ordner, art), self.tuer(), self.tuer().einladen(person)["code"]
        tuer.einladung_passkey({"code": code, **geraet.neu(tuer.einladung({"code": code})["frage"])})
        return geraet, tuer.keks

    def mit_passwort(self, person=2, name="joerg", passwort="kreide und kaffee"):
        tuer = self.tuer()
        tuer.einladung_passwort({"code": tuer.einladen(person)["code"], "name": name, "passwort": passwort})
        return tuer.keks


class Passkeys(Fall):
    def test_einrichten_und_anmelden(self):
        for art, person in (("ec", 2), ("rsa", 3)):
            with self.subTest(art):
                geraet, keks = self.mit_passkey(person, art)
                self.assertEqual(self.tuer().wer(keks), person)
                tuer = self.tuer()
                tuer.mit_passkey(geraet.anmelden(tuer.frage_anmelden()["frage"]))
                self.assertEqual(self.tuer().wer(tuer.keks), person)

    def test_falsche_anmeldungen(self):
        geraet, _ = self.mit_passkey()
        fremd = Geraet(self.ordner)
        fremd.kennung = geraet.kennung
        t = self.tuer()
        frage = lambda: t.frage_anmelden()["frage"]  # noqa: E731
        self.scheitert(403, t.mit_passkey, fremd.anmelden(frage()))
        self.scheitert(404, t.mit_passkey, Geraet(self.ordner).anmelden(frage()))
        self.scheitert(403, t.mit_passkey, geraet.anmelden(frage(), seite="https://plan.example.evil"))
        self.scheitert(403, t.mit_passkey, geraet.anmelden(frage(), crossOrigin=True))
        self.scheitert(403, t.mit_passkey, geraet.anmelden(frage(), rp="example"))
        self.scheitert(403, t.mit_passkey, geraet.anmelden(frage(), art="webauthn.create"))
        self.scheitert(403, t.mit_passkey, geraet.anmelden(frage(), merker=0x01))  # Gerät hat die Person nicht geprüft
        self.scheitert(403, t.mit_passkey, geraet.anmelden(b64(bytes(37))))  # Frage nicht von hier
        self.scheitert(403, t.mit_passkey, geraet.anmelden(t._frage("neu:2")))  # Frage für etwas anderes
        gut = geraet.anmelden(frage())
        self.scheitert(403, t.mit_passkey, {**gut, "daten": b64(geraet.daten(0x1D))})
        self.scheitert(403, t.mit_passkey, {**gut, "signatur": b64(b"0")})
        self.scheitert(400, t.mit_passkey, {**gut, "client": "ä"})
        self.scheitert(403, t.mit_passkey, {**gut, "client": b64(b"[]")})
        self.scheitert(400, t._antwort, "anmelden", "webauthn.get", b"[]", b"")
        self.assertIsNone(t.keks)
        t.mit_passkey(gut)
        self.scheitert(403, self.tuer().mit_passkey, gut)  # dieselbe Antwort noch einmal

    def test_frage_laeuft_ab(self):
        geraet, _ = self.mit_passkey()
        antwort = geraet.anmelden(self.tuer().frage_anmelden()["frage"])
        self.zeit += anmeldung.FRAGE_S + 1
        self.scheitert(403, self.tuer().mit_passkey, antwort)

    def test_zaehler_darf_nicht_rueckwaerts(self):
        geraet, _ = self.mit_passkey()
        t = self.tuer()
        geraet.zaehler = 5
        t.mit_passkey(geraet.anmelden(t.frage_anmelden()["frage"]))
        for zaehler in (5, 4, 0):
            geraet.zaehler = zaehler
            self.scheitert(403, t.mit_passkey, geraet.anmelden(t.frage_anmelden()["frage"]))

    def test_schluessel_muss_zum_geraet_passen(self):
        t, geraet, anderes = self.tuer(), Geraet(self.ordner), Geraet(self.ordner)
        code = t.einladen(2)["code"]
        frage = lambda: t.einladung({"code": code})["frage"]  # noqa: E731
        self.scheitert(400, t.einladung_passkey, {"code": code, **geraet.neu(frage()), "schluessel": b64(anderes.schluessel)})
        self.scheitert(400, t.einladung_passkey, {"code": code, **geraet.neu(frage()), "id": b64(anderes.kennung)})
        self.scheitert(400, t.einladung_passkey, {"code": code, **geraet.neu(frage()), "schluessel": b64(geraet.schluessel[:-1])})
        self.scheitert(403, t.einladung_passkey, {"code": code, **geraet.neu(t._frage("neu:3"))})  # Frage für eine andere Person
        self.scheitert(403, t.einladung_passkey, {"code": code, **geraet.neu(frage(), merker=0x41)})
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM passkey").fetchone()[0], 0)
        t.einladung_passkey({"code": code, **geraet.neu(frage())})


class Einladungen(Fall):
    def test_nur_einmal_und_nicht_ewig(self):
        t = self.tuer()
        erster, zweiter = t.einladen(2)["code"], t.einladen(2)["code"]
        neu = {"name": "joerg", "passwort": "kreide und kaffee"}
        for schlecht in ("", "x", None, 5, erster + "x"):
            self.scheitert(404, t.einladung_passwort, {"code": schlecht, **neu})
        t.einladung_passwort({"code": erster, **neu})
        for code in (erster, zweiter):  # der zweite offene Link ist damit auch weg
            self.scheitert(404, t.einladung_passwort, {"code": code, **neu})
        code = t.einladen(3)["code"]
        self.zeit += anmeldung.EINLADUNG_S
        self.scheitert(404, t.einladung, {"code": code})

    def test_scheitert_das_einrichten_bleibt_der_link_gueltig(self):
        self.mit_passwort()
        t = self.tuer()
        code = t.einladen(3)["code"]
        self.scheitert(409, t.einladung_passwort, {"code": code, "name": "Joerg", "passwort": "kreide und kaffee"})
        self.scheitert(400, t.einladung_passwort, {"code": code, "name": "mira", "passwort": "kurz"})
        t.einladung_passwort({"code": code, "name": "mira", "passwort": "kreide und kaffee"})

    def test_neuer_zugang_beendet_den_alten(self):
        geraet, keks = self.mit_passkey()
        kalender = self.db.execute("SELECT link FROM person WHERE id = 2").fetchone()[0]
        self.assertEqual(kalender, 1)
        handle = self.db.execute("SELECT handle FROM konto WHERE person = 2").fetchone()[0]
        self.mit_passwort()
        self.scheitert(401, self.tuer().wer, keks)
        self.scheitert(404, self.tuer().mit_passkey, geraet.anmelden(self.tuer().frage_anmelden()["frage"]))
        self.assertEqual(self.db.execute("SELECT link FROM person WHERE id = 2").fetchone()[0], 2)
        self.assertEqual(self.db.execute("SELECT handle FROM konto WHERE person = 2").fetchone()[0], handle)

    def test_vorschlag_fuer_den_nutzernamen(self):
        t = self.tuer()
        self.assertEqual(t.einladung({"code": t.einladen(2)["code"]})["nutzer"], "joerg.oez")
        self.mit_passwort(2, "mira")
        self.assertEqual(t.einladung({"code": t.einladen(3)["code"]})["nutzer"], "mira2")

    def test_stand_fuer_die_leitung(self):
        self.tuer().einladen(3)
        self.mit_passwort(2)
        self.assertEqual(anmeldung.stand(self.db, self.zeit), {2: "da", 3: "offen"})


class Passwoerter(Fall):
    def test_anmelden(self):
        self.mit_passwort(passwort="Käse und Brot 7")
        t = self.tuer()
        t.mit_passwort({"name": " Joerg", "passwort": "Ka\u0308se und Brot 7"})  # ä aus zwei Zeichen, wie manche Tastaturen es schicken
        self.assertEqual(self.tuer().wer(t.keks), 2)
        for name, passwort in (("joerg", "käse und brot 7"), ("niemand", "Käse und Brot 7"), ("joerg", ""), ("joerg", None), (None, "x"), ("joerg", "x" * 300)):
            self.scheitert(403, self.tuer().mit_passwort, {"name": name, "passwort": passwort})

    def test_echte_kosten(self):
        self.doCleanups()
        self.assertEqual(anmeldung.KOSTEN, (2**15, 8, 3))
        self.assertTrue(anmeldung.passwort_stimmt("kreide und kaffee", anmeldung.passwort_hash("kreide und kaffee")))

    def test_schwache_werden_abgelehnt(self):
        for passwort in ("kurz", "aaaaaaaaaaaa", "1234567890", "Passwort123!", "joerg-2026-x", "Schichtplan1", "x" * 201, None):
            self.scheitert(400, anmeldung.passwort_pruefen, passwort, "joerg")
        for name in ("ab", "mit leer", "", None, "a/b/c", "x" * 61):
            self.scheitert(400, anmeldung.nutzername, name)

    def test_bremse(self):
        self.mit_passwort()
        richtig, falsch = {"name": "joerg", "passwort": "kreide und kaffee"}, {"name": "joerg", "passwort": "falsch"}
        for n in range(anmeldung.VERSUCHE_NAME):
            self.scheitert(403, self.tuer(f"10.0.0.{n}").mit_passwort, falsch)
        self.scheitert(429, self.tuer("10.0.1.1").mit_passwort, richtig)
        self.zeit += anmeldung.VERSUCHE_FENSTER_S + 1
        self.tuer().mit_passwort(richtig)
        for n in range(anmeldung.VERSUCHE_IP):
            self.scheitert(403, self.tuer("10.0.2.1").mit_passwort, {**falsch, "name": f"niemand{n}"})
        self.scheitert(429, self.tuer("10.0.2.1").mit_passwort, richtig)
        self.tuer("10.0.2.2").mit_passwort(richtig)


class Sitzungen(Fall):
    def test_laeuft_mit_und_endet(self):
        keks = self.mit_passwort()
        self.zeit += TAG_S // 2
        t = self.tuer()
        t.wer(keks)
        self.assertIsNone(t.keks)
        for _ in range(8):  # alle 20 Tage da: bleibt offen, aber höchstens 180 Tage
            self.zeit += 20 * TAG_S
            t = self.tuer()
            self.assertEqual(t.wer(keks), 2)
        self.assertEqual(self.db.execute("SELECT ablauf - am FROM sitzung").fetchone()[0], anmeldung.HOECHSTENS_S)
        self.zeit += 20 * TAG_S
        self.scheitert(401, self.tuer().wer, keks)
        keks = self.mit_passwort()
        self.zeit += anmeldung.SITZUNG_S
        self.scheitert(401, self.tuer().wer, keks)

    def test_wer_geht_ist_sofort_draussen(self):
        geraet, keks = self.mit_passkey()
        planer = Planer(self.db, datetime(2027, 1, 20, 10))
        planer.person_entfernen(1, "cafe", 2)
        self.scheitert(401, self.tuer().wer, keks)
        self.scheitert(404, self.tuer().mit_passkey, geraet.anmelden(self.tuer().frage_anmelden()["frage"]))
        for tabelle in ("passkey", "sitzung", "einladung"):
            self.assertEqual(self.db.execute(f"SELECT COUNT(*) FROM {tabelle}").fetchone()[0], 0)

    def test_zugang_aendern_nur_kurz_nach_der_anmeldung(self):
        keks, anderes = self.mit_passwort(), self.tuer()
        anderes.mit_passwort({"name": "joerg", "passwort": "kreide und kaffee"})
        t, geraet = self.tuer(), Geraet(self.ordner)
        k = t.konto(2, keks)
        self.assertEqual((k["nutzer"], k["passwort"], k["passkeys"], k["frisch"]), ("joerg", True, 0, True))
        t.konto_passkey(2, keks, geraet.neu(k["frage"]))
        self.assertEqual(t.konto(2, keks)["vorhanden"], [b64(geraet.kennung)])
        t.konto_passwort(2, keks, {"name": "joerg", "passwort": "neue Kreide 24"})
        self.assertEqual(t.wer(keks), 2)
        self.scheitert(401, t.wer, anderes.keks)
        self.zeit += anmeldung.FRISCH_S
        self.assertFalse(t.konto(2, keks)["frisch"])
        self.scheitert(403, t.konto_passwort, 2, keks, {"name": "joerg", "passwort": "neue Kreide 25"})
        self.scheitert(403, t.konto_passkey, 2, keks, Geraet(self.ordner).neu(t.konto(2, keks)["frage"]))


class Betrieb(Fall):
    def test_erste_leitung_nur_in_leerer_datenbank(self):
        db = speicher.einrichten(":memory:")
        self.addCleanup(db.close)
        nr = app.erste_leitung(db, " Jana ")
        self.assertEqual(len(Planer(db, datetime(2027, 1, 20)).betriebe(nr)), 2)
        self.assertEqual(app.erste_leitung(db, "jana"), nr)
        self.scheitert(404, app.erste_leitung, db, "Fremd")
        self.assertEqual(db.execute("SELECT COUNT(*) FROM person").fetchone()[0], 1)

    def test_taegliche_sicherung(self):
        pfad = self.ordner / "schichtplan.db"
        db = speicher.einrichten(pfad)
        db.execute("INSERT INTO person (name) VALUES ('Mira')")
        ziel = speicher.sichern(pfad, "2027-01-01", behalten=2)
        self.assertEqual(ziel.stat().st_mode & 0o777, 0o600)
        self.assertIsNone(speicher.sichern(pfad, "2027-01-01", behalten=2))
        for tag in ("2027-01-02", "2027-01-03"):
            speicher.sichern(pfad, tag, behalten=2)
        db.close()
        self.assertEqual(sorted(p.name for p in ziel.parent.iterdir()), ["schichtplan-2027-01-02.db", "schichtplan-2027-01-03.db"])
        kopie = speicher.oeffne(ziel.parent / "schichtplan-2027-01-03.db")
        self.assertEqual(kopie.execute("SELECT name FROM person").fetchone()[0], "Mira")
        kopie.close()

    def test_base64_nur_die_url_form(self):
        self.assertEqual(anmeldung.aus64(b64(b"\xfb\xff")), b"\xfb\xff")
        for text in ("", "a", "ab+/", "YQ==", None, "a" * 5000):
            self.scheitert(400, anmeldung.aus64, text)
        self.assertEqual(base64.urlsafe_b64decode("YQ=="), anmeldung.aus64("YQ"))


if __name__ == "__main__":
    unittest.main()
