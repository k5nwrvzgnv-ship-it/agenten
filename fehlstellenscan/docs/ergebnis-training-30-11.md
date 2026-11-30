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

## Nachtlauf (29./30.11.2026): länger trainiert, größere Modelle, Äste zusammengelegt
Gleiche Aufteilung wie kreuz-g2 (Prüfgruppe B009, B013, B027; Härtetest B023, B025), 150 Epochen mit Abbruch bei
50 Epochen ohne Besserung, Start von den COCO-Gewichten. Gütezahl = Masken-mAP50-95 auf der Prüfgruppe.

| Lauf | Epochen (beste) | Güte Prüfgruppe | Riss Härtetest R / P | Ast Härtetest R / P |
|---|---|---|---|---|
| g2, 40 Epochen, Start yolo11n | 40 (39) | 0,139 | 0,27 / 0,70 | Ast lebend 0,17 / 0,63 |
| n, 150 Epochen | 150 (140) | 0,221 | 0,52 / 0,22 | Ast lebend 0,30 / 0,72 |
| n, Äste zusammen | 93 (84) | 0,282 | 0,35 / 0,46 | Ast 0,42 / 0,58 |
| s, 150 Epochen | 132 (82) | 0,220 | 0,40 / 0,49 | Ast lebend 0,10 / 0,56 |
| s, Äste zusammen | 117 (84) | 0,274 | 0,37 / 0,41 | Ast 0,36 / 0,84 |
| m, 150 Epochen | 105 (97) | 0,220 | 0,51 / 0,15 | Ast lebend 0,07 / 0,75 |

- Länger trainieren war der größte Gewinn: Güte 0,14 auf 0,22 ohne ein neues Foto.
- Äste zusammenlegen bringt noch einmal etwa 0,05 bis 0,06 (0,22 auf 0,28) und die beste Astzahl (Ast R 0,42 P 0,58;
  mit Modell s R 0,36 P 0,84).
- Größere Modelle (s, m) helfen bei dieser Datenmenge nicht: gleiche Güte wie n, nach etwa 80 bis 100 Epochen kein
  Fortschritt mehr, m ist beim Ast sogar schlechter.
- Risse: R 0,35 bis 0,52, aber P nur 0,15 bis 0,49. Das Modell findet mehr, liefert aber viele falsche. Weiter unter
  dem Ziel (R 0,7). Kein Durchbruch.
- Nagel-/Schraubloch in der Prüfgruppe (19 Objekte, ohne Überlappung gezählt): R 0,63 bis 0,90, P 0,75 bis 0,90. Mit
  genug Beispielen lernbar. Härtetest hat nur 7, dort keine Aussage.
- Abplatzung, Klebefuge, Bohrloch: weiter keine Aussage.
- Unsicherheit: eine Aufteilung, ein Durchlauf je Modell. Unterschiede unter etwa 0,05 können Zufall sein.

## Risse mit IoU 0,3 (30.11.2026)
Alle 18 Modelle haben am Mac Prüfgruppe und Härtetest vorhergesagt, ausgewertet am Server mit `kreuz.py auswerten`
(eigene Zuordnung der Masken, Konfidenz fest 0,25). Deshalb weichen die Zahlen bei IoU 0,5 etwas von den Tabellen
oben ab (ultralytics nennt R/P bei der Schwelle mit bestem F1). Alle Klassen: data/laeufe/kreuz/vorhersagen/iou-auswertung.json.

| Lauf | Riss Härtetest (113) R / P, IoU 0,3 | IoU 0,5 | Riss Prüfgruppe R / P, IoU 0,3 | IoU 0,5 |
|---|---|---|---|---|
| Kodytek-Start, Mittel g1 bis g4 | 0,20 / 0,57 | 0,14 / 0,39 | 0,12 / 0,65 (702) | 0,06 / 0,32 |
| yolo11n-Start, Mittel g1 bis g4 | 0,23 / 0,77 | 0,21 / 0,73 | 0,15 / 0,61 (702) | 0,09 / 0,38 |
| Kodytek, halbe Daten | 0,24 / 0,40 | 0,04 / 0,08 | 0,21 / 0,44 (702) | 0,07 / 0,14 |
| n, 150 Epochen | 0,42 / 0,74 | 0,36 / 0,63 | 0,18 / 0,65 (151) | 0,11 / 0,40 |
| n, Äste zusammen | 0,33 / 0,66 | 0,27 / 0,55 | 0,19 / 0,74 | 0,11 / 0,44 |
| s, 150 Epochen | 0,34 / 0,76 | 0,31 / 0,70 | 0,27 / 0,64 | 0,16 / 0,38 |
| s, Äste zusammen | 0,57 / 0,38 | 0,48 / 0,32 | 0,28 / 0,51 | 0,19 / 0,34 |
| m, 150 Epochen | 0,49 / 0,40 | 0,42 / 0,35 | 0,28 / 0,57 | 0,20 / 0,40 |

Prüfgruppe der kreuz-Läufe: alle vier Gruppen zusammengezählt (jedes Foto einmal), bei den Nachtläufen nur Gruppe g2.

- IoU 0,3 hebt den Riss-Recall um etwa 0,05 bis 0,10, auf der Prüfgruppe teils auf das Doppelte, aber auf niedrigem
  Stand. Bestes Ergebnis: R 0,57 (s, Äste zusammen), dann aber P 0,38. Ausgewogen am besten ist n mit 150 Epochen:
  R 0,42 bei P 0,74.
- Schluss: Die strenge Messung erklärt nur einen kleinen Teil. Die Modelle übersehen die meisten Risse wirklich, sie
  setzen sie nicht nur ungenau. Ziel R 0,7 bleibt weit weg. Nach dem Erfolgskriterium: „schlecht“ bis knapp „offen“
  (nur die Nachtläufe im Härtetest erreichen 0,4).
- Auffällig: Die Prüfgruppen-Risse (vor allem B021 mit vielen feinen Rissen) sind viel schwerer als der Härtetest.
- Äste (alle Astklassen zusammen gezählt, vertauschte Astklasse = gefunden): Härtetest R 0,34 bis 0,43, IoU 0,3 ändert
  dort kaum etwas. Äste scheitern am Finden, nicht an der Form.

## Konfidenzschwelle (30.11.2026)
Dieselben Vorhersagen der Nachtläufe, nur die Schwelle verändert (`kreuz.teil_auswerten(ordner, namen, konf)`,
alle Werte in data/laeufe/kreuz/vorhersagen/schwellen.json). Riss, IoU 0,3, R / P:

| Lauf | Teil | 0,05 | 0,10 | 0,15 | 0,25 (Standard) | 0,35 |
|---|---|---|---|---|---|---|
| n, 150 Epochen | Härtetest | 0,62 / 0,32 | 0,57 / 0,46 | 0,54 / 0,57 | 0,42 / 0,74 | 0,31 / 0,85 |
| n, 150 Epochen | Prüfgruppe | 0,40 / 0,32 | 0,33 / 0,44 | 0,27 / 0,51 | 0,18 / 0,65 | 0,15 / 0,74 |
| s, 150 Epochen | Härtetest | 0,56 / 0,39 | 0,50 / 0,52 | 0,48 / 0,64 | 0,34 / 0,76 | 0,25 / 0,82 |
| s, Äste zusammen | Härtetest | 0,73 / 0,12 | 0,68 / 0,20 | 0,64 / 0,28 | 0,57 / 0,38 | 0,53 / 0,51 |
| m, 150 Epochen | Härtetest | 0,66 / 0,14 | 0,60 / 0,22 | 0,55 / 0,27 | 0,49 / 0,40 | 0,41 / 0,49 |

- Die Schwelle verschiebt nur zwischen Finden und Fehlalarm. Kein Modell erreicht R 0,7 bei brauchbarer Präzision.
  R 0,68 gibt es nur mit P 0,20 (vier von fünf Funden falsch).
- Bester Kompromiss für Risse: n mit 150 Epochen bei 0,15: R 0,54, P 0,57 im Härtetest (Standard 0,25: 0,42 / 0,74).
  Auf der Prüfgruppe bleibt es schwach (R 0,27 bei P 0,51).
- Äste (n, Härtetest, IoU 0,3): 0,05 gibt R 0,47 P 0,51, 0,25 gibt R 0,37 P 0,70. Nagelloch (Prüfgruppe) bleibt über alle
  Schwellen bei R 0,90.
- Für ein Vorlabel, das ein Mensch bestätigt, ist eine niedrigere Schwelle (0,10 bis 0,15) sinnvoll: Fehlalarme löscht
  man schnell, übersehene Risse muss man selbst zeichnen. Für eine Aussage „erkennt Risse“ ändert die Schwelle nichts.
- Vorsicht: Die Schwelle ist hier an denselben Fotos gewählt, an denen gemessen wird, also leicht geschönt.

## Pixelmodell nur für Risse (U-Net, 30.11.2026)
Plan: docs/plan-riss-pixelmodell.md. U-Net mit ResNet34-Encoder (ImageNet), gleiche Kacheln und Aufteilung wie
nacht-n150 (Training 84 Kacheln, Prüfgruppe B009/B013/B027 21 Kacheln, Härtetest B023/B025 54 Kacheln), 150 Epochen,
49 min auf dem Mac (mps), bestes Modell nach Prüfgruppen-F1 (Epoche 137). Code: aufnahme/riss_pixel.py, mac/riss_unet.py.
Gegenüber: nacht-n150 bei Schwelle 0,15 (dort sein bestes F1). Das U-Net ist sehr sicher (fast alle Pixel nahe 0 oder 1),
seine Schwelle ändert kaum etwas, darum hier 0,5.

| Messung | Teil | U-Net R / P | n150 R / P |
|---|---|---|---|
| Pixel, Mittellinie ±3 px (F1) | Prüfgruppe | 0,58 / 0,76 (0,66) | 0,49 / 0,67 (0,57) |
| Pixel, Mittellinie ±3 px (F1) | Härtetest | 0,67 / 0,37 (0,48) | 0,59 / 0,67 (0,62) |
| Objekte, IoU 0,3 | Prüfgruppe | 0,30 / 0,48 | 0,27 / 0,51 |
| Objekte, IoU 0,3 | Härtetest | 0,57 / 0,26 | 0,54 / 0,57 |
| Klebefugen-Risse als Riss gesehen | Härtetest | 16 von 51 | 2 von 51 |

Wo die Fehlalarme im Härtetest liegen (Anteil der vorhergesagten Mittellinie, ±3 px): U-Net 37 % auf Riss, 14 % auf
Klebefugen-Riss, 4 % auf anderen Objekten, 45 % auf freiem Holz; n150 67 %, 6 %, 10 %, 18 %. Fast alles davon in B025:
das U-Net sagt dort 12.486 Pixel vorher, 857 davon auf Riss (n150: 1.336, davon 331).

- **Ziel verfehlt.** Laut Plan sollte das U-Net beim Härtetest etwa R 0,79 bei P 0,59 erreichen. Es erreicht R 0,67 bei
  P 0,37. Der Recall steigt um 0,08 bis 0,09 (Pixel) bzw. 0,03 (Objekte), nicht um 0,15.
- **Die Vermutung „die Auflösung ist schuld“ stimmt so nicht.** Mit voller Auflösung findet das Modell kaum mehr Risse.
  Beide Modelle übersehen etwa ein Drittel bis zur Hälfte der Risslänge. Das spricht für zu wenige oder zu
  uneinheitliche Beispiele, nicht für die falsche Bauart.
- **Auf bekannten Balkenarten präziser, auf einem fremden Balken unsicherer.** In der Prüfgruppe ist das U-Net
  deutlich präziser (P 0,76 gegen 0,67, F1 0,66 gegen 0,57). Dort wurde aber auch das beste Modell gewählt, das schönt
  leicht. Auf B025 markiert es viel freies Holz als Riss: Es verallgemeinert schlechter auf ein neues Holzbild.
- **Klebefugen-Risse:** Das U-Net sieht ein Drittel davon (16 von 51), ohne sie gelernt zu haben. Zählt man sie als
  richtig, steigt seine Härtetest-Präzision von 0,37 auf 0,51 (n150: 0,67 auf 0,73). Ein gemeinsames Pixelmodell für
  beide Rissklassen wäre einen Versuch wert, sobald es mehr Klebefugen-Beispiele im Training gibt.
- **B025 angesehen** (Bilder: data/laeufe/kreuz/vorhersagen/riss-unet/bilder/, je Foto U-Net links, n150 rechts; grün
  Riss markiert, blau Klebefugen-Riss markiert, gelb gefunden, rot vorhergesagt ohne Rissmarkierung). B025 ist altes,
  grau verwittertes Holz mit tiefen Rillen und aufgerissenen Fasern, B023 frisches, glattes Holz. Die Fehlalarme des
  U-Nets auf B025: ein Viertel (26 %) liegt höchstens 40 px von der Balkenkante zum Hintergrund (ausgefranste Kante,
  Schatten; n150 17 % von viel weniger), der Rest vor allem auf aufgerissenen Fasern (S1_003) und entlang der Fuge
  zwischen zwei Lamellen (S1_002, nicht markiert: vielleicht ein übersehener Klebefugen-Riss, das sollte ein Mensch
  prüfen). Auf B023 liegen die roten Stellen meist auf oder neben markierten Klebefugen-Rissen.
  Umgekehrt übersehen beide Modelle die feinen Risse im verwitterten Holz von B025 S1_001 fast ganz.
  Folgerung: Das Modell kennt verwittertes, raues Altholz und ausgefranste Kanten zu wenig. Helfen würden Trainingsfotos
  von solchem Holz (B004 bis B008 bestätigen, falls dort welches dabei ist) und Kantenbereiche als Hintergrund
  ausblenden oder gezielt mitlernen. Gezählt mit einer groben Hintergrunderkennung (bläulich und dunkel), nicht exakt.
- Nicht geprüft: mehrere Läufe mit anderer Saat (ein Lauf schwankt, siehe Prüfgruppen-F1 zwischen den Epochen),
  Mittelung U-Net und n150.
