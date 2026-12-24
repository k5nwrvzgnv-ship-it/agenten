#!/usr/bin/env bash
# Rückspielprobe auf Jans Mac: Lässt sich die Datensicherung auf einem anderen Rechner lesen, und stimmt jede Datei?
# Aufruf auf dem Mac:  bash rueckspielprobe.sh [ssh-Name des Projektservers]
# Installiert nichts: Fehlt restic, holt das Skript die Programmdatei von GitHub, vergleicht ihre Prüfsumme und löscht
# sie am Ende wieder. Das Kennwort kommt über ssh vom Agenten-Server, wird nicht angezeigt und nicht gespeichert.
# Die zurückgespielten Dateien liegen in einem Wegwerf-Ordner und verschwinden am Ende ebenfalls.
# Nur wenn alles stimmt, wird das auf dem Agenten-Server vermerkt. Erst dann darf dort aufgeräumt werden.
# Läuft auch mit der alten bash 3.2 vom Mac: Variablen vor Umlauten und „“ immer als ${NAME} schreiben.
set -euo pipefail
AGENTEN=agents-user
PROJEKT=${1:-neurolign-server}
ORT=/home/neurolign/sicherung-agenten
FASSUNG=0.20.0
SUMME_arm64=0962c515acd9fb6937a658e9d8505200f72a6a0c6a2d334c0290b8002377dfb7
SUMME_amd64=21f0070ef2bc6f3da2e33c070628e3e026e5237ba5fcddb1f9e0e8cabdd809d5

ZIEL=$(mktemp -d)
trap 'rm -rf "$ZIEL"' EXIT

RESTIC=$(command -v restic || true)
if [ -z "$RESTIC" ]; then
  [ "$(uname -s)" = Darwin ] || { echo "Dieses Skript holt restic nur für den Mac."; exit 1; }
  case "$(uname -m)" in
    arm64) ART=arm64; SOLLSUMME=$SUMME_arm64 ;;
    *) ART=amd64; SOLLSUMME=$SUMME_amd64 ;;
  esac
  echo "Hole restic ${FASSUNG} (nur für diese Probe) ..."
  curl -fsSL -o "$ZIEL/restic.bz2" \
    "https://github.com/restic/restic/releases/download/v${FASSUNG}/restic_${FASSUNG}_darwin_${ART}.bz2"
  echo "${SOLLSUMME}  $ZIEL/restic.bz2" | shasum -a 256 -c - >/dev/null || { echo "Prüfsumme von restic stimmt nicht, Abbruch."; exit 1; }
  bunzip2 "$ZIEL/restic.bz2"
  chmod 700 "$ZIEL/restic"
  RESTIC=$ZIEL/restic
fi
"$RESTIC" version

RESTIC_PASSWORD=$(ssh "$AGENTEN" "sed -n 's/^RESTIC_PASSWORD=//p' ~/agenten/shared/sicherung/.env")
[ -n "$RESTIC_PASSWORD" ] || { echo "Kein Kennwort vom Agenten-Server bekommen, Abbruch."; exit 1; }
export RESTIC_PASSWORD
if ssh -o BatchMode=yes -o ConnectTimeout=10 "$PROJEKT" "test -r $ORT/config" 2>/dev/null; then
  WEG=direkt
  sicherung() { "$RESTIC" -r "sftp:${PROJEKT}:${ORT}" "$@"; }
else
  WEG=umweg
  echo "Kein direkter Zugang über „${PROJEKT}“, ich gehe über den Agenten-Server."
  sicherung() { "$RESTIC" -o sftp.command="ssh ${AGENTEN} ssh neurolign-neu -s sftp" -r "sftp:neurolign-neu:${ORT}" "$@"; }
fi

ssh "$AGENTEN" 'cat ~/agenten/shared/sicherung/data/pruefsummen.txt' > "$ZIEL/pruefsummen.txt"
STAND=$(head -1 "$ZIEL/pruefsummen.txt" | sed 's/^# //')
tail -n +2 "$ZIEL/pruefsummen.txt" > "$ZIEL/liste.txt"
SOLL=$(wc -l < "$ZIEL/liste.txt" | tr -d ' ')
echo "Hole Stand ${STAND} (${SOLL} Dateien, rund 2 GB). Das dauert einige Minuten ..."
mkdir "$ZIEL/daten"
sicherung restore "$STAND" --target "$ZIEL/daten" --quiet
cd "$ZIEL/daten"
IST=$(find . -type f | wc -l | tr -d ' ')
echo "Vergleiche die Prüfsummen ..."
FALSCH=$(shasum -a 256 -c "$ZIEL/liste.txt" 2>/dev/null | grep -vc ': OK$' || true)
cd /
if [ "$FALSCH" = 0 ] && [ "$IST" = "$SOLL" ]; then
  ssh "$AGENTEN" 'cd ~/agenten/shared && python3 -c "from sicherung import sicherung; sicherung.vermerken(\"rueckspielprobe\")"'
  echo "Geschafft: Alle ${SOLL} Dateien stimmen überein."
  if [ "$WEG" = umweg ]; then
    echo "Aber: Dein Mac kommt nicht direkt an die Sicherung. Fällt der Agenten-Server aus, fehlt dir der Zugang."
    echo "Sag das bitte im Chat, dann richten wir ihn ein."
  fi
else
  echo "Nicht bestanden: ${IST} von ${SOLL} Dateien da, ${FALSCH} weichen ab. Auf dem Server ist nichts geändert."
  exit 1
fi
