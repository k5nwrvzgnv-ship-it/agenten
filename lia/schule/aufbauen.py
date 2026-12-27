"""Baut Lias Schulordner für Claude Code zusammen (Stand und Zweck: STATUS.md).

  python3 aufbauen.py <ziel>              ganzer Ordner, nur wenn es ihn noch nicht gibt
  python3 aufbauen.py <ziel> --werkzeug   nur CLAUDE.md, Skills, Einstellungen und werkzeug/ erneuern
                                          (Lias Dateien, Regeln, Stand und Gespräche bleiben unberührt)

Quellen bleiben, wo sie sind, hier wird nur gelesen und kopiert:
- Struktur, Lerngruppen: lia/instanz (agentkit.struktur)      -> Reihen.md, Stand.md, Lerngruppe.md
- Dateien: lia/instanz/ablage, Lias Material in unterricht und theater, fertige Ergebnisse der Agenten
- Gespräche aus claude.ai: lia/chat/data/gespraeche           -> <Reihe>/Gespräche/*.md
- Regeln und Leitfaden: instanz/regeln.md, "Gelernte Regeln" der Agenten, unterricht/leitfaden.md
- Werkzeug: shared/renderer, schnell/worddatei.py, agentkit/textfassung.py, unverändert kopiert

Die Pakete (.venv) kommen erst am Ziel dazu (einrichten.sh), weil eine .venv nicht umziehen kann.
"""

import argparse
import hashlib
import json
import re
import shutil
import sys
import unicodedata
from datetime import date
from pathlib import Path

HIER = Path(__file__).resolve().parent
LIA = HIER.parent
SHARED = LIA.parent / "shared"
sys.path.insert(0, str(SHARED))

OHNE_ORT = "Referendariat"
FORMAT_ABSCHNITTE = ("Allgemein", "Arbeitsblatt", "Folien", "Arbeitsmappe")
REGEL_QUELLEN = ("unterricht", "theater")  # die übrigen Agenten haben keine gelernten Regeln
STUECK = "darstellendes-spiel-kurs-12-der-nackte-wahnsinn"
STATUS_REIHE = "darstellendes-spiel-kurs-11-spiel-mit-status"
# Alte Aufträge ohne Ort, die nicht zu Theater -> Stück bzw. Ethik -> Strafe passen (nach Titel, 24.12.2026)
ERGEBNIS_ORT = {
    "20261030-140944-unterricht-93e29e": STUECK,
    "20261030-150050-unterricht-03b145": STUECK,
    "20261030-123903-unterricht-ef0a90": "ethik-8",
    "20261114-025421-recherche-81eeac": STATUS_REIHE,
    "20261114-115559-recherche-049baa": STATUS_REIHE,
    "20261114-115653-recherche-5bdc95": STATUS_REIHE,
}
MUELL = re.compile(r"^(\.|~\$)|\.(iwa|plist|docx\.txt|pdf\.txt|pptx\.txt)$|^(DocumentIdentifier|preview.*\.jpg)$")
_UNERLAUBT = re.compile(r"[\x00-\x1f\x7f/\\:*?\"<>|]")


# --- Namen -------------------------------------------------------------------------------------------------------

def name_heilen(name: str) -> str:
    """Umlaute aus Macs ZIP-Dateien („Erkla╠êrung“ -> „Erklärung“), sonst nur Unicode NFC."""
    if "╠" in name or "├" in name:
        try:
            name = name.encode("cp437").decode("utf-8")
        except UnicodeError:
            pass  # nicht das bekannte Muster: Name bleibt, wie er ist
    return unicodedata.normalize("NFC", name)


def ordner_name(text: str) -> str:
    return " ".join(_UNERLAUBT.sub(" ", unicodedata.normalize("NFC", text)).split()).strip(". ") or "Ohne Namen"


def frei(ziel: Path) -> Path:
    nr, neu = 2, ziel
    while neu.exists():
        neu = ziel.with_name(f"{ziel.stem} ({nr}){ziel.suffix}")
        nr += 1
    return neu


# --- Struktur ----------------------------------------------------------------------------------------------------

def klassen_ordner(klasse: dict) -> str:
    name = klasse["name"]
    name = f"Klasse {name}" if re.fullmatch(r"\d+", name) else name
    if klasse["im_archiv"] and klasse.get("schuljahr"):
        name += " (" + klasse["schuljahr"].replace("/", "-") + ")"
    return f"{ordner_name(klasse['fach'])}/{ordner_name(name)}"


def reihen_ordner(s, reihe: dict) -> str:
    return f"{klassen_ordner(s.objekt(reihe['klasse_id']))}/{ordner_name(reihe['titel'] or reihe['id'])}"


def ort_ordner(s, ort_id: str | None) -> str:
    """Ordner zu einer id aus der Struktur. Stunden liegen bei ihrer Reihe, Unbekanntes unter OHNE_ORT."""
    ort = s.objekt(ort_id) if ort_id else None
    if ort is None:
        return OHNE_ORT
    if ort["ebene"] == "stunde":
        ort = s.reihe(ort["reihe_id"])
    if ort["ebene"] == "reihe":
        return reihen_ordner(s, ort)
    return klassen_ordner(ort) if ort["ebene"] == "klasse" else ordner_name(ort["name"])


def stand_text(reihe: dict, gespraeche: dict[str, list[str]]) -> str:
    """Stand.md einer Reihe. gespraeche: Stunden-id -> Dateinamen in Gespräche/."""
    z = [f"# {reihe['titel'] or reihe['id']}", "", f"Stand: {reihe['stand']}"
         + (" (verworfen oder zurückgestellt)" if reihe.get("archiviert") else "")]
    z.append(f"Reihenfrage: {reihe.get('reihenfrage') or 'noch offen'}")
    for feld, titel in (("behandelt", "Schon behandelt"), ("merksaetze", "Merksätze"),
                        ("bisherige_reihen", "Frühere Reihen der Klasse")):
        if reihe.get(feld):
            z += ["", f"## {titel}"] + [f"- {x}" for x in reihe[feld]]
    if reihe["stunden"]:
        z += ["", "## Stunden"]
        for st in reihe["stunden"]:
            zusatz = "".join(f" [{x}]" for x in (st.get("marke"), st.get("datum")) if x)
            z.append(f"{st['nr']}. {st.get('thema') or 'Thema offen'}{zusatz}")
            z += [f"   - Gespräch: [{g[:-3]}](<Gespräche/{g}>)" for g in sorted(gespraeche.get(st["id"], []))]
    if reihe.get("notizen"):
        z += ["", "## Planung und Entscheidungen", reihe["notizen"].strip()]
    return "\n".join(z) + "\n"


def uebersicht_text(s, klassen: list[dict]) -> str:
    z = ["# Übersicht", "", "Laufende Reihen zuerst. Einzelheiten stehen in `Stand.md` der Reihe."]
    for k in sorted(klassen, key=lambda k: (k["im_archiv"], k["fach"], k["name"])):
        z += ["", f"## {k['fach']}, {klassen_ordner(k).split('/')[1]}" + (" – abgeschlossen" if k["im_archiv"] else "")]
        reihen = [s.reihe(r) for r in k["reihen"]]
        for r in sorted(reihen, key=lambda r: (bool(r.get("archiviert")), r["stand"] != "laufend")):
            stand = "verworfen" if r.get("archiviert") else r["stand"]
            frage = f": {r['reihenfrage']}" if r.get("reihenfrage") else ""
            z.append(f"- [{r['titel'] or r['id']}](<{reihen_ordner(s, r)}/Stand.md>) ({stand}){frage}")
    z += ["", f"## {OHNE_ORT}", "Bewerbung, Seminar, Unterrichtsbesuche, Verwaltung."]
    return "\n".join(z) + "\n"


# --- Regeln ------------------------------------------------------------------------------------------------------

def regel_zeilen(text: str) -> list[str]:
    """Regeln unter „## Regeln“ bzw. „## Gelernte Regeln“, Folgezeilen angehängt, ohne Anlass und Feedback-Kennung."""
    teil = re.split(r"^## (?:Gelernte )?Regeln\s*$", text, flags=re.M)[-1]
    teil = re.split(r"^## ", teil, flags=re.M)[0]
    regeln = []
    for zeile in teil.splitlines():
        if zeile.startswith("- "):
            regeln.append(zeile[2:].strip())
        elif zeile.startswith("  ") and zeile.strip() and regeln:
            regeln[-1] += " " + zeile.strip()
    aus = [re.split(r"\s*\((?:Anlass:|Feedback \d)", r)[0].strip() for r in regeln]
    return [r for r in aus if r and r != "(noch keine)"]


def regeln_text(allgemein: list[str], material: list[str], theater: list[str]) -> str:
    z = ["# Regeln", "", "Aus Lias Korrekturen gelernt. Bei Widerspruch gilt, was Lia gerade sagt, dann die neuere Regel."]
    for titel, regeln in (("Immer", allgemein), ("Ethik und Material für die Klasse", material), ("Theater", theater)):
        if regeln:
            z += ["", f"## {titel}"] + [f"- {r}" for r in regeln]
    return "\n".join(z) + "\n"


def format_teile(text: str) -> str:
    """Einleitung und die Abschnitte für Lias Arten aus shared/renderer/FORMAT.md."""
    teile = re.split(r"^(?=## )", text, flags=re.M)
    aus = [teile[0]]
    for name in FORMAT_ABSCHNITTE:
        treffer = [t for t in teile[1:] if t.startswith(f"## {name}")]
        if not treffer:
            raise ValueError(f"FORMAT.md: Abschnitt '## {name}' fehlt")
        aus += treffer
    return "".join(aus).strip() + "\n"


# --- Gespräche ---------------------------------------------------------------------------------------------------

def gespraech_text(g: dict) -> str:
    z = [f"# {g['name']}", "", f"Früheres Gespräch, {g['angelegt'][:10]} bis {g['zuletzt'][:10]}. Dateien von damals sind "
         "nur genannt, nicht enthalten."]
    for e in g["eintraege"]:
        z += ["", f"## {'Lia' if e['rolle'] == 'lia' else 'Claude'}", "", (e.get("text") or "").strip()]
    return "\n".join(z) + "\n"


def gespraech_datei(g: dict) -> str:
    return f"{g['angelegt'][:10]} {ordner_name(g['name'])[:90].strip()}.md"


# --- Aufbau ------------------------------------------------------------------------------------------------------

def werkzeug_kopieren(ziel: Path) -> None:
    w = ziel / "werkzeug"
    w.mkdir(parents=True, exist_ok=True)
    for name in ("schule", "schule.py"):
        shutil.copy2(HIER / "werkzeug" / name, w / name)
    shutil.copyfile(HIER / "requirements.txt", w / "requirements.txt")
    shutil.copyfile(LIA / "unterricht" / "profil.toml", w / "profil.toml")
    for name in ("worddatei.py", "logik.py", "schnittstelle.py"):
        shutil.copyfile(LIA / "schnell" / name, w / name)
    shutil.copyfile(SHARED / "agentkit" / "textfassung.py", w / "textfassung.py")
    shutil.rmtree(w / "renderer", ignore_errors=True)
    shutil.copytree(SHARED / "renderer", w / "renderer", ignore=shutil.ignore_patterns(
        ".venv", "data", "tests", "beispiele", "__pycache__", "*.md", "requirements.txt"))

    vorlage = HIER / "vorlage"
    shutil.copyfile(vorlage / "CLAUDE.md", ziel / "CLAUDE.md")
    material, word = ziel / ".claude" / "skills" / "material", ziel / ".claude" / "skills" / "word-aendern"
    material.mkdir(parents=True, exist_ok=True)
    word.mkdir(parents=True, exist_ok=True)
    skill = (LIA / "unterricht" / "skills" / "einzelmaterial" / "SKILL.md").read_text(encoding="utf-8")
    (material / "SKILL.md").write_text((vorlage / "material-kopf.md").read_text(encoding="utf-8")
                                       + skill.split("\n", 1)[1].lstrip(), encoding="utf-8")
    (material / "format.md").write_text(
        format_teile((SHARED / "renderer" / "FORMAT.md").read_text(encoding="utf-8")), encoding="utf-8")
    shutil.copyfile(LIA / "examen" / "seminar_vorbild.md", material / "seminar.md")
    shutil.copyfile(vorlage / "word-aendern.md", word / "SKILL.md")
    for name in ("theater", "recherche"):
        (ziel / ".claude" / "skills" / name).mkdir(exist_ok=True)
        shutil.copyfile(vorlage / f"{name}.md", ziel / ".claude" / "skills" / name / "SKILL.md")
    # Regeln für Fälle und Reihenfragen aus Lias Seminar, gepflegt beim Agenten recherche
    shutil.copyfile(LIA / "recherche" / "regelwerk_reihe.md", ziel / ".claude" / "skills" / "recherche" / "faelle.md")
    (ziel / ".claude" / "agents").mkdir(exist_ok=True)
    for name in ("bauer.md", "rechercheur.md"):
        shutil.copyfile(vorlage / name, ziel / ".claude" / "agents" / name)
    shutil.copyfile(vorlage / "einstellungen.json", ziel / ".claude" / "settings.json")


class Kopierer:
    """Kopiert Dateien an ihren Ort, jede nur einmal (gleicher Inhalt), nie über eine andere."""

    def __init__(self, ziel: Path):
        self.ziel, self.gesehen, self.zahl = ziel, {}, {}

    def __call__(self, quelle: Path, ordner: str, name: str | None = None) -> None:
        if MUELL.search(quelle.name):
            return
        name = ordner_name(name_heilen(name or quelle.name))
        summe = hashlib.sha256(quelle.read_bytes()).hexdigest()
        if summe in self.gesehen:
            return
        ziel = frei(self.ziel / ordner / name)
        ziel.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(quelle, ziel)
        ziel.chmod(0o600)
        self.gesehen[summe] = ziel
        self.zahl[ordner] = self.zahl.get(ordner, 0) + 1


def alle_dateien(basis: Path) -> list[Path]:
    return sorted(p for p in basis.rglob("*") if p.is_file()) if basis.is_dir() else []


def dateien_kopieren(s, kopiere: Kopierer) -> None:
    # Zuerst die Ablage der Web-App: dort ist jede Datei schon ihrem Ort zugeordnet
    for p in alle_dateien(LIA / "instanz" / "ablage"):
        kopiere(p, ort_ordner(s, p.parent.name))
    # Dann, was dort fehlt (Grenzen der Web-App bei Zahl, Größe und Format)
    eingang = LIA / "unterricht" / "data" / "wissen" / "eingang"
    for p in alle_dateien(eingang):
        teile = p.relative_to(eingang).parts[:-1]
        kopiere(p, "/".join([OHNE_ORT, *(ordner_name(t) for t in teile)]))
    for p in alle_dateien(LIA / "theater" / "data" / "eingang"):
        if p.parent.name == "eingang" and p.suffix.lower() != ".zip":  # der Inhalt des ZIP liegt entpackt daneben
            kopiere(p, "Darstellendes Spiel")
    klasse = LIA / "theater" / "data" / "entpackt" / "klasse"
    for p in alle_dateien(klasse):
        kopiere(p, "Darstellendes Spiel")
    # Lias eigene Fassungen und die Ergebnisse der Agenten
    for f in sorted((LIA / "instanz" / "fassungen").glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        for e in d.get("eigene") or []:
            p = LIA / d["agent"] / e["datei"]
            if p.is_file():
                kopiere(p, f"{ergebnis_ordner(s, d['agent'], None, d['ursprung'])}/Lias Fassungen",
                        f"{e['zeit'][:10]} {e['name']}")
    for f in sorted((LIA / "instanz" / "auftraege" / "erledigt").glob("*.json")):
        a = json.loads(f.read_text(encoding="utf-8"))
        for d in a.get("ergebnis_dateien") or []:
            p = LIA / a["agent"] / d
            if p.is_file():
                kopiere(p, f"{ergebnis_ordner(s, a['agent'], a.get('ort'), a['id'])}/Von den Agenten",
                        f"{a['erstellt'][:10]} {p.name}")


def ergebnis_ordner(s, agent: str, ort_id: str | None, auftrag: str = "") -> str:
    """Ort des Auftrags, sonst von Hand (ERGEBNIS_ORT), sonst Theater zum Stück und der Rest zur Ethik-Reihe Strafe."""
    if ort_id and s.objekt(ort_id):
        return ort_ordner(s, ort_id)
    return ort_ordner(s, ERGEBNIS_ORT.get(auftrag) or (STUECK if agent == "theater" else "ethik-8-straftheorien"))


def inhalt_kopieren(ziel: Path) -> dict:
    from agentkit import struktur

    s = struktur.laden(LIA / "instanz")
    klassen = s.klassen
    reihen = [s.reihe(r) for k in klassen for r in k["reihen"]]

    je_stunde, gespraeche = {}, 0
    for f in sorted((LIA / "chat" / "data" / "gespraeche").glob("*.json")):
        g = json.loads(f.read_text(encoding="utf-8"))
        if not g["eintraege"]:
            continue
        ort = g.get("ort") or {}
        pfad = frei(ziel / ort_ordner(s, ort.get("id")) / "Gespräche" / gespraech_datei(g))
        pfad.parent.mkdir(parents=True, exist_ok=True)
        pfad.write_text(gespraech_text(g), encoding="utf-8")
        gespraeche += 1
        if ort.get("ebene") == "stunde":
            je_stunde.setdefault(ort["id"], []).append(pfad.name)

    for r in reihen:
        ordner = ziel / reihen_ordner(s, r)
        ordner.mkdir(parents=True, exist_ok=True)
        (ordner / "Stand.md").write_text(stand_text(r, je_stunde), encoding="utf-8")
    for k in klassen:
        if k.get("lerngruppe"):
            (ziel / klassen_ordner(k)).mkdir(parents=True, exist_ok=True)
            (ziel / klassen_ordner(k) / "Lerngruppe.md").write_text(
                f"# Lerngruppe\n\n{k['lerngruppe'].strip()}\n", encoding="utf-8")
    # Name ohne Umlaut: @Übersicht.md lädt Claude Code beim Start nicht (gesehen am 25.12.2026)
    (ziel / "Reihen.md").write_text(uebersicht_text(s, klassen), encoding="utf-8")

    def aus(pfad: Path) -> list[str]:
        return regel_zeilen(pfad.read_text(encoding="utf-8"))
    (ziel / "Regeln.md").write_text(regeln_text(
        aus(LIA / "instanz" / "regeln.md"), *(aus(LIA / a / "STATUS.md") for a in REGEL_QUELLEN)), encoding="utf-8")
    shutil.copyfile(LIA / "unterricht" / "leitfaden.md", ziel / "Leitfaden.md")

    kopiere = Kopierer(ziel)
    dateien_kopieren(s, kopiere)
    return {"Reihen": len(reihen), "Gespräche": gespraeche, "Dateien": sum(kopiere.zahl.values()),
            "je Ordner": kopiere.zahl}


def main() -> int:
    p = argparse.ArgumentParser(description="Lias Schulordner für Claude Code aufbauen")
    p.add_argument("ziel", type=Path)
    p.add_argument("--werkzeug", action="store_true", help="nur Werkzeug, Skills und CLAUDE.md erneuern")
    args = p.parse_args()
    ziel = args.ziel.resolve()
    if not args.werkzeug:
        if ziel.exists() and any(ziel.iterdir()):
            print(f"{ziel} ist nicht leer. Zum Erneuern des Werkzeugs: --werkzeug")
            return 1
        ziel.mkdir(parents=True, exist_ok=True)
        ziel.chmod(0o700)
        for k, v in inhalt_kopieren(ziel).items():
            print(f"{k}: {v}" if not isinstance(v, dict) else "\n".join(f"  {n:4} {o}" for o, n in sorted(v.items())))
    werkzeug_kopieren(ziel)
    print(f"Fertig am {date.today():%d.%m.%Y}: {ziel}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
