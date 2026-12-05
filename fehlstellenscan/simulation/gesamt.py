"""Ebene 3: Gesamtablauf. Vier Durchgänge (Balken je 90° von Hand gedreht), daraus der Balken als Ganzes:
Querschnitt längs, Baumkanten je Ecke, Länge, Volumen, Krümmung in beiden Richtungen, Verdrehung.

Die Auswertung kennt nur, was ein echter Scanner auch hätte: die zurückgerechneten Punkte je Stand (xs, um, wm).
Wie der Balken nach dem Drehen genau liegt, weiß sie nicht; sie richtet die Durchgänge an den Balkenenden aus.
"""

import math
from dataclasses import dataclass, replace

import numpy as np

from simulation import lichtschnitt as ls
from simulation import mechanik as m

STEIL = math.tan(math.radians(70))  # steiler = Nachbarseite, nicht mehr diese Seite oder ihre Baumkante
SPRUNG_MM = 1.0  # kleinster Tiefensprung zwischen zwei Nachbarpunkten, der als Kante zählt
SPRUNG_SIGMA = 8.0  # und mindestens so viele Rauschbreiten (Tiefenrauschen eines Punkts)
RAND_MM = 40.0  # an den Enden fehlt wegen der schrägen Laserebene zuerst das tiefer Liegende


@dataclass(frozen=True)
class Drehfehler:
    """Wie ungenau der Balken nach dem Drehen von Hand liegt (Größtwerte, gleichverteilt)."""

    winkel_grad: float = 1.0
    versatz_x: float = 10.0
    versatz_u: float = 5.0
    versatz_w: float = 1.0
    seed: int = 0


def lagen(balken, fehler, anfang=50.0):
    """Die vier Lagen des Balkens beim Scan (Seite 0 bis 3 oben)."""
    rng = np.random.default_rng(fehler.seed)
    aus = []
    for i in range(4):
        aus.append(replace(
            balken,
            drehung_lage=90.0 * i + rng.uniform(-fehler.winkel_grad, fehler.winkel_grad),
            versatz_x=anfang + rng.uniform(-fehler.versatz_x, fehler.versatz_x),
            versatz_u=rng.uniform(-fehler.versatz_u, fehler.versatz_u),
            versatz_w=rng.uniform(-fehler.versatz_w, fehler.versatz_w)))
    return aus


def seite_profil(punkte, toleranz, sigma=0.0):
    """Je Stand: Lage der ebenen Fläche (a, b), Kanten außen (u_min, u_max), ebene Breite und Baumkanten links/rechts.

    Liefert dict mit Arrays, einen Eintrag je Stand, der den Balken voll trifft.
    """
    xs_alle = punkte["xs"]
    reihenfolge = np.argsort(xs_alle, kind="stable")
    grenzen = np.flatnonzero(np.diff(xs_alle[reihenfolge])) + 1
    gruppen = np.split(reihenfolge, grenzen)
    anzahl = np.array([len(g) for g in gruppen])
    raus = {n: [] for n in ("xs", "x", "a", "b", "aussen_min", "aussen_max", "eben_min", "eben_max")}
    gueltig = np.isfinite(punkte["xm"])
    enden = (float(np.min(punkte["xm"][gueltig])), float(np.max(punkte["xm"][gueltig])))
    # nur Stände mit Abstand zu den Enden; die Punktzahl je Stand schwankt mit der Verdrehung (Nachbarseite)
    mitte_x = np.array([np.mean(punkte["xm"][gr]) if len(gr) else np.nan for gr in gruppen])
    voll = (anzahl >= 0.5 * np.max(anzahl)) & (mitte_x > enden[0] + RAND_MM) & (mitte_x < enden[1] - RAND_MM) \
        if len(anzahl) else anzahl
    sprung_min = max(SPRUNG_MM, SPRUNG_SIGMA * sigma)
    for g, ok in zip(gruppen, voll, strict=True):
        if not ok:
            continue
        u, w, x = punkte["um"][g], punkte["wm"][g], punkte["xm"][g]
        o = np.argsort(u)
        u, w, x = u[o], w[o], x[o]
        mitte = np.abs(u - np.median(u)) < 0.25 * (u[-1] - u[0])
        a, b = np.polyfit(u[mitte], w[mitte], 1)
        # in Flächenkoordinaten: Abstand unter der Ebene
        tief = (a * u + b) - w
        # Kante = Sprung zur Nachbarseite: steil und deutlich größer als das Rauschen eines Punkts
        du = np.diff(u)
        sprung = np.abs(np.diff(tief))
        st = (sprung > STEIL * np.maximum(du, 1e-9)) & (sprung > sprung_min)
        # von der Mitte nach außen bis zum ersten steilen Stück
        m0 = int(np.argmin(np.abs(u - np.median(u))))
        links = m0
        while links > 0 and not st[links - 1]:
            links -= 1
        rechts = m0
        while rechts < u.size - 1 and not st[rechts]:
            rechts += 1
        eben = np.flatnonzero(tief[links:rechts + 1] < toleranz) + links
        # Lage quer in Flächenkoordinaten (tiefer liegende Punkte einer schrägen Seite nicht verschieben)
        uf = (u + a * (w - b)) / math.sqrt(1 + a * a)
        halb = float(np.median(du)) / 2  # der letzte Punkt liegt im Mittel einen halben Abstand vor der Kante
        raus["xs"].append(punkte["xs"][g[0]])
        raus["x"].append(float(np.mean(x)))
        raus["a"].append(a)
        raus["b"].append(b)
        raus["aussen_min"].append(uf[links] - halb)
        raus["aussen_max"].append(uf[rechts] + halb)
        raus["eben_min"].append(uf[eben[0]] - halb)
        raus["eben_max"].append(uf[eben[-1]] + halb)
    aus = {n: np.array(v) for n, v in raus.items()}
    aus["enden"] = enden
    return aus


def zusammensetzen(profile, schritt=10.0):
    """Vier Seitenprofile (Seite 0 bis 3) zum Balken. Ausrichtung längs an den Enden (erster und letzter voller Stand).

    Breite p aus Seite 0 und 2, Höhe q aus Seite 1 und 3. Baumkante an Ecke i: Seite i rechts, Seite i+1 links.
    """
    anfaenge = [p["enden"][0] for p in profile]
    laengen = [p["enden"][1] - p["enden"][0] for p in profile]
    laenge = float(np.mean(laengen))
    xg = np.append(np.arange(0, laenge - schritt / 2, schritt), laenge)

    def auf_gitter(p, werte):
        return np.interp(xg, p["x"] - p["enden"][0], werte)

    breite, schraeg, kante_l, kante_r, lage_b = [], [], [], [], []
    for p in profile:
        breite.append(auf_gitter(p, p["aussen_max"] - p["aussen_min"]))
        kante_l.append(auf_gitter(p, p["eben_min"] - p["aussen_min"]))
        kante_r.append(auf_gitter(p, p["aussen_max"] - p["eben_max"]))
        schraeg.append(auf_gitter(p, np.arctan(p["a"])))
        lage_b.append(auf_gitter(p, p["b"]))
    p_breite = (breite[0] + breite[2]) / 2
    q_hoehe = (breite[1] + breite[3]) / 2
    ecken = [(kante_r[i] + kante_l[(i + 1) % 4]) / 2 for i in range(4)]
    flaeche = p_breite * q_hoehe - sum(e * e / 2 for e in ecken)
    volumen = float(np.trapezoid(flaeche, xg))

    # Krümmung und Verdrehung nur dort fitten, wo alle Seiten gemessen sind (an den Enden ist hochgezogen)
    gemessen = np.ones(xg.size, dtype=bool)
    for p in profile:
        rel = p["x"] - p["enden"][0]
        gemessen &= (xg >= rel[0]) & (xg <= rel[-1])

    def pfeil(y):
        c2 = np.polyfit(xg[gemessen], y[gemessen], 2)[0]
        return float(-c2 * laenge * laenge / 4)

    # Seite i sieht nur die Krümmung senkrecht zu sich (Seite 0: +q, 1: +p, 2: -q, 3: -p). Gemessen wird die Lage
    # der Ebene bei u = 0, bei einer um e_i schrägen Seite also das Senkrechte geteilt durch cos e_i. Dazu kommt der
    # Bogen der Schiene, gleich für alle Seiten. Drei Unbekannte, vier Gleichungen: Ausgleich. Gegenüberliegende
    # Seiten heben den Schienenbogen so von selbst auf.
    c = [1 / math.cos(float(np.mean(s[gemessen]))) for s in schraeg]
    A = np.array([[0, c[0], 1], [c[1], 0, 1], [0, -c[2], 1], [-c[3], 0, 1]], dtype=float)
    krummung_p, krummung_q, schiene_bogen = np.linalg.lstsq(A, np.array([pfeil(y) for y in lage_b]), rcond=None)[0]
    je_seite = [math.degrees(np.polyfit(xg[gemessen], s[gemessen], 1)[0] * laenge) for s in schraeg]
    verdrehung = float(np.mean(je_seite))
    return {
        "x": xg, "breite": p_breite, "hoehe": q_hoehe, "ecken": ecken, "flaeche": flaeche,
        "laenge": laenge, "laengen": laengen, "anfaenge": anfaenge, "volumen": volumen,
        "krummung": float(krummung_q), "krummung_p": float(krummung_p), "schiene_bogen": float(schiene_bogen),
        "verdrehung": verdrehung,
        "verdrehung_je_seite": je_seite,
    }


def scanne_balken(aufbau, balken, fehler=None, mech=None, referenz=None, zeilen_schritt=2, seed=0):
    """Vier Durchgänge, Auswertung wie am echten Scanner. referenz: lage_je_stand einer Referenzfahrt."""
    fehler = fehler or Drehfehler(winkel_grad=0, versatz_x=0, versatz_u=0, versatz_w=0)
    sigma = aufbau.rauschen_px * ls.optik.tiefe_pro_pixel(aufbau.kamera, aufbau.abstand, aufbau.laserwinkel_grad)
    toleranz = max(0.3, 4 * sigma)
    profile = []
    ende = balken.laenge + 50.0 + fehler.versatz_x + 30.0
    for i, lage in enumerate(lagen(balken, fehler)):
        st = None
        if mech:
            mech_i = dict(mech)
            for k in ("wagen", "weggeber"):
                if k in mech_i:
                    mech_i[k] = replace(mech_i[k], seed=mech_i[k].seed + 10 * (i + 1) + seed)
            st = m.stoerung(aufbau.geschwindigkeit, **mech_i)
        p = ls.scanne(aufbau, lage, stoerung=st, zeilen_schritt=zeilen_schritt, x_von=0.0, x_bis=ende,
                      rng=np.random.default_rng(100 * seed + i))
        if referenz is not None:
            p = ls.korrigiere(p, referenz)
        profile.append(seite_profil(p, toleranz, sigma))
    return zusammensetzen(profile)


def referenzfahrt(aufbau, mech, laenge, zeilen_schritt=2, seed=99):
    """Gerader Prüfbalken ohne Baumkante auf derselben Schiene, über die ganze Scanlänge."""
    from simulation.balken import Balken
    ref = Balken(laenge=laenge + 200, versatz_x=-50.0)
    st = None
    if mech:
        mech_r = dict(mech)
        for k in ("wagen", "weggeber"):
            if k in mech_r:
                mech_r[k] = replace(mech_r[k], seed=seed)
        st = m.stoerung(aufbau.geschwindigkeit, **mech_r)
    p = ls.scanne(aufbau, ref, stoerung=st, zeilen_schritt=zeilen_schritt, x_von=0.0, x_bis=laenge + 100,
                  rng=np.random.default_rng(seed))
    return ls.lage_je_stand(p, ref.seite)


def vergleich(balken, ergebnis):
    """Abweichungen Messung minus Wahrheit."""
    c = balken.ecken()
    return {
        "laenge": ergebnis["laenge"] - balken.laenge,
        "breite_p95": float(np.percentile(np.abs(ergebnis["breite"] - balken.seite), 95)),
        "hoehe_p95": float(np.percentile(np.abs(ergebnis["hoehe"] - balken.tiefe), 95)),
        "ecken": [float(np.median(ergebnis["ecken"][i]) - c[i]) for i in range(4)],
        "volumen_prozent": 100 * (ergebnis["volumen"] / balken.volumen() - 1),
        "krummung": ergebnis["krummung"] - balken.krummung,
        "krummung_p": ergebnis["krummung_p"] - balken.krummung_p,
        "verdrehung": ergebnis["verdrehung"] - balken.verdrehung_grad,
    }
