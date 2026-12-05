# Simulation Ebene 3: Gesamtablauf, vier Seiten zum Balken

Erzeugt mit `python -m simulation.lauf_ebene3` (Code `simulation/gesamt.py`, Tests `tests/test_simulation_gesamt.py`). Baut auf Ebene 1 und 2 auf (docs/simulation-ebene1.md, -ebene2.md).

Ablauf wie an Henris Aufbau: Balken auflegen, Seite abfahren, von Hand um 90° drehen, nächste Seite, vier Mal. Die Auswertung kennt nur die zurückgerechneten Laserpunkte, nicht die wahre Lage des Balkens. Sie

1. findet je Stand die ebene Fläche, die Kanten (Sprung zur Nachbarseite) und die Baumkanten (Bereich, der unter die Fläche abfällt),
2. richtet die vier Durchgänge längs an den Balkenenden aus (erster und letzter Laserpunkt auf dem Holz),
3. setzt daraus zusammen: Breite aus Seite 0 und 2, Höhe aus Seite 1 und 3, jede Baumkante aus den beiden Seiten, die sie sehen, Fläche und Volumen, Krümmung in beiden Richtungen aus gegenüberliegenden Seiten, Verdrehung als Mittel der vier Seiten.

## Annahmen

- Balken 2 m, 240 x 180, Krümmung 8 mm hochkant und 4 mm seitlich, Verdrehung 2,29° (Normgrenze), Baumkante 30 mm an Ecke 0 und 15 mm an Ecke 2 (45°).
- Drehen von Hand: bis 1° schief, 10 mm längs, 5 mm quer, 1 mm in der Höhe daneben (geschätzt).
- Die Kamera wird je Seite auf die Fläche nachgestellt (sonst Schärfeproblem aus Ebene 1, Abschnitt 4).
- Schlitten 30 mm/s (Ebene 2: 50 mm/s liegt nah an der Resonanz), jede 2. Bildzeile (0,31 mm Abstand längs der Linie).
- Mechanik wie Ebene 2 „alles zusammen“: Unterbau 2 mm verzogen, Spiel 0,02°, Schritte zählen, Schwingung.

## Ergebnis

Abweichung Messung minus Wahrheit. Breite/Höhe: 95 % der Querschnitte liegen darunter. Baumkante: schlechteste der vier Ecken.

| Fall | Länge (mm) | Breite P95 (mm) | Höhe P95 (mm) | Baumkante (mm) | Volumen (%) | Krümmung hoch (mm) | Krümmung seitlich (mm) | Verdrehung (°) |
|---|---|---|---|---|---|---|---|---|
| ideal: Mechanik ideal, exakt gedreht | 0,1 | 0,18 | 0,21 | -0,37 | 0,01 | 0,00 | -0,00 | 0,001 |
| von Hand gedreht | 0,1 | 0,20 | 0,21 | -0,37 | 0,02 | 0,01 | -0,00 | -0,001 |
| gedreht + Mechanik, ohne Referenz | -0,7 | 0,17 | 0,21 | -0,39 | -0,04 | 0,01 | 0,01 | 0,004 |
| gedreht + Mechanik, mit Referenzfahrt | -0,7 | 0,17 | 0,21 | -0,39 | -0,04 | 0,01 | 0,00 | 0,002 |
| wie oben, roter Laser (1 px) | -0,3 | 0,27 | 0,25 | -1,15 | 0,07 | 0,02 | -0,00 | 0,008 |
| wie oben, Spiel 0,1° | -0,9 | 0,19 | 0,24 | -0,40 | -0,05 | 0,04 | 0,02 | 0,004 |
| wie Referenz, aber schief gedreht bis 5° | -0,5 | 0,21 | 0,23 | -0,37 | -0,01 | 0,03 | -0,01 | 0,002 |

## Befunde

- **Die vier Durchgänge lassen sich ohne Marken über die Balkenenden ausrichten.** Das klappt, weil der Balken während eines Durchgangs stillliegt und die Laserlinie am Ende scharf abbricht. Bei Altholz mit ausgefransten oder schrägen Enden wird das schwerer. Dann braucht es eine Marke an der Stirn (Sensorik-Bericht, Stufe 2).
- **Schiefes Drehen von Hand schadet kaum**, auch 5° nicht. Breite, Höhe und Baumkante werden in der Ebene der jeweiligen Seite gemessen, die Krümmung wird mit der gemessenen Schräge jeder Seite verrechnet. Für die Messung braucht es also kein Drehgestell.
- **Für die Krümmung ist mit vier Seiten keine Referenzfahrt nötig.** Gegenüberliegende Seiten sehen die Krümmung des Balkens mit entgegengesetztem Vorzeichen, den Bogen der Schiene aber gleich. Im Ausgleich fällt der Schienenbogen heraus und wird nebenbei mitgemessen. Das gilt, solange die Schiene zwischen den vier Durchgängen gleich bleibt. Die Referenzfahrt aus Ebene 2 braucht es weiter für die Form einer einzelnen Fläche (Tiefe je Punkt).
- **Die Baumkante wird etwas zu klein gemessen**: um die Schwelle, ab der ein Punkt als unter der Fläche liegend zählt. Beim blauen Laser sind das 0,3 bis 0,4 mm, beim roten wegen des größeren Rauschens rund 1 mm. Für die Sortierung ist das egal, weil die Baumkante dort in Bruchteilen der Seite zählt.
- **Ein roter Laser ist für die Kanten kein Problem mehr**, seit die Schwelle für einen Kantensprung mit dem Rauschen mitwächst. Eine erste Fassung mit fester Schwelle von 1 mm hat beim roten Laser Rauschen für Kanten gehalten und ist gescheitert. Bei echten Daten muss die Schwelle deshalb aus dem gemessenen Rauschen kommen.

## Was Ebene 3 nicht kann

- Stirnflächen und schräge Enden fehlen im Balkenmodell (Ende = gerader Schnitt).
- Echte Oberflächen: Risse, Astlöcher, Rauheit, Nägel. Eine Fehlstelle in der Fläche würde hier als Tiefe auftauchen, gezählt wird sie noch nicht.
- Die Ergebnisse gehen noch nicht in die Form für die 3D-Ansicht (aufnahme/form.py); das wäre der nächste Schritt, wenn der Scanner echte Daten liefert.
