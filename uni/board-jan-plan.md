# Eigenes Board für Jan unter jan.meldro.de (läuft seit 14.12.2026)

Stand 14.12.2026. Jan will seine privaten Projekte (Uni, Lia, Geschäft usw.) in einem Board sehen, das Henri und Felix
nicht erreichen. Auf enginirs (board.meldro.de) geht das nicht: Admins sehen alles, Agenten laufen dort ohne Rückfrage
auf einem gemeinsamen Server. Deshalb ein zweites Board auf Jans altem Server (84.247.188.205), nicht mit enginirs
verknüpft. Grundlage: Installer gelesen (Stand 25b51df, dieselbe Fassung wie in hoodscape-bestand.md), nicht ausgeführt.

## Ausgangslage (geprüft)
- Ubuntu 24.04, 6,6 GB RAM verfügbar, 4 GB Swap, 30 GB Platte frei (70 % belegt). Das Board will 1 GB und 10 GB.
- Caddy 2.6.2 bedient lia.meldro.de, uni.meldro.de und kcal.meldro.de. Der Block neurolign.meldro.de ist ein Rest,
  der Name zeigt schon auf den Projektserver.
- /home/agent und /home/bot sind für andere Nutzer zu, alle .env haben 600.
- Lücke: Lias Web-App (127.0.0.1:8791) antwortet auf dem Server selbst ohne Passwort, das Passwort prüft nur Caddy.
- Im Repo keine Treffer für Claude-Schlüssel, Telegram-Tokens oder private Schlüssel (Suche über die ganze Historie
  ohne fehlstellenscan, nur diese drei Muster).

## Entscheidungen Jan (12.12.2026)
- Voller Zugriff ohne Einschränkungen auf den ganzen Server, auch Daten, Zugangsdaten, Lias Ordner, Vinted und kcalbot.
  Umgesetzt als sudo ohne Passwort für fleet-agent. Damit entfallen die Port-Sperren aus der ersten Fassung.
  Folge: Wer ins Board kommt oder einen Agenten dort fehlleitet, hat den ganzen Server.
- Vincents Okay: „geht klar“.
- Zu Geschäft gehören auch Vinted und kcalbot.

## Projekte
Kleine Wegweiser-Repos (uni/board-jan/projekte/), deren CLAUDE.md auf die echten Ordner zeigt. Gearbeitet wird in den
echten Ordnern, darum gibt es keine zweite Kopie und nichts abzugleichen. Nachteil: Merge und Vorschau des Boards
greifen für diese Änderungen nicht.

| Projekt | Ordner |
|---|---|
| Uni | agenten/uni, upload/bafoeg-2027 |
| Lia | agenten/lia, agenten/shared/webapp, upload/Seminarleiter_Reihen |
| Geschäft | geschaeft, agenten/finance, agenten/kleinanzeigen, agents/vinted, /opt/kcalbot |
| Kreta-Haus | kreta-haus |
| Server | alles Übrige |

## Ablauf
1. Erledigt 12.12.: Snapshot „vor-board-jan-2026-12-12“ im Contabo-Panel (bis 11.01.2027).
2. Erledigt 12.12.: DNS bei INWX, `jan` und `*.jan`, A und AAAA, TTL 300.
3. Erledigt 14.12.: installieren.sh im zweiten Lauf durchgelaufen (Caddy 2.11.9, Node 22.24.0). Geprüft: jan 200,
   lia und uni 401, kcal 404, Dienste fleet, caddy und kcalbot aktiv, sudo für fleet-agent wirkt. Die alte
   Node-Paketquelle liegt in /root/board-jan/nodesource.sources.vorher (sie kollidierte mit der des Installers).
4. Erledigt 14.12.: Jan ist mit Passkey angemeldet, zwei Claude-Konten verbunden (Jan A, Jan B).
5. Erledigt 14.12.: Projekte uni, lia, geschaeft, kreta-haus und server angelegt (Vorlage Other), Autopilot aus.
   Probelauf in „Server“ ohne Änderungen: Regeln gelesen, sudo -u agent wirkt, Dienste aktiv.
6. Offen, nach Wunsch: eigener Telegram-Bot fürs Board (neuer Token, Gruppe nur mit Jan), Settings, Board, Telegram.

## Telegram: Zentrale oder eigener Bot (geprüft 14.12.2026, Quelle 25b51df aus /srv/git/board-quelle.git)
- Den Token der Zentrale teilen geht nicht: Das Board fragt Telegram selbst ab (lib/inbox-bot.js, ein Abholer je Token).
- Board -> Zentrale geht über ein Plugin (wie die Rüdiger-Brücke auf enginirs, fehlstellenscan/docs/board-profis-vorschlag.md 5):
  `api.on("task.handback" | "task.merged" | "turn.ended" ...)` fängt Ereignisse ab, `api.fetch` schickt sie an eine
  freigegebene Adresse, `api.route` bietet eine eigene Adresse mit Schlüssel an (docs/plugins.md, lib/prompts.js:403).
  /api/inbox selbst braucht eine Personen-Sitzung, Webhooks des Boards gehen nur hinein; beides ist dafür nicht nötig.
- Zentrale -> Board geht: Ingest-Token oder Projekt-Webhook legen Aufgaben im Backlog an, die auf eine Person warten.
- Die Telegram-Inbox des Boards ist eine Gruppe: angeheftete Übersicht, eine Nachricht je wartendem Punkt mit
  Knöpfen, Antworten und Sprachnachrichten gehen an den Agenten, Ruhezeiten. Knöpfe nur für Admins der Gruppe.
- Hermes ist nur für private Chats und erst nach /allow in der Gruppe. Ohne /allow bleibt er aus.
- Empfehlung (korrigiert 14.12.): Brücke per Plugin. Plugin meldet Ereignisse an einen kleinen Empfänger auf
  127.0.0.1 (User agent), der sie in shared/meldungen/ legt; die Zentrale schickt sie. Rückweg (antworten, Aufgabe
  anlegen) holt das Plugin per GET beim Empfänger ab. Vorlage: Rüdiger-Brücke auf enginirs. Kein eigener Bot.
  Bauplan: uni/board-bruecke-plan.md.

## Danach beachten
- `fleet address` und ein neuer Lauf des Installers überschreiben die Caddyfile wieder.
- Höchstens zwei Agenten gleichzeitig, und pruefen.sh nie parallel (Speicher).
- Rückweg: `installieren.sh --zurueck` (Board aus, volle Rechte weg, alte Caddyfile). Im Notfall der Snapshot.
