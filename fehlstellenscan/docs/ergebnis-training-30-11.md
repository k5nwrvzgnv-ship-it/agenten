# Ergebnis erstes Altholz-Training (29.11.2026, für den Call am Montag)

Aus 13 Läufen auf dem Mac (aufnahme/kreuz.py, Konzept: docs/konzept-training-montag.md). Zahlen aus den Logs von
ultralytics: Masken, IoU 0,5, Konfidenz Standard. R = Anteil der Objekte, den das Modell findet. P = Anteil seiner
Funde, die stimmen. Steht bei R 0,00 ein P von 1,00, hat das Modell nichts vorhergesagt (Platzhalter, nicht gut).

## Datenlage
22 von Menschen bestätigte Einzelfotos (B009 bis B027), 605 Objekte, davon 367 Risse. B004 bis B008 sind nur
Vorlabels und fehlen. 16 Fotos trainieren, 6 Fotos (B023, B025) sind Härtetest und waren nie im Training.

## Prüfgruppen: jedes der 16 Trainingsfotos einmal von einem Modell bewertet, das es nie gesehen hat
| Klasse | Objekte | Start Kodytek R / P | Start yolo11n R / P | Kodytek, halbe Daten R / P |
|---|---|---|---|---|
| Riss Lamelle | 702 | 0,12 / 0,30 | 0,20 / 0,25 | 0,09 / 0,17 |
| Ast mit Riss | 68 | 0,59 / 0,44 | 0,47 / 0,52 | 0,38 / 0,57 |
| Ast lebend | 21 | 0,52 / 0,20 | 0,00 / 0,38 | 0,38 / 0,48 |
| Ast tot | 54 | 0,19 / 0,34 | 0,19 / 0,18 | 0,09 / 0,19 |
| Nagel-/Schraubloch | 61 | 0,00 / (nichts) | 0,62 / 0,71 | 0,00 / (nichts) |
| Abplatzung | 76 | 0,00 / (nichts) | 0,17 / 0,17 | 0,00 / (nichts) |
| Klebefuge, Fuge, Harz | 100 | meist 0 | meist 0 | meist 0 |

(Die Objektzahlen zählen Kacheln mit Überlappung mit, sie liegen über den 605 Objekten.)

## Härtetest B023 und B025 (305 Objekte), Recall, Mittel der vier Läufe, in Klammern kleinster bis größter
| Klasse | Objekte | Kodytek-Start | yolo11n-Start | Kodytek, halbe Daten |
|---|---|---|---|---|
| Riss Lamelle | 113 | 0,21 (0,12 bis 0,27) | 0,35 (0,19 bis 0,46) | 0,10 (0,00 bis 0,23) |
| Ast lebend | 40 | 0,41 | 0,22 | 0,39 |
| Ast tot | 37 | 0,13 | 0,20 | 0,11 |
| Ast mit Riss | 12 | 0,50 | 0,48 | 0,48 |
| Nagel-, Abplatzung, Harz, Fugen, Bohrloch | 7 bis 51 | 0,00 | 0,00 bis 0,14 | 0,00 bis 0,08 |

## Was daraus folgt
1. **Risse:** Recall 0,2 bis 0,35, weit unter dem Ziel (0,7). Nach unserem Kriterium „schlecht“, mit einer
   Einschränkung: Risse sind als Linie sehr schmal, die Messung mit IoU 0,5 ist für sie unfair. Die zweite
   Rechnung mit IoU 0,3 (Konzept) ist noch nicht gemacht.
2. **Kodytek-Vorwissen:** hilft bei Ästen (Ast lebend 0,41 gegen 0,22), nicht bei Rissen (yolo11n-Start sogar
   besser, 0,35 gegen 0,21). Kodytek kennt Risse nicht als dünne Linien.
3. **Lernkurve:** mit halber Datenmenge sind Risse und Äste schlechter (Riss 0,10 gegen 0,21 im Härtetest). Mehr
   Daten helfen also, aber auf niedrigem Niveau, und die Läufe schwanken stark (Riss 0,12 bis 0,27). Eine
   Hochrechnung, wie viele Balken reichen, ist aus 22 Fotos nicht ehrlich möglich.
4. **Seltene Klassen:** Nagel-/Schraubloch, Abplatzung, Fugen, Harz, Bohrloch: keine Aussage. Zu wenig Beispiele,
   die Modelle sagen sie fast nie vorher. Das heißt nicht, dass sie nicht lernbar sind.
5. **Gegen KI-Sicht:** Auf Ästen und Löchern findet KI-Sicht (Claude mit Prompt) deutlich mehr (R 0,8, andere
   Messung: Treffer auf 3 mm genau). Als Vorlabel zum Bestätigen ist sie dem Modell derzeit überlegen.

## Ehrlich für Montag
- 22 Fotos reichen nicht, um ein Modell zu trainieren, das Fehlstellen verlässlich findet. Das Ergebnis zeigt den
  Datenbedarf, nicht die Grenze des Ansatzes.
- Der Weg zu mehr Daten: Vorlabeln mit KI-Sicht, Menschen bestätigen (B004 bis B008, 384 Fotos warten).
- Nicht geprüft: IoU 0,3 für Risse, Konfidenzschwelle (Standard statt 0,25), Prüfung der Modelle auf B004 bis B008.
