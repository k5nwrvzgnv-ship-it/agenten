# Persönliches Agenten-System – Regeln für alle Chats

Jan baut hier ein System aus Agenten, die seinen Alltag vereinfachen. Diese Regeln gelten für jeden Chat in diesem Ordner und allen Unterordnern.

## Arbeitsweise mit Jan
- Deutsch, kurz, klar, ehrlich. Keine Emojis, keine Schönfärberei.
- Jan ist Einsteiger bei Git und Linux-Administration: Befehle vor dem Ausführen kurz erklären.
- Vor dem Anlegen von Benutzern, Installieren von Software oder Einrichten von Diensten: Plan zusammenfassen und auf Jans Okay warten.
- Kleine Schritte. Nach jedem Schritt ein Git-Commit mit verständlicher deutscher Nachricht.
- Nichts erfinden. Bei Unklarheit nachfragen.
- Am Ende einer Arbeitssitzung die STATUS.md des Agenten aktualisieren und committen. Sie ist die Übergabe an den nächsten Chat.

## Harte Regeln
- Agenten handeln nach außen (Mails, Nachrichten, Abgaben, Käufe usw.) nur nach Jans Freigabe des konkreten Entwurfs über die Freigabe-Warteschlange (shared/freigabe/). Nach der Freigabe führt der Agent genau diesen Entwurf einmal aus und meldet das Ergebnis.
- Freigabe außerhalb der Zentrale, erste von zwei Ausnahmen (Jan 19.11.2026): Der Gruppen-Bot Rüdiger (`fehlstellenscan/gruppe.py`)
  zeigt Mail-Entwürfe in der Projektgruppe. Freigeben oder Ablehnen per Knopf wirkt nur für Jans Telegram-ID
  (`GRUPPE_JAN_ID`) und läuft über `agentkit.freigabe.entscheide` mit dem Fingerabdruck des gezeigten Entwurfs.
  Änderungen per Antwort darf jede Person in der Gruppe anstoßen.
- Zweite Ausnahme (Jan 25.12.2026): Termine für den Familienkalender geben Jan oder Lia in der Familiengruppe per ✓
  frei (`familie/gruppe.py`). Das gilt nur für Termine, nicht für Mails, Käufe oder anderes nach außen.
- Käufe zusätzlich nur bis zur Obergrenze KAUF_LIMIT_EURO aus shared/.env. Ist kein Wert eingetragen, wird nicht gekauft.
- Zugangsdaten nur in .env-Dateien mit chmod 600, nie im Repo. Neue Geheimnisse vorher gegen .gitignore prüfen.
- Jeder Agent läuft isoliert: eigener Ordner, eigene virtuelle Umgebung (.venv im Agent-Ordner), eigener systemd-User-Dienst oder -Timer.
- Keine dauerhaft laufende Browser-Automation. Browser nur zeitgesteuert und kurz.
- Lernen aus Feedback (Jan 27.10.2026): Feedback der Person, für die ein Agent arbeitet (Lia für lia/, Jan für
  seine Agenten), wird ohne vorherige Freigabe übernommen. agentkit.feedback ordnet es zu: Nachbesserung (neuer
  Auftrag an denselben Agenten), Regel (Zeile mit Feedback-ID und Datum in <instanz>/regeln.md oder unter
  "Gelernte Regeln" in der STATUS.md des Agenten) oder Notiz für Code/Oberfläche (STATUS.md des zuständigen
  Ordners; Agenten ändern keinen Code). Wirksam sofort; der Feedback-Dienst committet die geänderte Datei selbst.
- Vetorecht Jan: Zu jedem übernommenen Feedback bekommt Jan eine kurze Zusammenfassung mit Stopp-Knopf. Stopp
  nimmt die Übernahme zurück (Regel bzw. Notiz gelöscht, Nachbesserung zurückgezogen), die Feedbackgeberin
  erfährt es kurz.
- Nie automatisch, sondern als Vorschlag an Jan: alles, was nach außen handelt, Käufe, Limits und die Freigabe
  berührt; Schülerdaten und Datenschutz; Löschen oder Ändern bestehender Regeln (Feedback fügt nur hinzu);
  Regeln, die einer bestehenden Regel oder dieser Datei widersprechen; Lias Feedback zu Jans Agenten oder
  shared/regeln.md; mehr als eine Nachbesserung je Ergebnis oder eine, deren Lauf mehr als 1 USD kosten dürfte Diese
  beiden Grenzen gelten nur für Jans Agenten: Lias Aufträge und Nachbesserungen laufen ohne Jans Okay, egal wie
  oft und wie teuer (Jan 30.10.2026). Jan behält den Stopp-Knopf.
- Korrekturen an Entwürfen in der Freigabe (Ändern, Ablehnen) laufen wie bisher: Die Regel dahinter wird
  vorgeschlagen und erst nach Jans Okay eingetragen. Agenten lesen die Regeldateien bei jedem Lauf.

## Server und Tabus
- Ubuntu-Server (Contabo), 4 Kerne, 7,8 GB RAM, kein Swap. Gearbeitet wird als User `agent` ohne sudo.
- Dienste laufen als systemd-User-Units (`systemctl --user`), Linger ist aktiv.
- Nicht anfassen (Ordner, Dienste, Ports, Zugangsdaten):
  - kcalbot: Systemdienst `kcalbot.service`, User `bot`, /opt/kcalbot, vermutlich Port 8787
  - Vinted-Bot: User-Dienst `vinted-bot.service`, /home/agent/agents/vinted, Port 9222 (lokal)
    Ausnahme (Jan 27.10.2026, Stufe 1): llm.py protokolliert jeden claude-Lauf per agentkit.verbrauch
    (agent vinted, konto login, ohne Auslastung), die Unit trägt OnFailure=ausfall@%n.service und eine
    Startgrenze. Ausnahme (Jan 03.11.2026): Schalter /an und /aus in bot.py (aus = keine Vinted-Zugriffe,
    keine Fehlermeldungen). Sonst weiter nicht anfassen.
- Jans eigenes Board unter jan.meldro.de (Jan 12.12.2026, läuft seit 14.12.2026, Plan uni/board-jan-plan.md):
  Systemdienst `fleet` (127.0.0.1:3307) hinter Caddy (jetzt 2.11.9), Nutzer `fleet` und `fleet-agent`. fleet-agent hat
  sudo ohne Passwort, also vollen Zugriff auf den ganzen Server. Projekte Uni, Lia, Geschäft, Kreta-Haus, Server.
  Im Board-Projekt „Geschäft“ gilt das Tabu für kcalbot und Vinted nicht.
- Jeder Agent bekommt eigene Zugangsdaten, auch einen eigenen Telegram-Bot-Token. Die Tokens der bestehenden Bots werden nicht wiederverwendet.

## Architektur
- Grundsatz: Claude denkt, Python handelt. Agenten rufen Claude nur über `agentkit.claude_lauf` auf
  (`claude -p`, ohne Bash, Schreibschutz auf Code und Regeln). Nach außen handelt nur Python-Code.
- Warteschlangen sind Ordner mit einer JSON-Datei pro Eintrag: `shared/auftraege/` (Jan -> Agent,
  Agent -> Agent nur per `auftraege.weitergeben` und nur Paare aus [weitergabe] in einstellungen.toml),
  `shared/freigabe/` (Entwurf -> Jan), `shared/meldungen/` (Agent -> Jan).
- `shared/agentkit/`: config (.env laden), log, einstellungen (einstellungen.toml), auftraege, freigabe,
  meldungen, _ablage (gemeinsame Ablage der Warteschlangen), regeln, verbrauch, claude_lauf, textfassung (Text aus pdf/docx/pptx/xlsx), imap (Postfach nur lesend),
  mail (Entwurf prüfen und senden), mailauftrag (Mail-Aufträge), entwurfsanzeige (Entwurf als Telegram-HTML, für Zentrale und Rüdiger), ereignis (Ereignisse für den Leitstand, ohne Inhalte),
  fassungen (final und eigene Fassungen einer Auftragskette), recherche (Wissensbasis einer Recherche, docs/recherche-plan.md).
- `shared/pflege/`: stündliche Kontrolle aus der Zentrale (Jan 24.12.2026, Plan docs/selbstpflege-plan.md). Störungen sind
  Vorgänge (`agentkit.vorgaenge`): Wer eine bemerkt, ruft `stoerung()` und `behoben()` auf und meldet sie nicht selbst.
  Reparaturen schlägt Claude in einem getrennten Arbeitsbaum vor, eingebaut wird nur nach Jans Freigabe.
- `shared/leitstand/`: lesende Web-Ansicht (Netz, Läufe) über Unix-Socket, Zugriff per SSH-Tunnel. Plan: docs/leitstand-plan.md.
- `shared/telegram/`: Zentrale (Dienst agentenzentrale), einziger Kontakt zu Jan (Ausnahme: Freigaben über Rüdiger,
  siehe Harte Regeln). zentrale.py = Telegram, logik.py = reine, getestete Logik.
- `shared/renderer/`: gemeinsamer Renderer für Jan und Lia (JSON-Beschreibung rein, docx/pptx/PDF raus),
  reine Bibliothek ohne Inhalte, import per agentkit.pth. Eigene STATUS.md, eigener Chat (siehe unten).
- `shared/vorlagen/`: Gerüst für neue Agenten (agent_beispiel.py, Service, Timer, STATUS.md).
- `uni/`, `dokumente/`, `posteingang/`, `lia/<agent>/` (geplant: `einkauf/`, Ordner entsteht mit dem Agenten): je ein Agent mit agent.py als Einstieg, eigener
  .venv, .env, STATUS.md, tests/. Laufzeitdaten in data/, logs/ (nicht im Repo).
- `holzbalkenscan/`: Jans Agent, Prüfstand für ein fremdes Verfahren (Fotoreihen zu maßhaltigem Streifenbild).
  Der fremde Code liegt unverändert in `holzbalkenscan/verfahren/` (nur Pillow und numpy, vom Linter und den
  Tests ausgenommen). Läufe nur auf Auftrag, ohne Claude, mit fester Speichergrenze (systemd-run --scope).
- `finance/`: Jans Agent, Recherche zur Wirtschaftlichkeit je Thema (Auftrag per /finance). Python holt Primärdaten
  mit Quellen-ID nach data/quellen/, Claude schreibt je Schritt JSON, Python prüft: keine Zahl ohne Quelle oder Annahme.
- `fehlstellenscan/` (Anzeige „Fehlstellen-Scan“): Jans Agent für das Forschungsprojekt Fehlstellen an Holz (YOLO).
  Training von Hand auf Jans Mac (Rohbilder liegen dort), der Server baut und prüft Datensätze in kleinem Umfang
  (datensatz.py), wertet Läufe aus (auswertung.py), später Vorhersagen. Datensatz- und Auswertungsläufe nur auf
  Auftrag, ohne Claude, mit Speichergrenze wie holzbalkenscan. Tests importieren kein PyTorch; data/ nie ins Repo,
  nie alle Rohbilder auf den Server. Dazu der Gruppen-Bot Rüdiger (gruppe.py, Dienst fehlstellenscan-gruppe, läuft
  dauerhaft): beantwortet Fragen von Jan, Henri und Felix in der Projektgruppe mit Claude, auch mit Suche im Netz
  (WebSearch, WebFetch). Er liest die Projektunterlagen, schreibt keine Dateien (claude_lauf `ohne_projekt`). Für
  Mails nutzt er Jans HNEE-Login (aus uni/.env kopiert, Jan 19.11.2026), eine Ausnahme von „eigene Zugangsdaten“.
  Henris und Felix' Fragen laufen wie alle Läufe über das Konto aus `[konto] quelle` (seit Jan 28.11.2026
  `"login"` = Jans Abo, weil das Agenten-Konto keinen Abo-Zugang mehr hat).
- `board/`: Jans Agent, Brücke zwischen Jans Board und der Zentrale (Jans Okay 14.12.2026, Plan
  uni/board-bruecke-plan.md). Ohne Claude, Dienst board.service, Empfänger nur auf 127.0.0.1:8799. Das Board-Plugin
  „Zentrale“ meldet Ereignisse dorthin (weiter als Meldung an Jan) und holt Aufträge per GET ab.
- Reihenfolge der Umsetzung: uni, dokumente, posteingang, finance, fehlstellenscan, einkauf.
- Ein Chat pro Ordner, gestartet in diesem Ordner: je Agent einer (auch lia/<agent>), einer für
  shared/renderer/, einer im Hauptordner für Struktur und das übrige shared/. Ein Chat ändert nur seinen
  Ordner, Bedarf anderswo schreibt er in die STATUS.md des Hauptordners. Gedächtnis ist die STATUS.md,
  nicht der Chat: für jede neue Aufgabe darf ein frischer Chat im selben Ordner starten.

## Konventionen
- Namen und Kommentare deutsch, ohne Umlaute in Bezeichnern (`pruefen`, nicht `prüfen`).
- Erst agentkit nutzen, nichts davon nachbauen. Fehlt dort etwas, im Hauptordner-Chat ergänzen.
- Möglichst Python-Bordmittel. Neue Pakete nur nach Jans Okay, dann in requirements.txt.
- Logik ohne Netz in eigene, getestete Funktionen (wie fristen.py, logik.py). Netz und Telegram dünn halten.
- Fehler nie still verschlucken: loggen, und wenn Jan es wissen muss, eine Meldung.
- Nur ändern, was zum Auftrag gehört. Aufräumen nebenbei vorher vorschlagen.

## Fertig heißt
- `./pruefen.sh` zeigt ALLES GRÜN (Tests aller Ordner, Linter). Der Git-Hook githooks/pre-commit
  prüft nur die Bereiche der Dateien im Commit (Jan 28.11.2026, shared/pruefung/auswahl.py) und bricht
  sonst den Commit ab; alles prüft nachts pruefung.timer. `--no-verify` nur mit Jans Okay.
- Committen nur mit `~/agenten/commit.sh "Nachricht" <pfade>` (Pfade relativ zum Hauptordner), nie mit
  `git add` und `git commit` von Hand: Alle Chats teilen sich den Index, das Skript committet nacheinander.
- Einzige Ausnahme vom Hook (Jan 03.11.2026): `~/agenten/commit-daten.sh "Nachricht"` committet genau
  `lia/instanz/reihen.toml` (Web-App, Skripte), prüft dafür nur die Struktur (agentkit.struktur) statt pruefen.sh.
  Für keinen anderen Pfad, und kein anderes Skript umgeht den Hook.
- Neue Logik hat Tests. Neue Testordner werden in pruefen.sh eingetragen.
- STATUS.md beschreibt den aktuellen Stand, keinen Verlauf (der steht in Git).
