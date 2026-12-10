# Vincents Board (Hoodscape / „Fleet“): Bestand und Passung (10.12.2026)

Gelesen, nicht ausgeführt: install.sh und das Repo board.git vom Freigabelink (Stand 09.12.2026, 1290 Commits,
rund 1400 Dateien, 284.000 Zeilen JavaScript). Kopie nur im Scratchpad, nicht im Repo. Zeilenangaben beziehen sich
auf dieses Repo. Stichproben (yolo-Flags, Speichergrenzen, Caddy, fleet-agent) selbst nachgeprüft.

## Aufbau
- Node 22 mit Express 5, keine Datenbank: Zustand in JSON-Dateien unter data/. server.js allein 20.581 Zeilen.
- Ein systemd-Dienst `fleet` (Nutzer fleet), Board auf 127.0.0.1:3307 hinter Caddy. Agenten laufen in tmux und
  überleben einen Neustart. Headless Chromium für Screenshots (vermutlich nur bei Bedarf).
- Mindestens 1 GB RAM (unter 2 GB Warnung), 10 GB freie Platte (install.sh:586-597).
- Updates nur von Hand (`fleet update`), kein Telemetrie-Code gefunden (nicht jeden Pfad verfolgt).
- Viel Spiel-Code von Vincent („Hoodscape“) drin. Eine frische Installation schaltet das Spiel ab
  (FLEET_BUILTINS=dashboard), eigene Projekte über „New project“, ohne GitHub möglich (lokales bare-Repo).
- Keine Lizenz (package.json "private": true). Nutzung nur mit Vincents ausdrücklichem Okay.

## Personen
- Rollen admin und member, je member 11 Rechte (u. a. merge, shell, agentAccounts), Vorgaben Viewer/Contributor/
  Maintainer, Beschränkung auf Projekte möglich (lib/permissions.ts).
- Einladung per Einmal-Passkey-Link, Anmeldung per Passkey, Passwort mit Authenticator-Code oder Wallet.

## Abos
- Claude Pro/Max je Konto mit eigenem Login, dazu Codex und andere (lib/providers.ts). Das Board erneuert die
  Claude-Anmeldung selbst und gibt jedem Agenten einen Token mit.
- Welches Konto ein Lauf nimmt, wählt das Board automatisch (gleichmäßig oder der Reihe nach, usage.js:1262-1341).
  Konten lassen sich auf Projekte beschränken, **nicht auf Personen**. Je Lauf wird das Konto gespeichert,
  Verbrauch der Person zugerechnet, die den Auftrag gab.
- Commits schreibt das Board unter einem festen Namen („Feature Map“), ohne Person und Abo.
- Offen (Vermutung, nicht geprüft): Ob es mit den Abo-Bedingungen vereinbar ist, dass Läufe einer Person über das
  Abo einer anderen laufen. Das Board „verleiht“ Tokens auch an andere Rechner (docs/machine-accounts.md).

## Agenten
- Aufträge laufen als `claude -p` mit `--dangerously-skip-permissions` (config.js:508-529), Codex ohne Sandbox.
  Das heißt: Der Agent fragt nie nach, bevor er etwas ausführt.
- Abgrenzung: Projekte aus „New project“ laufen als Nutzer fleet-agent (kein root, keine Geheimnisse des Boards).
  Netz ist auf dem Hauptserver nicht eingeschränkt.
- Ergebnis: Agent arbeitet auf eigenem Zweig, eine Person prüft und führt per „PR & Merge“ zusammen.
- „Needs you“: Fragen, Tests und Merges, die auf eine Person warten. Keine Freigabe vor Handlungen nach außen
  (außer Deploy). Keine Mail. Telegram nur Meldungen mit Knöpfen; der Telegram-Agent „Hermes“ läuft auch ohne Rückfrage.

## Installation (ops/install.sh)
- Nur Ubuntu 24.04 / Debian 12. Installiert Node, Caddy, mise, build-essential, Chromium, Claude Code, Codex,
  opencode; legt Nutzer fleet und fleet-agent an.
- **Ersetzt /etc/caddy/Caddyfile ganz** (alte Datei als .pre-fleet.<Zeit> gesichert). Kein Modus, der neben einer
  bestehenden Seite läuft. Auf unserem neuen Server wäre Neurolign danach nicht erreichbar, bis die Datei von Hand
  zusammengeführt ist.
- Absicherung (abwählbar mit --no-lockdown): ufw nur 22/80/443, SSH nur mit Schlüssel, automatische Updates,
  nächtliche Sicherung.
- Ohne Änderung ansehen: `--dry-run --render-to <ordner>` und `--print-config caddy|env|unit|sshd|ufw`.
- `--local`: ohne Caddy, Firewall, SSH, nur 127.0.0.1:3317.

## Passung zu uns
| Bedarf | Board |
|---|---|
| Drei Personen mit eigenem Zugang | deckt ab |
| Jede Person ihr eigenes Abo | teilweise: Abos ja, aber automatische Wahl, nicht an Personen gebunden |
| Nachvollziehbar, wer was mit welchem Abo geändert hat | teilweise: im Board je Lauf, nicht in Git-Commits |
| Überblick Agenten, Aufträge, was wartet | deckt ab (Crew, Queue, Needs you) |
| Neurolign und Rüdiger einbinden | nicht: laufen daneben, Caddy muss von Hand zusammengeführt werden |
| Freigabe vor Mails | nicht |
| Agenten nur mit Rückfrage | nicht: Agenten laufen ohne Rückfrage |
| Wenig Pflege für Jan | fraglich: sehr großer, schnell wachsender Code ohne Lizenz |

## Möglichkeiten
1. **Eigener kleiner Server nur fürs Board:** Skript läuft wie gedacht, Neurolign bleibt unberührt. Kostet einen
   weiteren Server.
2. **Auf dem neuen Server neben Neurolign:** erst nach dem Umschalten von Neurolign, vorher `--dry-run`, danach
   Caddyfile von Hand zusammenführen. RAM reicht (12 GB), aber Agenten ohne Rückfrage teilen sich den Server mit
   Neurolign und den Projektdaten.
3. **Als Mitglieder auf Vincents Board:** keine Installation, aber eure Abos und Daten liegen auf seinem Server.
4. **Ideen übernehmen** („Needs you“, Abo-Anzeige, Personenliste) in einer Seite von Neurolign.

## Fragen an Vincent
- Dürfen wir den Code nutzen und verändern (keine Lizenz im Repo)?
- Läuft das Board neben einer bestehenden Caddy-Seite, oder nur auf einem eigenen Server?
- Lassen sich Abos fest an Personen binden, und können Commits Person und Abo nennen?
- Lassen sich Agenten auch mit Rückfragen statt ohne betreiben?
- Wie verträgt sich das gemeinsame Nutzen von Abos mit den Bedingungen von Anthropic aus seiner Sicht?
