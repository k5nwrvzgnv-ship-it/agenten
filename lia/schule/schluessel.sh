#!/usr/bin/env bash
# Lässt Lias Mac auf den Server (User agent): schluessel.sh "ssh-ed25519 AAAA… lia-mac"
# Nur der öffentliche Schlüssel (eine Zeile, beginnt mit ssh-ed25519). Doppelt eintragen schadet nicht.
# Zugang wieder wegnehmen: die Zeile, die auf lia-mac endet, aus ~/.ssh/authorized_keys löschen.
set -euo pipefail

ZEILE=${1:-}
DATEI=${AUTHORIZED_KEYS:-$HOME/.ssh/authorized_keys}

[ "$(printf '%s' "$ZEILE" | wc -l)" = 0 ] || { echo "Bitte genau eine Zeile."; exit 1; }
case "$ZEILE" in
  "ssh-ed25519 "*" lia-mac") ;;
  *) echo "Das ist nicht der Schlüssel aus der Anleitung (beginnt mit ssh-ed25519, endet auf lia-mac)."; exit 1 ;;
esac
printf '%s\n' "$ZEILE" | ssh-keygen -lf - > /dev/null || { echo "Der Schlüssel ist unvollständig kopiert."; exit 1; }

grep -qxF "$ZEILE" "$DATEI" && { echo "Der Schlüssel ist schon eingetragen."; exit 0; }
# Fehlt am Dateiende der Zeilenumbruch, würde der neue Schlüssel an den letzten angehängt und beide wären kaputt
[ ! -s "$DATEI" ] || [ -z "$(tail -c1 "$DATEI")" ] || echo >> "$DATEI"
printf '%s\n' "$ZEILE" >> "$DATEI"
chmod 600 "$DATEI"
echo "Eingetragen. Lias Mac kommt jetzt auf den Server."
