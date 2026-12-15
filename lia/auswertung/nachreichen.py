"""Dateien aus Lias claude.ai-Chats nachreichen (Jan 15.12.2026).

Der claude.ai-Export hat Dateien nur als Namen: was Lia angehängt hat (Fotos, Word, PDF) und was Claude ihr erstellt
hat (Word-Dateien über SendUserFile/present_files). Die übernommenen Gespräche nennen sie im Text
(„[In claude.ai angehängt, hier nicht vorhanden: …]“, „[In claude.ai erstellt, hier nicht vorhanden: …]“).

  liste                   rechnet aus Export und zuordnung.json, welche Datei in welchem Gespräch an welchem Ort fehlt.
                          Schreibt data/uebernahme/fehlende.json (für einspielen, bleibt nach dem Löschen der
                          Rohdaten nutzbar) und fehlende.md (Liste je Ort für Jan). Braucht den Export (bis 31.12.2026).
  einspielen <zip|ordner> [--probe]
                          ordnet jede Datei über den Namen zu (ohne Groß/klein, Umlaute vom Mac und „ (1)“ vor der
                          Endung) und legt sie ab: in die Ablage am Ort des Gesprächs (wie Hochladen in der Web-App:
                          nie über eine vorhandene Datei, nicht über die Grenze je Ort). Lias Anhänge kommen dazu
                          an ihre Nachricht im Gespräch (sichtbar wie ein Anhang in der Web-App), und der Hinweis im
                          Text sagt, wo die Datei jetzt liegt. Gleicher Name an mehreren Stellen: die jüngste Stelle.
                          --probe rechnet nur. Bericht data/uebernahme/nachgereicht.md.

Aufruf aus lia/auswertung:  .venv/bin/python nachreichen.py liste | einspielen <pfad> [--probe]
"""

import json
import re
import shutil
import sys
import tempfile
import unicodedata
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import export
import uebernahme as u

FEHLENDE = u.ZIEL / "fehlende.json"
FOTO = {".jpg", ".jpeg", ".png"}
DOKUMENT = {".pdf", ".docx", ".pptx", ".xlsx", ".doc", ".pages", ".dotx", ".txt", ".md", ".html", ".epub"}
CHAT_DATEI = {".pdf", ".docx", ".pptx"}  # wie lia/chat/schnittstelle.ENDUNGEN (Test gleicht ab)
_KOPIE = re.compile(r" ?\(\d+\)(?=\.[^.]+$)")
_HINWEIS = {"lia": "[In claude.ai angehängt, hier nicht vorhanden: ", "claude": "[In claude.ai erstellt, hier nicht vorhanden: "}
_DA = {"lia": "[In claude.ai angehängt, nachgereicht: ", "claude": "[In claude.ai erstellt, nachgereicht in die Ablage: "}
SERVER = ["instanz/ablage", "unterricht/data/wissen", "theater/data"]  # dort liegt schon Material von Lia


def schluessel(name: str) -> str:
    """Name zum Vergleichen: NFC, ohne Ordner, ohne „ (1)“ vor der Endung, Leerraum vereinheitlicht, klein."""
    name = unicodedata.normalize("NFC", name.replace("\\", "/").rsplit("/", 1)[-1])
    return " ".join(_KOPIE.sub("", name).split()).casefold()


def art(name: str) -> str:
    endung = Path(name).suffix.lower()
    return "foto" if endung in FOTO else "dokument" if endung in DOKUMENT else "sonst"


# --- Liste -------------------------------------------------------------------------------------------------------

def fehlende(chats: dict, zuordnung: dict) -> list[dict]:
    """Je fehlender Datei: {"name", "schluessel", "art", "rolle", "gespraech", "gespraech_name", "eintrag", "zeit",
    "ort"}. Gleiche Teilung wie uebernahme.main; weggelassene Chats und Teile fehlen hier auch."""
    aus = []
    for uuid, c in chats.items():
        z = zuordnung.get(uuid) or {"weg": "keine Zuordnung"}
        if "weg" in z:
            continue
        teile = z.get("teile") or [{"ab": 1, "ort": z.get("ort")}]
        fehlt = []
        g = u.gespraech_bauen(c, teile[0].get("ort"), fehlt)
        stuecke = u.teilen(g, teile)[0] if "teile" in z else [g]
        wo = {id(e): s for s in stuecke for e in s["eintraege"]}
        for eintrag, rolle, name in fehlt:
            s = wo.get(id(eintrag))
            if s is None:  # Teil weggelassen
                continue
            aus.append({"name": name, "schluessel": schluessel(name), "art": art(name), "rolle": rolle,
                        "gespraech": s["id"], "gespraech_name": s["name"], "eintrag": eintrag["id"],
                        "zeit": eintrag["zeit"], "ort": s["ort"]})
    return sorted(aus, key=lambda f: (f["zeit"], f["gespraech"]))


def auf_server(lia: Path = u.LIA) -> dict[str, list[str]]:
    """Schlüssel -> Pfade (relativ zu lia/) gleichnamiger Dateien, die schon auf dem Server liegen."""
    da = defaultdict(list)
    for w in SERVER:
        for p in (lia / w).rglob("*") if (lia / w).is_dir() else []:
            if p.is_file() and not p.name.startswith("."):
                da[schluessel(p.name)].append(str(p.relative_to(lia)))
    return da


def liste_md(liste: list[dict], orte: dict[str, str], server: dict[str, list[str]], links: list[str]) -> str:
    z = ["# Fehlende Dateien aus Lias claude.ai-Chats", "", f"Stand {datetime.now():%d.%m.%Y %H:%M}", "",
         "Der Export enthält Dateien nur als Namen. Fotos und Bildschirmfotos sind je Ort nur gezählt.",
         "„auf dem Server“: eine Datei mit gleichem Namen liegt schon in Lias Material (Fassung nicht geprüft).",
         "Nachreichen: Dateien in ein ZIP (Ordner egal, Namen wie in claude.ai), auf den Server, dann",
         "`.venv/bin/python nachreichen.py einspielen <zip> --probe` und ohne --probe.",
         "Vorsicht bei allgemeinen Namen (AB_1.docx, UB_5.docx): nur Dateien ins ZIP, die zu diesen Chats gehören.", ""]
    je_ort = defaultdict(list)
    for f in liste:
        je_ort[f["ort"]["id"] if f["ort"] else ""].append(f)
    docs = sum(f["art"] != "foto" for f in liste)
    z += [f"{len(liste)} Stellen, davon {docs} Dokumente und {len(liste) - docs} Fotos; "
          f"{len({f['schluessel'] for f in liste if f['art'] != 'foto'})} verschiedene Dokumentnamen.", ""]
    for ort in sorted(je_ort, key=lambda o: (o == "", orte.get(o, o))):
        fs = je_ort[ort]
        z += [f"## {orte.get(ort, ort) or 'Ohne Ort'}", ""]
        for rolle, titel in (("claude", "Von Claude erstellt"), ("lia", "Von Lia angehängt")):
            namen = {}
            for f in fs:
                if f["rolle"] == rolle and f["art"] != "foto":
                    namen.setdefault(f["schluessel"], f)
            if namen:
                z.append(f"{titel}:")
                for f in namen.values():
                    hier = server.get(f["schluessel"])
                    z.append(f"- {f['name']} ({f['gespraech_name']}, {f['zeit'][:10]})"
                             + (f" – auf dem Server: {hier[0]}" if hier else ""))
                z.append("")
        fotos = sum(f["art"] == "foto" for f in fs)
        if fotos:
            z += [f"Fotos und Bildschirmfotos von Lia: {fotos}", ""]
    if links:
        z += ["## In claude.ai als Doc oder Artefakt erstellt (nur in Jans claude.ai-Konto, von hier nicht lesbar)", ""]
        z += [f"- https://{link}" for link in links] + [""]
    return "\n".join(z)


def links_finden(chats: dict, zuordnung: dict) -> list[str]:
    gefunden = set()
    for uuid, c in chats.items():
        if "weg" in (zuordnung.get(uuid) or {"weg": 1}):
            continue
        for m in c.get("chat_messages") or []:
            texte = [m.get("text") or ""] + [b.get("text") or "" for b in m.get("content") or []]
            gefunden |= {x for t in texte for x in re.findall(r"claude\.ai/artifact/[A-Za-z0-9]+", t)}
    return sorted(gefunden)


# --- Einspielen --------------------------------------------------------------------------------------------------

def zuordnen(dateien: list[Path], liste: list[dict]) -> tuple[list[tuple[Path, dict]], list[Path]]:
    """Datei -> jüngste Stelle mit gleichem Schlüssel. Gibt ([(Datei, Stelle)], [nicht zugeordnet]); kommt ein
    Name mehrmals vor (Ordner im ZIP), zählt die erste Datei, die übrigen stehen bei „nicht zugeordnet“."""
    juengste = {}
    for f in liste:
        if f["schluessel"] not in juengste or f["zeit"] >= juengste[f["schluessel"]]["zeit"]:
            juengste[f["schluessel"]] = f
    treffer, rest, belegt = [], [], set()
    for d in dateien:
        f = juengste.get(schluessel(d.name))
        if f and schluessel(d.name) not in belegt:
            treffer.append((d, f))
            belegt.add(schluessel(d.name))
        else:
            rest.append(d)
    return treffer, rest


def hinweis_aendern(text: str, rolle: str, name: str, wo: str) -> str:
    """Den Namen aus „hier nicht vorhanden“ nehmen und als nachgereicht nennen (wo: Satzteil, z. B. Ablage)."""
    kopf = _HINWEIS[rolle]
    zeilen = []
    for zeile in text.split("\n"):
        if zeile.startswith(kopf) and zeile.endswith("]"):
            namen = zeile[len(kopf):-1].split(", ")
            if name in namen:
                namen.remove(name)
                if namen:
                    zeilen.append(kopf + ", ".join(namen) + "]")
                zeilen.append(f"{_DA[rolle]}{name}{wo}]")
                continue
        zeilen.append(zeile)
    return "\n".join(zeilen)


def einspielen(dateien: list[Path], liste: list[dict], instanz: Path, chat_daten: Path, ga, ablage,
               probe: bool) -> list[str]:
    """Legt zugeordnete Dateien ab (siehe Kopf). Gibt die Zeilen des Berichts."""
    treffer, rest = zuordnen(dateien, liste)
    zeilen = []
    for d, f in treffer:
        name = ablage.name_bereinigen(f["name"])
        ort = f["ort"]["id"] if f["ort"] else None
        was = []
        if ort:
            vorhanden = {x["name"] for x in ablage.liste(instanz, ort)}
            if name in vorhanden:
                was.append("Ablage: gleicher Name schon da, nicht ersetzt")
            else:
                grund = ablage.pruefen(name, d.stat().st_size, len(vorhanden))
                if grund:
                    was.append(f"Ablage: {ablage.FEHLER.get(grund, grund)}")
                else:
                    if not probe:
                        with d.open("rb") as q:
                            ablage.ablegen(instanz, ort, name, q)
                    was.append("in die Ablage")
        else:
            was.append("Gespräch ohne Ort, keine Ablage")
        im_gespraech = f["rolle"] == "lia" and Path(name).suffix.lower() in CHAT_DATEI | FOTO
        if not probe:
            with ga.sperre(chat_daten):
                g = ga.lesen(f["gespraech"], chat_daten)
                e = next((e for e in (g or {}).get("eintraege", []) if e["id"] == f["eintrag"]
                          and e["rolle"] == f["rolle"]), None)
                if e is None:
                    was.append("Gespräch oder Nachricht gibt es nicht mehr")
                else:
                    if im_gespraech:
                        ziel = ga.dateien_ordner(g["id"], chat_daten) / e["id"]
                        ziel.mkdir(parents=True, exist_ok=True, mode=0o700)
                        shutil.copyfile(d, ziel / name)
                        (ziel / name).chmod(0o600)
                        feld = "fotos" if Path(name).suffix.lower() in FOTO else "dateien"
                        if name not in e.setdefault(feld, []):
                            e[feld].append(name)
                    wo = " (in der Ablage)" if "in die Ablage" in was else ""
                    e["text"] = hinweis_aendern(e["text"], f["rolle"], f["name"], "" if im_gespraech else wo)
                    ga.schreiben(g, chat_daten)
        if im_gespraech:
            was.append("an Lias Nachricht im Gespräch")
        zeilen.append(f"- {d.name} → {f['gespraech_name']}: {', '.join(was)}")
    zeilen += [f"- {d}: kein passender Name in der Liste oder Name doppelt" for d in rest]
    return zeilen


def _dateien_aus(pfad: Path, tmp: Path) -> list[Path]:
    if pfad.is_dir():
        gefunden = [p for p in pfad.rglob("*") if p.is_file() and not p.is_symlink()]
    else:
        gefunden = export.entpacken(pfad, tmp)
    return [p for p in gefunden if not p.name.startswith(".") and "__MACOSX" not in p.parts]


def main(argv: list[str]) -> int:
    if not argv or argv[0] not in ("liste", "einspielen") or (argv[0] == "einspielen" and len(argv) < 2):
        print(__doc__, file=sys.stderr)
        return 2
    ga, ablage = u._module()
    instanz, chat_daten = u.LIA / "instanz", u.LIA / "chat" / "data"
    u.ZIEL.mkdir(mode=0o700, exist_ok=True)
    if argv[0] == "liste":
        chats = u.chats_laden()
        zuordnung = json.loads((u.ZIEL / "zuordnung.json").read_text(encoding="utf-8"))
        liste = fehlende(chats, zuordnung)
        _schreiben(FEHLENDE, json.dumps(liste, ensure_ascii=False, indent=1))
        text = liste_md(liste, u._ortnamen(instanz), auf_server(), links_finden(chats, zuordnung))
        _schreiben(u.ZIEL / "fehlende.md", text)
        print(text)
        return 0
    liste = json.loads(FEHLENDE.read_text(encoding="utf-8"))
    probe = "--probe" in argv
    with tempfile.TemporaryDirectory(dir=u.DATEN) as tmp:
        zeilen = einspielen(_dateien_aus(Path(argv[1]), Path(tmp) / "zip"), liste, instanz, chat_daten, ga, ablage,
                            probe)
    text = "\n".join([f"# Nachgereicht {'(Probe, nichts geschrieben) ' if probe else ''}{datetime.now():%d.%m.%Y %H:%M}",
                      ""] + zeilen) + "\n"
    _schreiben(u.ZIEL / ("nachgereicht-probe.md" if probe else "nachgereicht.md"), text)
    print(text)
    return 0


def _schreiben(pfad: Path, text: str) -> None:
    pfad.write_text(text, encoding="utf-8")
    pfad.chmod(0o600)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
