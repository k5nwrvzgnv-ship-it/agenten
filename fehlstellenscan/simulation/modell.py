"""3D-Modell von Henris Scanner mit Linearführung, mit den Kaufteilen aus der Stückliste und dem simulierten Scan.

OpenBuilds-Teile aus bd_warehouse (parametrisch nach den OpenBuilds-Zeichnungen, Jan 05.12.2026):
- V-Slot 2040 (A1.1): VSlotLinearRail("20x40"). Drei 1-m-Stücke als Schiene, ein Stück für Säule, Ausleger, Längsstück.
- C-Beam-Gantry-Platte (A1.2): CBeamGantryPlate, 77 x 77 x 6.
- Rollen (A1.3): XtremeSolidVWheel, Ø 24 x 10,2 (gleiches Maß wie die Dual-V-Rolle der Stückliste, Form nicht exakt).
- Nema 17 (A1.5): StepperMotor("Nema17", 40). Winkel (A1.13): LBracket (OpenBuilds-Winkel statt Winkel 2040).
Nicht in bd_warehouse, nach Shopmaßen nachgebaut: Montageplatte 2040 (A1.12) 76 x 38 x 4, HQ Camera (A2.1) Platine
38 x 38, Objektiv (A2.2) Ø 30 x 34, Linienlaser (A2.3) Ø 12 x 45, GT2-Scheibe Ø 16 (angenommen), Riemen 6 mm.
Holz (A4) und schwarzer Hintergrund: Maße angenommen bzw. aus dem Sichtfeld gerechnet (hintergrund_mass).
Anordnung angenommen: Schiene neben dem Balken, Säule auf dem Schlitten, Ausleger quer über den Balken, Kamera
300 mm über der Oberseite, Laser 30° geneigt in Fahrtrichtung daneben (wie simulation/lichtschnitt.py).

Schwarzer Hintergrund (Jan 05.12.2026: die Modelle sind auf Oberflächen vor Schwarz trainiert): Der Balken liegt auf
zwei schwarzen Leisten auf einer matt schwarzen Platte. Jeder Kamerastrahl, der am Holz vorbeigeht, muss auf der
Platte landen (kamerabild, anteil_fremd).

Welt: x längs der Schiene, y quer (Balkenachse bei y = 0), z oben, mm. Ausgabe als GLB/USDZ (konstruktion/modell3d.py)
und als Bild (konstruktion/ansicht3d.py). Der gescannte Bereich der Oberseite ist nach dem Messfehler eingefärbt.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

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
    "schwarz": (0.04, 0.04, 0.045),
    "diffusor": (0.97, 0.97, 0.96),  # Opal-Abdeckung der LED-Leisten (Blender erkennt sie an dieser Farbe)
}


@dataclass(frozen=True)
class Anordnung:
    hoehe_oben: float = 750.0  # Oberseite des Balkens (Bezugshöhe)
    schiene_y: float = -300.0  # Schienenachse neben dem Balken
    schiene_z: float = 700.0  # Unterkante der Schiene
    schiene_start: float = -350.0  # Schienenanfang (Balkenanfang bei x = 0)
    boecke_schiene: tuple = (50.0, 2900.0)  # Böcke der Schiene ab Schienenanfang, außerhalb der schwarzen Platte
    schlitten_x: float = 1200.0  # wo der Schlitten im Bild steht
    leiste: float = 40.0  # schwarze Auflageleisten: Abstand Balkenunterseite zur Platte
    platte_dicke: float = 18.0  # Siebdruckplatte, matt schwarz gestrichen
    aussteifung: bool = True  # Säule 4040, große Gantry-Platte, Diagonalstreben 2020 (Jan 05.12.2026)
    licht: bool = True  # zwei LED-Leisten seitlich der Kamera (Jan 05.12.2026)
    led_laenge: float = 300.0  # LED-Leiste längs (x), Alu-Profil mit Opal-Abdeckung
    led_y: float = 230.0  # Abstand der Leisten von der Balkenachse
    led_hoehe: float = 170.0  # Höhe der Leisten über der höchsten Oberseite
    led_neigung: float = 50.0  # Leiste zur Mitte gekippt (0 = nach unten)


@dataclass(frozen=True)
class Hintergrund:
    """Schwarze Platte unter dem Balken, in Balkenkoordinaten (x ab Balkenanfang, y quer zur Mitte)."""

    x_von: float
    x_bis: float
    breite: float
    leiste: float  # Abstand Unterseite des Balkens zur Platte (Auflageleisten)


def hintergrund_mass(aufbau, laenge, tiefe_max, leiste=40.0, zugabe=20.0):
    """Kleinste Platte, die das ganze Sichtfeld füllt, wenn die Kamera über jeder Stelle des Balkens steht.

    tiefe_max: größtes Maß senkrecht zur oben liegenden Seite (beim Drehen wechselt es). Die Kamera bleibt
    aufbau.abstand über der Oberseite. Liefert Hintergrund und das Sichtfeld (quer, längs) auf der Platte."""
    from simulation import optik

    abstand = aufbau.abstand + tiefe_max + leiste
    quer, laengs = optik.sichtfeld(aufbau.kamera, abstand)
    return (Hintergrund(-laengs / 2 - zugabe, laenge + laengs / 2 + zugabe, quer + 2 * zugabe, leiste),
            (quer, laengs))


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


def profil(laenge, achse, liegend=True, art="20x40"):
    """V-Slot aus bd_warehouse (art 2040, 4040, 2020), von 0 bis laenge entlang achse. liegend: bei 2040 40
    waagerecht (bei "z": 40 in y)."""
    from bd_warehouse.open_builds import VSlotLinearRail
    from build123d import Pos, Rot

    teil = VSlotLinearRail(art, laenge)  # x ±10, y ±20, z 0..laenge
    if achse == "x":  # z -> x; liegend: 40 in y, 20 in z
        teil = Rot(0, 90, 0) * teil
    elif achse == "y":  # z -> y; liegend: 40 in x, 20 in z
        teil = Rot(90, 0, 0) * Rot(0, 0, 90) * teil
    bb = teil.bounding_box()
    unten = {"x": bb.min.X, "y": bb.min.Y, "z": bb.min.Z}[achse]
    return Pos(*[-unten if k == achse else 0.0 for k in "xyz"]) * teil


def strebe(von, bis, art="20x20"):
    """V-Slot-Profil (2020) als gerade Strebe von Punkt von nach Punkt bis (mm)."""
    from bd_warehouse.open_builds import VSlotLinearRail
    from build123d import Plane

    d = np.subtract(bis, von)
    laenge = float(np.linalg.norm(d))
    quer = (0, 0, 1) if abs(d[2]) < 0.9 * laenge else (1, 0, 0)
    ebene = Plane(origin=tuple(map(float, von)), x_dir=tuple(np.cross(quer, d)), z_dir=tuple(map(float, d)))
    return ebene.location * VSlotLinearRail(art, laenge)


def led_lagen(a: Anordnung):
    """LED-Leisten im Schlittensystem (Schlitten bei x = 0): [(mitte (x, y, z), Kippung um x in Grad)].
    Die Leuchtfläche zeigt nach unten und ist um led_neigung zur Balkenachse gekippt."""
    if not a.licht:
        return []
    z = a.hoehe_oben + a.led_hoehe
    return [((0.0, s * a.led_y, z), -s * a.led_neigung) for s in (-1, 1)]  # Kippung zur Mitte


def mechanik(netz: Netz, a: Anordnung, laengen: dict | None = None, hintergrund: Hintergrund | None = None,
             balken_hoehe: float = 180.0, schlitten: Netz | None = None):
    """Schiene, Unterbau, Schlitten, Säule, Ausleger, Kamera, Laser, Motor, Riemen, Auflage mit schwarzer Platte.

    laengen: dict, in das die Längen der Profilstücke aus dem vierten 1-m-Profil geschrieben werden.
    schlitten: eigenes Netz für alles, was mit dem Schlitten fährt (Blender-Szene), sonst alles in netz."""
    from bd_warehouse.open_builds import (CBeamGantryPlate, CBeamGantryPlateXLarge, LBracket, StepperMotor,
                                          XtremeSolidVWheel)
    from build123d import Box, Cylinder, Pos, Rot

    laengen = {} if laengen is None else laengen
    ys, zs = a.schiene_y, a.schiene_z
    # Holzunterbau unter der Schiene und zwei Böcke darunter
    netz.form(Pos(a.schiene_start + 1500, ys, zs - 30) * Box(3000, 100, 60), "holz")
    for x in a.boecke_schiene:
        netz.form(Pos(a.schiene_start + x, ys, (zs - 60) / 2) * Box(80, 80, zs - 60), "holz")
    # Schiene: drei Profile 2040, 40 breit liegend, Oberkante zs + 20
    for i in range(3):
        netz.form(Pos(a.schiene_start + 1000 * i, ys, zs + 10) * profil(999.5, "x"), "alu")
    ns = netz if schlitten is None else schlitten
    # Schlitten: Gantry-Platte oben, vier Rollen in den seitlichen Nuten des 40er Profils
    xs = a.schlitten_x
    platte_z = zs + 20 + 8
    ns.form(Pos(xs, ys, platte_z) * (CBeamGantryPlateXLarge() if a.aussteifung else CBeamGantryPlate()), "alu_dunkel")
    for dx in (-28, 28):
        for dy in (-1, 1):
            ns.form(Pos(xs + dx, ys + dy * (20 + 11.95 - 2.5), zs + 10) * XtremeSolidVWheel(), "kunststoff")
            ns.form(Pos(xs + dx, ys + dy * (20 + 11.95 - 2.5), (zs + 10 + platte_z) / 2) *
                      Cylinder(2.5, platte_z - zs - 10), "alu")
    # Säule (senkrecht), Ausleger (quer über den Balken), darunter ein Längsstück für Kamera und Laser
    kamera_z = a.hoehe_oben + 300.0
    arm_z = kamera_z + 34 + 2 + 4 + 20 + 10  # Objektiv, Platine, Montageplatte, Längsstück, halber Ausleger
    saeule_l = arm_z + 10 - (platte_z + 6)
    ns.form(Pos(xs, ys, platte_z + 6) * profil(saeule_l, "z", art="40x40" if a.aussteifung else "20x40"), "alu")
    arm_l = -ys + 30
    ns.form(Pos(xs, ys + 20, arm_z) * profil(arm_l, "y"), "alu")
    # OpenBuilds-Winkel: Säule auf der Platte, Ausleger an der Säule
    for dx, drehung in ((-10, 180), (10, 0)):
        ns.form(Pos(xs + dx, ys, platte_z + 6) * Rot(0, 0, drehung) * LBracket(), "alu_dunkel")
    ns.form(Pos(xs - 10, ys + 20, arm_z - 10) * Rot(0, 180, 90) * LBracket(), "alu_dunkel")
    winkel = 30.0
    sx, cz = math.sin(math.radians(winkel)), math.cos(math.radians(winkel))
    platte_unten = arm_z - 10 - 20 - 4
    laser_z = platte_unten - 3 - 45 * cz  # Austritt unten; die Laserebene trifft die Oberseite unter der Kamera
    quelle_x = xs + (laser_z - a.hoehe_oben) * math.tan(math.radians(winkel))
    laengs_von, laengs_bis = xs - 40, quelle_x + 45 * sx + 40
    ns.form(Pos(laengs_von, 0, arm_z - 20) * profil(laengs_bis - laengs_von, "x"), "alu")
    # Kamera: Montageplatte unter dem Längsstück, Platine, Objektiv nach unten
    ns.form(Pos(xs, 0, platte_unten + 2) * Box(76, 38, 4), "alu")
    ns.form(Pos(xs, 0, kamera_z + 34 + 1) * Box(38, 38, 2), "platine")
    ns.form(Pos(xs, 0, kamera_z + 17) * Cylinder(15, 34), "kunststoff")
    # Laser, um 30° in Fahrtrichtung geneigt
    ns.form(Pos(quelle_x + 22.5 * sx, 0, laser_z + 22.5 * cz) * Rot(0, winkel, 0) * Cylinder(6, 45), "laser")
    ns.form(Pos(quelle_x + 45 * sx, 0, platte_unten + 2) * Box(76, 38, 4), "alu")
    ns.form(Pos(quelle_x + 45 * sx, 0, (platte_unten + laser_z + 45 * cz) / 2) *
              Box(14, 20, max(platte_unten - laser_z - 45 * cz, 1.0)), "alu_dunkel")
    laengen["saeule"], laengen["ausleger"], laengen["laengs"] = saeule_l, arm_l, laengs_bis - laengs_von
    if a.aussteifung:
        # Dreieck Säule/Ausleger (2020, 45°, unter dem Ausleger) und zwei Streben von der Platte in Fahrtrichtung
        fuss = platte_z + 6
        ns.form(strebe((xs, ys + 20, arm_z - 10 - 160), (xs, ys + 20 + 160, arm_z - 10)), "alu")
        for sx_ in (-1, 1):
            ns.form(strebe((xs + sx_ * 55, ys, fuss + 10), (xs + sx_ * 20, ys, fuss + 140)), "alu")
        laengen["streben_2020"] = 160 * math.sqrt(2) + 2 * math.hypot(35, 130)
    # LED-Leisten: Querträger 2020 hinter der Kamera (vom Laser weg), Hänger, Leiste mit Opal-Abdeckung
    leds = led_lagen(a)
    if leds:
        quer_x = xs - 45
        quer_z = platte_unten - 10
        ns.form(strebe((quer_x, -a.led_y - 10, quer_z), (quer_x, a.led_y + 10, quer_z)), "alu")
        for (lx, ly, lz), kipp in leds:
            ns.form(strebe((quer_x, ly, quer_z - 10), (quer_x, ly, lz + 15)), "alu")
            ns.form(Pos(xs + lx, ly, lz) * Rot(kipp, 0, 0) * Box(a.led_laenge, 22, 12), "alu_dunkel")
            ns.form(Pos(xs + lx, ly, lz) * Rot(kipp, 0, 0) * Pos(0, 0, -6.5) * Box(a.led_laenge - 4, 18, 1.0),
                    "diffusor")
        laengen["led_traeger_2020"] = 2 * a.led_y + 20 + 2 * (quer_z - leds[0][0][2] - 25)
    # Motor am Schienenanfang (Welle nach oben), Umlenkung am Ende, Riemen obenauf
    x0, x1 = a.schiene_start - 30, a.schiene_start + 3030
    netz.form(Pos(x0, ys, zs + 20) * StepperMotor("Nema17", 40), "motor")
    netz.form(Pos(x0, ys, zs + 36) * Cylinder(8, 16), "alu")
    netz.form(Pos(x1, ys, zs + 36) * Cylinder(8, 16), "alu")
    netz.form(Pos((x0 + x1) / 2, ys, zs + 44.5) * Box(x1 - x0, 6, 1.4), "kunststoff")
    # Auflage: matt schwarze Platte, darauf zwei schwarze Leisten, darauf der Balken; Böcke unter der Platte
    if hintergrund is not None:
        h = hintergrund
        platte_oben = a.hoehe_oben - balken_hoehe - h.leiste
        mitte_x, laenge_p = (h.x_von + h.x_bis) / 2, h.x_bis - h.x_von
        netz.form(Pos(mitte_x, 0, platte_oben - a.platte_dicke / 2) * Box(laenge_p, h.breite, a.platte_dicke), "schwarz")
        for x in (h.x_von + 0.15 * laenge_p, h.x_bis - 0.15 * laenge_p):
            netz.form(Pos(x, 0, platte_oben + h.leiste / 2) * Box(60, 150, h.leiste), "schwarz")
            hoch = platte_oben - a.platte_dicke
            netz.form(Pos(x, 0, hoch / 2) * Box(80, h.breite - 100, hoch), "holz")
    return laser_z, quelle_x


def kamerabild(aufbau, balken: Balken, hintergrund: Hintergrund, xs, pixel=(203, 152)):
    """Was die Kamera über xs sieht, je Strahl: 0 Holz, 1 schwarze Platte, 2 anderes (nicht schwarz).

    Lochkamera aufbau.abstand über der Sollage der Oberseite, hochkant (lange Sensorseite quer). Der Balken kommt aus
    balken.flaeche (mit Krümmung, Verdrehung, Baumkante); was am Holz vorbeigeht, fällt auf die Platte oder daneben.
    Geht ein Strahl neben einer Seite vorbei, trifft er die senkrechte Nachbarseite nicht, weil die Strahlen nach
    außen laufen (Kamera über der Mitte); bei großer Schräglage kann das anders sein, dann zählt der Strahl als Holz,
    wenn er die Fläche unterhalb noch trifft."""
    k = aufbau.kamera
    nu, nx = pixel
    quer, laengs = k.sensor_x / k.brennweite, k.sensor_y / k.brennweite  # Steigung je Sensorkante
    su = (np.arange(nu) + 0.5) / nu - 0.5
    sx = (np.arange(nx) + 0.5) / nx - 0.5
    du, dx = np.meshgrid(su * quer, sx * laengs, indexing="ij")
    D = aufbau.abstand
    w = np.zeros_like(du)
    getroffen = np.zeros(du.shape, dtype=bool)
    for _ in range(20):  # Fixpunkt: Strahl trifft die Oberfläche bei Tiefe D - w
        t = D - np.nan_to_num(w, nan=0.0)
        neu = balken.flaeche(xs + dx * t, du * t)
        getroffen |= np.isfinite(neu)
        w = np.where(np.isfinite(neu), neu, w)
    # Liegt der Strahl auf irgendeiner Tiefe der Iteration über dem Holz, trifft er es (er läuft nach außen und
    # unten; an der Baumkante springt der Fixpunkt sonst zwischen Holz und daneben)
    holz = getroffen
    t = D + 2 * balken.oben_halbe() + hintergrund.leiste
    xb, ub = xs + dx * t, du * t
    platte = (xb >= hintergrund.x_von) & (xb <= hintergrund.x_bis) & (np.abs(ub) <= hintergrund.breite / 2)
    return np.where(holz, 0, np.where(platte, 1, 2))


def kamerabild_png(bild, skala=4):
    """Kamerabild als PIL-Bild: Holz braun, Platte schwarz, anderes rot. Längs nach rechts, quer nach unten."""
    from PIL import Image

    farben = np.array([FARBEN["balken"], (0.0, 0.0, 0.0), (0.9, 0.1, 0.1)])
    rgb = (farben[bild] * 255).astype(np.uint8)
    return Image.fromarray(rgb).resize((bild.shape[1] * skala, bild.shape[0] * skala), Image.Resampling.NEAREST)


def anteil_fremd(aufbau, balken: Balken, hintergrund: Hintergrund, schritt=50.0, pixel=(101, 76)):
    """Größter Anteil nicht schwarzer Bildpunkte (weder Holz noch Platte) über alle Kamerastände von 0 bis Länge."""
    staende = np.arange(0.0, balken.laenge + 1e-9, schritt)
    return max(float(np.mean(kamerabild(aufbau, balken, hintergrund, x, pixel) == 2)) for x in staende)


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


def bauen(balken: Balken, punkte, aufbau=None, a: Anordnung | None = None, laengen: dict | None = None,
          hintergrund: Hintergrund | None = None):
    """Ganzes Modell: (punkte, dreiecke, farben). laengen bekommt die Längen von Säule, Ausleger, Längsstück.
    Ohne hintergrund wird die Platte für diesen Balken gerechnet (größtes Maß beim Drehen)."""
    a = a or Anordnung()
    aufbau = aufbau or ls.Aufbau()
    if hintergrund is None:
        hintergrund = hintergrund_mass(aufbau, balken.laenge, max(balken.seite, balken.tiefe), a.leiste)[0]
    netz = Netz()
    laser_z, quelle_x = mechanik(netz, a, laengen, hintergrund, 2 * balken.oben_halbe())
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
    a_mod = Anordnung()
    p, d, f = bauen(b, punkte, a, a_mod, laengen=laengen)
    summe = laengen["ausleger"] + laengen["laengs"] + (0 if a_mod.aussteifung else laengen["saeule"])
    print(f"viertes Profil 2040: Ausleger {laengen['ausleger']:.0f} + Längsstück {laengen['laengs']:.0f}"
          + ("" if a_mod.aussteifung else f" + Säule {laengen['saeule']:.0f}") + f" = {summe:.0f} mm (1000 mm)")
    if a_mod.aussteifung:
        print(f"Säule 4040: {laengen['saeule']:.0f} mm; 2020 für Streben und LED-Träger: "
              f"{laengen.get('streben_2020', 0) + laengen.get('led_traeger_2020', 0):.0f} mm")
    dateien = modell3d.schreiben(p, d, f, ziel / "scanner-linearfuehrung")
    for name, (richtung, aus) in ANSICHTEN.items():
        datei = ziel / f"{name}.png"
        bildchen = bild(p, d, f, richtung, aus)
        ansicht3d.beschriften(bildchen, "Oberseite nach Messfehler (nach Referenzfahrt): blau 0,3 mm zu tief, weiß "
                              "richtig, rot 0,3 mm zu hoch · Mechanik wie Ebene 2, Spiel 0,1°").save(datei, optimize=True)
        dateien.append(datei)
    # Kamerabilder am Balkenanfang: richtige Platte, und eine längs halbierte Siebdruckplatte bei 2,5 m Balken
    platte = hintergrund_mass(a, b.laenge, max(b.seite, b.tiefe))[0]
    print(f"schwarze Platte: {platte.x_bis - platte.x_von:.0f} x {platte.breite:.0f} mm, "
          f"fremd höchstens {anteil_fremd(a, b, platte):.1%}")
    from PIL import Image

    lang = Balken(laenge=2500, drehung_lage=90)
    halb = Hintergrund(0.0, 2500.0, 625.0, 40.0)
    bilder = [kamerabild_png(kamerabild(a, replace(b, drehung_lage=90), platte, 0.0)),
              kamerabild_png(kamerabild(a, lang, halb, 0.0))]
    neu = Image.new("RGB", (bilder[0].width * 2 + 40, bilder[0].height), "white")
    neu.paste(bilder[0], (0, 0))
    neu.paste(bilder[1], (bilder[0].width + 40, 0))
    datei = ziel / "kamerabild-anfang.png"
    ansicht3d.beschriften(neu, "Kamera am Balkenanfang. Links: Platte nach Sichtfeld. Rechts: 2,5 m auf "
                          "halber Siebdruckplatte. Rot = nicht schwarz").save(datei)
    dateien.append(datei)
    for datei in dateien:
        print(datei)
    return dateien


if __name__ == "__main__":
    main()
