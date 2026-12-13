# Eigenes Board für Jan unter jan.meldro.de (vorbereitet, noch nicht installiert)

Stand 12.12.2026. Jan will seine privaten Projekte (Uni, Lia, Geschäft usw.) in einem Board sehen, das Henri und Felix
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
3. Jan startet uni/board-jan/installieren.sh als root. Das Skript hängt die Blöcke für lia, uni und kcal sofort wieder
   an und prüft am Ende alle Seiten. Trocken geprüft: Syntax, zusammengesetzte Caddyfile (Caddy 2.6.2).
   Erster Lauf 12.12. abgebrochen: Node-Paketquelle doppelt (nodesource.sources und nodesource.list), apt gesperrt.
   Kein Nutzer und kein Dienst angelegt, Seiten unverändert. Das Skript legt die alte Quelle jetzt nach
   /root/board-jan/nodesource.sources.vorher; zweiter Lauf offen. Er hebt Caddy auf 2.11 an (damit nicht getestet).
4. Jan: Passkey anlegen, Claude-Abo anmelden.
5. Claude über Chrome: fünf Projekte aus /srv/git/<name>.git anlegen, Autopilot aus, ein Probelauf.

## Danach beachten
- `fleet address` und ein neuer Lauf des Installers überschreiben die Caddyfile wieder.
- Höchstens zwei Agenten gleichzeitig, und pruefen.sh nie parallel (Speicher).
- Rückweg: `installieren.sh --zurueck` (Board aus, volle Rechte weg, alte Caddyfile). Im Notfall der Snapshot.
