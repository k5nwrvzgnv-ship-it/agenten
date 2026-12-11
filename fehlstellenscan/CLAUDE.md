# fehlstellenscan: Regeln für Chats in diesem Ordner

**Umgezogen (10.12.2026).** Der Fehlstellen-Scan lebt jetzt auf dem Projektserver: Repo
/srv/git/fehlstellenscan.git, gearbeitet wird übers Board „enginirs“ (https://board.meldro.de) oder im eigenen Klon.
Dieser Ordner auf Jans Server ist nur noch Rest: hier nichts mehr ändern oder committen. Neurolign und Rüdiger laufen
seit 10./11.12. drüben, ihre Dienste hier sind abgeschaltet. Neue Aufgaben gehören ins Board.

Gilt zusätzlich zur CLAUDE.md im Hauptordner (falls vorhanden). Ziel: wenig Kontext, damit die Ergebnisse gut bleiben.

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

## Agenten im Board „enginirs“
Gilt für Agenten im Board (Repo /srv/git/fehlstellenscan.git auf dem Projektserver). Sie laufen ohne Rückfrage,
darum harte Grenzen. Arbeit für Jan, Henri und Felix; Deutsch, kurz, einfache Sprache, keine Emojis.
- Nichts nach außen: keine Mails, Nachrichten, Bestellungen, Käufe, Abgaben, Formulare. Was nach außen soll
  (Böhme, TU, Händler), nur als Entwurf in einer Datei oder einem Plan, abschicken tun Menschen.
- Keine Fotos, Labels, Rohbilder, Modellgewichte oder Besprechungs-Transkripte ins Repo oder in Plans. Zum Ansehen
  nur kleine Probe-Daten, die schon im Repo liegen.
- Keine Zugangsdaten, Tokens oder Links mit Zugangsdaten in Dateien, Plans oder Ausgaben.
- Code von Rüdiger (gruppe.py, gruppe_logik.py) und Neurolign (aufnahme/) nur ändern, wenn die Aufgabe das
  ausdrücklich verlangt.
- Profis (Crew-Mitglieder mit Fachwissen, z. B. für Machine Learning) kommen später als Skill unter
  .claude/skills/. Gibt es einen, und nennt die Aufgabe ihn, diesen Skill laden. Plan: docs/board-profis-vorschlag.md.
- Tests: `.venv/bin/python -m unittest discover -s tests -t .`. Bekannte Fehler beim Laden (agentkit fehlt im
  Board-Klon: test_gruppe_logik, test_umgebung, test_kisicht u. a.) zählen nicht, neue Fehler schon.
- Nach jeder Aufgabe Stand nachziehen wie unter Übergabe (Themendatei in docs/stand/, eine Zeile in STATUS.md).
