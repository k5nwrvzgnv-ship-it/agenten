# Konzept: erstes Altholz-Training bis Montag früh

Stand 29.11.2026, von Jan am 29.11. freigegeben (Umplanung). Anlass: Felix hat am Montag einen Call bei seiner
Arbeit. Trainiert wird auf Jans Mac (M4 Pro), von Hand.

## Warum umgeplant
Die fünf Fotobox-Balken B004 bis B008 (384 Fotos) bestehen nur aus unbestätigten Vorlabels und werden bis Montag
nicht fertig. Bestätigt sind die Einzelaufnahmen: 22 Fotos mit 605 Objekten (davon 6 Fotos auf den „Nur Test“-Balken
B023 und B025). Der alte Plan mit festen Prüfbalken (B006, B008) trägt damit nicht mehr.

## Welche Fragen Montag beantwortet sein sollen
1. Lernt das Modell die häufigen Merkmale? Je Klasse Recall und Präzision auf Fotos, die das jeweilige Modell nie
   gesehen hat.
2. Lohnt mehr Labeln? Lernkurve: Güte mit der Hälfte der Trainingsbalken gegen alle.
3. Hilft das Kodytek-Vorwissen? Start von Kodytek gegen Start von yolo11n-seg, gleiche Gruppen.

Mehr kann ein Wochenende mit 22 Fotos nicht ehrlich zeigen. Messgenauigkeit in mm, Industriekamera, Tempo,
verdeckte Fehler und Übertragbarkeit auf die Fotobox-Bilder bleiben offen.

## Aufbau: Kreuzvalidierung nach Balken (aufnahme/kreuz.py)
- Alle von Menschen bestätigten Fotos werden einmal gekachelt (Datensatz kreuz-1). Ein Foto gilt nur dann als
  bestätigt, wenn es nicht mehr das unveränderte Vorlabel ist (auch leere Vorlabels zählen nicht).
- Die Balken (nie einzelne Fotos, Nachbarfotos überlappen) werden in 4 Gruppen mit möglichst gleich vielen Objekten
  geteilt. Jede Gruppe prüft einmal, die anderen trainieren. So wird jedes Foto genau einmal von einem Modell bewertet,
  das es nie gesehen hat. Die Gruppen sind fest (gleiche Eingabe, gleiche Gruppen).
- Härtetest: Balken mit Teil „Nur Test“ (B023, B025, 6 Fotos) trainieren nie. Jedes der Modelle wird zusätzlich auf
  ihnen geprüft. Diese Zahl ist unabhängig von der Wahl der besten Epoche; die Gruppenzahl ist es nicht ganz
  (ultralytics wählt best.pt nach der Prüfgruppe, leicht optimistisch).
- Fotos von B004 bis B008 fehlen im Datensatz, bis sie bestätigt sind. Werden bis dahin welche bestätigt (am besten ein
  ganzer Balken wie B006 oder B008), kann man sie als zusätzlichen Härtetest auf „Nur Test“ stellen und neu bauen.

## Läufe (13, nacheinander, Reihenfolge nach Nutzen)
| Läufe | Start | Training | Wozu |
|---|---|---|---|
| kreuz-alle | Kodytek | alle Balken außer „Nur Test“, Prüfung auf dem Härtetest | sofort Vorlabel-Modell für Risse |
| kreuz-g1 bis g4 -kodytek | Kodytek | alle übrigen Balken | Hauptergebnis |
| kreuz-g1 bis g4 -standard | yolo11n-seg | wie oben | Nutzen des Vorwissens |
| kreuz-g1 bis g4 -halb | Kodytek | etwa die Hälfte der Balken | Lernkurve |

- 40 Epochen, imgsz 1280, batch 2, wie Neurolign. Am Wochenende wird nichts getunt.
- Schätzung: 105 Kacheln, grob 10 s je Epoche, also gut 5 min je Lauf, insgesamt rund 1,5 bis 2 h. Ein Lauf mit
  best.pt gilt als fertig und wird bei einem Neustart übersprungen.
- Der Lauf „Kodytek ohne Nachtraining“ (alt: Lauf 0) entfällt: Klassen von Kodytek und Altholz sind nicht dieselben
  Nummern, ein ehrlicher Vergleich bräuchte eine Zuordnung. Bei Bedarf später.
- Gruppen mit sehr unterschiedlicher Größe: B021 allein hat 359 Objekte (viele Risse) und bildet eine Gruppe. Das ist
  keine Panne, die Zahl dieser Gruppe wird getrennt genannt.

## Auswertung (Sonntag, Server)
- Je Klasse R und P mit 95-%-Intervall über Fotos, Konfidenz ab 0,25, aus den Prüfgruppen und dem Härtetest getrennt.
  Kern ist auswertung.py (fehler je Lauf); Anpassung an die Läufe nach dem ersten Ergebnis.
- Äste zusammengefasst: Treffer plus vertauschte Astklasse zählt als gefunden.
- Risse als Linie sind schmal: zusätzlich mit IoU 0,3 rechnen, beide Werte nennen.
- Größenklassen in mm weglassen (auswertung.py rechnet mit dem Kodytek-Maßstab).
- Klassen mit weniger als etwa 30 Objekten im Training (Ast lebend, Harzgalle, Bohrloch, Riss Klebefuge): „keine
  Aussage“, nicht „geht nicht“.
- Bilder für den Call: ein Härtetest-Balken mit Vorhersagen, je zwei Beispiele Treffer, übersehen, Fehlalarm.

## Erfolgskriterium (vor dem Training festgelegt)
Mittel über die Gruppen, Konfidenz 0,25:

| Ergebnis | Riss Lamelle | Nagel-/Schraubloch und Äste (zusammen, nur wenn genug Objekte) | Aussage für den Call |
|---|---|---|---|
| gut | R ab 0,7 | R ab 0,7 und P ab 0,6 | Ansatz trägt, mit mehr Balken Richtung Kodytek-Niveau |
| offen | R 0,4 bis 0,7 | R 0,4 bis 0,7 | machbar, Engpass sind Daten, Lernkurve zeigt wie viel |
| schlecht | R unter 0,4 | R unter 0,4 | so nicht, erst Aufnahme, Klassen oder Labels prüfen |

Ohne genug Objekte für Nagel und Äste gilt für sie „keine Aussage“. Abplatzungen getrennt nennen, ohne Kriterium.

## Vorlabel aus kreuz-alle (Jan 29.11.2026)
KI-Sicht gegen Felix gemessen (STATUS.md): Äste und Löcher gut, Risse nur R 0,25. Darum nach etwa 10 min kreuz-alle
im ··· von Neurolign als Modell wählen und B004 bis B008 damit vorlabeln. Seine Härtetest-Zahl (Riss R) zeigt vorher,
ob es Risse besser findet als KI-Sicht. Jedes Foto, das damit schneller bestätigt wird, geht beim nächsten Bauen
in den Datensatz (kreuz-1 vorher löschen oder umbenennen, bilder.bauen überschreibt nicht).

## Ablauf am Mac (von Hand)
1. Labels vom Server holen: `bash ~/fehlstellenscan/mac/neurolign_abgleich.sh runter`.
2. Einmal bauen: `python aufnahme/kreuz.py bauen ~/fehlstellenscan/aufnahmen` (zeigt die Gruppen mit Objektzahl).
3. Starten: `python aufnahme/kreuz.py laufen ~/fehlstellenscan/aufnahmen` (je Lauf ein Log in
   datensaetze/kreuz-1/plaene/). Ergebnisse unter runs/segment/kreuz-*, Härtetest in kreuz-*/haerte.
Voraussetzung: Kodytek-Modell runs/segment/kodytek-seg1-n1280/weights/best.pt auf dem Mac (sonst bricht kreuz.py ab,
statt zu tauschen) und neue Bestätigungen vorher auf dem Server gespeichert.

## Was Montag ehrlich gesagt werden muss
- 22 Fotos von vielen Balken, iPhone in der Fotobox oder Einzelaufnahme. Machbarkeitszeichen, kein Leistungswert.
- Fast nur Risse sind häufig genug für eine Aussage.
- Labels von Felix und uns, ohne abgestimmte Richtlinie und je Foto von einer Person.
- Verdeckte Nägel, innere Fäule und Tiefe von Rissen sieht keine Kamera.
