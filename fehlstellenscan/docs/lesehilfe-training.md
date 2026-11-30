# Lesehilfe Trainingsseite (Neurolign, Stand 30.11.2026)

Für Jan, Henri und Felix. Die Seite beantwortet drei Fragen, von oben nach unten:

1. **Ergebnis**: Was macht ein Modell auf Fotos, die es nie gesehen hat?
2. **Daten** und **Modelle**: Womit wurde trainiert, und wie gut ist welches Modell in Zahlen?
3. **Risse**: Sondervergleich nur für Risse (Pixelmodell gegen YOLO).

## Die Fotogruppen

| Gruppe | Welche Fotos | Wozu |
|---|---|---|
| Training | alle Balken auf „Training“ | daraus lernt das Modell |
| Prüfung | Balken auf „Prüfung“, je Modell andere (siehe unten) | Modell sieht sie nie beim Lernen; danach wird der beste Stand gewählt |
| Härtetest | B023 und B025 („Nur Test“), 6 Fotos | kein Modell hat sie je gesehen, für alle Modelle gleich. **Das ist die ehrliche Messlatte für „unbekannte Bilder“.** |

Die Prüfgruppe ist nicht fair zwischen Modellen vergleichbar (jedes hat eine andere), der Härtetest schon. Darum
zeigt die Seite überall zuerst den Härtetest.

## Ergebnis lesen

- Oben das Modell wählen (oder in der Modellliste auf einen Namen klicken), darunter ein Foto: links die sechs
  Härtetest-Fotos, rechts die Prüfgruppe dieses Modells.
- **Weißer Umriss** = vom Menschen markiert. **Farbige, gefüllte Fläche** = vom Modell gefunden, Farbe und
  Strichmuster wie im Labeln. Maus über eine Fläche zeigt Klasse und Sicherheit des Modells.
- Die zwei Knöpfe oben rechts blenden Markierung bzw. Modell aus. So sieht man schnell: Wo ist weiß ohne Farbe
  (übersehen), wo Farbe ohne weiß (Fehlalarm)?
- **Schwelle** (Regler): Das Modell gibt jedem Fund eine Sicherheit. Nur Funde ab diesem Wert werden gezeigt.
  Niedrig = mehr gefunden, aber mehr Fehlalarme. Ziehen und zusehen ist die beste Erklärung dafür.
- Tabelle rechts: je Klasse auf diesem Foto, wie viele Objekte markiert sind (weißes Kästchen) und wie viele das
  Modell ab der Schwelle zeigt (gefülltes Kästchen). Klick auf eine Klasse zeigt nur diese.
- Zoomen mit Mausrad oder Plus/Minus, Ziehen verschiebt, Doppelklick oder 0 zurück.

## Die Zahlen

- **R (Recall)**: Anteil der markierten Objekte, die das Modell findet. 0,5 = jedes zweite.
- **P (Precision)**: Anteil der Modellfunde, die stimmen. 0,5 = jeder zweite Fund ist ein Fehlalarm.
- **F1**: ein Mittel aus R und P, hoch nur wenn beide hoch sind.
- **Güte** in der Modellliste: Masken-mAP50-95 auf dem Härtetest. Sehr strenge Sammelzahl über alle Klassen und
  Überlappungsgrade; Werte um 0,05 sind bei so wenigen Daten normal. Zum Ordnen brauchbar, zum Verstehen nicht:
  besser die R-Spalten je Klasse und das Bild ansehen.
- **IoU**: wie stark Modellfläche und Markierung sich decken müssen, damit es als Treffer zählt (0,5 Standard,
  bei Rissen 0,3, weil sie schmal sind).
- Blasse Zeilen in der Modellliste: anderer Härtetest, nicht vergleichbar.

## Modellnamen

- **nacht-…**: Nachtläufe 29./30.11., Größe n/s/m, 150 Epochen, Prüfung B009/B013/B027. „-aeste“: alle Äste als eine
  Klasse. nacht-n150 ist derzeit das beste Gesamtmodell.
- **kreuz-g1 bis g4**: Kreuzvalidierung. Vier Läufe derselben Art, jeder mit einer anderen Balkengruppe als Prüfung.
  Einzeln sagen sie wenig, zusammen zeigen sie, wie stark das Ergebnis von den Balken abhängt. Darum stehen sie in der
  Liste als eine Zeile je Art. „standard“ = Start
  yolo11n, „kodytek“ = Start vom Kodytek-Modell, „halb“ = nur halbe Trainingsdaten.
- **kreuz-alle**: alle Balken im Training, Prüfung = Härtetest.
- **riss-unet**: Pixelmodell nur für Risse (Abschnitt Risse), im Ergebnis mit wählbar.

## Was aufgeräumt wurde und was offen ist

- Neu: Ergebnis ganz oben. Die alten Rissbilder je Lauf unten sind weg (das Ergebnis zeigt dasselbe genauer und für
  alle Klassen). Die Balkentabelle ist eingeklappt (braucht man nur zum Umverteilen der Teile).
- Die zwölf kreuz-Läufe stehen in der Modellliste als drei Zeilen (kreuz-standard, kreuz-kodytek, kreuz-halb) mit
  dem Mittel der vier Läufe. Die graue Linie unter einer Zahl zeigt die Spanne vom schlechtesten bis zum besten Lauf
  (Maus darüber nennt die Werte). Pfeil aufklappen zeigt g1 bis g4 einzeln; ein Einzellauf lässt sich wie jedes Modell
  anklicken und im Ergebnis ansehen. „Bestes je Klasse“ vergleicht die Mittel, nicht den glücklichsten Einzellauf.

## Nach neuen Vorhersagen vom Mac

Umrisse für das Ergebnis neu bauen (Server, etwa 30 s für alle Läufe):

    systemd-run --user --scope -p MemoryMax=1500M .venv/bin/python aufnahme/ergebnis.py bauen data/laeufe/kreuz/vorhersagen data/neurolign/aufnahmen
