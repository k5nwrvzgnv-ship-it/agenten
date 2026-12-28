"""Lernhilfe: antwortet auf das, was Jan beim Lernen frei schreibt (Jan 28.12.2026: „soll schnell auf mein Feedback
reagieren“). Dienst uni-tutor, gestartet von uni-tutor.path, sobald gespraeche.anlegen einen Auftrag ablegt.

Claude bekommt alles im Prompt (Grundlage, Lernziele, Karten, Blatt mit Fundstellen, das bisherige Gespräch) und keine
Werkzeuge. Zurück kommt JSON: Antwort, Fundstellen, eine Aktion und auf Wunsch ein neuer Text für den Schritt. Python
prüft und handelt: ungültige Fundstellen fallen weg, ein neuer Text muss die Prüfung aus grundlagen.py bestehen.

Eigener Agent-Ordner data/tutor und eigener Name, damit die Lernhilfe auch antwortet, während uni recherchiert. Beide Wege
nutzen sie: Telegram (Antwort als Meldung mit den Knöpfen des Schritts) und Portal (die Seite holt die Antwort ab).

data/lernen/vorlieben.json: {"vorlieben": [{"text", "zeit", "anlass"}]}, was Jan sich dauerhaft gewünscht hat.
"""

import copy
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from agentkit import claude_lauf, einstellungen, log, verbrauch

import belege
import gespraeche
import grundlagen
import lernmodell

AGENT = "unitutor"  # nur a-z, sonst lehnt agentkit den Namen ab
HIER = Path(__file__).resolve().parent
LERNEN = HIER / "data" / "lernen"
ORDNER = HIER / "data" / "tutor"
ZONE = ZoneInfo("Europe/Berlin")
AKTIONEN = ("keine", "weiter", "anderes_thema", "sitzt")
MAX_WOERTER, MAX_ZEICHEN = 110, 900
MAX_MINUTEN = 2
VERLAUF = 4                # so viele frühere Wechsel gehen mit in den Prompt
MAX_VORLIEBEN = 20
logger = log.hole_logger(HIER, "uni-tutor")

PROMPT = """Du hilfst Jan beim Lernen. Er studiert Holzingenieurwesen (M.Sc.) und bereitet sich auf die Prüfung „{modul}“ vor.
Gerade geht er eine kurze Grundlage zum Thema „{titel}“ durch. Er ist beim Schritt „{schritt}“ und hat dir geschrieben.

So antwortest du:
- Der erste Satz beantwortet, was er gefragt oder gesagt hat. Höchstens {woerter} Wörter, höchstens drei Absätze.
- Sprich wie ein erfahrener Holzbauingenieur mit einem Kollegen: Ursache, Folge, ein Beispiel vom Bau. Normale, ganze Sätze.
- Ein Fachwort erklärst du in einem Halbsatz, wenn es im Text noch nicht vorkam.
- Inhalte nimmst du aus dem Material unten und nennst die Fundstellen in "quellen", genau so geschrieben wie dort. Steht es
  nicht im Material, du weißt es aber sicher: sag dazu, dass es nicht aus seinen Unterlagen kommt, und lass "quellen" leer.
  Bist du nicht sicher, sag das.
- Hat er in eigenen Worten erklärt: Sag zuerst, was daran stimmt, dann, was fehlt oder falsch ist, an seinen Worten.
- Versteht er etwas nicht: Erkläre es anders als der Text, mit einem anderen Beispiel.
- Kritisiert er den Text oder will er ihn anders (kürzer, anderer Ton, anderes Beispiel): Schreib den Text dieses Schritts neu
  in "text_neu", gleiche Fakten, höchstens drei Absätze zu je 280 Zeichen. In "antwort" steht dann nur, was du geändert hast.
- Wünscht er sich etwas für alle Themen („immer kürzer“, „mehr Fotos“), schreib es in höchstens 15 Wörtern in "merken".
- "aktion": "weiter", wenn er weitergehen will; "anderes_thema", wenn er ein anderes will; "sitzt", wenn er sagt, dass er es
  schon kann; sonst "keine".
Nicht erlaubt: Lob, Ausrufezeichen, Gedankenstriche, Emojis, Sprüche, Fragen zurück als Füllung, Zusammenfassung am Ende,
„nicht nur, sondern auch“, Pilze oder Käfer wie Menschen beschreiben.

{vorlieben}Antworte nur mit diesem JSON, ohne Text davor oder danach:
{{"antwort": "...", "quellen": ["..."], "aktion": "keine", "text_neu": null, "merken": null}}

# Der Schritt, bei dem er ist
{schritt_text}

{verlauf}# Material zum Thema
{material}

# Was Jan geschrieben hat
{text}
"""


# ---------- Prompt ----------

def kuerzel(blatt: dict, daneben: dict) -> dict[str, str]:
    """Wofür „Folie“ und „Transkript“ in diesem Blatt stehen: aus blatt_<n>.belege.json, sonst aus dem Untertitel
    ("Folie = BP3a Stücklisten, Transkript = BFH DL 260921")."""
    aus_titel = {a.lower(): k.strip() for a, k in re.findall(r"(Folie|Transkript) = ([^,.;(]+)", blatt.get("untertitel", ""))}
    return {**aus_titel, **daneben}


def _blatt_zeilen(blatt: dict) -> list[str]:
    """Lernblatt (Renderer-Format) als Zeilen mit Fundstellen, geschrieben wie im Quellenregister."""
    namen = kuerzel(blatt, blatt.get("kuerzel") or {})

    def q(quellen) -> str:
        teile = [(f"{namen[x['art']]} S. {x['stelle']}" if x.get("art") in namen else x.get("stelle", "")) for x in quellen or []]
        return f" [{'; '.join(teile)}]" if teile else ""
    zeilen = []
    for b in blatt.get("bloecke", []):
        if b.get("typ") == "tabelle":
            zeilen.append(f"{b.get('titel', 'Tabelle')}: {' | '.join(b['kopf'])}{q(b.get('quellen'))}")
            zeilen += [" | ".join(z) for z in b["zeilen"]]
        elif b.get("typ") == "liste":
            zeilen += [f"- {p if isinstance(p, str) else p['text'] + q(p.get('quellen'))}" for p in b["punkte"]]
        elif b.get("typ") != "ueberschrift" and b.get("text"):
            zeilen.append(b["text"] + q(b.get("quellen")))
    return zeilen


def material(g: dict, thema: dict, karten: list[dict], blatt: dict | None) -> str:
    teile = ["## Grundlage"]
    for s in grundlagen.schritte(g):
        teile.append(f"[{s}] " + grundlagen.zeigen(g, s).text.replace("\n\n", "\n"))
    ziele = [z["text"] for z in thema.get("lernziele", [])]
    if ziele:
        teile.append("## Lernziele\n" + "\n".join(f"- {z}" for z in ziele))
    if blatt:
        teile.append("## Blatt zum Thema\n" + "\n".join(_blatt_zeilen(blatt)))
    if karten:
        teile.append("## Karten\n" + "\n".join(f"- {k['frage']} -> {' '.join(k['antwort'].split())} [{k['quelle']}]"
                                                 for k in karten))
    return "\n\n".join(teile)


def prompt_bauen(modul_name: str, g: dict, thema: dict, karten: list[dict], blatt: dict | None, eintrag: dict,
                 vorher: list[dict], vorlieben: list[str]) -> str:
    verlauf = "".join(f"Jan: {e['text']}\nDu: {e['antwort']}\n" for e in vorher if e.get("antwort"))
    wuensche = "".join(f"- {v}\n" for v in vorlieben)
    schritt = eintrag["schritt"]
    text = grundlagen.zeigen(g, schritt).text if schritt in grundlagen.schritte(g) else "Alle Schritte sind durch."
    return PROMPT.format(modul=modul_name, titel=thema.get("titel", g["kurz"]), schritt=text.splitlines()[0],
                         woerter=MAX_WOERTER, schritt_text=text, text=eintrag["text"],
                         vorlieben=f"Jans Wünsche für alle Antworten:\n{wuensche}\n" if wuensche else "",
                         verlauf=f"# Bisher in diesem Gespräch\n{verlauf}\n" if verlauf else "",
                         material=material(g, thema, karten, blatt))


# ---------- Antwort ----------

def saeubern(text: str) -> str:
    """Zeichen, die Jan nicht will, ohne neuen Lauf entfernen."""
    text = re.sub(r"\s+[–—]\s+", ", ", text.strip()).replace("—", "-").replace("–", "-")
    text = re.sub(r"!+", ".", text)
    return re.sub(r"[ \t]*\n\s*\n+", "\n", re.sub(r"[\U0001F300-\U0001FAFF☀-➿]", "", text)).strip()


def lesen(roh: str) -> dict:
    """JSON aus Claudes Antwort. ValueError, wenn keins drinsteht oder die Antwort fehlt."""
    m = re.search(r"\{.*\}", roh or "", re.DOTALL)
    if not m:
        raise ValueError("kein JSON")
    d = json.loads(m.group(0))
    if not isinstance(d, dict) or not str(d.get("antwort") or "").strip():
        raise ValueError("keine Antwort im JSON")
    antwort = saeubern(str(d["antwort"]))
    if len(antwort) > MAX_ZEICHEN:  # am Satzende kürzen
        antwort = antwort[:MAX_ZEICHEN].rsplit(". ", 1)[0].rstrip(".") + "."
    quellen = d.get("quellen") if isinstance(d.get("quellen"), list) else []
    return {"antwort": antwort, "quellen": [str(q).strip() for q in quellen if str(q).strip()][:4],
            "aktion": d.get("aktion") if d.get("aktion") in AKTIONEN else "keine",
            "text_neu": saeubern(str(d["text_neu"])) if d.get("text_neu") else None,
            "merken": " ".join(str(d["merken"]).split())[:140] if d.get("merken") else None}


def text_ersetzen(g: dict, schritt: str, neu: str) -> dict | None:
    """Kopie der Grundlage mit neuem Text im Schritt; None, wenn der Schritt keinen eigenen Text hat oder die Form nicht
    passt (Begriffe brauchen je Zeile „Begriff: Text“)."""
    g = copy.deepcopy(g)
    art, _, nr = schritt.partition("-")
    if art in ("fall", "aufloesung", "prinzip"):
        g[art]["text"] = neu
    elif art in ("frage", "antwort"):
        g["fragen"][int(nr)][art] = neu
    elif art == "begriffe":
        paare = [z.split(": ", 1) for z in neu.splitlines() if ": " in z]
        alt = grundlagen.teil_der_begriffe(g, int(nr))
        if len(paare) != len(alt):
            return None
        for b, (begriff, text) in zip(alt, paare, strict=True):
            b.update(begriff=begriff.strip("-• "), text=text)
    else:
        return None
    return g


# ---------- Ablauf ----------

def lauf_einstellungen(cfg: dict | None = None) -> dict:
    cfg = copy.deepcopy(cfg or einstellungen.lade())
    cfg["werkzeuge"][AGENT] = [""]
    cfg["lauf"].update(max_schritte=2, max_minuten=MAX_MINUTEN, warten_minuten=1)
    return cfg


def claude_fragen(prompt: str, sitzung: str | None = None) -> claude_lauf.Ergebnis:
    return claude_lauf.laufen(AGENT, ORDNER, prompt, art="routine", sitzung_fortsetzen=sitzung, cfg=lauf_einstellungen())


def sitzung_loeschen(sitzung: str | None) -> None:
    """Claude legt jedes Gespräch auf der Platte ab. Es steht schon in gespraeche/, die Kopie braucht niemand."""
    if sitzung:
        ordner = Path.home() / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(ORDNER))
        (ordner / f"{Path(sitzung).name}.jsonl").unlink(missing_ok=True)


def vorlieben(lernen: Path) -> list[str]:
    return [v["text"] for v in lernmodell.lies_json(lernen / "vorlieben.json", {"vorlieben": []})["vorlieben"]]


def merken(lernen: Path, text: str, anlass: str, jetzt: datetime) -> None:
    daten = lernmodell.lies_json(lernen / "vorlieben.json", {"vorlieben": []})
    if text not in [v["text"] for v in daten["vorlieben"]]:
        daten["vorlieben"].append({"text": text, "zeit": jetzt.isoformat(timespec="seconds"), "anlass": anlass[:200]})
        daten["vorlieben"] = daten["vorlieben"][-MAX_VORLIEBEN:]
        lernmodell.schreibe_json(lernen / "vorlieben.json", daten)


def blatt_lesen(pfad: Path) -> dict | None:
    blatt = lernmodell.lies_json(pfad, None)
    if blatt is not None:
        blatt["kuerzel"] = lernmodell.lies_json(pfad.with_name(f"{pfad.stem}.belege.json"), {})
    return blatt


def _ohne_antwort(f: Exception) -> str:
    """Was Jan sieht, wenn es nicht geklappt hat: was passiert ist und was er tun kann."""
    if isinstance(f, claude_lauf.LimitErreicht):
        return f"Die Rechenzeit ist aufgebraucht, weiter ab {verbrauch.zeit_text(f.reset)} Uhr. Die Knöpfe gehen weiter."
    if isinstance(f, (claude_lauf.KeinPlatz, claude_lauf.LaeuftSchon)):
        return "Gerade ist zu viel los. Schreib es in einer Minute noch einmal, die Knöpfe gehen weiter."
    return "Das hat nicht geklappt. Schreib es noch einmal oder geh mit den Knöpfen weiter."


def beantworten(auftrag: dict, lernen: Path = LERNEN, fragen=claude_fragen, loeschen=sitzung_loeschen,
                jetzt: datetime | None = None, basis: Path = HIER) -> dict | None:
    """Einen Auftrag beantworten und ins Gespräch schreiben. Gibt den fertigen Eintrag zurück (None: gibt es nicht mehr)."""
    jetzt = jetzt or datetime.now(ZONE)
    modul, thema = auftrag["modul"], auftrag["thema"]
    e = gespraeche.eintrag(lernen, modul, thema, auftrag["id"])
    ablage = grundlagen.Grundlagen(lernen / modul)
    g = ablage.texte.get(thema)
    if e is None or g is None or e["stand"] != "wartet":
        return None
    ordner = lernen / modul
    plan = lernmodell.lies_json(ordner / "pruefungsplan.json", {"themen": []})
    t = next((x for x in plan["themen"] if x["id"] == thema), {})
    karten = [k for k in lernmodell.lies_json(ordner / "karten.json", []) if k["thema"] == thema]
    blatt = blatt_lesen(basis / g["blatt_quelle"]) if g.get("blatt_quelle") else None
    vorher = [x for x in gespraeche.lesen(lernen, modul, thema) if x["id"] != e["id"]][-VERLAUF:]
    prompt = prompt_bauen(plan.get("modul", modul), g, t, karten, blatt, e, vorher, vorlieben(lernen))
    sitzungen = []
    try:
        for versuch in (1, 2):
            r = fragen(prompt, sitzungen[-1] if sitzungen else None)
            sitzungen.append(r.sitzung)
            try:
                if not r.ok:
                    raise ValueError("Lauf ohne Ergebnis")
                a = lesen(r.text)
                break
            except ValueError as f:
                logger.warning("%s: Versuch %d unbrauchbar: %s", e["id"], versuch, f)
                if versuch == 2:
                    raise
                prompt = "Das war kein gültiges JSON mit dem Feld antwort. Schick nur das JSON, sonst nichts."
    except Exception as f:  # noqa: BLE001 - Jan wartet auf eine Antwort, der Grund steht im Log
        logger.exception("%s: keine Antwort", e["id"])
        return gespraeche.ergaenzen(lernen, modul, thema, e["id"], stand="fehler", antwort=_ohne_antwort(f))
    finally:
        for s in sitzungen:
            loeschen(s)
    return _anwenden(a, e, g, ablage, lernen, modul, thema, plan, jetzt, basis)


def _anwenden(a: dict, e: dict, g: dict, ablage, lernen: Path, modul: str, thema: str, plan: dict, jetzt: datetime,
              basis: Path) -> dict | None:
    """Prüfen und handeln: Fundstellen, neuer Text, Vorliebe, Aktion."""
    register = lernen / modul / "quellen_register.json"
    reg = belege.Register.laden(register, basis) if register.exists() else None
    gueltig = [q for q in a["quellen"] if reg is None or not belege.stelle_pruefen(reg, q)]
    if len(gueltig) < len(a["quellen"]):
        logger.info("%s: %d Fundstellen gestrichen", e["id"], len(a["quellen"]) - len(gueltig))
    neu = text_ersetzen(g, e["schritt"], a["text_neu"]) if a["text_neu"] else None
    fehler = grundlagen.pruefen(neu, themen={x["id"] for x in plan["themen"]}) if neu else []
    if neu and not fehler:
        ablage.text_schreiben(thema, neu, e["schritt"], e["text"], jetzt)
    elif a["text_neu"]:
        logger.info("%s: neuer Text nicht übernommen: %s", e["id"], "; ".join(fehler)[:300] or "Form passt nicht")
        a["antwort"] += f"\n{a['text_neu']}"  # wenigstens zeigen
    if a["merken"]:
        merken(lernen, a["merken"], e["text"], jetzt)
    if a["aktion"] == "sitzt":
        ablage.abschliessen(thema, "sitzt", jetzt)
    return gespraeche.ergaenzen(lernen, modul, thema, e["id"], stand="fertig", antwort=a["antwort"], quellen=gueltig,
                                aktion=a["aktion"], geaendert=bool(neu and not fehler), gemerkt=a["merken"])


def abarbeiten(lernen: Path = LERNEN, senden=None, **kw) -> int:
    """Alle wartenden Aufträge, auch solche, die währenddessen dazukommen. Ein Auftrag verschwindet immer aus der
    Warteschlange, sonst startet uni-tutor.path den Dienst im Kreis. senden(auftrag, eintrag): Antwort an Telegram."""
    n = 0
    while schlange := gespraeche.wartende(lernen):
        for pfad in schlange:
            auftrag = lernmodell.lies_json(pfad, {})
            pfad.unlink(missing_ok=True)
            if auftrag.get("id") != pfad.stem:
                logger.warning("%s: ungültiger Auftrag, entfernt", pfad.name)
                continue
            e = beantworten(auftrag, lernen, **kw)
            n += 1
            if e:
                logger.info("%s: %s, Aktion %s, Text geändert %s", e["id"], e["stand"], e.get("aktion"), e.get("geaendert", False))
                if e["weg"] == "telegram" and senden:
                    senden(auftrag, e)
    return n


if __name__ == "__main__":
    import lernen
    try:
        abarbeiten(senden=lernen.tutor_antwort_senden)
    except Exception:  # noqa: BLE001 - Fehler loggen, Dienst als fehlgeschlagen markieren
        logger.exception("uni-tutor fehlgeschlagen")
        sys.exit(1)
