"""Export fürs Handy (konstruktion.modell3d): USDZ-Aufbau und GLB lesbar, Achsen und Einheiten."""

import json
import struct
import tempfile
import unittest
import zipfile
from pathlib import Path

import numpy as np

from konstruktion import modell3d as m3
from tests.test_konstruktion_ansicht3d import wuerfel


def zwei_wuerfel():
    p1, t1 = wuerfel(kante=1000.0)
    p2, t2 = wuerfel(x0=2000.0, kante=1000.0)
    p = np.vstack([p1, p2])
    t = np.vstack([t1, t2 + len(p1)])
    farben = np.vstack([np.tile((0.8, 0.8, 0.8), (len(t1), 1)), np.tile((0.9, 0.5, 0.1), (len(t2), 1))])
    return p, t, farben


class TestNetze(unittest.TestCase):
    def test_meter_und_y_oben(self):
        netze = m3.nach_farbe(*zwei_wuerfel())
        self.assertEqual(len(netze), 2)
        e = np.vstack([n["ecken"] for n in netze])
        self.assertAlmostEqual(e[:, 1].max(), 1.0)  # Welt-Z 1000 mm -> Y 1 m
        self.assertAlmostEqual(e[:, 2].min(), -1.0)  # Welt-Y 1000 mm -> Z -1 m
        self.assertAlmostEqual(e[:, 0].max(), 3.0)

    def test_normalen_zeigen_nach_aussen(self):
        netze = m3.nach_farbe(*zwei_wuerfel())
        for n in netze:
            mitte = n["ecken"].mean(0)
            dreieck_mitte = n["ecken"].reshape(-1, 3, 3).mean(1)
            normale = n["normalen"][::3]
            self.assertTrue(((dreieck_mitte - mitte) * normale).sum(1).min() > 0)


class TestDateien(unittest.TestCase):
    def test_usdz_unkomprimiert_und_ausgerichtet(self):
        with tempfile.TemporaryDirectory() as d:
            u, _ = m3.schreiben(*zwei_wuerfel(), Path(d) / "x")
            with zipfile.ZipFile(u) as z:
                (info,) = z.infolist()
                beginn = info.header_offset + 30 + len(info.filename) + len(info.extra)
                text = z.read(info).decode()
            self.assertEqual(info.compress_type, zipfile.ZIP_STORED)
            self.assertEqual(beginn % 64, 0)
            self.assertTrue(text.startswith("#usda 1.0"))
            self.assertEqual(text.count("def Mesh"), 2)
            self.assertIn('upAxis = "Y"', text)

    def test_glb_lesbar(self):
        with tempfile.TemporaryDirectory() as d:
            _, g = m3.schreiben(*zwei_wuerfel(), Path(d) / "x")
            b = g.read_bytes()
        magie, version, laenge = struct.unpack("<III", b[:12])
        self.assertEqual((magie, version, laenge), (0x46546C67, 2, len(b)))
        js_len, art = struct.unpack("<II", b[12:20])
        self.assertEqual(art, 0x4E4F534A)
        js = json.loads(b[20:20 + js_len])
        self.assertEqual(len(js["meshes"]), 2)
        pos = js["accessors"][js["meshes"][0]["primitives"][0]["attributes"]["POSITION"]]
        self.assertEqual(pos["count"], 36)  # 12 Dreiecke je Würfel, eigene Ecken
        bin_len, bin_art = struct.unpack("<II", b[20 + js_len:28 + js_len])
        self.assertEqual(bin_art, 0x004E4942)
        self.assertEqual(bin_len, js["buffers"][0]["byteLength"])


if __name__ == "__main__":
    unittest.main()
