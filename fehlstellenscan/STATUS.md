# Status: Agent fehlstellenscan (Fehlstellen-Scan)

## Zweck
Arbeit mit YOLO für Jans Forschungsprojekt zur Fehlstellenerkennung an Holzlamellen (HNEE, Betreuung
Prof. Böhme): Datensätze bauen und prüfen, Trainingsläufe auswerten und vergleichen, später Vorhersagen auf
neuen Bildern. Getrennt von uni/ (Moodle, Post) und holzbalkenscan/ (Prüfstand für Felix' Streifenbilder;
die können später als Dateien Eingabe werden).

## Wegweiser
Diese Datei hält nur Stand, offene Punkte und Regeln. Einzelheiten je Thema stehen in docs/stand/. Lies nur die
Datei, die zur Aufgabe passt, und trag Ergebnisse dort ein (hier nur eine Zeile unter Aktuell oder Offene Punkte).

| Thema | Datei |
|---|---|
| Ziele, Wettbewerb, Ausschreibung, Ideen | docs/stand/ziele.md |
| Konstruktion Scanner (Index C, Seite/Portal, Kopf, Stückliste) | docs/stand/konstruktion.md |
| Simulation Ebene 1-3, 3D-Modell, Blender | docs/stand/simulation.md |
| Training Altholz, Härtetest, GPU-Läufe, Auswertung, Werkbank | docs/stand/training.md |
| Datensatz Kodytek, Mac-Anleitung, erstes Training kodytek1-n1280 | docs/stand/kodytek.md |
| Segmentierung (masken.py, Seg-Modell, Felix' Balken) | docs/stand/segmentierung.md |
| Fotobox-Aufnahme (aufnahme/, Mac) | docs/stand/fotobox.md |
| Neurolign-Server, Trainingsseite, Übergabe | docs/stand/neurolign.md |
| Labeln (Risslinien, Klebefugen, Rückmeldungen) | docs/stand/labeln.md |
| Gruppen-Bot Rüdiger | docs/stand/ruediger.md |

Weitere Pläne, Recherchen und Prompts liegen lose in docs/ (Dateinamen sagen das Thema).

## Aktuell
- Konstruktion: Index C (Gleitleisten statt Rollen, 02.12.) gebaut, nicht entschieden, nichts gesendet. Seit 08.12.
  Vergleich Seite gegen Portal mit neuem Kopf (iPhone 16, Lichtrahmen, Laser 45°), nicht entschieden, nicht
  committet, Jan hat den neuen Kopf noch nicht gesehen. Blender zurückgestellt. -> konstruktion.md
- Training: Aufteilung nach Holzart gesetzt (06.12.), GPU-Läufe altholz-3 V0-V3 fertig, bestes V2 6 Klassen (Masken
  mAP50-95 Prüfung 0,115), auf der Trainingsseite im Abschnitt Ergebnis live (Start altholz-3-v2-k6). -> training.md
- Server-Umzug (09.12.): Fehlstellen-Scan zieht auf eigenen gemeinsamen Contabo-Server, Rüdiger zieht mit (ohne
  Zentrale, Mails je Person mit eigenem Postfach, Claude vorerst über Jans Abo per Token), eigenes
  Repo vorerst nur auf dem Server, jede Person eigenes Claude-Abo, Vorlabeln fällt weg. Cloud VPS 6 (77.216.234.154,
  Ubuntu 24.04): Grundeinrichtung fertig (docs/umzug-grundeinrichtung.md, offen Snapshot, Schlüssel Henri/Felix;
  DNS-TTL neurolign 300; Anleitung Henri/Felix für Claude Code: docs/anleitung-henri-felix.md). Bestand: docs/umzug-bestand.md. Repo herausgelöst, drüben /srv/git/fehlstellenscan.git
  (219 Commits, docs/umzug-repo.md). Bis zum Umschalten nur hier committen. Neurolign läuft drüben (Daten
  kopiert, labeln.js-Arbeitsstand mit, noch ohne Caddy/DNS). Umschalten am 09.12. zweimal abgebrochen (INWX-API gestört),
  alt läuft wieder; nächster Versuch nach docs/umzug-neurolign.md, neues Repo braucht noch eine .gitignore. -> docs/plan-server-umzug.md
- Gemeinsame Umgebung (09.12.): Vincents Hoodscape Board (Agenten, Abos, Personen) als Vorbild oder zum Installieren
  prüfen. Jan hat Zugang (Passkey in seinem Chrome). Nur-lesen-Prompt für frischen Chat: docs/prompt-hoodscape-ansehen.md,
  Code gelesen (10.12.): docs/hoodscape-bestand.md. Board „enginirs“ läuft (10.12.) unter https://board.meldro.de: Henri/Felix eingeladen, Projekt Fehlstellen-Scan aus /srv/git (Schreibrecht, main gesperrt gegen Überschreiben); offen .venv/ in .gitignore -> docs/hoodscape-installation.md.
  Umzug: DNS neurolign zeigt seit 09.12. auf den neuen Server, alter Dienst läuft hier aber noch (abgleichen, dann anhalten)..
  Konzept, wie das Projekt im Board abgebildet wird (ein Projekt, Mindmap-Gruppen je Bereich, Plans als Ablage,
  Skills als Agenten, drei Stufen, Jan 10.12.: passt, bis Stufe 2, Neurolign über Board), Umsetzung nicht begonnen -> docs/board-konzept.md
  Helles Theme „Weiß“: Erweiterungen am Board nur als Plugin (Vincent, übersteht Updates). Anleitung für Henri
  (Plugin anlegen braucht Admin). 10.12. Plugin „Weiß“ angelegt, Aufgabe „Plugin: Weiß“ läuft (Henris Abo, Jans Okay);
  offen: Henri prüft, mergt, schaltet ein (board.meldro.de/p/plugin-wei) -> docs/anleitung-henri-board-weiss.md
  Idee Crew-Ansicht als „Altholzlager“ (Meme-Sticker je Aufgabe, Rüdiger Berlinerisch), Entwurf, nichts gebaut, wartet auf Jans Instagram-Material -> docs/board-altholzlager-konzept.md
  Board neu (10.12.): Skills raus (gelöscht, nicht committet), Profis als Crew-Mitglieder, Rüdiger als Chef und Telegram-Brücke per Plugin, alles über das Board -> docs/board-profis-vorschlag.md
- Simulation Ebene 1-3 und 3D-Modell gebaut (05.12.), Fachwerk-Variante von modell.py vom 06.12. ist durch Seite und
  Portal (08.12.) überholt. -> simulation.md

## Aufbau
- Code: fehlstellenscan/agent.py (Einstieg), datensatz.py, masken.py, balken.py, auswertung.py, konfig/ (Einstellungen im Repo)
- .venv: fehlstellenscan/.venv, agentkit per .pth eingebunden
- Dienst: fehlstellenscan-gruppe.service (Gruppen-Bot). Für agent.py noch keiner (später oneshot auf Auftrag).
- Zugangsdaten: fehlstellenscan/.env (Bot-Token, Gruppe, HNEE-Login), Vorlage .env.example
- Laufzeitdaten: fehlstellenscan/data/ (nicht im Repo) mit rohbilder/, annotationen/,
  datensaetze/<name>-<version>/, laeufe/<zeitstempel>/, modelle/. Logs: fehlstellenscan/logs/
- Auftrag von Hand anlegen, solange die Zentrale den Agenten nicht kennt:

      cd ~/agenten/fehlstellenscan
      .venv/bin/python -c "from agentkit import auftraege; print(auftraege.neuer_auftrag('fehlstellenscan', 'TEXT', quelle='hand'))"
      .venv/bin/python agent.py

## Entscheidungen
- 11.11.2026 (Jan): Eigener Agent, nicht in uni/ oder holzbalkenscan/.
- 11.11.2026 (Jan): Training von Hand auf Jans Mac (M4 Pro, PyTorch mit device="mps", 640 GB frei). Die Rohbilder
  liegen auf dem Mac. Der Server (keine GPU, 7,8 GB RAM ohne Swap, 70 GB frei) baut und prüft Datensätze nur in
  kleinem Umfang, wertet Läufe aus und macht später Vorhersagen. Nie den ganzen Datensatz auf den Server.
- 11.11.2026 (Jan): Lizenz ultralytics AGPL-3.0 vorerst angenommen, weil nur Jan es nutzt. Bei Weitergabe oder
  Zugang anderer (z. B. Portal) neu prüfen; Alternative YOLOX (Apache 2.0).
- 12.11.2026 (Jan): datensatz.py im Mittelweg: 10 Klassen (overgrown bleibt, in der Auswertung weglassen),
  Mindestgröße 2 px, Gruppen-Aufteilung 80/10/10 eingefroren, Manifest, Prüfung mit ultralytics und
  Überanpassungstest auf dem Mac.
- 12.11.2026 (Jan): Erstes Training auf kodytek-1 mit imgsz=1280 (nicht 640), Gründe siehe Befunde 12.11.2026.
- 12.11.2026 (Jan): Bild-ZIPs (157 GB) auf dem Mac auch nach dem Bau von kodytek-1 vorerst behalten (238 GB frei).
- 11.11.2026: Läufe nur auf Auftrag, ohne Claude, Rechenschritte später in systemd-run --scope mit MemoryMax wie
  holzbalkenscan. Tests importieren kein PyTorch (Test prüft das).

## Offene Punkte
1. Pakete, Entscheidung Jan (Pillow, numpy und opencv-python-headless auf dem Server sind installiert):
   a) Server, später für Vorhersagen: ultralytics. Zieht torch nach sich (CPU-Fassung rund 1 GB, braucht beim
      Rechnen spürbar RAM).
   b) Mac: erledigt 11.11.2026, siehe Abschnitt Mac.
2. Datensatz Kodytek vollständig auf dem Mac (12.11.2026). Bild-ZIPs (157 GB) bleiben auch nach dem Bau von
   kodytek-1 vorerst (Jan 12.11.2026). Bei Platzmangel erneut fragen; Löschen macht Jan selbst auf dem Mac,
   nur Images*.zip, die kleinen ZIPs (Boxen, Masken, Specification) bleiben.
3. Kodytek-Detektion: erstes Training kodytek1-n1280 fertig (15.11.2026, best.pt val mAP50 0,751, mAP50-95 0,460,
   yolo11n an seiner Grenze). Nächstes: über größere Modelle entscheiden (yolo11s, yolo11m; Mac oder gemietete GPU,
   Jans Entscheidung). Test-Teil noch unberührt. -> docs/stand/kodytek.md
4. Läufe vergleichen (results.csv und args.yaml lesen) fehlt in auswertung.py noch; gehört zu Phase 3 der Werkbank
   (docs/plan-trainingswerkzeug.md). Fehler je Objekt und Messung am Holz sind gebaut (Abschnitt Auswertung).
5. Austausch Mac und Server festlegen (z. B. rsync oder scp nur für Annotationen, Läufe und Gewichte).
6. Zentrale kennt den Agenten noch nicht (AGENTEN in shared/telegram/logik.py), Bedarf steht in der Haupt-STATUS.md
   Punkt 40. Dienst systemd/fehlstellenscan.service fehlt noch, braucht Jans Okay.
7. Gewerbliche Nutzung (Ausschreibung, Werke): Lizenz ultralytics AGPL-3.0 neu prüfen, bevor ein Prototyp
   weitergegeben wird (Enterprise-Lizenz oder z. B. YOLOX, Apache 2.0). Kodytek CC BY 4.0 gewerblich erlaubt
   mit Namensnennung. Rechte an den Ergebnissen des HNEE-Projekts für eine Bewerbung mit Prof. Böhme bzw. der
   Hochschule klären. Ausschreibungstext der TU fehlt noch (Durchsatz, Abmessungen, Merkmale, Genauigkeit).
8. Segmentierung (Jan 19.11.2026): erstes Seg-Modell fertig und ausgewertet (21.11.2026, Abschnitt „Erstes
   Seg-Modell“ in docs/stand/segmentierung.md). Nächstes: Maße aus den Umrissen (gekippte Box, Ellipse, kleinster
   Durchmesser) als getestete Funktion. Test-Teil weiter unberührt.
9. Seite gegen Portal (08.12.2026): Jan entscheidet, beide durchkonstruiert, Kopf neu, nicht committet, Jan hat
   den neuen Kopf noch nicht gesehen. Blender erst nach Jans Okay neu exportieren (data/blender/B006-* veraltet).
   Offen aus der Stückliste: Holz, Versorgung 4,5-V-Laser und 12-V-Hubmagnet, Kugellager der V-Rollen, Preis 2020.
   Aus Index C offen: Reibwert per Kippversuch messen, Angebot für die Leisten, Laser mit 70° Fächer, Bezugshöhe
   750, Handy-Modell auf echtem iPhone öffnen. -> docs/stand/konstruktion.md
10. Simulation: offen sind Stirnflächen/schräge Enden, Oberflächenfehler, Anschluss an aufnahme/form.py, Schatten
   an Rissen, Anfahren/Bremsen, Steifigkeit von Säule und Lichtrahmen; Abschnitt Steifigkeit in
   docs/simulation-ebene2.md nachziehen. -> docs/stand/simulation.md
11. Jan: Schlüssel gpu-fehlstellenscan aus ~/.ssh/authorized_keys entfernen (Zeile 4, das Board hat Kopien).
12. Vorschlag Code: Trainings-Code am Mac fest erst nach fertigem Lauf zurücksetzen, nicht schon beim Start
   (altholz-2 war nach Epoche 2 abgebrochen). -> docs/stand/training.md

## Gelernte Regeln
- 19.11.2026: Rüdiger schreibt in der Gruppe im Stil der Gruppe: Du, locker, kurz, ohne Floskeln, fachlich genau (Anlass: Jan „so wie wir im Stil“).
- 19.11.2026: Mail-Entwürfe aus der Gruppe zeigt Rüdiger dort genau wie in der Zentrale; alle in der Gruppe können per Antwort ändern, freigeben nur Jan, auch per Knopf in der Gruppe (Anlass: Jan „mail entwurf soll aber in der gruppe sein“, „so dass andere änderungen machen können. freigeben nur ich“).
- 21.11.2026: Rüdiger hält Gruppen-Texte wirklich kurz, lieber Bilder als lange Erklärung (Anlass: Jan „der letzte text war aber zu lang von ihm“).
- 21.11.2026: Beispielbilder des Modells für die Gruppe nur mit Masken, keine Bounding Boxen (Anlass: Jan „die bounding boxes wollen wir nicht mehr sehen. nur die masken“).
- 19.11.2026: Rüdiger bleibt bei der Frage: keine ungefragten Verweise auf andere Verfahren, Teilprojekte oder Personen, keine internen Ordner- oder Dateinamen (Anlass: Jan „der Verweis zu Felix müsste nicht sein“).
- 24.11.2026: Jan will die Materie beim Arbeiten verstehen (5-6 h je Woche, kaum Python): Bei jedem Schritt an Daten und Training kurz erklären, was er da tut und warum (Anlass: Jan „bei jedem schritt auch nochmal besser zu verstehen was ich da überhaupt mache“).
