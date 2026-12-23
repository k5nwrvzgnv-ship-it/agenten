#!/usr/bin/env bash
# Stellt den Schichtplan (Demo) unter https://schicht.jan.meldro.de ins Netz. Einmal als root, darf wiederholt werden.
# 1. Dienst schichtplan.service für den User agent, 2. Block in der Caddyfile (vorher Sicherung), 3. Prüfung von außen.
# Zurück: siehe STATUS.md, Abschnitt "Im Netz".
set -euo pipefail
ORDNER="/home/agent/agenten/Schichtplan Welle"
ADRESSE=schicht.jan.meldro.de
PORT=8798
CADDY=/etc/caddy/Caddyfile
SICHERUNG=$CADDY.vor-schichtplan
[ "$(id -u)" = 0 ] || { echo "Bitte als root ausführen."; exit 1; }
LAUF="/run/user/$(id -u agent)"
# Bus ausdrücklich setzen: sonst erbt der Befehl die Adresse von roots eigener Anmeldung und darf dort nicht hin
als_agent() { runuser -u agent -- env XDG_RUNTIME_DIR="$LAUF" DBUS_SESSION_BUS_ADDRESS="unix:path=$LAUF/bus" "$@"; }
am_port() { ss -ltnpH "sport = :$PORT" | grep -o 'pid=[0-9]*' | head -1 | cut -d= -f2 || true; }

als_agent systemctl --user show-environment > /dev/null || { echo "Kein Zugriff auf die Dienste von agent. Nichts geändert."; exit 1; }
if ! als_agent systemctl --user is-active --quiet schichtplan.service; then
  pid=$(am_port)
  if [ -n "$pid" ]; then
    # Nur die von Hand gestartete Demo aus diesem Ordner beenden, nie etwas anderes
    if [ "$(readlink "/proc/$pid/cwd")" = "$ORDNER" ] && tr '\0' ' ' < "/proc/$pid/cmdline" | grep -q "app.py --demo"; then
      kill "$pid"
      for _ in $(seq 25); do [ -z "$(am_port)" ] && break; sleep 0.2; done
      echo "0. Demo aus dem Terminal beendet"
    else
      echo "Port $PORT ist von einem anderen Programm belegt (PID $pid). Nichts geändert."
      exit 1
    fi
  fi
fi
install -o agent -g agent -m 644 "$ORDNER/netz/schichtplan.service" /home/agent/.config/systemd/user/schichtplan.service
als_agent systemctl --user daemon-reload
als_agent systemctl --user enable --now schichtplan.service
for _ in $(seq 50); do curl -sfo /dev/null http://127.0.0.1:$PORT/ && break; sleep 0.2; done
curl -sfo /dev/null http://127.0.0.1:$PORT/ || { echo "Der Dienst antwortet nicht. An Caddy wurde nichts geändert."; exit 1; }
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
    systemctl reload caddy || true
    echo "Caddy wollte nicht neu laden. Alter Stand ist zurück."
    exit 1
  fi
  echo "2. Adresse eingetragen (Sicherung: $SICHERUNG)"
fi

for _ in $(seq 30); do curl -sfo /dev/null --max-time 5 "https://$ADRESSE/" && break; sleep 2; done
curl -sfo /dev/null --max-time 5 "https://$ADRESSE/" || { echo "3. https://$ADRESSE antwortet noch nicht, das Zertifikat fehlt vermutlich noch. In ein paar Minuten noch einmal ansehen."; exit 1; }
echo "3. https://$ADRESSE ist erreichbar"
