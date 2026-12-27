"""schluessel.sh: trägt genau einen gültigen öffentlichen Schlüssel ein, vorhandene bleiben unberührt."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

SKRIPT = Path(__file__).resolve().parents[1] / "schluessel.sh"


class TestSchluessel(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.addCleanup(self.t.cleanup)
        self.datei = Path(self.t.name) / "authorized_keys"
        subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "lia-mac", "-f", f"{self.t.name}/k"], check=True)
        self.key = Path(f"{self.t.name}/k.pub").read_text().strip()

    def eintragen(self, zeile: str) -> int:
        return subprocess.run([SKRIPT, zeile], env={**os.environ, "AUTHORIZED_KEYS": str(self.datei)},
                              capture_output=True).returncode

    def test_anhaengen_auch_ohne_zeilenumbruch_und_nur_einmal(self):
        self.datei.write_text("ssh-ed25519 AAAA jan")
        self.assertEqual([self.eintragen(self.key), self.eintragen(self.key)], [0, 0])
        self.assertEqual(self.datei.read_text(), f"ssh-ed25519 AAAA jan\n{self.key}\n")

    def test_abgelehnt(self):
        self.datei.write_text("alt\n")
        for zeile in ("", "ssh-ed25519 AAAA lia-mac", self.key + "\n" + self.key, self.key.replace("lia-mac", "x"),
                      "-----BEGIN OPENSSH PRIVATE KEY-----"):
            with self.subTest(zeile[:30]):
                self.assertNotEqual(self.eintragen(zeile), 0)
        self.assertEqual(self.datei.read_text(), "alt\n")


if __name__ == "__main__":
    unittest.main()
