"""Uni-Portal: Prüfungsseite, Karten üben, mündliche Übungen. Hört nur auf 127.0.0.1, von außen über Caddy (HTTPS,
Passwort).

Schutz (webapp-plan.md, Abschnitt 7): lädt uni/.env nicht, liest nur die Positivliste aus ablage.py, handelt nie
nach außen, ruft Claude nicht auf: Das tut allein auswertung_agent.py in eigenem Dienst, ausgelöst über eine Datei in
der Warteschlange. Karten üben kostet also kein Kontingent. Logik ohne Netz steht in logik.py und uebungen.py.

Seiten:
  /                                  weiter zum Modul
  /modul/<modul>                     Prüfungsform, Themen mit Score und Lernstand, Liste "fehlt"
  /modul/<modul>/ueben               nächste Karte
  /modul/<modul>/bewerten            POST: Bewertung speichern
  /modul/<modul>/bild/<karte>/<art>  Bild der Karte (frage oder ganz)
  /modul/<modul>/uebung              POST: Transkript annehmen, Auswertung einreihen
  /modul/<modul>/uebung/<id>         Laufstand und Ergebnis
  /modul/<modul>/uebung/<id>/neu     POST: geparkte oder fehlgeschlagene Auswertung neu starten
  /modul/<modul>/uebung/<id>/karten  POST: Kartenvorschläge bestätigen, einzeln oder gesammelt
  /modul/<modul>/rubrik              Rubrik ansehen
  /modul/<modul>/rubrik/bestaetigen  POST: Rubrik bestätigen
  /lernen                            Themenwahl: offene Grundlagen, Stand je Modul
  /modul/<modul>/grundlage/<thema>   Grundlage Schritt für Schritt; POST: nächster Schritt
  /modul/<modul>/grundlage/<thema>/frage       POST: frei Geschriebenes für die Lernhilfe (uni/tutor.py) ablegen
  /modul/<modul>/grundlage/<thema>/frage/<id>  Antwort abholen (204, solange sie fehlt)
  /modul/<modul>/grundlage/<thema>/bild/<schritt>, /blatt  Foto und PDF, nur aus dem Text der Grundlage
  /projekt/<projekt>                 Exposé: aktuelle Fassung, offene Stellen, Dateien
  /projekt/<projekt>/fassung/<art>   Fassung als docx oder pdf
  /projekt/<projekt>/rueckmeldung    POST: Rückmeldung zum Exposé annehmen, nur Dateien ablegen (uni/rueckmeldungen.py)
  /projekt/<projekt>/rueckmeldung/<id>                Stand und Ergebnis
  /projekt/<projekt>/rueckmeldung/<id>/zuruecknehmen  POST: solange sie wartet
  /projekt/<projekt>/recherche       geprüfte Aussagen, Quellen, Lücken, Literatursuche
  /projekt/<projekt>/protokoll       Protokoll der Besprechung und der Überarbeitungen
  /projekt/<projekt>/schriftverkehr  Mails mit den Kontaktpersonen (Auszug des Agenten)
"""

import logging
import os
import secrets
import sys
import threading
from datetime import datetime
from pathlib import Path
from typing import Annotated
from zoneinfo import ZoneInfo

import uvicorn
from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import FileResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

HIER = Path(__file__).resolve().parent
sys.path.append(str(HIER.parent))  # lernmodell.py liegt in uni/; hinten, damit eigene Namen vorgehen

import gespraeche  # noqa: E402
import grundlagen  # noqa: E402
import lernmodell  # noqa: E402
import rueckmeldungen  # noqa: E402

import ablage  # noqa: E402
import lernraum  # noqa: E402
import logik  # noqa: E402
import projekt as projektansicht  # noqa: E402
import uebungen  # noqa: E402

UNI = HIER.parent
DATEN = HIER / "data"  # Sitzung des Portals, Warteschlange der Auswertung
ENV_DATEI = HIER / ".env"  # nur die Adresse des ElevenLabs-Agenten wird daraus gelesen (ablage.elevenlabs_adresse)
MAX_FORMULAR_BYTES = 1024 * 1024  # Körper des Upload-Formulars; Starlette begrenzt ein Textfeld genauso
MAX_RUECKMELDUNG_BYTES = rueckmeldungen.MAX_BYTES + 256 * 1024  # Datei, dazu Text und Token
PORT = os.environ.get("PORTAL_PORT", "8793")
GEHEIM = secrets.token_bytes(32)  # für das Formular-Token, neu bei jedem Start
ZONE = ZoneInfo("Europe/Berlin")
SPERRE = threading.Lock()  # Lesen, Bewerten und Sitzung schreiben gehören zusammen
logger = logging.getLogger("uni-portal")

# Wie Lias App (shared/webapp/app.py): keine fremden Quellen, kein Zwischenspeichern
KOPFZEILEN = {
    "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "same-origin",  # nicht no-referrer: Browser schicken damit bei Formularen Origin: null (403)
    "Cache-Control": "no-store",
}

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/statisch", StaticFiles(directory=HIER / "statisch"), name="statisch")
vorlagen = Jinja2Templates(directory=HIER / "vorlagen")


@app.middleware("http")
async def kopfzeilen(request: Request, call_next):
    antwort = await call_next(request)
    if request.url.path.startswith("/statisch/schrift/"):  # no-store ließe die Schrift bei jedem Seitenwechsel neu laden
        antwort.headers["Cache-Control"] = "public, max-age=2592000"
    for name, wert in KOPFZEILEN.items():
        antwort.headers.setdefault(name, wert)
    return antwort


def _jetzt() -> datetime:
    return datetime.now(ZONE)


def _modul(modul: str) -> lernmodell.Modul:
    m = ablage.modul_laden(UNI, modul)
    if m is None:
        raise HTTPException(404)
    return lernraum.sperren(m)


def _sitzung_datei(modul: str) -> Path:
    return DATEN / f"sitzung_{modul}.json"


def _sitzung(m: lernmodell.Modul, modul: str, jetzt: datetime) -> dict:
    return logik.sitzung_holen(lernmodell.lies_json(_sitzung_datei(modul), None), m, modul, jetzt,
                               uebungen.vorgemerkt_lesen(m.ordner))


def _sitzung_schreiben(modul: str, s: dict) -> None:
    DATEN.mkdir(mode=0o700, exist_ok=True)
    lernmodell.schreibe_json(_sitzung_datei(modul), s)


def _navigation() -> dict:
    return {"lernen": True, "module": [{"id": i, "name": n} for i, n in ablage.MODULE.items()],
            "projekte": [{"id": i, "name": e["name"]} for i, e in ablage.PROJEKTE.items()]}


def _rahmen(modul: str) -> dict:
    return {**_navigation(), "aktiv": modul, "modul": modul, "name": ablage.MODULE[modul]}


def _projekt_rahmen(projekt: str, reiter: str) -> dict:
    eintrag = ablage.PROJEKTE.get(projekt)
    if eintrag is None:
        raise HTTPException(404)
    return {**_navigation(), "aktiv": projekt, "projekt": projekt, "name": eintrag["name"], "reiter": reiter}


@app.get("/")
def start():
    """Das Forschungsprojekt ist gerade der Arbeitsschwerpunkt (Jan 04.11.)."""
    return RedirectResponse(f"/projekt/{next(iter(ablage.PROJEKTE))}", status_code=303)


def _rueckmeldungen_ansicht(projekt: str) -> list[dict]:
    zeilen = []
    for kennung in ablage.rueckmeldungen_ids(UNI, projekt):
        daten = ablage.rueckmeldung_lesen(UNI, projekt, kennung) or {"stand": {}}
        zeilen.append({"id": kennung, "angelegt": daten["stand"].get("angelegt", ""),
                       "stand": rueckmeldungen.stand_ansicht(daten["stand"], UNI)})
    return zeilen


def _expose_seite(request: Request, projekt: str, fehler: str | None = None, text: str = "", status_code: int = 200):
    rahmen = _projekt_rahmen(projekt, "expose")
    expose = ablage.expose_lesen(UNI, projekt)
    return vorlagen.TemplateResponse(request, "projekt_expose.html", {
        **rahmen, "expose": projektansicht.expose_ansicht(expose) if expose else None,
        "offen": projektansicht.offene_stellen(expose) if expose else [],
        "docx": ablage.fassung_pfad(UNI, projekt, "docx") is not None,
        "pdf": ablage.fassung_pfad(UNI, projekt, "pdf") is not None,
        "rueckmeldungen": _rueckmeldungen_ansicht(projekt), "token": logik.formular_token(GEHEIM), "fehler": fehler,
        "eingabe_text": text, "max_mb": rueckmeldungen.MAX_BYTES // (1024 * 1024), "max_zeichen": rueckmeldungen.MAX_ZEICHEN},
        status_code=status_code)


@app.get("/projekt/{projekt}")
def projekt_expose(request: Request, projekt: str):
    return _expose_seite(request, projekt)


@app.post("/projekt/{projekt}/rueckmeldung")
async def rueckmeldung_abschicken(request: Request, projekt: str):
    _projekt_rahmen(projekt, "expose")
    try:
        laenge = int(request.headers.get("content-length", ""))
    except ValueError:
        raise HTTPException(411, "Größe des Formulars fehlt") from None
    if laenge > MAX_RUECKMELDUNG_BYTES:  # vor dem Lesen: ein zu großer Körper landet gar nicht erst auf der Platte
        return _expose_seite(request, projekt, f"Zu groß: höchstens {rueckmeldungen.MAX_BYTES // (1024 * 1024)} MB.", status_code=413)
    async with request.form(max_files=1, max_fields=2) as formular:
        token, text, datei = (formular.get(n) for n in ("token", "text", "datei"))
        name, roh = None, b""
        if datei is not None and not isinstance(datei, str) and datei.filename:
            name = datei.filename
            roh = await datei.read(rueckmeldungen.MAX_BYTES + 1)
    text = text if isinstance(text, str) else ""
    if not _formular_pruefen(request, token if isinstance(token, str) else None):
        hinweis = "Die Seite war nicht mehr aktuell. Bitte noch einmal absenden" + (" und die Datei neu wählen." if name else ".")
        return _expose_seite(request, projekt, hinweis, text, 400)
    try:
        sauber, endung = rueckmeldungen.pruefen(text, name, roh)
    except rueckmeldungen.UploadFehler as f:
        return _expose_seite(request, projekt, str(f), text, 400)
    kennung = rueckmeldungen.anlegen(UNI, projekt, ablage.PROJEKTE[projekt]["kette"], sauber, endung, roh, _jetzt())
    logger.info("Rückmeldung %s angelegt, %d Zeichen, Datei: %s", kennung, len(sauber), endung or "keine")
    return RedirectResponse(f"/projekt/{projekt}/rueckmeldung/{kennung}", status_code=303)


@app.get("/projekt/{projekt}/rueckmeldung/{kennung}")
def rueckmeldung_seite(request: Request, projekt: str, kennung: str):
    rahmen = _projekt_rahmen(projekt, "expose")
    daten = ablage.rueckmeldung_lesen(UNI, projekt, kennung)
    if daten is None:
        raise HTTPException(404)
    return vorlagen.TemplateResponse(request, "projekt_rueckmeldung.html", {
        **rahmen, "kennung": kennung, "stand": daten["stand"], "eingabe": daten["text"],
        "laufstand": rueckmeldungen.stand_ansicht(daten["stand"], UNI), "token": logik.formular_token(GEHEIM),
        "veraltet": request.query_params.get("veraltet") == "1"})


@app.post("/projekt/{projekt}/rueckmeldung/{kennung}/zuruecknehmen")
def rueckmeldung_zuruecknehmen(request: Request, projekt: str, kennung: str, token: Annotated[str, Form()] = ""):
    wo = ablage.rueckmeldung_ordner(UNI, projekt, kennung)
    if wo is None:
        raise HTTPException(404)
    if not _formular_pruefen(request, token):
        return RedirectResponse(f"/projekt/{projekt}/rueckmeldung/{kennung}?veraltet=1", status_code=303)
    with SPERRE:
        rueckmeldungen.zuruecknehmen(UNI, wo, kennung, _jetzt())
    return RedirectResponse(f"/projekt/{projekt}/rueckmeldung/{kennung}", status_code=303)


@app.get("/projekt/{projekt}/fassung/{art}")
def projekt_fassung(projekt: str, art: str):
    if projekt not in ablage.PROJEKTE or art not in ("docx", "pdf"):
        raise HTTPException(404)
    pfad = ablage.fassung_pfad(UNI, projekt, art)
    if pfad is None:
        raise HTTPException(404)
    return FileResponse(pfad, filename=pfad.name, content_disposition_type="inline" if art == "pdf" else "attachment")


@app.get("/projekt/{projekt}/recherche")
def projekt_recherche(request: Request, projekt: str, ansicht: str = "aussagen", status: str | None = None,
                      frage: str | None = None):
    rahmen = _projekt_rahmen(projekt, "recherche")
    geprueft = ablage.geprueft_lesen(UNI, projekt)
    ansicht = ansicht if ansicht in projektansicht.ANSICHTEN else "aussagen"
    daten = {**rahmen, "da": geprueft is not None, "ansicht": ansicht, "ansichten": projektansicht.ANSICHTEN,
             "status_namen": projektansicht.STATUS}
    if geprueft is not None:
        daten["zahlen"] = projektansicht.recherche_zahlen(geprueft)
        daten["inhalt"] = {
            "aussagen": lambda: projektansicht.aussagen_ansicht(geprueft, status, frage),
            "quellen": lambda: projektansicht.quellen_ansicht(geprueft),
            "luecken": lambda: projektansicht.luecken_ansicht(geprueft),
            "suche": lambda: projektansicht.suche_ansicht(geprueft)}[ansicht]()
    return vorlagen.TemplateResponse(request, "projekt_recherche.html", daten)


@app.get("/projekt/{projekt}/protokoll")
def projekt_protokoll(request: Request, projekt: str):
    rahmen = _projekt_rahmen(projekt, "protokoll")
    text = ablage.protokoll_lesen(UNI, projekt)
    return vorlagen.TemplateResponse(request, "projekt_protokoll.html", {
        **rahmen, "bloecke": projektansicht.markdown_bloecke(text) if text else None})


@app.get("/projekt/{projekt}/schriftverkehr")
def projekt_schriftverkehr(request: Request, projekt: str):
    rahmen = _projekt_rahmen(projekt, "schriftverkehr")
    return vorlagen.TemplateResponse(request, "projekt_schriftverkehr.html", {
        **rahmen, "post": projektansicht.schriftverkehr_ansicht(ablage.schriftverkehr_lesen(UNI, projekt))})


# ---------- Lernen: Themenwahl und Grundlagen ----------

def _lernen() -> Path:
    return UNI / ablage.LERNEN_RELATIV


def _module_themen() -> dict[str, dict]:
    """Module mit Grundlagen: offene und fertige Themen, dazu wie viele Karten gerade dran sind."""
    ergebnis = {}
    for modul in ablage.MODULE:
        ordner = ablage.modul_ordner(UNI, modul)
        if ordner and grundlagen.Grundlagen(ordner).texte:
            m = _modul(modul)
            ergebnis[modul] = {**lernraum.themen(m), "dran": len(m.auswahl(_jetzt()))}
    return ergebnis


@app.get("/lernen")
def lernen(request: Request):
    themen = _module_themen()
    return vorlagen.TemplateResponse(request, "lernen.html", {
        **_navigation(), "aktiv": "lernen", "name": "Lernen", "namen": ablage.MODULE, "module_themen": themen,
        "vorschlaege": lernraum.vorschlaege(themen)})


def _grundlage(modul: str, thema: str) -> tuple[grundlagen.Grundlagen, dict]:
    ordner = ablage.modul_ordner(UNI, modul)
    g = grundlagen.Grundlagen(ordner) if ordner else None
    if g is None or thema not in g.texte:
        raise HTTPException(404)
    return g, g.texte[thema]


def _wo(g: grundlagen.Grundlagen, modul: str, thema: str) -> dict:
    """Wo Jan auf der Seite steht. Eine Grundlage, die er in Telegram abgeschlossen hat, zeigt sich ganz."""
    return lernraum.stand_lesen(DATEN, modul).get(thema) or {"schritt": lernraum.FERTIG if g.fertig(thema) else "fall"}


def _grundlage_seite(request: Request, modul: str, thema: str, veraltet: bool = False):
    g, t = _grundlage(modul, thema)
    wo = _wo(g, modul, thema)
    schritte = lernraum.ansicht(t, wo, gespraeche.lesen(_lernen(), modul, thema))
    daten = {**_rahmen(modul), "g": t, "schritte": schritte, "token": logik.formular_token(GEHEIM), "veraltet": veraltet,
             "namen": ablage.MODULE, "hilfe": lernraum.freie_antworten(_lernen()), "hinweis": wo.get("hinweis"),
             "blatt": ablage.blatt_pfad(UNI, modul, t.get("blatt")) is not None}
    if schritte[-1]["name"] == lernraum.FERTIG:
        themen = _module_themen()
        daten["dran"] = themen[modul]["dran"]
        daten["naechste"] = [(m, x) for m, x in lernraum.vorschlaege(themen, 4) if x["thema"] != thema][:3]
    teil = request.headers.get("hx-request") == "true"
    return vorlagen.TemplateResponse(request, "grundlage_schritte.html" if teil else "grundlage.html", daten)


def _zurueck(request: Request, modul: str, thema: str, veraltet: bool = False):
    """Mit htmx nur die Schritte, sonst die Seite neu, beim aktuellen Schritt."""
    if request.headers.get("hx-request") == "true":
        return _grundlage_seite(request, modul, thema, veraltet)
    return RedirectResponse(f"/modul/{modul}/grundlage/{thema}#aktuell", status_code=303)


@app.get("/modul/{modul}/grundlage/{thema}")
def grundlage(request: Request, modul: str, thema: str):
    return _grundlage_seite(request, modul, thema)


@app.post("/modul/{modul}/grundlage/{thema}")
def grundlage_weiter(request: Request, modul: str, thema: str, token: Annotated[str, Form()] = "",
                     schritt: Annotated[str, Form()] = "", wahl: Annotated[str, Form()] = "", text: Annotated[str, Form()] = ""):
    g, t = _grundlage(modul, thema)
    if not _formular_pruefen(request, token):
        return _zurueck(request, modul, thema, veraltet=True)
    jetzt = _jetzt()
    with SPERRE:
        if _wo(g, modul, thema)["schritt"] != schritt:  # Doppelklick oder altes Fenster: zeigen, wo er ist
            return _zurueck(request, modul, thema)
        neu = {"hinweis": None}
        if schritt == "fall" and wahl in t["fall"]["antworten"]:
            neu |= {"schritt": lernraum.naechster(t, schritt), "tipp": wahl}
            g.vermerken(thema, jetzt, tipp=wahl, tipp_richtig=wahl == t["fall"]["antworten"][t["fall"]["richtig"]])
            g.gezeigt(thema, jetzt)
        elif schritt == "fall" and wahl == "kenne":
            g.abschliessen(thema, "bekannt", jetzt)
            neu |= {"schritt": lernraum.FERTIG}
        elif wahl == "neu":
            neu |= {"schritt": "fall", "tipp": None}
        elif wahl == "ja" and schritt.startswith("antwort"):
            g.abschliessen(thema, "sitzt", jetzt)
            neu |= {"schritt": lernraum.FERTIG}
        elif wahl == "nein":
            g.abschliessen(thema, "offen", jetzt)
            neu |= {"hinweis": True}
        elif wahl == "erklaert" and text.strip() and lernraum.freie_antworten(_lernen()) and lernraum.darf_fragen(_lernen()):
            gespraeche.anlegen(_lernen(), modul, thema, schritt, text, "portal", jetzt)
        elif wahl in ("weiter", "erklaert") and schritt != "fall":
            neu |= {"schritt": lernraum.naechster(t, schritt)}
        else:
            raise HTTPException(400, "Unbekannte Auswahl")
        lernraum.stand_setzen(DATEN, modul, thema, jetzt, **neu)
    return _zurueck(request, modul, thema)


@app.post("/modul/{modul}/grundlage/{thema}/frage")
def grundlage_frage(request: Request, modul: str, thema: str, token: Annotated[str, Form()] = "",
                    schritt: Annotated[str, Form()] = "", text: Annotated[str, Form()] = ""):
    _, t = _grundlage(modul, thema)
    if not _formular_pruefen(request, token):
        return _zurueck(request, modul, thema, veraltet=True)
    if schritt not in lernraum.seiten_schritte(t) or not lernraum.freie_antworten(_lernen()):
        raise HTTPException(400, "Hier geht keine Frage")
    if text.strip():
        if not lernraum.darf_fragen(_lernen()):
            raise HTTPException(429, "Es warten schon mehrere Fragen, bitte kurz die Antworten abwarten")
        gespraeche.anlegen(_lernen(), modul, thema, schritt, text, "portal", _jetzt())
    return _zurueck(request, modul, thema)


@app.get("/modul/{modul}/grundlage/{thema}/frage/{kennung}")
def grundlage_antwort(request: Request, modul: str, thema: str, kennung: str):
    """Von der Seite jede Sekunde geholt. Hat die Antwort mehr geändert als sich selbst, lädt die Seite neu."""
    g, t = _grundlage(modul, thema)
    e = gespraeche.eintrag(_lernen(), modul, thema, kennung) if gespraeche.ID.match(kennung) else None
    if e is None:
        raise HTTPException(404)
    if e["stand"] == "wartet":
        return Response(status_code=204)
    antwort = vorlagen.TemplateResponse(request, "gespraech_eintrag.html", {"e": e, "g": t, "modul": modul})
    aktion = e.get("aktion")
    if aktion == "anderes_thema":
        antwort.headers["HX-Redirect"] = "/lernen"
    elif aktion in ("weiter", "sitzt") or e.get("geaendert"):
        with SPERRE:
            wo = _wo(g, modul, thema)["schritt"]
            if aktion == "sitzt":
                lernraum.stand_setzen(DATEN, modul, thema, _jetzt(), schritt=lernraum.FERTIG)
            elif aktion == "weiter" and wo == e["schritt"]:
                lernraum.stand_setzen(DATEN, modul, thema, _jetzt(), schritt=lernraum.naechster(t, wo))
        antwort.headers["HX-Refresh"] = "true"
    return antwort


@app.get("/modul/{modul}/grundlage/{thema}/bild/{schritt}")
def grundlage_bild(modul: str, thema: str, schritt: str):
    _, t = _grundlage(modul, thema)
    pfad = ablage.bild_pfad(UNI, modul, lernraum.bild_eintrag(t, schritt))
    if pfad is None:
        raise HTTPException(404)
    return FileResponse(pfad)


@app.get("/modul/{modul}/grundlage/{thema}/blatt")
def grundlage_blatt(modul: str, thema: str):
    _, t = _grundlage(modul, thema)
    pfad = ablage.blatt_pfad(UNI, modul, t.get("blatt"))
    if pfad is None:
        raise HTTPException(404)
    return FileResponse(pfad, media_type="application/pdf", filename=pfad.name, content_disposition_type="inline")


def _uebungen_ansicht(modul: str) -> list[dict]:
    zeilen = []
    for uebung_id in ablage.uebungen_ids(UNI, modul):
        pfad = ablage.uebung_datei(UNI, modul, uebung_id, ablage.STAND)
        stand = lernmodell.lies_json(pfad, {}) if pfad else {}
        zeilen.append({"id": uebung_id, "titel": stand.get("titel") or "Ohne Titel", "angelegt": stand.get("angelegt", ""),
                       "stand": uebungen.stand_ansicht(stand, DATEN)})
    return zeilen


def _modul_seite(request: Request, modul: str, fehler: str | None = None, text: str = "", titel: str = "",
                 status_code: int = 200):
    m = _modul(modul)
    plan = ablage.plan_lesen(UNI, modul)
    rubrik = uebungen.rubrik_lesen(m.ordner)
    return vorlagen.TemplateResponse(request, "modul.html", {
        **_rahmen(modul), "plan": plan, "themen": logik.themen_ansicht(plan, m),
        "ueberblick": logik.ueberblick(m, _jetzt()), "vorgemerkt": len(uebungen.vorgemerkt_lesen(m.ordner)),
        "elevenlabs": ablage.elevenlabs_adresse(ENV_DATEI), "uebungen": _uebungen_ansicht(modul),
        "rubrik_da": rubrik is not None, "rubrik_bestaetigt": uebungen.rubrik_bestaetigt(rubrik),
        "token": logik.formular_token(GEHEIM), "fehler": fehler, "eingabe_text": text, "eingabe_titel": titel,
        "endungen": ", ".join(uebungen.ENDUNGEN), "max_kb": uebungen.MAX_BYTES // 1024,
        "max_zeichen": uebungen.MAX_ZEICHEN}, status_code=status_code)


@app.get("/modul/{modul}")
def pruefungsseite(request: Request, modul: str):
    return _modul_seite(request, modul)


@app.get("/modul/{modul}/ueben")
def ueben(request: Request, modul: str):
    with SPERRE:
        m = _modul(modul)
        jetzt = _jetzt()
        s = _sitzung(m, modul, jetzt)
        _sitzung_schreiben(modul, s)
    karte = m.karten[s["warteschlange"][0]] if s["warteschlange"] else None
    daten = {**_rahmen(modul), "sitzung": s, "karte": karte, "offen": len(s["warteschlange"]),
             "veraltet": request.query_params.get("veraltet") == "1", "token": logik.formular_token(GEHEIM),
             "bewertungen": lernmodell.BEWERTUNGEN, "gesperrt": bool(m.gesperrt)}
    if karte:
        daten["thema"] = m.themen.get(karte["thema"], {}).get("titel", karte["thema"])
        daten["score"] = m.score(karte["thema"])
        daten["hat_bild"] = ablage.bild_pfad(UNI, modul, karte.get("bild")) is not None
        daten["hat_ganzes"] = ablage.bild_pfad(UNI, modul, logik.ganzes_bild(karte.get("bild"))) is not None
    return vorlagen.TemplateResponse(request, "ueben.html", daten)


@app.post("/modul/{modul}/bewerten")
def bewerten(request: Request, modul: str, token: Annotated[str, Form()] = "", karte: Annotated[str, Form()] = "",
             nr: Annotated[str, Form()] = "", bewertung: Annotated[str, Form()] = ""):
    if not logik.herkunft_passt(request.headers.get("origin"), request.headers.get("host"),
                                request.headers.get("sec-fetch-site")):
        raise HTTPException(403, "Formular kommt nicht von dieser Seite")
    if not logik.token_passt(GEHEIM, token):  # Dienst wurde neu gestartet, die Seite ist alt: nichts verloren
        return RedirectResponse(f"/modul/{modul}/ueben?veraltet=1", status_code=303)
    wert = logik.bewertung_lesen(bewertung)
    if wert is None:
        raise HTTPException(400, "Unbekannte Bewertung")
    with SPERRE:
        m = _modul(modul)
        jetzt = _jetzt()
        s = _sitzung(m, modul, jetzt)
        if logik.bewertung_anwenden(s, m, karte, nr, wert, jetzt):
            uebungen.vormerkung_entfernen(m.ordner, karte)
        _sitzung_schreiben(modul, s)
    return RedirectResponse(f"/modul/{modul}/ueben", status_code=303)


@app.get("/modul/{modul}/bild/{karte_id}/{art}")
def bild(modul: str, karte_id: str, art: str):
    karte = _modul(modul).karten.get(karte_id)
    if karte is None or art not in ("frage", "ganz"):
        raise HTTPException(404)
    eintrag = karte.get("bild") if art == "frage" else logik.ganzes_bild(karte.get("bild"))
    pfad = ablage.bild_pfad(UNI, modul, eintrag)
    if pfad is None:
        raise HTTPException(404)
    return FileResponse(pfad)


def _formular_pruefen(request: Request, token: str | None) -> bool:
    """Herkunft falsch: 403. Rückgabe False: Token alt (Dienst neu gestartet), die Seite soll neu geladen werden."""
    if not logik.herkunft_passt(request.headers.get("origin"), request.headers.get("host"),
                                request.headers.get("sec-fetch-site")):
        raise HTTPException(403, "Formular kommt nicht von dieser Seite")
    return logik.token_passt(GEHEIM, token)


def _uebung_ordner(modul: str, uebung_id: str) -> Path:
    ordner = ablage.uebung_ordner(UNI, modul, uebung_id)
    if ordner is None:
        raise HTTPException(404)
    return ordner


def _auswertung(modul: str, uebung_id: str) -> dict | None:
    pfad = ablage.uebung_datei(UNI, modul, uebung_id, ablage.AUSWERTUNG)
    return lernmodell.lies_json(pfad, None) if pfad else None


@app.post("/modul/{modul}/uebung")
async def uebung_hochladen(request: Request, modul: str):
    m = _modul(modul)
    try:
        laenge = int(request.headers.get("content-length", ""))
    except ValueError:
        raise HTTPException(411, "Größe des Formulars fehlt") from None
    if laenge > MAX_FORMULAR_BYTES:  # vor dem Lesen: ein zu großer Körper landet gar nicht erst auf der Platte
        return _modul_seite(request, modul, f"Zu groß: höchstens {uebungen.MAX_BYTES // 1024} KB.", status_code=413)
    async with request.form(max_files=1, max_fields=4) as formular:
        token, text, titel, datei = (formular.get(n) for n in ("token", "text", "titel", "datei"))
        name, roh = None, b""
        if datei is not None and not isinstance(datei, str) and datei.filename:
            name = datei.filename
            roh = await datei.read(uebungen.MAX_BYTES + 1)
    text = text if isinstance(text, str) else ""
    titel = uebungen.titel_pruefen(titel if isinstance(titel, str) else "")
    if not _formular_pruefen(request, token if isinstance(token, str) else None):
        return _modul_seite(request, modul, "Die Seite war nicht mehr aktuell. Bitte noch einmal absenden.", text, titel, 400)
    try:
        if name and text.strip():
            raise uebungen.UploadFehler("Bitte entweder eine Datei oder Text, nicht beides.")
        if not name and not text.strip():
            raise uebungen.UploadFehler("Es kam weder eine Datei noch Text an.")
        inhalt = uebungen.datei_lesen(name, roh) if name else uebungen.text_pruefen(text)
    except uebungen.UploadFehler as f:
        return _modul_seite(request, modul, str(f), text, titel, 400)
    uebung_id = uebungen.anlegen(m.ordner, DATEN, modul, inhalt, titel, _jetzt())
    logger.info("Übung %s angelegt, %d Zeichen", uebung_id, len(inhalt))
    return RedirectResponse(f"/modul/{modul}/uebung/{uebung_id}", status_code=303)


@app.get("/modul/{modul}/uebung/{uebung_id}")
def uebung_seite(request: Request, modul: str, uebung_id: str):
    m = _modul(modul)
    ordner = _uebung_ordner(modul, uebung_id)
    pfad_stand = ablage.uebung_datei(UNI, modul, uebung_id, ablage.STAND)
    pfad_text = ablage.uebung_datei(UNI, modul, uebung_id, ablage.TRANSKRIPT)
    stand = lernmodell.lies_json(pfad_stand, {}) if pfad_stand else {}
    auswertung = _auswertung(modul, uebung_id)
    rubrik = uebungen.rubrik_lesen(m.ordner)
    ansicht = None
    if auswertung:
        ansicht = uebungen.ergebnis_ansicht(auswertung, uebungen.kartenstand_lesen(ordner), ablage.plan_lesen(UNI, modul), m.karten)
    return vorlagen.TemplateResponse(request, "uebung.html", {
        **_rahmen(modul), "uebung_id": uebung_id, "stand": stand, "laufstand": uebungen.stand_ansicht(stand, DATEN),
        "auswertung": auswertung, "ansicht": ansicht, "rubrik_hinweis": uebungen.rubrik_hinweis(auswertung, rubrik),
        "transkript": pfad_text.read_text(encoding="utf-8") if pfad_text else "", "token": logik.formular_token(GEHEIM),
        "veraltet": request.query_params.get("veraltet") == "1"})


@app.post("/modul/{modul}/uebung/{uebung_id}/neu")
def uebung_neu_starten(request: Request, modul: str, uebung_id: str, token: Annotated[str, Form()] = ""):
    ordner = _uebung_ordner(modul, uebung_id)
    if not _formular_pruefen(request, token):
        return RedirectResponse(f"/modul/{modul}/uebung/{uebung_id}?veraltet=1", status_code=303)
    with SPERRE:
        uebungen.neu_einreihen(ordner, DATEN, modul, uebung_id, _jetzt())
    return RedirectResponse(f"/modul/{modul}/uebung/{uebung_id}", status_code=303)


@app.post("/modul/{modul}/uebung/{uebung_id}/karten")
def karten_bestaetigen(request: Request, modul: str, uebung_id: str, token: Annotated[str, Form()] = "",
                       art: Annotated[str, Form()] = "", nr: Annotated[str, Form()] = ""):
    """nr ist eine Vorschlagsnummer oder "alle". Erst dieser Klick schreibt an karten.json oder vorgemerkt.json."""
    m = _modul(modul)
    ordner = _uebung_ordner(modul, uebung_id)
    if not _formular_pruefen(request, token):
        return RedirectResponse(f"/modul/{modul}/uebung/{uebung_id}?veraltet=1", status_code=303)
    if nr != "alle" and not nr.isdecimal():
        raise HTTPException(400, "Unbekannter Vorschlag")
    auswertung = _auswertung(modul, uebung_id)
    if auswertung is None:
        raise HTTPException(404)
    with SPERRE:
        uebungen.uebernehmen(m.ordner, ordner, auswertung, art, None if nr == "alle" else [int(nr)], _jetzt())
    return RedirectResponse(f"/modul/{modul}/uebung/{uebung_id}", status_code=303)


@app.get("/modul/{modul}/rubrik")
def rubrik_seite(request: Request, modul: str):
    m = _modul(modul)
    rubrik = uebungen.rubrik_lesen(m.ordner)
    if rubrik is None:
        raise HTTPException(404)
    return vorlagen.TemplateResponse(request, "rubrik.html", {
        **_rahmen(modul), "rubrik": rubrik, "bestaetigt": uebungen.rubrik_bestaetigt(rubrik),
        "token": logik.formular_token(GEHEIM), "veraltet": request.query_params.get("veraltet") == "1"})


@app.post("/modul/{modul}/rubrik/bestaetigen")
def rubrik_bestaetigen(request: Request, modul: str, token: Annotated[str, Form()] = ""):
    m = _modul(modul)
    if not _formular_pruefen(request, token):
        return RedirectResponse(f"/modul/{modul}/rubrik?veraltet=1", status_code=303)
    with SPERRE:
        uebungen.rubrik_bestaetigen(m.ordner, _jetzt())
    return RedirectResponse(f"/modul/{modul}/rubrik", status_code=303)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    port = logik.port_pruefen(PORT)
    logger.info("Uni-Portal hört auf 127.0.0.1:%s", port)
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="info", proxy_headers=False, server_header=False)


if __name__ == "__main__":
    main()
