"""Unterricht im Gespräch: Befehle für den Chat im Ordner telefon/, mit dem Jan in Claude Code telefoniert.

Der Chat redet, Python führt Buch. Jeder Befehl gibt auf einmal zurück, was der Chat zum Weiterreden braucht, damit im
Gespräch keine Pausen entstehen. Der Lernstand ist derselbe wie bei uni-lernen (lernen.Lauf, gleiche Sperre), nur geht
nichts nach Telegram. Die Gesprächsregeln stehen in telefon/CLAUDE.md.

  start                          was heute dran ist
  thema [Stichwort]              Stoff einer Grundlage, ohne Stichwort die nächste
  blatt [Stichwort]              das ganze Lernblatt zum Vertiefen
  sitzt | offen [Stichwort]      Grundlage abschließen
  test [Modul]                   Eingangstest beginnen oder fortsetzen
  test-ende                      Eingangstest abbrechen, das Teilergebnis zählt
  karten [Anzahl] [Stichwort]    fällige und neue Karten, mit Stichwort nur zu diesem Thema oder Modul
  pruefung [Modul] [Anzahl]      mündliche Prüfungsfragen mit Musterantwort
  bewerten 1=gut 2-4=nochmal     Antworten zur letzten Liste speichern
  bild Worte | suche Worte       Folien und Fotos oder Textstellen aus den Unterlagen
  merken Satz                    Jans Wunsch für alle Gespräche
  abhaken [Nummer]               Block im Tagesplan erledigt
  ende                           Zusammenfassung, Gespräch beenden
  regeln                         die Gesprächsregeln, für einen Chat auf Jans Mac

Aufruf im Ordner telefon/: ./lernen.sh start
"""

import fcntl
import re
import sys
from datetime import datetime
from pathlib import Path

import anruf
import belege
import abfrage
import eingangstest
import lernen
import lernplan
import schleifen
import seiten
import tutor
from lerntexte import aufzaehlen, mehrzahl

TELEFON = lernen.HIER / "telefon"
KARTEN, FRAGEN = 10, 6
RUNDE = 15  # so viele Karten am Stück, etwa elf Minuten
MINUTEN_GRUNDLAGE, MINUTEN_FRAGE = 15, 4  # im Gespräch, geschätzt
WERTE = {"nochmal": 1, "falsch": 1, "nicht": 1, "schwer": 2, "teilweise": 2, "gut": 3, "gewusst": 3, "richtig": 3, "leicht": 4}
WOCHENTAGE = ("Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag")
UMLAUTE = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"})
KUERZEL_MODUL = {"cp": "computerbasierte-planung", "hs": "holzschutz", "ihs": "holzschutz"}


class Rueckfrage(Exception):
    """Der Befehl passt gerade nicht. Der Text sagt dem Chat, was stattdessen geht."""


def falten(text: str) -> str:
    return text.casefold().translate(UMLAUTE)


def woerter(text: str) -> list[str]:
    return [w for w in re.split(r"[^a-z0-9]+", falten(text)) if len(w) > 1]


def eine_zeile(text: str) -> str:
    return " ".join(str(text).split())


def noten(argumente: list[str]) -> dict[int, int]:
    """"1=gut 2-4=nochmal" -> {1: 3, 2: 1, 3: 1, 4: 1}."""
    ergebnis = {}
    for a in " ".join(argumente).replace(",", " ").split():
        m = re.fullmatch(r"(\d+)(?:-(\d+))?=(\w+)", a)
        if not m or falten(m.group(3)) not in WERTE:
            raise Rueckfrage(f"„{a}“ verstehe ich nicht. So geht es: bewerten 1=gut 2=schwer 3=nochmal 4=leicht")
        for nr in range(int(m.group(1)), int(m.group(2) or m.group(1)) + 1):
            ergebnis[nr] = WERTE[falten(m.group(3))]
    if not ergebnis:
        raise Rueckfrage("Es fehlen die Bewertungen, zum Beispiel: bewerten 1=gut 2=nochmal")
    return ergebnis


class Gespraech(lernen.Lauf):
    """Wie ein Lauf von uni-lernen, nur dass nichts nach Telegram geht. basis: Ordner, zu dem Bildpfade gehören."""

    def __init__(self, ordner: Path, jetzt: datetime, basis: Path = lernen.HIER, **kw):
        super().__init__(ordner, jetzt, **kw)
        self.basis = basis
        self.buch = anruf.lesen(self.lernen)
        self.g = anruf.gespraech(self.buch, jetzt)

    def senden(self, n, art=None, daten=None):
        return None

    # ---------- Finden ----------

    def alle_themen(self) -> list[tuple[str, str]]:
        return [(m, t) for m in self.abfragemodule(auch_wartende=True) for t in self.modul(m).themen]

    def modul_aus(self, text: str) -> str | None:
        """Modul, das in Jans Worten vorkommt."""
        worte = woerter(text)
        for modul in self.abfragemodule(auch_wartende=True):
            namen = woerter(f"{modul} {self.name(modul)} {self.kurz.get(modul, '')}")
            if any(KUERZEL_MODUL.get(w) == modul or (len(w) > 4 and w in namen) for w in worte):
                return modul
        return None

    def thema_aus(self, text: str) -> tuple[str, str]:
        """(Modul, Thema) zu einem Stichwort: Kennung, Kurztitel, Titel oder ein Wort daraus. Ohne Text: das aktuelle."""
        if not text.strip():
            if self.g["thema"]:
                return tuple(self.g["thema"].split(":", 1))
            raise Rueckfrage("Noch kein Thema gewählt. Erst: thema, mit oder ohne Stichwort")
        gesucht = text.strip().split(":")[-1]
        worte = [w for w in woerter(text) if w not in ("und", "der", "die", "das", "zu", "vom", "von")]
        bester, punkte = None, 0.0
        for modul, thema in self.alle_themen():
            if gesucht == thema:
                return modul, thema
            g = self.grundlagen(modul).texte.get(thema, {})
            felder = ((g.get("kurz", ""), 4), (self.modul(modul).themen[thema].get("titel", "") + " " + thema, 2),
                      (" ".join(b["begriff"] for b in g.get("begriffe", [])), 1))
            summe = 0.0
            for feld, gewicht in felder:
                namen = woerter(feld)
                for w in worte:
                    if w in namen:
                        summe += gewicht
                    elif len(w) >= 5 and any(w[:-1] in n or (len(n) >= 5 and n[:-1] in w) for n in namen):
                        summe += gewicht / 2
            if summe > punkte:
                bester, punkte = (modul, thema), summe
        if bester is None:
            raise Rueckfrage(f"Kein Thema passt zu „{text}“. Es gibt: " + ", ".join(
                self.kurztitel(m, t) for m, t in self.alle_themen() if t in self.grundlagen(m).texte))
        return bester

    def kurztitel(self, modul: str, thema: str) -> str:
        return self.grundlagen(modul).texte.get(thema, {}).get("kurz") or self.modul(modul).themen[thema].get("titel", thema)

    def offene_themen(self, modul: str) -> list[str]:
        return self.grundlagen(modul).reihe(self.themen_reihe(modul))

    def pfad(self, datei: str) -> str:
        return str(self.basis / datei)

    # ---------- Überblick ----------

    def _test_text(self, modul: str) -> str:
        fragen = eingangstest.auswahl(self.modul(modul), self._muendlich(modul))
        n = sum(f["typ"] == "karte" for f in fragen)
        return f"Eingangstest {self.name(modul)}, {len(fragen)} Fragen, etwa {eingangstest.minuten(n, len(fragen) - n)} Minuten"

    def _grundlage_text(self, modul: str, thema: str) -> str:
        return f"{self.name(modul)}, Grundlage {self.kurztitel(modul, thema)}, etwa {MINUTEN_GRUNDLAGE} Minuten"

    def dran(self) -> list[tuple[str, str]]:
        """Was als Nächstes kommt, das Erste zuerst: (was es ist, Befehl)."""
        schritte: list[tuple[str, str]] = []
        plan: list[tuple[str, str]] = []
        a = self.sitzung.get("aktiv")
        test_laeuft = bool(a) and a["art"] == "eingangstest"
        if test_laeuft:
            schritte.append((f"Eingangstest {self.name(a['modul'])}, weiter bei Frage {a['pos'] + 1} von "
                             f"{len(a['fragen'])}", f"test {a['modul']}"))
        elif self.freie_karten():  # am Anfang, denn Telegram schickt keine Karten mehr
            schritte.append((self._karten_text(), f"karten {min(self.freie_karten(), RUNDE)}"))
        for b in self.plan_laden(self.heute):
            if b.status != "offen" or (test_laeuft and b.art == "eingangstest" and b.modul == a["modul"]):
                continue
            name = self.name(b.modul)
            if b.art == "eingangstest":
                plan.append((self._test_text(b.modul), f"test {b.modul}"))
            elif b.art == "lernen" and self.grundlagen(b.modul).offen(b.thema_id):
                plan.append((self._grundlage_text(b.modul, b.thema_id), f"thema {b.thema_id}"))
            elif b.art == "lernen" and b.thema_id:
                plan.append((f"{name}, Karten zu {b.thema}", f"karten {KARTEN} {b.thema_id}"))
            elif b.art == "lernen" and self.offene_themen(b.modul):
                t = self.offene_themen(b.modul)[0]
                plan.append((self._grundlage_text(b.modul, t), f"thema {t}"))
            elif b.art == "muendlich" and (self.lernen / b.modul / "muendlich.json").exists():
                plan.append((f"{name}, mündliche Probe, etwa {FRAGEN * MINUTEN_FRAGE} Minuten", f"pruefung {b.modul}"))
            else:
                plan.append((schleifen.block_kurz(b, self.namen), "ohne Befehl, im Gespräch begleiten"))
        if plan or test_laeuft:
            return schritte + plan
        module = self.abfragemodule(auch_wartende=True)
        schritte += [(self._test_text(m), f"test {m}") for m in module if self.wartet_auf_test(m)]
        schritte += [(self._grundlage_text(m, t), f"thema {t}") for m in module for t in self.offene_themen(m)[:1]]
        return schritte or [(f"mündliche Prüfung {self.name(m)} üben, etwa {FRAGEN * MINUTEN_FRAGE} Minuten", f"pruefung {m}")
                            for m in module if (self.lernen / m / "muendlich.json").exists()]

    def freie_karten(self) -> int:
        """Was heute noch dran ist: fällige Karten und die neuen des Tages."""
        return sum(len(self.modul(m).auswahl(self.jetzt, max_karten=60)) for m in self.abfragemodule())

    def faellige_karten(self) -> int:
        return sum(len(self.modul(m).faellige(self.jetzt)) for m in self.abfragemodule())

    def _karten_text(self) -> str:
        frei, alt = self.freie_karten(), self.faellige_karten()
        davon = "" if alt in (0, frei) else f", davon {alt} zum Wiederholen"
        dauer = max(1, round(min(frei, RUNDE) * lernen.lernmodell.SEKUNDEN_PRO_KARTE / 60))
        return (f"{mehrzahl(frei, 'Karte', 'Karten')} abfragen{davon}, {'erste Runde ' if frei > RUNDE else ''}etwa "
                f"{mehrzahl(dauer, 'Minute', 'Minuten')}")

    def start(self, _: list[str]) -> str:
        teile = [f"{WOCHENTAGE[self.heute.weekday()]}, {self.jetzt:%d.%m.%Y}, {self.jetzt:%H:%M} Uhr"]
        wuensche = tutor.vorlieben(self.lernen)
        if wuensche:
            teile.append("JANS WÜNSCHE:\n" + "\n".join(f"- {w}" for w in wuensche))
        termine = sorted((p.beginn.date(), f"{p.art} {self.name(m)}") for m, liste in self.pruefungen.items()
                         for p in liste if p.beginn and not p.abgabe and self.dabei(m) and p.beginn >= self.jetzt)
        teile.append("PRÜFUNGEN: " + "; ".join(f"{was} am {tag:%d.%m.}, in {(tag - self.heute).days} Tagen"
                                              for tag, was in termine[:4]))
        bloecke = self.plan_laden(self.heute)
        if bloecke:
            teile.append("PLAN HEUTE:\n" + "\n".join(
                f"{i}. {lernplan.uhr(b.beginn)} {schleifen.block_kurz(b, self.namen)}"
                f"{f', {b.thema}' if b.thema else ''}, {b.minuten} Minuten, {b.status}" for i, b in enumerate(bloecke, 1)))
        schritte = self.dran()
        teile.append("ALS NÄCHSTES:\n" + "\n".join(f"{i}. {was} -> ./lernen.sh {b}" if not b.startswith("ohne") else
                                                   f"{i}. {was} ({b})" for i, (was, b) in enumerate(schritte, 1)))
        for m in self.abfragemodule(auch_wartende=True):
            offen = self.offene_themen(m)
            fertig = len(self.grundlagen(m).texte) - len(offen)
            teile.append(f"OFFENE GRUNDLAGEN {self.name(m)} ({fertig} von {len(self.grundlagen(m).texte)} sitzen): "
                         + ", ".join(self.kurztitel(m, t) for t in offen[:6]) + (" und weitere" if len(offen) > 6 else ""))
        alt = self.faellige_karten()
        teile.append(f"KARTEN HEUTE: {alt} zum Wiederholen, {max(0, self.freie_karten() - alt)} neue")
        return "\n\n".join(teile)

    # ---------- Grundlage ----------

    def thema(self, args: list[str]) -> str:
        if args:
            modul, thema = self.thema_aus(" ".join(args))
        else:
            offen = [(m, t) for b in self.plan_laden(self.heute) if b.status == "offen" and b.art == "lernen"
                     for m, t in [(b.modul, b.thema_id)] if self.grundlagen(m).offen(t)]
            offen += [(m, t) for m in self.abfragemodule(auch_wartende=True) for t in self.offene_themen(m)[:1]]
            if not offen:
                raise Rueckfrage("Alle Grundlagen sitzen. Weiter mit: karten oder pruefung")
            modul, thema = offen[0]
        self.g["thema"] = f"{modul}:{thema}"
        ablage = self.grundlagen(modul)
        g, m = ablage.texte.get(thema), self.modul(modul)
        kopf = f"THEMA {self.kurztitel(modul, thema)} ({m.themen[thema].get('titel', thema)}), {self.name(modul)}"
        ziele = [z["text"] for z in m.themen[thema].get("lernziele", [])]
        if g is None:
            return f"{kopf}\nDazu gibt es keine vorbereitete Grundlage. Nimm das Blatt oder die Suche: ./lernen.sh suche ...\n" \
                   "LERNZIELE:\n" + "\n".join(f"- {z}" for z in ziele)
        ablage.gezeigt(thema, self.jetzt)
        stand = {"sitzt": "sitzt schon", "bekannt": "kennt Jan schon"}.get(ablage.stand[thema]["status"], "noch offen")
        f = g["fall"]

        def q(*teile_) -> str:
            stellen = list(dict.fromkeys(s for t in teile_ for s in t.get("quellen", [])))
            return f" [{'; '.join(stellen)}]" if stellen else ""
        teile = [f"{kopf}, Wichtigkeit {m.score(thema)} von 5, {stand}",
                 f"FALL: {eine_zeile(f['text'])}{q(f)}\nFRAGE DAZU: {f['frage']}\nRICHTIG: {f['antworten'][f['richtig']]} "
                 f"(nicht: {'; '.join(a for i, a in enumerate(f['antworten']) if i != f['richtig'])})",
                 f"WARUM: {eine_zeile(g['aufloesung']['text'])}{q(g['aufloesung'])}",
                 f"WOFÜR: {eine_zeile(g['wozu']['text'])}{q(g['wozu'])}",
                 f"PRINZIP: {eine_zeile(g['prinzip']['text'])}{q(g['prinzip'])}",
                 "BEGRIFFE:\n" + "\n".join(f"- {b['begriff']}: {eine_zeile(b['text'])}{q(b)}" for b in g["begriffe"]),
                 "JAN ERKLÄRT ES SELBST:\n" + "\n".join(
                     f"{i}. {x['frage']}\n   Erwartet: {eine_zeile(x['antwort'])}{q(x)}" for i, x in enumerate(g["fragen"], 1))]
        if ziele:
            teile.append("LERNZIELE:\n" + "\n".join(f"- {z}" for z in ziele))
        bilder = self.themenbilder(modul, thema)
        if bilder:
            teile.append("BILDER DAZU:\n" + "\n".join(f"- {self.pfad(b['datei'])} | {b['titel']} [{b['quelle']}]" for b in bilder))
        n = sum(k["thema"] == thema for k in m.karten.values())
        teile.append(f"DANACH: ./lernen.sh sitzt oder ./lernen.sh offen, dann ./lernen.sh karten 8 {thema} ({n} Karten). "
                     f"Mehr Tiefe: ./lernen.sh blatt")
        return "\n\n".join(teile)

    def blatt(self, args: list[str]) -> str:
        modul, thema = self.thema_aus(" ".join(args))
        self.g["thema"] = f"{modul}:{thema}"
        quelle = self.grundlagen(modul).texte.get(thema, {}).get("blatt_quelle")
        daten = tutor.blatt_lesen(self.basis / quelle) if quelle else None
        if not daten:
            raise Rueckfrage(f"Zu {self.kurztitel(modul, thema)} gibt es kein Blatt. Such stattdessen: suche ...")
        return f"BLATT {daten.get('titel', '')}\n" + "\n".join(tutor.blatt_zeilen(daten))

    def _abschliessen(self, args: list[str], status: str) -> str:
        modul, thema = self.thema_aus(" ".join(args))
        if thema not in self.grundlagen(modul).texte:
            raise Rueckfrage("Zu diesem Thema gibt es keine Grundlage zum Abschließen.")
        self.grundlage_abschliessen(modul, thema, status)
        kurz = self.kurztitel(modul, thema)
        if status == "sitzt" and kurz not in self.g["themen"]:
            self.g["themen"].append(kurz)
        self.speichern()
        weiter = [(m, t) for m in (modul, *self.abfragemodule(auch_wartende=True)) for t in self.offene_themen(m)
                  if t != thema][:2]
        naechste = "".join(f"\nAnderes Thema: {self.kurztitel(m, t)}. {self.grundlagen(m).texte[t]['teaser']} -> "
                           f"./lernen.sh thema {t}" for m, t in dict.fromkeys(weiter))
        if status == "offen":
            return f"GESPEICHERT: {kurz} bleibt offen und kommt wieder.{naechste}"
        frei = sum(k["thema"] == thema for k in self.modul(modul).karten.values())
        return f"GESPEICHERT: {kurz} sitzt.\nKarten dazu: ./lernen.sh karten 8 {thema} ({frei} sind jetzt frei){naechste}"

    def sitzt(self, args: list[str]) -> str:
        return self._abschliessen(args, "sitzt")

    def offen(self, args: list[str]) -> str:
        return self._abschliessen(args, "offen")

    # ---------- Fragenlisten ----------

    def zeigbild(self, modul: str, bild: str) -> str:
        """Die Ausschnitte aus dem Bestimmungskasten sind winzig. Das ganze Foto mit Markierung zeigt mehr und verrät nichts."""
        m = re.fullmatch(r"(kasten-\d+)-frage\.jpg", Path(bild).name)
        gross = self.lernen / modul / "seiten" / "fotos" / f"{m.group(1)}.jpg" if m else None
        return str(gross) if gross and gross.is_file() else self.pfad(bild)

    def _karte(self, nr: int, modul: str, k: dict) -> str:
        bild = f"\n   ERST ZEIGEN: {self.zeigbild(modul, k['bild'])}" if k.get("bild") else ""
        return (f"{nr}. {self.kurztitel(modul, k['thema'])}: {eine_zeile(k['frage'])}{bild}\n"
                f"   Antwort: {eine_zeile(k['antwort'])} [{k['quelle']}]")

    def _muendlich_text(self, nr: int, modul: str, f: dict) -> str:
        b = f.get("bewertung", {})
        dazu = "".join(f" {was}: {b[k]}." for was, k in (("Gewusst heißt", "erfuellt"), ("Teilweise heißt", "teilweise")) if b.get(k))
        return (f"{nr}. MÜNDLICH, etwa 3 Minuten, {self.kurztitel(modul, f['thema'])}: {eine_zeile(f['frage'])}\n"
                f"   Musterantwort: {eine_zeile(f['musterantwort'])}{dazu} [{'; '.join(f.get('quellen', []))}]")

    def test(self, args: list[str]) -> str:
        a = self.sitzung.get("aktiv")
        if not a or a["art"] != "eingangstest":
            geplant = {b.modul: b.id for b in reversed(self.plan_laden(self.heute))
                       if b.art == "eingangstest" and b.status == "offen"}
            modul = self.modul_aus(" ".join(args)) or next(reversed(geplant), None) or self.naechster_test()
            if modul is None:
                raise Rueckfrage("Es ist kein Eingangstest offen.")
            block = geplant.get(modul)
            self.test_starten(modul, block)
            a = self.sitzung.get("aktiv")
            self.sitzung["geparkt"] = None  # eine Abfrage aus Telegram läuft danach nicht weiter
            if not a or a["art"] != "eingangstest":
                raise Rueckfrage(f"Für {self.name(modul)} gibt es keine Fragen.")
        modul, m = a["modul"], self.modul(a["modul"])
        muendlich = {f["id"]: f for f in self._muendlich(modul)}
        zeilen = [self._karte(i, modul, m.karten[f["id"]]) if f["typ"] == "karte" else
                  self._muendlich_text(i, modul, muendlich[f["id"]])
                  for i, f in enumerate(a["fragen"], 1) if i > a["pos"]]
        self.g["liste"] = {"art": "test"}
        self.speichern()
        return (f"EINGANGSTEST {self.name(modul)}: noch {len(zeilen)} von {len(a['fragen'])} Fragen. Stell sie der Reihe nach, "
                f"ohne Hilfe. Speichern: ./lernen.sh bewerten {a['pos'] + 1}=gut {a['pos'] + 2}=nochmal\n\n" + "\n".join(zeilen))

    def _test_bewerten(self, werte: dict[int, int]) -> str:
        a = self.sitzung.get("aktiv")
        if not a or a["art"] != "eingangstest":
            raise Rueckfrage("Der Eingangstest läuft nicht mehr. Ergebnis und nächster Schritt: start")
        m, gesamt = self.modul(a["modul"]), len(a["fragen"])
        for nr, wert in sorted(werte.items()):
            if nr <= a["pos"]:
                continue  # schon gespeichert
            if nr != a["pos"] + 1:
                raise Rueckfrage(f"Gespeichert bis Frage {a['pos']}. Es fehlt Frage {a['pos'] + 1}, die Reihenfolge zählt.")
            eingangstest.werten(a, m, wert, self.jetzt)
            self.speichern()
            if a["pos"] == gesamt:
                return self._test_ergebnis("fertig")
        return f"GESPEICHERT bis Frage {a['pos']} von {gesamt}. Weiter mit Frage {a['pos'] + 1}."

    def _test_ergebnis(self, grund: str) -> str:
        modul = self.sitzung["aktiv"]["modul"]
        self.sitzung["geparkt"] = None
        beantwortet = bool(self.sitzung["aktiv"]["antworten"])
        self.test_beenden(grund)
        self._module.pop(modul, None)  # was der Test zeigt, ändert die Reihenfolge und die Sperren
        self.g["liste"] = None
        if not beantwortet:
            self.speichern()
            return "TEST ABGEBROCHEN, noch ohne Antwort. Er zählt nicht und kommt wieder."
        if modul not in self.g["tests"]:
            self.g["tests"].append(modul)
        self.speichern()
        e = self.letzter_test(modul)
        schwach = aufzaehlen([self.kurztitel(modul, t) for t in e["schwaechste"]])
        naechste = [f"Als Nächstes: {was} -> ./lernen.sh {b}" for was, b in self.dran()[:1]]
        naechste += [f"Oder gleich das schwächste Thema: ./lernen.sh thema {t}" for t in self.offene_themen(modul)[:1]]
        return (f"TEST FERTIG: {e['treffer']} von {e['beantwortet']} gewusst, {round(e['quote'] * 100)} Prozent."
                + (f"\nAm schwächsten: {schwach}." if schwach else "")
                + "\nJe Thema: " + "; ".join(f"{self.kurztitel(modul, t['id'])} {t['treffer']} von {t['gesamt']}" for t in e["themen"])
                + "".join(f"\n{z}" for z in naechste))

    def test_ende(self, _: list[str]) -> str:
        a = self.sitzung.get("aktiv")
        if not a or a["art"] != "eingangstest":
            raise Rueckfrage("Es läuft kein Eingangstest.")
        return self._test_ergebnis("abgebrochen")

    def karten(self, args: list[str]) -> str:
        anzahl = next((int(a) for a in args if a.isdigit()), KARTEN)
        text = " ".join(a for a in args if not a.isdigit())
        a = self.sitzung.get("aktiv")
        if a and a["art"] == "eingangstest":
            raise Rueckfrage("Erst der Eingangstest, er läuft noch: test")
        thema, modul = None, None
        if text:
            modul = self.modul_aus(text)
            if modul is None:
                modul, thema = self.thema_aus(text)
        if thema:
            m = self.modul(modul)
            if thema in m.gesperrt:
                raise Rueckfrage(f"Karten zu {self.kurztitel(modul, thema)} kommen nach der Grundlage: thema {thema}")
            paare = [[modul, i] for i in m.faellige(self.jetzt) + m.neue() if m.karten[i]["thema"] == thema][:anzahl]
        else:
            module = {n: self.modul(n) for n in self.abfragemodule() if modul in (None, n)}
            paare = abfrage.auswahl(module, self._tage(module), self.jetzt, anzahl)
        if not paare:
            raise Rueckfrage("Gerade ist keine Karte frei. Neue kommen mit jeder Grundlage, die sitzt, fällige morgen wieder. "
                             + " ".join(f"{was}: {b}" for was, b in self.dran()[:1]))
        if a and a["art"] == "abfrage":
            self.sitzung["aktiv"] = None  # dieselben Karten nicht noch einmal in Telegram
            self.speichern()
        self.g["liste"] = {"art": "karten", "fragen": paare, "fertig": []}
        return (f"KARTEN: {len(paare)}. Einzeln fragen, selbst bewerten, alle fünf Karten speichern: ./lernen.sh bewerten 1=gut 2=nochmal"
                "\n\n" + "\n".join(self._karte(i, n, self.modul(n).karten[k]) for i, (n, k) in enumerate(paare, 1)))

    def _tage(self, module) -> dict[str, int | None]:
        naechste = {n: lernplan.naechste_pruefung(self.pruefungen.get(n, []), self.jetzt) for n in module}
        return {n: (p.beginn.date() - self.heute).days if p else None for n, p in naechste.items()}

    def pruefung_ueben(self, args: list[str]) -> str:
        """Mündliche Fragen reihum über die Themen, wichtige zuerst; was lange nicht dran war, kommt vor dem Letzten."""
        anzahl = next((int(a) for a in args if a.isdigit()), FRAGEN)
        modul = self.modul_aus(" ".join(args)) or (self.g["thema"] or "").split(":")[0] or None
        if modul is None:
            raise Rueckfrage("Für welches Fach? pruefung holzschutz oder pruefung cp")
        m = self.modul(modul)
        zuletzt = {e["karte"]: e["zeit"] for e in m.verlauf if e.get("typ") == "muendlich"}
        gruppen: dict[str, list] = {}
        for f in sorted(self._muendlich(modul), key=lambda f: zuletzt.get(f["id"], "")):
            gruppen.setdefault(f["thema"], []).append(f)
        reihe = sorted(eingangstest.themen_reihenfolge(m), key=lambda t: max(
            (zuletzt.get(f["id"], "") for f in gruppen.get(t, [])), default=""))
        liste = eingangstest.reihum(gruppen, reihe, anzahl)
        if not liste:
            raise Rueckfrage(f"Für {self.name(modul)} gibt es keine mündlichen Fragen.")
        self.g["liste"] = {"art": "muendlich", "fragen": [[modul, f["id"], f["thema"]] for f in liste], "fertig": []}
        return (f"MÜNDLICHE PRÜFUNG {self.name(modul)}, {len(liste)} Fragen. Speichern: ./lernen.sh bewerten 1=gewusst 2=teilweise "
                "3=nicht\n\n" + "\n".join(self._muendlich_text(i, modul, f) for i, f in enumerate(liste, 1)))

    def bewerten(self, args: list[str]) -> str:
        werte, liste = noten(args), self.g["liste"]
        if not liste:
            raise Rueckfrage("Es gibt gerade keine Fragenliste. Erst: karten, test oder pruefung")
        if liste["art"] == "test":
            return self._test_bewerten(werte)
        fragen, fertig, nochmal = liste["fragen"], liste["fertig"], []
        zu_viel = [nr for nr in werte if not 1 <= nr <= len(fragen)]
        if zu_viel:
            raise Rueckfrage(f"Die Liste hat nur {len(fragen)} Fragen, Nummer {zu_viel[0]} gibt es nicht.")
        for nr, wert in sorted(werte.items()):
            if nr in fertig:
                continue
            modul, kennung = fragen[nr - 1][:2]
            m = self.modul(modul)
            if liste["art"] == "karten":
                m.bewerten(kennung, wert, self.jetzt, {"weg": "anruf"})
                self.g["karten"] += 1
                self.g["gewusst"] += wert >= lernen.lernmodell.RICHTIG_AB
                if wert == 1:
                    nochmal.append(nr)
            else:
                m.vermerken(kennung, fragen[nr - 1][2], wert, self.jetzt, {"art": "muendlich", "weg": "anruf"})
                self.g["muendlich"] += 1
            fertig.append(nr)
        slot = self.aktueller_slot()
        if liste["art"] == "karten" and slot:  # zählt als die Abfrage dieser Zeit
            schleifen.herzschlag(self.herz, "abfrage", self.jetzt, slot)
            self.speichern()
        offen = [nr for nr in range(1, len(fragen) + 1) if nr not in fertig]
        text = f"GESPEICHERT: {len(fertig)} von {len(fragen)}."
        if nochmal:
            text += f" Am Ende noch einmal fragen, ohne neu zu bewerten: {', '.join(map(str, nochmal))}."
        return text + (f" Offen: {', '.join(map(str, offen))}." if offen else f" Liste fertig. Heute im Gespräch: "
                       f"{self.g['karten']} Karten, {self.g['gewusst']} gewusst.")

    # ---------- Unterlagen ----------

    def _suche(self, args: list[str], nur_bilder: bool) -> list[dict]:
        text = " ".join(args).strip()
        if not text:
            raise Rueckfrage("Wonach soll ich suchen? Zum Beispiel: bild Stränge Hausschwamm")
        aktuell = (self.g["thema"] or ":").split(":", 1)
        module = self.abfragemodule(auch_wartende=True)
        module.sort(key=lambda m: m != aktuell[0])
        genannt = self.modul_aus(text)
        treffer = []
        for m in [genannt] if genannt else module:
            stellen = self.stellen(m, aktuell[1]) if m == aktuell[0] else frozenset()
            eintraege = seiten.laden(self.lernen, m)
            if not nur_bilder:  # die Texte der Fotos stammen aus den Karten und wiederholen sich
                eintraege = [e for e in eintraege if e.get("art") != "foto"]
            treffer += seiten.suchen(eintraege, text, 3 if nur_bilder else 5, nur_bilder, stellen)
            if treffer:  # erst das Fach, in dem Jan gerade ist
                break
        return treffer

    def stellen(self, modul: str, thema: str) -> frozenset[str]:
        """Alle Fundstellen des Themas einzeln („IHS Folien S. 86“), aus Grundlage und Karten."""
        g = self.grundlagen(modul).texte.get(thema, {})
        angaben = [q for t in (g.get("fall"), g.get("aufloesung"), g.get("wozu"), g.get("prinzip"), *g.get("begriffe", []),
                               *g.get("fragen", [])) if t for q in t.get("quellen", [])]
        angaben += [s for k in self.modul(modul).karten.values() if k["thema"] == thema for s in k["quelle"].split(";")]
        einzeln = set()
        for a in angaben:
            m = belege.STELLE.match(a.strip())
            if m:
                einzeln |= {f"{m.group('kuerzel').strip()} S. {n}" for n in belege.zahlen(m.group("zahlen"))}
        return frozenset(einzeln)

    def themenbilder(self, modul: str, thema: str) -> list[dict]:
        """Höchstens vier Bilder: je eins zum Titel und zu den Begriffen."""
        eintraege = seiten.laden(self.lernen, modul)
        gefunden: dict[str, dict] = {}
        for wort in [self.kurztitel(modul, thema), *(b["begriff"] for b in self.grundlagen(modul).texte[thema]["begriffe"])]:
            for b in seiten.suchen(eintraege, wort, 1, True):
                gefunden.setdefault(b["datei"], b)
        return list(gefunden.values())[:4]

    def bild(self, args: list[str]) -> str:
        treffer = self._suche(args, nur_bilder=True)
        if not treffer:
            raise Rueckfrage("Dazu gibt es kein Bild in den Unterlagen. Zeichne ein Schema oder beschreib es.")
        return "BILDER, das passendste zuerst:\n" + "\n".join(
            f"{i}. {self.pfad(t['datei'])}\n   {t['titel']} [{t['quelle']}] {eine_zeile(t['auszug'])}" for i, t in enumerate(treffer, 1))

    def suche(self, args: list[str]) -> str:
        treffer = self._suche(args, nur_bilder=False)
        if not treffer:
            raise Rueckfrage("Dazu steht nichts in den Unterlagen. Sag das so und kennzeichne, was du aus allgemeinem Wissen ergänzt.")
        return "TEXTSTELLEN:\n" + "\n".join(f"{i}. [{t['quelle']}] {t['titel']}: {eine_zeile(t['auszug'])}"
                                            + (f"\n   Seite als Bild: {self.pfad(t['datei'])}" if t["datei"] else "")
                                            for i, t in enumerate(treffer, 1))

    # ---------- Rundherum ----------

    def merken(self, args: list[str]) -> str:
        satz = eine_zeile(" ".join(args))
        if len(satz) < 5:
            raise Rueckfrage("Was soll ich mir merken? Ein ganzer Satz, zum Beispiel: merken Beispiele immer aus der Praxis")
        tutor.merken(self.lernen, satz[:200], "im Gespräch", self.jetzt)
        return f"GEMERKT für alle Gespräche: {satz[:200]}"

    def abhaken(self, args: list[str]) -> str:
        bloecke = self.plan_laden(self.heute)
        offen = {i: b for i, b in enumerate(bloecke, 1) if b.status == "offen" and b.art != "eingangstest"}
        nr = next((int(a) for a in args if a.isdigit()), None)
        if nr is None:
            nr = next((i for i, b in offen.items() if b.beginn <= self.jetzt), None)
        if nr not in offen:
            auswahl = "; ".join(f"{i} {schleifen.block_kurz(b, self.namen)}" for i, b in offen.items())
            raise Rueckfrage(f"Welcher Block? Abhaken lassen sich: {auswahl or 'heute keiner'}. "
                             "Ein Eingangstest zählt erst, wenn er gemacht ist.")
        block = offen[nr]
        if (self.posten(block.posten) or {}).get("ergebnis"):
            raise Rueckfrage("Diesen Block hakt Jan in Telegram ab. Dort fragt der Knopf nach dem Ergebnis der Probe.")
        self.block_erledigen(self.heute, block.id)
        self.speichern()
        rest = [schleifen.block_kurz(b, self.namen) for b in self.plan_laden(self.heute) if b.status == "offen"]
        return f"ABGEHAKT: {schleifen.block_kurz(block, self.namen)}. Heute noch offen: {aufzaehlen(rest) or 'nichts'}."

    def ende(self, _: list[str]) -> str:
        g = self.g
        a = self.sitzung.get("aktiv")
        teile = [f"GESPRÄCH: {mehrzahl(anruf.minuten(g), 'Minute', 'Minuten')}"]
        if g["tests"]:
            teile.append("Eingangstest " + aufzaehlen([self.name(m) for m in g["tests"]]))
        if g["themen"]:
            teile.append("sitzt: " + aufzaehlen(g["themen"]))
        if g["karten"]:
            teile.append(f"{mehrzahl(g['karten'], 'Karte', 'Karten')}, {g['gewusst']} gewusst")
        if g["muendlich"]:
            teile.append(mehrzahl(g["muendlich"], "mündliche Frage", "mündliche Fragen"))
        text = [", ".join(teile) + "."]
        if a and a["art"] == "eingangstest":
            text.append(f"Der Eingangstest steht bei Frage {a['pos'] + 1} von {len(a['fragen'])}. Er zählt so, wie er ist, wenn er "
                        "nicht in der Stunde nach seinem Beginn weitergeht.")
        offen = [(i, b) for i, b in enumerate(self.plan_laden(self.heute), 1)
                 if b.status == "offen" and b.beginn <= self.jetzt and b.art != "eingangstest"]
        text += [f"Noch offen im Plan: {schleifen.block_kurz(b, self.namen)}. Zählt es als erledigt: ./lernen.sh abhaken {i}" for i, b in offen]
        text += [f"Beim nächsten Mal: {was}." for was, _ in self.dran()[:1]]
        anruf.beenden(self.buch)
        return "\n".join(text)


BEFEHLE = {"start": "start", "thema": "thema", "blatt": "blatt", "sitzt": "sitzt", "offen": "offen", "test": "test",
           "test-ende": "test_ende", "karten": "karten", "pruefung": "pruefung_ueben", "bewerten": "bewerten",
           "bild": "bild", "suche": "suche", "merken": "merken", "abhaken": "abhaken", "ende": "ende"}


def ausfuehren(gespraech: Gespraech, befehl: str, args: list[str]) -> str:
    """Einen Befehl ausführen und das Gesprächsbuch schreiben."""
    try:
        return getattr(gespraech, BEFEHLE[befehl])(args)
    except Rueckfrage as r:
        return f"GEHT GERADE NICHT: {r}"
    finally:
        anruf.schreiben(gespraech.lernen, gespraech.buch)


def main(argv: list[str]) -> int:
    befehl, args = (argv[0].lower() if argv else "start"), " ".join(argv[1:]).split()
    if befehl == "regeln":
        print((TELEFON / "CLAUDE.md").read_text(encoding="utf-8"))
        return 0
    if befehl not in BEFEHLE:
        fremd = "" if befehl == "hilfe" else f"Den Befehl „{befehl}“ gibt es nicht.\n"
        print(fremd + __doc__.split("\n\n")[2])
        return 0 if befehl == "hilfe" else 1
    try:
        with open(lernen.LERNEN / ".lock", "w") as sperre:
            fcntl.flock(sperre, fcntl.LOCK_EX)  # uni-lernen schreibt dieselben Dateien
            print(ausfuehren(Gespraech(lernen.LERNEN, datetime.now(lernen.ZONE)), befehl, args))
    except Exception:  # noqa: BLE001 – im Gespräch hilft ein Satz mehr als ein Traceback, der steht im Log
        lernen.logger.exception("Anruf: %s %s fehlgeschlagen", befehl, args)
        print("Das hat nicht geklappt, Einzelheiten stehen im Log. Mach im Gespräch weiter und versuch es später noch einmal.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
