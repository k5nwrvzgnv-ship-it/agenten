# Recherche: Welche Trainingsexperimente bringen bei Rissen und Ästen am meisten? (01.12.2026)

Recherche über Nacht, nur gelesen und gerechnet, nichts trainiert, nichts installiert, kein Code im Repo geändert.
Auswerteskripte lagen im Scratchpad dieser Sitzung (a1_fehler.py, a1_fa.py, a2_zaehlen.py, a2_bootstrap.py,
a5_maskenziel.py), alle Läufe mit `systemd-run --user --scope -p MemoryMax=1500M`. Protokoll für den späteren Agenten:
docs/plan-trainingsagent.md.

## Kurzfassung
1. Die meisten Fehler liegen nicht an der Bauart, sondern an zwei Dingen: grau verwittertes Holz (Risse auf B025 S1 001
   0 von 9, B025 gesamt 1 von 11; Äste auf B025/B027 1 von 19) und uneinheitliche Klassengrenzen (Risse in Abplatzungen,
   an Löchern und Ästen: 21 von 38 übersehenen Rissen der Prüfgruppe). Kachelränder erklären nichts; die Rissbreite trennt
   im Härtetest nicht, in der Prüfgruppe sind übersehene Risse aber dünner (dunkle Breite 3,2 gegen 5,2 px).
2. Die bisherigen Unterschiede (40 gegen 150 Epochen, n/s/m, halb gegen voll, YOLO gegen U-Net) sind nicht entscheidbar:
   je ein Lauf, eine Gruppe von 3 Balken oder 6 Härtetest-Fotos, Seed-Rauschen nie gemessen, und best.pt wurde auf
   derselben Prüfgruppe ausgewählt, auf der verglichen wird. Am ehesten trägt: Kodytek-Start verschiebt Äste zu mehr
   Recall und weniger Präzision (über 12 Balken und je vier Modelle), und m verliert Präzision.
3. Halb gegen voll zeigt bei Rissen keinen Datengewinn (F1 0,54 gegen 0,52). Eine Hochrechnung „wie viele Fotos für R 0,7“
   ist aus diesen zwei Punkten nicht möglich. Mehr Daten helfen nach Befund A1 vermutlich vor allem, wenn es die fehlenden
   sind: verwittertes Holz und Abplatzungen. B004 bis B008 (384 wartende Fotos) sind frisches bzw. gehobeltes Holz.
4. Eine Obergrenze (Mensch gegen Mensch) gibt es noch nicht: Alle 22 Fotos stammen vom Login „felix“. Das Ziel R 0,7
   ist damit unbelegt. Messschieber-Werte vom 27.11. liegen nicht auf dem Server, die Astmaße sind nicht prüfbar.
5. Reihenfolge: erst Referenz, Rauschen und Obergrenze messen (E1, E2), dann Labelrichtlinie v2 (E3) und Daten (E4 Jans
   B004-Fotos, E5 gezielt verwittertes Holz); Trainingsparameter (Copy-Paste, Kodytek-Start, Hintergrund) erst danach.

---

## Teil A: Befund aus den eigenen Daten

Grundlage: Vorhersagen in data/laeufe/kreuz/vorhersagen/ (18 YOLO-Läufe, riss-unet), Zuschnitte der Fotos in
data/neurolign/aufnahmen/*/zuschnitt/ (auf dem Server vorhanden, keine Rohbilder geholt). Für A1 wurden die Kacheln je
Foto wieder zusammengesetzt (Vorhersagen der überlappenden Kacheln vereinigt), Objekte also je Foto gezählt, nicht je
Kachel. Darum 51 Risse im Härtetest statt der 113 Kachel-Objekte im Ergebnisdokument vom 30.11.

**Härtetest ist verbraucht.** Seine Zahlen sind seit dem 30.11. bekannt, die Schwelle 0,15 für n150 wurde dort
gewählt (Ergebnisdokument). Alle Härtetest-Zahlen hier gelten als zweite Prüfung, nicht als unberührter Test. Begründet
wird jede Entscheidung mit der Prüfgruppe; wo nur der Härtetest etwas zeigt, steht das dabei.

**Auswahl auf der Prüfgruppe.** In allen Kreuz- und Nachtläufen ist die Prüfgruppe zugleich ultralytics' val-Teil.
best.pt wird danach gewählt (fitness = mAP50-95 Box plus Maske, ul/ultralytics/utils/metrics.py Zeile 1015 ff.), der
Abbruch nach 50 Epochen ohne Besserung ebenso. Das U-Net wählt sein bestes Modell nach Prüfgruppen-F1, also nach der
Kennzahl, die danach verglichen wird. Alle Prüfgruppen-Zahlen sind darum leicht geschönt, beim U-Net am stärksten.
Der Plan für den Agenten schließt das aus (feste Epochenzahl, last.pt).

Maßstab: Zuschnitt B023 225,6 mm breit (voll_mm 421,69 × Zuschnittbreite 0,535) auf 2837 px, also etwa 0,08 mm je px.
Laut einmessung.json hat das Originalfoto 0,105 mm je px; der Zuschnitt ist demnach hochskaliert. Die Schärfe entspricht
eher 0,1 mm je px. Ein 3-px-Riss ist also etwa 0,25 bis 0,3 mm breit.

### A1. Fehleranalyse: übersehene und falsche Objekte

**Messung.** Riss gilt als gefunden, wenn mindestens die Hälfte seiner Mittellinie höchstens 3 px von der vorhergesagten
Mittellinie liegt (wie riss_pixel.getroffen). nacht-n150 bei Konfidenz 0,15 (sein bestes F1, am Härtetest gewählt), riss-unet bei 0,5. Äste:
alle Astklassen als Gruppe, Masken-IoU ab 0,3, Konfidenz 0,25, nacht-n150. Je Objekt gemessen: Länge, Breite der Markierung
(Fläche durch Mittellinienlänge), dunkle Breite im Bild (Pixel im Band ±6 px, die 1,5 Standardabweichungen dunkler sind als
der Ring 6 bis 15 px daneben), Kontrast (Ring minus Mittellinie in Standardabweichungen des Rings), Abstand zu Balkenkante
(dunkler bzw. bläulicher Hintergrund), Fuge und anderen Markierungen, Lage zu den Kachelrändern. Danach habe ich alle
übersehenen Objekte und die 24 längsten Fehlalarme je Teil als Ausschnitt angesehen und eine Hauptursache vergeben
(Reihenfolge: Kante, Klassengrenze, Verwitterung, wenig Kontrast, unklar). Die Sichtzuordnung ist ein Urteil von Claude,
nicht von Felix; die Ausschnitte lagen im Scratchpad (riss_ueb_*.jpg, ast_ueb.jpg, fa_*.jpg).

**Risse, nacht-n150 (0,15):** Härtetest 34 von 51 gefunden, Prüfgruppe (g2: B009, B013, B027) 20 von 58.
riss-unet: Härtetest 38 von 51, Prüfgruppe 23 von 58.

| Ursache (übersehene Risse, n150) | Härtetest | Prüfgruppe | Beispiele (Foto, Mitte x,y in px des Zuschnitts) |
|---|---|---|---|
| Verwitterung: graue, gerillte Oberfläche, Riss sieht aus wie Rille | 6 | 14 | B025 S1 001 (424,2378), (2304,146); B027 S1 001 (1547,2478), (1894,2189) |
| Klassengrenze, Label fraglich: Riss in Abplatzung, an Nagelloch, Höhle oder Ast | 4 | 21 | B013 S1 001 (756,1313), (950,85), (907,1638); B025 S1 001 (1585,1402) |
| Balkenkante (ausgefranst, Schatten) | 3 | 1 | B023 S1 001 (307,2480); B025 S1 001 (2765,222); B009 S1 001 (148,2533) |
| Wenig Kontrast in frischem Holz (kurz, blass) | 2 | 0 | B023 S1 002 (240,2451); B023 S1 003 (1618,2010) |
| Unklar (deutlicher, gerader Riss, trotzdem übersehen; in BSH evtl. Fuge) | 2 | 2 | B023 S1 003 (514,1325), (2122,1085); B013 S1 001 (867,974) |
| Zu dünn in Pixeln (als Hauptursache nicht vergeben) | 0 | 0 | dunkle Breite übersehen / gefunden: Härtetest 3,3 / 3,2 px, Prüfgruppe 3,2 / 5,2 px |
| Kachelrand | 0 | 0 | kein Rissstück liegt nur am Rand einer Kachel (Überlappung rund 500 px) |
| **Summe** | **17** | **38** | |

- Je Foto: B023 S1 001 (frisches BSH) 30 von 32 gefunden, B025 S1 001 (grau verwittert) 0 von 9, B027 S1 001 (grau)
  3 von 16, B013 S1 001 (Abplatzungen) 15 von 37. Das Holzbild entscheidet mehr als alles andere.
- Übersehene Risse haben weniger Kontrast (Median 1,7 gegen 3,7 Standardabweichungen im Härtetest, 2,1 gegen 4,2 in der
  Prüfgruppe). Bei der Breite trennt sich das Bild: Im Härtetest sind übersehene Risse nicht dünner (und breiter
  markiert, Median 6,1 gegen 4,2 px, weil in B025 Höhlen und Rillen großzügig als Riss umfahren sind). In der Prüfgruppe
  sind übersehene Risse dünner (dunkle Breite 3,2 gegen 5,2 px). „Zu dünn“ ist dort also eine Mitursache, die sich mit
  Verwitterung und Klassengrenze überlagert; ich habe sie nicht als Hauptursache gezählt.
- Ein Foto trägt den Härtetest: 32 der 51 Risse liegen auf B023 S1 001.
- In B013 liegen viele kurze, parallele Rissstücke innerhalb großer Abplatzungs-Umrisse. Ob ein Spalt in einer
  Abplatzung ein eigener Riss ist, regelt die Labelrichtlinie nicht. Das Modell kann diese Stücke kaum konsistent lernen.
- B025 S1 003 hat sichtbar viele dunkle Längsspalten, markiert ist ein Riss. Dort sind 20 % (n150) bzw. 35 % (U-Net) der
  Fehlalarm-Länge des Härtetests „freies Holz“. Ob das Risse oder Verwitterungsrillen sind, muss ein Mensch entscheiden.

**Riss-Fehlalarme, Anteil an der falschen Mittellinienlänge** (automatisch, erste zutreffende Kategorie; „in Rissfläche“
= innerhalb eines markierten Risses, aber mehr als 3 px neben dessen Mittellinie):

| Lauf, Teil | falsch (px) | in Rissfläche | Fuge, Klebefugen-Riss | anderes markiertes Objekt | Balkenkante | freies Holz |
|---|---|---|---|---|---|---|
| n150, Härtetest | 3626 | 3 % | 20 % | 25 % | 0 % | 53 % |
| n150, Prüfgruppe | 5095 | 15 % | 0 % | 63 % | 0 % | 22 % |
| U-Net, Härtetest | 11473 | 1 % | 22 % | 9 % | 21 % | 47 % |
| U-Net, Prüfgruppe | 3082 | 39 % | 0 % | 13 % | 8 % | 40 % |

Sichtprüfung der 24 längsten Stücke je Zeile: „freies Holz“ ist im Härtetest bei n150 vor allem Maserung (dunkle
Jahrringgrenzen in B023, 4 von 24) und Versatz neben markierten Rissen (4), bei beiden Modellen dazu vermutlich nicht
markierte Risse (n150 2, U-Net 3 von 24, B025 S1 003). In der Prüfgruppe liegt ein Großteil auf breiten, offenen Rissen
in B027, deren Umriss beide Spaltränder umfährt (n150 7, U-Net 11 von 24): Das Modell trifft den Spalt, aber nicht auf
3 px die gerechnete Mittellinie. Das ist eine Schwäche der Messung, kein echter Fehlalarm. Dazu Risse in Ästen, die als
„Ast mit Riss“ markiert sind (n150 3, U-Net 2). Die automatische Kantenerkennung findet bei n150 0 %, die Sichtprüfung
2 von 24 Stücken an der Kante; die Hintergrunderkennung (dunkel oder bläulich) ist grob.

**Äste, nacht-n150 (IoU 0,3, Gruppe):** Härtetest 12 von 34 gefunden, Prüfgruppe 9 von 19. Fast kein übersehener Ast hat
eine Vorhersage in der Nähe (31 von 32 mit höchster IoU unter 0,1): Äste scheitern am Finden, nicht an der Form.

| Ursache (übersehene Äste) | Anzahl | Beispiele |
|---|---|---|
| Verwitterung: grau, kontrastarm (B025, B027) | 16 | B025 S1 001 dead (Mitte etwa 1200,1150); B027 S1 001 sechs von sechs übersehen |
| Am Balkenrand angeschnitten | 5 | B023 S1 001 live am linken Rand; B025 S1 003 großer Ast am Rand |
| An einer Klebefuge angeschnitten (BSH, halber Ast) | 5 | B023 S1 003 drei Äste, B023 S1 002 einer |
| Überlagert von Riss oder Abplatzung | 3 | B013 S1 001 |
| Großer, deutlicher Ast in frischem Holz, trotzdem übersehen | 2 | B023 S1 002 (live, 270 px), B023 S1 003 (239 px) |
| Label fraglich (große, diffuse Fläche als Ast tot) | 1 | B025 S1 001 (460 px kurze Achse) |
| **Summe** | **32** | |

- Gefunden je Zustand: frisch (B023) 11 von 21, grau verwittert (B025, B027) 1 von 19, B009 5 von 6, B013 4 von 7.
- Im Härtetest sind übersehene Äste größer als gefundene (kurze Achse Median 125 px, etwa 10 mm, gegen 42 px, etwa
  3,4 mm) und kontrastärmer (1,2 gegen 2,8). In der Prüfgruppe gilt das nicht (84 gegen 94 px). Das umgekehrte
  Kodytek-Muster (dort fallen kleine Äste ab) ist also nur ein Härtetest-Befund, vermutlich durch die großen Äste in B025.
- Ast-Fehlalarme sind selten: Härtetest 7 (3 ungenau oder doppelt auf einem Ast, 3 auf anderen markierten Objekten),
  Prüfgruppe 4 (alle ungenau auf einem Ast).

**Vergleich mit Kodytek.** Das Paper (Kodytek et al. 2022, unterlagen/) nennt für seinen ResNet-50-Detektor nur eine
„accuracy of 81%“ ohne Klassen, ohne Schwelle und ohne Definition. Für einen Vergleich je Klasse taugt es nicht. Unser
eigenes Modell auf Kodytek-Daten (kodytek-seg1-n1280, val 2.026 Bilder, IoU 0,5, Konfidenz 0,25, STATUS): Ast lebend
R 0,85 P 0,81, Ast tot R 0,80 P 0,81, Äste ab 5 mm kurzer Achse R 0,85 bis 0,91, unter 5 mm 0,65 bis 0,72. Auf Altholz
(IoU 0,3 und vertauschte Astklasse zählt als gefunden, also milder gemessen): Ast-Gruppe Härtetest R 0,37 P 0,70 (n150),
Prüfgruppen g1 bis g4 R 0,48 P 0,50 (Kodytek-Start, 40 Epochen). Der Abstand beträgt rund 0,4 im Recall. Fair ist der
Vergleich nicht: Kodytek wird in der eigenen Verteilung gemessen (zufällige Teilung, 16.068 Trainingsbilder, frisch
gesägte Bretter, gleiches Licht), wir auf fremden Balken mit 10 bis 14 Trainingsfotos. Schon auf frischem B023 findet
n150 nur 11 von 21 Ästen. Der Abstand liegt also an der Datenmenge und am Holzzustand; A1 zeigt zusätzlich, welche Äste
fehlen (graues Holz, angeschnittene Äste).

**Astmaße gegen Messschieber: Lücke.** data/messung/ enthält nur die leere Vorlage vom 23.11. (messprotokoll-27-11.pdf),
eine messung.csv gibt es auf dem Server nicht. Ein Vergleich ist erst möglich, wenn die Zettel vom 27.11. als CSV vorliegen
und `balken.py karte` für die Messbalken gelaufen ist. Bis dahin gibt es nur die Abweichung auf Kodytek: Vorhersage im
Mittel 0,87 mm breiter als die Markierung (sd 2,2 mm, n 3.027). Dazu kommt: Mit Ast-R 0,37 würde ein Großteil der
gemessenen Äste gar nicht gefunden.

### A2. Rauschen

**Messung.** Zählung je Kachel für alle 18 Läufe und das U-Net (Objekte IoU 0,3 bei Konfidenz 0,25; Riss-Pixel ±3 px bei
0,15 bzw. U-Net 0,5), danach 4000 Bootstrap-Ziehungen. Prüfgruppen über Balken gezogen, der Härtetest über seine 6 Fotos
(nur 2 Balken, über Balken ziehen ergibt nichts). Vergleiche gepaart: beide Läufe auf derselben Ziehung. Die Kachelzählung
zählt überlappende Objekte mehrfach, auf beiden Seiten gleich.

**Streuung der vier Kreuzmodelle auf denselben 6 Härtetest-Fotos** (gleiche Konfiguration, andere Trainingsbalken):

| Konfiguration | Riss Objekte R je g1..g4 (sd) | Riss Pixel R je g1..g4 (sd) | Ast R je g1..g4 (sd) |
|---|---|---|---|
| Kodytek-Start | 0,13 0,20 0,24 0,24 (0,05) | 0,35 0,24 0,28 0,26 (0,05) | 0,44 0,45 0,38 0,39 (0,03) |
| yolo11n-Start | 0,04 0,29 0,35 0,23 (0,13) | 0,09 0,47 0,51 0,43 (0,19) | 0,37 0,35 0,23 0,40 (0,08) |
| Kodytek, halbe Daten | 0,32 0,20 0,02 0,41 (0,17) | 0,50 0,40 0,21 0,49 (0,13) | 0,44 0,42 0,39 0,43 (0,02) |

Ein Lauf fällt aus: g1 mit yolo11n-Start (Riss 0,04 bzw. 0,09). g1 trainiert ohne B021 (2 Fotos, 143 Objekte, als
Kachel-Objekte 359), aber das tun auch alle vier halb-Läufe, und g1-kodytek (0,35) und g1-halb (0,50) liegen ohne B021
sogar am höchsten ihrer Konfiguration. Ob der Ausreißer an B021 oder am Zufall liegt, ist offen. Ohne g1 streuen die
Kodytek- und yolo11n-Läufe im Riss-Pixel-R nur um 0,02 bis 0,04, die halb-Läufe um 0,13 bis 0,14. Diese Streuung
misst andere Trainingsbalken, nicht den Zufall des Trainings: Reines Seed-Rauschen ist nie gemessen worden. Für
Vergleiche mit denselben Trainingsdaten (n/s/m, 40/150 Epochen, n150 gegen U-Net) ist das Rauschband darum unbekannt.

**Einzelwerte mit 95-%-Intervall (Auswahl):**

| Lauf | Teil | Riss Pixel R / P | Riss Objekt R | Ast R / P |
|---|---|---|---|---|
| Kodytek-Start, g1-4 gepoolt | Prüfgruppen (12 Balken) | 0,44 [0,35; 0,49] / 0,64 [0,49; 0,74] | 0,12 [0,09; 0,19] | 0,48 [0,34; 0,60] / 0,50 [0,30; 0,72] |
| yolo11n-Start, g1-4 gepoolt | Prüfgruppen | 0,36 [0,26; 0,49] / 0,71 [0,50; 0,87] | 0,15 [0,10; 0,26] | 0,25 [0,14; 0,37] / 0,71 [0,52; 0,87] |
| nacht-n150 | Härtetest (6 Fotos) | 0,59 [0,07; 0,89] / 0,67 [0,15; 0,81] | 0,43 [0,03; 0,55] | 0,37 [0,16; 0,52] / 0,70 [0,57; 0,90] |
| nacht-n150 | Prüfgruppe g2 (3 Balken) | 0,49 [0,28; 0,60] / 0,67 [0,39; 0,72] | 0,19 [0,07; 0,25] | 0,52 [0,18; 0,81] / 0,79 [0,73; 1,00] |
| riss-unet | Härtetest | 0,67 [0,28; 0,89] / 0,37 [0,06; 0,65] | 0,57 [0,20; 0,68] | – |
| riss-unet | Prüfgruppe g2 | 0,58 [0,39; 0,71] / 0,76 [0,53; 0,89] | 0,31 [0,19; 0,50] | – |

Mit 3 Balken gibt es nur 10 verschiedene Ziehungen, das Perzentil-Intervall ist dann praktisch die Spannweite der
Balkenwerte; mit 6 Fotos ist es kaum besser. In den gepoolten Prüfgruppen stellt B021 36 bis 38 % der Riss-Objekte und
der Risslänge. Eine einzelne Gruppe oder der Härtetest allein können Unterschiede unter etwa 0,2 nicht auflösen.

**Bisherige Unterschiede, gepaart (B minus A, 95-%-Intervall):**

| Vergleich | Teil | Riss Pixel ΔR | Riss Pixel ΔP | Ast ΔR | Ast ΔP | Urteil |
|---|---|---|---|---|---|---|
| 40 → 150 Epochen (g2-standard → n150) | Härtetest | +0,12 [−0,06; +0,26] | −0,05 [−0,15; +0,14] | +0,02 [−0,10; +0,13] | +0,04 | im Rauschen |
| 40 → 150 Epochen | Prüfgruppe g2 | +0,20 [−0,02; +0,24] | −0,11 | +0,31 [+0,18; +0,38] | −0,05 | nicht entscheidbar (1 Lauf, 3 Balken); plausibel, weil die 40er nicht fertig waren (A3) |
| n → s (150 Epochen) | Härtetest / g2 | −0,06 / +0,01 | +0,06 / +0,03 | −0,01 / −0,19 [−0,37; −0,06] | | kein Gewinn erkennbar |
| n → m | Härtetest / g2 | +0,03 / −0,03 | −0,33 [−0,41; −0,06] / −0,17 [−0,36; +0,04] | −0,01 / −0,35 [−0,58; −0,12] | −0,08 / −0,27 | schlechter auf beiden Teilen |
| Äste getrennt → zusammen (n150) | Härtetest / g2 | −0,13 / −0,05 | −0,11 / +0,18 | +0,06 [+0,02; +0,11] / −0,10 [−0,12; −0,06] | | widersprüchlich |
| Kodytek → yolo11n-Start, g1-4 gepoolt | Prüfgruppen | −0,07 [−0,15; +0,04] | +0,07 [−0,02; +0,17] | −0,24 [−0,34; −0,12] | +0,22 [+0,03; +0,42] | Ast: Kodytek mehr R, weniger P |
| halb → voll (Kodytek), g1-4 gepoolt | Prüfgruppen | −0,12 [−0,23; +0,04] | +0,12 [−0,20; +0,26] | +0,06 [−0,02; +0,15] | +0,03 | im Rauschen |
| n150 (0,15) → U-Net (0,5) | Härtetest | +0,09 [−0,01; +0,23] | −0,30 [−0,43; +0,07] | | | im Rauschen, P schlechter |
| n150 (0,15) → U-Net (0,5) | Prüfgruppe g2 | +0,08 [+0,06; +0,22] | +0,09 [−0,09; +0,30] | | | nicht entscheidbar (1 Lauf, 3 Balken, U-Net auf dieser Gruppe ausgewählt) |

- Die gepaarten Intervalle enthalten nur das Rauschen der Fotos, nicht das des Trainings, und das ist unbekannt. Kein
  Unterschied der Tabelle ist gegen beide Rauschquellen gesichert.
- Am ehesten echt: Kodytek-Start verschiebt Äste zu mehr Recall (+0,24) bei weniger Präzision (−0,22), über 12 Balken und
  vier Modelle je Seite. Das ist eher eine andere Kalibrierung als ein besseres Modell. Und m verliert auf Härtetest und
  g2 Präzision bzw. Ast-Recall.
- „Länger trainieren war der größte Gewinn“ und „U-Net hebt den Recall nicht“ aus dem Ergebnisdokument sind beide mit
  einer Gruppe und einem Lauf gemessen. Beide Aussagen sind mit dem Rauschen vereinbar, aber nicht belegt.

### A3. Lernkurven

**results.csv.** Die 40-Epochen-Läufe (13) enden fast alle noch steigend: best.pt (fitness = mAP50-95 Box plus Maske)
liegt in 9 von 13 Läufen bei Epoche 36 bis 40 (Ausnahmen g1-halb 34, g3-halb 4, g3-standard 28, g4-standard 30). Die
Läufe waren nicht auskonvergiert. Die 150-Epochen-Läufe: nacht-n150 hat den kleinsten Prüf-Seg-Verlust in Epoche 37,
danach liegt er zwischen 3,22 und 3,91, während der Trainings-Seg-Verlust weiter fällt (3,10 in Epoche 10, 1,62 in
Epoche 150). Die Masken-mAP50-95 steigt bis etwa Epoche 60 (0,196) und schwankt danach zwischen 0,17 und 0,22. Das
Muster ist überangepasst nach dem Verlust und auf einem Plateau nach der Gütezahl: zu wenige oder zu uneinheitliche
Daten, nicht zu kurzes Training. best.pt liegt bei n in Epoche 119, bei s in 82, bei m in 55; größere Modelle erreichen
ihr Bestes früher und nicht höher. Die Prüfgüte springt von Epoche zu Epoche um bis zu 0,1 (21 Kacheln), die Wahl von
best.pt ist darum vom Zufall geprägt und schönt die Prüfgruppen-Zahl.

**Halb gegen voll** (Kodytek-Start, 40 Epochen, g1-4 gepoolt; im Mittel 7,5 gegen 12 Trainingsfotos, 45 gegen 79 Kacheln):

| Klasse | halb R / P / F1 | voll R / P / F1 |
|---|---|---|
| Riss Pixel (0,15) | 0,56 / 0,52 / 0,54 | 0,44 / 0,64 / 0,52 |
| Ast (IoU 0,3) | 0,43 / 0,47 / 0,45 | 0,48 / 0,50 / 0,49 |

- Bei Rissen verschiebt mehr Daten nur zwischen Recall und Präzision, F1 bleibt gleich. Eine Steigung gibt es nicht,
  also auch keine Hochrechnung. Zusätzlich vermischt: „halb“ lässt bestimmte Balken weg (in allen vier halb-Läufen
  fehlt B021 im Training), die Läufe sind nicht fertig trainiert.
- Bei Ästen F1 0,45 auf 0,49. Rechnet man das als Potenzgesetz (F1 ∝ Fotos^b) hoch, ergibt b ≈ 0,2 und für F1 0,7
  etwa 6-mal so viele Fotos (rund 75). Das Intervall des Unterschieds (Ast ΔR −0,02 bis +0,15) schließt aber auch eine
  Steigung 0 ein, dann wäre die benötigte Zahl unbegrenzt. **Zwei Punkte reichen nicht.** Ehrlich ist nur: Die Zahl der
  Fotos allein ist mit diesen Läufen nicht messbar. Nach A1 zählt vermutlich die Zusammensetzung (Holzzustand).
- Was eine Lernkurve bräuchte: mindestens drei Datenmengen mit derselben Zusammensetzung (z. B. je Zustand anteilig 1/3,
  2/3, alle), feste 150 Epochen, mehrere Seeds, feste Prüfgruppen g1 bis g4. Ein erster dritter Punkt ohne Fototermin:
  Jans bestätigte B004-Fotos (14 Fotos tragen Objekte mit a=jan) als Zuwachs im Training (E4).

### A4. Obergrenze der Labels
- **Mensch gegen Mensch: nichts vorhanden.** Laut Verlauf (labels/*.verlauf.jsonl) sind alle 22 bestätigten Fotos von
  kreuz-1 vom Login „felix“ gespeichert, ihre Objekte tragen a=felix. Jan hat später Fotos von B004 bestätigt (nicht in
  kreuz-1), aber keine von Felix' Fotos doppelt. Ob dahinter immer Felix saß, steht nicht in den
  Daten. Die geplanten 20 doppelt gelabelten Bilder (labelrichtlinie.md, Abschnitt 4) und die Zweitmessung von 5 Ästen
  (messprotokoll-27-11.md) liegen nicht vor.
- **KI-Sicht gegen Felix** (8 Fotos, Treffer = halbe Objektfläche im 3-mm-Umkreis, STATUS): Ast R 0,79 P 0,89, Loch
  R 0,80 P 0,95, Abplatzung R 0,59 P 0,76, Riss R 0,25 P 0,61. Das ist Modell gegen Mensch mit anderer Metrik, keine
  Obergrenze.
- **Folge:** Das Ziel „Riss R 0,7“ aus dem Konzept ist nicht an einer Übereinstimmung zwischen Menschen geeicht. Nach
  A1 (Rillen gegen Risse in B025, Risse in Abplatzungen in B013, breite Spalten in B027) ist zu erwarten, dass zwei
  Menschen bei Rissen deutlich auseinanderliegen. Messplan: docs/plan-trainingsagent.md, Abschnitt 3 (5 Fotos, zweite
  Person blind, gleiche Metrik wie beim Modell, 3 bis 5 Labelstunden). Bis dahin setzt dieses Dokument nur relative Ziele.

### A5. Standards von ultralytics, die dünnen Rissen schaden könnten
Am Mac lief ultralytics **8.4.210** (aus best.pt gelesen; args.yaml nennt die Version nicht). Auf dem Server ist
ultralytics nicht installiert. Ich habe das Wheel 8.4.210 von PyPI nur heruntergeladen und entpackt (nicht installiert,
nicht ausgeführt) und den Quellcode gelesen. Die Werte der Läufe stehen in runs/*/args.yaml.

| Einstellung (Lauf) | Was der Code tut (Datei) | Folge für unsere Risse |
|---|---|---|
| mask_ratio 4, overlap_mask True | Ziel-Maske: fillPoly in voller Größe, dann cv2.resize auf 1/4 (data/utils.py polygon2mask) | Nachgerechnet an den 264 Riss-Objekten der 75 Prüf- und Härtetest-Kacheln: Fläche im verkleinerten Ziel (hochgerechnet) zu Fläche der Markierung 0,994 (ein Flächenverhältnis, keine Überdeckung; an künstlichen Linien von 2 bis 8 px 1,07 bis 1,2), kein Objekt verschwindet. Schmale Linien werden 4-px-Blöcke. Schadet der Form, nicht dem Finden. |
| retina_masks False (Vorhersage) | Masken aus 1/4-Prototypen hochskaliert | Vorhergesagte Risse mindestens rund 4 px breit; mit 3 px Toleranz auf der Mittellinie kaum relevant. |
| Seg-Verlust | BCE je Objekt, gemittelt über dessen Box, kein Dice (utils/loss.py single_mask_loss) | Bei schrägen, dünnen Rissen ist der Rissanteil in der Box klein, das Modell lernt dort vor allem Hintergrund. Plausibel, nicht gemessen. |
| scale 0,5, translate 0,1, mosaic 1,0 (close_mosaic 10) | RandomPerspective nach Mosaik, Skalierung 0,5 bis 1,5; danach box_candidates: Box breiter und höher als 2 px, Seitenverhältnis unter 100 (data/augment.py) | Verwerfen schmaler Riss-Objekte nachgerechnet: erwartet 2 % der Objekte je Durchgang. Ein verworfenes Objekt wird für diesen Durchgang Hintergrund. Kleiner Effekt. Bei Skalierung 0,5 wird ein 3-px-Riss 1,5 px breit. |
| Anker-Zuordnung | Boxseiten unter der Schrittweite werden auf die Schrittweite vergrößert (utils/tal.py select_candidates_in_gts) | Schmale Boxen bekommen Anker. Kein Schaden. |
| imgsz 1280 bei Kacheln 1280 | Training und Vorhersage ohne Verkleinerung (kreuz.py: predict imgsz=1280) | Passt. |
| copy_paste 0,0 | Copy-Paste ist da (Modus flip: gespiegelte Objekte desselben Bildes; mixup: Objekte eines anderen Bildes) | Ungenutzt, siehe E6. |
| Aufgabe „semantic“ (neu in dieser Version, yolo26n-sem) | Kopf rechnet auf 1/8 der Auflösung, Verlust CE plus Dice nach bilinearem Hochskalieren (nn/modules/head.py SemanticSegment) | Für 3-px-Risse gröber als YOLO-seg (1/4) und das U-Net (voll). Keine Alternative zum U-Net. |

Schluss A5: Kein Standard von ultralytics erklärt die übersehenen Risse allein. Das passt zum U-Net, das trotz voller
Auflösung ähnlich viele Risse übersieht. Einschränkung: In der Prüfgruppe sind übersehene Risse dünner (A1); dort
können Skalierung 0,5 und der Box-gemittelte Verlust mitwirken. Das ließe sich als eigenes Experiment prüfen (scale 0,2),
es steht wegen der schwachen Belege nicht in der Rangliste.

---

## Teil B: Primärquellen
Gelesen über arXiv bzw. ar5iv. Wo ein Abruf abgeschnitten war, ist das vermerkt; Zahlen nur aus dem gelesenen Text.
Keine Blogs, keine Herstellertexte.

| Quelle | Daten | Gemessener Gewinn (Ausgangswert) | Code | Übertragbar auf 20 bis 100 Fotos? |
|---|---|---|---|---|
| Shit et al., clDice, CVPR 2021, arXiv 2003.07311 | DRIVE (Netzhautgefäße), Massachusetts Roads, CREMI; 3-fach Kreuzvalidierung; Bildzahlen im gelesenen Text nicht genannt | U-Net, soft-Dice → soft-clDice: DRIVE Dice 74,25 → 75,21, clDice 75,71 → 76,86; Roads Dice 76,23 → 76,66 (α 0,1), clDice 86,83 → 88,17 (α 0,5); Betti-Fehler deutlich kleiner (Roads β0 0,49 → 0,31 bis 0,38). α je Datensatz zu wählen. | github.com/jocpae/clDice | Gewinn beim Recall der Fläche um 1 Punkt, vor allem Topologie. Bei uns ist Finden das Problem, nicht Zusammenhang. Klein. |
| Kirchhoff et al., Skeleton Recall Loss, ECCV 2024, arXiv 2404.03010 | Roads 804, DRIVE 20, Cracks (Beton) 5388 Proben, 2D; nnU-Net | nnU-Net → +Skeleton Recall: Cracks Dice 94,59 → 94,88, clDice 95,76 → 96,04; DRIVE β0-Fehler 57,0 → 38,75; Roads Dice 78,99 → 79,25. Kosten: +8 % Zeit, +2 % Speicher (clDice +88 % / +52 %). | github.com/MIC-DKFZ/Skeleton-Recall | Billig einzubauen (Skelett der Markierung auf der CPU), Gewinn bei Rissen unter 0,5 Dice-Punkten. Unter unserem Rauschen. |
| Yang et al., FPHBN, IEEE T-ITS 2019, arXiv 1901.06340 | Training CRACK500 (250 Fotos, zerteilt 1896), Test auf 4 fremden Riss-Datensätzen (GAPs384, Cracktree200 206, CFD 118, AEL 58) | ODS-F auf eigenem Datensatz 0,604, auf fremden 0,220 / 0,517 / 0,683 / 0,492 (Mittel 0,478 ± 0,192). Ablation nur AIU: HED 0,541 → +Pyramide 0,553 → +Boosting 0,560. | im gelesenen Text keine Angabe | Ja, als Warnung: Ein Rissmodell verliert auf fremdem Holz-/Belagbild viel mehr als jede Architekturänderung bringt (vgl. B025). |
| Božič, Tabernik, Skočaj, Mixed supervision, Computers in Industry 2021, arXiv 2104.06064 | KolektorSDD 52 positive / 347 negative; KolektorSDD2 Training 246 positive / 2085 negative; Bild-AP | KSDD2: nur Bildlabels AP 73,3 → mit 16 pixelgenau markierten Fehlerbildern 83,2 → alle 95,4. KSDD: 0 → 5 markierte Fehlerbilder AP 93,4 → 99,1. | github.com/vicoslab/mixed-segdec-net-comind2021 (Lizenz im Paper nicht genannt) | Ja: Wenige genaue Beispiele des richtigen Typs bringen viel. Messgröße ist Bild-AP, nicht Pixel-Recall. |
| Ghiasi et al., Simple Copy-Paste, CVPR 2021, arXiv 2012.07177 | COCO (Anteile), LVIS | 10 % COCO: +6,9 Box-AP über Standard-Skalierung, +4,8 über starke; volle Daten mit starker Skalierung: +0,8 Masken-AP im Mittel; LVIS seltene Klassen +6,1 Masken-AP. Ohne Überblendung gleich gut. | nicht im Paper; in ultralytics eingebaut | Teilweise: Gewinn wächst mit wenig Daten. Für dünne Risse ungeprüft; im Modus flip kommen nur Objekte desselben Bildes zurück, keine neuen Hölzer. |
| Zoph et al., Rethinking Pre-training and Self-training, NeurIPS 2020, arXiv 2006.06882 | COCO 20/50/100 %, unbeschriftet ImageNet 1,2 Mio.; PASCAL VOC Segmentierung | Selbsttraining ohne Vortraining +1,3 bis +3,4 AP (20 % COCO: 30,7 → 34,1), mit starkem Vortraining (ImageNet++) nur +0,8 bis +1,6. ImageNet-Vortraining hilft mit 20 % (+2,6), schadet mit allen Daten und starker Augmentierung (−1,0). VOC mIoU +1,5. | im gelesenen Text keine Angabe | Begrenzt: Lehrermodelle dort sind stark. Unser Lehrer findet 40 bis 60 % der Risse, Pseudo-Labels würden die Lücken (verwittertes Holz) mitlernen. Später. |
| Reed et al., Self-Supervised Pretraining Improves Self-Supervised Pretraining (HPT), arXiv 2103.12718 | 16 Datensätze; Empfehlung Quell-Daten über 30.000 Bilder; 5k Schritte genügen | Detektion VOC: Base 57,0 → HPT 57,1 bis 57,6 AP; BDD 27,1 → 28,1; COCO Masken-AP 20,7 → 21,6. Klassifikation DomainNet 1 Bild je Klasse: 49,7 → 57,2. Kleine Datensätze überpassen nach 5k Schritten. | github.com/cjrd/self-supervised-pretraining | Gering: Gewinn bei Detektion unter 1 AP, wir haben rund 400 unbeschriftete Fotos statt 30.000, neue Pakete nötig. Nicht jetzt. |
| Vorontsov, Kadoury, Label noise in segmentation networks, arXiv 2107.02189 | BraTS-2017-Schnitte (8475 gesund, 7729 Tumor) | Zufällige Verformung der Masken: kleine (σ 2 px) ohne messbaren Verlust, große (σ 20 px) 4 bis 6 % weniger Dice (relativ); systematische Verschiebung um 5 px: etwa 10 % weniger; immer dieselbe Seite abgeschnitten: 5 bis 8 % weniger; zufällig abgeschnitten (Rechteck irgendwo in der Box): kein Verlust, enger gezogenes Zufallsrechteck (rand_0.5): etwas Verlust, Zahl nicht genannt. | nicht genannt | Ja, im Prinzip: Systematische Labelfehler (bei uns: Risse in Abplatzungen mal so, mal so; breite Spalten als Umriss) schaden mehr als ungenaue Ränder. Medizin, nicht Holz. |
| Hacohen, Dekel, Weinshall, Active Learning on a Budget (TypiClust), ICML 2022, arXiv 2202.02794 | CIFAR-10/100, TinyImageNet, ImageNet-Teilmengen; nur Klassifikation | Bei 1 bis 10 Beispielen je Klasse: typische Beispiele schlagen Unsicherheits-Verfahren deutlich, diese liegen auf oder unter Zufall. CIFAR-10 mit 10 Labels: 93,2 % (+39,4 gegenüber Zufall, halbüberwacht). | github.com/avihu111/TypiClust | Grundsatz ja, Zahlen nein (Klassifikation). |
| Mittal et al., Best Practices in Active Learning for Semantic Segmentation, GCPR 2023, arXiv 2302.04075 | Cityscapes, PASCAL VOC (10.582), A2D2 (40.135) | Kleines Budget: Cityscapes Zufall 46,05 → Entropie 51,24 mIoU; auf PASCAL VOC ist Zufall plus halbüberwachtes Lernen am besten. Empfehlung: kleines Budget und vielfältige Daten → Zufall; redundante Daten → Diversität (Coreset). „Active learning is volatile with a low budget.“ | im gelesenen Text keine Angabe | Ja: Unser Budget ist klein, die Fotos sind vielfältig, ein Balken ist redundant (überlappende Fotos). Also: nach Zustand gestreut wählen, ganze Balken, keine Unsicherheitsauswahl. |

**Was die Literatur für uns heißt.**
- Topologische Verluste (clDice, Skeleton Recall) bringen bei Rissen unter einem Punkt; das liegt weit unter unserem
  Rauschen. Sie lohnen erst, wenn Risse gefunden, aber zerstückelt werden. Das ist bei uns nicht das Hauptproblem.
- Der größte gemessene Hebel in allen Quellen mit wenig Daten ist der passende Datentyp (FPHBN: Fremd-Datensatz −0,1
  bis −0,4 ODS; Božič: 16 genaue Fehlerbilder +10 AP). Das deckt sich mit A1.
- Labelrauschen schadet vor allem, wenn es systematisch ist. Unsere Klassengrenzen sind systematisch uneinheitlich.
- Aktives Lernen nach Unsicherheit ist bei 20 bis 100 Fotos nicht belegt. Nach Zustand gestreut wählen schon.
- Selbstüberwachtes Vortraining auf eigenen Holzfotos ist mit rund 400 Fotos zu klein und bringt in den Quellen bei
  Detektion unter 1 AP. Nicht jetzt.

---

## Teil C: Rangliste der Experimente (höchstens 8)
Regeln aus docs/plan-trainingsagent.md: Entscheidung nur auf den Prüfgruppen g1 bis g4 gepoolt, gezählt je Foto, feste
Epochenzahl und last.pt (keine Auswahl auf der Prüfgruppe), Seeds nach E1, genau eine Änderung, Gewinn nur außerhalb des
Rauschbands. Der Härtetest wird nicht zur Entscheidung benutzt. Mac-Zeiten aus results.csv: n150 auf einer Gruppe 32 min,
U-Net 49 min; mehr Trainingsfotos verlängern das etwas. Ein YOLO-Experiment (4 Gruppen × 2 Seeds) kostet rund 4,3
Mac-Stunden, mit 3 Seeds 6,4. Labelzeit: Die Speicherzeiten im Verlauf ergeben grob 4 bis 20 Minuten je Foto (Felix am
29.11., B013 mit 65 Objekten etwa 20 min; Obergrenze, gemessen zwischen zwei Speicherungen). Blind ohne Vorlabel dauert es
länger. Alle Ziele relativ, solange E2 fehlt.

| Rang | Experiment | Hypothese, vorher festgelegt | Labelstunden | Mac-Stunden | Was ein Fehlschlag kostet | Neue Pakete |
|---|---|---|---|---|---|---|
| E1 | **Referenz und Rauschband:** n150-Konfiguration auf allen vier Gruppen mit 3 Seeds, feste 150 Epochen ohne Abbruch; U-Net auf allen vier Gruppen mit 2 Seeds, feste 150 Epochen. Ausgewertet ohne Mac-Zeit: last.pt gegen best.pt, Mittel der Seeds, n150 plus U-Net vereinigt, Vorhersage mit Spiegelung (`augment=True`) | Keine Gewinnhypothese. Rauschband = Standardabweichung der 3 Seeds im gepoolten Riss-Pixel-R und Ast-R. Festgelegt: Ist sie über 0,05, laufen alle weiteren Experimente mit 3 Seeds, sonst mit 2. | 0 | 12,9 (12 × 32 min + 8 × 49 min), auf zwei Wochen verteilt | Nichts, Ergebnis ist immer nutzbar (erste Referenz auf allen Gruppen ohne Auswahl auf der Prüfgruppe) | keine |
| E2 | **Obergrenze:** zweite Person labelt 5 Fotos blind (Messplan), Modell wird auf denselben 5 Fotos gemessen | Mensch-Mensch-Riss-F1 (Pixel ±3 px) unter 0,8, Ast-Gruppe über 0,8. Das Riss-Ziel wird danach auf Mensch-Mensch-F1 minus 0,1 gesetzt. | 1 bis 3 | 0 | Labelstunden; das Ergebnis ist trotzdem die Messlatte | keine |
| E3 | **Labelrichtlinie v2** an den Klassengrenzen (Riss in Abplatzung, an Loch; „Riss im Ast“ wie Richtlinie §3 konsequent; breite offene Spalten als Mittellinie mit Breite statt Umriss), als ein Experiment geführt, nachgelabelt ohne Sicht auf Vorhersagen, Messlatte v2 mit Jans Okay | Mit v2 trainiert gegen mit v1 trainiert, beide auf v2 gemessen: Riss-Pixel-R der Prüfgruppen +0,08 oder mehr bei ΔP ≥ −0,05. Getrennt berichtet je Objektart und auf den Objekten, die sich nicht geändert haben (dort darf es nicht schlechter werden). | 2 bis 4 (vor allem B013, B021, B027) | 4,3 bis 6,4 | Labelstunden; die Regeln braucht die Richtlinie ohnehin | keine |
| E4 | **Datenzuwachs ohne Fototermin:** Jans bestätigte B004-Fotos ins Training aller vier Gruppen, Prüfgruppen unverändert | Ast-R und Riss-Pixel-R der Prüfgruppen je +0,05 bei ΔP ≥ −0,05. Erwartung eher klein (B004 ist frisch); dient als dritter Punkt der Lernkurve. | 0 | 4,3 bis 6,4 | Mac-Stunden | keine |
| E5 | **Gezielt verwittertes Holz:** 6 bis 10 Fotos grau verwitterter Balken (neuer Termin bei Felix, B004 bis B008 sind frisch) bestätigen, ins Training aller vier Gruppen; Prüfgruppen unverändert. Welche Prüffotos als „verwittert“ zählen, legen Felix oder Jan vor dem Lauf fest | Auf den vorab bestimmten verwitterten Prüffotos Riss-Pixel-R +0,10 und Ast-R +0,10, auf den übrigen nicht schlechter als das Rauschband | 1 bis 4 | 4,3 bis 6,4 | Fototermin und Labelstunden; die Fotos bleiben als Daten | keine |
| E6 | **Copy-Paste** in ultralytics (copy_paste 0,5, Modus mixup, damit Objekte aus anderen Fotos kommen) | Ast-R der Prüfgruppen +0,08 bei ΔP ≥ −0,05; Riss-Pixel-R nicht schlechter als das Rauschband | 0 | 4,3 bis 6,4 | Mac-Stunden | keine |
| E7 | **Kodytek-Start mit 150 Epochen** statt COCO-Start (sonst wie Referenz) | Ast-F1 der Prüfgruppen +0,05 (nicht nur R hoch, P runter wie bei 40 Epochen) | 0 | 4,3 bis 6,4 | Mac-Stunden | keine |
| E8 | **Hintergrund ausblenden** beim U-Net: Pixel außerhalb des Balkens im Verlust ignorieren | U-Net Riss-Pixel-P der Prüfgruppen +0,03 bei gleichem R. Die Idee stammt vor allem aus dem Härtetest (21 % der U-Net-Fehlalarme an der Kante, Prüfgruppe 8 %), darum zuletzt und mit kleiner Erwartung. | 0 | 6,5 | kleine Code-Änderung in riss_unet.py und Mac-Stunden | keine |

**Warum diese Reihenfolge.** E1 und E2 sind Voraussetzung: Ohne Rauschband und ohne Auswahl-freie Referenz ist kein
späterer Gewinn prüfbar, ohne Obergrenze kein Ziel. E3 bis E5 greifen die größten Fehlerquellen der Prüfgruppe an
(Klassengrenze 21 von 38 übersehenen Rissen und 63 % der Fehlalarm-Länge, Verwitterung 14 von 38 Rissen und 6 von 10
Ästen) und haben in der Literatur die stärksten Belege (Vorontsov, Božič, FPHBN). E4 kommt vor E5, weil es ohne
Fototermin geht. E6 bis E8 sind billig, aber schwach belegt oder klein.

**Bewusst nicht in der Liste.**
- Größere Modelle (s, m): kein Gewinn erkennbar, m schlechter auf beiden Teilen (A2).
- Schwelle optimieren: verschiebt nur zwischen R und P (Ergebnisdokument 30.11.), ist kein Training.
- Skeleton-Recall- oder clDice-Verlust: in der Literatur bei Rissen unter 0,5 Dice-Punkten, also unter jedem
  plausiblen Rauschband; erwarteter Fehlschlag für 6,5 Mac-Stunden.
- Skalierung kleiner (scale 0,2) für dünne Risse: nur aus dem Quellcode begründet, kein Beleg in den Daten außer der
  Prüfgruppen-Breite. Kandidat, falls nach E3 bis E5 dünne Risse übrig bleiben.
- Selbsttraining mit Pseudo-Labels auf B004 bis B008: Lehrer zu schwach, Holz zu ähnlich zum Training (frisch). Erst
  nach E5.
- Selbstüberwachtes Vortraining (HPT, MoCo): neue Pakete, zu wenige Fotos, in den Quellen unter 1 AP bei Detektion.
- mask_ratio, retina_masks, imgsz: A5 zeigt keinen Verlust an Rissfläche.
- YOLO „semantic“: 1/8 Auflösung.

**Welches Foto als nächstes gelabelt wird (ohne eigenes Experiment).** Nach Mittal et al. und Hacohen et al. bei
unserem Budget nicht nach Modellunsicherheit, sondern gestreut: ganze Balken, je Termin anteilig grau verwittert,
frisch, BSH mit Klebefugen, Abplatzungen und Nagelreihen. Vorab je Termin 2 bis 3 Balken als zweiten, versiegelten Test
zurücklegen (docs/plan-trainingsagent.md, Abschnitt 2).

## Offen und nicht geprüft
- Reines Seed-Rauschen (nur Saat verschieden) ist nie gemessen; die Streuung in A2 enthält auch andere Trainingsdaten.
- Die Ursachen in A1 sind eine Sichtzuordnung durch Claude an verkleinerten Ausschnitten mit eingezeichneten Umrissen
  (die Umrisse verdecken feine Risse). Eine zweite Sichtprüfung in frischem Kontext kam bei Rissen auf ähnliche Summen
  (Härtetest Kante 2 bis 4, Verwitterung 5 bis 7; in der Prüfgruppe könnten 4 Stücke am oberen Rand von B013 auch
  „Kante“ sein), bei Ästen auf dieselben Zahlen. Ein Mensch sollte mindestens B013, B025 S1 003 und B027 nachsehen.
- Die Gegenprüfung hat außerdem gefunden: STATUS nennt für best.pt die Gewichtung 0,1/0,9; in ultralytics 8.4.210 zählt
  mAP50-95 von Box und Maske (utils/metrics.py fitness). Gehört bei Gelegenheit in die STATUS.md korrigiert.
- Die Hintergrunderkennung (Kante) ist grob; bei n150 findet sie 0 %, die Sicht 2 von 24 Stücken.
- Ob B004 bis B008 verwitterte Seiten enthalten, habe ich an je zwei Zuschnitten je Balken gesehen, nicht an allen 384.
- Literatur: Bei clDice, Copy-Paste, Zoph und HPT war der Abruf teilweise abgeschnitten; Zahlen nur aus dem gelesenen
  Text, Bildzahlen von clDice fehlen.
