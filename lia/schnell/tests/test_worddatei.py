import tempfile
import unittest
import zipfile
from pathlib import Path

import docx
from lxml import etree

import worddatei as wd
from logik import AenderungFehler, AntwortFehler

NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
      'xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
      'xmlns:wps="http://schemas.microsoft.com/office/word/2010/wordprocessingShape" '
      'xmlns:v="urn:schemas-microsoft-com:vml" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"')
TEXTKASTEN = f"""<w:r {NS}><mc:AlternateContent><mc:Choice Requires="wps"><w:drawing><wps:wsp><wps:txbx><w:txbxContent>
<w:p><w:r><w:t>Merksatz alt</w:t></w:r></w:p></w:txbxContent></wps:txbx><wps:bodyPr><a:noAutofit/></wps:bodyPr>
</wps:wsp></w:drawing></mc:Choice>
<mc:Fallback><w:pict><v:shape><v:textbox><w:txbxContent><w:p><w:r><w:t>Merksatz alt</w:t></w:r></w:p>
</w:txbxContent></v:textbox></v:shape></w:pict></mc:Fallback></mc:AlternateContent></w:r>"""


def blatt(pfad: Path) -> Path:
    """Kleines Blatt: Überschrift, Absatz mit fett und Gendersternchen, Tabelle 2x2, Textkasten, Schlussabsatz."""
    d = docx.Document()
    d.add_heading("Aufgabe 1", level=1)
    p = d.add_paragraph("Lies den Text über Freund*innen und ")
    p.add_run("beantworte").bold = True
    p.add_run(" die Fragen.")
    t = d.add_table(rows=2, cols=2)
    for i, z in enumerate(t.rows):
        z.cells[0].text, z.cells[1].text = f"Name {i}", f"Wert {i}"
    k = d.add_paragraph("Kasten:")
    k._p.append(etree.fromstring(TEXTKASTEN))
    d.add_paragraph("Ende.")
    d.save(str(pfad))
    return pfad


class Basis(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.o = Path(self.tmp.name)
        self.alt = blatt(self.o / "alt.docx")
        self.neu = self.o / "neu.docx"

    def tearDown(self):
        self.tmp.cleanup()

    def nr(self, d: wd.Worddatei, anfang: str) -> int:
        return next(a.nr for a in d.absaetze if wd.klartext(a.el).startswith(anfang))

    def aendern(self, aenderungen) -> wd.Worddatei:
        d = wd.Worddatei(self.alt)
        erwartet = d.anwenden(aenderungen)
        d.speichern(self.neu)
        wd.pruefen(self.alt, self.neu, erwartet)
        return wd.Worddatei(self.neu)


class Lesen(Basis):
    def test_nummern_orte_marken(self):
        d = wd.Worddatei(self.alt)
        text = d.text()
        self.assertIn("[1] (Heading 1) Aufgabe 1", text)
        self.assertIn("[2] Lies den Text über Freund*innen und <b>beantworte</b> die Fragen.", text)
        self.assertIn("(Tabelle 1, Zeile 2, Spalte 1) Name 1", text)
        self.assertIn("(Textkasten 1) Merksatz alt", text)
        self.assertEqual(text.count("Merksatz alt"), 1)  # alte Form nicht doppelt
        kasten = d.nach_nr[self.nr(d, "Merksatz")]
        self.assertEqual(len(kasten.zwillinge), 1)
        self.assertEqual([wd.klartext(a.el) for a in d.absaetze][-1], "Ende.")

    def test_marken_hin_und_zurueck(self):
        self.assertEqual(wd._stuecke("a <b>b</b> <i>c <b>d</b></i>"),
                         [("a ", False, False), ("b", True, False), (" ", False, False), ("c ", False, True),
                          ("d", True, True)])
        self.assertEqual(wd.ohne_marken("Freund*innen <b>fett</b>"), "Freund*innen fett")

    def test_fest(self):
        d = docx.Document()
        p = d.add_paragraph("Seite ")
        p._p.append(etree.fromstring(f'<w:fldSimple {NS} w:instr="PAGE"><w:r><w:t>1</w:t></w:r></w:fldSimple>'))
        d.save(str(self.alt))
        w = wd.Worddatei(self.alt)
        self.assertIn("fest: Feld", w.text())
        with self.assertRaises(AenderungFehler):
            w.anwenden([{"ersetzen": 1, "text": "x"}])


class Aendern(Basis):
    def test_ersetzen_behaelt_fett_und_format(self):
        d = self.aendern([{"ersetzen": 2, "text": "Lies den Text und <b>beantworte</b> zwei Fragen."}])
        p = d.nach_nr[2].el
        self.assertEqual(wd.klartext(p), "Lies den Text und beantworte zwei Fragen.")
        self.assertEqual(wd.markiert(p), "Lies den Text und <b>beantworte</b> zwei Fragen.")
        self.assertEqual(d.nach_nr[1].stil, "Heading 1")

    def test_textkasten_beide_formen(self):
        d0 = wd.Worddatei(self.alt)
        n = self.nr(d0, "Merksatz")
        d = self.aendern([{"ersetzen": n, "text": "Merksatz neu"}, {"einfuegen_nach": n, "text": "Zweiter Satz"}])
        xml = etree.tostring(d.doc.element.body).decode()
        self.assertEqual(xml.count("Merksatz neu"), 2)
        self.assertEqual(xml.count("Zweiter Satz"), 2)
        self.assertNotIn("Merksatz alt", xml)

    def test_textkasten_waechst(self):
        d0 = wd.Worddatei(self.alt)
        d = self.aendern([{"einfuegen_nach": self.nr(d0, "Merksatz"), "text": "Noch ein Satz"}])
        body = d.doc.element.body
        self.assertEqual((len(list(body.iter(wd.A + "spAutoFit"))), len(list(body.iter(wd.A + "noAutofit")))), (1, 0))
        self.assertIn("mso-fit-shape-to-text:t", next(body.iter(wd.V + "textbox")).get("style"))

    def test_einfuegen_mehrere_in_reihenfolge_und_format(self):
        d = self.aendern([{"einfuegen_nach": 1, "text": "Aufgabe 2"}, {"einfuegen_nach": 1, "text": "Aufgabe 3"}])
        texte = [wd.klartext(a.el) for a in d.absaetze]
        self.assertEqual(texte[:4], ["Aufgabe 1", "Aufgabe 2", "Aufgabe 3", texte[3]])
        self.assertEqual(d.nach_nr[2].stil, "Heading 1")

    def test_einfuegen_wie_anderer_absatz(self):
        d0 = wd.Worddatei(self.alt)
        d = self.aendern([{"einfuegen_nach": 2, "wie": 1, "text": "Aufgabe 2"},
                          {"einfuegen_nach": 2, "text": "Schreib hier."}])
        self.assertEqual([wd.klartext(a.el) for a in d.absaetze][1:4], [wd.klartext(d0.nach_nr[2].el), "Aufgabe 2",
                                                                         "Schreib hier."])
        self.assertEqual((d.nach_nr[3].stil, d.nach_nr[4].stil), ("Heading 1", ""))

    def test_wie_mit_rahmen_der_einfuegestelle(self):
        d0 = wd.Worddatei(self.alt)
        ppr = d0.nach_nr[2].el.find(wd.W + "pPr")
        if ppr is None:
            ppr = etree.SubElement(d0.nach_nr[2].el, wd.W + "pPr")
            d0.nach_nr[2].el.insert(0, ppr)
        rahmen = etree.SubElement(ppr, wd.W + "pBdr")
        etree.SubElement(rahmen, wd.W + "bottom").set(wd.W + "val", "single")
        d0.speichern(self.alt)
        d = self.aendern([{"einfuegen_nach": 2, "wie": 1, "text": "Aufgabe 2"}])
        ppr = d.nach_nr[3].el.find(wd.W + "pPr")
        self.assertEqual([etree.QName(k).localname for k in ppr], ["pStyle", "pBdr"])  # Schema-Reihenfolge
        self.assertEqual(ppr.find(wd.W + "pBdr/" + wd.W + "bottom").get(wd.W + "val"), "single")
        self.assertIsNone(d.nach_nr[1].el.find(wd.W + "pPr/" + wd.W + "pBdr"))  # Vorbild bleibt ohne Rahmen

    def test_nach_absatz_mit_textkasten(self):
        d0 = wd.Worddatei(self.alt)
        d = self.aendern([{"einfuegen_nach": self.nr(d0, "Kasten:"), "text": "Danach"}])
        texte = [wd.klartext(a.el) for a in d.absaetze]
        self.assertEqual(texte[-3:], ["Merksatz alt", "Danach", "Ende."])

    def test_loeschen(self):
        d = self.aendern([{"loeschen": 2}])
        self.assertNotIn("Lies den Text", d.text())

    def test_zeilen(self):
        d0 = wd.Worddatei(self.alt)
        n = self.nr(d0, "Name 0")
        d = self.aendern([{"zeile_einfuegen_nach": n, "zellen": ["Name neu", "Wert <b>neu</b>"]},
                          {"zeile_loeschen": self.nr(d0, "Name 1")}])
        tab = d.doc.tables[0]
        self.assertEqual([[c.text for c in z.cells] for z in tab.rows],
                         [["Name 0", "Wert 0"], ["Name neu", "Wert neu"]])

    def test_reihenfolge_egal(self):
        a = [{"loeschen": 5}, {"ersetzen": 2, "text": "Neu"}, {"einfuegen_nach": 2, "text": "Dazu"}]
        t1 = self.aendern(a).text()
        t2 = self.aendern(list(reversed(a))).text()
        self.assertEqual(t1, t2)

    def test_nichts_verloren(self):
        self.aendern([{"ersetzen": 1, "text": "Neu"}])
        with zipfile.ZipFile(self.alt) as a, zipfile.ZipFile(self.neu) as n:
            self.assertLessEqual(set(a.namelist()), set(n.namelist()))


class Kaestchen(Basis):
    """Ankreuzkästchen wie bei Lia: ein „p“ in Wingdings, danach der Text in normaler Schrift."""

    def setUp(self):
        super().setUp()
        d = docx.Document()
        p = d.add_paragraph()
        p.add_run("p").font.name = "Wingdings"
        p.add_run(" Schadenlüge")
        d.save(str(self.alt))

    def schriften(self, p) -> list:
        return [(wd._lauf_text(r), r.find(f"{wd.W}rPr/{wd.W}rFonts") is not None) for r in wd._laeufe(p)]

    def test_ersetzen_behaelt_kaestchen(self):
        d = self.aendern([{"ersetzen": 1, "text": "p Schadenlüge (schadet anderen)"}])
        self.assertEqual(self.schriften(d.nach_nr[1].el),
                         [("p", True), (" Schadenlüge", False), (" (schadet anderen)", False)])

    def test_einfuegen_behaelt_kaestchen(self):
        d = self.aendern([{"einfuegen_nach": 1, "text": "p Notlüge"}])
        self.assertEqual(self.schriften(d.nach_nr[2].el), [("p", True), (" Notlüge", False)])

    def test_fett_geaendert_wird_neu_gebaut(self):
        d = self.aendern([{"ersetzen": 1, "text": "p <b>Schadenlüge</b>"}])
        fett = [(wd._lauf_text(r), wd._an(r.find(wd.W + "rPr"), "b")) for r in wd._laeufe(d.nach_nr[1].el)]
        self.assertEqual(fett, [("p", False), (" ", False), ("Schadenlüge", True)])


class Ablehnen(Basis):
    def fehler(self, aenderungen) -> str:
        with self.assertRaises(AenderungFehler) as f:
            wd.Worddatei(self.alt).anwenden(aenderungen)
        return str(f.exception)

    def test_wie_falsch(self):
        d0 = wd.Worddatei(self.alt)
        kasten = self.nr(d0, "Merksatz alt")
        self.assertIn("wie 99 gibt es nicht", self.fehler([{"einfuegen_nach": 1, "wie": 99, "text": "x"}]))
        self.assertIn("nicht in Textkästen", self.fehler([{"einfuegen_nach": 1, "wie": kasten, "text": "x"}]))
        self.assertIn("nur bei einfuegen_nach", self.fehler([{"ersetzen": 1, "wie": 2, "text": "x"}]))

    def test_alle_fehler_auf_einmal(self):
        t = self.fehler([{"ersetzen": 99, "text": "x"}, {"loeschen": 1, "ersetzen": 1}, {"ersetzen": 2}])
        self.assertIn("aenderungen[0]", t)
        self.assertIn("aenderungen[1]", t)
        self.assertIn("aenderungen[2]: ersetzen 2: text fehlt", t)

    def test_doppelt_und_zeile(self):
        self.assertIn("mehrfach", self.fehler([{"ersetzen": 2, "text": "a"}, {"loeschen": 2}]))
        self.assertIn("nicht in einer Tabelle", self.fehler([{"zeile_loeschen": 1}]))
        d = wd.Worddatei(self.alt)
        alle = [{"zeile_loeschen": self.nr(d, "Name 0")}, {"zeile_loeschen": self.nr(d, "Name 1")}]
        self.assertIn("alle Zeilen", self.fehler(alle))
        self.assertIn("nur 2 Spalten",
                      self.fehler([{"zeile_einfuegen_nach": self.nr(d, "Name 0"), "zellen": ["a", "b", "c"]}]))

    def test_pruefen_merkt_fremde_aenderung(self):
        d = wd.Worddatei(self.alt)
        erwartet = d.anwenden([{"ersetzen": 1, "text": "Neu"}])
        wd._text_setzen(d.nach_nr[2].el, "heimlich")
        d.speichern(self.neu)
        with self.assertRaises(wd.PruefFehler):
            wd.pruefen(self.alt, self.neu, erwartet)


class Antwort(unittest.TestCase):
    def test_formen(self):
        a = wd.antwort_lesen('```json\n{"aenderungen": [{"loeschen": 3}], "antwort": "Weg."}\n```')
        self.assertEqual(a, {"art": "aenderungen", "aenderungen": [{"loeschen": 3}], "antwort": "Weg."})
        self.assertEqual(wd.antwort_lesen('{"zu_gross": "Layout."}'), {"art": "zu_gross", "grund": "Layout."})
        for t in ("kein json", '{"aenderungen": []}', '{"beschreibung": {}}'):
            with self.assertRaises(AntwortFehler):
                wd.antwort_lesen(t)

    def test_prompt(self):
        with tempfile.TemporaryDirectory() as t:
            d = wd.Worddatei(blatt(Path(t) / "b.docx"))
            p = wd.prompt("Aufgabe kürzer", d, ["Du-Form"], name="Blatt.docx")
        self.assertIn("„Blatt.docx“", p)
        self.assertIn("Aufgabe kürzer", p)
        self.assertIn("- Du-Form", p)
        self.assertIn("[2] Lies", p)
        self.assertEqual(wd.geaenderte_nummern([{"loeschen": 3}, {"ersetzen": 1, "text": ""}]), [1, 3])


if __name__ == "__main__":
    unittest.main()
