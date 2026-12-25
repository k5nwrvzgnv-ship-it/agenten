"""Die ganze Schleife an einem kleinen, echten Git-Repo. Claude ist ersetzt, alles andere läuft wirklich."""

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from agentkit import freigabe, sprache, vorgaenge
from pflege import reparatur

CODE = "def doppelt(x):\n    return x + 2\n"
TEST = ("import unittest\nfrom rechnen import doppelt\n\n\nclass T(unittest.TestCase):\n"
        "    def test_doppelt(self):\n        self.assertEqual(doppelt(5), 10)\n")
GUT = [{"datei": "uni/rechnen.py", "alt": "x + 2", "neu": "x * 2"}]


def antwort(aenderungen, ok=True):
    text = json.dumps({"ursache": "Addition statt Verdopplung", "fuer_jan": "Uni rechnet falsch. Das ist behoben.",
                       "aenderungen": aenderungen})
    return SimpleNamespace(ok=ok, text=f"```json\n{text}\n```")


class ReparaturTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.repo, self.basis, self.fb = self.tmp / "repo", self.tmp / "vorgaenge", self.tmp / "freigabe"
        (self.repo / "uni" / "tests").mkdir(parents=True)
        (self.repo / "shared").mkdir()
        (self.repo / "uni" / "rechnen.py").write_text(CODE)
        (self.repo / "uni" / "tests" / "__init__.py").write_text("")
        (self.repo / "uni" / "tests" / "test_rechnen.py").write_text(TEST)
        (self.repo / "pruefen.sh").write_text('TESTS=(\n  "uni|python3|tests"\n)\n')
        for cmd in (["init", "-q", "-b", "main"], ["add", "-A"], ["commit", "-q", "-m", "Start"]):
            self.git(*cmd)
        self.fragen, self.commits = [], []

    def git(self, *args):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.org", *args], cwd=self.repo,
                              env=reparatur._ohne_git_umgebung(), capture_output=True, text=True, check=True).stdout

    def vorgang(self):
        return vorgaenge.stoerung("pruefung:tests-uni", "Die nächtliche Prüfung findet ein Problem bei „uni“", "Rot.",
                                  details="FEHLER  Tests uni\nAssertionError: 7 != 10", diagnose=True, basis=self.basis)

    def runde(self, aenderungen=GUT, **kw):
        def laufen(agent, ordner, prompt, **rest):
            self.fragen.append((prompt, rest))
            return antwort(aenderungen, **kw)

        def committen(nachricht, dateien, repo):
            self.commits.append((nachricht, dateien))
            if self.commit_scheitert:
                raise reparatur.ReparaturFehler("Prüfung rot")
        reparatur.runde(self.basis, self.fb, laufen=laufen, sperre=self.tmp / "sperre",
                        uebernahme=lambda e, freigabe_basis: reparatur.uebernehmen(e, self.repo, committen, freigabe_basis),
                        baum_anlegen=lambda i: reparatur.arbeitsbaum(i, self.repo, self.tmp / "baeume"),
                        baum_weg=lambda b: reparatur.aufraeumen(b, self.repo))
    commit_scheitert = False

    def offen(self):
        return vorgaenge.finde("pruefung:tests-uni", self.basis)

    def test_schleife_bis_zum_nachweis(self):
        self.vorgang()
        self.runde()
        (entwurf,) = freigabe.offene(basis=self.fb)
        self.assertIn("-    return x + 2\n+    return x * 2", entwurf["inhalt"])
        self.assertIn("Vorher rot, mit der Änderung grün.", entwurf["inhalt"])
        self.assertEqual((self.repo / "uni" / "rechnen.py").read_text(), CODE)  # vor der Freigabe ist nichts geändert
        self.assertEqual(list((self.tmp / "baeume").iterdir()), [])
        _, rest = self.fragen[0]
        self.assertTrue(rest["zeitgesteuert"] and rest["suchen"])
        self.assertEqual((rest["werkzeuge"], len(rest["lese_ordner"])), ([], 1))
        self.runde()  # wartet auf Jan: keine zweite Diagnose
        self.assertEqual(len(self.fragen), 1)

        freigabe.entscheide(entwurf["id"], "freigegeben", basis=self.fb, gesehen=entwurf["fingerabdruck"])
        self.runde()
        self.runde()
        self.assertEqual(len(self.commits), 1)
        self.assertIn("x * 2", (self.repo / "uni" / "rechnen.py").read_text())
        self.assertIsNotNone(self.offen())  # zu ist er erst mit der grünen Nachtprüfung

    def test_uebernahme_scheitert_alles_wie_vorher(self):
        self.vorgang()
        self.runde()
        (entwurf,) = freigabe.offene(basis=self.fb)
        freigabe.entscheide(entwurf["id"], "freigegeben", basis=self.fb, gesehen=entwurf["fingerabdruck"])
        self.commit_scheitert = True
        self.runde()
        self.assertEqual((self.repo / "uni" / "rechnen.py").read_text(), CODE)
        self.assertFalse(freigabe.erledigte(basis=self.fb)[0]["erfolgreich"])
        self.assertFalse(self.offen()["diagnose"])
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_fremde_aenderung_wird_nicht_ueberschrieben(self):
        self.vorgang()
        self.runde()
        (entwurf,) = freigabe.offene(basis=self.fb)
        freigabe.entscheide(entwurf["id"], "freigegeben", basis=self.fb, gesehen=entwurf["fingerabdruck"])
        fremd = CODE + "\n# Arbeit eines anderen Chats\n"
        (self.repo / "uni" / "rechnen.py").write_text(fremd)
        self.runde()
        self.assertEqual((self.repo / "uni" / "rechnen.py").read_text(), fremd)
        self.assertEqual(self.commits, [])

    def test_falscher_vorschlag_erreicht_jan_nicht_und_endet(self):
        self.vorgang()
        for _ in range(4):
            self.runde([{"datei": "uni/rechnen.py", "alt": "x + 2", "neu": "x + 3"}])
        self.assertEqual(freigabe.offene(basis=self.fb), [])
        self.assertEqual(len(self.fragen), reparatur.MAX_DIAGNOSEN)
        self.assertIn("weiter rot", self.fragen[1][0])  # der zweite Versuch kennt den ersten
        self.assertIn("keine sichere Reparatur", self.offen()["tun"])

    def test_wunsch_von_jan_gibt_einen_neuen_versuch(self):
        self.vorgang()
        self.runde()
        (entwurf,) = freigabe.offene(basis=self.fb)
        freigabe.entscheide(entwurf["id"], "aendern", "Bitte mit Kommentar", basis=self.fb,
                            gesehen=entwurf["fingerabdruck"])
        self.runde()
        self.assertEqual(len(freigabe.offene(basis=self.fb)), 1)
        self.assertIn("Bitte mit Kommentar", self.fragen[1][0])

    def test_abgelehnt_bleibt_abgelehnt(self):
        self.vorgang()
        self.runde()
        (entwurf,) = freigabe.offene(basis=self.fb)
        freigabe.entscheide(entwurf["id"], "abgelehnt", basis=self.fb, gesehen=entwurf["fingerabdruck"])
        self.runde()
        self.runde()
        self.assertEqual((len(self.fragen), self.offen()["diagnose"]), (1, False))

    def test_nicht_nachstellbar_fragt_claude_nicht(self):
        (self.repo / "uni" / "rechnen.py").write_text(CODE.replace("x + 2", "x * 2"))
        self.git("commit", "-qam", "schon behoben")
        self.vorgang()
        self.runde()
        self.assertEqual(self.fragen, [])
        self.assertIn("nicht nachstellbar", self.offen()["diagnosen"][0]["ausgang"])

    def test_gleich_lange_reparatur_in_derselben_sekunde(self):
        datei = self.repo / "uni" / "rechnen.py"
        zeit = datei.stat().st_mtime
        with mock.patch.dict(os.environ):
            os.environ.pop("PYTHONDONTWRITEBYTECODE", None)  # im Nachtlauf nicht gesetzt, in Claudes Shell schon
            self.assertFalse(reparatur.teil_pruefen("Tests uni", self.repo)[0])
            datei.write_text(CODE.replace("x + 2", "x * 2"))
            os.utime(datei, (zeit, zeit))
            self.assertTrue(reparatur.teil_pruefen("Tests uni", self.repo)[0])

    def test_index_eines_laufenden_commits_bleibt_unberuehrt(self):
        # 24.12.2026: Im Hook gesetzt, schrieb dieser Test seine Dateien in den Index des echten Commits
        fremd = self.tmp / "fremder-index"
        with mock.patch.dict(os.environ, {"GIT_INDEX_FILE": str(fremd), "GIT_DIR": str(self.tmp / "fremd.git")}):
            self.vorgang()
            self.runde()
            self.git("add", "-A")
        self.assertEqual(len(freigabe.offene(basis=self.fb)), 1)
        self.assertFalse(fremd.exists() or (self.tmp / "fremd.git").exists())

    def test_grenzen_eines_vorschlags(self):
        for datei, alt, neu, grund in (
                ("../x", "a", "b", "Unzulässiger Pfad"), ("/etc/passwd", "a", "b", "Unzulässiger Pfad"),
                ("pruefen.sh", "uni", "", "darf ein Vorschlag nicht"), ("uni/.env", "a", "b", "darf ein Vorschlag nicht"),
                ("shared/pflege/reparatur.py", "a", "b", "darf ein Vorschlag nicht"),
                ("uni/fehlt.py", "a", "b", "gibt es nicht"), ("uni/rechnen.py", "x", "y", "genau einmal"),
                ("uni/tests/test_rechnen.py", "doppelt(5), 10", "doppelt(5), 7", "nur ergänzt")):
            with self.assertRaisesRegex(reparatur.ReparaturFehler, grund, msg=datei):
                reparatur.pruefe([{"datei": datei, "alt": alt, "neu": neu}], self.repo)

    def test_antwort_unbrauchbar(self):
        for text in ("", "keine Ahnung", "{}", '{"ursache": "x", "fuer_jan": "y", "aenderungen": [1]}'):
            with self.assertRaises(reparatur.ReparaturFehler):
                reparatur.lies_antwort(text)

    def test_sprache(self):
        self.vorgang()
        for _ in range(2):
            self.runde([])
        self.assertEqual(sprache.pruefen(self.offen()["tun"], sprache.JAN), [])


if __name__ == "__main__":
    unittest.main()
