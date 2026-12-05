"""Balkenmodell für die Simulation: Querschnitt mit Baumkante, Krümmung und Verdrehung über die Länge.

Koordinaten: x längs (0 bis laenge), u über die gescannte Seite, w zur Kamera hin (0 = Sollfläche).
Der Balken wird so gelegt, dass die gescannte Seite bei w = 0 liegt; Krümmung schiebt sie zur Kamera,
Verdrehung dreht den Querschnitt um die Balkenachse.
"""

import math
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Balken:
    laenge: float = 2500.0
    seite: float = 240.0  # Höhe der gescannten Seite (u)
    tiefe: float = 180.0  # Maß senkrecht zur gescannten Seite (w)
    krummung: float = 0.0  # Pfeilhöhe in mm über die ganze Länge, + zur Kamera
    verdrehung_grad: float = 0.0  # Drehwinkel zwischen den Enden
    baumkante: float = 0.0  # Kantenlänge der Fehlkante an der Ecke u+ / w+ (45°)

    def querschnitt(self):
        """Eckpunkte (u, w) des Querschnitts, Achse im Ursprung, gescannte Seite bei w = +tiefe/2."""
        a, b, k = self.seite / 2, self.tiefe / 2, self.baumkante
        punkte = [(-a, -b), (a, -b)]
        if k > 0:
            punkte += [(a, b - k), (a - k, b)]
        else:
            punkte += [(a, b)]
        punkte += [(-a, b)]
        return np.array(punkte, dtype=float)

    def drehwinkel(self, x):
        """Verdrehung in Radiant, linear über die Länge, Mitte = 0."""
        return math.radians(self.verdrehung_grad) * (np.asarray(x, dtype=float) / self.laenge - 0.5)

    def bogen(self, x):
        """Auslenkung der Achse zur Kamera (Parabel, Enden 0, Mitte = krummung)."""
        t = np.asarray(x, dtype=float) / self.laenge
        return 4 * self.krummung * t * (1 - t)

    def flaeche(self, x, u):
        """w der Oberfläche, die die Kamera sieht (obere Hülle des Querschnitts), NaN neben dem Balken.

        x und u gleich lange Arrays (oder Skalare).
        """
        x, u = np.broadcast_arrays(np.asarray(x, dtype=float), np.asarray(u, dtype=float))
        q = self.querschnitt()
        phi = self.drehwinkel(x)
        # Punkt (u, w) im gedrehten Querschnitt: statt Polygon zu drehen, u-Gerade zurückdrehen.
        # Kante von p0 nach p1, gedreht um phi: schneide mit senkrechter Geraden u = const.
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
                t = (u - u0) / du
            ok = (np.abs(du) > 1e-12) & (t >= 0) & (t <= 1)
            w = w0 + t * (w1 - w0)
            ergebnis = np.where(ok, np.maximum(ergebnis, w), ergebnis)
        ergebnis = np.where(np.isfinite(ergebnis), ergebnis - self.tiefe / 2 + self.bogen(x), np.nan)
        return ergebnis

    def kanten(self, x):
        """(u_min, u_max) der sichtbaren Seite bei x."""
        q = self.querschnitt()
        phi = float(self.drehwinkel(x))
        u = math.cos(phi) * q[:, 0] - math.sin(phi) * q[:, 1]
        return float(u.min()), float(u.max())
