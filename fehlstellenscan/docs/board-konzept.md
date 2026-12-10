# Konzept: Fehlstellen-Scan im Board „enginirs“ (Entwurf 10.12.2026, nichts umgesetzt)

Ziel (Jan): ein Ort für Jan, Henri und Felix, an dem man alles findet, was gemacht wurde und dazukommt, und
Agenten, die die wiederkehrenden Arbeiten erledigen. In der Architektur des Boards bleiben, nur einen Teil davon
nutzen. Grundlage: Board am 10.12. angesehen (nur gelesen), docs/hoodscape-bestand.md, Bestand des Ordners.

## 1. Was das Board bietet (angesehen 10.12.)

| Baustein | Was er ist | Für uns |
|---|---|---|
| Projekt | ein Git-Repo, eigene Agenten-Zweige, Merge über „Needs you“ | eins: Fehlstellen-Scan (/srv/git) |
| Aufgabe (New task) | Auftrag an einen Agenten: Text, Modell, Abo, Start jetzt/später, Priorität, Kategorie (UI, Content, Backend, Infra, Other) | der Weg, Arbeit zu vergeben |
| Queue | wartende Aufgaben (Up next, Later, On hold) | Vorrat an Arbeit |
| Needs you | was auf eine Person wartet: Fragen, Testen, Mergen | täglicher Blick |
| Plans | Seiten, die Agenten veröffentlichen (`fl plan seite.html`), mit Suche, Sortierung, „neu seit letztem Blick“, Zugang per Handy | die Ablage zum Finden |
| Mindmap | Karten und Gruppen auf einer Fläche, Karte kann eine Aufgabe tragen, Arten Topic, Design, Art, Audio, Tech, Other | die Landkarte des Projekts |
| Agenda | Punkte zum Besprechen mit Priorität, Ende „decided“ oder „parked“, auch als Karte auf der Mindmap | Besprechungen, offene Entscheidungen |
| Skills | Anleitungen, die Agenten laden. Projekt-Skills kommen aus `.claude/skills/` im Repo (Zweig main), dazu globale (heute `research-sources`) | die „Agenten“ für wiederkehrende Arbeit |
| Plugins | Telegram, Hermes, Coordinator an, ohne Bot wirkungslos; Trading, Ideas, 3D Lab, Compute, Drive aus | vorerst nichts |
| Autopilot | startet Aufgaben selbst aus der Queue (heute aus) | aus lassen |

Wichtig: Agenten im Board fragen nie nach und laufen ohne Freigabe. Was nach außen geht (Mails an Böhme, an die TU,
Bestellungen), darf darum nicht im Board passieren, sondern nur als Entwurf entstehen.

## 2. Bereiche des Projekts

Genannt von Jan: Recherchen, Konstruktion Scanner, Exposés, Neurolign, Zeitplanung, Kontakt Böhme, Rüdiger.
Gefunden: Simulation, Daten und Labeln, Training und GPU, Fotobox und Aufnahme, Werkbank (Ergebnis-Ansicht),
Ziele und Wettbewerb (Ausschreibung TU, Markt), Server und Betrieb, Kosten und Bestellungen, Vorführung.

| Bereich | Was es heute gibt | Wo |
|---|---|---|
| Recherchen | 6 Berichte, 19 Notizen, 8 lose Recherchen | docs/reports, docs/research_notes, docs/recherche-* |
| Konstruktion Scanner | Code fürs Modell, Zeichnungen, STEP, Stückliste, Seite gegen Portal | konstruktion/, docs/konstruktion, stand/konstruktion.md |
| Simulation | 3 Ebenen, Blender-Bilder | simulation/, docs/simulation-*, stand/simulation.md |
| Daten und Labeln | Kodytek, Altholz, Labelrichtlinie | datensatz.py, masken.py, stand/labeln.md, kodytek.md |
| Training und GPU | Pläne, Prüfliste, GPU-Läufe, Auswertung | stand/training.md, docs/plan-training*, prompt-gpu-* |
| Fotobox und Aufnahme | iPhone-App, Messprotokoll, Drehbuch Vorführung | aufnahme/, stand/fotobox.md, unterlagen/vorfuehrung |
| Werkbank / Ergebnis-Ansicht | Entwürfe, Ergebnis auf der Trainingsseite | unterlagen/werkbank-*, docs/bauplan-werkbank-web |
| Neurolign | Label-Seite, eigener Dienst | aufnahme/seite, stand/neurolign.md |
| Ziele, Wettbewerb, Ausschreibung | Ziele, Markt, Mitbewerber | stand/ziele.md, reports Markt |
| Exposés | Exposé FP1/FP2 (03.12.) liegt nicht im Repo, nur Verweise | fehlt |
| Zeitplanung | keine eigene Datei, Termine verstreut | fehlt |
| Kontakt Böhme / HNEE | Vorbereitung 23.11., Rechenzentrum, KI-Labor | docs/vorbereitung-boehme-23-11, plan-rechenzentrum, kinl-zugang; Transkript nur in data/ |
| Kosten und Bestellungen | Bestellliste, Summen, Kostennotiz | docs/konstruktion/listen |
| Rüdiger | Telegram-Bot der Gruppe | gruppe.py, stand/ruediger.md |
| Server und Betrieb | Umzug, Board-Installation | docs/umzug-*, docs/hoodscape-* |

## 3. Zuordnung (Vorschlag)

**Ein Projekt, nicht mehrere.** Alles hängt an einem Repo; mehrere Board-Projekte hießen mehrere Repos und
zerrissene Suche. Die Bereiche werden Gruppen auf der Mindmap, nicht Projekte. Die festen Kategorien der Aufgaben
(UI, Backend …) passen nicht zu uns; wir lassen sie auf „Other“ und ordnen über die Mindmap.

| Bereich | Mindmap (Gruppe) | Plans (zum Finden) | Skill (Agent dafür) | Draußen |
|---|---|---|---|---|
| Recherchen | ja | jeder Bericht eine Seite, Kurzfassung oben | `recherche` (auf `research-sources` aufbauend: Bericht + Kurzfassung + Notizen, als Plan veröffentlichen) | |
| Konstruktion | ja | Stand mit Bildern, Stückliste, Varianten | `konstruktion` (Modell ändern, Zeichnung und Stückliste neu, Vergleich als Plan) | Bestellen |
| Simulation | ja (unter Konstruktion) | Ergebnisbilder | über `konstruktion` | Blender nur am Mac |
| Daten und Labeln | ja | Labelrichtlinie, Stand der Datensätze | – | Bilder (nie aufs Board) |
| Training und GPU | ja | je Lauf eine Ergebnisseite | `training-pruefen` (gegen docs/training-pruefliste.md) | Training selbst (Mac, GPU) |
| Fotobox | ja | Stand, Messprotokoll | – | App am Mac |
| Werkbank | Karte unter Training | Verweis auf die Ergebnis-Ansicht | – | läuft auf Neurolign |
| Exposés | ja | jede Fassung eine Seite | `expose` (Gliederung, Ton, Quellen aus den Berichten, nur Entwurf) | Abgabe |
| Ziele, Ausschreibung | ja | Ziele-Seite | über `recherche` | |
| Zeitplanung | eigene Gruppe | eine Seite „Zeitplan“ (Meilensteine, Termine, wer) | `stand` pflegt sie mit | |
| Kontakt Böhme | Agenda-Punkte | Vorbereitung je Termin | über `expose`/`stand` | Mails (Rüdiger mit Jans Freigabe), Transkripte |
| Kosten | Karte unter Konstruktion | Stückliste mit Summe | über `konstruktion` | Käufe |
| Neurolign | eigene Gruppe | Änderungen mit Bildschirmfoto | `neurolign` (Seite ändern, Tests, Vorschau) | Betrieb und Daten (Fotos, Labels) |
| Rüdiger | eine Karte mit Link | – | – | Telegram, Mails mit Freigabe, bleibt draußen |
| Server und Betrieb | – | – | – | Jans Sache, nicht im Board |

**Neurolign über das Board bearbeiten (Jan 10.12.: Henri und Felix sollen die Seite ändern können).** Der Code
liegt schon im Repo (aufnahme/server.py, aufnahme/seite/), die laufende Seite ist eine Kopie davon in
/home/neurolign/fehlstellenscan, die heute nur von Hand per `git pull` und Neustart erneuert wird. Ablauf:
1. Aufgabe im Board, z. B. „Neurolign: Knopf X in der Galerie“. Der Agent ändert den Code auf seinem Zweig,
   die Tests laufen.
2. Ansehen vor dem Mergen: Vorschau des Boards (<name>.fehlstellen-scan.board.meldro.de) mit einer kleinen
   Probe-Datenmenge im Repo, nicht mit den echten Fotos (die sieht fleet-agent nicht, und das bleibt so).
   Ob die Vorschau des Boards einen Python-Server starten kann, ist nicht geprüft.
3. Merge auf main durch Jan, Henri oder Felix.
4. Live: ein kleiner Timer beim Nutzer neurolign holt main alle paar Minuten, und nur wenn sich aufnahme/
   geändert hat und die Neurolign-Tests grün sind, startet er den Dienst neu. Sonst bleibt die alte Fassung
   und es gibt eine Meldung. Das Board selbst bekommt keinen Zugriff auf den Neurolign-Dienst.
Daten (Fotos, Labels, Zugänge) bleiben bei neurolign und kommen nie ins Board. Neurolign gehört damit zu Stufe 2.

Dazu ein Skill `stand` für alle: nach jeder Aufgabe die Themendatei in docs/stand/ und die Übersichtsseite
nachziehen. Damit bleibt das Repo das Gedächtnis, Plans sind die lesbare Schaufassung.

**Agenda** für das Wochentreffen und Termine mit Böhme: offene Entscheidungen (z. B. Seite gegen Portal, größere
Modelle, Erweiterungen ins Exposé) als Punkte, Ergebnis „decided“ mit einer Zeile, warum.

**Was „Agent“ bei uns heißt:** Im Board ist jeder Lauf eine Aufgabe. Wiederkehrende Rollen (Recherche,
Konstruktion, Exposé, Training prüfen, Stand) werden Skills im Repo. Wer eine Aufgabe anlegt, schreibt z. B.
„Recherche: …“, der Agent lädt den passenden Skill. Das passt zu den Figuren im Altholzlager-Entwurf
(Grete = recherche, Konrad = konstruktion, Trude = training-pruefen), falls der später kommt.

## 4. Stufen

**Stufe 1, einfach (ein Abend):** Mindmap mit den Gruppen aus Abschnitt 3 und je einer Karte für das, was offen
ist. Skill `recherche` im Repo. Neue Ergebnisse veröffentlichen Agenten als Plans. Der Bestand bleibt im Repo,
eine Plans-Seite „Projektkarte“ verlinkt die Bereiche. Agenda für offene Entscheidungen.

**Stufe 2, empfohlen:** Stufe 1, dazu:
- Bestand einmal als Plans: je Bereich eine Stand-Seite aus docs/stand/, die 6 Berichte, Konstruktion mit
  Bildern, letzte Trainingsergebnisse. Eine Aufgabe je Bereich, Jan prüft und merged.
- Skills `recherche`, `konstruktion`, `training-pruefen`, `expose`, `neurolign`, `stand`.
- Zeitplan-Seite anlegen (Meilensteine, Termine Böhme, TU-Ausschreibung), Exposé ins Repo holen.
- Eine kurze CLAUDE.md fürs Board im Repo: was Agenten nicht dürfen (nichts senden, nichts kaufen, keine
  Bilder, keine Transkripte, kein Code von Rüdiger und Neurolign ohne Auftrag).

**Stufe 3, voll:** Stufe 2, dazu wiederkehrende Aufgaben (z. B. wöchentlicher Stand-Bericht, Literaturwache
zu Altholz-Scannern), Telegram-Plugin mit eigenem Bot für Meldungen aus dem Board, Altholzlager-Crew, Rüdiger
liest die Plans für Antworten in der Gruppe. Kostet laufend Abo und Pflege, Nutzen erst nach Stufe 2 absehbar.

Empfehlung: Stufe 2. Stufe 1 löst „alles finden“ noch nicht für den Bestand; Stufe 3 erst, wenn ihr das Board
einige Wochen nutzt.

## 5. Vorher nötig (unabhängig von der Stufe)
- `.venv/` in die .gitignore des Repos (sonst committen Agenten sie).
- Die 4 Testfehler beim Laden (agentkit fehlt im Board-Klon) klären oder als bekannt markieren.
- Abos: Henri und Felix melden ihr eigenes Abo an; das Board wählt trotzdem frei (nicht an Personen gebunden).

## 6. Antworten Jan (10.12.2026)
- Exposé ins Repo: vorerst egal, später entscheiden. Bis dahin keine Exposé-Seite in Plans.
- Zeitplan: einzige feste Marke ist die Fertigstellung von FP1 und FP2 im März 2027 (planmäßig). Die Zeitplan-Seite
  beginnt damit und rechnet rückwärts.
- Besprechungs-Transkripte (Böhme) bleiben vorerst in data/, nicht im Board.
- Henri und Felix dürfen alles, was Jan darf (gleiche Rechte). Heute fehlen ihnen noch Project/Board settings,
  Everyone's usage, Machines, Terminals. Hochstufen auf gleiche Rechte wie Jan (Admin) ist eine Änderung am
  Board und wird erst mit Jans Okay gemacht. Hinweis: Terminals heißt Shell auf dem Server als fleet-agent.

- Stufe: bis Stufe 2 (Jan 10.12.2026). Stufe 3 erst später neu entscheiden.

## 7. Umsetzung Stufe 2 (Reihenfolge, je Schritt Jans Okay)
1. Repo: `.venv/` in die .gitignore, kurze CLAUDE.md für Board-Agenten (Grenzen aus Abschnitt 4).
2. Skills im Repo unter `.claude/skills/`: recherche, konstruktion, training-pruefen, expose, stand (neurolign in Schritt 7).
3. Mindmap: Gruppen je Bereich, Karten für die offenen Punkte; Agenda mit den offenen Entscheidungen.
4. Bestand als Plans: Projektkarte, Stand-Seite je Bereich, die 6 Berichte, Konstruktion, Trainingsergebnisse.
5. Zeitplan-Seite rückwärts ab März 2027 (FP1, FP2).
6. Rechte Henri und Felix auf Jans Stand heben.
7. Neurolign: Skill `neurolign`, Probe-Daten für die Vorschau, Timer für das Aktualisieren bei neurolign
   (neuer Dienst auf dem Server, braucht Jans Okay).
