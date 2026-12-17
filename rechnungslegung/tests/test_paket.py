"""Tests für paket_bauen.py ohne Netz: Aufbau des Ordners aus nachgebauten Downloads."""

import hashlib
import io
import tempfile
import unittest
import zipfile
from pathlib import Path

import paket_bauen


def zip_mit(dateien):
    puffer = io.BytesIO()
    with zipfile.ZipFile(puffer, "w") as z:
        for name, inhalt in dateien.items():
            z.writestr(name, inhalt)
    return puffer.getvalue()


class TestPaket(unittest.TestCase):
    def test_aufbau(self):
        ordner = Path(tempfile.mkdtemp())
        python_zip = zip_mit({"python.exe": "x", "python314._pth": "python314.zip\r\n.\r\n#import site\r\n"})
        rad = zip_mit({"openpyxl/__init__.py": "", "openpyxl-3.1.5.dist-info/LICENCE.rst": "MIT",
                       "openpyxl-3.1.5.dist-info/METADATA": "", "anderes/x.py": ""})
        paket = paket_bauen.bauen(python_zip, [(rad, "openpyxl")], ordner, "2026-12-17-test")
        self.assertEqual((paket / "python" / "python314._pth").read_text().splitlines()[-1], "..\\app")
        self.assertTrue((paket / "app" / "openpyxl" / "__init__.py").exists())
        self.assertFalse((paket / "app" / "anderes").exists())
        self.assertEqual((paket / "app" / "LIZENZEN" / "openpyxl-LICENCE.rst").read_text(), "MIT")
        for datei in paket_bauen.EIGENE:
            self.assertTrue((paket / "app" / datei).exists(), datei)
        self.assertIn('python\\python.exe" "%~dp0app\\rljb.py" %*', (paket / "rljb.bat").read_text())
        self.assertIn("%LOCALAPPDATA%\\RL-JB", (paket / "installieren.bat").read_text())
        self.assertEqual((paket / "version.txt").read_text().strip(), "2026-12-17-test")

    def test_falsche_pruefsumme_bricht_ab(self):
        ordner = Path(tempfile.mkdtemp())
        (ordner / "a.zip").write_bytes(b"falsch")
        with self.assertRaises(SystemExit):
            paket_bauen.holen("a.zip", "http://nicht.benutzt", hashlib.sha256(b"richtig").hexdigest(), ordner)
        self.assertFalse((ordner / "a.zip").exists())


if __name__ == "__main__":
    unittest.main()
