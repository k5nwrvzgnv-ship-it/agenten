"""Grundlagen: erst verstehen, dann Karten (Jan 28.12.2026). Teil von uni-lernen, ohne Netz, getestet.

Zu jedem Thema gibt es einen kurzen Text in Schritten: ein echter Fall mit einer Frage zum Schätzen, die Auflösung mit
dem Grund und wofür man es braucht, das Prinzip, die Begriffe, dann erklärt Jan es selbst. Erst wenn er „Ja, sitzt“
tippt, kommen Karten zu diesem Thema. Themen, die er schon kennt, überspringt er per Knopf.

data/lernen/<modul>/grundlagen.json (Inhalt, nicht im Repo):
  {"modul", "stand", "grundlagen": [{"thema", "kurz", "teaser", "minuten", "vorher": [thema, ...], "blatt": PDF oder null,
    "blatt_quelle": JSON des Blatts (für tutor.py) oder null,
    "fall": {"text", "frage", "antworten": [drei], "richtig": Index, "quellen": [...], "bild"},
    "aufloesung": {"text", "quellen", "bild"}, "wozu": {"text", "quellen"}, "prinzip": {"text", "quellen", "bild"},
    "begriffe": [{"begriff", "text", "quellen"}], "fragen": [{"frage", "antwort", "quellen"}]}]}
  bild_text ist die Bildunterschrift. text darf bis zu drei Absätze haben (Zeilenumbruch). quellen sind Fundstellen wie bei den Karten (belege.py).
  teaser: eine Zeile für die Themenwahl. vorher: Themen, die zuerst sitzen sollen.
  geaendert: frühere Fassungen, wenn Jan einen Text anders haben wollte (tutor.py).
data/lernen/<modul>/grundlagen_stand.json (Jans Stand):
  {"themen": {thema: {"status": "sitzt|bekannt|offen", "zeit", "gezeigt": [Tage], "versuche", "tipp", "tipp_richtig"}}}

Karten sind je Thema gesperrt, bis die Grundlage sitzt (gesperrt). Ausnahme: Das Thema war im letzten Eingangstest
ganz gewusst (mindestens zwei Fragen). Themen ohne Text bleiben gesperrt, sobald ein Modul eine grundlagen.json hat:
Sonst kämen gerade die unwichtigen Themen zuerst. Module ohne Datei (z. B. Nachhaltigkeit) sind nicht gesperrt.

Jeder Schritt ist eine eigene Meldung und steht mit Modul, Thema und Schritt in meldungen.json. Es gibt keine
Sitzung: Jan kann mitten drin aufhören und Tage später weitertippen, Karten und Test stören nicht.

Ton (Jan 28.12.2026: „nicht cringe“, „kein KI slop“): Es heißt, was es ist. Echte Fälle und Zahlen aus den Unterlagen,
normale Sätze. Keine Titel wie aus einem Magazin, keine Ausrufe, keine Vermenschlichung, kein Lob. stil_pruefen fängt
die üblichen Floskeln ab, ersetzt aber das Gegenlesen nicht.
"""

import re
from datetime import date, datetime
from pathlib import Path

import gespraeche
import lernmodell
from lerntexte import Nachricht, ergebnis

DATEI, STAND = "grundlagen.json", "grundlagen_stand.json"
FERTIG = ("sitzt", "bekannt")
KENNE_ICH, WEITER, MUSTER, JA, NEIN = "Kenne ich schon", "Weiter", "Musterantwort zeigen", "Ja, sitzt", "Noch nicht"
ANDERES = "Anderes Thema"
THEMENWAHL = "themenwahl"
MAX_WAHL = 4
JE_NACHRICHT = 3          # so viele Absätze zeigt die Zentrale ungekürzt (shared/telegram/logik.py, PUNKTE_MAX)
SICHTBAR = 560            # Zeichen je Nachricht ohne Kopfzeile, damit nichts zugeklappt wird
MIN_TESTFRAGEN = 2        # so viele Fragen muss der Test zu einem Thema haben, damit „alles gewusst“ zählt


class Grundlagen:
    """Texte eines Moduls und Jans Stand. Änderungen am Stand werden sofort geschrieben."""

    def __init__(self, ordner: Path):
        self.ordner = Path(ordner)
        self.da = (self.ordner / DATEI).exists()
        roh = lernmodell.lies_json(self.ordner / DATEI, {"grundlagen": []})
        self.texte = {g["thema"]: g for g in roh.get("grundlagen", [])}
        self.stand = lernmodell.lies_json(self.ordner / STAND, {"themen": {}}).get("themen", {})

    def fertig(self, thema: str) -> bool:
        return self.stand.get(thema, {}).get("status") in FERTIG

    def offen(self, thema: str | None) -> bool:
        """Es gibt einen Text, und Jan hat ihn noch nicht abgeschlossen."""
        return thema in self.texte and not self.fertig(thema)

    def gesperrt(self, themen, test: dict | None = None) -> frozenset[str]:
        """Themen, zu denen noch keine Karten kommen. test: letztes Ergebnis des Eingangstests."""
        if not self.da:
            return frozenset()
        gekonnt = {t["id"] for t in (test or {}).get("themen", [])
                   if t["gesamt"] >= MIN_TESTFRAGEN and t["treffer"] == t["gesamt"]}
        return frozenset(t for t in themen if not self.fertig(t) and t not in gekonnt)

    def reihe(self, themen: list[str]) -> list[str]:
        """Offene Grundlagen in der Reihenfolge der Themen, was ein Thema voraussetzt, kommt davor."""
        reihe: list[str] = []

        def dazu(thema: str, kette: tuple[str, ...] = ()) -> None:
            if thema in reihe or thema in kette or not self.offen(thema):
                return
            for v in self.texte[thema].get("vorher", []):
                dazu(v, (*kette, thema))
            reihe.append(thema)

        for t in themen:
            dazu(t)
        return reihe

    def vermerken(self, thema: str, jetzt: datetime, **felder) -> None:
        with gespraeche.sperre(self.ordner):  # Portal, Lernhilfe und uni-lernen schreiben denselben Stand
            self.stand = lernmodell.lies_json(self.ordner / STAND, {"themen": {}}).get("themen", {})
            eintrag = self.stand.setdefault(thema, {"status": "offen", "gezeigt": [], "versuche": 0})
            eintrag.update(felder)
            eintrag["zeit"] = jetzt.isoformat(timespec="seconds")
            lernmodell.schreibe_json(self.ordner / STAND, {"themen": self.stand})

    def gezeigt(self, thema: str, jetzt: datetime) -> None:
        tage = self.stand.get(thema, {}).get("gezeigt", [])
        tag = jetzt.date().isoformat()
        self.vermerken(thema, jetzt, gezeigt=tage if tag in tage else [*tage, tag])

    def heute_gezeigt(self, thema: str, heute: date) -> bool:
        return heute.isoformat() in self.stand.get(thema, {}).get("gezeigt", [])

    def abschliessen(self, thema: str, status: str, jetzt: datetime) -> None:
        self.vermerken(thema, jetzt, status=status, versuche=self.stand.get(thema, {}).get("versuche", 0) + 1)

    def text_schreiben(self, thema: str, neu: dict, schritt: str, anlass: str, jetzt: datetime) -> None:
        """Geänderten Text übernehmen. Die alte Fassung bleibt unter „geaendert“ stehen."""
        with gespraeche.sperre(self.ordner):
            roh = lernmodell.lies_json(self.ordner / DATEI, {"grundlagen": []})
            for i, g in enumerate(roh["grundlagen"]):
                if g["thema"] == thema:
                    alt = {k: v for k, v in g.items() if k != "geaendert"}
                    fassung = {"zeit": jetzt.isoformat(timespec="seconds"), "schritt": schritt, "anlass": anlass[:200],
                               "vorher": alt}
                    roh["grundlagen"][i] = {**neu, "geaendert": [*g.get("geaendert", []), fassung][-10:]}
            lernmodell.schreibe_json(self.ordner / DATEI, roh)
        self.texte = {g["thema"]: g for g in roh["grundlagen"]}

    def fertig_am(self, tag: date) -> list[str]:
        """Kurztitel der Themen, deren Grundlage Jan an diesem Tag abgeschlossen hat."""
        return [self.texte[t]["kurz"] for t, s in self.stand.items()
                if t in self.texte and s.get("status") in FERTIG and s.get("zeit", "")[:10] == tag.isoformat()]


# ---------- Schritte ----------

def _paeckchen(begriffe: list) -> list[list]:
    """Begriffe auf Nachrichten verteilen: höchstens drei je Nachricht, möglichst gleich viele."""
    n = -(-len(begriffe) // JE_NACHRICHT)
    if not n:
        return []
    basis, rest = divmod(len(begriffe), n)
    teile, i = [], 0
    for k in range(n):
        j = i + basis + (k < rest)
        teile.append(begriffe[i:j])
        i = j
    return teile


def teil_der_begriffe(g: dict, i: int) -> list[dict]:
    return _paeckchen(g["begriffe"])[i]


def schritte(g: dict) -> list[str]:
    return (["fall", "aufloesung", "prinzip"] + [f"begriffe-{i}" for i in range(len(_paeckchen(g["begriffe"])))]
            + [f"{art}-{i}" for i in range(len(g["fragen"])) for art in ("frage", "antwort")])


def _quelle(*teile: dict) -> str:
    stellen: list[str] = []
    for t in teile:
        stellen += [q for q in t.get("quellen", []) if q not in stellen]
    return f"\n\nQuelle: {'; '.join(stellen)}" if stellen else ""


def _bild(teil: dict) -> list[str]:
    return [teil["bild"]] if teil.get("bild") else []


def zeigen(g: dict, schritt: str, eingabe: str = "") -> Nachricht:
    """Die Nachricht zu einem Schritt. eingabe: Jans Knopf oder Antwort auf den Schritt davor."""
    art, _, nr = schritt.partition("-")
    if art == "fall":
        f = g["fall"]
        return Nachricht(f"Grundlage {g['kurz']}, etwa {g['minuten']} Minuten\n{f['text']}\n{f['frage']}",
                         [[a] for a in f["antworten"]] + [[KENNE_ICH, ANDERES]], _bild(f))
    if art == "aufloesung":
        richtig = g["fall"]["antworten"][g["fall"]["richtig"]]
        tipp = ("Das war auch dein Tipp." if eingabe.lower() == richtig.lower() else
                f"Dein Tipp war „{eingabe}“." if eingabe in g["fall"]["antworten"] else "")
        a = g["aufloesung"]
        return Nachricht(f"Richtig ist: {richtig}. {tipp}".strip() + f"\n{a['text']}\n{g['wozu']['text']}"
                         + _quelle(g["fall"], a, g["wozu"]), [[WEITER]], _bild(a))
    if art == "prinzip":
        return Nachricht(f"Das Prinzip\n{g['prinzip']['text']}" + _quelle(g["prinzip"]), [[WEITER]], _bild(g["prinzip"]))
    i = int(nr)
    if art == "begriffe":
        teile = _paeckchen(g["begriffe"])
        kopf = "Die Begriffe dazu" + (f" ({i + 1} von {len(teile)})" if len(teile) > 1 else "")
        return Nachricht(kopf + "\n" + "\n".join(f"{b['begriff']}: {b['text']}" for b in teile[i]) + _quelle(*teile[i]),
                         [[WEITER]], [b["bild"] for b in teile[i] if b.get("bild")])
    f = g["fragen"][i]
    if art == "frage":
        return Nachricht(f"Erklär es selbst\n{f['frage']}\nLaut, im Kopf oder als Antwort hier.", [[MUSTER]])
    eigene = f"\n\nDeine Antwort: „{eingabe}“" if eingabe and eingabe != MUSTER else ""
    letzte = i == len(g["fragen"]) - 1
    return Nachricht(f"Musterantwort\n{f['antwort']}" + ("\nSitzt die Grundlage?" if letzte else "") + eigene
                     + _quelle(f), [[JA, NEIN]] if letzte else [[WEITER]])


def weiter(g: dict, schritt: str, text: str) -> tuple[str | None, str | None]:
    """Jans Klick oder Antwort auf einen Schritt: (nächster Schritt, None) oder am Ende (None, neuer Status)."""
    alle = schritte(g)
    if schritt == "fall" and text.lower() == KENNE_ICH.lower():
        return None, "bekannt"
    if text.lower() == ANDERES.lower():
        return THEMENWAHL, None
    if schritt not in alle or schritt == alle[-1]:  # letzter Schritt oder die Nachfrage nach einem erledigten Block
        wort = text.strip().lower()
        if wort.startswith("ja"):
            return None, "sitzt"
        return (None, "offen") if wort.startswith(("n", "noch")) else (schritt, None)
    return alle[alle.index(schritt) + 1], None


def ist_knopf(g: dict, schritt: str, text: str) -> bool:
    """Hat Jan einen Knopf dieses Schritts getippt? Alles andere hat er frei geschrieben."""
    n = zeigen(g, schritt) if schritt in schritte(g) else nachfrage(g)
    return text.strip().lower() in {k.lower() for zeile in n.knoepfe for k in zeile}


def themenwahl(liste: list[tuple[str, dict]]) -> tuple[Nachricht, dict[str, str]]:
    """Themen zur Wahl, je eine Zeile und ein Knopf. liste: (Modul, Grundlage). Gibt (Nachricht, Knopf -> „modul:thema“)."""
    zuordnung = {g["kurz"]: f"{modul}:{g['thema']}" for modul, g in liste[:MAX_WAHL]}
    zeilen = [f"{g['kurz']}: {g['teaser']}" for _, g in liste[:MAX_WAHL]]
    return Nachricht("Womit fängst du an?\n" + "\n".join(zeilen), [[k] for k in zuordnung]), zuordnung


def nachfrage(g: dict) -> Nachricht:
    """Block erledigt, ohne dass die Grundlage hier durchlief (z. B. am Blatt gelernt)."""
    return Nachricht(f"Sitzt die Grundlage zu {g['kurz']}?\nBei „{JA}“ kommen ab der nächsten Abfrage Karten dazu.",
                     [[JA, NEIN]])


def abschluss(g: dict, status: str, wartet: str, naechstes: str, karten_ab: str, blatt: str | None) -> Nachricht:
    """Nach dem letzten Schritt. karten_ab: wann die nächste Abfrage ist, blatt: hängt an, wenn Jan es noch nicht hat."""
    if status == "offen":
        return Nachricht(ergebnis(f"In Ordnung, {g['kurz']} bleibt offen.", "Karten dazu kommen noch nicht.", wartet,
                                  ("das Blatt im Anhang, es erklärt mehr." if blatt else naechstes),
                                  "Ich zeige dir die Grundlage beim nächsten Lernblock noch einmal."),
                         [], [blatt] if blatt else [])
    return Nachricht(ergebnis(f"Grundlage {g['kurz']} ist fertig.", f"Karten zu dem Thema sind frei, {karten_ab}.", wartet,
                              ("das Blatt im Anhang." if blatt else naechstes)), [], [blatt] if blatt else [])


# ---------- Prüfung der Texte ----------

# Was in Jans Texten nichts zu suchen hat. Muster statt Wörter, damit Beugungen mitgehen.
FLOSKELN = re.compile(
    r"!|[–—]|\bspannend|\bfaszinier|\bverblüff|\büberraschend|\berstaunlich|\bmagi(?:e|sch)|\bgeheim|\bkrass|\bheld|"
    r"\babenteuer|\bdetektiv|\bstell dir\b|\bstellen sie sich\b|\bwusstest du|\bkennst du das|\bder clou|\bknackpunkt|"
    r"\bgenau (?:hier|das|deshalb|darum)\b|\bwillkommen|\beintauch|\btauch(?:en)? wir\b|\blass uns|\bschauen wir|\bkurz gesagt|\bam ende des tages|"
    r"\bnicht nur\b|\bletztlich\b|\bletztendlich\b|\bdreh- und angelpunkt|\bherzstück|\bgame ?changer|"
    r"\bessenziell|\bnahtlos|\bganzheitlich|\bfrisst|\bgefressen|\bstumm|\bflüster|\bverrät|\berzählt\b|\bsuper\b|"
    r"\bprima\b|\bgut gemacht|[\U0001F300-\U0001FAFF☀-➿]", re.IGNORECASE)
MAX_WOERTER = 22


def stil_pruefen(text: str) -> list[str]:
    fehler = [f"Floskel oder Zeichen „{m.group(0)}“" for m in FLOSKELN.finditer(text)]
    for satz in re.split(r"(?<=[.?:])\s+|\n", re.sub(r"\b(z|u|d|S|Nr|Abs|bzw|ca)\. ", r"\1 ", text)):
        if len(satz.split()) > MAX_WOERTER:
            fehler.append(f"Satz mit {len(satz.split())} Wörtern: {satz[:50]}…")
    return fehler


def _laengen(g: dict) -> list[str]:
    fehler = []
    for s in schritte(g):
        eingabe = max(g["fall"]["antworten"], key=len) if s == "aufloesung" else ""
        n = zeigen(g, s, eingabe)
        sichtbar = n.text.split("\n\n")[0].splitlines()
        if len(sichtbar[0]) > 100:
            fehler.append(f"{s}: Kopfzeile hat {len(sichtbar[0])} Zeichen")
        if len(sichtbar) - 1 > JE_NACHRICHT:
            fehler.append(f"{s}: {len(sichtbar) - 1} Absätze, höchstens {JE_NACHRICHT}")
        if sum(map(len, sichtbar[1:])) > SICHTBAR or any(len(z) > 300 for z in sichtbar):
            fehler.append(f"{s}: {sum(map(len, sichtbar[1:]))} Zeichen, höchstens {SICHTBAR}, je Absatz 300")
        fehler += [f"{s}: Knopf „{k}“ ist zu lang" for z in n.knoepfe for k in z if len(k) > 40]
    return fehler


def pruefen(g: dict, fundstellen=None, themen=None) -> list[str]:
    """Fehler eines Textes: Aufbau, Länge, Stil und Quellen. fundstellen(liste) -> Fehlerliste (belege.py)."""
    try:
        teile = [("fall", g["fall"]), ("aufloesung", g["aufloesung"]), ("wozu", g["wozu"]), ("prinzip", g["prinzip"])]
        teile += [(f"begriffe[{i}]", b) for i, b in enumerate(g["begriffe"])]
        teile += [(f"fragen[{i}]", f) for i, f in enumerate(g["fragen"])]
        fehler = _laengen(g)
        if not 0 <= g["fall"]["richtig"] < len(g["fall"]["antworten"]) or len(set(g["fall"]["antworten"])) != 3:
            fehler.append("fall: drei verschiedene Antworten und der Index der richtigen")
        if not g["fragen"] or not 2 <= len(g["begriffe"]) <= 6:
            fehler.append("mindestens eine Frage und zwei bis sechs Begriffe")
        if len(f"Starten: Grundlage {g['kurz']}") > 40:
            fehler.append("kurz: zu lang für den Knopf im Plan")
        if not 10 <= len(g["teaser"]) <= 110:
            fehler.append("teaser: 10 bis 110 Zeichen")
        fehler += [f"teaser: {f}" for f in stil_pruefen(g["teaser"])]
    except (KeyError, TypeError, IndexError) as f:
        return [f"Aufbau: {type(f).__name__} {f}"]
    if themen is not None:
        fehler += [f"Thema {t} steht nicht im Prüfungsplan" for t in [g["thema"], *g.get("vorher", [])] if t not in themen]
    for wo, teil in teile:
        for feld in ("text", "frage", "antwort", "begriff"):
            fehler += [f"{wo}: {f}" for f in stil_pruefen(teil.get(feld, ""))]
        if fundstellen is not None:
            fehler += [f"{wo}: {f}" for f in fundstellen(teil.get("quellen"))]
    for a in g["fall"]["antworten"]:
        fehler += [f"fall: {f}" for f in stil_pruefen(a)]
    return fehler
