import json
import tempfile
import unittest
from pathlib import Path

from agentkit import meldungen


class TestMeldungen(unittest.TestCase):
    def setUp(self):
        self.basis = Path(tempfile.mkdtemp())

    def test_ablauf(self):
        mid = meldungen.melden("uni", "Abgabe morgen", basis=self.basis)
        neu = meldungen.neue(basis=self.basis)
        self.assertEqual([(m["id"], m["agent"], m["text"]) for m in neu], [(mid, "uni", "Abgabe morgen")])
        self.assertEqual(meldungen.neue("einkauf", basis=self.basis), [])
        m = meldungen.als_gesendet(mid, basis=self.basis)
        self.assertIsNotNone(m["gesendet"])
        self.assertEqual(meldungen.neue(basis=self.basis), [])
        self.assertEqual(sorted(p.name for p in (self.basis / "gesendet").iterdir()), [f"{mid}.json"])

    def test_nicht_doppelt_senden(self):
        mid = meldungen.melden("uni", "x", basis=self.basis)
        meldungen.als_gesendet(mid, basis=self.basis)
        with self.assertRaises(meldungen.MeldungFehler):
            meldungen.als_gesendet(mid, basis=self.basis)

    def test_leer_und_ungueltig(self):
        with self.assertRaises(meldungen.MeldungFehler):
            meldungen.melden("uni", "  ", basis=self.basis)
        with self.assertRaises(meldungen.MeldungFehler):
            meldungen.melden("../x", "t", basis=self.basis)
        with self.assertRaises(meldungen.MeldungFehler):
            meldungen.als_gesendet("../../etc/passwd", basis=self.basis)

    def test_dateien(self):
        agenten = self.basis / "agenten"
        (agenten / "dokumente").mkdir(parents=True)
        (agenten / "dokumente" / "Folien.pptx").write_text("x")
        mid = meldungen.melden("dokumente", "Fertig", dateien=["Folien.pptx"], basis=self.basis,
                               agenten_dir=agenten)
        self.assertEqual(meldungen.neue(basis=self.basis)[0]["dateien"], ["Folien.pptx"])
        self.assertTrue(mid)
        with self.assertRaises(meldungen.MeldungFehler):
            meldungen.melden("dokumente", "x", dateien=["../../etc/passwd"], basis=self.basis,
                             agenten_dir=agenten)

    def test_knoepfe_und_dienst(self):
        mid = meldungen.melden("uni", "Heute 12:30 Holzschutz", knoepfe=[["Hingehen", "Nicht"]],
                               dienst="uni-lernen", basis=self.basis)
        m = meldungen.neue(basis=self.basis)[0]
        self.assertEqual((m["knoepfe"], m["dienst"]), ([["Hingehen", "Nicht"]], "uni-lernen"))
        self.assertTrue(meldungen.nimmt_antwort(m))
        with self.assertRaises(meldungen.MeldungFehler):
            meldungen.gesendete(mid, basis=self.basis)
        meldungen.als_gesendet(mid, basis=self.basis)
        self.assertEqual(meldungen.gesendete(mid, basis=self.basis)["knoepfe"], [["Hingehen", "Nicht"]])

    def test_ohne_knoepfe_keine_antwort(self):
        meldungen.melden("uni", "Frist morgen", basis=self.basis)
        m = meldungen.neue(basis=self.basis)[0]
        self.assertEqual((m["knoepfe"], m["dienst"]), ([], None))
        self.assertFalse(meldungen.nimmt_antwort(m))

    def test_knoepfe_ungueltig(self):
        for knoepfe in ([["x"]] * 11, [["x"] * 9], [[]], [[""]], [["x" * 41]], [["ok", 5]], ["Hingehen"]):
            with self.subTest(knoepfe=knoepfe), self.assertRaises(meldungen.MeldungFehler):
                meldungen.melden("uni", "t", knoepfe=knoepfe, basis=self.basis)
        for dienst in ("dokumente", "uni-", "uni-lernen.service", "uni-../x", "uni lernen"):
            with self.subTest(dienst=dienst), self.assertRaises(meldungen.MeldungFehler):
                meldungen.melden("uni", "t", dienst=dienst, basis=self.basis)
        self.assertEqual(meldungen.neue(basis=self.basis), [])

    def test_gespraech_feld(self):
        mid = meldungen.melden("uni", "Karte 1", dienst="uni-lernen", gespraech=True, basis=self.basis)
        alt = meldungen.melden("uni", "Frist morgen", basis=self.basis)
        roh = {p.stem: json.loads(p.read_text()) for p in (self.basis / "neu").glob("*.json")}
        self.assertIs(roh[mid]["gespraech"], True)
        self.assertIs(roh[alt]["gespraech"], False)  # das Feld steht immer da, wie knoepfe und dienst
        m = meldungen.neue(basis=self.basis)
        self.assertEqual([meldungen.ist_gespraech(x) for x in sorted(m, key=lambda x: x["id"] != mid)], [True, False])

    def test_gespraech_nimmt_antwort(self):
        self.assertTrue(meldungen.nimmt_antwort({"knoepfe": [], "dienst": None, "gespraech": True}))
        self.assertFalse(meldungen.nimmt_antwort({"knoepfe": [], "dienst": None, "gespraech": False}))

    def test_alte_meldung_ohne_feld(self):
        alt = {"id": "20261201-100000-uni-abcdef", "agent": "uni", "text": "x", "dateien": [], "knoepfe": [],
               "dienst": None, "erstellt": "2026-12-01T10:00:00+01:00", "gesendet": None}
        (self.basis / "neu").mkdir(parents=True)
        (self.basis / "neu" / f"{alt['id']}.json").write_text(json.dumps(alt))
        m = meldungen.neue(basis=self.basis)[0]
        self.assertFalse(meldungen.ist_gespraech(m))
        self.assertFalse(meldungen.nimmt_antwort(m))
        self.assertFalse(meldungen.ist_gespraech({"gespraech": "ja"}))  # nur echtes True zählt
        meldungen.als_gesendet(alt["id"], basis=self.basis)
        self.assertNotIn("gespraech", meldungen.gesendete(alt["id"], basis=self.basis))

    def test_wartet(self):
        self.assertFalse(meldungen.wartet(basis=self.basis))
        (self.basis / "neu" / ".x.json.tmp").write_text("{")  # halb geschriebene Datei zählt nicht
        self.assertFalse(meldungen.wartet(basis=self.basis))
        mid = meldungen.melden("uni", "x", basis=self.basis)
        self.assertTrue(meldungen.wartet(basis=self.basis))
        meldungen.als_gesendet(mid, basis=self.basis)
        self.assertFalse(meldungen.wartet(basis=self.basis))


if __name__ == "__main__":
    unittest.main()
