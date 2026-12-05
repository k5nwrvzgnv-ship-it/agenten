# Simulation Ebene 2: Bewegung und Mechanik des Scanners mit Linearführung

Erzeugt mit `python -m simulation.lauf_ebene2` (Code `simulation/mechanik.py`, Tests `tests/test_simulation_mechanik.py`). Baut auf Ebene 1 auf (docs/simulation-ebene1.md): gleicher Aufbau (HQ Camera 2028x1520, 40/s, 300 mm Abstand, Laser 30°, 50 mm/s), jetzt fährt der Messkopf aber nicht mehr ideal. Er sitzt schief, schwingt, und das System kennt seinen Stand nur ungefähr. Zurückgerechnet wird trotzdem mit der Sollage, so wie es die echte Auswertung auch täte.

## Annahmen (alle geschätzt, nichts gemessen)

- Schiene: drei 1-m-Profile 2040 (Stückliste A1.1) auf Holz, Schrauben alle 500 mm. Je Profil Pfeil bis 0,3 mm, Versatz bis 0,1 mm, Schräge bis 0,02°. Flächenmoment 0,7 cm⁴ (Datenblatt prüfen). Kopf 1,0 kg, Rollenabstand 80 mm.
- Holzunterbau: im Fall „Unterbau verzogen“ 2 mm Pfeil über die 3 m, je Richtung.
- Kamera blickt von oben auf die Seite (Säule und Ausleger), 400 mm über und 200 mm neben der Schienenachse. Spiel der Rollen bis 0,02° Kippen, jede Fahrt anders.
- Ausleger 300 mm, Kamera und Laser 0,3 kg, Dämpfung 2 %. Der Schrittmotor regt mit 5 µm alle 0,8 mm Weg an (eine elektrische Periode, 4 Vollschritte zu 0,2 mm).
- Riemen GT2 6 mm, Dehnsteifigkeit 25000 N, Zugkraft beim Fahren 5 N, Rundlauffehler der Scheibe 20 µm.
- Messrad am Balken: Durchmesser unkalibriert 0,3 % daneben, Schlupf als Zufallsweg 0,02 mm je Wurzel-mm.

## 1. Kennwerte ohne Scan

- Durchbiegung der Schiene unter dem Kopf zwischen zwei Schrauben: höchstens 0,052 mm.
- Ausleger: Eigenfrequenz 68 Hz. Resonanz bei 54 mm/s Schlittengeschwindigkeit.

| Geschwindigkeit (mm/s) | Anregung (Hz) | Schwingweite Kamera (mm) |
|---|---|---|
| 20 | 25 | 0,006 |
| 30 | 38 | 0,007 |
| 40 | 50 | 0,011 |
| 50 | 62 | 0,032 |
| 54 | 68 | 0,123 |
| 60 | 75 | 0,022 |
| 80 | 100 | 0,004 |
| 100 | 125 | 0,002 |
| 150 | 188 | 0,001 |

Längenfehler über 2,5 m, je nach Weggeber:

- Schritte zählen: Riemendehnung 0,50 mm (gleichmäßig über die Länge, wiederholbar), dazu ±0,02 mm Welligkeit alle 40 mm.
- Messrad unkalibriert: 7,5 mm, dazu Schlupf rund ±1,0 mm.
- Messrad kalibriert: nur noch Schlupf, rund ±1,0 mm.

Durchbiegung des Balkens unter Eigengewicht auf zwei Böcken (Fichte 450 kg/m³, E 11.000 N/mm², Einfeldträger). Blickt die Kamera von oben, misst sie diese Durchbiegung als Krümmung mit.

| Balken | Länge | Böcke Abstand | Durchbiegung (mm) |
|---|---|---|---|
| 240 breit x 180 hoch | 2500 | 2300 | 0,05 |
| 240 breit x 180 hoch | 2500 | 1500 | 0,01 |
| 240 breit x 180 hoch | 1000 | 800 | 0,00 |
| 180 breit x 240 hoch | 2500 | 2300 | 0,03 |
| 180 breit x 240 hoch | 2500 | 1500 | 0,01 |
| 180 breit x 240 hoch | 1000 | 800 | 0,00 |
| 100 breit x 100 hoch | 2500 | 2300 | 0,18 |
| 100 breit x 100 hoch | 2500 | 1500 | 0,03 |
| 100 breit x 100 hoch | 1000 | 800 | 0,00 |
| 60 breit x 60 hoch | 2500 | 2300 | 0,49 |
| 60 breit x 60 hoch | 2500 | 1500 | 0,09 |
| 60 breit x 60 hoch | 1000 | 800 | 0,01 |

## 2. Scan mit Störungen

Balken 2 m, 240 x 180, Krümmung 8 mm und Verdrehung 2,29° (Normgrenze), 30 mm Baumkante. „Referenz“ = vorher einen geraden Prüfbalken auf derselben Schiene abfahren und dessen Lage je Stand abziehen (wiederholbare Fehler gehen raus, das Spiel nicht). Tiefe: Fehler je Oberflächenpunkt in der Seitenmitte, P99 = 99 % der Punkte liegen darunter. Längs: wie weit ein Punkt in Fahrtrichtung falsch liegt.

| Fall | Tiefe RMS (mm) | Tiefe P99 (mm) | Längs P99 (mm) | Krümmung Abw. (mm) | Verdrehung Abw. (°) | mit Referenz: Tiefe RMS | Krümmung Abw. | Verdrehung Abw. |
|---|---|---|---|---|---|---|---|---|
| ideal (Ebene 1) | 0,078 | 0,20 | 0,12 | -0,02 | 0,001 | 0,079 | -0,02 | 0,002 |
| Schiene wie gekauft | 0,141 | 0,33 | 0,71 | -0,10 | 0,000 | 0,078 | -0,02 | -0,000 |
| Unterbau 2 mm verzogen | 1,616 | 2,05 | 0,91 | -1,01 | -0,002 | 0,082 | -0,05 | -0,002 |
| Spiel 0,02° | 0,083 | 0,21 | 0,15 | -0,03 | -0,001 | 0,089 | -0,02 | -0,000 |
| Spiel 0,1° | 0,164 | 0,42 | 0,43 | -0,08 | -0,012 | 0,224 | -0,04 | -0,013 |
| Schwingung, 30 mm/s | 0,078 | 0,20 | 0,12 | -0,02 | -0,000 | 0,079 | -0,02 | -0,000 |
| Schwingung, 54 mm/s (Resonanz) | 0,118 | 0,28 | 0,12 | -0,02 | 0,001 | 0,079 | -0,02 | 0,002 |
| Weggeber Schritte | 0,078 | 0,20 | 0,48 | -0,02 | 0,001 | 0,079 | -0,02 | 0,001 |
| Messrad unkalibriert | 0,084 | 0,22 | 5,66 | -0,06 | -0,005 | 0,085 | -0,06 | -0,004 |
| Messrad kalibriert | 0,078 | 0,20 | 0,97 | -0,01 | 0,002 | 0,078 | -0,02 | 0,003 |
| alles zusammen (Schritte, Unterbau verzogen) | 1,618 | 2,07 | 0,97 | -1,01 | -0,002 | 0,093 | -0,04 | -0,002 |
| alles zusammen, Spiel 0,1° | 1,623 | 2,23 | 1,14 | -1,07 | -0,012 | 0,225 | -0,05 | -0,011 |

## Befunde (unter den Annahmen oben)

1. **Der Unterbau entscheidet, nicht die Schiene.** Profile, Stöße, Durchbiegung und Riemen bleiben unter 0,1 mm Krümmungsfehler. Ein um 2 mm verzogener Holzunterbau macht 1 mm Krümmungsfehler und 1,6 mm Tiefenfehler je Punkt. Mit einer Referenzfahrt (gerader Prüfbalken, z. B. Alu-Richtlatte oder Stahlvierkant) geht das fast ganz raus, solange sich das Holz zwischen Referenz und Scan nicht verzieht. Also: Referenzfahrt zu Beginn jeder Sitzung.
2. **Spiel der Rollen kann die Referenz nicht korrigieren.** 0,02° Spiel ist harmlos. Ab etwa 0,1° wird der Tiefenfehler je Punkt doppelt so groß und die Referenz macht ihn sogar größer, weil sie ein anderes Spiel abzieht. Exzenter der Rollen sauber einstellen; Krümmung und Verdrehung bleiben trotzdem weit innerhalb der Norm.
3. **Nicht bei 54 mm/s fahren.** Dort schwingt der Ausleger mit Eigenfrequenz. 30 mm/s oder 80 mm/s sind ruhig. Wer 50 mm/s will, braucht einen steiferen Ausleger (kürzer, Profil hochkant) oder eine leichtere Kamera, dann wandert die Resonanz nach oben.
4. **Messrad am Balken nur kalibriert.** Unkalibriert liegen Punkte am Balkenende rund 6 mm falsch. Schritte zählen ist bei Henris Aufbau genauer (0,5 mm), weil der Balken stillliegt und der Riemen kaum dehnt.
5. **Eigengewicht des Balkens ist egal**, außer bei dünnen, langen Hölzern auf weit auseinander stehenden Böcken (60 x 60, 2,3 m Abstand: 0,5 mm). Böcke näher zusammen.

## Was Ebene 2 nicht kann

- Rollen und Profil sind nicht im Einzelnen modelliert, nur als Abweichung der Kopflage. Die Zahlen hängen direkt an den Annahmen oben; wichtig sind die Verhältnisse, nicht die dritte Nachkommastelle.
- Anfahren und Bremsen fehlen (Scan nur bei konstanter Geschwindigkeit). Feuchte und Temperatur ändern den Holzunterbau zwischen Referenzfahrt und Scan; das ist nicht drin.
- Verdrehung der Schiene selbst (Rollen auf verwundenem Profil) steckt nur im Spiel.

## Steifigkeit des Arms (Jan 05.12.2026: „sieht wenig ausgesteift aus“)

Gerechnet ist hier nur die **Biegung des Auslegers** (2040, I = 7000 mm⁴, Kamera und Laser am Ende: 68 Hz, Resonanz bei 54 mm/s). Nicht gerechnet:

- **Torsion der Säule** unter dem 330-mm-Hebel des Auslegers. Ein offenes V-Slot-Profil ist auf Torsion deutlich weicher als auf Biegung; die Eigenfrequenz liegt darum vermutlich deutlich unter 68 Hz, die Resonanz also bei kleinerer Geschwindigkeit. Eine Zahl gibt es dafür nicht, weil Torsionswerte der Profile nicht vorliegen (nicht geschätzt, um nichts zu erfinden).
- **Die Gelenke** (Winkel, Nutensteine): im Modell starr. In echt ist jede Ecke mit nur einem Winkel die weichste Stelle.

Im 3D-Modell und in Blender ist darum eine Aussteifung als **Vorschlag** eingebaut (nicht in der Stückliste):
Säule 4040 statt 2040, große Gantry-Platte (CBeamGantryPlateXLarge), Dreieckstrebe 2020 unter dem Ausleger und zwei
Streben von der Platte zur Säule in Fahrtrichtung. Zusätzlich 2020 für den LED-Träger, zusammen 1238 mm (zwei 1-m-Stücke).

Prüfen statt rechnen: am fertigen Aufbau eine **Ausschwingmessung** (Kamera filmt eine Marke, Ausleger antippen,
Frequenz aus dem Video) oder der Lagesensor des Pi am Kamerakopf. Liegt die Frequenz unter etwa 40 Hz, langsamer
scannen oder weiter versteifen.

## Licht (Jan 05.12.2026: „wir haben ja gar kein Licht verbaut“)

Ohne Licht keine brauchbaren Oberflächenbilder für das Modell. Vorschlag im Modell: zwei LED-Leisten 300 mm (Alu-Profil
mit Opal-Abdeckung) links und rechts der Kamera, 230 mm neben der Balkenachse, 170 mm über der Oberseite, 50° zur Mitte
gekippt. Ablauf: Licht an mit Laser und Kamera, aus vor dem Drehen (blendet beim Anfassen).

**Offene Frage für Jan: LED und Laserlinie gleichzeitig?** Helles weißes Licht überstrahlt die 3-mW-Laserlinie im
selben Bild; das Profil wird dann unsicher. Möglichkeiten:

1. **Im Wechsel je Bild**: Pi schaltet LED und Laser über GPIO abwechselnd, je 20 Bilder/s für Oberfläche und Profil.
   Bei 30 mm/s liegen Profile dann 1,5 mm auseinander statt 0,75 mm. Ein Durchgang, etwas mehr Elektronik (MOSFET).
2. **Zwei Durchgänge**: erst Oberfläche mit LED, dann Profil mit Laser (oder umgekehrt). Einfach, doppelte Zeit je Seite.
3. **Gleichzeitig mit Rotfilter-Trick**: nur sinnvoll mit schwachem, weißem Licht und Auswertung im Rotkanal; beides
   leidet. Nicht empfohlen.
