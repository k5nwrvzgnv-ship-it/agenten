#!/bin/bash
# Befehle für das Lernen am Telefon (unterricht.py, Regeln in CLAUDE.md). Aufruf hier im Ordner: ./lernen.sh start
cd "$(dirname "$(readlink -f "$0")")/.." && exec .venv/bin/python unterricht.py "$@"
