# Plan: Bisherige Arbeit im Board (jan.meldro.de) sichtbar machen

Stand 14.12.2026. Nur Plan, nichts gebaut. Grundlage: CLAUDE.md, STATUS.md, die STATUS.md der Agent-Ordner,
uni/board-jan-plan.md, uni/board-bruecke-plan.md, board/STATUS.md, die Wegweiser in uni/board-jan/projekte/ und
die Board-Quelle 25b51df (/srv/git/board-quelle.git, docs/plugins.md).

## Ausgangslage
- Das Board kennt fünf Projekte. Jedes ist ein Wegweiser-Repo (/srv/git/<projekt>.git), dessen CLAUDE.md den
  Board-Agenten sagt, wo die echten Ordner liegen. Für Jan ist davon im Board nichts zu sehen: keine Aufgaben, keine
  Ergebnisse, keine Links. Was es gibt, liegt in Telegram (Zentrale), im Arbeitsplatz (uni.meldro.de), in Lias
  Web-App (lia.meldro.de), im Leitstand (nur per SSH-Tunnel) und in Git.
- Die Brücke Board <-> Zentrale (Agent board, 127.0.0.1:8799) läuft. Das Plugin „Zentrale“ im Board (Teil 2) fehlt.

## Was das Board an Orten bietet (geprüft in docs/plugins.md)
| Ort | Was dort hingehört | eingebaut nutzbar? |
|---|---|---|
| Projekt mit Aufgaben (Up next, Review, Merged) | Arbeit, die ein Board-Agent macht | ja, aber nur für neue Arbeit |
| Needs you (Inbox) | was auf Jan wartet | ja, Plugins können Gruppen ergänzen |
| System-Panel | Zustand von Diensten und Box | ja, Plugins können Zeilen ergänzen (`systemRows`) |
| Mindmap, Agenda | Ideen, Gesprächspunkte | passt nicht für Bestand |
| Ideas | fremde Links sammeln | passt nicht |
| Reiter (Tab) eines Plugins | eigene Ansicht, je Projekt oder fürs ganze Board | nur per eigenem Plugin |
| Plugin-Adressen (GET) | Daten fürs eigene UI | nur GET; POST weist das Board ab |

Grenzen: Ein eigenes Plugin entsteht nur als Board-Aufgabe, die Jan prüft und merged (Settings › Plugins ›
New plugin). Es kann Aufgaben anlegen, aber nicht starten. Netz nur zu Hosts aus seinen Rechten (`net:127.0.0.1`).
Einen Unix-Socket (Leitstand) erreicht es nicht. Erledigte Aufgaben nachträglich anlegen, um Vergangenes zu zeigen,
wäre ein gefälschter Verlauf: das nicht.

Ergebnis der Prüfung: Für den Bestand gibt es im Board keinen guten eingebauten Ort. Es braucht genau einen neuen
Reiter. Für Dienst-Zustand passt das System-Panel. Alles andere bleibt, wo es ist, und wird verlinkt.

## Vorschlag: ein Reiter „Bestand“ je Projekt, im Plugin „Zentrale“
- Kein zweites Plugin. Das ohnehin geplante Plugin „Zentrale“ (scope board, gleicher Schlüssel, gleiche Adresse
  127.0.0.1:8799) bekommt in einer zweiten Aufgabe (Change…) einen Reiter. Der Reiter zeigt immer das Projekt,
  das gerade im Board offen ist. Name und Symbol des Reiters: Jan (Frage 4).
- Inhalt je Projekt, in dieser Reihenfolge, nur lesen:
  1. **Orte**: Links auf die bestehenden Oberflächen (Arbeitsplatz-Ort, Web-App, Telegram-Bot). Öffnen im neuen
     Fenster, kein Einbetten (eigene Anmeldung bei Caddy, Frage 5).
  2. **Agenten und Dienste**: je Agent eine Zeile: Name, Zweck in einem Satz, läuft / ruht / Fehler, letzter Lauf.
  3. **Zuletzt fertig**: die letzten Ergebnisse der Agenten dieses Projekts (Titel, Datum, Link in den
     Arbeitsplatz, wenn es dort ein Dokument gibt). Höchstens 10.
  4. **Verlauf**: die letzten Commits in den Ordnern des Projekts (`git log -- <ordner>`), höchstens 10.
  5. **Stand**: die STATUS.md des Projektordners zum Aufklappen (nur Jans Agenten, nicht lia/).
- Keine Knöpfe außer den Links. Keine Freigaben im Board: Entwürfe bleiben in der Zentrale (harte Regel), der Reiter
  zeigt höchstens ihre Zahl.
- Daten: `GET /bestand?projekt=<id>` am Agent board (127.0.0.1:8799, Kopfzeile X-Zentrale-Schluessel). Python liest
  nur: Zuordnung Projekt -> Ordner/Agenten/Links aus einer neuen Datei board/projekte.toml, Dienstzustand per
  `systemctl --user is-active`, letzte Läufe aus shared/verbrauch/laeufe.jsonl, Ergebnisse aus
  shared/auftraege/erledigt/ (nur `daten.titel`, sonst erste Zeile gekürzt), Git-Log, STATUS.md. Keine
  Auftragstexte, keine Dateien, keine Zugangsdaten. Das Plugin holt per GET und zeigt an; es speichert nichts.
- System-Panel: dieselbe Quelle liefert zwei Zeilen fürs ganze Board: „Dienste: n laufen, m mit Fehler“ und
  „Nachtprüfung: grün/rot (Datum)“. Ersetzt den Leitstand nicht, macht ihn für den Alltag aber unnötig.

## Zuordnung je Projekt
| Projekt | Vorhandenes | Ort im Board | neu nötig? |
|---|---|---|---|
| Uni | Agent uni (Moodle, Fristen, Postfach, Lernen, Exposé, Recherche; Dienst + Timer), Arbeitsplatz uni.meldro.de (Orte: Module, Forschungsprojekt Fehlstellen), altes uni/portal (8793, nur lokal), dokumente (Zusammenfassungen, Präsentation, Bericht) | Bestand: Link Arbeitsplatz `/` und je Modul-Ort, Zeilen uni und dokumente, letzte Ergebnisse | Reiter, projekte.toml |
| Uni | Fehlstellen-Scan mit Rüdiger | liegt auf dem anderen Board (board.meldro.de) | nur ein Link, nichts übernehmen |
| Uni oder Server | holzbalkenscan (Prüfstand Felix' Verfahren, 20 erledigte Läufe) | Bestand: Zeile, letzte Läufe | Zuordnung: Frage 3 |
| Lia | lia/* (unterricht, examen, theater, recherche, auswertung, chat, schnell, verwaltung, vabali), Web-App lia.meldro.de, lia-zentrale | Bestand: nur Link Web-App und Dienstzustand, keine Titel, kein Verlauf, kein STATUS | Frage 1 |
| Geschäft | finance (Recherchen, Ort „Finanzen“ im Arbeitsplatz), kleinanzeigen (Bot), Vinted-Bot, kcalbot, /home/agent/geschaeft (Arbeitsstand, Karriere, Onchain) | Bestand: Link Arbeitsplatz `/ort/finanzen`, Zeilen der vier Dienste, Liste der Notizen in geschaeft/ | Reiter, projekte.toml |
| Kreta-Haus | /home/agent/kreta-haus (Unreal-Projekt, Referenzen, Modelle) | Bestand: README zum Aufklappen, zuletzt geänderte Dateien (kein eigenes Git, kein Verlauf) | nur projekte.toml |
| Server | Zentrale, Leitstand, Feedback, Renderer, Nachtprüfung, posteingang, board, Sicherung | System-Panel (Zeilen) und Bestand: Zeilen aller übrigen Dienste, Verlauf von shared/ | Reiter, System-Zeilen |

Nicht ins Board: Inhalte von Mails, Auftragstexte, Dokumente selbst (die bleiben im Arbeitsplatz), Lias Inhalte,
Schülerdaten, Fristen-Erinnerungen (bleiben in Telegram), alles aus .env.

## Reihenfolge
| Schritt | Was | Wer | Jan entscheidet |
|---|---|---|---|
| 1 | Offene Fragen unten beantworten | Jan | ja |
| 2 | Teil 2 der Brücke wie geplant: Plugin „Zentrale“ anlegen, mergen, einschalten, Schlüssel eintragen | Jan, Board-Aufgabe in Server | Merge |
| 3 | board/projekte.toml (Zuordnung) und `GET /bestand` mit Tests, Dienst neu starten | Chat in board/ | Okay zum Neustart |
| 4 | Plugin „Zentrale“ › Change…: Reiter „Bestand“ und System-Zeilen, Vertrag aus Schritt 3 | Board-Aufgabe in Server | Merge |
| 5 | Ansehen in allen fünf Projekten, Nachbessern über Change… | Jan | ja |
| 6 | Wegweiser-CLAUDE.md um den Hinweis auf den Reiter ergänzen | Board-Aufgabe in Server oder Hauptordner-Chat | nein |

Aufwand: Schritt 3 klein (eine Datei, ein Endpunkt, nur lesen). Schritt 4 mittel (UI-Teil im Plugin, check.mjs).
Bauen ohne Schritt 2 geht nicht, weil Schlüssel und Adresse in den Einstellungen dieses Plugins liegen.

## Offene Fragen an Jan
1. Lia im Board: nur Link auf ihre Web-App und ob ihre Dienste laufen (Vorschlag), oder gar nichts?
2. Reicht ein Reiter je Projekt, oder willst du zusätzlich eine Übersicht aller Projekte auf einer Seite?
3. holzbalkenscan: zu Uni (Forschung Holz) statt Server? Und posteingang und dokumente: Server oder Uni?
4. Name und Symbol des Reiters („Bestand“ ist ein Arbeitstitel).
5. Links öffnen den Arbeitsplatz mit seiner eigenen Anmeldung (Caddy). Reicht das, oder soll später eine
   gemeinsame Anmeldung geprüft werden? (eigener Plan, nicht Teil dieses)
6. Altes uni/portal (8793, läuft nur noch lokal): im Board verschweigen, oder abschalten (offen seit 19.11.)?
