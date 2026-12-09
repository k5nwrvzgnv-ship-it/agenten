# Segmentierung

Aus STATUS.md ausgelagert (09.12.2026), Text unverändert. Aktueller Stand und offene Punkte: ../../STATUS.md.

## Segmentierung: Masken zu Polygonen (masken.py)
Ziel (Jan 19.11.2026): yolo11n-seg auf Kodytek, Fehlstellen als Umriss statt Box. Grund: Die Norm misst Äste
am kleinsten Durchmesser (Henri), dafür braucht es den Umriss (daraus später gekippte Box, Ellipse, kleinster
Durchmesser in Python).
- Befehle `ansehen`, `bauen`, `gegenprobe`, `zeichnen`, `gruppenbilder` (je `--help`). numpy, Pillow, opencv, importiert
  datensatz.py aus demselben Ordner. Masken aus `Semantic Maps.zip` (jede einzeln im Speicher) oder einem Ordner.
- Bilder für Menschen (Gruppe, Folien): `gruppenbilder` macht je Bild drei JPGs, nur Masken, keine Boxen (Jan
  21.11.2026), deutsche Klassennamen, 1600 px breit: `_vergleich` (Markierung über Modell, Flächen), `_umriss`
  (Modell, nur Umriss), `_masse` (Modell, bei Ästen angepasste Ellipse mit Achsen und Länge × Breite in mm).
  mm aus dem Kodytek-Paper: quer 16,66 px/mm, längs 6,67 px/mm (Pixel nicht quadratisch, erst in mm umrechnen).
  Neonfarben je Klasse (Äste türkis/pink), Namensfelder weichen einander aus. Maße beruhen auf den großzügigen
  Pinsel-Masken, also eher zu groß. Kein ultralytics im Code: das Modell läuft
  auf dem Mac per `yolo segment predict`, gezeichnet wird auf dem Server. Mac (Umgebung an, ~/fehlstellenscan):

      mkdir -p gruppe/bilder gruppe/markierung
      for n in 153200022 153200004 153200015; do cp datensaetze/kodytek-seg-1/images/val/$n.bmp gruppe/bilder/; cp datensaetze/kodytek-seg-1/labels/val/$n.txt gruppe/markierung/; done
      yolo segment predict model=runs/segment/kodytek-seg1-n1280/weights/best.pt source=gruppe/bilder imgsz=1280 retina_masks=True save_txt=True save_conf=True save=False project=gruppe name=vorhersage exist_ok=True
      scp -r gruppe agents-user:agenten/fehlstellenscan/data/laeufe/kodytek-seg-1/
      scp -r runs/segment/gruppe/vorhersage agents-user:agenten/fehlstellenscan/data/laeufe/kodytek-seg-1/gruppe/

  (ultralytics legt `project=gruppe` unter runs/segment/ ab, Ausgabe „Results saved to“ zeigt den Pfad.)

  Server: `.venv/bin/python masken.py gruppenbilder --bilder data/laeufe/kodytek-seg-1/gruppe/bilder
  --markierung data/laeufe/kodytek-seg-1/gruppe/markierung --vorhersage data/laeufe/kodytek-seg-1/gruppe/vorhersage/labels
  --ausgabe data/laeufe/kodytek-seg-1/gruppe/fertig 153200022 153200004 153200015`.
- Umwandlung: je Klassenfarbe eine Binärmaske, `cv2.findContours`, jeder Fleck ein Objekt, Polygon durch die
  Mitten der Randpixel, normiert auf die echte Bildgröße. Weggelassen und in bericht.json einzeln gelistet:
  Flecken unter 2 px Breite oder Höhe (`klein`), Flecken ohne Fläche wie 1 px breite schräge Linien (`linie`).
  Unbekannte Farben werden gezählt, nicht umgewandelt. Löcher werden ausgemalt und gezählt. Maske mit anderer
  Größe als das Bild: Bild fällt weg, steht in `groesse_abweichend`.
- `bauen` übernimmt Bilder (Hardlinks) und Aufteilung aus einem Box-Datensatz (kodytek-1), also genau die
  eingefrorene Aufteilung. `--probe N`: die ersten N train-Bilder mit Objekten, train = val.
- Befunde an den 3 Masken auf dem Server (19.11.2026): Hintergrund 000000, nur Farben der Spezifikation, keine
  Mischfarben an den Rändern. Flecken gleich Boxen (8 von 8, dazu ein 1-px-Klickfehler aussortiert), jedes
  Polygon füllt seine Box. Die Masken sind mit dem Pinsel gemalt: Umrisse großzügig, deutlich größer als der
  dunkle Ast oder Streifen (quartzity mit Wellenrand). Für Maße wie den kleinsten Astdurchmesser heißt das:
  Kodytek-Masken messen eher zu groß. Vor Aussagen in mm an eigenen, enger gezeichneten Masken prüfen.

### Mac: Seg-Datensatz bauen und trainieren (von Hand)
Mac-Terminal, Umgebung an wie im Abschnitt Mac. Erwartet wird kodytek-1 aus dem Abschnitt davor.
Alles am Stück: seg_nacht.sh (Schritte 2-6, volles Training nur bei Probe-Mask-mAP50 ab 0,9, sonst Abbruch;
batch=4 als Ersatz, wenn batch=8 abbricht). Start: `caffeinate -i bash seg_nacht.sh 2>&1 | tee seg_nacht.log`.
Gestartet von Jan am 19.11.2026 abends. Probe bestanden (20 Bilder, 54 Objekte wie die Box-Probe, 9 min,
GPU 6,3 GB): Mask-mAP50 0,970, Mask-mAP50-95 0,675 (Box 0,970 / 0,718). Voller Lauf fertig 21.11.2026 09:42.

1. Skripte holen (datensatz.py wird von masken.py gebraucht):

       scp agents-user:agenten/fehlstellenscan/masken.py ~/fehlstellenscan/
       scp agents-user:agenten/fehlstellenscan/datensatz.py ~/fehlstellenscan/

2. Fünf Masken ansehen (Hintergrund, Farben, UNBEKANNT bei fremden Farben):

       python masken.py ansehen --masken "daten/kodytek/zip/Semantic Maps.zip" --anzahl 5

3. Vollen Seg-Datensatz bauen (liest alle 20.276 Masken einzeln, Dauer noch nicht gemessen):

       python masken.py bauen --vorlage datensaetze/kodytek-1 --masken "daten/kodytek/zip/Semantic Maps.zip" --ziel datensaetze/kodytek-seg-1

   Erwartet: dieselben Bildzahlen wie kodytek-1 (16.073 / 2.026 / 2.176), keine unbekannten Farben, Größe
   abweichend 0, fehlende Masken 0.
4. Gegenprobe, Bilder zum Draufschauen, ultralytics liest den Datensatz:

       python masken.py gegenprobe --seg datensaetze/kodytek-seg-1 --boxen datensaetze/kodytek-1 --ausgabe gegenprobe-seg.json
       python masken.py zeichnen --seg datensaetze/kodytek-seg-1 --ausgabe seg-bilder 100000000 100000061 100000062
       python -c "from ultralytics.data.utils import check_det_dataset; print(check_det_dataset('datensaetze/kodytek-seg-1/data.yaml'))"

   Abweichungen Flecken gegen Boxen sind zu erwarten (ein Riss in mehreren Stücken, zwei berührende Äste
   derselben Klasse als ein Fleck). Fehler wären große Abweichungen in einer ganzen Klasse.
5. Überanpassungstest (Mask-mAP50 muss gegen 1 gehen, sonst stimmt die Umwandlung nicht):

       python masken.py bauen --vorlage datensaetze/kodytek-1 --masken "daten/kodytek/zip/Semantic Maps.zip" --ziel datensaetze/kodytek-seg-probe20 --probe 20
       yolo segment train data=datensaetze/kodytek-seg-probe20/data.yaml model=yolo11n-seg.pt epochs=150 imgsz=1280 batch=4 mosaic=0 device=mps name=seg-probe20

6. Erst wenn 5 passt, volles Training (Speicher reicht nicht: batch=4). Nur val auswerten, test nicht anfassen:

       yolo segment train data=datensaetze/kodytek-seg-1/data.yaml model=yolo11n-seg.pt epochs=60 imgsz=1280 batch=8 device=mps name=kodytek-seg1-n1280

   Läufe landen in runs/segment/<name>/. Rechnung: Box-Modell 21 min je Epoche, Seg langsamer, also über 21 h.
7. Ergebnisse zum Server (Ordner gibt es dort):

       scp datensaetze/kodytek-seg-1/bericht.json gegenprobe-seg.json seg-bilder/*.png agents-user:agenten/fehlstellenscan/data/laeufe/kodytek-seg-1/
       scp runs/segment/seg-probe20/results.csv agents-user:agenten/fehlstellenscan/data/laeufe/seg-probe20/
       scp -r runs/segment/kodytek-seg1-n1280 agents-user:agenten/fehlstellenscan/data/laeufe/

- Hinweis Maskenauflösung: YOLO-seg lernt Masken in einem Viertel der Eingabegröße. Bei imgsz 1280 ist ein
  Maskenpunkt rund 9 Originalpixel; dünne Risse leiden zuerst (crack je Klasse ansehen). Abhilfe wäre
  `mask_ratio=2` (mehr Speicher), erst nach dem ersten Lauf entscheiden.

### Erstes Seg-Modell kodytek-seg1-n1280 (fertig 21.11.2026)
Dateien auf dem Server: data/laeufe/kodytek-seg1-n1280/ (results.csv, args.yaml, Kurven, Matrizen, val_batch0-2,
best.pt, last.pt), data/laeufe/kodytek-seg-1/ (bericht.json, gegenprobe-seg.json, 3 Kontrollbilder,
seg_nacht.log), data/laeufe/seg-probe20/results.csv.
- Datensatz kodytek-seg-1: train 16.068 / val 2.026 / test 2.176 Bilder. Keine unbekannten Farben, keine fehlende
  Maske. 5 Masken breiter als ihr Bild (z. B. 100000023: Bild 2777, Maske 2800; dazu 100000024, 104700046,
  104700048, 115100056, alle train): Bilder weggelassen, daher train 5 weniger als kodytek-1. Weggelassen 372
  kleine Flecken (Boxen: 434) und 58 Linien ohne Fläche. 1.307 Löcher ausgemalt (live_knot 459, knot_with_crack
  307, dead_knot 263), Art der Löcher nicht angesehen (Masken liegen nur auf dem Mac).
- Gegenprobe: Flecken je Teil und Klasse weichen höchstens um 4 von den Boxen ab, nur 67 von 20.270 Bildern
  haben eine Abweichung (meist ein Fleck mehr oder weniger). Masken und Boxen beschreiben dieselben Objekte.
  Kontrollbilder vom Mac 100000000/61/62 gleich wie die Server-Probe.
- Lauf: yolo11n-seg, imgsz 1280, batch 8, MuSGD (optimizer auto), mask_ratio 4, 60 Epochen. Rund 28 min je
  Epoche mit Prüfung (Epoche 1: 1.721 s); die 33,5 h enthalten eine Pause von rund 5,7 h zwischen Epoche 20 und
  25. GPU-Speicher laut Log bis 16,4 GB (meist 13-15 GB) von 24 GB.
- Verlauf: bester Stand Epoche 37 (best.pt). Danach sinkt der train-seg-Verlust weiter, val-seg-Verlust steigt
  (1,733 bei Epoche 35 auf 1,769 bei 60), Mask-mAP50-95 fällt von 0,413 auf 0,396. Leichte Überanpassung wie
  beim Box-Modell; 35-40 Epochen reichen.
- best.pt auf val (2.026 Bilder, 4.465 Objekte): Box P 0,753, R 0,672, mAP50 0,748, mAP50-95 0,457; Mask P
  0,753, R 0,669, mAP50 0,746, mAP50-95 0,413. Box-Modell kodytek1-n1280 zum Vergleich: mAP50 0,751, mAP50-95 0,460.
- Je Klasse Mask mAP50 / mAP50-95 (Box in Klammern): live_knot 0,868 / 0,420 (0,867 / 0,442); dead_knot
  0,851 / 0,449 (0,860 / 0,487); knot_missing 0,829 / 0,420 (0,829 / 0,470); knot_with_crack 0,845 / 0,580
  (0,845 / 0,591); crack 0,739 / 0,377 (0,749 / 0,462); quartzity 0,643 / 0,363 (0,634 / 0,421); resin
  0,768 / 0,348 (0,783 / 0,402); marrow 0,880 / 0,605 (0,869 / 0,637); blue_stain 0,293 / 0,151 (12 Objekte).
- Sichtprüfung val_batch0: Masken sitzen auf den Fehlstellen wie die Labels. Fehler wie beim Box-Modell: kleine
  Äste live/dead vertauscht (4 von 16 Bildern), Harz am rechten Brettrand (153200015) fehlt.
- Schluss: Erkennen gleich gut wie das Box-Modell, Masken kosten nichts. Die genaue Form (Mask-mAP50-95) liegt
  unter der Box, am deutlichsten bei crack, resin, quartzity: dünne oder unscharf gemalte Formen, passt zur
  Maskenauflösung (1/4) und zu den Pinsel-Masken. Inferenz 0,5 ms, Nachbearbeitung der Masken 6,5 ms je Bild.

## Seg-Modell auf Felix' Balken (balken.py, ab 21.11.2026)
Ziel (Jan 21.11.2026): kodytek-seg1-n1280 auf einem ganzen Balken ausprobieren. Quelle: Streifenbild aus
holzbalkenscan, Reihe ISO 800 (Testbalken 261019 Seite A, BSH mit 7 Lamellen, 6485 x 230 mm, 6 Px/mm), Lauf
20261107-010055 (Felix' Code unverändert). Balkenfeld im Streifen ab Pixel (204, 205), am Bild nachgemessen.
- `balken.py kacheln` schneidet den Streifen in Kacheln wie Kodytek-Bilder: 2800 x 1024, transponiert (Faser
  senkrecht wie bei Kodytek), je Richtung auf 16,66 Px/mm quer und 6,67 Px/mm längs gestreckt, also 168 mm quer x
  153,5 mm längs je Kachel. Ergebnis: 114 Kacheln (57 längs x 2 quer, Überlappung mind. 40 mm), 65 MB, in
  data/laeufe/balken-felix-iso800/kacheln/ mit kacheln.json (Lage jeder Kachel in mm). Sichtprüfung l010: sieht
  aus wie ein Kodytek-Bild, Ast quer gestreckt wie im Training.
- `balken.py karte` legt die Vorhersagen zurück auf den Balken (l längs ab Balkenanfang, q quer ab Oberkante, mm),
  verwirft Doppelte aus Überlappungen (Fund zählt nur in der Kachel, in deren Kern sein Schwerpunkt liegt) und
  schreibt funde.json, funde.csv (Semikolon) und je Meter ein Kartenbild (3 Px/mm) mit Umriss, Name, Konfidenz
  und bei Ästen Ellipse lang x kurz in mm.
- Grenzen: Das Streifenbild ist ein Handy-Mosaik (JPG, 6 Px/mm), für Kodytek-Maßstab quer 2,8-fach hochgerechnet;
  feiner als 6 Px/mm wird nichts. Holz gealtert, verschmutzt, BSH-Fugen: alles anders als Kodytek-Schnittholz.
  Ergebnis ist ein Eindruck, kein Messwert. Eine Markierung zum Vergleich gibt es nicht.
- Mac (Umgebung an, ~/fehlstellenscan):

      mkdir -p balken-felix && scp -r agents-user:agenten/fehlstellenscan/data/laeufe/balken-felix-iso800/kacheln balken-felix/
      yolo segment predict model=runs/segment/kodytek-seg1-n1280/weights/best.pt source=balken-felix/kacheln imgsz=1280 retina_masks=True save_txt=True save_conf=True save=False project=balken-felix name=vorhersage exist_ok=True
      scp -r runs/segment/balken-felix/vorhersage/labels agents-user:agenten/fehlstellenscan/data/laeufe/balken-felix-iso800/

  (Pfad der Labels steht in der Ausgabe „Results saved to“; Kacheln ohne Fund haben keine .txt.)
- Server: `systemd-run --user --scope -q -p MemoryMax=1500M .venv/bin/python balken.py karte --kacheln
  data/laeufe/balken-felix-iso800/kacheln --vorhersage data/laeufe/balken-felix-iso800/labels --ausgabe
  data/laeufe/balken-felix-iso800/karte`. Kacheln schneiden brauchte 17 s und 630 MB.
- Ergebnis 21.11.2026 (Vorhersage auf dem Mac, conf 0,25 Vorgabe; 113 von 114 Kacheln mit Fund): 267 Funde
  nach 271 verworfenen Doppelten. Riss 196 (61 ab 0,5), Ast tot 33 (15), Ast mit Riss 13 (11), Harz 14 (1),
  Ast lebend 10 (4), Mark 1. Karte: data/laeufe/balken-felix-iso800/karte/ (karte_00m..06m.jpg, funde.csv).
- Sichtprüfung Meter 1 bis 2 und Auszählung: 137 der 196 Risse sind flache Linien genau auf den Klebefugen der
  Lamellen (quer bei 35, 70, 105, 140, 175, 210 mm), zusammen 16,8 m. Das Modell hält BSH-Fugen für Risse; Kodytek
  kennt keine Fugen. Einzelne Risse innerhalb einer Lamelle sehen echt aus (Schwindrisse), nicht gezählt.
- Äste: Die gefundenen sitzen auf echten Ästen, Maße plausibel (7 bis 21 mm). Es fehlen aber deutlich sichtbare
  Äste (Meter 1 bis 2 etwa 4 übersehen bei 6 gefunden, grob geschätzt) und ein dunkles Ausbruchloch bei
  l 1710 mm. Konfidenzen niedrig (Median 0,44 bei Ast tot). Gealtertes, dunkles Holz und Handy-Mosaik sind fürs
  Modell fremd.
- Schluss: Fürs Erkennen von Ästen auf Altholz taugt das Kodytek-Modell als Startpunkt, nicht als Ergebnis.
  Fugen als eigene Klasse oder Maske (Lage aus der Lamellenteilung) und eigene Altholz-Labels sind nötig (passt
  zu docs/plan-erster-test-altholz.md). Ohne Markierung gibt es keine Zahl für Trefferquote.
