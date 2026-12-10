# Prüfliste vor jedem Training (Fehlstellen-Scan, YOLO-seg)

Entstanden 07.12.2026 nach den GPU-Läufen altholz-3 V0-V3: Der Kodytek-Start wurde gefahren, ohne zu klären, was vom
Vorwissen ankommt, und der Bericht wertete Äste nicht aus. Beides hätte vor dem Lauf auffallen müssen.

Gilt für jeden Trainingsplan und jeden Prompt an den Mac oder den GPU-Agenten. Ergänzt docs/plan-trainingsagent.md
(dort: Messlatte, Seeds, Laborbuch). Ablauf: Plan schreiben, dann eine eigene Prüfung gegen diese Liste (frischer
Blick, Rolle „YOLO-Trainingsexperte“), erst dann an Jan. Jeder Punkt wird im Plan beantwortet oder als „nicht
zutreffend, weil …“ markiert. Ein offener Punkt heißt: nicht starten.

## 1. Frage und Erwartung
- Welche Frage beantwortet der Lauf, welche Klasse soll besser werden, um wie viel (Zahl vorher)?
- Was ist die Basis, gegen die verglichen wird, und liegt sie mit gleicher Prüfmenge vor?
- Reicht ein Lauf für die Antwort, oder liegt der erwartete Unterschied im Rauschen (ein Seed, unter 100 Objekte)?

## 2. Daten je Klasse
- Objekte je Klasse im Trainingsteil zählen (nicht gesamt). Unter etwa 100 lernt yolo11n eine Klasse kaum,
  unter etwa 30 gar nicht. Solche Klassen zusammenlegen, weglassen oder vorher labeln, und das im Plan sagen.
- Gibt es Klassen, die wir erkennen wollen, aber kaum labeln (Beispiel 07.12.: Astloch 2 Objekte)?
- Klassengrenzen, die Menschen selbst unsicher ziehen (Ast gegen Ast mit Riss, Riss gegen Fuge): zusammenlegen
  prüfen oder Labelrichtlinie schärfen, bevor Training etwas „verbessern“ soll.
- Anteil Kacheln ohne Objekt; Kanten der Kacheln: werden Objekte zerschnitten, wie viele Reste unter 10 px?

## 3. Maßstab und Bildgröße
- Größe der Objekte in Pixeln auf der Kachel (Median, unteres Quartil) gegen imgsz. Unter etwa 16 px kurze Seite
  wird es für YOLO schwer; dann größere Auflösung oder kleinere Kacheln.
- Gleicher Maßstab (px/mm) beim Training, bei der Prüfung und später im Einsatz? Bei Vorwissen aus einem anderen
  Satz: Maßstab dort (Kodytek Äste Median 72 px, Altholz-Kacheln 49 px, 07.12.).
- Dünne Formen (Risse): reicht mask_ratio 4, oder ist das eine Frage für mask_ratio 2 / Pixelmodell?

## 4. Vorwissen (Startgewichte)
- Was wird übernommen? Ultralytics kopiert nur Gewichte mit gleichem Namen und gleicher Form. Bei anderer
  Klassenzahl wird die letzte Klassenschicht neu und zufällig angelegt; das Modell weiß dann nicht mehr, welches
  Merkmal „Ast“ heißt. Erwartung bei yolo11n-seg: „Transferred x/y“ mit x nur wenige unter y (die Klassenschichten
  der drei Stufen). Zahl im Log nachsehen und im Bericht nennen.
- Passen Klassennummern zwischen Quelle und Ziel (Kodytek 0-9 gleiche Reihenfolge wie unsere 0-9)? Dann die
  Klassenschicht übertragen (Zeilen kopieren) statt neu anlegen, oder Klassenzahl gleich halten.
- Schützt der Plan das Vorwissen vor dem Überschreiben bei kleinem Datensatz: freeze (z. B. 10 = Backbone),
  kleinere lr0, kürzer, oder Quelldaten im Training mischen? Ohne eins davon ist nach 150 Epochen meist nur
  „lernt schneller“ übrig.
- Vorher billig prüfen: Startmodell ohne Training auf unserer Prüfmenge. Findet es nichts, hilft Vorwissen kaum
  (Bilder zu verschieden), und das Geld gehört in Labels.

## 5. Training
- optimizer: „auto“ wählt je nach Iterationszahl ein anderes Verfahren und eine andere Lernrate. Bei Vergleichen
  fest einstellen und im Plan nennen.
- Epochen und Abbruch: best.pt nach Prüfmenge schönt die Prüfzahl (plan-trainingsagent.md). Feste Epochen, last.pt.
- Augmentation zum Holz passend: Spiegeln ja; Farbe (hsv) nur so weit, wie Licht und Holz wirklich schwanken;
  Mosaik bei großen Kacheln prüfen; copy_paste für seltene Klassen erwägen.
- Seeds: mindestens zwei, wenn das Ergebnis eine Entscheidung tragen soll.
- Speicher und Laufzeit vorher schätzen, Budget je Lauf nennen.

## 6. Plausibilität vor dem eigentlichen Lauf
- Kleiner Überanpassungstest: 10 Kacheln, 100 Epochen. Lernt das Modell die nicht auswendig, stimmt etwas an
  Labels oder Einstellungen nicht.
- val_batch0_labels ansehen: sitzen die Labels auf den Fehlstellen, stimmen die Klassennamen?
- Nach Klassen-Umschlüsselung: Objekte je neuer Klasse = Summe der alten.

## 7. Bericht
- Jede Klasse, die wir erkennen wollen, mit R und P je Prüfmenge und Härtetest, nicht nur eine Auswahl. Ast ist
  immer dabei.
- Gleiche Zählung für alle Läufe (auswertung.py oder ultralytics, nicht gemischt), mit Objektzahl je Klasse.
- Unterschied unter dem Rauschen = kein Unterschied. Ein Gewinn in einer Klasse bei Verlust in einer anderen ist
  eine Abwägung für Jan.
- „Transferred x/y“, gewählter optimizer und lr, beste Epoche und Verlauf von seg_loss (val).
