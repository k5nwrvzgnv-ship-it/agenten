#!/usr/bin/env bash
# Richtet Lias eigenen Benutzer mit ihrem Schulordner ein. Als root, einmal, erst nach Jans Okay:
#   bash /home/agent/agenten/lia/schule/einrichten.sh "ssh-ed25519 AAAA… lia"
# Das Argument ist der öffentliche SSH-Schlüssel von Lias Rechner (die Datei mit .pub, nie die ohne).
# Wiederholbar: Was es schon gibt, bleibt. Lias vorhandener Schulordner wird nie überschrieben.
set -euo pipefail

SCHLUESSEL=${1:-}
QUELLE=/home/agent/agenten/lia/schule
ZIEL=/home/lia/Schule
SICHERUNG=/var/backups/lia-schule

[ "$(id -u)" = 0 ] || { echo "Bitte als root ausführen."; exit 1; }
case "$SCHLUESSEL" in
  ssh-ed25519\ *|ssh-rsa\ *|ecdsa-sha2-*\ *) ;;
  *) echo "Es fehlt der öffentliche SSH-Schlüssel von Lias Rechner (beginnt mit ssh-ed25519)."; exit 1 ;;
esac

echo "1/6 Benutzer lia (ohne Passwort, ohne sudo)"
id lia >/dev/null 2>&1 || adduser --disabled-password --gecos "Lia" lia
chmod 700 /home/lia
install -d -m 700 -o lia -g lia /home/lia/.ssh
touch /home/lia/.ssh/authorized_keys
grep -qxF "$SCHLUESSEL" /home/lia/.ssh/authorized_keys || echo "$SCHLUESSEL" >> /home/lia/.ssh/authorized_keys
chown lia:lia /home/lia/.ssh/authorized_keys
chmod 600 /home/lia/.ssh/authorized_keys

echo "2/6 Speichergrenze: Lias Sitzungen können die übrigen Dienste nicht verdrängen"
SCHEIBE=/etc/systemd/system/user-$(id -u lia).slice.d
mkdir -p "$SCHEIBE"
printf '[Slice]\nMemoryMax=2500M\n' > "$SCHEIBE/speicher.conf"
systemctl daemon-reload

echo "3/6 Schulordner"
if [ -e "$ZIEL" ]; then
  echo "    $ZIEL gibt es schon, bleibt unverändert."
else
  runuser -u agent -- mkdir -p "$QUELLE/data"
  PAKET=$(runuser -u agent -- mktemp -d "$QUELLE/data/paket.XXXXXX")
  runuser -u agent -- python3 "$QUELLE/aufbauen.py" "$PAKET/Schule"
  cp -a "$PAKET/Schule" "$ZIEL.neu"
  chown -R lia:lia "$ZIEL.neu"
  mv "$ZIEL.neu" "$ZIEL"
  rm -rf "$PAKET"
fi

echo "4/6 Pakete für das Werkzeug"
[ -x "$ZIEL/werkzeug/.venv/bin/python" ] || runuser -u lia -- python3 -m venv "$ZIEL/werkzeug/.venv"
runuser -u lia -- "$ZIEL/werkzeug/.venv/bin/pip" install -q -r "$ZIEL/werkzeug/requirements.txt"
(cd "$ZIEL" && runuser -u lia -- ./werkzeug/schule suchen Merksatz > /dev/null)

echo "5/6 Claude Code (offizielles Installationsskript von Anthropic)"
[ -x /home/lia/.local/bin/claude ] || runuser -l lia -c 'curl -fsSL https://claude.ai/install.sh | bash'
# Ohne dieses Vertrauen ignoriert Claude Code die Freigaben aus .claude/settings.json (gesehen am 24.12.2026) und
# Lia müsste jeden Schritt bestätigen.
runuser -u lia -- python3 - "$ZIEL" <<'EOF'
import json, sys
from pathlib import Path
p = Path("/home/lia/.claude.json")
d = json.loads(p.read_text()) if p.is_file() else {}
d.setdefault("projects", {}).setdefault(sys.argv[1], {})["hasTrustDialogAccepted"] = True
p.write_text(json.dumps(d, indent=2))
p.chmod(0o600)
EOF

echo "6/6 Tägliche Sicherung auf dem Server, 14 Tage zurück"
install -d -m 700 "$SICHERUNG"
cat > /etc/cron.daily/lia-schule <<'EOF'
#!/bin/sh
# Lias Schulordner, unveränderte Dateien als Verknüpfung (braucht kaum Platz). Angelegt von lia/schule/einrichten.sh
set -e
ziel=/var/backups/lia-schule
heute=$ziel/$(date +%F)
[ -e "$heute" ] && exit 0
letzte=$(ls -1d "$ziel"/20* 2>/dev/null | tail -1)
rm -rf "$ziel/laeuft"
rsync -a --exclude=/werkzeug/.venv --exclude=/.werkstatt ${letzte:+--link-dest="$letzte"} /home/lia/Schule/ "$ziel/laeuft/"
mv "$ziel/laeuft" "$heute"
ls -1d "$ziel"/20* | head -n -14 | xargs -r rm -rf
EOF
chmod 755 /etc/cron.daily/lia-schule
/etc/cron.daily/lia-schule

echo
echo "Fertig. Es fehlt noch die Anmeldung bei Claude (einmal): als lia anmelden, claude starten, /login."
