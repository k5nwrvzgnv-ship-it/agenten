#!/usr/bin/env bash
# Rückspielprobe auf Jans Mac: Lässt sich die Datensicherung auf einem anderen Rechner lesen, und stimmt jede Datei?
# Aufruf auf dem Mac:  bash rueckspielprobe.sh [ssh-Name des Projektservers]
# Braucht restic (brew install restic). Holt das Kennwort über ssh vom Agenten-Server, zeigt es nicht an und speichert
# es nicht. Spielt in einen Wegwerf-Ordner zurück, vergleicht die Prüfsummen und löscht den Ordner danach wieder.
# Nur wenn alles stimmt, wird das auf dem Agenten-Server vermerkt. Erst dann darf dort aufgeräumt werden.
set -euo pipefail
AGENTEN=agents-user
PROJEKT=${1:-neurolign-server}
ORT=/home/neurolign/sicherung-agenten
command -v restic >/dev/null || { echo "restic fehlt. Bitte zuerst: brew install restic"; exit 1; }
ssh "$PROJEKT" "test -r $ORT/config" || { echo "Über „$PROJEKT“ ist die Sicherung nicht lesbar. Anderen ssh-Namen angeben."; exit 1; }

ZIEL=$(mktemp -d)
trap 'rm -rf "$ZIEL"' EXIT
RESTIC_PASSWORD=$(ssh "$AGENTEN" "sed -n 's/^RESTIC_PASSWORD=//p' ~/agenten/shared/sicherung/.env")
export RESTIC_PASSWORD RESTIC_REPOSITORY="sftp:$PROJEKT:$ORT"
ssh "$AGENTEN" 'cat ~/agenten/shared/sicherung/data/pruefsummen.txt' > "$ZIEL/pruefsummen.txt"
STAND=$(head -1 "$ZIEL/pruefsummen.txt" | sed 's/^# //')
tail -n +2 "$ZIEL/pruefsummen.txt" > "$ZIEL/liste.txt"
SOLL=$(wc -l < "$ZIEL/liste.txt" | tr -d ' ')
echo "Hole Stand $STAND ($SOLL Dateien, rund 2 GB) ..."
restic restore "$STAND" --target "$ZIEL/daten" --quiet
cd "$ZIEL/daten"
IST=$(find . -type f | wc -l | tr -d ' ')
if shasum -a 256 --quiet -c "$ZIEL/liste.txt" && [ "$IST" = "$SOLL" ]; then
  ssh "$AGENTEN" 'cd ~/agenten/shared && python3 -c "from sicherung import sicherung; sicherung.vermerken(\"rueckspielprobe\")"'
  echo "Geschafft: Alle $SOLL Dateien stimmen überein."
else
  echo "Nicht bestanden: $IST von $SOLL Dateien da, Abweichungen stehen oben. Auf dem Server ist nichts geändert."
  exit 1
fi
