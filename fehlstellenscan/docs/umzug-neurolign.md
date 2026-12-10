# Neurolign auf dem neuen Server (Schritte 3 und 4 aus docs/plan-server-umzug.md)

## Stand 09.12.2026: drüben läuft Neurolign, noch ohne Caddy und DNS
- Zugang alter -> neuer Server: Schlüssel ~/.ssh/umzug_alt_neu (agent, alter Server), Kurzname `neurolign-neu`
  (User neurolign). Nach dem Umzug drüben aus ~neurolign/.ssh/authorized_keys und hier aus ~/.ssh/config entfernen.
- Code: /home/neurolign/fehlstellenscan, Klon von /srv/git/fehlstellenscan.git (71b9e95). neurolign hat
  safe.directory für das gemeinsame Repo (Repo gehört jan).
- .venv: requirements.txt, gleiche Versionen wie alt. System braucht libgl1 (build123d/OCP).
- .env: nur NEUROLIGN_PASSWORT_JAN/_HENRI/_FELIX, NEUROLIGN_TUNNEL_SCHLUESSEL (chmod 600).
- Daten: 9,9 GB per rsync -aH (ohne ki-sicht, vorlabel-claude, neurolign-probe, besprechungen, gruppe, umzug,
  alte Caddy-Dateien). Aufnahmen: 5137 Dateien, 42 Balken, gleich wie alt. konten.json und sitzungen.json mit.
- Dienst: ~neurolign/.config/systemd/user/fehlstellenscan-neurolign.service (%h-Pfade, --anmeldung, 127.0.0.1:8796,
  MemoryMax=768M, ohne OnFailure), enabled und aktiv. Antworten ohne Anmeldung gleich wie alt (/, /anmelden,
  /labeln, /galerie, /api/*). Anmeldung selbst nur nach dem Umschalten prüfbar (Herkunft https://neurolign.meldro.de).
- Tests drüben: 587, rot nur die 4 mit agentkit (test_gruppe_logik, test_kisicht, test_umgebung, test_fertig).
- KI-Sicht und Vorlabeln stecken noch im Code; Claude ist drüben nicht installiert, ein Klick auf KI-Sicht schlägt fehl.

## Umschalten (Schritt 4), Ablauf
09.12.2026 zweimal abgebrochen: INWX-Oberfläche meldete beim Speichern „The API is temporarily not available“, alt
läuft wieder. Nächstes Mal den DNS zuerst speichern (erst wenn das klappt, alt anhalten und abgleichen), dann sind
höchstens ein paar Minuten doppelt; in der Zeit nicht labeln.
1. Labelpause in der Gruppe ankündigen (rund 20 Minuten).
2. Alt anhalten (alter Server, agent): `systemctl --user stop fehlstellenscan-neurolign`
3. Letzter Abgleich (alter Server -> neurolign-neu), dieselben Ausschlüsse wie oben, für data/neurolign/ mit
   --delete (Papierkorb und gelöschte Fotos), übrige Ordner ohne --delete.
4. Code nachziehen: offene Änderungen der anderen Chats hier committen lassen, split wiederholen
   (docs/umzug-repo.md), drüben fetch und `git pull` bei neurolign, Dienst neu starten.
5. Caddy drüben (Jan, sudo; ist das Board installiert, unten an dessen Caddyfile anhängen, siehe
   docs/hoodscape-installation.md): Block für neurolign.meldro.de wie alt (request_body 50MB, HSTS,
   reverse_proxy 127.0.0.1:8796 mit header_up -X-Nutzer) in /etc/caddy/Caddyfile, `sudo systemctl reload caddy`.
6. DNS bei INWX: neurolign A -> 77.216.234.154, AAAA -> 2a02:c207:3021:6011::1 (TTL schon 300).
7. Prüfen: `curl -sI https://neurolign.meldro.de/anmelden` (Zertifikat, 200), Anmeldung mit Passwort und Passkey
   durch Jan, dann Henri und Felix.
8. Alt abschalten: `systemctl --user disable --now fehlstellenscan-neurolign` (Daten bleiben bis Jans Okay).
9. Danach: Mac (mac/*.sh: SERVER und Fernpfade, Tunnel -R 8797 auf neurolign-dienst, launchd neu starten),
   GPU-Board (rrsync-Zeile bei neurolign für data/export, known_hosts), Caddy-Block alt entfernen.
Zurück, falls etwas schiefgeht: DNS wieder auf die alten Adressen, alten Dienst starten.
