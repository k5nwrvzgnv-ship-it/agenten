# fehlstellenscan: Regeln für Chats in diesem Ordner

Gilt zusätzlich zur CLAUDE.md im Hauptordner. Ziel: wenig Kontext, damit die Ergebnisse gut bleiben.

## Einstieg
- STATUS.md ganz lesen (kurz). Dann nur die Themendatei aus dem Wegweiser, die zur Aufgabe passt, und darin
  gezielt suchen (`grep -n`, `sed -n a,bp`). Nicht vorsorglich weitere Dateien lesen.
- docs/reports/, docs/research_notes/, unterlagen/ und alte Pläne in docs/ nur öffnen, wenn die Aufgabe sie braucht.

## Kontext sparen
- Dateien über 300 Zeilen nie ganz ausgeben, sondern `grep -n` und Ausschnitte. Groß sind u. a.
  aufnahme/server.py, aufnahme/kette.py, simulation/modell.py, die Themendateien fotobox.md und ziele.md.
- Ausgaben von Befehlen begrenzen (`| head`, `| tail -20`, `wc -l`), Testläufe mit `-q`.
- Screenshots (Chrome, computer-use, Blender) nur, wenn das Bild die Frage beantwortet, klein (scale 0.3 bis 0.5),
  nicht nach jedem Klick.
- Keine Sitzungsprotokolle unter ~/.claude/projects/ lesen.
- Breite Suchen oder Recherchen über viele Dateien in einem Subagenten, der nur das Ergebnis zurückgibt.

## Übergabe
- Eine Aufgabe pro Chat. Ist sie fertig oder wird der Chat lang (rund 100 Werkzeugaufrufe): Stand in die
  Themendatei unter docs/stand/, eine Zeile in STATUS.md (Aktuell oder Offene Punkte), dann neuer Chat.
- Themendateien und STATUS.md beschreiben den Stand, keinen Verlauf: Überholtes ersetzen oder streichen statt
  anhängen (der Verlauf steht in Git). STATUS.md bleibt unter 15 KB, eine Themendatei möglichst unter 30 KB.
- Neues Thema: neue Datei in docs/stand/ und eine Zeile im Wegweiser der STATUS.md.
