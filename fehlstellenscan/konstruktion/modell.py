"""3D-Modell (build123d) der Scanstation, des Untergestells und der Gleitbahn (Ein-/Auslauf), Bauform C.

Jedes Bauteil wird als Körper und als Stücklistenzeile (auslegung.Teil) angelegt, so stimmen Zeichnung und
Stückliste überein. Maße im Balkensystem B (siehe auslegung.py), Station gebaut wie gezeichnet, dann um 20° gekippt.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from build123d import (Align, Box, Compound, Cylinder, Location, Plane, Polygon, Pos, Rot, Shape, extrude)

from . import katalog as k
from .auslegung import (ANSCHLAG_Y, ANSCHLAG_Z, GLEIT_D, HOLZ, KIPP_GRAD, LEISTE_ENDE, LEISTE_Y, LEISTE_Z,
                        SCHIENE_Y, SCHIENE_Z, START_SPITZE, X_SEGMENT, Bahn, Balken, Station, Teil, kameras, welt)

P = 40.0  # Profilmaß
NUT_B, NUT_T = 8.2, 3.0  # vereinfachte Nut (Öffnung, Tiefe) für die Darstellung
STATION, BALKEN, BAHN = Station(), Balken(), Bahn()
GLEIT_STATION = "PTFE"  # Bezugsflächen an der Kamera: kleinste Reibung (Henris Vorschlag)
GLEIT_BAHN = "PE-UHMW"  # Ein-/Auslauf: 12 m Leiste, abriebfest und billiger


def setzen(station: Station, balken: Balken, bahn: Bahn) -> None:
    """Maße aus der Überschreibdatei übernehmen (konstruktion.aenderungen.anwenden): gilt für alle Aufrufe ohne
    ausdrückliche Station, Balken oder Bahn."""
    global STATION, BALKEN, BAHN
    STATION, BALKEN, BAHN = station, balken, bahn


@dataclass
class Bauteil:
    form: Shape
    name: str  # Stücklistenname, gleich wie Teil.name
    art: str = "profil"  # profil | gleit | druck | holz | kauf | balken | bestand
    laenge: float = 0.0  # Zuschnittlänge bei Profilen, Rohren, Achsen, Leisten


@dataclass
class Gruppe:
    name: str
    teile: list[Bauteil] = field(default_factory=list)
    liste: list[Teil] = field(default_factory=list)

    def dazu(self, andere: "Gruppe", ort: Location | None = None) -> None:
        for b in andere.teile:
            self.teile.append(Bauteil(b.form.moved(ort) if ort else b.form, b.name, b.art, b.laenge))
        self.liste.extend(andere.liste)

    def compound(self, ohne: tuple[str, ...] = ()) -> Compound:
        return Compound([b.form for b in self.teile if b.art not in ohne])

    def bewegt(self, ort: Location) -> "Gruppe":
        g = Gruppe(self.name)
        g.dazu(self, ort)
        return g


def kipp_ort(z0: float) -> Location:
    """Balkensystem -> Welt: um x um KIPP_GRAD drehen, Bezugskante auf Höhe z0."""
    return Pos(0, 0, z0) * Rot(KIPP_GRAD, 0, 0)


# ---------------------------------------------------------------- Grundkörper


def _profil_form(x0, x1, y0, y1, z0, z1) -> Shape:
    """40x40 mit vier vereinfachten Nuten, Achse = längste Kante des Quaders."""
    ausd = [x1 - x0, y1 - y0, z1 - z0]
    achse = max(range(3), key=lambda i: ausd[i])
    koerper = Box(*ausd, align=(Align.MIN,) * 3).moved(Pos(x0, y0, z0))
    quer = [i for i in range(3) if i != achse]
    for qi in quer:
        for seite in (0, 1):
            groesse = [0.0, 0.0, 0.0]
            ursprung = [x0, y0, z0]
            groesse[achse] = ausd[achse]
            other = [q for q in quer if q != qi][0]
            groesse[other] = NUT_B
            ursprung[other] = (x0, y0, z0)[other] + (ausd[other] - NUT_B) / 2
            groesse[qi] = NUT_T
            ursprung[qi] = (x0, y0, z0)[qi] + (0 if seite == 0 else ausd[qi] - NUT_T)
            koerper -= Box(*groesse, align=(Align.MIN,) * 3).moved(Pos(*ursprung))
    return koerper


def profil(g: Gruppe, x0, x1, y0, y1, z0, z1, gruppe: str = "") -> Shape:
    form = _profil_form(x0, x1, y0, y1, z0, z1)
    laenge = max(x1 - x0, y1 - y0, z1 - z0)
    g.teile.append(Bauteil(form, k.profil_40x40(laenge).name, "profil", round(laenge)))
    g.liste.append(k.profil_40x40(round(laenge), 1, gruppe or g.name))
    return form


def _ort(ursprung, achse, normale) -> Location:
    return Location(Plane(origin=ursprung, x_dir=achse, z_dir=normale))


def holz(g: Gruppe, x0, x1, y0, y1, z0, z1, gruppe: str = "") -> Shape:
    """Kantholz 60x60 als Quader, Zuschnittlänge = längste Kante."""
    form = Box(x1 - x0, y1 - y0, z1 - z0, align=(Align.MIN,) * 3).moved(Pos(x0, y0, z0))
    laenge = round(max(x1 - x0, y1 - y0, z1 - z0))
    g.teile.append(Bauteil(form, k.KANTHOLZ, "holz", laenge))
    g.liste.append(k.kantholz(laenge, 1, gruppe or g.name))
    return form


def gleitleiste(g: Gruppe, werkstoff: str, x0, x1, y0, y1, z0, z1, gruppe: str, an_profil: bool) -> None:
    """Gleitleiste 40 x 10 als Quader, Senkschrauben alle 150 mm (Anzahl in der Stückliste)."""
    form = Box(x1 - x0, y1 - y0, z1 - z0, align=(Align.MIN,) * 3).moved(Pos(x0, y0, z0))
    laenge = round(max(x1 - x0, y1 - y0, z1 - z0))
    g.teile.append(Bauteil(form, k.gleitleiste_name(werkstoff), "gleit", laenge))
    g.liste.append(k.gleitleiste(werkstoff, laenge, 1, gruppe))
    g.liste.extend(k.gleit_schraube(max(2, math.ceil(laenge / 150)), gruppe, an_profil))


LEISTE = "LED-Leiste: Alu-Profil 16x12 mit Diffusor und LED-Streifen"


def kasten(g: Gruppe, name: str, x0, x1, y0, y1, z0, z1, art: str = "kauf") -> Shape:
    form = Box(x1 - x0, y1 - y0, z1 - z0, align=(Align.MIN,) * 3).moved(Pos(x0, y0, z0))
    g.teile.append(Bauteil(form, name, art, round(max(x1 - x0, y1 - y0, z1 - z0)) if name == LEISTE else 0.0))
    return form


# ---------------------------------------------------------------- Scanstation (System B)


def joch(g: Gruppe, xm: float, s: Station) -> None:
    """Jochrahmen bei x = xm aus vier Profilen, stirnseitig verschraubt."""
    a, b = xm - P / 2, xm + P / 2
    y0, y1 = s.innen_y0 - P, s.innen_y1 + P
    profil(g, a, b, y0, y1, s.innen_z0 - P, s.innen_z0, "Station Joch")  # Unterholm
    profil(g, a, b, y0, y1, s.innen_z1, s.innen_z1 + P, "Station Joch")  # Oberholm
    profil(g, a, b, y0, s.innen_y0, s.innen_z0, s.innen_z1, "Station Joch")  # Anschlagstiel
    profil(g, a, b, s.innen_y1, y1, s.innen_z0, s.innen_z1, "Station Joch")  # Stiel frei
    g.liste.extend(k.stirnverschraubung(4, "Station Joch"))


def gleitholme(g: Gruppe, seite: int, s: Station) -> None:
    """Auf einer Seite der Kameraebene (seite +1/-1) von fenster_x bis LEISTE_ENDE: zwei Bodenholme auf dem
    Unterholm, ein Anschlagholm am Anschlagstiel, je mit Gleitleiste PTFE 40 x 10. Die Leisten bilden die
    Bezugsflächen (Unterseite z = 0, Anschlag y = 0)."""
    x0, x1 = sorted((seite * s.fenster_x, seite * LEISTE_ENDE))
    gr = "Station Gleitleisten"
    for ya, yb in LEISTE_Y:
        profil(g, x0, x1, ya, yb, s.innen_z0, -GLEIT_D, gr)
        gleitleiste(g, GLEIT_STATION, x0, x1, ya, yb, -GLEIT_D, 0.0, gr, True)
    profil(g, x0, x1, s.innen_y0, -GLEIT_D, *LEISTE_Z, gr)
    gleitleiste(g, GLEIT_STATION, x0, x1, -GLEIT_D, 0.0, *LEISTE_Z, gr, True)
    g.liste.extend(k.winkel_40(3, gr))  # Holme an Unterholm und Stiel


def station_b(s: Station | None = None, bl: Balken | None = None) -> Gruppe:
    """Scanstation im Balkensystem: zwei Joche, vier Längsholme, vier Kameraarme, Leisten, Laser, Messrad."""
    s, bl = s or STATION, bl or BALKEN
    g = Gruppe("Scanstation")
    j = s.joch_x
    for xm in (-j, j):
        joch(g, xm, s)
    xi = j - P / 2  # Innenfläche der Joche
    y0, y1 = s.innen_y0 - P, s.innen_y1 + P
    z0, z1 = s.innen_z0 - P, s.innen_z1 + P
    for yy in ((y0, s.innen_y0), (s.innen_y1, y1)):
        for zz in ((z0, s.innen_z0), (s.innen_z1, z1)):
            profil(g, -xi, xi, *yy, *zz, "Station Längsholme")  # 660
    g.liste.extend(k.winkel_40(16, "Station Längsholme"))
    for seite in (-1, 1):
        gleitholme(g, seite, s)

    # Kameraarme bei x = 0, Kameras nach auslegung.kameras
    kam = kameras(s, bl)
    h = P / 2
    ku, ko, ka, kf = kam["unten"], kam["oben"], kam["anschlag"], kam["frei"]
    halter = 20.0  # Objektiv bis Auflagefläche (Platine 12 + Halter 8)
    zu = ku["z"] - halter
    profil(g, -h, h, y0, s.innen_y0, zu - P, z0, "Kameraarme")  # Hänger unten
    profil(g, -h, h, s.innen_y0, ku["y"] + 40, zu - P, zu, "Kameraarme")  # Querarm unten
    zo = ko["z"] + halter
    profil(g, -h, h, y0, s.innen_y0, z1, zo + P, "Kameraarme")  # Steher oben
    profil(g, -h, h, s.innen_y0, ko["y"] + 40, zo, zo + P, "Kameraarme")  # Querarm oben
    ya = ka["y"] - halter
    profil(g, -h, h, ya - P, y0, z0, s.innen_z0, "Kameraarme")  # Ausleger Anschlagseite
    profil(g, -h, h, ya - P, ya, s.innen_z0, ka["z"] + 40, "Kameraarme")  # Steher Anschlagseite
    yf = kf["y"] + halter
    profil(g, -h, h, y1, yf + P, z0, s.innen_z0, "Kameraarme")  # Ausleger freie Seite
    profil(g, -h, h, yf, yf + P, s.innen_z0, kf["z"] + 40, "Kameraarme")  # Steher freie Seite
    g.liste.extend(k.winkel_40(10, "Kameraarme"))
    kamera_name = "Raspberry Pi Camera Module 3 (66°)"
    for lage, normale in ((ku, "z+"), (ko, "z-"), (ka, "y+"), (kf, "y-")):
        _kamera(g, lage["y"], lage["z"], normale, kamera_name)

    # LED-Leisten 16 x (Alu-Profil 16 x 12 mit Diffusor), vereinfacht als Quader
    leiste = LEISTE
    lx = 200.0
    lang = [  # (y0, y1, z0, z1) der Längsleisten, je zwei an jedem Eckholm
        (s.innen_y0, s.innen_y0 + 12, z0 + 12, z0 + 28), (y0 + 12, y0 + 28, s.innen_z0, s.innen_z0 + 12),
        (s.innen_y0, s.innen_y0 + 12, z1 - 28, z1 - 12), (y0 + 12, y0 + 28, s.innen_z1 - 12, s.innen_z1),
        (s.innen_y1 - 12, s.innen_y1, z0 + 12, z0 + 28), (y1 - 28, y1 - 12, s.innen_z0, s.innen_z0 + 12),
        (s.innen_y1 - 12, s.innen_y1, z1 - 28, z1 - 12), (y1 - 28, y1 - 12, s.innen_z1 - 12, s.innen_z1),
    ]
    for yy0, yy1, zz0, zz1 in lang:
        kasten(g, leiste, -lx, lx, yy0, yy1, zz0, zz1)
    for xq in (-260.0, 260.0):
        kasten(g, leiste, xq - 8, xq + 8, s.innen_y0, s.innen_y1, z0 + 14, z0 + 26)  # quer unten
        kasten(g, leiste, xq - 8, xq + 8, s.innen_y0, s.innen_y1, z1 - 26, z1 - 14)  # quer oben
        kasten(g, leiste, xq - 8, xq + 8, y0 + 14, y0 + 26, s.innen_z0, s.innen_z1)  # quer Anschlag
        kasten(g, leiste, xq - 8, xq + 8, y1 - 26, y1 - 14, s.innen_z0, s.innen_z1)  # quer frei

    # Linienlaser (Laserebene x = 100) mit gedrucktem Halter
    laser = "Linienlaser 650 nm Klasse 1 (Laserfuchs)"
    for (ly, lz) in laser_lage(s):
        form = Cylinder(7, 40, rotation=(90, 0, 0)).moved(Pos(100, ly, lz))
        g.teile.append(Bauteil(form, laser, "kauf"))
    kasten(g, "Laserhalter (3D-Druck PETG)", 80, 120, y0, -5, z0 - 50, z0, "druck")
    kasten(g, "Laserhalter (3D-Druck PETG)", 80, 120, 290, s.innen_y1, s.innen_z1 - 25, s.innen_z1, "druck")

    # Messrad innen am Einlaufjoch: Rad Ø65 läuft auf der Unterseite zwischen den Bodenleisten, Geber auf der
    # Achse, Federarm auf dem Unterholm
    xr = -j + 60.0
    ym = (LEISTE_Y[0][1] + LEISTE_Y[1][0]) / 2
    rad = Cylinder(32.5, 12, rotation=(90, 0, 0)).moved(Pos(xr, ym - 6, -32.5))
    geber = Cylinder(19, 30, rotation=(90, 0, 0)).moved(Pos(xr, ym + 21, -32.5))
    arm = Box(60, 20, 10, align=(Align.MIN, Align.MIN, Align.MIN)).moved(Pos(-j - 5, ym - 32, s.innen_z0))
    g.teile.append(Bauteil(rad, "Messrad Ø65 mit O-Ring (3D-Druck PETG)", "druck"))
    g.teile.append(Bauteil(geber, "Inkrementalgeber 600 Imp./U", "kauf"))
    g.teile.append(Bauteil(arm, "Federarm Messrad (3D-Druck PETG)", "druck"))
    return g


def laser_lage(s: Station) -> tuple[tuple[float, float], tuple[float, float]]:
    """(y, z) der beiden Linienlaser im System B: unten an der Anschlagseite und oben an der freien Seite."""
    return (-15.0, s.innen_z0 - P - 30), (300.0, s.innen_z1 - 15)


def _kamera(g: Gruppe, y: float, z: float, blick: str, name: str) -> None:
    """Kamera: Platine 25 x 24 x 8, Objektiv Ø12 x 4 bis zur Objektivebene (y, z), Halterplatte 8 mm."""
    richtung = {"z+": (0, 0, 1), "z-": (0, 0, -1), "y+": (0, 1, 0), "y-": (0, -1, 0)}[blick]
    ort = _ort((0, y, z), (1, 0, 0), richtung)
    platine = Box(25, 24, 8, align=(Align.CENTER, Align.CENTER, Align.MAX)).moved(Pos(0, 0, -4))
    objektiv = Cylinder(6, 4, align=(Align.CENTER, Align.CENTER, Align.MAX))
    halter = Box(40, 40, 8, align=(Align.CENTER, Align.CENTER, Align.MAX)).moved(Pos(0, 0, -12))
    g.teile.append(Bauteil(Compound([platine, objektiv]).moved(ort), name, "kauf"))
    g.teile.append(Bauteil(halter.moved(ort), "Kamerahalter (3D-Druck PETG)", "druck"))


def balken_b(b: float = 240.0, h: float = 120.0, laenge: float = 3600.0, x0: float = -1800.0) -> Shape:
    return Box(laenge, b, h, align=(Align.MIN,) * 3).moved(Pos(x0, 0, 0))


# ---------------------------------------------------------------- Untergestell (Welt)


@dataclass(frozen=True)
class Fuss:
    """Untergestell mit Fußtraverse: Stellfuß 50 hoch, Traverse, Beine im Jochplan, Knotenblech."""

    stellfuss: float = 50.0
    y_von: float = -450.0
    y_bis: float = 650.0


FUSS = Fuss()


def stuetze(g: Gruppe, xm: float, z_unter_b: float, y_beine_b: tuple[float, ...], z0: float, f: Fuss,
            aussen: int, gruppe: str, knoten_innen: bool = False, an_profil: bool = True) -> None:
    """Bock aus Kantholz 60x60: Beine von der Fußtraverse bis zur Unterfläche (B z = z_unter_b) eines Holms bei
    x = xm, oben 20° abgelängt. aussen = +1/-1: Seite des Knotenblechs (knoten_innen: beide Seiten).
    an_profil: Holm ist Alu (Station, Stellfüße Motedis), sonst Kantholz (Bahn, Stellschrauben M8)."""
    q = HOLZ
    zt = f.stellfuss + q
    holz(g, xm - q / 2, xm + q / 2, f.y_von, f.y_bis, f.stellfuss, zt, gruppe)  # Fußtraverse
    for yy in (f.y_von + 30, f.y_bis - 30):
        fuss = Cylinder(20, f.stellfuss, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(Pos(xm, yy, 0))
        g.teile.append(Bauteil(fuss, (k.stellfuss(1) if an_profil else k.stellschraube(1)).name, "kauf"))
    g.liste += [k.stellfuss(2, gruppe) if an_profil else k.stellschraube(2, gruppe), k.einschlagmutter(2, gruppe)]
    schneide = Box(400, 4000, 4000, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(
        kipp_ort(z0) * Pos(xm, 0, z_unter_b))
    for yb in y_beine_b:
        yw, zw = welt(yb, z_unter_b, z0=z0)
        oben = zw + q
        bein = Box(q, q, oben - zt, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(Pos(xm, yw, zt))
        bein = bein - schneide
        bb = bein.bounding_box()
        laenge = round(bb.max.Z - bb.min.Z)  # längste Kante, oben 20° abgelängt
        g.teile.append(Bauteil(bein, k.KANTHOLZ, "holz", laenge))
        g.liste.append(k.kantholz(laenge, 1, gruppe))
        # Knotenblech 18 mm: Bein oben und Holm-Unterkante
        pts = [(yw - 30, zw - 150), (yw + 30, zw - 150), (yw - 50, zw - 90), (yw + 50, zw - 90)]
        for yy in (yb + 70, yb - 70):
            pts.append(welt(yy, z_unter_b, z0=z0))
            pts.append(welt(yy, z_unter_b + 38, z0=z0))
        pts = _huelle(pts)
        for seite in ((aussen,) if not knoten_innen else (1, -1)):
            x_bl = xm + seite * q / 2 + (0 if seite > 0 else -18)
            blech = _prisma_yz(pts, x_bl, 18)
            g.teile.append(Bauteil(blech, "Knotenblech Multiplex Birke 18 mm (Restholz)", "holz"))
            g.liste.extend(k.knotenblech(1, gruppe, an_profil))
    g.liste.append(k.holzschraube(4 * len(y_beine_b), gruppe))  # Beine an die Fußtraverse


def _huelle(pts: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Konvexe Hülle (Andrew), gegen den Uhrzeigersinn."""
    pts = sorted(set(pts))

    def kreuz(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    unten: list = []
    for q in pts:
        while len(unten) >= 2 and kreuz(unten[-2], unten[-1], q) <= 0:
            unten.pop()
        unten.append(q)
    oben: list = []
    for q in reversed(pts):
        while len(oben) >= 2 and kreuz(oben[-2], oben[-1], q) <= 0:
            oben.pop()
        oben.append(q)
    return unten[:-1] + oben[:-1]


def _prisma_yz(pts, x0: float, dicke: float) -> Shape:
    """Polygon (Y, Z) der Welt um `dicke` in +X extrudiert, ab x0."""
    flaeche = Polygon(*pts, align=None)
    ebene = Plane(origin=(x0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    return extrude(flaeche, dicke).moved(Location(ebene))


def untergestell(s: Station | None = None, f: Fuss = FUSS) -> Gruppe:
    """Zwei Böcke aus Kantholz unter den Jochen, am Boden mit zwei Längstraversen verbunden."""
    s = s or STATION
    g = Gruppe("Untergestell")
    for xm, aussen in ((-s.joch_x, -1), (s.joch_x, 1)):
        stuetze(g, xm, s.innen_z0 - P, (-70.0, 345.0), s.z0_welt, f, aussen, "Untergestell")
    xi = s.joch_x - HOLZ / 2
    for y0 in (f.y_von, f.y_bis - HOLZ):
        holz(g, -xi, xi, y0, y0 + HOLZ, f.stellfuss, f.stellfuss + HOLZ, "Untergestell")
    g.liste.append(k.holzschraube(8, "Untergestell"))
    return g


# ---------------------------------------------------------------- Ein- und Auslauf


def gleitbahn_b(bahn: Bahn | None = None, s: Station | None = None) -> Gruppe:
    """Bahnsegment im System B ab x = 0 (Stirnseite zur Station) bis x = segment: zwei Bodenschienen und eine
    Anschlagschiene (zwei Kanthölzer übereinander) aus Kantholz 60x60, darauf Gleitleisten PE-UHMW 40 x 10,
    2 mm unter bzw. hinter der Station. Je Bock ein Querholz unter den Schienen."""
    s, bahn = s or STATION, bahn or BAHN
    g = Gruppe("Gleitbahn")
    gr = "Gleitbahn"
    for ya, yb in SCHIENE_Y:
        holz(g, 0, bahn.segment, ya, yb, *SCHIENE_Z, gr)
    for zz in ANSCHLAG_Z:
        holz(g, 0, bahn.segment, *ANSCHLAG_Y, *zz, gr)
    dz = s.zuschlag_einlauf
    for ya, yb in LEISTE_Y:
        gleitleiste(g, GLEIT_BAHN, 0, bahn.segment, ya, yb, -GLEIT_D - dz, -dz, gr, False)
    gleitleiste(g, GLEIT_BAHN, 0, bahn.segment, -GLEIT_D - dz, -dz, LEISTE_Z[0] - dz, LEISTE_Z[1] - dz, gr, False)
    for xs in bahn.stuetzen:
        a, b = xs - HOLZ / 2, xs + HOLZ / 2
        holz(g, a, b, ANSCHLAG_Y[0], SCHIENE_Y[1][1], SCHIENE_Z[0] - HOLZ, SCHIENE_Z[0], gr)  # Querholz
        g.liste.append(k.holzschraube(4, gr))  # Schienen auf das Querholz
    g.liste.append(k.holzschraube(7, gr))  # obere Anschlagschiene auf die untere, alle 300
    return g


def gleitbahn_welt(x_start: float, richtung: int = 1, bahn: Bahn | None = None, s: Station | None = None) -> Gruppe:
    """Segment in der Welt: ab x_start in Richtung +1 (Auslauf) oder -1 (Einlauf), mit Böcken."""
    s, bahn = s or STATION, bahn or BAHN
    g = Gruppe("Gleitbahn")
    seg = gleitbahn_b(bahn, s)
    g.dazu(seg if richtung > 0 else _spiegel_x(seg), Pos(x_start, 0, 0) * kipp_ort(s.z0_welt))
    f = Fuss(y_von=bahn.fuss[0], y_bis=bahn.fuss[1])
    for xs in bahn.stuetzen:
        stuetze(g, x_start + richtung * xs, SCHIENE_Z[0] - HOLZ, (ANSCHLAG_Y[0] + 30, SCHIENE_Y[1][1] - 30),
                s.z0_welt, f, 1, "Gleitbahn", knoten_innen=True, an_profil=False)
    return g


def _spiegel_x(g: Gruppe) -> Gruppe:
    neu = Gruppe(g.name)
    for b in g.teile:
        neu.teile.append(Bauteil(b.form.mirror(Plane.YZ), b.name, b.art, b.laenge))
    neu.liste.extend(g.liste)
    return neu


# ---------------------------------------------------------------- Anlage


def station_welt(s: Station | None = None, bl: Balken | None = None) -> Gruppe:
    s = s or STATION
    g = Gruppe("Scanstation gekippt")
    g.dazu(station_b(s, bl), kipp_ort(s.z0_welt))
    g.dazu(untergestell(s))
    return g


def ein_aus(s: Station | None = None, bahn: Bahn | None = None) -> Gruppe:
    """Ein- und Auslauf: Segment gespiegelt vor und hinter der Station."""
    g = Gruppe("Ein-/Auslauf")
    for r in (1, -1):
        g.dazu(gleitbahn_welt(r * X_SEGMENT, r, bahn, s))
    return g


def anlage(s: Station | None = None, bl: Balken | None = None, mit_balken: bool = True) -> Gruppe:
    """Ganze Anlage, der längste Balken in der Startlage (Spitze START_SPITZE hinter dem Einlaufjoch)."""
    s, bl = s or STATION, bl or BALKEN
    g = Gruppe("Anlage")
    g.dazu(station_welt(s, bl))
    g.dazu(ein_aus(s))
    if mit_balken:
        x0 = -s.joch_x + START_SPITZE - bl.laenge_max
        g.teile.append(Bauteil(balken_b(bl.b_max, bl.h_max, bl.laenge_max, x0).moved(kipp_ort(s.z0_welt)),
                               "Balken", "balken"))
    return g
