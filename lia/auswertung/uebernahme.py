"""Lias Bestand in die Web-App übernehmen (Jan 14.12.2026, Lias Okay über Jan, einwilligung.md).

Zweck: sehen, ob Lias Aufbau Fach → Klasse/Kurs → Reihe → Stunde ihren echten Bestand abbilden kann.
- Chats aus claude.ai (data/lia, data/luecken, data/dezember; jüngste Fassung je Chat) werden Gespräche in lia/chat
  an dem Ort aus data/uebernahme/zuordnung.json (nicht im Repo: uuid -> {"ort", "notiz"} oder {"weg": Grund}).
  Hauptpfad des Chats, Lias Text mit eingefügten Anhängen, Claudes Text ohne Denken und Werkzeugaufrufe. Dateien
  stehen im Export nur mit Namen: sie werden im Text genannt, nicht übernommen. Kennzeichen "herkunft": "claude.ai"
  (keine 30-Tage-Frist, lia/chat/gespraechablage.alt). Ohne claude-Sitzung: schreibt Lia weiter, bekommt Claude den
  Verlauf als Text (gespraechlauf, wie bei verlorener Sitzung).
- Dokumente aus lia/unterricht/data/wissen/eingang und lia/theater/data kommen nach ORDNER in die Ablage am Ort
  (lia/instanz/ablage/<ort-id>/, wie das Hochladen der Web-App: shared/webapp/ablage.py).
Was nicht passt (kein Ort, Endung, Größe, über der Grenze je Ort), steht im Bericht data/uebernahme/bericht.md.
Wiederholbar: Gesprächs-ids kommen aus der uuid, vorhandene Gespräche und Dateien bleiben unangetastet.

Aufruf aus lia/auswertung:  .venv/bin/python uebernahme.py plan|ausfuehren
"""

import hashlib
import importlib.util
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import anonym
import verlauf

HIER = Path(__file__).resolve().parent
LIA = HIER.parent
DATEN = HIER / "data"
ZIEL = DATEN / "uebernahme"
QUELLEN = ["lia/chats.json", "luecken/chats.json", "dezember/chats.json"]  # spätere Fassung gewinnt
HERKUNFT = "claude.ai"  # wie lia/chat/gespraechablage.HERKUNFT_CLAUDE_AI (Test gleicht ab)
MAX_TEXT = 60_000  # wie lia/chat/schnittstelle.nachricht
MAX_ANHANG = 20_000
NICHT_UNTERSTUETZT = re.compile(r"```\n?This block is not supported on your current device yet\.?\n?```\n*")
DATEI_WERKZEUGE = {"SendUserFile": "files", "present_files": "filepaths"}

E = "unterricht/data/wissen/eingang"
K11 = "theater/data/entpackt/klasse/k11"
# Ordner (relativ zu lia/) -> Ort-id. Längster passender Ordner gewinnt; "=" am Ende: nur Dateien direkt darin.
ORDNER = {
    f"{E}/Ethik/7. Klasse/Reihe Lügen": "ethik-7-luege-und-wahrheit",
    f"{E}/Ethik/7. Klasse/Reihe Gerechtigkeit ": "ethik-7-gerechtes-verteilen",
    f"{E}/Ethik/7. Klasse/Reihe Glück ": "ethik-7-glueckliches-leben",
    f"{E}/Ethik/7. Klasse/Reihe Tierethik": "ethik-7-tiere-toeten",
    f"{E}/Ethik/7. Klasse/Reihe Freundschaft + Operatoren": "ethik-7-freundschaft",
    f"{E}/Ethik/Operatorentraining im Jahrgang 7 (1)": "ethik-7-2025-26",
    f"{E}/Ethik/8. Klasse/Helfen_Fremde_ Familie": "ethik-8-helfen",
    f"{E}/Ethik/8. Klasse/Reihe Strafe": "ethik-8-straftheorien",
    f"{E}/Quellen/Strafe": "ethik-8-straftheorien",
    f"{E}/Ethik=": "ethik",
    f"{E}/Vorgaben": "ethik",
    f"{K11}=": "darstellendes-spiel-kurs-11-2025-26",
    f"{K11}/Halbjahres-und Stoffplanung": "darstellendes-spiel-kurs-11-2025-26",
    f"{K11}/Schauspielgrundlagen ABs": "darstellendes-spiel-kurs-11-2025-26-schauspielgrundlagen",
    f"{K11}/Kompositionsmethoden ABs": "darstellendes-spiel-kurs-11-2025-26-kompositionsmethoden",
    f"{K11}/Gegenstand und Material ABs": "darstellendes-spiel-kurs-11-2025-26-gegenstand-und-material",
    f"{K11}/Grundlagen Ko╠êrper ABs": "darstellendes-spiel-kurs-11-2025-26-grundlagen-koerper",
    f"{K11}/Grundlagen Stimme ABs": "darstellendes-spiel-kurs-11-2025-26-grundlagen-stimme",
    f"{K11}/Proben + Feedbackphase": "darstellendes-spiel-kurs-11-2025-26-proben-und-feedback",
    "theater/data/eingang=": "darstellendes-spiel-kurs-12-der-nackte-wahnsinn",
    "theater/data/vorgaben": "darstellendes-spiel-kurs-12-der-nackte-wahnsinn",
}
# Durchsucht werden nur diese Wurzeln; was darin keinem ORDNER passt, hat keinen Ort.
WURZELN = [E, "theater/data/entpackt/klasse", "theater/data/eingang=", "theater/data/vorgaben"]
NIE = re.compile(r"\.zip$|/\.", re.I)  # Lias Original-Zip (mit Noten) und Verstecktes nie


# --- Chats ------------------------------------------------------------------------------------------------------

def _kurz_id(text: str) -> str:
    return hashlib.sha1(text.encode()).hexdigest()[:12]


def gespraech_id(uuid: str) -> str:
    return _kurz_id("claude.ai:" + uuid)


def _zeit(z: str | None) -> str:
    try:
        return datetime.fromisoformat((z or "").replace("Z", "+00:00")).astimezone().isoformat(timespec="seconds")
    except ValueError:
        return ""


def _kappen(text: str, grenze: int) -> str:
    return text if len(text) <= grenze else text[:grenze].rstrip() + "\n\n[… gekürzt]"


def lia_dateien(roh: dict) -> list[str]:
    """Namen der Dateien, die Lia in claude.ai angehängt hat (im Export nur der Name)."""
    return [f.get("file_name") for f in roh.get("files") or [] if f.get("file_name")]


def claude_dateien(roh: dict) -> list[str]:
    """Namen der Dateien, die Claude in claude.ai erstellt und Lia geschickt hat (SendUserFile, present_files)."""
    dateien = []
    for b in roh.get("content") or []:
        feld = DATEI_WERKZEUGE.get(b.get("name")) if b.get("type") == "tool_use" else None
        werte = (b.get("input") or {}).get(feld) if feld else None
        for w in (werte if isinstance(werte, list) else [werte] if werte else []):
            name = str(w).rsplit("/", 1)[-1]
            if name and name not in dateien:
                dateien.append(name)
    return dateien


def lia_text(roh: dict) -> str:
    """Lias Nachricht: Text, eingefügte Anhänge (Text aus claude.ai), Dateinamen als Hinweis."""
    teile = [anonym.nachricht_text(roh).strip()]
    for a in roh.get("attachments") or []:
        inhalt = (a.get("extracted_content") or "").strip()
        if inhalt:
            teile.append(f"[Anhang „{a.get('file_name') or 'Text'}“]\n{_kappen(inhalt, MAX_ANHANG)}")
    namen = lia_dateien(roh)
    if namen:
        teile.append("[In claude.ai angehängt, hier nicht vorhanden: " + ", ".join(namen) + "]")
    return _kappen("\n\n".join(t for t in teile if t), MAX_TEXT)


def claude_text(roh: dict) -> str:
    """Claudes Antwort: nur Text-Blöcke (kein Denken, keine Werkzeuge), erzeugte Dateien als Hinweis."""
    bloecke = roh.get("content") or []
    texte = [b.get("text") or "" for b in bloecke if b.get("type") == "text"]
    dateien = claude_dateien(roh)
    text = "\n\n".join(t.strip() for t in texte if t.strip()) or (roh.get("text") or "")
    text = NICHT_UNTERSTUETZT.sub("", text).strip()
    if dateien:
        text += ("\n\n" if text else "") + "[In claude.ai erstellt, hier nicht vorhanden: " + ", ".join(dateien) + "]"
    return _kappen(text, MAX_TEXT)


def gespraech_bauen(chat: dict, ort: dict | None, fehlt: list | None = None) -> dict:
    """Chat aus dem Export (Rohformat) -> Gespräch im Format von lia/chat (STATUS.md, Abschnitt Gespräche).
    fehlt (Liste): bekommt je in claude.ai angehängter oder erstellter Datei (Eintrag, "lia"|"claude", Name); der
    Eintrag ist das dict im Gespräch (für nachreichen.py)."""
    roh = {m.get("uuid"): m for m in chat.get("chat_messages") or []}
    pfad, _ = verlauf.hauptpfad(anonym.aufbereiten([chat])[0]["nachrichten"])
    eintraege = []
    for n in pfad:
        m, zeit = roh[n["uuid"]], _zeit(n.get("zeit"))
        if n["absender"] == "lia":
            eintraege.append({"id": _kurz_id(n["uuid"]), "rolle": "lia", "zeit": zeit, "text": lia_text(m) or "[ohne Text]",
                              "fotos": [], "dateien": [], "gruendlich": False, "netz": False, "stand": "fertig",
                              "fehler": None})
            if fehlt is not None:
                fehlt += [(eintraege[-1], "lia", name) for name in lia_dateien(m)]
            continue
        text = claude_text(m)
        if not text:
            continue
        letzter = eintraege[-1] if eintraege else None
        if letzter and letzter["rolle"] == "claude":  # zwei Antworten hintereinander: zusammen
            letzter["text"] = _kappen(letzter["text"] + "\n\n" + text, MAX_TEXT)
            if fehlt is not None:
                fehlt += [(letzter, "claude", name) for name in claude_dateien(m)]
            continue
        if letzter is None:  # Antwort ohne Frage davor
            eintraege.append({"id": _kurz_id(n["uuid"] + ":lia"), "rolle": "lia", "zeit": zeit, "text": "[ohne Text]",
                              "fotos": [], "dateien": [], "gruendlich": False, "netz": False, "stand": "fertig",
                              "fehler": None})
        eintraege.append({"id": eintraege[-1]["id"], "rolle": "claude", "zeit": zeit, "text": text,
                          "gruendlich": False, "netz": False, "fassungen": []})
        if fehlt is not None:
            fehlt += [(eintraege[-1], "claude", name) for name in claude_dateien(m)]
    name = " ".join((chat.get("name") or "Gespräch aus claude.ai").split())[:80]
    zuletzt = next((e["zeit"] for e in reversed(eintraege) if e["zeit"]), "") or _zeit(chat.get("updated_at"))
    return {"id": gespraech_id(chat["uuid"]), "name": name, "name_vorschlag": False, "ort": ort,
            "angelegt": _zeit(chat.get("created_at")) or zuletzt, "zuletzt": zuletzt, "sitzung": None,
            "kontext": {"ort": "", "ablage": []}, "gesehen": sum(e["rolle"] == "claude" for e in eintraege),
            "eintraege": eintraege, "herkunft": HERKUNFT, "quelle": chat["uuid"]}


def runden(g: dict) -> int:
    return sum(e["rolle"] == "lia" for e in g["eintraege"])


def teilen(g: dict, teile: list[dict]) -> tuple[list[dict], list[tuple[str, str]]]:
    """Ein langes Gespräch nach Lias Runden in Teile zerlegen (Jan 15.12.2026: Gespräche an die Stunden).
    teile: [{"ab": Runde (1-basiert, die erste 1, aufsteigend), "ort", "name"} oder {"ab", "weg": Grund}].
    Gibt (Teil-Gespräche, [(Name, Grund)] der weggelassenen Teile). ids aus der uuid und der Runde, also stabil."""
    abs_ = [t.get("ab") for t in teile]
    if not teile or abs_[0] != 1 or any(not isinstance(a, int) or isinstance(a, bool) for a in abs_) \
            or abs_ != sorted(set(abs_)) or abs_[-1] > runden(g):
        raise ValueError(f"{g['name']}: Teile brauchen ab = 1, aufsteigend, höchstens {runden(g)}")
    stuecke, r = [[] for _ in teile], 0
    for e in g["eintraege"]:
        if e["rolle"] == "lia":
            r += 1
        stuecke[sum(a <= r for a in abs_) - 1].append(e)
    neue, weg = [], []
    for nr, (t, eintraege) in enumerate(zip(teile, stuecke, strict=True), 1):
        name = " ".join(str(t.get("name") or f"{g['name']} (Teil {nr})").split())[:80]
        if "weg" in t:
            weg.append((name, t["weg"]))
            continue
        zeiten = [e["zeit"] for e in eintraege if e["zeit"]]
        neue.append({**g, "id": gespraech_id(f"{g['quelle']}#{t['ab']}"), "name": name, "ort": t.get("ort"),
                     "angelegt": zeiten[0] if zeiten else g["angelegt"], "zuletzt": zeiten[-1] if zeiten else g["zuletzt"],
                     "gesehen": sum(e["rolle"] == "claude" for e in eintraege), "eintraege": eintraege,
                     "teil": {"nr": nr, "von": len(teile), "ab_runde": t["ab"], "ganz": g["id"]}})
    return neue, weg


def unberuehrt(alt: dict, eintraege: int) -> bool:
    """Gespräch noch so, wie die Übernahme es geschrieben hat (Lia hat nicht weitergeschrieben)."""
    return alt.get("sitzung") is None and len(alt.get("eintraege") or []) == eintraege


def abgleich(alt: dict | None, neu: dict) -> str:
    """Was mit einem schon übernommenen Gespräch geschieht: "neu" (anlegen), "gleich", "umhaengen" (Ort nach der
    Zuordnung) oder "bleibt" (Lia hat es selbst umgehängt: ihr Ort gilt). Den Ort der Übernahme merkt sich das
    Gespräch in ort_uebernahme; ältere Gespräche ohne das Feld gelten als von der Übernahme gesetzt."""
    if alt is None:
        return "neu"
    if alt.get("ort") == neu["ort"]:
        return "gleich"
    return "umhaengen" if alt.get("ort") == alt.get("ort_uebernahme", alt.get("ort")) else "bleibt"


def chats_laden(daten: Path = DATEN) -> dict[str, dict]:
    chats = {}
    for q in QUELLEN:
        p = daten / q
        if p.exists():
            chats.update({c["uuid"]: c for c in json.loads(p.read_text(encoding="utf-8"))})
    return chats


# --- Dokumente --------------------------------------------------------------------------------------------------

def ort_fuer(rel: str) -> str | None:
    """Ort-id für eine Datei (Pfad relativ zu lia/) nach ORDNER oder None."""
    def nfc(s):
        return unicodedata.normalize("NFC", s)  # Lias Ordner kommen vom Mac (zerlegte Umlaute)
    ordner, treffer = nfc(rel.rsplit("/", 1)[0]), None
    for schluessel, ort in ORDNER.items():
        direkt = schluessel.endswith("=")
        o = nfc(schluessel.rstrip("="))
        if (ordner == o or (not direkt and ordner.startswith(o + "/"))) and (treffer is None or len(o) > treffer[0]):
            treffer = (len(o), ort)
    return treffer[1] if treffer else None


def dateien_finden(lia: Path = LIA) -> list[str]:
    aus = set()
    for w in WURZELN:
        direkt = w.endswith("=")
        basis = lia / w.rstrip("=")
        if basis.is_dir():
            aus |= {str(p.relative_to(lia)) for p in (basis.glob("*") if direkt else basis.rglob("*")) if p.is_file()}
    return sorted(a for a in aus if not NIE.search("/" + a))


def dateien_planen(rels: list[str], groesse, ablage_mod, vorhanden=lambda ort: set()) -> list[dict]:
    """Je Datei {"quelle", "ort", "name", "grund"}; grund "" = wird abgelegt. groesse(rel) -> Bytes."""
    plan, belegt = [], defaultdict(set)
    for rel in rels:
        ort = ort_fuer(rel)
        name = ablage_mod.name_bereinigen(rel.rsplit("/", 1)[-1])
        e = {"quelle": rel, "ort": ort, "name": name, "grund": ""}
        if ort is None:
            e["grund"] = "kein Ort"
        elif Path(name).suffix.lower() not in ablage_mod.ENDUNGEN:
            e["grund"] = "Endung " + (Path(name).suffix.lower() or "ohne")
        elif groesse(rel) > ablage_mod.MAX_BYTES:
            e["grund"] = "größer als 20 MB"
        elif name in belegt[ort] or name in vorhanden(ort):
            e["grund"] = "gleicher Name schon am Ort"
        if not e["grund"]:
            belegt[ort].add(name)
        plan.append(e)
    return plan


# --- Bericht ----------------------------------------------------------------------------------------------------

def bericht(gespraeche: list[dict], weg: list[tuple[str, str]], ohne: list[tuple[dict, str]], plan: list[dict],
            orte: dict[str, str], grenze: int) -> str:
    z = ["# Übernahme von Lias Bestand in die Web-App", "", f"Stand {datetime.now():%d.%m.%Y %H:%M}", ""]
    je_ort = Counter(g["ort"]["id"] if g["ort"] else "" for g in gespraeche)
    z += ["## Gespräche", f"{len(gespraeche)} übernommen, davon {je_ort['']} ohne Ort; {len(weg)} nicht übernommen.", "",
          "| Ort | Gespräche | Runden |", "|---|---|---|"]
    for ort, n in sorted(je_ort.items(), key=lambda x: orte.get(x[0], x[0])):
        r = sum(runden(g) for g in gespraeche if (g["ort"]["id"] if g["ort"] else "") == ort)
        z.append(f"| {orte.get(ort, ort) or '(ohne Ort)'} | {n} | {r} |")
    z += ["", "Ohne passenden Ort oder unsicher:"]
    z += [f"- {g['name']} ({orte.get(g['ort']['id'], '') if g['ort'] else 'ohne Ort'}): {notiz}" for g, notiz in ohne]
    z += ["", "Nicht übernommen:"] + [f"- {t}: {grund}" for t, grund in weg]
    geteilt = [g for g in gespraeche if g.get("teil")]
    if geteilt:
        z += ["", "In Teile zerlegt (an die Stunden):"]
        z += [f"- {g['name']} (Runden ab {g['teil']['ab_runde']}, {runden(g)} Runden): "
              f"{orte.get(g['ort']['id'], g['ort']['id']) if g['ort'] else 'ohne Ort'}" for g in geteilt]
    lang = [g for g in gespraeche if runden(g) > 100]
    z += ["", "Sehr lange Gespräche (über 100 Runden, beim Weiterschreiben kennt Claude nur das Ende als Text):"]
    z += [f"- {g['name']}: {runden(g)} Runden" for g in lang]
    ab = [p for p in plan if not p["grund"]]
    je = Counter(p["ort"] for p in ab)
    z += ["", "## Dokumente", f"{len(ab)} abgelegt, {len(plan) - len(ab)} nicht.", "",
          "| Ort | Dateien | über der Grenze von " + str(grenze) + " |", "|---|---|---|"]
    for ort, n in sorted(je.items(), key=lambda x: orte.get(x[0], x[0])):
        z.append(f"| {orte.get(ort, ort)} | {n} | {'ja' if n > grenze else ''} |")
    nicht = defaultdict(list)
    for p in plan:
        if p["grund"]:
            nicht[p["grund"]].append(p["quelle"])
    for grund, liste in sorted(nicht.items()):
        z += ["", f"Nicht abgelegt ({grund}, {len(liste)}):"] + [f"- {q}" for q in liste]
    return "\n".join(z) + "\n"


# --- Ablauf -----------------------------------------------------------------------------------------------------

def webapp_ablage():
    """shared/webapp/ablage.py unter eigenem Namen (lia/auswertung hat ein eigenes ablage.py)."""
    if "webapp_ablage" not in sys.modules:
        spec = importlib.util.spec_from_file_location("webapp_ablage", LIA.parent / "shared" / "webapp" / "ablage.py")
        modul = importlib.util.module_from_spec(spec)
        sys.modules["webapp_ablage"] = modul
        spec.loader.exec_module(modul)
    return sys.modules["webapp_ablage"]


def _module():
    sys.path.insert(0, str(LIA / "chat"))
    import gespraechablage as ga  # lia/chat
    return ga, webapp_ablage()


def _ortnamen(instanz: Path) -> dict[str, str]:
    from agentkit import struktur
    s = struktur.laden(instanz)
    namen = {f["id"]: f["name"] for f in s.faecher}
    for k in s.klassen:
        namen[k["id"]] = f"{k['fach']} {k['name']} ({k['schuljahr']})"
    for r in s.reihen:
        namen[r["id"]] = f"{namen.get(r['klasse_id'], r['klasse'])} › {r['titel']}"
        for st in r["stunden"]:
            namen[st["id"]] = f"{namen[r['id']]} › Stunde {st['nr']}: {st['thema'][:50]}"
    return namen


def main(befehl: str) -> int:
    ga, ablage = _module()
    instanz = LIA / "instanz"
    chat_daten = LIA / "chat" / "data"
    orte = _ortnamen(instanz)
    zuordnung = json.loads((ZIEL / "zuordnung.json").read_text(encoding="utf-8"))
    chats = chats_laden()
    fehlt = set(chats) - set(zuordnung)
    if fehlt:
        print(f"Ohne Zuordnung: {len(fehlt)} Chats, erst zuordnung.json ergänzen", file=sys.stderr)
        return 1
    gespraeche, weg, ohne, ganze = [], [], [], {}
    for uuid, c in sorted(chats.items(), key=lambda x: x[1].get("created_at") or ""):
        z = zuordnung[uuid]
        if "weg" in z:
            weg.append((c.get("name") or "(ohne Titel)", z["weg"]))
            continue
        teile = z.get("teile") or [{"ab": 1, "ort": z.get("ort")}]
        for t in teile:
            if t.get("ort") and t["ort"]["id"] not in orte:
                print(f"Unbekannter Ort {t['ort']['id']}", file=sys.stderr)
                return 1
            if "ort" in t:
                t["ort"] = ga.ort_pruefen(t["ort"])
        g = gespraech_bauen(c, teile[0].get("ort"))
        if "teile" in z:
            ganze[g["id"]] = len(g["eintraege"])
            stuecke, w = teilen(g, teile)
            weg += [(n, grund) for n, grund in w]
        else:
            stuecke = [g]
        gespraeche += stuecke
        notiz = z.get("notiz") or ""
        if notiz and (any(not s["ort"] for s in stuecke)
                      or any(k in notiz for k in ("unsicher", "keine Reihe", "kein Ort", "unklar"))):
            ohne += [(s, notiz) for s in stuecke]
    plan = dateien_planen(dateien_finden(), lambda rel: (LIA / rel).stat().st_size, ablage,
                          lambda ort: {d["name"] for d in ablage.liste(instanz, ort)})
    if befehl == "ausfuehren":
        zaehler = Counter()
        with ga.sperre(chat_daten):
            for gid, eintraege in ganze.items():  # das ungeteilte Gespräch weicht seinen Teilen
                alt = ga.lesen(gid, chat_daten)
                if alt is None:
                    continue
                if unberuehrt(alt, eintraege):
                    ga.loeschen(gid, chat_daten)
                    zaehler["ganz gelöscht"] += 1
                else:
                    print(f"Nicht geteilt, Lia hat weitergeschrieben: {alt['name']}", file=sys.stderr)
            for g in gespraeche:
                alt = ga.lesen(g["id"], chat_daten)
                was = abgleich(alt, g)
                if g.get("teil") and was == "neu" and ga.lesen(g["teil"]["ganz"], chat_daten) is not None:
                    continue  # Ganzes blieb stehen (siehe oben)
                if was == "neu":
                    ga.schreiben({**g, "ort_uebernahme": g["ort"]}, chat_daten)
                elif was == "umhaengen":
                    ga.schreiben({**alt, "ort": g["ort"], "ort_uebernahme": g["ort"]}, chat_daten)
                zaehler[was] += 1
        for p in plan:
            if not p["grund"]:
                with (LIA / p["quelle"]).open("rb") as f:
                    ablage.ablegen(instanz, p["ort"], p["name"], f)
        print(f"Gespräche: {dict(zaehler)}; {sum(not p['grund'] for p in plan)} Dateien abgelegt")
    text = bericht(gespraeche, weg, ohne, plan, orte, ablage.MAX_JE_ORT)
    ZIEL.mkdir(mode=0o700, exist_ok=True)
    (ZIEL / "bericht.md").write_text(text, encoding="utf-8")
    (ZIEL / "bericht.md").chmod(0o600)
    print(text)
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ("plan", "ausfuehren"):
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1]))
