"""Klebefugen-Raster bei Brettschichtholz (Jan 28.11.2026). Fugen sind Trainingsklasse (Schlüssel fuge, damit das
Modell sie nicht für Risse hält), aber keine Fehlstelle: auswertung.py zählt sie nicht.

Schar: parallele Linien im Abstand der Lamellendicke. Winkel in Grad (Richtung der Linien, 0 = waagrecht, im Bild
nach unten positiv), Versatz = Abstand einer Linie von der Bildmitte senkrecht zu den Linien. Gleiche Rechnung im
Editor (labeln.js, scharLinien).

Finder: sucht im Zuschnitt dünne Linien, die in gleichem Abstand parallel laufen (Profil quer zu den Linien,
Kamm über die Stellen der Fugen). Ergebnis ist ein Vorschlag, den Jan bestätigt. Die Geometrie braucht nur
Bordmittel; finden() braucht numpy und läuft über bilder.py fugen in der Trainings-.venv (Mac) bzw. der .venv."""

import math
import re

LAMELLE_MM = (5.0, 300.0)       # gültige Lamellendicke
STANDARD_MM = 40.0              # übliche BSH-Lamelle, wenn nichts bekannt ist
BSH = re.compile(r"\b(bsh|brettschicht\w*|glulam)\b", re.I)


def ist_bsh(holzart) -> bool:
    """BSH steht in der Holzart (z. B. "Fichte BSH"). Das Werkzeug gibt es trotzdem an jedem Balken."""
    return bool(BSH.search(str(holzart or "")))


def winkel_pruefen(wert) -> float | None:
    """Ausrichtung der Schar in Grad (-90 bis 180), None = nicht gemerkt."""
    if wert is None:
        return None
    if isinstance(wert, bool) or not isinstance(wert, (int, float)) or not -90 <= wert <= 180:
        raise ValueError("Winkel zwischen -90 und 180 Grad.")
    return round(float(wert), 1)


def lamelle_pruefen(wert) -> float | None:
    if wert is None or wert == "":
        return None
    if isinstance(wert, bool) or not isinstance(wert, (int, float)) or not LAMELLE_MM[0] <= wert <= LAMELLE_MM[1]:
        raise ValueError(f"Lamellendicke zwischen {LAMELLE_MM[0]:.0f} und {LAMELLE_MM[1]:.0f} mm.")
    return round(float(wert), 1)


def _schnitt(m, d, breite, hoehe):
    """Gerade m + t*d im Rechteck [0, breite] x [0, hoehe]: Endpunkte oder None."""
    lo, hi = -math.inf, math.inf
    for a, r, grenze in ((m[0], d[0], breite), (m[1], d[1], hoehe)):
        if abs(r) < 1e-12:
            if not 0 <= a <= grenze:
                return None
            continue
        t1, t2 = (0 - a) / r, (grenze - a) / r
        lo, hi = max(lo, min(t1, t2)), min(hi, max(t1, t2))
    if hi - lo <= 1e-9:
        return None
    return [[m[0] + lo * d[0], m[1] + lo * d[1]], [m[0] + hi * d[0], m[1] + hi * d[1]]]


def schar(breite: float, hoehe: float, winkel: float, abstand: float, versatz: float = 0.0,
          min_laenge: float = 0.0) -> list[list[list[float]]]:
    """Alle Linien der Schar im Bild (Einheiten wie breite/hoehe), je Linie zwei Endpunkte, von oben nach unten
    bzw. links nach rechts geordnet. Linien kürzer als min_laenge (Ecken) fallen weg."""
    if abstand <= 0:
        raise ValueError("Abstand muss positiv sein.")
    w = math.radians(winkel)
    d, n, c = (math.cos(w), math.sin(w)), (-math.sin(w), math.cos(w)), (breite / 2, hoehe / 2)
    r = math.hypot(breite, hoehe) / 2
    k0, k1 = math.floor((-r - versatz) / abstand), math.ceil((r - versatz) / abstand)
    linien = []
    for k in range(k0, k1 + 1):
        s = versatz + k * abstand
        seg = _schnitt((c[0] + s * n[0], c[1] + s * n[1]), d, breite, hoehe)
        if seg and math.dist(*seg) > max(min_laenge, 1e-9):
            linien.append(seg)
    return linien


# ---------------------------------------------------------------- Finder (numpy)
WINKEL_GROB = [*range(-12, 13, 2), *range(78, 103, 2)]      # waagrechte und senkrechte Fugen
MIN_GUETE = 6.0                                             # darunter kein Vorschlag
ZAHN_Z = 2.5            # so deutlich (Streuungen über dem Mittel) muss eine Fuge am Zahn des Kamms sein
RAND_Z = 3.5            # und eine Randfuge außerhalb des Kamms


def _profil(grau, winkel: float):
    """Mittleres Grau je 1-px-Streifen quer zu Linien mit diesem Winkel. Fast schwarzer Hintergrund zählt nicht.
    Ergebnis: Profil, Gültigkeit je Streifen, Versatz des Streifens 0 zur Bildmitte."""
    import numpy as np
    h, b = grau.shape
    w = math.radians(winkel)
    ys, xs = np.mgrid[0:h, 0:b]
    s = (-(xs - b / 2) * math.sin(w) + (ys - h / 2) * math.cos(w)).ravel()
    s0 = math.floor(s.min())
    idx = (s - s0).astype(int)
    gew = (grau.ravel() > 0.08).astype(float)
    zahl = np.bincount(idx, weights=gew)
    summe = np.bincount(idx, weights=grau.ravel() * gew)
    gueltig = zahl >= 0.3 * zahl.max()
    profil = np.where(gueltig, summe / np.maximum(zahl, 1), 0.0)
    return profil, gueltig, s0


def _hochpass(profil, gueltig, fenster: int = 11):
    import numpy as np
    kern = np.ones(fenster)
    glatt = np.convolve(profil * gueltig, kern, "same") / np.maximum(np.convolve(gueltig.astype(float), kern, "same"), 1)
    return np.where(gueltig, profil - glatt, 0.0)


def _schaerfe(grau, winkel: float) -> float:
    profil, gueltig, _ = _profil(grau, winkel)
    h = _hochpass(profil, gueltig)
    return float(h[gueltig].std()) if gueltig.sum() > 10 else 0.0


def _kamm(sig, gueltig, perioden):
    """Bester Kamm: (guete, periode, phase). guete = Mittel der Zähne / Streuung * Wurzel der Zahnzahl."""
    import numpy as np
    best = (0.0, None, None)
    n = len(sig)
    lokal = np.maximum(np.maximum(sig, np.roll(sig, 1)), np.roll(sig, -1))      # 1 px Spiel
    lokal = lokal - lokal[gueltig].mean()            # das Spiel hebt auch Rauschen an: um den Mittelwert bereinigt
    sd = lokal[gueltig].std() or 1.0
    for p in perioden:
        phasen = np.arange(0, p, 0.5)
        zaehne = np.arange(0, n / p + 1)
        pos = np.rint(phasen[:, None] + zaehne[None, :] * p).astype(int)
        drin = pos < n
        pos = np.where(drin, pos, 0)
        ok = drin & gueltig[pos]
        zahl = ok.sum(axis=1)
        mittel = np.where(ok, lokal[pos], 0).sum(axis=1) / np.maximum(zahl, 1)
        g = mittel / sd * np.sqrt(np.maximum(zahl, 1))
        g[zahl < 3] = 0
        i = int(np.argmax(g))
        if g[i] > best[0]:
            best = (float(g[i]), float(p), float(phasen[i]))
    return best


def finden(grau, abstand_px: float | None = None) -> dict | None:
    """grau: 2D-Array 0..1 (verkleinerter Zuschnitt). abstand_px: bekannte Lamellendicke in Pixeln oder None.
    Ergebnis in Pixeln dieses Bildes: winkel, abstand, versatz (einer Linie zur Bildmitte), lagen (Versatz jeder
    Fuge, einzeln auf die dunkelste/hellste Stelle in der Nähe gerückt), guete; None, wenn nichts klar ist."""
    import numpy as np
    h, b = grau.shape
    schaerfe = {w: _schaerfe(grau, w) for w in WINKEL_GROB}
    w0 = max(schaerfe, key=schaerfe.get)
    fein = {w: _schaerfe(grau, w) for w in np.arange(w0 - 1.5, w0 + 1.51, 0.25)}
    winkel = float(max(fein, key=fein.get))
    profil, gueltig, s0 = _profil(grau, winkel)
    hp = _hochpass(profil, gueltig)
    laenge = int(gueltig.sum())
    if abstand_px:
        perioden = np.arange(abstand_px * 0.92, abstand_px * 1.08 + 0.01, 0.25)
    else:
        perioden = np.arange(12, max(13, laenge / 3), 0.5)
    best = max((_kamm(sig, gueltig, perioden) + (art,) for art, sig in (("dunkel", -hp), ("hell", hp))),
               key=lambda x: x[0])
    guete, p, phase, art = best
    if p is None or guete < MIN_GUETE:
        return None
    sig = -hp if art == "dunkel" else hp
    n = len(sig)
    z = np.where(gueltig, (sig - sig[gueltig].mean()) / (sig[gueltig].std() or 1.0), -np.inf)

    def spitze(a: float, e: float, schwelle: float) -> int | None:
        a, e = max(0, int(a)), min(n, int(e) + 1)
        if e <= a:
            return None
        j = a + int(np.argmax(z[a:e]))
        return j if z[j] >= schwelle else None

    # Zähne des Kamms, je auf die stärkste Stelle in der Nähe gerückt; ohne deutliche Linie dort fällt der Zahn weg
    lagen_i = set()
    for i in range(int((n - phase) / p) + 1):
        m = phase + i * p
        j = spitze(m - p / 6, m + p / 6, ZAHN_Z)
        if j is not None:
            lagen_i.add(j)
    # Randlamellen sind manchmal anders dick (Felix 28.11.2026): von der äußersten Fuge aus weiter nach außen suchen
    for richtung in (1, -1):
        while lagen_i:
            r = max(lagen_i) if richtung > 0 else min(lagen_i)
            a, e = sorted((r + richtung * 0.6 * p, r + richtung * 1.5 * p))
            j = spitze(a, e, RAND_Z)
            if j is None or j in lagen_i:
                break
            lagen_i.add(j)
    lagen = [float(j + s0 + 0.5) for j in sorted(lagen_i)]
    if len(lagen) < 2:
        return None
    versatz = phase + s0 + 0.5
    return {"winkel": round(winkel, 2), "abstand": round(p, 2), "versatz": round(versatz, 2),
            "lagen": [round(x, 2) for x in lagen], "guete": round(guete, 2), "art": art}


def vorschlag(pfad, abstand_mm: float | None = None, laengs_mm: float | None = None, mm_je_px: float | None = None,
              rand: int = 800) -> dict | None:
    """Zuschnitt lesen, verkleinern, finden. Maßstab: mm_je_px (eingemessen) oder laengs_mm (Bildbreite in mm).
    Längen im Ergebnis als Anteil der Bildbreite (der Editor rechnet mal lmm)."""
    import numpy as np
    from PIL import Image
    with Image.open(pfad) as bild:
        bild = bild.convert("L")
        f = min(1.0, rand / max(bild.size))
        klein = bild.resize((max(1, round(bild.width * f)), max(1, round(bild.height * f))), Image.BILINEAR)
        breite_voll = bild.width
    mm_je_px = mm_je_px or (laengs_mm / breite_voll if laengs_mm else None)
    grau = np.asarray(klein, dtype=float) / 255
    abstand_px = abstand_mm / mm_je_px * f if abstand_mm and mm_je_px else None
    e = finden(grau, abstand_px)
    if e is None:
        return None
    b = klein.width
    return {"winkel": e["winkel"], "abstand": e["abstand"] / b, "versatz": e["versatz"] / b,
            "lagen": [x / b for x in e["lagen"]], "guete": e["guete"], "art": e["art"],
            "lamelle_mm": round(e["abstand"] / f * mm_je_px, 1) if mm_je_px else None,
            "breite_px": breite_voll}
