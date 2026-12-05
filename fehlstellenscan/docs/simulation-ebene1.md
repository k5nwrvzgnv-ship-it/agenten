# Simulation Ebene 1: Geometrie und Optik des Scanners mit Linearführung

Erzeugt mit `python -m simulation.lauf` (Code in `simulation/`, Tests in `tests/test_simulation.py`).
Henris Aufbau: Kamera senkrecht auf die Balkenseite, Linienlaser daneben, beide auf einem Schlitten, der
an der stillliegenden Seite entlangfährt; je Seite ein Durchgang, dazwischen wird gedreht.
Ein künstlicher Balken mit bekannter Krümmung, Verdrehung und Baumkante wird abgefahren, jede Laserlinie
abgebildet, verrauscht und zurückgerechnet; verglichen wird mit der Wahrheit.

## Annahmen (nicht belegt, bitte prüfen)

- Kamera Raspberry Pi HQ (IMX477, 1,55 µm), 6-mm-Objektiv, Blende f/4,0, zulässige Unschärfe 2 Pixel. Bildraten der Sensormodi laut Raspberry-Pi-Doku, nicht geprüft.
- Laserebene um 30° gegen die Kameraachse gekippt (Henris Skizze nennt keinen Winkel).
- Schlitten 50 mm/s, Belichtung 1 ms.
- Linienschwerpunkt streut um 0,3 px (blauer Laser, gehobelt). Für roten Laser auf sägerauem Holz ist 1 px angesetzt. Beides geschätzt, nicht gemessen.
- Kamera ideal kalibriert (keine Verzeichnung), Schlitten fährt ideal gerade, Messrad ohne Fehler. Das gehört zu Ebene 2.

## 1. Sichtfeld, Auflösung, Schärfe

Balken 240 x 180, gescannt wird die 240er Seite.

| Abstand | Modus | Sichtfeld quer x längs (mm) | Seite passt | mm/px | Tiefe mm/px | Schärfe von–bis (mm) | Querschnitt alle (mm) | Unschärfe Bewegung (px) |
|---|---|---|---|---|---|---|---|---|
| 250 | HQ 4056x3040, 10/s | 262 x 196 | ja | 0,065 | 0,112 | 231–273 | 5,00 | 0,77 |
| 250 | HQ 2028x1520 (2x2), 40/s | 262 x 196 | ja | 0,129 | 0,224 | 214–301 | 1,25 | 0,39 |
| 250 | HQ 1332x990 (Ausschnitt, 2x2), 120/s | 172 x 128 | **nein** | 0,129 | 0,224 | 214–301 | 0,42 | 0,39 |
| 300 | HQ 4056x3040, 10/s | 314 x 236 | ja | 0,077 | 0,134 | 272–334 | 5,00 | 0,65 |
| 300 | HQ 2028x1520 (2x2), 40/s | 314 x 236 | ja | 0,155 | 0,268 | 249–376 | 1,25 | 0,32 |
| 300 | HQ 1332x990 (Ausschnitt, 2x2), 120/s | 206 x 153 | **nein** | 0,155 | 0,268 | 249–376 | 0,42 | 0,32 |

Seite passt = Sichtfeld quer mindestens 5 % größer als die Seite. Bei 250 mm und 240er Seite reicht es knapp, für 300er Seiten (Stückliste) nicht.

## 2. Laserwinkel: Tiefengenauigkeit gegen Linienversatz

Gerader Balken, 600 mm Ausschnitt, Modus 2028x1520, 300 mm Abstand. RMS = mittlerer Fehler jedes einzelnen Oberflächenpunkts. Linienversatz = wie weit die Linie im Bild wandert, wenn die Seite 10 mm näher kommt.

| Laserwinkel | Tiefe mm/px | RMS blau 0,3 px (mm) | RMS rot 1 px (mm) | Linienversatz bei 10 mm (mm) |
|---|---|---|---|---|
| 15° | 0,578 | 0,173 | 0,575 | 2,7 |
| 30° | 0,268 | 0,080 | 0,267 | 5,8 |
| 45° | 0,155 | 0,046 | 0,154 | 10,0 |
| 60° | 0,089 | 0,027 | 0,089 | 17,3 |

Größerer Winkel = genauere Tiefe, aber die Linie wandert weiter und Kanten werfen längere Schatten (Schatten an Rissen und Stufen simuliert Ebene 1 noch nicht).

## 3. Reicht das für Krümmung und Verdrehung nach Norm?

Norm (laut Gruppenverlauf, Normtext nicht gelesen): Krümmung bis 8 mm auf 2 m, Verdrehung 1 mm je 25 mm auf 2 m (= 2,29°). Simuliert: Balken 2 m, genau an der Grenze, mit 30 mm Baumkante, je 3 Läufe mit anderem Rauschen. Angegeben ist die Abweichung von der Wahrheit.

| Fall | Krümmung Abw. (mm) | Verdrehung Abw. (°) | Seite ohne Baumkante Abw. (mm) | RMS Tiefe (mm) |
|---|---|---|---|---|
| blau 0,3 px, 2028x1520 | -0,02 bis -0,02 | -0,000 bis -0,000 | 0,17 bis 0,17 | 0,079 |
| rot 1 px, 2028x1520 | -0,02 bis -0,02 | -0,002 bis -0,000 | 0,97 bis 0,97 | 0,265 |
| rot 1 px, 1332x990, 120/s (Seite passt nicht ins Bild) | -0,02 bis -0,02 | -0,001 bis 0,001 | -15,83 bis -15,81 | 0,260 |

Die Zufallsfehler mitteln sich über tausende Querschnitte weg. Was in Wirklichkeit begrenzt, sind die systematischen Fehler aus Ebene 2: Geradheit der Führung, Kalibrierung, Durchbiegung des Balkens auf den Böcken.

## 4. Schärfe beim Drehen und bei anderen Querschnitten

Ist auf eine feste Tiefe scharfgestellt und liegt der Balken an einem hinteren Anschlag, rückt die Seite bei einem schmaleren Maß von der Kamera weg. Scharfgestellt auf 180 mm Tiefe, 300 mm Abstand.

| Balken (Seite x Tiefe) | Modus | Abstand zur Seite | im Schärfebereich |
|---|---|---|---|
| 240 x 180 | HQ 4056x3040 | 300 | ja |
| 240 x 180 | HQ 2028x1520 (2x2) | 300 | ja |
| 180 x 240 | HQ 4056x3040 | 240 | **nein** |
| 180 x 240 | HQ 2028x1520 (2x2) | 240 | **nein** |
| 160 x 100 | HQ 4056x3040 | 380 | **nein** |
| 160 x 100 | HQ 2028x1520 (2x2) | 380 | **nein** |
| 100 x 100 | HQ 4056x3040 | 380 | **nein** |
| 100 x 100 | HQ 2028x1520 (2x2) | 380 | **nein** |

Ohne Anschlag hinten (Seite immer gleich weit weg, z. B. vorderer Anschlag oder Kamera auf die Fläche nachgeführt) ist das kein Thema.

## 5. Zeit

- 25 mm/s: 2,5 m je Seite 100 s, vier Seiten 6,7 min plus Drehen; Querschnitt alle 0,62 mm bei 40/s, Bewegungsunschärfe 0,16 px bei 1 ms.
- 50 mm/s: 2,5 m je Seite 50 s, vier Seiten 3,3 min plus Drehen; Querschnitt alle 1,25 mm bei 40/s, Bewegungsunschärfe 0,32 px bei 1 ms.
- 100 mm/s: 2,5 m je Seite 25 s, vier Seiten 1,7 min plus Drehen; Querschnitt alle 2,50 mm bei 40/s, Bewegungsunschärfe 0,65 px bei 1 ms.

## Was Ebene 1 nicht kann

- Keine Bilder, kein Licht: wie die Linie auf vergrautem oder rotem Holz aussieht, steckt nur als Rauschannahme drin.
- Keine Schatten an Rissen und Stufen, keine Verzeichnung, keine Mechanik (Führung, Riemen, Schwingung).
- Die vier Seiten werden einzeln betrachtet; den Querschnitt aus vier Durchgängen zusammensetzen ist Ebene 3.
