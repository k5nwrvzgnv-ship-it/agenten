"""U-Net nur für Risse, läuft auf Jans Mac (Jan 30.11.2026, docs/plan-riss-pixelmodell.md).

Braucht torch und torchvision aus der Trainings-.venv (kommen mit ultralytics), kein neues Paket. Die ImageNet-Gewichte
des Encoders (ResNet34, rund 85 MB) lädt torchvision beim ersten Mal von download.pytorch.org. Rechenteile ohne torch
(Masken, Stücke, Messung): aufnahme/riss_pixel.py.

  .venv/bin/python mac/riss_unet.py pruefen                  torch, mps, Gewichte und Daten da?
  .venv/bin/python mac/riss_unet.py trainieren [--probe]     Probe: 2 Epochen unter dem Namen riss-unet-probe
  .venv/bin/python mac/riss_unet.py vorhersagen [--probe]    Prüfgruppe und Härtetest, Ablage wie kreuz.py

Daten wie die Nachtläufe: datensaetze/kreuz-1, Aufteilung plaene/kreuz-g2-standard, Härtetest plaene/haerte.txt.
Wahrheit: die Umrisse der Klasse crack. Lauf nach runs/riss/<Name>/ (best.pt, letzt.pt, verlauf.csv). Vorhersage nach
datensaetze/kreuz-vorhersagen/<Name>/<Teil>/ mit karten/*.png (Wahrscheinlichkeit), vorhersage/labels/*.txt (Stücke
mit Konfidenz), markierung/, groessen.json. Kein Claude, kein Netz außer dem ersten Laden der Gewichte."""

import argparse
import csv
import json
import math
import shutil
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
import torchvision
from PIL import Image

WURZEL = Path(__file__).resolve().parent.parent          # ~/fehlstellenscan
sys.path.insert(0, str(WURZEL))

from aufnahme import kreuz  # noqa: E402
from aufnahme import riss_pixel as rp  # noqa: E402

SATZ = WURZEL / "datensaetze" / kreuz.SATZ
PLAENE = SATZ / "plaene"
TEIL = PLAENE / kreuz.NACHT_TEIL
LAEUFE = WURZEL / "runs" / "riss"
ZIEL = WURZEL / "datensaetze" / kreuz.VORHERSAGEN
NAME, NAME_PROBE = "riss-unet", "riss-unet-probe"

AUSSCHNITT = 512            # Trainingsausschnitt in px
BATCH = 4
JE_EPOCHE = 2               # Ausschnitte je Trainingskachel und Epoche
RISS_ANTEIL = 0.6           # so viele Ausschnitte liegen um einen Risspixel (Risse sind wenige Prozent der Fläche)
LERNRATE = 3e-4
EPOCHEN, EPOCHEN_PROBE = 150, 2
GEDULD = 50                 # wie die Nachtläufe: Abbruch nach 50 Epochen ohne Besserung
VAL_SCHWELLEN = (0.3, 0.5, 0.7, 0.85)     # Probe 30.11.: bestes F1 lag am oberen Rand (0,7)
SAAT = 20261130
MITTEL = np.array([0.485, 0.456, 0.406], dtype=np.float32)    # ImageNet
STREUUNG = np.array([0.229, 0.224, 0.225], dtype=np.float32)


# ---------------------------------------------------------------- Daten
def riss_nummer() -> int:
    namen = kreuz.namen_aus_yaml((TEIL / "data.yaml").read_text(encoding="utf-8"))
    nummer = rp.klasse_nummer(namen, rp.RISS)
    if nummer is None:
        raise SystemExit(f"Klasse {rp.RISS} fehlt in {TEIL / 'data.yaml'}")
    return nummer


def bildliste(liste: Path) -> list[Path]:
    if not liste.exists():
        raise SystemExit(f"Liste fehlt: {liste}. Erst `kreuz.py bauen` und `kreuz.py nacht` (Datensatz der Nachtläufe).")
    return [Path(z.strip()) for z in liste.read_text(encoding="utf-8").splitlines() if z.strip()]


def kachel_laden(bild: Path, riss: int) -> dict:
    """Bild (RGB uint8), Rissmaske (bool) aus dem YOLO-seg-Label daneben, Risspixel für gezielte Ausschnitte."""
    with Image.open(bild) as b:
        rgb = np.asarray(b.convert("RGB"))
    h, w = rgb.shape[:2]
    label = kreuz.label_von_bild(bild)
    text = label.read_text(encoding="utf-8") if label.exists() else ""
    m = rp.maske([p for k, p, _ in rp.polygone(text, w, h) if k == riss], w, h)
    return {"bild": bild, "rgb": rgb, "maske": m, "risse": np.argwhere(m), "label": label}


def tensor(rgb: np.ndarray) -> torch.Tensor:
    x = (rgb.astype(np.float32) / 255.0 - MITTEL) / STREUUNG
    return torch.from_numpy(np.ascontiguousarray(x.transpose(2, 0, 1)))


def ausschnitt(k: dict, rng: np.random.Generator, g: int = AUSSCHNITT) -> tuple[np.ndarray, np.ndarray]:
    """Zufälliger Ausschnitt g x g, mit RISS_ANTEIL um einen Risspixel; Spiegeln waagrecht und senkrecht, leichte
    Helligkeit. Nicht gedreht: die Risse laufen meist mit der Faser, das soll das Modell behalten."""
    rgb, m = k["rgb"], k["maske"]
    h, w = m.shape
    if h < g or w < g:                                  # Randkachel kleiner als der Ausschnitt: auffüllen
        rgb = np.pad(rgb, ((0, max(0, g - h)), (0, max(0, g - w)), (0, 0)))
        m = np.pad(m, ((0, max(0, g - h)), (0, max(0, g - w))))
        h, w = m.shape
    if len(k["risse"]) and rng.random() < RISS_ANTEIL:
        cy, cx = k["risse"][rng.integers(len(k["risse"]))]
        y0 = int(np.clip(cy - g // 2 + rng.integers(-g // 4, g // 4 + 1), 0, h - g))
        x0 = int(np.clip(cx - g // 2 + rng.integers(-g // 4, g // 4 + 1), 0, w - g))
    else:
        y0, x0 = int(rng.integers(h - g + 1)), int(rng.integers(w - g + 1))
    b, z = rgb[y0:y0 + g, x0:x0 + g], m[y0:y0 + g, x0:x0 + g]
    if rng.random() < 0.5:
        b, z = b[:, ::-1], z[:, ::-1]
    if rng.random() < 0.5:
        b, z = b[::-1], z[::-1]
    b = np.clip(b.astype(np.float32) * rng.uniform(0.85, 1.15), 0, 255).astype(np.uint8)
    return b, z


# ---------------------------------------------------------------- Modell
class Block(nn.Module):
    def __init__(self, ein: int, aus: int):
        super().__init__()
        self.schicht = nn.Sequential(nn.Conv2d(ein, aus, 3, padding=1, bias=False), nn.BatchNorm2d(aus),
                                     nn.ReLU(inplace=True), nn.Conv2d(aus, aus, 3, padding=1, bias=False),
                                     nn.BatchNorm2d(aus), nn.ReLU(inplace=True))

    def forward(self, x):
        return self.schicht(x)


class UNet(nn.Module):
    """U-Net mit ResNet34-Encoder (ImageNet) und einem Zweig in voller Auflösung, damit 2 bis 4 px breite Risse
    nicht in der ersten Verkleinerung verschwinden. Ausgabe: ein Logit je Pixel."""

    def __init__(self, vortrainiert: bool = True):
        super().__init__()
        r = torchvision.models.resnet34(weights=torchvision.models.ResNet34_Weights.IMAGENET1K_V1 if vortrainiert else None)
        self.voll = Block(3, 32)
        self.stamm = nn.Sequential(r.conv1, r.bn1, r.relu)             # 1/2, 64
        self.pool = r.maxpool
        self.l1, self.l2, self.l3, self.l4 = r.layer1, r.layer2, r.layer3, r.layer4   # 1/4 64, 1/8 128, 1/16 256, 1/32 512
        self.d4, self.d3 = Block(512 + 256, 256), Block(256 + 128, 128)
        self.d2, self.d1, self.d0 = Block(128 + 64, 64), Block(64 + 64, 64), Block(64 + 32, 32)
        self.aus = nn.Conv2d(32, 1, 1)

    @staticmethod
    def _hoch(a, b):
        return torch.cat([F.interpolate(a, size=b.shape[-2:], mode="bilinear", align_corners=False), b], 1)

    def forward(self, x):
        v = self.voll(x)
        x0 = self.stamm(x)
        x1 = self.l1(self.pool(x0))
        x2 = self.l2(x1)
        x3 = self.l3(x2)
        x4 = self.l4(x3)
        y = self.d4(self._hoch(x4, x3))
        y = self.d3(self._hoch(y, x2))
        y = self.d2(self._hoch(y, x1))
        y = self.d1(self._hoch(y, x0))
        return self.aus(self.d0(self._hoch(y, v)))


def verlust(logits: torch.Tensor, ziel: torch.Tensor) -> torch.Tensor:
    """BCE plus Dice: BCE für jedes Pixel, Dice gegen das Ungleichgewicht (fast alles ist kein Riss)."""
    bce = F.binary_cross_entropy_with_logits(logits, ziel)
    p = torch.sigmoid(logits)
    schnitt = (p * ziel).sum((1, 2, 3))
    dice = 1 - (2 * schnitt + 1) / (p.sum((1, 2, 3)) + ziel.sum((1, 2, 3)) + 1)
    return bce + dice.mean()


def geraet() -> torch.device:
    if torch.backends.mps.is_available():
        return torch.device("mps")
    print("Achtung: kein mps, rechne auf der CPU (sehr langsam).", flush=True)
    return torch.device("cpu")


@torch.no_grad()
def karte(modell: nn.Module, rgb: np.ndarray, dev: torch.device) -> np.ndarray:
    """Ganze Kachel -> Wahrscheinlichkeit je Pixel (float32 0..1). Auf Vielfache von 32 aufgefüllt."""
    h, w = rgb.shape[:2]
    ph, pw = -h % 32, -w % 32
    x = tensor(np.pad(rgb, ((0, ph), (0, pw), (0, 0)), mode="reflect") if ph or pw else rgb)
    p = torch.sigmoid(modell(x[None].to(dev)))[0, 0, :h, :w]
    return p.float().cpu().numpy()


def pruefung(modell: nn.Module, val: list[dict], dev: torch.device) -> dict:
    """Prüfgruppe nach Pixeln mit Toleranz, bestes F1 über VAL_SCHWELLEN (danach wird best.pt gewählt)."""
    modell.eval()
    summen = {s: {"markiert": 0, "gefunden": 0, "vorhergesagt": 0, "richtig": 0} for s in VAL_SCHWELLEN}
    for k in val:
        p = karte(modell, k["rgb"], dev)
        if "mark_sk" not in k:                          # Markierung ändert sich nicht: einmal verdünnen
            k["mark_sk"] = rp.mittellinie(k["maske"])
            k["d_mark"] = rp.abstand(k["mark_sk"])
        mark_sk, d_mark = k["mark_sk"], k["d_mark"]
        for s in VAL_SCHWELLEN:
            z = rp.toleranz_zaehlen(mark_sk, rp.mittellinie(p >= s), abstand_mark=d_mark)
            for schluessel in summen[s]:
                summen[s][schluessel] += z[schluessel]
    beste = {"F1": -1.0}
    for s, z in summen.items():
        r, pr = rp.quote(z["gefunden"], z["markiert"]) or 0.0, rp.quote(z["richtig"], z["vorhergesagt"]) or 0.0
        f1 = 2 * r * pr / (r + pr) if r + pr else 0.0
        if f1 > beste["F1"]:
            beste = {"schwelle": s, "R": r, "P": pr, "F1": round(f1, 3)}
    modell.train()
    return beste


# ---------------------------------------------------------------- Befehle
def pruefen() -> None:
    print(f"torch {torch.__version__}, torchvision {torchvision.__version__}, mps: {torch.backends.mps.is_available()}")
    dev = geraet()
    modell = UNet().to(dev)
    with torch.no_grad():
        aus = modell(torch.zeros(1, 3, AUSSCHNITT, AUSSCHNITT, device=dev))
    print(f"Modell läuft auf {dev}, Ausgabe {tuple(aus.shape)}")
    riss = riss_nummer()
    for name, liste in (("train", TEIL / "train.txt"), ("pruef", TEIL / "val.txt"), ("haerte", PLAENE / "haerte.txt")):
        kacheln = [kachel_laden(b, riss) for b in bildliste(liste)]
        anteil = sum(k["maske"].sum() for k in kacheln) / max(1, sum(k["maske"].size for k in kacheln))
        print(f"{name}: {len(kacheln)} Kacheln, Rissanteil {anteil:.2%}")
    print("Alles da.")


def trainieren(probe: bool, epochen: int | None) -> None:
    name = NAME_PROBE if probe else NAME
    ordner = LAEUFE / name
    if (ordner / "best.pt").exists() and not probe:
        raise SystemExit(f"{ordner / 'best.pt'} gibt es schon. Neu trainieren: Ordner vorher umbenennen.")
    ordner.mkdir(parents=True, exist_ok=True)
    epochen = epochen or (EPOCHEN_PROBE if probe else EPOCHEN)
    torch.manual_seed(SAAT)
    rng = np.random.default_rng(SAAT)
    riss, dev = riss_nummer(), geraet()
    train = [kachel_laden(b, riss) for b in bildliste(TEIL / "train.txt")]
    val = [kachel_laden(b, riss) for b in bildliste(TEIL / "val.txt")]
    print(f"{name}: {len(train)} Trainings-, {len(val)} Prüfkacheln, {epochen} Epochen auf {dev}", flush=True)
    modell = UNet().to(dev)
    schritte = math.ceil(len(train) * JE_EPOCHE / BATCH)
    optim = torch.optim.AdamW(modell.parameters(), lr=LERNRATE, weight_decay=1e-4)
    plan = torch.optim.lr_scheduler.CosineAnnealingLR(optim, T_max=epochen * schritte)
    bestes, ohne, start = -1.0, 0, time.time()
    with (ordner / "verlauf.csv").open("w", newline="", encoding="utf-8") as datei:
        schreiber = csv.writer(datei)
        schreiber.writerow(["epoche", "verlust", "schwelle", "R", "P", "F1", "minuten"])
        for epoche in range(1, epochen + 1):
            modell.train()
            summe = 0.0
            for _ in range(schritte):
                teile = [ausschnitt(train[int(rng.integers(len(train)))], rng) for _ in range(BATCH)]
                x = torch.stack([tensor(b) for b, _ in teile]).to(dev)
                y = torch.stack([torch.from_numpy(np.ascontiguousarray(z, dtype=np.float32))[None] for _, z in teile]).to(dev)
                optim.zero_grad()
                v = verlust(modell(x), y)
                v.backward()
                optim.step()
                plan.step()
                summe += v.item()
            e = pruefung(modell, val, dev)
            minuten = (time.time() - start) / 60
            schreiber.writerow([epoche, round(summe / schritte, 4), e["schwelle"], e["R"], e["P"], e["F1"],
                                round(minuten, 1)])
            datei.flush()
            torch.save(modell.state_dict(), ordner / "letzt.pt")
            neu = e["F1"] > bestes
            if neu:
                bestes, ohne = e["F1"], 0
                torch.save(modell.state_dict(), ordner / "best.pt")
                (ordner / "best.json").write_text(json.dumps(e | {"epoche": epoche}), encoding="utf-8")
            else:
                ohne += 1
            print(f"Epoche {epoche}/{epochen}: Verlust {summe / schritte:.3f}, Prüfgruppe R {e['R']:.2f} P {e['P']:.2f} "
                  f"F1 {e['F1']:.2f} bei {e['schwelle']}{' (bestes)' if neu else ''}, {minuten:.0f} min", flush=True)
            if ohne >= GEDULD:
                print(f"{GEDULD} Epochen ohne Besserung, Schluss.", flush=True)
                break
    print(f"Fertig: {ordner / 'best.pt'} (Prüfgruppe F1 {bestes:.2f})")


def vorhersagen(probe: bool) -> None:
    name = NAME_PROBE if probe else NAME
    pt = LAEUFE / name / "best.pt"
    if not pt.exists():
        raise SystemExit(f"{pt} fehlt, erst trainieren.")
    riss, dev = riss_nummer(), geraet()
    modell = UNet(vortrainiert=False).to(dev)
    modell.load_state_dict(torch.load(pt, map_location=dev))
    modell.eval()
    (ZIEL / name).mkdir(parents=True, exist_ok=True)
    shutil.copyfile(TEIL / "data.yaml", ZIEL / name / "data.yaml")
    for teil, liste in (("pruef", TEIL / "val.txt"), ("haerte", PLAENE / "haerte.txt")):
        ort = ZIEL / name / teil
        for unter in ("karten", "markierung", "vorhersage/labels"):
            (ort / unter).mkdir(parents=True, exist_ok=True)
        groessen = {}
        for bild in bildliste(liste):
            k = kachel_laden(bild, riss)
            h, w = k["maske"].shape
            p = karte(modell, k["rgb"], dev)
            Image.fromarray(np.round(p * 255).astype(np.uint8)).save(ort / "karten" / f"{bild.stem}.png")
            (ort / "vorhersage" / "labels" / f"{bild.stem}.txt").write_text(
                rp.zeilen(rp.stuecke(p), riss, w, h), encoding="utf-8")
            ziel_label = ort / "markierung" / f"{bild.stem}.txt"
            if k["label"].exists():
                shutil.copyfile(k["label"], ziel_label)
            else:
                ziel_label.write_text("", encoding="utf-8")
            groessen[bild.stem] = [w, h]
        (ort / "groessen.json").write_text(json.dumps(groessen, indent=1), encoding="utf-8")
        print(f"{name}/{teil}: {len(groessen)} Kacheln", flush=True)
    print(f"Fertig: {ZIEL / name}")


def main() -> None:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("befehl", choices=("pruefen", "trainieren", "vorhersagen"))
    a.add_argument("--probe", action="store_true", help="kurzer Lauf unter riss-unet-probe")
    a.add_argument("--epochen", type=int)
    args = a.parse_args()
    if args.befehl == "pruefen":
        pruefen()
    elif args.befehl == "trainieren":
        trainieren(args.probe, args.epochen)
    else:
        vorhersagen(args.probe)


if __name__ == "__main__":
    main()
