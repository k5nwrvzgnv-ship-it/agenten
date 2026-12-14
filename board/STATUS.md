# Status: Agent board

## Zweck
Brücke zwischen Jans Board (jan.meldro.de, Dienst fleet) und der Zentrale: Was im Board auf Jan wartet, kommt
als Meldung mit Link; `/board <Projekt> <Text>` legt eine Aufgabe im Board an. Bauplan: uni/board-bruecke-plan.md.

## Stand (14.12.2026)
- Teil 1 fertig: board.service läuft dauerhaft, hört nur auf 127.0.0.1:8799. 40 Tests grün, Linter sauber.
- Eintrag in pruefen.sh gemacht, aber noch nicht committet (Haupt-STATUS Punkt 48: alles andere ist gerade rot).
- Probe 14.12.: curl ohne Schlüssel 403, mit Schlüssel GET /auftraege `[]` 200. logik.agenten_finden listet board.
- `/board` in der Zentrale erst nach einem Neustart von agentenzentrale.service (liest die Agentenliste nur beim
  Start). Ob er erfolgt ist: siehe STATUS.md im Hauptordner.
- Teil 2 (Plugin „Zentrale“ im Board) fehlt noch: Jan legt die Aufgabe im Board an (Text im Bauplan) und trägt den
  Schlüssel aus board/.env (Zeile BOARD_SCHLUESSEL) in den Plugin-Einstellungen ein.

## Schnittstelle (Kopfzeile X-Zentrale-Schluessel, sonst 403)
- `POST /ereignis` {art, projekt, id, titel, link, text}: art pruefen/frage -> Meldung „<Projekt>: <Titel> wartet auf
  dich.“ bzw. „… fragt: <text>“ mit Link. Andere Arten und dasselbe Ereignis zur selben Aufgabe noch einmal: still.
- `GET /auftraege` -> [{auftrag_id, projekt, titel, text}], projekt ist einer von uni, lia, geschaeft, kreta-haus,
  server (das Plugin ordnet ihn dem Board-Projekt zu).
- `POST /angelegt` {auftrag_id, id, link}: Auftrag erledigt, Ergebnis „Angelegt: <Titel> <Link>“ geht an Jan.
  Zweimal schadet nicht. Unbekannte auftrag_id: 404. Ungültiges JSON oder Felder: 400.

## Ablauf
- Alle 30 s und vor jedem GET: neue Aufträge an board einordnen (logik.einordnen).
- Projekt aus dem ersten Wort (uni, lia, geschaeft/geschäft, kreta/kreta-haus, server). Sonst Meldung mit fünf
  Knöpfen; der Klick (oder eine Antwort mit Projektname) wird ein neuer Auftrag, der den alten ersetzt. Der alte
  wird als „zurueckgezogen“ geschlossen, weil die Zentrale das nicht meldet (sonst eine überflüssige Nachricht).
- Antwort Jans auf eine Board-Meldung oder auf das Ergebnis „Angelegt“: neuer Auftrag „Nachtrag: <alter Titel>“
  im selben Projekt, Text mit Bezug auf den alten Link.
- Nach 10 Minuten nicht angelegt: einmal Meldung „Board antwortet nicht“.
- Fehler im Durchgang: Log und einmal je Start eine Meldung.

## Aufbau
- Code: board/agent.py (Dienst, http.server), board/logik.py (reine Logik), tests/
- .venv: board/.venv, nur Bordmittel, agentkit per .pth
- Dienst: board.service (Type=simple, Restart=on-failure, MemoryMax=200M), Vorlage board/systemd/board.service
- Zugangsdaten: board/.env (chmod 600, BOARD_SCHLUESSEL), Vorlage board/.env.example
- Laufzeitdaten: board/data/zustand.json (offene Aufträge, Rückfragen, beantwortbare Meldungen 30 Tage),
  Logs: board/logs/

## Entscheidungen
- 14.12.2026: „Angelegt“ ist das Ergebnis des Auftrags, keine zusätzliche Meldung (eine Nachricht statt zwei;
  Antwort darauf wird Nachtrag).
- 14.12.2026: Warnung, wenn ein Auftrag 10 Minuten nicht angelegt ist (deckt „nicht abgeholt“ und „abgeholt, aber
  nicht angelegt“ ab).

## Offene Punkte
1. Teil 2: Plugin „Zentrale“ im Board (Jan).
2. Probe aus dem Bauplan: `/board server Probe Brücke` -> Aufgabe mit Link; Aufgabe fertig werden lassen -> Meldung.

## Gelernte Regeln
- (noch keine)
