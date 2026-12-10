# Vincents Board auf dem neuen Server

## Stand 10.12.2026: installiert, läuft unter https://board.meldro.de
- Installiert mit `install.sh --no-lockdown --yes` (erster Lauf mit Fragen hing bei GitHub, abgebrochen).
  Board-Code /home/fleet/fleet (25b51df), Dienst `fleet` auf 127.0.0.1:3307, Daten /home/fleet/fleet/data.
- Adresse: `sudo fleet address board.meldro.de`. DNS bei INWX: board und *.board, A 77.216.234.154 und
  AAAA 2a02:c207:3021:6011::1, TTL 300. Zertifikat Let's Encrypt. Vorschauen: <name>.<projekt>.board.meldro.de.
  Achtung: *.meldro.de (A 185.181.104.242, TTL 3600) fängt unbekannte Namen ab; neue Namen erst anlegen, dann aufrufen.
- Jan angemeldet (Passkey für board.meldro.de, Avatar). GitHub, erstes Projekt, Extras übersprungen.
- Caddy: /etc/caddy/Caddyfile = Board-Blöcke von fleet plus angehängter Neurolign-Block (Zeilen 27-35 aus
  Caddyfile.pre-fleet.20261210151039). Die Installation hatte den Neurolign-Block zuerst entfernt (Neurolign war
  rund 15 Minuten nicht erreichbar), seither wieder da. Nach jedem `fleet address` oder `install.sh` wieder anhängen:
  `sed -n 27,35p /etc/caddy/Caddyfile.pre-fleet.20261210151039 | sudo tee -a /etc/caddy/Caddyfile`, validate, reload.
- Neurolign läuft unverändert. Alle Home-Ordner drwxr-x---, fleet-agent nur in Gruppen fleet-agent und fleet, kommt
  also nicht an /home/neurolign. RAM nach Installation rund 0,9 GB belegt.

## Einrichtung 10.12.2026 (mit Jan)
- Board-Name „enginirs“ (Jan). Jans Claude-Abo (Pro) ist unter Accounts angemeldet.
- Henri und Felix eingeladen (People & access; Henri seit 10.12. Admin wie Jan, Jans Wunsch), Link 7 Tage, ganzes Board, Rechte „Custom“ = Contributor plus
  „Merge, ship and deploy“ und „Agent accounts“ (eigenes Abo anmelden; erlaubt aber auch, andere Abos zu sperren oder
  zu entfernen). Aus: Project/Board settings, Everyone's usage, Machines, Terminals. Zum Link gehört ein Access code
  (fünf Fehlversuche machen den Link ungültig). Jan hat beides selbst verschickt. Verloren: „New link“ bei der Person.
- Projekt „Fehlstellen-Scan“ (Kurzname fehlstellen-scan, Vorlage „Other“, keine Module) aus „Any git URL“
  `/srv/git/fehlstellenscan.git`, Zweig main, ohne GitHub. Klon /home/fleet/work/projects/fehlstellen-scan/main.
  Toolchain & checks: Install `python3 -m venv .venv && .venv/bin/pip install -q -r requirements.txt`,
  Check test `.venv/bin/python -m unittest discover -s tests -t .` (Server kennt nur python3). Läuft als fleet-agent.
- Schreibrecht: fleet und fleet-agent in Gruppe projekt (gibt nur /srv/git), danach fleet neu gestartet.
  Sperre für main: /srv/git/fehlstellenscan.git/hooks/pre-receive lehnt Löschen und Überschreiben von main ab,
  Agenten-Zweige frei. Mit gedachten Pushes geprüft. Schützt vor Fehlern beim Pushen, nicht vor Absicht (Gruppe
  projekt hat Schreibrecht auf die Repo-Dateien). Entfernen: Datei löschen. Ob das Board beim Mergen nur anhängt,
  ist nicht geprüft; scheitert ein Merge an der Sperre, steht das in der Fehlermeldung.
- Plugins (ganzes Board): Trading, Ideas, 3D Lab, Compute, Google Drive aus (Vorgabe). Telegram, Hermes, Coordinator
  an, aber ohne Bot wirkungslos (Telegram später).
- Abos: Das Board kann Abos nur auf Projekte beschränken, nicht auf Personen. Henri und Felix melden ihr Abo selbst
  an; mit einem gemeinsamen Projekt kann ein Lauf von Henri über Jans Abo gehen. Je Lauf zeigt das Board Person und Abo.
- Offen: .venv/ steht nicht in der .gitignore des Repos (Agenten könnten sie committen), als erste Board-Aufgabe
  ergänzen. Erster Lauf auf main (10.12.): Install grün (1,5 min), Tests 592 in 4,3 min, 4 Fehler beim Laden
  (agentkit fehlt im Repo: test_gruppe_logik, test_umgebung, test_kisicht u. a.). Das Board merkt sich das als
  Ausgangslage, Agenten werden nur an neuen Fehlern gemessen.

# Plan (umgesetzt 10.12.2026)

Entschieden (Jan 10.12.2026): Das Board kommt auf den neuen Projektserver (77.216.234.154), neben Neurolign. Kein
eigener Server. Vincents Okay liegt vor, der Code ist von seinem Spiel bereinigt. Bestand: docs/hoodscape-bestand.md.

## Was die Installation auf dem Server ändert
- Pakete: Node 22 (ersetzt Node 18, Neurolign braucht Node nur für Tests), Caddy aus Caddys eigener Quelle (neuer
  als 2.6.2), tmux, mise, build-essential, headless Chromium, Claude Code, Codex, opencode.
- Nutzer `fleet` (Board, /home/fleet) und `fleet-agent` (Agenten). Dienst `fleet` auf 127.0.0.1:3307.
- **/etc/caddy/Caddyfile wird ganz neu geschrieben** (alte Datei bleibt als Caddyfile.pre-fleet.<Zeit>). Heute steht
  dort noch kein Neurolign-Block (Neurolign ist drüben noch nicht umgeschaltet), es geht also nichts verloren.
- Mit `--no-lockdown` bleiben Firewall, SSH, automatische Updates und Sicherung wie in der Grundeinrichtung. Wichtig:
  ohne diese Option schriebe das Skript /etc/ssh/sshd_config.d/10-fleet.conf mit root-Anmeldung per Schlüssel; die
  Datei würde vor unserer 10-haerten.conf gelesen und deren „kein root“ aushebeln.

## Ablauf (alle Befehle im Mac-Terminal)
0. Vorher: Snapshot im Contabo-Panel (Rückweg, falls etwas schiefgeht).
1. Skript holen und ansehen, was es für Caddy und die Adresse schreiben würde (ohne root, ändert nichts):
   `ssh neurolign-server 'mkdir -p ~/fleet-install && cd ~/fleet-install && curl -fsSL <Freigabelink>/install.sh -o install.sh && bash install.sh --print-config address && bash install.sh --print-config caddy'`
2. Installieren (fragt sudo-Passwort von jan, dann acht Schritte im Terminal):
   `ssh -t neurolign-server 'cd ~/fleet-install && sudo bash install.sh --no-lockdown'`
   Antworten: Adresse Vorgabe lassen (https://77-216-234-154.sslip.io, später änderbar mit `fleet address`), Name
   und Passwort für Jan, Authenticator-App, Wiederherstellungscodes sicher ablegen (werden nur einmal gezeigt),
   Claude mit Jans eigenem Abo anmelden, Codex, GitHub, erstes Projekt und Telegram überspringen.
   Am Ende: Adresse, Einmal-Passkey-Link und QR-Code.
3. Prüfen:
   `ssh neurolign-server 'systemctl is-active fleet caddy; free -h | head -2; ls -ld /home/*'`
   `ssh neurolign-dienst 'systemctl --user is-active fehlstellenscan-neurolign'`
   /home/neurolign muss drwxr-x--- zeigen, dann kommen die Agenten (fleet-agent) nicht an Fotos und .env.
4. Im Board: Henri und Felix einladen (Accounts), jede Person meldet ihr eigenes Claude-Abo an.
5. Später, eigener Schritt: Projekt Fehlstellen-Scan im Board anlegen (wie es an /srv/git/fehlstellenscan.git
   kommt, klären wir dann).

## Caddy beim Umschalten von Neurolign
- docs/umzug-neurolign.md Schritt 5 gilt weiter: Neurolign-Block unten an die Caddyfile anhängen, dann
  `caddy validate` und reload.
- Das Board schreibt die Caddyfile neu bei jedem erneuten `install.sh` und bei `fleet address`. Danach den
  Neurolign-Block wieder anhängen (er steht in der .pre-fleet-Kopie). Bitte an Vincent: eine Zeile
  `import /etc/caddy/sites/*.caddy` in die erzeugte Caddyfile, dann wäre das dauerhaft gelöst.

## Was bleibt, wie es ist
- Agenten im Board laufen ohne Rückfrage (Vorgabe des Boards), als fleet-agent ohne root.
- Rüdiger und Neurolign laufen daneben weiter wie geplant, das Board ersetzt sie nicht.
