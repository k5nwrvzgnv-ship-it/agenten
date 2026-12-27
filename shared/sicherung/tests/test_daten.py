import json
import tempfile
import unittest
from pathlib import Path

from sicherung import daten

ENDE = json.dumps({"message_type": "summary", "total_files_processed": 10, "data_added": 2_000_000})


class DatenTest(unittest.TestCase):
    def test_ablauf_und_ausschluesse(self):
        aufrufe = []

        def restic(*args):
            aufrufe.append(args)
            return ENDE + "\n"
        self.assertEqual(daten.sichern(restic), (True, "10 Dateien, 2 MB neu, geprüft"))
        self.assertEqual([a[0] for a in aufrufe], ["backup", "forget", "check"])
        ohne = [b for a, b in zip(aufrufe[0], aufrufe[0][1:], strict=False) if a == "--exclude"]
        for muster in (".env", ".env.*", "credentials*.json", ".venv"):
            self.assertIn(muster, ohne)
        self.assertFalse([a for a in aufrufe[0] if "vinted" in a or "kcalbot" in a or a.endswith("/agents")])

    def test_lias_ordner_mit_keynote(self):
        self.assertIn(Path.home() / "Lia", daten.QUELLEN)
        muster = daten.ausschluesse()[1::2]
        self.assertGreater(muster.index(f"!{Path.home()}/Lia/**/*.key"), muster.index("*.key"))  # das letzte Muster gilt

    def test_fehler_wird_text(self):
        def kaputt(*args):
            raise daten.SicherungFehler("restic backup: Code 1: Netz weg")
        self.assertEqual(daten.sichern(kaputt)[0], False)
        self.assertEqual(daten.sichern(lambda *a: "kein json")[0], False)

    def test_ohne_kennwort_keine_sicherung(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = Path(tmp) / ".env"
            for inhalt in ("", "RESTIC_PASSWORD=kurz\n"):
                env.write_text(inhalt)
                env.chmod(0o600)
                with self.assertRaises(daten.SicherungFehler):
                    daten.umgebung(env)


if __name__ == "__main__":
    unittest.main()
