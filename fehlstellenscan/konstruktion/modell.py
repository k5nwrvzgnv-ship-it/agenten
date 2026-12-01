"""3D-Modell (build123d) der Scanstation, des Untergestells und der Rollenbahn (Ein-/Auslauf), Bauform B.

Jedes Bauteil wird als Körper und als Stücklistenzeile (auslegung.Teil) angelegt, so stimmen Zeichnung und
Stückliste überein. Maße im Balkensystem B (siehe auslegung.py), Station gebaut wie gezeichnet, dann um 20° gekippt.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from build123d import (Align, Box, Compound, Cylinder, Location, Plane, Polygon, Pos, Rot, Shape, extrude)

from . import katalog as k
from .auslegung import (ARM_Z, HOLZ, KIPP_GRAD, SCHIENE_Y, SCHIENE_Z, START_SPITZE, STIEL_Y, X_SEGMENT, Bahn,
                        Balken, Station, Teil, kameras, welt)

P = 40.0  # Profilmaß
NUT_B, NUT_T = 8.2, 3.0  # vereinfachte Nut (Öffnung, Tiefe) für die Darstellung
STATION, BALKEN, BAHN = Station(), Balken(), Bahn()


def setzen(station: Station, balken: Balken, bahn: Bahn) -> None:
    """Maße aus der Überschreibdatei übernehmen (konstruktion.aenderungen.anwenden): gilt für alle Aufrufe ohne
    ausdrückliche Station, Balken oder Bahn."""
    global STATION, BALKEN, BAHN
    STATION, BALKEN, BAHN = station, balken, bahn


@dataclass
class Bauteil:
    form: Shape
    name: str  # Stücklistenname, gleich wie Teil.name
    art: str = "profil"  # profil | rolle | druck | holz | kauf | balken | bestand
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


def kaufrolle(g: Gruppe, mitte, achse, el: int, gruppe: str, schraube: int) -> None:
    """Tragrolle Ø50 (Rohr el - 6 lang, Achse Ø12 = Einbaulänge el), Mitte und Achsrichtung im System der Gruppe.
    Gehalten von zwei Schrauben M8 durch die Halter in die Innengewinde der Achse."""
    normale = (0, 0, 1) if abs(achse[2]) < 0.5 else (1, 0, 0)
    ort = _ort(mitte, achse, normale)
    rohr = Cylinder(25, el - 6, rotation=(0, 90, 0))
    rohr -= Cylinder(23.5, el - 4, rotation=(0, 90, 0))
    welle = Cylinder(6, el, rotation=(0, 90, 0))
    g.teile.append(Bauteil(Compound([rohr, welle]).moved(ort), k.rollen_name(el), "kauf"))
    g.liste.append(k.tragrolle(el, 1, gruppe))
    g.liste.append(k.rollenschraube(2, gruppe, schraube))


LEISTE = "LED-Leiste: Alu-Profil 16x12 mit Diffusor und LED-Streifen"


def kasten(g: Gruppe, name: str, x0, x1, y0, y1, z0, z1, art: str = "kauf") -> Shape:
    form = Box(x1 - x0, y1 - y0, z1 - z0, align=(Align.MIN,) * 3).moved(Pos(x0, y0, z0))
    g.teile.append(Bauteil(form, name, art, round(max(x1 - x0, y1 - y0, z1 - z0)) if name == LEISTE else 0.0))
    return form


# ---------------------------------------------------------------- Scanstation (System B)


def joch(g: Gruppe, xm: float, s: Station) -> None:
    """Jochrahmen bei x = xm mit Bodenrolle EL 300 zwischen zwei Klötzen 40 auf dem Unterholm."""
    a, b = xm - P / 2, xm + P / 2
    y0, y1 = s.innen_y0 - P, s.innen_y1 + P
    profil(g, a, b, y0, y1, s.innen_z0 - P, s.innen_z0, "Station Joch")  # Unterholm
    profil(g, a, b, y0, y1, s.innen_z1, s.innen_z1 + P, "Station Joch")  # Oberholm
    profil(g, a, b, y0, s.innen_y0, s.innen_z0, s.innen_z1, "Station Joch")  # Anschlagstiel
    profil(g, a, b, s.innen_y1, y1, s.innen_z0, s.innen_z1, "Station Joch")  # Stiel frei
    g.liste.extend(k.stirnverschraubung(4, "Station Joch"))
    # Bodenrolle: Innenflächen der Klötze 300 auseinander (y -5 und 295), Achse z = -r (Oberkante Rohr = 0)
    r = s.rolle_d / 2
    for ya in (-45.0, 295.0):
        profil(g, a, b, ya, ya + P, s.innen_z0, -r + 10, "Station Rollen")  # Klotz 40, Achse 10 unter Oberkante
    g.liste.extend(k.stirnverschraubung(2, "Station Rollen"))  # Klötze von unten durch den Unterholm
    kaufrolle(g, (xm, 145.0, -r), (0, 1, 0), 300, "Station Rollen", 50)


def seitenrolle(g: Gruppe, xr: float, s: Station) -> None:
    """Seitenrolle EL 200 (Achse senkrecht, Rohr bei y -50..0) zwischen zwei Armen 40x40, die auf dem unteren bzw.
    unter dem oberen Längsholm der Anschlagseite sitzen."""
    y0 = s.innen_y0 - P
    r = s.rolle_d / 2
    unten, oben = s.innen_z0 + P, s.innen_z1 - P
    profil(g, xr - P / 2, xr + P / 2, y0, -5.0, s.innen_z0, unten, "Station Rollen")  # Arm unten
    profil(g, xr - P / 2, xr + P / 2, y0, -5.0, oben, s.innen_z1, "Station Rollen")  # Arm oben
    g.liste.extend(k.winkel_40(2, "Station Rollen"))
    kaufrolle(g, (xr, -r, (unten + oben) / 2), (0, 0, 1), round(oben - unten), "Station Rollen", 50)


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
    for xm in (-j, j):
        seitenrolle(g, xm - math.copysign(s.seitenrolle_x, xm), s)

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

    # Messrad vor dem Einlaufjoch: Rad Ø65 läuft auf der Anschlagfläche, Geber darunter, Federarm am Stiel
    xr = -j - 110.0
    rad = Cylinder(32.5, 12).moved(Pos(xr, -32.5, 40))
    geber = Cylinder(19, 35).moved(Pos(xr, -32.5, 10))
    arm = Box(90, 20, 10, align=(Align.MAX, Align.CENTER, Align.CENTER)).moved(Pos(-j - P / 2, -60, 40))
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


def rollenbahn_b(bahn: Bahn | None = None, s: Station | None = None) -> Gruppe:
    """Bahnsegment im System B ab x = 0 (Stirnseite zur Station) bis x = segment: zwei Schienen aus Kantholz,
    Bodenrollen EL 300 dazwischen (2 mm unter der Station), je Bock ein Querholz, Stiel, Arm und Seitenrolle."""
    s, bahn = s or STATION, bahn or BAHN
    g = Gruppe("Rollenbahn")
    r = s.rolle_d / 2
    for ya, yb in SCHIENE_Y:
        holz(g, 0, bahn.segment, ya, yb, *SCHIENE_Z, "Rollenbahn")
    for x in bahn.rollen_x():
        kaufrolle(g, (x, 145.0, -r - s.zuschlag_einlauf), (0, 1, 0), 300, "Rollenbahn", 70)
    for xs in bahn.stuetzen:
        a, b = xs - HOLZ / 2, xs + HOLZ / 2
        holz(g, a, b, STIEL_Y[0], SCHIENE_Y[1][1], SCHIENE_Z[0] - HOLZ, SCHIENE_Z[0], "Rollenbahn")  # Querholz
        holz(g, a, b, *STIEL_Y, SCHIENE_Z[0], ARM_Z[0], "Rollenbahn")  # Stiel
        holz(g, a, b, STIEL_Y[0], SCHIENE_Y[0][1], *ARM_Z, "Rollenbahn")  # Arm
        kaufrolle(g, (xs, -r - s.zuschlag_einlauf, (SCHIENE_Z[1] + ARM_Z[0]) / 2), (0, 0, 1),
                  round(ARM_Z[0] - SCHIENE_Z[1]), "Rollenbahn", 70)
        g.liste.append(k.holzschraube(8, "Rollenbahn"))  # Schienen, Stiel und Arm
    return g


def rollenbahn_welt(x_start: float, richtung: int = 1, bahn: Bahn | None = None, s: Station | None = None) -> Gruppe:
    """Segment in der Welt: ab x_start in Richtung +1 (Auslauf) oder -1 (Einlauf), mit Böcken."""
    s, bahn = s or STATION, bahn or BAHN
    g = Gruppe("Rollenbahn")
    seg = rollenbahn_b(bahn, s)
    g.dazu(seg if richtung > 0 else _spiegel_x(seg), Pos(x_start, 0, 0) * kipp_ort(s.z0_welt))
    f = Fuss(y_von=bahn.fuss[0], y_bis=bahn.fuss[1])
    for xs in bahn.stuetzen:
        stuetze(g, x_start + richtung * xs, SCHIENE_Z[0] - HOLZ, (STIEL_Y[0] + 30, SCHIENE_Y[1][1] - 30), s.z0_welt,
                f, 1, "Rollenbahn", knoten_innen=True, an_profil=False)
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
        g.dazu(rollenbahn_welt(r * X_SEGMENT, r, bahn, s))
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
