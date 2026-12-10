"""Ablaufsteuerung des Scanners: Befehle, wie sie später der Pi abarbeitet, und ihre Simulation.

Ablauf je Balken: Referenzfahrt zum Endschalter, dann für jede der vier Seiten: im Eilgang zum Scananfang, Laser und
Kamera an, mit fester Geschwindigkeit über den Balken, Kamera und Laser aus, im Eilgang zurück, warten, bis der
Balken von Hand um 90° gedreht ist. Am Ende Parkstellung.

Gescannt wird immer in dieselbe Richtung: Umkehrspiel und Riemendehnung sind dann bei jeder Seite gleich und werden
wie in der Referenzfahrt abgezogen (simulation/mechanik.py).

ausfuehren() spielt die Befehle mit Rampen (Trapezprofil) durch und prüft, was die echte Steuerung prüfen muss:
Fahren erst nach der Referenzfahrt, Ziele innerhalb der Endschalter, Schrittfrequenz des Motors, Drehen nur im
Stillstand und mit Laser aus. Das Ergebnis (Verlauf) liefert Lage, Laser, Kamera und Balkendrehung zu jeder Zeit
und die Keyframes für die Blender-Szene (simulation/blender_export.py).

Weltlage wie modell.py: x längs der Schiene ab Balkenanfang, mm, s.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field


class Steuerfehler(Exception):
    """Befehl, den die echte Steuerung ablehnen muss."""


@dataclass(frozen=True)
class Maschine:
    weg_von: float = -290.0  # Endschalter am Schienenanfang (Schlittenmitte), Schiene ab -350 (modell.Anordnung)
    weg_bis: float = 2590.0  # Endschalter am Schienenende (3 m Schiene)
    schritte_je_mm: float = 80.0  # 200 Vollschritte x 16 Mikroschritte / (GT2-Scheibe 20 Zähne x 2 mm)
    max_schrittfrequenz: float = 20000.0  # Hz, sicher für Nema 17 mit 16 Mikroschritten (angenommen)
    beschleunigung: float = 300.0  # mm/s²
    referenz_schnell: float = 50.0  # Referenzfahrt: erst zügig auf den Endschalter ...
    referenz_v: float = 5.0  # ... zurück, langsam noch einmal drauf (genauer Schaltpunkt)
    freifahren: float = 5.0  # danach vom Endschalter weg, das ist die Nullstellung
    start_x: float = 1200.0  # wo der Schlitten beim Einschalten steht (der Steuerung unbekannt)


# Befehle
@dataclass(frozen=True)
class Referenz:
    pass


@dataclass(frozen=True)
class Fahre:
    ziel: float
    v: float


@dataclass(frozen=True)
class Laser:
    an: bool


@dataclass(frozen=True)
class Licht:
    """LED-Leisten neben der Kamera (Jan 05.12.2026: ohne Licht keine Oberflächenbilder)."""

    an: bool


@dataclass(frozen=True)
class Kamera:
    an: bool
    bilder_je_s: float = 40.0


@dataclass(frozen=True)
class Drehen:
    """Warten, bis der Balken von Hand gedreht ist (am Gerät: Knopf). seite = danach oben liegende Seite."""

    seite: int
    dauer: float = 20.0


@dataclass(frozen=True)
class Abschnitt:
    art: str  # "referenz", "fahrt", "scan", "drehen", "schalten"
    t0: float
    t1: float
    x0: float
    x1: float
    v: float = 0.0  # Höchstgeschwindigkeit der Fahrt
    beschleunigung: float = 0.0
    laser: bool = False
    kamera: bool = False
    bilder_je_s: float = 0.0
    seite: int = 1  # oben liegende Seite (bei "drehen": die neue)
    licht: bool = False

    def lage(self, t):
        """x zur Zeit t innerhalb des Abschnitts (Trapez- oder Dreiecksprofil)."""
        if self.art not in ("fahrt", "scan", "referenz") or self.x1 == self.x0:
            return self.x0
        d, a = abs(self.x1 - self.x0), self.beschleunigung
        s = _weg(d, self.v, a, min(max(t - self.t0, 0.0), self.t1 - self.t0))
        return self.x0 + math.copysign(s, self.x1 - self.x0)


def _fahrzeit(d, v, a):
    """Dauer einer Fahrt über d mit Höchstgeschwindigkeit v und Beschleunigung a (Start und Ziel im Stillstand)."""
    if d <= 0:
        return 0.0
    if d >= v * v / a:  # Trapez
        return d / v + v / a
    return 2 * math.sqrt(d / a)  # Dreieck


def _weg(d, v, a, t):
    """Zurückgelegter Weg nach t."""
    vp = min(v, math.sqrt(d * a))
    ta = vp / a
    gesamt = _fahrzeit(d, v, a)
    if t <= ta:
        return 0.5 * a * t * t
    if t >= gesamt - ta:
        r = max(gesamt - t, 0.0)
        return d - 0.5 * a * r * r
    return 0.5 * a * ta * ta + vp * (t - ta)


@dataclass
class Verlauf:
    abschnitte: list = field(default_factory=list)

    @property
    def dauer(self):
        return self.abschnitte[-1].t1 if self.abschnitte else 0.0

    def abschnitt(self, t):
        for a in self.abschnitte:
            if t < a.t1:
                return a
        return self.abschnitte[-1]

    def lage(self, t):
        return self.abschnitt(t).lage(t)

    def bilder(self):
        """Aufnahmen: Liste (t, x, seite), im festen Takt, solange die Kamera an ist und der Schlitten fährt."""
        aus = []
        for a in self.abschnitte:
            if a.kamera and a.art == "scan" and a.bilder_je_s > 0:
                n = int((a.t1 - a.t0) * a.bilder_je_s)
                aus += [(a.t0 + k / a.bilder_je_s, a.lage(a.t0 + k / a.bilder_je_s), a.seite) for k in range(n + 1)]
        return aus


def ausfuehren(befehle, m: Maschine | None = None) -> Verlauf:
    """Befehle der Reihe nach abarbeiten. Steuerfehler bei allem, was die echte Steuerung ablehnen muss."""
    m = m or Maschine()
    v_max = m.max_schrittfrequenz / m.schritte_je_mm
    ver = Verlauf()
    t, x, referenziert, laser, kamera, fps, seite = 0.0, m.start_x, False, False, False, 0.0, 1
    licht = False

    def fahrt(art, ziel, v):
        nonlocal t, x
        dauer = _fahrzeit(abs(ziel - x), v, m.beschleunigung)
        ver.abschnitte.append(Abschnitt(art, t, t + dauer, x, ziel, v, m.beschleunigung, laser, kamera, fps, seite,
                                            licht))
        t, x = t + dauer, ziel

    for b in befehle:
        if isinstance(b, Referenz):
            if laser or kamera:
                raise Steuerfehler("Referenzfahrt nur mit Laser und Kamera aus")
            fahrt("referenz", m.weg_von, m.referenz_schnell)
            fahrt("referenz", m.weg_von + m.freifahren, m.referenz_v)
            fahrt("referenz", m.weg_von, m.referenz_v)
            fahrt("referenz", m.weg_von + m.freifahren, m.referenz_v)
            referenziert = True
        elif isinstance(b, Fahre):
            if not referenziert:
                raise Steuerfehler("Fahren erst nach der Referenzfahrt (Lage unbekannt)")
            if not m.weg_von + m.freifahren <= b.ziel <= m.weg_bis:
                raise Steuerfehler(f"Ziel {b.ziel:.0f} mm außerhalb der Endschalter")
            if not 0 < b.v <= v_max:
                raise Steuerfehler(f"{b.v:.0f} mm/s geht nicht, höchstens {v_max:.0f} mm/s (Schrittfrequenz)")
            fahrt("scan" if kamera else "fahrt", b.ziel, b.v)
        elif isinstance(b, Laser):
            laser = b.an
            ver.abschnitte.append(Abschnitt("schalten", t, t, x, x, laser=laser, kamera=kamera, seite=seite,
                                            licht=licht))
        elif isinstance(b, Licht):
            licht = b.an
            ver.abschnitte.append(Abschnitt("schalten", t, t, x, x, laser=laser, kamera=kamera, seite=seite,
                                            licht=licht))
        elif isinstance(b, Kamera):
            kamera, fps = b.an, (b.bilder_je_s if b.an else 0.0)
            ver.abschnitte.append(Abschnitt("schalten", t, t, x, x, laser=laser, kamera=kamera,
                                            bilder_je_s=fps, seite=seite, licht=licht))
        elif isinstance(b, Drehen):
            if laser:
                raise Steuerfehler("Drehen von Hand nur mit Laser aus")
            if kamera:
                raise Steuerfehler("Drehen nur mit Kamera aus")
            if licht:
                raise Steuerfehler("Drehen nur mit Licht aus (blendet)")
            if b.seite != seite % 4 + 1:
                raise Steuerfehler(f"nach Seite {seite} kommt Seite {seite % 4 + 1}, nicht {b.seite}")
            seite = b.seite
            ver.abschnitte.append(Abschnitt("drehen", t, t + b.dauer, x, x, seite=seite))
            t += b.dauer
        else:
            raise Steuerfehler(f"unbekannter Befehl {b!r}")
    return ver


def scanbereich(laenge, absenkung, rand=20.0, laserwinkel=30.0, anlauf=0.0):
    """Schlittenstellungen (von, bis), damit die Laserlinie den Balken ganz überstreicht.

    absenkung: wie viel die oben liegende Seite tiefer liegt als die höchste (Kamera und Laser bleiben auf ihrer
    Höhe). Dort trifft die geneigte Laserebene um absenkung * tan(laserwinkel) weiter vorn auf (modell.mechanik:
    Laserebene x = Schlitten + w * tan(winkel), w Höhe über der höchsten Oberseite). anlauf: Rampe davor, damit die
    Geschwindigkeit über dem Balken schon fest ist."""
    v = absenkung * math.tan(math.radians(laserwinkel))
    return -rand + v - anlauf, laenge + rand + v + anlauf


def ablauf(laenge, hoehen, v_scan=30.0, v_eil=150.0, bilder_je_s=40.0, drehdauer=20.0, rand=20.0,
           laserwinkel=30.0, m: Maschine | None = None, park=None):
    """Befehle für einen Balken. hoehen: Maß senkrecht nach oben je Seite 1 bis 4 (oben liegend)."""
    m = m or Maschine()
    anlauf = v_scan * v_scan / (2 * m.beschleunigung)
    hoch = max(hoehen)
    befehle = [Referenz()]
    for i in range(4):
        von, bis = scanbereich(laenge, hoch - hoehen[i], rand, laserwinkel, anlauf)
        befehle += [Fahre(von, v_eil), Licht(True), Laser(True), Kamera(True, bilder_je_s), Fahre(bis, v_scan),
                    Kamera(False), Laser(False), Licht(False)]
        if i < 3:
            naechst = scanbereich(laenge, hoch - hoehen[i + 1], rand, laserwinkel, anlauf)[0]
            befehle += [Fahre(naechst, v_eil), Drehen(i + 2, drehdauer)]
    befehle.append(Fahre(m.weg_von + m.freifahren if park is None else park, v_eil))
    return befehle


def drehwinkel(seite):
    """Drehung des Balkens um seine Längsachse, wenn seite oben liegt (Seite 1 oben = 0°, wie koerper.js)."""
    return 90.0 * (seite - 1)


def mitte_hoehe(winkel_grad, breite_y, hoehe_z, luft=2.0):
    """Höhe der Balkenachse über der Auflage beim Drehen, so dass keine Ecke in die Leisten taucht.

    breite_y, hoehe_z: Ausdehnung bei 0° (Seite 1 oben). luft: Abheben während der Drehung (nicht bei 0/90/...)."""
    w = math.radians(winkel_grad)
    halb = hoehe_z / 2 * abs(math.cos(w)) + breite_y / 2 * abs(math.sin(w))
    zwischen = abs(math.sin(2 * w))  # 0 bei ganzen Vierteln, 1 bei 45°
    return halb + luft * zwischen


def mitte_quer(winkel_grad, breite_y, hoehe_z):
    """Versatz der Balkenachse quer zur gescannten Fläche, wenn der Balken nicht mittig gehalten wird, sondern unten
    aufliegt (Bauform "seite": quer ist in der Welt senkrecht, der Balken liegt auf Klötzen). 0, wenn das größte
    Maß quer liegt, sonst negativ: die Achse sinkt, die Unterkante bleibt auf den Klötzen."""
    w = math.radians(winkel_grad)
    halb = breite_y / 2 * abs(math.cos(w)) + hoehe_z / 2 * abs(math.sin(w))
    return halb - max(breite_y, hoehe_z) / 2


def keyframes(ver: Verlauf, breite_y, hoehe_z, dt=0.2):
    """Liste von dict(t, x, drehung, mitte_z, mitte_quer, laser, licht, kamera) für die Animation, plus die Grenzen der Abschnitte.

    Drehen: 20 % greifen, 60 % drehen (sanft), 20 % ablegen. Laser und Kamera gelten ab ihrem Zeitpunkt."""
    zeiten = {0.0, ver.dauer}
    for a in ver.abschnitte:
        zeiten |= {a.t0, a.t1}
        n = max(1, math.ceil((a.t1 - a.t0) / dt))
        zeiten |= {a.t0 + (a.t1 - a.t0) * k / n for k in range(n)}
    aus = []
    for t in sorted(zeiten):
        a = ver.abschnitt(t)
        if a.art == "drehen" and a.t1 > a.t0:
            tau = min(max(((t - a.t0) / (a.t1 - a.t0) - 0.2) / 0.6, 0.0), 1.0)
            w = drehwinkel(a.seite) - 90.0 * (1 - (1 - math.cos(math.pi * tau)) / 2)
        else:
            w = drehwinkel(a.seite)
        aus.append({"t": round(t, 4), "x": round(a.lage(t), 3), "drehung": round(w, 3),
                    "mitte_z": round(mitte_hoehe(w, breite_y, hoehe_z), 3),
                    "mitte_quer": round(mitte_quer(w, breite_y, hoehe_z), 3), "laser": a.laser, "licht": a.licht,
                    "kamera": a.kamera})
    return aus


def zusammenfassung(ver: Verlauf):
    """Kennzahlen: Dauer, Bilder je Seite, Bildabstand längs."""
    bilder = ver.bilder()
    je_seite = {s: sum(1 for b in bilder if b[2] == s) for s in range(1, 5)}
    scans = [a for a in ver.abschnitte if a.art == "scan"]
    return {"dauer_s": ver.dauer, "bilder": len(bilder), "bilder_je_seite": je_seite,
            "bildabstand_mm": scans[0].v / scans[0].bilder_je_s if scans else None,
            "scanzeit_s": sum(a.t1 - a.t0 for a in scans),
            "drehzeit_s": sum(a.t1 - a.t0 for a in ver.abschnitte if a.art == "drehen")}
