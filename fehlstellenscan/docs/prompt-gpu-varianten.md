Fehlstellen-Scan altholz-3: drei Varianten auf der Colab-GPU

Ziel: Herausfinden, was das schwache Ergebnis von altholz-3-gpu verbessert (Masken mAP50-95 Prüfung 0,070,
Härtetest 0,109; nur nagelloch gut, crack und abplatzung schwach, Überanpassung ab etwa Epoche 25). Drei Läufe,
die aufeinander aufbauen, damit man sieht, welcher Schritt was bringt. Gleicher Ablauf wie altholz-3-gpu
(Datensatz liegt schon auf der Agent-Box, Skripte colab/train_altholz.py auf deinem Branch).

Grundlage für alle Läufe: Rezept wie altholz-3-gpu (epochs=150 patience=50 imgsz=1280 batch=-1 workers=4 seed=0,
GPU G4, sonst L4). Nur das ändern, was je Variante genannt ist. Der Lauf altholz-3-gpu ist die Basis (V0), nicht
neu trainieren.

1. Startgewichte holen (6 MB, gleicher Schlüssel wie der Datensatz, nur lesen):
   rsync -a -e "ssh -i ~/.ssh/fehlstellenscan" agent@neurolign.meldro.de:gewichte/kodytek-seg1-n1280.pt ~/fehlstellenscan/gewichte/
   sha256 beginnt mit f6493683c0512e7a. Das ist unser YOLO11n-seg, 60 Epochen auf Kodytek (16.000 Holzbilder,
   andere Klassen). Ultralytics übernimmt das Netz und baut den Kopf für unsere Klassen neu; die Meldung
   „Transferred x/y items“ mit x deutlich unter y ist darum richtig. Steht x bei 0 oder fast 0: anhalten, melden.

2. V1 „kodytek-start“: model=<pfad>/kodytek-seg1-n1280.pt statt yolo11n-seg.pt. Daten unverändert.
   name=altholz-3-v1-kodytek

3. V2 „6 Klassen“: wie V1, dazu eine Kopie des Datensatzes mit zusammengelegten Klassen. Das Original nicht
   ändern. Kopie ~/fehlstellenscan/datensaetze/altholz-3-k6 (Bilder als Hardlinks oder Symlinks, labels neu).
   In jeder Label-Zeile nur die erste Zahl (Klasse) ersetzen, Polygone unverändert:
     4 crack, 19 riss_klebefuge                     -> 0 riss
     0 live_knot, 1 dead_knot, 2 knot_missing       -> 1 ast
     3 knot_with_crack                              -> 2 ast_mit_riss
     12 nagelloch, 10 bohrloch, 11 metall           -> 3 loch
     18 abplatzung                                  -> 4 abplatzung
     17 fuge                                        -> 5 fuge
     alle anderen (resin, marrow, insektenfrass, verbindung, quartzity, blue_stain, overgrown, farbe, faeule)
                                                    -> Zeile weglassen
   data.yaml und haerte.yaml mit diesen 6 Namen (0-5) und dem neuen path. Danach zählen: Objekte je neuer Klasse
   und Teil müssen der Summe der alten aus bericht.json entsprechen (riss = crack + riss_klebefuge usw.). Weicht
   etwas ab: anhalten, melden. Kachelzahlen bleiben 1191/372/33, auch Kacheln ohne Objekt bleiben drin.
   name=altholz-3-v2-k6

4. V3 „feine Masken“: wie V2, dazu mask_ratio=2 (Masken in halber statt Viertel-Auflösung, für dünne Risse).
   Braucht mehr Grafikspeicher; AutoBatch wählt dann kleiner, das ist in Ordnung. name=altholz-3-v3-mask2

5. Je Lauf wie bei altholz-3-gpu prüfen: best.pt auf Prüfung (val) und Härtetest (haerte.yaml), je Klasse.
   Härtetest nie fürs Training oder für Entscheidungen im Lauf nutzen.

6. Bericht an Jan, kurz, deutsch, eine Seite:
   - Tabelle V0 bis V3: Epochen (beste), Laufzeit, Einheiten, Masken mAP50 und mAP50-95 für Prüfung und Härtetest.
   - Weil V2/V3 andere Klassen haben, ist „all“ nicht direkt vergleichbar. Darum zusätzlich je Lauf die Klassen
     riss (V0/V1: crack), loch (V0/V1: nagelloch), abplatzung, ast_mit_riss (V0/V1: knot_with_crack) mit Mask
     Precision, Recall, mAP50, mAP50-95, Prüfung und Härtetest.
   - Ab welcher Epoche der val-Verlust (seg_loss) wieder steigt, je Lauf.
   - Je Lauf das erste Bild des Härtetests links Labels, rechts Vorhersage.
   - Ein Satz je Variante, was sie gebracht hat; Unterschiede unter 0,02 mAP als „kein Unterschied“ werten.
   Pfade zu best.pt, results.csv, Logs.

Rahmen: ein Lauf nach dem anderen, Einheiten pro Lauf etwa 2-3, zusammen höchstens 12. Scheitert V1 (etwa beim
Laden der Gewichte), V2 und V3 trotzdem mit yolo11n-seg.pt als Start fahren und das im Bericht sagen. Nichts
löschen, nichts woandershin hochladen, nichts erfinden; bei Fehlern Befehl und Meldung nennen.
