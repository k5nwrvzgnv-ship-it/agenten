---
name: konstruktion
description: Scanner-Konstruktion (3D-Modell, Zeichnungen, Stückliste, Varianten Seite/Portal) und Simulation ändern oder vergleichen. Laden bei Aufgaben, die mit „Konstruktion:“ oder „Simulation:“ beginnen.
---

# Konstruktion

1. Stand lesen: docs/stand/konstruktion.md (Simulation: docs/stand/simulation.md), gezielt mit `grep -n`.
   Groß und nur ausschnittweise lesen: simulation/modell.py.
2. Code: konstruktion/ (modell.py, zeichnung.py, bauen.py), simulation/ (modell.py, optik.py, mechanik.py).
   Maße als benannte Werte ändern, nicht verstreut.
3. Bauen mit Speichergrenze (der Server ist klein):
   `systemd-run --user --scope -p MemoryMax=2500M .venv/bin/python -m konstruktion.bauen --pruefen`
   Fällt systemd-run aus, ohne Grenze nur mit `--nur BLATT` oder `--ohne-step`. Achtung: data/konstruktion/
   aenderungen.json fehlt im Board-Klon, bauen.py nimmt dann den Stand aus dem Code. Steht in der Aufgabe ein
   bestimmter Index, das im Ergebnis ausdrücklich nennen.
4. Tests: `.venv/bin/python -m unittest discover -s tests -t . -q` (mindestens test_konstruktion*, test_simulation*).
5. Ergebnis als Plan: Varianten nebeneinander (Bilder aus docs/konstruktion/ansichten, Maße, Stückliste mit Summe,
   was offen ist), `fl plan seite.html`.
6. Stand nachziehen (Skill `stand`).

Grenzen: nichts bestellen, keine Angebote anfragen. Bestellliste und Preise nur als Liste. Blender läuft nur am
Mac, hier nicht rendern.
