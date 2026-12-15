import sys
import unicodedata
import unittest

import uebernahme as u

WURZEL = "00000000-0000-4000-8000-000000000000"


def nachricht(uuid, vorher, sender, text="", content=None, files=None, attachments=None, zeit="2026-11-20T17:40:02Z"):
    return {"uuid": uuid, "parent_message_uuid": vorher, "sender": sender, "text": text, "content": content or [],
            "files": files or [], "attachments": attachments or [], "created_at": zeit}


def chat(nachrichten, uuid="c-1"):
    return {"uuid": uuid, "name": "  Definition   Statuswechsel ", "created_at": "2026-11-20T17:00:00Z",
            "updated_at": "2026-11-25T16:00:00Z", "chat_messages": nachrichten}


class TestTexte(unittest.TestCase):
    def test_lia_mit_anhang_und_dateinamen(self):
        t = u.lia_text(nachricht("a", WURZEL, "human", "Lies das", files=[{"file_name": "Entwurf.docx"}],
                                 attachments=[{"file_name": "notiz.txt", "extracted_content": "Langer Text"}]))
        self.assertTrue(t.startswith("Lies das"))
        self.assertIn("[Anhang „notiz.txt“]\nLanger Text", t)
        self.assertIn("hier nicht vorhanden: Entwurf.docx", t)

    def test_claude_ohne_denken_und_platzhalter_mit_datei(self):
        roh = nachricht("b", "a", "assistant",
                        text="Vorher\n\n```\nThis block is not supported on your current device yet.\n```\n\nNachher",
                        content=[{"type": "thinking", "thinking": "geheim"},
                                 {"type": "text", "text": "Ich lese zuerst."},
                                 {"type": "tool_use", "name": "SendUserFile",
                                  "input": {"files": ["/tmp/x/AB_1.docx"], "status": "normal"}},
                                 {"type": "tool_use", "name": "present_files",
                                  "input": {"filepaths": "/mnt/out/AB_1.docx"}},
                                 {"type": "text", "text": "Fertig."}])
        t = u.claude_text(roh)
        self.assertEqual(t, "Ich lese zuerst.\n\nFertig.\n\n[In claude.ai erstellt, hier nicht vorhanden: AB_1.docx]")
        self.assertNotIn("geheim", t)

    def test_claude_nur_text_feld_ohne_platzhalter(self):
        roh = nachricht("b", "a", "assistant",
                        text="Vorher\n\n```\nThis block is not supported on your current device yet.\n```\n\nNachher")
        self.assertEqual(u.claude_text(roh), "Vorher\n\nNachher")

    def test_kappen(self):
        t = u.lia_text(nachricht("a", WURZEL, "human", "x" * (u.MAX_TEXT + 10)))
        self.assertTrue(t.endswith("[… gekürzt]"))
        self.assertLess(len(t), u.MAX_TEXT + 20)


class TestGespraech(unittest.TestCase):
    def setUp(self):
        self.c = chat([
            nachricht("m1", WURZEL, "human", "Frage 1"),
            nachricht("m2", "m1", "assistant", "Antwort 1a", zeit="2026-11-20T17:41:00Z"),
            nachricht("m3", "m2", "assistant", "Antwort 1b", zeit="2026-11-20T17:42:00Z"),
            nachricht("x1", "m3", "human", "verworfene Frage", zeit="2026-11-20T17:43:00Z"),
            nachricht("m4", "m3", "human", "Frage 2", zeit="2026-11-21T10:00:00Z"),
            nachricht("m5", "m4", "assistant", "Antwort 2", zeit="2026-11-21T10:01:00Z"),
        ])

    def test_format_wie_lia_chat(self):
        ort = {"ebene": "stunde", "id": "s-hgzut7"}
        g = u.gespraech_bauen(self.c, ort)
        self.assertEqual(g["id"], u.gespraech_id("c-1"))
        self.assertRegex(g["id"], r"^[0-9a-f]{12}$")
        self.assertEqual(g["name"], "Definition Statuswechsel")
        self.assertEqual((g["ort"], g["herkunft"], g["sitzung"], g["gesehen"]), (ort, "claude.ai", None, 2))
        self.assertEqual([(e["rolle"], e["text"]) for e in g["eintraege"]],
                         [("lia", "Frage 1"), ("claude", "Antwort 1a\n\nAntwort 1b"), ("lia", "Frage 2"),
                          ("claude", "Antwort 2")])
        e = g["eintraege"]
        self.assertEqual(e[0]["id"], e[1]["id"])
        self.assertEqual(e[0]["stand"], "fertig")
        self.assertEqual(g["zuletzt"], e[-1]["zeit"])
        self.assertTrue(g["zuletzt"].startswith("2026-11-21T11:01:00"))  # Ortszeit Berlin

    def test_ids_bleiben_gleich(self):
        self.assertEqual(u.gespraech_bauen(self.c, None), u.gespraech_bauen(self.c, None))

    def test_antwort_ohne_frage(self):
        g = u.gespraech_bauen(chat([nachricht("m1", WURZEL, "assistant", "Hallo")]), None)
        self.assertEqual([(e["rolle"], e["text"]) for e in g["eintraege"]], [("lia", "[ohne Text]"), ("claude", "Hallo")])

    def test_passt_zu_lia_chat(self):
        sys.path.insert(0, str(u.LIA / "chat"))
        import gespraechablage as ga
        self.assertEqual(u.HERKUNFT, ga.HERKUNFT_CLAUDE_AI)
        g = u.gespraech_bauen(self.c, ga.ort_pruefen({"ebene": "reihe", "id": "ethik-8-helfen"}))
        self.assertFalse(ga.alt(g))
        self.assertFalse(ga.laeuft(g))
        self.assertFalse(ga.kurz(g)["neu"])


class TestTeilen(unittest.TestCase):
    def setUp(self):
        n, vorher = [], WURZEL
        for i in range(1, 5):  # vier Runden, je Frage und Antwort, je ein Tag
            n += [nachricht(f"f{i}", vorher, "human", f"Frage {i}", zeit=f"2026-11-0{i}T10:00:00Z"),
                  nachricht(f"a{i}", f"f{i}", "assistant", f"Antwort {i}", zeit=f"2026-11-0{i}T10:01:00Z")]
            vorher = f"a{i}"
        self.g = u.gespraech_bauen(chat(n), None)
        self.s1, self.s2 = {"ebene": "stunde", "id": "s-1"}, {"ebene": "stunde", "id": "s-2"}

    def test_teile_nach_runden(self):
        teile, weg = u.teilen(self.g, [{"ab": 1, "ort": self.s1, "name": "Teil A"}, {"ab": 3, "ort": self.s2},
                                       {"ab": 4, "weg": "Noten"}])
        self.assertEqual([[e["text"] for e in t["eintraege"]] for t in teile],
                         [["Frage 1", "Antwort 1", "Frage 2", "Antwort 2"], ["Frage 3", "Antwort 3"]])
        self.assertEqual([t["ort"] for t in teile], [self.s1, self.s2])
        self.assertEqual(teile[0]["name"], "Teil A")
        self.assertEqual(teile[1]["name"], "Definition Statuswechsel (Teil 2)")
        self.assertEqual(weg, [("Definition Statuswechsel (Teil 3)", "Noten")])
        self.assertEqual([t["gesehen"] for t in teile], [2, 1])
        self.assertTrue(teile[1]["angelegt"].startswith("2026-11-03"))
        self.assertTrue(teile[1]["zuletzt"].startswith("2026-11-03"))
        self.assertEqual(teile[1]["teil"], {"nr": 2, "von": 3, "ab_runde": 3, "ganz": self.g["id"]})
        self.assertEqual(len({t["id"] for t in teile} | {self.g["id"]}), 3)

    def test_ids_stabil(self):
        a = u.teilen(self.g, [{"ab": 1}, {"ab": 2}])[0]
        b = u.teilen(self.g, [{"ab": 1}, {"ab": 2}])[0]
        self.assertEqual([t["id"] for t in a], [t["id"] for t in b])
        self.assertRegex(a[0]["id"], r"^[0-9a-f]{12}$")

    def test_ungueltige_teile(self):
        for teile in ([], [{"ab": 2}], [{"ab": 1}, {"ab": 1}], [{"ab": 1}, {"ab": 3}, {"ab": 2}], [{"ab": 1}, {"ab": 5}],
                      [{"ab": 1}, {"ab": True}]):
            with self.assertRaises(ValueError):
                u.teilen(self.g, teile)

    def test_unberuehrt(self):
        self.assertTrue(u.unberuehrt(self.g, 8))
        self.assertFalse(u.unberuehrt(self.g, 6))  # Lia hat weitergeschrieben
        self.assertFalse(u.unberuehrt({**self.g, "sitzung": "x"}, 8))

    def test_abgleich(self):
        neu = {"ort": self.s2}
        self.assertEqual(u.abgleich(None, neu), "neu")
        self.assertEqual(u.abgleich({"ort": self.s2}, neu), "gleich")
        self.assertEqual(u.abgleich({"ort": self.s1}, neu), "umhaengen")  # altes Gespräch ohne ort_uebernahme
        self.assertEqual(u.abgleich({"ort": self.s1, "ort_uebernahme": self.s1}, neu), "umhaengen")
        self.assertEqual(u.abgleich({"ort": self.s1, "ort_uebernahme": None}, neu), "bleibt")  # Lia hat umgehängt


class TestDokumente(unittest.TestCase):
    def test_ort_laengster_ordner_und_direkt(self):
        self.assertEqual(u.ort_fuer(f"{u.E}/Ethik/8. Klasse/Helfen_Fremde_ Familie/ABs/AB1.docx"), "ethik-8-helfen")
        self.assertEqual(u.ort_fuer(f"{u.E}/Ethik/Ideen Ethik.docx"), "ethik")
        self.assertIsNone(u.ort_fuer(f"{u.E}/Ethik/Unbekannt/x.docx"))  # "Ethik=" gilt nur direkt
        self.assertIsNone(u.ort_fuer(f"{u.E}/UBs+Feedback/Feedback.docx"))

    def test_zerlegte_umlaute_vom_mac(self):
        rel = unicodedata.normalize("NFD", f"{u.E}/Ethik/7. Klasse/Reihe Glück /ABs/AB1.docx")
        self.assertEqual(u.ort_fuer(rel), "ethik-7-glueckliches-leben")

    def test_planen(self):
        ablage = u.webapp_ablage()
        rels = [f"{u.E}/Ethik/a.docx", f"{u.E}/Ethik/a.docx", f"{u.E}/Ethik/b.txt", f"{u.E}/Ethik/gross.pdf",
                f"{u.E}/UBs+Feedback/c.docx", f"{u.E}/Ethik/da.pdf"]
        def groesse(rel):
            return 30 * 1024 * 1024 if "gross" in rel else 10
        plan = u.dateien_planen(rels, groesse, ablage, lambda ort: {"da.pdf"})
        self.assertEqual([p["grund"] for p in plan], ["", "gleicher Name schon am Ort", "Endung .txt",
                                                      "größer als 20 MB", "kein Ort", "gleicher Name schon am Ort"])
        self.assertEqual(plan[0]["ort"], "ethik")

    def test_nie_zip(self):
        self.assertTrue(u.NIE.search("/theater/data/eingang/11._Klasse-25_26.zip"))
        self.assertTrue(u.NIE.search("/x/.env"))


class TestBericht(unittest.TestCase):
    def test_grenze_und_gruende(self):
        g = u.gespraech_bauen(chat([nachricht("m1", WURZEL, "human", "F"), nachricht("m2", "m1", "assistant", "A")]),
                              {"ebene": "reihe", "id": "r"})
        plan = [{"quelle": f"q{i}", "ort": "r", "name": f"{i}.pdf", "grund": ""} for i in range(31)]
        plan.append({"quelle": "x.txt", "ort": None, "name": "x.txt", "grund": "kein Ort"})
        t = u.bericht([g], [("Noten", "Schülerdaten")], [(g, "unsicher")], plan, {"r": "Ethik 8 › Helfen"}, 30)
        self.assertIn("| Ethik 8 › Helfen | 1 | 1 |", t)
        self.assertIn("| Ethik 8 › Helfen | 31 | ja |", t)
        self.assertIn("- Noten: Schülerdaten", t)
        self.assertIn("Nicht abgelegt (kein Ort, 1):\n- x.txt", t)


if __name__ == "__main__":
    unittest.main()
