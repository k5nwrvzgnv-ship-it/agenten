"""Sprachregel für alle Textbausteine von uni-lernen (agentkit.sprache, Grenzen für Jan).

Geprüft wird die Nachricht so, wie die Zentrale sie zeigt: Absender fett, Kopfzeile und drei Punkte sichtbar, der
Rest zugeklappt (Signal-Filter). Inhalte der Karten (Jans Material) prüft die Zentrale zur Laufzeit nur mit Warnung."""

import unittest
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import abfrage
import eingangstest
import lernplan
import schleifen
from agentkit import sprache
from lerntexte import Nachricht

Z = ZoneInfo("Europe/Berlin")
HEUTE = date(2026, 12, 28)
JETZT = datetime(2026, 12, 28, 12, 31, tzinfo=Z)
NAMEN = {"holzschutz": "Holzschutz", "computerbasierte-planung": "Computerbasierte Planung",
         "nachhaltigkeit": "Nachhaltigkeit"}
KURZ = {"holzschutz": "Holzschutz", "computerbasierte-planung": "CP", "nachhaltigkeit": "Nachhaltigkeit"}
WOCHE = lernplan.woche_laden({"morgen": "07:30", "abend": "20:30",
                              "abfrage": {"zeiten": ["12:30", "18:00"], "module": []},
                              "lernfenster": {"mo": [["09:00", "11:30"]]}})


def wie_zentrale(text: str) -> str:
    """Kopfzeile und höchstens drei Punkte sichtbar, der Rest zugeklappt (vereinfacht wie logik.signal_html)."""
    zeilen = [z for z in text.strip().splitlines()]
    sichtbar, i = [zeilen[0]], 1
    while i < len(zeilen) and len(sichtbar) < 4:
        if zeilen[i].strip():
            if len(zeilen[i]) > 300:
                break
            sichtbar.append(zeilen[i])
        i += 1
    rest = "\n".join(zeilen[i:]).strip()
    return "<b>Uni</b>\n" + "\n".join(sichtbar) + (f"\n<blockquote expandable>{rest}</blockquote>" if rest else "")


def block(posten, modul, art, titel, beginn, minuten, nr=1, anzahl=1, status="offen", link=None, blatt=None):
    b = datetime.combine(HEUTE, beginn, Z)
    return lernplan.Block(f"20261228-{posten}-{nr}", posten, modul, art, titel, b, b + timedelta(minutes=minuten),
                          nr, anzahl, link, blatt, status)


LERNBLOCK = block("lernen-cp", "computerbasierte-planung", "lernen", "Lernen", time(11), 90, 3, 20,
                  link="https://uni.meldro.de/modul/computerbasierte-planung")
LERNBLOCK.thema = "Erzeugnisstruktur und Stücklisten"
VORTRAG = block("vortrag-vorb", "computerbasierte-planung", "vortrag", "Vortrag vorbereiten", time(13), 90, 1, 4)
VORTRAG.notiz = "Die Gliederung machst du selbst, ich gebe keine Inhalte vor."
BLOECKE = [block("et-cp", "computerbasierte-planung", "eingangstest", "Eingangstest", time(9), 30,
                 link="https://uni.meldro.de/modul/computerbasierte-planung/ueben"),
           block("vortrag", "computerbasierte-planung", "vortrag", "Vortrag üben", time(9, 40), 20, 1, 3),
           block("probe", "computerbasierte-planung", "probeklausur", "Probeklausur", time(14), 90,
                 blatt="data/lernen/computerbasierte-planung/blaetter/x.pdf")]


class TestSprache(unittest.TestCase):
    def pruefen(self, n: Nachricht | str):
        text = n.text if isinstance(n, Nachricht) else n
        self.assertEqual(sprache.pruefen(wie_zentrale(text), sprache.JAN), [], text)
        for zeile in (n.knoepfe if isinstance(n, Nachricht) else []):
            for k in zeile:
                self.assertEqual(sprache.jargon(k, sprache.JAN), [], k)

    def test_morgen(self):
        for entscheidung in (True, False):
            n, _ = schleifen.morgen_nachricht(HEUTE, HEUTE, BLOECKE, NAMEN, KURZ, {"holzschutz": (9, 14)},
                                              entscheidung, WOCHE, ["Den Kalender konnte ich nicht lesen. Der Plan "
                                                                    "beachtet deine Termine diesmal nicht."], [])
            self.pruefen(n)
        n, _ = schleifen.morgen_nachricht(HEUTE + timedelta(days=6), HEUTE, [], NAMEN, KURZ, {}, False, WOCHE, [], [])
        self.pruefen(n)
        n, _ = schleifen.morgen_nachricht(HEUTE + timedelta(days=5), HEUTE, [], NAMEN, KURZ, {}, True, WOCHE, [], [],
                                          [], ["Morgen um 11 Uhr ist mündliche Prüfung Holzschutz."])
        self.assertIn("kein Lerntag", n.text)
        self.pruefen(n)

    def test_lernbloecke_und_konflikte_mit_stunden(self):
        n, _ = schleifen.morgen_nachricht(HEUTE, HEUTE, [LERNBLOCK, VORTRAG], NAMEN, KURZ, {}, True, WOCHE, [], [])
        self.assertIn("Lernen: „Erzeugnisstruktur und Stücklisten“ (3 von 20)", n.text)
        self.assertIn("Die Gliederung machst du selbst", n.text)
        self.pruefen(n)
        for k in (lernplan.Konflikt("lernen-nh", "nachhaltigkeit", "Lernen", date(2027, 2, 8), 12, 24, 90),
                  lernplan.Konflikt("fp2", "forschungsprojekt-2", "Hausarbeit schreiben", date(2027, 2, 26), 9, 30, 90)):
            liste = []
            lernplan.konflikte_als_entscheidung(liste, [k], HEUTE, KURZ | {"forschungsprojekt-2": "FP2"})
            self.pruefen(schleifen.entscheidung_nachricht(liste[0], HEUTE, None, None, None, NAMEN))
            n, _ = schleifen.abend_nachricht(HEUTE, [], {}, [], [LERNBLOCK], [k], [], [], NAMEN, KURZ,
                                             "Heute gelaufen: nichts.", [])
            self.pruefen(n)

    def test_konflikt_mit_pruefung(self):
        hs = lernplan.pruefungen_laden({"module": {"holzschutz": {"pruefungen": [
            {"id": "hs-m", "art": "mündliche Prüfung", "beginn": "2027-01-28T11:00"}]}}})["holzschutz"][0]
        k = lernplan.Konflikt("lernen-holzschutz", "holzschutz", "Lernen", date(2027, 1, 26), 18, 27, 90)
        liste = []
        e = lernplan.konflikte_als_entscheidung(liste, [k], HEUTE, KURZ, lambda _k: hs)[0]
        for tag in (HEUTE, date(2027, 1, 21), date(2027, 1, 22)):
            self.pruefen(schleifen.entscheidung_nachricht(e, tag, None, None, None, NAMEN))
        for antwort, zu_spaet in ((lernplan.SOMMER, False), (lernplan.ANTRETEN_PASST, False),
                                  (lernplan.ANTRETEN_PASST, True), (lernplan.MORGEN_NOCHMAL, False)):
            self.pruefen(schleifen.antwort_nachricht(e, antwort, HEUTE, hs, "nichts.", "um 10:15 Uhr Lernen CP.",
                                                     "Holzschutz", date(2027, 5, 17), zu_spaet))

    def test_entscheidungen(self):
        p = lernplan.pruefungen_laden({"module": {"holzschutz": {"pruefungen": [
            {"id": "hs-m", "art": "mündliche Prüfung", "beginn": "2027-01-28T11:00"}]},
            "praxis-modul": {"pruefungen": [{"id": "pm", "art": "Klausur", "beginn": "2027-02-18"}]}}})
        hs, pm = p["holzschutz"][0], p["praxis-modul"][0]
        e = {"id": "antreten-hs-m", "art": "antreten", "knoepfe": [lernplan.ANTRETEN, lernplan.ABMELDEN,
                                                                   lernplan.MORGEN_NOCHMAL]}
        tag = date(2027, 1, 19)
        for messung in ((41, 60), (45, 60), (2, 4), None):
            self.pruefen(schleifen.entscheidung_nachricht(e, tag, hs, messung, 0.7, NAMEN))
        self.pruefen(schleifen.entscheidung_nachricht(e, date(2027, 2, 9), pm, None, 0.7, {"praxis-modul": "Praxis-Modul"}))
        proben = [("Mündliche Probe", date(2027, 1, 13), "50 bis 60 %", 0.55), ("Vortrag üben", date(2027, 1, 15),
                                                                                 "9:30 bis 10:30", None)]
        for p in (proben[:1], proben, proben * 2):
            self.pruefen(schleifen.entscheidung_nachricht(e, tag, hs, (41, 60), 0.7, NAMEN, p))
        for art in lernplan.ERGEBNISSE:
            frage = lernplan.ergebnis_erfragen([], BLOECKE[2], art, HEUTE)
            self.pruefen(schleifen.entscheidung_nachricht(frage, HEUTE, None, None, None, NAMEN))
            self.pruefen(schleifen.antwort_nachricht(frage, frage["knoepfe"][0], HEUTE, None, "nichts.",
                                                     "um 10:15 Uhr Lernen CP."))
        letzte = schleifen.entscheidung_nachricht(e, date(2027, 1, 21), hs, (41, 60), 0.7, NAMEN)
        self.assertNotIn(lernplan.MORGEN_NOCHMAL, letzte.knoepfe[0])  # am Fristtag kein Aufschub mehr
        frage = {"id": "nh", "art": "frage", "frage": "Ist Nachhaltigkeit mit der Prüfung am 09.02. dieses Semester "
                 "dabei?", "warum": "Davon hängt ab, ob ich für Nachhaltigkeit Karten und Lernblöcke plane.",
                 "frist": "2027-01-31", "knoepfe": ["Ja, dabei", "Nein, später"]}
        self.pruefen(schleifen.entscheidung_nachricht(frage, HEUTE, None, None, None, NAMEN))
        ziel = {"id": "z", "art": "frage", "frage": "Ab welcher Trefferquote trittst du zu einer Prüfung an? "
                "Vorschlag: 70 %.", "warum": "Vor jeder Abmeldefrist vergleiche ich deine gemessene Quote mit diesem "
                "Wert.", "frist": "2027-01-18", "knoepfe": ["70 % passt", "60 %", "80 %"]}
        self.pruefen(schleifen.entscheidung_nachricht(ziel, HEUTE, None, None, None, NAMEN))
        k = lernplan.Konflikt("cp-vortrag", "computerbasierte-planung", "Vortrag üben", date(2027, 1, 25), 2, 3)
        liste = []
        lernplan.konflikte_als_entscheidung(liste, [k], HEUTE)
        self.pruefen(schleifen.entscheidung_nachricht(liste[0], HEUTE, None, None, None, NAMEN))
        for antwort in (lernplan.ABMELDEN, lernplan.ANTRETEN, lernplan.MORGEN_NOCHMAL):
            for nachfrage in (False, True):
                self.pruefen(schleifen.antwort_nachricht(e, antwort, tag, hs, "1 Entscheidung und 1 Entwurf.",
                                                         "um 9 Uhr Vortrag üben CP, 20 Minuten.", nachfrage=nachfrage))
        nach = lernplan.abmeldung_nachfragen([], "holzschutz", "Holzschutz", date(2027, 1, 21), tag)
        for heute in (tag + timedelta(days=1), date(2027, 1, 21)):
            self.pruefen(schleifen.entscheidung_nachricht(nach, heute, None, None, None, NAMEN))

    def test_abend_und_bloecke(self):
        bloecke = [BLOECKE[0], BLOECKE[1], block("probe", "computerbasierte-planung", "probeklausur", "Probeklausur",
                                                 time(14), 90, status="erledigt")]
        test = {"beantwortet": 18, "treffer": 11}
        k = lernplan.Konflikt("cp-vortrag", "computerbasierte-planung", "Vortrag üben", date(2027, 1, 25), 2, 3)
        n, _ = schleifen.abend_nachricht(
            HEUTE, bloecke, {"holzschutz": (9, 14), "computerbasierte-planung": (6, 8)},
            [("holzschutz", test)], BLOECKE, [k], [{"frage": "Ist Nachhaltigkeit dabei?"}], ["Mail an Herrn Baier"],
            NAMEN, KURZ, "Heute gelaufen: Plan am Morgen, 2 Abfragen und Rückblick. Ohne Ausfall: 3 Tage am Stück.",
            [])
        self.pruefen(n)
        n, _ = schleifen.abend_nachricht(HEUTE, [], {}, [], [], [], [], [], NAMEN, KURZ, "Heute gelaufen: nichts.", [])
        self.pruefen(n)
        for wartet in ("nichts.", schleifen.wartet_text(1, 2, 1), schleifen.wartet_text(0, 0, 3)):
            n, _ = schleifen.block_nachricht(BLOECKE[1], BLOECKE, KURZ, wartet,
                                             schleifen.naechstes_text(JETZT, WOCHE, BLOECKE, KURZ, [time(18)]))
            self.pruefen(n)

    def test_abfrage_und_test(self):
        s = {"erledigt": 14, "richtig": 9, "je_modul": {"holzschutz": [8, 6], "computerbasierte-planung": [6, 3]}}
        self.pruefen(abfrage.bilanz(s, NAMEN, "nichts.", "Rückblick um 20:30 Uhr."))
        self.pruefen("In Ordnung, ich frage um 13:35 Uhr wieder.")
        fragen = [{"typ": "karte"}] * 20 + [{"typ": "muendlich"}] * 4
        for name in NAMEN.values():
            self.pruefen(eingangstest.einladung(name, fragen))
        themen = [{"id": "a", "titel": "Fäuletypen", "score": 5, "treffer": 1, "gesamt": 3},
                  {"id": "b", "titel": "Gebrauchsklassen und Dauerhaftigkeit", "score": 5, "treffer": 2, "gesamt": 3}]
        for grund in ("fertig", "abgebrochen", "zeit_um"):
            e = {"beantwortet": 18, "geplant": 24, "treffer": 11, "quote": 0.61, "grund": grund, "themen": themen,
                 "schwaechste": ["a", "b"]}
            self.pruefen(eingangstest.ergebnis_nachricht(e, "CP", "1 Entscheidung.", "Karten um 18 Uhr."))
        self.pruefen(eingangstest.ergebnis_nachricht({"beantwortet": 0, "geplant": 24}, "Holzschutz", "nichts.",
                                                     "Rückblick um 20:30 Uhr."))

    def test_feste_saetze(self):
        for text in ("Gerade ist keine Karte fällig. Die nächste Abfrage kommt zur gewohnten Zeit.",
                     "Deine Antwort konnte ich keinem Knopf zuordnen. Hier die Frage noch einmal.",
                     "Deinen Klick konnte ich nicht verarbeiten. Einzelheiten am PC.",
                     "Für Holzschutz habe ich keine Karten für einen Eingangstest.",
                     "Bitte bewerte mit einem der Knöpfe.",
                     "Zu einem Modul kommen die Karten erst nach seinem Eingangstest.",
                     "Karten zu einem Thema kommen erst, wenn seine Grundlage sitzt.",
                     "Dazu läuft gerade keine Frage mehr. Meintest du etwas anderes, geht es über das Menü.",
                     schleifen.schleifen_text({"tage": {"2026-12-28": {"morgen": "07:30", "abfrage": ["12:30"]}}},
                                              HEUTE),
                     schleifen.schleifen_text({}, HEUTE, lernplan.woche_laden({
                         "morgen": "08:00", "abend": "20:30", "lernfenster": {},
                         "abfrage": {"zeiten": ["10:00"], "tage": ["di"], "module": []}}))):
            self.pruefen(text)

    def test_plan_aendern(self):
        for tag in (HEUTE, HEUTE + timedelta(days=1)):
            n, wahl = schleifen.aendern_frage(tag, HEUTE, {"holzschutz": "Holzschutz"})
            self.pruefen(n)
            self.assertEqual(wahl["Zuerst Holzschutz"], {"zuerst": "holzschutz"})

    def test_knoepfe_passen(self):
        lang = block("x", "computerbasierte-planung", "schreiben", "Hausarbeit schreiben mit sehr langem Titel",
                     time(9), 30)
        knoepfe, zuordnung = schleifen.plan_knoepfe([lang, *BLOECKE], KURZ)
        self.assertTrue(all(len(k[0]) <= 40 for k in knoepfe))
        self.assertEqual(len(zuordnung), 4)


if __name__ == "__main__":
    unittest.main()
