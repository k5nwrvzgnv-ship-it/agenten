"""Lichtschnitt mit fahrendem Schlitten: Kamera senkrecht zur Balkenseite, Laserebene in Fahrtrichtung gekippt.

Ablauf je Bild: Laser trifft die Oberfläche, Kamera bildet die Linie ab (Lochkamera), der Linienschwerpunkt
bekommt Rauschen, daraus wird der 3D-Punkt zurückgerechnet. Ausgewertet wird gegen den bekannten Balken.
"""

import math
from dataclasses import dataclass

import numpy as np

from simulation import optik
from simulation.balken import Balken


@dataclass(frozen=True)
class Aufbau:
    kamera: optik.Kamera = optik.HQ_BINNING
    abstand: float = 300.0  # Objektiv zu Sollfläche (w = 0)
    laserwinkel_grad: float = 30.0  # Neigung der Laserebene gegen die Kameraachse
    geschwindigkeit: float = 50.0  # mm/s Schlitten
    belichtung_s: float = 0.001
    rauschen_px: float = 0.3  # Streuung des Linienschwerpunkts in Pixeln (Annahme)
    versatz_px: float = 0.0  # systematischer Versatz des Schwerpunkts (z. B. rotes Licht dringt ein)


def _strahl(aufbau, xs):
    """Steigung der Laserebene beim Schlittenstand xs: x = xs + w * tan(a)."""
    return math.tan(math.radians(aufbau.laserwinkel_grad))


def treffer(aufbau, balken, xs, u):
    """Wahre Auftreffpunkte (x, u, w) der Laserlinie beim Schlittenstand xs für die Werte u."""
    ta = _strahl(aufbau, xs)
    u = np.asarray(u, dtype=float)
    x = np.full(u.shape, float(xs))
    for _ in range(6):  # Fixpunkt: Balken ändert sich längs nur langsam
        w = balken.flaeche(np.clip(x, 0, balken.laenge), u)
        x = xs + np.nan_to_num(w) * ta
    return x, u, w


def abbilden(aufbau, xs, x, u, w):
    """Bildkoordinaten (px quer, px längs) der Punkte. Kamera sitzt bei (xs, 0, abstand)."""
    k = aufbau.kamera
    z = aufbau.abstand - w
    pu = k.brennweite * u / z / k.pitch
    px = k.brennweite * (x - xs) / z / k.pitch
    return pu, px


def zurueckrechnen(aufbau, xs, pu, px):
    """3D-Punkte aus Bildkoordinaten und bekannter Laserebene."""
    k = aufbau.kamera
    ta = _strahl(aufbau, xs)
    du = pu * k.pitch / k.brennweite
    dx = px * k.pitch / k.brennweite
    # Strahl: (xs + dx t, du t, abstand - t); Ebene: x - xs - w ta = 0 mit w = abstand - t
    t = ta * aufbau.abstand / (dx + ta)
    return xs + dx * t, du * t, aufbau.abstand - t


def scanne(aufbau, balken, rng=None, x_von=None, x_bis=None):
    """Fährt die Seite ab. Liefert dict mit Arrays je Punkt: xs (Schlitten), x/u/w wahr und gemessen."""
    rng = rng or np.random.default_rng(0)
    k = aufbau.kamera
    schritt = optik.querschnitt_abstand(k, aufbau.geschwindigkeit)
    x_von = 0.0 if x_von is None else x_von
    x_bis = balken.laenge if x_bis is None else x_bis
    staende = np.arange(x_von + schritt / 2, x_bis, schritt)
    feld_u = optik.sichtfeld(k, aufbau.abstand)[0]
    zeilen = np.arange(-k.pixel_x / 2, k.pixel_x / 2) + 0.5
    # Pixelzeilen auf die Sollfläche projiziert (Näherung für die Abtastung längs der Linie)
    u_soll = zeilen * optik.mm_pro_pixel(k, aufbau.abstand)
    teile = {n: [] for n in ("xs", "x", "u", "w", "xm", "um", "wm")}
    for xs in staende:
        x, u, w = treffer(aufbau, balken, xs, u_soll)
        ok = np.isfinite(w) & (np.abs(u) <= feld_u / 2)
        x, u, w = x[ok], u[ok], w[ok]
        pu, px = abbilden(aufbau, xs, x, u, w)
        px = px + aufbau.versatz_px + rng.normal(0, aufbau.rauschen_px, px.shape)
        xm, um, wm = zurueckrechnen(aufbau, xs, pu, px)
        for n, v in (("xs", np.full(x.shape, xs)), ("x", x), ("u", u), ("w", w), ("xm", xm), ("um", um), ("wm", wm)):
            teile[n].append(v)
    return {n: np.concatenate(v) if v else np.empty(0) for n, v in teile.items()}


def auswerten(aufbau, balken, punkte):
    """Kennzahlen gegen die Wahrheit."""
    k = aufbau.kamera
    fehler = punkte["wm"] - punkte["w"]
    staende = np.unique(punkte["xs"])
    # je Querschnitt: Gerade w = a u + b über die Seitenmitte (ohne Baumkante) -> Drehwinkel und Lage
    lagen, winkel, hoehen = [], [], []
    toleranz = max(0.3, 4 * aufbau.rauschen_px * optik.tiefe_pro_pixel(k, aufbau.abstand, aufbau.laserwinkel_grad))
    for xs in staende:
        m = punkte["xs"] == xs
        u, w, x = punkte["um"][m], punkte["wm"][m], punkte["xm"][m]
        rand = 0.3 * balken.seite
        kern = np.abs(u) < rand
        if kern.sum() < 10:
            continue
        a, b = np.polyfit(u[kern], w[kern], 1)
        winkel.append(math.degrees(math.atan(a)))
        lagen.append((float(np.mean(x)), b))
        # Punkte auf der ebenen Fläche (ohne Fehlkante, ohne Nachbarseite); Toleranz nach dem Tiefenrauschen
        eben = np.abs(w - (a * u + b)) < toleranz
        hoehen.append((u[eben].max() - u[eben].min()) * math.sqrt(1 + a * a))
    lagen = np.array(lagen)
    # Krümmung: Parabel durch die Lage der Seite über x, Pfeilhöhe = Scheitel gegen Sehne der Enden
    krummung = float("nan")
    if len(lagen) >= 3:
        x, b = lagen[:, 0], lagen[:, 1]
        c2, c1, c0 = np.polyfit(x, b, 2)
        L = balken.laenge
        krummung = float(-c2 * L * L / 4)
    verdrehung = float("nan")
    if len(winkel) >= 2:
        steig = np.polyfit(lagen[:, 0], np.radians(winkel), 1)[0]
        verdrehung = float(math.degrees(steig * balken.laenge))
    return {
        "punkte": int(fehler.size),
        "querschnitte": int(len(staende)),
        "querschnitt_abstand": optik.querschnitt_abstand(k, aufbau.geschwindigkeit),
        "tiefe_rms": float(np.sqrt(np.mean(fehler ** 2))) if fehler.size else float("nan"),
        "tiefe_mittel": float(np.mean(fehler)) if fehler.size else float("nan"),
        "krummung_gemessen": krummung,
        "krummung_wahr": balken.krummung,
        "verdrehung_gemessen": verdrehung,
        "verdrehung_wahr": balken.verdrehung_grad,
        "seite_gemessen": float(np.median(hoehen)) if hoehen else float("nan"),  # ebene Breite der Seite
        "seite_wahr": balken.seite - balken.baumkante,
        "w_min": float(np.nanmin(punkte["w"])) if fehler.size else float("nan"),
        "w_max": float(np.nanmax(punkte["w"])) if fehler.size else float("nan"),
    }


def pruefe_aufbau(aufbau, balken, bezug_tiefe=None):
    """Feste Prüfungen ohne Scan: Sichtfeld, Schärfe, Auflösung, Zeit.

    bezug_tiefe: Tiefe, auf die scharfgestellt ist. Fehlt sie, gilt die Tiefe dieses Balkens. Liegt der
    Balken an einem hinteren Anschlag, rückt die Seite bei geringerer Tiefe weg von der Kamera.
    """
    k = aufbau.kamera
    quer, laengs = optik.sichtfeld(k, aufbau.abstand)
    nah, fern = optik.schaerfentiefe(k, aufbau.abstand)
    bezug = balken.tiefe if bezug_tiefe is None else bezug_tiefe
    abstand_seite = aufbau.abstand + (bezug - balken.tiefe)
    pfeil = abs(balken.krummung) + balken.seite / 2 * math.sin(math.radians(abs(balken.verdrehung_grad) / 2))
    return {
        "kamera": k.name,
        "sichtfeld_quer": quer,
        "sichtfeld_laengs": laengs,
        "seite_passt": quer >= balken.seite * 1.05,
        "mm_pro_pixel": optik.mm_pro_pixel(k, aufbau.abstand),
        "tiefe_pro_pixel": optik.tiefe_pro_pixel(k, aufbau.abstand, aufbau.laserwinkel_grad),
        "schaerfe_nah": nah,
        "schaerfe_fern": fern,
        "abstand_seite": abstand_seite,
        "seite_scharf": nah <= abstand_seite - pfeil and abstand_seite + pfeil <= fern,
        "querschnitt_abstand": optik.querschnitt_abstand(k, aufbau.geschwindigkeit),
        "unschaerfe_px": optik.bewegungsunschaerfe_px(k, aufbau.abstand, aufbau.geschwindigkeit, aufbau.belichtung_s),
        "dauer_seite_s": balken.laenge / aufbau.geschwindigkeit,
        "linienversatz_mm": abs(pfeil) * math.tan(math.radians(aufbau.laserwinkel_grad)),
    }


__all__ = ["Aufbau", "Balken", "treffer", "abbilden", "zurueckrechnen", "scanne", "auswerten", "pruefe_aufbau"]
