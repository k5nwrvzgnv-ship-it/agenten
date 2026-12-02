"""Auslegung des gekippten Vierseiten-Scanners: Maße, Kräfte, Durchbiegung, Kamerafelder, Kosten. Ohne CAD.

Koordinaten (Balkensystem B, so wird die Station gebaut):
  x längs (Durchlaufrichtung, 0 = Stationsmitte), y quer über die Unterseite (0 = Anschlagfläche, + zur freien
  Seite), z senkrecht zur Unterseite (0 = Unterseite, + nach oben). Der Balken liegt also in y 0..b, z 0..h.
Weltsystem W: X = x, Y waagerecht quer, Z senkrecht nach oben. B ist um KIPP_GRAD um die x-Achse gedreht,
die Anschlagseite liegt unten. Die Schwerkraft zeigt in B nach -y (gegen den Anschlag) und -z (auf die Rollen).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

KIPP_GRAD = 20.0
G = 9.81
E_ALU = 70_000.0  # N/mm², EN AW-6060/6063
E_HOLZ = 11_000.0  # N/mm², Nadelholz C24 (E0,mean), Annahme für Kantholz Fichte
I_HOLZ_60 = 60.0**4 / 12  # Kantholz 60x60, mm⁴
# Gleitreibung Holz auf Gleitleiste (von, bis). Annahme: für Holz auf PTFE bzw. PE-UHMW fanden wir keine Messwerte,
# PTFE auf Stahl liegt bei etwa 0,04-0,1, mit Rauigkeit steigend (BASF). Vor dem Bau messen (Kippversuch).
MU_GLEIT = {"PTFE": (0.10, 0.20), "PE-UHMW": (0.15, 0.30)}
MU_ROLLE = 0.03  # Annahme zum Vergleich: Rollwiderstand Stahlrolle unter Holz plus Lager

# Camera Module 3 (Standard): 4608 x 2592 px, 66° x 41° (Raspberry Pi Doku, siehe Bericht Scanaufbau)
KAMERA_PX = (4608, 2592)
KAMERA_FOV_GRAD = (66.0, 41.0)


@dataclass(frozen=True)
class Balken:
    """Auslegungsbereich der Balken (Henri 01.12.2026: bis 2,5 m, bis 180 x 240 mm, Fichte)."""

    b_min: float = 200.0  # Breite liegend (Unter- und Oberseite), mm
    b_max: float = 240.0
    h_min: float = 80.0  # Höhe liegend (Anschlag- und freie Seite), mm
    h_max: float = 180.0
    laenge_min: float = 1000.0  # Henri 01.12.2026; Lücke im Kamerafenster höchstens die Hälfte (auflage_luecke)
    laenge_max: float = 2500.0
    masse_max: float = 70.0  # kg, Fichte 0,108 m³ bei 600 kg/m³ (feuchtes Altholz) = 65 kg, aufgerundet


@dataclass(frozen=True)
class Station:
    """Hauptmaße der Scanstation im System B (mm). Profil 40x40, Gleitleisten 40x10 (Henri 02.12.2026)."""

    profil: float = 40.0
    joch_x: float = 350.0  # Mitte der Joche bei x = ±joch_x
    fenster_x: float = 230.0  # Kamerafenster: Gleitleisten der Station enden bei x = ±fenster_x
    # Jochrahmen: Innenkanten
    innen_y0: float = -50.0  # Innenfläche Anschlagstiel: Gleitholm 40 und Leiste 10 bis zur Anschlagfläche
    innen_z0: float = -50.0  # Oberfläche Unterholm: Gleitholm 40 und Leiste 10 bis zur Unterseite
    innen_y1: float = 350.0  # Innenfläche Stiel freie Seite
    innen_z1: float = 225.0  # Unterfläche Oberholm
    # Kameras: Abstand Objektiv bis Fläche bei festen Flächen, Lage der Kamera bei beweglichen
    abstand_unten: float = 340.0  # Feld quer 254 mm, deckt b_max 240 mit Rand
    abstand_anschlag: float = 260.0  # Feld quer 194 mm, deckt h_max 180
    abstand_oben_min: float = 340.0  # zur höchsten Oberseite (h_max)
    abstand_frei_min: float = 260.0  # zur breitesten freien Seite (b_max)
    z0_welt: float = 750.0  # Höhe der Bezugskante (Unterseite/Anschlag) über dem Boden
    zuschlag_einlauf: float = 2.0  # Leisten im Ein-/Auslauf so viel tiefer bzw. zurück: die Station führt


X_SEGMENT = 420.0  # Abstand Stationsmitte bis Stirnseite des Bahnsegments (Knotenblech der Station bei 398)
LEISTE_ENDE = 410.0  # Gleitholme der Station reichen bis x = ±410 (10 Luft zum Bahnsegment)
# Gleitleisten 40 x 10 (Henri 02.12.2026): je zwei unter dem Balken, eine am Anschlag, Station und Bahn gleich
GLEIT_B, GLEIT_D = 40.0, 10.0
LEISTE_Y = ((20.0, 60.0), (140.0, 180.0))  # Bodenleisten quer (Balken ab b_min 200 liegt auf beiden)
LEISTE_Z = (8.0, 48.0)  # Anschlagleiste (Balken ab h_min 80 liegt an)
# Bahnsegment im System B (Kantholz 60x60), Leisten 2 mm unter bzw. hinter der Station
HOLZ = 60.0
SCHIENE_Y = ((10.0, 70.0), (130.0, 190.0))  # Bodenschienen unter den Bodenleisten
SCHIENE_Z = (-72.0, -12.0)
ANSCHLAG_Y = (-72.0, -12.0)  # Anschlagschiene: unteres Kantholz neben den Bodenschienen, oberes darauf
ANSCHLAG_Z = ((-72.0, -12.0), (-12.0, 48.0))
STOSS = 0.25  # Annahme: waagerechte Stoßkraft beim Auflegen und Anschieben = 25 % des Balkengewichts
START_SPITZE = 50.0  # Startlage: Balkenspitze so weit hinter dem Einlaufjoch (vor dem Kamerafeld)


@dataclass(frozen=True)
class Bahn:
    """Ein- und Auslauf: je ein Segment aus Kantholz 60x60 mit Gleitleisten, gespiegelt (Henri 01./02.12.2026)."""

    segment: float = 2000.0  # Schienenlänge = Kantholz 2000 ohne Schnitt
    stuetzen: tuple[float, ...] = (300.0, 1700.0)  # x der Böcke ab der Stirnseite zur Station
    fuss: tuple[float, float] = (-250.0, 400.0)  # Welt-Y der Fußtraverse (Enden), Kippsicherheit


@dataclass(frozen=True)
class Profil:
    """Querschnittswerte 40x40 leicht Nut 8. I nach alu-profil-technik.de (9,0 cm⁴), Motedis nennt keinen Wert."""

    name: str = "40x40L I-Typ Nut 8"
    I_mm4: float = 90_000.0
    masse_kg_m: float = 1.4  # Schätzung für 40x40 leicht


@dataclass
class Teil:
    """Eine Stücklistenzeile. preis = brutto je Einheit in EUR; status belegt|schaetzung|vorhanden."""

    name: str
    menge: float
    einheit: str = "Stk"
    preis: float = 0.0
    lieferant: str = ""
    artnr: str = ""
    url: str = ""
    status: str = "schaetzung"
    gruppe: str = ""
    bemerkung: str = ""
    laengen: list[float] = field(default_factory=list)  # bei Profilen: Zuschnittlängen in mm

    @property
    def summe(self) -> float:
        return round(self.menge * self.preis, 2)


# ---------------------------------------------------------------- Geometrie


def welt(y: float, z: float, kipp_grad: float = KIPP_GRAD, z0: float = 0.0) -> tuple[float, float]:
    """Punkt (y, z) im Balkensystem -> (Y, Z) in der Welt."""
    a = math.radians(kipp_grad)
    return y * math.cos(a) - z * math.sin(a), z0 + y * math.sin(a) + z * math.cos(a)


def kraefte(masse_kg: float, kipp_grad: float = KIPP_GRAD) -> dict[str, float]:
    """Gewichtskraft zerlegt: auf die Bodenrollen (senkrecht zur Unterseite) und an den Anschlag."""
    gewicht = masse_kg * G
    a = math.radians(kipp_grad)
    return {"gewicht": gewicht, "unten": gewicht * math.cos(a), "anschlag": gewicht * math.sin(a)}


def kamera_feld(abstand: float) -> dict[str, float]:
    """Bildfeld längs (lange Bildseite längs zum Balken), quer und Auflösung in px/mm bei Abstand in mm."""
    laengs = 2 * abstand * math.tan(math.radians(KAMERA_FOV_GRAD[0] / 2))
    quer = 2 * abstand * math.tan(math.radians(KAMERA_FOV_GRAD[1] / 2))
    return {"laengs": laengs, "quer": quer, "px_mm": KAMERA_PX[0] / laengs}


def kameras(s: Station | None = None, bl: Balken | None = None) -> dict[str, dict[str, float]]:
    """Lage jeder Kamera (Objektiv) im System B und Abstandsbereich zur Fläche über alle Balkengrößen."""
    s, bl = s or Station(), bl or Balken()
    y_mitte = bl.b_max / 2  # Kamera oben/unten über der Mitte der breitesten Fläche
    z_mitte = bl.h_max / 2  # seitlich auf halber Höhe des höchsten Balkens, niedrige liegen ganz im Feld
    z_oben = bl.h_max + s.abstand_oben_min
    y_frei = bl.b_max + s.abstand_frei_min
    return {
        "unten": {"y": y_mitte, "z": -s.abstand_unten, "min": s.abstand_unten, "max": s.abstand_unten},
        "oben": {"y": y_mitte, "z": z_oben, "min": z_oben - bl.h_max, "max": z_oben - bl.h_min},
        "anschlag": {"y": -s.abstand_anschlag, "z": z_mitte, "min": s.abstand_anschlag,
                     "max": s.abstand_anschlag},
        "frei": {"y": y_frei, "z": z_mitte, "min": y_frei - bl.b_max, "max": y_frei - bl.b_min},
    }


def sichtpruefung(s: Station | None = None, bl: Balken | None = None) -> list[str]:
    """Prüft, ob die Fläche quer ganz ins Bild passt (bei kleinstem Abstand) und die Rollen außerhalb des
    Längsfelds liegen. Gibt eine Liste von Problemen zurück, leer = in Ordnung."""
    s, bl = s or Station(), bl or Balken()
    probleme = []
    k = kameras(s, bl)
    quer_noetig = {"unten": bl.b_max, "oben": bl.b_max, "anschlag": bl.h_max, "frei": bl.h_max}
    for seite, lage in k.items():
        feld = kamera_feld(lage["min"])
        if feld["quer"] < quer_noetig[seite]:
            probleme.append(f"{seite}: Bildfeld quer {feld['quer']:.0f} < Fläche {quer_noetig[seite]:.0f} mm")
        # Boden- und Anschlagleisten enden am Kamerafenster
        frei_laengs = 2 * s.fenster_x
        if feld["laengs"] > frei_laengs and seite in ("unten", "anschlag"):
            probleme.append(f"{seite}: Bildfeld längs {feld['laengs']:.0f} > Kamerafenster {frei_laengs:.0f} mm")
    if not s.fenster_x + 20 <= s.joch_x - s.profil / 2:
        probleme.append(f"station: Kamerafenster ±{s.fenster_x:.0f} reicht bis an die Joche (±{s.joch_x:.0f}), "
                        "Gleitholme brauchen dort Auflage")
    if s.joch_x + s.profil / 2 > LEISTE_ENDE - 10:
        probleme.append(f"station: Joche ±{s.joch_x:.0f} zu weit außen, Gleitholme enden bei ±{LEISTE_ENDE:.0f}")
    return probleme


# ---------------------------------------------------------------- Festigkeit


def durchbiegung_einfeld(kraft: float, stuetzweite: float, i_mm4: float, e: float = E_ALU) -> float:
    """Einfeldträger, Einzellast in der Mitte: f = F L³ / (48 E I), mm."""
    return kraft * stuetzweite**3 / (48 * e * i_mm4)


def durchbiegung_kragarm(kraft: float, laenge: float, i_mm4: float, e: float = E_ALU) -> float:
    """Kragarm, Einzellast am Ende: f = F L³ / (3 E I), mm."""
    return kraft * laenge**3 / (3 * e * i_mm4)


def rohr_spannung(kraft: float, stuetzweite: float, d: float, t: float) -> float:
    """Biegespannung eines Rundrohrs als Einfeldträger mit Mittellast, N/mm²."""
    i = math.pi / 64 * (d**4 - (d - 2 * t) ** 4)
    return (kraft * stuetzweite / 4) / (i / (d / 2))


def schwerpunkt_im_feld(y_schwer: float, y_links: float, y_rechts: float) -> float:
    """Abstand des Schwerpunkts (Welt-Y) zur näheren Kippkante, negativ = kippt."""
    return min(y_schwer - y_links, y_rechts - y_schwer)


def stuetzlaenge_einlauf(balken_laenge: float, sicherheit: float = 200.0) -> float:
    """Wie weit vor der ersten Stationsrolle der Einlauf den Balken mindestens tragen muss: Der Schwerpunkt
    eines Balkens, der mit der Spitze an der Station liegt, sitzt bei L/2; dazu ein Sicherheitsabstand."""
    return balken_laenge / 2 + sicherheit


def auflage_luecke(s: Station) -> float:
    """Größte Strecke ohne Auflage: das Kamerafenster zwischen den Gleitholmen der Station. Der Übergang zur Bahn
    (LEISTE_ENDE bis X_SEGMENT, 10 mm) ist kleiner."""
    return max(2 * s.fenster_x, X_SEGMENT - LEISTE_ENDE)


def bahn_probleme(s: Station, bl: Balken, bahn: Bahn) -> list[str]:
    """Bedingungen an Ein- und Auslauf (ohne CAD). Leer = in Ordnung.
    - Der kürzeste Balken überbrückt das Kamerafenster, Schwerpunkt immer über einer Leiste: Lücke <= laenge_min / 2.
    - Startlage des längsten Balkens (Spitze START_SPITZE hinter dem Einlaufjoch): die Leiste reicht mindestens 200
      hinter den Schwerpunkt. Gleiches gilt gespiegelt für die Endlage im Auslauf.
    - Böcke im Segment, Fußtraverse lang genug, Bock kippt nicht."""
    p = []
    luecke = auflage_luecke(s)
    if luecke > bl.laenge_min / 2 + 0.01:
        p.append(f"bahn: Kamerafenster {luecke:.0f} mm ohne Auflage, für Balken ab {bl.laenge_min:.0f} mm höchstens "
                 f"{bl.laenge_min / 2:.0f}")
    schwer = s.joch_x - START_SPITZE + bl.laenge_max / 2
    ende = X_SEGMENT + bahn.segment
    if ende < schwer + 200:
        p.append(f"bahn: Leiste endet bei {ende:.0f} mm, der {bl.laenge_max:.0f}-mm-Balken braucht in der "
                 f"Startlage Auflage bis {schwer + 200:.0f} mm (Schwerpunkt {schwer:.0f} + 200)")
    st = sorted(bahn.stuetzen)
    if any(not 30 <= x <= bahn.segment - 30 for x in st):
        p.append("bahn.stuetzen: Böcke müssen 30 mm innerhalb des Segments stehen")
    if any(b - a < 100 for a, b in zip(st, st[1:], strict=False)):
        p.append("bahn.stuetzen: Böcke näher als 100 mm beieinander")
    if bahn.fuss[1] - bahn.fuss[0] < 300:
        p.append("bahn.fuss: Fußtraverse kürzer als 300 mm")
    for fall, rand in kipp_bahn(s, bl, bahn).items():
        if rand < 20:
            p.append(f"bahn.fuss: Bock kippt beim {fall.capitalize()} (Resultierende {rand:.0f} mm von der Kippkante, "
                     "mindestens 20)")
    return p


def schienen_durchbiegung(masse_kg: float, bahn: Bahn) -> float:
    """Größte Durchbiegung einer Holzschiene 60x60 zwischen den Böcken: Bodenkraft des ganzen Balkens auf einer
    Rolle in Feldmitte, davon 70 % auf eine Schiene (Balken liegt am Anschlag), Einfeldträger, mm."""
    st = sorted(bahn.stuetzen)
    feld = max([b - a for a, b in zip(st, st[1:], strict=False)] or [0.0])
    return durchbiegung_einfeld(0.7 * kraefte(masse_kg)["unten"], feld, I_HOLZ_60, E_HOLZ)


def schiebekraft(masse_kg: float, mu: float, kipp_grad: float = KIPP_GRAD) -> float:
    """Kraft zum Schieben auf den Gleitleisten: Reibung an Boden- und Anschlagleiste, N."""
    f = kraefte(masse_kg, kipp_grad)
    return mu * (f["unten"] + f["anschlag"])


def gleitet_an(mu: float, kipp_grad: float = KIPP_GRAD) -> bool:
    """Rutscht der Balken quer von selbst an den Anschlag? Nur wenn mu < tan(Neigung)."""
    return mu < math.tan(math.radians(kipp_grad))


def kippsicherheit(lasten: list[tuple[float, float]], kraft_h: float, hoehe_h: float,
                   fuss: tuple[float, float]) -> float:
    """Kippen eines Bocks quer zur Bahn (Welt-Ebene Y-Z). lasten: (senkrechte Kraft N, Welt-Y); kraft_h:
    waagerechte Kraft in N (Vorzeichen = Richtung in Y) in Höhe hoehe_h über dem Boden; fuss: Welt-Y der
    Kippkanten. Gibt den Abstand der Resultierenden am Boden zur näheren Kippkante in mm zurück, negativ = kippt."""
    v = sum(f for f, _ in lasten)
    y = (sum(f * yy for f, yy in lasten) + kraft_h * hoehe_h) / v
    return min(y - fuss[0], fuss[1] - y)


def kipp_bahn(s: Station, bl: Balken, bahn: Bahn, eigen_n: float = 100.0, eigen_y: float = 100.0) -> dict[str, float]:
    """Kippsicherheit eines Bahnbocks ohne Verankerung, je Fall der Abstand der Resultierenden zur Kippkante (mm).
    Ganzer Balken auf einem Bock (ungünstig), Eigengewicht des Bocks eigen_n bei Welt-Y eigen_y (Schätzung).
    auflegen: Balken von der freien Seite auf die Außenkante der freien Schiene gelegt, Stoß nach außen.
    anschieben: Balken liegt auf den Leisten, Stoß gegen den Anschlag oben an der Anschlagschiene."""
    g = bl.masse_max * G
    ya, za = welt(SCHIENE_Y[1][1], SCHIENE_Z[1], z0=s.z0_welt)
    yb, _ = welt(bl.b_max / 2, bl.h_max / 2, z0=s.z0_welt)
    yc, zc = welt(ANSCHLAG_Y[0], ANSCHLAG_Z[1][1], z0=s.z0_welt)
    return {"auflegen": kippsicherheit([(eigen_n, eigen_y), (g, ya)], STOSS * g, za, bahn.fuss),
            "anschieben": kippsicherheit([(eigen_n, eigen_y), (g, yb)], -STOSS * g, zc, bahn.fuss)}


def laser_faecher(laser: tuple[float, float], punkte: list[tuple[float, float]]) -> float:
    """Nötiger Fächerwinkel in Grad, damit ein Linienlaser bei (y, z) alle Punkte (y, z) im Schnitt trifft."""
    w = sorted(math.degrees(math.atan2(z - laser[1], y - laser[0])) for y, z in punkte)
    luecken = [(w[(i + 1) % len(w)] - w[i]) % 360 for i in range(len(w))]
    return 360 - max(luecken) if len(w) > 1 else 0.0


def laser_ecken(bl: Balken, seiten: str) -> list[tuple[float, float]]:
    """Kanten der Flächen, die ein Laser treffen muss, über den Balkenbereich: "oben_frei" oder "unten_anschlag"."""
    pts = []
    for b in (bl.b_min, bl.b_max):
        for h in (bl.h_min, bl.h_max):
            pts += [(0.0, h), (b, h), (b, 0.0)] if seiten == "oben_frei" else [(b, 0.0), (0.0, 0.0), (0.0, h)]
    return pts


# ---------------------------------------------------------------- Kosten

MWST = 0.19


def brutto(netto: float) -> float:
    return round(netto * (1 + MWST), 2)


def versand_motedis(warenwert_netto: float, laengen: list[float]) -> float:
    """Versand Motedis (Seite Liefer- und Versandkosten, 01.12.2026) für Bestellungen mit Profilen, netto:
    Staffel nach Warenwert plus Verpackung 3,89; Überlänge > 1150 mm +4,44, > 1700 mm nochmals +4,44."""
    if warenwert_netto <= 109.99:
        grund = 5.83
    elif warenwert_netto <= 221.09:
        grund = 16.33
    elif warenwert_netto <= 1110.99:
        grund = 23.33
    else:
        raise ValueError("ab 1.111 EUR liefert Motedis ab Werk, Versand anfragen")
    lang = max(laengen, default=0.0)
    zuschlag = (4.44 if lang > 1150 else 0.0) + (4.44 if lang > 1700 else 0.0)
    return round(grund + 3.89 + zuschlag, 2)


def zusammenfassen(teile: list[Teil]) -> list[Teil]:
    """Gleiche Teile (Name, Lieferant, Preis) zusammenfassen, Mengen und Zuschnittlängen addieren."""
    sammel: dict[tuple, Teil] = {}
    for t in teile:
        k = (t.name, t.lieferant, t.preis, t.einheit)
        if k in sammel:
            sammel[k].menge = round(sammel[k].menge + t.menge, 3)
            sammel[k].laengen.extend(t.laengen)
            if sammel[k].gruppe != t.gruppe:
                sammel[k].gruppe = "mehrere"
        else:
            sammel[k] = Teil(**{**t.__dict__, "laengen": list(t.laengen)})
    return list(sammel.values())


def summe(teile: list[Teil]) -> float:
    return round(sum(t.summe for t in teile), 2)


def stangen_bedarf(laengen: list[float], stange: float = 1980.0, schnitt: float = 3.0) -> list[list[float]]:
    """Zuschnitte auf Standardstangen verteilen (First-Fit-Decreasing), für Teile ohne Zuschnittservice."""
    stangen: list[list[float]] = []
    rest: list[float] = []
    for laenge in sorted(laengen, reverse=True):
        if laenge > stange:
            raise ValueError(f"Zuschnitt {laenge} länger als Stange {stange}")
        for i, r in enumerate(rest):
            if laenge + schnitt <= r:
                stangen[i].append(laenge)
                rest[i] = r - laenge - schnitt
                break
        else:
            stangen.append([laenge])
            rest.append(stange - laenge - schnitt)
    return stangen


# ---------------------------------------------------------------- Stückliste

_REIHENFOLGE = ("Aluprofil", "Gleitleiste", "Rundrohr", "Rundstange", "Rillenkugellager", "Lagereinsatz", "Lagerbock", "Winkel",
                "Nutenstein", "Zylinderschraube", "Abdeckkappe", "Stellfuß", "Knotenblech", "Keil")


def stueckliste(teile: list[Teil], gezaehlt: dict[tuple[str, float], int] | None = None) -> list[dict]:
    """Zeilen der Zeichnungs-Stückliste: Zuschnitte je Länge eine Position (Stk), sonst je Teil.
    gezaehlt: Teile, die nur als Körper vorkommen (Name, Länge) -> Anzahl, z. B. Kameras und Druckteile."""
    zeilen: dict[tuple[str, float], dict] = {}
    for t in teile:
        if t.laengen:
            for laenge in t.laengen:
                k = (t.name, round(laenge))
                z = zeilen.setdefault(k, {"name": t.name, "laenge": round(laenge), "menge": 0, "einheit": "Stk",
                                          "artnr": t.artnr, "lieferant": t.lieferant, "status": t.status})
                z["menge"] += 1
        else:
            k = (t.name, 0)
            z = zeilen.setdefault(k, {"name": t.name, "laenge": 0, "menge": 0, "einheit": t.einheit,
                                      "artnr": t.artnr, "lieferant": t.lieferant, "status": t.status})
            z["menge"] = round(z["menge"] + t.menge, 3)
    bekannt = {n for n, _ in zeilen}
    for (name, laenge), anzahl in (gezaehlt or {}).items():
        if name in bekannt and not laenge:
            continue
        k = (name, round(laenge))
        if k in zeilen:
            continue
        zeilen[k] = {"name": name, "laenge": round(laenge), "menge": anzahl, "einheit": "Stk", "artnr": "",
                     "lieferant": "", "status": ""}

    def rang(z):
        for i, wort in enumerate(_REIHENFOLGE):
            if z["name"].startswith(wort):
                return (i, -z["laenge"], z["name"])
        return (len(_REIHENFOLGE), -z["laenge"], z["name"])

    aus = sorted(zeilen.values(), key=rang)
    for i, z in enumerate(aus, 1):
        z["pos"] = i
        z["benennung"] = z["name"] + (f", L = {z['laenge']}" if z["laenge"] else "")
    return aus
