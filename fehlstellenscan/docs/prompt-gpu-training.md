Training Fehlstellen-Scan altholz-3 auf diesem GPU-Server

Ziel: YOLO-Segmentierung (Fehlstellen an Holz) mit unserem fertigen Datensatz trainieren. Die Bilder liegen auf
unserem Server, du holst sie per SSH (nur lesen). Fertig ist es, wenn best.pt und die Kennzahlen auf Prüfung und
Härtetest vorliegen.

1. SSH-Schlüssel (nur für diesen Zweck):
   ssh-keygen -t ed25519 -N "" -C gpu-fehlstellenscan -f ~/.ssh/fehlstellenscan
   Gib den Inhalt von ~/.ssh/fehlstellenscan.pub aus und HALTE AN. Jan trägt ihn auf unserem Server ein, nur lesend
   und nur für den Export-Ordner. Weiter erst, wenn Jan "Schlüssel ist drin" schreibt.

2. Datensatz holen (rund 920 MB, Server neurolign.meldro.de, User agent; der Schlüssel sieht nur den Export-Ordner,
   darum ist der Pfad relativ):
   mkdir -p ~/fehlstellenscan/datensaetze
   rsync -a --info=progress2 -e "ssh -i ~/.ssh/fehlstellenscan" agent@neurolign.meldro.de:altholz-3/ ~/fehlstellenscan/datensaetze/altholz-3/
   Andere Befehle als rsync lehnt der Server ab, das ist so gewollt. Schreiben geht nicht.

3. Inhalt: YOLO-seg-Format, Kacheln 1280 px aus 183 Fotos. images/{train,val,test}, labels/{train,val,test},
   data.yaml (train/val), haerte.yaml (Härtetest = test, nie im Training), bericht.json (Zahlen je Teil und Klasse).
   Erwartet: train 1191, val 372, test 33 Kacheln, 12 Klassen. Weicht das ab, anhalten und melden.
   In data.yaml und haerte.yaml steht path: mit unserem Serverpfad. Ersetze ihn durch den lokalen absoluten Pfad
   (~/fehlstellenscan/datensaetze/altholz-3, ausgeschrieben). Sonst nichts an den Daten ändern.

4. Umgebung: eigene venv in ~/fehlstellenscan/.venv mit ultralytics und einem torch passend zur CUDA-Version
   (nvidia-smi prüfen). Nichts systemweit installieren. Wenn sudo oder Systempakete nötig wären: anhalten und fragen.

5. Training, gleiches Rezept wie auf dem Mac, nur device auf die GPU:
   yolo segment train data=<pfad>/data.yaml model=yolo11n-seg.pt epochs=150 patience=50 imgsz=1280 batch=-1
     workers=4 device=0 project=~/fehlstellenscan/runs/segment name=altholz-3-gpu seed=0
   Lange Läufe in tmux oder nohup, damit sie eine getrennte Verbindung überleben.

6. Danach best.pt prüfen:
   yolo segment val data=<pfad>/data.yaml model=<lauf>/weights/best.pt imgsz=1280 split=val
   yolo segment val data=<pfad>/haerte.yaml model=<lauf>/weights/best.pt imgsz=1280

7. Bericht an Jan, kurz, deutsch: GPU, Laufzeit, Epochen bis Abbruch, Masken-mAP50-95 und mAP50 sowie Recall und
   Precision je Klasse für Prüfung und Härtetest (Tabelle), Pfad zu best.pt, results.csv und den Logs.
   Nichts löschen. Keine Daten woandershin hochladen. Nichts erfinden; scheitert etwas, Befehl und Fehlermeldung nennen.
