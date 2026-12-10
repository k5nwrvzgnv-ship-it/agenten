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

Bauformen (Anordnung.bauform, Jan 08.12.2026, Vergleich docs/konstruktion/vergleich-seite-portal.md):
- "galgen": eine Schiene neben dem Balken, Säule und Ausleger über den Balken (Henris Skizze, oben beschrieben).
- "portal": je eine Schiene links und rechts, auf jedem Schlitten eine Säule, oben eine Traverse, ein oder zwei Motoren.
- "seite": Kamera, Laser und Licht schauen waagerecht auf die Seitenfläche, eine Schiene davor, kurze Säule, kein
  Ausleger.
  Kopf beider (Jan 08.12.2026, _kopf_rahmen): Handy direkt unter dem Träger (Traverse bzw. Säule), darum ein
  Lichtrahmen 2020 mit den Panels und vorn dem Laser, getragen von zwei Kopfstreben, die beim Portal zugleich
  Säulen und Traverse aussteifen. Dahinter eine Wand aus Molton auf einem Lattenrahmen statt der Platte, der Balken liegt auf zwei schwarzen
  Klötzen und an zwei schwarzen Abstandsleisten an der Wand.
Gerechnet wird immer im Scanrahmen: gescannte Fläche oben (+z), Kamera darüber, wie lichtschnitt.py. Bei "seite" ist
das die um 90° um x gekippte Welt (rahmen, in_welt, aus_welt); Optik, Laser und Ablauf bleiben dadurch gleich.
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
    "handy": (0.16, 0.17, 0.19),
    "magsafe": (0.80, 0.81, 0.83),
    "druck": (0.20, 0.36, 0.62),  # 3D-Druckteil (Halter)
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
    aussteifung: bool = True  # Fachwerk: zwei Säulen 2040, Streben 2020 als Pyramide unter und über dem Ausleger
    saeulen_abstand: float = 100.0  # Achsabstand der beiden Säulen in Fahrtrichtung (große Gantry-Platte 125)
    licht: bool = True  # zwei LED-Leisten seitlich der Kamera (Jan 05.12.2026)
    # Die zwei dimmbaren Panels der Fotobox (Jan 08.12.2026: „die müssen längs zum Balken“): Länge und Breite
    # angenommen (Box 60 cm, Panel etwa 1:12), nicht nachgemessen; Stromversorgung USB-C PD.
    led_laenge: float = 500.0
    led_breite: float = 40.0
    led_quer: bool = False  # True: Leisten quer über dem Balken vor und hinter der Kamera (06.12.), False: längs daneben
    led_x: float = 220.0  # quer: Abstand der Leisten von der Kamera in Fahrtrichtung (hinter dem Laser)
    # Streiflicht (Jan 08.12.2026 „alle Winkel optimal“, Rechnung streiflicht): 15° Erhebung zur Flächenmitte,
    # auf einer 240er Fläche überall 10 bis 25°; dafür mindestens 283 seitlich, gewählt 300 seitlich und 80 hoch
    led_y: float = 300.0  # seitlich: Abstand der Leisten von der Flächenmitte
    led_hoehe: float = 80.0  # Höhe der Leisten über der gescannten Fläche
    led_neigung: float | None = None  # Kippung zur Mitte (0 = nach unten); None: genau auf die Flächenmitte
    laserwinkel: float = 45.0  # Laserebene gegen die Kameraachse (Rechnung in laser_faecher und STATUS)
    bauform: str = "galgen"  # "galgen", "portal" oder "seite" (siehe oben)
    portal_y: float = 460.0  # Portal: Schienenachsen bei y = ±portal_y (Rollen außerhalb der schwarzen Platte)
    hoehe_max: float = 240.0  # größtes Balkenmaß: Säulen des Portals reichen für die Traverse bis dorthin
    wand_y: float = 280.0  # Seite: Moltonwand hinter der gescannten Fläche (größtes Maß 240 plus 40)
    motoren: int = 2  # Portal: 2 = je Schiene ein Motor (gleiche Schrittpulse), 1 = nur eine Seite angetrieben
    mitte_seite: float = 650.0  # Seite: Höhe der Balkenachse über dem Boden in der Welt
    schiene_tiefer: float = 400.0  # Seite: Unterkante der Schiene unter der Kameraachse (Platz für das untere Panel)
    # Portal und Seite (Jan 08.12.2026 „aussteifung ist gleich anbringung für das licht“): Lichtrahmen aus 2020 um
    # den Blick der Kamera, Achse rahmen_hoehe über der Fläche; die Panels hängen an den Holmen, der Laser an der
    # Brücke vorn. Die Kopfstreben tragen den Rahmen und steifen zugleich das Portal aus (_kopf_rahmen).
    rahmen_hoehe: float = 140.0
    handy: bool = True  # iPhone auf MagSafe-Halter statt HQ Camera (Jan 08.12.2026)


BAUFORMEN = ("galgen", "portal", "seite")


def rahmen(a: Anordnung):
    """(R, L): Scanrahmen nach Welt, welt = R @ p + L. Bei "seite" um +90° um x gekippt: die gescannte Fläche
    (Scanrahmen oben, z = hoehe_oben) steht in der Welt senkrecht bei y = 0, die Kamera bei y < 0, die Wand bei
    y > 0, die Balkenachse auf mitte_seite. Sonst Einheit."""
    if a.bauform == "seite":
        return np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]]), np.array([0.0, a.hoehe_oben, a.mitte_seite])
    return np.eye(3), np.zeros(3)


def in_welt(a: Anordnung, p):
    r, ort = rahmen(a)
    return np.asarray(p, float) @ r.T + ort


def aus_welt(a: Anordnung, q):
    r, ort = rahmen(a)
    return (np.asarray(q, float) - ort) @ r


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


def hintergrund_fuer(a: Anordnung, aufbau, laenge, hoch):
    """Platte bzw. Wand für die Bauform: galgen nach dem Balken (hoch = größtes Maß), portal für hoehe_max (die
    Platte liegt fest, die Traverse wird verstellt), seite für die feste Wand wand_y hinter der Fläche."""
    if a.bauform == "seite":
        return hintergrund_mass(aufbau, laenge, a.wand_y, 0.0)[0]
    if a.bauform == "portal":
        hoch = max(hoch, a.hoehe_max)
    return hintergrund_mass(aufbau, laenge, hoch, a.leiste)[0]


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


class Abgebildet:
    """Schreibt in ein anderes Netz und bildet die Punkte vorher ab (z. B. Welt nach Scanrahmen)."""

    def __init__(self, ziel, abbildung):
        self.ziel, self.abbildung = ziel, abbildung

    def dazu(self, punkte, dreiecke, farbe):
        self.ziel.dazu(self.abbildung(np.asarray(punkte, float)), dreiecke, farbe)

    form = Netz.form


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
    """LED-Leisten im Schlittensystem (Schlitten bei x = 0): [(mitte (x, y, z), Kippung um x, Drehung um z)] in
    Grad. Die Leiste liegt zuerst längs (x), wird um x gekippt und dann um z gedreht (quer: 90°). Die Leuchtfläche
    zeigt nach unten und ist um led_neigung zur Kamera hin gekippt."""
    if not a.licht:
        return []
    z = a.hoehe_oben + a.led_hoehe
    if a.led_quer:
        k = a.led_neigung if a.led_neigung is not None else math.degrees(math.atan2(a.led_x, a.led_hoehe))
        return [((s * a.led_x, 0.0, z), s * k, 90.0) for s in (-1, 1)]
    k = a.led_neigung if a.led_neigung is not None else math.degrees(math.atan2(a.led_y, a.led_hoehe))
    return [((0.0, s * a.led_y, z), -s * k, 0.0) for s in (-1, 1)]


def streiflicht(a: Anordnung, breite=240.0):
    """Erhebung des Lichts über der Fläche in Grad (nah, mitte, fern) für eine Leiste längs: am nahen Rand, in der
    Mitte und am fernen Rand einer Fläche der Breite breite (quer). Kleine Erhebung = Streiflicht, Risse werfen
    Schatten; zu flach wird die Fläche dunkel und ungleich."""
    y, h = a.led_y, a.led_hoehe
    return tuple(math.degrees(math.atan2(h, y - u)) for u in (breite / 2, 0.0, -breite / 2))


def laser_faecher(a: Anordnung, breite=240.0, rand=20.0):
    """Nötiger Fächerwinkel des Linienlasers in Grad, damit die Linie die Fläche plus rand je Seite überdeckt.
    Die Quelle steht laser_abstand vor der Fläche entlang der geneigten Ebene."""
    d = laser_abstand(a)
    return 2 * math.degrees(math.atan((breite / 2 + rand) / d))


def laser_abstand(a: Anordnung):
    """Weg von der Laseröffnung zur Fläche in der Laserebene (mm)."""
    hoehe = _laser_z(a) - a.hoehe_oben
    return hoehe / math.cos(math.radians(a.laserwinkel))


def _laser_z(a: Anordnung):
    """Austritt des Lasers im Scanrahmen (galgen wie _kopf, portal und seite wie _kopf_rahmen)."""
    cz = math.cos(math.radians(a.laserwinkel))
    if a.bauform in ("portal", "seite"):
        return a.hoehe_oben + a.rahmen_hoehe - (LASER_LANG + LASER_KLEMME) * cz
    return _arm_z(a) - 10 - 20 - 4 - 3 - 45 * cz


def _schiene(netz, ns, a: Anordnung, ys, zs, xs, motor=True, xlarge=False):
    """Holzträger mit zwei Böcken, Schiene aus drei Profilen 2040 (40 waagerecht, Unterkante zs), Schlitten bei xs
    (Gantry-Platte obenauf, vier Rollen in den seitlichen Nuten), Motor oder nur Umlenkung am Anfang, Riemen.
    Koordinaten wie die Welt der Bauform. Liefert die Oberkante der Gantry-Platte."""
    from bd_warehouse.open_builds import CBeamGantryPlate, CBeamGantryPlateXLarge, StepperMotor, XtremeSolidVWheel
    from build123d import Box, Cylinder, Pos

    netz.form(Pos(a.schiene_start + 1500, ys, zs - 30) * Box(3000, 100, 60), "holz")
    for x in a.boecke_schiene:
        netz.form(Pos(a.schiene_start + x, ys, (zs - 60) / 2) * Box(80, 80, zs - 60), "holz")
    for i in range(3):
        netz.form(Pos(a.schiene_start + 1000 * i, ys, zs + 10) * profil(999.5, "x"), "alu")
    platte_z = zs + 20 + 8
    ns.form(Pos(xs, ys, platte_z) * (CBeamGantryPlateXLarge() if xlarge else CBeamGantryPlate()), "alu_dunkel")
    for dx in (-28, 28):
        for dy in (-1, 1):
            ns.form(Pos(xs + dx, ys + dy * (20 + 11.95 - 2.5), zs + 10) * XtremeSolidVWheel(), "kunststoff")
            ns.form(Pos(xs + dx, ys + dy * (20 + 11.95 - 2.5), (zs + 10 + platte_z) / 2) *
                    Cylinder(2.5, platte_z - zs - 10), "alu")
    x0, x1 = a.schiene_start - 30, a.schiene_start + 3030
    if motor:
        netz.form(Pos(x0, ys, zs + 20) * StepperMotor("Nema17", 40), "motor")
    else:
        netz.form(Pos(x0, ys, zs + 26) * Box(30, 40, 12), "alu_dunkel")  # Lagerbock der Umlenkung
    netz.form(Pos(x0, ys, zs + 36) * Cylinder(8, 16), "alu")
    netz.form(Pos(x1, ys, zs + 36) * Cylinder(8, 16), "alu")
    netz.form(Pos((x0 + x1) / 2, ys, zs + 44.5) * Box(x1 - x0, 6, 1.4), "kunststoff")
    return platte_z


def _fuss(ns, x, y, fuss):
    """Zwei Winkel am Fuß einer Säule (vorn und hinten in Fahrtrichtung)."""
    from bd_warehouse.open_builds import LBracket
    from build123d import Pos, Rot

    for dx, drehung in ((-10, 180), (10, 0)):
        ns.form(Pos(x + dx, y, fuss) * Rot(0, 0, drehung) * LBracket(), "alu_dunkel")


def _arm_z(a: Anordnung):
    """Achshöhe des Auslegers bzw. der Traverse im Scanrahmen: Kamera 300 über der Oberseite, darüber Objektiv,
    Platine, Montageplatte, Längsstück, halbes Profil."""
    return a.hoehe_oben + 300.0 + 34 + 2 + 4 + 20 + 10


# iPhone 16 (Apple: 147,6 x 71,6 x 7,8 mm). Lage der Hauptkamera geschätzt: Linsenmitte etwa 20 mm von der oberen
# und 20 mm von der seitlichen Kante. MagSafe-Halter (Portal, Seite: Kaufteil, Vorschlag InLine 48092D mit
# 1/4"-Gewinde) Ø 56 x 6 angenommen, Maße nicht gefunden.
HANDY = (147.6, 71.6, 7.8)
HANDY_LINSE = (20.0, 20.0)
PUCK = (28.0, 6.0)


def handy_lage(xs, kamera_z):
    """Mitte des Handys (x, y, z) im Scanrahmen, wenn die Linse bei (xs, 0, kamera_z) nach unten schaut. Lange Seite
    quer (y), Linse am Ende bei +y, Rückseite unten 2 mm über der Linse (Kamerabuckel)."""
    lang, breit, dick = HANDY
    oben, seite = HANDY_LINSE
    return xs - (breit / 2 - seite), -(lang / 2 - oben), kamera_z + 2 + dick / 2


def handy_halter(ns, xs, kamera_z, platte_unten):
    """MagSafe-Halter: Das Handy liegt mit der Rückseite (Kamera, MagSafe) nach unten auf einem Puck. Der Puck sitzt
    auf einer Konsole (3D-Druck), die an einer senkrechten Wange neben dem Handy vom Längsstück herabhängt. Die
    Linse bleibt frei: Konsole und Puck enden weit außerhalb des Bildkegels (test_handy_linse_frei)."""
    from build123d import Box, Cylinder, Pos

    lang, breit, dick = HANDY
    hx, hy, hz = handy_lage(xs, kamera_z)
    r, h = PUCK
    rueck = kamera_z + 2
    ns.form(Pos(hx, hy, hz) * Box(breit, lang, dick), "handy")
    ns.form(Pos(xs, 0, kamera_z + 1) * Cylinder(8, 2), "kunststoff")  # Kamerabuckel
    ns.form(Pos(hx, hy, rueck - h / 2) * Cylinder(r, h), "magsafe")
    konsole_von, konsole_bis = hy - r - 30, hy + r + 4  # y, Linse bei y = 0 bleibt frei
    unten = rueck - h - 4
    wange_x = hx - breit / 2 - 4
    ns.form(Pos((wange_x - 3 + hx + r + 6) / 2, (konsole_von + konsole_bis) / 2, unten + 2) *
            Box(hx + r + 6 - wange_x + 3, konsole_bis - konsole_von, 4), "druck")
    # Wange links neben dem Handy, von der Konsole bis unter das Längsstück, dort eine Platte zum Anschrauben
    ns.form(Pos(wange_x - 1.5, (konsole_von + 20) / 2, (unten + platte_unten) / 2) *
            Box(5, 20 - konsole_von, platte_unten - unten), "druck")
    ns.form(Pos(wange_x + 20, 0, platte_unten + 2) * Box(50, 38, 4), "druck")


def _kopf(ns, a: Anordnung, xs, laengen):
    """Nur galgen (Portal und Seite: _kopf_rahmen). Was im Scanrahmen unter dem Ausleger hängt: Längsstück 2040
    längs, Kamera nach unten, Laser 30° in Fahrtrichtung geneigt, LED-Leisten an Hängern 2020. Liefert
    (laser_z, quelle_x)."""
    from build123d import Box, Cylinder, Pos, Rot

    kamera_z = a.hoehe_oben + 300.0
    arm_z = _arm_z(a)
    leds = led_lagen(a)
    winkel = a.laserwinkel
    sx, cz = math.sin(math.radians(winkel)), math.cos(math.radians(winkel))
    platte_unten = arm_z - 10 - 20 - 4
    laser_z = platte_unten - 3 - 45 * cz  # Austritt unten; die Laserebene trifft die Oberseite unter der Kamera
    quelle_x = xs + (laser_z - a.hoehe_oben) * math.tan(math.radians(winkel))
    laengs_von, laengs_bis = xs - 40, quelle_x + 45 * sx + 40
    if leds and a.led_quer:  # Längsstück trägt die queren Leisten an beiden Enden
        laengs_von = min(laengs_von, xs - a.led_x - 15)
        laengs_bis = max(laengs_bis, xs + a.led_x + 15)
    ns.form(Pos(laengs_von, 0, arm_z - 20) * profil(laengs_bis - laengs_von, "x"), "alu")
    if a.handy:
        handy_halter(ns, xs, kamera_z, platte_unten)
    else:
        # Kamera: Montageplatte unter dem Längsstück, Platine, Objektiv nach unten
        ns.form(Pos(xs, 0, platte_unten + 2) * Box(76, 38, 4), "alu")
        ns.form(Pos(xs, 0, kamera_z + 34 + 1) * Box(38, 38, 2), "platine")
        ns.form(Pos(xs, 0, kamera_z + 17) * Cylinder(15, 34), "kunststoff")
    # Laser, um 30° in Fahrtrichtung geneigt
    ns.form(Pos(quelle_x + 22.5 * sx, 0, laser_z + 22.5 * cz) * Rot(0, winkel, 0) * Cylinder(6, 45), "laser")
    ns.form(Pos(quelle_x + 45 * sx, 0, platte_unten + 2) * Box(76, 38, 4), "alu")
    ns.form(Pos(quelle_x + 45 * sx, 0, (platte_unten + laser_z + 45 * cz) / 2) *
            Box(14, 20, max(platte_unten - laser_z - 45 * cz, 1.0)), "alu_dunkel")
    laengen["laengs"] = laengs_bis - laengs_von
    # LED-Leisten: je ein Hänger 2020 (quer: vom Ende des Längsstücks, seitlich: vom Ausleger), Opal-Abdeckung
    if leds:
        oben = arm_z - 30 if a.led_quer else arm_z - 10
        for (lx, ly, lz), kipp, dreh in leds:
            ns.form(strebe((xs + lx, ly, oben), (xs + lx, ly, lz + 15)), "alu")
            lage = Pos(xs + lx, ly, lz) * Rot(0, 0, dreh) * Rot(kipp, 0, 0)
            ns.form(lage * Box(a.led_laenge, a.led_breite, 12), "alu_dunkel")
            ns.form(lage * Pos(0, 0, -6.5) * Box(a.led_laenge - 4, a.led_breite - 4, 1.0), "diffusor")
        laengen["led_traeger_2020"] = 2 * (oben - leds[0][0][2] - 15)
    return laser_z, quelle_x


LASER_LANG = 45.0  # Linienlaser Ø 12 x 45
LASER_KLEMME = 14.0  # hinteres Laserende bis Achse der Brücke: Klemme 4 (3D-Druck) plus halbes Profil 2020


def quader(von, bis, breite, dicke):
    """Quader von Punkt von nach Punkt bis (Länge), quer breite x dicke (wie strebe, für Druckteile)."""
    from build123d import Box, Plane, Pos

    d = np.subtract(bis, von)
    laenge = float(np.linalg.norm(d))
    quer = (0, 0, 1) if abs(d[2]) < 0.9 * laenge else (1, 0, 0)
    ebene = Plane(origin=tuple(map(float, von)), x_dir=tuple(np.cross(quer, d)), z_dir=tuple(map(float, d)))
    return ebene.location * Pos(0, 0, laenge / 2) * Box(breite, dicke, laenge)


def traeger_unten(a: Anordnung):
    """Portal und Seite: Unterseite des Trägers im Scanrahmen (Portal Traverse, Seite Säule), 6 mm über dem Handy.
    Das Handy hängt direkt darunter, ein Längsstück gibt es nicht mehr."""
    return a.hoehe_oben + 300.0 + 2 + HANDY[2] + 6


def lichtrahmen(a: Anordnung):
    """Maße des Lichtrahmens im Scanrahmen (Schlitten bei x = 0), reine Rechnung für _kopf_rahmen und die Tests.

    Zwei Holme 2020 längs bei y = ±holm_y, Achse rahmen_hoehe über der Fläche, vorn verbunden durch die Brücke 2020
    quer. Der Laser hängt mit einer Klemme vorn an der Brücke und zeigt unter laserwinkel auf die Linie unter der
    Kamera: Er sitzt so weit vor der Kamera, wie er hoch ist (bei 45°), und damit nur knapp 100 mm vor und über der
    Fläche statt 300 neben dem Handy. Die Kopfstreben laufen unter 45° vom Träger nach außen und liegen mit der
    Kante auf den Holmen (Achsabstand 20)."""
    w = math.radians(a.laserwinkel)
    rz = a.hoehe_oben + a.rahmen_hoehe
    laser_z = _laser_z(a)
    laser_x = (laser_z - a.hoehe_oben) * math.tan(w)
    bruecke_x = laser_x + (LASER_LANG + LASER_KLEMME) * math.sin(w)
    holm_y = a.led_y + 10
    knoten_z = rz + 20 * math.sqrt(2)
    oben = traeger_unten(a)
    return {"rahmen_z": rz, "holm_y": holm_y, "holm_von": -a.led_laenge / 2 + 30, "holm_bis": bruecke_x - 10,
            "bruecke_x": bruecke_x, "laser_x": laser_x, "laser_z": laser_z, "knoten_z": knoten_z,
            "strebe_y": holm_y - (oben - knoten_z), "oben": oben}


def kopfstreben(a: Anordnung):
    """Kopfstreben 2020 im Scanrahmen (Schlitten bei x = 0) als [(von, bis)]: von der Unterseite des Trägers unter
    45° nach außen über die Holme. Portal: weiter bis an die Säule, so entsteht je Ecke das Dreieck Säule, Traverse,
    Strebe (Aussteifung quer), und dieselbe Strebe trägt den Lichtrahmen. Seite: bis knapp hinter den Holm."""
    g = lichtrahmen(a)
    hy, kz = g["holm_y"], g["knoten_z"]
    aussen = a.portal_y - 20 if a.bauform == "portal" else hy + 20
    return [((0.0, s * g["strebe_y"], g["oben"]), (0.0, s * aussen, kz - (aussen - hy))) for s in (-1, 1)]


def handy_winkel(ns, xs, kamera_z, oben):
    """Handy am Träger: Ein Winkel (3D-Druck) hängt am fernen Ende des Handys vom Träger herab und greift als Zunge
    unter das Handy. Auf der Zunge sitzt der MagSafe-Halter (Kaufteil mit 1/4"-Gewinde, eine Schraube von unten).
    Das Handy liegt mit dem Rücken (Kamera, MagSafe) nach unten auf dem Halter; die Zunge endet vor der Linse
    (test_kopf_linse_frei)."""
    from build123d import Box, Cylinder, Pos

    lang, breit, dick = HANDY
    hx, hy, hz = handy_lage(xs, kamera_z)
    r, h = PUCK
    rueck = kamera_z + 2
    ns.form(Pos(hx, hy, hz) * Box(breit, lang, dick), "handy")
    ns.form(Pos(xs, 0, kamera_z + 1) * Cylinder(8, 2), "kunststoff")  # Kamerabuckel
    ns.form(Pos(hx, hy, rueck - h / 2) * Cylinder(r, h), "magsafe")
    unten = rueck - h - 4
    ende = hy - lang / 2 - 2  # 2 mm Luft am Ende des Handys
    zunge_bis = hy + r + 4
    ns.form(Pos(hx, (ende - 5 + zunge_bis) / 2, unten + 2) * Box(40, zunge_bis - ende + 5, 4), "druck")
    ns.form(Pos(hx, ende - 2.5, (unten + oben) / 2) * Box(40, 5, oben - unten), "druck")
    ns.form(Pos(hx, ende + 15, oben - 2) * Box(40, 40, 4), "druck")  # Lasche unter dem Träger, zwei Nutensteine


def _kopf_rahmen(ns, a: Anordnung, xs, laengen):
    """Kopf von Portal und Seite im Scanrahmen: Lichtrahmen (Holme, Brücke), Panels in Klemmen unter den Holmen,
    Laser an der Brücke, Handy im Winkel unter dem Träger. Die Kopfstreben baut _portal bzw. _seite. Liefert
    (laser_z, quelle_x)."""
    from build123d import Box, Cylinder, Pos, Rot

    g = lichtrahmen(a)
    w = a.laserwinkel
    u = np.array([math.sin(math.radians(w)), 0.0, math.cos(math.radians(w))])  # vom Austritt nach hinten oben
    rz, hy = g["rahmen_z"], g["holm_y"]
    for s in (-1, 1):
        ns.form(strebe((xs + g["holm_von"], s * hy, rz), (xs + g["holm_bis"], s * hy, rz)), "alu")
    bx = xs + g["bruecke_x"]
    ns.form(strebe((bx, -(hy + 10), rz), (bx, hy + 10, rz)), "alu")
    austritt = np.array([xs + g["laser_x"], 0.0, g["laser_z"]])
    ns.form(Pos(*(austritt + LASER_LANG / 2 * u)) * Rot(0, w, 0) * Cylinder(6, LASER_LANG), "laser")
    ns.form(quader(austritt + (LASER_LANG - 8) * u, austritt + (LASER_LANG + LASER_KLEMME - 10) * u, 22, 30),
            "druck")
    # Knoten: Keil zwischen Holm und Kopfstrebe (3D-Druck), Strebe und Holm mit je einem Nutenstein
    for s in (-1, 1):
        n = np.array([0.0, s, 1.0]) / math.sqrt(2)
        ns.form(Pos(*(np.array([xs, s * hy, rz]) + 12 * n)) * Rot(-s * 45, 0, 0) * Box(40, 28, 6), "druck")
    # Panels: Klemmen (3D-Druck) von der oberen Kante der Rückseite zum Holm
    for (lx, ly, lz), kipp, dreh in led_lagen(a):
        lage = Pos(xs + lx, ly, lz) * Rot(0, 0, dreh) * Rot(kipp, 0, 0)
        ns.form(lage * Box(a.led_laenge, a.led_breite, 12), "alu_dunkel")
        ns.form(lage * Pos(0, 0, -6.5) * Box(a.led_laenge - 4, a.led_breite - 4, 1.0), "diffusor")
        k = math.radians(kipp)
        kanten = [(ly + y * math.cos(k) - 6 * math.sin(k), lz + y * math.sin(k) + 6 * math.cos(k))
                  for y in (-a.led_breite / 2, a.led_breite / 2)]
        ky, kz = max(kanten, key=lambda p: p[1])
        for x in (g["holm_von"] + 40, g["holm_bis"] - 40):
            ns.form(quader((xs + x, ky, kz - 4), (xs + x, math.copysign(hy, ly), rz - 10), 20, 8), "druck")
    handy_winkel(ns, xs, a.hoehe_oben + 300.0, g["oben"])
    laengen["lichtrahmen_2020"] = 2 * (g["holm_bis"] - g["holm_von"]) + 2 * (hy + 10)
    return g["laser_z"], float(austritt[0])


def _platte(netz, a: Anordnung, h: Hintergrund, balken_hoehe):
    """Auflage im Scanrahmen: matt schwarze Platte, darauf zwei schwarze Leisten, darauf der Balken; Böcke unter
    der Platte (nur galgen und portal, bei "seite" ist die Platte die Wand)."""
    from build123d import Box, Pos

    platte_oben = a.hoehe_oben - balken_hoehe - h.leiste
    mitte_x, laenge_p = (h.x_von + h.x_bis) / 2, h.x_bis - h.x_von
    if a.bauform != "seite":  # bei "seite" hängt dort die Moltonwand bis zum Boden (_seite)
        netz.form(Pos(mitte_x, 0, platte_oben - a.platte_dicke / 2) * Box(laenge_p, h.breite, a.platte_dicke),
                  "schwarz")
    if a.bauform == "seite":  # Balken liegt vorn am Anschlag der Klötze, nicht an der Wand (_seite)
        return
    for x in (h.x_von + 0.15 * laenge_p, h.x_bis - 0.15 * laenge_p):
        netz.form(Pos(x, 0, platte_oben + h.leiste / 2) * Box(60, 150, h.leiste), "schwarz")
        hoch = platte_oben - a.platte_dicke
        netz.form(Pos(x, 0, hoch / 2) * Box(80, h.breite - 100, hoch), "holz")


def mechanik(netz: Netz, a: Anordnung, laengen: dict | None = None, hintergrund: Hintergrund | None = None,
             balken_hoehe: float = 180.0, schlitten: Netz | None = None, balken_quer: float = 240.0):
    """Schiene(n), Unterbau, Schlitten, Säule(n), Ausleger bzw. Traverse, Kamera, Laser, Motor, Riemen, Hintergrund.

    Alles im Scanrahmen (bei "seite" gekippt, siehe rahmen). laengen: dict, in das die Längen der Profilstücke
    geschrieben werden. schlitten: eigenes Netz für alles, was mit dem Schlitten fährt (Blender-Szene), sonst alles in
    netz. balken_hoehe: Maß senkrecht zur gescannten Fläche, balken_quer: Maß quer dazu (bei "seite" senkrecht in der
    Welt, daraus die Höhe der Klötze unter dem Balken). Liefert (laser_z, quelle_x) im Scanrahmen."""
    if a.bauform not in BAUFORMEN:
        raise ValueError(f"unbekannte Bauform {a.bauform!r}")
    laengen = {} if laengen is None else laengen
    ns = netz if schlitten is None else schlitten
    if a.bauform == "portal":
        aus = _portal(netz, ns, a, laengen, balken_hoehe)
    elif a.bauform == "seite":
        aus = _seite(netz, ns, a, laengen, hintergrund, balken_hoehe, balken_quer)
    else:
        aus = _galgen(netz, ns, a, laengen)
    if hintergrund is not None:
        _platte(netz, a, hintergrund, balken_hoehe)
    return aus


def _galgen(netz, ns, a: Anordnung, laengen):
    """Henris Skizze: Schiene neben dem Balken, Säule(n) auf dem Schlitten, Ausleger quer über den Balken.
    Ausgesteift (Jan 05.12.2026, Variante 3 „Fachwerk“): zwei Säulen 2040 vorn und hinten auf der großen Platte,
    der Ausleger läuft zwischen ihnen hindurch und reicht mit Licht bis über die zweite LED-Leiste."""
    from build123d import Pos, Rot
    from bd_warehouse.open_builds import LBracket

    ys, xs = a.schiene_y, a.schlitten_x
    platte_z = _schiene(netz, ns, a, ys, a.schiene_z, xs, xlarge=a.aussteifung)
    arm_z = _arm_z(a)
    fuss = platte_z + 6
    saeule_l = arm_z + 10 - fuss
    leds = led_lagen(a)
    if a.aussteifung:
        saeulen_x = [xs - a.saeulen_abstand / 2, xs + a.saeulen_abstand / 2]
        for x in saeulen_x:
            ns.form(Pos(x, ys, fuss) * profil(saeule_l, "z"), "alu")
        for x, drehung in ((saeulen_x[0] - 10, 180), (saeulen_x[1] + 10, 0)):
            ns.form(Pos(x, ys, fuss) * Rot(0, 0, drehung) * LBracket(), "alu_dunkel")
        arm_von = ys - 20
        arm_bis = max(30.0, max((ly + 20 for (_, ly, _), _, _ in leds), default=30.0))
    else:
        ns.form(Pos(xs, ys, fuss) * profil(saeule_l, "z"), "alu")
        _fuss(ns, xs, ys, fuss)
        ns.form(Pos(xs - 10, ys + 20, arm_z - 10) * Rot(0, 180, 90) * LBracket(), "alu_dunkel")
        arm_von, arm_bis = ys + 20, 30.0
    arm_l = arm_bis - arm_von
    ns.form(Pos(xs, arm_von, arm_z) * profil(arm_l, "y"), "alu")
    laser_z, quelle_x = _kopf(ns, a, xs, laengen)
    laengen["saeule"], laengen["ausleger"] = saeule_l, arm_l
    if a.aussteifung:
        # Knoten am Ausleger vor der Kamera; von jeder Säule eine Strebe unten (schräg hoch) und eine oben
        # (waagerecht auf dem Ausleger): zwei Pyramiden, der Ausleger kann weder kippen noch seitlich schwingen.
        # Dazu ein Kreuz zwischen den Säulen gegen Kippen in Fahrtrichtung.
        knoten_y, tief = -70.0, 200.0
        streben = []
        for x in saeulen_x:
            streben.append(((x, ys + 20, arm_z - 10 - tief), (xs + math.copysign(15, x - xs), knoten_y, arm_z - 10)))
            streben.append(((x, ys + 20, arm_z + 20), (xs, knoten_y, arm_z + 20)))
        streben.append(((saeulen_x[0] + 10, ys, fuss + 20), (saeulen_x[1] - 10, ys, arm_z - 30)))
        streben.append(((saeulen_x[1] - 10, ys, fuss + 20), (saeulen_x[0] + 10, ys, arm_z - 30)))
        for von, bis in streben:
            ns.form(strebe(von, bis), "alu")
        laengen["streben_2020"] = sum(math.dist(v, b) for v, b in streben)
    return laser_z, quelle_x


def portal_schiene_z(a: Anordnung, balken_hoehe):
    """Portal: Unterkante der Schienen, 50 unter der Oberkante der schwarzen Platte."""
    return a.hoehe_oben - balken_hoehe - a.leiste - 50.0


def _portal(netz, ns, a: Anordnung, laengen, balken_hoehe):
    """Portal von oben: zwei Schienen bei y = ±portal_y, auf jedem Schlitten eine Säule 2040, oben die Traverse 2040
    quer, darunter direkt das Handy. Je Ecke eine Kopfstrebe 2020 von der Säule zur Traverse (Aussteifung quer), die
    zugleich den Lichtrahmen mit Panels und Laser trägt (_kopf_rahmen, kopfstreben). Motor auf beiden Schienen
    (motoren 2) oder nur auf der ersten (1, die zweite Seite läuft mit).

    Abstand Kamera zur Fläche bleibt 300: Die Traverse ist mit Nutensteinen an den Säulen in der Höhe verstellbar
    (je Seite neu einstellen, Marken für die Balkenmaße), der Kopf hängt ganz an ihr. Die Säulen reichen dafür bis
    hoehe_max."""
    from build123d import Pos

    xs, yr = a.schlitten_x, a.portal_y
    zs = portal_schiene_z(a, balken_hoehe)
    oben = traeger_unten(a)
    saeule_l = 0.0
    for i, y in enumerate((-yr, yr)):
        platte_z = _schiene(netz, ns, a, y, zs, xs, motor=(i == 0 or a.motoren >= 2))
        fuss = platte_z + 6
        saeule_l = oben + 20 + max(a.hoehe_max - balken_hoehe, 0.0) - fuss
        ns.form(Pos(xs, y, fuss) * profil(saeule_l, "z"), "alu")
        _fuss(ns, xs, y, fuss)
    traverse = 2 * (yr - 20)
    ns.form(Pos(xs, -yr + 20, oben + 10) * profil(traverse, "y"), "alu")
    laser_z, quelle_x = _kopf_rahmen(ns, a, xs, laengen)
    streben = kopfstreben(a)
    for von, bis in streben:
        ns.form(strebe(np.add(von, (xs, 0, 0)), np.add(bis, (xs, 0, 0))), "alu")
    laengen["saeule"], laengen["traverse"] = saeule_l, traverse
    laengen["kopfstreben_2020"] = sum(math.dist(v, b) for v, b in streben)
    return laser_z, quelle_x


def _seite(netz, ns, a: Anordnung, laengen, hintergrund, balken_hoehe, balken_quer):
    """Scan von der Seite. Mechanik, Wand und Klötze werden in Weltkoordinaten gebaut (y zur Wand, z oben,
    gescannte Fläche in Sollage bei y = 0) und in den Scanrahmen abgebildet; der Kopf hängt im Scanrahmen.

    Die Säule 2040 steht mitten auf dem Schlitten direkt hinter dem Handy (sie ist der Träger, wie beim Portal die
    Traverse), die Schiene liegt darunter, schiene_tiefer unter der Kameraachse, auf einem Holzträger. Zwei
    Kopfstreben tragen den Lichtrahmen (oberes und unteres Panel, Laser vorn). Der Balken liegt auf zwei schwarzen
    Klötzen und wird nach vorn an ihre Anschlagleisten geschoben: Die gescannte Fläche steht bei jedem Balkenmaß 300
    vor der Kamera. Die Wand steht fest wand_y hinter der Fläche."""
    from build123d import Box, Pos

    welt = Abgebildet(netz, lambda q: aus_welt(a, q))
    wns = Abgebildet(ns, lambda q: aus_welt(a, q))
    xs, zm = a.schlitten_x, a.mitte_seite
    ys = -(traeger_unten(a) + 20 - a.hoehe_oben)  # Achse der Säule (Welt-y), die Schiene darunter
    platte_z = _schiene(welt, wns, a, ys, zm - a.schiene_tiefer, xs)
    fuss = platte_z + 6
    streben = kopfstreben(a)
    saeule_l = zm + max(abs(v[1]) for v, _ in streben) + 30 - fuss  # bis über die obere Kopfstrebe
    wns.form(Pos(xs, ys, fuss) * profil(saeule_l, "z"), "alu")
    _fuss(wns, xs, ys, fuss)
    laser_z, quelle_x = _kopf_rahmen(ns, a, xs, laengen)
    for von, bis in streben:
        ns.form(strebe(np.add(von, (xs, 0, 0)), np.add(bis, (xs, 0, 0))), "alu")
    laengen["saeule"] = saeule_l
    laengen["kopfstreben_2020"] = sum(math.dist(v, b) for v, b in streben)
    # Klötze unter dem Balken (schwarz), vom Boden bis zur Unterkante
    unten = zm - balken_quer / 2
    if hintergrund is not None:
        h = hintergrund
        laenge_p = h.x_bis - h.x_von
        wand_y = a.wand_y  # Vorderseite der Wand (Molton)
        wand_oben = zm + h.breite / 2
        for x in (h.x_von + 0.15 * laenge_p, h.x_bis - 0.15 * laenge_p):
            welt.form(Pos(x, 75, unten / 2) * Box(60, 150, unten), "schwarz")
            welt.form(Pos(x, -6, unten + 7.5) * Box(60, 12, 15), "schwarz")  # Anschlag vorn, 15 hoch
        # Wand: Molton auf Lattenrahmen bis zum Boden; Latten 24 x 48 hinter dem Stoff, Füße nach hinten
        welt.form(Pos((h.x_von + h.x_bis) / 2, wand_y + 2, wand_oben / 2) * Box(laenge_p, 4, wand_oben), "schwarz")
        pfosten = np.linspace(h.x_von + 24, h.x_bis - 24, max(2, math.ceil(laenge_p / 1000) + 1))
        for x in pfosten:
            welt.form(Pos(x, wand_y + 4 + 12, wand_oben / 2) * Box(48, 24, wand_oben), "holz")
            welt.form(Pos(x, wand_y + 4 + 200, 12) * Box(48, 400, 24), "holz")
        for z in (24.0, wand_oben - 24):
            welt.form(Pos((h.x_von + h.x_bis) / 2, wand_y + 4 + 12 + 24, z) * Box(laenge_p, 24, 48), "holz")
        laengen["wand"] = (laenge_p, wand_oben)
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
    """Ganzes Modell in Weltkoordinaten: (punkte, dreiecke, farben). laengen bekommt die Längen der Profilstücke.
    Ohne hintergrund wird die Platte (bei "seite" die Wand) für diesen Balken gerechnet (größtes Maß beim Drehen)."""
    a = a or Anordnung()
    aufbau = replace(aufbau or ls.Aufbau(), laserwinkel_grad=a.laserwinkel)  # Laser wie im Kopf gebaut
    if hintergrund is None:
        hintergrund = hintergrund_fuer(a, aufbau, balken.laenge, max(balken.seite, balken.tiefe))
    netz = Netz()
    laser_z, quelle_x = mechanik(netz, a, laengen, hintergrund, 2 * balken.oben_halbe(),
                                 balken_quer=balken.seite if balken.seite_oben() % 2 == 0 else balken.tiefe)
    balken_netz(netz, balken, a)
    if punkte is not None:
        scan_netz(netz, balken, punkte, a)
    laser_netz(netz, balken, aufbau, a, quelle_x, laser_z)
    p, d, f = netz.fertig()
    return in_welt(a, p), d, f


ANSICHTEN = {
    # Name: (Blickrichtung vom Auge zur Szene, Ausschnitt (min, max) in Welt oder None)
    "gesamt": ((1.0, 1.2, -0.8), None),
    "schlitten": ((0.9, 1.0, -0.75), ((950, -380, 560), (1500, 150, 1130))),
    "scan-oben": ((0.0, 0.0001, -1.0), ((-20, -140, 600), (2020, 140, 800))),
}


def ansichten(a: Anordnung):
    """ANSICHTEN passend zur Bauform (Ausschnitte in Weltkoordinaten)."""
    if a.bauform == "portal":
        return {"gesamt": ANSICHTEN["gesamt"],
                "schlitten": ((0.9, 1.0, -0.75), ((900, -470, 420), (1500, 470, 1140))),
                "scan-oben": ANSICHTEN["scan-oben"]}
    if a.bauform == "seite":
        zm = a.mitte_seite
        return {"gesamt": ((1.0, 1.2, -0.8), None),
                "schlitten": ((0.9, 1.0, -0.45), ((900, -460, zm - 380), (1500, 300, zm + 380))),
                "hinten": ((-0.8, -1.2, -0.6), None),
                "scan-seite": ((0.0, 1.0, 0.0), ((-20, -30, zm - 140), (2020, 30, zm + 140)))}
    return ANSICHTEN


def profil_bedarf(a: Anordnung, laengen: dict):
    """Textzeilen: Profilstücke 2040 und 2020 außerhalb der Schienen (je Schiene drei 1-m-Stücke)."""
    if a.bauform == "portal":
        teile = [("2 x Säule", 2 * laengen["saeule"]), ("Traverse", laengen["traverse"])]
    elif a.bauform == "seite":
        teile = [("Säule", laengen["saeule"])]
    else:
        n = 2 if a.aussteifung else 1
        teile = [("Ausleger", laengen["ausleger"]), ("Längsstück", laengen["laengs"]),
                 (f"{n} x Säule", n * laengen["saeule"])]
    summe = sum(v for _, v in teile)
    zeilen = ["2040: " + " + ".join(f"{n} {v:.0f}" for n, v in teile) + f" = {summe:.0f} mm "
              f"({math.ceil(summe / 1000 - 1e-9)} Stück zu 1 m, dazu {3 if a.bauform != 'portal' else 6} für die Schiene)"]
    if a.bauform == "galgen":
        zeilen.append(f"2020 für Streben und LED-Hänger: "
                      f"{laengen.get('streben_2020', 0) + laengen.get('led_traeger_2020', 0):.0f} mm")
    else:
        r, k = laengen["lichtrahmen_2020"], laengen["kopfstreben_2020"]
        zeilen.append(f"2020: Lichtrahmen {r:.0f} + Kopfstreben {k:.0f} = {r + k:.0f} mm")
    return zeilen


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


def main(ziel=None, bauform=None):
    """Scan simulieren (Mechanik wie Ebene 2, Spiel 0,1°, ohne Referenz), Modell und Bilder schreiben.

    Aufruf: python -m simulation.modell [galgen|portal|seite] [Ziel]. Ziel ohne Angabe: docs/simulation-modell,
    bei portal und seite ein Unterordner mit dem Namen der Bauform."""
    import sys
    from pathlib import Path

    from konstruktion import ansicht3d, modell3d
    from simulation import mechanik as m

    args = [x for x in sys.argv[1:]] if ziel is None and bauform is None else []
    if args and args[0] in BAUFORMEN:
        bauform = args.pop(0)
    bauform = bauform or "galgen"
    basis = Path(__file__).resolve().parent.parent / "docs" / "simulation-modell"
    ziel = Path(ziel or (args[0] if args else (basis if bauform == "galgen" else basis / bauform)))
    ziel.mkdir(parents=True, exist_ok=True)
    b = Balken(laenge=2000, krummung=8, verdrehung_grad=2.29, baumkanten=(30.0, 0.0, 15.0, 0.0))
    from simulation import optik

    a = ls.Aufbau(geschwindigkeit=30, kamera=optik.IPHONE16_4K,  # Handy im MagSafe-Halter (Anordnung.handy)
                  laserwinkel_grad=Anordnung().laserwinkel)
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
    a_mod = Anordnung(bauform=bauform)
    p, d, f = bauen(b, punkte, a, a_mod, laengen=laengen)
    for zeile in profil_bedarf(a_mod, laengen):
        print(zeile)
    dateien = modell3d.schreiben(p, d, f, ziel / "scanner-linearfuehrung")
    for name, (richtung, aus) in ansichten(a_mod).items():
        datei = ziel / f"{name}.png"
        bildchen = bild(p, d, f, richtung, aus)
        ansicht3d.beschriften(bildchen, "Oberseite nach Messfehler (nach Referenzfahrt): blau 0,3 mm zu tief, weiß "
                              "richtig, rot 0,3 mm zu hoch · Mechanik wie Ebene 2, Spiel 0,1°").save(datei, optimize=True)
        dateien.append(datei)
    # Kamerabilder am Balkenanfang: richtige Platte, und eine längs halbierte Siebdruckplatte bei 2,5 m Balken
    platte = hintergrund_fuer(a_mod, a, b.laenge, max(b.seite, b.tiefe))
    print(f"schwarze Platte: {platte.x_bis - platte.x_von:.0f} x {platte.breite:.0f} mm, "
          f"fremd höchstens {anteil_fremd(a, b, platte):.1%}")
    if bauform != "galgen":  # Kamerabilder gelten im Scanrahmen für alle Bauformen gleich, liegen beim Galgen
        for datei in dateien:
            print(datei)
        return dateien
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
