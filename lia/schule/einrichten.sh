#!/usr/bin/env bash
# Richtet Lias Ordner für Claude Code ein oder erneuert ihn. Als agent, ohne root, beliebig oft:
#   ~/agenten/lia/schule/einrichten.sh            nach /home/agent/Lia
#   ~/agenten/lia/schule/einrichten.sh <ziel>     woandershin (Probe)
# Gibt es den Ordner schon, werden nur CLAUDE.md, Skills, Einstellungen und werkzeug/ erneuert. Lias Dateien,
# Regeln.md, Leitfaden.md, Reihen.md und Stand.md bleiben, wie sie sind.
set -euo pipefail

QUELLE=$(cd "$(dirname "$0")" && pwd)
ZIEL=${1:-/home/agent/Lia}

if [ -e "$ZIEL/CLAUDE.md" ]; then
  echo "1/3 $ZIEL gibt es schon: nur Werkzeug, Skills und Anleitung erneuern"
  python3 "$QUELLE/aufbauen.py" "$ZIEL" --werkzeug
else
  echo "1/3 Ordner aus dem Bestand bauen: $ZIEL"
  python3 "$QUELLE/aufbauen.py" "$ZIEL"
fi

echo "2/3 Pakete für das Werkzeug"
[ -x "$ZIEL/werkzeug/.venv/bin/python" ] || python3 -m venv "$ZIEL/werkzeug/.venv"
"$ZIEL/werkzeug/.venv/bin/pip" install -q -r "$ZIEL/werkzeug/requirements.txt"

echo "3/3 Suche vorbereiten (beim ersten Mal rund eine halbe Minute)"
(cd "$ZIEL" && ./werkzeug/schule suchen Merksatz > /dev/null)

echo "Fertig. Zugang von Lias Mac: siehe $QUELLE/ANLEITUNG-MAC.md"
