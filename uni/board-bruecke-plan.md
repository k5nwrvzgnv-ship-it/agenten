# Bauplan: Brücke zwischen Jans Board (jan.meldro.de) und der Zentrale

Stand 14.12.2026, von Jan freigegeben (14.12.), nichts gebaut. Grundlage: Board-Quelle 25b51df (/srv/git/board-quelle.git, docs/plugins.md), die
Rüdiger-Brücke auf enginirs (gruppe.py und docs/board-profis-vorschlag.md Abschnitt 5 im Repo fehlstellenscan
drüben, Stand 66abece), agentkit.meldungen und auftraege, telegram/logik.py agenten_finden.

## Ziel
- Board -> Jan: Wartet etwas im Board auf Jan, schickt die Zentrale einen Satz mit Link.
- Jan -> Board: `/board <Projekt> <Text>` in der Zentrale legt eine Aufgabe im Board an, Jan bekommt den Link.
- Kein eigener Bot, kein Hermes, die Zentrale bleibt der einzige Kontakt.

## Grenzen des Boards (geprüft)
- Ein selbst gebautes Plugin kann Aufgaben anlegen, Ereignisse abfangen, den Stand lesen und eigene GET-Adressen
  anbieten. Es kann Aufgaben **nicht starten** und einem Agenten **nicht antworten** (nur eingebaute Plugins).
  Angelegte Aufgaben stehen in „Up next“ und starten per Klick (Autopilot ist aus).
- POST an Plugin-Adressen weist das Board ab (403 csrf, Erfahrung mit Rüdiger). Darum fragt das Plugin ab, nicht
  umgekehrt: Aufträge holt das Plugin per GET beim Empfänger.
- Ereignisse (api.on): task.created, task.dispatched, task.handback, task.merged, turn.ended (mit dem letzten Text des
  Agenten). Netz nur zu Hosts aus den Rechten (`net:127.0.0.1`).

## Aufbau
```
Board (fleet, 127.0.0.1:3307)                        Agent „board“ (User agent, 127.0.0.1:8799)
  Plugin „Zentrale“  -- POST /ereignis ------------>  board/agent.py  -> shared/meldungen/  -> Zentrale -> Jan
                     <-- GET /auftraege ------------  board/agent.py  <- shared/auftraege/  <- Zentrale <- /board
                     -- POST /angelegt {id, link} ->  board/agent.py  -> Meldung mit Link
```
Beide Richtungen mit Kopfzeile `X-Zentrale-Schluessel` (gemeinsamer Schlüssel). Falsch oder fehlend: 403.

### Teil 1: Agent `board/` (Jans Server, neuer Ordner, eigener Chat)
- Ordner `board/` mit agent.py, .venv, .env (600, `BOARD_SCHLUESSEL`), STATUS.md, tests/, Dienst `board.service`
  (dauerhaft, klein, nur Python-Bordmittel: http.server). Kein Claude.
- Weil es `board/agent.py` und `board.service` gibt, findet die Zentrale den Agenten von selbst
  (logik.agenten_finden): Befehl `/board`, Knopf im Menü. In der Zentrale ist dafür nichts zu ändern.
- Empfang nur auf 127.0.0.1:8799 (frei, geprüft 14.12.):
  - `POST /ereignis` {art, projekt, id, titel, link, text}: art `pruefen` (task.handback) oder `frage` (turn.ended,
    wenn der Agent auf Jan wartet). Daraus `meldungen.melden("board", "<Projekt>: <Titel> wartet auf dich. <Link>")`.
    `gemerged` und gestartete Aufgaben bleiben still (bei Rüdiger war mehr „viel zu viel“, Jan 11.12.).
  - `GET /auftraege`: offene Aufträge an `board` aus shared/auftraege/ als {auftrag_id, projekt, titel, text}.
  - `POST /angelegt` {auftrag_id, id, link}: Auftrag erledigt, Meldung „Angelegt: <Titel> <Link>“.
  - Nicht abgeholt nach 10 Minuten: Meldung „Board antwortet nicht“ (wie bei Rüdiger).
- Projekt aus dem Auftrag (reine Logik, getestet): erstes Wort trifft uni, lia, geschaeft/geschäft, kreta/kreta-haus
  oder server. Sonst Rückfrage als Meldung mit fünf Knöpfen. Titel = erster Satz, höchstens 80 Zeichen.
- Antworten auf Board-Meldungen: Das Plugin kann Agenten nicht antworten. Eine Antwort Jans auf eine Meldung wird
  darum eine neue Aufgabe im selben Projekt mit Bezug auf die alte (Titel „Nachtrag: …“). Antworten auf Fragen
  der Agenten gibt Jan im Board.
- Logik ohne Netz in `board/logik.py` mit Tests, Netz dünn in agent.py, Testordner in pruefen.sh eintragen.

### Teil 2: Plugin „Zentrale“ (im Board, Projekt Server, als Board-Aufgabe)
- Einstellungen › Plugins › New plugin, `scope: "board"` (gilt für alle fünf Projekte).
- Rechte: `tasks:read`, `tasks:write` (anlegen), `agents` (für turn.ended), `data:own`, `net:127.0.0.1`.
- Einstellungen: Schlüssel (Jan trägt ihn im Board ein, PUT nur mit seiner Sitzung) und Adresse
  `http://127.0.0.1:8799`.
- `api.on("task.handback")` -> POST /ereignis art pruefen. `api.on("turn.ended")` -> POST /ereignis art frage, nur
  wenn die Aufgabe danach auf eine Person wartet (wie die Inbox-Art question).
- `api.timer` alle 30 s: GET /auftraege, je Eintrag Aufgabe anlegen, POST /angelegt.
- Eigene Tests in check.mjs. Fehler beim Senden: in den Board-Log, nicht still.
- Vorlage ist das Plugin „Ruediger“ auf enginirs. Seinen Code sehen wir von hier nicht (liegt beim Board drüben);
  die Aufgabe bekommt den Vertrag oben und verweist auf docs/plugins.md.

## Reihenfolge
1. Erledigt 14.12.: Jans Okay zu diesem Plan, zum neuen Agenten `board` und zum Dienst board.service.
2. Hauptordner-Chat: CLAUDE.md um Agent `board` ergänzen (zusammen mit dem offenen Nachtrag fleet/fleet-agent).
3. Chat in `board/`: Teil 1 bauen, Tests, Dienst einrichten, Schlüssel erzeugen und in board/.env legen.
4. Jan: Aufgabe für Teil 2 im Board anlegen (Text unten), prüfen, mergen, Plugin einschalten, Schlüssel eintragen.
5. Probe: `/board server Probe Brücke` -> Aufgabe erscheint mit Link; Aufgabe starten und fertig werden lassen ->
   Meldung „wartet auf dich“ kommt in der Zentrale.

## Text für die Board-Aufgabe (Teil 2, Projekt Server, Modell Opus)
> Neues Plugin „Zentrale“ (scope board). Es verbindet das Board mit Jans Telegram-Zentrale auf diesem Server über
> den lokalen Empfänger http://127.0.0.1:8799, Kopfzeile X-Zentrale-Schluessel mit dem Schlüssel aus den
> Plugin-Einstellungen (Feld schluessel, Feld adresse). Rechte: tasks:read, tasks:write, agents, data:own,
> net:127.0.0.1. (1) task.handback -> POST /ereignis {art:"pruefen", projekt, id, titel, link}. (2) turn.ended, wenn
> die Aufgabe danach auf eine Person wartet -> POST /ereignis {art:"frage", projekt, id, titel, link, text (letzte
> Nachricht des Agenten, höchstens 800 Zeichen)}. (3) Alle 30 s GET /auftraege -> Liste {auftrag_id, projekt, titel,
> text}; je Eintrag eine Aufgabe im genannten Projekt anlegen, dann POST /angelegt {auftrag_id, id, link}. Gleiche
> auftrag_id nie zweimal anlegen (in api.data merken). Fehler beim Senden ins Log. Tests in check.mjs. Siehe
> docs/plugins.md.

## Offen
- Ob `turn.ended` sicher erkennt, dass ein Agent auf Jan wartet, klärt die Board-Aufgabe (lib/inbox.js Art question).
