"""Ebene 2: Bewegung und Mechanik des Schlittens. Liefert Störungen der Kopflage für lichtschnitt.scanne.

Koordinaten wie im Balkenmodell: x längs, u über die gescannte Seite, w zur Kamera hin. Alle Längen mm,
Kräfte N, Massen kg. Alle Zahlenwerte in den Voreinstellungen sind Annahmen (siehe Bericht), keine Messwerte.
"""

import math
from dataclasses import dataclass

import numpy as np

G = 9.81


@dataclass(frozen=True)
class Fuehrung:
    """Schiene aus Profilstücken (Stückliste A1.1: drei 1-m-Profile 2040), auf Holz geschraubt."""

    segment: float = 1000.0
    geradheit: float = 0.3  # größte Pfeilhöhe je Profilstück, je Richtung
    stoss_versatz: float = 0.1  # Höhenversatz eines Stücks gegen die Sollage
    stoss_knick_grad: float = 0.02  # Schräglage eines Stücks
    auflage_abstand: float = 500.0  # Schraubpunkte auf dem Holz
    profil_I: float = 7000.0  # Flächenmoment in Schwerkraftrichtung, mm^4
    E: float = 70000.0  # Aluminium, N/mm^2
    kopf_masse: float = 1.0  # Schlitten, Säule, Ausleger, Kamera, Laser
    unterbau_pfeil: float = 0.0  # Verzug des Holzunterbaus über die ganze Schiene, je Richtung
    schienen_laenge: float = 3000.0
    schwerkraft: str = "w"  # "w": Kamera blickt von oben auf die Seite, "u": Kamera blickt waagerecht
    radstand: float = 80.0  # Abstand der Rollen in Fahrtrichtung
    start: float = 250.0  # Balkenanfang auf der Schiene
    seed: int = 1


@dataclass(frozen=True)
class Wagen:
    """Spiel der Rollen: kleine, nicht wiederholbare Kippbewegungen (jede Fahrt anders)."""

    spiel_grad: float = 0.02
    hebel_u: float = 200.0  # Kamera seitlich neben der Schienenachse
    hebel_w: float = 400.0  # Kamera über der Schienenachse (Säule)
    seed: int = 0


@dataclass(frozen=True)
class Weggeber:
    """Woher das System den Stand kennt: "schritte" (Motor und Riemen) oder "messrad" am Balken."""

    art: str = "schritte"
    riemen_EA: float = 25000.0  # Dehnsteifigkeit GT2 6 mm, N
    zugkraft: float = 5.0  # Rollwiderstand und Kabel bei konstanter Fahrt
    riemen_vorlauf: float = 150.0  # freie Riemenlänge Motor bis Balkenanfang
    weg_je_umdrehung: float = 40.0  # GT2, 20 Zähne
    exzentrizitaet: float = 0.02  # Rundlauf der Riemenscheibe
    messrad_massfehler: float = 0.003  # relativer Fehler des Raddurchmessers (0 = kalibriert)
    messrad_schlupf: float = 0.02  # Zufallsschritt je mm Weg (Wurzelgesetz), Holzoberfläche
    seed: int = 0


@dataclass(frozen=True)
class Schwingung:
    """Ausleger als Kragarm mit Kamera am Ende, angeregt durch die Drehmomentwelligkeit des Schrittmotors."""

    arm_laenge: float = 300.0
    arm_I: float = 7000.0
    E: float = 70000.0
    masse: float = 0.3
    daempfung: float = 0.02
    anregung: float = 0.005  # Auslenkung ohne Resonanz
    periode: float = 0.8  # Weg je elektrischer Periode: 4 Vollschritte x 0,2 mm

    def eigenfrequenz(self):
        k = 3 * self.E * self.arm_I / self.arm_laenge ** 3 * 1000  # N/m
        return math.sqrt(k / self.masse) / (2 * math.pi)

    def anregungsfrequenz(self, geschwindigkeit):
        return geschwindigkeit / self.periode

    def amplitude(self, geschwindigkeit):
        r = self.anregungsfrequenz(geschwindigkeit) / self.eigenfrequenz()
        return self.anregung / math.sqrt((1 - r * r) ** 2 + (2 * self.daempfung * r) ** 2)

    def resonanz_geschwindigkeit(self):
        return self.eigenfrequenz() * self.periode


def profilstuecke(f, rng):
    """Je Profilstück und Richtung (u, w): Versatz, Schräge, Pfeil (Zufall in den Grenzen)."""
    n = int(math.ceil(f.schienen_laenge / f.segment)) + 1
    knick = math.radians(f.stoss_knick_grad)
    stuecke = {r: [(rng.uniform(-f.stoss_versatz, f.stoss_versatz), rng.uniform(-knick, knick),
                    rng.uniform(-f.geradheit, f.geradheit)) for _ in range(n)] for r in ("u", "w")}
    stuecke["unterbau"] = {r: f.unterbau_pfeil * rng.choice((-1.0, 1.0)) for r in ("u", "w")}
    return stuecke


def schiene(f, stuecke, x, richtung):
    """Lage der Schiene (ohne Last) an der Schienenstelle x in Richtung u oder w."""
    x = np.asarray(x, dtype=float)
    i = np.clip((x // f.segment).astype(int), 0, len(stuecke[richtung]) - 1)
    t = x - i * f.segment
    teile = np.array(stuecke[richtung])
    versatz, schraeg, pfeil = teile[i, 0], teile[i, 1], teile[i, 2]
    s = t / f.segment
    g = np.clip(x / f.schienen_laenge, 0, 1)
    unterbau = 4 * stuecke["unterbau"][richtung] * g * (1 - g)
    return versatz + schraeg * (t - f.segment / 2) + 4 * pfeil * s * (1 - s) + unterbau


def durchbiegung_last(f, x):
    """Durchbiegung der Schiene unter dem Schlitten an der Laststelle (Einfeldträger zwischen zwei Schrauben)."""
    a = np.mod(np.asarray(x, dtype=float), f.auflage_abstand)
    b = f.auflage_abstand - a
    F = f.kopf_masse * G
    return F * a * a * b * b / (3 * f.E * f.profil_I * f.auflage_abstand)


def _drehung(rx, ru, rw):
    """Kleine Drehung (x, u, w) um die Achsen x, u, w, Rodrigues."""
    v = np.array([rx, ru, rw], dtype=float)
    th = np.linalg.norm(v)
    if th < 1e-15:
        return np.eye(3)
    k = v / th
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + math.sin(th) * K + (1 - math.cos(th)) * K @ K


def stoerung(geschwindigkeit, fuehrung=None, wagen=None, weggeber=None, schwingung=None):
    """Baut die Störfunktion xs_wahr -> (xs_mess, R, dT) für lichtschnitt.scanne. None = ideal."""
    stuecke = profilstuecke(fuehrung, np.random.default_rng(fuehrung.seed)) if fuehrung else None
    rng_w = np.random.default_rng(1000 + wagen.seed) if wagen else None
    spiel = None
    if wagen:
        amp = math.radians(wagen.spiel_grad)
        phasen = [rng_w.uniform(0, 2 * math.pi, 3) for _ in range(3)]
        spiel = (amp, phasen)
    if weggeber and weggeber.art == "messrad":
        rng_m = np.random.default_rng(2000 + weggeber.seed)
        schlupf = {"stand": 0.0, "x": 0.0, "rng": rng_m}
    if schwingung:
        amp_s = schwingung.amplitude(geschwindigkeit)
        om = 2 * math.pi * schwingung.anregungsfrequenz(geschwindigkeit)

    def lage(xs):
        rx = ru = rw = 0.0
        d = np.zeros(3)
        if stuecke is not None:
            f = fuehrung
            xg = xs + f.start
            raeder = np.array([xg - f.radstand / 2, xg + f.radstand / 2])
            for richtung, idx in (("u", 1), ("w", 2)):
                y = schiene(f, stuecke, raeder, richtung)
                if f.schwerkraft == richtung:
                    y = y - durchbiegung_last(f, raeder)
                d[idx] += y.mean()
                steig = (y[1] - y[0]) / f.radstand
                if richtung == "w":
                    ru += -steig
                else:
                    rw += steig
        if spiel is not None:
            amp, phasen = spiel
            wl = (70.0, 230.0, 610.0)
            werte = [amp * sum(math.sin(2 * math.pi * xs / lam + p) for lam, p in zip(wl, ph, strict=True)) / 3 for ph in phasen]
            rx += werte[0]
            ru += werte[1]
            rw += werte[2]
        R = _drehung(rx, ru, rw)
        if wagen:
            h = np.array([0.0, wagen.hebel_u, wagen.hebel_w])
            d = d + (R - np.eye(3)) @ h
        if schwingung:
            d[2] += amp_s * math.sin(om * xs / geschwindigkeit)
        xs_mess = xs
        if weggeber:
            if weggeber.art == "schritte":
                frei = weggeber.riemen_vorlauf + xs
                xs_mess = xs + weggeber.zugkraft * frei / weggeber.riemen_EA \
                    + weggeber.exzentrizitaet * math.sin(2 * math.pi * xs / weggeber.weg_je_umdrehung)
            else:
                dx = xs - schlupf["x"]
                if dx > 0:
                    schlupf["stand"] += schlupf["rng"].normal(0, weggeber.messrad_schlupf * math.sqrt(dx))
                    schlupf["x"] = xs
                xs_mess = xs * (1 + weggeber.messrad_massfehler) + schlupf["stand"]
        return xs_mess, R, d

    return lage


def durchbiegung_balken(seite, tiefe, laenge, boecke_abstand, dichte=450.0, E=11000.0, senkrecht="tiefe"):
    """Durchbiegung des Balkens in Feldmitte unter Eigengewicht auf zwei Böcken (Einfeldträger, ohne Überstand).

    senkrecht: welches Maß senkrecht steht ("tiefe" = Kamera blickt von oben auf die Seite).
    Fichte rund 450 kg/m^3 und E rund 11.000 N/mm^2 (Richtwerte, Altholz kann abweichen).
    """
    hoch, breit = (tiefe, seite) if senkrecht == "tiefe" else (seite, tiefe)
    masse = dichte * seite * tiefe * laenge * 1e-9
    q = masse * G / laenge
    flaechenmoment = breit * hoch ** 3 / 12
    return 5 * q * boecke_abstand ** 4 / (384 * E * flaechenmoment)
