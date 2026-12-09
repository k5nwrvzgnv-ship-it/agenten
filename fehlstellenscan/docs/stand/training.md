# Training Altholz, GPU-Läufe, Auswertung, Werkbank

Aus STATUS.md ausgelagert (09.12.2026), Text unverändert. Aktueller Stand und offene Punkte: ../../STATUS.md.

## Training, Härtetest, GPU-Server, GPU-Läufe (06.-07.12.2026)

- Training und Härtetest nach Holzart (06.12.2026, Jan: Härtetest soll prüfen, was das Training sieht; BSH und
  verwittertes Altholz gibt es kaum, Altholz sägerau/gehobelt ist wichtig). Einordnung nach Fotos (Claude, von Jan nicht
  bestätigt): Vollholz frisch B004-B006; BSH B007, B008, B021-B024; Altholz gehobelt B009-B012, B014, B018-B020; Altholz
  sägerau B013, B016, B017 (nur 72 Objekte); Altholz verwittert B015, B025-B027. Ziel-Aufteilung: Prüfung B004, B007;
  Härtetest B019, B020 (gehobelt), B027 (verwittert), 86 Objekte; alles andere Training, auch B023/B025 (BSH und
  verwittert sind zu selten, um sie dem Training zu nehmen). Sägerau bleibt ganz im Training, Lücke: erst mit mehr
  sägerauen Fotos ein Balken davon in den Härtetest. Stand 06.12. abends: Aufteilung gesetzt (Training 1.404, Prüfung 383,
  Härtetest 86 Objekte), Training altholz-3 läuft auf dem Mac (yolo11n-seg, 150 Epochen, Geduld 50, nur Altholz, 137/41/5
  Fotos), Ergebnis offen. altholz-2 war nach Epoche 2 abgebrochen (wertlos); Jan hat am Mac den Code geholt und fest
  zurückgesetzt. Vorschlag Code: fest erst nach fertigem Lauf, nicht schon beim Start.
- Abgleich runter vor dem Training darf jetzt 20 statt 5 Minuten dauern (server.py ABGLEICH_S 1200, 06.12.2026, Jan
  „ja, anheben“); Server-Dienst neu gestartet, Mac hat den neuen Code (06.12.). Erster Start brach am 06.12. mit 5 Minuten ab.
- GPU-Server von einem Bekannten Jans (06.12.2026, Ausstattung offen): Training dort per Agent aus Jans Dashboard.
  Prompt docs/prompt-gpu-training.md. Export data/export/altholz-3 (YOLO-seg, Aufteilung wie altholz-3, 1191/372/33
  Kacheln, 918 MB, gebaut mit bilder.bauen per Einmal-Skript, kein Befehl im Code). Zugriff: eigener Schlüssel des
  GPU-Servers, in ~/.ssh/authorized_keys mit command="rrsync -ro .../data/export",restrict (nur lesen, nur Export).
  Neuer Export nach Labeländerungen: Skript wird bei Bedarf als Befehl gebaut.
- GPU-Läufe altholz-3 V0-V3 fertig (Bericht des GPU-Agenten 07.12.2026, Plan #530 im Dashboard; Prompt
  docs/prompt-gpu-varianten.md): Masken mAP50-95 Prüfung V0 0,070, V1 Kodytek-Start 0,080, V2 6 Klassen 0,115 (bestes),
  V3 feine Masken 0,107; Härtetest 0,109 / 0,128 / 0,098 / 0,174 (V3 fast nur durch ast_mit_riss mit 2 Objekten).
  Gewinn nur V2 bei loch (0,256 -> 0,322); Kodytek-Start lernt nur schneller. Budget überschritten (16,3 statt ~15
  Einheiten). Gewichte jetzt auch hier: data/laeufe/kreuz/gewichte-gpu/<Lauf>.pt (je 6 MB, nicht im Repo).
  Offen (Jan): Schlüssel gpu-fehlstellenscan aus ~/.ssh/authorized_keys entfernen (Zeile 4, das Board hat Kopien).
- GPU-Läufe V0-V3 auf der Trainingsseite, Abschnitt Ergebnis (07.12.2026, live, Start altholz-3-v2-k6): je 46 Fotos
  (Härtetest 5, Prüfung 41). Vorhersagen rechnete der GPU-Agent auf der CPU seiner Box (keine GPU dort) mit
  docs/prompt-gpu-vorhersagen.md (Aufbau wie kreuz.py gpu), Archiv ergebnis-altholz-3.tar.gz (sha256 fbf55954...ca3d255)
  über Jans Mac (twitter-vps, Datei in /tmp der Box) nach data/, entpackt nach data/laeufe/kreuz/vorhersagen/altholz-3-*,
  dann `ergebnis.py bauen ... altholz-3-gpu altholz-3-v1-kodytek altholz-3-v2-k6 altholz-3-v3-mask2`. Geprüft per
  Playwright an einer Kopie ohne Anmeldung (Port 8799), nicht am echten Dienst mit Anmeldung. Anzeige: K6-Klasse loch
  heißt auf der Seite „Nagel-/Schraubloch“, umfasst aber auch bohrloch und metall; riss heißt „Riss Lamelle“.
  Ersatzweg ohne GPU-Agent: `kreuz.py gpu <export> <gewichte>` am Mac (device=mps).
  Ergebnis-Ansicht beim Fotowechsel: Foto und Umrisse bleiben verborgen, bis das neue Foto (rund 2,3 MB) geladen ist
  (ergebnis.js, Klasse laedt). Vorher lagen über langsame Leitung die neuen Umrisse auf dem alten Foto (Jan 07.12.2026).

## Auswertung (auswertung.py, ab 23.11.2026)
Gegenprobe ohne ultralytics: was das Modell je Objekt richtig und falsch macht, und wie genau es in mm misst.
- `fehler`: Markierung (YOLO-seg) gegen Vorhersage (`yolo segment predict save_txt save_conf`) je Bild. Zuordnung
  nach Konfidenz absteigend, IoU der Masken ab 0,5, erst gleiche Klasse (Treffer), dann über Klassen (vertauscht),
  Rest übersehen bzw. Fehlalarm. Konfidenzschwelle `--konf` (Vorgabe 0,25). Ausgabe bericht.json (je Klasse R, P,
  95-%-Intervall per Bootstrap über Bilder, R je Größenklasse <5/5-10/10-20/20-40/>=40 mm kurze Achse,
  Verwechslungen, bei Ast-Treffern Vorhersage minus Markierung in mm) und fehler.csv (eine Zeile je Objekt).
  Auch Person gegen Person (zweite Markierung als --vorhersage). Ohne `--bilder` gilt 2800 x 1024; schmalere
  Kodytek-Bilder (z. B. 2777) verschieben die mm dann um rund 1 %, die IoU kaum.
- `messung`: messung.csv aus dem Messprotokoll gegen funde.json von `balken.py karte`. Zuordnung nach Lage
  (Mitte, höchstens 20 mm), nur Ast-Klassen; `--laenge-spiegeln` / `--hoehe-spiegeln`, wenn Ende A oder Kante K
  im Streifenbild auf der anderen Seite liegt. Ergebnis: Modell minus Messschieber (Ellipse kurz gegen d_min, lang
  gegen d_max, Bland-Altman), Äste ohne Fund, Abweichung zwischen zwei Messenden.
- Geprüft 23.11.2026 an den 3 Gruppenbildern (data/laeufe/kodytek-seg-1/auswertung-gruppe/): 8 markiert, 7
  Treffer, Harz in 153200015 übersehen (wie in der Sichtprüfung), in 153200004 ein Ast doppelt vorhergesagt (tot
  0,56 Treffer, lebend 0,66 Fehlalarm, im Vergleichsbild nachgesehen). Äste: Vorhersage im Mittel 0,8 mm breiter
  als die Markierung (n=6).
- val komplett (23.11.2026, Vorhersage conf 0.05 auf dem Mac, Auswertung ab 0,25): data/laeufe/kodytek-seg1-n1280/
  val-auswertung/ (markierung, vorhersage, ergebnis/bericht.json, fehler.csv). 4.465 markiert: 3.628 Treffer,
  316 Klasse vertauscht, 521 übersehen, 693 Fehlalarme. R / P je Klasse: live_knot 0,846 / 0,812, dead_knot
  0,799 / 0,814, knot_missing 0,812 / 0,812, knot_with_crack 0,851 / 0,708, crack 0,753 / 0,658, quartzity
  0,591 / 0,573, resin 0,730 / 0,756, marrow 0,889 / 0,712, blue_stain 0,250 / 0,231 (12 Objekte).
- Kleine Äste fallen ab: R unter 5 mm kurze Achse live 0,72, dead 0,65, knot_missing 0,68, knot_with_crack 0/20;
  ab 5 mm 0,85-0,91. Verwechslungen vor allem dead -> live (136) und live -> dead (89), quartzity -> marrow (22).
  Äste: Vorhersage im Mittel 0,87 mm breiter als die Markierung (sd 2,2 mm, n=3.027).
- Gegenprobe mit der Werkbank (FiftyOne evaluate_detections, Masken-IoU 0,5, gleiche Vorhersagen, ab 0,25): R und
  P je Klasse auf zwei Stellen gleich wie auswertung.py. Die Zuordnung in auswertung.py ist damit bestätigt.
- Mit ultralytics (Mask P 0,753 R 0,669, mAP50-95 0,413) nicht direkt vergleichbar: ultralytics wählt die Schwelle
  nach bestem F1 und mittelt je Klasse (Mittel der Klassen hier: P 0,68 R 0,72). FiftyOne-mAP (COCO, Masken)
  0,374, niedriger, weil nur Vorhersagen ab 0,25 eingehen. Für Vergleiche zwischen Modellen: auswertung.py oder
  ultralytics, aber immer dasselbe.
- Neu rechnen (Server): `systemd-run --user --scope -q -p MemoryMax=1500M .venv/bin/python auswertung.py fehler
  --markierung data/laeufe/kodytek-seg1-n1280/val-auswertung/markierung --vorhersage
  data/laeufe/kodytek-seg1-n1280/val-auswertung/vorhersage --ausgabe data/laeufe/kodytek-seg1-n1280/val-auswertung/ergebnis`
  (16 s). Markierung und Vorhersage lädt mac/werkbank_val.sh hoch.

## Werkbank (Mac, FiftyOne, ab 23.11.2026)
FiftyOne zeigt Bilder mit Markierung und Vorhersage im Browser, wertet je Objekt aus und speichert Ansichten.
Freigabe Jan 23.11.2026: Python 3.13 von python.org und fiftyone (mac/requirements-werkbank.txt) in eigener
~/fehlstellenscan/.venv-werkbank. FiftyOne kann laut Doku und PyPI (1.22.1) kein Python 3.14, darum nicht in der
Trainings-.venv. Nicht auf dem Server (eigene MongoDB, zu wenig Speicher).
- Code: werkbank.py (reine Umwandlung YOLO-seg -> Rechteck plus Maske, mm wie auswertung.py, getestet) und
  mac/werkbank_laden.py (importiert fiftyone, nur Mac, vom Gerüst-Test ausgenommen, weil im Unterordner).
- Beim Laden: Auswertung je Objekt (Masken-IoU 0,5, Konfidenz ab 0,25; Felder eval und eval_frei ohne
  Klassenzwang), Bericht je Klasse, mAP, verdächtige Labels (compute_mistakenness). Gespeicherte Ansichten:
  übersehen, Fehlalarme, kleine Äste übersehen (unter 10 mm), Klasse vertauscht, verdächtige Labels zuerst.
- Läuft seit 23.11.2026 (fiftyone 1.22.1, Python 3.13.17, M4 Pro). save_view mit overwrite und Auswertung auf der
  gefilterten Ansicht funktionieren; Laden und Auswerten von val rund 1-2 min. Bericht: data/laeufe/kodytek-seg1-n1280/
  werkbank-val.txt, Vergleich mit auswertung.py im Abschnitt Auswertung. Die Vorhersage lief auf der CPU.
- Ähnlichkeitskarte und Einzigartigkeit (compute_visualization, compute_uniqueness) brauchen ein Bildmodell,
  vermutlich torch in .venv-werkbank: erst nach Jans Okay.
- Plan Werkbank für Henri und Felix (Jan 23.11.2026 „merken, erstmal lassen“, nichts eingerichtet): Subdomain
  werkbank.meldro.de (Name noch offen). Jan bei INWX: A 84.247.188.205, AAAA 2a02:c207:3020:9076::1. Jan als root:
  Caddy-Block wie lia.meldro.de (basicauth je ein Benutzer für Henri und Felix, Hash per `caddy hash-password`,
  HSTS) mit reverse_proxy 127.0.0.1:5151. Claude: mac/werkbank_teilen.sh startet Oberfläche plus `ssh -N -R
  127.0.0.1:5151:127.0.0.1:5151 agents-user` und `caffeinate`, ctrl-c beendet beides. Erreichbar nur, solange das
  Skript läuft (FiftyOne und Bilder bleiben auf dem Mac). Henri und Felix können Tags und Ansichten ändern (nur
  Datenbank, werkbank_val.sh baut neu). Port 5151 auf dem Server frei; ob sshd Weiterleitung erlaubt, ungeprüft
  (50-cloud-init.conf nur für root lesbar).
- Datenschutz: FiftyOne sendet laut eigener Angabe Nutzungsstatistik, abschalten wie unten (wie sync=False bei
  ultralytics). Mit `fiftyone config do_not_track` prüfen.

Einrichten (einmal, Mac-Terminal; erneut starten schadet nicht, holt auch neue Skripte):

    mkdir -p ~/fehlstellenscan/mac && scp agents-user:agenten/fehlstellenscan/mac/werkbank_einrichten.sh ~/fehlstellenscan/mac/
    bash ~/fehlstellenscan/mac/werkbank_einrichten.sh

Das Skript prüft Python 3.13 (sonst öffnet es python.org: neueste 3.13 mit Mac-Installer, am 23.11. 3.13.17), holt
die Skripte, baut .venv-werkbank, installiert fiftyone und schaltet die Statistik ab (`do_not_track: true`).

Benutzen (Mac-Terminal):
- val komplett: `bash ~/fehlstellenscan/mac/werkbank_val.sh`. Vorhersage mit der Trainings-.venv (conf 0.05,
  löscht vorher alte Vorhersagen, weil yolo anhängt; Ausgabe landet in runs/segment/val-vorhersage/seg1),
  Markierung und Vorhersage zum Server, Laden mit Auswertung (--ersetzen --nur-laden), Bericht werkbank-val.txt
  zum Server, dann Oberfläche http://localhost:5151 (Beenden mit ctrl-c).
- Nur ansehen: `.venv-werkbank/bin/python mac/werkbank_laden.py zeigen --name kodytek-seg1-val`.
- Felix' Balken: `.venv-werkbank/bin/python mac/werkbank_laden.py kacheln --kacheln balken-felix/kacheln
  --vorhersage runs/segment/balken-felix/vorhersage/labels --name balken-felix-iso800`.
