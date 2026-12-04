"""Wer darf was im Servermodus (neurolign.meldro.de). Reine Logik ohne Netz, getestet in tests/test_zugang.py.

Caddy prüft das Passwort (basicauth je Person) und setzt die Kopfzeile X-Nutzer. Dieser Kopfzeile wird nur
geglaubt, wenn die Anfrage von 127.0.0.1 kommt (Caddy auf demselben Server) und der Host stimmt. Jan, Henri und
Felix dürfen alles, was es im Servermodus gibt, als vollwertige Kollegen (Jan 26.11.2026)."""

from urllib.parse import urlsplit

HOST = "neurolign.meldro.de"
HERKUNFT = f"https://{HOST}"
NUTZER = ("jan", "henri", "felix")

ANSEHEN, HOCHLADEN, LABELN, VERWALTEN, TRAINIEREN = "ansehen", "hochladen", "labeln", "verwalten", "trainieren"
ALLES = frozenset({ANSEHEN, HOCHLADEN, LABELN, VERWALTEN, TRAINIEREN})
RECHTE = {name: ALLES for name in NUTZER}

# POST-Wege im Servermodus und das Recht, das sie brauchen. Die Oberfläche ist dieselbe wie auf dem Mac; nur die
# Wege des iPhones (/h/...) gibt es dort nicht. Training, Abbrechen und Teil gehen durch den Tunnel an Jans Mac.
POST_WEGE = {
    "/api/balken": HOCHLADEN,
    "/api/hochladen": HOCHLADEN,
    "/api/datei": HOCHLADEN,
    "/api/vorschub": HOCHLADEN,
    "/api/ausloesen": HOCHLADEN,
    "/api/kamera": HOCHLADEN,
    "/api/einstellungen": VERWALTEN,
    "/api/zuschnitt": VERWALTEN,
    "/api/rand": VERWALTEN,
    "/api/massstab": LABELN,
    "/api/kontrolle": LABELN,
    "/api/form": VERWALTEN,
    "/api/loeschen": VERWALTEN,
    "/api/serie-neu": VERWALTEN,
    "/api/serie-zurueck": VERWALTEN,
    "/api/zurueck": VERWALTEN,
    "/api/balken-weg": VERWALTEN,
    "/api/balken-zurueck": VERWALTEN,
    "/api/label": LABELN,
    "/api/klassen": LABELN,
    "/api/foto-massstab": LABELN,
    "/api/lamelle": LABELN,
    "/api/foto-weg": VERWALTEN,
    "/api/foto-zurueck": VERWALTEN,
    "/api/training": TRAINIEREN,
    "/api/abbrechen": TRAINIEREN,
    "/api/teil": TRAINIEREN,
    "/api/vorlabeln": LABELN,
    "/api/vorlabeln-abbrechen": LABELN,
    "/api/kisicht-schaetzen": LABELN,          # KI-Sicht rechnet auf dem Server (aufnahme/kisicht.py)
    "/api/kisicht": LABELN,
    "/api/kisicht-abbrechen": LABELN,
}


def host_von(kopf: str | None) -> str:
    kopf = (kopf or "").strip().lower()
    return "" if kopf.startswith("[") else kopf.rsplit(":", 1)[0]


def nutzer_aus(client: str, host: str | None, x_nutzer: str | None, erwarteter_host: str = HOST) -> str | None:
    """Name aus X-Nutzer, nur von 127.0.0.1 mit passendem Host und nur bekannte Namen. Sonst None."""
    if client != "127.0.0.1" or host_von(host) != erwarteter_host:
        return None
    name = (x_nutzer or "").strip().lower()
    return name if name in RECHTE else None


def darf(nutzer: str | None, recht: str) -> bool:
    return nutzer is not None and recht in RECHTE.get(nutzer, set())


def herkunft_ok(origin: str | None, referer: str | None, erwartet: str = HERKUNFT) -> bool:
    """Schutz gegen fremde Seiten, die im Browser der Person POST schicken: Origin muss stimmen; fehlt Origin, dann
    der Referer. Fehlt beides, wird abgelehnt."""
    if origin:
        return origin.rstrip("/") == erwartet
    if referer:
        t = urlsplit(referer)
        return f"{t.scheme}://{t.netloc}" == erwartet
    return False


def post_erlaubt(nutzer: str | None, weg: str) -> tuple[int, str] | None:
    """None, wenn erlaubt, sonst (Status, Text)."""
    recht = POST_WEGE.get(weg)
    if recht is None:
        return 404, "Gibt es hier nicht."
    if not darf(nutzer, recht):
        return 403, "Nicht erlaubt."
    return None
