"""Vorlabel mit Claude für Fotobox-Balken auf dem Server (Jan 28.11.2026). Logik in claudelabel.py.

  .venv/bin/python vorlabel_claude.py --balken B004 B005            rechnet, schreibt data/vorlabel-claude/<Zeit>/
  .venv/bin/python vorlabel_claude.py --einfuegen data/vorlabel-claude/<Zeit>/ergebnis.json
                                                                    fügt das geprüfte Ergebnis in die Labels ein
  .venv/bin/python vorlabel_claude.py --auftrag data/vorlabel-claude/<Zeit>/
                                                                    KI-Sicht aus Neurolign (aufnahme/kisicht.py)

Ablauf: Fotos wie im Labeln gezeigt (ohne leere und doppelte), Zuschnitt aus der Vorschau (2400 px, gleicher
Zuschnitt wie am Mac, Labels sind Anteile), Bild mit Lineal in einen Lese-Ordner, je Lauf einige Fotos an Claude
(claude_lauf, nur Read in diesem Ordner, außerhalb des Repos, Konto des Agenten), Antwort prüfen, Umrisse mit opencv,
Kontrollbilder. Einfügen wie das Vorlabeln vom Mac (Kette.vorlabel_einfuegen): bestätigte und von Hand gezeichnete
Objekte bleiben, alte offene Vorlabel werden ersetzt. Zwischen den Läufen eine Pause, damit Rüdiger drankommt."""

import argparse
import json
import logging
import os
import sys
import time
from datetime import datetime
from pathlib import Path

import cv2
from PIL import Image

from agentkit import claude_lauf, einstellungen

import claudelabel as cl
from aufnahme import bilder
from aufnahme import kette as k
from aufnahme import kacheln as kc
from aufnahme import kisicht as ki
from aufnahme import klassen as kl
from aufnahme import linien

HIER = Path(__file__).resolve().parent
AGENT = "fehlstellenscan"
ORDNER = HIER / "data" / "neurolign" / "aufnahmen"
AUSGABE = HIER / "data" / "vorlabel-claude"
QUELLE = "claude"
PAUSE_S = 20
logger = logging.getLogger("vorlabel_claude")


def kette_bauen(ordner: Path = ORDNER) -> k.Kette:
    def lesen(b):
        return json.loads((ordner / b / "balken.json").read_text(encoding="utf-8"))
    return k.Kette(ordner, lesen, lambda: sorted(p.parent.name for p in ordner.glob("B*/balken.json")))


def fotos_vorbereiten(kette: k.Kette, balken: list[str], ziel: Path, nur: int = 0,
                      namen: set[str] | None = None) -> list[dict]:
    """Zuschnitt aus der Vorschau nach ziel/bilder, Bild mit Lineal nach ziel/lese. Gibt je Foto Name, Pfade, mm.
    namen: nur diese Fotos."""
    (ziel / "bilder").mkdir(parents=True, exist_ok=True)
    (ziel / "lese").mkdir(parents=True, exist_ok=True)
    ergebnis = []
    for b in balken:
        daten = kette.lesen(b)
        for f in kette.gezeigt(daten):
            if namen is not None and f["name"] not in namen:
                continue
            original = daten["seiten"][f["seite"]]["fotos"][str(f["nr"])]
            quelle = kette.ordner / b / original.get("vorschau", f["datei"])
            if quelle.suffix.lower() not in (".jpg", ".jpeg", ".png") or not quelle.exists():
                logger.warning("%s: keine lesbare Vorschau (%s), ausgelassen", f["name"], quelle.name)
                continue
            zuschnitt = f["plan"].get("zuschnitt")
            bild = ziel / "bilder" / f"{f['name']}.jpg"
            bilder.schneiden(quelle, bild, ziel / "bilder" / f"{f['name']}_k.jpg", zuschnitt)
            with Image.open(bild) as z:
                cl.mit_lineal(z).save(ziel / "lese" / f"{f['name']}.jpg", quality=90)
            ergebnis.append({"name": f["name"], "bild": str(bild), "datei": str(ziel / "lese" / f"{f['name']}.jpg"),
                             "original": str(kette.ordner / b / original["datei"]), "zuschnitt": zuschnitt,
                             "px_je_mm": px_je_mm(original, f["plan"]), **masse(original, zuschnitt, f["plan"]), "holz": f"{daten.get('holzart') or 'Holz'}, "
                                                                f"{daten.get('name') or ''}".strip(", ")})
            if nur and len(ergebnis) >= nur:
                break
        else:
            continue
        break
    (ziel / "fotos.json").write_text(json.dumps(ergebnis, ensure_ascii=False, indent=1), encoding="utf-8")
    return ergebnis


def px_je_mm(f: dict, plan: dict | None = None) -> float:
    """Maßstab des Fotos: eingetragen (Fotobox), sonst aus der Bildbreite in mm des Plans (voll_mm, bei
    Einzelaufnahmen aus dem Standard-Bildwinkel geschätzt, wie server.py). 0, wenn beides fehlt."""
    if f.get("px_je_mm"):
        return f["px_je_mm"]
    voll, b, h = (plan or {}).get("voll_mm"), f.get("breite_px"), f.get("hoehe_px")
    return max(b, h) / voll if voll and b and h else 0


def masse(f: dict, zuschnitt, plan: dict | None = None) -> dict:
    """Breite und Höhe des Zuschnitts in mm aus Fotogröße und Maßstab (wie bilder.schneiden: hochkant wird gedreht).
    0 x 0, wenn kein Maßstab bekannt ist (der Prompt sagt dann "Maße unbekannt")."""
    b, h, pxmm = f.get("breite_px"), f.get("hoehe_px"), px_je_mm(f, plan)
    if not (b and h and pxmm):
        return {"breite_mm": 0.0, "hoehe_mm": 0.0}
    b, h = max(b, h), min(b, h)
    _, _, zb, zh = zuschnitt or (0, 0, 1, 1)
    return {"breite_mm": b * zb / pxmm, "hoehe_mm": h * zh / pxmm}


def kacheln_vorbereiten(f: dict, ziel: Path) -> list[dict]:
    """Vier Kacheln des Zuschnitts aus dem Original (volle Auflösung, kein Verkleinern durch die Vorschau), je mit
    Lineal in ziel/lese. Gibt je Kachel Name, Pfade, Lage (x0, y0, b, h in Pixeln) und Maße des ganzen Zuschnitts."""
    (ziel / "bilder").mkdir(parents=True, exist_ok=True)
    (ziel / "lese").mkdir(parents=True, exist_ok=True)
    voll = ziel / "bilder" / f"{f['name']}_voll.jpg"
    bilder.schneiden(Path(f["original"]), voll, ziel / "bilder" / f"{f['name']}_voll_k.jpg", f["zuschnitt"])
    (ziel / "bilder" / f"{f['name']}_voll_k.jpg").unlink()
    ergebnis = []
    with Image.open(voll) as z:
        b, h = z.size
        for n, (x0, y0, kb, kh) in enumerate(kc.raster(b, h), 1):
            name = f"{f['name']}_t{n}"
            kachel = z.crop((x0, y0, x0 + kb, y0 + kh))
            kachel.save(ziel / "bilder" / f"{name}.jpg", quality=95)
            cl.mit_lineal(kachel).save(ziel / "lese" / f"{name}.jpg", quality=90)
            pxmm = f.get("px_je_mm") or 0
            ergebnis.append({"name": name, "foto": f["name"], "bild": str(ziel / "bilder" / f"{name}.jpg"),
                             "datei": str(ziel / "lese" / f"{name}.jpg"), "kachel": (x0, y0, kb, kh), "voll": (b, h),
                             "breite_mm": kb / pxmm if pxmm else 0.0, "hoehe_mm": kh / pxmm if pxmm else 0.0,
                             "holz": f["holz"]})
    voll.unlink()
    return ergebnis


def riss_kacheln(fotos: list[dict], ziel: Path, klassen: dict, ids: dict[str, int], konf: float, fragen, cfg: dict,
                 je_lauf: int, stand: dict, schreiben_) -> dict[str, list[dict]]:
    """Risse aller Fotos aus Kacheln des Originals: Foto -> Risse in Anteilen des Zuschnitts. Fotos, bei denen nicht
    alle vier Kacheln beantwortet wurden, fehlen (dann gilt, was das ganze Foto ergab). Kosten gehen in stand."""
    riss_klassen = cl.nur_gewaehlt(klassen, [i for s_, i in ids.items() if s_ in kc.RISS])
    linien_ids = {i for s_, i in ids.items() if s_ in linien.LINIEN_SCHLUESSEL}
    teile = [t for f in fotos for t in kacheln_vorbereiten(f, ziel)]
    funde = {}
    for i in range(0, len(teile), je_lauf):
        if i:
            time.sleep(PAUSE_S)
        teil = teile[i:i + je_lauf]
        r = fragen(cl.prompt(teil, riss_klassen), ziel / "lese", cfg)
        stand["usd"] = round(stand["usd"] + r.usd, 4)
        schreiben_()
        (ziel / "antworten").mkdir(exist_ok=True)
        (ziel / "antworten" / f"kacheln-{i // je_lauf + 1:03d}.txt").write_text(r.text, encoding="utf-8")
        try:
            funde.update(cl.antwort_lesen(r.text, [t["name"] for t in teil], riss_klassen) if r.ok else {})
        except ValueError as x:
            logger.warning("Kachel-Lauf %d: Antwort nicht lesbar: %s", i // je_lauf + 1, x)
    ergebnis = {}
    for f in fotos:
        meine = [t for t in teile if t["foto"] == f["name"]]
        if not all(t["name"] in funde for t in meine):
            logger.warning("%s: Kacheln nicht vollständig beantwortet, Risse vom ganzen Foto", f["name"])
            continue
        b, h = meine[0]["voll"]
        gruppen = []
        for t in meine:
            bgr = cv2.imread(t["bild"])
            kh, kb = bgr.shape[:2]
            o = cl.objekte(bgr, cl.nach_konfidenz(funde[t["name"]], konf), ids, ki.QUELLE)
            o, _ = linien.umwandeln(o, kb, kh, linien_ids)
            gruppen.append(kc.zurueck(o, t["kachel"], b, h))
        ergebnis[f["name"]] = kc.zusammen(gruppen, b, h)
    return ergebnis


def claude_fragen(text: str, lese: Path, cfg: dict | None = None) -> claude_lauf.Ergebnis:
    for _ in range(40):
        try:
            return claude_lauf.laufen(AGENT, HIER, text, art="anspruchsvoll", lese_ordner=[lese], werkzeuge=[],
                                      ohne_projekt=True, cfg=cfg)
        except claude_lauf.LaeuftSchon:
            time.sleep(15)
    raise claude_lauf.LaeuftSchon("fehlstellenscan blieb belegt")


def rechnen(balken: list[str], je_lauf: int, nur: int, ziel: Path) -> dict:
    kette = kette_bauen()
    klassen = kette.klassen()
    ids = {x["schluessel"]: x["id"] for x in klassen["klassen"] if x["aktiv"]}
    namen = {x["id"]: x["name"] for x in klassen["klassen"]}
    fotos = fotos_vorbereiten(kette, balken, ziel, nur)
    logger.info("%d Fotos vorbereitet in %s", len(fotos), ziel)
    (ziel / "antworten").mkdir(exist_ok=True)
    (ziel / "kontrolle").mkdir(exist_ok=True)
    funde, kosten, fehlt = {}, {"usd": 0.0, "tokens": 0, "laeufe": 0}, []
    offen = [fotos[i:i + je_lauf] for i in range(0, len(fotos), je_lauf)]
    for n, teil in enumerate(offen, 1):
        if n > 1:
            time.sleep(PAUSE_S)
        e = claude_fragen(cl.prompt(teil, klassen), ziel / "lese")
        kosten["usd"] += e.usd
        kosten["tokens"] += e.tokens
        kosten["laeufe"] += 1
        (ziel / "antworten" / f"{n:03d}.txt").write_text(e.text, encoding="utf-8")
        try:
            antwort = cl.antwort_lesen(e.text, [f["name"] for f in teil], klassen) if e.ok else {}
        except ValueError as f:
            logger.warning("Lauf %d: Antwort nicht lesbar: %s", n, f)
            antwort = {}
        funde.update(antwort)
        fehlt += [f["name"] for f in teil if f["name"] not in antwort]
        logger.info("Lauf %d/%d: %d Fotos, %d Funde, %.2f USD", n, len(offen), len(antwort),
                    sum(len(v) for v in antwort.values()), e.usd)
    ergebnis = {}
    for f in fotos:
        if f["name"] not in funde:
            continue
        bgr = cv2.imread(f["bild"])
        ergebnis[f["name"]] = cl.objekte(bgr, funde[f["name"]], ids, QUELLE)
        with Image.open(f["bild"]) as z:
            cl.kontrolle(z, ergebnis[f["name"]], namen).save(ziel / "kontrolle" / f"{f['name']}.jpg", quality=85)
    (ziel / "funde.json").write_text(json.dumps(funde, ensure_ascii=False, indent=1), encoding="utf-8")
    (ziel / "ergebnis.json").write_text(json.dumps(ergebnis, ensure_ascii=False), encoding="utf-8")
    bericht = {"balken": balken, "fotos": len(fotos), "beantwortet": len(funde), "fehlt": fehlt,
               "objekte": sum(len(v) for v in ergebnis.values()), "kosten": kosten,
               "je_klasse": {namen[i]: sum(o["k"] == i for v in ergebnis.values() for o in v) for i in namen}}
    (ziel / "bericht.json").write_text(json.dumps(bericht, ensure_ascii=False, indent=1), encoding="utf-8")
    return bericht


def aus_funde(ziel: Path, funde: dict, quelle: str) -> dict:
    """Umrisse und Kontrollbilder aus fertigen Funden (Kästchen), ohne Claude-Lauf. Fotos aus ziel/fotos.json."""
    kette = kette_bauen()
    klassen = kette.klassen()
    ids = {x["schluessel"]: x["id"] for x in klassen["klassen"] if x["aktiv"]}
    namen = {x["id"]: x["name"] for x in klassen["klassen"]}
    linien_ids = {i for s_, i in ids.items() if s_ in linien.LINIEN_SCHLUESSEL}
    fotos = json.loads((ziel / "fotos.json").read_text(encoding="utf-8"))
    geprueft = cl.antwort_lesen(json.dumps({"fotos": funde}), [f["name"] for f in fotos], klassen)
    (ziel / "kontrolle").mkdir(exist_ok=True)
    ergebnis = {}
    for f in fotos:
        if f["name"] in geprueft:
            bgr = cv2.imread(f["bild"])
            # Risse und Fugen als Mittellinie mit Breite (linien.py), wie im Labeln
            ergebnis[f["name"]], _ = linien.umwandeln(cl.objekte(bgr, geprueft[f["name"]], ids, quelle),
                                                       bgr.shape[1], bgr.shape[0], linien_ids)
            with Image.open(f["bild"]) as z:
                cl.kontrolle(z, ergebnis[f["name"]], namen).save(ziel / "kontrolle" / f"{f['name']}.jpg", quality=85)
    (ziel / "ergebnis.json").write_text(json.dumps(ergebnis, ensure_ascii=False), encoding="utf-8")
    return {"fotos": len(fotos), "mit_funden": len(ergebnis), "objekte": sum(len(v) for v in ergebnis.values()),
            "fehlt": [f["name"] for f in fotos if f["name"] not in geprueft],
            "je_klasse": {namen[i]: n for i in namen if (n := sum(o["k"] == i for v in ergebnis.values() for o in v))}}


def login_cfg() -> dict:
    """Einstellungen wie immer, aber Konto = Jans Login, nur für diesen Lauf (Jan 28.11.2026: das Agenten-Konto
    lehnt diese Läufe ab; alle anderen Agenten bleiben beim Agenten-Konto)."""
    return {**einstellungen.lade(), "konto": {"quelle": "login"}}


def auftrag_rechnen(ordner: Path, je_lauf: int = 4, fragen=claude_fragen) -> dict:
    """KI-Sicht aus Neurolign: auftrag.json (kisicht.KiSicht.starten) lesen, je Balken rechnen, stand.json laufend
    schreiben, Ergebnis je Balken nach ergebnis/<Balken>.json. Einfügen macht der Server."""
    auftrag = json.loads((ordner / "auftrag.json").read_text(encoding="utf-8"))
    kette = kette_bauen(ordner.resolve().parent.parent / "aufnahmen")       # <Ablage>/ki-sicht/<id>
    kacheln = ki.mit_kacheln(kette.klassen(), auftrag)                        # Risse zusätzlich aus Kacheln (kacheln.py)
    stand = {"status": "rechnen", "fehler": "", "usd": 0.0, "fotos_fertig": 0, "kacheln": kacheln,
             "pid": os.getpid(), "balken": {}}
    ki.schreiben(ordner / "stand.json", stand)
    klassen = cl.nur_gewaehlt(kette.klassen(), auftrag.get("klassen"))
    ids = {x["schluessel"]: x["id"] for x in klassen["klassen"] if x["aktiv"]}
    linien_ids = {i for s_, i in ids.items() if s_ in linien.LINIEN_SCHLUESSEL}
    cfg = login_cfg()
    (ordner / "ergebnis").mkdir(exist_ok=True)
    (ordner / "antworten").mkdir(exist_ok=True)
    try:
        for b, wahl in auftrag["wahl"].items():
            if wahl["status"] != "wartet":
                continue
            e = stand["balken"][b] = {"status": "rechnen", "n": 0, "m": len(wahl["fotos"])}
            ki.schreiben(ordner / "stand.json", stand)
            try:
                fotos = fotos_vorbereiten(kette, [b], ordner / b, namen=set(wahl["fotos"]))
                e["m"], funde, fehler = len(fotos), {}, ""
                for i in range(0, len(fotos), je_lauf):
                    if i:
                        time.sleep(PAUSE_S)
                    teil = fotos[i:i + je_lauf]
                    r = fragen(cl.prompt(teil, klassen), ordner / b / "lese", cfg)
                    stand["usd"] = round(stand["usd"] + r.usd, 4)
                    (ordner / "antworten" / f"{b}-{i // je_lauf + 1:03d}.txt").write_text(r.text, encoding="utf-8")
                    try:
                        antwort = cl.antwort_lesen(r.text, [f["name"] for f in teil], klassen) if r.ok else {}
                    except ValueError as x:
                        antwort = {}
                        fehler = f"Antwort nicht lesbar: {x}"
                    if not r.ok:
                        fehler = (r.text or "claude ohne Antwort").strip()[-200:]
                    funde.update(antwort)
                    e["n"] = min(e["m"], i + len(teil))
                    stand["fotos_fertig"] += len(teil)
                    ki.schreiben(ordner / "stand.json", stand)
                if fotos and not funde:
                    raise ValueError(fehler or "Keine Antwort.")
                risse = {}
                if kacheln and fotos:
                    risse = riss_kacheln(fotos, ordner / b / "kacheln", klassen, ids, auftrag["konf"], fragen, cfg,
                                         je_lauf, stand, lambda: ki.schreiben(ordner / "stand.json", stand))
                riss_ids = {i for s_, i in ids.items() if s_ in kc.RISS}
                ergebnis = {}
                for f in fotos:
                    if f["name"] not in funde and f["name"] not in risse:
                        continue
                    bgr = cv2.imread(f["bild"])
                    h, w = bgr.shape[:2]
                    o = cl.objekte(bgr, cl.nach_konfidenz(funde.get(f["name"], []), auftrag["konf"]), ids, ki.QUELLE)
                    o, _ = linien.umwandeln(o, w, h, linien_ids)
                    if f["name"] in risse:                  # Risse aus den Kacheln ersetzen die vom ganzen Foto
                        o = [x for x in o if x["k"] not in riss_ids] + risse[f["name"]]
                    ergebnis[f["name"]] = cl.vereinfacht(o, w, h, auftrag["genau"])
                ki.schreiben(ordner / "ergebnis" / f"{b}.json", ergebnis)
                e["status"] = "fertig"
            except (OSError, ValueError, cv2.error) as x:
                logger.warning("KI-Sicht %s: %s", b, x)
                e["status"], e["fehler"] = "fehler", str(x)[-300:]
            ki.schreiben(ordner / "stand.json", stand)
        stand["status"] = "fertig"
    except claude_lauf.LaufFehler as x:          # Limit, Konto, belegt: ganzer Lauf vorbei
        logger.warning("KI-Sicht: %s", x)
        stand["status"], stand["fehler"] = "fehler", f"{type(x).__name__}: {x}"[-300:]
    ki.schreiben(ordner / "stand.json", stand)
    return stand


def einfuegen(datei: Path) -> dict:
    ergebnis = json.loads(datei.read_text(encoding="utf-8"))
    kette = kette_bauen()
    aktiv = kl.aktive_ids(kette.klassen())
    for objekte in ergebnis.values():
        objekte[:] = [o for o in objekte if o["k"] in aktiv]
    return kette.vorlabel_einfuegen(ergebnis, "vorlabel")


def main(argv=None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    a = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    a.add_argument("--balken", nargs="+")
    a.add_argument("--je-lauf", type=int, default=4, help="Fotos je Claude-Lauf")
    a.add_argument("--nur", type=int, default=0, help="nur die ersten N Fotos (Probe)")
    a.add_argument("--einfuegen", type=Path, help="ergebnis.json in die Labels einfügen")
    a.add_argument("--vorbereiten", action="store_true", help="nur Zuschnitte und Bilder mit Lineal, ohne Claude")
    a.add_argument("--funde", type=Path, help="Funde (wie Claudes Antwort, {Foto: [...]}) statt Claude-Lauf")
    a.add_argument("--ziel", type=Path, help="Ordner eines vorbereiteten Laufs (mit --funde)")
    a.add_argument("--quelle", default=QUELLE, help="Wert für q der Vorlabel")
    a.add_argument("--auftrag", type=Path, help="KI-Sicht: Ordner mit auftrag.json aus Neurolign")
    x = a.parse_args(argv)
    if x.auftrag:
        stand = auftrag_rechnen(x.auftrag)
        return 0 if stand["status"] == "fertig" else 1
    if x.funde:
        if not x.ziel:
            a.error("--funde braucht --ziel")
        funde = json.loads(x.funde.read_text(encoding="utf-8"))
        print(json.dumps(aus_funde(x.ziel, funde.get("fotos", funde), x.quelle), ensure_ascii=False, indent=1))
        return 0
    if x.einfuegen:
        print(json.dumps(einfuegen(x.einfuegen), ensure_ascii=False))
        return 0
    if not x.balken:
        a.error("--balken oder --einfuegen")
    ziel = AUSGABE / datetime.now().strftime("%Y%m%d-%H%M%S")
    if x.vorbereiten:
        fotos = fotos_vorbereiten(kette_bauen(), x.balken, ziel, x.nur)
        print(f"{len(fotos)} Fotos vorbereitet: {ziel}")
        return 0
    print(json.dumps(rechnen(x.balken, max(1, x.je_lauf), x.nur, ziel), ensure_ascii=False, indent=1))
    print(f"Ausgabe: {ziel}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
