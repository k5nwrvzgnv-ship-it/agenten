"""Morgen- und Abendschleife, Entscheidungen, Herzschlag und Zuordnung der Meldungen (ohne Netz, getestet).

Herzschlag data/lernen/schleifen.json: je Tag, welche Schleife gelaufen ist (Abnahme am Handy, Abendnachricht).
  {"tage": {"2026-12-28": {"morgen": "07:30", "abfrage": ["12:30", "18:00"], "abend": "20:30",
                           "test": ["holzschutz"], "dran": ["morgen", "abfrage", "abend"]}},   # dran: was fällig war
   "proben": [{"zeit": "...", "art": "morgen"}]}
Die Proben (lernen.py --probe) stehen getrennt und zählen nicht für „Tage am Stück“.

Zuordnung data/lernen/meldungen.json: Meldungs-ID -> Zweck, damit jeder Klick seinem Zweck zugeordnet wird.
  {"meldungen": {"<id>": {"art": "abfrage|test|einladung|plan|entscheidung", "daten": {...}, "zeit": "..."}}}
  plan: {"datum", "knoepfe": {Beschriftung: Block-ID}}, entscheidung: {"id"}, einladung: {"modul", "block"},
  grundlage: {"modul", "thema", "schritt"} (grundlagen.py).
"""

from datetime import date, datetime, timedelta

import lernplan
from lerntexte import Nachricht, aufzaehlen, ergebnis, gewusst, kuerzen, mehrzahl

SCHLEIFEN = ("morgen", "abfrage", "abend")
SCHLEIFE_TEXT = {"morgen": "Plan am Morgen", "abfrage": "Abfrage", "abend": "Rückblick"}
AUFHEBEN_TAGE = 30          # Herzschlag
ZUORDNUNG_TAGE = 120        # Knöpfe einer Entscheidung können lange gelten
MESSZEIT_TAGE = 14
MIN_BEWERTUNGEN = 10
ERLEDIGT_VOR, STARTEN_VOR = "Erledigt: ", "Starten: "
GRUNDLAGE = "grundlage:"  # Zuordnung eines Knopfs im Plan: grundlage:<modul>:<thema> statt einer Block-ID
PLAN_AENDERN, AENDERN = "Plan ändern", "aendern:"  # Zuordnung aendern:<Tag>
ANRUF_WEG = "Claude-App am Rechner, Chat im Ordner telefon, Knopf mit den fünf Balken"
# Was Jan an einem Tag anders haben kann (data/lernen/tageswunsch.json), dazu je Modul „Zuerst …“
WUENSCHE = {"Nur ein Block": {"bloecke": 1}, "Nur Karten": {"bloecke": 0}, "Ganz frei": {"frei": True}, "Wie geplant": {}}
ZUERST_VOR = "Zuerst "
MAX_KNOPF = 40


# ---------- Herzschlag ----------

def herzschlag(daten: dict, schleife: str, jetzt: datetime, wert: str | None = None, probe: bool = False,
               woche: lernplan.Woche | None = None) -> None:
    """Lauf einer Schleife vermerken. abfrage/test sammeln Werte (Uhrzeit der Abfrage, Modul des Tests). Mit woche
    wird festgehalten, was an diesem Tag dran ist: Ändert Jan die Woche später, bleibt die Reihe der Tage richtig."""
    if probe:
        daten.setdefault("proben", []).append({"zeit": jetzt.isoformat(timespec="seconds"), "art": schleife})
        daten["proben"] = daten["proben"][-50:]
        return
    tag = daten.setdefault("tage", {}).setdefault(jetzt.date().isoformat(), {})
    if woche is not None:
        tag["dran"] = list(faellige(jetzt.date(), woche))
    if schleife in ("abfrage", "test"):
        tag.setdefault(schleife, [])
        if (wert or "") not in tag[schleife]:
            tag[schleife].append(wert or "")
    else:
        tag[schleife] = jetzt.strftime("%H:%M")
    grenze = (jetzt.date() - timedelta(days=AUFHEBEN_TAGE)).isoformat()
    daten["tage"] = {t: v for t, v in daten["tage"].items() if t >= grenze}


def gelaufen(daten: dict, tag: date, schleife: str) -> bool:
    return bool(daten.get("tage", {}).get(tag.isoformat(), {}).get(schleife))


def abfrage_gelaufen(daten: dict, tag: date, slot: str) -> bool:
    return slot in daten.get("tage", {}).get(tag.isoformat(), {}).get("abfrage", [])


def faellige(tag: date, woche: lernplan.Woche | None = None) -> tuple[str, ...]:
    """Schleifen, die an diesem Tag dran sind. An Tagen ohne Abfrage (z. B. Montag, Wochenende, Feiertag) fehlt sie
    nicht. Ohne woche: alle drei."""
    return SCHLEIFEN if woche is None or woche.abfragetag(tag) else ("morgen", "abend")


def am_stueck(daten: dict, heute: date, woche: lernplan.Woche | None = None) -> int:
    """Tage am Stück bis heute, an denen alles lief, was dran war."""
    n, tag = 0, heute
    while all(gelaufen(daten, tag, s)
              for s in daten.get("tage", {}).get(tag.isoformat(), {}).get("dran") or faellige(tag, woche)):
        n += 1
        tag -= timedelta(days=1)
    return n


def schleifen_text(daten: dict, heute: date, woche: lernplan.Woche | None = None) -> str:
    tag = daten.get("tage", {}).get(heute.isoformat(), {})
    dran = faellige(heute, woche)
    teile = []
    for s in SCHLEIFEN:
        if s == "abfrage" and tag.get("abfrage"):
            teile.append(mehrzahl(len(tag["abfrage"]), "Abfrage", "Abfragen"))
        elif tag.get(s):
            teile.append(SCHLEIFE_TEXT[s])
    fehlt = [SCHLEIFE_TEXT[s] for s in dran if not tag.get(s)]
    n = am_stueck(daten, heute, woche)
    satz = f"Heute gelaufen: {aufzaehlen(teile) or 'nichts'}."
    if fehlt:
        satz += f" Nicht gelaufen: {aufzaehlen(fehlt)}."
    if "abfrage" not in dran and (woche is None or woche.telegram_lernen != "nie"):
        satz += " Karten gab es heute nicht."
    return satz + f" Ohne Ausfall: {mehrzahl(n, 'Tag', 'Tage')} am Stück."


# ---------- Zuordnung der Meldungen ----------

def merken(daten: dict, meldung_id: str, art: str, inhalt: dict, jetzt: datetime) -> None:
    alle = daten.setdefault("meldungen", {})
    alle[meldung_id] = {"art": art, "daten": inhalt, "zeit": jetzt.isoformat(timespec="seconds")}
    grenze = (jetzt - timedelta(days=ZUORDNUNG_TAGE)).isoformat()
    daten["meldungen"] = {i: m for i, m in alle.items() if m["zeit"] >= grenze}


def zweck(daten: dict, meldung_id: str | None) -> dict | None:
    return daten.get("meldungen", {}).get(meldung_id) if meldung_id else None


# ---------- Bausteine ----------

def block_kurz(b: lernplan.Block, kurz: dict[str, str]) -> str:
    return f"{b.titel} {kurz.get(b.modul, b.modul)}"


def block_zeile(b: lernplan.Block, namen: dict[str, str]) -> str:
    nr = f" ({b.nr} von {b.anzahl})" if b.anzahl > 1 else ""
    thema = f": „{b.thema}“" if b.thema else ""
    link = f" · {b.link}" if b.link else ""
    blatt = " · Blatt im Anhang" if b.blatt else ""
    notiz = f" · {b.notiz}" if b.notiz else ""
    stand = " · erledigt" if b.status == "erledigt" else ""
    zuerst = " · beginnt mit der Grundlage" if b.grundlage and b.status == "offen" else ""
    return (f"{lernplan.uhr(b.beginn)} bis {lernplan.uhr(b.ende)} · {namen.get(b.modul, b.modul)} · "
            f"{b.titel}{thema}{nr}, {b.minuten} Minuten{zuerst}{blatt}{notiz}{link}{stand}")


def bloecke_kurz(bloecke: list[lernplan.Block], kurz: dict[str, str]) -> str:
    return aufzaehlen([f"{lernplan.uhr(b.beginn)} {block_kurz(b, kurz)}" for b in bloecke])


def plan_knoepfe(bloecke: list[lernplan.Block], kurz: dict[str, str]) -> tuple[list[list[str]], dict[str, str]]:
    """Je offenem Block ein Knopf: Eingangstest „Starten: …“, sonst „Erledigt: …“. Vor einem Lernblock mit offener
    Grundlage steht „Starten: Grundlage …“. Gibt (Knöpfe, Beschriftung -> Block-ID oder Grundlage) zurück."""
    zeilen, zuordnung = [], {}
    for b in bloecke:
        if b.status != "offen":
            continue
        if b.grundlage and b.thema_id:
            start = f"{STARTEN_VOR}Grundlage {b.grundlage}"
            zeilen.append([start])
            zuordnung[start] = f"{GRUNDLAGE}{b.modul}:{b.thema_id}"
        vor = STARTEN_VOR if b.art == "eingangstest" else ERLEDIGT_VOR
        text, n = kuerzen(vor + block_kurz(b, kurz), MAX_KNOPF), 1
        while text in zuordnung:  # zwei gleiche Blöcke am Tag brauchen zwei Knöpfe
            n += 1
            text = kuerzen(vor + block_kurz(b, kurz), MAX_KNOPF - 9) + f" ({n}. Mal)"
        zeilen.append([text])
        zuordnung[text] = b.id
    return zeilen, zuordnung


def karten_heute(module: dict, tag: date) -> dict[str, tuple[int, int]]:
    """(gewusst, bewertet) je Modul an einem Tag, über Abfrage und Eingangstest."""
    ergebnis_ = {}
    beginn = datetime.combine(tag, datetime.min.time(), lernplan.ZONE)
    ende = beginn + timedelta(days=1)
    for name, m in module.items():
        es = [e for e in m.verlauf if beginn <= datetime.fromisoformat(e["zeit"]) < ende]
        if es:
            ergebnis_[name] = (sum(1 for e in es if e["bewertung"] >= 3), len(es))
    return ergebnis_


def karten_satz(je_modul: dict[str, tuple[int, int]], wann: str) -> str:
    if not je_modul:
        return f"{wann} keine Karte bewertet."
    r = sum(x[0] for x in je_modul.values())
    n = sum(x[1] for x in je_modul.values())
    return f"{wann} {mehrzahl(n, 'Karte', 'Karten')} bewertet, {r} gewusst."


def je_modul_satz(je_modul: dict[str, tuple[int, int]], namen: dict[str, str]) -> str:
    teile = [f"{namen.get(m, m)} {r} von {n}" for m, (r, n) in je_modul.items()]
    return f"Je Modul: {aufzaehlen(teile)}." if teile else ""


def wartet_text(entscheidungen_offen: int, bloecke_offen: int, entwuerfe: int) -> str:
    teile = []
    if bloecke_offen:
        teile.append(mehrzahl(bloecke_offen, "Block von heute", "Blöcke von heute"))
    if entscheidungen_offen:
        teile.append(mehrzahl(entscheidungen_offen, "Entscheidung", "Entscheidungen"))
    if entwuerfe:
        teile.append(mehrzahl(entwuerfe, "Entwurf", "Entwürfe"))
    return (aufzaehlen(teile) + ".") if teile else "nichts."


def naechstes_text(jetzt: datetime, woche: lernplan.Woche, bloecke: list[lernplan.Block],
                   kurz: dict[str, str], abfragen_offen: list) -> str:
    """Was als Nächstes kommt: nächster offener Block, sonst nächste Abfrage, sonst Rückblick oder Plan morgen."""
    kommende = [b for b in bloecke if b.status == "offen" and b.ende > jetzt]
    if kommende:
        b = kommende[0]
        wann = "jetzt" if b.beginn <= jetzt else f"um {lernplan.uhr(b.beginn)}"
        return f"{wann} {block_kurz(b, kurz)}."
    abend = datetime.combine(jetzt.date(), woche.abend, lernplan.ZONE)
    for z in abfragen_offen:
        t = datetime.combine(jetzt.date(), z, lernplan.ZONE)
        if t > jetzt and t < abend:
            return f"Karten um {lernplan.uhr(t)}."
    if jetzt < abend:
        return f"Rückblick um {lernplan.uhr(woche.abend)}."
    return f"morgen um {lernplan.uhr(woche.morgen)} der neue Plan."


# ---------- Morgen ----------

def morgen_nachricht(tag: date, heute: date, bloecke: list[lernplan.Block], namen: dict[str, str],
                     kurz: dict[str, str], gestern: dict[str, tuple[int, int]], entscheidungen: int,
                     woche: lernplan.Woche, hinweise: list[str], dateien: list[str], abfrage_zeiten=None,
                     anstehend: list[str] = ()) -> tuple[Nachricht, dict]:
    """Tagesplan mit Knopf je Block. entscheidungen: wie viele gleich danach kommen, abfrage_zeiten: Abfragen an
    diesem Tag (None: alle aus der Woche), anstehend: Sätze zu Prüfungen heute und morgen. Gibt (Nachricht,
    Beschriftung -> Block-ID) zurück."""
    zeiten_tag = woche.abfrage_zeiten if abfrage_zeiten is None else abfrage_zeiten
    minuten = sum(b.minuten for b in bloecke)
    wann = lernplan.tag_text(tag, heute)
    if bloecke:
        kopf = f"Dein Plan für {wann}: {mehrzahl(len(bloecke), 'Block', 'Blöcke')}, {minuten} Minuten."
        erster = next((b for b in bloecke if b.status == "offen"), bloecke[0])
        naechstes = f"um {lernplan.uhr(erster.beginn)} {block_kurz(erster, kurz)}."
        if len(bloecke) > 1:
            naechstes += " Alle Blöcke stehen unten."
    elif woche.lerntag(tag):
        kopf = f"Für {wann} ist kein Lernblock geplant."
        naechstes = "nur die Karten." if zeiten_tag or woche.telegram_lernen == "nie" else "nichts weiter."
    else:
        kopf = f"{wann.capitalize()} ist kein Lerntag."
        naechstes = anstehend[0] if anstehend else "nichts weiter."
    zeiten = aufzaehlen([lernplan.uhr(z) for z in zeiten_tag])
    wartet = {0: "nichts.", 1: "1 Entscheidung, sie kommt gleich."}.get(
        int(entscheidungen), f"{int(entscheidungen)} Entscheidungen, sie kommen gleich.")
    zeilen = [block_zeile(b, namen) for b in bloecke]
    karten = (f"Karten kommen um {zeiten}, je höchstens {woche.abfrage_minuten} Minuten." if zeiten_tag
              else f"Tests, Grundlagen und Karten machst du im Gespräch: {ANRUF_WEG}." if woche.telegram_lernen == "nie"
              else "An diesem Tag kommen keine Karten.")
    einzelheiten = "\n".join(
        list(anstehend[1:] if not bloecke and not woche.lerntag(tag) else anstehend)
        + ([("Blöcke:\n" + "\n".join(zeilen))] if zeilen else [])
        + [karten]
        + (["Die Blöcke zum Eintragen in deinen Kalender sind im Anhang."] if bloecke else [])
        + hinweise)
    knoepfe, zuordnung = plan_knoepfe(bloecke, kurz)
    return Nachricht(ergebnis(kopf, karten_satz(gestern, "gestern"), wartet, naechstes, einzelheiten),
                     knoepfe, dateien), zuordnung


def aendern_frage(tag: date, heute: date, zuerst: dict[str, str]) -> tuple[Nachricht, dict]:
    """Was soll an diesem Tag anders sein? zuerst: Modul -> Kurzname. Gibt (Nachricht, Beschriftung -> Wunsch) zurück."""
    wahl = {**{f"{ZUERST_VOR}{k}": {"zuerst": m} for m, k in zuerst.items()}, **WUENSCHE}
    knoepfe = list(wahl)
    return Nachricht(f"Was soll {lernplan.tag_text(tag, heute)} anders sein?\nWas wegfällt, rückt auf die nächsten Tage.",
                     [knoepfe[i:i + 2] for i in range(0, len(knoepfe), 2)]), wahl


# ---------- Entscheidungen ----------

def proben_satz(proben: list[tuple], ziel: float | None) -> str:
    """Ergebnisse der Proben (lernplan.proben) mit Vergleich der letzten Quote, höchstens die letzten drei."""
    if not proben:
        return ""
    saetze = [f"{titel} am {tag:%d.%m.}: {antwort}." for titel, tag, antwort, _ in proben[-3:]]
    quoten = [wert for *_, wert in proben if wert is not None]
    if quoten and ziel:
        saetze.append(f"Das liegt {'über' if quoten[-1] >= ziel else 'unter'} deinem Ziel von {lernplan.prozent(ziel)}."
                      if len(proben) == 1 else
                      f"Die letzte Quote liegt {'über' if quoten[-1] >= ziel else 'unter'} deinem Ziel.")
    return " ".join(saetze) + "\n"


def entscheidung_nachricht(e: dict, heute: date, pruefung: lernplan.Pruefung | None, messung: tuple[int, int] | None,
                           ziel: float | None, namen: dict[str, str], proben: list[tuple] = ()) -> Nachricht:
    """Die Entscheidung des Tages mit ihren Knöpfen. messung: (gewusst, bewertet) der letzten 14 Tage, None ohne
    Karten. proben: Ergebnisse der Probeprüfungen des Moduls (lernplan.proben)."""
    knoepfe = list(e.get("knoepfe", []))
    if e.get("art") == "ergebnis":
        return Nachricht(f"{e['frage']}\nIch merke es mir für den Entscheidungstag.",
                         [knoepfe[i:i + 2] for i in range(0, len(knoepfe), 2)])
    if e.get("art") == "antreten" and pruefung is not None:
        frist = pruefung.abmeldefrist
        if frist and heute >= frist and lernplan.MORGEN_NOCHMAL in knoepfe:
            knoepfe.remove(lernplan.MORGEN_NOCHMAL)
        if pruefung.beginn and not pruefung.zeit_offen:
            wann = f"{lernplan.tag_text(pruefung.beginn.date(), heute)}, {lernplan.uhr(pruefung.beginn)}"
        elif pruefung.beginn:
            wann = lernplan.tag_text(pruefung.beginn.date(), heute)
        else:
            wann = pruefung.termin or "Termin offen"
        name = namen.get(pruefung.modul, pruefung.modul)
        if messung is None:
            gemessen = "Für dieses Modul habe ich keine Karten, also keine Messung."
        elif messung[1] < MIN_BEWERTUNGEN:
            gemessen = (f"In den letzten {MESSZEIT_TAGE} Tagen gab es erst {mehrzahl(messung[1], 'Bewertung', 'Bewertungen')}."
                        f" Das reicht nicht für eine Aussage. Ziel war {lernplan.prozent(ziel or 0)}.")
        else:
            quote = messung[0] / messung[1]
            vergleich = "über" if quote > (ziel or 0) else ("genau auf" if quote == ziel else "unter")
            gemessen = (f"Gemessen: {gewusst(*messung)} in den letzten {MESSZEIT_TAGE} Tagen, also "
                        f"{lernplan.prozent(quote)}. Das liegt {vergleich} deinem Ziel von {lernplan.prozent(ziel or 0)}.")
        bis = lernplan.tag_text(frist, heute) if frist else "zur Frist"
        text = (f"Entscheidung heute: Trittst du in {name} an? {pruefung.art[:1].upper()}{pruefung.art[1:]} {wann}.\n"
                f"{proben_satz(proben, ziel)}{gemessen}\n"
                f"Abmelden machst du selbst in emma, spätestens bis {bis}.\n"
                "Mit der Abmeldung geht der Freiversuch verloren (RSPO § 16 Abs. 8).")
        return Nachricht(text, [knoepfe])
    if e.get("art") == "konflikt" and e.get("pruefung"):
        frist = lernplan.datum(e.get("abmeldefrist"))
        if frist and frist >= heute:
            sommer = (f"„{lernplan.SOMMER}“: du meldest dich in emma ab, spätestens bis "
                      f"{lernplan.tag_text(frist, heute)}. Der Freiversuch geht dabei verloren.")
        elif frist:
            sommer = (f"Die Abmeldefrist war am {frist:%d.%m.} Ich schlage darum "
                      f"„{lernplan.ANTRETEN_PASST}“ vor.")
        else:
            sommer = f"„{lernplan.SOMMER}“: du meldest dich in emma ab. Der Freiversuch geht dabei verloren."
        text = (f"Entscheidung: {e['frage']}\n"
                "Ich habe nichts enger gepackt.\n"
                f"{sommer}\n"
                f"„{lernplan.ANTRETEN_PASST}“: ich plane nur, was vor die Prüfung passt.")
        return Nachricht(text, [lernplan.konflikt_knoepfe(e, heute)])
    if e.get("art") == "konflikt":
        text = (f"Entscheidung: {e['frage']}\n"
                "Ich habe nichts enger gepackt.\n"
                f"„{lernplan.NACH_FRIST}“ plant den Rest nach der Frist ein.\n"
                f"„{lernplan.WEGLASSEN}“ nimmt den Posten aus dem Plan.")
        return Nachricht(text, [knoepfe])
    if e.get("frist") and heute >= lernplan.datum(e["frist"]) and lernplan.MORGEN_NOCHMAL in knoepfe:
        knoepfe.remove(lernplan.MORGEN_NOCHMAL)  # am letzten Tag kein Aufschub mehr
    warum = f"\n{e['warum']}" if e.get("warum") else ""
    bis = f"\nIch brauche die Antwort bis {lernplan.tag_text(lernplan.datum(e['frist']), heute)}." if e.get("frist") else ""
    return Nachricht(f"Eine Frage an dich: {e['frage']}{warum}{bis}\nTippe einfach einen Knopf.", [knoepfe])


def antwort_nachricht(e: dict, antwort: str, heute: date, pruefung: lernplan.Pruefung | None,
                      wartet: str, naechstes: str, name: str = "", sommer: date | None = None,
                      zu_spaet: bool = False, nachfrage: bool = False) -> Nachricht:
    """Bestätigung einer Antwort. name: Modul, sommer: Anmeldeschluss im Sommersemester, zu_spaet: Jan hat
    „Ins Sommersemester“ nach der Abmeldefrist getippt (eingetragen ist dann „Antreten mit dem, was passt“),
    nachfrage: morgen kommt die Frage, ob die Abmeldung in emma geklappt hat."""
    nochmal = " Morgen früh frage ich nach, ob es geklappt hat." if nachfrage else ""
    if antwort == lernplan.MORGEN_NOCHMAL:
        return Nachricht(ergebnis("In Ordnung, ich frage morgen früh noch einmal.", "noch nichts entschieden.",
                                  wartet, naechstes))
    frist = lernplan.datum(e.get("abmeldefrist"))
    if zu_spaet:
        return Nachricht(ergebnis(f"Die Abmeldefrist war am {frist:%d.%m.} Abmelden geht nicht mehr.",
                                  f"eingetragen ist „{lernplan.ANTRETEN_PASST}“. Ich plane nur, was vor die Prüfung "
                                  "passt.", wartet, naechstes))
    if e.get("art") == "konflikt" and antwort == lernplan.SOMMER:
        bis = lernplan.tag_text(frist, heute) if frist else "zur Abmeldefrist"
        anmelden = f"Im Sommersemester meldest du dich neu an, bis {sommer:%d.%m.%Y}." if sommer else ""
        return Nachricht(ergebnis(
            f"Eingetragen: „{lernplan.SOMMER}“.",
            f"{name} ist aus dem Plan. Der Freiversuch für das Modul geht verloren (RSPO § 16 Abs. 8).",
            wartet, f"Melde dich selbst in emma ab, spätestens bis {bis}.",
            anmelden + " Karten und Blöcke für das Modul plane ich nicht mehr ein." + nochmal))
    if e.get("art") == "konflikt" and antwort == lernplan.ANTRETEN_PASST:
        return Nachricht(ergebnis(f"Eingetragen: „{lernplan.ANTRETEN_PASST}“.",
                                  "ich plane nur, was vor die Prüfung passt, und frage dazu nicht noch einmal.",
                                  wartet, naechstes))
    kopf = f"Eingetragen: „{antwort}“."
    if e.get("art") == "ergebnis":
        return Nachricht(ergebnis(kopf, f"{e['titel']} mit Ergebnis.", wartet, naechstes))
    erledigt = "deine Antwort ist festgehalten, der Plan richtet sich danach."
    einzelheiten = ""
    if e.get("art") == "antreten" and antwort == lernplan.ABMELDEN and pruefung is not None:
        bis = lernplan.tag_text(pruefung.abmeldefrist, heute) if pruefung.abmeldefrist else "zur Frist"
        naechstes = f"Melde dich selbst in emma ab, spätestens bis {bis}."
        einzelheiten = ("Der Freiversuch geht mit der Abmeldung verloren (RSPO § 16 Abs. 8). "
                        "Karten und Blöcke für das Modul plane ich nicht mehr ein." + nochmal)
    return Nachricht(ergebnis(kopf, erledigt, wartet, naechstes, einzelheiten))


# ---------- Abend ----------

def abend_nachricht(heute: date, bloecke: list[lernplan.Block], karten: dict[str, tuple[int, int]],
                    tests: list[tuple[str, dict]], morgen: list[lernplan.Block], konflikte: list[lernplan.Konflikt],
                    entscheidungen_offen: list[dict], entwuerfe: list[str], namen: dict[str, str],
                    kurz: dict[str, str], herz: str, hinweise: list[str],
                    grundlagen: list[str] = ()) -> tuple[Nachricht, dict]:
    """Rückblick nur aus Daten, Plan für morgen, Offenes. Knöpfe für heute noch offene Blöcke."""
    erledigt_b = [b for b in bloecke if b.status == "erledigt"]
    offen_b = [b for b in bloecke if b.status == "offen"]
    n_karten = sum(x[1] for x in karten.values())
    karten_teil = f"{mehrzahl(n_karten, 'Karte', 'Karten')} hast du bewertet."
    sind = "ist" if 1 in (len(erledigt_b), len(bloecke)) else "sind"
    kopf = (f"Rückblick auf heute: {len(erledigt_b)} von {mehrzahl(len(bloecke), 'Block', 'Blöcken')} {sind} fertig, "
            + karten_teil if bloecke else f"Rückblick auf heute: {karten_teil}")
    r = sum(x[0] for x in karten.values())
    erledigt = f"{mehrzahl(n_karten, 'Karte', 'Karten')}, {r} davon gewusst." if n_karten else "keine Karte."
    for name, e in tests:
        if e.get("beantwortet"):
            erledigt += f" Test {kurz.get(name, name)}: {gewusst(e['treffer'], e['beantwortet'])}."
    if grundlagen:
        erledigt += f" {'Grundlage' if len(grundlagen) == 1 else 'Grundlagen'}: {aufzaehlen(grundlagen)}."
    wartet = wartet_text(len(entscheidungen_offen), 0, len(entwuerfe))
    if offen_b:
        wartet = f"{mehrzahl(len(offen_b), 'Block rückt', 'Blöcke rücken')} nach. " + (
            wartet if wartet != "nichts." else "Sonst nichts.")
    if morgen:
        naechstes = f"morgen um {lernplan.uhr(morgen[0].beginn)} {block_kurz(morgen[0], kurz)}."
        if len(morgen) > 1:
            naechstes += " Der ganze Plan steht unten."
    else:
        naechstes = "morgen ist kein Lernblock geplant."
    teile = [herz, je_modul_satz(karten, namen)]
    if offen_b:
        teile.append("Offen geblieben, rückt nach: " + aufzaehlen([block_kurz(b, kurz) for b in offen_b]) + ".")
    if morgen:
        teile.append("Plan für morgen:\n" + "\n".join(block_zeile(b, namen) for b in morgen))
    for k in sorted(konflikte, key=lambda k: k.frist):
        teile.append(f"„{k.titel} {kurz.get(k.modul, k.modul)}“ passt nicht mehr vor den {k.frist:%d.%m.} "
                     f"Es fehlen etwa {lernplan.stunden_text(k.fehlstunden)}.")
    if konflikte:
        teile.append("Ich habe nichts enger gepackt. Was du entscheiden musst, lege ich dir morgens vor, "
                     "einzeln und frühestens nach dem Eingangstest des Moduls.")
    if entscheidungen_offen:
        teile.append("Offene Entscheidungen: " + "; ".join(f"„{e['frage']}“" for e in entscheidungen_offen)
                     + ". Die Knöpfe in der Nachricht vom Morgen gelten weiter.")
    if entwuerfe:
        teile.append("In der Freigabe warten: " + "; ".join(f"„{t}“" for t in entwuerfe)
                     + ". Freigeben kannst du sie im Menü unter „Entwürfe“.")
    knoepfe, zuordnung = plan_knoepfe(offen_b, kurz)
    return Nachricht(ergebnis(kopf, erledigt, wartet, naechstes, "\n".join([t for t in teile if t] + hinweise)),
                     knoepfe), zuordnung


def block_nachricht(erledigt_block: lernplan.Block, bloecke: list[lernplan.Block], kurz: dict[str, str],
                    wartet: str, naechstes: str) -> tuple[Nachricht, dict]:
    """Antwort auf „Erledigt“: Stand des Tages, Knöpfe für die übrigen offenen Blöcke."""
    fertig = sum(1 for b in bloecke if b.status == "erledigt")
    knoepfe, zuordnung = plan_knoepfe(bloecke, kurz)
    kopf = f"Gut, das ist erledigt: {block_kurz(erledigt_block, kurz)}."
    return Nachricht(ergebnis(kopf, f"heute {fertig} von {mehrzahl(len(bloecke), 'Block', 'Blöcken')}.", wartet,
                              naechstes), knoepfe), zuordnung
