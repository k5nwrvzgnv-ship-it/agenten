#!/usr/bin/env bash
# Stellt den Schichtplan (Demo) unter https://schicht.jan.meldro.de ins Netz. Einmal als root, darf wiederholt werden.
# 1. Dienst schichtplan.service für den User agent, 2. Block in der Caddyfile (vorher Sicherung), 3. Prüfung von außen.
# Zurück: siehe STATUS.md, Abschnitt "Im Netz".
set -euo pipefail
ORDNER="/home/agent/agenten/Schichtplan Welle"
ADRESSE=schicht.jan.meldro.de
CADDY=/etc/caddy/Caddyfile
SICHERUNG=$CADDY.vor-schichtplan
[ "$(id -u)" = 0 ] || { echo "Bitte als root ausführen."; exit 1; }
als_agent() { runuser -u agent -- env XDG_RUNTIME_DIR="/run/user/$(id -u agent)" "$@"; }

if ss -ltnp | grep "127.0.0.1:8798 " | grep -q . && ! als_agent systemctl --user is-active --quiet schichtplan.service; then
  echo "Auf Port 8798 läuft noch etwas, wohl deine Demo im Terminal. Dort Strg+C drücken, dann noch einmal."
  exit 1
fi
install -o agent -g agent -m 644 "$ORDNER/netz/schichtplan.service" /home/agent/.config/systemd/user/schichtplan.service
als_agent systemctl --user daemon-reload
als_agent systemctl --user enable --now schichtplan.service
for _ in $(seq 50); do curl -sfo /dev/null http://127.0.0.1:8798/ && break; sleep 0.2; done
curl -sfo /dev/null http://127.0.0.1:8798/ || { echo "Der Dienst antwortet nicht. An Caddy wurde nichts geändert."; exit 1; }
echo "1. Dienst läuft"

if grep -q "^$ADRESSE {" "$CADDY"; then
  echo "2. Adresse steht schon in der Caddyfile"
else
  neu=$(mktemp)
  trap 'rm -f "$neu"' EXIT
  cat "$CADDY" "$ORDNER/netz/caddy-block" > "$neu"
  caddy validate --config "$neu" --adapter caddyfile > /dev/null 2>&1 || { echo "Caddy lehnt den Eintrag ab. Nichts geändert."; exit 1; }
  cp -p "$CADDY" "$SICHERUNG"
  cat "$neu" > "$CADDY"
  if ! systemctl reload caddy; then
    cat "$SICHERUNG" > "$CADDY"
    systemctl reload caddy
    echo "Caddy wollte nicht neu laden. Alter Stand ist zurück."
    exit 1
  fi
  echo "2. Adresse eingetragen (Sicherung: $SICHERUNG)"
fi

for _ in $(seq 30); do curl -sfo /dev/null --max-time 5 "https://$ADRESSE/" && break; sleep 2; done
curl -sfo /dev/null --max-time 5 "https://$ADRESSE/" || { echo "3. https://$ADRESSE antwortet noch nicht, das Zertifikat fehlt vermutlich noch. In ein paar Minuten noch einmal ansehen."; exit 1; }
echo "3. https://$ADRESSE ist erreichbar"
