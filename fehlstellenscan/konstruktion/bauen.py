"""Erzeugt Zeichnungssatz (PDF), 3D-Modelle (STEP), Stück- und Bestellliste der Bauform B (Variante C).

Aufruf (am Server, Speichergrenze wie die anderen Läufe):
  systemd-run --user --scope -p MemoryMax=2500M .venv/bin/python -m konstruktion.bauen [--nur BLATT]
Ergebnis in docs/konstruktion/. Maße und Index aus der aktuellen Version in data/konstruktion/aenderungen.json
(konstruktion.aenderungen), sonst der Code (Index A).
Rüdiger: --werte DATEI ({"index", "werte"}) --aus ORDNER --pruefen --ohne-step. Mit --pruefen erst Grenzen,
Sichtprüfung, Kollisionen und Durchlauf; fällt etwas durch, steht es in ORDNER/pruefung.json, Rückgabe 3.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
from collections import Counter
from pathlib import Path

from build123d import export_step

from . import aenderungen as ae
from . import katalog as k
from . import modell as m
from . import zeichnung as z
from .auslegung import (X_SEGMENT, Bahn, Balken, Station, Teil, brutto, kameras, kamera_feld, kipp_bahn, kraefte,
                        laser_ecken, laser_faecher, rollen_luecke, rollenlast, schienen_durchbiegung, stangen_bedarf,
                        stueckliste, summe, versand_motedis, zusammenfassen)

AUS = Path(__file__).resolve().parents[1] / "docs" / "konstruktion"
AENDERUNGEN = Path(__file__).resolve().parents[1] / "data" / "konstruktion" / "aenderungen.json"
S, BL, BA = Station(), Balken(), Bahn()
INDEX = ae.CODE_INDEX  # Änderungsindex im Schriftfeld, aus der Version
VORNE = ((-1.0, 0.0, 0.0), (0.0, 0.0, 1.0))  # Ansicht A: vom Auslauf gegen die Laufrichtung
LINKS = ((0.0, 1.0, 0.0), (0.0, 0.0, 1.0))  # Ansicht von links (Methode 1: rechts daneben)
OBEN = ((0.0, 0.0, -1.0), (-1.0, 0.0, 0.0))  # Draufsicht (Methode 1: darunter)
LANG_VORNE = ((0.0, 1.0, 0.0), (0.0, 0.0, 1.0))  # Anlage: Blick von der Anschlagseite
LANG_OBEN = ((0.0, 0.0, -1.0), (0.0, 1.0, 0.0))

SPALTEN_SL = [("Pos.", 10, "m"), ("Menge", 12, "r"), ("Einh.", 9, "m"), ("Benennung", 97, "l"),
              ("Art.-Nr. / Norm", 28, "l"), ("Lieferant", 24, "l")]


def _zaehlen(g: m.Gruppe) -> dict[tuple[str, float], int]:
    return dict(Counter((b.name, b.laenge) for b in g.teile if b.art != "balken"))


def liste_und_pos(g: m.Gruppe) -> tuple[list[dict], dict[tuple[str, float], int]]:
    zeilen = stueckliste(g.liste, _zaehlen(g))
    pos = {(zl["name"], zl["laenge"]): zl["pos"] for zl in zeilen}
    return zeilen, pos


def pos_punkte(g: m.Gruppe, pos: dict, nur: set[int] | None = None) -> dict[int, tuple[float, float, float]]:
    """Je Position ein Punkt auf einem Körper (Mitte des ersten Körpers dieser Position)."""
    aus: dict[int, tuple[float, float, float]] = {}
    for b in g.teile:
        key = (b.name, round(b.laenge)) if (b.name, round(b.laenge)) in pos else (b.name, 0)
        p = pos.get(key)
        if p is None or p in aus or (nur and p not in nur):
            continue
        c = b.form.bounding_box().center()
        aus[p] = (c.X, c.Y, c.Z)
    return aus


def sl_zeilen(zeilen: list[dict]) -> list[list[str]]:
    return [[str(zl["pos"]), _zahl(zl["menge"]), zl["einheit"], zl["benennung"], zl["artnr"], zl["lieferant"]]
            for zl in zeilen]


def _zahl(x: float) -> str:
    return str(int(x)) if float(x).is_integer() else f"{x:.2f}".replace(".", ",")


def kopf(titel, unter, nummer, massstab, blatt="1/1", art="Zusammenbauzeichnung", werkstoff="siehe Stückliste"):
    return z.Kopf(titel, unter, nummer, blatt, massstab, werkstoff, art, index=INDEX)


def ansicht(form, richtung, massstab, mitte=(0.0, 0.0), verdeckt=False) -> z.Ansicht:
    a = z.projektion(form, richtung[0], richtung[1], massstab, verdeckt)
    a.mitte_papier = mitte
    return a


def setze(a: z.Ansicht, links: float, oben: float) -> None:
    """Ansicht so legen, dass ihre linke obere Ecke bei (links, oben) liegt."""
    w, h = a.groesse()
    a.mitte_papier = (links + w / 2, oben + h / 2)


def daneben(a: z.Ansicht, haupt: z.Ansicht, links: float) -> None:
    """Seitenansicht rechts neben der Hauptansicht, gleiche Höhenlage (Projektion Methode 1)."""
    a.mitte_modell = (a.mitte_modell[0], haupt.mitte_modell[1])
    a.mitte_papier = (links + a.groesse()[0] / 2, haupt.mitte_papier[1])


def darunter(a: z.Ansicht, haupt: z.Ansicht, oben: float) -> None:
    """Draufsicht unter der Hauptansicht, gleiche Lage in x (Projektion Methode 1)."""
    a.mitte_modell = (haupt.mitte_modell[0], a.mitte_modell[1])
    a.mitte_papier = (haupt.mitte_papier[0], oben + a.groesse()[1] / 2)


def stuecklisten_blaetter(zeilen, titel, nummer, start_blatt: int, gesamt: int) -> list[z.Blatt]:
    """Stückliste auf eigenen Blättern (ISO 7573), Kopf unten über dem Schriftfeld, max. 38 Zeilen je Blatt."""
    blaetter = []
    je = 38
    for i in range(0, len(zeilen), je):
        b = z.Blatt(kopf(titel, "Stückliste", nummer, "–", f"{start_blatt + i // je}/{gesamt}", "Stückliste"))
        b.tabelle(230, 297 - 10 - 36, SPALTEN_SL, sl_zeilen(zeilen[i:i + je]), 5.6)
        blaetter.append(b)
    return blaetter


def stueckliste_auf_blatt(b: z.Blatt, zeilen, x0: float = 230.0, breite_benennung: float = 112.0) -> float:
    spalten = [("Pos.", 9, "m"), ("Menge", 11, "r"), ("Einh.", 9, "m"), ("Benennung", breite_benennung, "l"),
               ("Lieferant", 180 - 29 - breite_benennung, "l")]
    daten = [[str(zl["pos"]), _zahl(zl["menge"]), zl["einheit"], zl["benennung"], zl["lieferant"]] for zl in zeilen]
    return b.tabelle(x0, 297 - 10 - 36, spalten, daten, 4.8, schrift=2.5)


def _kurz(name: str) -> str:
    """Kürzere Benennung für die Stückliste auf dem Blatt."""
    for alt, neu in (("Aluprofil 40x40 leicht I-Typ Nut 8, Zuschnitt", "Profil 40x40L Nut 8"),
                     (k.KANTHOLZ, "Kantholz Fichte 60x60"),
                     ("Tragrolle Stahl verzinkt Ø50x1,5", "Tragrolle Ø50"),
                     ("LED-Leiste: Alu-Profil 16x12 mit Diffusor und LED-Streifen", "LED-Leiste mit Diffusor")):
        name = name.replace(alt, neu)
    return name


def kurz_liste(zeilen: list[dict]) -> list[dict]:
    for zl in zeilen:
        zl["benennung"] = _kurz(zl["benennung"])
        zl["lieferant"] = _kurz(zl["lieferant"])
    return zeilen


# ---------------------------------------------------------------- Blätter


def blaetter_station() -> list[z.Blatt]:
    g = m.station_welt()
    zeilen, pos = liste_und_pos(g)
    kurz_liste(zeilen)
    form = g.compound()
    b = z.Blatt(kopf("Scanstation", "Zusammenbau, Gebrauchslage 20° gekippt", "FS-200", "1:10"))
    av = ansicht(form, VORNE, 10)
    al = ansicht(form, LINKS, 10)
    ao = ansicht(form, OBEN, 10)
    setze(av, 45, 22)
    daneben(al, av, 215)
    darunter(ao, av, av.rand()[3] + 18)
    for a, n in ((av, "Ansicht A"), (al, "Ansicht B (von links)"), (ao, "Draufsicht C")):
        b.ansicht(a, n)
    x0, y0, x1, y1 = av.rand()
    b.mass((x0, y1), (x1, y1), y1 + 7, f"{round((x1 - x0) * 10)}")
    b.mass((x1, y0), (x1, y1), x1 + 8, f"{round((y1 - y0) * 10)}", "v")
    bz = av.p((0, 0, S.z0_welt))
    boden = av.p((0, 0, 0))
    b.mass(bz, (bz[0], boden[1]), x0 - 8, f"{S.z0_welt:.0f}", "v")
    b.linie([(x0 - 10, bz[1]), bz], 0.18)
    b.hinweis(bz, (bz[0] - 38, bz[1] - 30), "Bezugskante")
    b.linie([bz, (bz[0] + 55, bz[1])], 0.18, "strichpunkt")
    b.winkelmass(bz, (1, 0), (math.cos(math.radians(-20)), math.sin(math.radians(-20))), 40, "20°")
    xs0, ys0, xs1, ys1 = al.rand()
    b.mass((xs0, ys1), (xs1, ys1), ys1 + 7, f"{round((xs1 - xs0) * 10)}")
    j1, j2 = al.p((-S.joch_x, 0, 0)), al.p((S.joch_x, 0, 0))
    b.mass((j1[0], ys0), (j2[0], ys0), ys0 - 5, f"{2 * S.joch_x:.0f}")
    xo0, yo0, xo1, yo1 = ao.rand()
    b.mass((xo1, yo0), (xo1, yo1), xo1 + 8, f"{round((yo1 - yo0) * 10)}", "v")
    b.notiz(215, al.rand()[3] + 32, [
        "Stückliste Blatt 2, Positionsnummern Blatt 3.",
        f"Balken: B {BL.b_min:.0f}-{BL.b_max:.0f}, H {BL.h_min:.0f}-{BL.h_max:.0f}, L {BL.laenge_min:.0f}-"
        f"{BL.laenge_max:.0f}, bis {BL.masse_max:.0f} kg.",
        f"Bei {BL.masse_max:.0f} kg drückt die Schwerkraft den Balken mit {kraefte(BL.masse_max)['anschlag']:.0f} N",
        f"an den Anschlag und mit {kraefte(BL.masse_max)['unten']:.0f} N auf die Bodenrollen.",
        "Keine Andruckrollen. Verbinder (Winkel 40, Nutensteine,",
        "Schrauben) nicht dargestellt, Anzahl siehe Stückliste.",
        "Kaufrollen Ø50 (Torwegge, 160 kg): Boden EL 300 zwischen",
        "Klötzen 40, Seite EL 200 zwischen Armen, je 2 x M8 in die Achse.",
        "Stellfüße so einstellen, dass die Rollenoberkanten beider",
        "Joche in einer Ebene liegen (Richtlatte, ±0,5).",
        "Lichtabschluss (Stoff/Molton mit Klett) nicht dargestellt.",
    ], 2.6, "Hinweise")
    b3 = z.Blatt(kopf("Scanstation", "Positionsnummern", "FS-200", "1:7,5"))
    av3 = ansicht(form, VORNE, 7.5)
    al3 = ansicht(form, LINKS, 7.5)
    setze(av3, 50, 30)
    daneben(al3, av3, 255)
    b3.ansicht(av3, "Ansicht A")
    b3.ansicht(al3, "Ansicht B (von links)")
    alle = pos_punkte(g, pos)
    # Ansicht A: Profile und Rollen; Ansicht B: Leisten, Kaufteile, Druckteile
    in_b = {zl["pos"] for zl in zeilen if any(w in zl["name"] for w in ("LED", "Laser", "Messrad", "Geber", "Feder"))}
    b3.positionen(av3, {p: q for p, q in alle.items() if p not in in_b}, 16, grenze=(22.0, 270.0))
    b3.positionen(al3, {p: q for p, q in alle.items() if p in in_b}, 16, grenze=(22.0, 240.0))
    n_sl = math.ceil(len(zeilen) / 38)
    gesamt = 2 + n_sl
    b.kopf.blatt, b3.kopf.blatt = f"1/{gesamt}", f"{gesamt}/{gesamt}"
    return [b, *stuecklisten_blaetter(zeilen, "Scanstation", "FS-200", 2, gesamt), b3]


def blatt_baulage() -> z.Blatt:
    """Station ungekippt im Balkensystem mit Kameralage, Bildfeldern, Rollenlage und Balkenbereich."""
    g = m.station_b()
    form = g.compound()
    b = z.Blatt(kopf("Scanstation, Baulage", "Ansicht A im Balkensystem, Kameras und Felder", "FS-210", "1:5"))
    a = ansicht(form, VORNE, 5)
    setze(a, 60, 22)
    b.ansicht(a, "Ansicht A, ungekippt (Balkensystem)")
    for (bb_, hh) in ((BL.b_min, BL.h_min), (BL.b_max, BL.h_max)):
        pts = [a.p((0, 0, 0)), a.p((0, bb_, 0)), a.p((0, bb_, hh)), a.p((0, 0, hh)), a.p((0, 0, 0))]
        b.linie(pts, 0.25, "strichpunkt")
    kam = kameras(S, BL)
    for seite, lage in kam.items():
        feld = kamera_feld(lage["min"])["quer"]
        cy, cz = lage["y"], lage["z"]
        if seite in ("unten", "oben"):
            ziel_z = 0 if seite == "unten" else BL.h_max
            enden = [(0, cy - feld / 2, ziel_z), (0, cy + feld / 2, ziel_z)]
        else:
            ziel_y = 0 if seite == "anschlag" else BL.b_max
            enden = [(0, ziel_y, cz - feld / 2), (0, ziel_y, cz + feld / 2)]
        for e in enden:
            b.linie([a.p((0, cy, cz)), a.p(e)], 0.18, "punkt")
    ku, ko, ka, kf = kam["unten"], kam["oben"], kam["anschlag"], kam["frei"]
    pu, po = a.p((0, ku["y"], ku["z"])), a.p((0, ko["y"], ko["z"]))
    b.mass(pu, a.p((0, ku["y"], 0)), pu[0] + 16, f"{ku['min']:.0f}", "v")
    b.mass(po, a.p((0, ko["y"], BL.h_max)), po[0] + 16, f"{ko['min']:.0f}", "v")
    pa, pf = a.p((0, ka["y"], ka["z"])), a.p((0, kf["y"], kf["z"]))
    b.mass(pa, a.p((0, 0, ka["z"])), pa[1] - 6, f"{ka['min']:.0f}")
    b.mass(pf, a.p((0, BL.b_max, kf["z"])), pf[1] - 6, f"{kf['min']:.0f}")
    y0r, y1r = S.innen_y0 - 40, S.innen_y1 + 40
    z0r, z1r = S.innen_z0 - 40, S.innen_z1 + 40
    q = {n: a.p((0, yy, zz)) for n, yy, zz in (("lu", y0r, z0r), ("ru", y1r, z0r), ("lo", y0r, z1r),
                                                ("ro", y1r, z1r), ("0", 0, 0), ("b", BL.b_max, 0),
                                                ("bh", BL.b_max, BL.h_max), ("h", 0, BL.h_max))}
    b.mass(q["lo"], q["ro"], q["lo"][1] - 8, f"{y1r - y0r:.0f}")
    b.mass(q["ru"], q["ro"], a.p((0, kf["y"] + 60, 0))[0] + 6, f"{z1r - z0r:.0f}", "v")
    b.mass(q["h"], q["bh"], q["h"][1] - 4, f"{BL.b_max:.0f} max.")
    b.mass(q["b"], q["bh"], q["b"][0] + 5, f"{BL.h_max:.0f} max.", "v")
    b.mass(q["lu"], (q["0"][0], q["lu"][1]), q["lu"][1] + 6, f"{-y0r:.0f}")
    b.mass((q["lu"][0], q["0"][1]), q["lu"], q["lu"][0] - 6, f"{-z0r:.0f}", "v")
    b.hinweis(q["0"], (q["0"][0] - 30, q["0"][1] + 30), "Bezugskante (y = 0, z = 0)")
    zeilen = []
    for seite, lage in kam.items():
        f0, f1 = kamera_feld(lage["min"]), kamera_feld(lage["max"])
        zeilen.append([seite, f"{lage['y']:.0f} / {lage['z']:.0f}", f"{lage['min']:.0f}-{lage['max']:.0f}",
                       f"{f0['laengs']:.0f} x {f0['quer']:.0f}", f"{f1['px_mm']:.1f}-{f0['px_mm']:.1f}"])
    b.tabelle(275, 52, [("Kamera", 22, "l"), ("Lage y / z", 24, "m"), ("Abstand", 22, "m"),
                        ("Feld l x q", 26, "m"), ("px/mm", 22, "m")], zeilen, 6, kopf_unten=False)
    b.notiz(275, 64, [
        "Koordinaten im Balkensystem: y quer ab Anschlagfläche,",
        "z senkrecht ab Unterseite, Kameras bei x = 0 (Mitte).",
        "Camera Module 3, 66° x 41°, 4608 px längs zum Balken.",
        "Unterseite und Anschlagseite liegen fest auf den Rollen,",
        "Abstand einmal kalibriert. Oberseite und freie Seite:",
        "Abstand je Bild aus der Laserlinie (Laserebene x = +100).",
        "Station: Oberkante Rolle = Bezugsebene, ±0,3.",
        "Ein-/Auslauf: Rollen 2 mm tiefer/zurück (Bohrung tiefer).",
        f"Linienlaser: Fächer oben/frei {_laser()[1]:.0f}°, unten/Anschlag {_laser()[0]:.0f}°.",
        "LED-Leisten: Langloch im Halter, 20-30° zur Fläche.",
        "Strich-Punkt: kleinster und größter Balkenquerschnitt.",
        "Punktlinie: Bildfeld quer bei kleinstem Abstand.",
    ], 2.6, "Hinweise")
    return b


def blatt_untergestell() -> z.Blatt:
    g = m.Gruppe("Stütze")
    f = m.FUSS
    m.stuetze(g, S.joch_x, S.innen_z0 - m.P, (-70.0, 345.0), S.z0_welt, f, 1, "Untergestell")
    holm = m.Gruppe("Holm")
    m.profil(holm, S.joch_x - 20, S.joch_x + 20, S.innen_y0 - 40, S.innen_y1 + 40, S.innen_z0 - 40, S.innen_z0)
    holm_w = holm.bewegt(m.kipp_ort(S.z0_welt))
    zeilen, pos = liste_und_pos(g)
    kurz_liste(zeilen)
    form = g.compound()
    b = z.Blatt(kopf("Untergestell, Bock", "je Joch ein Bock aus Kantholz, Knotenblech außen", "FS-220", "1:7,5"))
    a = ansicht(form, ((1.0, 0, 0), (0, 0, 1.0)), 7.5)
    setze(a, 55, 45)
    b.ansicht(a, "Ansicht von außen (+x), Joch-Unterholm strichpunktiert", abstand=34)
    an = z.projektion(holm_w.compound(), (1.0, 0, 0), (0, 0, 1.0), 7.5, False)
    an.mitte_papier, an.mitte_modell = a.mitte_papier, a.mitte_modell
    for linie in an.sicht:
        b.linie([an.papier(*q) for q in linie], 0.25, "strichpunkt")
    x0, y0, x1, y1 = a.rand()
    b.mass((x0, y1), (x1, y1), y1 + 7, f"{f.y_bis - f.y_von:.0f}")
    for bt in g.teile:
        if bt.name == k.KANTHOLZ and bt.laenge < 1000:
            c = bt.form.bounding_box()
            p1, p2 = a.p((c.max.X, c.min.Y, c.min.Z)), a.p((c.max.X, c.min.Y, c.max.Z))
            p3 = a.p((c.max.X, c.max.Y, c.min.Z))
            links = c.center().Y > 100  # Bein rechts im Bild: Maß rechts davon
            b.mass(p1, p2, (min(p1[0], p3[0]) - 8) if links else (max(p1[0], p3[0]) + 8), f"{bt.laenge}", "v")
    fuss_ob = f.stellfuss + 40
    for i, yb in enumerate((-70.0, 345.0)):
        yw = m.welt(yb, S.innen_z0 - 40)[0]
        b.mass(a.p((0, f.y_von, fuss_ob)), a.p((0, yw, fuss_ob)), y1 + 14 + 7 * i, f"{yw - f.y_von:.0f}")
    b.positionen(a, pos_punkte(g, pos), 14, seiten="l", grenze=(30.0, 190.0))
    stueckliste_auf_blatt(b, zeilen)
    b.notiz(230, 30, [
        "Beine oben 20° ablängen (Gehrungssäge). Die Schnittfläche",
        "liegt voll an der Unterseite des Joch-Unterholms an.",
        "Kantholz Fichte 60x60 aus Stangen 2000 selbst ablängen.",
        "Knotenblech Multiplex 18, Umriss nach Ansicht übertragen,",
        "am Holm M8x30 mit Nutenstein, am Bein Holzschrauben 6x100.",
        "Fußtraverse mit je 2 Holzschrauben an beiden Beinen.",
        "Stellfüße M8 in Einschlagmuttern unter der Fußtraverse.",
        "Beide Stützen gleich, die vordere gespiegelt (Blech innen",
        "nicht möglich wegen der Längsholme, darum nur außen).",
    ], 2.6, "Hinweise")
    return b


def _laser() -> tuple[float, float]:
    """Nötiger Fächer der Linienlaser (unten/Anschlag, oben/frei) über den Balkenbereich, Grad."""
    unten, oben = m.laser_lage(S)
    return laser_faecher(unten, laser_ecken(BL, "unten_anschlag")), laser_faecher(oben, laser_ecken(BL, "oben_frei"))


def blaetter_rollenbahn() -> list[z.Blatt]:
    laenge = round(BA.segment)
    g = m.rollenbahn_welt(0.0, 1, BA, S)
    zeilen, pos = liste_und_pos(g)
    kurz_liste(zeilen)
    form = g.compound()
    nr = "FS-500"
    titel = f"Rollenbahn-Segment {laenge}"
    ms = 10
    b = z.Blatt(kopf(titel, f"Balken bis {BL.laenge_max / 1000:.1f} m, je ein Segment Ein- und Auslauf", nr,
                     f"1:{_zahl(ms)}", "1/2"))
    av = ansicht(form, LANG_VORNE, ms)
    ao = ansicht(form, LANG_OBEN, ms)
    setze(av, 45, 25)
    darunter(ao, av, av.rand()[3] + 30)
    b.ansicht(av, "Ansicht von der Anschlagseite", abstand=10)
    x0, y0, x1, y1 = av.rand()
    s0, s1 = av.p((0, 0, S.z0_welt)), av.p((BA.segment, 0, S.z0_welt))
    b.mass((s0[0], y0), (s1[0], y0), y0 - 6, f"{BA.segment:.0f}")
    b.mass((x1, y0), (x1, y1), x1 + 8, f"{round((y1 - y0) * ms)}", "v")
    xo0, yo0, xo1, yo1 = ao.rand()
    for i, xs in enumerate(BA.stuetzen):
        b.mass(ao.p((0, 0, 0)), ao.p((xs, 0, 0)), yo1 + 7 + 7 * i, f"{xs:.0f}")
    xr = BA.rollen_x()
    p0, p1 = ao.p((0, 140, 0)), ao.p((xr[0], 140, 0))
    b.mass(p0, p1, yo0 - 5, f"{xr[0]:.0f}")
    if len(xr) > 1:
        b.mass(p1, ao.p((xr[1], 140, 0)), yo0 - 5, f"{xr[1] - xr[0]:.0f}")
    b.mass((xo1, yo0), (xo1, yo1), xo1 + 8, f"{round((yo1 - yo0) * ms)}", "v")
    b.ansicht(ao, "Draufsicht", abstand=7 + 7 * len(BA.stuetzen) + 6)
    b.notiz(262, 140, [
        f"{BA.rollen} Bodenrollen EL 300 zwischen zwei Schienen Kantholz 60x60",
        "(Innenflächen 300 auseinander), "
        f"{len(BA.stuetzen)} Böcke mit je einer Seitenrolle EL 200",
        "zwischen Anschlagschiene und Arm.",
        f"Stirnseite x = 0 zur Station, {X_SEGMENT:.0f} von der Stationsmitte.",
        "Einlauf = gleiches Segment gespiegelt.",
        "Bohrungen Ø8,5 quer durch beide Schienen, Achse 17 unter der",
        "Oberkante: Rollen 2 mm unter der Station.",
        "Seitenrolle: M8x70 von unten durch die Anschlagschiene und von",
        "oben durch den Arm in die Achse.",
        "Böcke wie FS-220 aus Kantholz, Knotenbleche beidseitig,",
        f"Fußtraverse {BA.fuss[1] - BA.fuss[0]:.0f} mit 2 Stellschrauben M8 in Einschlagmuttern,",
        "ohne Verankerung kippsicher (FS-010).",
        "Ausrichten: Rollen 2 mm unter der Station, Seitenrollen 2 mm",
        "hinter dem Anschlag (Richtschnur).",
    ], 2.6, "Hinweise")
    b2 = z.Blatt(kopf(titel, "Ansicht in Laufrichtung, Stückliste", nr, "1:5", "2/2"))
    aa = ansicht(form, VORNE, 5)
    setze(aa, 60, 25)
    b2.ansicht(aa, "Ansicht A (vom Auslauf)")
    b2.positionen(aa, pos_punkte(g, pos), 14, seiten="l", grenze=(30.0, 200.0))
    stueckliste_auf_blatt(b2, zeilen)
    return [b, b2]


def blatt_anlage() -> z.Blatt:
    g = m.anlage(S, BL)
    form = g.compound()
    b = z.Blatt(kopf("Gesamtanordnung", f"autark mit Ein- und Auslauf, Balken bis {BL.laenge_max / 1000:.1f} m "
                     "(Startlage)", "FS-100", "1:25"))
    av = ansicht(form, LANG_VORNE, 25)
    ao = ansicht(form, LANG_OBEN, 25)
    w = av.groesse()[0]
    setze(av, 20 + (390 - w) / 2, 35)
    darunter(ao, av, av.rand()[3] + 25)
    b.ansicht(av, "Ansicht von der Anschlagseite")
    b.ansicht(ao, "Draufsicht")
    x0, y0, x1, y1 = av.rand()
    b.mass((x0, y0), (x1, y0), y0 - 8, f"{round((x1 - x0) * 25)}")
    p0, pz = av.p((0, 0, 0)), av.p((0, 0, S.z0_welt))
    b.mass((x0, p0[1]), (x0, pz[1]), x0 - 8, f"{S.z0_welt:.0f}", "v")
    b.linie([(x0 - 10, pz[1]), pz], 0.18)
    xo0, yo0, xo1, yo1 = ao.rand()
    mitte = ao.p((0, 0, 0))
    b.mittellinie(ao, (0, -600, 0), (0, 800, 0))
    e0, e1 = ao.p((X_SEGMENT, 0, 0)), ao.p((X_SEGMENT + BA.segment, 0, 0))
    b.mass(mitte, e0, yo1 + 7, f"{X_SEGMENT:.0f}")
    b.mass(e0, e1, yo1 + 7, f"{BA.segment:.0f}")
    luecke = rollen_luecke(S, BA)
    schwer = S.joch_x - m.START_SPITZE + BL.laenge_max / 2
    b.notiz(25, 230, [
        "x = 0: Stationsmitte (Kameraebene). Durchlauf von links nach rechts. Ohne Rollenböcke, Adapter und Keil.",
        f"Startlage: Spitze {m.START_SPITZE:.0f} hinter dem Einlaufjoch, Schwerpunkt {schwer:.0f} vor der Kameraebene,"
        f" letzte Einlaufrolle bei {X_SEGMENT + BA.rollen_x()[-1]:.0f}. Endlage im Auslauf gespiegelt.",
        f"Größte Rollenlücke {luecke:.0f} (zwischen den Jochen): Balken ab {2 * luecke:.0f} mm liegen immer auf"
        " zwei Rollen, der Schwerpunkt dazwischen.",
        "Die Station richtet: Ein- und Auslauf 2 mm tiefer, Anschlag 2 mm zurück.",
        f"Platzbedarf: Länge {2 * (X_SEGMENT + BA.segment):.0f}, Breite mit Bedienseite etwa 1,8 m.",
    ], 2.6, "Hinweise")
    return b


def blatt_auslegung() -> z.Blatt:
    """Rechnungen zu Lasten, Rollen, Bahn, Kippsicherheit, Kameras und Laser (auslegung.py), ohne Zeichnung."""
    b = z.Blatt(kopf("Auslegung", "Lasten, Rollen, Bahn, Kippen, Kameras, Laser", "FS-010", "–", "1/1",
                     "Berechnung", "–"))
    f = kraefte(BL.masse_max)
    rl = rollenlast(BL.masse_max)
    kipp = kipp_bahn(S, BL, BA)
    lu, lo = _laser()
    links = [
        f"Balken Fichte bis {BL.laenge_max:.0f} x {BL.b_max:.0f} x {BL.h_max:.0f} mm = "
        f"{BL.laenge_max * BL.b_max * BL.h_max / 1e9:.3f} m³; bei 450-500 kg/m³ 49-54 kg,",
        f"feuchtes Altholz 600 kg/m³ 65 kg. Auslegungslast {BL.masse_max:.0f} kg (Henris Vorschlag).",
        f"Gewicht {f['gewicht']:.0f} N, bei 20° Neigung {f['unten']:.0f} N auf die Bodenrollen,"
        f" {f['anschlag']:.0f} N an den Anschlag.",
        "",
        "Rollen: Stahl-Tragrolle Ø50 (Torwegge), 160 kg = 1570 N je Rolle laut Shop.",
        f"Ungünstigster Fall: ganzer Balken auf einer Bodenrolle ({rl['boden_n']:.0f} N): Sicherheit"
        f" {rl['sicherheit_boden']:.1f}.",
        f"Ganze Anschlagkraft an einer Seitenrolle ({rl['seite_n']:.0f} N): Sicherheit {rl['sicherheit_seite']:.1f}.",
        "",
        f"Bahn: je Seite {BA.segment:.0f} mm, {BA.rollen} Bodenrollen (Teilung "
        f"{(BA.rollen_x()[1] - BA.rollen_x()[0]) if BA.rollen > 1 else 0:.0f}), Böcke bei "
        + ", ".join(f"{x:.0f}" for x in BA.stuetzen) + ".",
        f"Größte Rollenlücke {rollen_luecke(S, BA):.0f} mm (Joche): kürzester Balken {BL.laenge_min:.0f} mm"
        " (Annahme, nicht vorgegeben).",
        f"Durchbiegung Holzschiene zwischen den Böcken: {schienen_durchbiegung(BL.masse_max, BA):.1f} mm"
        " (70 % auf einer Schiene, E 11000).",
        "Eine eigene Bahn muss den Balken nicht auf ganzer Länge tragen: es reicht eine Rolle hinter dem",
        "Schwerpunkt (200 Abstand). Je Seite 2,0 m statt 2,5 m, das ist eine Kantholzstange.",
        "",
        f"Kippen eines Bahnbocks (ohne Verankerung, Fußtraverse Y {BA.fuss[0]:.0f} bis {BA.fuss[1]:.0f}):",
        f"Auflegen von der freien Seite auf die Schienenkante, Stoß 25 % nach außen: {kipp['auflegen']:.0f} mm",
        f"Anschieben gegen den Anschlag oben am Arm, Stoß 25 %: {kipp['anschieben']:.0f} mm",
        "(Abstand der Resultierenden zur Kippkante; ganzer Balken auf einem Bock, Eigengewicht 100 N geschätzt.)",
    ]
    b.notiz(25, 22, links, 2.8, "Lasten, Rollen, Bahn, Kippsicherheit")
    zeilen = []
    for seite, lage in kameras(S, BL).items():
        f0, f1 = kamera_feld(lage["min"]), kamera_feld(lage["max"])
        zeilen.append([seite, f"{lage['min']:.0f}-{lage['max']:.0f}", f"{f0['laengs']:.0f} x {f0['quer']:.0f}",
                       f"{f1['px_mm']:.1f}-{f0['px_mm']:.1f}"])
    y = b.tabelle(240, 22 + 6 * 5 + 8, [("Kamera", 22, "l"), ("Abstand", 24, "m"), ("Feld l x q", 28, "m"),
                                         ("px/mm", 22, "m")], zeilen, 6, kopf_unten=False)
    b.notiz(240, 22 + 6 * 5 + 18, [
        f"Querschnitt bis {BL.b_max:.0f} x {BL.h_max:.0f}: Abstände unten/oben 340 statt 370",
        "(Feld quer 254 deckt 240), seitlich 260 statt 200/220 (Feld quer 194",
        "deckt 180; mit 220 wären es nur 164). Kameraarme oben/unten kürzer,",
        "seitlich länger. Station innen höher: Oberholm 225 über der Unterseite.",
        "",
        f"Linienlaser: oben/frei braucht {lo:.0f}°, unten/Anschlag {lu:.0f}° Fächer",
        "(über alle Balken des Bereichs). Gerät mit mindestens 70° wählen.",
        "",
        "Annahmen: kürzester Balken, Stoß 25 %, Eigengewicht Bock, E Holz,",
        "Einschraubtiefe der Rollenachse (M8, vor dem Kauf messen).",
    ], 2.8, "Kameras und Laser")
    del y
    return b


def blatt_kosten(kauf: list[Teil], gruppen: dict[str, float]) -> list[z.Blatt]:
    """Bestellliste der Variante als Tabelle (FS-910), Summen je Baugruppe."""
    spalten = [("Lieferant", 26, "l"), ("Benennung", 150, "l"), ("Menge", 16, "r"), ("Einh.", 12, "m"),
               ("EUR/Einh.", 20, "r"), ("Summe", 20, "r"), ("Status", 20, "m")]
    zeilen = [[t.lieferant, _kurz(t.name), _zahl(t.menge), t.einheit, f"{t.preis:.2f}".replace(".", ","),
               f"{t.summe:.2f}".replace(".", ","), t.status]
              for t in sorted(kauf, key=lambda t: (t.lieferant or "zz", t.name))]
    je = 36
    teile = [zeilen[i:i + je] for i in range(0, len(zeilen), je)] or [[]]
    blaetter = []
    for i, stueck in enumerate(teile):
        b = z.Blatt(kopf("Kostenliste", "Bestellliste Mechanik, Preise brutto", "FS-910", "–",
                         f"{i + 1}/{len(teile)}", "Stückliste"))
        b.tabelle(25, 20 + 5.2 * (len(stueck) + 1), spalten, stueck, 5.2, kopf_unten=False, schrift=2.6)
        blaetter.append(b)
    gz = [[n, f"{v:.2f}".replace(".", ",")] for n, v in gruppen.items()]
    gz.append(["Summe Mechanik", f"{summe(kauf):.2f}".replace(".", ",")])
    letzte = blaetter[-1]
    y0 = 20 + 5.2 * (len(teile[-1]) + 1) + 10
    letzte.tabelle(25, y0 + 5.2 * (len(gz) + 1), [("Baugruppe", 110, "l"), ("EUR brutto", 30, "r")], gz, 5.2,
                   kopf_unten=False, schrift=2.6)
    letzte.notiz(200, y0 + 4, [
        "Preise brutto mit 19 % MwSt., Stand 01.12.2026, nicht im Warenkorb geprüft.",
        "belegt = Shoppreis mit Quelle (Bestellliste CSV: URL), schaetzung = geschätzt.",
        "Tragrollen im Staffelpreis nach Gesamtmenge. Kantholz: Abholung im Markt.",
        "Elektronik nicht enthalten: Stufe 0 (Licht, eine Kamera) etwa 260 EUR.",
    ], 2.6, "Hinweise")
    return blaetter


def blatt_zuschnitt(teile: list[Teil]) -> z.Blatt:
    b = z.Blatt(kopf("Zuschnittliste", "Aluprofil und Kantholz", "FS-900", "–", "1/1", "Zuschnittliste",
                     "EN AW-6060, Fichte"))
    alle: dict[tuple[str, int], int] = {}
    for t in teile:
        if not t.laengen:
            continue
        kurz = "Profil 40x40L" if t.name.startswith("Aluprofil") else "Kantholz 60x60"
        for laenge in t.laengen:
            alle[(kurz, round(laenge))] = alle.get((kurz, round(laenge)), 0) + 1
    zeilen = [[kurz, str(laenge), str(n)] for (kurz, laenge), n in sorted(alle.items(), key=lambda kv: (kv[0][0],
                                                                                                       -kv[0][1]))]
    for kurz in ("Profil 40x40L", "Kantholz 60x60"):
        gesamt = sum(laenge * n for (kk, laenge), n in alle.items() if kk == kurz)
        zeilen.append([f"{kurz} gesamt in m", "", f"{gesamt / 1000:.2f}".replace(".", ",")])
    b.tabelle(25, 20 + 5.2 * (len(zeilen) + 1), [("Teil", 40, "l"), ("Länge", 16, "r"), ("Anzahl", 20, "r")],
              zeilen, 5.2, kopf_unten=False, schrift=2.8)
    b.notiz(130, 25, [
        "Profile bei Motedis im Zuschnitt bestellen (Länge ±0,5). Klötze 40 und Arme: Zuschnitt 40 bzw. 95.",
        "Kantholz 60x60 als Stangen 2000 (Hornbach) selbst ablängen; Schienen sind ganze Stangen.",
        "Beine der Böcke mit der Länge der langen Kante zuschneiden, oben 20° ablängen (FS-220).",
    ], 2.8, "Hinweise")
    return b


# ---------------------------------------------------------------- Varianten und Listen


VARIANTE = "C"
TEXT = "autark: eigene Bahn aus Kantholz, Kaufrollen, Balken bis 2,5 m (Henri 01.12.2026)"


def variante() -> tuple[list[Teil], list[Teil], str, dict[str, float]]:
    """Teile (Kaufliste), Bestandsteile, Beschreibung, Summe je Baugruppe (brutto, vor dem Zusammenfassen)."""
    baugruppen: dict[str, list[Teil]] = {
        "Station (Rahmen, Kameraarme, Rollen)": list(m.station_b().liste),
        "Untergestell (Kantholz)": list(m.untergestell().liste),
        f"Ein-/Auslauf: 2 Segmente {BA.segment:.0f}": list(m.ein_aus().liste),
    }
    alle = [t for liste in baugruppen.values() for t in liste]
    holz = [x for t in alle if t.name == k.KANTHOLZ for x in t.laengen]
    baugruppen["Kantholz (Stangen 2000)"] = [k.stangen_kantholz(len(stangen_bedarf(holz, 2000.0)))]
    baugruppen["Druckteile (Filament)"] = [k.druckteile()]
    baugruppen["Lichtabschluss"] = k.lichtabschluss("molton")
    baugruppen = {n: k.tragrollen_staffeln(liste, alle) for n, liste in baugruppen.items()}
    teile = [t for liste in baugruppen.values() for t in liste]
    kauf = [t for t in zusammenfassen(teile) if t.status != "vorhanden" and t.preis > 0]
    netto_mot = sum(t.summe for t in kauf if t.lieferant == k.MOTEDIS) / 1.19
    laengen = [x for t in kauf if t.lieferant == k.MOTEDIS for x in t.laengen]
    versand = [Teil("Versand Motedis (Staffel, Verpackung, Überlänge)", 1, "Stk",
                    brutto(versand_motedis(netto_mot, laengen)), k.MOTEDIS, "",
                    k.U_MOT + "liefer-und-versandkosten:_:1.html", "belegt", "Versand")]
    gewicht = sum(t.menge * k.ROLLE_GEWICHT_KG[el] for t in kauf for el in k.ROLLE_GEWICHT_KG
                  if t.name == k.rollen_name(el))
    versand.append(k.versand_torwegge(gewicht))
    kauf += versand
    bestand = [t for t in zusammenfassen(teile) if t.status == "vorhanden" or t.preis == 0]
    sums = {n: summe(liste) for n, liste in baugruppen.items()}
    sums["Versand (Motedis, Torwegge)"] = summe(versand)
    return kauf, bestand, TEXT, sums


def listen_schreiben(ziel: Path) -> dict[str, dict]:
    ziel.mkdir(parents=True, exist_ok=True)
    kauf, bestand, text, gruppen = variante()
    belegt = round(sum(t.summe for t in kauf if t.status == "belegt"), 2)
    uebersicht = {VARIANTE: {"text": text, "summe": summe(kauf), "mechanik": summe(kauf), "belegt": belegt,
                             "gruppen": gruppen, "kauf": kauf, "bestand": bestand}}
    with (ziel / f"bestellliste-{VARIANTE}.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Lieferant", "Benennung", "Art.-Nr.", "Menge", "Einheit", "Preis brutto", "Summe", "Status",
                    "Gruppe", "URL", "Bemerkung"])
        for t in sorted(kauf, key=lambda t: (t.lieferant or "zz", t.gruppe, t.name)):
            w.writerow([t.lieferant, t.name, t.artnr, _zahl(t.menge), t.einheit, f"{t.preis:.2f}".replace(".", ","),
                        f"{t.summe:.2f}".replace(".", ","), t.status, t.gruppe, t.url, t.bemerkung])
        w.writerow([])
        w.writerow(["Summe", "", "", "", "", "", f"{summe(kauf):.2f}".replace(".", ",")])
        for t in bestand:
            w.writerow(["vorhanden", t.name, "", _zahl(t.menge), t.einheit, "", "", t.status, t.gruppe])
    zeilen = [f"| Baugruppe (EUR brutto) | {VARIANTE} |", "|---|---:|"]
    zeilen += [f"| {n} | {_eur(v)} |" for n, v in gruppen.items()]
    zeilen.append(f"| **Summe Mechanik** | **{_eur(summe(kauf))}** |")
    zeilen.append(f"| davon mit Shoppreis belegt | {_eur(belegt)} |")
    (ziel / "uebersicht.md").write_text("\n".join(zeilen) + "\n", encoding="utf-8")
    return uebersicht


def _eur(x: float | None) -> str:
    return "" if x is None else f"{x:,.0f}".replace(",", ".")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--nur", help="nur ein Blatt erzeugen (Nummer, z. B. FS-210), schnell zum Prüfen")
    ap.add_argument("--ohne-step", action="store_true")
    ap.add_argument("--ohne-ansichten", action="store_true", help="ohne PNG-Ansichten und Handy-Modell")
    ap.add_argument("--werte", type=Path, help='JSON {"index", "werte"} statt der aktuellen Version')
    ap.add_argument("--aus", type=Path, default=AUS, help="Zielordner (Standard docs/konstruktion)")
    ap.add_argument("--pruefen", action="store_true", help="erst Grenzen, Sicht, Kollisionen und Durchlauf")
    args = ap.parse_args()
    aus = args.aus
    aus.mkdir(parents=True, exist_ok=True)
    if args.werte:
        version = json.loads(args.werte.read_text(encoding="utf-8"))
    else:
        version = ae.aktuell(ae.lesen(AENDERUNGEN))
    werte = version.get("werte") or {}
    probleme = ae.pruefen(werte) if werte else []
    if probleme:  # Grenzen und Sicht zuerst, die brauchen kein Modell
        (aus / "pruefung.json").write_text(json.dumps({"ok": False, "probleme": probleme}, ensure_ascii=False))
        print("Prüfung:", *probleme, sep="\n- ")
        return 3
    stand_neu = ae.anwenden(werte)
    global S, BL, BA, INDEX
    S, BL, BA, INDEX = stand_neu.station, stand_neu.balken, stand_neu.bahn, version.get("index") or ae.CODE_INDEX
    m.setzen(stand_neu.station, stand_neu.balken, stand_neu.bahn)
    print(f"Index {INDEX}, {len(werte)} abweichende Werte", flush=True)
    if args.pruefen:
        from . import pruefung
        probleme = pruefung.alles(stand_neu)
        (aus / "pruefung.json").write_text(json.dumps({"ok": not probleme, "probleme": probleme},
                                                      ensure_ascii=False))
        if probleme:
            print("Prüfung:", *probleme, sep="\n- ")
            return 3
        print("Prüfung bestanden", flush=True)
    kauf, bestand, _, gruppen = variante()
    erzeuger = {
        "FS-010": lambda: [blatt_auslegung()],
        "FS-100": lambda: [blatt_anlage()],
        "FS-200": blaetter_station,
        "FS-210": lambda: [blatt_baulage()],
        "FS-220": lambda: [blatt_untergestell()],
        "FS-500": blaetter_rollenbahn,
        "FS-900": lambda: [blatt_zuschnitt(kauf + bestand)],
        "FS-910": lambda: blatt_kosten(kauf, gruppen),
    }
    if args.nur:
        z.pdf(erzeuger[args.nur](), aus / f"probe-{args.nur}.pdf")
        print(aus / f"probe-{args.nur}.pdf")
        return 0
    blaetter = []
    for nr, f in erzeuger.items():
        print("Blatt", nr, flush=True)
        blaetter += f()
    z.pdf(blaetter, aus / "zeichnungssatz-scanner.pdf")
    uebersicht = listen_schreiben(aus / "listen")
    (aus / "listen" / "summen.json").write_text(json.dumps(
        {"index": INDEX, "varianten": {v: {"text": u["text"], "summe": u["summe"], "mechanik": u["mechanik"]}
                                       for v, u in uebersicht.items()}}, ensure_ascii=False, indent=1))
    for v, u in uebersicht.items():
        print(f"{v}: {u['text']}: Mechanik {u['summe']:.2f} EUR, belegt {u['belegt']:.2f}")
    if not args.ohne_ansichten:  # Bilder und Handy-Modell (Jan 02.12.2026), Rüdiger schickt sie mit
        from . import ansicht3d
        print("Ansichten", flush=True)
        for datei in ansicht3d.erzeugen(aus, INDEX):
            print(datei)
    if not args.ohne_step:
        (aus / "step").mkdir(exist_ok=True)
        export_step(m.station_welt().compound(), str(aus / "step" / "scanstation.step"))
        export_step(m.rollenbahn_welt(0, 1).compound(), str(aus / "step" / f"rollenbahn-segment-{BA.segment:.0f}.step"))
        export_step(m.anlage().compound(), str(aus / "step" / "anlage.step"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
