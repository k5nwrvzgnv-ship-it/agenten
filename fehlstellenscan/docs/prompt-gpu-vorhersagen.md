Fehlstellen-Scan altholz-3: Vorhersagen der vier Läufe V0-V3 für unsere Ergebnis-Ansicht

Ziel: Mit den vier fertigen Modellen (best.pt) Prüfung (val) und Härtetest (test) vorhersagen und alles als ein
Archiv ausgeben, das Jan herunterlädt. Kein Training. Daten und Gewichte liegen schon auf dieser Box. Die Box hat keine GPU: gerechnet wird auf der CPU,
bei 405 Kacheln je Modell (yolo11n) dauert das grob 10 bis 40 Minuten.

Läufe (Ordner unter ~/fehlstellenscan/runs/segment/), Klassen, Datensatz für die Markierung:
  altholz-3-gpu          20 Klassen   ~/fehlstellenscan/datensaetze/altholz-3
  altholz-3-v1-kodytek   20 Klassen   ~/fehlstellenscan/datensaetze/altholz-3
  altholz-3-v2-k6         6 Klassen   ~/fehlstellenscan/datensaetze/altholz-3-k6
  altholz-3-v3-mask2      6 Klassen   ~/fehlstellenscan/datensaetze/altholz-3-k6
Fehlt ein best.pt oder der Ordner altholz-3-k6: anhalten und melden, nichts neu trainieren oder neu bauen.

0. Umgebung (nur im Projektordner, nichts systemweit, kein sudo):
   python3 -m venv ~/fehlstellenscan/.venv
   ~/fehlstellenscan/.venv/bin/pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
   ~/fehlstellenscan/.venv/bin/pip install ultralytics
   Fehlt python3-venv oder bräuchte es Systempakete: anhalten und melden.

1. Skript ~/fehlstellenscan/vorhersagen_ergebnis.py mit genau diesem Inhalt anlegen und in der vorhandenen venv
   ausführen: ~/fehlstellenscan/.venv/bin/python ~/fehlstellenscan/vorhersagen_ergebnis.py

```python
import hashlib, json, shutil, subprocess, sys, tarfile
from pathlib import Path
from PIL import Image

H = Path.home() / "fehlstellenscan"
YOLO = str(H / ".venv" / "bin" / "yolo")
LAEUFE = {"altholz-3-gpu": "altholz-3", "altholz-3-v1-kodytek": "altholz-3",
          "altholz-3-v2-k6": "altholz-3-k6", "altholz-3-v3-mask2": "altholz-3-k6"}
TEILE = {"pruef": "val", "haerte": "test"}
ERWARTET = {"val": 372, "test": 33}
ZIEL = H / "ergebnis-altholz-3"


def namen(yaml_text):
    aus, drin = [], False
    for z in yaml_text.splitlines():
        if z.startswith("names:"):
            drin = True
        elif drin and z.startswith("  ") and ":" in z:
            aus.append(z.split(":", 1)[1].strip().strip("'\""))
        elif drin and z.strip():
            break
    return aus


if ZIEL.exists():
    sys.exit(f"{ZIEL} gibt es schon, bitte melden statt überschreiben")
for lauf, satz in LAEUFE.items():
    pt = H / "runs" / "segment" / lauf / "weights" / "best.pt"
    d = H / "datensaetze" / satz
    if not pt.exists() or not d.exists():
        sys.exit(f"fehlt: {pt if not pt.exists() else d}")
    o = ZIEL / "vorhersagen" / lauf
    o.mkdir(parents=True)
    n = namen((d / "data.yaml").read_text(encoding="utf-8"))
    if len(n) != (6 if satz.endswith("k6") else 20):
        sys.exit(f"{d}/data.yaml: {len(n)} Klassennamen gelesen, erwartet {6 if satz.endswith('k6') else 20}")
    (o / "data.yaml").write_text("names:\n" + "".join(f"  {i}: {x}\n" for i, x in enumerate(n)), encoding="utf-8")
    for teil, ordner in TEILE.items():
        bilder = sorted((d / "images" / ordner).glob("*.jpg"))
        if len(bilder) != ERWARTET[ordner]:
            sys.exit(f"{lauf} {ordner}: {len(bilder)} statt {ERWARTET[ordner]} Kacheln")
        ort = o / teil
        subprocess.run([YOLO, "segment", "predict", f"model={pt}", f"source={d / 'images' / ordner}", "conf=0.05",
                        "imgsz=1280", "device=cpu", "save=False", "save_txt=True", "save_conf=True", f"project={ort}",
                        "name=vorhersage", "exist_ok=True", "verbose=False"], check=True)
        (ort / "markierung").mkdir()
        groessen = {}
        for b in bilder:
            lab = d / "labels" / ordner / f"{b.stem}.txt"
            (ort / "markierung" / f"{b.stem}.txt").write_text(
                lab.read_text(encoding="utf-8") if lab.exists() else "", encoding="utf-8")
            with Image.open(b) as im:
                groessen[b.stem] = list(im.size)
        (ort / "groessen.json").write_text(json.dumps(groessen, indent=1), encoding="utf-8")
        zahl = len(list((ort / "vorhersage" / "labels").glob("*.txt")))
        print(f"{lauf} {teil}: {len(bilder)} Kacheln, {zahl} mit Vorhersage", flush=True)
    (ZIEL / "gewichte").mkdir(exist_ok=True)
    shutil.copy2(pt, ZIEL / "gewichte" / f"{lauf}.pt")

archiv = H / "ergebnis-altholz-3.tar.gz"
with tarfile.open(archiv, "w:gz") as t:
    t.add(ZIEL, arcname="ergebnis-altholz-3")
print(archiv, archiv.stat().st_size // 1_000_000, "MB", "sha256", hashlib.sha256(archiv.read_bytes()).hexdigest())
```

2. Prüfen: Je Lauf und Teil muss die Ausgabe 372 (pruef) bzw. 33 (haerte) Kacheln nennen. Hat ein Lauf bei einem
   Teil 0 Kacheln mit Vorhersage: melden, nicht wiederholen. Bricht das Skript ab: Befehl und vollständige
   Meldung nennen, nichts von Hand nachbauen.

3. Ausgabe an Jan: Das Archiv ~/fehlstellenscan/ergebnis-altholz-3.tar.gz (erwartet etwa 25 bis 40 MB, davon
   rund 24 MB die vier Gewichte) als Datei zum Herunterladen bereitstellen, so wie dein Dashboard Dateien
   ausgibt. Dazu kurz: Größe, sha256, und je Lauf die vier Zeilen „Kacheln, mit Vorhersage“ aus der Ausgabe.

Rahmen: Nur die Pakete aus Schritt 0, nur in der venv. Lange Läufe in tmux oder nohup. Nichts löschen,
nichts trainieren, nichts woandershin hochladen als in die Ausgabe an Jan, nichts erfinden.
