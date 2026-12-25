"""Werkzeug für Lias Schulordner in Claude Code (Aufruf über ./werkzeug/schule, Aufbau siehe aufbauen.py).

Claude denkt und schreibt, dieses Skript baut und prüft Dateien. Ohne Netz, ohne claude.

  schule bauen <beschreibung.json> --ordner <Ordner> [--fach "Darstellendes Spiel"] [--name "…"] [--pdf]
      Arbeitsblatt, Folien oder Arbeitsmappe in Lias Stil. Die Datei liegt danach im Ordner, nie über einer
      vorhandenen. Ausgabe: Pfad, Seitenzahl, Kontrolltext, Seitenbilder zum Ansehen.
  schule word-zeigen <datei.docx>
      Lias Word-Datei als nummerierte Absätze.
  schule word-aendern <datei.docx> <aenderungen.json> [--ordner <Ordner>] [--pdf]
      Ändert nur die genannten Absätze in einer neuen Fassung und prüft sie. Das Original bleibt.
  schule tauschen <datei> "alter Text" "neuer Text" ["alt" "neu" …] [--alle] [--pdf]
      Der schnelle Weg für kleine Änderungen am Wortlaut, in einem Aufruf und als neue Fassung. Geht mit jeder
      Word-Datei und mit allem, was bauen gebaut hat (auch Folien und Excel).
  schule verwerfen <datei>
      Nimmt eine eben selbst gebaute, misslungene Datei wieder weg. Geht nicht mit Lias Dateien und nicht mehr,
      sobald sie jemand geändert hat.
  schule lesen <datei> [--bilder]
      Text einer pdf, docx, pptx oder xlsx, dazu Kommentare, mit --bilder auch Seitenbilder.
  schule suchen <wörter …> [--in <Ordner>]
      Sucht in allen Dateien des Schulordners, auch in Word, PDF und PowerPoint. Alle Wörter müssen vorkommen.

Zwischenergebnisse (Beschreibungen, Seitenbilder, Suchtexte) liegen in .werkstatt/, Lia sieht sie nicht.
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import tomllib
import unicodedata
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER))

WURZEL = HIER.parent
ART_WORT = {"arbeitsblatt": "Arbeitsblatt", "folien": "Folien", "arbeitsmappe": "Arbeitsmappe"}
ENDUNG = {"arbeitsblatt": ".docx", "folien": ".pptx", "arbeitsmappe": ".xlsx"}
TEXT_ENDUNGEN = (".md", ".txt")
LESBAR = (".pdf", ".docx", ".pptx", ".xlsx")
MAX_AUSGABE = 60_000  # Zeichen je Datei im Gespräch, der Rest steht in der Textdatei
MAX_TREFFER = 25
KERNE = 3  # von 4: die anderen Dienste des Servers laufen weiter
NICHT_SUCHEN = ("werkzeug", "node_modules")
KEIN_TEXT = ("art", "typ", "icon", "icons", "farbe", "formel", "id")  # Felder der Beschreibung, die niemand liest
_UNERLAUBT = re.compile(r"[\x00-\x1f\x7f/\\:*?\"<>|]")
_FASSUNG = re.compile(r"^(.*) \(Fassung (\d+)\)$")


class Fehler(Exception):
    """Der Text geht an Claude: was nicht ging und warum."""


# --- Pfade -------------------------------------------------------------------------------------------------------

def datei_name(text: str) -> str:
    """Titel als Dateiname: ohne Sonderzeichen, höchstens 80 Zeichen."""
    text = " ".join(_UNERLAUBT.sub(" ", unicodedata.normalize("NFC", text)).split()).strip(". ")
    if len(text) > 80:
        text = text[:80].rsplit(" ", 1)[0]
    return text or "Datei"


def freier_pfad(ordner: Path, stamm: str, endung: str) -> Path:
    """Pfad, den es noch nicht gibt: „Name.docx“, sonst „Name (Fassung 2).docx“ usw. Überschreibt also nie."""
    m = _FASSUNG.match(stamm)
    grund, nr = (m.group(1), int(m.group(2)) + 1) if m else (stamm, 2)
    ziel = ordner / f"{stamm}{endung}"
    while ziel.exists():
        ziel = ordner / f"{grund} (Fassung {nr}){endung}"
        nr += 1
    return ziel


def im_schulordner(pfad: str, wurzel: Path) -> Path:
    """Ordner für Ergebnisse. Nur im Schulordner, nicht in werkzeug oder versteckten Ordnern."""
    p = (wurzel / pfad).resolve()
    if not p.is_relative_to(wurzel):
        raise Fehler(f"{pfad} liegt nicht im Schulordner.")
    teile = p.relative_to(wurzel).parts
    if teile and (teile[0] in NICHT_SUCHEN or teile[0].startswith(".")):
        raise Fehler(f"In {teile[0]} gehören keine Dateien für Lia.")
    return p


def vorhandene(pfad: str, wurzel: Path) -> Path:
    p = Path(pfad) if Path(pfad).is_absolute() else wurzel / pfad
    if not p.is_file():
        raise Fehler(f"Die Datei {pfad} gibt es nicht.")
    return p


def anzeige(pfad: Path, wurzel: Path) -> str:
    return str(pfad.relative_to(wurzel)) if pfad.is_relative_to(wurzel) else str(pfad)


def werkbank(wurzel: Path, *teile: str) -> Path:
    ordner = wurzel / ".werkstatt" / Path(*teile)
    ordner.mkdir(parents=True, exist_ok=True)
    return ordner


def leere_werkbank(wurzel: Path, *teile: str) -> Path:
    """Frisch, damit keine Seitenbilder eines früheren Baus mit demselben Namen liegen bleiben."""
    shutil.rmtree(wurzel / ".werkstatt" / Path(*teile), ignore_errors=True)
    return werkbank(wurzel, *teile)


# --- Selbst gebaute Dateien --------------------------------------------------------------------------------------

def _eigene(wurzel: Path) -> tuple[Path, dict]:
    p = werkbank(wurzel) / "eigene.json"
    return p, json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}


def _summe(pfad: Path) -> str:
    return hashlib.sha256(pfad.read_bytes()).hexdigest()


def eigene_merken(pfad: Path, wurzel: Path) -> None:
    p, d = _eigene(wurzel)
    d[anzeige(pfad, wurzel)] = _summe(pfad)
    p.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


def verwerfen(args, wurzel: Path) -> list[str]:
    """Nur Dateien, die dieses Werkzeug gebaut hat und die seitdem niemand geändert hat."""
    ziel = vorhandene(args.datei, wurzel).resolve()
    p, d = _eigene(wurzel)
    name = anzeige(ziel, wurzel)
    if d.get(name) != _summe(ziel):
        raise Fehler(f"{name} bleibt: Die Datei ist von Lia oder wurde seit dem Bauen geändert.")
    ziel.unlink()
    del d[name]
    p.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    return [f"Verworfen: {name}"]


# --- Bauen -------------------------------------------------------------------------------------------------------

def bauen(args, wurzel: Path) -> list[str]:
    quelle = vorhandene(args.beschreibung, wurzel)
    try:
        beschreibung = json.loads(quelle.read_text(encoding="utf-8"))
    except json.JSONDecodeError as f:
        raise Fehler(f"Die Beschreibung ist kein gültiges JSON: {f}") from None
    art = beschreibung.get("art") if isinstance(beschreibung, dict) else None
    if art not in ENDUNG:
        raise Fehler(f"art muss eins von {', '.join(ENDUNG)} sein, ist {art!r}.")
    stamm = datei_name(args.name or f"{ART_WORT[art]} {beschreibung.get('titel') or ''}")
    return _bauen(beschreibung, im_schulordner(args.ordner, wurzel), stamm, args.fach, args.pdf, wurzel)


def _bauen(beschreibung: dict, ordner: Path, stamm: str, fach: str | None, mit_pdf: bool, wurzel: Path) -> list[str]:
    import renderer

    art = beschreibung["art"]
    profil = tomllib.loads((HIER / "profil.toml").read_text(encoding="utf-8"))
    if fach:
        profil["fach"] = fach
    ziel = freier_pfad(ordner, stamm, ENDUNG[art])
    bank = leere_werkbank(wurzel, "gebaut", ziel.stem)
    try:
        e = renderer.bauen(beschreibung, bank / ziel.name, profil=profil, vorschau=True)
    except renderer.BeschreibungUngueltig as f:
        raise Fehler(f"Die Beschreibung stimmt noch nicht, es ist nichts gebaut:\n{f}") from None
    ordner.mkdir(parents=True, exist_ok=True)
    shutil.move(str(e.pfad), ziel)
    eigene_merken(ziel, wurzel)
    (bank / "beschreibung.json").write_text(json.dumps(beschreibung, ensure_ascii=False, indent=2), encoding="utf-8")
    (bank / "bau.json").write_text(json.dumps({"datei": anzeige(ziel, wurzel), "fach": fach,
                                               "seiten": len(e.bilder)}, ensure_ascii=False), encoding="utf-8")  # für tauschen
    aus = [f"FERTIG: {anzeige(ziel, wurzel)}"]
    if mit_pdf and e.pdf:
        aus.append(f"PDF: {anzeige(pdf_dazu(e.pdf, ziel, wurzel), wurzel)}")
    return aus + bericht(e.bilder, wurzel) + [f"Hinweis: {h}" for h in e.hinweise] + ["", "Inhalt zur Kontrolle:",
                                                                                      e.kontrolltext]


def pdf_dazu(pdf: Path, ziel: Path, wurzel: Path) -> Path:
    neben = freier_pfad(ziel.parent, ziel.stem, ".pdf")
    shutil.copyfile(pdf, neben)
    eigene_merken(neben, wurzel)
    return neben


def seiten_vergleich(vorher: int, jetzt: int) -> list[str]:
    if not vorher or not jetzt:  # ohne LibreOffice unbekannt
        return []
    return ["Seitenzahl unverändert."] if vorher == jetzt else [
        f"ACHTUNG: vorher {vorher}, jetzt {jetzt} Seiten. Sag das Lia."]


def bericht(bilder: list[Path], wurzel: Path) -> list[str]:
    if not bilder:
        return []
    return [f"Seiten: {len(bilder)}", "Seitenbilder zum Ansehen:"] + [f"  {anzeige(b, wurzel)}" for b in bilder]


# --- Lias Word-Dateien -------------------------------------------------------------------------------------------

def _word(pfad: str, wurzel: Path) -> Path:
    p = vorhandene(pfad, wurzel)
    if p.suffix.lower() != ".docx":
        raise Fehler("Das geht nur mit Word-Dateien (.docx).")
    return p


def word_zeigen(args, wurzel: Path) -> list[str]:
    import worddatei

    d = worddatei.Worddatei(_word(args.datei, wurzel))
    if not d.absaetze:
        raise Fehler("In der Datei steht kein Text, der sich ändern lässt.")
    return [d.text()]


def seiten(pfad: Path, ordner: Path) -> tuple[list[Path], Path | None, str]:
    """(Seitenbilder, PDF, Hinweis). Ohne LibreOffice leer mit Grund."""
    from renderer import vorschau

    try:
        bilder = vorschau.vorschau(pfad, ordner)
    except vorschau.VorschauFehler as f:
        return [], None, f"Keine Seitenbilder: {f}"
    pdf = pfad if pfad.suffix.lower() == ".pdf" else ordner / f"{pfad.stem}.pdf"
    return bilder, pdf if pdf.is_file() else None, ""


def word_aendern(args, wurzel: Path) -> list[str]:
    import worddatei

    quelle = _word(args.datei, wurzel)
    try:
        daten = json.loads(vorhandene(args.aenderungen, wurzel).read_text(encoding="utf-8"))
    except json.JSONDecodeError as f:
        raise Fehler(f"Die Änderungen sind kein gültiges JSON: {f}") from None
    aenderungen = daten.get("aenderungen") if isinstance(daten, dict) else daten
    ordner = im_schulordner(args.ordner, wurzel) if args.ordner else quelle.resolve().parent
    return _word_fassung(worddatei.Worddatei(quelle), aenderungen, ordner, args.pdf, wurzel)


def _word_fassung(d, aenderungen: list, ordner: Path, mit_pdf: bool, wurzel: Path) -> list[str]:
    import logik
    import worddatei

    quelle = d.pfad
    try:
        erwartet = d.anwenden(aenderungen)
    except logik.AenderungFehler as f:
        raise Fehler(f"So geht es nicht, nichts ist geändert:\n{f}") from None
    if not ordner.is_relative_to(wurzel):
        raise Fehler("Die Datei liegt außerhalb des Schulordners. Gib mit --ordner an, wohin die neue Fassung soll.")
    ziel = freier_pfad(ordner, quelle.stem, ".docx")
    bank = leere_werkbank(wurzel, "geaendert", ziel.stem)
    entwurf = bank / ziel.name
    d.speichern(entwurf)
    try:
        worddatei.pruefen(quelle, entwurf, erwartet)
    except worddatei.PruefFehler as f:
        entwurf.unlink()
        raise Fehler(f"Die neue Fassung war fehlerhaft und ist verworfen, das Original ist unverändert:\n{f}") from None
    ordner.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(entwurf, ziel)
    eigene_merken(ziel, wurzel)
    with tempfile.TemporaryDirectory(dir=bank) as t, ThreadPoolExecutor(2) as pool:  # beide zugleich: halbe Wartezeit
        alt, neu = pool.submit(seiten, quelle, Path(t)), pool.submit(seiten, entwurf, bank)
        anzahl_vorher = len(alt.result()[0])
        bilder, pdf, hinweis = neu.result()
    entwurf.unlink()
    aus = [f"FERTIG: {anzeige(ziel, wurzel)}", f"Unverändert: {anzeige(quelle, wurzel)}"]
    if mit_pdf and pdf:
        aus.append(f"PDF: {anzeige(pdf_dazu(pdf, ziel, wurzel), wurzel)}")
    aus += seiten_vergleich(anzahl_vorher, len(bilder))
    return aus + bericht(bilder, wurzel) + ([hinweis] if hinweis else [])


# --- Kleine Änderungen am Wortlaut ------------------------------------------------------------------------------

def tauschen(args, wurzel: Path) -> list[str]:
    """Paare alt/neu in einem Aufruf. Was bauen gebaut hat und seitdem niemand geändert hat, wird aus seiner Beschreibung neu
    gebaut, damit sie zur Datei passt. Alles andere geht über die Absätze der Word-Datei."""
    if len(args.texte) % 2 or not args.texte:
        raise Fehler("Immer Paare angeben: alter Text, neuer Text.")
    paare = list(zip(args.texte[::2], args.texte[1::2], strict=True))
    if any(not alt.strip() or alt == neu for alt, neu in paare):
        raise Fehler("Der alte Text darf nicht leer sein und muss sich vom neuen unterscheiden.")
    quelle = vorhandene(args.datei, wurzel).resolve()
    if bau := _bau_von(quelle, wurzel):
        beschreibung, fach, vorher = bau
        zahl = [0] * len(paare)
        neu = _in_werten(beschreibung, paare, zahl)
        if all(zahl):
            _eindeutig(paare, zahl, args.alle)
            aus = _bauen(neu, quelle.parent, quelle.stem, fach, args.pdf, wurzel)
            jetzt = next((int(z.split()[1]) for z in aus if z.startswith("Seiten: ")), 0)
            return [aus[0], *seiten_vergleich(vorher, jetzt), *aus[1:]]
    import worddatei

    d = worddatei.Worddatei(_word(str(quelle), wurzel))
    texte = {a.nr: worddatei.markiert(a.el) for a in d.absaetze}
    zahl, geaendert = [0] * len(paare), {}
    for nr, text in texte.items():
        neu = _ersetzt(text, paare, zahl)
        if neu != text:
            geaendert[nr] = neu
    _eindeutig(paare, zahl, args.alle)
    aenderungen = [{"ersetzen": nr, "text": neu} if neu.strip() else {"loeschen": nr} for nr, neu in geaendert.items()]
    return _word_fassung(d, aenderungen, quelle.parent, args.pdf, wurzel)


def _bau_von(datei: Path, wurzel: Path) -> tuple[dict, str | None, int] | None:
    """(Beschreibung, Fach, Seitenzahl) einer Datei, die bauen gebaut hat und die noch genau so daliegt."""
    bank = wurzel / ".werkstatt" / "gebaut" / datei.stem
    if not (bank / "bau.json").is_file() or _eigene(wurzel)[1].get(anzeige(datei, wurzel)) != _summe(datei):
        return None
    bau = json.loads((bank / "bau.json").read_text(encoding="utf-8"))
    if bau["datei"] != anzeige(datei, wurzel):  # gleicher Name in einer anderen Reihe
        return None
    return json.loads((bank / "beschreibung.json").read_text(encoding="utf-8")), bau["fach"], bau["seiten"]


def _ersetzt(text: str, paare: list[tuple[str, str]], zahl: list[int]) -> str:
    """Alle Paare in einem Durchgang, damit Neues nicht gleich wieder ersetzt wird (A gegen B tauschen)."""
    nr = {alt: i for i, (alt, _) in enumerate(paare)}

    def ein(m):
        zahl[nr[m[0]]] += 1
        return paare[nr[m[0]]][1]
    return re.sub("|".join(re.escape(a) for a in sorted(nr, key=len, reverse=True)), ein, text)


def _in_werten(wert, paare, zahl, schluessel: str = ""):
    """Ersetzt in allen Texten der Beschreibung, nicht in Schlüsseln und Angaben für den Renderer."""
    if isinstance(wert, dict):
        return {k: _in_werten(v, paare, zahl, k) for k, v in wert.items()}
    if isinstance(wert, list):
        return [_in_werten(v, paare, zahl, schluessel) for v in wert]
    return _ersetzt(wert, paare, zahl) if isinstance(wert, str) and schluessel not in KEIN_TEXT else wert


def _eindeutig(paare, zahl: list[int], alle: bool) -> None:
    fehler = []
    for (alt, _), n in zip(paare, zahl, strict=True):
        if n == 0:
            fehler.append(f"„{alt}“ steht so nicht in der Datei (auch Fett und Kursiv als <b>, <i> beachten).")
        elif n > 1 and not alle:
            fehler.append(f"„{alt}“ steht {n} Mal da. Nimm mehr vom Satz dazu oder --alle, wenn alle gemeint sind.")
    if fehler:
        raise Fehler("Nichts ist geändert:\n" + "\n".join(fehler))


# --- Lesen und Suchen --------------------------------------------------------------------------------------------

def text_von(pfad: Path) -> str:
    """Text einer Datei, "" wenn sie keinen lesbaren hat."""
    import textfassung

    endung = pfad.suffix.lower()
    if endung in TEXT_ENDUNGEN:
        return pfad.read_text(encoding="utf-8", errors="replace")
    if endung == ".pdf":
        return pdf_text(pfad)
    if endung == ".xlsx":  # über LibreOffice, spart ein eigenes Paket
        with tempfile.TemporaryDirectory() as t:
            _, pdf, _ = seiten(pfad, Path(t))
            return pdf_text(pdf) if pdf else ""
    return textfassung.als_text(pfad) or ""


def pdf_text(pfad: Path) -> str:
    """Text mit pypdfium2: bei Lias großen Büchern viel schneller als pypdf (agentkit.textfassung)."""
    import pypdfium2

    teile, mit_text = [], False
    pdf = pypdfium2.PdfDocument(pfad)
    try:
        for nr in range(len(pdf)):
            text = pdf[nr].get_textpage().get_text_range().replace("\r\n", "\n").strip()
            mit_text = mit_text or bool(text)
            teile += [f"--- Seite {nr + 1}", text]
    finally:
        pdf.close()
    return "\n".join(teile) if mit_text else "(Kein Text, vermutlich ein Scan. Mit --bilder ansehen.)"


def merk_pfad(pfad: Path, wurzel: Path) -> Path:
    s = pfad.stat()
    schluessel = hashlib.sha256(f"{pfad}|{s.st_mtime_ns}|{s.st_size}".encode()).hexdigest()[:24]
    return werkbank(wurzel, "text") / f"{schluessel}.txt"


def text_gemerkt(pfad: Path, wurzel: Path) -> str:
    """text_von mit Zwischenspeicher in .werkstatt/text (neu, sobald sich die Datei ändert)."""
    if pfad.suffix.lower() in TEXT_ENDUNGEN:
        return text_von(pfad)
    merk = merk_pfad(pfad, wurzel)
    if merk.is_file():
        return merk.read_text(encoding="utf-8")
    try:
        text = text_von(pfad)
    except Exception as f:  # noqa: BLE001 - eine kaputte Datei darf die Suche nicht beenden
        text = f"(nicht lesbar: {type(f).__name__})"
    neu = merk.with_suffix(f".{os.getpid()}")  # erst ganz schreiben, dann umbenennen (mehrere Prozesse)
    neu.write_text(text, encoding="utf-8")
    neu.replace(merk)
    return text


def texte_vorbereiten(pfade: list[Path], wurzel: Path) -> None:
    """Fehlende Suchtexte auf mehreren Kernen erzeugen, die größten Dateien zuerst."""
    pfade = [p for p in pfade if p.suffix.lower() in LESBAR]
    if len(pfade) < 5:
        return
    pfade.sort(key=lambda p: -p.stat().st_size)
    with ProcessPoolExecutor(max_workers=KERNE) as pool:
        list(pool.map(text_gemerkt, pfade, [wurzel] * len(pfade)))


def lesen(args, wurzel: Path) -> list[str]:
    import textfassung

    p = vorhandene(args.datei, wurzel)
    if p.suffix.lower() not in LESBAR + TEXT_ENDUNGEN:
        raise Fehler(f"{p.suffix or 'Diese Datei'} kann ich nicht lesen. Bilder öffnest du direkt mit Read; "
                     ".pages muss Lia als Word oder PDF exportieren.")
    text = text_gemerkt(p, wurzel)
    aus = [text[:MAX_AUSGABE]]
    if len(text) > MAX_AUSGABE:
        ganz = werkbank(wurzel, "gelesen") / f"{datei_name(p.stem)}.txt"
        ganz.write_text(text, encoding="utf-8")
        aus.append(f"\n(gekürzt, der ganze Text steht in {anzeige(ganz, wurzel)})")
    if p.suffix.lower() in (".pdf", ".docx"):
        try:
            kommentare = textfassung.kommentare(p)
        except Exception as f:  # noqa: BLE001 - Kommentare sind Zugabe, der Text ist schon da
            kommentare = []
            aus.append(f"(Kommentare nicht lesbar: {type(f).__name__})")
        if kommentare:
            aus.append("\nKommentare in der Datei:")
            aus += [f"- {json.dumps(k, ensure_ascii=False)}" for k in kommentare]
    if args.bilder and p.suffix.lower() in LESBAR:
        bilder, _, hinweis = seiten(p, werkbank(wurzel, "gelesen", datei_name(p.stem)))
        aus += [""] + bericht(bilder, wurzel) + ([hinweis] if hinweis else [])
    return aus


def dateien(ordner: Path, wurzel: Path):
    for p in sorted(ordner.rglob("*")):
        teile = p.relative_to(wurzel).parts
        if teile[0] in NICHT_SUCHEN or any(t.startswith(".") for t in teile) or not p.is_file():
            continue
        yield p


def suchen(args, wurzel: Path) -> list[str]:
    """Alle Wörter müssen in Name oder Text vorkommen (Groß und klein egal). Zeigt je Datei zwei Fundstellen."""
    woerter = [unicodedata.normalize("NFC", w).casefold() for w in args.woerter]
    ordner = im_schulordner(args.ordner, wurzel) if args.ordner else wurzel
    treffer = []
    alle = list(dateien(ordner, wurzel))
    texte_vorbereiten([p for p in alle if not merk_pfad(p, wurzel).is_file()], wurzel)
    for p in alle:
        name = unicodedata.normalize("NFC", anzeige(p, wurzel))
        text = text_gemerkt(p, wurzel) if p.suffix.lower() in LESBAR + TEXT_ENDUNGEN else ""
        klein = unicodedata.normalize("NFC", text).casefold()
        if not all(w in klein or w in name.casefold() for w in woerter):
            continue
        stellen = [z.strip() for z in text.splitlines() if any(w in z.casefold() for w in woerter)]
        im_namen = sum(w in name.casefold() for w in woerter)
        treffer.append((im_namen, sum(klein.count(w) for w in woerter), name, stellen[:2]))
    if not treffer:
        return ["Nichts gefunden."]
    treffer.sort(key=lambda t: (-t[0], -t[1], t[2]))
    aus = []
    for _, zahl, name, stellen in treffer[:MAX_TREFFER]:
        aus.append(f"{name} ({zahl})")
        aus += [f"    {s[:220]}" for s in stellen]
    if len(treffer) > MAX_TREFFER:
        aus.append(f"… und {len(treffer) - MAX_TREFFER} weitere Dateien. Nimm mehr Wörter oder --in.")
    return aus


# --- Aufruf ------------------------------------------------------------------------------------------------------

def argumente(liste: list[str] | None) -> argparse.Namespace:
    p = argparse.ArgumentParser(prog="schule", description="Dateien für Lia bauen, ändern, lesen und finden")
    u = p.add_subparsers(dest="befehl", required=True)
    b = u.add_parser("bauen")
    b.add_argument("beschreibung")
    b.add_argument("--ordner", required=True)
    b.add_argument("--fach")
    b.add_argument("--name")
    b.add_argument("--pdf", action="store_true")
    z = u.add_parser("word-zeigen")
    z.add_argument("datei")
    a = u.add_parser("word-aendern")
    a.add_argument("datei")
    a.add_argument("aenderungen")
    a.add_argument("--ordner")
    a.add_argument("--pdf", action="store_true")
    ta = u.add_parser("tauschen")
    ta.add_argument("datei")
    ta.add_argument("texte", nargs="+")
    ta.add_argument("--alle", action="store_true")
    ta.add_argument("--pdf", action="store_true")
    v = u.add_parser("verwerfen")
    v.add_argument("datei")
    le = u.add_parser("lesen")
    le.add_argument("datei")
    le.add_argument("--bilder", action="store_true")
    s = u.add_parser("suchen")
    s.add_argument("woerter", nargs="+")
    s.add_argument("--in", dest="ordner")
    return p.parse_args(liste)


BEFEHLE = {"bauen": bauen, "word-zeigen": word_zeigen, "word-aendern": word_aendern, "tauschen": tauschen,
           "verwerfen": verwerfen,
           "lesen": lesen, "suchen": suchen}


def main(liste: list[str] | None = None, wurzel: Path = WURZEL) -> int:
    args = argumente(liste)
    try:
        print("\n".join(BEFEHLE[args.befehl](args, Path(wurzel).resolve())))
    except Fehler as f:
        print(f"FEHLER: {f}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
