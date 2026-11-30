"""Modellregister und Datenüberblick der Trainingsseite (Jan 30.11.2026). Nur Bordmittel, rein bis auf das Lesen der
Dateien, die ultralytics, bilder.py und kreuz.py schreiben.

Begriffe:
- Datenstand: welche Fotos mit welchem Labelstand (Fingerabdruck des Labels) in welchem Teil in ein Modell geflossen
  sind. Gleiches Foto mit geändertem Label ist ein anderer Stand.
- Prüfmenge: die Fotos, auf denen ein Modell bewertet wurde. Zahlen zweier Modelle sind nur auf derselben Prüfmenge
  vergleichbar; der Härtetest (Balken "Nur Test") ist die feste Prüfmenge für alle Modelle.
- Aufteilung: Balken (nie einzelne Fotos, Nachbarfotos überlappen) auf Training, Prüfung, Nur Test, Raus."""

import hashlib
import json
import re
from pathlib import Path

PRUEF_ZIEL = 0.2                    # Anteil der Objekte in der Prüfung (üblich 15 bis 25 %)
PRUEF_SPANNE = (0.1, 0.35)          # außerhalb: Hinweis
TEST_ZIEL = 0.15                    # Härtetest, wenn noch keiner da ist
LERN_MIN = 30                       # weniger Objekte im Training: Klasse ist kaum lernbar (Konzept 29.11.2026)
KACHEL = re.compile(r"_x\d{5}_y\d{5}$")
KENNZAHLEN = ("p", "r", "map50", "map")
GRUNDMODELLE = {"yolo11n-seg": "yolo11n-seg.pt", "yolo11s-seg": "yolo11s-seg.pt", "yolo11m-seg": "yolo11m-seg.pt"}


# ---------------------------------------------------------------- Fingerabdruck und Datenstand

def fingerabdruck(objekte: list[dict]) -> str:
    """Labelstand eines Fotos: Klasse und Umriss (auf 1e-4 gerundet), Reihenfolge egal. Bestätigt, Herkunft und
    Messungen zählen nicht, sie ändern das Training nicht."""
    teile = sorted(json.dumps([o["k"], [[round(w, 4) for w in q] for q in o["p"]]]) for o in objekte)
    return hashlib.sha1("\n".join(teile).encode()).hexdigest()[:12]


def foto_von(bild: str) -> str:
    """Kachelname -> Fotoname (B009_S1_001_..._x00000_y01024 -> B009_S1_001_...)."""
    return KACHEL.sub("", Path(bild).stem)


def balken_von(foto: str) -> str:
    return foto.split("_")[0]


def eigenes_foto(name: str) -> bool:
    return bool(re.match(r"B\d{3}_", name))


def stand_aus_auftrag(auftrag: dict) -> dict:
    """Datenstand eines Neurolign-Laufs aus seinem Auftrag (aufnahmen/altholz-N.json)."""
    fotos = {b["name"]: {"balken": b["balken"], "teil": b["teil"], "fa": fingerabdruck(b["objekte"]),
                         "objekte": len(b["objekte"])} for b in auftrag.get("bilder", [])}
    for b in auftrag.get("haerte", []):
        fotos[b["name"]] = {"balken": b["balken"], "teil": "test", "fa": fingerabdruck(b["objekte"]),
                            "objekte": len(b["objekte"])}
    return {"quelle": "auftrag", "fotos": fotos, "fremde": len(auftrag.get("ganze", []))
            + sum(len(x) for x in auftrag.get("dazu", {}).values())}


def stand_zur_zeit(verlauf: list[dict], zeit: str) -> dict | None:
    """Letzter gespeicherter Stand eines Fotos bis zur Zeit (ISO, Sekunden), None ohne Eintrag davor."""
    davor = [e for e in verlauf if e.get("zeit", "") <= zeit]
    return davor[-1] if davor else None


def vergleich(stand: dict, jetzt: dict) -> dict:
    """Datenstand eines Modells gegen die Daten heute. jetzt: {Foto: {balken, teil, fa}} aller fertig bestätigten Fotos
    (ohne "raus"). Ergebnis je Foto ein Zustand: gleich, geaendert (Label), teil (anderer Teil), weg (nicht mehr
    fertig, raus oder gelöscht), neu (heute fertig, nicht im Modell), unbekannt (Labelstand nicht festgehalten)."""
    zustand = {}
    for name, alt in stand.get("fotos", {}).items():
        neu = jetzt.get(name)
        if neu is None:
            zustand[name] = "weg"
        elif alt.get("fa") is None:
            zustand[name] = "unbekannt"
        elif alt["fa"] != neu["fa"]:
            zustand[name] = "geaendert"
        elif alt["teil"] != neu["teil"]:
            zustand[name] = "teil"
        else:
            zustand[name] = "gleich"
    for name in jetzt:
        if name not in zustand:
            zustand[name] = "neu"
    zahl = {z: 0 for z in ("gleich", "geaendert", "teil", "weg", "neu", "unbekannt")}
    for z in zustand.values():
        zahl[z] += 1
    return {"zahl": zahl, "fotos": zustand}


# ---------------------------------------------------------------- Lesen, was ultralytics schreibt

def tabellen(text: str) -> list[list[dict]]:
    """Alle Abschlusstabellen eines Logs in Reihenfolge (Training, danach jede `yolo segment val`). Eine Tabelle
    beginnt mit der Kopfzeile `Class Images Instances Box(P ... Mask(P ...` und hat als erste Zeile `all`. Zeilen
    zwischen den Epochen haben nur `all` und werden verworfen."""
    zeilen = re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", text).replace("\r", "\n").splitlines()
    gefunden: list[list[dict]] = []
    i = 0
    while i < len(zeilen):
        if "Class" in zeilen[i] and "Mask(P" in zeilen[i]:
            tabelle = []
            j = i + 1
            while j < len(zeilen):
                t = re.fullmatch(r"\s*(\S+)\s+(\d+)\s+(\d+)((?:\s+[\d.]+){8})\s*", zeilen[j])
                if not t:
                    if tabelle or ("Class" in zeilen[j] and "Mask(P" in zeilen[j]):
                        break
                    j += 1
                    continue
                w = [float(x) for x in t[4].split()]
                tabelle.append({"klasse": t[1], "bilder": int(t[2]), "objekte": int(t[3]),
                                "box": dict(zip(KENNZAHLEN, w[:4], strict=True)),
                                "maske": dict(zip(KENNZAHLEN, w[4:], strict=True))})
                j += 1
            if len(tabelle) >= 2 and tabelle[0]["klasse"] == "all":
                gefunden.append(tabelle)
            i = j
        else:
            i += 1
    return gefunden


def yaml_werte(text: str) -> dict:
    """Flache `schluessel: wert`-Zeilen (args.yaml, data.yaml) ohne yaml-Paket."""
    werte = {}
    for z in text.splitlines():
        if (t := re.fullmatch(r"(\w+):\s*(.*?)\s*", z)) and t[2] not in ("null", ""):
            werte[t[1]] = t[2].strip("'\"")
    return werte


def namen_aus_yaml(text: str) -> list[str]:
    namen = {int(t[1]): t[2].strip("'\"") for t in re.finditer(r"^  (\d+):\s*(.+?)\s*$", text, flags=re.M)}
    return [namen.get(i, str(i)) for i in range(max(namen) + 1)] if namen else []


def bildliste(daten_yaml: Path, schluessel: str) -> list[str]:
    """Bilder eines Teils einer data.yaml: Ordner (relativ zu path) oder .txt mit einem Pfad je Zeile."""
    if not daten_yaml.exists():
        return []
    w = yaml_werte(daten_yaml.read_text(encoding="utf-8"))
    if schluessel not in w:
        return []
    ort = Path(w[schluessel])
    if not ort.is_absolute():
        ort = Path(w.get("path", daten_yaml.parent)) / ort
    if ort.suffix == ".txt":
        return [z.strip() for z in ort.read_text(encoding="utf-8").splitlines() if z.strip()] if ort.exists() else []
    return sorted(str(p) for p in ort.glob("*") if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".bmp"))


def menge(bilder: list[str]) -> dict | None:
    """Prüfmenge aus Bildpfaden: eigene Fotos (Kacheln zusammengefasst), fremde Bilder gezählt, Kennung über die
    Fotonamen. None ohne Bilder."""
    if not bilder:
        return None
    fotos = sorted({foto_von(b) for b in bilder if eigenes_foto(foto_von(b))})
    fremde = sum(1 for b in bilder if not eigenes_foto(foto_von(b)))
    kennung = hashlib.sha1("\n".join(fotos).encode()).hexdigest()[:8] if fotos else None
    return {"id": kennung, "fotos": fotos, "balken": sorted({balken_von(f) for f in fotos}), "fremde": fremde}


def eltern_von(modell: str) -> str:
    """args.yaml model -> Name des Startmodells: eigener Lauf (…/runs/segment/<Name>/weights/x.pt) oder Grundmodell."""
    if "/weights/" in modell:
        return Path(modell).parents[1].name
    return Path(modell).stem if modell else ""


def kurve(results_csv: Path) -> list[float]:
    """Masken-mAP50-95 je Epoche (Prüfung), für die kleine Verlaufslinie."""
    if not results_csv.exists():
        return []
    zeilen = results_csv.read_text(encoding="utf-8").splitlines()
    if not zeilen:
        return []
    kopf = [k.strip() for k in zeilen[0].split(",")]
    if "metrics/mAP50-95(M)" not in kopf:
        return []
    i = kopf.index("metrics/mAP50-95(M)")
    werte = []
    for z in zeilen[1:]:
        s = z.split(",")
        try:
            werte.append(round(float(s[i]), 4))
        except (IndexError, ValueError):
            continue
    return werte


def ergebnis(tabelle: list[dict] | None) -> dict | None:
    """Abschlusstabelle -> {gesamt, klassen: {Schlüssel: {objekte, p, r, map50, map}}} (Masken)."""
    if not tabelle:
        return None
    zeile = lambda t: {"objekte": t["objekte"], "bilder": t["bilder"], **t["maske"]}  # noqa: E731
    return {"gesamt": zeile(tabelle[0]), "klassen": {t["klasse"]: zeile(t) for t in tabelle[1:]}}


def art_von(name: str) -> str:
    for vorsilbe, art in (("altholz-", "neurolign"), ("kreuz-", "kreuz"), ("nacht-", "nacht"), ("kodytek", "kodytek")):
        if name.startswith(vorsilbe):
            return art
    return "sonst"


def eintrag(lauf: Path, logs: list[Path], auftrag: dict | None, pruef_log: Path | None = None,
            haerte_log: Path | None = None) -> dict:
    """Registereintrag eines Laufs (runs/segment/<Name> mit weights/best.pt). logs: Kandidaten für das
    Trainingslog (erstes vorhandenes). Bei kreuz-/nacht-Läufen steht der Härtetest als zweite Tabelle im selben Log.
    Der Datenstand kommt aus dem Auftrag (Neurolign) oder bleibt ohne Labelstand (siehe stand_ergaenzen)."""
    name = lauf.name
    args = yaml_werte((lauf / "args.yaml").read_text(encoding="utf-8")) if (lauf / "args.yaml").exists() else {}
    log = next((p for p in logs if p.exists()), None)
    t = tabellen(log.read_text(encoding="utf-8", errors="replace")) if log else []
    pruef, haerte = (t[0] if t else None), (t[1] if len(t) > 1 else None)
    if pruef_log and pruef_log.exists():                     # Neurolign: Prüfung nur auf Altholz
        nur = tabellen(pruef_log.read_text(encoding="utf-8", errors="replace"))
        pruef = nur[-1] if nur else pruef
    if haerte_log and haerte_log.exists():
        h = tabellen(haerte_log.read_text(encoding="utf-8", errors="replace"))
        haerte = h[-1] if h else haerte
    daten = Path(args["data"]) if args.get("data") else None
    namen = namen_aus_yaml(daten.read_text(encoding="utf-8")) if daten and daten.exists() else []
    if auftrag and auftrag.get("klassen"):
        namen = auftrag["klassen"]
    pruefmenge = haertemenge = None
    if daten:
        val = bildliste(daten, "val")
        pruefmenge = menge(val)
        h_yaml = next((p for p in (daten.parent / "haerte.yaml", daten.parent.parent / "haerte.yaml") if p.exists()), None)
        if daten.name == "haerte.yaml":                      # kreuz-alle: Prüfung ist der Härtetest
            haerte, h_yaml = haerte or pruef, daten
        if h_yaml:
            haertemenge = menge(bildliste(h_yaml, "val"))
        if pruef_log and (daten.parent / "altholz.yaml").exists():
            pruefmenge = menge(bildliste(daten.parent / "altholz.yaml", "val"))
    if auftrag:
        stand = stand_aus_auftrag(auftrag)
    else:
        fotos: dict = {}
        if daten:
            for teil in ("train", "val"):
                for b in bildliste(daten, teil):
                    f = foto_von(b)
                    if eigenes_foto(f):
                        fotos.setdefault(f, {"balken": balken_von(f), "teil": teil, "fa": None})
            for f in (haertemenge or {}).get("fotos", []):
                fotos.setdefault(f, {"balken": balken_von(f), "teil": "test", "fa": None})
        stand = {"quelle": None, "fotos": fotos, "fremde": 0}
    pt = lauf / "weights" / "best.pt"
    kurve_ = kurve(lauf / "results.csv")
    return {"name": name, "art": art_von(name), "zeit": int(pt.stat().st_mtime) if pt.exists() else None,
            "eltern": eltern_von(args.get("model", "")), "epochen": int(args["epochs"]) if args.get("epochs", "").isdigit()
            else None, "geduld": args.get("patience"), "gelaufen": len(kurve_),
            "beste": kurve_.index(max(kurve_)) + 1 if kurve_ else None, "imgsz": args.get("imgsz"),
            "saetze": (auftrag or {}).get("saetze", []), "klassen": namen, "pruef": ergebnis(pruef),
            "haerte": ergebnis(haerte), "pruefmenge": pruefmenge, "haertemenge": haertemenge, "stand": stand,
            "kurve": kurve_, "baujahr": daten.parent.name if daten else None}


def stand_ergaenzen(e: dict, zeit: str | None, verlauf_von) -> dict:
    """Labelstand alter Läufe ohne Auftrag (kreuz-, nacht-) aus dem Verlauf der Labels zur Bauzeit des Datensatzes
    nachtragen. verlauf_von(Foto) -> Liste der Verlaufseinträge (je mit zeit, objekte) oder []."""
    if e["stand"]["quelle"] or not zeit:
        return e
    gefunden = 0
    for name, f in e["stand"]["fotos"].items():
        x = stand_zur_zeit(verlauf_von(name), zeit)
        if x is not None:
            f["fa"] = fingerabdruck(x["objekte"])
            gefunden += 1
    e["stand"]["quelle"] = "verlauf" if gefunden else None
    return e


# ---------------------------------------------------------------- Daten heute: Überblick, Hinweise, Vorschlag

def summen(balken: list[dict]) -> dict:
    """Objekte je Teil und Klasse (nur fertig bestätigte Fotos). balken: [{id, teil, objekte: {k: n}}]."""
    s: dict = {t: {} for t in ("train", "val", "test")}
    for b in balken:
        if b["teil"] in s:
            for k, n in b["objekte"].items():
                s[b["teil"]][k] = s[b["teil"]].get(k, 0) + n
    return s


def hinweise(balken: list[dict], namen: dict) -> list[dict]:
    """Prüfliste zur Aufteilung, je Zeile {stufe: ok|warn|info, text}. namen: Klassen-ID -> Anzeigename."""
    s = summen(balken)
    tr, va, te = (sum(s[t].values()) for t in ("train", "val", "test"))
    h = []
    anteil = va / (tr + va) if tr + va else 0
    if not va:
        h.append({"stufe": "warn", "text": "Keine Prüfung: kein Balken mit fertigen Fotos auf Prüfung"})
    else:
        lo, hi = PRUEF_SPANNE
        h.append({"stufe": "ok" if lo <= anteil <= hi else "warn",
                  "text": f"Prüfung {round(anteil * 100)} % der Objekte (Ziel um {round(PRUEF_ZIEL * 100)} %)"})
    if te:
        h.append({"stufe": "ok", "text": f"Härtetest {te} Objekte, nie im Training, gleich für alle Modelle"})
    else:
        h.append({"stufe": "warn", "text": "Kein Härtetest: Modelle sind untereinander nicht vergleichbar"})
    alle = {k for t in s.values() for k in t}
    fehlt = sorted((k for k in alle if s["train"].get(k, 0) >= 10 and not s["val"].get(k)), key=lambda k: -s["train"][k])
    if fehlt:
        h.append({"stufe": "warn", "text": "Fehlt in der Prüfung: " + ", ".join(namen.get(k, str(k)) for k in fehlt)})
    wenig = sorted((k for k in alle if 0 < s["train"].get(k, 0) < LERN_MIN), key=lambda k: -s["train"].get(k, 0))
    if wenig:
        h.append({"stufe": "info", "text": f"Unter {LERN_MIN} im Training, kaum lernbar: "
                  + ", ".join(f"{namen.get(k, str(k))} {s['train'][k]}" for k in wenig)})
    rang = {"warn": 0, "ok": 1, "info": 2}
    return sorted(h, key=lambda x: rang[x["stufe"]])


def _kosten(teile: dict[str, str], balken: dict[str, dict], teil: str, ziel: float, pool: set[str]) -> float:
    """Abweichung der Anteile von teil je Klasse vom Ziel, gewichtet mit der Objektzahl, über die Balken im pool."""
    ges: dict = {}
    drin: dict = {}
    for i in pool:
        for k, n in balken[i]["objekte"].items():
            ges[k] = ges.get(k, 0) + n
            if teile[i] == teil:
                drin[k] = drin.get(k, 0) + n
    gesamt = sum(ges.values()) or 1
    summe = sum(drin.values())
    k_ = sum(n * (drin.get(k, 0) / n - ziel) ** 2 for k, n in ges.items()) / gesamt
    return k_ + 3 * (summe / gesamt - ziel) ** 2


def _verteilen(teile: dict, balken: dict, frei: list[str], teil: str, ziel: float, pool: set[str]) -> None:
    """Gierig: Balken aus frei in teil holen oder zurücklegen, solange die Kosten sinken; dann Tausch."""
    besser = True
    while besser:
        besser = False
        jetzt = _kosten(teile, balken, teil, ziel, pool)
        for i in frei:
            alt = teile[i]
            teile[i] = "train" if alt == teil else teil
            neu = _kosten(teile, balken, teil, ziel, pool)
            if neu < jetzt - 1e-9:
                jetzt, besser = neu, True
            else:
                teile[i] = alt
        if besser:
            continue
        drin, draussen = [i for i in frei if teile[i] == teil], [i for i in frei if teile[i] != teil]
        for a in drin:
            for b in draussen:
                teile[a], teile[b] = "train", teil
                neu = _kosten(teile, balken, teil, ziel, pool)
                if neu < jetzt - 1e-9:
                    jetzt, besser = neu, True
                    break
                teile[a], teile[b] = teil, "train"
            if besser:
                break


def vorschlag(balken: list[dict]) -> dict[str, str]:
    """Aufteilung nach Balken, die je Klasse möglichst nah an PRUEF_ZIEL Prüfung liegt. Feste Balken (schon trainiert),
    Nur Test und Raus bleiben; fehlt ein Härtetest, wird zuerst einer mit etwa TEST_ZIEL gezogen. Nur Balken mit
    fertigen Objekten. Ergebnis: nur die Änderungen {Balken: Teil}."""
    b = {x["id"]: x for x in balken if x["teil"] != "raus" and sum(x["objekte"].values())}
    teile = {i: x["teil"] for i, x in b.items()}
    frei = sorted(i for i, x in b.items() if not x.get("fest") and x["teil"] in ("train", "val"))
    if not any(t == "test" for t in teile.values()) and len(frei) >= 3:
        for i in frei:
            teile[i] = "train"
        _verteilen(teile, b, frei, "test", TEST_ZIEL, set(b))
        frei = [i for i in frei if teile[i] != "test"]
    pool = {i for i in b if teile[i] in ("train", "val")}
    for i in frei:
        teile[i] = "train" if teile[i] == "val" else teile[i]
    _verteilen(teile, b, frei, "val", PRUEF_ZIEL, pool)
    return {i: t for i, t in teile.items() if t != b[i]["teil"]}


def mit_vergleich(register: list[dict], jetzt: dict) -> list[dict]:
    """Register für die Seite: je Modell der Vergleich seines Datenstands mit den Daten heute."""
    return [{**e, "vergleich": vergleich(e["stand"], jetzt)} for e in register]
