"""Balkenmodell für die Simulation: Querschnitt mit Baumkanten, Krümmung und Verdrehung über die Länge.

Koordinaten im Scanner: x längs, u über die gescannte Seite, w zur Kamera hin (0 = Sollage der gescannten Seite).
Koordinaten im Balken: p (Breite) und q (Höhe). Seite 0 liegt bei q = +tiefe/2, Seite 1 bei p = +seite/2,
Seite 2 bei q = -tiefe/2, Seite 3 bei p = -seite/2. drehung_lage = 90 * i legt Seite i nach oben zur Kamera.
Ecken: 0 = zwischen Seite 0 und 1, 1 = zwischen 1 und 2, 2 = zwischen 2 und 3, 3 = zwischen 3 und 0.
"""

import math
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Balken:
    laenge: float = 2500.0
    seite: float = 240.0  # Breite p (Seite 0 und 2)
    tiefe: float = 180.0  # Höhe q (Seite 1 und 3)
    krummung: float = 0.0  # Pfeilhöhe in q über die ganze Länge
    verdrehung_grad: float = 0.0  # Drehwinkel zwischen den Enden
    baumkante: float = 0.0  # Kurzform: Baumkante an Ecke 0 (45°, Schenkellänge)
    krummung_p: float = 0.0  # Pfeilhöhe in p
    baumkanten: tuple = (0.0, 0.0, 0.0, 0.0)  # Schenkellänge je Ecke 0-3, zusätzlich zu baumkante
    drehung_lage: float = 0.0  # Lage beim Scan: 90 * Seite plus Fehler beim Drehen
    versatz_x: float = 0.0  # Lage beim Scan: Anfang des Balkens auf der Schiene
    versatz_u: float = 0.0
    versatz_w: float = 0.0

    def ecken(self):
        return (self.baumkanten[0] + self.baumkante,) + tuple(self.baumkanten[1:])

    def querschnitt(self):
        """Eckpunkte (p, q) des Querschnitts gegen den Uhrzeigersinn, Achse im Ursprung."""
        a, b = self.seite / 2, self.tiefe / 2
        ecken = ((a, b), (a, -b), (-a, -b), (-a, b))  # Ecke 0..3
        c = self.ecken()
        punkte = []
        # Reihenfolge gegen den Uhrzeigersinn: Ecke 1, 0, 3, 2
        for i in (1, 0, 3, 2):
            ex, ey = ecken[i]
            k = c[i]
            if k <= 0:
                punkte.append((ex, ey))
                continue
            sx, sy = math.copysign(1, ex), math.copysign(1, ey)
            # vorher die Kante, aus der wir kommen, nachher die nächste (gegen den Uhrzeigersinn)
            if i in (1, 3):
                punkte += [(ex - sx * k, ey), (ex, ey - sy * k)]
            else:
                punkte += [(ex, ey - sy * k), (ex - sx * k, ey)]
        return np.array(punkte, dtype=float)

    def flaeche_netto(self):
        return self.seite * self.tiefe - sum(k * k / 2 for k in self.ecken())

    def volumen(self):
        return self.flaeche_netto() * self.laenge

    def seite_oben(self):
        return int(round(self.drehung_lage / 90.0)) % 4

    def oben_halbe(self):
        """Halbes Nennmaß senkrecht zur oben liegenden Seite (deren Sollage ist w = 0)."""
        return (self.tiefe if self.seite_oben() % 2 == 0 else self.seite) / 2

    def drehwinkel(self, x):
        """Verdrehung in Radiant, linear über die Länge, Mitte = 0 (x im Balken)."""
        return math.radians(self.verdrehung_grad) * (np.asarray(x, dtype=float) / self.laenge - 0.5)

    def bogen(self, x):
        """Auslenkung der Achse (p, q) im Balken, Parabel, Enden 0."""
        t = np.asarray(x, dtype=float) / self.laenge
        f = 4 * t * (1 - t)
        return self.krummung_p * f, self.krummung * f

    def flaeche(self, x, u):
        """w der Oberfläche, die die Kamera sieht (obere Hülle des Querschnitts), NaN neben dem Balken."""
        x, u = np.broadcast_arrays(np.asarray(x, dtype=float), np.asarray(u, dtype=float))
        xb = x - self.versatz_x
        q = self.querschnitt()
        lage = math.radians(self.drehung_lage)
        phi = lage + self.drehwinkel(xb)
        bp, bq = self.bogen(xb)
        cl, sl = math.cos(lage), math.sin(lage)
        bu = cl * bp - sl * bq + self.versatz_u
        bw = sl * bp + cl * bq + self.versatz_w
        uu = u - bu
        ergebnis = np.full(x.shape, -np.inf)
        c, s = np.cos(phi), np.sin(phi)
        for i in range(len(q)):
            p0, p1 = q[i], q[(i + 1) % len(q)]
            u0 = c * p0[0] - s * p0[1]
            w0 = s * p0[0] + c * p0[1]
            u1 = c * p1[0] - s * p1[1]
            w1 = s * p1[0] + c * p1[1]
            du = u1 - u0
            with np.errstate(divide="ignore", invalid="ignore"):
                t = (uu - u0) / du
            ok = (np.abs(du) > 1e-12) & (t >= 0) & (t <= 1)
            w = w0 + t * (w1 - w0)
            ergebnis = np.where(ok, np.maximum(ergebnis, w), ergebnis)
        drauf = np.isfinite(ergebnis) & (xb >= 0) & (xb <= self.laenge)
        return np.where(drauf, ergebnis - self.oben_halbe() + bw, np.nan)

    def kanten(self, x):
        """(u_min, u_max) der sichtbaren Seite bei x (Lage 0, ohne Versatz)."""
        q = self.querschnitt()
        phi = float(self.drehwinkel(x)) + math.radians(self.drehung_lage)
        u = math.cos(phi) * q[:, 0] - math.sin(phi) * q[:, 1]
        return float(u.min()), float(u.max())
