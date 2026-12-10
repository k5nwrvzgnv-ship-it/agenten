"""Blender-Szene vorbereiten: Scanner aus modell.py, ein Balken aus der Galerie, Ablauf aus steuerung.py.

Schreibt in einen Ordner (data/blender/<Balken>/, nicht im Repo, die Seitenbilder sind Projektdaten):
- fest.glb: Schiene(n), Unterbau, Motor, Riemen, schwarze Platte bzw. Moltonwand (Meter, wie modell3d)
- schlitten.glb: alles, was mit dem Schlitten fährt, Schlittenmitte bei x = 0
Beide Netze und alle Maße in szene.json liegen im Scanrahmen (modell.rahmen). Bei der Bauform "seite" kippt
blender_szene.py alles über das Objekt „Scanrahmen“ (szene.json „rahmen“) in die Welt.
- bilder/S<i>_<j>.jpg: Kacheln der vier Seitenbilder aus der Galerie (aufnahme/koerper.py)
- szene.json: Maße, Kamera, Laserebene, Keyframes und Abschnitte des Ablaufs
- blender_szene.py: baut daraus in Blender die animierte Szene und speichert scanner_<Balken>.blend
- blender_halle.py: Halle in Spandau als Kulisse; blender_render.py: Videos (Kamera, außen)

Aufruf auf dem Server (in der .venv, mit Speichergrenze):
  python -m simulation.blender_export [galgen|portal|seite] [<Balkenordner>] [<Ziel>]
Ohne Balkenordner: der erste Galerie-Balken mit vier brauchbaren Seiten (vollstaendig). Ohne Ziel:
data/blender/<Balken> (galgen) bzw. data/blender/<Balken>-<Bauform>.
"""

from __future__ import annotations

import json
import math
import shutil
import sys
from dataclasses import replace
from pathlib import Path

from simulation import lichtschnitt as ls
from simulation import modell, optik, steuerung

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


def szene(k: dict, aufbau=None, a: modell.Anordnung | None = None, dt=0.2, bauform=None):
    """szene.json als dict, plus (anordnung, hintergrund) für die Netze."""
    a = a or modell.Anordnung(bauform=bauform or "galgen")
    aufbau = aufbau or ls.Aufbau(geschwindigkeit=30, kamera=optik.IPHONE16_4K if a.handy else ls.Aufbau().kamera,
                                 laserwinkel_grad=a.laserwinkel)
    laenge, w1, w2 = masse(k)
    hoch = max(w1, w2)
    r, ort = modell.rahmen(a)
    hg = modell.hintergrund_fuer(a, aufbau, laenge, hoch)
    auflage = a.hoehe_oben - hoch  # Oberkante der Leisten
    # Seite i oben: bei Seite 1 und 3 oben liegt der Balken flach (w2 hoch), sonst hochkant (w1 hoch)
    hoehen = [w2, w1, w2, w1]
    befehle = steuerung.ablauf(laenge, hoehen, v_scan=aufbau.geschwindigkeit,
                               bilder_je_s=aufbau.kamera.bilder_je_s, laserwinkel=aufbau.laserwinkel_grad)
    ver = steuerung.ausfuehren(befehle)
    kam = aufbau.kamera
    return {
        "bauform": a.bauform,
        # Scanrahmen in die Welt: erst um x drehen, dann verschieben (mm); bei galgen und portal Einheit
        "rahmen": {"drehung_x": round(math.degrees(math.atan2(r[2, 1], r[1, 1])), 6), "ort": [float(v) for v in ort]},
        "balken": {"id": k.get("id"), "laenge": laenge, "breite_y": w1, "hoehe_z": w2,
                   "seiten": {n: kacheln(k, n) for n in "1234"}},
        "auflage_z": auflage,
        "kamera": {"z": a.hoehe_oben + aufbau.abstand, "brennweite": kam.brennweite,
                   "sensor_quer": kam.sensor_x, "pixel": [kam.pixel_x, kam.pixel_y], "name": kam.name},
        "laser": {"z": a.hoehe_oben, "winkel": aufbau.laserwinkel_grad},
        "platte": {"x_von": hg.x_von, "x_bis": hg.x_bis, "breite": hg.breite},
        "licht": [{"ort": list(o), "kipp": k, "dreh": dz, "laenge": a.led_laenge, "breite": a.led_breite}
                  for o, k, dz in modell.led_lagen(a)],
        "keyframes": steuerung.keyframes(ver, w1, w2, dt),
        "abschnitte": [{"art": s.art, "t0": round(s.t0, 3), "t1": round(s.t1, 3), "seite": s.seite}
                       for s in ver.abschnitte if s.t1 > s.t0],
        "kennzahlen": steuerung.zusammenfassung(ver),
    }, a, hg


def schreiben(balken_ordner: Path, ziel: Path, bauform="galgen"):
    from konstruktion import modell3d

    k = json.loads((balken_ordner / "koerper" / "koerper.json").read_text())
    if not vollstaendig(k):
        raise SystemExit(f"{balken_ordner.name}: nicht alle vier Seiten brauchbar, anderen Balken wählen")
    daten, a, hg = szene(k, bauform=bauform)
    ziel.mkdir(parents=True, exist_ok=True)
    (ziel / "bilder").mkdir(exist_ok=True)
    fest, schlitten = modell.Netz(), modell.Netz()
    laengen = {}
    hoch = max(daten["balken"]["breite_y"], daten["balken"]["hoehe_z"])
    laser_z, _ = modell.mechanik(fest, replace(a, schlitten_x=0.0), laengen, hg, hoch, schlitten=schlitten,
                                 balken_quer=hoch)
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
    bauform = args.pop(0) if args and args[0] in modell.BAUFORMEN else "galgen"
    if args:
        ordner = Path(args[0])
    else:
        alle = galerie_balken()
        if not alle:
            raise SystemExit("kein Galerie-Balken mit vier brauchbaren Seiten gefunden")
        ordner = alle[0]
    name = ordner.name if bauform == "galgen" else f"{ordner.name}-{bauform}"
    ziel = Path(args[1]) if len(args) > 1 else HIER.parent / "data" / "blender" / name
    daten = schreiben(ordner, ziel, bauform)
    z = daten["kennzahlen"]
    b = daten["balken"]
    print(f"{b['id']}: {b['laenge']:.0f} x {b['breite_y']:.0f} x {b['hoehe_z']:.0f} mm")
    print(f"Ablauf: {z['dauer_s'] / 60:.1f} min, davon Scan {z['scanzeit_s'] / 60:.1f} min, Drehen "
          f"{z['drehzeit_s'] / 60:.1f} min; {z['bilder']} Bilder, alle {z['bildabstand_mm']:.2f} mm")
    print(ziel)


if __name__ == "__main__":
    main()
