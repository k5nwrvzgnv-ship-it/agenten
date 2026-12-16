# Status: rechnungslegung (RL/JB abhaken)

## Zweck
Hakt in Jans Mandantenliste (Excel, Blätter z. B. „Übersicht TC“ und „Übersicht CC“, je Blatt: Betreuung | Monat RL |
… | RL | JB | …) die Spalten RL und JB ab, wenn der Butler-Export einen passenden Eintrag im gewählten Jahr zeigt.
Kein Agent: läuft ohne Claude als kleine Maske im Browser auf Jans Mac.

## Stand (16.12.2026)
- Umbau nach Jans Vorgabe 16.12.2026 fertig und getestet (tests/, 16 Tests, Linter grün), nur mit erfundenen Daten.
  Auf Jans Mac und mit echtem Butler-Export noch nicht gelaufen.
- Bedienung: Export reinziehen (Excel mit beliebig vielen Blättern, oder mehrere Dateien). Unter „Blätter“ je
  Export-Blatt das Ziel-Blatt der Mandantenliste wählen (Vorschlag über gemeinsame Wörter, „alle Blätter“, „nicht
  verwenden“). Unter „Filter“ Regeln: Spalte, enthält Text, Ziel RL/JB; Zahl der Treffer im Jahr daneben, ein Klick
  zeigt die getroffenen Export-Zeilen (anderes Jahr und nicht gefunden durchgestrichen). Vorschau je Blatt, Häkchen
  per Klick auslassen, ein Knopf trägt ein, Rückgängig über die Meldung. Unter „Nicht in der Mandantenliste“ je Name
  eine Blattauswahl: gewählte Namen werden beim Eintragen unten im Blatt angelegt (Format der Zeile darüber).
- Aussehen wie der Arbeitsplatz (ruhig.css: Inter eingebettet, Weiß/Grau, Blau nur für Hauptknopf und neue Häkchen).

## Aufbau
- kern.py: Logik ohne Netz. Oben EINSTELLUNGEN: STANDARD_REGELN (erster Start), EINTRAG („✓“), ANGEFANGEN („x“ wird ersetzt), Status- und Kopfwörter.
- app.py: lokaler HTTP-Server auf 127.0.0.1 (Zufallsport), öffnet den Browser, beendet sich 60 s nach Schließen des
  Fensters. Liste, Regeln, Blattzuordnung und Spalten in ~/.rl_jb_abhaken.json (nicht im Browser: der Port wechselt).
- maske.html: die Oberfläche (ohne externe Dateien, Schrift Inter als data-URL, Lizenz LIZENZ-OFL.txt).
  Zeichen: blau gefüllt = wird eingetragen, gestrichelt leer = ausgelassen, grau = steht schon drin,
  kleiner gestrichelter Kreis = Status nicht versendet (z. B. Entwurf), Status im Tooltip.
- "RL-JB abhaken.command": Start per Doppelklick auf dem Mac (sucht ein Python mit openpyxl, z. B. Anaconda).
- .venv nur für die Tests; requirements.txt: openpyxl.
- Sicherungen: Ordner "Sicherungen" neben der Mandantenliste, vor jedem Eintragen eine Kopie.

## Regeln (kern.py)
- Zuordnung Mandant: Spalte mit Namen + Geburtsdatum, die zur Spalte Betreuung passt (Reihenfolge, Leerzeichen,
  Akzente egal); nur im zugeordneten Blatt der Mandantenliste.
- Regel trifft, wenn der Text in der gewählten Spalte vorkommt (Groß/klein, Akzente, Satzzeichen egal).
- Jahr: Ende des Zeitraums im Dokumentnamen („vom 15.10.2024 bis 14.10.2025“ -> 2025), steht dort kein Datum, aus
  „gesendet am“, sonst „Briefdatum“ (im ··· unter Spalten änderbar). Zählt, wenn es im oben gewählten Jahr liegt.
  Mehrere Treffer je Mandant und Spalte: der neueste.
- Eintrag „✓“. „x“ in der Zelle heißt angefangen und wird durch den Haken ersetzt; alles andere bleibt stehen.
  Ist die Liste in Excel offen (~$-Datei), wird nicht geschrieben.
- Schlussbericht/Schlussrechnung (NOTIZ_BEI): in die Spalte Notiz kommt „Schlussbericht zum <Ende des Zeitraums>“
  (z. B. Sterbedatum), angehängt, je Datum nur einmal. Ohne Notizspalte keine Notiz.

## Entscheidungen
- 16.12.2026 (Jan): Status entscheidet nichts, höchstens kleine Markierung. In die Zelle kommt ein Haken, „x“ steht
  in der Liste für angefangen. Getrennt: jedes Dokument hakt nur seine Spalte ab (Rechnungslegung und
  Vermögensverzeichnis RL, Berichte JB). Berichtsjahr aus dem Zeitraum, nicht aus dem Versanddatum. Schlussbericht
  mit Datum in die Notiz. Fehlende Namen lassen sich in die Liste aufnehmen.
- 16.12.2026 (Jan): Export hat mehrere Blätter (TC, CC), Mandantenliste auch; Zuordnung und Filter wählbar und
  sichtbar, „so parametrisch wie möglich“.
- 16.12.2026: Testdaten nur mit erfundenen Namen, echte Mandanten nie ins Repo.

## Offene Punkte
1. Erster Lauf auf Jans Mac mit echtem Butler-Export und echter Mandantenliste; Jans Freigabe. Danach ansicht-neu/
   und RL-JB-abhaken.zip im Ordner löschen (nicht im Repo).
2. Windows: braucht .bat-Start, Windows-Dateidialog und Explorer statt `open` (Jan: erstmal nur Mac).

## Gelernte Regeln
- (noch keine)
