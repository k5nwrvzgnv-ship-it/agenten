"""Literatursuche je Modul (Jan 21.12.2026): Fachbücher und Papers, die dünne Vorlesungen und verpasste Termine
auffüllen, hartnäckig bis jedes Thema genug geprüfte Treffer hat.

Ablauf (durchfuehren):
1. Python liest den Prüfungsplan (data/lernen/<modul>/pruefungsplan.json) und ordnet die Themen ab SCORE_AB nach
   Lücke (luecken): Wichtigkeit, keine Aufnahme (Termin verpasst oder nicht aufgezeichnet), wenig Material.
2. Bis zu RUNDEN Suchrunden. Claude (anspruchsvoll, WebSearch/WebFetch) schreibt runde_<n>.json (FORMAT), Python
   prüft das Format (eine Nachbesserung in derselben Sitzung) und jeden Treffer mit DOI gegen OpenAlex, sonst
   Crossref (Titel, Jahr, Autor wie recherche.doi_vergleichen). OpenAlex nennt dabei auch eine freie PDF-Fassung.
   Jede neue Runde sucht nur noch für Themen mit weniger als ZIEL_JE_THEMA gültigen Treffern und bekommt die
   bisherigen Treffer und erfolglosen Suchen, damit sie anders sucht statt dasselbe noch einmal.
3. Freie PDFs (Adresse auf der uni-Liste in [webfetch]) lädt Python nach data/literatur/open_access/, Herkunft in
   data/literatur/quellen.json. literatur.py macht im nächsten Lauf die Textfassung.
4. Literaturliste.md (je Thema nach Lücke, mit Zugang und Kapitel) und Springer-Bestellzettel.md (Titel für Jans
   Mitbewohnerin mit Link und Dateinamen). Ihren Zugang nutzt der Agent nicht. Jan legt die PDFs nach
   data/literatur/springer/; die Herkunftszeilen dafür stehen schon in quellen.json. Lizenzierte Werke nur für
   Jans eigenes Lernen, nicht weitergeben (wie literatur.py).

Ablage data/literatursuche/<auftrag>/, stand.json hält Kosten und fertige Runden: ein neuer Anlauf (Kontingent,
Lauffehler) setzt fort und bezahlt nichts doppelt.

Ohne Netz testbar: alles bis "Netz (dünn)".
"""

import json
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import quote, urlsplit

from agentkit import abruf

import recherche

ORDNER = "literatursuche"
RUNDEN = 3
ZIEL_JE_THEMA = 2
SCORE_AB = 3
GRENZE_USD = 30.0
LAUF_USD = 4.0
TREFFER_MAX = 40  # je Runde
ARTEN = ("buch", "kapitel", "artikel", "dissertation", "bericht", "merkblatt")
ZUGAENGE = ("frei", "springer", "verlag", "bibliothek")
SPRINGER_ORDNER = "springer"
FREI_ORDNER = "open_access"
DOI = re.compile(r"^10\.\d{4,9}/\S+$")
ISBN = re.compile(r"^(97[89])?\d{9}[\dX]$")
AUFNAHME = re.compile(r"\bDL\s*\d|Transkript|Aufnahme|Aufzeichnung", re.I)

FORMAT = """{
  "treffer": [
    {"themen": ["<Themen-ID aus der Liste>"], "art": "buch|kapitel|artikel|dissertation|bericht|merkblatt",
     "titel": "<Titel des Werks bzw. des Kapitels>", "autoren": ["Nachname, Vorname"], "jahr": 2021,
     "verlag": "<Verlag oder Zeitschrift>", "buch": "<bei Kapitel: Titel des Buchs, sonst leer>",
     "doi": "<10.xxxx/... oder leer>", "isbn": "<nur Ziffern, oder leer>", "url": "<Seite des Werks>",
     "kapitel": "<welche Kapitel/Seiten lesen, z. B. Kap. 4, S. 61-88>",
     "nutzen": "<1-2 Sätze: was es zur Prüfung beiträgt, das Vorlesung und Kursmaterial nicht haben>",
     "zugang": "frei|springer|verlag|bibliothek"}
  ],
  "erfolglos": [{"thema": "<Themen-ID>", "gesucht": "<Suchbegriffe und Orte, die nichts Brauchbares brachten>"}]
}"""

PROMPT = """Literatursuche für Jans Prüfungsvorbereitung, Modul {modul} (Holzingenieurwesen M.Sc., HNEE).
Jan war bei vielen Terminen nicht da, die Vorlesungen sind dünn. Gesucht sind Fachbücher, Buchkapitel, Papers,
Dissertationen und Fachberichte, die die Prüfungsthemen unten so erklären, dass Jan damit die Prüfung besteht:
Grundlagen und Begriffe, Verfahren, Zahlen, Beispiele aus der Praxis.{hinweis}

Runde {runde} von {runden}. Such für diese Themen (wichtigste zuerst):
{themen}
{bisher}
So suchst du (hartnäckig, aber nichts erfinden):
- Deutsch und Englisch, mit Fachbegriffen aus den Lernzielen und ihren Synonymen.
- Orte: SpringerLink (Lehrbücher, Springer Vieweg, Zeitschriften wie European Journal of Wood and Wood Products,
  Construction Robotics), Wiley/Ernst & Sohn (Bautechnik), Elsevier (Automation in Construction), Hanser, Beuth,
  Hochschulschriften (Dissertationen, Masterarbeiten mit Volltext), Fraunhofer, Thünen, Informationsdienst Holz,
  Google Scholar, OpenAlex, Semantic Scholar.
- Bevorzugt: Lehrbücher und Übersichtsartikel vor Spezialstudien; deutsche Holzbau-Praxis vor fernen Beispielen.
- Was schon im Kursmaterial oder in data/literatur/uebersicht.md steht, nicht noch einmal vorschlagen.
- Nur Werke, die es wirklich gibt und die du auf einer Seite gesehen hast. DOI immer angeben, wenn es eine gibt
  (Python prüft jede DOI); ISBN bei Büchern ohne DOI. Lieber weniger Treffer als ein unsicherer.
- zugang: "frei" nur, wenn der Volltext ohne Anmeldung zu haben ist; "springer" für alles mit DOI 10.1007/...
  oder auf link.springer.com; "verlag" für andere Bezahlangebote; "bibliothek" für gedruckte Bücher ohne E-Book.
- Erfolglose Suchen unter "erfolglos" festhalten (Begriffe und Orte), damit die nächste Runde anders sucht.
- Höchstens {treffer_max} Treffer.

Schreib das Ergebnis als JSON nach {pfad}, genau in diesem Format:
{format}
"""

PROMPT_NACHBESSERN = """{pfad} ist nicht in Ordnung:
{fehler}
Korrigier die Datei (nur diese Stellen, nichts erfinden). Kannst du einen Treffer nicht belegen, lass ihn weg."""


class SuchFehler(Exception):
    """Literatursuche gescheitert (kein gültiges Ergebnis). Der Text geht an Jan."""


@dataclass
class Ergebnis:
    zeilen: list[str] = field(default_factory=list)
    dateien: list[Path] = field(default_factory=list)
    treffer: list[dict] = field(default_factory=list)
    luecken: list[dict] = field(default_factory=list)
    usd: float = 0.0


# --- Lücken aus dem Prüfungsplan ---

def _quellen(thema: dict) -> list[str]:
    return [str(q) for q in thema.get("quellen") or [] if str(q).strip()]


def luecken(plan: dict, score_ab: int = SCORE_AB, themen: set[str] | None = None) -> list[dict]:
    """Themen des Prüfungsplans, nach Lücke sortiert (prio hoch zuerst).

    prio = 2 * Score, +2 ohne Aufnahme unter den Quellen (Termin verpasst oder nicht aufgezeichnet),
    +1 bei höchstens zwei Quellen. Mit themen nur diese (dann ohne Score-Grenze)."""
    erg = []
    for t in plan.get("themen", []):
        try:
            score = int(t.get("score") or 0)
        except (TypeError, ValueError):
            score = 0
        if themen is not None and t["id"] not in themen:
            continue
        if themen is None and score < score_ab:
            continue
        quellen = _quellen(t)
        aufnahme = any(AUFNAHME.search(q) for q in quellen)
        prio = 2 * score + (0 if aufnahme else 2) + (1 if len(quellen) <= 2 else 0)
        lernziele = [z.get("text", "") if isinstance(z, dict) else str(z) for z in t.get("lernziele") or []]
        erg.append({"id": t["id"], "titel": t.get("titel", t["id"]), "score": score, "prio": prio,
                    "aufnahme": aufnahme, "quellen": quellen, "lernziele": [z for z in lernziele if z]})
    return sorted(erg, key=lambda x: (-x["prio"], x["id"]))


def _einfach(text: str) -> str:
    t = unicodedata.normalize("NFKD", (text or "").lower().replace("ß", "ss")).encode("ascii", "ignore").decode()
    return " ".join(re.findall(r"[a-z0-9]+", t))


def themen_aus_hinweis(hinweis: str, plan_themen: list[dict]) -> set[str] | None:
    """Themen, die Jans Schwerpunkt beim Namen nennt (ID oder erstes Wort des Titels, ab 6 Buchstaben),
    z. B. "Vortrag Thema 13 Maschinenfeedback" -> {"maschinenfeedback"}. Keins genannt: None (alle)."""
    h = f" {_einfach(hinweis)} "
    gewaehlt = set()
    for t in plan_themen:
        kandidaten = {_einfach(t["id"].replace("-", " "))}
        erstes = _einfach(t.get("titel", "")).split()[:1]
        kandidaten |= {w for w in erstes if len(w) >= 6}
        if any(k and f" {k}" in h for k in kandidaten):
            gewaehlt.add(t["id"])
    return gewaehlt or None


def themen_text(themen: list[dict]) -> str:
    zeilen = []
    for t in themen:
        lage = "keine Aufnahme" if not t["aufnahme"] else "mit Aufnahme"
        zeilen.append(f"- {t['id']}: {t['titel']} (Wichtigkeit {t['score']}/5, {lage}, {len(t['quellen'])} Quellen "
                      f"im Kurs: {'; '.join(t['quellen'][:4]) or 'keine'})")
        zeilen += [f"    Lernziel: {z}" for z in t["lernziele"][:6]]
    return "\n".join(zeilen)


# --- Prüfung der Runde ---

def doi_norm(doi: str) -> str:
    d = (doi or "").strip()
    d = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:\s*)", "", d, flags=re.I)
    return d.lower()


def isbn_norm(isbn: str) -> str:
    return re.sub(r"[^\dX]", "", (isbn or "").upper())


def treffer_fehler(t, nr: int, ids: set[str]) -> list[str]:
    ort = f"treffer[{nr}]"
    if not isinstance(t, dict):
        return [f"{ort}: muss ein Objekt sein"]
    f = []
    if not isinstance(t.get("themen"), list) or not t["themen"]:
        f.append(f"{ort}.themen: Liste mit mindestens einer Themen-ID")
    else:
        f += [f"{ort}.themen: {x!r} steht nicht in der Themenliste" for x in t["themen"] if x not in ids]
    if t.get("art") not in ARTEN:
        f.append(f"{ort}.art: eins von {', '.join(ARTEN)}")
    if t.get("zugang") not in ZUGAENGE:
        f.append(f"{ort}.zugang: eins von {', '.join(ZUGAENGE)}")
    for name in ("titel", "nutzen"):
        if not isinstance(t.get(name), str) or not t[name].strip():
            f.append(f"{ort}.{name}: fehlt")
    if not isinstance(t.get("autoren"), list) or not all(isinstance(a, str) for a in t["autoren"]):
        f.append(f"{ort}.autoren: Liste von Texten (bei Normen, Merkblättern: Herausgeber)")
    if t.get("jahr") is not None and not (isinstance(t["jahr"], int) and 1900 <= t["jahr"] <= 2030):
        f.append(f"{ort}.jahr: Zahl oder null")
    doi = doi_norm(t.get("doi") or "")
    if doi and not DOI.match(doi):
        f.append(f"{ort}.doi: {t.get('doi')!r} ist keine DOI")
    isbn = isbn_norm(t.get("isbn") or "")
    if isbn and not ISBN.match(isbn):
        f.append(f"{ort}.isbn: {t.get('isbn')!r} ist keine ISBN")
    url = t.get("url") or ""
    if url and not str(url).startswith(("https://", "http://")):
        f.append(f"{ort}.url: Adresse mit https://")
    if not (doi or isbn or url):
        f.append(f"{ort}: DOI, ISBN oder Adresse nötig")
    return f


def runde_fehler(d, ids: set[str]) -> list[str]:
    if not isinstance(d, dict) or not isinstance(d.get("treffer"), list):
        return ["Oberste Ebene: Objekt mit Liste treffer"]
    f = []
    if len(d["treffer"]) > TREFFER_MAX:
        f.append(f"höchstens {TREFFER_MAX} Treffer, sind {len(d['treffer'])}")
    for i, t in enumerate(d["treffer"]):
        f += treffer_fehler(t, i, ids)
    erfolglos = d.get("erfolglos", [])
    if not isinstance(erfolglos, list) or not all(isinstance(e, dict) for e in erfolglos):
        f.append("erfolglos: Liste von Objekten {thema, gesucht}")
    return f


def ist_springer(t: dict) -> bool:
    return doi_norm(t.get("doi") or "").startswith("10.1007/") or "springer" in (t.get("verlag") or "").lower() \
        or "link.springer.com" in (t.get("url") or "")


def vergleichen(q: dict, meta: dict) -> dict:
    """Wie recherche.doi_vergleichen, aber nachsichtiger bei dem, was Literaturangaben üblich unterscheidet: Jahr ±1
    (Online- gegen Druckfassung) und Titel mit oder ohne Untertitel (Überschneidung bezogen auf den kürzeren Titel)."""
    abweichungen = []
    t1, t2 = recherche._woerter(q.get("titel", "")), recherche._woerter(meta.get("titel", ""))
    if not t1 or not t2 or len(t1 & t2) / min(len(t1), len(t2)) < 0.8:
        abweichungen.append(f"Titel laut Metadaten: {meta.get('titel', '')!r}")
    if q.get("jahr") is not None and meta.get("jahr") is not None and abs(q["jahr"] - meta["jahr"]) > 1:
        abweichungen.append(f"Jahr laut Metadaten: {meta['jahr']}")
    nachnamen = [n.lower() for n in meta.get("nachnamen", [])]
    if q.get("autoren") and nachnamen and not any(n in q["autoren"][0].lower() for n in nachnamen):
        abweichungen.append(f"Autoren laut Metadaten: {', '.join(meta.get('nachnamen', [])[:3])}")
    if abweichungen:
        return {"status": "durchgefallen", "vermerk": "; ".join(abweichungen)}
    return {"status": "bestanden", "vermerk": "DOI, Titel, Jahr und Autor passen zu den Metadaten"}


def verifizieren(t: dict, metadaten) -> dict:
    """Treffer mit Prüfvermerk: status bestanden/durchgefallen (DOI gegen OpenAlex/Crossref), ungeprueft (ohne DOI).
    Aus den Metadaten kommen freie PDF-Adresse und Verlag dazu; Springer-DOIs bekommen zugang springer, außer sie
    sind frei (Open Access)."""
    t = dict(t)
    doi = doi_norm(t.get("doi") or "")
    t["doi"] = doi
    t["isbn"] = isbn_norm(t.get("isbn") or "")
    if not doi:
        t["pruefung"] = {"status": "ungeprueft",
                         "vermerk": "ohne DOI" + (", mit ISBN" if t["isbn"] else ", nur Adresse")}
    else:
        try:
            meta = metadaten(doi)
        except recherche.DomainNichtErlaubt:
            meta = None
            t["pruefung"] = {"status": "ungeprueft", "vermerk": "Metadatendienst nicht auf der Liste"}
        except abruf.AbrufFehler as e:
            meta = None
            t["pruefung"] = {"status": "durchgefallen", "vermerk": f"DOI nicht gefunden: {e}"}
        if meta is not None:
            q = {"titel": t["titel"], "jahr": t.get("jahr"), "autoren": t.get("autoren") or []}
            p = vergleichen(q, meta)
            if p["status"] == "durchgefallen" and t.get("buch") and meta.get("titel"):
                # Kapitel: OpenAlex/Crossref führen bei Buch-DOIs den Buchtitel
                p = vergleichen({**q, "titel": t["buch"]}, meta)
            t["pruefung"] = p
            if meta.get("pdf_url"):
                t["pdf_url"] = meta["pdf_url"]
            if meta.get("verlag") and not t.get("verlag"):
                t["verlag"] = meta["verlag"]
            if meta.get("frei"):
                t["zugang"] = "frei"
    if t.get("zugang") != "frei" and ist_springer(t):
        t["zugang"] = "springer"
    return t


def gilt(t: dict) -> bool:
    """Zählt für das Ziel je Thema: DOI bestätigt, oder ohne DOI mit ISBN (Bücher deutscher Verlage haben oft
    keine DOI). Nur-Adresse und Durchgefallenes zählen nicht."""
    p = t.get("pruefung", {}).get("status")
    return p == "bestanden" or (p == "ungeprueft" and bool(t.get("isbn")))


def _titel_schluessel(titel: str) -> str:
    t = unicodedata.normalize("NFKD", titel or "").encode("ascii", "ignore").decode().lower()
    return " ".join(re.findall(r"[a-z0-9]+", t))[:80]


def schluessel(t: dict) -> str:
    return (f"doi:{t['doi']}" if t.get("doi") else f"isbn:{t['isbn']}" if t.get("isbn")
            else f"titel:{_titel_schluessel(t.get('titel', ''))}|{t.get('kapitel', '')}")


def zusammenfuehren(runden: list[list[dict]]) -> list[dict]:
    """Treffer aller Runden ohne Doppelte (DOI, ISBN, sonst Titel); Themen werden vereinigt, die erste Fassung bleibt."""
    erg: dict[str, dict] = {}
    for treffer in runden:
        for t in treffer:
            k = schluessel(t)
            if k in erg:
                erg[k]["themen"] = sorted(set(erg[k]["themen"]) | set(t["themen"]))
            else:
                erg[k] = {**t, "themen": sorted(set(t["themen"]))}
    return list(erg.values())


def zaehlen(treffer: list[dict], ids: list[str]) -> dict[str, int]:
    z = {i: 0 for i in ids}
    for t in treffer:
        if gilt(t):
            for i in t["themen"]:
                if i in z:
                    z[i] += 1
    return z


def offene_themen(themen: list[dict], treffer: list[dict], ziel: int = ZIEL_JE_THEMA) -> list[dict]:
    z = zaehlen(treffer, [t["id"] for t in themen])
    return [t for t in themen if z[t["id"]] < ziel]


def bisher_text(treffer: list[dict], erfolglos: list[dict]) -> str:
    if not treffer and not erfolglos:
        return ""
    zeilen = ["", "Schon gefunden (nicht noch einmal vorschlagen; durchgefallen = DOI passte nicht, besser belegen):"]
    for t in treffer:
        status = t.get("pruefung", {}).get("status", "?")
        zeilen.append(f"- [{status}] {zitat(t)} -> {', '.join(t['themen'])}")
    if erfolglos:
        zeilen.append("Schon erfolglos gesucht (anders suchen: andere Begriffe, Sprache, Orte):")
        zeilen += [f"- {e.get('thema', '?')}: {e.get('gesucht', '')}" for e in erfolglos]
    return "\n".join(zeilen) + "\n"


# --- Ausgabe ---

def zitat(t: dict) -> str:
    autoren = t.get("autoren") or []
    wer = autoren[0].split(",")[0] + (" u. a." if len(autoren) > 1 else "") if autoren else (t.get("verlag") or "o. A.")
    jahr = t.get("jahr") or "o. J."
    teil = f"{t['titel']}. In: {t['buch']}" if t.get("art") == "kapitel" and t.get("buch") else t["titel"]
    verlag = f". {t['verlag']}" if t.get("verlag") else ""
    return f"{wer} ({jahr}): {teil}{verlag}"


def link(t: dict) -> str:
    return f"https://doi.org/{t['doi']}" if t.get("doi") else (t.get("url") or (f"ISBN {t['isbn']}" if t.get("isbn") else ""))


def dateiname(t: dict) -> str:
    """Vorschlag für den Dateinamen, z. B. 'Kaufmann_2021_Holzbau-der-Zukunft.pdf' (literatur.titel liest ihn)."""
    autoren = t.get("autoren") or []
    wer = autoren[0].split(",")[0] if autoren else (t.get("verlag") or "oA")
    worte = re.findall(r"[A-Za-z0-9]+", unicodedata.normalize("NFKD", t["titel"]).encode("ascii", "ignore").decode())
    wer = "".join(re.findall(r"[A-Za-z0-9]+", unicodedata.normalize("NFKD", wer).encode("ascii", "ignore").decode()))
    return f"{wer or 'oA'}_{t.get('jahr') or 'oJ'}_{'-'.join(worte[:6]) or 'Titel'}.pdf"


ZUGANG_TEXT = {"frei": "frei", "springer": "Springer (über Mitbewohnerin)", "verlag": "Verlag (kostenpflichtig)",
               "bibliothek": "Bibliothek (gedruckt)"}
STATUS_TEXT = {"bestanden": "DOI geprüft", "ungeprueft": "nicht gegengeprüft", "durchgefallen": "DOI passt nicht"}


def liste_md(modul: str, themen: list[dict], treffer: list[dict], geladen: dict[str, str], usd: float,
             hinweis: str = "") -> str:
    zeilen = [f"# Literatur zu {modul}", ""]
    if hinweis:
        zeilen += [f"Schwerpunkt: {hinweis}", ""]
    z = zaehlen(treffer, [t["id"] for t in themen])
    zeilen += [f"{len(treffer)} Treffer, davon {sum(gilt(t) for t in treffer)} geprüft oder mit ISBN; "
               f"{sum(t['zugang'] == 'springer' for t in treffer)} über Springer, {len(geladen)} freie PDFs "
               f"geladen. Kosten {usd:.2f} USD.",
               "Reihenfolge: größte Lücke zuerst (Wichtigkeit, ohne Aufnahme, wenig Material).", ""]
    for th in themen:
        eigene = [t for t in treffer if th["id"] in t["themen"]]
        eigene.sort(key=lambda t: (not gilt(t), t["zugang"] != "frei", t["zugang"] != "springer"))
        lage = "ohne Aufnahme" if not th["aufnahme"] else "mit Aufnahme"
        zeilen += [f"## {th['titel']}", f"Wichtigkeit {th['score']}/5, {lage}, {z[th['id']]} gültige Treffer.", ""]
        if not eigene:
            zeilen += ["Nichts Belastbares gefunden.", ""]
        for t in eigene:
            zeilen.append(f"- {zitat(t)}")
            zeilen.append(f"  Zugang: {ZUGANG_TEXT[t['zugang']]}; {STATUS_TEXT.get(t['pruefung']['status'], '?')}"
                          f" ({t['pruefung']['vermerk']}). {link(t)}")
            if t.get("kapitel"):
                zeilen.append(f"  Lesen: {t['kapitel']}")
            zeilen.append(f"  Nutzen: {t['nutzen']}")
            if schluessel(t) in geladen:
                zeilen.append(f"  Liegt als PDF vor: data/literatur/{geladen[schluessel(t)]}")
        zeilen.append("")
    return "\n".join(zeilen).rstrip() + "\n"


def springer(treffer: list[dict]) -> list[dict]:
    return [t for t in treffer if t["zugang"] == "springer" and t["pruefung"]["status"] != "durchgefallen"]


def bestellzettel_md(modul: str, treffer: list[dict], themen: list[dict]) -> str:
    """Liste für die Mitbewohnerin: nur Springer-Titel, wichtigste zuerst, mit Link, Kapitel und Dateinamen."""
    rang = {t["id"]: i for i, t in enumerate(themen)}
    liste = sorted(springer(treffer), key=lambda t: min(rang.get(i, 99) for i in t["themen"]))
    titel = {t["id"]: t["titel"] for t in themen}
    zeilen = [f"# Springer-Titel für {modul}", "",
              "Bitte als PDF laden (bei Büchern reichen die genannten Kapitel) und unter dem Dateinamen speichern.",
              "Nur für Jans eigenes Lernen, nicht weitergeben.", ""]
    if not liste:
        zeilen.append("Diesmal kein Springer-Titel.")
    for n, t in enumerate(liste, 1):
        zeilen += [f"{n}. {zitat(t)}", f"   {link(t)}"]
        if t.get("kapitel"):
            zeilen.append(f"   Kapitel: {t['kapitel']}")
        zeilen += [f"   Wofür: {', '.join(titel.get(i, i) for i in t['themen'])}",
                   f"   Dateiname: {dateiname(t)}", ""]
    zeilen += ["Ablage danach (vom Mac):",
               "scp <Dateien> agents-user:~/agenten/uni/data/literatur/springer/"]
    return "\n".join(zeilen).rstrip() + "\n"


def quellen_eintraege(treffer: list[dict], geladen: dict[str, str], heute: str) -> dict[str, dict]:
    """Einträge für data/literatur/quellen.json: geladene freie PDFs und erwartete Springer-Dateien."""
    erg = {}
    for t in treffer:
        if schluessel(t) in geladen:
            erg[geladen[schluessel(t)]] = {"quelle": link(t) or t.get("pdf_url", ""), "abgerufen": heute,
                                           "hinweis": f"{zitat(t)}; frei, Literatursuche"}
    for t in springer(treffer):
        erg[f"{SPRINGER_ORDNER}/{dateiname(t)}"] = {
            "quelle": link(t), "abgerufen": heute,
            "hinweis": f"{zitat(t)}; Springer, nur für Jans eigenes Lernen, nicht weitergeben"}
    return erg


def quellen_ergaenzen(literatur: Path, neu: dict[str, dict]) -> int:
    """Neue Einträge in quellen.json, vorhandene bleiben unverändert. Rückgabe: Zahl neuer Einträge."""
    pfad = literatur / "quellen.json"
    try:
        alt = json.loads(pfad.read_text(encoding="utf-8")) if pfad.exists() else {}
    except json.JSONDecodeError as f:
        raise SuchFehler(f"{pfad} ist kaputt, nichts ergänzt: {f}") from None
    dazu = {k: v for k, v in neu.items() if k not in alt}
    if dazu:
        pfad.write_text(json.dumps({**alt, **dazu}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return len(dazu)


def daten(modul: str, erg: Ergebnis, hinweis: str = "") -> dict:
    """daten fürs Auftragsergebnis (Format wie arten.daten_*)."""
    t = erg.treffer
    offen = offene_themen(erg.luecken, t)
    kern = (f"{len(t)} Treffer zu {len(erg.luecken)} Themen, {sum(gilt(x) for x in t)} davon geprüft oder mit ISBN; "
            f"{len(springer(t))} für den Springer-Bestellzettel, {sum(x['zugang'] == 'frei' for x in t)} frei.")
    punkte = [f"{th['titel']}: {zaehlen(t, [th['id']])[th['id']]} gültige Treffer" for th in erg.luecken[:8]]
    pruefen = ("Bestellzettel an die Mitbewohnerin geben, PDFs nach data/literatur/springer/ legen. "
               + (f"Zu wenig gefunden für: {', '.join(x['titel'] for x in offen)}." if offen else
                  "Jedes Thema hat genug Treffer."))
    return {"titel": f"Literatur {modul}" + (f" ({hinweis[:80]})" if hinweis else ""), "kern": kern,
            "punkte": punkte, "pruefen": pruefen}


# --- Ablauf ---

def _lies(pfad: Path):
    return json.loads(pfad.read_text(encoding="utf-8"))


def _schreib(pfad: Path, d) -> None:
    pfad.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _datei_fehler(pfad: Path, ids: set[str]) -> list[str]:
    if not pfad.exists():
        return [f"{pfad.name} wurde nicht geschrieben"]
    try:
        return runde_fehler(_lies(pfad), ids)
    except json.JSONDecodeError as f:
        return [f"kein gültiges JSON: {f}"]


def durchfuehren(hier: Path, ordner: Path, auftrag: dict, modul: str, themen: list[dict], laufen, metadaten,
                 pdf_laden=None, hinweis: str = "", grenze_usd: float = GRENZE_USD, runden: int = RUNDEN,
                 literatur: Path | None = None, heute: str = "") -> Ergebnis:
    """Ganze Suche (setzt fort, was in ordner schon fertig ist). themen aus luecken().

    laufen wie agentkit.claude_lauf.laufen; Kontingent- und Lauffehler gehen an den Aufrufer (Auftrag bleibt offen).
    metadaten(doi) -> {titel, jahr, nachnamen, verlag, pdf_url, frei}. pdf_laden(url) -> bytes oder AbrufFehler
    (None: nichts laden). literatur: data/literatur (geladene PDFs, quellen.json)."""
    if not themen:
        raise SuchFehler("Keine Themen zum Suchen (Prüfungsplan leer oder Auswahl ohne Treffer).")
    ordner.mkdir(parents=True, exist_ok=True)
    stand_pfad = ordner / "stand.json"
    stand = _lies(stand_pfad) if stand_pfad.exists() else {"usd": 0.0, "runden": 0}
    ids = {t["id"] for t in themen}
    erg = Ergebnis(luecken=themen)
    alle: list[list[dict]] = []
    erfolglos: list[dict] = []
    for n in range(1, stand["runden"] + 1):
        d = _lies(ordner / f"runde_{n}.geprueft.json")
        alle.append(d["treffer"])
        erfolglos += d.get("erfolglos", [])

    def lauf(prompt: str, sitzung: str | None = None):
        e = laufen("uni", hier, prompt, art="anspruchsvoll", auftrag_id=auftrag["id"], sitzung_fortsetzen=sitzung)
        stand["usd"] = round(stand["usd"] + (e.usd or 0), 4)
        _schreib(stand_pfad, stand)
        return e

    hinweis_text = f"\nSchwerpunkt laut Jan: {hinweis}" if hinweis else ""
    for n in range(stand["runden"] + 1, runden + 1):
        bisher = zusammenfuehren(alle)
        offen = offene_themen(themen, bisher)
        if not offen:
            break
        if stand["usd"] + LAUF_USD > grenze_usd:
            erg.zeilen.append(f"Runde {n} nicht gestartet: Kostengrenze {grenze_usd:.0f} USD "
                              f"(bisher {stand['usd']:.2f} USD).")
            break
        pfad = ordner / f"runde_{n}.json"
        prompt = PROMPT.format(modul=modul, hinweis=hinweis_text, runde=n, runden=runden, themen=themen_text(offen),
                               bisher=bisher_text(bisher, erfolglos), treffer_max=TREFFER_MAX,
                               pfad=pfad.relative_to(hier), format=FORMAT)
        e = lauf(prompt)
        fehler = _datei_fehler(pfad, ids)
        if fehler and e.sitzung:
            lauf(PROMPT_NACHBESSERN.format(pfad=pfad.relative_to(hier), fehler="\n".join(f"- {f}" for f in fehler[:20])),
                 e.sitzung)
            fehler = _datei_fehler(pfad, ids)
        if fehler:
            erg.zeilen.append(f"Runde {n} ungültig, verworfen: {'; '.join(fehler[:5])}")
            d = {"treffer": [], "erfolglos": []}
        else:
            roh = _lies(pfad)
            d = {"treffer": [verifizieren(t, metadaten) for t in roh["treffer"]],
                 "erfolglos": roh.get("erfolglos", [])}
        _schreib(ordner / f"runde_{n}.geprueft.json", d)
        alle.append(d["treffer"])
        erfolglos += d["erfolglos"]
        stand["runden"] = n
        _schreib(stand_pfad, stand)

    treffer = zusammenfuehren(alle)
    if not treffer:
        raise SuchFehler("Keine Runde brachte einen gültigen Treffer.\n" + "\n".join(erg.zeilen))
    geladen = _freie_laden(treffer, pdf_laden, literatur, erg) if literatur else {}
    if literatur:
        try:
            neu = quellen_ergaenzen(literatur, quellen_eintraege(treffer, geladen, heute))
            if neu:
                erg.zeilen.append(f"{neu} Herkunftsangaben in data/literatur/quellen.json ergänzt.")
        except SuchFehler as f:
            erg.zeilen.append(str(f))
    erg.treffer, erg.usd = treffer, stand["usd"]
    _schreib(ordner / "treffer.json", treffer)
    liste = ordner / "Literaturliste.md"
    liste.write_text(liste_md(modul, themen, treffer, geladen, stand["usd"], hinweis), encoding="utf-8")
    zettel = ordner / "Springer-Bestellzettel.md"
    zettel.write_text(bestellzettel_md(modul, treffer, themen), encoding="utf-8")
    erg.dateien = [liste, zettel]
    erg.zeilen.insert(0, f"Literatursuche {modul}: {stand['runden']} Runden, {len(treffer)} Treffer, "
                         f"{len(geladen)} freie PDFs geladen, {stand['usd']:.2f} USD.")
    return erg


def _freie_laden(treffer: list[dict], pdf_laden, literatur: Path, erg: Ergebnis) -> dict[str, str]:
    """Freie, gültige Treffer mit PDF-Adresse nach literatur/open_access/. Rückgabe: schluessel -> Pfad relativ."""
    geladen = {}
    if pdf_laden is None:
        return geladen
    ziel = literatur / FREI_ORDNER
    for t in treffer:
        if t["zugang"] != "frei" or not gilt(t) or not t.get("pdf_url"):
            continue
        name = dateiname(t)
        pfad = ziel / name
        if not pfad.exists():
            try:
                inhalt = pdf_laden(t["pdf_url"])
            except abruf.AbrufFehler as f:
                erg.zeilen.append(f"Frei, aber nicht geladen ({f}): {link(t)}")
                continue
            if inhalt[:5] != b"%PDF-":
                erg.zeilen.append(f"Frei, aber kein PDF unter der Adresse: {t['pdf_url']}")
                continue
            ziel.mkdir(parents=True, exist_ok=True)
            pfad.write_bytes(inhalt)
        geladen[schluessel(t)] = f"{FREI_ORDNER}/{name}"
    return geladen


# --- Netz (dünn) ---

def openalex_laden(domains: list[str] | None, cache_dir: Path):
    """metadaten(doi) aus OpenAlex (ohne Schlüssel, ohne E-Mail), sonst aus Crossref (recherche.crossref_laden)."""
    crossref = recherche.crossref_laden(domains, cache_dir)

    def metadaten(doi: str) -> dict:
        url = f"https://api.openalex.org/works/doi:{quote(doi, safe='/')}"
        try:
            erg = abruf.laden(url, recherche._allowlist(url, domains), cache_dir)
            m = json.loads(erg.text())
        except (abruf.AbrufFehler, ValueError):
            return crossref(doi)
        oa = m.get("best_oa_location") or {}
        quelle = (m.get("primary_location") or {}).get("source") or {}
        return {"titel": m.get("title") or m.get("display_name") or "", "jahr": m.get("publication_year"),
                "nachnamen": [a.get("author", {}).get("display_name", "").split()[-1]
                              for a in m.get("authorships", []) if a.get("author", {}).get("display_name")],
                "verlag": quelle.get("host_organization_name") or quelle.get("display_name") or "",
                "pdf_url": oa.get("pdf_url") or "", "frei": bool((m.get("open_access") or {}).get("is_oa"))
                and bool(oa.get("pdf_url"))}
    return metadaten


def pdf_laden_fuer(domains: list[str] | None, cache_dir: Path):
    """pdf_laden(url) -> bytes, nur Adressen auf der uni-Liste (sonst DomainNichtErlaubt, ein AbrufFehler)."""
    def pdf_laden(url: str) -> bytes:
        if urlsplit(url).scheme != "https":
            raise abruf.AbrufFehler("nur https")
        return abruf.laden(url, recherche._allowlist(url, domains), cache_dir).inhalt
    return pdf_laden
