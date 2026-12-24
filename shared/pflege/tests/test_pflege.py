import json
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from agentkit import _ablage, auftraege, sprache, vorgaenge
from pflege import pflege

TAG = datetime(2026, 12, 28, 10, 0).astimezone()
T = TAG.timestamp()


class PflegeTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.basis = self.tmp / "vorgaenge"

    def tearDown(self):
        for v in vorgaenge.offene(self.basis):
            self.assertEqual(sprache.pruefen(vorgaenge.text_neu(v), sprache.JAN), [], v["titel"])

    def offen(self):
        return sorted(v["schluessel"] for v in vorgaenge.offene(self.basis))

    def test_gestoppter_zeitgeber(self):
        units = self.tmp / "units"
        (units / "timers.target.wants").mkdir(parents=True)
        for name in ("uni.timer", "sicherung.timer", "vinted-bot.timer"):
            (units / name).write_text("")
            (units / "timers.target.wants" / name).symlink_to(units / name)
        zustand = {"uni.timer": ("inactive", "dead"), "sicherung.timer": ("active", "waiting")}

        def werte(name):  # ein Zugriff auf vinted wäre ein KeyError
            return dict(zip(("ActiveState", "SubState"), zustand[name], strict=True))
        self.assertEqual(pflege.zeitgeber(units, werte, self.basis), ["uni.timer"])
        self.assertEqual(self.offen(), ["zeitgeber:uni.timer"])
        zustand["uni.timer"] = ("active", "waiting")
        pflege.zeitgeber(units, werte, self.basis)
        self.assertEqual(self.offen(), [])

    def test_ausfall_endet_erst_nach_gutem_lauf(self):
        vorgaenge.stoerung("dienst:uni.service", "Uni ist ausgefallen", "Grund.", basis=self.basis)
        ausfall = datetime.fromisoformat(vorgaenge.offene(self.basis)[0]["zuletzt"]).timestamp()
        w = {"LoadState": "loaded", "ActiveState": "inactive", "SubState": "dead", "Result": "success",
             "InactiveEnterTimestamp": f"@{int(ausfall) - 60}"}
        pflege.dienste(lambda u: w, ausfall + 3600, self.basis)
        self.assertEqual(self.offen(), ["dienst:uni.service"])  # der gute Lauf war vor dem Ausfall
        w["InactiveEnterTimestamp"] = f"@{int(ausfall) + 900}"
        pflege.dienste(lambda u: {**w, "Result": "exit-code", "ActiveState": "failed"}, ausfall + 3600, self.basis)
        self.assertEqual(self.offen(), ["dienst:uni.service"])
        pflege.dienste(lambda u: w, ausfall + 3600, self.basis)
        self.assertEqual(self.offen(), [])

    def test_dauerdienst_muss_eine_weile_laufen(self):
        vorgaenge.stoerung("dienst:board.service", "Board ist ausgefallen", "Grund.", basis=self.basis)
        ausfall = datetime.fromisoformat(vorgaenge.offene(self.basis)[0]["zuletzt"]).timestamp()
        w = {"LoadState": "loaded", "ActiveState": "active", "SubState": "running", "Result": "success",
             "ActiveEnterTimestamp": f"@{int(ausfall) + 10}"}
        pflege.dienste(lambda u: w, ausfall + 60, self.basis)
        self.assertEqual(self.offen(), ["dienst:board.service"])
        pflege.dienste(lambda u: w, ausfall + 10 + pflege.RUHIG_S + 1, self.basis)
        self.assertEqual(self.offen(), [])

    def test_volle_warteschlange(self):
        ort = self.tmp / "jan"
        for _ in range(pflege.MAX_AUFTRAEGE + 1):
            auftraege.neuer_auftrag("uni", "Prüfe das", basis=ort / "auftraege")
        jetzt = datetime.now().astimezone()
        pflege.warteschlangen({"Jan": ort}, jetzt, self.basis)
        self.assertEqual(self.offen(), ["warteschlange:auftraege-jan"])
        (v,) = vorgaenge.offene(self.basis)
        self.assertNotIn("Prüfe das", json.dumps(v, ensure_ascii=False))  # zählen, nicht zitieren
        for p in (ort / "auftraege" / "neu").glob("*.json"):
            p.unlink()
        pflege.warteschlangen({"Jan": ort}, jetzt, self.basis)
        self.assertEqual(self.offen(), [])

    def test_ein_alter_auftrag_und_haengende_nachrichten(self):
        ort = self.tmp / "lia"
        auftraege.neuer_auftrag("uni", "alt", basis=ort / "auftraege")
        m = _ablage.neue_id("uni")
        _ablage.schreibe(_ablage.ordner(ort / "meldungen", "neu") / f"{m}.json",
                         {"id": m, "agent": "uni", "text": "x", "erstellt": _ablage.jetzt()})
        spaeter = datetime.now().astimezone() + timedelta(hours=25)
        pflege.warteschlangen({"Lia": ort}, spaeter, self.basis)
        self.assertEqual(self.offen(), ["warteschlange:auftraege-lia", "warteschlange:meldungen-lia"])

    def test_fehlender_ordner_wird_nicht_angelegt(self):
        pflege.warteschlangen({"Jan": self.tmp / "gibtsnicht"}, TAG, self.basis)
        self.assertFalse((self.tmp / "gibtsnicht").exists())

    def test_ausbleibende_sicherung(self):
        stand = self.tmp / "stand.json"
        self.assertEqual(pflege.sicherungen(stand, T, self.basis), [])
        stand.write_text(json.dumps({"github": T - 3600, "daten": T - 27 * 3600, "rueckspielprobe": 1}))
        self.assertEqual(pflege.sicherungen(stand, T, self.basis), ["daten"])
        self.assertEqual(self.offen(), ["sicherung:daten"])

    def test_lebenszeichen(self):
        aufrufe = []

        class Antwort:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                pass

            def read(self, n):
                return b"OK"

        def oeffnen(url, timeout):
            aufrufe.append(url)
            return Antwort()
        self.assertFalse(pflege.lebenszeichen({}, oeffnen))
        self.assertTrue(pflege.lebenszeichen({pflege.LEBENSZEICHEN: "https://hc.example/abc"}, oeffnen))
        self.assertEqual(aufrufe, ["https://hc.example/abc"])
        with self.assertRaises(ValueError):
            pflege.lebenszeichen({pflege.LEBENSZEICHEN: "http://hc.example/abc"}, oeffnen)

    def test_ein_kaputter_schritt_haelt_die_anderen_nicht_auf(self):
        gelaufen = []

        def kaputt():
            raise OSError("voll")
        pflege.main((("dienste", kaputt), ("zustellen", lambda: gelaufen.append(1))), self.basis)
        self.assertEqual((gelaufen, self.offen()), ([1], ["pflege:dienste"]))
        pflege.main((("dienste", lambda: None),), self.basis)
        self.assertEqual(self.offen(), [])


if __name__ == "__main__":
    unittest.main()
