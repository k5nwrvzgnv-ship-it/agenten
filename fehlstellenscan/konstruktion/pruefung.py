"""Prüfungen am 3D-Modell vor dem Neuerzeugen (build123d): Kollisionen und Durchlauf des größten Balkens.

Kollision: Teile, deren Bounding-Boxen sich überlappen (aenderungen.paare, ohne die gewollten Paare Laser/Halter
und Messrad/Arm), werden geschnitten; ein Schnittvolumen über GRENZE_MM3 ist eine Kollision. Die Station wird
einmal für sich geprüft, Ein- und Auslauf gegen sich und gegen die Station.
Durchlauf: Ein Quader b_max x h_max (Balkensystem, gekippt) über die ganze Anlage darf kein Teil schneiden.
"""

from __future__ import annotations

from build123d import Shape

from . import aenderungen as ae
from . import modell as m

GRENZE_MM3 = 1.0
NICHT_GEPRUEFT = ("balken",)


def _box(form: Shape):
    bb = form.bounding_box()
    return ((bb.min.X, bb.min.Y, bb.min.Z), (bb.max.X, bb.max.Y, bb.max.Z))


def _schnitt(a: Shape, b: Shape) -> float:
    s = a.intersect(b)
    if s is None:
        return 0.0
    if isinstance(s, (list, tuple)):  # ShapeList bei mehreren Schnittkörpern
        return float(sum(getattr(x, "volume", 0.0) for x in s))
    return float(s.volume)


def kollisionen(teile: list[m.Bauteil], neu_ab: int = 0) -> list[str]:
    """Kollisionen unter den Teilen; neu_ab > 0: nur Paare mit mindestens einem Teil ab diesem Index."""
    teile = [t for t in teile if t.art not in NICHT_GEPRUEFT]
    boxen = [_box(t.form) for t in teile]
    namen = [t.name for t in teile]
    nur = set(range(neu_ab, len(teile))) if neu_ab else None
    funde = []
    for i, j in ae.paare(boxen, namen, nur):
        v = _schnitt(teile[i].form, teile[j].form)
        if v > GRENZE_MM3:
            funde.append((ae.kurzname(namen[i]), ae.kurzname(namen[j]), v))
    return ae.funde_text(funde, "schneidet")


def durchlauf(teile: list[m.Bauteil], b: float, h: float, z0: float) -> list[str]:
    """Der Balken b x h, so lang wie die Anlage, gegen alle Teile (0,05 mm Luft an Anschlag und Rollen)."""
    teile = [t for t in teile if t.art not in NICHT_GEPRUEFT]
    balken = m.balken_b(b - 0.1, h - 0.1, 12000.0, -6000.0).moved(m.kipp_ort(z0) * m.Pos(0, 0.05, 0.05))
    bb = _box(balken)
    funde = []
    for t in teile:
        if ae.ueberlappen(bb, _box(t.form)):
            v = _schnitt(balken, t.form)
            if v > GRENZE_MM3:
                funde.append((f"Balken {b:.0f} x {h:.0f}", ae.kurzname(t.name), v))
    return ae.funde_text(funde, "stößt an")


def alles(stand: ae.Stand) -> list[str]:
    """Alle Prüfungen am Modell für den Stand (vorher m.setzen). Gibt Probleme zurück, leer = in Ordnung."""
    s, bl = stand.station, stand.balken
    station = m.station_welt(s, bl).teile
    funde = [f"Station: {f}" for f in kollisionen(station)]
    funde += [f"Station: {f}" for f in durchlauf(station, bl.b_max, bl.h_max, s.z0_welt)]
    bahn = m.ein_aus(s, stand.bahn).teile
    funde += [f"Ein-/Auslauf: {f}" for f in kollisionen(station + bahn, neu_ab=len(station))]
    funde += [f"Ein-/Auslauf: {f}" for f in durchlauf(bahn, bl.b_max, bl.h_max, s.z0_welt)]
    return list(dict.fromkeys(funde))
