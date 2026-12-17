# Status: rechnungslegung (RL/JB abhaken)

## Übergabe 17.12.2026: weiter auf Windows, Einbau ins Benennungsprogramm
Jan will RL/JB abhaken in sein bestehendes Programm zur Pflege des Benennungsskripts einbauen. Das Programm läuft auf
Windows, auf Jans Arbeitsrechner. Weitergearbeitet wird von dort, per SSH auf diesen Server, Ordner
`/home/agent/agenten/rechnungslegung`. Das Benennungsprogramm selbst liegt NICHT auf dem Server: Der nächste Chat
muss sich von Jan zeigen lassen, wo es liegt und wie es aufgebaut ist (Sprache, Start, Oberfläche, wo Funktionen
eingehängt werden). Erst dann den Einbau planen und Jans Okay holen.
- Wiederverwendbar ohne Änderung: kern.py (Logik, nur Bordmittel und openpyxl) und anonym.py. Alles Mac-Spezifische
  steckt in app.py und im Starter:
  - Dateiauswahl per `osascript` (app.py, api_liste) -> unter Windows tkinter.filedialog oder der Dialog des
    Benennungsprogramms.
  - Ordner zeigen per `open` (Sicherungen, Anonym) -> `os.startfile(ordner)`.
  - Starter „RL-JB abhaken.command“ (zsh) -> .bat oder Aufruf aus dem Benennungsprogramm.
  - Excel-Sperrdatei `~$Name.xlsx` gibt es unter Windows genauso (kern.excel_offen). Excel sperrt die Datei unter
    Windows zusätzlich hart: Speichern bei offener Liste schlägt fehl, Fehlermeldung muss verständlich bleiben.
- maske.html ist eine eigenständige Seite (lokaler HTTP-Server in app.py). Hat das Benennungsprogramm eine eigene
  Oberfläche, entscheidet Jan, ob die Maske bleibt oder die Funktion dort eingebaut wird.
- Echte Daten liegen nur auf Jans Rechnern. Für Fehlersuche: ··· „Anonymisiert speichern“, Dateien nach
  `rechnungslegung/data/anonym/` (nicht im Repo). Echte Mandantennamen nie ins Repo und nie in den Chat.
- Offen aus dem letzten Lauf: Jan meldete falsche Haken (Bericht fürs Vorjahr als dieses Jahr gezählt). Behoben über
  Zeitraum im Dateinamen und Monat RL (7c206af), an echten Daten aber nicht geprüft.
- Nicht verwechseln: `/home/agent/datenpflege/berichte_abhaken/` und die ZIP/tar.gz in `/home/agent/datenpflege/` sind
  alte Stände vom 16.12. vormittags (vor Blättern, Filtern, Haken, Anonymisierung). Gültig ist nur dieser Ordner.

## Zweck
Hakt in Jans Mandantenliste (Excel, Blätter z. B. „Übersicht TC“ und „Übersicht CC“, je Blatt: Betreuung | Monat RL |
… | RL | JB | …) die Spalten RL und JB ab, wenn der Butler-Export einen passenden Eintrag im gewählten Jahr zeigt.
Kein Agent: läuft ohne Claude als kleine Maske im Browser auf Jans Mac.

## Stand (16.12.2026)
- Umbau nach Jans Vorgabe 16.12.2026 fertig und getestet (tests/, 25 Tests, Linter grün), nur mit erfundenen Daten.
  Auf Jans Mac und mit echtem Butler-Export noch nicht gelaufen.
- Bedienung: Export reinziehen (Excel mit beliebig vielen Blättern, oder mehrere Dateien). Unter „Blätter“ je
  Export-Blatt das Ziel-Blatt der Mandantenliste wählen (Vorschlag über gemeinsame Wörter, „alle Blätter“, „nicht
  verwenden“). Unter „Filter“ Regeln: Spalte, enthält Text, Ziel RL/JB; Zahl der Treffer im Jahr daneben, ein Klick
  zeigt die getroffenen Export-Zeilen (anderes Jahr und nicht gefunden durchgestrichen). Vorschau je Blatt, Häkchen
  per Klick auslassen, ein Knopf trägt ein, Rückgängig über die Meldung. Unter „Nicht in der Mandantenliste“ je Name
  eine Blattauswahl: gewählte Namen werden beim Eintragen unter dem letzten Mandanten angelegt, so vollständig wie
  möglich (Format, Formeln, Auswahllisten der Zeile darüber, Excel-Tabelle verlängert, Monat RL aus dem
  Zeitraumbeginn, gleichnamige Spalten aus dem Export, z. B. Amtsgericht).
- ··· „Anonymisiert speichern“ (anonym.py): Kopien von Liste und Export im Ordner „Anonym“ neben der Liste. Jedes groß
  geschriebene Wort außer Fachwörtern -> festes Kunstwort (gleich in beiden Dateien, Schlüssel je Lauf neu, nicht
  gespeichert), Geburtsdaten vor 2000 mit anderem Tag/Monat, lange Ziffernfolgen -> Nullen, Kommentare entfernt.
  Kopfzeilen, Blattnamen, Dokumentarten, Daten, Status bleiben. Test: gleiche Haken wie mit den echten Daten.
  Jan prüft die Dateien und schickt sie nach rechnungslegung/data/anonym/ (nicht im Repo).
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
- Blattvorschlag: das Blatt der Liste, in dem die Mandanten des Export-Blatts stehen; sonst gemeinsame Wörter im
  Namen; sonst Kürzel aus Personennamen (Thomas Chaya -> TC) in Blatt-, Dateiname oder einer Spalte des Exports.
  Eine von Hand gewählte Zuordnung ist gespeichert und geht vor.
- Zuordnung Mandant: Spalte mit Namen + Geburtsdatum, die zur Spalte Betreuung passt (Reihenfolge, Leerzeichen,
  Akzente egal); nur im zugeordneten Blatt der Mandantenliste.
- Regel trifft, wenn der Text in der gewählten Spalte vorkommt (Groß/klein, Akzente, Satzzeichen egal).
- Jahr (berichtsjahr): Ende des Zeitraums im Dokumentnamen („vom 15.10.2024 bis 14.10.2025“, „10/2025“, „2025“;
  Daten mehr als 3 Jahre vom Versand weg wie Geburtsdaten zählen nicht). Ohne Zeitraum das Versanddatum („gesendet
  am“, sonst „Briefdatum“, im ··· änderbar); liegt es vor dem Monat RL des Mandanten, zählt es fürs Vorjahr.
  Zählt, wenn es im oben gewählten Jahr liegt; die Trefferliste zeigt das Jahr je Eintrag.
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
0. Jan meldet 16.12.2026 falsche Haken (Bericht fürs Vorjahr als dieses Jahr gezählt). Behoben über Zeitraum und
   Monat RL, aber an echten Daten nicht geprüft; dafür anonymisierte Dateien von Jan abwarten (data/anonym/).
1. Erster Lauf auf Jans Mac mit echtem Butler-Export und echter Mandantenliste; Jans Freigabe. Danach ansicht-neu/
   und RL-JB-abhaken.zip im Ordner löschen (nicht im Repo).
2. Windows: braucht .bat-Start, Windows-Dateidialog und Explorer statt `open` (Jan: erstmal nur Mac).

## Gelernte Regeln
- (noch keine)
