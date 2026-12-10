# Repo herauslösen (Schritt 2 aus docs/plan-server-umzug.md)

## Stand 09.12.2026
- Herausgelöst mit `git subtree split --prefix=fehlstellenscan` in einem Klon im Scratchpad (das agenten-Repo
  bleibt unberührt, kein Zweig angelegt). Ergebnis: 219 Commits (alle, die fehlstellenscan/ berühren), 365 Dateien,
  Inhalt gleich dem Stand b056a2d. Zweig main, letzter Commit 71b9e95. Autor überall Jan Kleinke, Claude-Zeilen
  bleiben erhalten.
- Bündel (eine Datei mit dem ganzen Verlauf, 13 MB): data/umzug/fehlstellenscan.bundle auf dem alten Server.
- Nicht drin: alles Uncommittete der anderen Chats (Stand 09.12.: simulation/, labeln.js, gruppe.py, Tests, neue
  docs/). Nachziehen siehe unten.

- Drüben angelegt (09.12.): Gruppe projekt (jan, henri, felix, neurolign), /srv/git/fehlstellenscan.git mit 219
  Commits, Klon ~/fehlstellenscan bei jan (71b9e95), Git-Identität jan wie im alten Repo.

## Aufbau auf dem neuen Server
- /srv/git/fehlstellenscan.git: gemeinsames Repo (bare, nur Verlauf, keine Arbeitsdateien), Gruppe projekt
  (jan, henri, felix, neurolign), alle in der Gruppe dürfen pushen.
- ~/fehlstellenscan je Person: eigener Klon zum Arbeiten (eigene Git-Identität, eigener Claude-Chat).
- /home/neurolign/fehlstellenscan: Kopie für die Dienste, nur per git pull aktualisiert (Schritt 3).

## Befehle (Mac, lokal; jede Zeile meldet sich neu an, daher gilt die neue Gruppe sofort)
1. Gruppe und Ordner:
   ```
   ssh -t neurolign-server 'sudo groupadd projekt && for n in jan henri felix neurolign; do sudo usermod -aG projekt $n; done && sudo install -d -o jan -g projekt -m 2775 /srv/git'
   ```
2. Bündel vom alten zum neuen Server (über den Mac, 13 MB):
   ```
   scp agents-user:agenten/fehlstellenscan/data/umzug/fehlstellenscan.bundle /tmp/ && scp /tmp/fehlstellenscan.bundle neurolign-server:/tmp/
   ```
3. Gemeinsames Repo anlegen und füllen:
   ```
   ssh neurolign-server 'git init -q --bare --shared=group -b main /srv/git/fehlstellenscan.git && git -C /srv/git/fehlstellenscan.git fetch -q /tmp/fehlstellenscan.bundle main:main && git -C /srv/git/fehlstellenscan.git log --oneline | wc -l'
   ```
   Erwartet: 219.
4. Eigener Klon für Jan und Git-Identität (Name und Mail selbst eintragen):
   ```
   ssh neurolign-server 'git clone -q /srv/git/fehlstellenscan.git ~/fehlstellenscan && git -C ~/fehlstellenscan log -1 --oneline'
   ```
   ```
   ssh neurolign-server 'git config --global user.name "Jan Kleinke" && git config --global user.email "DEINE_MAIL"'
   ```
5. Aufräumen: `ssh neurolign-server 'rm /tmp/fehlstellenscan.bundle'` und auf dem Mac `rm /tmp/fehlstellenscan.bundle`.

## Nachziehen vor dem Umschalten
Bis zum Umschalten wird hier weiter committet. subtree split ist wiederholbar und ergibt für den alten Verlauf
dieselben Commits. Vor dem Umschalten: hier neu klonen, split, Bündel bauen, drüben `git fetch bündel main` und
fast-forward. Das geht glatt nur, solange drüben noch niemand committet; bis zum Umschalten also nur hier
committen, danach nur noch drüben.
