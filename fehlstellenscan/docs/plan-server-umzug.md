# Plan: Fehlstellen-Scan auf eigenen Server (Entwurf 09.12.2026)

## Entschieden (Jan 09.12.2026)
- Neuer Server, wieder Contabo, gemeinsam bezahlt: Cloud VPS 6 gekauft (6 vCPU, 12 GB RAM, 200 GB SSD, 2 Snapshots).
- Alles vom Fehlstellen-Scan zieht um, auch alle Fotos und Labels. Datenschutz ist kein Hindernis.
- Rüdiger (Gruppen-Bot) zieht mit (Jan 09.12.2026, ändert die frühere Entscheidung „bleibt“): Er gehört zum
  Projekt. Die Anbindung an Jans Zentrale fällt weg. Mails schreibt Rüdiger im Namen dessen, der den Auftrag gibt:
  Jans Einstellung bleibt (sein HNEE-Postfach ist verknüpft), Henri und Felix verknüpfen vorher ihr eigenes Postfach,
  sonst schreibt Rüdiger für sie keine Mail. Was dafür nötig ist: docs/umzug-bestand.md, Abschnitt 5.
- Jan richtet den Server ein (root).
- Claude: Jede Person nutzt ihr eigenes Abo, nichts läuft mehr über Jan. Nachvollziehbar sein soll, wer was
  geändert hat und mit welchem Abo.
- Code: fehlstellenscan wird aus dem agenten-Repo herausgelöst, eigenes neues Repo mit Verlauf, vorerst nur auf
  dem neuen Server. GitHub kann später dazukommen (Remote anlegen, pushen, Verlauf bleibt).
- Vorlabeln und KI-Sicht fallen weg (haben nichts gebracht). Claude nutzt jede Person im eigenen Claude-Code-Chat
  mit eigenem Abo. Ausnahme ist Rüdiger, der Claude als Dienst aufruft: vorerst über Jans Abo (ein Token per
  claude setup-token), je Lauf wird mitgeschrieben, wer gefragt hat (Jan 09.12.2026). Tokens je Person erst, wenn
  Jans Kontingent nicht reicht.

## Aufbau auf dem neuen Server (Vorschlag)
- Linux-Nutzer jan, henri, felix (SSH-Schlüssel, eigene Claude-Anmeldung, eigener Klon des Repos, eigene
  Git-Identität). Dazu ein Dienst-Nutzer neurolign, der den Dienst und die Daten hält.
- Nachvollziehbar: Jede Änderung ist ein Commit mit dem Namen der Person, die Claude-Zeile im Commit nennt das
  Abo. Der Dienst läuft aus einer eigenen Kopie, die nur aus dem Repo aktualisiert wird.
- Labels tragen schon heute den Namen aus der Anmeldung (a, g, labels/*.verlauf.jsonl).
- Ausfallmeldungen: bisher ausfall@ über die Zentrale (agentkit). Neu: kleiner eigener Telegram-Bot, der nur in die
  Gruppe meldet.
- agentkit: Neurolign braucht es nicht (nur Python-Bordmittel). Was sonst noch daran hängt, beim Herauslösen prüfen.

## Was umzieht
- Neurolign (aufnahme/server.py --server, 127.0.0.1:8796 hinter Caddy, neurolign.meldro.de): data/neurolign 8,8 GB.
- Übrige Daten: laeufe, export, datensaetze, annotationen, proben u. a., rund 2 GB.
- Mac-Skripte (mac/*.sh, SERVER=agents-user): Tunnel fürs Training, Abgleich, Werkbank auf den neuen Server.

## Reihenfolge
0. Bestandsaufnahme: docs/prompt-umzug-bestand.md in frischem Chat, Ergebnis docs/umzug-bestand.md.
1. Grundeinrichtung (Server ist gekauft): Nutzer, SSH-Schlüssel, Firewall, automatische Updates, Swap, Caddy,
   Sicherung. Befehle mit Erklärung für Jan.
2. Repo herauslösen (Verlauf nur von fehlstellenscan/), neues Repo anlegen.
3. Neurolign parallel unter Probe-Adresse aufbauen, Daten kopieren, prüfen.
4. Umschalten: kurze Labelpause, letzter Abgleich, DNS neurolign.meldro.de auf neue IP, Mac-Skripte und Tunnel.
5. Übrige Daten, Auswertung.
6. Alten Teil abschalten, auch Rüdiger (erst wenn er drüben läuft: ein Bot-Token darf nur an einer Stelle abfragen). Daten auf dem alten Server erst nach Jans Okay löschen. Haupt-CLAUDE.md
   und STATUS.md des Hauptordners anpassen (Chat im Hauptordner).
