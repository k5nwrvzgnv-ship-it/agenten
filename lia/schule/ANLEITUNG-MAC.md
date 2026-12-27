# Lias Mac einrichten (rund 15 Minuten)

Danach öffnet Lia die Claude-App, klickt auf ihren Ordner und schreibt los. Der Ordner liegt auf dem Server unter
`/home/agent/Lia` und ist fertig. Alle Befehle hier tippst du auf **Lias** Mac, im Programm Terminal.

## 1. Claude-App
1. Laden: https://claude.ai/claude-code/desktop-download?platform=mac (läuft auf jedem neueren Mac). Ist die App schon da,
   oben im Menü „Claude“ nach Updates suchen.
2. Anmelden mit dem Abo, das Lia nutzen soll. Am besten nicht das, über das die Agenten auf dem Server laufen, sonst
   teilen sich beide ein Kontingent.

## 2. Schlüssel anlegen
Der Schlüssel ist Lias Ausweis für den Server. Diese eine Zeile legt ihn an, trägt den Server unter dem Namen
`schule` ein und kopiert den öffentlichen Teil in die Zwischenablage:

```text
mkdir -p ~/.ssh && ssh-keygen -q -t ed25519 -N "" -C lia-mac -f ~/.ssh/schule && printf '\nHost schule\n  HostName 84.247.188.205\n  User agent\n  IdentityFile ~/.ssh/schule\n  IdentitiesOnly yes\n  ServerAliveInterval 30\n' >> ~/.ssh/config && chmod 600 ~/.ssh/config && pbcopy < ~/.ssh/schule.pub && echo "Kopiert, jetzt an Jan schicken"
```

Fragt es „Overwrite?“, gibt es den Schlüssel schon: `n` tippen und nur `pbcopy < ~/.ssh/schule.pub` ausführen.

## 3. Schlüssel auf dem Server eintragen
Die kopierte Zeile (beginnt mit `ssh-ed25519`, endet auf `lia-mac`) dir selbst schicken, zum Beispiel per iMessage. Dann entweder
im Claude-Chat des Ordners `lia` einfügen mit „trag Lias Schlüssel ein“, oder auf **deinem** Mac:

```text
ssh agents-user '~/agenten/lia/schule/schluessel.sh "HIER DIE ZEILE"'
```

## 4. Verbindung prüfen
Wieder auf Lias Mac:

```text
ssh schule ls Lia
```

Beim ersten Mal fragt der Mac, ob er dem Server trauen soll. Dort muss stehen:
`SHA256:zmNSF4Be4xFZpL9kplBW6x0idy+phwhBATAcfRhTo44`. Dann `yes` tippen. Es erscheinen „Darstellendes Spiel“, „Ethik“ usw.

## 5. In der App verbinden
Die Knöpfe heißen in der englischen App so:
1. Oben auf **Code**.
2. Beim Eingabefeld die Auswahl, wo Claude läuft (**Runs on** oder **Environment**), dort **Add SSH connection**. Steht es nicht da,
   erst **Other machines** öffnen.
3. Bei **SSH host** nur `schule` eintragen, **Test connection**, dann **Add SSH connection**.
4. Als Ordner **Lia** wählen (liegt direkt in `/home/agent`), **Select folder**.
5. Auf die Frage, ob dem Ordner vertraut wird: **Trust workspace**. Ohne das fragt Claude bei jedem Schritt nach.
6. Unter dem Eingabefeld den Modus auf **Auto** stellen und Opus wählen.

Die erste Verbindung dauert etwas länger, weil sich Claude Code auf dem Server einrichtet. Eine Anmeldung auf dem Server
braucht es nicht, das macht die App.

## 6. Ausprobieren, Lia tippt selbst
1. „Woran arbeiten wir gerade in der 8.?“ Claude nennt die Reihe „Recht und Gerechtigkeit“.
2. „Mach mir ein kurzes Arbeitsblatt zum Einstieg in …“ Nach etwa einer halben Minute kommt eine Skizze, nach drei bis vier
   Minuten die Datei. Dazwischen kann sie Wünsche nachschieben.
3. Eine eigene Word-Datei ins Eingabefeld ziehen: „Aufgabe 2 einfacher“. Es entsteht eine neue Fassung, ihr Original bleibt.

## Gut zu wissen für Lia
- Für jedes Thema ein neuer Chat im Ordner Lia. Was entschieden ist, merkt sich Claude in der Reihe, nicht im Chat.
- „Merk dir das“ genügt, dann steht es in ihren Regeln und gilt ab dem nächsten Chat.
- Theater, Recherche, Arbeitsblätter und Word-Änderungen erkennt Claude von selbst, Befehle braucht sie nicht.

## Wenn etwas klemmt
| Was passiert | Was hilft |
|---|---|
| `Permission denied (publickey)` | Schritt 3 fehlt oder die Zeile wurde nur halb kopiert |
| App findet `schule` nicht | App ganz beenden und neu öffnen, dann Schritt 4 noch einmal im Terminal |
| Claude fragt ständig um Erlaubnis | Modus steht nicht auf Auto, oder dem Ordner wurde nicht vertraut |
| Kontingent aufgebraucht | Abo ist dasselbe wie das der Agenten, in der App mit dem anderen anmelden |
| Mac verloren oder ersetzt | Zeile mit `lia-mac` aus `~/.ssh/authorized_keys` auf dem Server löschen |
