"""Kamera- und Optikgrößen für den Lichtschnitt-Scanner.

Alle Längen in mm. Lochkameramodell (dünne Linse), Abstand = Abstand Objektiv zu Holzfläche.
"""

import math
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Kamera:
    name: str
    pixel_x: int  # Pixel quer zur Fahrtrichtung (über die Balkenseite, Kamera hochkant)
    pixel_y: int  # Pixel in Fahrtrichtung
    pitch: float  # Pixelkante in mm
    brennweite: float
    blende: float
    bilder_je_s: float
    unschaerfe_px: float = 2.0  # zulässiger Unschärfekreis in Pixeln

    @property
    def sensor_x(self):
        return self.pixel_x * self.pitch

    @property
    def sensor_y(self):
        return self.pixel_y * self.pitch


# Raspberry Pi HQ Camera (IMX477), 1,55 µm, 4056 x 3040. Bildraten der Sensormodi laut Raspberry-Pi-Doku
# (hier nicht erneut geprüft). Binning verdoppelt die effektive Pixelkante.
HQ_VOLL = Kamera("HQ 4056x3040", 4056, 3040, 0.00155, 6.0, 4.0, 10)
HQ_BINNING = Kamera("HQ 2028x1520 (2x2)", 2028, 1520, 0.0031, 6.0, 4.0, 40)
HQ_SCHNELL = Kamera("HQ 1332x990 (Ausschnitt, 2x2)", 1332, 990, 0.0031, 6.0, 4.0, 120)
MODI = (HQ_VOLL, HQ_BINNING, HQ_SCHNELL)
# iPhone 16, Hauptkamera im 4K-Video (Jan 08.12.2026: Handy per MagSafe statt HQ Camera). Annahmen aus Apples
# Angaben, nicht nachgemessen: 26 mm Kleinbild-Äquivalent, Sensor etwa 8,1 x 6,0 mm (12 MP mit 2 µm), daraus
# Brennweite etwa 6,06 mm; 4K-Video 3840 x 2160 über die volle Sensorbreite, also etwa 2,1 µm je Bildpunkt; 30 Bilder/s
# (60 möglich). Lange Bildseite = lange Seite des Handys, im Halter quer zum Balken.
IPHONE16_4K = Kamera("iPhone 16 4K-Video", 3840, 2160, 0.0021, 6.06, 1.6, 30)


def mit(kamera, **aenderung):
    return replace(kamera, **aenderung)


def sichtfeld(kamera, abstand):
    """(quer, laengs) in mm auf der Fläche im Abstand."""
    m = abstand / kamera.brennweite
    return kamera.sensor_x * m, kamera.sensor_y * m


def mm_pro_pixel(kamera, abstand):
    return kamera.pitch * abstand / kamera.brennweite


def schaerfentiefe(kamera, abstand):
    """(nah, fern) in mm. fern = inf, wenn hinter der hyperfokalen Distanz."""
    c = kamera.unschaerfe_px * kamera.pitch
    h = kamera.brennweite ** 2 / (kamera.blende * c) + kamera.brennweite
    nah = abstand * (h - kamera.brennweite) / (h + abstand - 2 * kamera.brennweite)
    fern = math.inf if abstand >= h else abstand * (h - kamera.brennweite) / (h - abstand)
    return nah, fern


def tiefe_pro_pixel(kamera, abstand, laserwinkel_grad):
    """Tiefenänderung je Pixel Linienversatz. Kamera senkrecht, Laserebene um laserwinkel gekippt."""
    return mm_pro_pixel(kamera, abstand) / math.tan(math.radians(laserwinkel_grad))


def querschnitt_abstand(kamera, geschwindigkeit):
    """Abstand zweier Laserquerschnitte in Fahrtrichtung (mm)."""
    return geschwindigkeit / kamera.bilder_je_s


def bewegungsunschaerfe_px(kamera, abstand, geschwindigkeit, belichtung_s):
    return geschwindigkeit * belichtung_s / mm_pro_pixel(kamera, abstand)


def laserlinie_laenge(abstand, faecher_grad):
    return 2 * abstand * math.tan(math.radians(faecher_grad / 2))
