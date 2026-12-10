# Vorschlag: Board neu ordnen, Konstruktions-Ort, Profis als Crew, Rüdiger als Schnittstelle (Stand 10.12.2026)

Grundlage: Board-Code (Stand 09.12., gleich wie installiert, nur gelesen), docs/board-konzept.md, Bestand im Repo.
Leitlinie Jan (10.12.): Alles läuft über das Board. Was fehlt, bauen wir als Plugin.

## Entschieden (Jan 10.12.)
- Keine Personen auf der Mindmap. Wer was macht, ist nur eine Vorliebe, kein Etikett.
- Die fünf Skills (recherche, konstruktion, training-pruefen, expose, stand) sind raus. Im Arbeitsordner gelöscht,
  noch nicht committet und noch auf main im Board-Repo.
- Rüdiger gehört ins Board und soll im Telegram-Chat die Schnittstelle zum Board sein.
- Profis werden besser durch Recherche und Erfahrung (Laborbuch), nicht von selbst.
- Ein Profi soll ein Crew-Mitglied mit eigenem Charakter sein (Jan denkt sich z. B. den Machine-Learning-Profi aus).
- Henris Stücklisten liegen noch nicht auf dem Server, nur bei ihm in seinem Claude. Henri legt sie am 11.12.
  selbst als Board-Aufgabe an.
- Rüdiger soll im Board eine Art Chef sein (Crew-Chef, der Aufgaben verteilt und den Überblick hat) und die
  Brücke zum Telegram-Chat. Aussehen bisher: Meme-Figur „Enginir“ (Stonks-Mann mit Bauhelm, Anzug, Bauplan).
- Ab jetzt wird alles über das Board gemacht (Aufgaben, Plugins), so dass Jan es dort verfolgen kann, nicht mehr
  in Chats auf dem alten Server.

## 1. Was das Board von sich aus kann (geprüft)
- Keine festen Agenten-Rollen. Jeder Lauf ist eine Aufgabe: ein Claude in einer Kopie des Repos.
- Crew = Ansicht der laufenden Aufgaben (Plugin crew-rooms mit Pixel-Figuren, ohne Fachrolle).
- Hermes = Telegram-Agent des Boards, nur in privaten Chats: fragt das Board ab, legt Aufgaben an, startet sie,
  beantwortet Fragen, merged. Coordinator = Telegram-Karten „was wartet auf dich“.
- Eigene Plugins: über Einstellungen › Plugins › „New plugin“ schreibt ein Agent das Plugin als normale Aufgabe,
  wir prüfen und mergen. Ein Plugin kann: eigene Ansicht im Board, Abzeichen an Aufgaben, Ereignisse abfangen
  (Aufgabe angelegt, gestartet, fertig, gemerged, Agent hat geantwortet), Aufgaben anlegen, eigene Adressen
  anbieten, Regeln an die Agenten geben, mit freigegebenen Adressen im Netz reden.

## 2. Mindmap nach Bereichen
| Gruppe | Inhalt |
|---|---|
| Datensatz und Training | Datensätze, Training Mac/GPU, Auswertung, Werkbank |
| Konstruktion | Scanner-Varianten, Stücklisten, Kosten, Simulation |
| Aufnahme und Labeln | Fotobox, Aufnahmen, Labeln, Labelrichtlinie, Neurolign |
| Rüdiger | Gruppen-Chat, Schnittstelle zum Board, Mails mit Jans Freigabe |
| Gemeinsam | Ziele und Ausschreibung, Recherchen, Exposé, Zeitplan (März 2027), Böhme |
Server und Betrieb bleiben draußen. Die bisherigen Karten werden umgehängt, keine geht verloren.

## 3. Ein Ort für die Konstruktion
- Ort: `docs/konstruktion/` (gibt es schon). Neu darin: `STAND.md` (welche Variante gilt, was offen ist),
  `stuecklisten/<variante>.csv` (Position, Artikel, Menge, Einzelpreis, Shop, Link, Preis-Datum, Ersatz ohne Kauf),
  ein kleiner Rechner mit Tests (Summen, Szenarien, Vergleich nebeneinander), Plan-Seite „Konstruktion: Stand“.
- Arbeitsweise: Jeder legt eine Board-Aufgabe an (oder sagt es Rüdiger im Chat). Änderung = Agent ändert die
  CSV, rechnet, zeigt das Ergebnis als Plan, jemand merged. Szenario („was, wenn …“) = nur Rechnung als Plan.
- Henri: legt eine Board-Aufgabe „Konstruktion: meine Stücklisten einpflegen“ an und hängt seine Dateien an
  (Aufgaben nehmen Anhänge). Offen: ersetzen seine Listen die vom 04.12. oder kommen sie dazu?

## 4. Profis als Crew-Mitglieder
Ein Crew-Mitglied besteht aus drei Teilen:
1. **Kopf (im Repo):** ein Ordner je Profi unter `.claude/skills/<name>/` mit Charakter (Name, Art zu reden),
   Fachwissen aus dem Projekt und Arbeitsweise. Dazu ein Laborbuch, das er nach jeder Aufgabe fortschreibt, und
   eigene Recherchen. Daraus lernt der nächste Lauf.
2. **Gesicht (Plugin „Crew“):** zeigt im Board, welches Crew-Mitglied an welcher Aufgabe arbeitet (Abzeichen
   und Figur), und gibt den Agenten die Regel „Aufgabe nennt Name → dessen Ordner laden“. Das ist das Altholzlager
   aus docs/board-altholzlager-konzept.md in klein.
3. **Stimme (über Rüdiger):** Ergebnisse meldet Rüdiger im Chat im Namen des Profis.

Erster Profi: Machine Learning. Kopf aus docs/stand/training.md, docs/plan-trainingsagent.md (Messlatte,
Hypothese vorher, Stoppregeln, Laborbuch), docs/recherche-training-optimierung.md (Rangliste der Experimente),
docs/training-pruefliste.md, GPU-Prompts. Kann: nächstes Experiment vorschlagen, Pläne prüfen, Läufe auswerten,
Befehle für Mac und GPU schreiben. Kann nicht: Bilder, Labels, Gewichte sehen (die kommen nicht ins Board),
selbst trainieren. Ergebnisse eines Laufs kommen als Zahlen ins Repo (z. B. results.csv). Charakter: denkt Jan sich aus.
Später: ein Konstruktions-Profi mit dem Rechner aus Abschnitt 3.

## 5. Rüdiger als Schnittstelle (Plugin „Rüdiger-Brücke“)
- Rüdiger bleibt ein eigener Dienst (gruppe.py), weil er Mails nur mit Jans Freigabe schickt. Board-Agenten
  laufen ohne Freigabe, darum dürfen Mails nicht ins Board wandern.
- Gruppe → Board: „Rüdiger, Aufgabe: …“ legt eine Aufgabe an und startet sie. Dazu Fragen wie „was läuft
  gerade?“, „was wartet auf uns?“ und Antworten auf Fragen der Agenten. Weg: eine Adresse des Plugins mit eigenem
  Schlüssel, nur für diese Aufrufe (wie bei Hermes).
- Board → Gruppe: Ist eine Aufgabe fertig oder fragt ein Agent etwas, schickt das Plugin es an Rüdiger. Er sagt
  es in der Gruppe, auf Wunsch in der Stimme des Profis.
- Voraussetzung: Rüdiger zieht auf den neuen Server (Teil des Umzugs, docs/plan-server-umzug.md), dann reden
  beide nur lokal miteinander.
- Warum nicht Hermes: Hermes kann nur private Chats, ist ein zweiter Bot neben Rüdiger und kennt das Projekt nicht.

## 6. Repo: wo die Wahrheit liegt (offen, Jan entscheidet)
- Heute: /srv/git main (220 Commits, letzter a156b54) ist genau der Stand von Commit 4f56f9c hier, gebaut per
  `git subtree split` und Bündel über den Mac (docs/umzug-repo.md). Drüben hat noch niemand committet.
- Der Abgleich geht nur glatt, solange nur hier committet wird. Sobald Board-Agenten drüben mergen, entsteht ein
  zweiter Verlauf, und hier committete Änderungen kommen nur noch von Hand oder per Merge hinüber.
- „Alles übers Board“ heißt darum: Umschalten. Einmal letzter Abgleich (dieser Ordner committet, split, nach
  /srv/git main als fast-forward), danach wird an fehlstellenscan nur noch drüben gearbeitet (Board, eigene Klone).
  Uncommittetes anderer Chats hier (simulation/, labeln.js, gruppe.py, Tests, lose docs/) vorher committen oder
  später einzeln hinübertragen. Rüdiger und Neurolign laufen bis zu ihrem Umzug weiter von hier.
- Der Push nach /srv/git geht auch von hier (User neurolign ist in der Gruppe projekt), nur mit Jans Okay.

## 7. Aufgaben fürs Board (Texte zum Einfügen)
Anlegen: Jan selbst im Board (er sieht dann, wie es geht), Kategorie Other, Modell Opus.

**A. Neues Plugin „Crew“** (Einstellungen › Plugins › New plugin, Name „Crew“):
> Rüdiger ist der Chef unserer Crew im Board. Das Plugin zeigt eine eigene Ansicht „Crew“: oben Rüdiger als
> Chef mit Überblick (was läuft, was wartet auf uns, was wurde heute fertig), darunter die Crew-Mitglieder
> (Profis) mit Bild, Name, einem Satz Charakter und der Aufgabe, an der sie gerade arbeiten. Crew-Mitglieder
> stehen in den Plugin-Einstellungen je Projekt (Name, Bild-Datei, Skill-Ordner unter .claude/skills/,
> Kurzbeschreibung). Eine Aufgabe gehört einem Crew-Mitglied, wenn ihr Name mit „<Name>:“ beginnt; sie bekommt
> dann ein Abzeichen mit Bild und Name. Über api.rules bekommen die Agenten die Regel: Beginnt die Aufgabe mit
> dem Namen eines Crew-Mitglieds, lade dessen Skill und sprich in seinem Charakter. Bilder lädt eine Person in
> den Einstellungen hoch (nur in den Daten des Plugins, nicht im Repo). Kein Netz, nichts nach außen.
> Rechte: tasks:read, data:own. Mit check.mjs und Vorschau.

**B. Neues Plugin „Rüdiger-Brücke“** (erst wenn Rüdiger auf dem neuen Server läuft):
> Brücke zwischen dem Board und unserem Telegram-Bot Rüdiger, der auf demselben Server als eigener Dienst läuft.
> Board -> Rüdiger: bei task.handback, task.merged und wenn ein Agent eine Frage stellt (turn.ended mit Frage)
> eine kurze Meldung (Aufgabe, Crew-Mitglied, Link, Zusammenfassung) per POST an eine Adresse aus den
> Einstellungen (nur localhost). Rüdiger -> Board: Routen mit eigenem Schlüssel aus den Einstellungen, nur für:
> Aufgabe anlegen und starten, Status, was wartet, Antwort auf eine Agenten-Frage. Sonst nichts (kein Mergen,
> keine Shell). Rechte: tasks:write, agents, data:own, net:127.0.0.1. Mit check.mjs.
> Rüdigers Gegenstück (gruppe.py) ist eine eigene Aufgabe im Projekt Fehlstellen-Scan, Mails bleiben dort
> mit Jans Freigabe.

**C. Projekt Fehlstellen-Scan, Aufgabe „<Name des ML-Profis>: einrichten“** (Name und Charakter von Jan):
> Lege den Skill .claude/skills/<name>/ an: SKILL.md mit Charakter (<Jan beschreibt>), Rolle Machine-Learning-
> Profi für unser YOLO-Training, Arbeitsweise aus docs/plan-trainingsagent.md (Hypothese vorher, feste Messlatte,
> Stoppregeln). Daneben wissen.md: verdichtet aus docs/stand/training.md, docs/recherche-training-optimierung.md,
> docs/training-pruefliste.md, docs/prompt-gpu-*.md (Entscheidungen, Läufe mit Zahlen, Rangliste der
> Experimente, was half und was nicht). Dazu docs/training/laborbuch.md (ein Eintrag je Lauf: Hypothese,
> Einstellungen, Zahlen, Urteil), gefüllt mit den bisherigen Läufen. Regel im Skill: nach jeder Aufgabe
> Laborbuch und wissen.md nachziehen, neue Recherche mit Quelle. Keine Bilder, Labels, Gewichte. Ergebnis als Plan.
> Danach Probe: „<Name>: nächstes Experiment nach altholz-3-v2-k6 vorschlagen“, Jan beurteilt das Niveau.

**D. Projekt Fehlstellen-Scan, „Konstruktion: Ort für den Stand“** (nach Henris Aufgabe vom 11.12.):
> Mach docs/konstruktion/ zum einen Ort für den Stand: STAND.md (gültige Variante, offen, letzte Änderungen),
> stuecklisten/<variante>.csv (Position, Artikel, Menge, Einzelpreis, Shop, Link, Preis-Datum, Ersatz ohne
> Kauf), erste CSVs aus stueckliste-linearfuehrung.md und Henris Listen. Kleiner Rechner konstruktion/
> stueckliste.py mit Tests: Summen, Szenarien (Positionen tauschen, weglassen, Menge ändern), Vergleich
> nebeneinander. Plan-Seite „Konstruktion: Stand“. Nichts bestellen, keine Anfragen.

**E. Mindmap** auf die 5 Gruppen aus Abschnitt 2 umhängen: von Hand in der Mindmap (Karten ziehen).

## 8. Reihenfolge
1. Jan entscheidet das Umschalten (Abschnitt 6). Danach Löschen der Skills mit dem letzten Abgleich.
2. Henri legt am 11.12. seine Stücklisten-Aufgabe an.
3. Jan legt Plugin „Crew“ an (A), denkt sich den ML-Profi aus und legt C an.
4. D nach Henris Aufgabe. B nach Rüdigers Umzug. E jederzeit.
