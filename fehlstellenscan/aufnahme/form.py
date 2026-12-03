"""Echte Form eines Balkens statt des Quaders L x B x H (Jan 03.12.2026: „abweichende Maße beim Aufnehmen
berücksichtigen, auch für die 3D-Ansicht“). Zwei Abweichungen: Der Querschnitt ändert sich längs, die Enden sind
schräg (jede der vier Kanten hat ihre eigene Länge). Quellen beides: von Hand gemessen (balken.json "form") und aus
den Fotos (koerper.json: Breite der Fläche je Foto, Neigung der Endkante im ersten und letzten Foto einer Seite).

Handmaße geben die Größe, Fotos die Form dazwischen: Der Maßstab der Fotos hängt an der eingetragenen Höhe (Abstand
zur Linse) und liegt darum ein paar Prozent daneben (B002 Seite 3: +3,7 %). Ohne Handmaß bekommt der Fotoverlauf
die eingetragene Größe im Mittel.

Lage wie in der 3D-Ansicht (koerper.js): x längs ab dem linken Ende der Seitenbilder, w1 = Maß der Seiten 1 und 3
(die breiten, senkrecht), w2 = Maß der Seiten 2 und 4. Der Querschnitt bleibt um die Mitte des Nennquerschnitts.
Kanten heißen nach den Seiten, zwischen denen sie liegen: "12", "23", "34", "41". Seite i hat oben (Bildoberkante
ihres Seitenbilds) die Kante zur Seite i+1, unten die zur Seite i-1.
Nur Bordmittel: läuft auch in der Oberfläche auf dem Mac (kette.koerper), ohne numpy."""

from __future__ import annotations

KANTEN = ("12", "23", "34", "41")
OBEN = {"1": "12", "2": "23", "3": "34", "4": "41"}       # Kante an der Bildoberkante des Seitenbilds
UNTEN = {"1": "41", "2": "12", "3": "23", "4": "34"}
STELLEN = 9                                                # Querschnitte längs, gleichmäßig von Ende zu Ende
HAND_STELLEN = {"anfang": 0.0, "mitte": 0.5, "ende": 1.0}  # Anteil der Länge ab dem Anfang der Aufnahme
GLEICH_MM = 0.5                                            # kleinere Abweichungen zählen nicht (Quader)
AUSREISSER = 0.15                                          # Fotobreite weiter weg vom Median zählt nicht


def lang_kurz(breite: float, hoehe: float) -> tuple[str, str]:
    """Welches eingetragene Maß gehört zu w1 (Seiten 1/3, das größere) und welches zu w2 (wie logik.seite_info)."""
    return ("hoehe_mm", "breite_mm") if hoehe >= breite else ("breite_mm", "hoehe_mm")


def zahl(x) -> float | None:
    return float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) and x > 0 else None


def interpolieren(punkte: list[tuple[float, float]], x: float) -> float:
    """Stückweise linear durch (x, wert), außerhalb der Wert des nächsten Punkts. punkte nach x sortiert, nicht leer."""
    if x <= punkte[0][0]:
        return punkte[0][1]
    for (x0, y0), (x1, y1) in zip(punkte, punkte[1:], strict=False):
        if x <= x1:
            return y0 if x1 == x0 else y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return punkte[-1][1]


def median(werte: list[float]) -> float:
    w = sorted(werte)
    n = len(w)
    return w[n // 2] if n % 2 else (w[n // 2 - 1] + w[n // 2]) / 2


def glatt(punkte: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Ohne Ausreißer (mehr als AUSREISSER vom Median aller, z. B. ein Endfoto mit Rest der Stirnseite: B004 Seite 2
    165 statt 95 mm), dann gleitender Median über drei Nachbarn, an den Enden die drei nächsten."""
    if not punkte:
        return punkte
    m = median([w for _, w in punkte])
    punkte = [(x, w) for x, w in punkte if abs(w - m) <= AUSREISSER * m]
    if len(punkte) < 3:
        return punkte
    n = len(punkte)
    return [(x, median([p[1] for p in punkte[min(max(0, i - 1), n - 3):min(max(0, i - 1), n - 3) + 3]]))
            for i, (x, _) in enumerate(punkte)]


def brauchbar(s: dict) -> bool:
    """Seite taugt für Form-Messwerte: Lücken oder eine unsichere Serie stören Breite und Endkante je Foto nicht,
    schief liegende Fotos oder ein falscher Maßstab schon."""
    g = s.get("grund") or ""
    return "schief" not in g and not g.startswith("Maß")


def foto_verlauf(koerper: dict | None, seiten: tuple[str, str]) -> list[tuple[float, float]]:
    """Breite der Flächen der beiden Seiten längs, aus den Fotos (koerper.json "profil"), nach x sortiert und
    geglättet."""
    punkte = []
    for n in seiten:
        s = ((koerper or {}).get("seiten") or {}).get(n) or {}
        if brauchbar(s):
            punkte += [(float(x), float(w)) for x, w in s.get("profil") or [] if w and w > 0]
    return glatt(sorted(punkte))


def hand_punkte(hand: dict, feld: str, laenge: float, richtung: int) -> list[tuple[float, float]]:
    """Handmaße eines Felds (breite_mm/hoehe_mm) als (x, wert). Anfang = Anfang der Aufnahme: bei Richtung -1 liegt
    er rechts in den Seitenbildern."""
    punkte = []
    for name, anteil in HAND_STELLEN.items():
        w = zahl(((hand.get("querschnitte") or {}).get(name) or {}).get(feld))
        if w:
            punkte.append(((anteil if richtung > 0 else 1 - anteil) * laenge, w))
    return sorted(punkte)


def verlauf(nenn: float, hand: list[tuple[float, float]], foto: list[tuple[float, float]],
            xs: list[float]) -> tuple[list[float], str]:
    """Maß an den Stellen xs. Fotos geben die Form, Hand die Größe: der Fotoverlauf wird an den Handstellen auf das
    Handmaß gebracht (Faktor dazwischen linear). Das braucht mindestens zwei Handstellen: Liegt der Balken schief
    zur Linse, ändert sich der Maßstab längs, und die Fotos zeigen eine Verjüngung, die es nicht gibt (B004 und
    B005 am 27.11.: Breite und Höhe wachsen fast im selben Verhältnis, 4 bis 9 %). Zwei Handstellen nehmen diesen
    Gang heraus, übrig bleibt die Form dazwischen. Sonst: linear zwischen den Handmaßen, ohne alles das Nennmaß."""
    if foto and len(hand) >= 2:
        faktor = sorted((x, w / interpolieren(foto, x)) for x, w in hand)
        return [interpolieren(foto, x) * interpolieren(faktor, x) for x in xs], "hand+fotos"
    if hand:
        return [interpolieren(hand, x) for x in xs], "hand"
    return [nenn for _ in xs], "nenn"


def richtung_von(koerper: dict | None) -> int:
    """Richtung der Aufnahme in den Seitenbildern (koerper.py): +1 = Anfang links. Mehrheit der Seiten."""
    r = [s.get("richtung") for s in ((koerper or {}).get("seiten") or {}).values() if s.get("richtung") in (1, -1)]
    return -1 if r and sum(r) < 0 else 1


def stirn_form(koerper: dict | None, ende: str) -> dict[str, float] | None:
    """Lage der vier Kanten an einem Ende (ende "links"/"rechts") gegeneinander, aus den Endkanten in den Fotos:
    Seite i misst stirn[ende] = x(Kante unten) - x(Kante oben). Aus den bis zu vier Differenzen rund um den Balken
    die Lagen mit Mittel 0 (kleinste Quadrate auf dem Ring; der Rest des Umlaufs wird gleich verteilt). None, wenn
    weniger als drei Seiten die Endkante zeigen: dann ist die Lage nicht bestimmt."""
    d = {}
    for n in OBEN:
        s = ((koerper or {}).get("seiten") or {}).get(n) or {}
        v = (s.get("stirn") or {}).get(ende)
        if brauchbar(s) and isinstance(v, (int, float)):
            d[n] = float(v)
    if len(d) < 3:
        return None
    # Ring 41 -> 12 -> 23 -> 34 -> 41: Kante oben = Kante unten - d. Fehlende Seite = Rest, sonst Rest gleich verteilt.
    rest = -sum(d.values())
    if len(d) == 3:
        d[next(n for n in OBEN if n not in d)] = rest
    else:
        d = {n: v + rest / 4 for n, v in d.items()}
    lage = {"41": 0.0}
    for n in ("1", "2", "3"):
        lage[OBEN[n]] = lage[UNTEN[n]] - d[n]
    mittel = sum(lage.values()) / 4
    return {k: round(v - mittel, 2) for k, v in lage.items()}


def kanten_lagen(koerper: dict | None, hand: dict, laenge: float, richtung: int) -> tuple[dict, str]:
    """Anfang und Ende jeder Kante in x. Die Seitenbilder reichen von 0 bis laenge (Mitte der Endkante je Seite).
    Fotos geben die Form jedes Endes (stirn_form), Hand die Länge jeder Kante. Weicht die Hand von dem ab, was die
    Fotos sagen, trägt den Unterschied das Ende ohne Fotobefund, sonst beide je zur Hälfte."""
    links, rechts = stirn_form(koerper, "links"), stirn_form(koerper, "rechts")
    null = dict.fromkeys(KANTEN, 0.0)
    a = {k: (links or null)[k] for k in KANTEN}
    e = {k: laenge + (rechts or null)[k] for k in KANTEN}
    hand_l = {k: zahl((hand.get("kanten_mm") or {}).get(k)) for k in KANTEN}
    quelle = "fotos" if links or rechts else "nenn"
    if all(hand_l.values()):
        mittel = sum(hand_l.values()) / 4
        anteil_links = 0.5 if (links is None) == (rechts is None) else (1.0 if links is None else 0.0)
        for k in KANTEN:
            # Mittel der Hand auf die Nennlänge (die Seitenbilder sind auf sie gestreckt), Form aus den Differenzen
            fehlt = (hand_l[k] - mittel) - ((e[k] - a[k]) - laenge)
            a[k] -= fehlt * anteil_links
            e[k] += fehlt * (1 - anteil_links)
        quelle = "hand+fotos" if quelle == "fotos" else "hand"
    return {k: [round(a[k], 2), round(e[k], 2)] for k in KANTEN}, quelle


def form(balken: dict, koerper: dict | None = None) -> dict:
    """Form für die 3D-Ansicht: Querschnitte an STELLEN Stellen und Anfang/Ende der vier Kanten, dazu "quader",
    wenn nichts mehr als GLEICH_MM vom Quader abweicht, und die Quellen. hand_mm: was Jan eingetragen hat, an seiner
    Lage (Anzeige in der Aufnahme)."""
    laenge = float(balken["laenge_mm"])
    f1, f2 = lang_kurz(float(balken["breite_mm"]), float(balken["hoehe_mm"]))
    hand = balken.get("form") or {}
    r = richtung_von(koerper)
    seiten = (koerper or {}).get("seiten") or {}
    # Nennmaß je Richtung wie die Seitenbilder (Fläche im Plan), sonst eingetragen
    nenn1 = next((s["soll_mm"]["flaeche"] for n, s in seiten.items() if n in "13" and s.get("soll_mm")), balken[f1])
    nenn2 = next((s["soll_mm"]["flaeche"] for n, s in seiten.items() if n in "24" and s.get("soll_mm")), balken[f2])
    xs = [laenge * i / (STELLEN - 1) for i in range(STELLEN)]
    w1, q1 = verlauf(float(nenn1), hand_punkte(hand, f1, laenge, r), foto_verlauf(koerper, ("1", "3")), xs)
    w2, q2 = verlauf(float(nenn2), hand_punkte(hand, f2, laenge, r), foto_verlauf(koerper, ("2", "4")), xs)
    kanten, qk = kanten_lagen(koerper, hand, laenge, r)
    quader = (all(abs(w - nenn1) <= GLEICH_MM for w in w1) and all(abs(w - nenn2) <= GLEICH_MM for w in w2)
              and all(abs(a) <= GLEICH_MM and abs(e - laenge) <= GLEICH_MM for a, e in kanten.values()))
    return {"stellen": [{"x": round(x, 1), "w1": round(a, 1), "w2": round(b, 1)} for x, a, b in zip(xs, w1, w2, strict=True)],
            "kanten": kanten, "nenn": {"l": laenge, "w1": float(nenn1), "w2": float(nenn2)}, "richtung": r,
            "quader": quader, "quellen": {"w1": q1, "w2": q2, "enden": qk}}
