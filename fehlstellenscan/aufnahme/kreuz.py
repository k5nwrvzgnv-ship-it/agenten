"""Kreuzvalidierung für wenige Fotos (Jan 29.11.2026, docs/konzept-training-montag.md).

Zu wenig bestätigte Fotos für feste Prüfbalken: Die Balken werden einmal in k Gruppen geteilt, jede Gruppe prüft
einmal, die übrigen trainieren. So wird jedes Foto genau einmal von einem Modell bewertet, das es nie gesehen hat.
Balken bleiben ganz in einer Gruppe (Nachbarfotos überlappen). Balken mit Teil "Nur Test" (teile.json) trainieren nie
und prüfen jedes Modell zusätzlich als Härtetest.

  python kreuz.py bauen <aufnahmen-Ordner>     einmal: fertige Fotos kacheln (datensaetze/kreuz-1), Läufe planen
  python kreuz.py laufen <aufnahmen-Ordner>    Läufe nacheinander, vorhandene (best.pt) werden übersprungen
  python kreuz.py nacht <aufnahmen-Ordner>     Nachtlauf (Jan 29.11.2026): n, s, m mit 150 Epochen, Aufteilung wie
                                               kreuz-g2, dazu n und s mit zusammengelegten Ästen (kreuz-1-aeste)
  python kreuz.py vorhersagen <aufnahmen-Ordner>   Mac: jedes fertige Modell sagt Prüfgruppe und Härtetest vorher,
                                               mit Markierung und Bildgrößen nach datensaetze/kreuz-vorhersagen
  python kreuz.py gpu <export-Ordner> <gewichte-Ordner>   Mac: GPU-Läufe altholz-3 V0-V3 (<Lauf>.pt) sagen Prüfung
                                               und Härtetest des Exports vorher, nach datensaetze/kreuz-vorhersagen
  python kreuz.py auswerten <vorhersagen-Ordner>   Server: R und P je Klasse mit IoU 0,3 und 0,5 (Risse sind schmal)

Läuft von Hand auf dem Mac (außer auswerten). Kein Claude, kein Netz außer den Standardmodellen beim ersten Mal."""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parent))

K = 4
EPOCHEN = 40
HALB = 0.5
SATZ = "kreuz-1"
SATZ_AESTE = "kreuz-1-aeste"
AESTE = {1: 0, 2: 0, 3: 0}          # Ast tot, Astloch, Ast mit Riss -> Klasse 0 "ast" (Jan 29.11.2026)
NACHT_TEIL = "kreuz-g2-standard"    # Aufteilung der Nachtläufe: wie kreuz-g2 (Vergleich mit den 40-Epochen-Läufen)
NACHT_EPOCHEN = 150
NACHT_GEDULD = 50
# Nachtlauf (Jan 29.11.2026 „alles geben“): Reihenfolge nach Nutzen, das längste (m) zuletzt
NACHT = [("nacht-n150", "yolo11n-seg.pt", False), ("nacht-n150-aeste", "yolo11n-seg.pt", True),
         ("nacht-s150", "yolo11s-seg.pt", False), ("nacht-s150-aeste", "yolo11s-seg.pt", True),
         ("nacht-m150", "yolo11m-seg.pt", False)]
KODYTEK = "kodytek-seg1-n1280"
VORHERSAGEN = "kreuz-vorhersagen"
VOR_KONF = 0.05                     # Vorhersagen tief speichern, die Schwelle wählt erst die Auswertung
IOU_SCHWELLEN = (0.3, 0.5)          # 0,3 für schmale Risse (Konzept), 0,5 wie üblich
KONF = 0.25
AST_GRUPPE = {0, *AESTE}            # Ast lebend und die drei anderen Astklassen von kreuz-1
STANDARD = "yolo11n-seg.pt"


def balken_von(name: str) -> str:
    """B009_S1_001_einzeln_..._x00000_y00000 -> B009."""
    return name.split("_")[0]


def gruppen(zahl: dict[str, int], k: int = K) -> list[list[str]]:
    """Balken ganz auf k Gruppen verteilen, möglichst gleich viele Objekte (große zuerst, immer in die leerste
    Gruppe). Gleichstand entscheidet die ID, damit das Ergebnis bei jedem Aufruf gleich ist. Weniger Balken als k:
    so viele Gruppen wie Balken. Jede Gruppe sortiert."""
    n = min(k, len(zahl))
    if n < 2:
        raise ValueError("Für eine Kreuzvalidierung braucht es mindestens zwei Balken.")
    ergebnis: list[list[str]] = [[] for _ in range(n)]
    summe = [0] * n
    for b in sorted(zahl, key=lambda b: (-zahl[b], b)):
        i = min(range(n), key=lambda j: (summe[j], len(ergebnis[j]), j))
        ergebnis[i].append(b)
        summe[i] += zahl[b]
    return [sorted(g) for g in ergebnis]


def halbe(kacheln: dict[str, list[str]], balken: list[str], anteil: float = HALB) -> list[str]:
    """Balken (in ID-Reihenfolge) bis mindestens anteil aller Kacheln, mindestens einer; mindestens einer bleibt
    draußen. Für die Lernkurve: ganze Balken, nie einzelne Fotos."""
    if len(balken) < 2:
        raise ValueError("Für die Lernkurve braucht es mindestens zwei Trainingsbalken.")
    gesamt = sum(len(kacheln[b]) for b in balken)
    genommen, summe = [], 0
    for b in sorted(balken):
        if genommen and summe >= anteil * gesamt:
            break
        genommen.append(b)
        summe += len(kacheln[b])
    return genommen[:-1] if len(genommen) == len(balken) else genommen


def plaene(kacheln: dict[str, list[str]], zahl: dict[str, int], haerte: list[str], k: int = K) -> list[dict]:
    """Alle Läufe in der Reihenfolge ihres Nutzens: mit Härtetest zuerst kreuz-alle (alle Balken, Kodytek-Start,
    geprüft auf dem Härtetest; schnell fertig und als Vorlabel-Modell wählbar), dann die k Läufe mit Kodytek-Start (Hauptergebnis), dann
    dieselben Gruppen ab Standardmodell (Nutzen des Vorwissens), dann mit der Hälfte der Trainingsbalken (Lernkurve).
    Je Lauf: name, modell (kodytek/standard), val (Balken), train (Balken), train_kacheln, val_kacheln."""
    gr = gruppen(zahl, k)
    laeufe = []
    if haerte:      # zuerst: alle Balken, Prüfung auf dem Härtetest. Dient sofort als Vorlabel-Modell (Jan 29.11.2026)
        laeufe.append({"name": "kreuz-alle", "modell": "kodytek", "val": [], "train": sorted(kacheln),
                       "train_kacheln": [p for b in sorted(kacheln) for p in kacheln[b]], "val_kacheln": list(haerte),
                       "haerte": len(haerte)})
    for art, modell, teil in (("kodytek", "kodytek", None), ("standard", "standard", None), ("halb", "kodytek", HALB)):
        for i, val in enumerate(gr, 1):
            train = sorted(b for b in kacheln if b not in val)
            if teil:
                train = halbe(kacheln, train, teil)
            laeufe.append({"name": f"kreuz-g{i}-{art}", "modell": modell, "val": val, "train": train,
                           "train_kacheln": [p for b in train for p in kacheln[b]],
                           "val_kacheln": [p for b in val for p in kacheln[b]], "haerte": len(haerte)})
    return laeufe


def kacheln_lesen(satz: Path) -> tuple[dict[str, list[str]], list[str], dict[str, int]]:
    """Gebauter Datensatz -> (Kacheln je Balken aus images/train, Härtetest-Kacheln aus images/val, Objekte je Balken)."""
    kacheln: dict[str, list[str]] = {}
    for p in sorted((satz / "images" / "train").glob("*.jpg")):
        kacheln.setdefault(balken_von(p.name), []).append(str(p))
    haerte = [str(p) for p in sorted((satz / "images" / "val").glob("*.jpg"))]
    zahl = {b: 0 for b in kacheln}
    for p in (satz / "labels" / "train").glob("*.txt"):
        zahl[balken_von(p.name)] += sum(1 for z in p.read_text(encoding="utf-8").splitlines() if z.strip())
    return kacheln, haerte, zahl


def schreiben(satz: Path, laeufe: list[dict], haerte: list[str], klassen: list[str]) -> Path:
    """Je Lauf data.yaml mit train.txt und val.txt, dazu haerte.yaml (alle Härtetest-Kacheln) und plan.json."""
    ziel = satz / "plaene"
    ziel.mkdir(exist_ok=True)
    namen = "names:\n" + "".join(f"  {i}: {n}\n" for i, n in enumerate(klassen))
    kopf = f"path: {json.dumps(str(satz))}\n"
    for lauf in laeufe:
        ordner = ziel / lauf["name"]
        ordner.mkdir(exist_ok=True)
        (ordner / "train.txt").write_text("".join(p + "\n" for p in lauf["train_kacheln"]), encoding="utf-8")
        (ordner / "val.txt").write_text("".join(p + "\n" for p in lauf["val_kacheln"]), encoding="utf-8")
        (ordner / "data.yaml").write_text(
            kopf + f"train: {json.dumps(str(ordner / 'train.txt'))}\nval: {json.dumps(str(ordner / 'val.txt'))}\n" + namen,
            encoding="utf-8")
    if haerte:
        (ziel / "haerte.txt").write_text("".join(p + "\n" for p in haerte), encoding="utf-8")
        (ziel / "haerte.yaml").write_text(
            kopf + f"train: {json.dumps(str(ziel / 'haerte.txt'))}\nval: {json.dumps(str(ziel / 'haerte.txt'))}\n" + namen,
            encoding="utf-8")
    plan = [{k: v for k, v in x.items() if not k.endswith("_kacheln")} | {"train_kacheln": len(x["train_kacheln"]),
            "val_kacheln": len(x["val_kacheln"])} for x in laeufe]
    (ziel / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
    return ziel


def modell_pfad(wurzel: Path, modell: str) -> str:
    if modell.endswith(".pt"):
        return modell
    if modell == "standard":
        return STANDARD
    pt = wurzel / "runs" / "segment" / KODYTEK / "weights" / "best.pt"
    if not pt.exists():
        raise FileNotFoundError(f"Kodytek-Modell fehlt: {pt}. Ohne es wäre der Vergleich falsch, nichts gestartet.")
    return str(pt)


def befehle(wurzel: Path, yolo: str, ziel: Path, lauf: dict, epochen: int = EPOCHEN) -> tuple[list[str], list[str] | None]:
    """(Training, Härtetest). Gleiche Stellschrauben wie Neurolign: imgsz 1280, batch 2; am Wochenende wird nicht
    getunt. Härtetest nur, wenn es Test-Balken mit fertigen Fotos gibt."""
    projekt = str(wurzel / "runs" / "segment")
    gemeinsam = ["imgsz=1280", "batch=2", "workers=2", "device=mps"]
    training = [yolo, "segment", "train", f"data={lauf.get('daten') or ziel / lauf['name'] / 'data.yaml'}",
                f"model={modell_pfad(wurzel, lauf['modell'])}", f"epochs={lauf.get('epochen', epochen)}", *gemeinsam,
                f"project={projekt}", f"name={lauf['name']}"]
    if lauf.get("geduld"):
        training.append(f"patience={lauf['geduld']}")
    haerte = None
    if lauf.get("haerte"):
        haerte = [yolo, "segment", "val", f"data={lauf.get('haerte_daten') or ziel / 'haerte.yaml'}",
                  f"model={Path(projekt) / lauf['name'] / 'weights' / 'best.pt'}", *gemeinsam,
                  f"project={Path(projekt) / lauf['name']}", "name=haerte", "exist_ok=True"]
    return training, haerte


def laufen(wurzel: Path, ziel: Path, epochen: int = EPOCHEN, plan: list[dict] | None = None) -> dict[str, str]:
    """Läufe nacheinander (plan.json in ziel oder plan). Ein Lauf mit best.pt gilt als fertig und wird übersprungen
    (Neustart nach Abbruch). Ein Fehler bricht nicht ab: der Lauf steht mit Grund im Ergebnis, die nächsten laufen
    weiter. Logs nach ziel/<Lauf>.log."""
    if plan is None:
        plan = json.loads((ziel / "plan.json").read_text(encoding="utf-8"))
    yolo = str(wurzel / ".venv" / "bin" / "yolo")
    wach = ["caffeinate", "-i"] if shutil.which("caffeinate") else []
    ergebnis: dict[str, str] = {}
    for lauf in plan:
        name = lauf["name"]
        if (wurzel / "runs" / "segment" / name / "weights" / "best.pt").exists():
            ergebnis[name] = "schon fertig"
            continue
        try:
            training, haerte = befehle(wurzel, yolo, ziel, lauf, epochen)
        except FileNotFoundError as e:
            raise SystemExit(str(e)) from e
        with (ziel / f"{name}.log").open("w", encoding="utf-8") as log:
            ende = subprocess.run(wach + training, stdout=log, stderr=subprocess.STDOUT, cwd=wurzel).returncode
            if not ende and haerte:
                ende = subprocess.run(wach + haerte, stdout=log, stderr=subprocess.STDOUT, cwd=wurzel).returncode
        ergebnis[name] = "fertig" if not ende else f"Fehler (Code {ende}), siehe {ziel / (name + '.log')}"
        print(f"{name}: {ergebnis[name]}", flush=True)
    return ergebnis


def zusammenlegen(satz: Path, ziel: Path, abbildung: dict[int, int], namen_neu: dict[int, str]) -> Path:
    """Kopie eines gebauten Datensatzes mit zusammengelegten Klassen: Bilder als harte Links (kein Platz),
    Labelzeilen mit neuer Nummer, Pläne mit dem neuen Pfad und umbenannten Klassen. Nichts wird überschrieben."""
    if ziel.exists():
        raise FileExistsError(f"{ziel} gibt es schon, nichts überschrieben")
    for teil in ("train", "val"):
        (ziel / "images" / teil).mkdir(parents=True)
        (ziel / "labels" / teil).mkdir(parents=True)
        for b in sorted((satz / "images" / teil).glob("*.jpg")):
            try:
                os.link(b, ziel / "images" / teil / b.name)
            except OSError:
                shutil.copyfile(b, ziel / "images" / teil / b.name)
        for t in sorted((satz / "labels" / teil).glob("*.txt")):
            zeilen = []
            for z in t.read_text(encoding="utf-8").splitlines():
                if z.strip():
                    k, rest = z.split(maxsplit=1)
                    zeilen.append(f"{abbildung.get(int(k), int(k))} {rest}")
            (ziel / "labels" / teil / t.name).write_text("".join(x + "\n" for x in zeilen), encoding="utf-8")

    def name(m):
        i = int(m.group(1))
        return f"  {i}: {namen_neu.get(i, m.group(2))}"
    for p in sorted((satz / "plaene").rglob("*")):
        if p.is_dir() or p.suffix not in (".txt", ".yaml", ".json"):
            continue
        q = ziel / "plaene" / p.relative_to(satz / "plaene")
        q.parent.mkdir(parents=True, exist_ok=True)
        text = p.read_text(encoding="utf-8").replace(str(satz), str(ziel))
        if p.suffix == ".yaml":
            text = re.sub(r"^  (\d+): (.*)$", name, text, flags=re.M)
        q.write_text(text, encoding="utf-8")
    return ziel


def nacht_plan(datensaetze: Path) -> list[dict]:
    """Nachtläufe: Aufteilung wie NACHT_TEIL, Härtetest danach, Start nie Kodytek (für s und m gibt es keins)."""
    ergebnis = []
    for name, modell, aeste in NACHT:
        plaene_ = datensaetze / (SATZ_AESTE if aeste else SATZ) / "plaene"
        ergebnis.append({"name": name, "modell": modell, "daten": str(plaene_ / NACHT_TEIL / "data.yaml"),
                         "haerte": 1, "haerte_daten": str(plaene_ / "haerte.yaml"), "epochen": NACHT_EPOCHEN,
                         "geduld": NACHT_GEDULD})
    return ergebnis


def bestaetigt(kette, f: dict) -> bool:
    """Von einem Menschen geprüft: fertig und nicht noch das unveränderte Vorlabel. Ein leeres Vorlabel ("fertig",
    weil nichts zu prüfen ist) zählt nicht: sonst lernt das Modell aus nie angesehenen Fotos, dass dort nichts ist."""
    if not kette.fertig(f):
        return False
    x = kette.label(f)
    return x.get("von") != "vorlabel" or any(o.get("ok") for o in x["objekte"])


def auftrag_bauen(kette, satz: Path) -> dict:
    """Alle fertig bestätigten Fotos als Auftrag für bilder.bauen: Teil "train" = Pool der Kreuzvalidierung, Teil
    "val" = Balken "Nur Test" (Härtetest). "raus" fehlt. Unbestätigte Vorlabels zählen nie."""
    teile = kette.teile()
    bilder = []
    for f in kette.alle():
        teil = teile[f["balken"]]["teil"]
        if teil == "raus" or not bestaetigt(kette, f):
            continue
        kette.zuschnitt(f["name"])
        bilder.append({"name": f["name"], "balken": f["balken"], "teil": "val" if teil == "test" else "train",
                       "bild": str(kette.ordner / f["balken"] / "zuschnitt" / f"{f['name']}.jpg"),
                       "objekte": kette.label(f)["objekte"]})
    if not bilder:
        raise ValueError("Kein fertig bestätigtes Foto.")
    return {"ziel": str(satz), "pruefung": "kreuz", "klassen": kette.namen(), "bilder": bilder, "saetze": ["altholz"]}


def _kette(ordner: Path):
    from aufnahme import kette as k
    ids = lambda: sorted(p.parent.name for p in ordner.glob("B*/balken.json"))  # noqa: E731
    return k.Kette(ordner, lambda i: json.loads((ordner / i / "balken.json").read_text(encoding="utf-8")), ids)


def bauen(ordner: Path) -> None:
    from aufnahme import bilder
    kette = _kette(ordner)
    satz = kette.wurzel / "datensaetze" / SATZ
    auftrag = auftrag_bauen(kette, satz)
    bilder.bauen(auftrag)
    kacheln, haerte, zahl = kacheln_lesen(satz)
    laeufe = plaene(kacheln, zahl, haerte)
    ziel = schreiben(satz, laeufe, haerte, auftrag["klassen"])
    print(f"Datensatz {satz}: {sum(map(len, kacheln.values()))} Kacheln in {len(kacheln)} Balken, "
          f"{len(haerte)} Härtetest-Kacheln, {len(laeufe)} Läufe geplant ({ziel / 'plan.json'}).")
    for lauf in [x for x in laeufe if x["val"]][:len(gruppen(zahl))]:
        print(f"  Gruppe {lauf['name']}: prüft {', '.join(lauf['val'])} ({sum(zahl[b] for b in lauf['val'])} Objekte)")


# ---------------------------------------------------------------- Vorhersagen (Mac) und Auswertung mit IoU 0,3 (Server)

def yaml_wert(text: str, schluessel: str) -> str | None:
    """Ein einfacher Wert `schluessel: wert` aus args.yaml oder data.yaml (ohne yaml-Paket), Anführungszeichen weg."""
    t = re.search(rf"^{schluessel}:\s*(.+?)\s*$", text, flags=re.M)
    return t[1].strip("'\"") if t else None


def namen_aus_yaml(text: str) -> list[str]:
    namen = {int(t[1]): t[2].strip("'\"") for t in re.finditer(r"^  (\d+):\s*(.+?)\s*$", text, flags=re.M)}
    return [namen.get(i, str(i)) for i in range(max(namen) + 1)] if namen else []


def listen_eines_laufs(lauf_ordner: Path) -> dict[str, Path]:
    """Aus args.yaml des Laufs: Bildlisten {"pruef": val.txt, "haerte": haerte.txt}. Härtetest liegt in plaene/ neben
    dem Ordner der data.yaml. Ist val schon der Härtetest (kreuz-alle), gibt es nur "haerte"."""
    daten = Path(yaml_wert((lauf_ordner / "args.yaml").read_text(encoding="utf-8"), "data"))
    val = Path(yaml_wert(daten.read_text(encoding="utf-8"), "val"))
    haerte = daten.parent.parent / "haerte.txt"
    if daten.name == "haerte.yaml":
        haerte = daten.parent / "haerte.txt"
    listen = {}
    if val.resolve() != haerte.resolve():
        listen["pruef"] = val
    if haerte.exists():
        listen["haerte"] = haerte
    return listen


def label_von_bild(bild: Path) -> Path:
    """.../images/<teil>/x.jpg -> .../labels/<teil>/x.txt (Aufbau von bilder.bauen)."""
    return bild.parent.parent.parent / "labels" / bild.parent.name / f"{bild.stem}.txt"


def vorhersagen(wurzel: Path, ziel: Path) -> dict[str, str]:
    """Jeder Lauf unter runs/segment mit best.pt und args.yaml (kreuz-*, nacht-*): yolo predict auf Prüfgruppe und
    Härtetest. Je Lauf und Teil nach ziel: vorhersage/labels/*.txt (mit Konfidenz), markierung/*.txt, groessen.json;
    je Lauf data.yaml (Klassennamen). Vorhandenes (groessen.json) wird übersprungen."""
    from PIL import Image
    yolo = str(wurzel / ".venv" / "bin" / "yolo")
    ergebnis = {}
    for lauf_ordner in sorted((wurzel / "runs" / "segment").glob("*")):
        pt = lauf_ordner / "weights" / "best.pt"
        if not (lauf_ordner.name.startswith(("kreuz-", "nacht-")) and pt.exists()
                and (lauf_ordner / "args.yaml").exists()):
            continue
        name = lauf_ordner.name
        listen = listen_eines_laufs(lauf_ordner)
        daten = Path(yaml_wert((lauf_ordner / "args.yaml").read_text(encoding="utf-8"), "data"))
        (ziel / name).mkdir(parents=True, exist_ok=True)
        shutil.copyfile(daten, ziel / name / "data.yaml")
        for teil, liste in listen.items():
            ort = ziel / name / teil
            if (ort / "groessen.json").exists():
                continue
            befehl = [yolo, "segment", "predict", f"model={pt}", f"source={liste}", f"conf={VOR_KONF}",
                      "imgsz=1280", "device=mps", "save=False", "save_txt=True", "save_conf=True",
                      f"project={ort}", "name=vorhersage", "exist_ok=True", "verbose=False"]
            ende = subprocess.run(befehl, cwd=wurzel).returncode
            if ende:
                ergebnis[f"{name}/{teil}"] = f"Fehler (Code {ende})"
                continue
            (ort / "markierung").mkdir(exist_ok=True)
            groessen = {}
            for z in liste.read_text(encoding="utf-8").splitlines():
                if not z.strip():
                    continue
                bild = Path(z.strip())
                label = label_von_bild(bild)
                ziel_label = ort / "markierung" / f"{bild.stem}.txt"
                if label.exists():
                    shutil.copyfile(label, ziel_label)
                else:
                    ziel_label.write_text("", encoding="utf-8")
                with Image.open(bild) as b:
                    groessen[bild.stem] = list(b.size)
            (ort / "groessen.json").write_text(json.dumps(groessen, indent=1), encoding="utf-8")
            ergebnis[f"{name}/{teil}"] = f"{len(groessen)} Kacheln"
        print(f"{name}: " + ", ".join(f"{k.split('/')[1]} {v}" for k, v in ergebnis.items()
                                       if k.startswith(name + "/")), flush=True)
    return ergebnis


# GPU-Läufe altholz-3 V0-V3 (Colab, 07.12.2026, docs/prompt-gpu-varianten.md): Vorhersagen am Mac aus dem Export
# data/export/altholz-3 (val = Prüfung, test = Härtetest). V2/V3 haben 6 zusammengelegte Klassen; die Markierung wird
# dafür genauso umgeschlüsselt wie im Training, übrige Klassen fallen weg.
K6_NAMEN = ["riss", "ast", "ast_mit_riss", "loch", "abplatzung", "fuge"]
K6 = {4: 0, 19: 0, 0: 1, 1: 1, 2: 1, 3: 2, 12: 3, 10: 3, 11: 3, 18: 4, 17: 5}
GPU_LAEUFE = {"altholz-3-gpu": False, "altholz-3-v1-kodytek": False, "altholz-3-v2-k6": True,
              "altholz-3-v3-mask2": True}          # Lauf -> 6 Klassen
GPU_TEILE = {"pruef": "val", "haerte": "test"}


def umschluesseln(text: str, abbildung: dict[int, int]) -> str:
    """YOLO-Labelzeilen: Klasse nach abbildung, nicht enthaltene Klassen fallen weg, Polygone unverändert."""
    zeilen = []
    for z in text.splitlines():
        if z.strip():
            k, rest = z.split(maxsplit=1)
            if int(k) in abbildung:
                zeilen.append(f"{abbildung[int(k)]} {rest}")
    return "".join(z + "\n" for z in zeilen)


def gpu_vorhersagen(export: Path, gewichte: Path, ziel: Path, yolo: str) -> dict[str, str]:
    """Je GPU-Lauf mit <gewichte>/<Lauf>.pt: yolo predict auf Prüfung und Härtetest des Exports, Markierung (bei
    6 Klassen umgeschlüsselt), groessen.json, data.yaml mit den Klassennamen; Aufbau wie vorhersagen(), damit
    ergebnis.py und auswerten() es unverändert lesen. Vorhandenes (groessen.json) wird übersprungen."""
    from PIL import Image
    namen_alt = namen_aus_yaml((export / "data.yaml").read_text(encoding="utf-8"))
    ergebnis = {}
    for name, k6 in GPU_LAEUFE.items():
        pt = gewichte / f"{name}.pt"
        if not pt.exists():
            ergebnis[name] = "keine Gewichte"
            continue
        namen = K6_NAMEN if k6 else namen_alt
        (ziel / name).mkdir(parents=True, exist_ok=True)
        (ziel / name / "data.yaml").write_text("names:\n" + "".join(f"  {i}: {n}\n" for i, n in enumerate(namen)),
                                               encoding="utf-8")
        for teil, ordner in GPU_TEILE.items():
            ort = ziel / name / teil
            if (ort / "groessen.json").exists():
                ergebnis[f"{name}/{teil}"] = "schon fertig"
                continue
            befehl = [yolo, "segment", "predict", f"model={pt}", f"source={export / 'images' / ordner}",
                      f"conf={VOR_KONF}", "imgsz=1280", "device=mps", "save=False", "save_txt=True", "save_conf=True",
                      f"project={ort}", "name=vorhersage", "exist_ok=True", "verbose=False"]
            ende = subprocess.run(befehl).returncode
            if ende:
                ergebnis[f"{name}/{teil}"] = f"Fehler (Code {ende})"
                continue
            (ort / "markierung").mkdir(exist_ok=True)
            groessen = {}
            for bild in sorted((export / "images" / ordner).glob("*.jpg")):
                label = export / "labels" / ordner / f"{bild.stem}.txt"
                text = label.read_text(encoding="utf-8") if label.exists() else ""
                if k6:
                    text = umschluesseln(text, K6)
                (ort / "markierung" / f"{bild.stem}.txt").write_text(text, encoding="utf-8")
                with Image.open(bild) as b:
                    groessen[bild.stem] = list(b.size)
            (ort / "groessen.json").write_text(json.dumps(groessen, indent=1), encoding="utf-8")
            ergebnis[f"{name}/{teil}"] = f"{len(groessen)} Kacheln"
        print(f"{name}: " + ", ".join(f"{k.split('/')[1]} {v}" for k, v in ergebnis.items()
                                       if k.startswith(name + "/")), flush=True)
    return ergebnis


def zaehlen(markiert: list, vorhergesagt: list, iou_schwelle: float, konf: float = KONF,
            gruppe: dict[int, int] | None = None) -> dict[int, list[int]]:
    """Ein Bild: Objekte als [(klasse, Punkte, konfidenz oder None)]. Vorhersagen ab konf nach Konfidenz absteigend
    nehmen das noch freie markierte Objekt derselben Klasse mit der höchsten Masken-IoU ab der Schwelle. gruppe
    bildet Klassen vorher zusammen (z. B. alle Äste). Ergebnis: klasse -> [markiert, vorhergesagt, treffer]."""
    from auswertung import iou
    g = gruppe or {}
    mark = [(g.get(k, k), p) for k, p, _ in markiert]
    vor = sorted([(g.get(k, k), p, c) for k, p, c in vorhergesagt if c is None or c >= konf],
                 key=lambda o: -(1.0 if o[2] is None else o[2]))
    zahl: dict[int, list[int]] = {}
    for k, _ in mark:
        zahl.setdefault(k, [0, 0, 0])[0] += 1
    frei = set(range(len(mark)))
    for k, pv, _ in vor:
        zahl.setdefault(k, [0, 0, 0])[1] += 1
        werte = [(iou(pv, mark[j][1]), j) for j in frei if mark[j][0] == k]
        werte = [w for w in werte if w[0] >= iou_schwelle]
        if werte:
            frei.discard(max(werte)[1])
            zahl[k][2] += 1
    return zahl


def summe(je_bild: list[dict[int, list[int]]]) -> dict[int, list[int]]:
    gesamt: dict[int, list[int]] = {}
    for z in je_bild:
        for k, (a, b, c) in z.items():
            s = gesamt.setdefault(k, [0, 0, 0])
            s[0] += a
            s[1] += b
            s[2] += c
    return gesamt


def quote(zaehler: int, nenner: int) -> float | None:
    return round(zaehler / nenner, 3) if nenner else None


def teil_auswerten(ort: Path, namen: list[str], konf: float = KONF) -> dict:
    """Ein Lauf, ein Teil: je IoU-Schwelle und Klasse markiert, vorhergesagt, R, P; dazu "ast (alle)", wenn der
    Datensatz die getrennten Astklassen hat (Treffer mit vertauschter Astklasse zählen dort als gefunden)."""
    import masken as m
    groessen = json.loads((ort / "groessen.json").read_text(encoding="utf-8"))
    bilder = []
    for stem, (breite, hoehe) in sorted(groessen.items()):
        mark = m.objekte_aus_label((ort / "markierung" / f"{stem}.txt").read_text(encoding="utf-8"), breite, hoehe)
        datei = ort / "vorhersage" / "labels" / f"{stem}.txt"
        vor = m.objekte_aus_vorhersage(datei.read_text(encoding="utf-8"), breite, hoehe) if datei.exists() else []
        bilder.append((mark, vor))
    getrennt = len(namen) > max(AST_GRUPPE) and namen[0] != "ast"
    ergebnis = {}
    for s in IOU_SCHWELLEN:
        zahl = summe([zaehlen(a, b, s, konf) for a, b in bilder])
        tabelle = {namen[k] if k < len(namen) else str(k): {"markiert": a, "vorhergesagt": b, "treffer": c,
                                                             "R": quote(c, a), "P": quote(c, b)}
                   for k, (a, b, c) in sorted(zahl.items())}
        if getrennt:
            gruppe = {k: 0 for k in AST_GRUPPE}
            a, b, c = summe([zaehlen(x, y, s, konf, gruppe) for x, y in bilder]).get(0, [0, 0, 0])
            tabelle["ast (alle)"] = {"markiert": a, "vorhergesagt": b, "treffer": c, "R": quote(c, a), "P": quote(c, b)}
        ergebnis[str(s)] = tabelle
    return {"kacheln": len(bilder), "konfidenz": konf, "iou": ergebnis}


def auswerten(ordner: Path, konf: float = KONF) -> dict:
    """Alle Läufe im Vorhersage-Ordner; schreibt iou-auswertung.json dorthin."""
    gesamt = {}
    for lauf in sorted(p for p in ordner.iterdir() if (p / "data.yaml").exists()):
        namen = namen_aus_yaml((lauf / "data.yaml").read_text(encoding="utf-8"))
        gesamt[lauf.name] = {teil.name: teil_auswerten(teil, namen, konf)
                             for teil in sorted(lauf.iterdir()) if (teil / "groessen.json").exists()}
    (ordner / "iou-auswertung.json").write_text(json.dumps(gesamt, ensure_ascii=False, indent=1), encoding="utf-8")
    return gesamt


def text(gesamt: dict, klassen: tuple[str, ...] = ("crack", "ast (alle)", "ast", "nagelloch")) -> str:
    """Kurztabelle: je Lauf und Teil die genannten Klassen, R / P bei IoU 0,3 und 0,5 (alle in der JSON-Datei)."""
    zeilen = [f"{'Lauf':22} {'Teil':7} {'Klasse':18} {'mark':>5}  R/P IoU 0,3   R/P IoU 0,5"]
    for lauf, teile in gesamt.items():
        for teil, e in teile.items():
            t3, t5 = e["iou"]["0.3"], e["iou"]["0.5"]
            for k in t3:
                if k not in klassen:
                    continue
                f = lambda z: "-" if z is None else f"{z:.2f}"  # noqa: E731
                zeilen.append(f"{lauf:22} {teil:7} {k:18} {t3[k]['markiert']:5}  {f(t3[k]['R'])} / {f(t3[k]['P'])}"
                              f"   {f(t5[k]['R'])} / {f(t5[k]['P'])}")
    return "\n".join(zeilen)


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "gpu":
        export, gewichte = (Path(a).expanduser().resolve() for a in sys.argv[2:])
        ziel = export.parent / VORHERSAGEN
        for k, v in gpu_vorhersagen(export, gewichte, ziel, str(HIER.parent / ".venv" / "bin" / "yolo")).items():
            if "/" not in k:
                print(f"{k}: {v}")
        print(f"Fertig: {ziel}")
        raise SystemExit(0)
    if len(sys.argv) != 3 or sys.argv[1] not in ("bauen", "laufen", "nacht", "vorhersagen", "auswerten"):
        raise SystemExit(__doc__)
    ort = Path(sys.argv[2]).expanduser().resolve()
    if sys.argv[1] == "auswerten":
        print(text(auswerten(ort)))
        print(f"\nAlle Klassen: {ort / 'iou-auswertung.json'}")
        raise SystemExit(0)
    saetze = ort.parent / "datensaetze"
    if sys.argv[1] == "bauen":
        bauen(ort)
    elif sys.argv[1] == "vorhersagen":
        ziel = saetze / VORHERSAGEN
        vorhersagen(ort.parent, ziel)
        print(f"Fertig: {ziel}")
    elif sys.argv[1] == "laufen":
        laufen(ort.parent, saetze / SATZ / "plaene")
    else:
        if not (saetze / SATZ_AESTE).exists():
            zusammenlegen(saetze / SATZ, saetze / SATZ_AESTE, AESTE, {0: "ast"})
            print(f"Äste zusammengelegt: {saetze / SATZ_AESTE}", flush=True)
        laufen(ort.parent, saetze / SATZ / "plaene", plan=nacht_plan(saetze))
