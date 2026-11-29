"""Kreuzvalidierung für wenige Fotos (Jan 29.11.2026, docs/konzept-training-montag.md).

Zu wenig bestätigte Fotos für feste Prüfbalken: Die Balken werden einmal in k Gruppen geteilt, jede Gruppe prüft
einmal, die übrigen trainieren. So wird jedes Foto genau einmal von einem Modell bewertet, das es nie gesehen hat.
Balken bleiben ganz in einer Gruppe (Nachbarfotos überlappen). Balken mit Teil "Nur Test" (teile.json) trainieren nie
und prüfen jedes Modell zusätzlich als Härtetest.

  python kreuz.py bauen <aufnahmen-Ordner>     einmal: fertige Fotos kacheln (datensaetze/kreuz-1), Läufe planen
  python kreuz.py laufen <aufnahmen-Ordner>    Läufe nacheinander, vorhandene (best.pt) werden übersprungen
  python kreuz.py nacht <aufnahmen-Ordner>     Nachtlauf (Jan 29.11.2026): n, s, m mit 150 Epochen, Aufteilung wie
                                               kreuz-g2, dazu n und s mit zusammengelegten Ästen (kreuz-1-aeste)

Läuft von Hand auf dem Mac. Kein Claude, kein Netz außer den Standardmodellen (yolo11n/s/m-seg.pt) beim ersten Mal."""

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


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("bauen", "laufen", "nacht"):
        raise SystemExit(__doc__)
    ort = Path(sys.argv[2]).expanduser().resolve()
    saetze = ort.parent / "datensaetze"
    if sys.argv[1] == "bauen":
        bauen(ort)
    elif sys.argv[1] == "laufen":
        laufen(ort.parent, saetze / SATZ / "plaene")
    else:
        if not (saetze / SATZ_AESTE).exists():
            zusammenlegen(saetze / SATZ, saetze / SATZ_AESTE, AESTE, {0: "ast"})
            print(f"Äste zusammengelegt: {saetze / SATZ_AESTE}", flush=True)
        laufen(ort.parent, saetze / SATZ / "plaene", plan=nacht_plan(saetze))
