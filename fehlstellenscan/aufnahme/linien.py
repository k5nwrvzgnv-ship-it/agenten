"""Risse als Mittellinie mit Breite (Jan 28.11.2026). Läuft in der Trainings-.venv (numpy, opencv).

Ein Riss-Objekt trägt neben dem Umriss p die Linie l (Punkte in Anteilen des Zuschnitts) und die Breite w (Anteil der
Bildbreite). Das Training sieht weiter nur p; p entsteht aus l und w (umriss, im Browser gleich gerechnet).
Aus vorhandenen Umrissen (Vorlabel) macht linien() Mittellinien: Skelett der Maske, Äste kürzer als die Breite fallen
weg, an Gabelungen laufen die zwei geradesten Stücke durch, jedes weitere wird ein eigener Riss, der dort endet."""

import cv2
import numpy as np

MIN_BREITE_PX = 3.0         # schmaler wird kein Umriss, sonst verschwindet der Riss in der Trainingsmaske
MAX_PUNKTE = 60             # Punkte je Linie nach dem Vereinfachen
LINIEN_SCHLUESSEL = {"crack", "riss_klebefuge", "fuge"}


# ---------------------------------------------------------------- Linie -> Umriss
def _tangenten(a, b, c, d):
    """Tangenten an b und c für das Stück b -> c, zentripetal (Abstände hoch 0,5). Die gleichmäßige Fassung schoss
    bei ungleich langen Nachbarstücken weit über und gab Schlaufen (Jan 02.12.2026, 145 von 1020 Risslinien)."""
    d1 = np.hypot(*(c - b)) ** 0.5
    if d1 < 1e-9:
        return np.zeros(2), np.zeros(2)
    d0, d2 = np.hypot(*(b - a)) ** 0.5, np.hypot(*(d - c)) ** 0.5
    d0, d2 = (d0 if d0 > 1e-9 else d1), (d2 if d2 > 1e-9 else d1)    # verdoppeltes Ende: wie gleichmäßig
    m1 = ((b - a) / d0 - (c - a) / (d0 + d1) + (c - b) / d1) * d1
    m2 = ((c - b) / d1 - (d - b) / (d1 + d2) + (d - c) / d2) * d1
    return m1, m2


def spline(punkte, schritt: float) -> np.ndarray:
    """Catmull-Rom durch alle Punkte (zentripetal, offen, Enden verdoppelt), etwa alle `schritt` Einheiten ein
    Punkt. Im Browser gleich (labeln.js spline, stueck)."""
    p = np.asarray(punkte, dtype=float)
    if len(p) < 2:
        return p
    q = np.vstack([p[:1], p, p[-1:]])
    aus = [p[0]]
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1], q[i], q[i + 1], q[i + 2]
        m1, m2 = _tangenten(a, b, c, d)
        n = max(1, int(np.ceil(np.hypot(*(c - b)) / max(schritt, 1e-9))))
        for t in np.arange(1, n + 1) / n:
            t2, t3 = t * t, t * t * t
            aus.append((2 * t3 - 3 * t2 + 1) * b + (t3 - 2 * t2 + t) * m1 + (3 * t2 - 2 * t3) * c + (t3 - t2) * m2)
    return np.array(aus)


def umriss(punkte, breite: float, min_breite: float = 0.0) -> list[list[float]]:
    """Geschlossener Umriss um die Linie, halbe Breite je Seite, runde Enden. Gleiche Einheiten wie die Punkte."""
    h = max(breite, min_breite) / 2
    p = spline(punkte, max(h, 1e-6))
    p = p[np.r_[True, np.hypot(*np.diff(p, axis=0).T) > 1e-9]]
    if len(p) < 2:
        x, y = (p[0] if len(p) else (0.0, 0.0))
        return [[x + h * np.cos(a), y + h * np.sin(a)] for a in np.linspace(0, 2 * np.pi, 8, endpoint=False)]
    t = np.gradient(p, axis=0)
    t /= np.maximum(np.hypot(*t.T), 1e-12)[:, None]
    n = np.stack([-t[:, 1], t[:, 0]], axis=1)
    links, rechts = p + n * h, p - n * h

    def kappe(m, von):                         # Halbkreis von links nach rechts um das Ende m
        w0 = np.arctan2(*(von - m)[::-1])
        return [m + h * np.array([np.cos(w0 - a), np.sin(w0 - a)]) for a in np.linspace(0, np.pi, 5)[1:-1]]

    aus = list(links) + kappe(p[-1], links[-1]) + list(rechts[::-1]) + kappe(p[0], rechts[0])
    return ohne_schlaufen([[float(a), float(b)] for a, b in aus])


def _schnitt(a, b, c, d):
    """Schnittpunkt der Strecken a-b und c-d, wenn sie sich echt kreuzen, sonst None."""
    r, s = (b[0] - a[0], b[1] - a[1]), (d[0] - c[0], d[1] - c[1])
    nenner = r[0] * s[1] - r[1] * s[0]
    if abs(nenner) < 1e-12:
        return None
    t = ((c[0] - a[0]) * s[1] - (c[1] - a[1]) * s[0]) / nenner
    u = ((c[0] - a[0]) * r[1] - (c[1] - a[1]) * r[0]) / nenner
    return [a[0] + t * r[0], a[1] + t * r[1]] if 0 < t < 1 and 0 < u < 1 else None


def ohne_schlaufen(p: list, runden: int = 50) -> list:
    """Geschlossener Umriss ohne Selbstkreuzung: an jeder Kreuzung fällt der kürzere Teil weg (die Schlaufe), der
    Schnittpunkt bleibt. Schlaufen entstehen, wo die Linie enger biegt als die halbe Breite (Innenseite faltet sich).
    Raster in Stücklänge, damit nur nahe Stücke verglichen werden. Im Browser gleich (labeln.js ohneSchlaufen)."""
    for _ in range(runden):
        n = len(p)
        if n < 4:
            return p
        zelle = max(max(abs(p[(k + 1) % n][0] - p[k][0]), abs(p[(k + 1) % n][1] - p[k][1])) for k in range(n)) or 1.0
        raster: dict = {}
        treffer = None
        for k in range(n):
            a, b = p[k], p[(k + 1) % n]
            zellen = {(int(np.floor(x / zelle)), int(np.floor(y / zelle))) for x in (a[0], b[0]) for y in (a[1], b[1])}
            for z in zellen:
                for i in raster.get(z, ()):
                    if i == k - 1 or (i == 0 and k == n - 1):
                        continue
                    x = _schnitt(p[i], p[i + 1], a, b)
                    if x:
                        treffer = (i, k, x)
                        break
                if treffer:
                    break
                raster.setdefault(z, []).append(k)
            if treffer:
                break
        if not treffer:
            return p
        i, j, x = treffer
        p = p[:i + 1] + [x] + p[j + 1:] if j - i <= n - (j - i) else [x] + p[i + 1:j + 1]
    return p


def laenge(punkte) -> float:
    p = spline(punkte, 1.0) if len(punkte) > 2 else np.asarray(punkte, dtype=float)
    return float(np.sum(np.hypot(*np.diff(p, axis=0).T))) if len(p) > 1 else 0.0


# ---------------------------------------------------------------- Maske -> Linien
def skelett(maske: np.ndarray) -> np.ndarray:
    """Zhang-Suen-Verdünnung (bool), ein Pixel breit, 8er-Nachbarschaft."""
    b = np.pad(maske.astype(bool), 1)
    while True:
        geaendert = False
        for schritt in (0, 1):
            p = b
            n = [np.roll(np.roll(p, dy, 0), dx, 1) for dy, dx in
                 ((1, 0), (1, -1), (0, -1), (-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1))]
            # Nachbarn P2..P9 im Uhrzeigersinn ab oben: roll(+1) holt den Pixel darüber
            p2, p3, p4, p5, p6, p7, p8, p9 = n
            nb = sum(x.astype(np.uint8) for x in n)
            folge = [p2, p3, p4, p5, p6, p7, p8, p9, p2]
            wechsel = sum((~folge[i] & folge[i + 1]).astype(np.uint8) for i in range(8))
            if schritt == 0:
                weg = p & (nb >= 2) & (nb <= 6) & (wechsel == 1) & ~(p2 & p4 & p6) & ~(p4 & p6 & p8)
            else:
                weg = p & (nb >= 2) & (nb <= 6) & (wechsel == 1) & ~(p2 & p4 & p8) & ~(p2 & p6 & p8)
            if weg.any():
                b = b & ~weg
                geaendert = True
        if not geaendert:
            return b[1:-1, 1:-1]


ACHT = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]


def _zweige(sk: np.ndarray) -> np.ndarray:
    """Je Skelettpixel die Zahl der Zweige: Übergänge leer -> belegt im Kreis der 8 Nachbarn. Treppenstufen zählen
    so als 2 (durchlaufend), erst echte Gabelungen als 3 oder mehr."""
    b = np.pad(sk, 1)
    ring = [np.roll(np.roll(b, dy, 0), dx, 1)[1:-1, 1:-1] for dy, dx in
            ((1, 0), (1, -1), (0, -1), (-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1))]
    return sum((~ring[i] & ring[(i + 1) % 8]).astype(int) for i in range(8)) * sk


def _ordnen(pixel: set) -> list[tuple[int, int]]:
    """Pixel eines Stücks ohne Gabelung als Kette, beginnend an einem Ende (oder irgendwo bei einem Ring)."""
    def nachbarn(q):
        return [(q[0] + dy, q[1] + dx) for dy, dx in ACHT if (q[0] + dy, q[1] + dx) in pixel]
    start = next((q for q in pixel if len(nachbarn(q)) <= 1), next(iter(pixel)))
    kette, gesehen = [start], {start}
    while True:
        weiter = [q for q in nachbarn(kette[-1]) if q not in gesehen]
        if not weiter:
            return kette
        # gerade Nachbarn vor schrägen, damit die Kette keine Ecke abkürzt und Pixel liegen lässt
        q = min(weiter, key=lambda q: abs(q[0] - kette[-1][0]) + abs(q[1] - kette[-1][1]))
        kette.append(q)
        gesehen.add(q)


def _richtung(kette: list, vom_ende: bool, n: int) -> np.ndarray:
    """Richtung, in die ein Stück von seinem Ende weg in den Knoten zeigt (Einheitsvektor, x/y)."""
    k = kette[::-1] if vom_ende else kette
    a, b = np.array(k[min(n, len(k) - 1)], float), np.array(k[0], float)
    d = (b - a)[::-1]
    return d / max(np.hypot(*d), 1e-9)


def linien(maske: np.ndarray) -> list[tuple[list[list[float]], float]]:
    """Mittellinien einer Maske (bool, Pixel): Liste von (Punkte x/y in Pixeln, Breite in Pixeln)."""
    maske = maske.astype(bool)
    if maske.sum() < 3:
        return []
    abstand = cv2.distanceTransform(maske.astype(np.uint8), cv2.DIST_L2, cv2.DIST_MASK_PRECISE)
    sk = skelett(maske)
    if not sk.any():
        return []
    # Gabelpixel samt ihren Nachbarn, sonst hängen die Zweige schräg am Knoten vorbei noch zusammen
    knoten = sk & (cv2.dilate((_zweige(sk) >= 3).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0)
    _, knoten_id = cv2.connectedComponents(knoten.astype(np.uint8), connectivity=8)
    rest = sk & ~knoten
    zahl, stueck_id = cv2.connectedComponents(rest.astype(np.uint8), connectivity=8)
    breite_px = max(1.0, 2 * float(np.median(abstand[sk])) - 1)
    mitte = {}                                        # Knoten -> Mittelpunkt (y, x)
    for kid in range(1, int(knoten_id.max()) + 1):
        ys, xs = np.nonzero(knoten_id == kid)
        mitte[kid] = (float(ys.mean()), float(xs.mean()))

    def knoten_an(q):
        for dy, dx in ACHT:
            y, x = q[0] + dy, q[1] + dx
            if 0 <= y < sk.shape[0] and 0 <= x < sk.shape[1] and knoten_id[y, x]:
                return int(knoten_id[y, x])
        return None

    stuecke = {}                                      # id -> [Kette (y,x), Knoten am Anfang, Knoten am Ende]
    for sid in range(1, zahl):
        ys, xs = np.nonzero(stueck_id == sid)
        kette = _ordnen(set(zip(ys.tolist(), xs.tolist(), strict=True)))
        stuecke[sid] = [kette, knoten_an(kette[0]), knoten_an(kette[-1])]
    # Äste: ein freies Ende, kürzer als 1,5 Breiten (mindestens 4 px) -> weg
    kurz = max(4.0, 1.5 * breite_px)
    for sid, (kette, a, e) in list(stuecke.items()):
        if (a is None) != (e is None) and len(kette) < kurz and len(stuecke) > 1:
            del stuecke[sid]
    # Knoten ohne Stück (reiner Knotenhaufen) übergehen; an jedem Knoten die zwei geradesten Enden verbinden
    naechste = max(stuecke, default=0) + 1
    for kid in mitte:
        while True:
            enden = [(sid, ende) for sid, (k, a, e) in stuecke.items() for ende, x in ((0, a), (1, e)) if x == kid]
            paare = []
            for i in range(len(enden)):
                for j in range(i + 1, len(enden)):
                    (s1, e1), (s2, e2) = enden[i], enden[j]
                    if s1 == s2:
                        continue
                    cos = float(np.dot(_richtung(stuecke[s1][0], e1 == 1, 6), _richtung(stuecke[s2][0], e2 == 1, 6)))
                    paare.append((cos, enden[i], enden[j]))
            paare = [x for x in paare if x[0] < -0.5]   # Winkel über 120 Grad: läuft durch
            if not paare:
                break
            _, (s1, e1), (s2, e2) = min(paare, key=lambda x: x[0])
            k1, a1, z1 = stuecke.pop(s1)
            k2, a2, z2 = stuecke.pop(s2)
            if e1 == 0:
                k1, a1, z1 = k1[::-1], z1, a1
            if e2 == 1:
                k2, a2, z2 = k2[::-1], z2, a2
            m = mitte[kid]
            stuecke[naechste] = [k1 + [(round(m[0]), round(m[1]))] + k2, a1, z2]
            naechste += 1                  # übrige Enden an diesem Knoten bleiben Rissenden
    ergebnis = []
    for kette, a, e in stuecke.values():
        for ende, kid in ((0, a), (1, e)):            # Enden an einem Knoten reichen bis zu dessen Mitte
            if kid is not None:
                m = (round(mitte[kid][0]), round(mitte[kid][1]))
                if ende == 0 and kette[0] != m:
                    kette = [m] + kette
                elif ende == 1 and kette[-1] != m:
                    kette = kette + [m]
        if len(kette) < 2:
            continue
        pts = np.array([[x, y] for y, x in kette], dtype=np.float32)
        b = max(1.0, 2 * float(np.median([abstand[y, x] for y, x in kette])) - 1)
        einfach = cv2.approxPolyDP(pts.reshape(-1, 1, 2), max(1.0, b / 2), False).reshape(-1, 2)
        while len(einfach) > MAX_PUNKTE:
            einfach = einfach[::2] if len(einfach) % 2 else np.vstack([einfach[:-1:2], einfach[-1:]])
        ergebnis.append(([[float(x), float(y)] for x, y in einfach], b))
    ergebnis.sort(key=lambda x: -laenge(x[0]))
    lang = [x for x in ergebnis if laenge(x[0]) >= max(4.0, 1.5 * x[1])]
    return lang or ergebnis[:1]


# ---------------------------------------------------------------- Objekte
def objekt_umriss(linie: list, w: float, breite_px: int, hoehe_px: int) -> list[list[float]]:
    """Umriss in Anteilen aus Linie (Anteile) und Breite (Anteil der Bildbreite)."""
    pts = [[u * breite_px, v * hoehe_px] for u, v in linie]
    p = umriss(pts, w * breite_px, MIN_BREITE_PX)
    return [[round(min(1.0, max(0.0, x / breite_px)), 6), round(min(1.0, max(0.0, y / hoehe_px)), 6)] for x, y in p]


def umwandeln(objekte: list[dict], breite_px: int, hoehe_px: int, linien_ids: set[int]) -> tuple[list[dict], int]:
    """Offene Umrisse der Linienklassen (ohne l) werden zu Linien, an Gabelungen getrennt. Bestätigte bleiben.
    Gibt die neuen Objekte und die Zahl der umgewandelten Umrisse zurück."""
    aus, zahl = [], 0
    for o in objekte:
        if o.get("ok") or o.get("k") not in linien_ids or o.get("l"):
            aus.append(o)
            continue
        pts = np.array([[u * breite_px, v * hoehe_px] for u, v in o["p"]], dtype=np.float64)
        x0, y0 = np.floor(pts.min(axis=0)).astype(int) - 2      # nur der Bereich des Umrisses, sonst dauert's
        x1, y1 = np.ceil(pts.max(axis=0)).astype(int) + 3
        maske = np.zeros((y1 - y0, x1 - x0), np.uint8)
        cv2.fillPoly(maske, [np.round(pts - [x0, y0]).astype(np.int32)], 1)
        gefunden = [([[x + x0, y + y0] for x, y in q], b) for q, b in linien(maske > 0)]
        if not gefunden:
            aus.append(o)
            continue
        zahl += 1
        for punkte, b in gefunden:
            linie = [[round(x / breite_px, 6), round(y / hoehe_px, 6)] for x, y in punkte]
            w = round(b / breite_px, 6)
            aus.append({**o, "l": linie, "w": w, "p": objekt_umriss(linie, w, breite_px, hoehe_px)})
    return aus, zahl
