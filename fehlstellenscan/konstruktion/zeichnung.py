"""Technische Zeichnungen als SVG-Blätter und PDF, angelehnt an die ISO-Normen der Technischen Produktdokumentation.

- Blattformat und Rahmen nach ISO 5457 (A3 quer, Heftrand links 20 mm, sonst 10 mm, Mittenmarken)
- Schriftfeld nach ISO 7200 (180 mm breit), Stückliste nach ISO 7573 darüber oder auf eigenem Blatt
- Linien nach ISO 128-2: sichtbare Kanten 0,5 breite Volllinie, verdeckte 0,25 Strichlinie, Mittellinien
  0,25 Strich-Punkt, Maß- und Hinweislinien 0,25
- Projektion nach Methode 1 (europäisch, ISO 128-3), Symbol im Schriftfeld
- Bemaßung nach ISO 129-1: Maßzahl über der Maßlinie, lesbar von unten oder rechts, geschlossene Pfeile
- Schrift: Liberation Sans Narrow als Ersatz für ISO 3098 Typ B (keine ISO-Schrift auf dem Server)

Die Ansichten entstehen als verdeckte-Kanten-Projektion (OCCT-HLR über build123d) aus dem 3D-Modell.
"""

from __future__ import annotations

import html
import math
import zlib
from dataclasses import dataclass, field
from pathlib import Path

from build123d import GeomType, Shape

FORMATE = {"A3": (420.0, 297.0), "A2": (594.0, 420.0), "A1": (841.0, 594.0)}
SCHRIFT = "'Liberation Sans Narrow', 'DejaVu Sans Condensed', sans-serif"
MASSSTAEBE = [1, 2, 5, 10, 20, 25, 50]


def _f(x: float) -> str:
    return f"{x:.2f}".rstrip("0").rstrip(".")


@dataclass
class Ansicht:
    """Eine Projektion: Modellkoordinaten (u, v) in mm -> Papier (x, y) in mm."""

    sicht: list[list[tuple[float, float]]]
    verdeckt: list[list[tuple[float, float]]]
    rechts: tuple[float, float, float]
    oben: tuple[float, float, float]
    massstab: float
    mitte_papier: tuple[float, float] = (0.0, 0.0)
    mitte_modell: tuple[float, float] = (0.0, 0.0)

    @property
    def grenzen(self) -> tuple[float, float, float, float]:
        pts = [p for linie in self.sicht for p in linie] or [(0.0, 0.0)]
        us, vs = [p[0] for p in pts], [p[1] for p in pts]
        return min(us), max(us), min(vs), max(vs)

    def mittig(self) -> None:
        u0, u1, v0, v1 = self.grenzen
        self.mitte_modell = ((u0 + u1) / 2, (v0 + v1) / 2)

    def groesse(self) -> tuple[float, float]:
        u0, u1, v0, v1 = self.grenzen
        return (u1 - u0) / self.massstab, (v1 - v0) / self.massstab

    def papier(self, u: float, v: float) -> tuple[float, float]:
        return (self.mitte_papier[0] + (u - self.mitte_modell[0]) / self.massstab,
                self.mitte_papier[1] - (v - self.mitte_modell[1]) / self.massstab)

    def uv(self, p3: tuple[float, float, float]) -> tuple[float, float]:
        return (sum(a * b for a, b in zip(p3, self.rechts, strict=True)),
                sum(a * b for a, b in zip(p3, self.oben, strict=True)))

    def p(self, p3: tuple[float, float, float]) -> tuple[float, float]:
        """3D-Punkt (Modell) -> Papier."""
        return self.papier(*self.uv(p3))

    def rand(self) -> tuple[float, float, float, float]:
        u0, u1, v0, v1 = self.grenzen
        x0, y1 = self.papier(u0, v0)
        x1, y0 = self.papier(u1, v1)
        return x0, y0, x1, y1


def _kreuz(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _norm(a):
    n = math.sqrt(sum(x * x for x in a))
    return tuple(x / n for x in a)


def projektion(form: Shape, blick: tuple[float, float, float], oben: tuple[float, float, float], massstab: float,
               verdeckt: bool = True) -> Ansicht:
    """Ansicht in Blickrichtung `blick` (vom Auge zum Teil), `oben` zeigt auf dem Papier nach oben."""
    vorne = _norm(blick)
    rechts = _norm(_kreuz(vorne, oben))
    hoch = _kreuz(rechts, vorne)
    bb = form.bounding_box()
    mitte = ((bb.min.X + bb.max.X) / 2, (bb.min.Y + bb.max.Y) / 2, (bb.min.Z + bb.max.Z) / 2)
    abstand = 4 * bb.diagonal + 1000
    auge = tuple(m - abstand * v for m, v in zip(mitte, vorne, strict=True))
    sicht, versteckt = form.project_to_viewport(auge, hoch, mitte)
    # Die Ansichtskoordinaten von build123d sind relativ zum Auge; auf absolute u, v umrechnen
    du = sum(a * b for a, b in zip(auge, rechts, strict=True))
    dv = sum(a * b for a, b in zip(auge, hoch, strict=True))

    def linien(kanten) -> list[list[tuple[float, float]]]:
        aus = []
        for e in kanten:
            if e.length < 1e-3:
                continue
            n = 2 if e.geom_type == GeomType.LINE else max(8, min(64, int(e.length / 3)))
            pts = [e.position_at(i / (n - 1)) for i in range(n)]
            aus.append([(q.X + du, q.Y + dv) for q in pts])
        return aus

    a = Ansicht(linien(sicht), linien(versteckt) if verdeckt else [], rechts, hoch, massstab)
    a.mittig()
    return a


def massstab_waehlen(breite_mm: float, hoehe_mm: float, platz_b: float, platz_h: float) -> int:
    for m in MASSSTAEBE:
        if breite_mm / m <= platz_b and hoehe_mm / m <= platz_h:
            return m
    return MASSSTAEBE[-1]


@dataclass
class Kopf:
    """Inhalt des Schriftfelds."""

    titel: str
    untertitel: str = ""
    nummer: str = ""
    blatt: str = "1/1"
    massstab: str = ""
    werkstoff: str = "siehe Stückliste"
    art: str = "Zusammenbauzeichnung"
    datum: str = "2026-12-01"
    erstellt: str = "Claude (Agent)"
    geprueft: str = "offen"
    freigabe: str = "J. Kleinke (offen)"
    index: str = "A"
    toleranz: str = "ISO 2768-m"


@dataclass
class Blatt:
    kopf: Kopf
    format: str = "A3"
    teile: list[str] = field(default_factory=list)

    @property
    def groesse(self) -> tuple[float, float]:
        return FORMATE[self.format]

    @property
    def zeichenflaeche(self) -> tuple[float, float, float, float]:
        """Innerhalb des Rahmens: x0, y0, x1, y1 (ohne Schriftfeld)."""
        w, h = self.groesse
        return 20.0, 10.0, w - 10.0, h - 10.0

    # ------------------------------------------------ Grundelemente
    def linie(self, pts, breite=0.25, art="voll", farbe="#000") -> None:
        if len(pts) >= 2:
            self.teile.append(("linie", [tuple(q) for q in pts], breite, art, farbe))

    def rechteck(self, x0, y0, x1, y1, breite=0.25, fuellung="none") -> None:
        self.teile.append(("rechteck", x0, y0, x1, y1, breite, fuellung))

    def text(self, x, y, s, hoehe=3.5, anker="start", drehung=0.0, fett=False, farbe="#000") -> None:
        self.teile.append(("text", x, y, str(s), hoehe, anker, drehung, fett, farbe))

    def kreis(self, x, y, r, breite=0.25, fuellung="none") -> None:
        self.teile.append(("kreis", x, y, r, breite, fuellung))

    def pfeil(self, spitze, richtung, laenge=3.0) -> None:
        """Geschlossener Pfeil (Öffnungswinkel 20°) an `spitze`, zeigt in `richtung`."""
        dx, dy = richtung
        n = math.hypot(dx, dy) or 1
        dx, dy = dx / n, dy / n
        b = laenge * math.tan(math.radians(10))
        x, y = spitze
        p1 = (x - dx * laenge - dy * b, y - dy * laenge + dx * b)
        p2 = (x - dx * laenge + dy * b, y - dy * laenge - dx * b)
        self.teile.append(("polygon", [(x, y), p1, p2], "#000"))

    # ------------------------------------------------ Ansichten
    def ansicht(self, a: Ansicht, name: str = "", unterschrift_unten: bool = True, abstand: float = 17.0) -> None:
        for linie in a.verdeckt:
            self.linie([a.papier(*p) for p in linie], 0.18, "strich")
        for linie in a.sicht:
            self.linie([a.papier(*p) for p in linie], 0.35)
        if name:
            x0, y0, x1, y1 = a.rand()
            if unterschrift_unten:
                self.text((x0 + x1) / 2, y1 + abstand, name, 3.5, "middle")
            else:
                self.text((x0 + x1) / 2, y0 - 4, name, 3.5, "middle")

    def mittellinie(self, a: Ansicht, p1, p2, ueber: float = 4.0) -> None:
        x1, y1 = a.p(p1)
        x2, y2 = a.p(p2)
        n = math.hypot(x2 - x1, y2 - y1) or 1
        ex, ey = (x2 - x1) / n * ueber, (y2 - y1) / n * ueber
        self.linie([(x1 - ex, y1 - ey), (x2 + ex, y2 + ey)], 0.18, "strichpunkt")

    # ------------------------------------------------ Bemaßung
    def mass(self, q1, q2, lage: float, wert: str, richtung: str = "h", text_seite: int = 1) -> None:
        """Maß zwischen den Papierpunkten q1, q2. richtung h: waagerecht, Maßlinie bei y = lage;
        v: senkrecht, Maßlinie bei x = lage. Maßzahl über bzw. links der Maßlinie (ISO 129-1, Methode 1)."""
        (x1, y1), (x2, y2) = q1, q2
        if richtung == "h":
            m1, m2 = (x1, lage), (x2, lage)
            hilfs = [((x1, y1), m1), ((x2, y2), m2)]
        else:
            m1, m2 = (lage, y1), (lage, y2)
            hilfs = [((x1, y1), m1), ((x2, y2), m2)]
        for (pa, pm) in hilfs:
            dx, dy = pm[0] - pa[0], pm[1] - pa[1]
            n = math.hypot(dx, dy)
            if n > 1.5:
                ux, uy = dx / n, dy / n
                self.linie([(pa[0] + ux * 1.0, pa[1] + uy * 1.0), (pm[0] + ux * 2.0, pm[1] + uy * 2.0)], 0.18)
        self.linie([m1, m2], 0.18)
        laenge = math.hypot(m2[0] - m1[0], m2[1] - m1[1])
        breite_t = textbreite(wert, 3.5)
        innen = laenge > max(9.0, breite_t + 7)
        if innen:
            self.pfeil(m1, (m1[0] - m2[0], m1[1] - m2[1]))
            self.pfeil(m2, (m2[0] - m1[0], m2[1] - m1[1]))
        else:
            for mm, o in ((m1, m2), (m2, m1)):
                v = (mm[0] - o[0], mm[1] - o[1])
                n = math.hypot(*v) or 1
                self.linie([mm, (mm[0] + v[0] / n * 6, mm[1] + v[1] / n * 6)], 0.18)
                self.pfeil(mm, (-v[0], -v[1]))
        mx, my = (m1[0] + m2[0]) / 2, (m1[1] + m2[1]) / 2
        if not innen:  # Maßzahl neben das Maß, rechts bzw. oben
            if richtung == "h":
                mx = max(m1[0], m2[0]) + 7 + breite_t / 2
            else:
                my = min(m1[1], m2[1]) - 7 - breite_t / 2
        if richtung == "h":
            self.text(mx, my - 1.2 * text_seite if text_seite > 0 else my + 4.6, wert, 3.5, "middle")
        else:
            self.text(mx - 1.2, my, wert, 3.5, "middle", -90)

    def winkelmass(self, scheitel, r1, r2, radius: float, wert: str) -> None:
        """Winkelmaß als Bogen um `scheitel` zwischen den Richtungen r1 und r2 (Papier)."""
        a1 = math.atan2(r1[1], r1[0])
        a2 = math.atan2(r2[1], r2[0])
        if (a2 - a1) % (2 * math.pi) > math.pi:
            a1, a2 = a2, a1
        schritte = 24
        span = (a2 - a1) % (2 * math.pi)
        pts = [(scheitel[0] + radius * math.cos(a1 + span * i / schritte),
                scheitel[1] + radius * math.sin(a1 + span * i / schritte)) for i in range(schritte + 1)]
        self.linie(pts, 0.18)
        for a, vz in ((a1, -1), (a1 + span, 1)):
            spitze = (scheitel[0] + radius * math.cos(a), scheitel[1] + radius * math.sin(a))
            self.pfeil(spitze, (-math.sin(a) * vz, math.cos(a) * vz))
        am = a1 + span / 2
        self.text(scheitel[0] + (radius + 4) * math.cos(am), scheitel[1] + (radius + 4) * math.sin(am) + 1.2,
                  wert, 3.5, "middle")

    def hinweis(self, ziel, text_pos, s: str, hoehe=3.0) -> None:
        self.linie([ziel, text_pos], 0.18)
        self.kreis(*ziel, 0.5, fuellung="#000")
        rechtsb = text_pos[0] >= ziel[0]
        self.linie([text_pos, (text_pos[0] + (1 if rechtsb else -1) * (len(s) * hoehe * 0.42 + 1), text_pos[1])], 0.18)
        self.text(text_pos[0] + (1 if rechtsb else -1), text_pos[1] - 1, s, hoehe, "start" if rechtsb else "end")

    # ------------------------------------------------ Positionsnummern
    def positionen(self, a: Ansicht, punkte: dict[int, tuple[float, float, float]], abstand: float = 14.0,
                   seiten: str = "lr", grenze: tuple[float, float] = (22.0, 245.0)) -> None:
        """Positionsnummern (Kreis Ø10) in Spalten links und rechts der Ansicht, nach Höhe geordnet, damit
        sich die Hinweislinien nicht kreuzen. punkte: Pos -> 3D-Punkt auf dem Teil."""
        x0, y0, x1, y1 = a.rand()
        mx = (x0 + x1) / 2
        spalten: dict[str, list] = {"l": [], "r": []}
        for pos, p3 in punkte.items():
            px, py = a.p(p3)
            seite = ("l" if px < mx else "r") if seiten == "lr" else seiten
            spalten[seite].append([py, pos, px, py])
        for seite, liste in spalten.items():
            if not liste:
                continue
            liste.sort()
            # Abstand mindestens 11 mm, innerhalb der Grenze
            for i in range(1, len(liste)):
                liste[i][0] = max(liste[i][0], liste[i - 1][0] + 11)
            ueber = liste[-1][0] - grenze[1]
            if ueber > 0:
                for e in liste:
                    e[0] -= ueber
                for i in range(len(liste) - 2, -1, -1):
                    liste[i][0] = min(liste[i][0], liste[i + 1][0] - 11)
            bx = x0 - abstand if seite == "l" else x1 + abstand
            for by, pos, px, py in liste:
                v = (bx - px, by - py)
                nn = math.hypot(*v) or 1
                self.linie([(px, py), (bx - v[0] / nn * 5, by - v[1] / nn * 5)], 0.18)
                self.kreis(px, py, 0.6, fuellung="#000")
                self.kreis(bx, by, 5, 0.35, "#fff")
                self.text(bx, by + 1.75, str(pos), 5, "middle")

    # ------------------------------------------------ Rahmen, Schriftfeld, Tabellen
    def rahmen(self) -> None:
        w, h = self.groesse
        self.rechteck(20, 10, w - 10, h - 10, 0.7)
        for x, y, x2, y2 in ((w / 2, 0, w / 2, 15), (w / 2, h, w / 2, h - 15), (5, h / 2, 25, h / 2),
                             (w, h / 2, w - 15, h / 2)):
            self.linie([(x, y), (x2, y2)], 0.7)
        # Feldeinteilung (ISO 5457): Felder 50 mm, Buchstaben senkrecht, Zahlen waagerecht
        nx, ny = round((w - 30) / 50), round((h - 20) / 50)
        for i in range(1, nx):
            x = 20 + i * (w - 30) / nx
            self.linie([(x, 10), (x, 15)], 0.35)
            self.linie([(x, h - 10), (x, h - 15)], 0.35)
        for i in range(nx):
            x = 20 + (i + 0.5) * (w - 30) / nx
            self.text(x, 14, str(i + 1), 3, "middle")
            self.text(x, h - 11, str(i + 1), 3, "middle")
        for j in range(1, ny):
            y = 10 + j * (h - 20) / ny
            self.linie([(20, y), (25, y)], 0.35)
            self.linie([(w - 10, y), (w - 15, y)], 0.35)
        for j in range(ny):
            y = 10 + (j + 0.5) * (h - 20) / ny
            self.text(22.5, y + 1, "ABCDEFGHJKLMN"[j], 3, "middle")
            self.text(w - 12.5, y + 1, "ABCDEFGHJKLMN"[j], 3, "middle")

    def schriftfeld(self) -> tuple[float, float]:
        """Schriftfeld 180 x 36 unten rechts. Gibt die linke obere Ecke zurück."""
        w, h = self.groesse
        x0, y0 = w - 10 - 180, h - 10 - 36
        k = self.kopf
        self.rechteck(x0, y0, w - 10, h - 10, 0.7, "#fff")
        # Spalten: 60 | 80 | 40
        xa, xb = x0 + 60, x0 + 140
        for x in (xa, xb):
            self.linie([(x, y0), (x, h - 10)], 0.35)
        for i in (1, 2, 3):
            self.linie([(x0, y0 + 9 * i), (xa, y0 + 9 * i)], 0.25)
        for (yy, lab, wert) in ((0, "Projekt", "Fehlstellen-Scan, HNEE"), (9, "Erstellt", f"{k.erstellt}  {k.datum}"),
                                (18, "Geprüft", k.geprueft), (27, "Freigabe", k.freigabe)):
            self.text(x0 + 1.5, y0 + yy + 3, lab, 2.2, farbe="#444")
            self.text(x0 + 1.5, y0 + yy + 7.5, wert, 3.2)
        # Mitte: Titel, Untertitel, Werkstoff/Toleranz
        self.linie([(xa, y0 + 22), (xb, y0 + 22)], 0.25)
        self.linie([(xa, y0 + 29), (xb, y0 + 29)], 0.25)
        self.text(xa + 1.5, y0 + 3, k.art, 2.2, farbe="#444")
        self.text(xa + 40, y0 + 11, k.titel, 5, "middle", fett=True)
        self.text(xa + 40, y0 + 18, k.untertitel, 3.2, "middle")
        self.text(xa + 1.5, y0 + 25, "Werkstoff", 2.2, farbe="#444")
        self.text(xa + 16, y0 + 27.5, k.werkstoff, 3, "start")
        self.text(xa + 1.5, y0 + 32, "Allgemeintoleranz", 2.2, farbe="#444")
        self.text(xa + 25, y0 + 34.5, f"{k.toleranz}   Maße in mm", 3, "start")
        # rechts: Nummer, Index, Blatt, Maßstab, Format, Projektion
        for i in (1, 2, 3):
            self.linie([(xb, y0 + 9 * i), (w - 10, y0 + 9 * i)], 0.25)
        self.linie([(xb + 20, y0 + 9), (xb + 20, y0 + 27)], 0.25)
        self.text(xb + 1.5, y0 + 3, "Zeichnungsnummer", 2.2, farbe="#444")
        self.text(xb + 20, y0 + 8, k.nummer, 4, "middle", fett=True)
        for (xx, yy, lab, wert) in ((0, 9, "Index", k.index), (20, 9, "Blatt", k.blatt),
                                    (0, 18, "Maßstab", k.massstab), (20, 18, "Format", self.format)):
            self.text(xb + xx + 1.5, y0 + yy + 3, lab, 2.2, farbe="#444")
            self.text(xb + xx + 10, y0 + yy + 7.8, wert, 3.5, "middle")
        self._projektionssymbol(xb + 20, y0 + 31.5)
        return x0, y0

    def _projektionssymbol(self, cx: float, cy: float) -> None:
        """Symbol Projektionsmethode 1 (ISO 128-3): Seitenansicht (Kreise) rechts vom Kegelstumpf."""
        self.linie([(cx - 12, cy - 3), (cx - 4, cy - 1.5), (cx - 4, cy + 1.5), (cx - 12, cy + 3), (cx - 12, cy - 3)],
                   0.35)
        self.kreis(cx + 6, cy, 3, 0.35)
        self.kreis(cx + 6, cy, 1.5, 0.35)
        self.linie([(cx - 14, cy), (cx - 2, cy)], 0.18, "strichpunkt")
        self.linie([(cx + 1.5, cy), (cx + 10.5, cy)], 0.18, "strichpunkt")
        self.linie([(cx + 6, cy - 4.5), (cx + 6, cy + 4.5)], 0.18, "strichpunkt")

    def tabelle(self, x0: float, y_unten: float, spalten: list[tuple[str, float, str]], zeilen: list[list[str]],
                zeilenhoehe: float = 5.5, kopf_unten: bool = True, schrift: float = 2.8) -> float:
        """Tabelle (Stückliste nach ISO 7573: Kopf unten, Pos. 1 direkt über dem Kopf). Gibt die Oberkante zurück.
        spalten: (Titel, Breite, Ausrichtung l|r|m)."""
        breite = sum(s[1] for s in spalten)
        n = len(zeilen) + 1
        y_oben = y_unten - n * zeilenhoehe
        self.rechteck(x0, y_oben, x0 + breite, y_unten, 0.5, "#fff")
        reihen = ([None] + zeilen) if not kopf_unten else (list(reversed(zeilen)) + [None])
        for i, z in enumerate(reihen):
            ya = y_oben + i * zeilenhoehe
            if i:
                self.linie([(x0, ya), (x0 + breite, ya)], 0.5 if z is None or reihen[i - 1] is None else 0.18)
            x = x0
            for j, (titel, b, ausr) in enumerate(spalten):
                s = titel if z is None else z[j]
                if ausr == "r":
                    tx, anker = x + b - 1.2, "end"
                elif ausr == "m":
                    tx, anker = x + b / 2, "middle"
                else:
                    tx, anker = x + 1.2, "start"
                maxz = int(b / (schrift * 0.45))
                if len(s) > maxz:
                    s = s[: maxz - 1] + "…"
                self.text(tx, ya + zeilenhoehe / 2 + schrift * 0.36, s, schrift, anker, fett=z is None)
                x += b
        x = x0
        for _, b, _ in spalten[:-1]:
            x += b
            self.linie([(x, y_oben), (x, y_unten)], 0.25)
        return y_oben

    def notiz(self, x: float, y: float, zeilen: list[str], hoehe: float = 3.0, titel: str = "") -> float:
        if titel:
            self.text(x, y, titel, 3.5, fett=True)
            y += 5
        for z in zeilen:
            self.text(x, y, z, hoehe)
            y += hoehe * 1.5
        return y

    def fertig(self) -> None:
        if not getattr(self, "_fertig", False):
            self.rahmen()
            self.schriftfeld()
            self._fertig = True

    def svg(self) -> str:
        self.fertig()
        w, h = self.groesse
        aus = []
        for t in self.teile:
            art = t[0]
            if art == "linie":
                _, pts, breite, strich, farbe = t
                da = {"voll": "", "strich": ' stroke-dasharray="3,1.5"', "strichpunkt":
                      ' stroke-dasharray="12,1.5,0.5,1.5"', "punkt": ' stroke-dasharray="0.5,1"'}[strich]
                d = " ".join(f"{_f(x)},{_f(y)}" for x, y in pts)
                aus.append(f'<polyline points="{d}" fill="none" stroke="{farbe}" stroke-width="{breite}" '
                           f'stroke-linecap="round" stroke-linejoin="round"{da}/>')
            elif art == "rechteck":
                _, x0, y0, x1, y1, breite, fuellung = t
                aus.append(f'<rect x="{_f(x0)}" y="{_f(y0)}" width="{_f(x1 - x0)}" height="{_f(y1 - y0)}" '
                           f'fill="{fuellung}" stroke="#000" stroke-width="{breite}"/>')
            elif art == "text":
                _, x, y, s_, hoehe, anker, drehung, fett, farbe = t
                dreh = f' transform="rotate({_f(drehung)} {_f(x)} {_f(y)})"' if drehung else ""
                gew = ' font-weight="bold"' if fett else ""
                aus.append(f'<text x="{_f(x)}" y="{_f(y)}" font-family="{SCHRIFT}" font-size="{_f(hoehe)}" '
                           f'text-anchor="{anker}" fill="{farbe}"{gew}{dreh}>{html.escape(s_)}</text>')
            elif art == "kreis":
                _, x, y, r, breite, fuellung = t
                aus.append(f'<circle cx="{_f(x)}" cy="{_f(y)}" r="{_f(r)}" fill="{fuellung}" stroke="#000" '
                           f'stroke-width="{breite}"/>')
            elif art == "polygon":
                _, pts, fuellung = t
                d = " ".join(f"{_f(x)},{_f(y)}" for x, y in pts)
                aus.append(f'<polygon points="{d}" fill="{fuellung}" stroke="none"/>')
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{_f(w)}mm" height="{_f(h)}mm" '
                f'viewBox="0 0 {_f(w)} {_f(h)}"><rect width="{_f(w)}" height="{_f(h)}" fill="#fff"/>\n'
                + "\n".join(aus) + "\n</svg>")

    def pdf_inhalt(self) -> bytes:
        """Seiteninhalt als PDF-Operatoren (Einheit mm, y nach unten wie im SVG)."""
        self.fertig()
        w, h = self.groesse
        k = 72 / 25.4
        o = [f"{k:.6f} 0 0 {-k:.6f} 0 {h * k:.4f} cm", "1 J 1 j"]
        for t in self.teile:
            art = t[0]
            if art == "linie":
                _, pts, breite, strich, farbe = t
                o.append(_pdf_farbe(farbe, False) + f" {breite:.3f} w " + _PDF_STRICH[strich])
                o.append(" ".join(f"{x:.3f} {y:.3f} {'m' if i == 0 else 'l'}" for i, (x, y) in enumerate(pts)) + " S")
            elif art == "rechteck":
                _, x0, y0, x1, y1, breite, fuellung = t
                f_ = fuellung != "none"
                o.append(f"0 G {breite:.3f} w [] 0 d " + (_pdf_farbe(fuellung, True) + " " if f_ else "")
                         + f"{x0:.3f} {y0:.3f} {x1 - x0:.3f} {y1 - y0:.3f} re " + ("B" if f_ else "S"))
            elif art == "kreis":
                _, x, y, r, breite, fuellung = t
                f_ = fuellung != "none"
                o.append(f"0 G {breite:.3f} w [] 0 d " + (_pdf_farbe(fuellung, True) + " " if f_ else "")
                         + _pdf_kreis(x, y, r) + (" B" if f_ else " S"))
            elif art == "polygon":
                _, pts, fuellung = t
                o.append(_pdf_farbe(fuellung, True) + " " + " ".join(
                    f"{x:.3f} {y:.3f} {'m' if i == 0 else 'l'}" for i, (x, y) in enumerate(pts)) + " h f")
            elif art == "text":
                _, x, y, s_, hoehe, anker, drehung, fett, farbe = t
                breite_t = textbreite(s_, hoehe, fett)
                versatz = {"start": 0.0, "middle": -breite_t / 2, "end": -breite_t}[anker]
                c, sn = math.cos(math.radians(drehung)), math.sin(math.radians(drehung))
                xs, ys = x + versatz * c, y + versatz * sn
                o.append(f"BT {_pdf_farbe(farbe, True)} /{'F2' if fett else 'F1'} {hoehe * 1.0:.3f} Tf "
                         f"{SCHMAL} Tz {c:.5f} {sn:.5f} {sn:.5f} {-c:.5f} {xs:.3f} {ys:.3f} Tm "
                         f"({_pdf_text(s_)}) Tj ET")
        return "\n".join(o).encode("latin-1")


# Helvetica-Breiten (AFM, 1/1000 em) für Zentrieren und Rechtsbündig; fehlende Zeichen: 556
_HELV = dict(zip(
    " !\"#$%&'()*+,-./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_`abcdefghijklmnopqrstuvwxyz{|}~",
    [278, 278, 355, 556, 556, 889, 667, 191, 333, 333, 389, 584, 278, 333, 278, 278] + [556] * 10
    + [278, 278, 584, 584, 584, 556, 1015, 667, 667, 722, 722, 667, 611, 778, 722, 278, 500, 667, 556, 833, 722, 778,
       667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 278, 278, 278, 469, 556, 333, 556, 556, 500, 556, 556,
       278, 556, 556, 222, 222, 500, 222, 833, 556, 556, 556, 556, 333, 500, 278, 556, 500, 722, 500, 500, 500, 334,
       260, 334, 584], strict=True))
_HELV.update({"ä": 556, "ö": 556, "ü": 556, "Ä": 667, "Ö": 778, "Ü": 722, "ß": 611, "°": 400, "Ø": 778, "ø": 611,
              "±": 584, "×": 584, "…": 1000, "„": 333, "“": 333, "–": 556, "²": 333, "³": 333, "µ": 556, "é": 556})
_HELV_FETT = {c: round(v * 1.05) for c, v in _HELV.items()}
SCHMAL = 82  # horizontale Skalierung in %, schmale Schrift wie ISO 3098 Typ B
_PDF_STRICH = {"voll": "[] 0 d", "strich": "[3 1.5] 0 d", "strichpunkt": "[12 1.5 0.5 1.5] 0 d", "punkt": "[0.5 1] 0 d"}


def textbreite(s: str, hoehe: float, fett: bool = False) -> float:
    tab = _HELV_FETT if fett else _HELV
    return sum(tab.get(c, 556) for c in s) / 1000 * hoehe * SCHMAL / 100


def _pdf_farbe(farbe: str, fuellen: bool) -> str:
    if farbe in ("none", ""):
        farbe = "#fff"
    farbe = farbe.lstrip("#")
    if len(farbe) == 3:
        farbe = "".join(c * 2 for c in farbe)
    r, g, b = (int(farbe[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return f"{r:.3f} {g:.3f} {b:.3f} {'rg' if fuellen else 'RG'}"


def _pdf_kreis(x: float, y: float, r: float) -> str:
    c = 0.5523 * r
    return (f"{x + r:.3f} {y:.3f} m {x + r:.3f} {y + c:.3f} {x + c:.3f} {y + r:.3f} {x:.3f} {y + r:.3f} c "
            f"{x - c:.3f} {y + r:.3f} {x - r:.3f} {y + c:.3f} {x - r:.3f} {y:.3f} c "
            f"{x - r:.3f} {y - c:.3f} {x - c:.3f} {y - r:.3f} {x:.3f} {y - r:.3f} c "
            f"{x + c:.3f} {y - r:.3f} {x + r:.3f} {y - c:.3f} {x + r:.3f} {y:.3f} c")


def _pdf_text(s: str) -> str:
    ersatz = {"„": '"', "“": '"', "–": "-", "…": "...", "²": "\xb2", "³": "\xb3"}
    s = "".join(ersatz.get(c, c) for c in s)
    roh = s.encode("cp1252", errors="replace").decode("latin-1")
    return roh.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def pdf(blaetter: list[Blatt], ziel: Path) -> None:
    """Blätter zu einem mehrseitigen PDF (eigener, kleiner PDF-Schreiber, Schriften Helvetica, WinAnsi)."""
    objekte: list[bytes] = []

    def neu(inhalt: bytes) -> int:
        objekte.append(inhalt)
        return len(objekte)

    f1 = neu(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    f2 = neu(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")
    seiten_nr = neu(b"")  # Platzhalter Pages
    kinder = []
    for b in blaetter:
        w, h = b.groesse
        k = 72 / 25.4
        daten = zlib.compress(b.pdf_inhalt())
        strom = neu(b"<< /Length %d /Filter /FlateDecode >>\nstream\n" % len(daten) + daten + b"\nendstream")
        kinder.append(neu((f"<< /Type /Page /Parent {seiten_nr} 0 R /MediaBox [0 0 {w * k:.2f} {h * k:.2f}] "
                           f"/Resources << /Font << /F1 {f1} 0 R /F2 {f2} 0 R >> >> /Contents {strom} 0 R >>")
                          .encode()))
    objekte[seiten_nr - 1] = (f"<< /Type /Pages /Kids [{' '.join(f'{n} 0 R' for n in kinder)}] "
                              f"/Count {len(kinder)} >>").encode()
    katalog = neu(f"<< /Type /Catalog /Pages {seiten_nr} 0 R >>".encode())
    aus = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    lagen = []
    for i, inhalt in enumerate(objekte, 1):
        lagen.append(len(aus))
        aus += f"{i} 0 obj\n".encode() + inhalt + b"\nendobj\n"
    xref = len(aus)
    aus += f"xref\n0 {len(objekte) + 1}\n0000000000 65535 f \n".encode()
    for lage in lagen:
        aus += f"{lage:010d} 00000 n \n".encode()
    aus += (f"trailer\n<< /Size {len(objekte) + 1} /Root {katalog} 0 R >>\nstartxref\n{xref}\n%%EOF\n").encode()
    ziel.parent.mkdir(parents=True, exist_ok=True)
    ziel.write_bytes(bytes(aus))
