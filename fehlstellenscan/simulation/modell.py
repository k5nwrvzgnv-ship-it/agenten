"""3D-Modell von Henris Scanner mit Linearführung, mit den Kaufteilen aus der Stückliste und dem simulierten Scan.

Teile und Maße (docs/konstruktion/stueckliste-linearfuehrung.md, Maße von den Shopseiten am 05.12.2026):
- V-Slot 2040 (A1.1): 20 x 40, Nut vereinfacht. Drei 1-m-Stücke als Schiene, ein Stück für Säule und Ausleger.
- C-Beam-Gantry-Platte (A1.2): 6 mm dick (Shop). Außenmaß nennt der Shop nicht, angenommen 127 x 88.
- Dual-V-Rolle (A1.3): Ø 24, 10,2 breit (Shop).
- Nema 17 (A1.5): 42,3 x 42,3 (Norm), 40 lang (Stückliste). GT2-Scheibe Ø 16 angenommen, Riemen 6 mm.
- Montageplatte 2040 (A1.12): 76 x 38 x 4 (Shop). Winkel 2040 (A1.13): Maß nicht genannt, angenommen 40 x 40 x 20.
- HQ Camera (A2.1): Platine 38 x 38. Objektiv 6 mm (A2.2): Ø 30 x 34 (Shop).
- Linienlaser Picotronic (A2.3): Ø 12 x 45 (Shop).
- Holz (A4): Unterbau der Schiene 3000 x 100 x 60, Böcke aus Kantholz; Maße angenommen.
Anordnung angenommen: Schiene neben dem Balken, Säule auf dem Schlitten, Ausleger quer über den Balken, Kamera
300 mm über der Oberseite, Laser 30° geneigt in Fahrtrichtung daneben (wie simulation/lichtschnitt.py).

Welt: x längs der Schiene, y quer (Balkenachse bei y = 0), z oben, mm. Ausgabe als GLB/USDZ (konstruktion/modell3d.py)
und als Bild (konstruktion/ansicht3d.py). Der gescannte Bereich der Oberseite ist nach dem Messfehler eingefärbt.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from simulation import lichtschnitt as ls
from simulation.balken import Balken

FARBEN = {
    "alu": (0.74, 0.76, 0.79),
    "alu_dunkel": (0.55, 0.57, 0.60),
    "kunststoff": (0.12, 0.12, 0.13),
    "motor": (0.22, 0.23, 0.25),
    "platine": (0.10, 0.42, 0.22),
    "laser": (0.85, 0.10, 0.08),
    "laserlicht": (1.0, 0.25, 0.20),
    "holz": (0.78, 0.62, 0.42),
    "balken": (0.70, 0.55, 0.36),
    "baumkante": (0.45, 0.33, 0.20),
}


@dataclass(frozen=True)
class Anordnung:
    hoehe_oben: float = 750.0  # Oberseite des Balkens (Bezugshöhe)
    schiene_y: float = -300.0  # Schienenachse neben dem Balken
    schiene_z: float = 700.0  # Unterkante der Schiene
    schiene_start: float = -250.0  # Schienenanfang (Balkenanfang bei x = 0)
    schlitten_x: float = 1200.0  # wo der Schlitten im Bild steht


class Netz:
    """Sammelt Dreiecke mit Farbe."""

    def __init__(self):
        self.punkte, self.dreiecke, self.farben = [], [], []
        self.anzahl = 0

    def dazu(self, punkte, dreiecke, farbe):
        punkte = np.asarray(punkte, float)
        dreiecke = np.asarray(dreiecke, int)
        if not len(dreiecke):
            return
        self.punkte.append(punkte)
        self.dreiecke.append(dreiecke + self.anzahl)
        f = np.asarray(farbe, float)
        self.farben.append(np.tile(f, (len(dreiecke), 1)) if f.ndim == 1 else f)
        self.anzahl += len(punkte)

    def form(self, teil, farbe, toleranz=0.3, winkel=0.3):
        v, f = teil.tessellate(toleranz, winkel)
        self.dazu([(q.X, q.Y, q.Z) for q in v], f, FARBEN.get(farbe, farbe))

    def fertig(self):
        return np.vstack(self.punkte), np.vstack(self.dreiecke), np.vstack(self.farben)


def vslot_querschnitt(breite=20.0, hoehe=40.0):
    """V-Slot-Querschnitt vereinfacht: Rechteck mit einer V-Nut je 20-mm-Feld (Öffnung 6,2, Flanke 45°)."""
    pts = []
    oeff, tief = 3.1, 1.8

    def kante(p0, p1, normal):
        nonlocal pts
        laenge = math.dist(p0, p1)
        richtung = ((p1[0] - p0[0]) / laenge, (p1[1] - p0[1]) / laenge)
        felder = int(round(laenge / 20))
        pts.append(p0)
        for i in range(felder):
            m = 10 + 20 * i
            for d, t in ((-oeff - tief, 0), (-oeff, tief), (oeff, tief), (oeff + tief, 0)):
                pts.append((p0[0] + richtung[0] * (m + d) - normal[0] * t, p0[1] + richtung[1] * (m + d) - normal[1] * t))

    b, h = breite / 2, hoehe / 2
    kante((-b, -h), (b, -h), (0, -1))
    kante((b, -h), (b, h), (1, 0))
    kante((b, h), (-b, h), (0, 1))
    kante((-b, h), (-b, -h), (-1, 0))
    return pts


def _prisma(querschnitt, laenge, achse):
    """Prisma mit Querschnitt (a, b) um den Ursprung, entlang achse ("x", "y", "z"), von 0 bis laenge.

    Querschnitt: für "x" (y, z), für "y" (x, z), für "z" (x, y). Die Extrusionsrichtung hängt am Umlaufsinn des
    Polygons, darum wird danach auf 0 bis laenge geschoben."""
    from build123d import Polygon, Pos, Rot, extrude

    if achse == "z":
        teil = extrude(Polygon(*querschnitt, align=None), amount=laenge)
    elif achse == "x":  # Rot(0, 90, 0): alte x-Achse wird -z, alte y bleibt y
        teil = Rot(0, 90, 0) * extrude(Polygon(*[(-z, y) for y, z in querschnitt], align=None), amount=laenge)
    else:  # Rot(90, 0, 0): alte y-Achse wird z
        teil = Rot(90, 0, 0) * extrude(Polygon(*querschnitt, align=None), amount=laenge)
    bb = teil.bounding_box()
    unten = {"x": bb.min.X, "y": bb.min.Y, "z": bb.min.Z}[achse]
    return Pos(*[-unten if k == achse else 0.0 for k in "xyz"]) * teil


def mechanik(netz: Netz, a: Anordnung, laengen: dict | None = None):
    """Schiene, Unterbau, Schlitten, Säule, Ausleger, Kamera, Laser, Motor, Riemen, Böcke.

    laengen: dict, in das die Längen der Profilstücke aus dem vierten 1-m-Profil geschrieben werden."""
    from build123d import Box, Cylinder, Pos, Rot

    laengen = {} if laengen is None else laengen

    ys, zs = a.schiene_y, a.schiene_z
    # Holzunterbau unter der Schiene und zwei Böcke darunter
    netz.form(Pos(a.schiene_start + 1500, ys, zs - 30) * Box(3000, 100, 60), "holz")
    for x in (a.schiene_start + 300, a.schiene_start + 2700):
        netz.form(Pos(x, ys, (zs - 60) / 2) * Box(80, 80, zs - 60), "holz")
    # Schiene: drei Profile 2040, 40 breit liegend
    q = [(p[1], p[0]) for p in vslot_querschnitt()]  # 40 in y, 20 in z
    for i in range(3):
        teil = Pos(a.schiene_start + 1000 * i, ys, zs + 10) * _prisma(q, 999.5, "x")
        netz.form(teil, "alu")
    # Schlitten: Platte oben, vier Rollen seitlich am 40er Profil
    xs = a.schlitten_x
    platte_z = zs + 20 + 14
    netz.form(Pos(xs, ys, platte_z + 3) * Box(127, 88, 6), "alu_dunkel")
    for dx in (-40, 40):
        for dy in (-1, 1):
            rolle = Pos(xs + dx, ys + dy * (20 + 10), zs + 10) * Cylinder(12, 10.2)
            netz.form(rolle, "kunststoff")
            netz.form(Pos(xs + dx, ys + dy * (20 + 10), (zs + 10 + platte_z) / 2 + 3) *
                      Cylinder(2.5, platte_z - zs - 10), "alu")
    # Säule (2040 senkrecht), Ausleger (2040 quer über den Balken), darunter ein Stück 2040 längs für Kamera und
    # Laser (Abstand Laser zu Kamera = Basis der Triangulation)
    kamera_z = a.hoehe_oben + 300.0
    arm_z = kamera_z + 34 + 2 + 4 + 20 + 10  # Objektiv, Platine, Montageplatte, Längsstück, halber Ausleger
    saeule_l = arm_z + 10 - (platte_z + 6)
    netz.form(Pos(xs, ys, platte_z + 6) * _prisma(vslot_querschnitt(), saeule_l, "z"), "alu")
    arm_l = -ys + 30
    netz.form(Pos(xs, ys + 20, arm_z) * _prisma(vslot_querschnitt(40, 20), arm_l, "y"), "alu")
    # Winkel 2040 zwischen Säule und Schlitten bzw. Ausleger (angenommen 40 x 40 x 20)
    for x0 in (xs - 30, xs + 30):
        netz.form(Pos(x0, ys + 30, platte_z + 6 + 20) * Box(20, 20, 40), "alu_dunkel")
        netz.form(Pos(x0, ys + 30, arm_z - 30) * Box(20, 20, 40), "alu_dunkel")
    winkel = 30.0
    sx, cz = math.sin(math.radians(winkel)), math.cos(math.radians(winkel))
    platte_unten = arm_z - 10 - 20 - 4
    laser_z = platte_unten - 3 - 45 * cz  # Austritt unten; die Laserebene trifft die Oberseite unter der Kamera
    quelle_x = xs + (laser_z - a.hoehe_oben) * math.tan(math.radians(winkel))
    laengs_von, laengs_bis = xs - 40, quelle_x + 45 * sx + 40
    flach = [(p[1], p[0]) for p in vslot_querschnitt()]  # 2040 liegend: 40 in y, 20 in z
    netz.form(Pos(laengs_von, 0, arm_z - 20) * _prisma(flach, laengs_bis - laengs_von, "x"), "alu")
    # Kamera: Montageplatte unter dem Längsstück, Platine, Objektiv nach unten
    netz.form(Pos(xs, 0, platte_unten + 2) * Box(76, 38, 4), "alu")
    netz.form(Pos(xs, 0, kamera_z + 34 + 1) * Box(38, 38, 2), "platine")
    netz.form(Pos(xs, 0, kamera_z + 17) * Cylinder(15, 34), "kunststoff")
    # Laser, um 30° in Fahrtrichtung geneigt
    netz.form(Pos(quelle_x + 22.5 * sx, 0, laser_z + 22.5 * cz) * Rot(0, winkel, 0) * Cylinder(6, 45), "laser")
    netz.form(Pos(quelle_x + 45 * sx, 0, platte_unten + 2) * Box(76, 38, 4), "alu")
    netz.form(Pos(quelle_x + 45 * sx, 0, (platte_unten + laser_z + 45 * cz) / 2) *
              Box(14, 20, max(platte_unten - laser_z - 45 * cz, 1.0)), "alu_dunkel")
    laengen["saeule"], laengen["ausleger"], laengen["laengs"] = saeule_l, arm_l, laengs_bis - laengs_von
    # Motor am Schienenanfang, Umlenkung am Ende, Riemen obenauf
    x0, x1 = a.schiene_start - 30, a.schiene_start + 3030
    netz.form(Pos(x0, ys, zs + 10) * Box(42.3, 42.3, 40), "motor")
    netz.form(Pos(x0, ys, zs + 40) * Cylinder(8, 16), "alu")
    netz.form(Pos(x1, ys, zs + 40) * Cylinder(8, 16), "alu")
    netz.form(Pos((x0 + x1) / 2, ys, zs + 48.5) * Box(x1 - x0, 6, 1.4), "kunststoff")
    # Böcke unter dem Balken
    for x in (200.0, 1800.0):
        netz.form(Pos(x, 0, (a.hoehe_oben - 180) / 2) * Box(80, 200, a.hoehe_oben - 180), "holz")
    return laser_z, quelle_x


def balken_netz(netz: Netz, b: Balken, a: Anordnung, schritt=20.0):
    """Wahrer Balken als Netz: Querschnitt mit Baumkanten, gedreht und gebogen über die Länge."""
    q = b.querschnitt()
    n = len(q)
    xs = np.append(np.arange(0, b.laenge, schritt), b.laenge)
    ringe = []
    for x in xs:
        phi = float(b.drehwinkel(x))
        bp, bq = (float(v) for v in b.bogen(x))
        c, s = math.cos(phi), math.sin(phi)
        u = c * q[:, 0] - s * q[:, 1] + bp
        w = s * q[:, 0] + c * q[:, 1] + bq - b.tiefe / 2
        ringe.append(np.column_stack([np.full(n, x), -u, a.hoehe_oben + w]))
    punkte = np.vstack(ringe)
    tris, farben = [], []
    ecke_kante = baumkanten_kanten(b)
    for i in range(len(xs) - 1):
        for k in range(n):
            p0, p1 = i * n + k, i * n + (k + 1) % n
            q0, q1 = p0 + n, p1 + n
            tris += [(p0, q0, p1), (p1, q0, q1)]
            f = FARBEN["baumkante"] if k in ecke_kante else FARBEN["balken"]
            farben += [f, f]
    # Stirnflächen als Fächer
    for ring, umdrehen in ((0, True), (len(xs) - 1, False)):
        mitte = len(punkte)
        punkte = np.vstack([punkte, punkte[ring * n:(ring + 1) * n].mean(axis=0)])
        for k in range(n):
            t = (mitte, ring * n + k, ring * n + (k + 1) % n)
            tris.append(t[::-1] if umdrehen else t)
            farben.append(FARBEN["balken"])
    netz.dazu(punkte, tris, np.array(farben))


def baumkanten_kanten(b: Balken):
    """Indizes der Querschnittskanten (Punkt k nach k+1), die Baumkante sind."""
    q = b.querschnitt()
    aus = set()
    for k in range(len(q)):
        d = q[(k + 1) % len(q)] - q[k]
        if abs(d[0]) > 1e-9 and abs(d[1]) > 1e-9:
            aus.add(k)
    return aus


def fehlerfarbe(fehler, grenze):
    """Blau (zu tief) über Weiß nach Rot (zu hoch), grenze in mm. 21 Stufen (je Farbe ein Netz in GLB/USDZ)."""
    t = np.round(np.clip(np.asarray(fehler, float) / grenze, -1, 1) * 10) / 10
    r = np.where(t > 0, 1.0, 1.0 + t)
    g = 1.0 - np.abs(t)
    bl = np.where(t < 0, 1.0, 1.0 - t)
    return np.column_stack([r, g * 0.9 + 0.1 * (1 - np.abs(t)), bl])


def scan_netz(netz: Netz, b: Balken, punkte, a: Anordnung, schritt_x=20.0, schritt_u=6.0, grenze=0.3, abheben=0.6):
    """Gemessene Oberseite als Fläche, eingefärbt nach Tiefenfehler (gemessen minus wahr), knapp über dem Balken."""
    xm, um, wm = punkte["xm"], punkte["um"], punkte["wm"]
    fehler = wm - b.flaeche(xm, um)
    ok = np.isfinite(fehler)
    xm, um, wm, fehler = xm[ok], um[ok], wm[ok], fehler[ok]
    ix = np.floor(xm / schritt_x).astype(int)
    iu = np.floor((um - um.min()) / schritt_u).astype(int)
    nx, nu = ix.max() + 1, iu.max() + 1
    zelle = ix * nu + iu
    zaehl = np.bincount(zelle, minlength=nx * nu)
    mittel = {k: np.bincount(zelle, v, minlength=nx * nu) / np.maximum(zaehl, 1) for k, v in
              (("x", xm), ("u", um), ("w", wm), ("f", fehler))}
    da = zaehl > 0
    index = -np.ones(nx * nu, int)
    index[da] = np.arange(da.sum())
    # Lage auf der wahren Oberfläche (sonst verschwindet, was zu tief gemessen ist, im Balken), Farbe = Fehler
    wahr = b.flaeche(mittel["x"][da], mittel["u"][da])
    wahr = np.where(np.isfinite(wahr), wahr, mittel["w"][da])
    welt = np.column_stack([mittel["x"][da], -mittel["u"][da], a.hoehe_oben + wahr + abheben])
    fehler_ecke = mittel["f"][da]
    tris, farben = [], []
    for i in range(nx - 1):
        for j in range(nu - 1):
            e = [index[i * nu + j], index[i * nu + j + 1], index[(i + 1) * nu + j], index[(i + 1) * nu + j + 1]]
            if min(e) < 0:
                continue
            tris += [(e[0], e[2], e[1]), (e[1], e[2], e[3])]
            f = fehlerfarbe(fehler_ecke[[e[0], e[1], e[2], e[3]]].mean(), grenze)[0]
            farben += [f, f]
    netz.dazu(welt, tris, np.array(farben) if farben else FARBEN["balken"])


def laser_netz(netz: Netz, b: Balken, aufbau, a: Anordnung, quelle_x, laser_z):
    """Laserfächer von der Quelle bis zur Linie auf dem Balken, als dünne rote Fläche."""
    u = np.linspace(-b.seite / 2 - 5, b.seite / 2 + 5, 121)
    x, uu, w = ls.treffer(aufbau, b, a.schlitten_x, u)
    ok = np.isfinite(w)
    linie = np.column_stack([x[ok], -uu[ok], a.hoehe_oben + w[ok] + 0.8])
    quelle = np.array([quelle_x, 0, laser_z])
    punkte = np.vstack([quelle, linie])
    tris = [(0, k, k + 1) for k in range(1, len(linie))]
    netz.dazu(punkte, tris, FARBEN["laserlicht"])
    netz.dazu(punkte, [t[::-1] for t in tris], FARBEN["laserlicht"])


def bauen(balken: Balken, punkte, aufbau=None, a: Anordnung | None = None, laengen: dict | None = None):
    """Ganzes Modell: (punkte, dreiecke, farben). laengen bekommt die Längen von Säule, Ausleger, Längsstück."""
    a = a or Anordnung()
    aufbau = aufbau or ls.Aufbau()
    netz = Netz()
    laser_z, quelle_x = mechanik(netz, a, laengen)
    balken_netz(netz, balken, a)
    if punkte is not None:
        scan_netz(netz, balken, punkte, a)
    laser_netz(netz, balken, aufbau, a, quelle_x, laser_z)
    return netz.fertig()


ANSICHTEN = {
    # Name: (Blickrichtung vom Auge zur Szene, Ausschnitt (min, max) in Welt oder None)
    "gesamt": ((1.0, 1.2, -0.8), None),
    "schlitten": ((0.9, 1.0, -0.75), ((950, -380, 560), (1500, 150, 1130))),
    "scan-oben": ((0.0, 0.0001, -1.0), ((-20, -140, 600), (2020, 140, 800))),
}


def bild(punkte, dreiecke, farben, richtung, ausschnitt=None, breite=1800, hoehe=1100, ueber=2):
    """PIL-Bild in Parallelprojektion mit Kanten (konstruktion/ansicht3d.py)."""
    from PIL import Image

    from konstruktion import ansicht3d

    basis = ansicht3d.blickbasis(richtung, oben=(0, 0, 1) if abs(richtung[2]) < 0.99 else (0, 1, 0))
    aus = None
    if ausschnitt:
        lo, hi = ausschnitt
        e = np.array([(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]) @ basis.T
        aus = (e[:, 0].min(), e[:, 0].max(), e[:, 1].min(), e[:, 1].max())
    ids = np.arange(len(dreiecke)) // 2  # Kanten nur an Knicken und Sprüngen, nicht je Dreieck
    b = ansicht3d.rastern(punkte, dreiecke, farben, ids * 0, basis, breite * ueber, hoehe * ueber, ausschnitt=aus)
    rgb = ansicht3d.zuschneiden(ansicht3d.bild_aus(b), 20 * ueber)
    return Image.fromarray(rgb).resize((rgb.shape[1] // ueber, rgb.shape[0] // ueber), Image.Resampling.LANCZOS)


def main(ziel=None):
    """Scan simulieren (Mechanik wie Ebene 2, Spiel 0,1°, ohne Referenz), Modell und Bilder schreiben."""
    import sys
    from pathlib import Path

    from konstruktion import ansicht3d, modell3d
    from simulation import mechanik as m

    ziel = Path(ziel or (sys.argv[1] if len(sys.argv) > 1 else
                         Path(__file__).resolve().parent.parent / "docs" / "simulation-modell"))
    ziel.mkdir(parents=True, exist_ok=True)
    b = Balken(laenge=2000, krummung=8, verdrehung_grad=2.29, baumkanten=(30.0, 0.0, 15.0, 0.0))
    a = ls.Aufbau(geschwindigkeit=30)
    st = m.stoerung(a.geschwindigkeit, fuehrung=m.Fuehrung(unterbau_pfeil=2.0), wagen=m.Wagen(spiel_grad=0.1),
                    weggeber=m.Weggeber(), schwingung=m.Schwingung())
    punkte = ls.scanne(a, b, stoerung=st, zeilen_schritt=8)
    # wie im echten Ablauf: vorher Referenzfahrt mit geradem Prüfbalken, deren Lage wird abgezogen
    st_ref = m.stoerung(a.geschwindigkeit, fuehrung=m.Fuehrung(unterbau_pfeil=2.0),
                        wagen=m.Wagen(spiel_grad=0.1, seed=5), weggeber=m.Weggeber(), schwingung=m.Schwingung())
    ref_b = Balken(laenge=2000)
    ref = ls.lage_je_stand(ls.scanne(a, ref_b, stoerung=st_ref, zeilen_schritt=8, rng=np.random.default_rng(5)),
                           ref_b.seite)
    punkte = ls.korrigiere(punkte, ref)
    laengen = {}
    p, d, f = bauen(b, punkte, a, laengen=laengen)
    summe = sum(laengen.values())
    print(f"viertes Profil: Säule {laengen['saeule']:.0f} + Ausleger {laengen['ausleger']:.0f} + Längsstück "
          f"{laengen['laengs']:.0f} = {summe:.0f} mm (Stückliste: 1000 mm)")
    dateien = modell3d.schreiben(p, d, f, ziel / "scanner-linearfuehrung")
    for name, (richtung, aus) in ANSICHTEN.items():
        datei = ziel / f"{name}.png"
        bildchen = bild(p, d, f, richtung, aus)
        ansicht3d.beschriften(bildchen, "Oberseite nach Messfehler (nach Referenzfahrt): blau 0,3 mm zu tief, weiß "
                              "richtig, rot 0,3 mm zu hoch · Mechanik wie Ebene 2, Spiel 0,1°").save(datei, optimize=True)
        dateien.append(datei)
    for datei in dateien:
        print(datei)
    return dateien


if __name__ == "__main__":
    main()
