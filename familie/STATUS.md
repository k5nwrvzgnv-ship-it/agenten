# Status: Agent familie

## Zweck
Assistent für die Verwaltung der Familie (Jan, Lia, Tochter), Auftrag Jan 25.12.2026. Stufe 1: Handbuch, gemeinsamer
Eingang, Familienkalender, Sonntagsbriefing. Danach: 2 Papierkram, 3 Geld, 4 Alltag, jeweils erst auf Jans Wort.

## Stand (25.12.2026)
- Code und Tests fertig, Probeläufe mit erfundenen Briefen gut (rund 0,01 bis 0,04 USD je Nachricht).
- Noch nichts eingerichtet: keine .env, kein Bot, keine Dienste. Nie gegen echtes Telegram, echtes iCloud, ein echtes
  Postfach oder mit API-Schlüssel gelaufen.

## Wartet auf Jan
`einrichten.py` starten: Bot, Gruppe, API-Schlüssel, Kalender, App-Passwort, später ein Postfach.

Danach, Jans Okay liegt vor (25.12.2026, „Freischalten“): familie-gruppe.service und familie.timer einrichten und starten
(Befehle in systemd/familie-gruppe.service), mit einer echten Nachricht prüfen, dann agentenzentrale.service einmal neu
starten (erst dann gibt es /familie). Ohne .env nicht starten: Der Dienst stürzt sonst sofort ab und meldet Ausfälle.
Die Ausnahme für Termine steht in CLAUDE.md (Harte Regeln).

## Ablauf
- Gruppe mit Jan, Lia und dem Bot. Nachricht, Foto oder PDF -> Eingang auf Platte -> Claude liest (nur Read, kein Netz)
  -> JSON -> Python prüft, schreibt ins Handbuch und antwortet. Fragen beantwortet er aus Handbuch, Fristen, Kalender, Anhang.
- Termine: Entwurf in der Freigabe, ✓ oder ✗ in der Gruppe, beide dürfen. Antworten ändert den Vorschlag. Eintragen legt
  nur neu an, ändert und löscht nie.
- familie.timer (8, 13, 19 Uhr): Mails holen, an Fristen erinnern (7 Tage und 1 Tag vorher), sonntags um 19 Uhr das Briefing.
- Claude nicht verfügbar oder Monatslimit erreicht: Eingänge bleiben liegen, eine Nachricht, später nachgeholt.
  Erinnerungen und ein schlichtes Briefing kommen trotzdem.

## Datenschutz
- Handbuch, Eingänge und Fotos liegen nur in data/ (nicht im Repo, nachts verschlüsselt gesichert).
- Was in einem Foto, PDF oder Text steht, geht zur Auswertung an Claude. IBANs werden nur in Text geschwärzt, nicht in
  Fotos und PDFs.
- Privater Chat mit dem Bot: bleibt bei der Person (Feld `nur`), auch in Prompts und Erinnerungen. Jan hat als Betreiber
  des Servers technisch Zugriff auf alles, Lia sollte das wissen.
- Persönliche Kalender: Die andere Person und Claude sehen nur „belegt“ (KALENDER_TITEL hebt das auf).
- Dokumente und Mails dürfen nur ergänzen, nie abhaken, zuordnen, ersetzen oder streichen.

## Grenzen
- Keine Sprachnachrichten (bräuchte ein Paket), kein HEIC und kein Word: Er bittet um Foto oder PDF.
- Keine Wiederholtermine, kein Verschieben oder Löschen im Kalender.
- Wer zuständig ist, rät er nie: Ohne Angabe steht „wer?“ da.

## Aufbau
- gruppe.py (Bot), agent.py (Timer-Lauf), einrichten.py (Zugänge), telegram_api.py, eingaenge.py (Ablage)
- Reine Logik: handbuch.py, fragen.py (22 Fragen), auswertung.py, kalendersicht.py, briefing.py
- Konto: eigener API-Schlüssel ([konto.agenten] in shared/einstellungen.toml), Limit api_monatslimit_usd = 25
- Daten: data/handbuch.json, data/eingang/, data/stand.json, data/briefing.json. Logs ohne Inhalte.

## Gelernte Regeln
- (noch keine)
