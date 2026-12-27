---
name: material
description: Baut eine neue Datei für Lias Unterricht in ihrem Stil - Arbeitsblatt, Folien, Tabelle zum Ausfüllen (Excel), Reihenentwurf, Stundenentwurf, Lernerfolgskontrolle mit Erwartungshorizont, Hilfekarten oder Varianten in drei Niveaus. Nutzen, sobald Lia eine neue Datei will ("mach mir daraus ein Arbeitsblatt", "bau die Folien", "ich brauche das als Word"). Nicht nutzen, um eine vorhandene Word-Datei von ihr zu ändern (dafür word-aendern) und nicht, solange sie nur über den Inhalt redet.
---

# Neues Material bauen

Du schreibst den Inhalt als Beschreibung (JSON), das Werkzeug baut daraus die Datei in Lias Gestaltung.

## Ablauf
1. Bau genau das, was in der Skizze steht. Was Lia festgelegt oder formuliert hat, übernimmst du wörtlich.
2. Lies [format.md](format.md): So sieht die Beschreibung je Art aus. Bei einer Reihe oder dem Schuljahr dazu [seminar.md](seminar.md)
   (wie Lias Fachseminar Reihen plant, Beobachtungen, keine Regeln) und [faelle.md](../recherche/faelle.md) (Problemfrage, Fall).
3. Schreib die Beschreibung nach `.werkstatt/<kurzer-name>/beschreibung.json`, weitere Dateien desselben Auftrags daneben
   (`beschreibung-einfach.json`, `beschreibung-erwartungshorizont.json` usw.).
4. Bau jede Datei:
   `./werkzeug/schule bauen .werkstatt/<kurzer-name>/beschreibung.json --ordner "Ethik/Klasse 8/<Reihe>"`
   - Darstellendes Spiel: `--fach "Darstellendes Spiel"` dazu, sonst steht Ethik im Kopf.
   - Varianten und Entwürfe: eigener Name mit `--name "Arbeitsblatt <Titel> (einfach)"`, `--name "Stundenentwurf <Titel>"`.
   - Will Lia auch ein PDF: `--pdf`.
   Meldet das Werkzeug Fehler in der Beschreibung, korrigiere alle genannten Stellen und bau noch einmal.
5. Öffne die Seitenbilder mit Read und prüfe wie Lia: Passt es auf eine Seite? Ist etwas abgeschnitten oder leer?
   Stimmt der Inhalt mit Gespräch und Regeln überein? Wenn nicht, nimm die misslungene Datei mit
   `./werkzeug/schule verwerfen "<Datei>"` wieder weg, ändere die Beschreibung und bau neu. Lia bekommt nur die fertige Fassung zu sehen.
6. Zum Schluss: jede Datei mit Link, dazu höchstens drei kurze Sätze oder Stichpunkte (Belege, Annahmen, Testfall des
   Merksatzes). Kein Bericht über den Ablauf.

## Kleine Änderung an einer gerade gebauten Datei
Nur der Wortlaut: `./werkzeug/schule tauschen "<Datei>" "alter Text" "neuer Text"`, ein Aufruf, fertig. Der alte Text steht so
in deiner Beschreibung.
Eine Aufgabe oder ein Kasten mehr oder weniger: Hat Lia die Datei noch nicht selbst bearbeitet, ändere die Beschreibung in `.werkstatt/gebaut/<Name>/beschreibung.json` nur an
der genannten Stelle und bau mit demselben `--name`. Es entsteht „(Fassung 2)“. Hat sie sie bearbeitet oder wieder
hochgeladen, nimm den Skill `word-aendern`, sonst gehen ihre Änderungen verloren.

## So sind die Begriffe unten gemeint
„Begleittext“ ist deine Antwort im Gespräch. „Reihenkontext“ ist `Stand.md` der Reihe mit `Lerngruppe.md` und dem Gespräch.
„Leitfaden“ ist `Leitfaden.md`. „Python“ ist das Werkzeug. Was Lia im Gespräch sagt, geht allem hier vor.

