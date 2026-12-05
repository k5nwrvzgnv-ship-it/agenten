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


def treffer_kopf(aufbau, balken, R, T, u_kopf):
    """Auftreffpunkte bei beliebiger Lage des Messkopfs.

    Kopfrahmen: Kamera im Ursprung, blickt nach -z; Laserebene x' = (z' + abstand) * tan(a).
    Welt = R @ Kopf + T. Liefert Kopfkoordinaten (x', u', z') und Weltpunkte (x, u, w), NaN neben dem Balken.
    """
    ta = _strahl(aufbau, 0)
    D = aufbau.abstand
    u_kopf = np.asarray(u_kopf, dtype=float)
    zk = np.full(u_kopf.shape, -D)
    steig = R[2, 0] * ta + R[2, 2]
    for _ in range(8):
        kopf = np.stack([(zk + D) * ta, u_kopf, zk])
        welt = R @ kopf + T[:, None]
        w = balken.flaeche(np.clip(welt[0], 0, balken.laenge), welt[1])
        zk = zk - np.nan_to_num(welt[2] - w) / steig
    kopf = np.stack([(zk + D) * ta, u_kopf, zk])
    welt = R @ kopf + T[:, None]
    w = balken.flaeche(np.clip(welt[0], 0, balken.laenge), welt[1])
    weg = ~np.isfinite(w) | (np.abs(welt[2] - np.nan_to_num(w)) > 1e-3)
    welt[:, weg] = np.nan
    return kopf, welt


def scanne(aufbau, balken, rng=None, x_von=None, x_bis=None, stoerung=None, zeilen_schritt=1):
    """Fährt die Seite ab. Liefert dict mit Arrays je Punkt.

    xs = Stand laut Weggeber (das, was das System kennt), xs_wahr = wirklicher Stand, x/u/w wahrer Punkt,
    xm/um/wm zurückgerechneter Punkt. stoerung(xs_wahr) -> (xs_mess, R, dT) aus simulation.mechanik;
    ohne stoerung fährt der Kopf ideal.
    """
    rng = rng or np.random.default_rng(0)
    k = aufbau.kamera
    schritt = optik.querschnitt_abstand(k, aufbau.geschwindigkeit)
    x_von = 0.0 if x_von is None else x_von
    x_bis = balken.laenge if x_bis is None else x_bis
    staende = np.arange(x_von + schritt / 2, x_bis, schritt)
    feld_u = optik.sichtfeld(k, aufbau.abstand)[0]
    zeilen = np.arange(-k.pixel_x / 2, k.pixel_x / 2, zeilen_schritt) + 0.5
    # Pixelzeilen auf die Sollfläche projiziert (Näherung für die Abtastung längs der Linie)
    u_soll = zeilen * optik.mm_pro_pixel(k, aufbau.abstand)
    u_soll = u_soll[np.abs(u_soll) <= feld_u / 2]
    namen = ("xs", "xs_wahr", "x", "u", "w", "xm", "um", "wm")
    teile = {n: [] for n in namen}
    for xs_wahr in staende:
        if stoerung is None:
            xs, R, dT = xs_wahr, np.eye(3), np.zeros(3)
        else:
            xs, R, dT = stoerung(xs_wahr)
        T = np.array([xs_wahr, 0.0, aufbau.abstand]) + dT
        kopf, welt = treffer_kopf(aufbau, balken, R, T, u_soll)
        ok = np.isfinite(welt[2])
        kopf, welt = kopf[:, ok], welt[:, ok]
        tief = -kopf[2]
        pu = k.brennweite * kopf[1] / tief / k.pitch
        px = k.brennweite * kopf[0] / tief / k.pitch
        px = px + aufbau.versatz_px + rng.normal(0, aufbau.rauschen_px, px.shape)
        xm, um, wm = zurueckrechnen(aufbau, xs, pu, px)
        n = welt.shape[1]
        for name, v in (("xs", np.full(n, xs)), ("xs_wahr", np.full(n, xs_wahr)), ("x", welt[0]), ("u", welt[1]),
                        ("w", welt[2]), ("xm", xm), ("um", um), ("wm", wm)):
            teile[name].append(v)
    return {n: np.concatenate(v) if v else np.empty(0) for n, v in teile.items()}


def lage_je_stand(punkte, seite):
    """Je Stand (xs) die Gerade w = a u + b über die Seitenmitte. Liefert Arrays xs, a, b."""
    xs_alle = punkte["xs"]
    reihenfolge = np.argsort(xs_alle, kind="stable")
    xs_sort = xs_alle[reihenfolge]
    grenzen = np.flatnonzero(np.diff(xs_sort)) + 1
    staende, a_l, b_l = [], [], []
    for idx in np.split(reihenfolge, grenzen):
        u, w = punkte["um"][idx], punkte["wm"][idx]
        kern = np.abs(u) < 0.3 * seite
        if kern.sum() < 10:
            continue
        a, b = np.polyfit(u[kern], w[kern], 1)
        staende.append(xs_alle[idx[0]])
        a_l.append(a)
        b_l.append(b)
    return np.array(staende), np.array(a_l), np.array(b_l)


def korrigiere(punkte, referenz):
    """Zieht die Lage einer Referenzfahrt (gerader Prüfbalken, gleiche Führung) je Stand ab.

    referenz = lage_je_stand(...) der Referenzfahrt. Liefert neue Punkte mit korrigiertem wm.
    """
    xs_r, a_r, b_r = referenz
    a = np.interp(punkte["xs"], xs_r, a_r)
    b = np.interp(punkte["xs"], xs_r, b_r)
    neu = dict(punkte)
    neu["wm"] = punkte["wm"] - (a * punkte["um"] + b)
    return neu


def auswerten(aufbau, balken, punkte):
    """Kennzahlen gegen die Wahrheit."""
    k = aufbau.kamera
    # Tiefenfehler an der gemessenen Stelle, nur Seitenmitte (an Fehlkante und Nachbarseite ist die Fläche steil,
    # dort würde ein kleiner Querfehler als großer Tiefenfehler zählen)
    soll = balken.flaeche(np.clip(punkte["xm"], 0, balken.laenge), punkte["um"])
    fehler = np.where(np.abs(punkte["um"]) < 0.3 * balken.seite, punkte["wm"] - soll, np.nan)
    fehler = fehler[np.isfinite(fehler)]
    laengs = punkte["xm"] - punkte["x"]
    xs, a, b = lage_je_stand(punkte, balken.seite)
    toleranz = max(0.3, 4 * aufbau.rauschen_px * optik.tiefe_pro_pixel(k, aufbau.abstand, aufbau.laserwinkel_grad))
    hoehen = []
    for i in range(0, len(xs), max(1, len(xs) // 200)):  # Seitenbreite an bis zu 200 Ständen
        m = punkte["xs"] == xs[i]
        u, w = punkte["um"][m], punkte["wm"][m]
        eben = np.abs(w - (a[i] * u + b[i])) < toleranz
        if eben.any():
            hoehen.append((u[eben].max() - u[eben].min()) * math.sqrt(1 + a[i] ** 2))
    # Krümmung: Parabel durch die Lage der Seite über x, Pfeilhöhe = Scheitel gegen Sehne der Enden
    krummung = verdrehung = float("nan")
    L = balken.laenge
    if len(xs) >= 3:
        c2 = np.polyfit(xs, b, 2)[0]
        krummung = float(-c2 * L * L / 4)
        verdrehung = float(math.degrees(np.polyfit(xs, np.arctan(a), 1)[0] * L))
    return {
        "punkte": int(punkte["wm"].size),
        "querschnitte": int(len(np.unique(punkte["xs"]))),
        "querschnitt_abstand": optik.querschnitt_abstand(k, aufbau.geschwindigkeit),
        "tiefe_rms": float(np.sqrt(np.mean(fehler ** 2))) if fehler.size else float("nan"),
        "tiefe_mittel": float(np.mean(fehler)) if fehler.size else float("nan"),
        "tiefe_p99": float(np.percentile(np.abs(fehler), 99)) if fehler.size else float("nan"),
        "laengs_p99": float(np.nanpercentile(np.abs(laengs), 99)) if laengs.size else float("nan"),
        "krummung_gemessen": krummung,
        "krummung_wahr": balken.krummung,
        "verdrehung_gemessen": verdrehung,
        "verdrehung_wahr": balken.verdrehung_grad,
        "seite_gemessen": float(np.median(hoehen)) if hoehen else float("nan"),  # ebene Breite der Seite
        "seite_wahr": balken.seite - balken.baumkante,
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


__all__ = ["Aufbau", "Balken", "treffer", "treffer_kopf", "abbilden", "zurueckrechnen", "scanne", "lage_je_stand",
           "korrigiere", "auswerten", "pruefe_aufbau"]
