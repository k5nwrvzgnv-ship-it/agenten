# Grundeinrichtung neuer Server (Schritt 1 aus docs/plan-server-umzug.md)

## Stand 09.12.2026: erledigt bis auf Snapshot, Henri/Felix, DNS
- Erledigt und nach Neustart geprüft: Updates, Zeitzone Europe/Berlin, Name neurolign, Pakete (Caddy 2.6.2, git 2.43,
  Node 18.19, Python 3.12.3 mit venv), Swap 4 GB, Nutzer jan (sudo, Passwort nur für sudo), henri, felix, neurolign
  (Linger), SSH nur mit Schlüssel und ohne root (10-haerten.conf), ufw (SSH, 80, 443), automatische Updates an.
- Schlüssel: jan und neurolign haben Jans Mac-Schlüssel ~/.ssh/contabo_agents (Kommentar jan-mac->contabo-agents).
  Mac ~/.ssh/config: `neurolign-server` (User jan) und `neurolign-dienst` (User neurolign), beide IdentitiesOnly.
  Verwaltung vom Mac: `ssh -t neurolign-server 'sudo ...'`. root nur noch über die VNC-Konsole im Panel.
- Offen: Snapshot „grundeinrichtung“ im Panel; öffentliche Schlüssel von Henri und Felix eintragen (wie Schritt 6);
  TTL von neurolign (A und AAAA) bei INWX seit 09.12. auf 300; Probe-Adresse entfällt (docs/umzug-bestand.md).

Jan führt die Befehle als root aus, Claude hat keinen Zugang zum neuen Server. Jeder Block sagt, wo er läuft.
Neuer Server (Contabo-Panel, 09.12.2026): vmd216011, IPv4 77.216.234.154, IPv6 2a02:c207:3021:6011::1,
Ubuntu 24.04 (SSH-Kennung OpenSSH_9.6p1 Ubuntu-3ubuntu13), Standardbenutzer root, Auto Backup im Tarif aktiv,
noch keine Snapshots.

Wichtig gegen Aussperren: Die erste root-Sitzung bleibt offen, bis Schritt 7 getestet ist. Neue Anmeldungen immer in
einem zweiten Terminalfenster testen.

## 1. Erste Anmeldung (Mac, lokal)
```
ssh root@77.216.234.154
```
Mit dem Passwort aus der Contabo-Mail oder dem SSH-Schlüssel, den du beim Kauf angegeben hast.

## 2. System aktuell, Zeitzone, Name (Server, root)
```
apt update && apt full-upgrade -y
timedatectl set-timezone Europe/Berlin
hostnamectl set-hostname neurolign
```
Holt alle Updates, stellt deutsche Zeit ein (Logs und Zeitstempel), gibt dem Server einen Namen. Wenn danach
`/var/run/reboot-required` existiert: `reboot`, eine Minute warten, neu anmelden.

## 3. Pakete (Server, root)
```
apt install -y python3-venv git rsync caddy nodejs ufw unattended-upgrades curl libgl1
```
python3-venv für die .venv, git fürs Repo, rsync (bringt rrsync mit) für Abgleich und GPU-Board, caddy als
Webserver mit automatischem HTTPS (gleiche Quelle wie alter Server, Ubuntu-Paket 2.6.2), nodejs für die JS-Tests,
ufw als Firewall, unattended-upgrades für automatische Sicherheitsupdates. libgl1 braucht build123d (OCP) für Konstruktion
und Simulation (fehlte am 09.12. zuerst, nachinstalliert).

## 4. Swap 4 GB (Server, root)
```
fallocate -l 4G /swapfile && chmod 600 /swapfile && mkswap /swapfile && swapon /swapfile
echo '/swapfile none swap sw 0 0' >> /etc/fstab
swapon --show
```
Auslagerung auf die Platte, damit ein voller Speicher nicht sofort Dienste tötet (alter Server hat das auch).

## 5. Nutzer (Server, root)
```
for n in jan henri felix neurolign; do adduser --disabled-password --gecos "" $n; done
usermod -aG sudo jan
passwd jan
loginctl enable-linger neurolign
```
Vier Nutzer ohne Passwort-Anmeldung. jan darf mit sudo Verwalter sein, dafür braucht er ein Passwort (nur für
sudo, nicht für SSH; tippst du selbst). neurolign ist der Dienst-Nutzer für Neurolign und Rüdiger; Linger lässt
seine Dienste ohne Anmeldung laufen.

## 6. SSH-Schlüssel (Server, root)
Jans Mac-Schlüssel für jan und neurolign (neurolign braucht ihn für Tunnel und Abgleich vom Mac):
```
for n in jan neurolign; do install -d -m 700 -o $n -g $n /home/$n/.ssh; done
```
Dann den öffentlichen Schlüssel vom Mac (lokal: `cat ~/.ssh/id_ed25519.pub`, oder der Schlüssel, den agents-user
nutzt: `ssh -G agents-user | grep identityfile`) einfügen:
```
nano /home/jan/.ssh/authorized_keys
cp /home/jan/.ssh/authorized_keys /home/neurolign/.ssh/authorized_keys
for n in jan neurolign; do chown $n:$n /home/$n/.ssh/authorized_keys; chmod 600 /home/$n/.ssh/authorized_keys; done
```
Henri und Felix: je ihren öffentlichen Schlüssel (`*.pub`, nie den privaten) schicken lassen und ebenso in
/home/henri/.ssh/authorized_keys bzw. /home/felix/.ssh/authorized_keys eintragen (Ordner wie oben anlegen).
Die rrsync-Zeile fürs GPU-Board kommt erst in Schritt 3 des Umzugs.

## 7. Testen, dann SSH härten
Im zweiten Fenster (Mac, lokal):
```
ssh jan@77.216.234.154 'sudo -v && echo sudo ok'
ssh neurolign@77.216.234.154 'echo neurolign ok'
```
Erst wenn beides geht (Server, root):
```
cat > /etc/ssh/sshd_config.d/10-haerten.conf <<'EOF'
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin no
EOF
sshd -t && systemctl reload ssh
```
Nur noch Anmeldung mit Schlüssel, root nicht mehr direkt (Verwaltung über jan mit sudo). Die Datei heißt 10-..., damit
sie vor Contabos 50-cloud-init.conf gelesen wird (bei sshd gilt der erste Wert). `sshd -t` prüft vor dem Neuladen.
Danach im zweiten Fenster noch einmal `ssh jan@77.216.234.154` testen.

## 8. Firewall (Server, root)
```
ufw allow OpenSSH
ufw allow 80,443/tcp
ufw enable
ufw status
```
Offen nur SSH und Web (80 braucht Caddy für das HTTPS-Zertifikat). Neurolign (8796) und der Tunnel (8797) hören
nur auf 127.0.0.1 und bleiben zu.

## 9. Automatische Updates prüfen (Server, root)
```
cat /etc/apt/apt.conf.d/20auto-upgrades
```
Erwartet: zwei Zeilen mit "1". Sonst `dpkg-reconfigure -plow unattended-upgrades` und Ja wählen.

## 10. Mac-Eintrag (Mac, lokal)
In ~/.ssh/config ergänzen (agents-user bleibt bis zum Umschalten unverändert):
```
Host neurolign-server
  HostName 77.216.234.154
  User jan
```

## 11. Sicherung
Im Contabo-Panel einen Snapshot „grundeinrichtung“ anlegen (2 sind im Tarif). Auto Backup ist schon aktiv. Tägliche Sicherung von Labels und
Konten folgt mit Neurolign (Schritt 3).

## Für Schritt 3 jetzt schon (INWX, Browser)
A-Record für die Probe-Adresse anlegen, z. B. `neu.neurolign.meldro.de` -> 77.216.234.154 (dazu AAAA ->
2a02:c207:3021:6011::1), damit Caddy dort ein Zertifikat holen kann. TTL von neurolign.meldro.de auf 300 senken.
Prüfen (Mac oder Server): `dig +short neu.neurolign.meldro.de`

## Danach melden
Ausgabe von: `hostnamectl | head -3; free -h; swapon --show; ufw status; python3 --version; caddy version`
