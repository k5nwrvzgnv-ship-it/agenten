import json
import os
import tempfile
import time
import unittest
from pathlib import Path

from pflege import fristen


class FristenTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.ort, self.stand, self.gelaufen = self.tmp / "ort", self.tmp / "stand.json", self.tmp / "d" / "g.json"
        self.ort.mkdir()
        self.arten = (fristen.Art("Testreste", self.ort, r"tmp[a-z0-9_]{8}", 1),)
        for name, tage in (("tmpalt00001", 3), ("tmpneu00001", 0), ("tmpoffen001", 3), ("wichtig", 300), ("tmp-lang-name", 9)):
            (self.ort / name).mkdir()
            (self.ort / name / "x").write_text("x")
            os.utime(self.ort / name, (time.time() - tage * 86400,) * 2)
        (self.ort / "tmpverweis1").symlink_to(self.ort / "wichtig")

    def lauf(self, jetzt=None):
        return fristen.aufraeumen(self.arten, jetzt, self.stand, self.gelaufen,
                                  lambda: {str(self.ort / "tmpoffen001" / "x")})

    def test_ohne_rueckspielprobe_wird_nichts_geloescht(self):
        for inhalt in (None, "{}", json.dumps({"daten": time.time()}), "kaputt"):
            if inhalt is not None:
                self.stand.write_text(inhalt)
            self.assertIsNone(self.lauf())
        self.assertTrue((self.ort / "tmpalt00001").exists())

    def test_nur_faelliges_unbenutztes_eigenes(self):
        self.stand.write_text(json.dumps({"rueckspielprobe": 1}))
        self.assertEqual(self.lauf(), {"Testreste": 1})
        self.assertEqual(sorted(p.name for p in self.ort.iterdir()),
                         ["tmp-lang-name", "tmpneu00001", "tmpoffen001", "tmpverweis1", "wichtig"])
        self.assertTrue((self.ort / "wichtig" / "x").exists())

    def test_einmal_am_tag(self):
        self.stand.write_text(json.dumps({"rueckspielprobe": 1}))
        self.lauf()
        self.assertIsNone(self.lauf())
        self.assertIsNotNone(self.lauf(time.time() + 21 * 3600))


if __name__ == "__main__":
    unittest.main()
