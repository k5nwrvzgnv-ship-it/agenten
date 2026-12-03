"""Reine Logik der Fotobox-Aufnahme: Seiten, Kameraabstand, Bildfeld, Abschnitte, Prüfung der Eingaben.

Alles in mm. Der Balken liegt in der Box auf Rollen, die Kamera blickt oben mittig senkrecht nach unten. Die lange
Bildseite liegt längs zum Balken (Annahme, Handy quer zur Schieberichtung nicht vorgesehen). Nur Bordmittel,
läuft auf dem Mac ohne .venv."""

import math

# Startwert: 24 mm Kleinbild bei 4:3, also Brennweite / lange Sensorseite (34,6 mm). Wird durch Messen ersetzt.
FAKTOR_START = 24 / 34.6
RAND = 30.0                 # so viel soll vor und hinter dem Balken mindestens noch im Bild sein
UEBERLAPPUNG = 0.25         # Felix' Verfahren braucht 25-30 %
SCHRITT_MAX = 500.0
GANZ = (0.0, 0.0, 1.0, 1.0)  # Zuschnitt [x, y, Breite, Höhe] als Anteile des quer liegenden Bildes
SEITEN = ("1", "2", "3", "4")


def seite_info(breite: float, hoehe: float, seite: str) -> dict:
    """Sichtbare Fläche und Höhe des Balkens über den Rollen. Seiten 1 und 3 sind die breiten, 2 und 4 die
    schmalen; von einer zur nächsten wird der Balken um 90 Grad gerollt."""
    lang, kurz = max(breite, hoehe), min(breite, hoehe)
    breitseite = seite in ("1", "3")
    name = "Seite" if lang == kurz else "Breitseite" if breitseite else "Schmalseite"
    return {"art": name, "flaeche_mm": lang if breitseite else kurz, "hoch_mm": kurz if breitseite else lang}


def bildfeld(abstand: float, faktor: float) -> tuple[float, float]:
    """(längs, quer) des Bildes auf der Balkenfläche, Format 4:3."""
    laengs = abstand / faktor
    return laengs, laengs * 0.75


def schritt_vorschlag(laengs: float) -> float:
    """Vorschub auf 5 cm abgerundet, mindestens 25 % Überlappung, höchstens 50 cm."""
    schritt = min(SCHRITT_MAX, math.floor(laengs * (1 - UEBERLAPPUNG) / 50) * 50)
    return float(schritt) if schritt >= 50 else max(10.0, math.floor(laengs * (1 - UEBERLAPPUNG) / 10) * 10.0)


def mitten(laenge: float, laengs: float, schritt: float) -> list[float]:
    """Lage der Bildmitte ab Balkenanfang für jeden Abschnitt. Der letzte schließt mit Rand am Ende ab."""
    erste, letzte = laengs / 2 - RAND, laenge + RAND - laengs / 2
    if letzte <= erste:
        return [laenge / 2]
    ergebnis = [erste]
    while ergebnis[-1] < letzte - 0.5:
        ergebnis.append(min(ergebnis[-1] + schritt, letzte))
    return ergebnis


RICHTUNGEN = ("lang", "kurz")   # Balken läuft im Bild längs zur langen (Vorgabe) oder zur kurzen Bildseite


def richtung_pruefen(wert) -> str:
    if wert not in RICHTUNGEN:
        raise ValueError("Richtung nicht lesbar.")
    return wert


def plan(balken: dict, seite: str, kamera_rolle: float, faktor: float, schritt: float | None = None,
         zuschnitt: list[float] | None = None, richtung: str = "lang") -> dict:
    """Alles, was für eine Seite vor dem ersten Foto feststeht. Wirft ValueError, wenn es nicht geht.
    laengs_mm und quer_mm sind lange und kurze Bildseite (im Zuschnitt); feld_mm ist das Bildfeld in Schieberichtung
    (je nach richtung eine davon), danach richten sich Vorschub und Abschnitte."""
    info = seite_info(balken["breite_mm"], balken["hoehe_mm"], seite)
    abstand = kamera_rolle - info["hoch_mm"]
    if abstand < 50:
        raise ValueError(f"{info['art']}: nur {abstand / 10:.1f} cm bis zur Kamera, das passt nicht in die Box.")
    voll, hoch = bildfeld(abstand, faktor)
    _, _, anteil_b, anteil_h = zuschnitt or GANZ
    laengs, quer = voll * anteil_b, hoch * anteil_h
    feld, breit = (laengs, quer) if richtung == "lang" else (quer, laengs)
    schritt = schritt or schritt_vorschlag(feld)
    return {**info, "abstand_mm": abstand, "laengs_mm": laengs, "quer_mm": quer, "voll_mm": voll, "zuschnitt": zuschnitt, "schritt_mm": schritt,
            "kamera_rolle_mm": kamera_rolle, "faktor": faktor, "richtung": richtung, "feld_mm": feld, "luecke": schritt >= feld,
            "zu_breit": info["flaeche_mm"] >= breit, "mitten_mm": mitten(balken["laenge_mm"], feld, schritt)}


SERIE_SCHRITT = 70.0   # angenommene Strecke je Foto beim Durchschieben (5 cm/s, 1,3 s), nur Platzhalter


def serie_plan(p: dict, plaetze: int) -> dict:
    """Seite im Serienmodus (Jan 27.11.2026: langsam durchschieben, das Handy fotografiert laufend). Die echte Lage
    der Fotos ist unbekannt; mitten_mm sind Platzhalter im angenommenen Abstand, ein Platz mehr als belegt, damit
    immer ein nächster frei ist. Körper und Streifenbild lassen Serien-Seiten aus, bis die Lage berechnet ist."""
    erste = p["mitten_mm"][0] if p.get("mitten_mm") else 0.0
    return {**p, "serie": True, "luecke": False, "mitten_mm": [erste + i * SERIE_SCHRITT for i in range(max(1, plaetze))]}


def gleicher_plan(a: dict | None, b: dict | None) -> bool:
    """Gleiche Aufnahmewerte? Bei Serien sind mitten_mm nur Platzhalter, deren Zahl mit den Fotos wächst; sie zählen
    nicht (Jan 01.12.2026: Rückgängig nach Verwerfen in einer Serie scheiterte daran)."""
    if a and b and a.get("serie") and b.get("serie"):
        a, b = ({k: v for k, v in p.items() if k != "mitten_mm"} for p in (a, b))
    return a == b


EINZELN_NAME = "Einzelaufnahmen"


def einzeln_gewuenscht(daten: dict) -> bool:
    """Neuer Eintrag ohne Länge, Breite und Höhe = Einzelaufnahmen (Jan 27.11.2026: spannende Fehlstellen ohne
    Balken aufnehmen und ins Training geben). Teilweise ausgefüllt bleibt ein Fehler bei den Maßen."""
    return all(daten.get(f) in (None, "") for f in ("laenge_mm", "breite_mm", "hoehe_mm"))


def einzeln_plan(plaetze: int, zuschnitt: list[float] | None = None, mm_lang: float | None = None) -> dict:
    """Plan der einen Seite von Einzelaufnahmen: keine Abschnitte. zuschnitt wie bei der Fotobox (Anteile), mm_lang =
    lange Bildseite in mm aus dem Zollstock (None = kein Maßstab, Maße in Pixeln). Jedes Foto behält seinen eigenen
    Plan (Zuschnitt, Maßstab); dieser hier gilt fürs nächste. mitten_mm sind nur Plätze, einer mehr als belegt."""
    _, _, b, h = zuschnitt or GANZ
    return {"frei": True, "einzeln": True, "zuschnitt": zuschnitt, "faktor": FAKTOR_START,
            "voll_mm": mm_lang, "laengs_mm": mm_lang * b if mm_lang else None,
            "quer_mm": mm_lang * 0.75 * h if mm_lang else None, "mitten_mm": [0.0] * max(1, plaetze)}


def _felder(p: dict, laengs: float, quer: float) -> tuple[float, float]:
    """(in Schieberichtung, quer dazu) für einen Plan; alte Pläne ohne richtung liefen längs."""
    return (laengs, quer) if p.get("richtung", "lang") == "lang" else (quer, laengs)


def neu_skalieren(p: dict, faktor: float) -> dict:
    """Plan einer Seite mit Fotos auf einen neu gemessenen Bildwinkel umrechnen. Die Lage der Abschnitte bleibt, so
    sind die Fotos gemacht; nur die Maße im Bild ändern sich (Bildfeld proportional zu 1 / Faktor)."""
    k = p["faktor"] / faktor
    neu = {**p, "faktor": faktor, "laengs_mm": p["laengs_mm"] * k, "quer_mm": p["quer_mm"] * k}
    if p.get("voll_mm"):
        neu["voll_mm"] = p["voll_mm"] * k
    feld, breit = _felder(p, neu["laengs_mm"], neu["quer_mm"])
    neu["feld_mm"], neu["luecke"], neu["zu_breit"] = feld, p["schritt_mm"] >= feld, p["flaeche_mm"] >= breit
    return neu


def plan_anpassen(p: dict, balken: dict, seite: str, mit_foto: list[int]) -> dict:
    """Eingefrorenen Plan einer Seite an korrigierte Maße anpassen. Die Fotos sind am echten Balken entstanden: ihre
    Lage (mitten_mm) bleibt, Abstand und Bildfeld folgen der neuen Höhe in dieser Lage (Kamera, Bildwinkel, Zuschnitt
    und Vorschub wie beim ersten Foto). Abschnitte bis zum letzten Foto bleiben, danach geht es mit dem Vorschub bis
    zum neuen Ende weiter: länger gibt neue Abschnitte, kürzer streicht nur leere am Ende. mit_foto: Abschnitte mit
    Foto, nicht leer."""
    info = seite_info(balken["breite_mm"], balken["hoehe_mm"], seite)
    abstand = p["kamera_rolle_mm"] - info["hoch_mm"]
    if abstand < 50:
        raise ValueError(f"{info['art']}: nur {abstand / 10:.1f} cm bis zur Kamera, das passt nicht in die Box.")
    voll, hoch = bildfeld(abstand, p["faktor"])
    _, _, anteil_b, anteil_h = p.get("zuschnitt") or GANZ
    laengs, quer = voll * anteil_b, hoch * anteil_h
    feld, breit = _felder(p, laengs, quer)
    schritt = p["schritt_mm"]
    m = list(p["mitten_mm"][:max(mit_foto) + 1])
    letzte = balken["laenge_mm"] + RAND - feld / 2
    while m[-1] < letzte - 0.5:
        m.append(min(m[-1] + schritt, letzte))
    return {**p, **info, "abstand_mm": abstand, "laengs_mm": laengs, "quer_mm": quer, "voll_mm": voll, "feld_mm": feld,
            "luecke": schritt >= feld, "zu_breit": info["flaeche_mm"] >= breit, "mitten_mm": m}


def name_pruefen(wert) -> str:
    """Anzeigename eines Balkens neben der festen ID, leer = keiner."""
    if wert is None:
        return ""
    if not isinstance(wert, str):
        raise ValueError("Name nicht lesbar.")
    return " ".join(wert.split())[:40]


def zuschnitt_pruefen(werte) -> list[float] | None:
    """Rechteck in Anteilen, None oder das ganze Bild = kein Zuschnitt."""
    if werte is None:
        return None
    if not isinstance(werte, list) or len(werte) != 4 or any(
            isinstance(w, bool) or not isinstance(w, (int, float)) or not 0 <= w <= 1 for w in werte):
        raise ValueError("Zuschnitt nicht lesbar.")
    x, y, b, h = (float(w) for w in werte)
    if b < 0.1 or h < 0.1 or x + b > 1.0001 or y + h > 1.0001:
        raise ValueError("Der Ausschnitt ist zu klein.")
    return [round(w, 4) for w in (x, y, b, h)]


def rand_klemmen(zuschnitt: list[float] | None, oben: float, unten: float) -> list[float] | None:
    """Zuschnitt, der oben und unten mindestens diese Anteile des ganzen Bildes weglässt (Jan 27.11.2026: Alustangen
    der Fotobox am oberen und unteren Rand). Ein Ausschnitt, der schon weiter innen liegt, bleibt; zweimal angewandt
    ändert sich nichts mehr."""
    if not (0 <= oben < 0.45 and 0 <= unten < 0.45):
        raise ValueError("Rand nicht lesbar.")
    x, y, b, h = zuschnitt or GANZ
    neu_y, ende = max(y, oben), min(y + h, 1 - unten)
    if ende - neu_y < 0.1:
        raise ValueError("Der Ausschnitt ist zu klein.")
    neu = zuschnitt_pruefen([x, neu_y, b, ende - neu_y])
    return zuschnitt if zuschnitt and neu == [round(w, 4) for w in zuschnitt] else neu


def plan_rand(p: dict, oben: float, unten: float) -> dict:
    """Eingefrorenen Plan einer Seite (oder eines Einzelfotos) auf den Rand umstellen. Die Lage der Fotos bleibt,
    das Bildfeld quer zur langen Bildseite wird kleiner (quer_mm), Schieberichtung und Lücke folgen."""
    alt = p.get("zuschnitt")
    z = rand_klemmen(alt, oben, unten)
    if z == alt:
        return p
    k = z[3] / (alt or GANZ)[3]
    neu = {**p, "zuschnitt": z}
    if p.get("quer_mm"):
        neu["quer_mm"] = p["quer_mm"] * k
    if p.get("feld_mm") and p.get("laengs_mm") and neu.get("quer_mm"):
        feld, breit = _felder(p, neu["laengs_mm"], neu["quer_mm"])
        neu["feld_mm"] = feld
        if p.get("schritt_mm"):
            neu["luecke"] = p["schritt_mm"] >= feld and not p.get("serie")
        if p.get("flaeche_mm"):
            neu["zu_breit"] = p["flaeche_mm"] >= breit
    return neu


def zuschnitt_aus_mass(zuschnitt: list[float] | None, voll_mm: float, laengs_mm, quer_mm) -> list[float] | None:
    """Zuschnitt zu einem von Hand eingetippten Bildfeld (längs × quer in mm auf der Balkenfläche einer Seite mit
    vollem Bildfeld voll_mm). Die Mitte des bisherigen Ausschnitts bleibt, soweit das Bild reicht; am Rand rückt er
    nach innen. Größer als das Bild wird das ganze Bild in dieser Richtung."""
    for w, name in ((laengs_mm, "Längs"), (quer_mm, "Quer")):
        if isinstance(w, bool) or not isinstance(w, (int, float)) or not 10 <= w <= 5000:
            raise ValueError(f"{name}: bitte eine Länge in cm eingeben.")
    x, y, b, h = zuschnitt or GANZ
    neu_b, neu_h = min(1.0, laengs_mm / voll_mm), min(1.0, quer_mm / (voll_mm * 0.75))
    mx = min(max(x + b / 2, neu_b / 2), 1 - neu_b / 2)
    my = min(max(y + h / 2, neu_h / 2), 1 - neu_h / 2)
    if neu_b == 1 and neu_h == 1:
        return None
    return zuschnitt_pruefen([max(0.0, mx - neu_b / 2), max(0.0, my - neu_h / 2), neu_b, neu_h])


def px_je_mm(lange_seite_px: int, laengs_mm: float) -> float:
    return lange_seite_px / laengs_mm


def abstand_aus_zwei_hoehen(h1: float, q1: float, h2: float, q2: float) -> tuple[float, float]:
    """(Linse bis Rolle, Faktor) aus zwei Zollstock-Messungen auf verschiedenen Höhen (Jan 27.11.2026). h = Höhe des
    Balkens über der Rolle in dieser Lage, q = Strecke / Anteil, also die volle lange Bildseite in mm auf der
    Holzfläche. Je Messung gilt Linse bis Rolle - h = Faktor * q."""
    if abs(h1 - h2) < 30 or q1 == q2:
        raise ValueError("Die zwei Messungen liegen zu nah beieinander in der Höhe.")
    faktor = (h2 - h1) / (q1 - q2)
    rolle = h1 + faktor * q1
    if not 0.2 <= faktor <= 4 or not 150 <= rolle <= 2000 or rolle - max(h1, h2) < 50:
        raise ValueError("Die zwei Messungen passen nicht zusammen. Zollstock auf der Holzfläche nachmessen.")
    return rolle, faktor


def faktor_aus_messung(anteil: float, strecke_mm: float, abstand: float) -> float:
    """Faktor aus einer bekannten Strecke auf der Balkenfläche. anteil = Strecke im Bild / lange Bildseite."""
    if not 0.02 <= anteil <= 1.3 or strecke_mm <= 0:
        raise ValueError("Strecke zu kurz. Zwei Punkte möglichst weit auseinander anklicken.")
    faktor = abstand * anteil / strecke_mm
    if not 0.2 <= faktor <= 4:
        raise ValueError("Das Maß passt nicht zum Bild. Punkte und Länge prüfen.")
    return faktor


def kontrolle(anteil: float, voll_mm: float, zollstock_mm: float) -> dict:
    """Prüfmessung: Strecke im Foto nach dem Plan der Seite gegen das Maß vom Zollstock. anteil = Strecke im Bild /
    lange Bildseite, voll_mm = lange Bildseite auf der Fläche. Abweichung in Prozent, plus heißt im Foto zu groß."""
    if isinstance(anteil, bool) or not isinstance(anteil, (int, float)) or not 0.002 <= anteil <= 1.3:
        raise ValueError("Zwei Punkte im Foto anklicken.")
    foto = anteil * voll_mm
    return {"foto_mm": round(foto, 1), "zollstock_mm": round(zollstock_mm, 1),
            "abweichung": round((foto / zollstock_mm - 1) * 100, 2)}


def kontrollen_mittel(liste: list[dict]) -> dict | None:
    """Mittlere Abweichung aller Prüfmessungen eines Balkens, None ohne Messung."""
    if not liste:
        return None
    werte = [k["abweichung"] for k in liste]
    return {"anzahl": len(werte), "mittel": round(sum(werte) / len(werte), 2), "min": min(werte), "max": max(werte)}


def zahl(daten: dict, feld: str, von: float, bis: float, name: str) -> float:
    wert = daten.get(feld)
    if isinstance(wert, bool) or not isinstance(wert, (int, float)) or not von <= wert <= bis:
        raise ValueError(f"{name}: bitte {von / 10:g} bis {bis / 10:g} cm eingeben.")
    return float(wert)


def masse_pruefen(daten: dict) -> dict:
    return {"laenge_mm": zahl(daten, "laenge_mm", 50, 20000, "Länge"),
            "breite_mm": zahl(daten, "breite_mm", 10, 500, "Breite"),
            "hoehe_mm": zahl(daten, "hoehe_mm", 10, 500, "Höhe"),
            "holzart": str(daten.get("holzart", "")).strip()[:60]}


def form_pruefen(daten: dict) -> dict:
    """Handmaße der echten Form (form.py, Jan 03.12.2026): Querschnitt B und H am Anfang, in der Mitte und am Ende
    der Aufnahme, Länge jeder der vier Kanten. Leere Felder fallen weg."""
    aus: dict = {"querschnitte": {}, "kanten_mm": {}}
    for stelle in ("anfang", "mitte", "ende"):
        q = (daten.get("querschnitte") or {}).get(stelle) or {}
        werte = {f: zahl(q, f, 10, 500, name) for f, name in (("breite_mm", "Breite"), ("hoehe_mm", "Höhe"))
                 if q.get(f) not in (None, "")}
        if werte:
            aus["querschnitte"][stelle] = werte
    for kante in ("12", "23", "34", "41"):
        k = daten.get("kanten_mm") or {}
        if k.get(kante) not in (None, ""):
            aus["kanten_mm"][kante] = zahl(k, kante, 50, 20000, f"Kante {kante[0]}|{kante[1]}")
    return {n: v for n, v in aus.items() if v}


def neue_id(letzte_nr: int, vorhandene: list[str]) -> tuple[str, int]:
    """Nächste Balken-ID B001, B002, ... Eine einmal vergebene Nummer kommt nie wieder."""
    nummern = [int(v[1:]) for v in vorhandene if v[:1] == "B" and v[1:].isdigit()]
    nr = max([letzte_nr, *nummern]) + 1
    return f"B{nr:03d}", nr


def einzeln_name(balken: str, nr: int, zeit: str, endung: str) -> str:
    return f"{balken}_S1_{nr + 1:03d}_einzeln_{zeit}{endung}"


def foto_name(balken: str, seite: str, nr: int, mitte: float, zeit: str, endung: str) -> str:
    return f"{balken}_S{seite}_{nr + 1:02d}_{round(mitte):05d}mm_{zeit}{endung}"


def ist_dng(daten: bytes) -> bool:
    """DNG ist ein TIFF (Kopf II*0 oder MM0*). Mehr prüft der Mac nicht, entwickelt wird später."""
    return daten[:4] in (b"II*\x00", b"MM\x00*")


def roh_name(datei: str) -> str:
    """Das DNG liegt neben dem Foto mit gleichem Namen: ..._S1_....heic -> ..._S1_....dng"""
    return datei.rsplit(".", 1)[0] + ".dng"


def endung_von(daten: bytes) -> str:
    """Dateiart aus den ersten Bytes, ValueError bei allem, was kein Foto ist."""
    if daten[:3] == b"\xff\xd8\xff":
        return ".jpg"
    if daten[4:8] == b"ftyp" and daten[8:12] in (b"heic", b"heix", b"mif1", b"msf1", b"heim", b"heis"):
        return ".heic"
    if daten[:8] == b"\x89PNG\r\n\x1a\n":
        return ".png"
    raise ValueError("Vom iPhone kam kein Foto. Im Kurzbefehl unter „Datei“ das Foto auswählen.")


def raster_fuers_handy(q: dict) -> dict | None:
    """Raster der Mac-Seite für die iPhone-App. q aus der Abfrage von /live.jpg: r = Rasterweite als Anteil der
    langen Bildseite (ganzes Bild), w = Rasterweite in mm, g = 1 bei gemessenem Bildwinkel. Ungültig oder ohne
    Plan: None, die App zeigt dann ein Raster ohne Maß."""
    try:
        anteil, mm = float(q["r"]), float(q["w"])
    except (KeyError, TypeError, ValueError):
        return None
    if not (0.005 <= anteil <= 1 and 1 <= mm <= 10000):
        return None
    cm = f"{mm / 10:.1f}".rstrip("0").rstrip(".").replace(".", ",")
    return {"anteil": round(anteil, 5), "text": f"Raster {'' if q.get('g') == '1' else 'etwa '}{cm} cm"}
