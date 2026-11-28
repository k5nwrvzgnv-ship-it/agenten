# Konzept: erstes Altholz-Training bis Montag früh

Stand 28.11.2026, Entwurf von Claude, nicht entschieden. Anlass: Felix hat am Montag einen Call bei seiner Arbeit.
Annahme: Labeln ist Samstagabend fertig, trainiert wird auf Jans Mac (M4 Pro).

## Welche Fragen Montag beantwortet sein sollen
1. Lernt das Modell die häufigen Altholz-Merkmale? Je Klasse: wie viel findet es (Recall), wie viel davon stimmt
   (Präzision), gemessen auf Balken, die es nie gesehen hat.
2. Lohnt mehr Labeln? Lernkurve: Güte mit einem Drittel, zwei Dritteln und allen Trainingsfotos. Steigt sie noch
   deutlich, bringen mehr Balken mehr. Ist sie flach, liegt das Problem woanders (Aufnahme, Klassen, Labels).
3. Was bringt das Kodytek-Vorwissen? Kodytek-Modell ohne Nachtraining gegen nachtrainiert, und Start von Kodytek
   gegen Start vom Standardmodell.

Mehr kann ein Wochenende mit 5 Balken nicht ehrlich zeigen. Messgenauigkeit in mm, Industriekamera, Tempo und
verdeckte Fehler bleiben offen.

## Ausgangslage (Server, 28.11. mittags)
- 5 Balken mit Fotobox-Fotos, 384 Fotos: Vollholz B004 (51), B005 (61), B006 (69), BSH B007 (99), B008 (104).
  Dazu Einzelaufnahmen B009-B027 (rund 70 Fotos), die immer ins Training gehen.
- Labels bisher nur auf B004 und B005 (112 Fotos, 666 Objekte, alle Vorlabel, noch keins bestätigt). Verteilung
  dort: Riss Lamelle 290, Nagel-/Schraubloch 199, Abplatzung 79, Ast tot 33, Ast lebend 29, Insektenfraß 25,
  Ast mit Riss 11.
- Aufteilung in teile.json: nur B008 (BSH) prüft, alles andere trainiert. Vollholz würde so nie geprüft. Die
  Aufteilung wird beim ersten echten Training fest.

## Das größte Risiko: zu wenig Prüfbalken
Mit einem einzigen Prüfbalken ist jede Zahl Zufall (ein Balken mit vielen Nagellöchern, einer mit keinem). Darum
zwei Durchgänge mit getauschten Prüfbalken, je ein Vollholz- und ein BSH-Balken:

| Durchgang | Prüfung | Training |
|---|---|---|
| A | B006 (Vollholz), B008 (BSH) | B004, B005, B007, Einzelaufnahmen |
| B | B005 (Vollholz), B007 (BSH) | B004, B006, B008, Einzelaufnahmen |

So hat jede Klasse zwei unabhängige Werte. Liegen sie weit auseinander, sagen wir das, statt einen Mittelwert
zu verkaufen. Prüfbalken heißt: nie im Training, auch nicht in der Lernkurve.

## Läufe (Reihenfolge nach Nutzen)
Zeit: Kodytek-Seg brauchte rund 0,1 s je Bild und Epoche. Altholz ergibt geschätzt 1.500-2.500 Kacheln, also
grob 3-5 min je Epoche, 40 Epochen 2-3 h. Nach Lauf 1 die echte Epochenzeit ablesen und den Plan kürzen.
Mac-Zeit Samstagnacht bis Montag 7 Uhr: rund 34 h.

| Nr | Lauf | Wozu | Dauer (Schätzung) |
|---|---|---|---|
| 0 | Kodytek-Modell ohne Nachtraining auf den Prüfbalken von A | Abstand Kodytek zu Altholz (nur Äste, Risse, Harz) | 10 min |
| 1 | A, Start Kodytek, alle Trainingsfotos, 40 Epochen | Hauptergebnis | 2-3 h |
| 2 | B, sonst wie 1 | zweiter, unabhängiger Wert | 2-3 h |
| 3 | A mit einem Drittel der Trainingsfotos | Lernkurve | 1 h |
| 4 | A mit zwei Dritteln | Lernkurve | 1,5-2 h |
| 5 | A, Start yolo11n-seg statt Kodytek | Nutzen des Vorwissens | 2-3 h |
| 6 | nur wenn Zeit: A mit yolo11s-seg (größeres Modell) | ob Modellgröße begrenzt | 4-6 h |

- 40 statt 60 Epochen: Bei Kodytek lag das beste Ergebnis bei Epoche 37, danach Überanpassung. Mit Kodytek-Start
  und wenig Daten eher früher.
- imgsz 1280, Kacheln wie in Neurolign, keine anderen Stellschrauben. Am Wochenende wird nichts getunt, sonst
  vergleichen wir Äpfel mit Birnen.
- Teile von Lernkurve nach ganzen Seiten ziehen, nicht nach Einzelfotos (Nachbarfotos überlappen um 25 %).
- Reihenfolge Samstagnacht: 0, 1, 2. Sonntag früh nachsehen: Läuft alles, 3, 4, 5 hinterher.

## Auswertung (Sonntag, Server)
- auswertung.py fehler je Lauf, Konfidenz ab 0,25: R und P je Klasse mit 95-%-Intervall über Fotos.
- Äste zusammengefasst: Treffer plus „Klasse vertauscht“ zwischen Ast lebend, tot, mit Riss zählt als gefunden.
  Lebend gegen tot war schon bei Kodytek die häufigste Verwechslung und ist für den Call egal.
- Risse: Als Linie gezeichnet sind die Masken schmal, eine Abweichung um wenige Pixel drückt die IoU unter 0,5.
  Zusätzlich mit IoU 0,3 rechnen und beide Werte nennen.
- Größenklassen in mm rechnet auswertung.py mit dem Kodytek-Maßstab. Für Altholz falsch, darum am Wochenende
  weglassen (oder kleine Anpassung mit px_je_mm aus balken.json, siehe unten).
- Klassen mit weniger als etwa 30 Objekten im Training: „keine Aussage“, nicht „geht nicht“.
- Bilder für den Call: ein Prüfbalken im Körper-Modell mit Vorhersagen, dazu je zwei Beispiele Treffer, übersehen,
  Fehlalarm.

## Erfolgskriterium (vor dem Training festlegen, nicht danach)
Vorschlag, auf unbekannten Balken, Mittel aus A und B, Konfidenz 0,25:

| Ergebnis | Nagel-/Schraubloch und Äste (zusammen) | Lernkurve | Aussage für den Call |
|---|---|---|---|
| gut | R ab 0,7 und P ab 0,6 | egal | Ansatz trägt, mit mehr Balken Richtung Kodytek-Niveau (R 0,8) |
| offen | R 0,4-0,7 | steigt deutlich | machbar, Engpass sind Daten, Hochrechnung aus der Kurve |
| schlecht | R unter 0,4 | flach | so nicht, erst Aufnahme, Klassen oder Labels prüfen |

Risse und Abplatzungen getrennt nennen, ohne Kriterium (Grenze der Klasse noch weich).

## Was heute beim Labeln zählt
- Nur bestätigte Fotos zählen: Ein Foto ist fertig, wenn alle Objekte geprüft und gespeichert sind. Unbestätigte
  Vorlabels gehen nicht ins Training.
- Prüfbalken (B005-B008) vollständig und sorgfältig: Ein übersehenes Loch im Prüfbalken zählt später als Fehlalarm
  des Modells. Dort lieber gründlich als schnell.
- Fotos ohne Fehlstelle trotzdem speichern (leer = fehlerfrei). Das bremst Fehlalarme auf Maserung und Schmutz.
- Auf die sechs Klassen der Gruppe vom 27.11. konzentrieren. Seltenes zeichnen, wenn es auffällt, nicht suchen.
- Reicht die Zeit nicht für alle 5 Balken: B004, B006, B008 zuerst (dann nur Durchgang A), B005 und B007 danach.
- Wenn Henri und Felix je 10 gleiche Fotos unabhängig labeln: auswertung.py vergleicht sie wie Modell gegen
  Mensch. Das ist die Obergrenze, an der wir das Modell messen, besonders bei Rissen. Gut, aber kein Muss.
- Messbalken vom 27.11. (Messprotokoll) vorher auf „Nur Test“ stellen, falls einer der fünf dazu gehört.

## Was dafür noch gebaut werden muss
- Neurolign kennt eine feste Aufteilung je Training. Durchgang B und die Lernkurve brauchen andere Aufteilungen
  desselben Datensatzes. Vorschlag: kleines Skript für den Mac, das aus dem einmal gebauten altholz-N nach
  Balken-ID im Kachelnamen weitere data.yaml (train.txt, val.txt) schreibt und die Läufe nacheinander startet,
  Log je Lauf. Kein neues Paket. Rund 1 h mit Tests.
- auswertung.py: Maßstab je Foto (px_je_mm aus balken.json) statt Kodytek fest. Optional, nur für mm-Größenklassen.
- Vor dem Start in Neurolign die Aufteilung auf A stellen (B006 und B008 prüfen), dann wird sie fest.

## Was Montag ehrlich gesagt werden muss
- 5 Balken, ein Ort, iPhone in der Fotobox. Ergebnis ist ein Machbarkeitszeichen, kein Leistungswert für einen
  Scanner. Mit Industriekamera und Durchlauf kann es besser oder schlechter werden.
- Labels von uns, ohne abgestimmte Richtlinie und meist von einer Person je Foto.
- Verdeckte Nägel, innere Fäule und Tiefe von Rissen sieht keine Kamera.
