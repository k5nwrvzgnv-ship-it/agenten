"""Vom Foto zum Training: Fotoliste, Labels, Aufteilung nach Balken, Datensatz- und Trainingslauf. Nur Bordmittel
(läuft mit dem Python des Mac). Bilder rechnet bilder.py in der Trainings-.venv (Pillow, opencv), das Training ist
`yolo segment train` als eigener Prozess. Auf dem Server läuft kein Training.

Ablage: aufnahmen/<Balken>/zuschnitt/<Foto>.jpg und <Foto>_k.jpg, aufnahmen/<Balken>/labels/<Foto>.json,
aufnahmen/teile.json (Balken -> train/val/test), datensaetze/altholz-N, runs/segment/altholz-N."""

import csv
import json
import os
import re
import shutil
import subprocess
import sys
import threading
from datetime import datetime
from pathlib import Path

if __package__:
    from . import form as fo
    from . import fugen as fu
    from . import klassen as kl
    from . import koerperlabel as kla
    from . import modelle as mo
    from . import saetze as sa
    from . import vorlabeln as vl
else:
    import form as fo
    import fugen as fu
    import klassen as kl
    import koerperlabel as kla
    import modelle as mo
    import saetze as sa
    import vorlabeln as vl

KLASSEN = ["live_knot", "dead_knot", "knot_missing", "knot_with_crack", "crack", "quartzity", "resin", "marrow",
           "blue_stain", "overgrown", "bohrloch", "metall", "nagelloch", "farbe", "faeule", "insektenfrass",
           "verbindung", "fuge"]            # Startfassung (docs/labelrichtlinie.md, 0-9 wie Kodytek), gilt: klassen.json
TEILE = ("train", "val", "test", "raus")
NICHT_IM_LAUF = ("test", "raus")       # "raus" (Jan 29.11.2026): ganz aus dem Durchlauf, auch nicht im Labeln
EPOCHEN = 60
EPOCHEN_WAHL = {60: None, 150: 50}     # Epochen -> Geduld (Abbruch nach so vielen Epochen ohne Besserung)
LAUFEND = ("bauen", "training", "pruefen", "haerte")
VLAUFEND = ("holen", "rechnen")
HIER = Path(__file__).resolve().parent


def stempel(pfad: Path) -> tuple[int, int, int] | None:
    """Dateistand für Zwischenspeicher: (mtime_ns, Größe, Inode), None wenn es die Datei nicht gibt. Die Inode zählt
    mit, weil schreiben() jedes Mal eine neue Datei an die Stelle setzt (Zeitstempel sind nur etwa 4 ms fein)."""
    try:
        st = pfad.stat()
    except OSError:
        return None
    return st.st_mtime_ns, st.st_size, st.st_ino


def fuer_editor(objekte: list, laengs_mm=None, quer_mm=None) -> list:
    """Jedes offene Vorlabel mit Umriss kommt mit wenigen Punkten in den Editor, nach seiner Stufe v (Menü ···, ohne
    v grob), auch alte. Bestätigte Objekte und Linien bleiben, wie sie sind. Die Maße geben nur das Seitenverhältnis."""
    sx, sy = (laengs_mm, quer_mm) if laengs_mm and quer_mm else (4.0, 3.0)
    return [{**o, "p": vl.vereinfachen(o["p"], sx, sy, stufe=o.get("v", "grob"))}
            if not o.get("ok") and "l" not in o and "e" not in o and o.get("p") else o for o in objekte]


def ohne_linienumriss(objekte: list) -> list:
    """Für die Liste in Labeln: Risse als Linie (l) ohne ihren Umriss p. Der Editor zeichnet sie aus l und w, der
    Umriss machte fast die ganze Liste aus (5,8 von 6,8 MB, Jan 30.11.2026). Beim Speichern ergänzt
    linienumriss_ergaenzen ihn wieder."""
    return [{k: v for k, v in o.items() if k != "p"} if isinstance(o, dict) and o.get("l") is not None else o
            for o in objekte]


def linienumriss_ergaenzen(objekte, alt: list) -> list:
    """Linien ohne Umriss (nie im Editor geöffnetes Foto, z. B. nach Klassenumbenennung) bekommen p aus dem
    gespeicherten Objekt mit gleicher Linie und Breite. Ohne Treffer bleibt p weg, die Prüfung lehnt dann ab."""
    if not isinstance(objekte, list):
        return objekte
    umrisse = {(json.dumps(o["l"]), o.get("w")): o["p"] for o in alt if o.get("l") is not None and o.get("p")}
    return [{**o, "p": umrisse[schl]} if isinstance(o, dict) and o.get("l") is not None and o.get("p") is None
            and (schl := (json.dumps(o["l"]), o.get("w"))) in umrisse else o for o in objekte]


def schreiben(pfad: Path, daten) -> None:
    pfad.parent.mkdir(parents=True, exist_ok=True)
    neu = pfad.with_suffix(".neu")
    neu.write_text(json.dumps(daten, ensure_ascii=False, indent=1), encoding="utf-8")
    neu.replace(pfad)


def zahl_oder_nichts(wert, lo: float, hi: float):
    if wert is None:
        return None
    if isinstance(wert, bool) or not isinstance(wert, (int, float)) or not lo <= wert <= hi:
        raise ValueError("Zahl außerhalb des Bereichs.")
    return round(float(wert), 4)


def messungen_pruefen(werte, von: str | None) -> list[dict]:
    """Am Holz gemessene Durchmesser eines Objekts (Messschieber, mm), je Person eine Zeile. Ohne Namen gilt, wer
    speichert (auf dem Mac: mac)."""
    if werte is None:
        return []
    if not isinstance(werte, list) or len(werte) > 6:
        raise ValueError("Messung nicht lesbar.")
    ergebnis = []
    for m in werte:
        if not isinstance(m, dict):
            raise ValueError("Messung nicht lesbar.")
        z = {"min": zahl_oder_nichts(m.get("min"), 0.1, 5000), "max": zahl_oder_nichts(m.get("max"), 0.1, 5000)}
        if z["min"] is None and z["max"] is None:
            continue
        wer = m.get("von") or von or "mac"
        if not isinstance(wer, str) or not re.fullmatch(r"[a-z]{1,20}", wer):
            raise ValueError("Messung: Name nicht lesbar.")
        ergebnis.append({"von": wer, **z})
    return ergebnis


def objekte_pruefen(werte, ids=None, von: str | None = None) -> list[dict]:
    """Objekte aus dem Browser: Klasse und Umriss in Anteilen des Zuschnitts, dazu der Zustand des Editors.
    Dazu, wenn vorhanden: Konfidenz c und Quelle q (Vorlabel), alte Klasse kv (zusammengelegt), Messungen m."""
    ids = set(range(len(KLASSEN))) if ids is None else ids
    if not isinstance(werte, list) or len(werte) > 2000:
        raise ValueError("Labels nicht lesbar.")
    ergebnis = []
    for o in werte:
        if not isinstance(o, dict) or isinstance(o.get("k"), bool) or o.get("k") not in ids:
            raise ValueError("Unbekannte Klasse. Seite neu laden (Klassen wurden geändert).")
        p = o.get("p")
        if isinstance(p, list) and 2000 < len(p) <= 50000:    # lange dünne Linie aus älterer Seite: ausdünnen
            p = [p[i * len(p) // 2000] for i in range(2000)]   # statt ablehnen (Jan 29.11.2026)
        if not isinstance(p, list) or not 3 <= len(p) <= 2000:
            raise ValueError("Umriss nicht lesbar.")
        for q in p:
            if not isinstance(q, list) or len(q) != 2 or any(
                    isinstance(w, bool) or not isinstance(w, (int, float)) or not 0 <= w <= 1 for w in q):
                raise ValueError("Umriss außerhalb des Bildes.")
        neu = {"k": o["k"], "ok": bool(o.get("ok")), "p": [[round(w, 6) for w in q] for q in p]}
        if (c := zahl_oder_nichts(o.get("c"), 0, 1)) is not None:
            neu["c"] = c
        if o.get("v") in vl.GENAUIGKEIT:           # Stufe der Vereinfachung eines Vorlabels (Menü ···)
            neu["v"] = o["v"]
        if o.get("q") is not None:
            if not isinstance(o["q"], str) or len(o["q"]) > 60:
                raise ValueError("Quelle nicht lesbar.")
            neu["q"] = o["q"]
        if isinstance(o.get("kv"), int) and not isinstance(o["kv"], bool):
            neu["kv"] = o["kv"]
        if m := messungen_pruefen(o.get("m"), von):
            neu["m"] = m
        if o.get("e") is not None and o.get("l") is None:  # Ecken: Indizes in p ohne Glättung (Kanten, Jan 30.11.2026)
            e = o["e"]
            if not isinstance(e, list) or any(
                    isinstance(i, bool) or not isinstance(i, int) or not 0 <= i < len(p) for i in e):
                raise ValueError("Ecken nicht lesbar.")
            if e and p is o.get("p"):        # ausgedünnter Umriss: Indizes passen nicht mehr
                neu["e"] = sorted(set(e))
        if o.get("l") is not None:          # Riss als Linie (linien.py): Punkte in Anteilen, Breite als Anteil der Breite
            linie, w = o["l"], o.get("w")
            if not isinstance(linie, list) or not 2 <= len(linie) <= 200 or any(
                    not isinstance(q, list) or len(q) != 2 or any(
                        isinstance(x, bool) or not isinstance(x, (int, float)) or not 0 <= x <= 1 for x in q) for q in linie):
                raise ValueError("Linie nicht lesbar.")
            if isinstance(w, bool) or not isinstance(w, (int, float)) or not 0 < w <= 0.2:
                raise ValueError("Breite der Linie nicht lesbar.")
            neu["l"], neu["w"] = [[round(x, 6) for x in q] for q in linie], round(w, 6)
        for f in ("a", "g"):                # angelegt von, zuletzt geändert von (herkunft_setzen)
            if isinstance(o.get(f), str) and re.fullmatch(r"[a-z]{1,20}", o[f]):
                neu[f] = o[f]
        ergebnis.append(neu)
    return ergebnis


def _gleich(o: dict) -> str:
    """Schlüssel für "unverändert": Klasse, bestätigt, Umriss (auf 1e-4 gerundet, Rundung im Browser) und Messungen."""
    return json.dumps([o["k"], bool(o.get("ok")), [[round(w, 4) for w in q] for q in o["p"]], o.get("m")])


def herkunft_setzen(alt: list[dict], neu: list[dict], von: str) -> list[dict]:
    """Wer hat jedes Objekt angelegt (a) und zuletzt geändert (g)? Unveränderte Objekte behalten a und g aus dem alten
    Stand. Geänderte kommen mit ihrem a aus dem Browser zurück und bekommen g = von. Objekte ohne a sind neu: a = von."""
    vorrat: dict[str, list[dict]] = {}
    for o in alt or []:
        vorrat.setdefault(_gleich(o), []).append(o)
    for o in neu:
        if treffer := vorrat.get(_gleich(o)):
            vorher = treffer.pop(0)
            for f in ("a", "g"):
                if vorher.get(f):
                    o[f] = vorher[f]
                else:
                    o.pop(f, None)
        elif o.get("a"):
            o["g"] = von
        else:
            o["a"] = von
            o.pop("g", None)
    return neu


def verlauf_anhaengen(label_pfad: Path, eintrag: dict) -> None:
    """Jeder gespeicherte Stand eines Fotos, mit Name und Zeit, nur angehängt: <Foto>.verlauf.jsonl neben dem Label."""
    pfad = label_pfad.with_suffix(".verlauf.jsonl")
    pfad.parent.mkdir(parents=True, exist_ok=True)
    with pfad.open("a", encoding="utf-8") as d:
        d.write(json.dumps(eintrag, ensure_ascii=False) + "\n")


def _schneiden(p: list, innen) -> list:
    """Sutherland-Hodgman an einer Kante: innen(q) -> Abstand (>= 0 drinnen)."""
    raus = []
    for i, q in enumerate(p):
        v = p[i - 1]
        dq, dv = innen(q), innen(v)
        if (dq >= 0) != (dv >= 0):
            t = dv / (dv - dq)
            raus.append([v[0] + t * (q[0] - v[0]), v[1] + t * (q[1] - v[1])])
        if dq >= 0:
            raus.append(q)
    return raus


def umriss_umrechnen(p: list, alt: list[float] | None, neu: list[float] | None) -> list | None:
    """Umriss in Anteilen des Zuschnitts alt -> Anteile des Zuschnitts neu, am neuen Rand abgeschnitten. None, wenn
    nichts mehr (oder nur ein Strich) im Bild bleibt."""
    ax, ay, ab, ah = alt or (0, 0, 1, 1)
    nx, ny, nb, nh = neu or (0, 0, 1, 1)
    q = [[(ax + u * ab - nx) / nb, (ay + v * ah - ny) / nh] for u, v in p]
    for innen in (lambda a: a[0], lambda a: 1 - a[0], lambda a: a[1], lambda a: 1 - a[1]):
        q = _schneiden(q, innen) if q else q
    q = [[round(min(1.0, max(0.0, u)), 6), round(min(1.0, max(0.0, v)), 6)] for u, v in q]
    flaeche = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(q, q[1:] + q[:1], strict=True))) / 2 if len(q) >= 3 else 0
    return q if flaeche * nb * nh > 1e-7 else None


def label_umrechnen(x: dict, neu: list[float] | None) -> dict:
    """Label (mit dem Zuschnitt, in dem es entstand) auf den Zuschnitt neu. Objekte ganz außerhalb fallen weg."""
    alt = x.get("zuschnitt")
    if alt == neu:
        return x
    objekte = []
    ax, ay, ab, ah = alt or (0, 0, 1, 1)
    nx, ny, nb, nh = neu or (0, 0, 1, 1)
    for o in x.get("objekte", []):
        if p := umriss_umrechnen(alt_p := o["p"], alt, neu):
            o = {**o, "p": p}
            if len(p) != len(alt_p):            # abgeschnitten: Ecken passen nicht mehr
                o.pop("e", None)
            if o.get("l"):                  # Linie mitnehmen; ragt sie hinaus, bleibt nur der Umriss
                linie = [[(ax + u * ab - nx) / nb, (ay + v * ah - ny) / nh] for u, v in o["l"]]
                if all(0 <= u <= 1 and 0 <= v <= 1 for u, v in linie):
                    o["l"], o["w"] = [[round(u, 6), round(v, 6)] for u, v in linie], round(o["w"] * ab / nb, 6)
                else:
                    o = {k: v for k, v in o.items() if k not in ("l", "w")}
            objekte.append(o)
    return {**x, "zuschnitt": neu, "objekte": objekte}


def fotos(balken: dict) -> list[dict]:
    """Alle gültigen Fotos eines Balkens, Seite für Seite."""
    ergebnis = []
    for seite, s in sorted(balken["seiten"].items()):
        for nr, f in sorted(s["fotos"].items(), key=lambda x: int(x[0])):
            ergebnis.append({"balken": balken["id"], "seite": seite, "nr": int(nr), "name": Path(f["datei"]).stem,
                             "datei": f["datei"], "plan": f.get("plan") or s["plan"], "px_je_mm": f.get("px_je_mm"),
                             "breite_px": f.get("breite_px")})
    return ergebnis


def ausgeblendet(koerper: dict) -> dict[str, str]:
    """Fotos, die Labeln und Vorlabeln nicht zeigen (auswahl.py über koerper.py): Name -> "leer" oder "doppelt".
    Fotos, die der Körper nicht kennt (neuer als er), fehlen hier und bleiben sichtbar."""
    return {x["name"]: x["wahl"] for s in koerper.get("seiten", {}).values() for x in s.get("auswahl", [])
            if x.get("name") and x.get("wahl") in ("leer", "doppelt")}


def koerper_veraltet(ordner: Path, namen: list[str]) -> bool:
    """Körper fehlt, ist älter als Maße oder ein Zuschnitt (auch ein noch fehlender), hat keine kleinen Bilder oder
    stammt von vor der Plausibilitätsprüfung."""
    ziel = ordner / "koerper" / "koerper.json"
    if not ziel.exists() or not any(ziel.parent.glob("S?_k.jpg")):
        return True
    stand = ziel.stat().st_mtime_ns
    if any("grund" not in s for s in json.loads(ziel.read_text(encoding="utf-8")).get("seiten", {}).values()):
        return True                                     # Körper von vor der Plausibilitätsprüfung
    if any("kacheln_mm" not in s for s in json.loads(ziel.read_text(encoding="utf-8")).get("seiten", {}).values()):
        return True                                     # Körper von vor den feinen Kacheln (27.11.2026)
    if any("auswahl" not in s for s in json.loads(ziel.read_text(encoding="utf-8")).get("seiten", {}).values()):
        return True                                     # Körper von vor der Auswahl fürs Labeln (27.11.2026)
    if any(x.get("a_mm") is not None and "abb" not in x for s in json.loads(ziel.read_text(encoding="utf-8")).get("seiten", {}).values()
           for x in s.get("auswahl", [])):
        return True                                     # Körper von vor den Fehlstellen in 3D (30.11.2026)
    # koerper.py dabei: neue Rechnung (Serie, senkrecht, Jan 27.11.2026) rechnet alte Körper von selbst neu
    for q in [ordner / "balken.json", Path(__file__).with_name("koerper.py"), Path(__file__).with_name("auswahl.py")] + [ordner / "zuschnitt" / f"{n}.jpg" for n in namen]:
        if not q.exists() or q.stat().st_mtime_ns > stand:
            return True
    return False


def vorschlag(teile: dict, ids: list[str], training: set | frozenset = frozenset()) -> dict:
    """Jeder neue Balken bekommt einen Teil: jeder fünfte (ab dem zweiten) prüft, der Rest trainiert. IDs in
    training (Einzelaufnahmen) gehen immer ins Training und zählen nicht mit."""
    ergebnis = {i: dict(t) for i, t in teile.items()}
    for i in ids:
        if i not in ergebnis and i in training:
            ergebnis[i] = {"teil": "train", "fest": False}
        elif i not in ergebnis:
            n = sum(t["teil"] not in NICHT_IM_LAUF for t in ergebnis.values())
            ergebnis[i] = {"teil": "val" if n % 5 == 1 else "train", "fest": False}
    return ergebnis


def pruefung(teile: dict, fotos: list[dict]) -> tuple[dict, str | None]:
    """Fertige Altholz-Fotos (je mit Zahl "objekte") -> ({(Balken, Foto): train/val}, Art der Prüfung). Geprüft wird
    nie auf Trainingsbildern. Art "balken": eigene Prüfbalken (teile.json). Fehlen Prüf- oder Trainingsbalken, wird
    eine ganze Seite zurückgehalten ("seite"): eine mit Objekten, bei der auch das Training Objekte behält, Fotozahl
    nahe einem Fünftel. Gibt es nur eine Seite, die letzten Fotos, ein Fünftel, mindestens eins ("fotos"; Nachbarn
    überlappen). Unter zwei Fotos ({}, None): keine Prüfung möglich. Balken "Nur Test" und "Raus" fehlen immer."""
    benutzt = [f for f in fotos if teile[f["balken"]]["teil"] not in NICHT_IM_LAUF]
    if {teile[f["balken"]]["teil"] for f in benutzt} == {"train", "val"}:
        return {(f["balken"], f["name"]): teile[f["balken"]]["teil"] for f in benutzt}, "balken"
    if len(benutzt) < 2:
        return {}, None
    gruppen: dict = {}
    for f in sorted(benutzt, key=lambda f: (f["balken"], f["seite"], f["nr"])):
        gruppen.setdefault((f["balken"], f["seite"]), []).append(f)
    if len(gruppen) > 1:
        ziel, alle = len(benutzt) / 5, sum(f["objekte"] for f in benutzt)

        def guete(x):
            i, g = x
            n = sum(f["objekte"] for f in gruppen[g])
            return (not 0 < n < alle, abs(len(gruppen[g]) - ziel), -i)
        _, wahl = min(enumerate(gruppen), key=guete)
        val = gruppen[wahl]
        art = "seite"
    else:
        reihe = next(iter(gruppen.values()))
        val = reihe[-max(1, round(len(reihe) / 5)):]
        art = "fotos"
    zurueck = {(f["balken"], f["name"]) for f in val}
    return {(f["balken"], f["name"]): "val" if (f["balken"], f["name"]) in zurueck else "train"
            for f in benutzt}, art


def epochen_gelesen(pfad: Path) -> list[dict]:
    if not pfad.exists():
        return []
    with pfad.open(encoding="utf-8") as f:
        return [{k.strip(): v.strip() for k, v in z.items() if k and v} for z in csv.DictReader(f)]


KENNZAHLEN = ("p", "r", "map50", "map")                  # Reihenfolge in der Tabelle von ultralytics


def args_gelesen(pfad: Path) -> dict:
    """Einfache Schlüssel aus args.yaml (ultralytics schreibt eine flache Liste `name: wert`)."""
    if not pfad.exists():
        return {}
    werte = {}
    for z in pfad.read_text(encoding="utf-8").splitlines():
        if (t := re.fullmatch(r"(\w+): (.*)", z)) and t[2] not in ("null", ""):
            werte[t[1]] = t[2].strip("'\"")
    return werte


def tabelle_gelesen(text: str) -> list[dict]:
    """Abschlusstabelle aus dem Trainingslog: ultralytics prüft am Ende best.pt und schreibt je Klasse eine Zeile
    `Klasse Bilder Objekte Box(P R mAP50 mAP50-95) Mask(P R mAP50 mAP50-95)`, die erste heißt `all`. Während der
    Epochen steht dort nur `all`, ohne Abschluss also höchstens eine Zeile."""
    zeilen = re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", text).replace("\r", "\n").splitlines()
    kopf = max((i for i, z in enumerate(zeilen) if "Class" in z and "Mask(P" in z), default=None)
    if kopf is None:
        return []
    tabelle = []
    for z in zeilen[kopf + 1:]:
        t = re.fullmatch(r"\s*(\S+)\s+(\d+)\s+(\d+)((?:\s+[\d.]+){8})\s*", z)
        if not t:
            if tabelle:
                break
            continue
        w = [float(x) for x in t[4].split()]
        tabelle.append({"klasse": t[1], "bilder": int(t[2]), "objekte": int(t[3]),
                        "box": dict(zip(KENNZAHLEN, w[:4], strict=True)),
                        "maske": dict(zip(KENNZAHLEN, w[4:], strict=True))})
    return tabelle


def spalten(z: dict, art: str) -> dict:
    s = {"p": "precision", "r": "recall", "map50": "mAP50", "map": "mAP50-95"}
    return {k: float(z[f"metrics/{n}({art})"]) for k, n in s.items() if f"metrics/{n}({art})" in z}


def tabelle_aus(log: Path) -> list[dict] | None:
    """Abschlusstabelle aus einer Logdatei, None ohne gültige Tabelle (erste Zeile all, mindestens eine Klasse)."""
    tabelle = tabelle_gelesen(log.read_text(encoding="utf-8", errors="replace")) if log.exists() else []
    return tabelle if len(tabelle) >= 2 and tabelle[0]["klasse"] == "all" else None


def mit_nummer(klassen: list[dict], namen: list[str] | None = None) -> list[dict]:
    namen = namen or KLASSEN
    return [{**t, "k": namen.index(t["klasse"]) if t["klasse"] in namen else None} for t in klassen]


def ergebnis_gelesen(lauf: Path, log: Path, bericht: Path, pruef_log: Path | None = None,
                     namen: list[str] | None = None) -> dict | None:
    """Ergebnis eines fertigen Laufs aus dem, was ultralytics und bilder.py schreiben. None ohne Abschlusstabelle.
    pruef_log: Log der zweiten Prüfung von best.pt nur auf Altholz (wenn Altholz mit anderen Sätzen trainiert wurde)."""
    tabelle = tabelle_aus(log)
    if not tabelle:
        return None
    z = epochen_gelesen(lauf / "results.csv")
    # best.pt ist die Epoche mit der höchsten Fitness von ultralytics: je 0,1 mAP50 + 0,9 mAP50-95 für Box und
    # Maske (geprüft an kodytek-seg1-n1280: Epoche 37 trifft die Abschlusstabelle)
    fit = [sum(0.1 * w.get("map50", 0) + 0.9 * w.get("map", 0) for w in (spalten(x, "B"), spalten(x, "M")))
           for x in z]
    beste = z[fit.index(max(fit))] if z else None
    args = args_gelesen(lauf / "args.yaml")
    modell = args.get("model", "")
    if "/weights/" in modell:                  # eigenes Modell: Name des Laufs statt Pfad
        modell = Path(modell).parents[1].name
    zahl = json.loads(bericht.read_text(encoding="utf-8")) if bericht.exists() else {}
    kacheln = zahl.get("kacheln", {})
    probe = zahl.get("probe")                  # alte Läufe: Ablaufprobe, geprüft auf den Trainingsbildern
    klassen = mit_nummer(tabelle[1:], namen)
    altholz = tabelle_aus(pruef_log) if pruef_log else None
    return {"gesamt": tabelle[0], "klassen": klassen, "probe": probe, "pruefung": zahl.get("pruefung"),
            "altholz": {"gesamt": altholz[0], "klassen": mit_nummer(altholz[1:], namen)} if altholz else None,
            "beste": int(float(beste["epoch"])) if beste else None, "gelaufen": len(z),
            "epochen": int(args["epochs"]) if args.get("epochs", "").isdigit() else None,
            "sekunden": float(z[-1]["time"]) if z and "time" in z[-1] else None,
            "modell": Path(modell).stem if modell else None, "imgsz": args.get("imgsz"), "batch": args.get("batch"),
            "train": kacheln.get("train"), "val": kacheln.get("train") if probe else kacheln.get("val")}


class Kette:
    def __init__(self, ordner: Path, lesen, ids):
        self.ordner, self.wurzel, self.lesen, self.ids = ordner, ordner.parent, lesen, ids
        self.schloss = threading.RLock()
        self.python = self.wurzel / ".venv" / "bin" / "python"
        self.yolo = self.wurzel / ".venv" / "bin" / "yolo"
        self.schneiden_schloss = threading.Lock()
        self.saetze_schloss = threading.Lock()
        self.koerper_schloss = threading.Lock()
        self._fremde: list[Path] | None = None
        self._zahlen: dict = {}
        self._fugen: dict = {}
        self._fertig: dict = {}                  # Labelpfad -> ((mtime_ns, Größe), fertig): Galerie liest nicht alles neu
        self._auswahl: list[dict] | None = None
        self.lauf: dict | None = None
        self.prozess: subprocess.Popen | None = None
        self._ergebnis: tuple = (None, None)
        self.vlauf: dict | None = None          # Vorlabeln: ein Lauf auf einmal (Mac)
        self.vprozess: subprocess.Popen | None = None
        self._modelle: dict = {}
        self._register: dict = {}
        self._kurz: dict = {}
        # Zwischenspeicher je Datei (Ladezeiten, Jan 01.12.2026): Schlüssel ist der Dateistand (mtime_ns, Größe)
        self._bild_zw: dict = {}                 # Fotoname -> (Schlüssel, Eintrag für /api/bilder)
        self._zahl_zw: dict = {}                 # Labelpfad -> (Stand, {Klasse: Anzahl})

    # ------------------------------------------------------ Klassen (klassen.json)
    def klassen(self) -> dict:
        """Gültige Klassenliste. Fehlt die Datei, gilt die Startfassung; ist sie kaputt, bricht es laut ab."""
        p = self.ordner / "klassen.json"
        return kl.gelesen(json.loads(p.read_text(encoding="utf-8"))) if p.exists() else kl.standard()

    def namen(self) -> list[str]:
        return kl.schluessel_liste(self.klassen())

    def label_dateien(self) -> list[Path]:
        return sorted(self.ordner.glob("*/labels/*.json"))

    def klassen_zahl(self) -> dict[int, int]:
        """Objekte je Klasse über alle Labels. Jede Datei wird nur neu gelesen, wenn sie sich geändert hat."""
        zahl: dict[int, int] = {}
        da = set()
        for p in self.label_dateien():
            da.add(p)
            stand = stempel(p)
            z = self._zahl_zw.get(p)
            if not z or z[0] != stand:
                je: dict[int, int] = {}
                for o in json.loads(p.read_text(encoding="utf-8")).get("objekte", []):
                    je[o["k"]] = je.get(o["k"], 0) + 1
                z = self._zahl_zw[p] = (stand, je)
            for k_, n in z[1].items():
                zahl[k_] = zahl.get(k_, 0) + n
        for p in set(self._zahl_zw) - da:
            del self._zahl_zw[p]
        return zahl

    def klassen_stand(self, ich: str | None = None) -> dict:
        d = self.klassen()
        return {"klassen": d["klassen"], "gruppen": kl.gruppen(d), "zahl": self.klassen_zahl(),
                "zurueck": d.get("letzte"), "ich": ich or "mac"}

    def labels_umschreiben(self, wie) -> int:
        """wie(objekte) -> Zahl geänderter; schreibt nur Dateien, in denen sich etwas ändert."""
        n = 0
        for p in self.label_dateien():
            x = json.loads(p.read_text(encoding="utf-8"))
            if m := wie(x.get("objekte", [])):
                schreiben(p, x)
                n += m
        return n

    def klassen_aendern(self, daten: dict, von: str | None = None) -> dict:
        """Eine Änderung aus der Oberfläche: aendern, gruppe, neu, weg, zurueck."""
        art = daten.get("art")
        with self.schloss:
            d = self.klassen()
            if art == "aendern":
                kl.aendern(d, daten.get("id"), daten.get("name"), daten.get("gruppe"),
                           daten["farbe"] if "farbe" in daten else ...)
            elif art == "gruppe":
                kl.gruppe_umbenennen(d, daten.get("alt"), daten.get("neu"))
            elif art == "neu":
                kl.neu(d, daten.get("name"), daten.get("gruppe"))
            elif art == "weg":
                kid, ziel = daten.get("id"), daten.get("in")
                kl.weg(d, kid, ziel, self.klassen_zahl().get(kid, 0))
                if ziel is not None:
                    d["letzte"]["anzahl"] = self.labels_umschreiben(lambda o: kl.objekte_umhaengen(o, kid, ziel))
            elif art == "zurueck":
                z = kl.zurueck(d)
                if z["in"] is not None:
                    self.labels_umschreiben(lambda o: kl.objekte_zurueck(o, z["id"], z["in"]))
            else:
                raise ValueError("Unbekannte Änderung.")
            schreiben(self.ordner / "klassen.json", d)
            self._fremde = None
            return self.klassen_stand(von)

    # ------------------------------------------------------ Bilder und Labels
    def alle(self) -> list[dict]:
        return [f for i in self.ids() for f in fotos(self.lesen(i))]

    def ausgeblendet(self, kennung: str) -> dict[str, str]:
        """Leere und doppelte Fotos eines Balkens aus koerper.json oder, wenn neuer, aus auswahl.json (die schreibt der
        Server, wenn das Vorlabeln am Mac sie mitschickt; koerper.json kommt erst mit dem Abgleich hoch)."""
        k, a = self.ordner / kennung / "koerper" / "koerper.json", self.ordner / kennung / "auswahl.json"
        try:
            if a.exists() and (not k.exists() or a.stat().st_mtime_ns > k.stat().st_mtime_ns):
                roh = json.loads(a.read_text(encoding="utf-8"))
                return {n: w for n, w in roh.items() if w in ("leer", "doppelt")} if isinstance(roh, dict) else {}
            return ausgeblendet(json.loads(k.read_text(encoding="utf-8"))) if k.exists() else {}
        except (OSError, ValueError) as e:
            print(f"Auswahl {kennung}: {e}", file=sys.stderr)
            return {}

    def auswahl_setzen(self, kennung: str, aus) -> None:
        """Server: Auswahl vom Mac (Vorlabeln) ablegen."""
        if kennung not in self.ids() or not isinstance(aus, dict):
            return
        schreiben(self.ordner / kennung / "auswahl.json",
                  {str(n): w for n, w in aus.items() if w in ("leer", "doppelt")})

    def gezeigt(self, b: dict) -> list[dict]:
        """Fotos eines Balkens fürs Labeln: ohne leere und doppelte. Ein Foto, an dem ein Mensch gelabelt hat, bleibt."""
        aus = self.ausgeblendet(b["id"])
        if not aus:
            return fotos(b)
        ergebnis = []
        for f in fotos(b):
            if f["name"] in aus:
                x = self.label(f)
                if not x or (x.get("von") == "vorlabel" and not any(o.get("ok") for o in x["objekte"])):
                    continue
            ergebnis.append(f)
        return ergebnis

    def foto(self, name) -> dict:
        liste = self.kodytek() if str(name).startswith("kodytek_") else self.alle()
        treffer = [f for f in liste if f["name"] == name]
        if not treffer:
            raise ValueError("Dieses Foto gibt es nicht mehr.")
        return treffer[0]

    def label_pfad(self, f: dict) -> Path:
        return self.ordner / f["balken"] / "labels" / f"{f['name']}.json"

    def label(self, f: dict) -> dict | None:
        """Mit Plan im Foto auf dessen aktuellen Zuschnitt umgerechnet (Labels vom Server oder von vor dem Rand)."""
        p = self.label_pfad(f)
        if not p.exists():
            return None
        x = json.loads(p.read_text(encoding="utf-8"))
        return label_umrechnen(x, f["plan"].get("zuschnitt")) if f.get("plan") and "zuschnitt" in x else x

    # ------------------------------------------------------ Kodytek-Auswahl und fertige Datensätze
    def kodytek(self) -> list[dict]:
        """Auswahl aus Kodytek zum Korrigieren, einmal gezogen und dann fest (aufnahmen/kodytek/auswahl.json)."""
        with self.saetze_schloss:
            if self._auswahl is None:
                p, quelle = self.ordner / "kodytek" / "auswahl.json", self.wurzel / "datensaetze" / sa.QUELLE
                if p.exists():
                    roh = json.loads(p.read_text(encoding="utf-8"))
                elif (quelle / "data.yaml").exists():
                    roh = sa.auswahl_ziehen(quelle)
                    if roh:
                        schreiben(p, roh)
                else:
                    return []
                self._auswahl = [{"balken": "kodytek", "name": e["name"], "datei": d, "teil": e["teil"],
                                  "plan": {"zuschnitt": None}} for e in roh if (d := self.kodytek_bild(e))]
            return self._auswahl

    def kodytek_bild(self, e: dict) -> str | None:
        """Bild der Auswahl: am Mac im Datensatz, auf dem Server die Kopie aus dem Abgleich unter
        aufnahmen/kodytek/quelle/ (gleicher Aufbau images/<teil>, labels/<teil>). Fehlt beides, bleibt es weg."""
        bild = Path(e["bild"])
        for p in (bild, self.ordner / "kodytek" / "quelle" / "images" / bild.parent.name / bild.name):
            if p.exists() and sa.label_zu(p).exists():
                return str(p)
        return None

    def original(self, f: dict) -> str:
        return sa.label_zu(Path(f["datei"])).read_text(encoding="utf-8")

    def fremde(self) -> list[Path]:
        if self._fremde is None:
            self._fremde = sa.gefunden(self.wurzel, self.namen())
        return self._fremde

    def zahl(self, ordner: Path, teil: str) -> int:
        """Bilder eines Teils, neu gezählt nur, wenn sich der Ordner ändert."""
        weg = ordner / "images" / teil
        stempel = weg.stat().st_mtime_ns if weg.is_dir() else 0
        if self._zahlen.get(weg, (None, 0))[0] != stempel:
            self._zahlen[weg] = (stempel, len(sa.bilder_in(ordner, teil)))
        return self._zahlen[weg][1]

    def saetze(self) -> list[dict]:
        ergebnis = []
        if kod := self.kodytek():
            ergebnis.append({"id": "kodytek", "name": "Kodytek-Auswahl",
                             "train": sum(f["teil"] == "train" for f in kod),
                             "val": sum(f["teil"] == "val" for f in kod),
                             "fertig": sum(self.fertig(f) for f in kod)})
        ergebnis += [{"id": o.name, "name": f"{o.name} (ganz)", "train": self.zahl(o, "train"),
                      "val": self.zahl(o, "val"), "fertig": None} for o in self.fremde()]
        return ergebnis

    def kodytek_bilder(self) -> list[dict]:
        gesamt, e = [], self.einmessungen("kodytek")
        for f in self.kodytek():
            x = self.label(f)
            gesamt.append({"name": f["name"], "balken": "kodytek", "titel": f["name"][8:], "laengs_mm": None,
                           "mm_je_px": (e.get(f["name"]) or {}).get("mm_je_px"),
                           "objekte": ohne_linienumriss(x["objekte"] if x else sa.objekte_aus(self.original(f))),
                           "zeit": x["zeit"] if x else None})
        return gesamt

    def bilder(self) -> list[dict]:
        """Fotos fürs Labeln. Balken "raus" fehlen (Jan 29.11.2026: Überblick, was noch zu labeln ist)."""
        gesamt, teile = [], self.teile()
        for i in self.ids():
            if teile[i]["teil"] == "raus":
                continue
            b = self.lesen(i)
            e = None
            for f in self.gezeigt(b):
                if e is None:
                    e = self.einmessungen(f["balken"])
                gesamt.append(self.bild(f, b.get("name") or "", e, b))
        return gesamt

    # ------------------------------------------------------ Einmessen (digitaler Zollstock in Labeln)
    def einmessungen(self, balken: str) -> dict:
        """Eingemessene Maßstäbe eines Balkens: Foto -> {mm_je_px, von, zeit}. mm_je_px bezieht sich auf die Pixel
        des Zuschnitts. Gilt vor dem Maßstab aus Plan oder Streifenbild."""
        p = self.ordner / balken / "einmessung.json"
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}

    def foto_massstab(self, daten: dict, von: str | None = None) -> dict:
        """Maßstab eines Fotos speichern (mm_je_px) oder mit None entfernen. Antwort: der vorige Wert."""
        mm = daten.get("mm_je_px")
        if mm is not None and (isinstance(mm, bool) or not isinstance(mm, (int, float)) or not 1e-4 <= mm <= 100):
            raise ValueError("Maßstab außerhalb des Bereichs.")
        with self.schloss:
            f = self.foto(daten.get("name"))
            p = self.ordner / f["balken"] / "einmessung.json"
            alle = self.einmessungen(f["balken"])
            vorher = (alle.get(f["name"]) or {}).get("mm_je_px")
            if mm is None:
                alle.pop(f["name"], None)
            else:
                alle[f["name"]] = {"mm_je_px": round(float(mm), 7), "von": von or "mac",
                                   "zeit": datetime.now().isoformat(timespec="seconds")}
            schreiben(p, alle)
        return {"mm_je_px": mm, "vorher": vorher}

    def bild(self, f: dict, balken_name: str, einmessung: dict | None = None, balken: dict | None = None) -> dict:
        """Ein Foto für die Seite Labeln. frei = hochgeladen (im Servermodus verwerfbar), name_b = Name des Balkens,
        bsh und lamelle_mm für das Fugen-Raster (fugen.py). Gemerkt, solange Label, Foto, Maßstab und Balken gleich
        bleiben: das Vereinfachen der Vorlabel-Umrisse kostete bei 400 Fotos fast eine Sekunde je Aufruf."""
        b = balken or {}
        schluessel = (stempel(self.label_pfad(f)), json.dumps(f, sort_keys=True, default=str), balken_name,
                      json.dumps((einmessung or {}).get(f["name"]), sort_keys=True),
                      b.get("holzart"), b.get("lamelle_mm"), b.get("fugen_winkel"))
        z = self._bild_zw.get(f["name"])
        if z and z[0] == schluessel:
            return z[1]
        ergebnis = self._bild(f, balken_name, einmessung, balken)
        self._bild_zw[f["name"]] = (schluessel, ergebnis)
        return ergebnis

    def _bild(self, f: dict, balken_name: str, einmessung: dict | None, balken: dict | None) -> dict:
        x = self.label(f)
        # Maße in mm gelten nur mit gemessenem Bildwinkel, sonst zeigt die Oberfläche Pixel
        p = f["plan"]
        gemessen = abs(p["faktor"] - 24 / 34.6) > 1e-9
        mm = p["laengs_mm"] if gemessen else None
        if p.get("frei") and not p.get("einzeln") and f.get("px_je_mm") and f.get("breite_px"):
            mm = round(f["breite_px"] / f["px_je_mm"], 2)   # hochgeladen mit bekanntem Maßstab (Streifenbild)
        return {"name": f["name"], "balken": f["balken"], "seite": f["seite"], "nr": f["nr"],
                "titel": f"{f['balken']} Seite {f['seite']}, {f['nr'] + 1}", "laengs_mm": mm,
                "name_b": balken_name, "frei": bool(p.get("frei")),
                "mm_je_px": ((einmessung or {}).get(f["name"]) or {}).get("mm_je_px"),
                "objekte": ohne_linienumriss(fuer_editor(x["objekte"], p.get("laengs_mm"), p.get("quer_mm"))) if x else None,
                "zeit": x["zeit"] if x else None,
                "bsh": fu.ist_bsh((balken or {}).get("holzart")), "lamelle_mm": (balken or {}).get("lamelle_mm"),
                "fugen_winkel": (balken or {}).get("fugen_winkel")}

    # ------------------------------------------------------ Fugen-Raster (fugen.py)
    def fugen(self, name) -> dict:
        """Vorschlag für die Klebefugen eines Fotos: bilder.py fugen auf dem Zuschnitt, in der Trainings-.venv.
        Gemerkt je Zuschnitt und Lamellendicke, weil der Editor beim Öffnen jedes Fotos fragt."""
        f = self.foto(name)
        b = self.lesen(f["balken"]) if f["balken"] != "kodytek" else {}
        info = self.bild(f, "", self.einmessungen(f["balken"]), b)
        pfad = self.zuschnitt(f["name"])
        schluessel = (f["name"], info["lamelle_mm"], info["laengs_mm"], info["mm_je_px"], pfad.stat().st_mtime)
        with self.schloss:
            if schluessel in self._fugen:
                return self._fugen[schluessel]
        r = subprocess.run([str(self.umgebung()), str(HIER / "bilder.py"), "fugen", str(pfad),
                            json.dumps({"abstand_mm": info["lamelle_mm"], "laengs_mm": info["laengs_mm"],
                                        "mm_je_px": info["mm_je_px"]})], capture_output=True, text=True, timeout=120)
        if r.returncode:
            raise ValueError(f"Fugen suchen ging nicht: {(r.stderr.strip().splitlines() or ['ohne Meldung'])[-1]}")
        ergebnis = {"bsh": info["bsh"], "lamelle_mm": info["lamelle_mm"], "vorschlag": json.loads(r.stdout)}
        with self.schloss:
            if len(self._fugen) > 500:
                self._fugen.clear()
            self._fugen[schluessel] = ergebnis
        return ergebnis

    def speichern(self, daten: dict, von: str | None = None) -> dict:
        """Schickt der Browser "stand" (Zeit des Labels, das er geladen hat, oder None), wird nur gespeichert, wenn
        inzwischen niemand anderes gespeichert hat. Zwei Personen am selben Foto überschreiben sich so nicht still."""
        with self.schloss:
            f = self.foto(daten.get("name"))
            alt = self.label(f)
            objekte = objekte_pruefen(linienumriss_ergaenzen(daten.get("objekte"), (alt or {}).get("objekte", [])),
                                      kl.aktive_ids(self.klassen()), von)
            if "stand" in daten:
                if (alt or {}).get("zeit") != daten["stand"]:
                    wer = f" von {alt['von']}" if alt and alt.get("von") else ""
                    raise ValueError(f"Inzwischen{wer} gespeichert ({(alt or {}).get('zeit', '')[11:16]}). "
                                     "Seite neu laden, dann weiter.")
            zeit = datetime.now().isoformat(timespec="seconds")
            herkunft_setzen((alt or {}).get("objekte", []), objekte, von or "mac")
            neu = {"foto": f["datei"], "zuschnitt": f["plan"].get("zuschnitt"), "zeit": zeit, "objekte": objekte}
            if von:
                neu["von"] = von
            schreiben(self.label_pfad(f), neu)
            verlauf_anhaengen(self.label_pfad(f), {"zeit": zeit, "von": von or "mac", **{k: neu[k] for k in
                                                   ("zuschnitt", "objekte")}})
        return {"zeit": zeit}

    def umgebung(self) -> Path:
        if not self.python.exists():
            raise ValueError(f"Trainings-Umgebung fehlt: {self.python}")
        return self.python

    def zuschnitt(self, name: str, klein: bool = False) -> Path:
        """Zugeschnittenes JPG, beim ersten Aufruf erzeugt. Das Original bleibt unberührt."""
        f = self.foto(name)
        ziel = self.ordner / f["balken"] / "zuschnitt" / f"{name}.jpg"
        kl = ziel.with_name(f"{name}_k.jpg")
        merk = ziel.with_name(f"{name}.zuschnitt")       # mit welchem Zuschnitt die Dateien entstanden
        soll = json.dumps(f["plan"].get("zuschnitt"))
        with self.schneiden_schloss:
            quelle = self.ordner / f["balken"] / f["datei"]
            da = ziel.exists() and kl.exists()
            if not da or quelle.exists() and not (merk.exists() and merk.read_text(encoding="utf-8") == soll):
                ziel.parent.mkdir(exist_ok=True)
                kopie = ziel.with_name(f"{name}_h.jpg")
                try:
                    if quelle.suffix == ".heic" and shutil.which("sips"):   # Mac; der Server liest HEIC mit pillow-heif
                        subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "100", str(quelle),
                                        "--out", str(kopie)], check=True, capture_output=True, timeout=120)
                        quelle = kopie
                    subprocess.run([str(self.umgebung()), str(HIER / "bilder.py"), "schneiden", str(quelle), str(ziel),
                                    str(kl), soll], check=True, capture_output=True, timeout=120)
                    merk.write_text(soll, encoding="utf-8")
                except (OSError, subprocess.SubprocessError) as e:
                    text = (getattr(e, "stderr", b"") or b"").decode("utf-8", "replace").strip().splitlines()
                    print(f"Zuschnitt {name}: {text or e}", file=sys.stderr)
                    raise ValueError(f"Zuschnitt ging nicht: {text[-1] if text else e}") from e
                finally:
                    kopie.unlink(missing_ok=True)
        return kl if klein else ziel

    # ------------------------------------------------------ Körper
    def koerper(self, kennung) -> dict:
        """3D-Körper eines Balkens (koerper.py in der Trainings-.venv). Neu gerechnet, wenn Maße oder Fotos neuer sind
        als der letzte Körper. Antwort: koerper.json und "stand" (ändert sich mit jeder neuen Rechnung)."""
        if kennung not in self.ids():
            raise ValueError("Diesen Balken gibt es nicht.")
        b = self.lesen(kennung)
        if b.get("einzeln"):
            raise ValueError("Einzelaufnahmen haben keinen Körper.")
        namen = [f["name"] for f in fotos(b)]
        if not namen:
            raise ValueError("Noch keine Fotos.")
        for n in namen:
            self.zuschnitt(n)
        ordner = self.ordner / kennung
        ziel = ordner / "koerper" / "koerper.json"
        with self.koerper_schloss:
            if koerper_veraltet(ordner, namen):
                try:
                    subprocess.run([str(self.umgebung()), str(HIER / "koerper.py"), str(ordner)], check=True,
                                   capture_output=True, timeout=600)
                except (OSError, subprocess.SubprocessError) as e:
                    text = (getattr(e, "stderr", b"") or b"").decode("utf-8", "replace").strip().splitlines()
                    print(f"Körper {kennung}: {text or e}", file=sys.stderr)
                    raise ValueError(f"Körper ging nicht: {text[-1] if text else e}") from e
            daten = json.loads(ziel.read_text(encoding="utf-8"))
            daten["stand"] = ziel.stat().st_mtime_ns
        # Echte Form (form.py) aus Handmaßen und Fotowerten, bei jeder Anfrage aus dem aktuellen balken.json
        if all(b.get(f) for f in ("laenge_mm", "breite_mm", "hoehe_mm")):
            daten["form"] = fo.form(b, daten)
        # Fehlstellen bei jeder Anfrage frisch aus den Labels (ändern sich ohne neuen Körper)
        daten["fehlstellen"] = kla.fehlstellen(daten, {f["name"]: (lb or {}).get("objekte") if (lb := self.label(f)) else None
                                                       for f in fotos(b)})
        return daten

    # ------------------------------------------------------ Training
    def teile(self) -> dict:
        p = self.ordner / "teile.json"
        alt = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
        ids = self.ids()
        neu = vorschlag(alt, ids, {i for i in ids if i not in alt and self.lesen(i).get("einzeln")})
        if neu != alt:
            schreiben(p, neu)
        return neu

    def teil_setzen(self, daten: dict) -> dict:
        with self.schloss:
            teile, i, t = self.teile(), daten.get("balken"), daten.get("teil")
            if i not in teile or t not in TEILE:
                raise ValueError("Unbekannter Balken oder Teil.")
            if teile[i]["fest"]:
                raise ValueError("Mit diesem Balken wurde schon trainiert, sein Teil bleibt.")
            if t == "raus" and teile[i]["teil"] != "raus":
                teile[i]["vorher"] = teile[i]["teil"]   # Zurückholen in der Galerie legt ihn wieder dorthin
            teile[i]["teil"] = t
            schreiben(self.ordner / "teile.json", teile)
            return self.stand()

    def galerie(self) -> list[dict]:
        """Alle Balken für die Galerie, neueste zuerst: Maße, Teil, Fotos je Seite, Vorschaufoto, Labelstand und,
        wenn schon gerechnet, die größte Maßabweichung des Körpers (ohne ihn dafür zu rechnen)."""
        with self.schloss:
            teile, ergebnis = self.teile(), []
            for i in reversed(self.ids()):
                b = self.lesen(i)
                alle_fs, fs = fotos(b), self.gezeigt(b)
                je_seite = {n: sum(f["seite"] == n for f in alle_fs) for n in ("1", "2", "3", "4")}
                abw, stand, alt, gruende = None, None, False, {}
                k = self.ordner / i / "koerper" / "koerper.json"
                if k.exists():
                    stand = k.stat().st_mtime_ns
                    alt = koerper_veraltet(self.ordner / i, [f["name"] for f in alle_fs])
                    seiten = json.loads(k.read_text(encoding="utf-8"))["seiten"]
                    gruende = {n: s["grund"] for n, s in seiten.items() if s.get("grund")}
                    werte = [abs(x) for n, s in seiten.items() if n not in gruende
                             for x in s["abweichung_prozent"].values() if x is not None]
                    abw = max(werte, default=None)
                ergebnis.append({"id": i, "laenge_mm": b["laenge_mm"], "breite_mm": b["breite_mm"],
                                 "hoehe_mm": b["hoehe_mm"], "holzart": b.get("holzart", ""), "name": b.get("name", ""), "einzeln": bool(b.get("einzeln")), **teile[i],
                                 "seiten": je_seite, "bild": fs[0]["name"] if fs else None, "fotos": len(fs),
                                 "ausgeblendet": len(alle_fs) - len(fs),
                                 "fertig": sum(self.fertig_gemerkt(f) for f in fs), "abweichung": abw, "koerper": stand,
                                 "weg": sorted(gruende), "gruende": gruende,
                                 "koerper_alt": alt})
            return ergebnis

    def fertig(self, f: dict) -> bool:
        """Alle Objekte bestätigt. Ein Vorlabel, an dem noch kein Mensch etwas bestätigt hat, ist nie fertig, auch
        leer nicht (sonst lernt das Training aus nie angesehenen Fotos, dass dort nichts ist; Jan 30.11.2026).
        Leer bestätigen heißt: in Labeln speichern (dann ist "von" die Person)."""
        x = self.label(f)
        if x is None or (x.get("von") == "vorlabel" and not any(o.get("ok") for o in x["objekte"])):
            return False
        return all(o["ok"] for o in x["objekte"])

    def fertig_gemerkt(self, f: dict) -> bool:
        """fertig, gemerkt je Stand der Labeldatei: die Galerie liest nicht bei jedem Aufruf alle Labels neu."""
        pfad = self.label_pfad(f)
        try:
            st = pfad.stat()
        except FileNotFoundError:
            return False
        stand = (st.st_mtime_ns, st.st_size)
        if (gemerkt := self._fertig.get(pfad)) and gemerkt[0] == stand:
            return gemerkt[1]
        ergebnis = self.fertig(f)
        self._fertig[pfad] = (stand, ergebnis)
        return ergebnis

    def startmodell(self) -> str:
        eigen = self.wurzel / "runs" / "segment" / "kodytek-seg1-n1280" / "weights" / "best.pt"
        return str(eigen) if eigen.exists() else "yolo11n-seg.pt"

    def startpfad(self, start: str | None) -> str:
        """Gewähltes Startmodell -> Pfad für yolo: Grundmodell (yolo11n-seg ...) oder eigener Lauf mit best.pt
        (weitertrainieren). Ohne Wahl wie bisher (Kodytek, wenn da)."""
        if not start:
            return self.startmodell()
        if start in mo.GRUNDMODELLE:
            return mo.GRUNDMODELLE[start]
        pt = self.wurzel / "runs" / "segment" / str(start) / "weights" / "best.pt"
        if not re.fullmatch(r"[\w.-]+", str(start)) or not pt.exists():
            raise ValueError("Unbekanntes Startmodell.")
        return str(pt)

    def stand(self) -> dict:
        with self.schloss:
            teile, balken, fertige = self.teile(), [], []
            for i in self.ids():
                fs = self.gezeigt(self.lesen(i))
                ok = [f for f in fs if self.fertig(f)]
                fertige += [{**f, "objekte": len(self.label(f)["objekte"])} for f in ok]
                balken.append({"id": i, "fotos": len(fs), "fertig": len(ok), **teile[i],
                               "objekte": sum(len(self.label(f)["objekte"]) for f in ok)})
            teil, art = pruefung(teile, fertige)
            lauf = None
            if self.lauf:
                z = epochen_gelesen(Path(self.lauf["ordner"]) / "results.csv")
                lauf = {**self.lauf, "epoche": len(z), "werte": [
                    {k: float(x[s]) for k, s in (("map", "metrics/mAP50(M)"), ("verlust", "train/seg_loss")) if s in x}
                    for x in z]}
            altholz = {"art": art, "fertig": sum(teile[f["balken"]]["teil"] not in NICHT_IM_LAUF for f in fertige),
                       **{t: sum(x == t for x in teil.values()) for t in ("train", "val")}}
            return {"balken": balken, "saetze": self.saetze(), "altholz": altholz, "lauf": lauf, "epochen": EPOCHEN,
                    "ergebnis": self.ergebnis(),
                    "modell": "Kodytek" if "kodytek" in self.startmodell() else "yolo11n-seg"}

    def ergebnis(self) -> dict | None:
        """Ergebnis des fertigen Laufs, nach einem Neustart des Programms das des letzten Laufs auf der Platte."""
        if self.lauf:
            name = self.lauf["name"] if self.lauf["status"] == "fertig" else None
        else:
            nummern = [int(p.name[8:]) for p in (self.wurzel / "runs" / "segment").glob("altholz-*")
                       if re.fullmatch(r"altholz-\d+", p.name)]
            name = f"altholz-{max(nummern)}" if nummern else None
        if not name:
            return None
        log, lauf = self.ordner / f"{name}.log", self.wurzel / "runs" / "segment" / name
        stempel = (name, log.stat().st_mtime_ns if log.exists() else 0)
        if self._ergebnis[0] != stempel:
            e = ergebnis_gelesen(lauf, log, self.wurzel / "datensaetze" / name / "bericht.json",
                                 self.ordner / f"{name}-altholz.log", self.namen())
            plan = self.ordner / f"{name}.json"
            if e:
                e["name"] = name
                e["saetze"] = json.loads(plan.read_text(encoding="utf-8")).get("saetze", []) if plan.exists() else []
                e["gewichte"] = str(lauf / "weights" / "best.pt")
            self._ergebnis = (stempel, e)
        return self._ergebnis[1]

    def starten(self, daten: dict) -> dict:
        with self.schloss:
            if self.lauf and self.lauf["status"] in LAUFEND:
                raise ValueError("Es läuft schon ein Training.")
            if self.vlauf and self.vlauf["status"] in VLAUFEND:
                raise ValueError("Es läuft gerade ein Vorlabeln.")
            startpfad = self.startpfad(daten.get("start"))
            epochen = daten.get("epochen", EPOCHEN)
            if epochen not in EPOCHEN_WAHL:
                raise ValueError("Unbekannte Dauer.")
            wahl = daten.get("saetze", ["altholz"])
            bekannt = {"altholz", *(x["id"] for x in self.saetze())}
            if not isinstance(wahl, list) or not wahl or not all(isinstance(x, str) and x in bekannt for x in wahl):
                raise ValueError("Keinen oder einen unbekannten Datensatz gewählt.")
            teile = self.teile()
            fertige = [f for f in self.alle() if self.fertig(f)] if "altholz" in wahl else []
            fertige = [{**f, "objekte": len(self.label(f)["objekte"])} for f in fertige
                       if teile[f["balken"]]["teil"] not in NICHT_IM_LAUF]
            if "altholz" in wahl and not fertige:
                raise ValueError("Noch kein Foto fertig gelabelt." if len(wahl) == 1 else
                                 "Altholz hat noch kein fertig gelabeltes Foto für Training oder Prüfung.")
            if wahl == ["altholz"] and not any(f["objekte"] for f in fertige):
                raise ValueError("Auf den fertigen Fotos ist kein Objekt gezeichnet.")
            teil, art = pruefung(teile, fertige)
            if "altholz" in wahl and art is None:
                raise ValueError("Für die Prüfung fehlt ein zweites fertig gelabeltes Foto.")
            kod = self.kodytek() if "kodytek" in wahl else []
            fremd = [o for o in self.fremde() if o.name in wahl]
            vorhanden = (set(teil.values()) | {f["teil"] for f in kod}
                         | {t for o in fremd for t in ("train", "val") if self.zahl(o, t)})
            if not {"train", "val"} <= vorhanden:
                raise ValueError("Die gewählten Datensätze haben keine Bilder für Training und Prüfung.")
            if any(not Path(f["datei"]).exists() for f in kod):
                raise ValueError("Bilder der Kodytek-Auswahl fehlen.")
            self.umgebung()
            if not self.yolo.exists():
                raise ValueError(f"yolo fehlt: {self.yolo}")
            namen = [p.name for o in ("datensaetze", "runs/segment") for p in (self.wurzel / o).glob("altholz-*")]
            nummern = [int(n[8:]) for n in namen if re.fullmatch(r"altholz-\d+", n)]
            name = f"altholz-{max([0, *nummern]) + 1}"
            auftrag = {"ziel": str(self.wurzel / "datensaetze" / name), "pruefung": art, "klassen": self.namen(), "bilder": [
                {"name": f["name"], "balken": f["balken"], "teil": teil[(f["balken"], f["name"])],
                 "bild": str(self.ordner / f["balken"] / "zuschnitt" / f"{f['name']}.jpg"),
                 "objekte": self.label(f)["objekte"]} for f in fertige]}
            auftrag["ganze"] = [
                {"name": f["name"], "teil": f["teil"], "bild": f["datei"], "label": sa.zeilen_aus(self.label(f)["objekte"])
                 if self.fertig(f) else self.original(f)} for f in kod]
            # Bilder der Auswahl stehen schon mit (korrigiertem) Label im Lauf, also nicht doppelt aus dem Gesamtsatz
            doppelt = {f["name"][8:] for f in kod}
            auftrag["dazu"] = {t: [str(b) for o in fremd for b in sa.bilder_in(o, t) if b.stem not in doppelt]
                               for t in ("train", "val")}
            auftrag["saetze"] = wahl
            # Härtetest: fertige Fotos der Balken "Nur Test", nie im Training; jedes Modell wird zusätzlich darauf
            # geprüft, damit Modelle vergleichbar sind (Modellregister)
            if "altholz" in wahl:
                auftrag["bilder"] += [
                    {"name": f["name"], "balken": f["balken"], "teil": "test",
                     "bild": str(self.ordner / f["balken"] / "zuschnitt" / f"{f['name']}.jpg"),
                     "objekte": self.label(f)["objekte"]}
                    for f in self.alle() if teile[f["balken"]]["teil"] == "test" and self.fertig(f)]
            auftrag["start"], auftrag["epochen"], auftrag["geduld"] = startpfad, epochen, EPOCHEN_WAHL[epochen]
            self.lauf = {"name": name, "status": "bauen", "pruefung": art, "fehler": "", "epochen": epochen,
                         "ordner": str(self.wurzel / "runs" / "segment" / name)}
            if art == "balken":                 # Aufteilung nach Balken bleibt ab jetzt, damit Läufe vergleichbar sind
                for i in {f["balken"] for f in fertige}:
                    teile[i]["fest"] = True
                schreiben(self.ordner / "teile.json", teile)
            threading.Thread(target=self._laufen, args=(auftrag, self.lauf), daemon=True).start()
            return self.stand()

    def _laufen(self, auftrag: dict, lauf: dict) -> None:
        logdatei = self.ordner / f"{lauf['name']}.log"
        try:
            for b in auftrag["bilder"]:
                self.zuschnitt(b["name"])
            plan = self.ordner / f"{lauf['name']}.json"
            schreiben(plan, auftrag)
            with logdatei.open("w", encoding="utf-8") as log:
                subprocess.run([str(self.python), str(HIER / "bilder.py"), "bauen", str(plan)], check=True, stdout=log,
                               stderr=subprocess.STDOUT, cwd=self.wurzel, timeout=1800)
                befehl = [str(self.yolo), "segment", "train", f"data={auftrag['ziel']}/data.yaml",
                          f"model={auftrag.get('start') or self.startmodell()}",
                          f"epochs={auftrag.get('epochen', EPOCHEN)}", "imgsz=1280", "batch=2", "workers=2",
                          "device=mps", f"project={self.wurzel / 'runs' / 'segment'}", f"name={lauf['name']}"]
                if auftrag.get("geduld"):
                    befehl.append(f"patience={auftrag['geduld']}")
                ende = self._prozess(lauf, "training", befehl, log)
            with self.schloss:
                if lauf["status"] == "training" and ende:
                    lauf["status"], lauf["fehler"] = "fehler", self._letzte_zeile(logdatei)
            mischung = Path(auftrag["ziel"]) / "altholz.yaml"
            if ende == 0 and mischung.exists():
                # Die Prüfzahl von ultralytics mischt Altholz mit Kodytek: best.pt noch einmal nur auf Altholz prüfen
                pruef_log = self.ordner / f"{lauf['name']}-altholz.log"
                lauf_ordner = Path(lauf["ordner"])
                befehl = [str(self.yolo), "segment", "val", f"data={mischung}",
                          f"model={lauf_ordner / 'weights' / 'best.pt'}", "imgsz=1280", "batch=2", "workers=2",
                          "device=mps", f"project={lauf_ordner}", "name=pruefung-altholz", "exist_ok=True"]
                with pruef_log.open("w", encoding="utf-8") as log:
                    ende_pruef = self._prozess(lauf, "pruefen", befehl, log)
                if ende_pruef:
                    print(f"Lauf {lauf['name']}: Altholz-Prüfung Code {ende_pruef}", file=sys.stderr)
                    with self.schloss:
                        lauf["fehler"] = f"Altholz-Prüfung ging nicht: {self._letzte_zeile(pruef_log)}"
            haerte = Path(auftrag["ziel"]) / "haerte.yaml"
            if ende == 0 and haerte.exists() and lauf["status"] != "abgebrochen":
                lauf_ordner = Path(lauf["ordner"])
                befehl = [str(self.yolo), "segment", "val", f"data={haerte}",
                          f"model={lauf_ordner / 'weights' / 'best.pt'}", "imgsz=1280", "batch=2", "workers=2",
                          "device=mps", f"project={lauf_ordner}", "name=haerte", "exist_ok=True"]
                h_log = self.ordner / f"{lauf['name']}-haerte.log"
                with h_log.open("w", encoding="utf-8") as log:
                    if self._prozess(lauf, "haerte", befehl, log):
                        with self.schloss:
                            lauf["fehler"] = f"Härtetest ging nicht: {self._letzte_zeile(h_log)}"
            with self.schloss:
                if lauf["status"] in ("training", "pruefen", "haerte"):
                    lauf["status"] = "fertig"
        except (OSError, ValueError, subprocess.SubprocessError) as e:
            print(f"Lauf {lauf['name']}: {e}", file=sys.stderr)
            with self.schloss:
                lauf["status"], lauf["fehler"] = "fehler", self._letzte_zeile(logdatei) or str(e)

    def _prozess(self, lauf: dict, status: str, befehl: list[str], log) -> int | None:
        """yolo als eigener Prozess (abbrechbar, Mac bleibt wach). None, wenn vorher abgebrochen."""
        if shutil.which("caffeinate"):
            befehl = ["caffeinate", "-i", *befehl]
        with self.schloss:
            if lauf["status"] == "abgebrochen":
                return None
            lauf["status"] = status
            self.prozess = subprocess.Popen(befehl, stdout=log, stderr=subprocess.STDOUT, cwd=self.wurzel,
                                            start_new_session=True)
        return self.prozess.wait()

    @staticmethod
    def _letzte_zeile(pfad: Path) -> str:
        zeilen = pfad.read_text(encoding="utf-8", errors="replace").strip().splitlines() if pfad.exists() else []
        return zeilen[-1][-300:] if zeilen else ""

    def abbrechen(self, daten: dict) -> dict:
        with self.schloss:
            if not self.lauf or self.lauf["status"] not in LAUFEND:
                raise ValueError("Es läuft kein Training.")
            self.lauf["status"] = "abgebrochen"
            if self.prozess and self.prozess.poll() is None:
                os.killpg(self.prozess.pid, 15)
            return self.stand()

    # ------------------------------------------------------ Modellregister und Datenüberblick (aufnahme/modelle.py)
    def daten(self) -> dict:
        """Daten heute für die Trainingsseite: je Balken Teil, Fotos, fertige und offene Fotos, Objekte je Klasse;
        Summen, Prüfliste zur Aufteilung, Vorschlag; jetzt = Fingerabdruck jedes fertigen Fotos (Vergleich mit den
        Modellen). Fertig heißt von einem Menschen bestätigt (Kette.fertig)."""
        with self.schloss:
            teile, balken, jetzt = self.teile(), [], {}
            for i in self.ids():
                t = teile[i]
                objekte: dict[int, int] = {}
                fertig = offen = 0
                for f in self.gezeigt(self.lesen(i)):
                    ok, zahl, fa = self._foto_kurz(f)
                    if not ok:
                        offen += 1
                        continue
                    fertig += 1
                    for kk, n in zahl.items():
                        objekte[kk] = objekte.get(kk, 0) + n
                    if t["teil"] != "raus":
                        jetzt[f["name"]] = {"balken": i, "teil": t["teil"], "fa": fa}
                balken.append({"id": i, "teil": t["teil"], "fest": t["fest"], "fertig": fertig, "offen": offen,
                               "objekte": objekte})
            k = self.klassen()
            namen = {x["id"]: x["name"] for x in k["klassen"]}
            haerte = mo.menge([n for n, f in jetzt.items() if f["teil"] == "test"])
            return {"balken": balken, "summen": mo.summen(balken), "hinweise": mo.hinweise(balken, namen),
                    "vorschlag": mo.vorschlag(balken), "haerte_id": haerte["id"] if haerte else None,
                    "klassen": [{"id": x["id"], "schluessel": x["schluessel"], "name": x["name"]} for x in k["klassen"]],
                    "jetzt": jetzt}

    def _foto_kurz(self, f: dict) -> tuple[bool, dict, str | None]:
        """(fertig, Objekte je Klasse, Fingerabdruck) eines Fotos, gemerkt bis sich Label oder Zuschnitt ändern."""
        p = self.label_pfad(f)
        stempel = (p.stat().st_mtime_ns if p.exists() else 0, json.dumps((f.get("plan") or {}).get("zuschnitt")))
        alt = self._kurz.get(p)
        if alt and alt[0] == stempel:
            return alt[1]
        ok = self.fertig(f)
        x = self.label(f) if ok else None
        zahl: dict[int, int] = {}
        for o in (x or {}).get("objekte", []):
            zahl[o["k"]] = zahl.get(o["k"], 0) + 1
        wert = (ok, zahl, mo.fingerabdruck(x["objekte"]) if x else None)
        self._kurz[p] = (stempel, wert)
        return wert

    def _verlauf_von(self, foto: str) -> list[dict]:
        """Gespeicherte Stände eines Fotos, auf den heutigen Zuschnitt umgerechnet (wie Kette.label)."""
        try:
            f = self.foto(foto)
        except ValueError:
            return []
        p = self.label_pfad(f).with_suffix(".verlauf.jsonl")
        if not p.exists():
            return []
        ergebnis = []
        for z in p.read_text(encoding="utf-8").splitlines():
            try:
                e = json.loads(z)
            except json.JSONDecodeError:
                continue
            if f.get("plan") and "zuschnitt" in e:
                e = label_umrechnen(e, f["plan"].get("zuschnitt"))
            ergebnis.append(e)
        return ergebnis

    def register(self) -> list[dict]:
        """Alle Modelle in runs/segment mit best.pt, neueste zuerst. Gelesen nur, wenn sich best.pt oder ein Log
        ändert. Läufe ohne Auftrag (kreuz-, nacht-) bekommen den Labelstand aus dem Verlauf zur Bauzeit."""
        ergebnis = []
        for pt in (self.wurzel / "runs" / "segment").glob("*/weights/best.pt"):
            lauf = pt.parents[1]
            name = lauf.name
            if self.lauf and self.lauf["name"] == name and self.lauf["status"] in LAUFEND:
                continue
            logs = [self.ordner / f"{name}.log", *sorted(self.wurzel.glob(f"datensaetze/*/plaene/{name}.log"))]
            extra = [self.ordner / f"{name}-altholz.log", self.ordner / f"{name}-haerte.log", self.ordner / f"{name}.json"]
            stempel = tuple(x.stat().st_mtime_ns if x.exists() else 0 for x in [pt, *logs, *extra])
            if self._register.get(name, (None,))[0] != stempel:
                plan = self.ordner / f"{name}.json"
                auftrag = json.loads(plan.read_text(encoding="utf-8")) if plan.exists() else None
                e = mo.eintrag(lauf, logs, auftrag, extra[0], extra[1])
                daten = mo.yaml_werte((lauf / "args.yaml").read_text(encoding="utf-8")).get("data") \
                    if (lauf / "args.yaml").exists() else None
                if not auftrag and daten and Path(daten).exists():
                    zeit = datetime.fromtimestamp(Path(daten).stat().st_mtime).isoformat(timespec="seconds")
                    mo.stand_ergaenzen(e, zeit, self._verlauf_von)
                self._register[name] = (stempel, e)
            ergebnis.append(self._register[name][1])
        return sorted(ergebnis, key=lambda e: -(e["zeit"] or 0))

    # ------------------------------------------------------ Vorlabeln (docs/plan-vorlabeln.md)
    def modelle(self) -> list[dict]:
        """Läufe in runs/segment mit weights/best.pt: Name, Zeit, Altholz-Prüfzahl (Masken-mAP50-95 auf Altholz) oder
        None. Gelesen nur, wenn sich best.pt oder das Log ändert."""
        ergebnis = []
        for pt in sorted((self.wurzel / "runs" / "segment").glob("*/weights/best.pt")):
            name, lauf = pt.parents[1].name, pt.parents[1]
            if not vl.NAME.fullmatch(name):
                continue
            log = self.ordner / f"{name}.log"
            stempel = (pt.stat().st_mtime_ns, log.stat().st_mtime_ns if log.exists() else 0)
            if self._modelle.get(name, (None,))[0] != stempel:
                zahl = None
                if re.fullmatch(r"altholz-\d+", name):
                    e = ergebnis_gelesen(lauf, log, self.wurzel / "datensaetze" / name / "bericht.json",
                                         self.ordner / f"{name}-altholz.log", self.namen())
                    plan = self.ordner / f"{name}.json"
                    saetze = json.loads(plan.read_text(encoding="utf-8")).get("saetze", []) if plan.exists() else []
                    if e and not e["probe"]:
                        if e["altholz"]:
                            zahl = e["altholz"]["gesamt"]["maske"]["map"]
                        elif saetze == ["altholz"]:
                            zahl = e["gesamt"]["maske"]["map"]
                self._modelle[name] = (stempel, {"name": name, "zahl": zahl, "zeit": stempel[0]})
            ergebnis.append(self._modelle[name][1])
        return ergebnis

    def modell_namen(self, name: str) -> dict[int, str]:
        """Klassennamen eines Modells: bei altholz-N aus dem Lauf (aufnahmen/altholz-N.json), sonst aus der data.yaml,
        die in args.yaml steht."""
        plan = self.ordner / f"{name}.json"
        if re.fullmatch(r"altholz-\d+", name) and plan.exists():
            return dict(enumerate(json.loads(plan.read_text(encoding="utf-8"))["klassen"]))
        daten = args_gelesen(self.wurzel / "runs" / "segment" / name / "args.yaml").get("data")
        if daten:
            pfad = Path(daten) if Path(daten).is_absolute() else self.wurzel / daten
            if pfad.exists():
                return vl.namen_aus_yaml(pfad.read_text(encoding="utf-8"))
        raise ValueError(f"Klassen des Modells {name} nicht gefunden (data.yaml).")

    def vorlabeln_stand(self, fern: bool = False) -> dict:
        """Für die Seite: Modelle, gewähltes Modell, Teile, laufender oder letzter Lauf. fern (Server fragt): mit den
        Ergebnissen fertiger Balken, bis der Server sie abholt."""
        with self.schloss:
            modelle = self.modelle()
            lauf = None
            if self.vlauf:
                lauf = {k: v for k, v in self.vlauf.items() if k != "balken"}
                lauf["balken"] = {}
                for b, e in self.vlauf["balken"].items():
                    x = {k: v for k, v in e.items() if k not in ("ergebnis", "log", "fotos") or (k == "ergebnis" and fern)}
                    if e["status"] == "rechnen" and e.get("log"):
                        log = Path(e["log"])
                        if (f := vl.fortschritt(log.read_text(encoding="utf-8", errors="replace") if log.exists() else "")):
                            x["n"], x["m"] = f
                    lauf["balken"][b] = x
            return {"mac": True, "modell": vl.modell_wahl(modelle), "modelle": [m["name"] for m in modelle],
                    "teile": {i: t["teil"] for i, t in self.teile().items()}, "lauf": lauf,
                    "vorgelabelt": self.vorgelabelt(),
                    "training": bool(self.lauf and self.lauf["status"] in LAUFEND)}

    def vorlabeln_starten(self, daten: dict, fern: bool = False, abgleich=None) -> dict:
        """Lauf anlegen und im Hintergrund rechnen. daten: balken (Liste IDs), fotos (Namen, leer = alle), modell
        (leer = Wahl). Prüf- und Testbalken werden auch vorgelabelt (Jan 28.11.2026: Hilfe fürs Labeln)."""
        balken, namen = daten.get("balken"), daten.get("fotos") or []
        if not isinstance(balken, list) or not 1 <= len(balken) <= 200 or not all(
                isinstance(b, str) and re.fullmatch(r"B\d{3,6}", b) for b in balken):
            raise ValueError("Welche Balken?")
        if not isinstance(namen, list) or len(namen) > 2000 or not all(isinstance(n, str) for n in namen):
            raise ValueError("Welche Fotos?")
        with self.schloss:
            if self.lauf and self.lauf["status"] in LAUFEND:
                raise ValueError("Es läuft gerade ein Training.")
            if self.vlauf and (self.vlauf["status"] in VLAUFEND or any(
                    "ergebnis" in e for e in self.vlauf["balken"].values())):
                raise ValueError("Es läuft schon ein Vorlabeln.")
            einst = vl.einstellungen_pruefen(daten, kl.aktive_ids(self.klassen()))
            modelle = [m["name"] for m in self.modelle()]
            modell = daten.get("modell") or vl.modell_wahl(self.modelle())
            if not modell or modell not in modelle:
                raise ValueError("Kein Modell auf dem Mac (runs/segment/*/weights/best.pt).")
            self.umgebung()
            if not self.yolo.exists():
                raise ValueError(f"yolo fehlt: {self.yolo}")
            lauf = {"id": datetime.now().strftime("%Y%m%d-%H%M%S-%f"), "modell": modell, "status": "holen",
                    "fehler": "", "fern": fern, **einst,
                    "balken": {b: {"status": "wartet", "fotos": [n for n in namen if n.startswith(b + "_")]}
                               for b in dict.fromkeys(balken)}}
            self.vlauf = lauf
            threading.Thread(target=self._vorlabeln, args=(lauf, abgleich), daemon=True).start()
            return self.vorlabeln_stand(fern)

    def _vorlabeln(self, lauf: dict, abgleich) -> None:
        arbeit = self.wurzel / "vorlabeln" / lauf["id"]
        try:
            if abgleich:
                abgleich()                    # Fotos und balken.json vom Server (rsync), wie vor dem Training
            with self.schloss:
                if lauf["status"] == "abgebrochen":
                    return
                lauf["status"] = "rechnen"
                ids = set(self.ids())
            zuordnung = vl.zuordnung_fuer(vl.zuordnung(self.modell_namen(lauf["modell"]), self.klassen()),
                                          lauf.get("klassen"))
            if not zuordnung:
                raise ValueError(f"Keine gewählte Klasse kennt {lauf['modell']} (klassen.json).")
            pt = self.wurzel / "runs" / "segment" / lauf["modell"] / "weights" / "best.pt"
            for b, e in lauf["balken"].items():
                if lauf["status"] == "abgebrochen":
                    break
                if b not in ids:
                    e["status"], e["fehler"] = "fehler", "Diesen Balken gibt es auf dem Mac nicht."
                    continue
                try:
                    self.koerper(b)            # Auswahl fürs Labeln aktuell (leere und doppelte Fotos weg)
                except ValueError as x:
                    print(f"Vorlabeln {b}: Körper fehlt, alle Fotos: {x}", file=sys.stderr)
                fs = [f for f in self.gezeigt(self.lesen(b)) if not e["fotos"] or f["name"] in e["fotos"]]
                if not fs:
                    e["status"] = "leer"
                    continue
                try:
                    e["status"] = "rechnen"
                    ergebnis = self._vorhersagen(b, fs, pt, lauf, e, arbeit / b, zuordnung)
                except (OSError, ValueError, subprocess.SubprocessError) as x:
                    print(f"Vorlabeln {b}: {x}", file=sys.stderr)
                    e["status"], e["fehler"] = "fehler", str(x)[-300:]
                    continue
                if lauf["fern"]:
                    e["ergebnis"] = ergebnis           # holt der Server ab (vorlabeln_ab)
                    e["ausgeblendet"] = self.ausgeblendet(b)
                else:
                    e["neu"] = self.vorlabel_einfuegen(ergebnis, "vorlabel", lauf.get("klassen"))["neu"]
                e["status"] = "fertig"
            with self.schloss:
                if lauf["status"] != "abgebrochen":
                    lauf["status"] = "fertig"
        except (OSError, ValueError, subprocess.SubprocessError) as x:
            print(f"Vorlabeln: {x}", file=sys.stderr)
            with self.schloss:
                lauf["status"], lauf["fehler"] = "fehler", str(x)[-300:]
        finally:
            shutil.rmtree(arbeit, ignore_errors=True)

    def _vorhersagen(self, balken: str, fs: list[dict], pt: Path, lauf: dict, e: dict, arbeit: Path,
                     zuordnung: dict) -> dict:
        """Zuschnitte kacheln (bilder.py), yolo segment predict als eigener Prozess, Kacheln zurück aufs Foto."""
        bilder = [self.zuschnitt(f["name"]) for f in fs]
        quelle = arbeit / "kacheln"
        r = subprocess.run([str(self.python), str(HIER / "bilder.py"), "kacheln", str(quelle), *map(str, bilder)],
                           capture_output=True, text=True, timeout=1800)
        if r.returncode:
            raise ValueError(f"Kacheln ging nicht: {(r.stderr.strip().splitlines() or ['ohne Meldung'])[-1]}")
        groessen = json.loads((quelle / "groessen.json").read_text(encoding="utf-8"))
        e["log"] = str(arbeit / "predict.log")
        befehl = [str(self.yolo), "segment", "predict", f"model={pt}", f"source={quelle}", "imgsz=1280",
                  "retina_masks=True", "save_txt=True", "save_conf=True", "save=False", "device=mps",
                  f"conf={lauf.get('konf', vl.KONF)}",
                  f"project={arbeit}", "name=vorhersage", "exist_ok=True"]
        if shutil.which("caffeinate"):
            befehl = ["caffeinate", "-i", *befehl]
        with open(e["log"], "w", encoding="utf-8") as log:
            with self.schloss:
                if lauf["status"] == "abgebrochen":
                    raise ValueError("Abgebrochen.")
                self.vprozess = subprocess.Popen(befehl, stdout=log, stderr=subprocess.STDOUT, cwd=self.wurzel,
                                                 start_new_session=True)
            ende = self.vprozess.wait()
        if ende:
            raise ValueError(f"yolo predict: {self._letzte_zeile(Path(e['log']))}")
        texte = {p.stem: p.read_text(encoding="utf-8") for p in (arbeit / "vorhersage" / "labels").glob("*.txt")}
        return {f["name"]: vl.foto_objekte(f["name"], *groessen[f["name"]], texte, zuordnung, lauf["modell"],
                                           lauf.get("genau", "grob")) for f in fs}

    def vorlabeln_ab(self, daten: dict) -> dict:
        """Server hat das Ergebnis eines Balkens abgeholt: hier vergessen."""
        with self.schloss:
            if self.vlauf and self.vlauf["id"] == daten.get("lauf"):
                e = self.vlauf["balken"].get(daten.get("balken"))
                if e:
                    e.pop("ergebnis", None)
                    if isinstance(daten.get("neu"), int):
                        e["neu"] = daten["neu"]
            return {"ok": True}

    def vorlabel_einfuegen(self, ergebnis: dict, von: str, klassen: list[int] | None = None) -> dict:
        """Vorhersagen eines Balkens ({Foto: Objekte}) in die Labels, nach vorlabeln.einfuegen. Objekte werden wie
        jede Eingabe geprüft (sie kommen auf dem Server vom Mac)."""
        if not isinstance(ergebnis, dict):
            raise ValueError("Ergebnis nicht lesbar.")
        zahl = {"neu": 0, "verdeckt": 0, "ersetzt": 0, "fotos": 0}
        with self.schloss:
            ids = kl.aktive_ids(self.klassen())
            gemerkt: dict = {}
            for name, neu in ergebnis.items():
                try:
                    f = self.foto(name)
                except ValueError:
                    continue                    # Foto inzwischen verworfen
                if not isinstance(neu, list):
                    raise ValueError("Ergebnis nicht lesbar.")
                neu = objekte_pruefen([{**o, "ok": False} for o in neu if isinstance(o, dict) and o.get("k") in ids],
                                      ids)
                alt = self.label(f)
                for o in neu:
                    o["a"] = "vorlabel"         # Modell, welches steht in q
                objekte, z = vl.einfuegen((alt or {}).get("objekte", []), neu, klassen)
                for k in z:
                    zahl[k] += z[k]
                zahl["fotos"] += 1
                zeit = datetime.now().isoformat(timespec="seconds")
                schreiben(self.label_pfad(f), {"foto": f["datei"], "zuschnitt": f["plan"].get("zuschnitt"),
                                               "zeit": zeit, "objekte": objekte, "von": von})
                verlauf_anhaengen(self.label_pfad(f), {"zeit": zeit, "von": von, "zuschnitt":
                                                       f["plan"].get("zuschnitt"), "objekte": objekte})
                gemerkt.setdefault(f["balken"], {})[f["name"]] = {"zeit": zeit, "q": next(
                    (o["q"] for o in neu if o.get("q")), None)}
            for b, neu_b in gemerkt.items():
                schreiben(self.ordner / b / "vorgelabelt.json", self._vorgelabelt(b) | neu_b)
        return zahl

    def _vorgelabelt(self, balken: str) -> dict:
        """Fotos eines Balkens, die schon vorgelabelt wurden: {Foto: {zeit, q}} aus <Balken>/vorgelabelt.json (Felix
        29.11.2026: Zeichen verschwand nach dem Lauf, Balken doppelt vorgelabelt). Fehlt die Datei (Läufe von vorher),
        einmal aus den Labels: Objekte, die ein Vorlabel angelegt hat."""
        p = self.ordner / balken / "vorgelabelt.json"
        if p.exists():
            try:
                d = json.loads(p.read_text(encoding="utf-8"))
                return d if isinstance(d, dict) else {}
            except (OSError, json.JSONDecodeError):
                return {}
        d = {}
        for f in fotos(self.lesen(balken)):
            x = self.label(f)
            if x and (x.get("von") == "vorlabel" or any(o.get("a") == "vorlabel" for o in x["objekte"])):
                d[f["name"]] = {"zeit": x.get("zeit"), "q": next((o["q"] for o in x["objekte"] if o.get("q")), None)}
        if (self.ordner / balken).is_dir():
            schreiben(p, d)
        return d

    def vorgelabelt(self) -> dict:
        """Je Balken: wie viele seiner gezeigten Fotos schon vorgelabelt sind (nur Balken mit mindestens einem)."""
        with self.schloss:
            ergebnis = {}
            for i in self.ids():
                d = self._vorgelabelt(i)
                if d and (n := sum(f["name"] in d for f in self.gezeigt(self.lesen(i)))):
                    ergebnis[i] = n
            return ergebnis

    def vorlabeln_abbrechen(self, daten: dict) -> dict:
        with self.schloss:
            if not self.vlauf or self.vlauf["status"] not in VLAUFEND:
                raise ValueError("Es läuft kein Vorlabeln.")
            self.vlauf["status"] = "abgebrochen"
            if self.vprozess and self.vprozess.poll() is None:
                os.killpg(self.vprozess.pid, 15)
            return self.vorlabeln_stand()
