#!/usr/bin/env bash
# Prüft das ganze Repo: alle Tests (und den Linter, sobald er installiert ist).
# Aufruf aus beliebigem Ordner: ~/agenten/pruefen.sh
# Ergebnis: "ALLES GRÜN" und Exit-Code 0, sonst die Fehler und Exit-Code 1.
# Mit --dateien (nullgetrennte Dateiliste auf stdin, so ruft es der Git-Hook auf) laufen nur die Tests der
# betroffenen Bereiche (shared/pruefung/auswahl.py) und der Linter nur über die .py-Dateien der Liste. Alles prüft nachts
# shared/pruefung/nacht.py (Timer pruefung.timer).
# Neue Agenten mit Tests hier unten bei TESTS eintragen.

cd "$(dirname "$0")" || exit 1
WURZEL=$(pwd)
FEHLER=0
# Tests schreiben Ereignisse (agentkit.ereignis) und Logs (agentkit.log) nie in die echten Dateien
WEGWERF=$(mktemp -d)
trap 'rm -rf "$WEGWERF"' EXIT
mkdir "$WEGWERF/ereignisse" "$WEGWERF/logs" "$WEGWERF/tmp"
# Im Hook gibt git den Index des laufenden Commits mit (GIT_INDEX_FILE). Ein Test mit eigenem Wegwerf-Repo schriebe
# sonst dort hinein (24.12.2026: Commit abgebrochen, "invalid object").
unset $(git rev-parse --local-env-vars)
# Temporäre Ordner der Tests landen hier und verschwinden mit (bis 24.12.2026 blieben je Lauf 469 in /tmp liegen)
export TMPDIR="$WEGWERF/tmp"
export AGENTKIT_EREIGNIS_DIR="$WEGWERF/ereignisse"
export AGENTKIT_LOG_DIR="$WEGWERF/logs"
export AGENTKIT_VORGAENGE_DIR="$WEGWERF/vorgaenge"
# Tests starten nie das echte claude: Der Ersatz scheitert sofort und hinterlässt eine Spur,
# die unten als Fehler zählt (bis 16.11.2026 startete ein uni-Test bei jeder Prüfung einen echten Lauf).
export CLAUDE_SPUR="$WEGWERF/claude-gestartet"
printf '#!/bin/sh\necho "$PWD: $*" | cut -c1-300 >> "$CLAUDE_SPUR"\nexit 1\n' > "$WEGWERF/kein-claude"
chmod +x "$WEGWERF/kein-claude"
export AGENTKIT_CLAUDE_BIN="$WEGWERF/kein-claude"

# Ordner | Python | Testordner (relativ zum Ordner)
TESTS=(
  "shared|python3|agentkit/tests"
  "shared|python3|sicherung/tests"
  "shared|python3|pruefung/tests"
  "shared|python3|pflege/tests"
  "shared/telegram|.venv/bin/python|tests"
  "shared/feedback|.venv/bin/python|tests"
  "shared/renderer|.venv/bin/python|tests"
  "shared/leitstand|.venv/bin/python|tests"
  "shared/webapp|.venv/bin/python|tests"
  "shared/arbeitsplatz|.venv/bin/python|tests"
  "uni|.venv/bin/python|tests"
  "uni/portal|../.venv/bin/python|tests"
  "dokumente|.venv/bin/python|tests"
  "posteingang|.venv/bin/python|tests"
  "holzbalkenscan|.venv/bin/python|tests"
  "finance|.venv/bin/python|tests"
  "fehlstellenscan|.venv/bin/python|tests"
  "kleinanzeigen|.venv/bin/python|tests"
  "board|.venv/bin/python|tests"
  "familie|.venv/bin/python|tests"
  "rechnungslegung|.venv/bin/python|tests"
  "Schichtplan Welle|.venv/bin/python|tests"
  "lia/unterricht|.venv/bin/python|tests"
  "lia/auswertung|.venv/bin/python|tests"
  "lia/examen|.venv/bin/python|tests"
  "lia/recherche|.venv/bin/python|tests"
  "lia/theater|.venv/bin/python|tests"
  "lia/chat|.venv/bin/python|tests"
  "lia/schnell|.venv/bin/python|tests"
  "lia/verwaltung|.venv/bin/python|tests"
  "lia/vabali|.venv/bin/python|tests"
  "lia/schule|../schnell/.venv/bin/python|tests"
)

# Bereich eines Eintrags: Ordner, in dem sein Testordner liegt (z. B. shared/agentkit, uni/portal)
bereich() { IFS="|" read -r o _ t <<< "$1"; dirname "$o/$t"; }

AUSWAHL=ALLE
if [ "${1:-}" = "--dateien" ]; then
  # Liste merken: Tests wählen und Linter (nur die .py-Dateien des Commits, die es noch gibt)
  DATEIEN="$WEGWERF/dateien"
  cat > "$DATEIEN"
  bereiche=()
  for eintrag in "${TESTS[@]}"; do bereiche+=("$(bereich "$eintrag")"); done
  AUSWAHL=$(python3 "$WURZEL/shared/pruefung/auswahl.py" "${bereiche[@]}" < "$DATEIEN") || { echo "FEHLER  Auswahl der Tests"; exit 1; }
  if [ "$AUSWAHL" = ALLE ]; then
    echo "Auswahl: alle Tests (gemeinsamer Code oder Datei außerhalb der Bereiche)"
  else
    echo "Auswahl: nur betroffene Tests ($(echo $AUSWAHL | wc -w) von ${#TESTS[@]}), alles prüft der Nachtlauf"
  fi
fi

# Der Schreibschutz gilt für die Dateien aller Ordner, auch für .md. Die Auswahl nach Bereich übersieht ihn: Vom
# 01. bis 24.12.2026 war deshalb jede Nacht rot. Er braucht unter 2 Sekunden und läuft bei jedem Commit.
if [ "$AUSWAHL" != ALLE ] && ! grep -qxF "shared/agentkit" <<< "$AUSWAHL"; then
  if ausgabe=$(cd "$WURZEL/shared" && python3 -m unittest agentkit.tests.test_schreibschutz 2>&1); then
    echo "ok      Schreibschutz aller Agent-Ordner"
  else
    echo "FEHLER  Schreibschutz aller Agent-Ordner"
    echo "$ausgabe" | tail -30
    FEHLER=1
  fi
fi

for eintrag in "${TESTS[@]}"; do
  if [ "$AUSWAHL" != ALLE ] && ! grep -qxF "$(bereich "$eintrag")" <<< "$AUSWAHL"; then
    continue
  fi
  IFS="|" read -r ordner python testordner <<< "$eintrag"
  ausgabe=$(cd "$WURZEL/$ordner" && "$python" -m unittest discover -s "$testordner" -t . 2>&1)
  if [ $? -eq 0 ]; then
    echo "ok      Tests $ordner ($(grep -o 'Ran [0-9]* tests\?' <<< "$ausgabe"))"
  else
    echo "FEHLER  Tests $ordner"
    echo "$ausgabe" | tail -30
    FEHLER=1
  fi
done

if [ -s "$CLAUDE_SPUR" ]; then
  echo "FEHLER  Ein Test hat claude gestartet (Ordner: Aufruf):"
  head -5 "$CLAUDE_SPUR"
  FEHLER=1
else
  echo "ok      kein Test hat claude gestartet"
fi

# Linter: alles, mit --dateien nur die .py-Dateien des Commits (fremde halbfertige Arbeit blockiert nicht)
RUFF_ZIEL=(.)
if [ -n "${DATEIEN:-}" ]; then
  RUFF_ZIEL=()
  while IFS= read -r -d "" datei; do
    [[ "$datei" == *.py && -f "$WURZEL/$datei" ]] && RUFF_ZIEL+=("$datei")
  done < "$DATEIEN"
fi
if [ -x "$WURZEL/.venv/bin/ruff" ] && [ ${#RUFF_ZIEL[@]} -gt 0 ]; then
  if ausgabe=$("$WURZEL/.venv/bin/ruff" check --force-exclude "${RUFF_ZIEL[@]}" 2>&1); then
    echo "ok      Linter ruff"
  else
    echo "FEHLER  Linter ruff"
    echo "$ausgabe" | tail -40
    FEHLER=1
  fi
fi

if [ $FEHLER -eq 0 ]; then
  echo "ALLES GRÜN"
else
  echo "NICHT GRÜN: erst reparieren, dann committen."
fi
exit $FEHLER
