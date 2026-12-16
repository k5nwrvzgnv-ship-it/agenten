#!/bin/zsh
# Doppelklick startet die Maske im Browser.
cd "$(dirname "$0")"
for PY in /opt/anaconda3/bin/python3 "$HOME/anaconda3/bin/python3" /opt/homebrew/bin/python3 /usr/local/bin/python3 python3; do
  if command -v "$PY" >/dev/null 2>&1 && "$PY" -c "import openpyxl" 2>/dev/null; then
    exec "$PY" app.py
  fi
done
echo "Python mit openpyxl nicht gefunden. Einmalig im Terminal:  pip3 install openpyxl"
read -k1
