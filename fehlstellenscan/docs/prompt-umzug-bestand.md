Fehlstellen-Scan: Bestandsaufnahme für den Server-Umzug (nur lesen)

Ziel: Alles zusammentragen, was der Umzug des Fehlstellen-Scans auf den neuen Server braucht, als eine Datei
docs/umzug-bestand.md. Der Umzugs-Chat arbeitet danach nur mit dieser Datei und docs/plan-server-umzug.md.
Erst docs/plan-server-umzug.md lesen (Entscheidungen von Jan, Reihenfolge). Neuer Server: Contabo Cloud VPS 6
(6 vCPU, 12 GB RAM, 200 GB SSD), noch leer.

Regeln für diesen Chat
- Nur lesen. Einzige Datei, die du schreibst: docs/umzug-bestand.md. Kein Code ändern, nichts löschen, keine Dienste
  anfassen, nichts auf dem neuen Server, nicht committen (Sammel-Commit am Ende des Umzugs), kein pruefen.sh.
- Keine Geheimnisse in die Datei oder den Chat: aus .env nur Schlüsselnamen, nie Werte, auch keine Hashes oder Tokens.
- Kontext sparen (CLAUDE.md dieses Ordners): grep -n, Ausschnitte, Ausgaben mit | head. Breite Suchen über viele
  Dateien in einem Subagenten, der nur das Ergebnis zurückgibt.
- Nichts erfinden. Was du nicht prüfen kannst (z. B. Mac, root-Dateien, DNS-Anbieter), als „offen, Jan prüft“ führen,
  mit dem genauen Befehl, den Jan ausführen soll, und ob lokal (Mac) oder auf dem Server.

Was du heraussuchst

1. Dienste und Zeitsteuerung
   - Alle systemd-User-Units, Timer, ausfall@-Verknüpfungen, crontab-Einträge, die fehlstellenscan betreffen
     (~/.config/systemd/user, systemd/ im Ordner, systemctl --user list-units/list-timers, crontab -l).
   - Je Unit: zieht um / bleibt (Rüdiger fehlstellenscan-gruppe bleibt) / fällt weg. Ports und Speichergrenzen.

2. Web und Netz
   - Caddy: der Block für neurolign.meldro.de in /etc/caddy/Caddyfile (lesbar?) und data/caddy-neurolign.txt, weitere
     Blöcke, die fehlstellenscan betreffen. Grenzen (request_body), Kopfzeilen.
   - DNS: dig +short neurolign.meldro.de, weitere Namen unter meldro.de, die auf diesen Server zeigen und
     fehlstellenscan betreffen. Wer DNS verwaltet, weiß Jan.
   - SSH von außen auf diesen Server für fehlstellenscan: ~/.ssh/authorized_keys (nur Kommentar und Optionen wie
     command=, permitlisten=, keine Schlüssel), wer welchen Schlüssel nutzt (Mac-Tunnel ssh -R 8797, GPU-Agent mit
     agent@neurolign.meldro.de:gewichte/ aus docs/prompt-gpu-*.md, Abgleich, Werkbank). Liegen Ziele außerhalb des
     Ordners (z. B. ~/gewichte)? sshd-Einstellungen, die der Tunnel braucht (AllowTcpForwarding, GatewayPorts),
     soweit ohne root lesbar.

3. Code und Abhängigkeiten
   - Fest verdrahtete Pfade und Namen im Ordner: /home/agent, ~/agenten, agents-user, agent@, meldro.de, Ports 8796,
     8797, 8766, WURZEL/HIER-Konstanten, ../shared. Liste mit Datei:Zeile, gruppiert nach Thema.
   - Alle Importe aus agentkit und shared/ je Datei. Was davon braucht der Teil, der umzieht (ohne gruppe*.py,
     ohne Vorlabeln/KI-Sicht)? Welche agentkit-Module müssten mit ins neue Repo?
   - Python-Version, .venv: requirements.txt gegen pip freeze (Abweichungen). Systempakete, die gebraucht werden
     (python3-venv, caddy, git, rsync, Bibliotheken für opencv-headless und pillow-heif), soweit erkennbar.
   - Tests: welche Testdateien gehören zum umziehenden Teil, welche brauchen agentkit oder shared, wie sie heute in
     pruefen.sh und shared/pruefung/auswahl.py eingetragen sind.

4. Was wegfällt (Vorlabeln und KI-Sicht, Jan 09.12.2026)
   - Alle Dateien, Funktionen, Wege (/api/...), Knöpfe und Daten dazu: vorlabel_claude.py, aufnahme/kisicht.py,
     data/vorlabel-claude, data/neurolign/ki-sicht, Stellen in server.py und den Seiten. Nur auflisten, nicht entfernen.
     Was bricht, wenn sie fehlen?

5. Rüdiger bleibt hier
   - Was liest und schreibt gruppe.py / gruppe_logik.py aus fehlstellenscan (lese_ordner_karte, docs/, data/gruppe,
     data/besprechungen, Konstruktion, Modelle)? Was fehlt Rüdiger, wenn der Ordner hier später nicht mehr gepflegt
     wird? Vorschläge, wie er an die Unterlagen kommt (z. B. Klon des neuen Repos hier, regelmäßig gezogen), mit
     Vor- und Nachteilen, ohne zu entscheiden.

6. Daten
   - data/: Größe je Unterordner, Einordnung zieht um / bleibt / fällt weg / unklar. Symlinks und Hardlinks, Dateien
     außerhalb von data/, die zur Laufzeit entstehen (logs/, lauf.lock, Sicherungen).
   - data/neurolign: aufnahmen, zugang (Passkeys, Sitzungen), Sicherungen. Was muss beim Umschalten zuletzt
     abgeglichen werden?

7. Zugangsdaten
   - .env: Schlüsselnamen mit Einordnung zieht um / bleibt bei Rüdiger. Wo wird jeder Schlüssel gelesen (Datei:Zeile)?
   - Weitere Geheimnisse außerhalb .env (Schlüsseldateien, Tunnel-Schlüssel, Caddy-Hashes), nur Ort und Zweck.

8. Git-Verlauf für das neue Repo
   - Anzahl Commits, die fehlstellenscan/ berühren; wie viele davon auch andere Pfade berühren (Beispiele).
   - Große Dateien im Verlauf von fehlstellenscan/ (git rev-list --objects mit Größe, die größten 20).
   - Geheimnisse oder Privates im Verlauf von fehlstellenscan/: .env, Tokens, Passwörter, Telegram-IDs, Mailinhalte,
     Jans HNEE-Daten, Hinweise auf uni/ oder lia/. Nur Fundstelle (Commit, Pfad), nicht den Inhalt.
   - Aktuell uncommittete Änderungen und unversionierte Dateien in fehlstellenscan/ (git status), damit sie vor dem
     Herauslösen von ihren Chats committet oder bewusst liegen gelassen werden.
   - Ist git filter-repo verfügbar? Sonst Alternative (git subtree split) nennen.

9. Verweise im Hauptordner (bleiben erstmal, werden nach dem Umzug aufgeräumt)
   - Wo im übrigen Repo fehlstellenscan vorkommt: CLAUDE.md, pruefen.sh, shared/einstellungen.toml,
     shared/telegram/logik.py, shared/leitstand, shared/pruefung, githooks. Nur Liste mit Datei:Zeile.

10. Mac-Seite (Jan prüft)
   - Aus mac/*.sh und docs: was auf dem Mac auf diesen Server zeigt (launchd de.meldro.neurolign, Host agents-user in
     ~/.ssh/config, Abgleich, Werkbank). Liste der Stellen, die Jan nach dem Umzug ändern muss, mit Befehlen zum
     Nachsehen auf dem Mac.

Form von docs/umzug-bestand.md
- Oben fünf Zeilen Zusammenfassung: was zieht um, was bleibt, was fällt weg, größte Risiken.
- Dann je Abschnitt oben eine knappe Liste (Datei:Zeile, Größe, Einordnung). Keine Verlaufsgeschichten.
- Am Ende: „Jan muss liefern oder prüfen“ (nummeriert, je mit Befehl und Ort) und „Offene Entscheidungen“.
- Unter 30 KB.

Zum Schluss im Chat: drei bis fünf Sätze, was die wichtigsten Funde sind, und eine Zeile in STATUS.md unter Aktuell
ergänzen (bestehende Zeile Server-Umzug ersetzen, nicht anhängen).
