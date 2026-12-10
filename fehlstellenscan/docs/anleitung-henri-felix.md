# Claude auf unserem Projektserver (für Henri und Felix)

Du arbeitest mit Claude direkt auf unserem gemeinsamen Server, mit deinem eigenen Claude-Abo.
Die grauen Kästen kopierst du ins Terminal (Mac: Programm „Terminal“) und drückst Enter.

## 1. Schlüssel anlegen (einmal)
Der Schlüssel ist dein Ausweis für den Server, statt eines Passworts.
```
ssh-keygen -t ed25519
```
Alle Fragen mit Enter bestätigen. Dann:
```
cat ~/.ssh/id_ed25519.pub
```
Die Zeile, die erscheint, schickst du Jan. Die ist ungefährlich, du kannst sie offen schicken.

Damit dein Rechner den Server unter dem Namen `neurolign` kennt (Felix schreibt `felix` statt `henri`):
```
printf 'Host neurolign\n  HostName 77.216.234.154\n  User henri\n' >> ~/.ssh/config
```

## 2. Einrichten (einmal, wenn Jan sagt, dass dein Zugang steht)
Auf den Server gehen und Claude installieren:
```
ssh neurolign
curl -fsSL https://claude.ai/install.sh | bash
exit
```
Wieder auf den Server, deinen Namen eintragen (damit man sieht, was von dir ist) und dir eine eigene Kopie des
Projekts holen:
```
ssh neurolign
git config --global user.name "Dein Name"
git config --global user.email "deine@mail"
git clone /srv/git/fehlstellenscan.git ~/fehlstellenscan
```
Claude starten:
```
cd ~/fehlstellenscan && claude
```
`/login` eingeben, den Link im Browser öffnen, mit deinem Claude-Konto anmelden, den Code zurück ins Terminal kopieren.

## 3. Jedes Mal
```
ssh neurolign
cd ~/fehlstellenscan && claude
```
Dann einfach mit Claude schreiben. Mit `exit` gehst du wieder vom Server runter.

Vorerst bleiben deine Änderungen in deiner eigenen Kopie. Wenn Claude fragt, ob es sie für alle hochladen
soll („push“), sag Nein, bis Jan Bescheid gibt.

---
Für Jan: Schlüssel eintragen (Mac-Terminal, bei Felix `henri` überall durch `felix` ersetzen)
```
ssh -t neurolign-server 'sudo install -d -m 700 -o henri -g henri /home/henri/.ssh && echo "HIER_DIE_ZEILE" | sudo tee -a /home/henri/.ssh/authorized_keys >/dev/null && sudo chown henri:henri /home/henri/.ssh/authorized_keys && sudo chmod 600 /home/henri/.ssh/authorized_keys'
```
