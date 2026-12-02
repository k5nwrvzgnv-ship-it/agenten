"""Schattierte 3D-Ansichten (Maschinenbau-Stil: matte Flächen, schwarze Kanten) aus dem build123d-Modell.

Ohne CAD-Renderer und ohne neues Paket: Körper werden trianguliert (build123d.tessellate) und mit numpy in einen
Tiefenpuffer gerastert, parallel projiziert. Kanten entstehen aus Sprüngen in Tiefe, Flächennormale und Bauteil.
Die Rasterung (rastern, kanten) ist rein und getestet; render() holt die Dreiecke aus einer modell.Gruppe.
"""

from __future__ import annotations

import math

import numpy as np

# Farben je Bauteilart bzw. Namensanfang (RGB 0..1), gedeckte Werkstofftöne
FARBEN = {
    "profil": (0.80, 0.82, 0.85),  # Aluminium eloxiert
    "holz": (0.86, 0.74, 0.55),  # Kantholz Fichte, gehobelt
    "balken": (0.72, 0.56, 0.36),  # Altholzbalken
    "druck": (0.93, 0.52, 0.16),  # PETG orange
    "kauf": (0.30, 0.32, 0.35),  # Kaufteile allgemein: anthrazit
    "rolle": (0.62, 0.64, 0.66),  # Tragrolle Stahl verzinkt
    "gleit": (0.97, 0.97, 0.95),  # Gleitleiste PTFE/PE-UHMW, naturweiß
    "led": (0.95, 0.95, 0.92),
    "laser": (0.75, 0.12, 0.10),
    "kamera": (0.10, 0.35, 0.25),  # Platine grün
    "bestand": (0.55, 0.55, 0.55),
}


def farbe_fuer(art: str, name: str) -> tuple[float, float, float]:
    n = name.lower()
    if art == "kauf":
        for wort, schluessel in (("tragrolle", "rolle"), ("rolle", "rolle"), ("led", "led"), ("laser", "laser"),
                                 ("kamera", "kamera"), ("camera", "kamera"), ("stellfu", "kauf")):
            if wort in n:
                return FARBEN[schluessel]
    return FARBEN.get(art, FARBEN["bestand"])


def blickbasis(richtung: tuple[float, float, float], oben: tuple[float, float, float] = (0, 0, 1)) -> np.ndarray:
    """Zeilen: Bildachse u (rechts), v (oben), w (vom Betrachter weg, Tiefe). richtung zeigt vom Auge zur Szene."""
    w = np.asarray(richtung, float)
    w /= np.linalg.norm(w)
    u = np.cross(w, np.asarray(oben, float))
    if np.linalg.norm(u) < 1e-9:
        u = np.cross(w, (0, 1, 0))
    u /= np.linalg.norm(u)
    v = np.cross(u, w)
    return np.stack([u, v, w])


def rastern(punkte: np.ndarray, dreiecke: np.ndarray, farben: np.ndarray, ids: np.ndarray,
            basis: np.ndarray, breite: int, hoehe: int, rand: float = 0.04,
            licht: tuple[tuple[float, float, float], ...] = ((-0.4, 0.5, -0.75), (0.6, -0.3, -0.4)),
            ausschnitt: tuple[float, float, float, float] | None = None) -> dict[str, np.ndarray]:
    """Parallelprojektion mit Tiefenpuffer. punkte (N,3), dreiecke (M,3) Indizes, farben (M,3), ids (M,) Bauteil.
    licht: Richtungen im Bildsystem (u, v, w), aus denen Licht kommt (w < 0 = vom Betrachter her).
    ausschnitt: (u0, u1, v0, v1) in mm, sonst alles. Gibt rgb (H,W,3), tiefe, normale (H,W,3), id (H,W) zurück;
    Hintergrund: tiefe inf, id -1."""
    p = punkte @ basis.T  # (N,3) in u, v, w
    if ausschnitt is None:
        u0, u1, v0, v1 = p[:, 0].min(), p[:, 0].max(), p[:, 1].min(), p[:, 1].max()
    else:
        u0, u1, v0, v1 = ausschnitt
    massstab = min(breite * (1 - 2 * rand) / max(u1 - u0, 1e-9), hoehe * (1 - 2 * rand) / max(v1 - v0, 1e-9))
    mu, mv = (u0 + u1) / 2, (v0 + v1) / 2
    sx = (p[:, 0] - mu) * massstab + breite / 2
    sy = hoehe / 2 - (p[:, 1] - mv) * massstab
    sz = p[:, 2]

    tiefe = np.full((hoehe, breite), np.inf, np.float64)
    normale = np.zeros((hoehe, breite, 3), np.float32)
    rgb = np.ones((hoehe, breite, 3), np.float32)
    idbild = np.full((hoehe, breite), -1, np.int32)

    lichter = [np.asarray(lv, float) / np.linalg.norm(lv) for lv in licht]
    a, b, c = p[dreiecke[:, 0]], p[dreiecke[:, 1]], p[dreiecke[:, 2]]
    n = np.cross(b - a, c - a)
    laenge = np.linalg.norm(n, axis=1)
    gut = laenge > 1e-12
    n[gut] /= laenge[gut, None]
    n[n[:, 2] > 0] *= -1  # zum Betrachter drehen (beidseitig beleuchtet)

    for i in np.nonzero(gut)[0]:
        i0, i1, i2 = dreiecke[i]
        xs = np.array([sx[i0], sx[i1], sx[i2]])
        ys = np.array([sy[i0], sy[i1], sy[i2]])
        x0, x1 = max(int(math.floor(xs.min())), 0), min(int(math.ceil(xs.max())), breite - 1)
        y0, y1 = max(int(math.floor(ys.min())), 0), min(int(math.ceil(ys.max())), hoehe - 1)
        if x0 > x1 or y0 > y1:
            continue
        flaeche = (xs[1] - xs[0]) * (ys[2] - ys[0]) - (xs[2] - xs[0]) * (ys[1] - ys[0])
        if abs(flaeche) < 1e-12:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        l1 = ((xs[2] - xs[1]) * (gy - ys[1]) - (ys[2] - ys[1]) * (gx - xs[1])) / flaeche
        l2 = ((xs[0] - xs[2]) * (gy - ys[2]) - (ys[0] - ys[2]) * (gx - xs[2])) / flaeche
        l3 = 1 - l1 - l2
        innen = (l1 >= -1e-6) & (l2 >= -1e-6) & (l3 >= -1e-6)
        if not innen.any():
            continue
        z = l1 * sz[i0] + l2 * sz[i1] + l3 * sz[i2]
        ausw = tiefe[y0:y1 + 1, x0:x1 + 1]
        neu = innen & (z < ausw)
        if not neu.any():
            continue
        ausw[neu] = z[neu]
        normale[y0:y1 + 1, x0:x1 + 1][neu] = n[i]
        idbild[y0:y1 + 1, x0:x1 + 1][neu] = ids[i]
        hell = 0.38 + sum(g * max(0.0, float(n[i] @ lv)) for g, lv in zip((0.55, 0.22), lichter, strict=False))
        rgb[y0:y1 + 1, x0:x1 + 1][neu] = np.clip(np.asarray(farben[i]) * hell, 0, 1)
    return {"rgb": rgb, "tiefe": tiefe, "normale": normale, "id": idbild, "massstab": np.array(massstab)}


def kanten(bild: dict[str, np.ndarray], knick_grad: float = 35.0, tiefensprung: float = 3.0) -> np.ndarray:
    """Kantenmaske (H,W bool): Wechsel Bauteil/Hintergrund, Knick der Normale oder Stufe in der Tiefe. Die Stufe
    misst die zweite Differenz der Tiefe (mm), so zählen schräg gesehene ebene Flächen nicht als Kante."""
    idb, tiefe, nrm = bild["id"], bild["tiefe"], bild["normale"]
    maske = np.zeros(idb.shape, bool)
    cos_knick = math.cos(math.radians(knick_grad))
    t = np.where(np.isfinite(tiefe), tiefe, 1e12)
    for dy, dx in ((0, 1), (1, 0)):
        a = (slice(0, idb.shape[0] - dy), slice(0, idb.shape[1] - dx))
        b = (slice(dy, None), slice(dx, None))
        k = idb[a] != idb[b]
        k |= ((nrm[a] * nrm[b]).sum(-1) < cos_knick) & (idb[a] >= 0)
        maske[a] |= k
        # zweite Differenz: t[i-1] - 2 t[i] + t[i+1]
        c = (slice(0, idb.shape[0] - 2 * dy), slice(0, idb.shape[1] - 2 * dx))
        m = (slice(dy, idb.shape[0] - dy), slice(dx, idb.shape[1] - dx))
        e = (slice(2 * dy, None), slice(2 * dx, None))
        maske[m] |= np.abs(t[c] - 2 * t[m] + t[e]) > tiefensprung
    return maske


def zuschneiden(rgb: np.ndarray, rand: int = 40) -> np.ndarray:
    """Weißen Rand bis auf rand Pixel abschneiden."""
    inhalt = np.nonzero((rgb < 250).any(-1))
    if not len(inhalt[0]):
        return rgb
    y0, y1 = max(inhalt[0].min() - rand, 0), min(inhalt[0].max() + rand + 1, rgb.shape[0])
    x0, x1 = max(inhalt[1].min() - rand, 0), min(inhalt[1].max() + rand + 1, rgb.shape[1])
    return rgb[y0:y1, x0:x1]


def bild_aus(bild: dict[str, np.ndarray], linie: float = 0.08) -> np.ndarray:
    """RGB uint8 mit dunklen Kanten auf weißem Grund."""
    rgb = bild["rgb"].copy()
    rgb[kanten(bild)] = linie
    return (np.clip(rgb, 0, 1) * 255).astype(np.uint8)


def dreiecke_aus(gruppe, toleranz: float = 0.6, winkel: float = 0.35, ohne: tuple[str, ...] = ()):
    """Alle Bauteile einer modell.Gruppe triangulieren: punkte, dreiecke, farben, ids."""
    pts, tris, cols, ids = [], [], [], []
    basis = 0
    for nr, t in enumerate(gruppe.teile):
        if t.art in ohne:
            continue
        v, f = t.form.tessellate(toleranz, winkel)
        if not f:
            continue
        pts.append(np.array([(q.X, q.Y, q.Z) for q in v], float))
        tris.append(np.asarray(f, int) + basis)
        cols.append(np.tile(farbe_fuer(t.art, t.name), (len(f), 1)))
        ids.append(np.full(len(f), nr, int))
        basis += len(v)
    return np.vstack(pts), np.vstack(tris), np.vstack(cols), np.concatenate(ids)


def render(gruppe, richtung, breite: int = 2400, hoehe: int = 1500, ueberabtastung: int = 2,
           ausschnitt_welt: tuple[tuple[float, float, float], tuple[float, float, float]] | None = None,
           ohne: tuple[str, ...] = ()):
    """PIL-Bild der Gruppe aus Blickrichtung richtung (vom Auge zur Szene). ausschnitt_welt: Quader (min, max) in
    Weltkoordinaten, der das Bild füllt (z. B. nur die Station)."""
    from PIL import Image

    pts, tris, cols, ids = dreiecke_aus(gruppe, ohne=ohne)
    basis = blickbasis(richtung)
    aus = None
    if ausschnitt_welt:
        lo, hi = ausschnitt_welt
        ecken = np.array([(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]) @ basis.T
        aus = (ecken[:, 0].min(), ecken[:, 0].max(), ecken[:, 1].min(), ecken[:, 1].max())
    b = rastern(pts, tris, cols, ids, basis, breite * ueberabtastung, hoehe * ueberabtastung, ausschnitt=aus)
    rgb = zuschneiden(bild_aus(b), 40 * ueberabtastung)
    bild = Image.fromarray(rgb)
    if ueberabtastung > 1:
        bild = bild.resize((rgb.shape[1] // ueberabtastung, rgb.shape[0] // ueberabtastung), Image.Resampling.LANCZOS)
    return bild


ANSICHTEN = {
    # Name: (Blickrichtung vom Auge zur Szene, Ausschnitt in Welt oder None, Größe)
    "anlage-isometrie": ((1.0, -1.15, -0.85), None, (2400, 1350)),
    "station-schraeg-vorn": ((0.85, -0.75, -0.55), ((-520, -800, 0), (520, 900, 1500)), (2000, 1600)),
    "station-stirn": ((1.0, 0.0, 0.0), ((-520, -800, 0), (520, 900, 1500)), (1400, 1400)),
}


def main() -> int:
    """Ansichten als PNG: python -m konstruktion.ansicht3d [--kipp GRAD] [--modell] ZIELORDNER [NAME ...]"""
    import argparse
    from pathlib import Path

    ap = argparse.ArgumentParser()
    ap.add_argument("ziel")
    ap.add_argument("--kipp", type=float, default=None, help="Neigung zum Vergleich (sonst KIPP_GRAD)")
    ap.add_argument("--modell", action="store_true", help="3D-Modell fürs Handy (USDZ, GLB) statt Bildern")
    ap.add_argument("namen", nargs="*")
    args = ap.parse_args()
    g, bl, st, index = anlage_aktuell(args.kipp)
    ziel = Path(args.ziel)
    if args.modell:
        for datei in modell_schreiben(g, ziel):
            print(datei, f"{datei.stat().st_size / 1e6:.1f} MB")
        return 0
    ziel.mkdir(parents=True, exist_ok=True)
    for name in args.namen or list(ANSICHTEN):
        datei = ziel / f"{name}{'' if args.kipp is None else f'-{args.kipp:.0f}grad'}.png"
        ansicht(g, bl, st, name, index).save(datei, optimize=True)
        print(datei)
    return 0


def anlage_mit_balken():
    """Anlage des gesetzten Stands (modell.setzen) mit dem längsten Balken mitten im Durchlauf.
    Gibt (gruppe, balken, station)."""
    from . import modell

    g = modell.anlage(mit_balken=False)
    bl, st = modell.BALKEN, modell.STATION
    x0 = -bl.laenge_max / 2  # Schwerpunkt in der Kameraebene
    g.teile.append(modell.Bauteil(modell.balken_b(bl.b_max, bl.h_max, bl.laenge_max, x0).moved(
        modell.kipp_ort(st.z0_welt)), "Balken", "balken"))
    return g, bl, st


def anlage_aktuell(kipp: float | None = None):
    """Wie bauen.py: aktuelle Version aus aenderungen.json setzen, dann anlage_mit_balken.
    kipp: andere Neigung nur fürs Bild, die Auslegung bleibt. Gibt (gruppe, balken, station, index)."""
    from . import aenderungen as ae
    from . import auslegung, modell
    from .bauen import AENDERUNGEN

    version = ae.aktuell(ae.lesen(AENDERUNGEN))
    stand = ae.anwenden(version.get("werte") or {})
    modell.setzen(stand.station, stand.balken, stand.bahn)
    if kipp is not None:
        auslegung.welt.__defaults__ = (kipp, 0.0)
        modell.KIPP_GRAD = kipp
    return (*anlage_mit_balken(), version.get("index") or ae.CODE_INDEX)


def ansicht(g, bl, st, name: str, index: str):
    """Eine Ansicht aus ANSICHTEN als beschriftetes PIL-Bild."""
    from . import modell

    richtung, aus, (b, h) = ANSICHTEN[name]
    if name.startswith("anlage"):
        gruppe = g
    else:
        gruppe = modell.Gruppe("Station")
        gruppe.teile = [t for t in g.teile if t.art != "balken" and _in(t.form, aus)]
        stueck = 1400.0  # nur ein Stück Balken durch die Station
        gruppe.teile.append(modell.Bauteil(modell.balken_b(bl.b_max, bl.h_max, stueck, -stueck / 2).moved(
            modell.kipp_ort(st.z0_welt)), "Balken", "balken"))
    return beschriften(render(gruppe, richtung, b, h),
                       f"Neigung {modell.KIPP_GRAD:.0f}°  ·  Balken {bl.laenge_max:.0f} x {bl.b_max:.0f} x "
                       f"{bl.h_max:.0f} mm  ·  Index {index}")


def modell_schreiben(g, ziel) -> list:
    """3D-Modell fürs Handy (scanner.usdz, scanner.glb) nach ziel."""
    from . import modell3d

    ziel.mkdir(parents=True, exist_ok=True)
    pts, tris, cols, _ = dreiecke_aus(g, toleranz=1.5, winkel=0.5)
    return modell3d.schreiben(pts, tris, cols, ziel / "scanner")


def erzeugen(aus, index: str) -> list:
    """Für bauen.py: alle Ansichten nach aus/ansichten, Handy-Modell nach aus/modell3d (gesetzter Stand)."""
    g, bl, st = anlage_mit_balken()
    (aus / "ansichten").mkdir(parents=True, exist_ok=True)
    dateien = []
    for name in ANSICHTEN:
        datei = aus / "ansichten" / f"{name}.png"
        ansicht(g, bl, st, name, index).save(datei, optimize=True)
        dateien.append(datei)
    return dateien + modell_schreiben(g, aus / "modell3d")


def beschriften(bild, text: str, schrift: str = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
    """Textzeile unter das Bild (grau, klein), wie ein Bildvermerk."""
    from PIL import Image, ImageDraw, ImageFont

    groesse = max(16, bild.width // 70)
    font = ImageFont.truetype(schrift, groesse)
    neu = Image.new("RGB", (bild.width, bild.height + 2 * groesse), "white")
    neu.paste(bild, (0, 0))
    ImageDraw.Draw(neu).text((groesse, bild.height + groesse // 3), text, fill=(90, 90, 90), font=font)
    return neu


def _in(form, aus) -> bool:
    bb = form.bounding_box()
    lo, hi = aus
    return bb.min.X >= lo[0] - 1 and bb.max.X <= hi[0] + 1


if __name__ == "__main__":
    raise SystemExit(main())
