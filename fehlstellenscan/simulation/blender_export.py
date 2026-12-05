"""Blender-Szene vorbereiten: Scanner aus modell.py, ein Balken aus der Galerie, Ablauf aus steuerung.py.

Schreibt in einen Ordner (data/blender/<Balken>/, nicht im Repo, die Seitenbilder sind Projektdaten):
- fest.glb: Schiene, Unterbau, Motor, Riemen, schwarze Platte mit Leisten (Meter, wie modell3d)
- schlitten.glb: alles, was mit dem Schlitten fährt, Schlittenmitte bei x = 0
- bilder/S<i>_<j>.jpg: Kacheln der vier Seitenbilder aus der Galerie (aufnahme/koerper.py)
- szene.json: Maße, Kamera, Laserebene, Keyframes und Abschnitte des Ablaufs
- blender_szene.py: baut daraus in Blender die animierte Szene und speichert scanner_<Balken>.blend
- blender_halle.py: Halle in Spandau als Kulisse; blender_render.py: Videos (Kamera, außen)

Aufruf auf dem Server (in der .venv, mit Speichergrenze):
  python -m simulation.blender_export [<Balkenordner>] [<Ziel>]
Ohne Balkenordner: der erste Galerie-Balken mit vier brauchbaren Seiten (vollstaendig).
"""

from __future__ import annotations

import json
import shutil
import sys
from dataclasses import replace
from pathlib import Path

from simulation import lichtschnitt as ls
from simulation import modell, steuerung

HIER = Path(__file__).resolve().parent
GALERIE = HIER.parent / "data" / "neurolign" / "aufnahmen"


def masse(k: dict):
    """(laenge, w1, w2): w1 Breite der Seiten 1 und 3 (Höhe des Balkens), w2 der Seiten 2 und 4, wie koerper.js."""
    def flaeche(n):
        return ((k.get("seiten") or {}).get(n) or {}).get("plan", {}).get("flaeche_mm")
    return (k["laenge_mm"], flaeche("1") or flaeche("3") or k["hoehe_mm"],
            flaeche("2") or flaeche("4") or k["breite_mm"])


def vollstaendig(k: dict) -> bool:
    """Alle vier Seiten zusammengesetzt und ohne Grund zum Verwerfen (sonst zeigt die Galerie sie schraffiert)."""
    s = k.get("seiten") or {}
    return all(n in s and not s[n].get("grund") for n in "1234")


def galerie_balken(ordner: Path = GALERIE):
    """Balkenordner mit vollständigem Körper, nach Name."""
    aus = []
    for f in sorted(Path(ordner).glob("*/koerper/koerper.json")):
        try:
            k = json.loads(f.read_text())
        except (OSError, ValueError):
            continue
        if vollstaendig(k):
            aus.append(f.parent.parent)
    return aus


def kacheln(k: dict, n: str):
    """[(dateiname, anfang_anteil, breite_anteil)] einer Seite, in Bildrichtung (wie koerper.js)."""
    km = k["seiten"][n].get("kacheln_mm")
    if not km:
        return [(f"S{n}.jpg", 0.0, 1.0)]
    gesamt, a, aus = sum(km), 0.0, []
    for j, m in enumerate(km):
        aus.append((f"S{n}_{j}.jpg", a / gesamt, m / gesamt))
        a += m
    return aus


def szene(k: dict, aufbau=None, a: modell.Anordnung | None = None, dt=0.2):
    """szene.json als dict, plus (anordnung, hintergrund) für die Netze."""
    aufbau = aufbau or ls.Aufbau(geschwindigkeit=30)
    laenge, w1, w2 = masse(k)
    hoch = max(w1, w2)
    a = a or modell.Anordnung()
    hg = modell.hintergrund_mass(aufbau, laenge, hoch, a.leiste)[0]
    auflage = a.hoehe_oben - hoch  # Oberkante der Leisten
    # Seite i oben: bei Seite 1 und 3 oben liegt der Balken flach (w2 hoch), sonst hochkant (w1 hoch)
    hoehen = [w2, w1, w2, w1]
    befehle = steuerung.ablauf(laenge, hoehen, v_scan=aufbau.geschwindigkeit,
                               bilder_je_s=aufbau.kamera.bilder_je_s, laserwinkel=aufbau.laserwinkel_grad)
    ver = steuerung.ausfuehren(befehle)
    kam = aufbau.kamera
    return {
        "balken": {"id": k.get("id"), "laenge": laenge, "breite_y": w1, "hoehe_z": w2,
                   "seiten": {n: kacheln(k, n) for n in "1234"}},
        "auflage_z": auflage,
        "kamera": {"z": a.hoehe_oben + aufbau.abstand, "brennweite": kam.brennweite,
                   "sensor_quer": kam.sensor_x, "pixel": [kam.pixel_x, kam.pixel_y], "name": kam.name},
        "laser": {"z": a.hoehe_oben, "winkel": aufbau.laserwinkel_grad},
        "platte": {"x_von": hg.x_von, "x_bis": hg.x_bis, "breite": hg.breite},
        "licht": [{"ort": list(o), "kipp": k, "laenge": a.led_laenge} for o, k in modell.led_lagen(a)],
        "keyframes": steuerung.keyframes(ver, w1, w2, dt),
        "abschnitte": [{"art": s.art, "t0": round(s.t0, 3), "t1": round(s.t1, 3), "seite": s.seite}
                       for s in ver.abschnitte if s.t1 > s.t0],
        "kennzahlen": steuerung.zusammenfassung(ver),
    }, a, hg


def schreiben(balken_ordner: Path, ziel: Path):
    from konstruktion import modell3d

    k = json.loads((balken_ordner / "koerper" / "koerper.json").read_text())
    if not vollstaendig(k):
        raise SystemExit(f"{balken_ordner.name}: nicht alle vier Seiten brauchbar, anderen Balken wählen")
    daten, a, hg = szene(k)
    ziel.mkdir(parents=True, exist_ok=True)
    (ziel / "bilder").mkdir(exist_ok=True)
    fest, schlitten = modell.Netz(), modell.Netz()
    laengen = {}
    laser_z, _ = modell.mechanik(fest, replace(a, schlitten_x=0.0), laengen, hg, max(daten["balken"]["breite_y"],
                    daten["balken"]["hoehe_z"]), schlitten=schlitten)
    daten["laser"]["quelle_z"] = laser_z  # Austritt des Lasers (Laserfächer in Blender)
    for name, netz in (("fest", fest), ("schlitten", schlitten)):
        (ziel / f"{name}.glb").write_bytes(modell3d.glb(modell3d.nach_farbe(*netz.fertig())))
    for n in "1234":
        for datei, _, _ in daten["balken"]["seiten"][n]:
            shutil.copyfile(balken_ordner / "koerper" / datei, ziel / "bilder" / datei)
    (ziel / "szene.json").write_text(json.dumps(daten, ensure_ascii=False, indent=1))
    for skript in ("blender_szene.py", "blender_halle.py", "blender_render.py"):
        shutil.copyfile(HIER / skript, ziel / skript)
    return daten


def main():
    args = sys.argv[1:]
    if args:
        ordner = Path(args[0])
    else:
        alle = galerie_balken()
        if not alle:
            raise SystemExit("kein Galerie-Balken mit vier brauchbaren Seiten gefunden")
        ordner = alle[0]
    ziel = Path(args[1]) if len(args) > 1 else HIER.parent / "data" / "blender" / ordner.name
    daten = schreiben(ordner, ziel)
    z = daten["kennzahlen"]
    b = daten["balken"]
    print(f"{b['id']}: {b['laenge']:.0f} x {b['breite_y']:.0f} x {b['hoehe_z']:.0f} mm")
    print(f"Ablauf: {z['dauer_s'] / 60:.1f} min, davon Scan {z['scanzeit_s'] / 60:.1f} min, Drehen "
          f"{z['drehzeit_s'] / 60:.1f} min; {z['bilder']} Bilder, alle {z['bildabstand_mm']:.2f} mm")
    print(ziel)


if __name__ == "__main__":
    main()
