# Status: rechnungslegung (RL/JB abhaken)

## Zweck
Hakt in Jans Mandantenliste (Excel: Betreuung | Monat RL | Wohnform | TG | SV-Erkl. | RL | JB | Amtsgericht | Notiz)
die Spalten RL und JB ab, sobald der Butler-Export eine versendete Rechnungslegung bzw. einen Bericht zeigt.
Kein Agent: läuft ohne Claude als kleine Maske im Browser auf Jans Mac.

## Stand (16.12.2026)
- Fertig und getestet (tests/, 11 Tests, Linter grün): Spaltenerkennung am Inhalt, Abgleich, Eintragen mit
  Sicherungskopie, Rückgängig. Auf Jans Mac noch nicht gelaufen, mit einem echten Butler-Export noch nicht getestet.
- Maske 16.12.2026 an den Arbeitsplatz angeglichen (ruhig.css: Inter eingebettet, Weiß/Grau, Blau nur für den
  Hauptknopf und was er einträgt, Rot nur für „bitte prüfen“). Titel mit Hauptknopf (Symbol + Anzahl) und „···“,
  darunter leise Zeile Jahr · Liste · Export, Tabelle ohne Karten, Klappen wie „Ohne Ordner“. Bilder in ansicht-neu/
  (erfundene Testdaten). Wartet auf Jans Freigabe.
- 16.12.2026 nach Jans Rückmeldung: liest alle Blätter der Mandantenliste („Übersicht TC“, „Übersicht CC“, Spalten
  je Blatt erkannt), nimmt mehrere Exporte auf einmal (TC und CC zusammen reinziehen), Arten zum An-/Abwählen oben
  (Auswahl bleibt im Browser gespeichert), je Zelle Kürzel und Berichtsjahr (z. B. „VV 26“, „AB 26“).

## Aufbau
- kern.py: Logik ohne Netz (Export lesen, Spalten erkennen, Abgleich, eintragen). Regeln oben unter EINSTELLUNGEN.
- app.py: lokaler HTTP-Server auf 127.0.0.1 (Zufallsport), öffnet den Browser, beendet sich 60 s nach Schließen
  des Fensters. Dateiauswahl der Mandantenliste über den Finder (osascript), Pfad in ~/.rl_jb_abhaken.json.
- maske.html: die Oberfläche (ohne externe Dateien, Schrift Inter als data-URL eingebettet, Lizenz LIZENZ-OFL.txt).
  Zeichen: blau gefüllt = wird eingetragen, gestrichelt leer = ausgelassen, grau = steht schon drin,
  gestrichelter Kreis = nur Entwurf, roter Punkt vor der Zeile = bitte prüfen (Grund im Tooltip).
- "RL-JB abhaken.command": Start per Doppelklick auf dem Mac (sucht ein Python mit openpyxl, z. B. Anaconda).
- .venv nur für die Tests; requirements.txt: openpyxl.
- Sicherungen: Ordner "Sicherungen" neben der Mandantenliste, vor jedem Eintragen eine Kopie.

## Regeln (kern.py)
- Zuordnung: Spalte mit Namen + Geburtsdatum, die zur Spalte Betreuung passt (Reihenfolge, Leerzeichen, Akzente egal).
- Zählt nur mit Status versendet/zugegangen. Sorten (SORTEN in kern.py): RL-Spalte: RL Rechnungslegung,
  SR Schlussrechnung, VV Vermögensverzeichnis; JB-Spalte: JB Jahres-, AB Anfangs-, SB Schlussbericht.
- Berichtsjahr: Ende des Zeitraums im Dokumentnamen ("bis 10.07.2026"), sonst Stichtag ("zum 01.03.2026"), sonst
  Versanddatum. Andere Jahre stehen unter „Übersprungen“.
- Eintrag: Versanddatum ("gesendet am", sonst Briefdatum). Gefüllte Zellen werden nie überschrieben.
- Ist die Liste in Excel offen (~$-Datei), wird nicht geschrieben.

## Entscheidungen
- 16.12.2026: Anschreiben "anbei: Jahresbericht ..." versendet, Bericht selbst Entwurf: wird abgehakt, mit ⚠
  "Entwurf" in der Vorschau (Jan kann es per Klick auslassen).
- 16.12.2026: Testdaten nur mit erfundenen Namen, echte Mandanten nie ins Repo.

## Offene Punkte
1. Jans Freigabe der neuen Maske; danach ansicht-neu/ löschen. Offen bei Jan (16.12. gefragt, nicht beantwortet):
   was in die Zelle soll (jetzt Versanddatum; Alternative „VV 26“), ob Entwürfe abgehakt werden (jetzt nein).
2. Erster Lauf auf Jans Mac mit echtem Butler-Export und echter Mandantenliste.
3. Vorschläge aus der Prüfung, nicht umgesetzt: Auswahl der Statuswerte, die als erledigt zählen; Berichtsjahr aus
   dem Export vorbelegen; ○ für fällige, noch offene RL laut Monat RL.
4. Windows: braucht .bat-Start, Windows-Dateidialog und Explorer statt `open` (Jan: erstmal nur Mac).

## Gelernte Regeln
- (noch keine)
