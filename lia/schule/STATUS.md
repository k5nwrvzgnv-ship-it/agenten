# Status: Lias Schulordner für Claude Code (lia/schule)

## Zweck
Lia arbeitet direkt in Claude Code (Desktop-App, per SSH auf diesem Server) statt in Web-App und Zentrale (Jan 24.12. und
27.12.2026: „ohne die Instanz, die nutzt sie ja eh nicht“). Hier liegt alles, um ihren Ordner zu bauen und zu erneuern:
Anleitung für ihr Claude, Skills, Werkzeug, Einrichtung, Anleitung für ihren Mac. Kein Agent, kein Dienst: Lia redet selbst mit
Claude. Ihre Dateien liegen nicht hier, sondern in `/home/agent/Lia`.

Entschieden (Jan 27.12.2026): kein eigener Linux-User mehr, Lia arbeitet als `agent` in ihrem Ordner, „keine unnötigen Bremsen“.
Damit entfallen root, Speichergrenze und eigene Sicherung. Bewusst in Kauf genommen: Lias Mac hat denselben Zugang wie Jans.
Kein drittes Abo, sie nutzt eins von Jans beiden, am besten nicht das der Agenten (deren Login ist das Pro-Abo auf dem Server).

Warum `/home/agent/Lia` und nicht unter ~/agenten/lia: Dort lädt Claude Jans CLAUDE.md (auf Okay warten, Git-Commits), Jans
Gedächtnis und die Git-Ansicht des ganzen Repos, und die App kann Sitzungen in Arbeitskopien legen, in denen Lias Dateien fehlen.

## Stand (27.12.2026)
`/home/agent/Lia` ist gebaut (19 Reihen, 60 Gespräche, 371 Dateien). Es fehlt der Schlüssel von Lias Mac, dann ANLEITUNG-MAC.md.
- `einrichten.sh [ziel]`: baut den Ordner oder erneuert, wenn es ihn gibt, nur CLAUDE.md, Skills, Einstellungen und werkzeug/. Lias
  Dateien, Regeln.md, Stand.md und Reihen.md bleiben. Ohne root. Nach jeder Änderung an vorlage/ oder werkzeug/ ausführen.
- `schluessel.sh "<Zeile>"`: trägt den öffentlichen Schlüssel von Lias Mac (endet auf lia-mac) in ~/.ssh/authorized_keys ein.
- `ANLEITUNG-MAC.md`: Schritt für Schritt für Jan an Lias Mac, mit Fehlertabelle.
- `aufbauen.py <ziel> [--werkzeug]`: der eigentliche Aufbau. Fach / Klasse / Reihe mit `Stand.md`, `Gespräche/`, `Lias Fassungen/`,
  `Von den Agenten/`; ohne Klasse unter `Referendariat/`. Gleicher Inhalt nur einmal.
- Was die Agenten können, kann ihr Claude hier selbst: Skills `material` (Inhalt aus lia/unterricht/skills/einzelmaterial),
  `word-aendern`, `theater` (aus den Vorgaben von lia/theater) und `recherche` (dazu faelle.md aus
  lia/recherche/regelwerk_reihe.md). Länger dauerndes läuft im Hintergrund: Agenten `bauer` und `rechercheur`.
- Regeln: Alles, was für Lia aufgeschrieben ist, gilt in ihrem Ordner (Jan 27.12.2026: „die Regeln sind doch für sie gewesen“).
  Regeln.md enthält alle 32 gelernten Regeln (instanz/regeln.md, unterricht, theater), dazu Leitfaden.md. In vorlage/CLAUDE.md
  stehen die Gesprächsregeln aus lia/chat/kontext.py und die Lia-Teile aus der CLAUDE.md des Hauptordners (kein Okay von Jan
  nötig, Qualität vor Kosten). Nicht übernommen ist nur, was Jans Entwicklungs-Chats betrifft (Git, STATUS.md, Dienste, Freigabe).
- `vorlage/einstellungen.json` (wird .claude/settings.json): Dateien ändern, Werkzeug und Websuche ohne Nachfrage, keine
  „ask“-Regeln, weil sie den `bauer` im Hintergrund anhalten. Gesperrt sind nur werkzeug/, .claude/ und CLAUDE.md. Den Modus
  „Auto“ wählt Lia in der App, aus dem Ordner heraus wirkt er nicht. Claudes eigenes Gedächtnis ist aus: Es gilt Regeln.md und Stand.md.
- `werkzeug/schule` (schule.py): bauen, word-zeigen, word-aendern, tauschen, verwerfen, lesen, suchen. Renderer, worddatei.py und
  textfassung.py kommen unverändert aus shared und lia/schnell. Überschreibt nie, jede Änderung ist „(Fassung n)“.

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
- Daraus behoben: `verwerfen` für misslungene Zwischenstände, keine alten Seitenbilder.
- Zwei Läufe im Modus Auto am 27.12. in einer Kopie des Ordners, ohne eine einzige Rückfrage nach Erlaubnis:
  - „in der blumenszene soll poppy am ende noch einen satz haben …“: neueste Fassung von Lia gefunden, ein Satz eingefügt, Original
    unverändert, Folge für Poppys Auftritt genannt. 36 s, 0,61 USD.
  - „such mir einen echten fall … am besten mit video. nicht kudamm raser“: Zwischenantwort nach 21 s, nach rund 2 min ein Fall
    (Facebook-Aufruf England 2011) mit Falltext, Haken und zwei Quellen, sagt offen, dass kein Video dabei ist. 0,80 USD.
  - Danach kamen noch die übrigen Regeln für Lia in vorlage/CLAUDE.md dazu, damit gab es keinen eigenen Lauf mehr.
- Nicht geprüft: die Desktop-App auf Lias Mac, Folien und Excel in diesem Ordner.

## Offen
1. Schlüssel von Lias Mac eintragen, ANLEITUNG-MAC.md mit ihr durchgehen, Probe an einer echten Aufgabe, Jan schaut zu.
2. Sicherung: `/home/agent/Lia` liegt außerhalb von ~/agenten und ist in shared/sicherung/daten.py noch nicht dabei (Haupt-STATUS
   Punkt 52 d). Bis dahin gibt es von Lias neuer Arbeit keine Sicherung.
3. Web-App, lia/chat und Lias Zentrale laufen weiter, bis die Probe gelungen ist. Danach Jan vorschlagen, was wegkann. Der Plan
   lia/auswertung/plan-webapp-gleichstand.md ruht. lia-vabali.timer hat seit 06.12. nichts mehr zu tun und kann aus.
4. Regeln, die Lias Claude in Regeln.md einträgt, meldet niemand an Jan (anders als beim Feedback-Dienst mit Stopp-Knopf).

## Entwickeln
- Tests: `../schnell/.venv/bin/python -m unittest discover -s tests -t .` (nutzt die Pakete von lia/schnell).
- Probe-Ordner immer außerhalb von ~/agenten bauen (`einrichten.sh <ziel>`), nie in /home/agent/Lia proben.
