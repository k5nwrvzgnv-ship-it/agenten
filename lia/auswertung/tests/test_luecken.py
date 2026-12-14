import json
import unittest

import luecken


def chat(uuid, prompts):
    nachrichten, vorher = [], "00000000-0000-4000-8000-000000000000"
    for i, p in enumerate(prompts):
        for absender, text in (("lia", p), ("claude", f"Antwort {i}")):
            u = f"{uuid}-{i}-{absender}"
            nachrichten.append({"uuid": u, "vorgaenger": vorher, "absender": absender, "text": text,
                                "anhaenge": [], "dateien": []})
            vorher = u
    return {"uuid": uuid + "0000", "titel": "Straftheorien", "datum": "2026-11-07", "nachrichten": nachrichten}


CHATS = [chat("abcd", ["Mach mir einen Verlaufsplan", "nein, kürzer bitte", "Was sagt Kant zur Strafe?"])]


def aufgabe(von, bis, beleg, **extra):
    a = {"chat": "abcd0000", "von": von, "bis": bis, "aufgabe": "x", "art": "planung", "webapp": "nein",
         "weg": "keiner", "fehlt": ["Hin und Her"], "gespraech": True, "beleg": beleg, "warum": "vermutlich"}
    a.update(extra)
    return a


def gut():
    return {"aufgaben": [aufgabe(1, 2, "nein, kürzer"), aufgabe(3, 3, "Was sagt  KANT", art="fachfrage", webapp="ja",
                                                                     fehlt=[], gespraech=False)],
            "luecken": [{"luecke": "Planen im Gespräch", "beschreibung": "b", "aufgaben": ["abcd0000:1"],
                         "vorschlag": "v"}]}


def pruefen(d):
    return luecken.pruefen(d["aufgaben"], CHATS) + luecken.pruefen_luecken(d["luecken"], d["aufgaben"])


class Pruefen(unittest.TestCase):
    def test_gut(self):
        self.assertEqual(pruefen(gut()), [])

    def test_erfundenes_zitat(self):
        d = gut()
        d["aufgaben"][0]["beleg"] = "bitte kürzer"
        self.assertTrue(any("wörtlich" in f for f in pruefen(d)))

    def test_zitat_aus_falscher_runde(self):
        d = gut()
        d["aufgaben"][1]["beleg"] = "nein, kürzer"
        self.assertTrue(any("wörtlich" in f for f in pruefen(d)))

    def test_runde_fehlt_und_doppelt(self):
        d = gut()
        d["aufgaben"][1].update(von=2, bis=2, beleg="kürzer")
        fehler = pruefen(d)
        self.assertTrue(any("doppelt" in f for f in fehler))
        self.assertTrue(any("ohne Aufgabe: [3]" in f for f in fehler))

    def test_falsche_werte_und_verweis(self):
        d = gut()
        d["aufgaben"][0]["webapp"] = "vielleicht"
        d["luecken"][0]["aufgaben"] = ["abcd0000:2"]
        fehler = pruefen(d)
        self.assertTrue(any("webapp" in f for f in fehler))
        self.assertTrue(any("Lücke 1" in f for f in fehler))

    def test_unbekannter_chat(self):
        d = gut()
        d["aufgaben"].append(aufgabe(1, 1, "x", chat="zzzz0000"))
        self.assertTrue(any("unbekannter Chat" in f for f in luecken.pruefen(d["aufgaben"], CHATS)))


class LesenUndBericht(unittest.TestCase):
    def test_lesen_mit_codeblock(self):
        self.assertEqual(luecken.lesen("```json\n" + json.dumps(gut()) + "\n```", "luecken")[0]["vorschlag"], "v")

    def test_lesen_ohne_liste(self):
        with self.assertRaises(ValueError):
            luecken.lesen('{"aufgaben": []}', "luecken")

    def test_pakete_unter_grenze(self):
        chats = [chat(f"c{i:03d}", ["x" * 400]) for i in range(5)]
        n = len(luecken.verlauf.kompakt(chats[0], luecken.ANTWORT_ZEICHEN).encode())
        self.assertEqual([len(p) for p in luecken.pakete(chats, grenze=2 * n)], [2, 2, 1])
        with self.assertRaises(ValueError):
            luecken.pakete(chats, grenze=n - 1)

    def test_prompt_luecken_nennt_kennungen(self):
        p = luecken.prompt_luecken(gut()["aufgaben"], CHATS)
        self.assertIn("abcd0000:3 (Chat „Straftheorien“, Runden 3-3)", p)
        self.assertNotIn("R1 LIA", p)

    def test_bericht(self):
        text = luecken.bericht(gut(), CHATS)
        self.assertIn("### Planen im Gespräch (2 Runden, 1 Aufgaben)", text)
        self.assertIn("ja 1, teilweise 0, nein 2", text)
        self.assertIn("Straftheorien R1–2: „nein, kürzer“", text)

    def test_prompt_enthaelt_daten_und_webapp(self):
        p = luecken.prompt(CHATS)
        self.assertIn("R2 LIA: nein, kürzer bitte", p)
        self.assertIn("Spalte „Fragen“", p)


class Dezember(unittest.TestCase):
    def test_zerteilen_laesst_fertige_runden_weg(self):
        teile = luecken.zerteilen(CHATS[0], ab_runde=2)
        self.assertEqual([t["uuid"] for t in teile], ["abcd0-01"])
        self.assertEqual([r["prompt"] for r in luecken.verlauf.runden(teile[0])],
                         ["nein, kürzer bitte", "Was sagt Kant zur Strafe?"])
        self.assertIn("(Runden 2–3)", teile[0]["titel"])
        self.assertEqual(luecken.zerteilen(CHATS[0], ab_runde=4), [])

    def test_zerteilen_haelt_grenze_und_verliert_nichts(self):
        c = chat("lang", [f"{i} " + "x" * 300 for i in range(10)])
        teile = luecken.zerteilen(c, grenze=1000)
        self.assertGreater(len(teile), 1)
        self.assertEqual(len({t["uuid"] for t in teile}), len(teile))
        self.assertEqual([r["prompt"][:1] for t in teile for r in luecken.verlauf.runden(t)], [str(i) for i in range(10)])
        luecken.pakete(teile, grenze=1000)

    def test_prompt_mit_zusatz(self):
        p = luecken.prompt(CHATS, luecken.WEBAPP_DEZEMBER, luecken.DAUERHAFT_ZUSATZ)
        self.assertLess(p.index('"korrekturen"'), p.index("Antworte NUR"))
        self.assertIn("Stand 14.12.2026", p)
        self.assertNotIn("korrekturen", luecken.prompt(CHATS))

    def test_zusatzfelder_pflicht(self):
        d = gut()["aufgaben"]
        self.assertTrue(any("Felder fehlen" in f for f in luecken.pruefen(d, CHATS, luecken.PFLICHT_DEZEMBER)))
        for a in d:
            a.update(dauerhaft=True, korrekturen=["kürzer"])
        self.assertEqual(luecken.pruefen(d, CHATS, luecken.PFLICHT_DEZEMBER), [])
        d[0]["dauerhaft"] = "ja"
        self.assertTrue(any("dauerhaft" in f for f in luecken.pruefen(d, CHATS, luecken.PFLICHT_DEZEMBER)))

    def test_regeln(self):
        a = [dict(x, dauerhaft=True, korrekturen=["kürzer"]) for x in gut()["aufgaben"]]
        regel = {"regel": "Kurz antworten.", "gilt_fuer": "alle", "aufgaben": ["abcd0000:1", "abcd0000:3"],
                 "verhaeltnis": "neu", "vorhandene": ""}
        self.assertEqual(luecken.pruefen_regeln([regel], a), [])
        self.assertTrue(luecken.pruefen_regeln([dict(regel, aufgaben=["abcd0000:1"])], a))
        self.assertTrue(luecken.pruefen_regeln([dict(regel, verhaeltnis="vielleicht")], a))
        self.assertIn("abcd0000:3 (fachfrage; x): kürzer", luecken.prompt_regeln(a, "- Regel A"))
        self.assertIn("- Kurz antworten. (gilt für alle, neu, 2 Aufgaben)",
                      luecken.bericht(dict(gut(), regeln=[regel]), CHATS))


if __name__ == "__main__":
    unittest.main()
