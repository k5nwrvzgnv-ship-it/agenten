# Plan: Pixelmodell nur für Risse (Entwurf 30.11.2026, wartet auf Jans Okay)

## Frage
Findet ein Modell, das für jedes Pixel „Riss ja/nein“ sagt (semantische Segmentierung, U-Net), Risse besser als
YOLO-seg? Vergleich gegen nacht-n150, das beste YOLO-Modell für Risse (Härtetest bei Schwelle 0,15: R 0,54 P 0,57,
IoU 0,3).

## Warum der Versuch
- YOLO-seg sucht erst Boxen und rechnet Masken in einem Viertel der Auflösung. Ein Maskenpunkt deckt rund 9 Pixel
  ab, und ein Riss ist 2 bis 4 Pixel breit.
- Ein Riss ist kein abgegrenztes Objekt. Wo ein Stück endet, entscheidet beim Labeln jeder Mensch etwas anders, und
  YOLO muss genau diese Einteilung lernen.
- Ein U-Net gibt die volle Auflösung aus und lernt an jedem Pixel. Die Einteilung in Stücke fällt weg.

## Was gleich bleibt (fairer Vergleich)
- Dieselben Kacheln wie in den Nachtläufen: datensaetze/kreuz-1 auf dem Mac, 1280 px, Aufteilung kreuz-g2-standard
  (Training: übrige Balken, Prüfgruppe B009/B013/B027 mit 21 Kacheln und 151 Rissen, Härtetest B023/B025 mit
  54 Kacheln und 113 Rissen).
- Dieselbe Wahrheit: Die Riss-Umrisse (Klasse 4 `crack`) aus den YOLO-Labels werden in voller Kachelauflösung als
  Masken gezeichnet. Es wird nichts neu gelabelt.

## Modell
- U-Net mit ResNet34-Encoder, vortrainiert auf ImageNet. Gebaut nur mit `torch` und `torchvision`. Beide bringt
  ultralytics auf dem Mac schon mit, es kommt **kein neues Paket** dazu. Das prüft der erste Befehl auf dem Mac.
- Die ImageNet-Gewichte (rund 85 MB) lädt torchvision einmal von download.pytorch.org, so wie yolo11n-seg.pt beim
  ersten Lauf.
- Training: zufällige Ausschnitte von 512 px aus den Kacheln, Spiegeln und Drehen, Verlust BCE plus Dice (Risse sind
  nur wenige Prozent der Pixel). 150 Epochen, behalten wird das Modell mit dem besten Wert auf der Prüfgruppe,
  device mps.
- Vorhersage: ganze Kachel, Wahrscheinlichkeit je Pixel.
- Dauer: geschätzt 1 bis 3 Stunden auf dem Mac, nicht gemessen. Eine Probe mit 2 Epochen zeigt es vorher.

## Messung (drei Sichten, jeweils auch für n150)
1. **Wie bisher, nach Objekten:** Die Pixelkarte wird ab einer Schwelle in zusammenhängende Stücke geteilt, jedes
   Stück zum Umriss mit Konfidenz (mittlere Wahrscheinlichkeit), abgelegt im YOLO-Format wie
   datensaetze/kreuz-vorhersagen. `kreuz.py auswerten` läuft dann unverändert: R und P bei IoU 0,3 und 0,5, direkt
   neben n150. Das bleibt für das U-Net ungünstig, weil seine Stücke anders geschnitten sind als die Labels.
2. **Nach Pixeln mit Toleranz:** Ein markiertes Rissmittellinien-Pixel gilt als gefunden, wenn höchstens 3 px
   daneben ein vorhergesagtes liegt, und umgekehrt (üblich in der Risserkennung, z. B. DeepCrack). Ergebnis:
   R, P und F1. n150 wird dafür ebenfalls als Pixelkarte gezeichnet.
3. **Länge:** gefundene gegen markierte Risslänge in mm je Foto, mit Mittellinie aus aufnahme/linien.skelett. Das
   ist die Zahl, die für Sortierung und Bericht zählt.

Erfolg: Das U-Net ist auf dem Härtetest in Sicht 2 bei gleicher Präzision um mindestens 0,15 im Recall besser
als n150, oder es erreicht R 0,7 bei P ab 0,5. Sonst ist das Ergebnis: bei dieser Datenmenge kein Vorteil, und
das wird auch so berichtet.

## Umsetzung in kleinen Schritten
1. **Server: `riss_pixel.py` mit Tests** (numpy, opencv, kein torch): Umrisse zur Maske, Maske zu Stücken im
   YOLO-Format, Messung mit Toleranz, Länge. Kommt in tests/ und pruefen.sh. Commit.
2. **Mac: `mac/riss_unet.py`** (importiert torch, nur Mac, wie mac/werkbank_laden.py vom Test ausgenommen; die
   Rechenteile kommen aus riss_pixel.py): `pruefen` (torch, torchvision, mps da?), `trainieren`, `vorhersagen`.
   Ausgabe nach datensaetze/kreuz-vorhersagen/riss-unet/ im gleichen Aufbau wie die YOLO-Läufe, dazu die
   Pixelkarten als PNG. Commit.
3. **Jan am Mac:** Probe mit 2 Epochen, dann der volle Lauf (Befehle kommen mit Schritt 2), danach scp.
4. **Server: Auswertung** aller drei Sichten für riss-unet und nacht-n150, Ergebnis in
   docs/ergebnis-training-30-11.md und STATUS. Commit.

## Was offen ist und Jan entscheidet
- Okay für den Versuch und für den einmaligen Download der ImageNet-Gewichte.
- Nur `crack` oder auch `riss_klebefuge` (Klasse 19, sehr wenige Beispiele)? Vorschlag: nur `crack`, damit der
  Vergleich mit n150 sauber bleibt.

## Was der Versuch nicht klärt
- 22 Fotos bleiben wenig. Ist das U-Net besser, spricht das für den Ansatz, belegt aber noch keine Praxistauglichkeit.
- Äste und Löcher bleiben bei YOLO bzw. KI-Sicht. Ein zweites Modell heißt später zwei Vorhersagen je Foto.
