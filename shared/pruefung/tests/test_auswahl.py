import contextlib
import io
import unittest

from pruefung.auswahl import ALLE, auswahl, main

BEREICHE = ["shared/agentkit", "shared/webapp", "uni", "uni/portal", "lia/chat", "lia/theater", "fehlstellenscan"]


class AuswahlTest(unittest.TestCase):
    def test_nur_eigener_bereich(self):
        self.assertEqual(auswahl(["lia/theater/runde.py"], BEREICHE), ["lia/theater"])

    def test_bereiche_darunter_kommen_mit(self):
        self.assertEqual(auswahl(["uni/lernmodell.py"], BEREICHE), ["uni", "uni/portal"])

    def test_unterbereich_allein(self):
        self.assertEqual(auswahl(["uni/portal/app.py"], BEREICHE), ["uni/portal"])

    def test_bekannte_nutzer(self):
        self.assertEqual(auswahl(["lia/chat/logik.py"], BEREICHE), ["shared/webapp", "lia/chat"])

    def test_mehrere_dateien_reihenfolge_wie_bereiche(self):
        ergebnis = auswahl(["fehlstellenscan/a.py", "lia/theater/b.py", "fehlstellenscan/c.js"], BEREICHE)
        self.assertEqual(ergebnis, ["lia/theater", "fehlstellenscan"])

    def test_markdown_braucht_keine_tests(self):
        self.assertEqual(auswahl(["STATUS.md", "uni/STATUS.md", "CLAUDE.md"], BEREICHE), [])

    def test_nichts(self):
        self.assertEqual(auswahl([], BEREICHE), [])

    def test_basis_prueft_alles(self):
        for datei in ["shared/agentkit/mail.py", "shared/renderer/x.py", "githooks/pre-commit",
                      "shared/pruefung/auswahl.py"]:
            self.assertEqual(auswahl(["lia/theater/a.py", datei], BEREICHE), ALLE, datei)

    def test_datei_ohne_bereich_prueft_alles(self):
        for datei in ["pruefen.sh", "ruff.toml", "shared/einstellungen.toml", "lia/instanz/reihen.toml",
                      "kleinanzeigen/agent.py"]:
            self.assertEqual(auswahl([datei], BEREICHE), ALLE, datei)

    def test_praefix_ohne_schraegstrich_zaehlt_nicht(self):
        self.assertEqual(auswahl(["unix/x.py"], BEREICHE), ALLE)

    def test_main_liest_nullgetrennt(self):
        aus = io.StringIO()
        with contextlib.redirect_stdout(aus):
            main(["uni", "uni/portal", "lia/chat"], b"uni/portal/a.py\0lia/chat/b.py\0")
        self.assertEqual(aus.getvalue(), "uni/portal\nlia/chat\n")

    def test_main_alle(self):
        aus = io.StringIO()
        with contextlib.redirect_stdout(aus):
            main(["uni"], b"pruefen.sh\0")
        self.assertEqual(aus.getvalue(), "ALLE\n")


if __name__ == "__main__":
    unittest.main()
