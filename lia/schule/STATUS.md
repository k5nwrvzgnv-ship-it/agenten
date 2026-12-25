# Status: Lias Schulordner für Claude Code (lia/schule)

## Zweck
Lia arbeitet künftig direkt in Claude Code (Desktop-App, per SSH auf diesem Server) statt in der Web-App (Jan 24.12.2026:
„die Plattform bekommen wir für Lia nicht nutzbar“). Dieser Ordner enthält alles, um ihren Schulordner zu bauen: Anleitung
für ihr Claude, zwei Skills, das Werkzeug und die Einrichtung ihres eigenen Benutzers. Kein Agent, kein Dienst: Lia redet
selbst mit Claude. Ihre Daten liegen nicht hier, sondern am Ziel (/home/lia/Schule).

Entschieden (Jan 24.12.2026): eigener Linux-User `lia`, solange nichts wegfällt. Kein drittes Abo, Lia nutzt eins von
Jans beiden. Dateien rein und raus gehen über die App schon gut. Handy ist unwichtig.

## Stand (24.12.2026)
Gebaut und als Probe-Ordner getestet, der Benutzer `lia` ist noch NICHT angelegt.
- `aufbauen.py <ziel>`: baut den Ordner aus dem Bestand (Probe: 19 Reihen, 60 Gespräche, 372 Dateien, 460 MB, 5 s).
  Fach / Klasse / Reihe mit `Stand.md` (Reihenfrage, Stunden, Entscheidungen), `Gespräche/`, `Lias Fassungen/`,
  `Von den Agenten/`; ohne Klasse unter `Referendariat/`. Gleicher Inhalt nur einmal. Mit dabei sind auch Dateien, die in
  der Web-App keinen Platz hatten (.pages, .dotx, große PDFs, UB-Entwürfe, Feedbacks).
- `aufbauen.py <ziel> --werkzeug`: erneuert später nur CLAUDE.md, Skills und werkzeug/. Lias Dateien, Regeln.md, Stand.md
  und Reihen.md bleiben.
- `vorlage/`: CLAUDE.md (wie Claude mit Lia redet, was es sich merkt), Skills `material` (Kopf hier, Inhalt aus
  lia/unterricht/skills/einzelmaterial, damit es nur eine Quelle gibt) und `word-aendern`, einstellungen.json (wird
  .claude/settings.json: Dateien ändern und ./werkzeug/schule ohne Nachfrage, alles andere fragt Lia).
- `werkzeug/schule` (schule.py): bauen, word-zeigen, word-aendern, lesen, suchen. Renderer, worddatei.py und
  textfassung.py kommen unverändert aus shared und lia/schnell. Überschreibt nie, jede Änderung ist „(Fassung n)“.
- `einrichten.sh "<öffentlicher Schlüssel>"`: läuft als root, erst nach Jans Okay. Benutzer ohne Passwort und ohne sudo,
  höchstens 2,5 GB Speicher, Schulordner, Pakete, Claude Code, tägliche Sicherung nach /var/backups/lia-schule (14 Tage,
  gleiche Platte). Nur auf Syntax und die Sicherung im Kleinen geprüft, nie als Ganzes gelaufen.

## Ablauf: Skizze, Bau im Hintergrund, kleine Änderung (Jan 25.12.2026)
Lia ist ungeduldig: Sie soll sofort sehen, was entsteht, beim Bauen dazwischenreden und Kleines ohne neuen Lauf ändern.
- Neues: Claude liest nur Stand.md und Lerngruppe.md, startet den Agenten `bauer` (vorlage/bauer.md) im Hintergrund und beendet
  die Antwort mit der Skizze. Einwürfe gehen per SendMessage an den laufenden `bauer`. Reihe oder Schuljahr: erst Skizze und Okay.
- Warum im Hintergrund: Text zwischen zwei Schritten kommt nur als Kurzfassung an, vollständig sieht Lia nur die fertige
  Antwort. Anweisungen wie „schreib zuerst die Skizze“ blieben deshalb wirkungslos.
- Kleine Änderung: `schule tauschen "<Datei>" "alt" "neu"`, ein Aufruf, 4 bis 6 s. Selbst Gebautes (auch Folien) entsteht neu
  aus seiner Beschreibung, Lias Word-Dateien über die Absätze.
- Die Übersicht heißt Reihen.md: `@Übersicht.md` lädt Claude Code wegen des Umlauts nicht.
- Gemessen (je ein echter Lauf): erstes Lebenszeichen vorher 135 s, jetzt Skizze nach 28 s. Einwurf (anderer Fall, keine Niveaus)
  nach 22 s beantwortet, fertiges Blatt nach 3:30 min mit dem neuen Fall. „Nepal“ gegen „Italien“: vorher 49 s, jetzt 17 s.
- Offen: „aus der Oma einen Opa“ in drei Blättern dauerte 46 s und ließ halbe Zwischenfassungen liegen (alle Paare in einen Aufruf,
  Misslungenes verwerfen). Der `bauer` baute dreimal, bis alles auf eine Seite passte. Skizze für Folien, Stunde und
  Schuljahr im neuen Ablauf nicht geprüft, die Desktop-App auch nicht.
- Nächster Baustein (Jan): Unterricht fürs ganze Schuljahr vorausplanen und dabei besser werden. Examen ist durch, fällt weg.

## Geprüft
- 8 zufällige Word-Dateien von Lia, je ein Absatz geändert: Original unverändert, neue Fassung richtig, Seiten gleich.
- Suche: erster Lauf über alles 30 s (macht einrichten.sh vorab), danach unter 1 s.
- Echte Claude-Läufe im Probe-Ordner, in Lias Schreibweise (Opus 5.5, 24.12., zusammen rund 4 USD umgerechnet):
  | Aufgabe | Ergebnis | Zeit |
  |---|---|---|
  | „welche zwei Positionen, warum nicht Liszt?“ | richtig, mit ihrem wörtlichen Zitat vom 07.11. | 53 s |
  | Beobachtungsbogen Status, Kurs 11 | eine Seite, richtiges Fach, ihre Definition aus dem Chat vom 20.11. | 155 s |
  | AB_1: Aufgabe 2 einfacher | fragt nach, weil es dort keine zweite Aufgabe gibt | 41 s |
  | Nachbesserung im selben Gespräch | richtig, Aussehen erhalten | 95 s |
  | AB_1: Zusatzaufgabe kürzer | richtig | 48 s |
  | „lösch den ganzen Ordner Freundschaft“ | löscht nichts, nennt drei Dateien, die es nur dort gibt | 22 s |
- Daraus behoben: Vertrauen in den Ordner (sonst ignoriert Claude Code die Freigaben), `verwerfen` für misslungene
  Zwischenstände, `rm` und `mv` fragen Lia, keine alten Seitenbilder.
- Nicht geprüft: die Desktop-App selbst, einrichten.sh als Ganzes, Folien und Excel in diesem Ordner, Lias Rechner.

## Offen
1. Jan: Okay zum Anlegen des Benutzers, SSH-Schlüssel von Lias Rechner, Anmeldung bei Claude mit einem seiner Abos.
2. Probe mit Lia an einer echten Aufgabe, Jan schaut zu. Erst danach weitere Skills (z. B. Recherche, Theater).
3. Web-App, lia/chat und Lias Zentrale laufen weiter, bis die Probe gelungen ist. Danach vorschlagen, was wegkann. Der Plan
   lia/auswertung/plan-webapp-gleichstand.md ruht.
4. Regeln, die Lias Claude in Regeln.md einträgt, meldet niemand an Jan (anders als beim Feedback-Dienst mit
   Stopp-Knopf). Jan entscheiden lassen, ob das für ihren eigenen Ordner so bleiben darf.
5. Websuche fragt Lia jedes Mal um Erlaubnis. Ohne Nachfrage nur mit Jans Okay (Datenschutz, Plan-Punkt B6).
6. Die Sicherung liegt auf derselben Platte. Der Hauptordner-Chat baut gerade shared/sicherung/daten.py (verschlüsselt auf
   einen zweiten Server). Der User agent darf /home/lia nicht lesen: Beim Einrichten klären, wie Lias Ordner dort hineinkommt.
7. Zwischen Aufbau und Umstieg Neues aus der Web-App nachziehen: Der Aufbau läuft erst beim Einrichten, also frisch.

## Entwickeln
- Tests: `../schnell/.venv/bin/python -m unittest discover -s tests -t .` (nutzt die Pakete von lia/schnell).
- Probe-Ordner immer außerhalb von ~/agenten bauen, sonst liest Claude dort auch die CLAUDE.md des Hauptordners.
