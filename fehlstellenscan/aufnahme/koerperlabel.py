"""Fehlstellen auf dem Körper (3D-Ansicht, Jan 30.11.2026): Labels der Fotos auf die Seitenbilder gerechnet.

koerper.py hält je Foto die Abbildung "abb" fest (Zuschnitt-Anteile -> mm auf dem Seitenbild, x längs von der
linken Bildkante, y quer von der oberen). Hier nur Python-Bordmittel, damit der Server es ohne numpy rechnet.

Überlappen sich Fotos, zeigt jedes nur seinen Streifen: Grenze in der Mitte der Überlappung mit dem nächsten
gelabelten Foto. So erscheint eine Fehlstelle, die auf zwei Fotos gelabelt ist, nicht doppelt. Gezählt werden nur
gelabelte Fotos (Labeldatei vorhanden), ein ungelabeltes Nachbarfoto nimmt keinem etwas weg. Die Umrisse bleiben
ganz, die Seite schneidet sie beim Zeichnen auf den Streifen zu (Jan 30.11.2026: abgeschnittene Umrisse zeigten
ihre Schnittkante). Risse mit Linie (linien.py) kommen als Linie mit Breite in mm.
"""


def abbilden(abb: list[float], u: float, v: float) -> tuple[float, float]:
    a, b, c, d, e, f = abb
    return a * u + b * v + c, d * u + e * v + f


def streifen(fotos: list[dict], laenge_mm: float, richtung: int) -> list[tuple[float, float]]:
    """Je Foto (a_mm, b_mm ab Balkenanfang) der Bereich auf dem Seitenbild (x von links), in der Mitte der
    Überlappung mit dem Nachbarn geteilt."""
    reihe = sorted(range(len(fotos)), key=lambda i: (fotos[i]["a_mm"] + fotos[i]["b_mm"]) / 2)
    bereich = {}
    for j, i in enumerate(reihe):
        a, b = fotos[i]["a_mm"], fotos[i]["b_mm"]
        if j > 0:
            v = fotos[reihe[j - 1]]
            a = max(a, (a + v["b_mm"]) / 2) if v["b_mm"] > a else a
        if j + 1 < len(reihe):
            n = fotos[reihe[j + 1]]
            b = min(b, (n["a_mm"] + b) / 2) if n["a_mm"] < b else b
        bereich[i] = (a, b) if richtung > 0 else (laenge_mm - b, laenge_mm - a)
    return [bereich[i] for i in range(len(fotos))]


def fehlstellen(koerper: dict, labels: dict[str, list[dict] | None]) -> dict[str, dict]:
    """labels: Fotoname -> Objekte (Umriss "p" in Anteilen des Zuschnitts, Riss dazu Linie "l" und Breite "w" als
    Anteil der Zuschnittbreite), fehlt oder None = nicht gelabelt. Ergebnis je Seite: {"streifen": [[von, bis], ...]
    in mm längs, "objekte": [{"k", "ok", "s": Nummer des Streifens, "foto", "p": [[x_mm, y_mm], ...], dazu "l" und "w" in mm,
    wenn vorhanden Konfidenz "c", Quelle "q", angelegt "a" und geändert "g" von}]}.
    Objekte ganz außerhalb ihres Streifens fallen weg. Seiten, die nicht auf den Körper gehören (grund), fehlen."""
    ergebnis = {}
    for nr, seite in koerper.get("seiten", {}).items():
        if seite.get("grund"):
            continue
        fotos = [x for x in seite.get("auswahl", []) if x.get("abb") and x.get("a_mm") is not None
                 and labels.get(x.get("name")) is not None]
        if not fotos:
            continue
        bereiche = streifen(fotos, koerper["laenge_mm"], seite.get("richtung", 1))
        objekte = []
        for i, (x, (von, bis)) in enumerate(zip(fotos, bereiche, strict=True)):
            a, _, _, d, _, _ = x["abb"]
            for o in labels[x["name"]]:
                pkt = [abbilden(x["abb"], u, v) for u, v in o.get("p", [])]
                if len(pkt) < 3 or max(q[0] for q in pkt) <= von or min(q[0] for q in pkt) >= bis:
                    continue
                neu = {"k": o["k"], "ok": bool(o.get("ok")), "s": i, "foto": x["name"],
                       "p": [[round(q, 1) for q in p] for p in pkt],
                       **{f: o[f] for f in ("c", "q", "a", "g") if o.get(f) is not None}}
                if o.get("l") and o.get("w"):
                    neu["l"] = [[round(q, 1) for q in abbilden(x["abb"], u, v)] for u, v in o["l"]]
                    neu["w"] = round(o["w"] * (a * a + d * d) ** 0.5, 1)
                objekte.append(neu)
        if objekte:
            ergebnis[nr] = {"streifen": [[round(v, 1), round(b, 1)] for v, b in bereiche], "objekte": objekte}
    return ergebnis
