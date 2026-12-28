import json
import tempfile
import unittest
from pathlib import Path

from agentkit import _ablage, auftraege, ereignis, freigabe


def freigeben(eid, basis):
    """Wie die Telegram-Zentrale: Fingerabdruck des angezeigten Entwurfs mitgeben."""
    angezeigt = next(e for e in freigabe.offene(basis=basis) if e["id"] == eid)
    return freigabe.entscheide(eid, "freigegeben", gesehen=angezeigt["fingerabdruck"], basis=basis)


class TestFreigabe(unittest.TestCase):
    def setUp(self):
        self.basis = Path(tempfile.mkdtemp())

    def test_ablauf_freigeben(self):
        eid = freigabe.neuer_entwurf("uni", "Mail an Prof", "Hallo ...", typ="mail",
                                     daten={"an": "prof@example.org"}, basis=self.basis)
        offen = freigabe.offene("uni", basis=self.basis)
        self.assertEqual([e["id"] for e in offen], [eid])
        self.assertEqual(offen[0]["daten"], {"an": "prof@example.org"})
        self.assertEqual(freigabe.offene("einkauf", basis=self.basis), [])

        ergebnis = freigeben(eid, self.basis)
        self.assertEqual(ergebnis["status"], "freigegeben")
        self.assertEqual(freigabe.offene(basis=self.basis), [])
        self.assertEqual(freigabe.erledigte("uni", basis=self.basis)[0]["status"], "freigegeben")
        # keine Reste (temporäre Dateien) übrig
        self.assertEqual(sorted(p.name for p in (self.basis / "erledigt").iterdir()), [f"{eid}.json"])

    def test_nicht_doppelt_entscheiden(self):
        eid = freigabe.neuer_entwurf("uni", "t", "i", basis=self.basis)
        freigabe.entscheide(eid, "abgelehnt", "passt nicht", basis=self.basis)
        with self.assertRaises(freigabe.FreigabeFehler):
            freigabe.entscheide(eid, "freigegeben", gesehen="0" * 64, basis=self.basis)

    def test_aendern_braucht_kommentar_und_vorgaenger(self):
        eid = freigabe.neuer_entwurf("uni", "t", "i", basis=self.basis)
        with self.assertRaises(freigabe.FreigabeFehler):
            freigabe.entscheide(eid, "aendern", basis=self.basis)
        freigabe.entscheide(eid, "aendern", "kürzer bitte", basis=self.basis)
        neu = freigabe.neuer_entwurf("uni", "t", "kurz", vorgaenger=eid, basis=self.basis)
        self.assertEqual(freigabe.offene(basis=self.basis)[0]["vorgaenger"], eid)
        self.assertNotEqual(neu, eid)

    def test_anzeige_zentrale_oder_gruppe(self):
        eid = freigabe.neuer_entwurf("uni", "t", "i", basis=self.basis)
        gid = freigabe.neuer_entwurf("fehlstellenscan", "t", "i", typ="mail", anzeige="gruppe", basis=self.basis)
        offen = {e["id"]: e for e in freigabe.offene(basis=self.basis)}
        self.assertTrue(freigabe.in_der_zentrale(offen[eid]))
        self.assertFalse(freigabe.in_der_zentrale(offen[gid]))
        self.assertTrue(freigabe.in_der_zentrale({"id": "alt"}))  # ältere Einträge ohne Feld
        with self.assertRaises(freigabe.FreigabeFehler):
            freigabe.neuer_entwurf("uni", "t", "i", anzeige="irgendwo", basis=self.basis)

    def test_ungueltige_eingaben(self):
        with self.assertRaises(freigabe.FreigabeFehler):
            freigabe.entscheide("../../etc/passwd", "freigegeben", basis=self.basis)
        with self.assertRaises(freigabe.FreigabeFehler):
            freigabe.neuer_entwurf("Uni/../x", "t", "i", basis=self.basis)
        eid = freigabe.neuer_entwurf("uni", "t", "i", basis=self.basis)
        with self.assertRaises(freigabe.FreigabeFehler):
            freigabe.entscheide(eid, "vielleicht", basis=self.basis)


class TestAusfuehrung(unittest.TestCase):
    def setUp(self):
        self.basis = Path(tempfile.mkdtemp())

    def test_freigeben_ohne_oder_mit_falschem_fingerabdruck(self):
        eid = freigabe.neuer_entwurf("uni", "t", "i", basis=self.basis)
        with self.assertRaises(freigabe.FreigabeFehler):
            freigabe.entscheide(eid, "freigegeben", basis=self.basis)
        with self.assertRaises(freigabe.FreigabeFehler):
            freigabe.entscheide(eid, "freigegeben", gesehen="0" * 64, basis=self.basis)
        self.assertEqual(len(freigabe.offene(basis=self.basis)), 1)

    def test_entwurf_nach_anzeige_veraendert(self):
        eid = freigabe.neuer_entwurf("uni", "t", "Original", basis=self.basis)
        alter_abdruck = freigabe.offene(basis=self.basis)[0]["fingerabdruck"]
        pfad = self.basis / "offen" / f"{eid}.json"
        daten = json.loads(pfad.read_text())
        daten["inhalt"] = "Heimlich geändert"
        pfad.write_text(json.dumps(daten))
        with self.assertRaises(freigabe.FreigabeFehler):
            freigabe.entscheide(eid, "freigegeben", gesehen=alter_abdruck, basis=self.basis)

    def test_ablauf_genau_einmal(self):
        eid = freigabe.neuer_entwurf("posteingang", "Antwort", "Hallo", typ="mail", basis=self.basis)
        freigeben(eid, self.basis)
        self.assertEqual([e["id"] for e in freigabe.zur_ausfuehrung("posteingang", basis=self.basis)], [eid])

        entwurf = freigabe.ausfuehrung_beginnen(eid, basis=self.basis)
        self.assertEqual(entwurf["inhalt"], "Hallo")
        self.assertEqual(freigabe.zur_ausfuehrung(basis=self.basis), [])
        self.assertEqual([e["id"] for e in freigabe.unklare(basis=self.basis)], [eid])
        with self.assertRaises(freigabe.FreigabeFehler):
            freigabe.ausfuehrung_beginnen(eid, basis=self.basis)

        fertig = freigabe.ausfuehrung_abschliessen(eid, "Mail gesendet", basis=self.basis)
        self.assertTrue(fertig["erfolgreich"])
        self.assertEqual(freigabe.unklare(basis=self.basis), [])
        with self.assertRaises(freigabe.FreigabeFehler):
            freigabe.ausfuehrung_abschliessen(eid, "nochmal", basis=self.basis)

    def test_ereignisse_der_freigabe(self):
        eid = freigabe.neuer_entwurf("posteingang", "Antwort", "Hallo", typ="mail", basis=self.basis)
        freigeben(eid, self.basis)
        freigabe.ausfuehrung_beginnen(eid, basis=self.basis)
        freigabe.ausfuehrung_abschliessen(eid, "Mail gesendet", basis=self.basis)
        ev = ereignis.lesen(ordner=self.basis / "ereignisse")
        self.assertEqual([e["typ"] for e in ev], ["freigabe.wartet", "freigabe.entschieden",
                                                   "freigabe.ausfuehrung_begonnen", "freigabe.ausgefuehrt"])
        self.assertEqual({e["agent"] for e in ev}, {"posteingang"})
        self.assertEqual({e["daten"]["freigabe"] for e in ev}, {eid})
        self.assertEqual(ev[1]["daten"]["status"], "freigegeben")
        self.assertNotIn("Hallo", json.dumps(ev))

    def test_abgelehnt_wird_nicht_ausgefuehrt(self):
        eid = freigabe.neuer_entwurf("uni", "t", "i", basis=self.basis)
        freigabe.entscheide(eid, "abgelehnt", basis=self.basis)
        self.assertEqual(freigabe.zur_ausfuehrung(basis=self.basis), [])
        with self.assertRaises(freigabe.FreigabeFehler):
            freigabe.ausfuehrung_beginnen(eid, basis=self.basis)

    def test_nach_freigabe_veraendert(self):
        eid = freigabe.neuer_entwurf("uni", "t", "i", basis=self.basis)
        freigeben(eid, self.basis)
        pfad = self.basis / "erledigt" / f"{eid}.json"
        daten = json.loads(pfad.read_text())
        daten["daten"] = {"an": "jemand-anderes@example.org"}
        pfad.write_text(json.dumps(daten))
        with self.assertRaises(freigabe.FreigabeFehler):
            freigabe.ausfuehrung_beginnen(eid, basis=self.basis)

    def kauf(self, betrag):
        daten = {} if betrag is None else {"betrag_euro": betrag}
        eid = freigabe.neuer_entwurf("einkauf", "Buch", "Link ...", typ="kauf", daten=daten, basis=self.basis)
        freigeben(eid, self.basis)
        return eid

    def test_kauf_limit(self):
        ok = self.kauf(19.99)
        with self.assertRaises(freigabe.FreigabeFehler):  # kein Limit gesetzt
            freigabe.ausfuehrung_beginnen(ok, kauf_limit_euro="", basis=self.basis)
        self.assertEqual(freigabe.ausfuehrung_beginnen(ok, kauf_limit_euro="20,00", basis=self.basis)["id"], ok)
        for betrag in (25, None, "viel", 0):
            eid = self.kauf(betrag)
            with self.assertRaises(freigabe.FreigabeFehler):
                freigabe.ausfuehrung_beginnen(eid, kauf_limit_euro="20", basis=self.basis)
            self.assertIn(eid, [e["id"] for e in freigabe.zur_ausfuehrung(basis=self.basis)])


class TestAuftraege(unittest.TestCase):
    def setUp(self):
        self.basis = Path(tempfile.mkdtemp())

    def test_ereignisse_der_auftraege(self):
        agenten = Path(tempfile.mkdtemp())
        a = auftraege.neuer_auftrag("uni", "Geheimer Text", quelle="knopf", basis=self.basis, agenten_dir=agenten)
        auftraege.abschliessen(a, "Fertig", status="fehlgeschlagen", basis=self.basis, agenten_dir=agenten)
        ev = ereignis.lesen(ordner=self.basis / "ereignisse")
        self.assertEqual([(e["typ"], e["agent"], e["auftrag"]) for e in ev],
                         [("auftrag.angelegt", "uni", a), ("auftrag.abgeschlossen", "uni", a)])
        self.assertEqual((ev[0]["daten"]["quelle"], ev[1]["daten"]["status"]), ("knopf", "fehlgeschlagen"))
        self.assertNotIn("Geheim", json.dumps(ev))

    def test_ablauf(self):
        a1 = auftraege.neuer_auftrag("einkauf", "Geschenk für Mama", basis=self.basis)
        a2 = auftraege.neuer_auftrag("uni", "Fristen prüfen", basis=self.basis)
        self.assertEqual([a["id"] for a in auftraege.neue("einkauf", basis=self.basis)], [a1])
        self.assertEqual(len(auftraege.neue(basis=self.basis)), 2)

        auftraege.abschliessen(a1, "3 Vorschläge in Freigabe", basis=self.basis)
        self.assertEqual([a["id"] for a in auftraege.neue(basis=self.basis)], [a2])
        fertig = auftraege.erledigte("einkauf", basis=self.basis)[0]
        self.assertEqual((fertig["status"], fertig["ergebnis"]), ("erledigt", "3 Vorschläge in Freigabe"))
        with self.assertRaises(auftraege.AuftragFehler):
            auftraege.abschliessen(a1, basis=self.basis)

    def test_modus(self):
        a1 = auftraege.neuer_auftrag("uni", "Kapitel 3", basis=self.basis)
        a2 = auftraege.neuer_auftrag("uni", "Kapitel 4", modus="lernen", basis=self.basis)
        modi = {a["id"]: a["modus"] for a in auftraege.neue(basis=self.basis)}
        self.assertEqual(modi, {a1: "erledigen", a2: "lernen"})
        with self.assertRaises(auftraege.AuftragFehler):
            auftraege.neuer_auftrag("uni", "x", modus="halbautomatisch", basis=self.basis)

    def test_antwort_auf_meldung_mit_dienst(self):
        mid = "20261020-120000-uni-abcdef"
        a1 = auftraege.neuer_auftrag("uni", "Kapitel 3", basis=self.basis)
        a2 = auftraege.neuer_auftrag("uni", "Hingehen", quelle="knopf", meldung=mid, dienst="uni-lernen",
                                     basis=self.basis)
        self.assertEqual({a["id"] for a in auftraege.neue("uni", basis=self.basis)}, {a1, a2})
        self.assertEqual([a["id"] for a in auftraege.neue("uni", basis=self.basis, dienst=None)], [a1])
        lern = auftraege.neue("uni", basis=self.basis, dienst="uni-lernen")
        self.assertEqual([(a["id"], a["meldung"], a["quelle"]) for a in lern], [(a2, mid, "knopf")])
        with self.assertRaises(auftraege.AuftragFehler):
            auftraege.neuer_auftrag("uni", "x", meldung="../x", basis=self.basis)
        with self.assertRaises(auftraege.AuftragFehler):
            auftraege.neuer_auftrag("uni", "x", dienst="einkauf", basis=self.basis)

    def test_antwort_setzt_sitzung_fort(self):
        a1 = auftraege.neuer_auftrag("uni", "Kapitel 3", modus="lernen", basis=self.basis)
        auftraege.abschliessen(a1, "Erste Frage an Jan", sitzung="s-1", basis=self.basis)
        alt = auftraege.erledigter(a1, basis=self.basis)
        self.assertEqual(alt["sitzung"], "s-1")
        a2 = auftraege.neuer_auftrag("uni", "Meine Antwort", modus=alt["modus"], bezug=a1,
                                     sitzung=alt["sitzung"], basis=self.basis)
        neu = auftraege.neue(basis=self.basis)[0]
        self.assertEqual((neu["id"], neu["bezug"], neu["sitzung"]), (a2, a1, "s-1"))
        with self.assertRaises(auftraege.AuftragFehler):
            auftraege.erledigter(a2, basis=self.basis)  # noch offen

    def test_fehlgeschlagen_und_bezug(self):
        eid = freigabe.neuer_entwurf("uni", "t", "i", basis=self.basis / "f")
        aid = auftraege.neuer_auftrag("uni", "anders formulieren", bezug=eid, basis=self.basis)
        self.assertEqual(auftraege.neue(basis=self.basis)[0]["bezug"], eid)
        with self.assertRaises(auftraege.AuftragFehler):
            auftraege.abschliessen(aid, status="halb", basis=self.basis)
        self.assertEqual(auftraege.abschliessen(aid, "Timeout", "fehlgeschlagen", basis=self.basis)["status"],
                         "fehlgeschlagen")

    def test_zurueckziehen(self):
        aid = auftraege.neuer_auftrag("uni", "t", basis=self.basis)
        self.assertFalse(auftraege.zurueckgezogen(aid, self.basis))
        a = auftraege.zurueckziehen(aid, "Lia will es nicht mehr", basis=self.basis)
        self.assertEqual((a["status"], a["ergebnis"]), ("zurueckgezogen", "Lia will es nicht mehr"))
        self.assertTrue(auftraege.zurueckgezogen(aid, self.basis))
        self.assertEqual(auftraege.neue(basis=self.basis), [])
        # spätes Abschließen des Agenten und zweites Zurückziehen ändern nichts
        self.assertEqual(auftraege.abschliessen(aid, "fertig", basis=self.basis)["status"], "zurueckgezogen")
        self.assertEqual(auftraege.zurueckziehen(aid, basis=self.basis)["ergebnis"], "Lia will es nicht mehr")
        fertig = auftraege.neuer_auftrag("uni", "t", basis=self.basis)
        auftraege.abschliessen(fertig, "ok", basis=self.basis)
        with self.assertRaises(auftraege.AuftragFehler):
            auftraege.zurueckziehen(fertig, basis=self.basis)

    def test_daten_und_zurueckgezogen(self):
        aid = auftraege.neuer_auftrag("uni", "kürzer", basis=self.basis)
        a = auftraege.abschliessen(aid, "", "zurueckgezogen", daten={"gestoppt": True}, basis=self.basis)
        self.assertEqual((a["status"], a["daten"]), ("zurueckgezogen", {"gestoppt": True}))
        aid = auftraege.neuer_auftrag("uni", "x", basis=self.basis)
        self.assertNotIn("daten", auftraege.abschliessen(aid, "ok", basis=self.basis))
        auftraege.daten_setzen(aid, {"stand": "gestoppt"}, basis=self.basis)
        self.assertEqual(auftraege.erledigter(aid, basis=self.basis)["daten"], {"stand": "gestoppt"})

    def test_dateien_kommen_in_den_agent_ordner(self):
        agenten = self.basis / "agenten"
        (agenten / "uni").mkdir(parents=True)
        eingang = self.basis / "eingang"
        (eingang / "1").mkdir(parents=True)
        (eingang / "2").mkdir()
        a = eingang / "1" / "Skript.pdf"
        b = eingang / "2" / "Skript.pdf"  # gleicher Name
        a.write_text("A")
        b.write_text("B")
        aid = auftraege.neuer_auftrag("uni", "Fasse zusammen", dateien=[a, b], basis=self.basis,
                                      agenten_dir=agenten)
        auftrag = auftraege.neue(basis=self.basis)[0]
        erwartet = [f"data/eingang/{aid}/Skript.pdf", f"data/eingang/{aid}/Skript-2.pdf"]
        self.assertEqual(auftrag["dateien"], erwartet)
        self.assertEqual([(agenten / "uni" / p).read_text() for p in erwartet], ["A", "B"])
        self.assertFalse(a.exists() or b.exists())
        self.assertTrue(auftrag["text"].startswith("Fasse zusammen\n\nAngehängte Dateien"))
        self.assertIn(f"- data/eingang/{aid}/Skript-2.pdf", auftrag["text"])

    def test_ohne_dateien_bleibt_text_gleich(self):
        auftraege.neuer_auftrag("uni", "Fristen", basis=self.basis, agenten_dir=self.basis / "fehlt")
        auftrag = auftraege.neue(basis=self.basis)[0]
        self.assertEqual((auftrag["text"], auftrag["dateien"]), ("Fristen", []))

    def test_dateien_ohne_agent_ordner(self):
        datei = self.basis / "x.pdf"
        datei.write_text("x")
        with self.assertRaises(auftraege.AuftragFehler):
            auftraege.neuer_auftrag("uni", "x", dateien=[datei], basis=self.basis,
                                    agenten_dir=self.basis / "fehlt")
        self.assertTrue(datei.exists())
        self.assertEqual(auftraege.neue(basis=self.basis), [])

    def test_ergebnis_dateien(self):
        agenten = self.basis / "agenten"
        (agenten / "dokumente" / "data" / "ausgang").mkdir(parents=True)
        datei = agenten / "dokumente" / "data" / "ausgang" / "Bericht.docx"
        datei.write_text("x")
        aid = auftraege.neuer_auftrag("dokumente", "Bericht", basis=self.basis)
        a = auftraege.abschliessen(aid, "fertig", dateien=[datei], basis=self.basis, agenten_dir=agenten)
        self.assertEqual(a["ergebnis_dateien"], ["data/ausgang/Bericht.docx"])
        aid = auftraege.neuer_auftrag("dokumente", "ohne", basis=self.basis)
        self.assertEqual(auftraege.abschliessen(aid, basis=self.basis)["ergebnis_dateien"], [])

    def test_ergebnis_dateien_unzulaessig(self):
        agenten = self.basis / "agenten"
        (agenten / "dokumente").mkdir(parents=True)
        (agenten / "dokumente" / ".env").write_text("GEHEIM=1")
        (agenten / "uni").mkdir()
        (agenten / "uni" / "x.txt").write_text("x")
        aid = auftraege.neuer_auftrag("dokumente", "t", basis=self.basis)
        for datei in [".env", "../uni/x.txt", agenten / "uni" / "x.txt", "fehlt.docx", "/etc/passwd"]:
            with self.subTest(datei=datei), self.assertRaises(auftraege.AuftragFehler):
                auftraege.abschliessen(aid, dateien=[datei], basis=self.basis, agenten_dir=agenten)
        self.assertEqual([a["id"] for a in auftraege.neue(basis=self.basis)], [aid])  # bleibt offen


class TestWeitergabe(unittest.TestCase):
    CFG = {"weitergabe": {"uni": ["dokumente"]}}

    def setUp(self):
        self.basis = Path(tempfile.mkdtemp())
        self.agenten = self.basis / "agenten"
        for a in ("uni", "dokumente", "einkauf"):
            (self.agenten / a).mkdir(parents=True)

    def weitergeben(self, von="uni", an="dokumente", aus_auftrag=None, dateien=None):
        return auftraege.weitergeben(von, an, "Zusammenfassung als PDF", aus_auftrag, dateien=dateien,
                                     cfg=self.CFG, basis=self.basis, agenten_dir=self.agenten)

    def test_ablauf(self):
        jan = auftraege.neuer_auftrag("uni", "Transkript aufbereiten", basis=self.basis)
        aid = self.weitergeben(aus_auftrag=jan)
        a = auftraege.neue("dokumente", basis=self.basis)[0]
        self.assertEqual((a["id"], a["von"], a["aus_auftrag"], a["quelle"], a["modus"], a["dienst"]),
                         (aid, "uni", jan, "agent:uni", "erledigen", None))
        self.assertIsNone(auftraege.neue("uni", basis=self.basis)[0]["von"])  # Jans Auftrag

    def test_nur_erlaubte_paare(self):
        for von, an in [("dokumente", "uni"), ("uni", "einkauf"), ("uni", "uni"), ("Uni", "dokumente")]:
            with self.subTest(von=von, an=an), self.assertRaises(auftraege.AuftragFehler):
                self.weitergeben(von, an)
        with self.assertRaises(auftraege.AuftragFehler):
            auftraege.weitergeben("uni", "dokumente", "x", None, cfg={}, basis=self.basis, agenten_dir=self.agenten)
        self.assertEqual(auftraege.neue(basis=self.basis), [])

    def test_nachbesserung_erbt_vom_bezug(self):
        cfg = {"weitergabe": {"schnell": ["unterricht", "feedback"]}}
        for a in ("schnell", "unterricht", "feedback"):
            (self.agenten / a).mkdir()
        alt = auftraege.neuer_auftrag("unterricht", "Arbeitsblatt Kant", quelle="portal-material", sitzung="s1",
                                      ort="reihe-1", art="arbeitsblatt", felder={"thema": "Kant"}, basis=self.basis)
        auftraege.abschliessen(alt, "fertig", sitzung="s1", basis=self.basis)  # Sitzung des Laufs
        aid = auftraege.weitergeben("schnell", "unterricht", "Ganz neu mit Quellen", None, cfg=cfg, basis=self.basis,
                                    agenten_dir=self.agenten, bezug=alt, nachbesserung=True, still=True)
        a = auftraege.neue("unterricht", basis=self.basis)[0]
        self.assertEqual((a["id"], a["von"], a["bezug"], a["quelle"], a["sitzung"], a["ort"], a["art"], a["felder"],
                          a["still"]),
                         (aid, "schnell", alt, "portal-material", "s1", "reihe-1", "arbeitsblatt", {"thema": "Kant"},
                          True))
        with self.assertRaises(auftraege.AuftragFehler):  # nur an den Agenten des Bezugs
            auftraege.weitergeben("schnell", "feedback", "x", None, cfg=cfg, basis=self.basis,
                                  agenten_dir=self.agenten, bezug=alt, nachbesserung=True)
        with self.assertRaises(auftraege.AuftragFehler):  # ohne Bezug keine Nachbesserung
            auftraege.weitergeben("schnell", "unterricht", "x", None, cfg=cfg, basis=self.basis,
                                  agenten_dir=self.agenten, nachbesserung=True)
        for falsch in ["20261022-120000-uni-abcdef", "../x"]:
            with self.subTest(bezug=falsch), self.assertRaises(auftraege.AuftragFehler):
                auftraege.weitergeben("schnell", "unterricht", "x", None, cfg=cfg, basis=self.basis,
                                      agenten_dir=self.agenten, bezug=falsch)

    def test_feedback_mit_bezug_quelle_und_feldern(self):
        cfg = {"weitergabe": {"schnell": ["feedback"]}}
        for a in ("schnell", "unterricht", "feedback"):
            (self.agenten / a).mkdir()
        alt = auftraege.neuer_auftrag("unterricht", "Arbeitsblatt", basis=self.basis)
        auftraege.weitergeben("schnell", "feedback", "Aufgabe 2 einfacher", None, cfg=cfg, basis=self.basis,
                              agenten_dir=self.agenten, bezug=alt, quelle="feedback",
                              felder={"feedback_modus": "nur_lernen"}, still=True)
        a = auftraege.neue("feedback", basis=self.basis)[0]
        self.assertEqual((a["bezug"], a["quelle"], a["felder"], a["still"], a["sitzung"]),
                         (alt, "feedback", {"feedback_modus": "nur_lernen"}, True, None))
        with self.assertRaises(auftraege.AuftragFehler):
            auftraege.weitergeben("schnell", "feedback", "x", None, cfg=cfg, basis=self.basis,
                                  agenten_dir=self.agenten, felder={"a": 1})

    def test_ohne_neue_angaben_wie_bisher(self):
        self.weitergeben()
        a = auftraege.neue("dokumente", basis=self.basis)[0]
        self.assertNotIn("still", a)
        self.assertNotIn("felder", a)

    def test_keine_kette(self):
        aid = self.weitergeben()
        cfg = {"weitergabe": {"dokumente": ["uni"]}}
        with self.assertRaises(auftraege.AuftragFehler):
            auftraege.weitergeben("dokumente", "uni", "zurück", aid, cfg=cfg, basis=self.basis,
                                  agenten_dir=self.agenten)
        auftraege.abschliessen(aid, basis=self.basis)  # auch abgeschlossen nicht
        with self.assertRaises(auftraege.AuftragFehler):
            auftraege.weitergeben("dokumente", "uni", "zurück", aid, cfg=cfg, basis=self.basis,
                                  agenten_dir=self.agenten)
        for falsch in ["20261022-120000-uni-abcdef", "../x"]:  # unbekannt, ungültig
            with self.subTest(aus_auftrag=falsch), self.assertRaises(auftraege.AuftragFehler):
                self.weitergeben(aus_auftrag=falsch)

    def test_dateien_werden_kopiert(self):
        quelle = self.agenten / "uni" / "data" / "kurse" / "notizen.md"
        quelle.parent.mkdir(parents=True)
        quelle.write_text("Inhalt")
        aid = self.weitergeben(dateien=["data/kurse/notizen.md"])
        a = auftraege.neue(basis=self.basis)[0]
        self.assertEqual(a["dateien"], [f"data/eingang/{aid}/notizen.md"])
        self.assertEqual((self.agenten / "dokumente" / a["dateien"][0]).read_text(), "Inhalt")
        self.assertTrue(quelle.exists())  # uni behält seine Datei
        self.assertIn("Angehängte Dateien von uni", a["text"])

    def test_neuer_auftrag_mit_absender_fuer_andere_instanz(self):
        datei = Path(tempfile.mkdtemp()) / "Vorlage.docx"
        datei.write_text("x")
        (self.agenten / "unterricht").mkdir(exist_ok=True)
        aid = auftraege.neuer_auftrag("unterricht", "Arbeitsblatt", quelle="portal-material", dateien=[datei],
                                      basis=self.basis, agenten_dir=self.agenten, absender="Lia")
        a = auftraege.neue(basis=self.basis)[0]
        self.assertEqual(a["dateien"], [f"data/eingang/{aid}/Vorlage.docx"])
        self.assertIn("Angehängte Dateien von Lia (im Agent-Ordner)", a["text"])
        self.assertFalse(datei.exists())  # verschoben

    def test_neuer_auftrag_mit_reihe(self):
        auftraege.neuer_auftrag("unterricht", "Arbeitsblatt", basis=self.basis, reihe="ethik-8-straftheorien")
        auftraege.neuer_auftrag("unterricht", "ohne Reihe", basis=self.basis)
        mit, ohne = sorted(auftraege.neue(basis=self.basis), key=lambda a: a["text"])
        self.assertEqual(mit["reihe"], "ethik-8-straftheorien")
        self.assertNotIn("reihe", ohne)  # alte Form bleibt unverändert
        for falsch in ["", "Ethik 8", "../x", "-x", "a" * 81]:
            with self.subTest(reihe=falsch), self.assertRaises(auftraege.AuftragFehler):
                auftraege.neuer_auftrag("unterricht", "x", basis=self.basis, reihe=falsch)

    def test_neuer_auftrag_mit_ort(self):
        auftraege.neuer_auftrag("unterricht", "Stunde", basis=self.basis, reihe="ethik-8-straftheorien",
                                ort="s-4k2m9a")
        auftraege.neuer_auftrag("unterricht", "ohne Ort", basis=self.basis)
        mit, ohne = sorted(auftraege.neue(basis=self.basis), key=lambda a: a["text"])
        self.assertEqual((mit["reihe"], mit["ort"]), ("ethik-8-straftheorien", "s-4k2m9a"))
        self.assertNotIn("ort", ohne)  # alte Form bleibt unverändert
        for falsch in ["", "Stunde 2", "../x", "-x", "a" * 81]:
            with self.subTest(ort=falsch), self.assertRaises(auftraege.AuftragFehler):
                auftraege.neuer_auftrag("unterricht", "x", basis=self.basis, ort=falsch)

    def test_neuer_auftrag_mit_art_und_feldern(self):
        auftraege.neuer_auftrag("dokumente", "Art: Präsentation\nThema: Holz", quelle="arbeitsplatz", basis=self.basis,
                                ort="modul-holzschutz", art="praesentation", felder={"Thema": "Holz", "Umfang": ""})
        auftraege.neuer_auftrag("dokumente", "ohne Art", basis=self.basis)
        mit, ohne = sorted(auftraege.neue(basis=self.basis), key=lambda a: a["text"])
        self.assertEqual((mit["art"], mit["felder"], mit["ort"]),
                         ("praesentation", {"Thema": "Holz", "Umfang": ""}, "modul-holzschutz"))
        self.assertNotIn("art", ohne)
        self.assertNotIn("felder", ohne)
        for falsch in ["", "Präsentation", "../x", "-x", "a" * 81]:
            with self.subTest(art=falsch), self.assertRaises(auftraege.AuftragFehler):
                auftraege.neuer_auftrag("dokumente", "x", basis=self.basis, art=falsch)
        for falsch in [["Thema"], {"Thema": 3}, {3: "x"}, {"": "x"}, {"x" * 81: "x"}, {"T": "x" * 20_001},
                       {str(i): "" for i in range(41)}]:
            with self.subTest(felder=str(falsch)[:40]), self.assertRaises(auftraege.AuftragFehler):
                auftraege.neuer_auftrag("dokumente", "x", basis=self.basis, felder=falsch)

    def test_herkunft_erben_nur_mit_art(self):
        self.assertEqual(auftraege.herkunft_erben({"ort": "s-1", "reihe": "r"}), {})  # Lias Aufträge: nichts
        self.assertEqual(auftraege.herkunft_erben({"ort": "kapitel-3", "art": "expose", "felder": {"Thema": "x"}}),
                         {"ort": "kapitel-3", "art": "expose", "felder": {"Thema": "x"}})
        self.assertEqual(auftraege.herkunft_erben({"art": "expose"}), {"art": "expose"})

    def test_dateien_nur_aus_dem_eigenen_ordner(self):
        (self.agenten / "uni" / ".env").write_text("GEHEIM=1")
        (self.agenten / "einkauf" / "x.txt").write_text("x")
        for datei in [".env", "../einkauf/x.txt", self.agenten / "einkauf" / "x.txt", "fehlt.md"]:
            with self.subTest(datei=datei), self.assertRaises(auftraege.AuftragFehler):
                self.weitergeben(dateien=[datei])
        self.assertEqual(auftraege.neue(basis=self.basis), [])



class TestReihenfolge(unittest.TestCase):
    def test_ids_derselben_sekunde_bleiben_in_reihenfolge(self):
        """Sonst kämen zwei Meldungen eines Laufs vertauscht bei Jan an (die Warteschlangen sortieren nach dem Namen)."""
        ids = [_ablage.neue_id("uni") for _ in range(200)]
        self.assertEqual([i[:-1] for i in ids], sorted(i[:-1] for i in ids))
        self.assertTrue(all(_ablage.ID_MUSTER.match(i) for i in ids))


if __name__ == "__main__":
    unittest.main()


class TestKaputteDatei(unittest.TestCase):
    """Untersuchung 11/2026, B21: Eine unlesbare Datei hält die Warteschlange nicht an."""

    def setUp(self):
        self.instanz = Path(tempfile.mkdtemp())
        self.basis = self.instanz / "freigabe"

    def test_uebrige_kommen_an_und_es_wird_einmal_gemeldet(self):
        e1 = freigabe.neuer_entwurf("uni", "Eins", "x", basis=self.basis)
        kaputt = self.basis / "offen" / "20261116-120000-uni-abcdef.json"
        kaputt.write_text("{halb geschrie", encoding="utf-8")
        (self.basis / "offen" / "20261116-120001-uni-abcde0.json").write_text("[1, 2]", encoding="utf-8")
        (self.basis / "offen" / "20261116-120002-uni-abcde1.json").write_bytes(b"\xff\xfe kein utf-8")
        e2 = freigabe.neuer_entwurf("uni", "Zwei", "y", basis=self.basis)
        with self.assertLogs("agentkit.ablage", level="ERROR"):
            self.assertEqual({e["id"] for e in freigabe.offene(basis=self.basis)}, {e1, e2})
        self.assertEqual({e["id"] for e in freigabe.offene(basis=self.basis)}, {e1, e2})  # zweites Mal: still
        self.assertFalse(kaputt.exists())
        self.assertEqual(len(list((self.basis / "offen" / "kaputt").iterdir())), 3)
        self.assertEqual((self.basis / "offen" / "kaputt" / kaputt.name).read_text(), "{halb geschrie")
        gemeldet = [json.loads(d.read_text()) for d in (self.instanz / "meldungen" / "neu").glob("*.json")]
        self.assertEqual(len(gemeldet), 3)  # je Datei genau eine Meldung, auch nach dem zweiten Lesen
        self.assertTrue(all(m["agent"] == "zentrale" and "freigabe/offen" in m["text"] for m in gemeldet))
        self.assertIn(kaputt.name, " ".join(m["text"] for m in gemeldet))
        self.assertNotIn("halb geschrie", " ".join(m["text"] for m in gemeldet))  # kein Inhalt in der Meldung

    def test_meldung_ist_fuer_die_zentrale_lesbar(self):
        from agentkit import meldungen
        (self.basis / "offen").mkdir(parents=True)
        (self.basis / "offen" / "20261116-120000-uni-abcdef.json").write_text("kaputt")
        with self.assertLogs("agentkit.ablage", level="ERROR"):
            freigabe.offene(basis=self.basis)
        m = meldungen.neue(basis=self.instanz / "meldungen")
        self.assertEqual(len(m), 1)
        meldungen.als_gesendet(m[0]["id"], basis=self.instanz / "meldungen")

    def test_auftraege_laufen_weiter(self):
        basis = self.instanz / "auftraege"
        a1 = auftraege.neuer_auftrag("uni", "x", basis=basis)
        (basis / "neu" / "20261116-120000-uni-abcdef.json").write_text("")
        with self.assertLogs("agentkit.ablage", level="ERROR"):
            self.assertEqual([a["id"] for a in auftraege.neue("uni", basis=basis)], [a1])

    def test_verschwundene_datei_wird_uebersprungen(self):
        from unittest import mock
        from agentkit import _ablage
        e1 = freigabe.neuer_entwurf("uni", "Eins", "x", basis=self.basis)
        echt = _ablage.lies

        def lies(pfad):
            if pfad.name.startswith("weg"):
                raise FileNotFoundError(pfad)
            return echt(pfad)
        (self.basis / "offen" / "weg.json").write_text("{}")
        with mock.patch.object(_ablage, "lies", lies):
            self.assertEqual([e["id"] for e in freigabe.offene(basis=self.basis)], [e1])
        self.assertFalse((self.basis / "offen" / "kaputt").exists())
        self.assertFalse((self.instanz / "meldungen").exists())


class TestVerfall(unittest.TestCase):
    """Untersuchung 11/2026, B5: Offene Entwürfe laufen nach 7 Tagen ab und werden dann nie mehr ausgeführt."""

    def setUp(self):
        self.basis = Path(tempfile.mkdtemp()) / "freigabe"

    def entwurf(self, tage_alt: float, agent="uni") -> str:
        from datetime import datetime, timedelta
        eid = freigabe.neuer_entwurf(agent, "Mail an Prof", "Hallo", typ="mail", daten={"an": "p@example.org"},
                                     basis=self.basis)
        pfad = self.basis / "offen" / f"{eid}.json"
        daten = json.loads(pfad.read_text())
        daten["erstellt"] = (datetime.now().astimezone() - timedelta(days=tage_alt)).isoformat(timespec="seconds")
        pfad.write_text(json.dumps(daten))  # erstellt gehört nicht zum Fingerabdruck
        return eid

    def test_nur_alte_laufen_ab(self):
        alt, grenze, jung = self.entwurf(7.01), self.entwurf(6.99), self.entwurf(0)
        abgelaufen = freigabe.verfallen_lassen(basis=self.basis)
        self.assertEqual([e["id"] for e in abgelaufen], [alt])
        self.assertEqual(abgelaufen[0]["status"], "abgelaufen")
        self.assertIn("7 Tagen", abgelaufen[0]["kommentar"])
        self.assertEqual({e["id"] for e in freigabe.offene(basis=self.basis)}, {grenze, jung})
        self.assertEqual([e["id"] for e in freigabe.abgelaufene(basis=self.basis)], [alt])
        self.assertEqual(freigabe.verfallen_lassen(basis=self.basis), [])  # zweiter Aufruf: nichts mehr

    def test_abgelaufen_wird_nie_ausgefuehrt(self):
        eid = self.entwurf(8)
        gesehen = freigabe.offene(basis=self.basis)[0]["fingerabdruck"]  # Jan hat ihn gesehen, der Knopf ist noch da
        freigabe.verfallen_lassen(basis=self.basis)
        self.assertEqual(freigabe.zur_ausfuehrung(basis=self.basis), [])
        with self.assertRaisesRegex(freigabe.FreigabeFehler, "nicht freigegeben"):
            freigabe.ausfuehrung_beginnen(eid, basis=self.basis)
        for status, kommentar in (("freigegeben", ""), ("abgelehnt", ""), ("aendern", "kürzer")):
            with self.assertRaisesRegex(freigabe.FreigabeFehler, "nicht \\(mehr\\) offen"):
                freigabe.entscheide(eid, status, kommentar, gesehen=gesehen, basis=self.basis)
        self.assertEqual(freigabe.erledigte(basis=self.basis)[0]["status"], "abgelaufen")
        self.assertFalse((self.basis / "erledigt" / f"{eid}.ausfuehrung").exists())

    def test_abgelaufen_ist_keine_entscheidung(self):
        eid = self.entwurf(0)
        with self.assertRaisesRegex(freigabe.FreigabeFehler, "Unbekannte Entscheidung"):
            freigabe.entscheide(eid, "abgelaufen", basis=self.basis)
        self.assertNotIn(freigabe.ABGELAUFEN, freigabe.ENTSCHEIDUNGEN)

    def test_freigegebene_und_entschiedene_bleiben(self):
        eid = self.entwurf(3)
        freigeben(eid, self.basis)
        pfad = self.basis / "erledigt" / f"{eid}.json"
        daten = json.loads(pfad.read_text())
        daten["erstellt"] = "2026-01-01T00:00:00+01:00"  # uralt, aber schon freigegeben
        pfad.write_text(json.dumps(daten))
        self.assertEqual(freigabe.verfallen_lassen(basis=self.basis), [])
        self.assertEqual([e["id"] for e in freigabe.zur_ausfuehrung(basis=self.basis)], [eid])

    def test_alter_und_kaputtes_datum(self):
        from datetime import datetime, timedelta
        jetzt = datetime(2026, 11, 16, 12, 0).astimezone()
        e = {"id": "x", "erstellt": (jetzt - timedelta(hours=30)).isoformat()}
        self.assertAlmostEqual(freigabe.alter_stunden(e, jetzt), 30.0)
        self.assertAlmostEqual(freigabe.alter_stunden({"id": "x", "erstellt": "2026-11-16T06:00:00"}, jetzt), 6.0)
        for kaputt in ({"id": "x"}, {"id": "x", "erstellt": None}, {"id": "x", "erstellt": "gestern"}):
            with self.assertLogs("agentkit.freigabe", level="WARNING"):
                self.assertEqual(freigabe.alter_stunden(kaputt, jetzt), 0.0)

    def test_ohne_datum_verfaellt_nichts(self):
        eid = self.entwurf(0)
        pfad = self.basis / "offen" / f"{eid}.json"
        daten = json.loads(pfad.read_text())
        del daten["erstellt"]
        pfad.write_text(json.dumps(daten))
        with self.assertLogs("agentkit.freigabe", level="WARNING"):
            self.assertEqual(freigabe.verfallen_lassen(basis=self.basis), [])

    def test_frist_einstellbar_und_ereignis(self):
        eid = self.entwurf(2)
        self.assertEqual([e["id"] for e in freigabe.verfallen_lassen(basis=self.basis, tage=1)], [eid])
