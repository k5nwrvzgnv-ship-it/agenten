---
name: recherche
description: Recherche für den Fehlstellen-Scan (Altholz, Scanner, Sensorik, Markt, Verfahren). Laden bei Aufgaben, die mit „Recherche:“ beginnen oder eine Frage mit Quellen beantworten sollen.
---

# Recherche

1. Erst prüfen, was schon da ist: `ls docs/reports docs/research_notes`, `grep -ril STICHWORT docs/`. Nichts doppelt
   recherchieren, Bestehendes ergänzen. Ziele und Ausschreibung: docs/stand/ziele.md.
2. Suchen nach dem globalen Skill `research-sources` (Quellen sammeln, jede Aussage mit Quelle).
3. Ablegen:
   - `docs/research_notes/<Titel>/` Notizen je Quelle (Link, Datum, was drinsteht).
   - `docs/reports/<Titel>.md` Bericht. Oben eine Kurzfassung (5-10 Zeilen: Frage, Antwort, was das für uns heißt),
     dann Einzelheiten, am Ende Quellen.
4. Als Plan veröffentlichen: Bericht als einfache HTML-Seite (Kurzfassung oben), `fl plan seite.html`.
5. Stand nachziehen (Skill `stand`): passende Themendatei in docs/stand/, eine Zeile in STATUS.md.

Grenzen: Zahlen nie ohne Quelle, Annahmen als Annahme kennzeichnen. Keine Anfragen an Firmen oder Personen
(keine Mails, Formulare, Angebotsanfragen); wenn nötig, als Entwurf im Bericht.
