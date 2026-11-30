"""Kacheln für die Risse der KI-Sicht (Jan 29.11.2026 „Ja, umbauen“). Reine Logik ohne Netz und ohne Claude.

Warum: Claude verkleinert große Bilder. Der Zuschnitt aus der Vorschau (2400 px) ist schon klein, Risse gehen unter.
Messung 29.11. an B004 (S1_01 bis S1_05, 45 Risse von Jan, 3 mm Umkreis): ganzes Foto Recall 0,62 / Precision 0,75,
2 x 2 Kacheln aus dem Original (je etwa 1450 x 1550 px, ohne Verkleinerung) Recall 0,86 / Precision 0,84, bei gut
dem Dreifachen der Kosten. Deshalb nur für die Rissklassen; alle anderen Klassen bleiben beim ganzen Foto.
Die Kacheln überlappen, damit ein Riss an der Schnittkante nicht verloren geht. Dieselben Risse aus zwei Kacheln
werden zusammengeführt (der größere bleibt)."""

import cv2
import numpy as np

RISS = {"crack", "riss_klebefuge"}          # Schlüssel der Klassen, die mit Kacheln gesucht werden
TEILE = 2                                   # Kacheln je Seite
UEBERLAPP = 0.15                            # Anteil der Seite, den benachbarte Kacheln gemeinsam haben
MASKE_TEILER = 4                            # Masken zum Vergleichen in Viertelauflösung
NAH_PX = 3                                  # in der Maske: so nah gilt ein Riss als derselbe
DOPPELT = 0.5                               # so viel vom kleineren Objekt im größeren: dasselbe Objekt


def riss_gewaehlt(klassen: dict, ids: list[int] | None) -> bool:
    """Ist mindestens eine Rissklasse aktiv und (ids None = alle) gewählt?"""
    return any(k["aktiv"] and k["schluessel"] in RISS and (ids is None or k["id"] in ids)
               for k in klassen["klassen"])


def raster(breite: int, hoehe: int) -> list[tuple[int, int, int, int]]:
    """Kacheln (x0, y0, b, h) in Pixeln, TEILE x TEILE, Reihenfolge zeilenweise, mit Überlappung."""
    b, h = round(breite * (1 / TEILE + UEBERLAPP / 2)), round(hoehe * (1 / TEILE + UEBERLAPP / 2))
    xs = [round(i * (breite - b) / (TEILE - 1)) for i in range(TEILE)]
    ys = [round(i * (hoehe - h) / (TEILE - 1)) for i in range(TEILE)]
    return [(x, y, b, h) for y in ys for x in xs]


def zurueck(objekte: list[dict], kachel: tuple[int, int, int, int], breite: int, hoehe: int) -> list[dict]:
    """Objekte in Anteilen der Kachel -> Anteile des ganzen Zuschnitts (Umriss p, Linie l, Breite w)."""
    x0, y0, b, h = kachel

    def punkte(pp):
        return [[round((x0 + x * b) / breite, 6), round((y0 + y * h) / hoehe, 6)] for x, y in pp]

    aus = []
    for o in objekte:
        n = {**o, "p": punkte(o["p"])}
        if o.get("l"):
            n["l"] = punkte(o["l"])
            n["w"] = round(o["w"] * b / breite, 6)
        aus.append(n)
    return aus


def _maske(o: dict, breite: int, hoehe: int) -> np.ndarray:
    m = np.zeros((max(1, hoehe // MASKE_TEILER), max(1, breite // MASKE_TEILER)), np.uint8)
    pts = np.array([[x * m.shape[1], y * m.shape[0]] for x, y in o["p"]])
    cv2.fillPoly(m, [np.round(pts).astype(np.int32)], 1)
    return m


def zusammen(gruppen: list[list[dict]], breite: int, hoehe: int) -> list[dict]:
    """Objekte aller Kacheln (je Kachel eine Liste, Anteile des Zuschnitts) ohne Doppelte aus der Überlappung.
    Nur Objekte aus verschiedenen Kacheln können doppelt sein; ist ein kleineres zur Hälfte im größeren (3 Maskenpixel
    Toleranz), fällt es weg."""
    alle = [(i, o, _maske(o, breite, hoehe)) for i, g in enumerate(gruppen) for o in g]
    alle.sort(key=lambda t: -int(t[2].sum()))
    kern = np.ones((2 * NAH_PX + 1, 2 * NAH_PX + 1), np.uint8)
    rand = NAH_PX / max(1, min(breite, hoehe) // MASKE_TEILER)    # Toleranz der Maske als Anteil, für den Kastentest

    def kasten(o):
        xs, ys = [x for x, _ in o["p"]], [y for _, y in o["p"]]
        return min(xs) - rand, min(ys) - rand, max(xs) + rand, max(ys) + rand

    def beruehrt(a, b):
        return a[0] <= b[2] and b[0] <= a[2] and a[1] <= b[3] and b[1] <= a[3]

    behalten = []                                   # (Kachel, Kasten, Objekt, Maske verbreitert)
    for i, o, m in alle:
        flaeche, k = int(m.sum()), kasten(o)
        if flaeche and any(j != i and beruehrt(k, kd) and (m & d).sum() >= DOPPELT * flaeche
                           for j, kd, _, d in behalten):
            continue
        behalten.append((i, k, o, cv2.dilate(m, kern)))
    return [o for _, _, o, _ in behalten]
