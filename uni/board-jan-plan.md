# Eigenes Board für Jan unter jan.meldro.de (Plan, nichts installiert)

Stand 12.12.2026. Jan will seine privaten Projekte (Uni, Lia, Geschäft usw.) in einem Board sehen, das Henri und Felix
nicht erreichen. Auf enginirs (board.meldro.de) geht das nicht: Admins sehen alles, Agenten laufen dort ohne Rückfrage
auf einem gemeinsamen Server. Deshalb ein zweites Board auf Jans altem Server (84.247.188.205), nicht mit enginirs
verknüpft. Grundlage: Installer gelesen (Stand 25b51df, dieselbe Fassung wie in hoodscape-bestand.md), nicht ausgeführt.

## Ausgangslage (geprüft)
- Ubuntu 24.04, 6,6 GB RAM verfügbar, 4 GB Swap, 30 GB Platte frei (70 % belegt). Das Board will 1 GB und 10 GB.
- Caddy 2.6.2 bedient lia.meldro.de, uni.meldro.de und kcal.meldro.de. Der Block neurolign.meldro.de ist ein Rest,
  der Name zeigt schon auf den Projektserver.
- jan.meldro.de zeigt noch auf die Parkseite von INWX.
- /home/agent und /home/bot sind für andere Nutzer zu, alle .env haben 600. fleet-agent kommt dort nicht hinein.
- Lücke: Lias Web-App (127.0.0.1:8791) antwortet auf dem Server selbst ohne Passwort, das Passwort prüft nur Caddy.
  Auch die Verwaltung von Caddy (2019) ist lokal offen. Beides könnten Board-Agenten erreichen, wenn man es nicht sperrt.
- Im Repo keine Treffer für Claude-Schlüssel, Telegram-Tokens oder private Schlüssel (Suche über die ganze Historie
  ohne fehlstellenscan, nur diese drei Muster).

## Was ins Board kommt
| Projekt | Ordner |
|---|---|
| Uni | uni/ |
| Lia | lia/ (nur Code, Regeln, Profile) |
| Geschäft | finance/, kleinanzeigen/ (Annahme, Jan bestätigt) |
| System | shared/, dokumente/, posteingang/, holzbalkenscan/ |

Alle vier liegen in einem Repo (agenten). Dafür kommt eine Kopie nach /srv/git/agenten.git, jedes Projekt bekommt die
Vorgabe, nur seinen Ordner zu ändern. Das ist eine Anweisung, keine technische Sperre. Ob das Board dasselbe Repo
viermal annimmt, ist nicht getestet. Falls nicht: ein Projekt „Agenten“ mit Gruppen auf der Mindmap.

## Was nicht ins Board kommt
- .env-Dateien und alle data/-Ordner (uni 2,9 GB, lia rund 0,7 GB): Mitschnitte, Postfach, Arbeiten von Lias Klassen.
  Board-Agenten laufen ohne Rückfrage und mit freiem Netz.
- kcalbot und Vinted (Tabu laut CLAUDE.md).
- Der SSH-Zugang als agent: Er gäbe Board-Agenten über `fl files` alles, was hier liegt. Einzelne Ordner zum Ansehen
  (z. B. Uni-Unterlagen) können später dazu, mit eigenem Schlüssel und nur auf diesen Ordner begrenzt.
- Die laufenden Dienste (Zentrale, Web-Apps, Timer) bleiben, wo sie sind. Das Board ersetzt sie nicht.

## Ablauf
1. **Jan:** Snapshot im Contabo-Panel (Rückweg). Vincent fragen, ob ein zweites Board in Ordnung ist (keine Lizenz,
   sein Okay galt dem Projektserver).
2. **Claude über Chrome:** DNS bei INWX, `jan` und `*.jan`, je A 84.247.188.205 und AAAA 2a02:c207:3020:9076::1.
3. **Claude:** Skript für root schreiben, Jan liest die Zusammenfassung und startet es vom Mac (`ssh -t agents ...`):
   - Sperre zuerst: fleet und fleet-agent dürfen lokal nicht an 2019, 8787, 8791, 8793, 8794, 8796 und 9222. Bleibt
     nach Neustart bestehen.
   - Installer mit `--domain jan.meldro.de --no-lockdown --yes` (Firewall und SSH bleiben, wie sie sind). Er legt die
     Nutzer fleet und fleet-agent an, installiert Chromium, Codex, opencode u. a. und erneuert Caddy.
   - Der Installer ersetzt die Caddyfile. Das Skript hängt die Blöcke für lia, uni und kcal sofort wieder an, prüft
     und lädt neu. Lias Seite kann dabei kurz ausfallen, deshalb abends starten.
4. **Prüfen:** lia, uni, kcal von außen erreichbar und mit Passwort. Als fleet-agent: kein Zugriff auf /home/agent,
   /home/bot und die gesperrten Ports. Erst wenn das stimmt, geht es weiter.
5. **Jan:** Passkey anlegen, Claude-Abo anmelden.
6. **Claude:** /srv/git/agenten.git anlegen, die vier Projekte im Board anlegen, Autopilot aus.

## Danach beachten
- Ein Merge im Board ändert nur /srv/git/agenten.git. In ~/agenten kommt er erst, wenn er hier geholt und mit
  pruefen.sh geprüft ist. Das bleibt Handarbeit: Vorlagen der Web-App wirken sofort bei Lia.
- `fleet address` und ein neuer Lauf des Installers überschreiben die Caddyfile wieder.
- Höchstens zwei Agenten gleichzeitig, und pruefen.sh nie parallel (Speicher).
- Rückweg: Dienst fleet abschalten, gesicherte Caddyfile zurück, neu laden. Im Notfall der Snapshot.

## Offen für Jan
- Okay für diesen Plan (neue Nutzer, Software, Dienst).
- Vincents Okay.
- Gehören Finance und Kleinanzeigen zu „Geschäft“, und was fehlt?
