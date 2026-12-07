# Status: Agent fehlstellenscan (Fehlstellen-Scan)

## Zweck
Arbeit mit YOLO für Jans Forschungsprojekt zur Fehlstellenerkennung an Holzlamellen (HNEE, Betreuung
Prof. Böhme): Datensätze bauen und prüfen, Trainingsläufe auswerten und vergleichen, später Vorhersagen auf
neuen Bildern. Getrennt von uni/ (Moodle, Post) und holzbalkenscan/ (Prüfstand für Felix' Streifenbilder;
die können später als Dateien Eingabe werden).

- Konstruktion gekippter Vierseiten-Scanner, Index C = Gleitleisten statt Rollen (02.12.2026, Henris Feedback über
  Jan: Rollen sind schlecht für krumme oder verdrehte Balken, PTFE-Leisten geben eine feste Auflage; Jan „speedmode“,
  nicht entschieden, nichts gesendet). Balken 1,0 bis 2,5 m, bis 240 x 180, 70 kg, 20°. Je zwei Bodenleisten
  40 x 10 (y 20-60, 140-180) und eine Anschlagleiste (z 8-48): in der Station PTFE auf Gleitholmen 40x40 von x ±230
  bis ±410 (Kamerafenster ±230 frei, einzige Lücke 460 = Henris Teil 1, kürzester Balken 1 m erfüllt), in Ein-/Auslauf
  PE-UHMW auf Kantholz (2 Boden-, 1 Anschlagschiene aus zwei Kanthölzern), 2 mm tiefer. Messrad auf der Unterseite
  zwischen den Leisten. Fußtraverse Bahn 650. Mechanik 614 EUR (B: 662), Leistenpreise geschätzt (kein Meterpreis
  40 x 10 gefunden), ganz PTFE rund 870. Nachteil: Schiebekraft 88-264 N statt ~26 N (μ angenommen: PTFE 0,10-0,20,
  PE-UHMW 0,15-0,30, keine Messwerte gefunden); Vorteil: rutscht quer sicher an den Anschlag. Henris „Form
  zurückrechnen“ steht als Idee in der README, nicht gebaut. Alles in docs/konstruktion/README.md, Blatt FS-010,
  zeichnungssatz-scanner.pdf (FS-500 jetzt Gleitbahn-Segment), listen/bestellliste-D.csv, ansichten/, modell3d/,
  step/. Code konstruktion/ (auslegung.py: auflage_luecke, schiebekraft, gleitet_an, MU_GLEIT; katalog.gleitleiste;
  modell.gleitholme, gleitbahn_b/_welt; aenderungen CODE_INDEX C, neuer Schlüssel station.fenster_x, bahn.rollen
  entfällt, joch_x höchstens 380), Tests tests/test_konstruktion*.py. Erzeugen: `systemd-run --user --scope -p
  MemoryMax=2500M .venv/bin/python -m konstruktion.bauen --pruefen` (Prüfung bestanden 02.12., rund 90 s).
  Kaufrollen-Funktionen in katalog.py bleiben (falls die Bahn wieder Rollen bekommt). Index B steht in Git bis
  0b03d87, Index A im Archiv data/konstruktion/archiv-index-A-vor-henri.tar.gz. Henris Wunsch Index B in
  wuensche.jsonl ist „erledigt“ (15° geprüft, bleibt 20°; Ansichten und Handy-Modell; 1 m über Index C).
  Offen: Reibwert per Kippversuch messen (Altholz auf PTFE und PE-UHMW), Angebot für die Leisten, Laser mit 70°
  Fächer, Bezugshöhe 750, Handy-Modell auf echtem iPhone öffnen. Rüdiger am 03.12. 12:32 neu gestartet (Vorlagen, Nachsuche; Jan „Ja, neu starten“), davor 02.12. 09:43 (Jan „Ja, neu
  starten“), kennt Index C und station.fenster_x.
  Maßänderungen setzt Rüdiger selbst um (data/konstruktion/aenderungen.json, Versionen ab Index D); Bauform-Wünsche
  aus data/konstruktion/wuensche.jsonl hier im Code einbauen, erledigte tragen „erledigt“. Rüdiger schickt bei
  „senden“, neuer Version und /zurueck Zeichnungssatz, Kosten, Bilder und Handy-Modell (gruppe_logik.SATZ_DATEIEN).
  pruefen.sh: shared/agentkit test_schreibschutz war vorher rot (aufnahme/app ohne Schreibschutz, Sache des Hauptordners).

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
  Einheiten). Gewichte nur beim GPU-Agenten (/home/fleet-agent/fehlstellenscan/runs/segment/altholz-3-*).
  Offen (Jan): Schlüssel gpu-fehlstellenscan aus ~/.ssh/authorized_keys entfernen (Zeile 4, das Board hat Kopien).
- Bilder der GPU-Läufe auf der Trainingsseite (Jan 07.12.2026 „lieber auf dem Mac später“), Code fertig, Mac-Lauf offen:
  `kreuz.py gpu <export> <gewichte>` sagt am Mac Prüfung (val) und Härtetest (test, B019/B020/B027) des Exports vorher,
  Markierung bei V2/V3 mit kreuz.K6 umgeschlüsselt (wie im Training), Aufbau wie `kreuz.py vorhersagen`. Ansicht
  Ergebnis: Klassen riss/loch/ast_mit_riss in den Farben von crack/nagelloch/knot_with_crack, Start mit
  altholz-3-v2-k6. Am Server mit Attrappe an den echten Daten geprobt (46 Fotos passen). Ablauf:
  1. Mac: die vier best.pt vom GPU-Agenten nach ~/fehlstellenscan/gewichte-gpu/<Lauf>.pt (altholz-3-gpu,
     altholz-3-v1-kodytek, altholz-3-v2-k6, altholz-3-v3-mask2).
  2. Mac (~/fehlstellenscan): `scp agents-user:agenten/fehlstellenscan/aufnahme/kreuz.py aufnahme/`,
     `rsync -a --exclude train/ agents-user:agenten/fehlstellenscan/data/export/altholz-3 datensaetze/` (rund 240 MB),
     `.venv/bin/python aufnahme/kreuz.py gpu datensaetze/altholz-3 gewichte-gpu`,
     `scp -r datensaetze/kreuz-vorhersagen/altholz-3-* agents-user:agenten/fehlstellenscan/data/laeufe/kreuz/vorhersagen/`.
  3. Server: `systemd-run --user --scope -p MemoryMax=1500M .venv/bin/python aufnahme/ergebnis.py bauen
     data/laeufe/kreuz/vorhersagen data/neurolign/aufnahmen altholz-3-gpu altholz-3-v1-kodytek altholz-3-v2-k6
     altholz-3-v3-mask2`; ergebnis.js ist sofort live, kein Neustart nötig. Danach Seite am echten Bild prüfen.

## Ziele und Wettbewerb (Jan 12.11.2026)
- Ziele: (1) Forschungsprojekt HNEE. (2) Mit Prototyp und Projekt auf die Ausschreibung der TU für einen
  Altholz-Scanner bewerben. (3) BSH-Werken einen Scanner vor dem Kappen zur Endloslamelle vorschlagen.
- Wettbewerb: Dataspree (Proof of Concept „Oberflächeninspektion“, gezeigt 12.11.2026). Stand laut ihren Folien:
  eine Sichtseite, eine Kamera (5.472 px, 0,035 mm/px, also rund 19 cm je Bild), Balkenhöhe muss eingegeben
  werden, Kalibrierung vor Ort nötig, Toleranz der Vermessung nicht genannt, erkannt vor allem Bohrlöcher und
  Äste; Tracking über Bildgrenzen, weitere Defekttypen und Laborintegration erst im Ausblick. Ihr Berichtsentwurf
  (Balkenkarte, Merkmalsliste, Grenzwerte, Balken-ID) ist ein Demo-Bild mit widersprüchlichen Maßen und bewertet
  OK/nicht OK nach Fläche, nicht nach Sortierklasse. Für BSH-Kapplinien gibt es nach Claudes Wissen (ungeprüft)
  eingeführte Anbieter (Microtec Goldeneye, WEINIG CombiScan); vor einem Vorschlag an Werke Markt recherchieren.
- Marktrecherche Kappscanner (12.11.2026): docs/markt-kappscanner.md (Anbieter, Preise, Zielgruppe, Lücke, Fragen
  an die zwei Werke). Befunde: (1) MiCROTEC und WEINIG decken den Markt ab, vier Seiten, Laser plus Farbe,
  Röntgen optional, 2,5 bis 20 m/s; WEINIG hat eigene Einstiegsgeräte (SOLID SCAN 1000, EasyScan Smart C).
  (2) Neupreise nirgends öffentlich; verbreitete Alternative ist Kreidemarkierung von Hand plus optimierende
  Kappsäge. (3) Normweg für Kamera plus YOLO ist apparativ unterstützte visuelle Sortierung (DIN 4074-3:2025-06),
  nicht maschinelle Festigkeitssortierung nach EN 14081. Kostenschwelle nur über die zwei Werke klärbar.
- Recherche Hardware und Training (20.11.2026): docs/recherche-hardware-training.md (Notizen daneben). Befunde:
  (1) 5-10k reicht für einen Demonstrator (zwei Farbzeilen- oder Flächenkameras oben/unten, Hand-Durchschub mit
  Messrad-Encoder, Lichttunnel, Laserlinie Eigenbau Klasse 2, Jetson), nicht für Industrie (45-140k geschätzt).
  (2) Engpass ist die Annotation, nicht Rechenzeit; eigener Kodytek-Lauf liegt auf dem Niveau publizierter
  Arbeiten mit 3.500 Bildern. (3) Verdeckte Nägel, innere Fäule, A-Kategorien sieht keine Kamera. (4) WIn-Altholz
  (FNR, HNEE-koordiniert, NIR-Handscanner) ist Anknüpfungspunkt für die Bewerbung.
- Recherche Trainingsprotokoll (01.12.2026): docs/recherche-training-optimierung.md (Befund, Quellen, Rangliste E1-E8), docs/plan-trainingsagent.md (Protokoll Trainings-Agent, nicht gebaut). Kern: Fehler vor allem verwittertes Holz und uneinheitliche Klassengrenzen; bisherige Unterschiede nicht entscheidbar (best.pt auf der Prüfgruppe gewählt, Seed-Rauschen unbekannt); zuerst E1 Referenz mit Seeds, E2 Mensch gegen Mensch.
- Recherche Normfrage Ast (01.12.2026): docs/recherche-normfrage-ast.md, gegengeprüft. Normtext nicht gelesen. Belegt ist nur: DIN 4074-1:2026-05 ersetzt 2012-06, die Änderungsliste nennt keine Äste; DIN 4074-3:2025-06 regelt Apparate (Nachweis mechanische Eigenschaften und Reproduzierbarkeit). Aus Sekundärquellen: Astrinde zählt zum Ast, Astloch wie Ast, verwachsen/nicht verwachsen egal; Kantholz kleinster Durchmesser je Seite durch Seitenbreite, Kantenast mit Bogenhöhe (S7 3/5, S10 2/5, S13 1/5); Bretter kantenparallel mit 150-mm-Astansammlung. Altholz nur BW-Leitfaden. Vorschläge V1-V8 für die Labelrichtlinie, nicht entschieden. Offen für Henri: Normtext 5.1, dunkler Ring ohne Rinde, „Flügelast“. Notiz für Code: auswertung.py setzt die kurze Ellipsenachse ohne Einschränkung mit dem Normmaß gleich; bei Kantenästen falsch (Bogenhöhe), bei Brettern ist das Normmaß kantenparallel.
- Recherche Industriekamera und Licht fürs Training (01.12.2026): docs/recherche-kamera-licht.md, gegengeprüft.
  Befunde: Licht (Richtung, Streiflicht für Risse) zählt schon beim Training mehr als die Kamera; Gerätewechsel kann
  die Leistung etwa halbieren (Pathologie), darum Endmodell mit Endkamera; jetzt kein Kauf, erst Versuch A (Streiflicht
  in der Box, unter 50 EUR), B (12-MP-Bayer-RAW gegen 48-MP-HEIC), C (Leih-Industriekamera). Nicht entschieden.
- Recherche Pi-Kamera gegen Industriekamera, Signalverlust fürs Training (01.12.2026): docs/recherche-pi-kamera-signale.md,
  nicht gegengeprüft. Befunde: Farbtreue kaum ein Verlust (Konstanz per Licht, AWB aus, Farbkarte); Verluste bei feinen
  Rissen: IMX708 ist Quad-Bayer mit Remosaic im Sensor (Artefakte belegt), 1,4-µm-Pixel (Rauschen, Dynamik geschätzt),
  10 statt 12 Bit, Handy-Objektiv mit Motorfokus. Pi 5: DNG ungepackt anfordern (gepackt = komprimiert). Drei
  Zusatzmessungen für Stufe 0b (Remosaic/Binning, Rauschen, Farbe am Rand). Nicht entschieden.
- Recherche Aufnahme des Querschnitts (01.12.2026): docs/recherche-querschnitt.md, nicht gegengeprüft. Befunde: für
  YOLO auf den Flächen wenig, für die Sortierung viel; nur am Querschnitt: Jahrringbreite (KVH S10 bis 6 mm, Messstrecke,
  25 mm um die Markröhre ausgenommen), Einschnitt/Markröhrenlage (KVH herzgetrennt), Ringschäle, Querschnittsmaß und
  Baumkante, Holzart. Stirnseitenfotos sind auch die Labels für einen späteren Markröhren-Schätzer aus den Längsseiten
  (wie MiCROTEC). Hürde bei Altholz: Ringe oft erst nach Kappen oder Anschleifen lesbar. Nichts gebaut, nicht entschieden.
- Konzept Scanaufbau mit vier Kameras, 700 EUR (Jan 01.12.2026, Recherche fertig, nicht entschieden, nichts bestellt):
  docs/reports/Scanaufbau mit vier Kameras.md (Notizen in docs/research_notes/ gleichen Namens). Vorschlag: 4 x Camera
  Module 3 an 2 x Pi 5, 40x40-Anschlag mit Andruckrollen (Unterseite und Anschlagseite fest), zwei Linienlaser Klasse 1
  für Abstand und Profil der beiden anderen Seiten, 16 schaltbare LED-Leisten (diffus plus vier Streiflichtrichtungen),
  Messrad mit Pico löst im Stillstand aus, PETG-Klemmen auf die Box-Stangen. 621 EUR Teile plus 79 EUR Reserve, Pi-
  Preise geschätzt. Erst Stufe 0 (rund 260 EUR, Teile bleiben): 0a Licht = Versuch A, 0b eine Kamera gegen das iPhone.
  LiDAR/ToF verworfen (sehen keine Risse). Offen: Stangendurchmesser, 3D-Drucker, Tragkraft der Böcke, Stand der Box.
- Recherche maschinelle Sortierung von Altholz / Timber Grader MTG (01.12.2026): docs/reports/Maschinelle Sortierung
  von Altholz.md (Notizen in docs/research_notes/). Befunde: MTG misst nur die Längs-Eigenfrequenz (E_dyn), die
  Klassen sind Neuholz-Lizenzen und sortieren Altholz zu hoch; E_dyn erklärt an Altholz R² 0,5-0,77 der
  Biegefestigkeit (n 19-45), lokale Löcher/Zapfenlöcher sieht es kaum, dort hilft YOLO; keine EN für Altholz, nur
  BW-Leitfaden 2025; ohne eigene Biegeversuche (EN 408, mind. ca. 40 Balken) kein Festigkeitsmodell. Offen: Rohfrequenz-
  Export des MTG, Prüfmaschine für Biegeversuche. Nichts gebaut, nicht entschieden.
- Recherche Altholzmarkt, Quoten, Vergleich Altholz- gegen KVH/BSH-Scanner (01.12.2026): docs/reports/Altholz Markt
  und KI Scanner.md (Notizen in docs/research_notes/). Befunde: rund 8 Mio. t Altholz/a, 80 % verbrannt, Wiederverwendung
  von Balken ohne Statistik; keine Recycling- oder Wiederverwendungsquote in DE/EU, auch kein Entwurf (AltholzV-Novelle
  steht seit 2020); Hebel ist die fehlende Norm für Altholz (ECOS: hybride Sortierung). Bergen und Entnageln kosten etwa so
  viel wie neues KVH. Kein Produkt für Einzelbalken, aber viel Forschung (Cornell, DRASTIC mit offenem Datensatz, TU BS).
  Empfehlung: Altholz für die TU-Bewerbung als Forschung und Sortierhilfe; BSH nur als Nachrüst-Assistent, wenn die zwei
  Werke das bestätigen. TU-Ausschreibung online nicht gefunden, Name und Bedingungen offen. Nicht entschieden.
- Recherche günstige Sensorik für den Scanner (04.12.2026, Jan „richtig Gas geben“, nicht gegengeprüft, nichts
  entschieden oder bestellt): docs/reports/Günstige Sensorik für den Scanner.md (Notizen in docs/research_notes/ gleichen
  Namens). Befunde: (1) Größter Zugewinn ist ein waagerechter Wiegeplatz neben der Bahn (2 Plattform-Wägezellen + HX711,
  Klopfton per Hubmagnet + Mikrofon, Feuchte-Handgerät): Rohdichte und E_dyn, rund 350-550 EUR geschätzt. In der
  gekippten Station wiegen ist falsch (Reibung am Anschlag bis ~7 % der Last). (2) Ohne Neukauf: Laserbilder auch beim
  Schieben -> dichte Querschnitte (Volumen, Baumkante, Krümmung); Bildregistrierung als zweiter Weggeber. (3) Metall:
  Verwerfung im Scanaufbau-Bericht hält nur für einen Rahmen; Pulsinduktions-Spulen je Fläche erreichen laut Hersteller
  die Mitte, Spulen in die Bahn, nicht in die Alu-Station. (4) Tracheideneffekt billig (Klasse-1-Punktlaser ~40 EUR),
  belegt an Neuholz, an Altholz ungeprüft -> Versuch. (5) Versuche: Wärmebild TC001/P2 Pro + Halogen, UV 365, AS7265x,
  Polfilter, FDC2214; Knacken: Si-Push-Broom-Hyperspektral, Mikrowelle mit NanoVNA, gebrauchter Gocator; extern: NIR
  >1100 nm, XRF, Röntgen (StrlSchG, nur Referenzmessung). Rangliste 20 Positionen, Erweiterungsplan E1-E3. Abgeglichen mit
  Exposé FP1/FP2 (03.12.) und Transkript 03.12.: Rang 1-4 (Laser im Lauf, Bildregistrierung, Gocator-Referenz, ArUco/IMU)
  gehören zu Ausbaustufe 2 des Exposés, Pulsinduktion nach E1 (Metall ist FP-2-Klasse, Entnageln). Querschnitt laut
  Exposé bis 260 x 180. 04.12. auf Jans Wunsch gestrafft (rund 4.200 statt 7.700 Wörter, Tabellen, Liste „Nicht
  verfolgen“; alle Einzelquellen stehen in den Notizen). Zum Lesen: docs/reports/Günstige Sensorik kurz.md und .pdf
  (knapp 2 Seiten, Renderer-Art bericht; Jan: 13 Seiten liest keiner). Offen: viele Preise geschätzt, kein Sensor an Altholz im Durchschub validiert, nicht
  entschieden, ob die Erweiterungen ins Exposé gehören.
- Entwurf Aufnahme-Apparatur für den Termin bei Felix am 27.11.2026 (22.11.2026, nicht entschieden):
  docs/entwurf-aufnahme-apparatur.md und unterlagen/apparatur-skizze.svg. Jans Vorgaben: Licht und Abstand fest,
  wenig Aufwand, smart mit Metadaten. Vorschlag: fertige LED-Fotobox mit Schlitzen als Reiter auf dem Balken,
  Jans Fund Somikon 40 cm (h 250 mm, rund 22 Px/mm, Flächen bis 23 cm, laut Jan meist so), Kamera-App mit festen Werten, Balkendaten per iPhone-Kurzbefehl, Zuordnung der Fotos
  per EXIF-Zeit mit Skript `aufnahme.py ordnen` (noch nicht gebaut, wartet auf Jans Okay).
- Konzept erstes Training bis Montag 30.11. (umgeplant, Jan 29.11.2026 „Ja okay“): docs/konzept-training-montag.md.
  B004 bis B008 sind nur Vorlabels, darum Kreuzvalidierung nach Balken über die bestätigten Einzelaufnahmen
  (22 Fotos, 605 Objekte), „Nur Test“-Balken B023/B025 als Härtetest. aufnahme/kreuz.py (bauen, laufen) mit
  tests/test_kreuz.py gebaut, am Server an den echten Daten geprobt (105 Kacheln, 4 Gruppen); auf dem Mac noch nicht
  gelaufen. Offen: Auswertung der 12 Läufe (auswertung.py anpassen), Kodytek-Modell auf dem Mac prüfen.
  Behoben (Jan 30.11.2026): Kette.fertig zählt ein Vorlabel ohne bestätigtes Objekt nie als fertig, auch leer nicht
  (betraf 7 Fotos B004/B007/B008, jetzt wieder offen). Leer bestätigen = in Labeln speichern. tests/test_fertig.py.
- Nachtlauf 29./30.11.2026 fertig (alle fünf, Ergebnis in docs/ergebnis-training-30-11.md): 150 statt 40 Epochen hebt
  die Güte von 0,14 auf 0,22, Äste zusammen auf 0,28; s und m bringen nichts mehr; Risse R 0,35 bis 0,52 bei P 0,15
  bis 0,49. Weiter offen: IoU 0,3 für Risse, mehr bestätigte Fotos (B004 bis B008), Modelle mit Ast-Klasse sind
  nicht fürs Vorlabel in Neurolign nutzbar.
- Risse mit IoU 0,3 (30.11.2026, fertig, Ergebnis in docs/ergebnis-training-30-11.md): `kreuz.py vorhersagen
  <aufnahmen>` am Mac (alle kreuz-*/nacht-*, conf 0,05, mit Markierung und Bildgrößen nach datensaetze/kreuz-vorhersagen,
  per scp nach data/laeufe/kreuz/vorhersagen), `kreuz.py auswerten <ordner>` am Server (Scope MemoryMax 1500M, 19 s).
  IoU 0,3 hebt Riss-R nur um etwa 0,05 bis 0,10: bestes n150 R 0,42 P 0,74, s-Äste R 0,57 P 0,38 (Härtetest);
  Prüfgruppe 0,12 bis 0,28. Die Modelle übersehen Risse wirklich. Vorhersagen ab 0,05 liegen dort, eine andere
  Konfidenzschwelle lässt sich ohne Mac prüfen (kreuz.KONF bzw. auswerten(ordner, konf)).
- Konfidenzschwelle geprüft (30.11.2026, Nachtläufe, ergebnis-training-30-11.md): verschiebt nur zwischen R und P, kein
  Modell erreicht R 0,7 bei brauchbarem P. Kompromiss n150 bei 0,15: Riss R 0,54 P 0,57 (Härtetest). Für Vorlabel 0,10
  bis 0,15 sinnvoll; in Neurolign ist sie je Vorlabel einstellbar (vorlabeln.py KONF 0,25, Bereich 0,05 bis 0,95).
- Pixelmodell für Risse (Jan 30.11.2026 „Ja, so umsetzen“, Plan docs/plan-riss-pixelmodell.md): U-Net nur für crack
  gegen nacht-n150, gleiche Kacheln und Aufteilung. Fertig und ausgewertet (docs/ergebnis-training-30-11.md, Abschnitt
  Pixelmodell): Ziel verfehlt. Härtetest Pixel U-Net R 0,67 P 0,37 gegen n150 R 0,59 P 0,67; Prüfgruppe U-Net besser
  (F1 0,66 gegen 0,57). Fehlalarme fast alle auf B025 (freies Holz), Klebefugen-Risse 16 von 51 gesehen. Recall steigt
  kaum: Engpass sind die Daten, nicht die Auflösung. Lauf am Mac 49 min, Modell runs/riss/riss-unet/best.pt (Mac),
  Vorhersagen in data/laeufe/kreuz/vorhersagen/riss-unet, Bilder dazu in .../riss-unet/bilder/. B025 (verwittertes
  Altholz): Fehlalarme an der ausgefransten Kante (26 %), auf aufgerissenen Fasern und einer Lamellenfuge (vielleicht
  ein übersehener Klebefugen-Riss, prüfen). aufnahme/riss_pixel.py (ohne
  torch, tests/test_riss_pixel.py): Umriss -> Maske, Karte -> Stücke im YOLO-seg-Format (kreuz.py auswerten zählt
  unverändert), Mittellinie mit 3 px Toleranz (R, P, F1, Längenanteil), Klebefugen-Risse gesehen (Hälfte der
  Mittellinie getroffen). Masken über 15 % Fläche werden nicht verdünnt (Zhang-Suen dauert sonst über 30 s je Kachel),
  zählen ganz als Vorhersage. Server: `systemd-run --user --scope -p MemoryMax=1500M .venv/bin/python
  aufnahme/riss_pixel.py auswerten data/laeufe/kreuz/vorhersagen [Lauf ...]` (n150: 1 min 46 s).
  Basis n150 nach Pixeln, Härtetest: bei 0,15 R 0,59 P 0,67 F1 0,62 (bestes), bei 0,10 R 0,64 P 0,59; Klebefugen
  2 von 51 (0,15), 11 von 51 (0,05). Prüfgruppe bestes F1 0,57. Erfolg laut Plan: R um 0,15 höher bei gleichem P
  (also etwa R 0,79 bei P 0,59) oder R 0,7 bei P ab 0,5.
  Mac: mac/riss_unet.py (torch, torchvision aus der Trainings-.venv, kein neues Paket; ResNet34-Encoder ImageNet, Zweig
  in voller Auflösung, 512er Ausschnitte, 60 % um Risspixel, nur Spiegeln, BCE plus Dice, AdamW 3e-4 Kosinus,
  150 Epochen, Geduld 50, best.pt nach Prüfgruppen-F1 bei 0,3/0,5/0,7/0,85). Befehle am Mac (~/fehlstellenscan, Umgebung an):
      scp agents-user:agenten/fehlstellenscan/aufnahme/{riss_pixel,linien,kreuz}.py aufnahme/
      mkdir -p mac && scp agents-user:agenten/fehlstellenscan/mac/riss_unet.py mac/
      .venv/bin/python mac/riss_unet.py pruefen
      caffeinate -i .venv/bin/python mac/riss_unet.py trainieren --probe
      caffeinate -i .venv/bin/python mac/riss_unet.py trainieren
      .venv/bin/python mac/riss_unet.py vorhersagen
      scp -r datensaetze/kreuz-vorhersagen/riss-unet agents-user:agenten/fehlstellenscan/data/laeufe/kreuz/vorhersagen/
  Am Server: riss_pixel.py auswerten (riss-unet nacht-n150, 5 min) und kreuz.py auswerten (Objekte, IoU 0,3).
  Am Mac: Gewichte mit curl nach ~/.cache/torch/hub/checkpoints/ laden (Python von python.org ohne Zertifikate).
- Risse auf der Trainingsseite (Jan 30.11.2026 „sichtbar auf Neurolign web“): Abschnitt Risse unter Modelle, volle
  Breite (seite/versuche.js, versuche.css; aufnahme/versuche.py, tests/test_versuche.py). Pixel-Tabelle (Prüfung und
  Härtetest nebeneinander, Schwelle je Lauf nach bestem F1 der Prüfung: n150 0,15, U-Net 0,25), eingeklappt Objekte
  IoU 0,3 aller Läufe (iou-auswertung.json, Konfidenz 0,25). Die Fotos je Lauf sind seit 30.11. abends durch den
  Abschnitt Ergebnis ersetzt; Weg /versuch/<Lauf>/<Foto>.jpg und riss_pixel.py bilder gibt es noch, die Seite nutzt
  sie nicht mehr.
- Ergebnis auf der Trainingsseite (Jan 30.11.2026 „visualisiert sehen, welche Maske unser Modell auf welche Fehlstelle
  legt“, live, Dienst neu gestartet): ganz oben, volle Breite. Modell wählen (oder in der Modellliste anklicken), Fotos
  Härtetest B023/B025 (nie im Training, gleich für alle) und Prüfgruppe des Modells. Foto groß mit Markierung (weiß) und
  Modell (Klassenfarbe, Füllung, Strichmuster wie Labeln, Farben fest „neon“ wie labeln-optik.js), Schwelle per Regler
  (Start: beste Pixel-Schwelle des Laufs, sonst 0,25), Klassen des Fotos mit Anzahl markiert / Modell, Klick zeigt nur
  diese Klasse, Zoom Rad/Plus/Minus/Pinch. Daten: aufnahme/ergebnis.py baut je Lauf <Lauf>/umrisse.json aus den
  Kacheln (Markierung je Klasse vereinigt, Vorhersage per kacheln.zusammen entdoppelt, jetzt mit Kastentest vorab),
  Weg /versuch/<Lauf>/umrisse.json (versuche.umrisse), tests/test_ergebnis.py. Nach neuen Vorhersagen: 
  `systemd-run --user --scope -p MemoryMax=1500M .venv/bin/python aufnahme/ergebnis.py bauen
  data/laeufe/kreuz/vorhersagen data/neurolign/aufnahmen` (30 s, alle 19 Läufe). Aufgeräumt: Balkentabelle eingeklappt.
  Lesehilfe für die Gruppe: docs/lesehilfe-training.md. Geprüft mit Playwright am echten Dienst und an Kopie
  (1440/390), Prüfer in frischem Kontext, eine Korrekturrunde (Tooltips). Modellliste (Jan 30.11.2026 „Ja, zusammenfassen“):
  kreuz-g1..g4-<Art> als eine Zeile kreuz-<Art> mit Mittel (Güte, R je Klasse, Spanne min bis max als graue Linie),
  aufklappbar (training.js KREUZ, gruppe); „Bestes je Klasse“ vergleicht die Mittel. axe meldet zwei alte
  Kontrastbefunde (blasse Modellzeilen, legend im Trainingsformular ohne Mac).
- Vorlabeln verbessert (Jan 30.11.2026, live, Test an B008 S3 07 mit nacht-n150 bei 15 %: 47 -> 38 Vorschläge):
  vorlabeln.einfuegen ersetzt mit gewählten Klassen nur deren offene Vorlabel (Risse vom Modell, Äste von KI-Sicht
  bleiben; Kette, Server, KI-Sicht reichen lauf/auftrag "klassen" durch) und entdoppelt Stücke derselben Klasse
  (vorlabeln.doppelt: 80 % der Punkte höchstens 0,6 % der Bildseite vom anderen Umriss, das größere bleibt).
  Labeln: bei Umrissen mit wenigen Punkten (Vorlabel) Klick auf den Rand fügt einen Punkt ein, Doppelklick auf
  einen Punkt entfernt ihn (mindestens 3 bleiben); Doppelklick selbst erkannt (Chrome meldet detail 0), gilt auch
  fürs Löschen von Rissen-Punkten. Empfehlung Vorlabel: erst Äste/Löcher der KI-Sicht bestätigen oder Risse-Klasse
  wählen, dann Risse mit nacht-n150 bei 0,15.
- Labeln mit iPad und Apple Pencil (Jan 02.12.2026 „mit Pencil statt am Laptop rumklicken“; nur labeln.js, live ohne
  Neustart): Stift zieht einen Befund in einem Zug, ohne vorher Zeichnen zu wählen. Ende nah am Anfang (unter 30
  Bildschirmpunkten oder einem Fünftel der Länge) = Umriss mit der zuletzt gewählten Klasse, Überstand über den Anfang
  abgeschnitten; sonst Riss-Linie (wie Enter beim Polygon). Ausgedünnt per Douglas-Peucker (1 bzw. 1,5 Bildschirmpunkte),
  kürzer als 8 Punkte zählt nicht. Trennung Stift/Finger (Jan 03.12.2026, iPad-Feedback): Stift wählt nicht mehr.
  Stift tippt zweimal = Riss von Start bis Ende (zuletzt gewählte Linienklasse); Stift auf Griffen des gewählten
  Objekts zieht Punkte; Stift bis 48 Bildschirmpunkte neben einem gewählten Riss (zwischen Anfang und Ende) setzt
  einen Mittelpunkt im nächsten Stück und zieht ihn (naheStelle); ebenso neben dem Umriss einer gewählten Fläche
  (Jan 04.12.2026, naheStelle mit ring, Fläche wird dabei gebacken wie beim Punkt-Einfügen per Klick); Stift tippt auf einen
  Punkt (ohne Ziehen) = Punkt weg (punktWeg, Riss behält 2, Fläche 3 Punkte, Fuge nicht); ziehen verschiebt. Sonst zeichnet er. Finger (sobald ein Stift da war):
  tippen wählt, auch auf dem Nummernschild (Schilder liegen oben, gut bei Überlappung), das gewählte Objekt an Fläche,
  Linie oder Schild ziehen verschiebt es ganz, sonst schieben, zwei Finger zoomen; beim Zeichnen wählt der Finger
  nichts. Maus ohne Stift unverändert, Schild anklicken wählt auch dort. Ab 1024 px: Objekte, Bearbeiten und
  Bilderleiste per Symbol in der Werkzeugleiste ein-/ausklappen (localStorage nl-zu); Speicherstand im Kopf nur noch
  als Punkt (ungespeichert = Akzentfarbe, Satz als Tooltip), damit der Kopf auf dem iPad nicht umbricht. Logik dp,
  strichForm, naheStelle in tests/js/labeln_stift.mjs (10 Fälle), Ablauf per Playwright an B004-Kopie mit
  nachgestellten Pen-/Touch-Ereignissen (1180 x 820), axe ohne Befunde; nicht am echten iPad, nicht in Safari.
  Stift gleich mit und ohne Zeichnen-Knopf (Tipp, dann doch ein Strich: der Strich zählt).
  Breiten-Regler für Risse logarithmisch (0 bis 1000 von minW bis 20 mm, wPos/wAus); beim Ziehen nur Bild, Wert und
  Kacheln neu, nach dem Loslassen Liste und Fuß, das Bearbeiten-Feld wird nicht neu gebaut (Jan meldete Springen auf
  dem iPad; in Chrome nicht nachstellbar, Ursache vermutet: Neuaufbau unter dem Finger).
  Jans Feedback 04.12.2026 (nur labeln.js, live ohne Neustart): (1) Zeichnen-Knopf zeigt die gemerkte Form
  (localStorage nl-form); war Rechteck gemerkt, taten Klicks nichts. Jetzt: Klicken statt Aufziehen wechselt auf Polygon
  mit diesem Punkt (zfFertig), Aufziehen bleibt Rechteck/Ellipse. (2) Regler Größe/Glätten bzw. Breite stehen über den
  Klassen; Plus/Minus baut das Bearbeiten-Feld nicht neu (schritt, reglerZeig), gegen Springen auf dem iPad (nicht am
  iPad geprüft). (3) Kleinster Durchmesser exakt über die konvexe Hülle (huelle, massRoh; Wert bis rund 1 % kleiner als die
  alte 2-Grad-Rechnung), Linie von der Ecke senkrecht auf die Gegenkante statt durch die Mitte der Form; bei
  eingebuchteten Formen kann ein Ende über der Einbuchtung liegen. Test tests/js/labeln_mass.mjs (8 Fälle).
  Offen: Liste auf der rechten Seite (data-seite=rechts) behält das linke Einklapp-Symbol.
- Absicherung Labeln (Jan 02.12.2026, „Felix will labeln, ich bin offline“; live, Dienst 09:57 neu gestartet):
  Ungespeicherte Änderungen sichert labeln.js alle 4 s und beim Verlassen im Browser (localStorage nl-entwurf:<Foto>,
  mit Server-Stand). Nach Absturz oder Neuladen kommen sie zurück (Hinweis, Foto öffnet zuerst, als geändert markiert),
  wenn der Server-Stand gleich ist; sonst bleibt der Entwurf liegen, Hinweis „nicht übernommen“. Gespeichert = Entwurf
  weg, nach 14 Tagen weg. Dazu: nie geöffnete Fotos mit ungespeicherter Änderung (Entwurf, fehlgeschlagenes
  Gruppen-Speichern) verlieren sie beim Öffnen nicht mehr (messen baut aus st statt roh). Grenze fürs Speichern eines
  Fotos 8 MB statt 1 MB (server.MAX_LABEL; größtes Foto B021 S1 001 lag bei 0,5 MB). Test
  test_grosses_label_geht_durch; Entwurfslogik nur mit Node an einer Nachbildung geprüft (7 Fälle), nicht im echten
  Browser (Playwright-Installation nicht erlaubt). Sicherung aller Labels und Verläufe vor dem Tag:
  data/neurolign/sicherung-labels-20261202-095727.tar.gz. Unverändert schon vorhanden: atomares Schreiben, Schutz
  gegen Überschreiben (stand), Verlauf jeder Fassung in <Foto>.verlauf.jsonl.
- Labeln Tempo (Jan 02.12.2026 „in Bezug auf Geschwindigkeit überarbeiten, keine Bugs“; nur labeln.js, live ohne
  Neustart): Dauerspeicher hinter dem Zwischenspeicher je Aufgabe für form, mass, mitte, Pfad und Rahmen. Gültig über
  Ereignisse hinweg, solange die Eingabe Zahl für Zahl gleich ist (Kopie als Float64Array), also sicher gegen Änderungen
  an Ort und Stelle. Pfad-Zahlen auf 0,001 mm (nur Anzeige). Schriftname nur bei neuer Optik, Schildbreiten gemerkt
  (erst nach geladener Schrift). Rad-Zoom zeichnet einmal je Bildschirmbild. Entwurfssicherung rechnet nur nach Zeichnen
  oder merk() (Zähler ewZug). Gemessen (Node, reine Rechenzeit, B021 98 Befunde): Neuzeichnen 428 -> 35 ms, Auswählen
  488 -> 49 ms, Zoomen 517 -> 39 ms, Enter 517 -> 49 ms, SVG 5,4 -> 2,2 MB; Jans Chrome live: B021 Bild fertig in 17 ms.
  Geprüft: 129 Fotos alt gegen neu, Gespeichertes und Liste exakt gleich, SVG höchstens 0,0005 mm anders;
  tests/test_labeln_js.py (Node, tests/js/labeln_zwischenspeicher.mjs). Chrome headless läuft auf dem Server nicht
  (Systembibliotheken fehlen), Bedienung (Ziehen, Touch) nicht im Browser geprüft.
- Labeln: Kopieren, Kanten, Ecken (Jan 30.11.2026, live, Dienst neu gestartet; am Mac noch alter Stand).
  Strg+C/Strg+V (Knöpfe: Kopieren neben Löschen, Einfügen in der Werkzeugleiste, nur wenn die Ablage voll ist)
  bringt gewählte Befunde an dieselbe Stelle (Anteile der Bildseiten) eines anderen Fotos, bestätigt; Ablage im
  localStorage `nl-ablage`. Das gewählte Objekt am Körper ziehen verschiebt es ganz (vorher schwenkte das die Ansicht).
  Kanten: Punkte bis 3 px vor dem Bildrand sind Ecken, zwischen zwei Randpunkten gerade, die Kurve bleibt im Bild
  (vorher bis 0,4 mm darüber); Punkte rasten 8 Bildschirmpunkte vor dem Rand ein. Ecken von Hand für Holzkanten im
  Bild: Alt-Klick auf einen Punkt oder Knopf im Abschnitt „Einzelnen Punkt“, gezeichnet als Raute, gespeichert als
  `e` (Indizes in p, kette.objekte_pruefen; fällt weg, wenn ein neuer Zuschnitt den Umriss abschneidet; offene
  Vorlabels mit Ecken werden nicht mehr vereinfacht). Rechtecke haben vier Ecken. Bekannt: Gespeichert wird das
  Polygon der Punkte, gezeigt die Kurve durch sie; bei Vorlabels mit wenigen Punkten weichen gerundete Stellen
  leicht vom Trainingslabel ab (an Ecken stimmen beide jetzt überein). Geprüft mit Playwright an B008-Kopie, axe
  ohne Befund 1440/390.
- Alle 13 Läufe fertig und ausgewertet (29.11.2026 spät, Mac, Ergebnisse unter data/laeufe/kreuz/): Zusammenfassung für
  den Call in docs/ergebnis-training-30-11.md. Riss R 0,2 bis 0,35 (Härtetest), Ast mit Riss 0,5, Äste lebend 0,41
  mit Kodytek-Start gegen 0,22 ohne, halbe Daten schlechter, seltene Klassen 0. Kein Beleg für Machbarkeit, aber
  klarer Datenbedarf. Offen: Risse mit IoU 0,3, KI-Sicht gegen Mensch auf mehr Fotos, B004 bis B008 bestätigen.
- kreuz-alle auf dem Mac fertig (29.11.2026 abends, kreuz.py lief dort fehlerfrei, gleiche Gruppen wie am Server).
  Härtetest B023/B025 (54 Kacheln, ultralytics, Maske, IoU 0,5): Riss R 0,26 P 0,36; Ast lebend R 0,43 P 0,28;
  Ast tot R 0,19; Ast mit Riss R 0,58; Nagelloch, Abplatzung, Harz, Bohrloch, Riss Klebefuge R 0 (keine Funde).
  Nicht direkt mit der KI-Sicht-Messung vergleichbar (dort 3-mm-Abdeckung statt IoU), aber kein besseres
  Vorlabel-Modell: nicht für Vorlabel benutzt. Die übrigen 12 Läufe liefen weiter.
- KI-Sicht gegen Felix gemessen (Jan 29.11.2026 „Messung los“, 1,17 USD): 8 Einzelfotos (B023, B025, B013, B019),
  Treffer = mindestens die Hälfte des Objekts in 3 mm Umkreis eines Objekts derselben Gruppe, Konfidenz 0,25.
  Alter Prompt: Ast R 0,79 P 0,89; Loch R 0,80 P 0,95; Abplatzung R 0,59 P 0,76; Riss R 0,25 P 0,61 (155 Risse
  bei Felix, 23 bei KI-Sicht); Harz 0 von 4. Prompt mit Felix-Stil (Größen, kurze Rissstücke, zwei Beispielfotos):
  Riss R 0,28, Abplatzung R 0,65 aber P 0,49, sonst gleich; nicht übernommen. Engpass bei Rissen sind Claudes
  Kästchen selbst (nur 30 % von Felix' Rissen liegen in einem Kästchen), nicht die opencv-Linie. Skript lag im
  Scratchpad (nicht im Repo). Behoben (Jan 30.11.2026): Einzelaufnahmen ohne px_je_mm bekommen den Maßstab aus
  plan.voll_mm (vorlabel_claude.px_je_mm, aus dem Standard-Bildwinkel geschätzt, B023 etwa 297 x 285 mm); ganz ohne
  Maßstab sagt der Prompt „Maße unbekannt“ (claudelabel.groesse).
- Vorschlag erster Altholz-Test (20.11.2026, nicht entschieden): docs/plan-erster-test-altholz.md (iPhone-Fotos bei
  Felix, selbst labeln, Training auf dem Mac). Für die Gruppe gedacht, Rüdiger liest ihn über docs/.
- Mögliche Umstrukturierung (Jan 22.11.2026, nicht entschieden): Die TU bietet an, wir machen die Software, sie
  stellt Ausrüstung und Material; Fokus wäre der Altholz-Scanner mit Ausblick BSH/KVH. Erst Machbarkeitstest
  (Fotos bei Felix 27.11., labeln, trainieren), dann Zusage an die TU oder weiter wie im Exposé. Vorbereitung für
  Henri und Prof. Böhme (23.11., erstes Gespräch) mit Pitch und Grundlagen: docs/vorbereitung-boehme-23-11.md.
- Plan Werkbank (Jan 23.11.2026): docs/plan-trainingswerkzeug.md. Oberfläche für die Schleife Daten ansehen,
  Fehler finden, labeln, nachtrainieren, gegen Messlatte prüfen; Maskenstil einstellbar und in seinen Folgen
  sichtbar. Reihenfolge von Jan bestätigt. Phase 0 gebaut (23.11.): docs/messprotokoll-27-11.md (Messschieber bei
  Felix, Äste nummerieren, 5 Äste doppelt messen; diese Balken nur Test), docs/labelrichtlinie.md (Entwurf,
  Henri und Felix lesen gegen), auswertung.py. Henri und Felix haben Windows und Mac (X-AnyLabeling passt).
  Phase 1: läuft seit 23.11.2026 auf Jans Mac (Abschnitt Werkbank). Offen: Freigabe X-AnyLabeling (Phase 2);
  Normfrage, was zum Ast zählt (Recherche 01.12.2026 da, Normtext fehlt noch).
- Werkbank als Web-App (Jan 24.11.2026, Entwurf, nicht entschieden): docs/bauplan-werkbank-web.md, klickbarer Entwurf
  unterlagen/werkbank-entwurf/. Jan hat ein KI-Rechenzentrum zugesagt bekommen: HNEE KI-Nachhaltigkeitslabor (KINL/AISL), Böhme-Mail 26.11.2026,
  Ansprechpartner Prof. Jens Müller (Onboarding, Zugang, Schulung „wie Aufträge einsteuern“; Henri wollte sich
  melden, Stand unbekannt). Laut Onboarding-PDF V3 (18.11.2026): carrot = DGX H100 (8x H100, 640 GB), olive = 2x RTX
  A6000, potato = Speicher; Zugang nur über HNEE-VPN (WireGuard) plus SSH-Schlüssel (öffentlichen Schlüssel an Müller),
  dann von zuhause möglich; venv/uv, Conda, Docker, JupyterLab; geteilter Rechner ohne genannte Warteschlange, kein
  Backup, Prozesse können beendet werden; Pflicht-Danksagung an das KINL in Veröffentlichungen. Offen: /usage_notes.md
  auf dem Server (Regeln, ob Scheduler), Kontingent, Datenregeln. Plan, Einrichtung, erste Läufe (L0 bis L3), Fragen
  und Mail-Entwurf an Müller: docs/plan-rechenzentrum.md (03.12.2026, nicht entschieden, nichts gesendet).
  Stand 04.12.2026: Onboarding V4 erhalten (olive 2 GPUs, carrot 8, potato 355 TB frei, kein Job-System vor 2027).
  Jans Nautos-VPN erreicht olive (Port 22 ok), Schlüssel ~/.ssh/kinl am Mac erzeugt, Mail an Müller mit .pub als
  Entwurf bei Jan (Konto noch nicht bestätigt). Anleitung für Felix und Henri (Rüdiger liest sie): docs/kinl-zugang.md.
  Sechs Looks auf der neuen Bedienung mit Bedienfeld: unterlagen/werkbank-looks/ (befund.md). Seit 25.11.2026 gegen UI/UX-Regeln überarbeitet.
  Jan hat Nachtschicht mit Figtree gewählt (24.11.2026, „passt erstmal“), weiter am 25.11.
  Test 25.11.2026: unterlagen/werkbank-skill-pur/ zeigt, was UI/UX Pro Max ohne Jans Einstellungen baut (befund.md, vergleich.jpg).
  Jan 25.11.: in vielem besser. Weiter in unterlagen/werkbank-regler/ (Bedienfeld, weniger Knöpfe), Jans Werte sind Startfassung, Umrisse dünner.
- Fotobox-Aufnahme (Jan 25.11.2026, gebaut, am iPhone noch nicht erprobt): aufnahme/ (Abschnitt Fotobox-Aufnahme).
- Ansatz „besser als Dataspree“ (Vorschlag, nicht entschieden): Masken statt Boxen fürs Messen (Kodytek hat
  Masken), Gesamtkarte über die ganze Länge (Kodytek-Gruppen schließen vermutlich lückenlos an), DIN 4074 als
  getestete Python-Regeln getrennt vom Modell (Sortierklasse, alle vier Seiten, Normtext vorher prüfen),
  Kennzahlen je Klasse und Messunsicherheit statt nur Konfidenz, Unsicheres an einen Menschen, Höhe messen statt
  eingeben. Gemeinsamer Kern (Erkennen, Messen, Karte), Klassen und Regelwerk je Einsatz austauschbar.
- Altholz: Kodytek deckt typische Merkmale nicht ab (Nägel, Schrauben, Farbe, Fäulnis, Insektenfraß, alte
  Verbindungen), eigene Bilder nötig; verdecktes Metall braucht vermutlich einen Metalldetektor. BSH: übersehene
  Fehler wiegen schwerer als Fehlalarme, Tempo und alle vier Seiten zählen.

## Ideen, Ausblick (Jan 12.11.2026, nicht entschieden)
- Recherche 12.11.2026: docs/recherche-zwilling-flicken.md. Befunde: (1) Äste aus Oberfläche ist etabliert
  (TU Wien: 3D-Äste aus Faserwinkeln per Laser, nicht aus Farbbild; Rundholz mit Deep Learning, Engpass
  CT-Paare, daher künstliche Daten). (2) Zwilling aus Lamellenscans gibt es als Forschungsaufbau (TU Wien 2018,
  50 BSH-Träger), nicht als Industrielösung. (3) Flickautomaten (Wintersteiger TRC Woodpatch) nur für dünne
  Decklagen 10-20 mm. Studie Poznań 2022: ausgefräste Randäste in 40-mm-Kiefernlamellen, BSH-Träger über
  40 N/mm² im Mittel, nicht zugelassen. Schiffchen in Sichtqualität laut Verband zulässig, ein Hersteller
  widerspricht. EN 14080 selbst nicht eingesehen.
- Tracheideneffekt (Jan 12.11.2026, Abschnitt 4 der Recherche): Laserpunkt wird auf Holz zur Ellipse in
  Faserrichtung, auf Ästen rund. Liefert Faserwinkel, die Grundlage für 3D-Äste (TU Wien). Für Fichte reicht
  roter Laser um 650 nm und CMOS-Kamera (Rotkanal); Laubholz braucht Nahinfrarot. Idee erster Versuch:
  Punktraster-Modul, Kamera, gehobeltes Fichtenbrett, Ellipsen mit numpy/OpenCV. Laserschutz, Kosten und
  Leistung vorher klären; Pakete (OpenCV) nur nach Jans Okay.
- Inneres aus der Oberfläche: Modell, trainiert mit Paaren aus Oberflächenscan und CT, schätzt die 3D-Lage von
  Fehlstellen. Tragfähig nur für Merkmale mit Spur an der Oberfläche, vor allem Äste (Kegel vom Mark nach außen,
  auf mehreren Seiten sichtbar). Fäulnis, Hohlräume, innere Risse, Metall nicht ableitbar (Modell würde raten);
  für Altholz daher kein Ersatz für CT, Ultraschall oder Metalldetektor. Ausgabe mit Unsicherheit. Einstieg ohne
  CT: Äste auf allen vier Seiten erkennen, einander zuordnen, Kegel anpassen (Geometrie, testbar).
- Digitaler Zwilling BSH: aus den Vierseiten-Scans jeder Lamelle vor dem Verkleben zusammensetzen. Lamellen sind
  dünn (etwa 40 mm), Äste meist auf beiden Breitseiten sichtbar, Schätzung des Inneren daher leichter als beim
  ganzen Träger. Nutzen: Lage jeder Fehlstelle im Träger bekannt, je Fehlstelle entscheiden (dulden, flicken,
  kappen) nach Beanspruchung an der Stelle, Lamellen gezielt anordnen, Festigkeit rechnen.
- Ausfräsen und Schiffchen statt Kappen: spart Länge und Keilzinkung. Fehlerfreie Festigkeit wird nicht
  erreicht (Kerbwirkung, Faserlage), BSH mit geflickten inneren Lamellen war in einer Studie aber tragfähig
  (siehe Recherche). Tragend nur mit Prüfungen und Zulassung. Offen: Normtext EN 14080, Frage an die zwei Werke.

## Stand (15.11.2026)
- Gerüst steht und ist committet: agent.py schließt jeden Auftrag mit dem Hinweis „noch nicht gebaut“ ab.
- datensatz.py gebaut und getestet (tests/test_datensatz.py), Aufteilung eingefroren in
  konfig/kodytek_aufteilung.json. Auf dem Server geprüft mit allen Box-Dateien und den 11 Probebildern
  (data/datensaetze/kodytek-probe/). Voller Lauf auf dem Mac 12.11.2026 fertig und geprüft (Befunde unten):
  Mac ~/fehlstellenscan/datensaetze/kodytek-1/ fertig; erstes Training kodytek1-n1280 fertig 15.11.2026 (offener Punkt 3). Ergebnisse in data/laeufe/
  (bericht.json, ueberlappung.txt, pruefung_ultralytics.txt, results.csv und args.yaml des Tests probe20).
- auswertung.py gebaut (23.11.2026, tests/test_auswertung.py), siehe Abschnitt Auswertung.
- Test tests/test_geruest.py: Name, Hinweis bei Aufträgen, kein Import von torch, torchvision oder ultralytics.
- .venv mit numpy 2.5.4 und Pillow 13.0.0 (Jan 11.11.2026) und agentkit per .pth; tests/test_umgebung.py
  prüft sie (auch BMP). Kein Dienst, kein Timer, keine Daten geladen.

## Gruppen-Bot Rüdiger (Jan 19.11.2026)
- Telegram-Bot @nichtsotiefruedigerbot („Rüdiger“, eigener Token, Privacy mode an) für die Gruppe des
  Forschungsprojekts. Jan, Henri und Felix fragen mit /frage <Text> oder per Antwort auf Rüdiger. Code: gruppe.py
  (Telegram per urllib, Long-Polling, kein neues Paket), gruppe_logik.py (rein, tests/test_gruppe_logik.py).
- Lesezugriff auf uni/ (Jan 01.12.2026, Datenschutz kein Thema): Normen liegen in uni/data/normen/ (DIN 4074-1 bis -5,
  EN 14080/14081 mit Textfassung). Nur NIE_LESEN-Rest (finance, lia, ...) bleibt gesperrt; .env immer gesperrt.
- Vorbereitete Mail-Entwürfe (Jan 03.12.2026 „schick mir den Entwurf“ soll reichen): Ein Chat legt den Wortlaut als
  data/gruppe/mailvorlagen/<name>.txt ab (Kopf An:/Kopie:/Betreff:, Leerzeile, Text; Name nur A-Z a-z 0-9 - _).
  Rüdiger kennt die offenen Vorlagen aus dem Prompt, meldet {"mail_vorlage": name}, Python legt den Wortlaut ohne
  Claude in die Freigabe und zeigt ihn mit Knöpfen; nach erfolgreichem Senden nach mailvorlagen/gesendet/.
  Antworten darauf ändern wie sonst (dann formuliert Claude). Tests in test_gruppe_logik.py.
  Der Müller-Entwurf (docs/plan-rechenzentrum.md) wurde am 03.12. einmalig per Skript gezeigt (Freigabe
  20261203-110320-fehlstellenscan-56f5e2), nicht als Vorlage.
- Nachsuche bei Änderungen (03.12.2026, Fall „in den cc noch prof böhme“: Rüdiger fand keine Adresse, weil
  Änderungen nur den Kontext des ersten Entwurfs kannten, beim per Skript gezeigten Müller-Entwurf leer):
  gruppe.nachsuchen sucht vor jeder Änderung neu im Postfach, was der Wunsch nennt (ein Claude-Lauf mehr), und
  hängt bis zu 10 Mails an (gl.kontext_ergaenzen, alte Schlüssel bleiben). Echt geprobt: findet Thomas.Boehme@hnee.de.
- Rückfrage bei Änderung (03.12.2026, „Über den Entwurf ist schon entschieden“): Der alte Entwurf ist dann schon
  „aendern“, es gab keinen offenen mehr. Jetzt legt gruppe.wiedervorlegen ihn unverändert neu vor, die Rückfrage
  kommt darüber. Müller-Entwurf mit Böhme in Kopie neu gezeigt: 20261203-124745-fehlstellenscan-58a84f.
- Dienst fehlstellenscan-gruppe.service (Vorlage systemd/, dauerhaft, MemoryMax 1G, OnFailure=ausfall@).
- Zugang (.env): GRUPPE_BOT_TOKEN, GRUPPE_CHAT_ID (-1004382420400, „Forschungsprojekt: Lamellen-Scan“),
  GRUPPE_NUTZER_IDS (Jan 486792619). Henri und Felix: Spricht jemand Rüdiger in dieser Gruppe an, der nicht
  eingetragen ist, bekommt Jan eine Meldung mit „Freischalten“ / „Nicht freischalten“ (einmal je Person), die Gruppe
  „Jan schaltet dich frei“. Der Klick kommt als Auftrag (Feld meldung) zurück, gruppe.py trägt die Person in
  data/gruppe/stand.json (freigeschaltet) ein. Andere Chats: nur Log und data/gruppe/unbekannt.jsonl.
- Stil (Jan 19.11.2026): wie die Gruppe, Du, locker, kurz, ohne Floskeln, fachlich genau. Stilproben sind die
  letzten eigenen Nachrichten der Gruppe aus dem Verlauf (nicht Rüdigers Antworten).
- Fragen: claude_lauf mit lese_ordner, suchen=True, ohne_projekt=True (läuft in ~/.cache/agentkit/nur_lesen/,
  keine CLAUDE.md), Modell anspruchsvoll, Werkzeuge Read/Glob/Grep/WebSearch/WebFetch ([werkzeuge] fehlstellenscan,
  WebFetch ohne Domainliste, Jan „full power“). Lesen darf Rüdiger (gruppe_logik.lese_ordner_karte): Spiegel
  data/gruppe/spiegel/ (STATUS.md und Code, vor jedem Lauf frisch kopiert), unterlagen/ (Kodytek-Paper PDF und
  Text), docs/, konfig/, data/{laeufe,annotationen,rohbilder,pruefung,datensaetze,modelle,gruppe/dateien},
  holzbalkenscan/. Nie: andere Agenten, .env, data/gruppe/mails/ (Postfach-Kontext). Henri und Felix dürfen alles
  zum Projekt sehen, auch Wettbewerb und Markt (Jan 19.11.2026). Echter Lauf 19.11.: keine CLAUDE.md im Kontext,
  uni/STATUS.md abgelehnt, Paper richtig gelesen.
- Gespräch: Antwort auf eine Rüdiger-Nachricht setzt dessen Sitzung fort; sonst stehen die letzten 12 Wechsel
  (data/gruppe/verlauf.jsonl) im Prompt. Fotos und Dateien (auch zitierte) landen in data/gruppe/dateien/<id>/.
  Höchstens 40 Anfragen je Person und Tag. Antworten als Telegram-HTML (gruppe_logik.als_html, Jan 01.12.2026): Claude schreibt
  sparsames Markdown (**fett**, ## Zwischenüberschrift, - Aufzählung, `Code`), lange Antworten gegliedert; lehnt
  Telegram das HTML ab, geht Klartext raus. Geteilt ab 3500 Zeichen Klartext.
- Geprüft 19.11.2026 (offline simuliert): Freischalt-Klick trägt die Person ein; Henris Klick auf Freigeben wird
  abgewiesen, seine Antwort auf den Entwurf ergibt einen neuen, Jans Klick gibt frei, Mail geht genau einmal raus,
  Ergebnis einmal in die Gruppe. Echt: Henri am 19.11. per Knopf freigeschaltet. Offen: Felix (ID 2036658844)
  hat Rüdiger noch nicht angesprochen (Rüdiger ist kein Admin, Datenschutzmodus an: Telegram
  stellt nur /frage und Antworten auf ihn zu, @-Erwähnungen nicht; Jan 19.11.). Echter Mail-Test mit dem neuen Ablauf steht aus; Jans Testmail an Henri (20261119-140812-...-d37e77)
  entstand noch mit der alten Fassung und liegt nur in der Zentrale.
- Mails: Claude antwortet {"mail_auftrag": ...}; dann agentkit.mailauftrag mit Jans HNEE-Postfach (Login aus
  uni/.env kopiert, Jan 19.11.2026), Läufe ohne Netz. Entwurf in die Freigabe (typ mail) und in die Gruppe,
  genau wie in der Zentrale (telegram.logik.entwurf_als_text, Jan 19.11.2026), mit Knöpfen Freigeben/Ablehnen.
  Die Knöpfe wirken nur für Jan (GRUPPE_JAN_ID in .env, Telegram-ID im Klick), Freigabe mit dem Fingerabdruck des
  in der Gruppe gezeigten Entwurfs. Entwürfe tragen anzeige=gruppe und erscheinen nicht in der Zentrale (Jan
  19.11.: „der entwurf soll in der gruppe landen“). Antwortet jemand aus der Gruppe auf den Entwurf, ist
  das ein Änderungswunsch: alter Entwurf wird „aendern“, neuer Entwurf (überarbeitet) kommt in Gruppe und Freigabe.
  Zuordnung Nachricht -> Entwurf in stand.json (entwuerfe).
  Nach Freigabe sendet gruppe.py genau einmal (SMTP HNEE, Kopie in
  „Gesendete Elemente“) und meldet der Gruppe das Ergebnis, ebenso Ablehnen, Ablauf, Ändern. „Ändern“ kommt als
  Auftrag quelle telegram-aendern; agent.py lässt diese liegen, gruppe.py überarbeitet sie.
- Konstruktion ändern (Jan 01.12.2026, „Ja, so umbauen“, committet 8ad878e): Bittet jemand
  Freigeschaltetes um eine Änderung an der Konstruktion, antwortet Claude {"konstruktion_auftrag": ...}. Ein
  zweiter Lauf (ohne Werkzeuge, gl.prompt_konstruktion mit ae.werte_tabelle) gibt nur JSON: {"werte", "begruendung"},
  {"wunsch", ...}, {"rueckfrage"} oder {"senden": true} (auch leere werte; 01.12. nach Jans „hau die neue Version
  raus“: aktueller Satz ohne Neubau in die Gruppe, PDF, Kosten, beim Code-Stand auch README aus docs/konstruktion). Python prüft Schlüssel, Art und Grenzen (konstruktion/aenderungen.py,
  SCHLUESSEL: Kameraabstände, z0_welt, joch_x, Balkenbereich mit laenge_min/laenge_max/masse_max,
  bahn.segment/rollen/stuetzen/fuss), Bedingungen (auslegung.bahn_probleme: Rollenlücke <= laenge_min/2, Rolle
  hinter dem Schwerpunkt in der Startlage, Böcke im Segment und neben den Rollen, Kippsicherheit) und
  auslegung.sichtpruefung. Code-Stand ist Index B (aenderungen.CODE_INDEX), neue Versionen ab C. Dann eigener Faden bau_arbeiter:
  konstruktion/hintergrund.py (einziger Prozessaufruf, fester Befehl systemd-run --scope MemoryMax=2500M
  `-m konstruktion.bauen --pruefen --ohne-step --werte --aus`), der prüft Kollisionen (konstruktion/pruefung.py:
  Bounding-Box-Paare, Schnittvolumen > 1 mm³, ohne Laser/Halter und Messrad/Arm/Geber; Station einmal, Ein-/Auslauf
  gegen sich und die Station) und den Durchlauf des Balkens b_max x h_max, Rückgabe 3 = durchgefallen
  (pruefung.json). Erst bei Erfolg wird die Version in data/konstruktion/aenderungen.json eingetragen (nur
  Abweichungen vom Code, Index B = Code, dann C, D …, Basis je Version) und Text (Werte alt -> neu, Kosten je
  Variante mit Differenz) plus PDF und uebersicht.md gehen in die Gruppe. Satz je Version in
  data/konstruktion/versionen/<Index>/. Bauform-Wünsche (z. B. Holz-Untergestell) nach data/konstruktion/wuensche.jsonl,
  die setzt ein Konstruktions-Chat um. /zurueck nur Jan (GRUPPE_JAN_ID): zurück auf die Basis der aktuellen
  Version, Satz aus versionen/ (fehlt er, neu gebaut), Verlauf bleibt. bauen.py ohne --werte nimmt die aktuelle
  Version aus aenderungen.json (Index im Schriftfeld). Tests: tests/test_konstruktion_aenderungen.py,
  TestKonstruktion in test_gruppe_logik.py. Rüdiger liest data/konstruktion/ mit.

## Mac (Training, von Hand)
- Ordner ~/fehlstellenscan mit .venv aus Python 3.14.5 von python.org
  (/Library/Frameworks/Python.framework/Versions/3.14/bin/python3), nicht aus Anaconda.
- Versionen (11.11.2026): torch 2.15.0, torchvision 0.29.2, ultralytics 8.4.210, numpy 2.5.4, Pillow 13.0.0,
  opencv-python 5.0.0.93, pip 26.3. macOS 26.6.2, M4 Pro, 14 Kerne, 24 GB RAM.
- ultralytics-Einstellungen in ~/Library/Application Support/Ultralytics/settings.json: sync=False (keine
  Statistik an ultralytics), datasets_dir ~/datasets (nur für Beispieldaten wie coco8), Läufe landen in
  ~/fehlstellenscan/runs/detect/<name>/ (results.csv, args.yaml, weights/best.pt).
- Probelauf 11.11.2026: coco8, yolo11n.pt, 1 Epoche, device=mps lief auf der GPU (GPU_mem 1,14 GB, mAP50 0,944).
  `yolo checks` zeigt „CPU“ und „GPU None“, das betrifft nur CUDA; mps nutzt das Training mit device=mps.
- Harmlose Meldungen: „fc-list: major issue … MiKTeX“ (Schriftsuche von MiKTeX), UserWarning „does not have a
  deterministic implementation“ (mps), „Cache entry deserialization failed“ (pip).
- Neues Terminal-Fenster, dann (Anaconda aus, Umgebung an):

      conda deactivate
      cd ~/fehlstellenscan && source .venv/bin/activate
      yolo detect train data=<data.yaml> model=yolo11n.pt epochs=<n> imgsz=640 device=mps

- Neu aufsetzen: .venv löschen, mit dem python.org-Python neu bauen, dann
  `python -m pip install --upgrade pip`, `python -m pip install torch torchvision ultralytics`,
  `yolo settings sync=False`.

## Datensatz bauen (datensatz.py)
- Befehle: `statistik`, `aufteilung`, `bauen`, `ueberlappung` (je `--help`). Nur Bordmittel und Pillow,
  numpy nur für `ueberlappung`, kein agentkit: läuft so auch in der Mac-.venv.
- Klassen fest 0-9 in der Reihenfolge der Specification: live_knot, dead_knot, knot_missing, knot_with_crack,
  crack, quartzity, resin, marrow, blue_stain, overgrown. Namen der Box-Dateien ohne Groß-/Kleinschreibung,
  unbekannter Name bricht ab.
- Boxen unter 2 px in einer Richtung (echte Bildbreite) werden aussortiert und in bericht.json einzeln gelistet.
  Bilder, die dadurch alle Boxen verlieren, fallen ganz weg (nicht „ohne Fehler“). Dezimalkomma wird zu Punkt.
  Bilder ohne Fehlstelle bleiben mit leerer .txt.
- Aufteilung 80/10/10 nach Gruppen (Bildnummer ohne die letzten 5 Ziffern, 407 Gruppen mit 1-74 Bildern,
  vermutlich je ein Brett), seltene Klassen zuerst verteilt, Seed 20261112. Eingefroren (Stand min_px 2):
  train 16.074 / val 2.026 / test 2.176 Bilder; blue_stain 75/12/9; overgrown 5/0/0. Ein Test prüft, dass die
  Datei zu den Box-Dateien passt. Test-Teil nicht mehr ändern, sonst sind Läufe nicht vergleichbar.
- Ausgabe <ziel>/: images/{train,val,test}/ (Hardlinks auf die BMPs, `--kopieren` für Kopien),
  labels/{train,val,test}/, data.yaml, bericht.json (Zählungen je Teil und Klasse, aussortierte Boxen),
  manifest.json (md5 je Bild, Git-Stand, Aufteilung), DATENKARTE.md. Ein vorhandenes Ziel wird nie überschrieben.
- `--probe N`: Überanpassungstest mit N Bildern mit Boxen, train = val.
- Befunde 12.11.2026:
  - Box-Größen (kürzere Seite, nach Aussortieren): Median live_knot 72 px, dead_knot 65, crack 66,
    resin 72, marrow 122, quartzity 145, blue_stain 181. Bei imgsz 640 (Faktor 0,23) liegen rund die Hälfte der
    Äste, Risse und Harzgallen unter 16 px, bei imgsz 1280 nur 2-6 %. Unter 8 px (kleinste YOLO-Stufe) bei 640:
    2-7 %, bei 1280: unter 2 % (außer quartzity und knot_with_crack 4-7 %, auch bei voller Auflösung).
    Vorschlag: imgsz=1280 statt 640; Kacheln bringen laut Statistik kaum mehr. Klären vor dem ersten Training.
  - overgrown: nach Aussortieren 5 Boxen, Median 5 px, alle in train. Praktisch nicht lernbar, in der Auswertung
    weglassen.
  - Überlappung: Nachbarbilder 100000005/06, 00/02, 61/62 nach Herausrechnen der Maserung ohne gemeinsame Zeilen
    (beste Korrelation 0,2-0,43, fremdes Paar 0,26-0,29, echte Überlappung wäre nahe 1). Das spricht gegen
    überlappende Aufnahmen; die Gruppen-Aufteilung bleibt trotzdem (gleiches Brett, gleiche Äste über die Naht).
- Befunde voller Lauf Mac 12.11.2026 (Dateien in data/laeufe/):
  - kodytek-1: train 16.073 / val 2.026 / test 2.176 Bilder (davon ohne Fehler 1.578 / 175 / 239). Boxen je Teil
    und Klasse stimmen genau mit konfig/kodytek_aufteilung.json überein. 434 Boxen aussortiert, 1 Bild weggelassen
    (150400014, train), fehlend 0, Dezimalkomma 132. Die früher genannten 524 Boxen unter 2 px waren ohne die
    Rundung in filtern() gezählt; 90 Boxen mit genau 2 px bleiben (gewollt). Kein Fehler in der Umwandlung.
  - ultralytics 8.4.210 liest alle drei Teile (check_det_dataset und YOLODataset je Teil): gleiche Bildzahlen,
    0 corrupt, keine Warnungen.
  - Überlappung (30 Gruppen): beste Korrelation Nachbarn im Mittel 0,40 (0,23-0,77), fremdes Bild 0,29
    (0,20-0,46), also deutlich unter 1: keine überlappenden Aufnahmen. In 6 Paaren passt das Bildende am besten
    auf Zeile 0 des nächsten Bilds (höchster Wert 0,77): Bilder schließen vermutlich lückenlos an. Gruppen-Aufteilung bleibt richtig.
  - Überanpassungstest probe20 (20 Bilder aus Gruppe 1000, 54 Boxen, 5 Klassen, yolo11n, imgsz 1280, 150 Epochen,
    6,5 min, GPU 5,3 GB): mAP50 0,971 (bester 0,972), P 0,94, R 0,93, mAP50-95 0,68-0,71. Bestanden; der Rest bis 1
    kommt von Augmentierung und kleinem Modell, falsche Boxen ergäben Werte nahe 0. Sichtprüfung
    train_batch0.jpg 12.11.2026: Jan hat Ausschnitte gezeigt (100000000, 03, 12, 19), Boxen sitzen auf den
    Fehlstellen (live_knot auf kleinen Ästen, dead_knot auf dunklem Ast, quartzity auf dunklen Streifen).
  - Literatur (Suche 12.11.2026): keine offizielle Aufteilung. CFIS-YOLO (arXiv 2504.11305) nutzt einen Teil
    (3.465 Bilder, 3 seltene Klassen weggelassen) mit eigener 8:1:1-Aufteilung, also nicht vergleichbar.

## Mac: Datensatz bauen und prüfen (von Hand)
Alles im Mac-Terminal (Anaconda aus, Umgebung an wie im Abschnitt Mac). Hardlinks gehen nur auf demselben
Laufwerk, ~/fehlstellenscan/daten und ~/fehlstellenscan/datensaetze liegen beide im Benutzerordner.

1. Skript und Aufteilung vom Server holen:

       mkdir -p ~/fehlstellenscan/konfig
       scp agents-user:agenten/fehlstellenscan/datensatz.py ~/fehlstellenscan/
       scp agents-user:agenten/fehlstellenscan/konfig/kodytek_aufteilung.json ~/fehlstellenscan/konfig/

2. Überlappungs-Stichprobe (30 Gruppen, je ein Nachbarpaar und ein fremdes Bild, einige Minuten):

       python datensatz.py ueberlappung --bilder daten/kodytek/bilder --anzahl 30 | tee ueberlappung.txt

   Werte „Nachbarn“ nahe 1 hießen echte Überlappung; erwartet sind ähnliche Werte wie beim fremden Bild.
3. Überanpassungstest (20 Bilder, train = val; mAP50 muss gegen 1 gehen, sonst stimmt die Umwandlung nicht):

       python datensatz.py bauen --boxen daten/kodytek/boxen --bilder daten/kodytek/bilder --ziel datensaetze/kodytek-probe20 --aufteilung konfig/kodytek_aufteilung.json --probe 20 --ohne-md5
       yolo detect train data=datensaetze/kodytek-probe20/data.yaml model=yolo11n.pt epochs=150 imgsz=1280 batch=4 mosaic=0 device=mps name=probe20

   Danach ansehen: runs/detect/probe20/labels.jpg (Boxen an plausibler Stelle und Größe) und train_batch0.jpg
   (Boxen auf den Fehlstellen), mAP50 in der letzten Zeile von results.csv.
4. Vollen Datensatz bauen (md5 über rund 174 GB dauert eine Weile, braucht keinen zusätzlichen Platz):

       python datensatz.py bauen --boxen daten/kodytek/boxen --bilder daten/kodytek/bilder --ziel datensaetze/kodytek-1 --aufteilung konfig/kodytek_aufteilung.json

   Erwartet (Lauf 12.11.2026): train 16.073 / val 2.026 / test 2.176 Bilder, 434 aussortierte Boxen,
   1 weggelassenes Bild, Dezimalkomma 132 Dateien, fehlend 0.
5. ultralytics liest den Datensatz (fremde Gegenprobe, Warnungen zu Labels notieren):

       python -c "from ultralytics.data.utils import check_det_dataset; print(check_det_dataset('datensaetze/kodytek-1/data.yaml'))"

6. Ergebnisse zum Server (Ordner data/laeufe/ gibt es dort):

       scp ueberlappung.txt datensaetze/kodytek-1/bericht.json runs/detect/probe20/results.csv agents-user:agenten/fehlstellenscan/data/laeufe/

- Hinweis Hardlinks: Die Bilder belegen den Platz nur einmal. Platz wird erst frei, wenn Original und
  datensaetze/ gelöscht sind. Die ZIPs sind davon unabhängig.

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

## Fotobox-Aufnahme (Mac, ab 25.11.2026)
- Box 60 x 60 x 60 cm, Handy mittig an der Klappe oben, schwarz, zwei Wände offen, vier Rollenböcke (Jan). Ersetzt den
  Reiter-Entwurf der 40er Box.
- aufnahme/logik.py (Rechnung), server.py (nur Bordmittel), seite/ (Oberfläche, Optik „Jans Wahl 25.11.“),
  tests/test_aufnahme.py. Läuft von Hand auf dem Mac, Fotos in ~/fehlstellenscan/aufnahmen/<Balken-ID>/ (balken.json).
- Start (Mac-Terminal): `scp -r agents-user:agenten/fehlstellenscan/aufnahme ~/fehlstellenscan/`, dann
  `python3 ~/fehlstellenscan/aufnahme/server.py`, Seite http://localhost:8765. Die Oberfläche antwortet nur dem Mac
  selbst, das iPhone nur unter /h/<code>/ (Code in einstellungen.json). Port 8765 ist im WLAN unverschlüsselt offen.
- Kurzbefehl: Wiederholen { GET warten; Foto aufnehmen; POST foto }, Schritte und Adressen unter ···. „warten“ endet
  erst beim Auslösen.
- Abstand = Linse bis Rolle (Start 60 cm, ungemessen) minus Balkenhöhe in dieser Lage. Seiten 1/3 breit, 2/4 schmal.
  Bildwinkel Start 24 mm, „Messen“ (Als Maßstab) setzt ihn neu und rechnet die schon gemachten Fotos dieses
  Balkens mit um (Lage der Abschnitte bleibt, nur mm ändern sich; andere Balken nicht). Vorschub automatisch (25 % Überlappung, höchstens 50 cm).
  Mit dem ersten Foto einer Seite ist deren Plan eingefroren, neue Messwerte gelten nur für Seiten ohne Fotos.
- Richtung (Jan 27.11.2026 „selber einstellen“): Einrichtung (···) Balken waagerecht (Vorgabe) oder senkrecht im Bild,
  gilt für Seiten ohne Fotos. Plan: laengs_mm/quer_mm bleiben lange/kurze Bildseite, feld_mm ist das Bildfeld in
  Schieberichtung (Vorschub, Abschnitte, Lücke). Offen: Körper und Streifenbild nehmen weiter die lange Seite als
  Längsrichtung an, für senkrecht noch nicht angepasst. px/mm stehen je Foto nur auf dem Mac (sips).
- In der Halle 27.11.2026 (Jan, nur auf dem Server im Browser geprüft, am Mac nicht): Zuschnitt von Hand (Rahmen bleibt
  beim Öffnen, Kanten/Ecken ziehen, innen verschieben, Maß in cm), Bildfeld anklickbar wie L × B × H (Seiten ohne
  Fotos, Mitte bleibt). Zollstock rastet bis 6 Grad ein (Alt frei), feiner, neu setzbar, echtes Maß auch im Livebild
  (Server nimmt den Maßstab jetzt auch ohne Foto; Annahme: Livebild zeigt denselben Ausschnitt wie das Foto).
  Vorschub (V): zwei Linien quer zur Schieberichtung im Abstand des Vorschubs zum gemeinten Abschnitt.
  Offen: Maßstab rückgängig gibt es nicht (Jan fragte nach „zurücksetzbar“, gebaut ist Zollstock neu setzen).
- Geprüft auf dem Server mit simuliertem iPhone im Browser. Offen, nur am Gerät klärbar: Kurzbefehl, Auflösung und
  Linse von „Foto aufnehmen“ (Makro?), Schärfe, sips mit HEIC, Dauer bis zum Bild. Keine feste Belichtung, kein
  Live-Bild. Rückfall: Foto per AirDrop, dann ··· „Foto vom Mac“.
- Erster Test am iPhone (Jan 25.11.2026): Auslösen und Übertragen per Kurzbefehl klappt, Foto stark überbelichtet
  (Automatik, schwarzer Grund). Darum iPhone-App (Jan 25.11. „Ja, App bauen“): aufnahme/app/ (Swift, Xcode-Projekt,
  iOS 17+), auf dem Server nicht übersetzbar, 25.11. auf Jans Mac in Xcode fehlerfrei gebaut (Simulator), am iPhone noch nie, noch nicht im Repo (Muster für *.swift, *.plist, *.pbxproj, Assets.xcassets fehlt in claude_lauf.GESCHUETZT,
  Bedarf steht in der STATUS.md des Hauptordners). Belichtung und Weißabgleich gesperrt, Fokus je Seite,
  Live-Bild, Bedienung am Mac (dunkler, heller, einmessen, 12/48). Laut Apple-Forum hält iOS feste Werte nur bei
  12 MP ein, bei 48 MP weichen sie ab: je Foto stehen ISO und Zeit in balken.json (kamera), Wahl nach Jans Test.
- Test am iPhone 16 (25.11.2026, je zwei Fotos, gleiche Stelle, eingestellt 1/41 s ISO 33): 12 MP zweimal 1/41 s ISO 32;
  48 MP (8064 x 6048, um 8,5 MB) 1/73 und 1/65 s bei ISO 50, schwankt also um etwa 12 %. Belichtung nach dem Einmessen
  gut. Die Fassung mit selbst nachregelndem Einmessen ist noch nicht auf dem iPhone. px_je_mm noch falsch: Bildwinkel
  ungemessen, Balkenlage im Test vermutlich nicht die gewählte Seite, Balken lag quer zur langen Bildseite.
- Zuschnitt: Rahmen am Bild, Anteile in den Einstellungen, eingefroren im Plan der Seite (zuschnitt). Originale
  bleiben ganz, bilder.py wendet plan.zuschnitt an. mitte_mm ist
  die Mitte des Zuschnitts, px_je_mm gilt fürs ganze Bild. Neben jedem Zuschnitt-JPG liegt <Foto>.zuschnitt (mit
  welchem Zuschnitt es entstand); weicht der Plan ab, entsteht es neu (nur wenn das Original da ist).
- Rand gegen die Alustangen der Fotobox (Jan 27.11.2026, Fotos von B004-B007 oben und unten zu wenig beschnitten):
  POST /api/rand {"oben": 0.03, "unten": 0.07} (Anteile des ganzen Bildes, gemessen: Stange oben bis 1 %, unten bis
  5,5 %) klemmt die Zuschnitte aller Seiten, Einzelfotos und der Einstellungen (logik.rand_klemmen/plan_rand,
  zweimal = einmal), rechnet Labels um (kette.label_umrechnen, Objekte am Rand abgeschnitten, ganz draußen weg).
  kette.label rechnet jedes Label mit anderem Zuschnitt beim Lesen um (auch vom Server geholte). quer_mm und
  feld_mm werden 10 % kleiner: B004 S1 hat jetzt eine Lücke zwischen den Fotos (Vorschub 300 mm, Feld 283 mm).
  Geprüft: Tests, Kopie der echten Balken (16 Seiten, 282 Fotos, ohne Originale). Offen bei Jan (Mac, lokal):
  neurolign_einrichten.sh, dann /api/rand per curl, dann neurolign_abgleich.sh hoch.
- Kette Aufnahme > Labeln > Training in einer Anwendung (Jan 25.11.2026 „alles nur in eine anwdnung“), Navigation oben:
  aufnahme/kette.py (Ablage, Aufteilung, Lauf; Bordmittel), bilder.py (Zuschnitt, Kacheln 1280 px; läuft in der
  Trainings-.venv), seite/labeln.* (Werkbank nach unterlagen/werkbank-regler, Jans Wahl, 18 Klassen der
  Labelrichtlinie), seite/training.*, tests/test_kette.py. Keine neuen Pakete.
  Zuschnitt: aufnahmen/<ID>/zuschnitt/, Original bleibt ganz. Labels: aufnahmen/<ID>/labels/<Foto>.json in Anteilen des
  Zuschnitts; ein gespeichertes Foto ohne Objekte zählt als fehlerfrei. Gekachelt wird erst beim Bau nach
  datensaetze/altholz-N; Lauf in runs/segment/altholz-N, Log aufnahmen/altholz-N.log, 60 Epochen, imgsz 1280, batch 2,
  Start vom Kodytek-Modell, wenn vorhanden. mm im Labeln nur bei gemessenem Bildwinkel, sonst Pixel.
  Aufteilung nach Balken (aufnahmen/teile.json), Vorschlag jeder fünfte Prüfung, änderbar bis zum ersten echten Training;
  Messbalken vom 27.11. vorher auf „Nur Test“ stellen. Geprüft wird nie auf Trainingsbildern (Jan 26.11.2026,
  kette.pruefung): mit Trainings- und Prüfbalken nach Balken (nur dann wird die Aufteilung fest); sonst wird eine
  ganze Seite zurückgehalten (mit Objekten, Training behält Objekte, Fotozahl nahe einem Fünftel); bei nur einer
  Seite die letzten Fotos (ein Fünftel, Nachbarn überlappen um 25 %, also geschönt). Ein einziges Foto: kein Start.
  Altholz wird so auch zusammen mit Kodytek immer mitgeprüft. Die Seite nennt die Art der Prüfung.
  Geprüft auf dem Server im Browser mit yolo-Attrappe. Nicht geprüft: echtes yolo auf dem Mac, HEIC, Durchlauf eines
  ganzen Balkens, Prüfer in frischem Kontext. Nach Neustart des Programms ist die Anzeige
  des Laufs weg, der Lauf selbst geht weiter.
- Ergebnis nach dem Training (Jan 25.11.2026): Seite Training zeigt unter dem Start „Ergebnis altholz-N“, auch nach
  Neustart (letzter altholz-Lauf mit Abschlusstabelle). Quelle nur, was ultralytics und bilder.py schreiben
  (kette.ergebnis_gelesen): Abschlusstabelle im Log (best.pt, je Klasse Box und Maske P, R, mAP50, mAP50-95),
  results.csv (beste Epoche nach Fitness 0,1 mAP50 + 0,9 mAP50-95 für Box und Maske, an kodytek-seg1-n1280 geprüft;
  Dauer = Spalte time), args.yaml (Startmodell, imgsz, batch, Epochen), datensaetze/altholz-N/bericht.json (Kacheln
  train/val, Art der Prüfung; alte Läufe mit probe = train als Prüfung bekommen einen Warnhinweis), aufnahmen/altholz-N.json (Datensätze). Groß die
  Masken-Werte, Boxen in einer Zeile, Klassen mit deutschen Namen. Geprüft mit yolo-Attrappe und gerendert mit den
  echten Dateien von kodytek-seg1-n1280; nicht geprüft mit einem echten altholz-Lauf auf dem Mac.
- Datensätze im Training (Jan 25.11.2026): Häkchen Altholz, Kodytek-Auswahl und jeder Satz in datensaetze/, der Umrisse und
  dieselbe Klassenzählung hat (Box-Sätze wie kodytek-1 und altholz-N fehlen absichtlich). aufnahme/saetze.py (Bordmittel).
  Kodytek-Auswahl: 400 Trainings- und 100 Prüfbilder aus kodytek-seg-1, seltene Klassen zuerst, einmal gezogen und fest
  (aufnahmen/kodytek/auswahl.json), Test nie. Im Labeln über die Auswahl im Kopf („Kodytek-Auswahl“) mit Originalumrissen
  als Vorlage; erst wenn alle Objekte geprüft und gespeichert sind, gilt die Korrektur, sonst das Original. Originale
  bleiben unverändert (Hardlinks, Korrekturen in aufnahmen/kodytek/labels/). Maße dort in Pixeln, weil längs und quer
  verschieden aufgelöst. Ganze Sätze gehen per train.txt ein, Auswahlbilder nicht doppelt. Ganzer Kodytek-Satz: um
  21 min je Epoche auf dem Mac (gemessen am Box-Modell). Mit Kodytek oder anderen Sätzen dabei mischt die Prüfzahl von ultralytics Altholz und Kodytek. Darum (Jan 26.11.2026)
  schreibt bilder.py dann val_altholz.txt und altholz.yaml (nur Altholz-Prüfkacheln), kette.py prüft nach dem Training
  best.pt damit (`yolo segment val`, Zustand „pruefen“, Log aufnahmen/altholz-N-altholz.log, Ausgabe
  runs/segment/altholz-N/pruefung-altholz). Die Seite zeigt groß die Altholz-Zahlen, darunter klein alle Sätze zusammen.
  Scheitert diese Prüfung, bleibt das Training gültig, die Seite meldet den Fehler. Nur mit yolo-Attrappe geprüft.
  Geprüft auf dem Server mit drei echten Kodytek-Bildern und yolo-Attrappe, nicht auf dem Mac.
- Klassen im Labeln (Jan 25.11.2026 „vereinfachen, für die Übersichtlichkeit der Farben“): sechs Farbgruppen (Ast, Riss, Loch,
  Fuge, Metall, Weitere eingeklappt), innerhalb der Gruppe Strichmuster. Nur Anzeige, Zifferntasten 1-9 folgen der
  neuen Reihenfolge. Klassennummern und Training unverändert 18 Klassen; ob fürs Training zusammengelegt wird, ist offen.
- Klassen als Datei (Jan 26.11.2026 „flexibel: umbenennen, löschen, neu, Farbe“): aufnahme/klassen.py (rein,
  tests/test_klassen.py), Ablage aufnahmen/klassen.json (fehlt sie, gilt die Startfassung = die 18 von oben). Jede
  Klasse: feste ID (nie neu vergeben, Labels tragen sie), fester Schlüssel fürs Training (0-9 Kodytek), Name, Gruppe,
  Muster, Farbe (leer = Farbe der Gruppe). Labeln > Bearbeiten > Stift neben „Klasse“ öffnet das Fenster Klassen:
  Name, Farbe, Gruppe je Zeile, Gruppenname änderbar, + je Gruppe und + für eine neue Gruppe, Mülleimer. Löschen mit
  Objekten = zusammenlegen in eine gewählte Klasse (Objekte merken die alte in kv), Rückgängig unten im Fenster.
  Gilt sofort für alle (/api/klassen, Recht labeln). Training: YOLO-Nummer = ID, gelöschte IDs bleiben leer in
  data.yaml. neurolign_abgleich.sh runter holt klassen.json mit. Offene Browser anderer merken eine Änderung erst nach
  Neuladen (Speichern mit gelöschter Klasse wird mit Hinweis abgelehnt).
- Klassen der Gruppe (Telegram 27.11.2026, Felix, Henri, Jan; Jans Okay 28.11.): klassen.gruppenklassen (getestet,
  zweimal ändert nichts) hat am 28.11. auf dem Server aufnahmen/klassen.json angelegt (vorher Startfassung): neu
  18 abplatzung „Abplatzung“ (Gruppe Loch, eine neue Gruppe fiele ans Ende unter „Weitere“), 19 riss_klebefuge „Riss
  Klebefuge“ (hinter Riss); umbenannt 4 crack „Riss Lamelle“, 6 resin „Harzgalle“, 12 nagelloch „Nagel-/Schraubloch“.
  Bohrloch, Metall, Fuge (heile Klebefuge, nötig gegen Fugen als Riss) und der Rest bleiben. Abgrenzungen als Entwurf
  in docs/labelrichtlinie.md. Seite Training zeigt bei IDs ab 18 den Schlüssel (feste Namensliste dort, alte Namen).
  Mac bekommt die Datei mit `neurolign_abgleich.sh runter`.
- Nur noch „Ast“ (Jan 30.11.2026, lebend/tot verwirrt mehr als es hilft, Training legt Äste ohnehin zusammen): auf dem
  Server 0 live_knot heißt „Ast“, 1 dead_knot „Ast tot“ ist gelöscht mit Ziel Ast (425 Objekte, kv 1 gemerkt, jetzt
  943 Ast). „Ast mit Riss“ und „Astloch“ bleiben. Sicherung davor: data/neurolign/sicherung-klassen-20261130-*.
  klassen.wirksam folgt dem Zusammenlegen: Vorlabeln ordnet dead_knot eines Modells dem Ast zu; der KI-Sicht-Prompt
  beschreibt live_knot dann als jeden Ast ohne Riss (claudelabel.AST_ALLE). Beides wirkt erst nach Neustart von
  fehlstellenscan-neurolign. Zurück: Klassenfenster Rückgängig (solange keine andere Klassenänderung folgte).
  Daten (Suche 27.11.): Kodytek deckt Äste, Riss Lamelle, Harzgalle. Für Abplatzung, Nagel-/Schraubloch, Riss
  Klebefuge, Insektenloch kein brauchbarer offener Satz: beschichtetes Holz (Zenodo 15679291, 335 Rohbilder, nur
  Boxen, Platten, CC BY-NC-ND), MVTec AD wood (wenige Bilder, CC BY-NC-SA), Oulu nur Äste, Roboflow-Sätze ungeprüft.
  Nichts geladen. Weg: Vorlabeln mit kodytek-seg1-n1280 (Fugen-„Risse“ per Balken mit Haken umklassifizieren), neue
  Klassen von Hand, dann altholz-1 vom Kodytek-Modell mit Kodytek-Auswahl; danach wählt Vorlabeln altholz-N selbst.
- Test Text-Prompt-Modelle (Jan 28.11.2026 „Test vorbereiten“): aufnahme/textprompt.py (tests/test_textprompt.py,
  ohne torch). Vorlabel nur aus Begriffen (wood knot, crack, resin pocket, nail hole, screw hole, chipped wood, insect
  exit hole, glue line, metal nail; per --begriff ersetzbar), YOLOE (yoloe-26l-seg.pt) und SAM 3 (SAM3SemanticPredictor,
  ~/fehlstellenscan/modelle/sam3.pt). Fotos wie im Labeln gezeigt, je Balken gleichmäßig verteilt, Kacheln und
  Umrechnung wie Vorlabeln. Ausgabe ~/fehlstellenscan/textprompt-test/ (ergebnis.json, bilder/ je Foto oben YOLOE,
  unten SAM 3), nichts geht in die Labels. Nicht gelaufen: echtes ultralytics nie aufgerufen; ob SAM 3 auf mps läuft und
  welche names es liefert, ist ungeprüft (ohne names gilt die Nummer = Stelle des Begriffs).
  Achtung Mac-.venv: Der erste YOLOE-Lauf installiert laut ultralytics-Doku per pip das Paket CLIP (github
  ultralytics/CLIP) und lädt mobileclip2_b.ts (rund 254 MB) ins aktuelle Verzeichnis; SAM 3 ist 3,45 GB.
  Mac (Umgebung an): sam3.pt nach Freigabe auf https://huggingface.co/facebook/sam3 nach ~/fehlstellenscan/modelle/;
  `bash ~/fehlstellenscan/mac/neurolign_einrichten.sh` (holt den Code); `cd ~/fehlstellenscan && python
  aufnahme/textprompt.py --balken B004 B005 --anzahl 10` (ohne sam3.pt: `--modelle yoloe`); danach
  `scp -r textprompt-test agents-user:agenten/fehlstellenscan/data/laeufe/`. Nicht neben Training oder Vorlabeln.
  Lauf 28.11. (nur YOLOE, B004/B005, 20 Fotos, conf 0,2): 24 s, 37 Funde, 0 Risse, 0 Harz, 1 Abplatzung; Bilder in
  data/laeufe/textprompt-test/. Sichtprüfung: übersieht Risse und Abplatzungen fast ganz. Taugt so nicht zum Vorlabeln.
- Vorlabel mit Claude (Jan 28.11.2026 „Baller jetzt die Vorlabels“): claudelabel.py (rein, tests/test_claudelabel.py)
  und vorlabel_claude.py (Server). Claude sieht Zuschnitte mit Lineal 0-100 % und nennt je Fehlstelle Klasse, Kästchen,
  Sicherheit; opencv macht den Umriss (Loch: dunkler Fleck/Otsu, Riss: dunkle Linie zeilenweise verfolgt, Rest: GrabCut,
  sonst Ellipse). Einfügen über Kette.vorlabel_einfuegen (bestätigte bleiben, offene Vorlabel ersetzt), q = Quelle.
  Zuschnitt aus der Vorschau (2400 px), gleiche Anteile wie am Mac.
  - 28.11.: alle 112 gezeigten Fotos von B004/B005 im Chat durchgesehen (q „claude-chat“), 666 offene Vorlabel in den
    Server-Labels: Riss Lamelle 290, Nagel-/Schraubloch 199, Abplatzung 79, Ast tot 33, Ast lebend 29, Insektenfraß 25,
    Ast mit Riss 11. Ersetzt: 16 offene Kodytek-Vorlabel auf B004 S1. Lauf, Funde, Kontrollbilder und Sicherung der alten
    Labels: data/vorlabel-claude/20261128-012117/ (funde_chat.json, ergebnis.json, kontrolle/, sicherung/).
    Zurück: sicherung/B004-labels nach aufnahmen/B004/labels kopieren, B005-Labels löschen (vorher keine).
  - Stärken/Schwächen (Sichtprüfung Kontrollbilder): Löcher und Abplatzungen sitzen gut, gerade Risse gut, schräge Risse
    verfolgt, aber Umriss nur so genau wie Kästchen und Kontrast; lebend/tot und Insektenloch/Nagelloch unsicher;
    Sicherheit ist Claudes Schätzung, keine Wahrscheinlichkeit. Keine Klebefugen (Vollholz).
  - Automatisch (vorlabel_claude.py --balken ...) scheiterte mit dem Agenten-Konto („Your organization has disabled
    Claude subscription access for Claude Code“). Seit 28.11. laufen --auftrag (KI-Sicht) über Jans Login, nur dieser
    Lauf (login_cfg: claude_lauf bekommt cfg mit [konto] quelle = "login"; alle anderen Agenten bleiben beim
    Agenten-Konto, Jan 28.11.). --balken nutzt weiter das eingestellte Konto.
- KI-Sicht in Neurolign (Jan 28.11.2026, Name in der Oberfläche nie „Claude“): letzter Eintrag der Modellliste im ···,
  rechnet auf dem Server ohne Mac. aufnahme/kisicht.py (tests/test_kisicht.py), Wege /api/kisicht-schaetzen,
  /api/kisicht, /api/kisicht-abbrechen (LABELN, alle drei dürfen, Jan 28.11.). Ablauf: Stab -> Schätzung (Fotos wie im
  Labeln gezeigt, Prüf-/Testbalken nur mit dem Schloss im ···) -> Klappe am Stab mit Fotozahl und ≈ Kosten, Haken
  startet, Kreuz/Esc/daneben nicht. Der Server startet nur, wenn die bestätigte Summe die neue Schätzung deckt (+5 %).
  Rechnen: vorlabel_claude.py --auftrag in systemd-Scope (MemoryMax 1500M), je 4 Fotos ein claude-Lauf (Opus), nur
  gewählte Klassen im Prompt, Funde unter der Mindest-Konfidenz fallen weg, Risse als Linien, sonst vereinfacht nach
  Umriss-Stufe (v), q „ki-sicht“. Fertige Balken fügt der Server ein (Kette.vorlabel_einfuegen, bestätigte bleiben).
  Ablage data/neurolign/ki-sicht/<id>/ (auftrag, stand, ergebnis/<Balken>.json, eingefuegt.json, antworten, lauf.log);
  nach einem Dienst-Neustart holt der Server einen laufenden Lauf weiter ab, nichts doppelt. Anhalten: ■ im ···.
  Kosten je Foto: Mittel aus fertigen Läufen (usd/fotos_fertig), bis dahin 0,08 USD (geschätzt: 4 Bilder je Lauf,
  Opus). Über Jans Login sind die USD nur der Gegenwert, wirksam ist das Abo-Kontingent.
  - Erster Lauf 28.11. (Jan): B007, 101 Fotos, 6,18 USD (geschätzt 8,08), 635 offene Vorlabel eingefügt. Einfügen
    scheiterte zuerst: Umriss langer Risse (Linien) über 2000 Punkte; jetzt ausgedünnt (claudelabel.vereinfacht),
    Ergebnis nachträglich eingefügt. Sicherung der Labels davor: data/neurolign/ki-sicht/20261128-130336/sicherung-B007-labels.
  - Risse mit Kacheln (Jan 29.11.2026 „Ja, umbauen“, aufnahme/kacheln.py, tests/test_kacheln.py): Claude verkleinert
    große Bilder, Risse gingen im 2400-px-Vorschau-Zuschnitt unter. Messung an B004 S1_01-05 (45 Risse von Jan, 3 mm):
    ganzes Foto Recall 0,62 / Precision 0,75; 2 x 2 Kacheln (15 % Überlappung, aus dem HEIC-Original, je etwa
    1465 x 1565 px) Recall 0,86 / Precision 0,84; Kosten 0,26 gegen 0,84 USD für 5 Fotos. Umbau: Ist eine Rissklasse
    (crack, riss_klebefuge) gewählt, läuft nach dem ganzen Foto eine zweite Runde nur mit Rissen auf den Kacheln
    (vorlabel_claude.riss_kacheln); ihre Risse ersetzen die vom ganzen Foto, doppelte aus der Überlappung fallen weg.
    Antwortet eine Kachel nicht lesbar, bleiben für dieses Foto die Risse vom ganzen Foto. stand.json trägt
    "kacheln"; Schätzung und je_foto zählen Läufe mit und ohne Kacheln getrennt (Startwert mit Kacheln 0,25 USD,
    ohne 0,08). Nicht gemessen: Äste, Löcher, Abplatzungen mit Kacheln (bleiben beim ganzen Foto); nur ein Balken
    (B004) getestet; Fortschrittsanzeige steht in der Kachelrunde auf 100 %. Messskript lag im Scratchpad.
  GET /api/vorlabeln antwortet im Servermodus jetzt immer 200 (ohne Mac: mac false, fehler, keine Modelle, ki).
- Gespeichert werden jetzt je Objekt auch Konfidenz c und Quelle q (Vorlabel, vorher beim Speichern verloren), kv und m.
- Am Holz gemessen (Jan 26.11.2026, für Prüfbalken): Bearbeiten > „Am Holz gemessen“, kleinster und größter
  Durchmesser in mm je Person (m: von, min, max; auf dem Mac „mac“), daneben Bild minus Holz (hervorgehoben ab 1 mm
  und 10 %). Ersetzt die Zuordnung per Lage aus docs/messprotokoll-27-11.md, wenn die Äste im Foto gelabelt sind;
  Astnummern auf dem Holz helfen beim Finden. Auswertung über alle Messungen fehlt noch (auswertung.py liest nur CSV).
- Streifenbild als Balken (aufnahme/streifen.py, tests/test_streifen.py): schneidet ein holzbalkenscan-Streifenbild
  in gleiche Stücke um 1 m (Seite 1, hochgeladen, px/mm aus kacheln.json, Maße in mm) und speichert die Funde aus
  balken.py karte als offene Vorlabel mit Konfidenz und Modellname. Felix' Testbalken 261019 A (ISO 800,
  kodytek-seg1-n1280, 7 Stücke, 287 Vorlabel) liegt seit 26.11.2026 auf dem Server als B501 „Felix 261019 A“. Zweites
  Querschnittsmaß unbekannt, eingetragen 230 mm als Platzhalter. Training nimmt nur fertig geprüfte Fotos; welcher
  Teil (Training/Prüfung/Nur Test) B501 bekommt, legt Jan in der Galerie auf dem Mac fest.
- Durchlauf (Jan 25.11.2026): Handy nicht drehen, den Balken im Kasten drehen (Länge an der langen Bildseite).
- Raster (Jan 25.11.2026 „dezenter und mehr neopunk“, Kreuzpunkte cyan, Ziel und Ecken magenta; von Jan 25.11. „passt erstmal“): am Mac im Live-Bild, beim Messen und beim Zuschnitt, an der Bildmitte, Weite aus dem Plan (cm
  steht unter dem Bild); auf fertigen Fotos keins. Messlinie rastet bis 6 Grad waagerecht/senkrecht ein, Fadenkreuz am
  Zeiger. iPhone-App (Jan 26.11.2026 „raster wie in webapp“): gleiches Muster und gleiche Weite wie am Mac, Text „Raster 10 cm“
  unter dem Bild. Der Browser hängt die Weite an /live.jpg (r = Anteil der langen Bildseite am ganzen Bild, w mm, g),
  server.py gibt sie per logik.raster_fuers_handy mit jeder Live-Antwort an die App. Ohne Plan oder mit altem
  Mac-Programm: 1/12 der langen Seite ohne Maß. Die App zeigt das ganze Bild, nicht den Zuschnitt. Am 26.11.2026 in
  Xcode gebaut und auf Jans iPhone gespielt, läuft laut Jan. Team-Kennung (DEVELOPMENT_TEAM, Jans Personal Team) steht
  im Projekt, damit scp sie nicht mehr überschreibt; kostenlose Signierung, App läuft 7 Tage, dann in Xcode neu Run.
- Modus roh (Jan 03.12.2026 „Ja, so bauen“, für die Aufnahme am 04.12.): Knopf RAW neben 12/48 am Mac, nur sichtbar,
  wenn die App meldet, dass das iPhone Bayer-RAW gibt (Zustand „roh“; ProRAW nie). Ein Auslösen = 12-MP-HEIC (wie fest)
  plus DNG aus derselben Aufnahme; HEIC läuft wie bisher in die Kette, DNG danach per POST /h/<code>/roh, liegt neben
  dem Foto (gleicher Name, .dng, Eintrag roh/roh_mb), Verwerfen nimmt es mit; ohne passendes Foto nach unzugeordnet/.
  Abgleich lässt *.dng weg (bleiben auf dem Mac, geschätzt um 24 MB je Foto). Mac-Seite getestet (test_app_roh_neben_
  foto), Swift nur auf dem Server geschrieben, in Xcode noch nicht übersetzt, am iPhone nicht geprüft. Offen: DNG
  entwickeln (fest versionierter Decoder, z. B. rawpy = neues Paket, Jans Okay) und Vergleichstraining HEIC gegen RAW.
  Neu ausspielen (auch gegen die 7 Tage): am Mac `scp -r agents-user:agenten/fehlstellenscan/aufnahme/app/Aufnahme
  ~/fehlstellenscan/aufnahme/app/` und rsync aufnahme/ (ohne app/) wie unter Neurolign, iPhone per Kabel, Xcode Run.
- App-Icon und Name (Jan 26.11.2026 „app logo neuro lign“): Logo der Web-App (N mit vier Punkten, weiß auf schwarz) als
  Assets.xcassets/AppIcon (1024 px, mit Pillow aus den SVG-Maßen gezeichnet), Name auf dem Home-Bildschirm „Neurolign“.
- Testdurchlauf B002 (Kästchen 29,5 x 13,5 x 20 cm, Jan 25.11.2026, von Claude per Chrome bedient): Aufnahme, Labeln,
  Training laufen auf dem Mac durch. Vier Seiten je ein Foto, 12 MP: 4032 x 3024 px, 2,2-2,8 MB, 1/46 s ISO 32
  (eingestellt 1/46 s ISO 33), Auslösen bis Bild 1,2-1,4 s, HEIC-Zuschnitt per sips klappt. Linse bis Rolle 59 cm
  (eingetragen, nicht nachgeprüft), Zuschnitt [0,098 0,031 0,722 0,937] ohne die Folienwand. Bildwinkel an Seite 2 mit
  29,5 cm gemessen: Faktor 0,749 (etwa 26 mm KB, passt zur Hauptkamera iPhone 16), 7,74 px/mm bei 39 cm.
  Maßhaltigkeit offen: Seite 3 im Bild etwa 4 % zu groß, Seite 1 etwa 2 % (Höhe der Fläche über der Rolle ungemessen).
  Der erste Maßstab war falsch (an der breiten Fläche gemessen, mit dem Abstand der schmalen gerechnet).
  Labels: Seite 2 und 4 als Entwurf von Claude, von Jan bestätigt (8 Objekte); Seite 1 und 3 ungelabelt (Öffnung,
  Etikett). B001 Seite 2 ist leer gespeichert (ein Enter zu viel, siehe Fehler unten), B001 steht auf „Nur Test“.
  Ablaufprobe altholz-1 (nur Altholz, B002 allein, noch mit train = val, alte Fassung, nichts festgelegt): fehlerfrei, 60 Epochen in knapp
  7 min, 4-7 s je Epoche. Für Freitag reicht so ein Kurzlauf als Kettenprobe.
  Belichtung (Helligkeit 0-255, gedimmte Lampe): Holz Median 175-204, oberstes 1 % 216-227, nichts ausgebrannt. Grund
  an den Seiten 30-50 % heller als in der Mitte (Folienwand). Lampenstufe nebensächlich, wichtiger: feste markierte
  Stufe, matte Wände. Leisten (je 15 cm von der Außenwand): grob gerechnet wären 10 cm gleichmäßiger (87 -> 95 %).
  Auflösung (Jan 25.11.2026 „das passt so“): ab jetzt 48 MP aufnehmen; 12 MP bei Bedarf beim Bau durch 2x2-Mitteln
  rechnen (noch nicht gebaut).
- Maßhaltigkeit (26.11.2026): Rechnung ist das Lochkameramodell, richtig. Ein falscher Abstand Linse-Rolle erklärt
  die 4 % an B002 nicht (1 cm Fehler = 0,36 % zwischen Seite 2 und 3, für 4 % wären 14 cm nötig); Seite 1 und 3
  haben denselben Abstand und weichen trotzdem 2 % voneinander ab. Vermutlich Kästchen (Rand, Deckel, Lage) und
  Messpunkte. Beim echten Balken wiegt die eingetragene Höhe je Lage am meisten (5 mm = 1,2 %). Feineres Raster
  bringt nichts (nur Anzeige). Gegenprobe B002 Seite 4 (an Seite 2 geeicht): Ast B 16,3 x 16,8 mm im Foto, Jan
  „scheint genau genug“. Zollstock-Test am ersten echten Balken Fr 27.11. mit „Messen“.
- Messen (26.11.2026, Jan „elegant, nicht sloppy“): zwei Punkte, Länge steht sofort an der Linie (unter 10 cm in
  mm). Zollstockmaß eingeben, Abweichung live; „Prüfung speichern“ legt sie in balken.json (kontrollen) ab,
  Maßstab bleibt, Rückgängig direkt danach. Mittel steht rechts als „Maßprüfung“. Solange der Bildwinkel nur
  angenommen ist, ist „Als Maßstab übernehmen“ der Hauptknopf. Labeln zeigt weiter den Kreisdurchmesser (gleiche
  Fläche), nicht längs x quer.
- Ablauf (26.11.2026, Jan: nur Symbole, keine Wörter an Knöpfen, auch nicht am Hauptknopf): Seiten als Balken im
  Schrägbild, gemeinte Seite schraffiert, verdeckte Kanten gestrichelt (balken3d in app.js), darunter Fotos/Plan.
  Schritt als Symbol plus Zahl, Rollen als Balken > 90° > Balken, Hauptknopf Kamera (auch beim Weiterrollen), am Ende Etikett zum Labeln.
  Seitenbild mit Kamera bleibt. Einrichtung ohne Kurzbefehl. Geprüft auf dem Server mit Playwright und
  künstlichem Foto, nicht auf dem Mac.
- Behoben 01.12.2026: Ein zweites Enter nach dem Sprung zum nächsten Foto speicherte es leer als fehlerfrei. Jetzt
  braucht ein nie gespeichertes Foto ohne Befund ein eigenes Enter nach dem Hinweis (Abschnitt Nachtschicht).
- Papierkorb (oder Entf) legt ein Foto nach <Balken-ID>/verworfen/, direkt danach zurückholbar (Knopf, Cmd+Z).
- Auswahl fürs Labeln (Jan 27.11.2026: Serien zeigen Fehlstellen doppelt, manche Fotos nur Grund): koerper.py legt je
  Seite in koerper.json `auswahl` ab (je Foto Name, Lage a_mm..b_mm, Schärfe, Wahl drin/doppelt/leer), Logik in
  aufnahme/auswahl.py (tests/test_auswahl.py). So wenige Fotos, dass sie die Seite abdecken und Nachbarn sich um
  mindestens 80 mm überlappen (Jan: 8 cm, etwa die größte Fehlstelle längs); bei fast gleicher Reichweite (30 mm)
  das schärfere (Laplace). Unsichere Lage (Serienschritt ohne Stütze) und unplausible Seiten (grund): alle bleiben.
  Leer: weniger als 15 % Holz oder Fläche dunkel und nicht rot (ist_holz: Helligkeit unter 100, Rot minus Blau unter
  40; vorher galt ein Foto nur mit Grund als Holz übers ganze Bild). Keine Hintergrundbilder als Negativbeispiele (Jan).
  Nichts wird gelöscht: kette.gezeigt blendet leere und doppelte in Labeln, Vorlabeln, Training (Zählung) und Galerie
  (fotos, ausgeblendet im Tooltip) aus; ein Foto mit menschlichem Label (nicht nur Vorlabel) bleibt sichtbar.
  Berechnet wird die Auswahl mit dem Körper (Galerie rechnet veraltete Körper selbst, Vorlabeln am Mac rechnet ihn
  vorher). Server: Vorlabeln schickt die Auswahl mit, der Server legt sie in <Balken>/auswahl.json ab (gilt, wenn
  neuer als koerper.json). Offen: Tauschen einzelner Fotos von Hand (Oberfläche fehlt), Labels der Auswahl per Lage
  auf die ausgeblendeten Fotos übertragen (nach dem ersten Training). Am Mac noch nicht gelaufen.
- Bilderleiste im Labeln (Jan 26.11.2026): gruppiert Balken > Seite S1-S4 > Foto. Der aktuelle Balken ist offen, die
  anderen zu (Kopf: Pfeil, ID, Name, fertig/alle mit kleinem Balken; fertig = gespeichert, nichts offen, nichts
  ungespeichert). Zustand je Foto als Zeichen in der Bildecke: gestrichelter grauer Ring = leer, gelber Ring mit
  blauem Tortenstück = offen (Anteil geprüft), blauer Haken = geprüft, weißer Punkt = geändert. Zugeklappte Balken
  zeichnen keine Bilder, neu gebaut wird nur bei Wechsel, Auf/Zu und Verwerfen (163 Fotos in 41 Balken: 8 ms).
  /labeln?balken=<ID> öffnet den Balken aufgeklappt. Am Handy springt der Reiter Bilder zum aktuellen Foto.
  Balken wählen im Kopf (Jan 27.11.2026): Knopf mit ID, Name, fertig/alle öffnet die Liste aller Balken (Popover,
  Pfeile, Esc, Taste W); Wahl springt zum ersten offenen Foto. Kopf zeigt das Foto ohne Balken-ID und „n von N“ im Balken.
  Geprüft mit Playwright auf einer Kopie (4 Balken), 1440 und 390 px, axe ohne Befunde; nicht auf der Domain.
  Verwerfen: Symbol (Bild mit Kreuz) neben dem aktuellen Foto oder Entf, wenn ein Foto der Leiste den Fokus hat.
  Mac-Modus /api/loeschen und /api/zurueck (jetzt auch für hochgeladene Seiten), Servermodus /api/foto-weg und
  /api/foto-zurueck (neu, Werk.foto_zurueck, nur hochgeladene Seiten; Fotobox-Fotos zeigen dort kein Symbol).
  Rückgängig unten rechts (Pfeil mit Miniatur des Fotos) und Strg/Cmd+Z, mehrfach hintereinander; nach einer
  Objektänderung gehört Strg+Z wieder dem Objekt, der Knopf bleibt. Labels und ungespeicherte Änderungen kommen
  mit zurück. Auch in Serien (logik.gleicher_plan: Platzhalter-Positionen zählen beim Planvergleich nicht).
  Der Knopf lebt nur bis zum Neuladen der Seite; danach geht Zurückholen nur von Hand aus verworfen/.
  Geprüft mit Playwright auf Kopien (B002 als B002-B040, B501) im Mac- und im Servermodus, 1440 und
  390 px, axe ohne Befund, frischer Prüfer (übernommen: Sprung am Handy, deutlichere Zeichen, eigenes Symbol
  statt zweitem Mülleimer, Rückgängig verdeckt die Leiste nicht). Offen aus der Prüfung: Suche bzw. Sprung zu
  einem Balken bei 50 und mehr Balken. Am Mac nicht geprüft.
- Körper (26.11.2026, Ideen in docs/ideen-galerie-3d-und-aufteilung.md): aufnahme/koerper.py (numpy, Pillow,
  tests/test_koerper.py) findet je Zuschnitt die Holzfläche (Rot minus Blau, Otsu), dreht sie gerade, schneidet quer
  auf ihre Kanten, legt mehrere Fotos einer Seite nach mitte_mm überblendet aneinander (Vorschubrichtung aus dem
  Balkenende im ersten Foto, nie gespiegelt) und streckt auf die eingetragenen Maße. Ausgabe <ID>/koerper/S1-S4.jpg
  (4 px/mm, längs höchstens 8000 px) und koerper.json mit gemessenen Maßen und Abweichung in %. Fehlt px_je_mm (nur
  sips misst ihn), gilt Bildbreite / voll_mm. Kette.koerper rechnet in der Trainings-.venv neu, wenn balken.json oder
  ein Zuschnitt neuer ist. Seite /koerper?id=<ID> (nur Mac-Modus, ohne ID der letzte Balken mit Fotos): Quader mit
  CSS 3D, Seite i liegt bei rotateX(90°·i), Stirnseiten grau, ziehen/Pfeiltasten drehen, Rad/+/- zoomen, Tasten 1-4
  und Knöpfe drehen die Seite nach vorn, Knopf zeigt die größere Abweichung (gelb ab 2 %).
  Lage der Seiten: Beim Weiterrollen stößt die nächste Seite an die obere Bildkante (an B002 an den Zapfen des Bodens
  gesehen). Rollt jemand andersherum, liegen 2 und 4 vertauscht: nicht automatisch erkannt.
  B002 (Kopie in data/proben/B002): S1 +1,6 %, S2 ±0,0, S3 +3,3 längs / +3,7 quer (gleichmäßig, Fläche lag etwa
  15 mm näher an der Linse als eingetragen), S4 −0,7 %. Geprüft auf dem Server (Playwright, axe), nicht auf dem Mac.
  Nicht geprüft: echter Balken mit mehreren Fotos je Seite (nur künstlich), Feinabgleich am Bildinhalt fehlt (Lage
  längs nur aus mitte_mm). Kleine Seitenbilder S1_k.jpg bis S4_k.jpg (480 px breit) für die Galerie.
  Ansichtswürfel, hochkant, Koordinatensystem, Fehlstellen (Jan 30.11.2026, „wie bei Fusion 360“): Balken steht
  hochkant, Seite i liegt nach rotateX(90°·(i-1)), Seite 1 vorn, Höhe (Seiten 1/3) senkrecht. Würfel oben rechts dreht
  mit, Flächen 1-4 und Stirnseiten (schraffiert) wie am Balken, jede Fläche 3 x 3 geteilt: Mitte = Fläche, Rand = Kante
  (45°), Ecke = Ecke, 26 Ansichten (blickAuf); Kante leuchtet mit 2, Ecke mit 3 Teilflächen. Drehpfeile rundum (90°
  kippen um die Bildschirmachsen, gefüllte Dreiecke), zwei Bögen oben rechts (rollen), Haus oben links = Startansicht
  (ersetzt den Zurücksetzen-Knopf der Fußleiste). Rahmen 2,8 x Würfelkante, damit nichts den drehenden Würfel
  schneidet. Lage dafür rotateZ rotateX rotateY (drehen zerlegt die Matrix). Abgewandte Würfelflächen nehmen keine Klicks (Chrome trifft sonst Rückseiten).
  Achsen (Taste K, gemerkt): x längs ab dem linken Ende (Bildanfang), y = Breite in die Tiefe, z = Höhe nach oben,
  Ursprung vorn unten links (Kante Seite 1/4), Teilstriche in mm, verdeckte Achsen gestrichelt.
  Fehlstellen (Taste F, gemerkt, Knopf nur wenn gelabelt): koerper.py hält je Foto "abb" fest (Zuschnitt-Anteile ->
  mm auf dem Seitenbild, affin: senkrecht, Drehung, Verkleinern, Lage längs), kette.koerper rechnet bei jeder Anfrage
  mit koerperlabel.py die aktuellen Labels darauf (ohne numpy). Überlappen gelabelte Fotos, gilt jedes bis zur Mitte
  der Überlappung (Streifen), so nichts doppelt; Umrisse bleiben ganz und werden erst beim Zeichnen per clipPath auf
  ihren Streifen begrenzt (sonst sichtbare Schnittkanten). Risse mit Linie als Linie in ihrer Breite (mm). Farbe wie
  Labeln (Klassenfarbe, sonst Gruppe aus Satz "neon"), offene blasser. Würfel-Klick: ry höchstens 90°, Rest über
  rx (Seite 3 sonst kopfüber). Anklicken (kurzer Klick ohne Ziehen, nur zugewandte Flächen, Risse mit breiter
  unsichtbarer Trefferlinie): weiß umrandet, Feld mit Form, Klasse, Maß (Breite x Höhe bzw. Risslänge), Seite und x;
  ··· zeigt Foto, Konfidenz, Quelle, Fläche oder Breite, angelegt/geändert, bestätigt. Knopf öffnet Labeln mit
  ?foto=<Name> (neu in labeln.js). Esc oder Kreuz schließt. An B005 geprüft: Vorlabel-Risse liegen schon im Zuschnitt ein paar mm neben dem Riss. Alte Körper ohne abb rechnen von selbst neu (koerper_veraltet). Tests: test_koerper TestAbbildung
  (gerade, schräg, gespiegelt, senkrecht), test_koerperlabel.
  Durchsicht (Jan 02.12.2026, Regler neben F, nur bei gezeigten Fehlstellen, Taste D, Doppelklick = deckend, gemerkt in
  localStorage kdurch, 0 bis 90 %): Fotos blasser, Rückseiten sichtbar (backface-visibility), Fehlstellen bleiben
  kräftig, die abgewandter Seiten mit 60 % Deckkraft; so sieht man z. B., ob Risse einander gegenüberliegen. Klick
  trifft vorn zuerst, sonst hinten. Per Playwright an B005 geprüft (1440/390 px), keine eigenen Tests (nur Oberfläche).
  Geprüft mit Playwright an B002-Kopie (8 Fehlstellen auf S2/S4 sitzen auf den Ästen; Würfel, Pfeile; 1440/390 px,
  axe ohne Befund), nicht am Mac.
- Echte Form (Jan 03.12.2026: „abweichende Maße beim Aufnehmen berücksichtigen, auch für die 3D-Ansicht“; gewählt:
  Querschnitt ändert sich längs, schräge Enden; Quelle Hand und Fotos). aufnahme/form.py (nur Bordmittel,
  tests/test_form.py) rechnet 9 Querschnitte längs und Anfang/Ende der vier Kanten 12, 23, 34, 41, kette.koerper
  hängt sie bei jeder Anfrage als "form" an. koerper.py misst je Seite "profil" (Flächenbreite je Foto an seiner Lage)
  und "stirn" (Endkante: x unten minus x oben in mm, links/rechts in Bildrichtung, None am Bildrand).
  Regeln: Querschnitt aus Fotos nur mit mindestens zwei Handstellen (Faktor Hand/Foto linear dazwischen), sonst Hand
  linear, sonst Nennmaß. Grund: B004 und B005 zeigen in den Fotos 4 bis 9 % Gang, Breite und Höhe fast im selben
  Verhältnis, also eher Balken schief zur Linse als Verjüngung (nicht am Holz geprüft). Enden aus den Fotos, wenn
  mindestens drei Seiten die Endkante zeigen (Ring geschlossen, Rest gleich verteilt); Handlängen der Kanten setzen die
  Länge, den Unterschied trägt das Ende ohne Fotobefund, sonst beide halb. Seiten mit Grund zählen mit, außer
  „schief“ und „Maß weicht ab“. Befund Kopien: B004 rechts bis 18 mm schräg, B005 links 16 mm.
  Eingabe: Aufnahme, Symbol neben L × B × H (Balken mit Messstellen, gemessene hell) öffnet B und H an Anfang (erstes
  Foto), Mitte, Ende und L je Kante in cm; Enter/Wegklicken speichert (/api/form, logik.form_pruefen, balken.json
  "form"), Esc bricht ab, leer = nicht gemessen. Achtung: Speichern ändert balken.json, der Körper rechnet dann neu.
  3D: ohne Abweichung wie bisher, sonst Vierecke je Seite (ohne Verjüngung eines, sonst 8 Abschnitte) per matrix3d
  (kleinste Quadrate) und clip-path, Kasten nur so groß wie das Viereck (ganze Seitenbilder als Kästen verdeckten
  sich in Chromes Tiefensortierung), innen 1,5 px Überlappung (sonst Haarlinien), Stirnseiten als ein Viereck.
  Chrome trifft beschnittene 3D-Flächen nicht: antippen nimmt clip-path für elementsFromPoint kurz weg.
  Geprüft mit Playwright an Kopien von B002, B004, B005 im Scratchpad (Schrägansicht, Enden, Klick auf Ast, Durchsicht,
  Eingabe 1440/390 px, axe ohne Befund), nicht am Mac, nicht an einem nachgemessenen Balken.
- Galerie (Jan 26.11.2026, „gleichzeitig Gruppen fürs Training zuordnen, per Drag and Drop“): /galerie (nur Mac-Modus,
  in der Navigation nach Aufnahme), Kette.galerie, /api/galerie. Drei Spalten Training / Prüfung / Nur Test (teile.json,
  wie die Trainingsseite), neueste Balken zuerst. Ziehen oder Pfeil links/rechts auf der Karte setzt den Teil
  (/api/teil), gesperrte Balken (schon trainiert) tragen ein Schloss und lassen sich nicht ziehen. Karte: abgewickelter
  Mantel (unten Seite 1, darüber 2 bis 4, je Streifen auf gleiche Höhe gestreckt), ohne Körper ein Zuschnitt, ID,
  Maße in cm, vier Striche = Seiten mit Fotos, gelber Punkt = Maßabweichung über 2 %, grüne Linie = Labelstand.
  Klick öffnet /koerper. Die Seite rechnet fehlende oder veraltete Körper selbst nach (kette.koerper_veraltet: fehlt,
  keine kleinen Bilder, balken.json oder ein Zuschnitt neuer oder fehlend), einer nach dem anderen, neueste zuerst.
  Geprüft auf dem Server mit 13 Kopien von B002 (Playwright: Ziehen, Sperre, Tasten, Neuladen; axe). Am Mac
  (26.11.2026, per Chrome): Galerie, Ziehen mit der Maus (gespeichert, zurückgezogen), Körper B002 in der
  Trainings-.venv gerechnet, gleiche Abweichungen wie auf dem Server, Drehen klappt. B001 Seite 3 brach mit
  KeyError 'zuschnitt' ab (Plan aus älterer Fassung ohne Zuschnitt, auch Ursache von „Vorschaubild B001 Seite 3
  fehlt“): behoben, fehlt der Zuschnitt, gilt das ganze Bild (Zuschnitt und Label speichern). /api/koerper meldet
  jede andere Ausnahme als 500 mit Text statt abgebrochener Verbindung. Am Mac nach dem Fix noch nicht geprüft.
  Neuer Balken bleibt wie bisher: „+“ in der Aufnahme, der alte steht danach in der Galerie.
- Vorlabeln sichtbar (Felix 29.11.2026, „Zeichen verschwindet, mehrere doppelt vorgelabelt“): kette.vorlabel_einfuegen
  merkt je Foto <Balken>/vorgelabelt.json (zeit, Modell q), fehlt die Datei, einmal aus den Labels (Objekte mit
  a=vorlabel). /api/vorlabeln liefert vorgelabelt {Balken: Fotos} (Server: eigener Stand, nicht der des Macs). Karte
  und Knopf zeigen danach dauerhaft den Stab mit Haken; Mehrfachauswahl überspringt schon vorgelabelte (einzeln
  über ··· geht nochmal, ersetzt offene Vorlabel). Kopfzeile von Galerie und Labeln: Ring mit fertig/alle Balken und
  laufendem Balken, danach Haken oder Warnzeichen bis 12 h nach dem Start, Klick führt in die Galerie.
- Labeln (Felix 29.11.2026): Hinweiszeile sitzt in der Werkzeugleiste statt über dem Bild (Handy: eigene Zeile
  darunter). Rauszoomen bis 1,6-fach, das Bild lässt sich bis zu einem Viertel der Ansicht über jeden Rand schieben,
  so liegen Befunde am Rand frei. Geprüft mit Playwright (B005-Kopie, 1440/390), nicht auf dem iPad.
- Vorlabeln vom Server brach am Mac sofort ab: neurolign_abgleich.sh runter, leere Liste weg[@] unter set -u in
  Bash 3.2 (macOS). Behoben in mac/neurolign_abgleich.sh, muss auf den Mac kopiert werden.
- Lange Linien (29.11.2026): Fugen über das ganze Foto gaben über 2000 Umrisspunkte, Speichern scheiterte mit
  „Umriss nicht lesbar“. labeln.js umrissL tastet jetzt mit mindestens Länge/700 ab, kette.objekte_pruefen dünnt
  bis 50000 Punkte auf 2000 aus statt abzulehnen (Test in test_kette).
- Raus (Jan 29.11.2026, „welche ganz rauskommen aus einem Durchlauf ... ausblenden ... wissen, was man labeln muss“):
  vierter Teil "raus" in teile.json (kette.TEILE, NICHT_IM_LAUF wie Nur Test: nie in Training, Prüfung, Zählung).
  Labeln (/api/bilder) zeigt raus-Balken nicht. Galerie: schmale Spalte rechts, eingeklappt Auge mit Zahl, Klick
  klappt auf (pro Tab gemerkt), Karten gedämpft. Rausnehmen per Ziehen, Pfeil rechts aus Nur Test, ··· (Auge
  durchgestrichen) oder Auswahlleiste; ··· an einer raus-Karte holt zurück in den Teil davor ("vorher").
  Gesperrte Balken bleiben. Geprüft mit Playwright auf Kopie von B003-B008, 1440/390 px, axe ohne Befund. Am Mac nicht.
- Balken verwalten (Jan 26.11.2026, für die 50 Balken bei Felix am 27.11.): Balkenwahl, „+“ und ··· stehen oben in
  der Seitenleiste der Aufnahme (nicht mehr in der Kopfzeile). ··· = Bearbeiten (Stift: Maße, Holzart, Name in einem
  Formular, auch Umbenennen), Löschen (Mülleimer); in der Galerie dasselbe am ··· jeder Karte, dazu Aufnahme (Kamera) und Labeln. /?balken=<ID> öffnet
  einen Balken in der Aufnahme; eine Karte ohne Fotos führt dorthin statt in den Körper. 3D-Ansicht: Pfeil zur Galerie
  (kommt man von dort, wie Zurück im Browser). Alle Knöpfe nur Symbol, auch Anlegen (+) und Speichern (Haken).
  Maße direkt rechts (Jan 26.11.2026): Klick auf die Zahlen L × B × H macht drei Felder daraus (Fokus auf der
  angeklickten Zahl), Enter oder Wegklicken speichert, Esc bricht ab, Fehler lässt die Felder offen. Wechsel des Balkens
  beim Ändern speichert erst. Die Zeile steht auch, wenn die Seite keinen Plan hat.
  - Name: feste ID bleibt (steckt in Fotonamen, Labelpfaden, teile.json, gebauten Datensätzen), dazu Feld "name" in
    balken.json (bis 40 Zeichen, leer = keiner), angezeigt als „B003 Name“. Vorschlag, Jan noch nicht vorgelegt.
  - Maße ändern geht auch mit Fotos (Werk.masse_aendern, logik.plan_anpassen), nichts wird verworfen: Abschnitte bis
    zum letzten Foto bleiben, wo sie sind; Abstand und Bildfeld folgen der neuen Höhe dieser Lage (Kamera, Bildwinkel,
    Zuschnitt, Vorschub wie beim ersten Foto); länger gibt neue Abschnitte am Ende, kürzer streicht nur leere am Ende.
    Mit angepasst: px/mm je Foto, Prüfmessungen der Seite, Plan im Foto-Papierkorb. Labels (Anteile) bleiben gültig,
    der Körper rechnet neu. Passt eine Seite nicht mehr in die Box, bleibt alles. Hochgeladene Seiten (frei) bleiben.
    Regel vorgeschlagen, von Jan noch nicht bestätigt.
  - Löschen: aufnahmen/<ID>/ wandert ganz nach aufnahmen/papierkorb/<ID>/ (Fotos, Zuschnitte, Labels, Körper), Eintrag
    in teile.json bleibt (Zurückholen kommt in dieselbe Gruppe). Rückgängig-Knopf „↶ ID“ unten rechts (Aufnahme und
    Galerie), auch Strg/Cmd+Z, solange die Seite offen ist; später nur von Hand zurückschieben. Nicht während Auslösen
    oder Training. Papierkorb wird nie geleert. Nur Mac-Modus (/api/balken-weg, /api/balken-zurueck).
  - Geprüft auf dem Server mit Playwright (Probedaten B002 und drei leeren Balken): Menü, Umbenennen, Löschen mit Strg+Z,
    Galerie-Dialog, Löschen und Zurück, Pfeil aus dem Körper; 1440 und 390 px, axe ohne Befund. Frischer Prüfer: übernommen ein Stift statt Stift und Tt,
    Rückgängig in der Ecke mit ID, größeres ··· am Handy. Offen aus der Prüfung: kein schneller Schritt zum nächsten
    Balken (nur Auswahlliste), drei ähnliche Kreispfeile (Rückgängig, Nochmal, Ansicht zurück). Am Mac nicht geprüft.

- Gruppiert annehmen (Jan 26.11.2026 „vorlabels sollte man auch gruppiert akzeptieren können“): in Labeln
  Mehrfachauswahl in Liste und Bild: Strg/Cmd-Klick einzeln, Umschalt-Klick Bereich (Liste nach Konfidenz sortiert),
  Klick aufs Klassenmuster einer Zeile = alle offenen dieser Klasse (Taste K), Klick auf die Konfidenz = alle offenen
  ab diesem Wert (G), Strg+A = alle offenen, Esc hebt auf. Dann Hauptknopf (Haken mit Zahl, Enter) bestätigt,
  Mülleimer (Entf) verwirft, Klasse im Bereich Bearbeiten (oder Ziffer) klassifiziert alle um. Knopf „Balken mit
  Haken“ im Kopf der aktuellen Balken-Gruppe (B) dehnt die Regel auf alle Fotos des Balkens aus (Zahl am Knopf); das
  wird sofort gespeichert, Rückgängig (Knopf in der Meldung, Strg/Cmd+Z) speichert den alten Stand zurück. Auf einem
  Foto wirkt es wie jede Änderung (Speichern mit Enter). Geprüft mit Playwright auf einer Kopie von B501: 32 Risse
  zu Fuge, 110 Risse auf dem Balken verworfen und zurück (Platte geprüft), 1440 und 390 px.
- Vorlabeln per Modell (Jan 26.11.2026, docs/plan-vorlabeln.md): aufnahme/vorlabeln.py (rein, Bordmittel,
  tests/test_vorlabeln.py), Kette.vorlabeln_* (Mac), bilder.py kacheln, seite/vorlabeln.js und .css (Labeln und
  Galerie). Gerechnet auf dem Mac: Lauf holt im Hintergrund mit neurolign_abgleich.sh runter die Fotos, schneidet zu,
  kachelt wie das Training (1280 px, 256 Überlappung, Objekt zählt im Kern seiner Kachel), `yolo segment predict`
  (imgsz 1280, retina_masks, save_txt, save_conf, device mps) als eigener Prozess in der Trainings-.venv. Server holt
  fertige Balken über den Tunnel ab (GET /api/vorlabeln, Abholer alle 3 s solange ein Lauf läuft) und fügt sie in seine
  Labels ein, dann vergisst der Mac sie (/api/vorlabeln-ab). Im Mac-Modus gehen sie direkt in die Labels auf dem Mac.
  Ein Lauf auf einmal, nicht neben einem Training.
  Regeln: bestätigte und von Hand gezeichnete offene Objekte bleiben, alte offene Vorlabel (mit q) werden ersetzt, neue,
  die ein bleibendes Objekt zur Hälfte überdecken, fallen weg; neu je Objekt k, p, c, q (Modellname), ok false; von
  „vorlabel“. Alle Balken werden vorgelabelt, auch Prüfung und Nur Test (Jan 28.11.2026: Sperre aufgehoben, Vorlabeln
  und KI-Sicht sind Hilfe fürs Labeln; Prüflabels also vom Modell vorgeschlagen und von Hand geprüft).
  Modell: bestes altholz-N nach Altholz-Prüfzahl (Masken-mAP50-95; alte Läufe mit Prüfung auf Trainingsbildern zählen
  nicht), bei Gleichstand das neuere, sonst kodytek-seg1-n1280; Name klein als Etikett, anderes nur über ···.
  Klassen über den Schlüssel (Namen aus aufnahmen/altholz-N.json bzw. der data.yaml aus args.yaml) auf die feste ID.
  Bedienung: Labeln: Zauberstab im Kopf jeder Balken-Gruppe (ganzer Balken) und neben dem aktuellen Foto, Etikett und
  ··· vorn in der Bilderleiste. Galerie (Mac): Karten mit Strg/Cmd/Umschalt-Klick oder Leertaste wählen, unten Leiste
  mit Zahl, Zauberstab, Etikett, ···; dazu im ··· jeder Karte. Fortschritt je Balken als Zeichnung (gestrichelter Ring
  wartet, Tortenring Kacheln, Haken fertig, Dreieck Fehler, Schloss gesperrt), durchgestrichenes Notebook ohne Mac.
  Fertige Balken lädt Labeln neu, Fotos mit ungespeicherten Änderungen bleiben (ihr Speichern meldet den Konflikt).
  Geprüft: Tests mit yolo-Attrappe (Kacheln, Überlappung, Regeln, Sperre, Fehler, Server -> Tunnel -> Mac -> Labels
  des Servers, Mac aus); Galerie und Labeln mit Playwright auf Kopien (B002, B501) und yolo-Attrappe, 1440 und 390 px.
  Nicht geprüft: echtes yolo und Mac (Dauer, Speicher bei 48-MP-Zuschnitten, ob retina_masks-Umrisse gut aussehen),
  Abgleich runter vor dem Vorlabeln holt alle Balken (wie beim Training).
  Offen: Mac-Modus-Vorlabel eines Balkens, den der Server schon labelt, überschreibt das nächste `abgleich runter`.
  Körper für hochgeladene Balken (B501) bricht in der Galerie ab (KeyError flaeche_mm, freier Plan), schon vorher so.
- Mac einrichten für Vorlabeln (offen bei Jan, Mac-Terminal, lokal): `scp agents-user:agenten/fehlstellenscan/mac/neurolign_einrichten.sh ~/fehlstellenscan/mac/`
  und `bash ~/fehlstellenscan/mac/neurolign_einrichten.sh` (holt den neuen Code, startet launchd neu). Auf dem Mac
  müssen runs/segment/kodytek-seg1-n1280/weights/best.pt und datensaetze/kodytek-seg-1/data.yaml liegen. Achtung:
  Vorlabeln auf B501 ersetzt Felix' offene Vorlabel aus balken.py (bestätigte bleiben).
- Frischer Prüfer (26.11.): übernommen Balkenebene nur per Klick (Enter/Entf wirken dort nicht), Balkensymbol mit
  Fotozahl an Haken und Mülleimer, Rückgängig bleibt stehen, Schloss nur im Kopf, Zauberstab ohne Haken als Auslöser,
  deutlichere Auswahl. Offen aus der Prüfung: Konfidenz in der Liste nur als Warnzeichen sichtbar (Optik-Einstellung),
  doppelter Balken-Knopf (Kopf und Bearbeiten), Etikett-Platz in der Leiste.
- Raster und Zollstock in Labeln (Jan 26.11.2026 „Cm raster einstellbar, Digitalen Zollstock einblendbar
  (einmessbar)“), seite/massstab.js: Werkzeugleiste rechts neben Zoom. Raster (R) ab der linken oberen Bildecke,
  Weite 1/2/5/10 cm (am Handy nur die gewählte, Tipp schaltet weiter), jede fünfte Linie kräftiger; Raster und Weite
  merkt sich der Browser. Ohne Maßstab ist der Raster-Knopf gestrichelt und startet den Zollstock. Zollstock (L): zwei
  Klicks setzen ihn, Enden ziehen dreht und verlängert (Umschalt rastet 15°), Band ziehen verschiebt, Esc beim Setzen
  bricht ab. Mit Maßstab gelbes Band mit mm/cm-Teilung und Länge, ohne nur Linie mit px. Einmessen: echte Länge ins
  Feld neben dem Zollstock, Enter oder Haken; gespeichert je Foto als mm je Pixel des Zuschnitts in
  aufnahmen/<Balken>/einmessung.json (POST /api/foto-massstab, Mac und Server, Recht labeln; Abgleich runter holt sie
  mit). Gilt vor Plan- und Streifenbild-Maßstab; Labels bleiben unverändert (Anteile). Rückgängig in der Meldung.
  Geprüft: Tests, Playwright auf Kopien von B501 im Mac- und Servermodus, 1440 und 390 px, axe ohne Befund.
  Offen aus der Prüfung: Maßstab gilt nur je Foto (nicht für die ganze Seite übernehmbar), Einmessen auf einem Foto
  mit Maßstab ersetzt ihn ohne eigenes Zeichen (nur Rückgängig), Zollstock nicht per Tastatur setzbar.
- Raster und Zollstock in der Aufnahme (Jan 26.11.2026 „vor allem fürs Aufnehmen“, „überall die Möglichkeit, ein
  Raster einzuschalten, mit verschiedener Größe, auch den Zollstock“), app.js, Leiste unter dem Bild rechts (#massw):
  Raster-Knopf (R) schaltet die Kreuze im Livebild, beim Messen und Zuschnitt und jetzt auch auf Fotos; Mitte und
  Ecken bleiben im Livebild immer. Weite 1/2/5/10 cm statt nur automatisch (am Handy schaltet die gewählte weiter),
  das iPhone folgt der Weite, Raster aus schickt dem iPhone kein Maß. Zollstock (L, Gliedermaßstab-Symbol, Messen
  behält das Lineal): zwei Klicks, Enden ziehen, Band ziehen; Teilung aus dem Plan der Seite, „≈“ solange der
  Bildwinkel nur angenommen ist. Auf einem Foto: echte Länge in cm, Enter oder Haken übernimmt sie als Maßstab
  (/api/massstab wie Messen, gilt für den Balken). Im Livebild nur Anzeige. Geprüft mit Playwright auf einer Kopie
  (Testbalken mit Foto vom Mac), 1440 und 390 px, axe ohne Befund; Livebild mit iPhone nicht geprüft. Servermodus hat
  keine große Bildansicht (Hochladen nur Vorschaubilder), dort gibt es Raster und Zollstock nur in Labeln.

## Neurolign-Server (ab 26.11.2026)
- Jans Wahl 26.11.2026 nachts: Neurolign läuft zusätzlich auf dem Server, immer an, für Henri und Felix; Server ist
  Hauptablage für Fotos und Labels, Training bleibt auf dem Mac. Adresse https://neurolign.meldro.de, Passwort je Person
  (Caddy basicauth jan, henri, felix). Plan: docs/plan-neurolign-server.md, Jans Schritte: docs/neurolign-einrichten.md.
- Stand 26.11.2026 morgens: Dienst fehlstellenscan-neurolign läuft (Vorlage systemd/, 127.0.0.1:8796, MemoryMax 768M,
  OnFailure=ausfall@), Ablage data/neurolign/aufnahmen. Passwörter in .env (NEUROLIGN_PASSWORT_JAN/_HENRI/_FELIX),
  Caddy-Block data/caddy-neurolign.txt (Hashes). DNS und Caddy eingerichtet (26.11.), https://neurolign.meldro.de
  antwortet 401 ohne Passwort, Jan ist angemeldet. Passwörter an Henri und Felix gibt Jan selbst weiter.
- Oberfläche = Klon der Mac-Oberfläche (Jan 26.11.2026 abends „einfach ein clon“): dieselben Seiten Aufnahme,
  Galerie, Körper, Labeln, Training, dieselben Wege (server.mac_wege), /api/stand im Mac-Format ohne iPhone-Adressen.
  Auslösen und Kamera melden auf dem Server „iPhone nicht verbunden“ (iPhone-Wege /h/ und /live.jpg gibt es dort
  nicht); Fotos kommen über „Foto vom Mac“ (···) in einen Abschnitt. Teil in der Galerie: gilt auf dem Mac (Tunnel)
  und wird bei Erfolg auch auf dem Server gesetzt. Die frühere Seite Hochladen ist entfernt (/api/hochladen bleibt).
  Jan 26.11.2026 nachts: Aufnahme mit dem iPhone nur am Mac, die Domain dient zum Labeln. iPhone über die Domain
  ginge nur mit drei Änderungen (App nimmt nur http, Caddy-basicauth auch auf /h/, Server sperrt /h/), verworfen.
  Galerie auf dem Server versucht für rein hochgeladene Balken (B501) einen Körper; koerper.py scheitert dort an
  fehlendem flaeche_mm (nur Logeintrag, Vorschlag: vorher abfangen, nicht umgesetzt).
  Offen: Balken löschen auf dem Server löscht nicht auf dem Mac (Abgleich lässt fremde gleicher ID stehen); Körper
  auf dem Server rechnet in der Grenze von 768 MB, mit großen Fotos ungeprüft; Seiten im Browser auf der Domain nicht
  angesehen (nur Auslieferung und Tests geprüft).
- Code: server.py --server (gleiches Programm wie auf dem Mac, Mac-Modus unverändert), zugang.py (Rechte, rein,
  tests/test_neurolign_server.py). Nutzer kommt aus X-Nutzer, die Caddy setzt; geglaubt nur von
  127.0.0.1 mit Host neurolign.meldro.de. POST nur mit Origin https://neurolign.meldro.de und X-Aufnahme. Henri und
  Felix dürfen alles wie Jan (vollwertige Kollegen, Jan 26.11.2026): anlegen, hochladen, labeln, Fotos verwerfen,
  Maße ändern, Training starten. iPhone-Wege und Kodytek-Auswahl gibt es im Servermodus nicht.
- Training vom Server, gerechnet auf Jans Mac (Jan 26.11.2026 „so bauen“): tunnel.py. Der Mac hält per launchd
  (de.meldro.neurolign, mac/neurolign_dienst.sh, eingerichtet mit mac/neurolign_einrichten.sh) Neurolign mit
  --tunnel-port 8766 (zweiter Eingang nur 127.0.0.1, nur GET/POST /api/training, /api/abbrechen, /api/teil, nur mit
  Kopfzeile X-Tunnel = NEUROLIGN_TUNNEL_SCHLUESSEL aus .env beider Seiten) und ssh -R 127.0.0.1:8797 zum Server offen,
  dazu caffeinate -s (wach nur am Netzteil). Der Server reicht diese Wege an 127.0.0.1:8797 weiter (--mac-port,
  --env); Mac nicht da: 503 mit mac:false, die Seite zeigt ein durchgestrichenes Notebook und sperrt den Start.
  Vor jedem Start (auch lokal am Mac) holt Neurolign mit --abgleich die Labels vom Server (neurolign_abgleich.sh
  runter); scheitert das, startet kein Training. Ergebnis und Läufe bleiben auf dem Mac.
  Geprüft: Tests mit Mac, Eingang und Server in einem Prozess; Seite gerendert mit und ohne Mac, axe ohne Befunde.
  Nicht geprüft: echter Mac, launchd, ob sshd auf dem Server -R erlaubt (zeigt neurolign_einrichten.sh am Ende),
  ssh unter launchd ohne Passwortabfrage. neurolign_einrichten.sh lief am 27.11.2026 auf dem Mac durch (Tunnel steht);
  Neurolign läuft dort jetzt als Dienst, neuer Code: rsync aufnahme/ (ohne app/), dann launchctl kickstart -k gui/$(id -u)/de.meldro.neurolign.
- Hochladen: Seite auf dem Balkenbild wählen, Fotos einzeln hoch (je höchstens 40 MB, Caddy 50 MB). Hochgeladene Seiten
  haben einen freien Plan (frei, ohne Abschnitte, ohne Zuschnitt, Maße in Pixeln); Fotobox-Seiten nimmt der Server
  nicht an, der Mac zeigt freie Seiten ohne Plan und fotografiert dort nicht. JPEG, PNG und HEIC (pillow-heif in
  requirements.txt, Arbeit vom 28.11., noch uncommittet). Server vergibt Balken ab B501 (Mac ab B001).
- Fotos verwerfen (Jan 28.11.2026): im Browser alle Fotos, auch Fotobox (z. B. nur schwarzer Hintergrund), Entf in der
  Bilderleiste, Strg Z holt zurück. Server: Werk.fotobox_weg/fotobox_zurueck (Datei nach verworfen/, Eintrag mit von
  und Zeit in geloescht). Der Abgleich runter bringt es auf den Mac. Lücke: abgleich hoch schickt einen Fotobox-Balken
  neu, solange der Server für ihn noch keine Labels hat, dann wäre das Foto wieder da.
- Labels tragen von (Name). Speichern schickt den geladenen Stand mit; hat inzwischen jemand anderes gespeichert, kommt
  ein Fehler mit Namen statt stillem Überschreiben (auch im Mac-Modus).
- Herkunft der Labels (Jan 28.11.2026 „zurückverfolgbar zur labelnden bzw. korrigierenden Person“): jedes Objekt trägt
  a (angelegt von: Name, "vorlabel" oder auf dem Mac "mac") und g (zuletzt geändert von), kette.herkunft_setzen
  vergleicht mit dem alten Stand (Umriss auf 1e-4 gerundet). Jedes Speichern und Vorlabeln hängt den ganzen Stand mit
  Zeit und Name an labels/<Foto>.verlauf.jsonl (nur anhängen). Labels von vor dem 28.11. haben kein a. a kommt vom
  Browser zurück und ist nicht fälschungssicher, g und der Verlauf schon (Name aus der Anmeldung). Oberfläche zeigt
  a und g noch nicht. labeln.js reicht a und g im Mac-Pfad durch (eine Zeile, liegt mit der offenen Live-Arbeit
  uncommittet in labeln.js).
- Kodytek-Auswahl auf dem Server (Jan 26.11.2026 „immer die Randfälle Kodytek auf der Domain“): abgleich hoch schickt
  die ausgewählten Bilder mit Originalumrissen nach aufnahmen/kodytek/quelle/{images,labels}/<teil>/, Korrekturen
  und einmessung.json mit --ignore-existing, auswahl.json zuletzt; runter holt kodytek/labels und einmessung.json.
  kette.kodytek_bild nimmt den Mac-Pfad aus auswahl.json oder die Kopie in quelle/. Lokal mit nachgestelltem ssh
  durchgespielt, mit dem echten Mac noch nicht. Offen bei Jan: neues Skript auf den Mac holen und hoch laufen lassen.
- Abgleich: mac/neurolign_abgleich.sh hoch (neue Fotobox-Balken auf den Server; lässt Balken mit Labels auf dem Server
  und fremde gleicher ID aus) und runter (alle Balken vom Server auf den Mac, ohne zuschnitt/, einstellungen.json und
  teile.json; fremde gleicher ID bleiben auf dem Mac). Lokal mit nachgestelltem ssh durchgespielt, nicht mit dem echten Mac.
- Geprüft: Tests; Dienst lokal (403 ohne Nutzer); Probe-Caddy ohne root auf Port 18950 mit dem echten Block (401 ohne und
  mit falschem Passwort, Henri bleibt Henri trotz eigener X-Nutzer-Kopfzeile); Seiten gerendert 1440 und 390 px als henri
  und jan, axe ohne Befunde. Nicht geprüft: echtes HTTPS und Zertifikat (erst nach DNS), Hochladen vom iPhone (HEIC?),
  Fotobox-Balken vom Mac auf dem Server (Fotos der iPhone-App als HEIC wären dort nicht zuschneidbar).
- Offen: Datenschutz: Fotos liegen bei
  Contabo, Henri und Felix sehen alle Balken.

## Neurolign: Nachtschicht 01.12.2026 (Jan: Nutzbarkeit, Ladezeiten, Face-Login, Cyberpunk)
- Offen für Jan: (1) Anmeldung umstellen, zwei Schritte mit root für Caddy: docs/neurolign-anmeldung.md. Bis dahin
  läuft alles wie vorher (Caddy-basicauth), die neue Anmeldung ist gebaut, getestet und schlummert hinter --anmeldung.
  (2) Face ID am echten iPhone/Mac/Windows ausprobieren (geht erst nach der Umstellung, Passkeys nur unter der echten
  Adresse). (3) Henri und Felix entscheiden selbst, ob sie ein Gerät einrichten (Gesicht bleibt auf dem Gerät).
- Face-Login = Passkey (WebAuthn), kein neues Paket: aufnahme/anmeldung.py (CBOR, P-256- und RSA-Prüfung von Hand,
  gegengeprüft mit cryptography, Passwort scrypt aus der .env, Sitzungen 30 Tage, Sperre nach 8 Fehlversuchen),
  tests/test_anmeldung.py (23). server.py --anmeldung: X-Nutzer zählt nicht mehr, Seiten leiten nach /anmelden,
  API 401, Cookie __Host-nl (HttpOnly, Secure, SameSite=Lax). Ablage data/neurolign/zugang/ (0600). Seite
  anmelden.html/css/js (Scanner = Neurolign-N mit Ecken; scannen Lichtlinie, Erfolg N verbindet sich grün, Fehler rot
  mit Ruck, einrichten pink), sitzung.js in allen Seiten (Kontoknopf rechts oben: Geräte, hinzufügen, entfernen,
  abmelden; 401 führt zur Anmeldung und zurück). Kamera-Gesichtserkennung auf dem Server (OpenCV YuNet/SFace) wäre
  ohne neues Paket gegangen, braucht aber Modelldateien aus dem Netz und speichert Gesichtsmerkmale: verworfen.
- Ladezeiten: ETag und 304 für Seiten, Skripte, Fotos (aus Zeit und Größe, ohne Lesen) und API-Listen, Cache-Control
  private, no-cache; zweiter Besuch Labeln 3,2 MB -> 9 kB, Training 3,1 MB -> 5 kB. kette: bild() und klassen_zahl()
  je Datei gemerkt (stempel = mtime, Größe, Inode): /api/bilder warm 1,8 s -> 0,07 s, /api/klassen 0,46 -> 0,01 s.
  Tunnel: Mac schläft (sshd hält den Port, keine Antwort) kostete jede Seite 15 s; jetzt nach dem ersten Fehlschlag
  sofort 503, ein Faden fragt alle 15 s nach (tunnel.MERKEN_S, PROBE_S, LESEN_S 8 s für GET). Warteschlange des
  Servers 64 statt 5. Labeln lädt Klassen und Bilder gleichzeitig und das nächste und vorige Foto im Hintergrund vor:
  Bild ab bei 20 Mbit/s 0,1 s statt etwa 1 s.
- Nutzbarkeit: Labeln speichert ein nie gespeichertes Foto ohne Befund erst beim zweiten Enter (Hinweis), Enter zählt
  0,6 s nach dem Öffnen nicht (behebt den offenen Fehler „zweites Enter speichert leer“). Tastenübersicht mit ? oder
  Tastatur-Knopf (tasten.js). Körper ohne Maße zeigt nichts statt „null × null × null mm“. Trainingsseite ohne Mac
  dimmt nur die Haken, Zahlen bleiben lesbar (axe-Befund behoben).
- Neon (neon.css, neon.js, alle Seiten): Markierung und Cursor cyan, Scrollleisten dunkel, Logo zieht bei Berührung
  das N in Cyan nach, Lichtlinie über die Bühne beim Laden und einmal beim Speichern (Ereignisse nl-laedt,
  nl-gesichert aus labeln.js), dreimal aufs Logo: 2,5 s Netrunner-Flackern. Bewegung nur bei Zustandswechsel,
  prefers-reduced-motion aus.
- Geprüft: Tests (Anmeldung, Servermodus mit Anmeldung, 304, schlafender Mac), Testinstanz auf einer Kopie der echten
  Daten, Anmeldung Ende zu Ende mit virtuellem Authenticator bei 1440 und 390 px, axe auf allen Seiten ohne Befund.
  Prüfer in frischem Kontext (12 Befunde), eine Korrekturrunde: Werkzeugleiste in Labeln springt beim ersten
  Bestätigen nicht mehr (Rückgängig, Wiederholen, Speichern halten den Platz), Abmelden führt nach der Anmeldung
  zurück auf die Seite, Passkey entfernen mit Rückgängig (eine Stunde), Kontoknopf auf allen Seiten rechts oben,
  Tasten-Knopf auf Touchgeräten aus, Übersicht sagt bei S „Speichern, weiter“, Kopf „Objekte“ am Handy nicht mehr
  durchgestrichen. Nicht geprüft: echtes Gerät mit Face ID, echter Mac im Tunnel.
- Offen aus der Prüfung (Vorschläge, nicht umgesetzt): (a) Zählungen widersprechen sich: Galerie-Tooltip „0 von 101
  gelabelt“ gegen Labeln „1/101 fertig“ (B004 17/45 gegen 19/45); Training „Altholz 0 Bilder“ ohne Mac statt „—“.
  (b) Etiketten verdecken einander und Befunde (A.12 unter A.10/A.11), am Handy besonders; Vorschlag versetzen oder
  am Handy nur das gewählte beschriften. (c) Enter springt im Ausschnitt zum nächsten offenen Objekt statt in
  Listenreihenfolge (so gewollt seit Jan 28.11.2026, Prüfer fand A.04 übersprungen). (d) Aufnahme am Handy: Auslöser
  unter dem sichtbaren Bereich. (e) Bilderleiste: „Mac nicht erreichbar“-Symbol 27 Mal, „kein Modell ···“ doppelt,
  Balkennamen abgeschnitten. (f) Kopf am Handy auf Aufnahme, Galerie, Training dreizeilig, Labeln kompakt. (g) Leeres
  Foto: drei verschiedene Hinweistexte; Vorschlag ein Zustand, zweiter Schritt als Zeichnung am Hauptknopf.

## Neurolign: Trainingsseite mit Modellregister (Jan 30.11.2026)
- Anlass (Jan 30.11.): Kreuz- und Nachtläufe gingen nur per Terminal. Die Seite soll zeigen, welche Daten bereitstehen,
  wie man sie aufteilt (mit Hilfe), welche Modelle es gibt, was sie können und was in sie eingeflossen ist (auch
  Labelstand), und wie man Modelle durch Weitertrainieren kombiniert. Keine Vorgaben aus dem Wochenende fest verdrahtet.
- aufnahme/modelle.py (Bordmittel, tests/test_modelle.py): Fingerabdruck je Foto (Klasse und Umriss auf 1e-4, ohne
  ok/a/g/m), Datenstand eines Modells (aus aufnahmen/altholz-N.json; bei kreuz-/nacht-Läufen aus der data.yaml und
  dem Verlauf der Labels zur Bauzeit des Datensatzes), Vergleich mit heute (gleich, geaendert, teil, weg, neu,
  unbekannt), alle Abschlusstabellen eines Logs (Training, dann Härtetest), Prüf- und Härtetest-Menge mit Kennung
  (Hash der Fotonamen), Prüfliste zur Aufteilung und Vorschlag (gierig mit Tausch, je Klasse nahe 20 % Prüfung,
  feste, Nur Test und Raus bleiben; ohne Härtetest wird erst einer mit etwa 15 % gezogen).
- kette.py: daten() (je Balken Teil, fest, fertig, offen, Objekte je Klasse; jetzt = Fingerabdrücke; gemerkt je
  Labeldatei), register() (alle runs/segment/*/weights/best.pt, Logs aus aufnahmen/ oder datensaetze/*/plaene/),
  starten nimmt start (Grundmodell yolo11n/s/m-seg oder eigener Lauf = weitertrainieren) und epochen (60 oder 150 mit
  patience 50). Jedes Training baut die fertigen Fotos der Balken „Nur Test“ als images/test und haerte.yaml mit und
  prüft best.pt danach darauf (Zustand „haerte“, Log aufnahmen/altholz-N-haerte.log). bilder.py: Teil test.
- Wege: GET /api/daten (immer lokal, auf dem Server aus der Hauptablage), GET /api/modelle (Mac: Register mit
  Vergleich; Server: durch den Tunnel, letzter Stand in aufnahmen/modelle-mac.json, Vergleich gegen die Labels des
  Servers, ohne Mac mac:false und stand_vom). tunnel.WEGE um GET /api/modelle ergänzt.
- Seite training.html/js/css: links Daten (Teilleiste, Prüfliste, Vorschlag mit Haken und Rückgängig, Klassen je
  Teil, Balken mit Teil oder Schloss), rechts neues Training und Modellliste (sortierbar nach Zeit oder Güte; Güte =
  Masken-mAP50-95 auf dem Härtetest, Recall der vier häufigsten Klassen mit Balken, bestes je Klasse umrandet,
  andere Härtetest-Menge blass), Detail mit Stammbaum, Kurve, R/P je Klasse für Prüfung und Härtetest, Datenstand
  als Kästchen je Foto, Knopf Weitertrainieren. Teilfarben: Training hell, Prüfung cyan, Nur Test magenta.
- Befund an echten Daten (Kopie): 14 der bestätigten Fotos gelten gegenüber den Kreuzläufen als „Label geändert“,
  weil das Zusammenlegen von Ast tot in Ast die Labels ohne Verlaufseintrag umgeschrieben hat (echte Änderung).
- Geprüft: 413 Tests (neu: test_modelle, Kette mit Härtetest/Start/Weitertrainieren, Server ohne Mac), ruff;
  Seite an einer Kopie der echten Labels und der 18 Läufe (Prüfmengen aus plan.json nachgebaut) bei 1440 und 390 px
  gerendert, axe ohne Befund. Nicht geprüft: echter Mac (Logs und data.yaml dort, yolo val auf dem Härtetest),
  Dienst auf dem Server nicht neu gestartet (Python-Änderung wirkt erst nach Neustart, Seite sofort).
- Offen (Vorschläge): Nachprüfen alter Modelle auf dem heutigen Härtetest (damit alle vergleichbar bleiben, Klassen
  der Modelle müssen dafür zugeordnet werden); Kreuzprobe (kreuz.py) als Lauf von der Seite; Zusammenlegen von
  Klassen fürs Training wählbar; Notiz je Modell; Vorlabel-Modell direkt aus dem Detail wählen.

## Neurolign: Übergabe an Henri und Felix, Barrierefreiheit (28.11.2026)
- Zugänge stehen: /etc/caddy/Caddyfile hat den Block neurolign.meldro.de mit basicauth jan, henri, felix (bcrypt),
  Passwörter in .env (NEUROLIGN_PASSWORT_*). Am 28.11. geprüft: alle drei melden sich an (200), ohne 401.
  Passwörter gibt Jan selbst weiter. Übergabetext: docs/neurolign-uebergabe.md, Bedienung: docs/neurolign-anleitung.md.
- Rüdiger beantwortet Bedienungsfragen aus docs/neurolign-anleitung.md (Ordnerbeschreibung und eine Zeile in
  gruppe_logik.ROLLE, Test test_neurolign_anleitung_lesbar), Dienst am 28.11. neu gestartet. Bei neuen Knöpfen
  die Anleitung mitpflegen.
- Barrierefreiheit geprüft an einer lokalen Kopie im Servermodus (zwei Balken, Playwright mit axe, 1440/390/720/320 px,
  Tastatur): axe ohne Befund auf Aufnahme, Galerie, Labeln, Körper, Training, ···-Menü und KI-Sicht-Klappe; kein
  Überlauf bei 200 % Zoom und 320 px; alle Knöpfe erreichbar, Fokus sichtbar, Esc schließt Menüs.
  Behoben: ···-Menü ist ein Dialog mit Umschaltknöpfen (aria-pressed) statt role=menu (aria-required-children),
  aria-expanded wird bei jedem Schließen zurückgesetzt, Fokus bleibt nach der Modellwahl am ···-Knopf, KI-Sicht-Klappe
  hält Tab zwischen Haken und Kreuz und schließt mit Esc auch bei Fokus außerhalb; Touch-Ziele am Handy 44 px
  (Navigation, Aufnahme-Knöpfe, Körper). Dateien: vorlabeln.js/.css, stil.css, labeln.css, koerper.css (uncommittet).
- Offen (Vorschläge an Jan): Körper ohne Maße behoben 01.12.2026; Galerie-Auswahl wird nur über den Namen der Karte angesagt („gewählt“), nicht als Zustand; Anleitung
  von Henri und Felix gegenlesen lassen. Nicht geprüft: echter Bildschirmleser (nur Rollen und Namen per axe).

## Labeln: Risslinien, Klebefugen, Vorlabel-Einstellungen (28.11.2026)
- NICHT COMMITTET (Jan: Sammel-Commit später). Dazu gehören aufnahme/linien.py, risse_als_linie.py, tests/test_linien.py,
  aufnahme/fugen.py, tests/test_fugen.py und Änderungen in labeln.js/.html, vorlabeln.js/.css, kette.py, server.py,
  bilder.py, vorlabeln.py, zugang.py, vorlabel_claude.py, auswertung.py, requirements.txt (pillow-heif) und den Tests
  test_vorlabeln, test_auswertung, test_neurolign_server, dazu die aufgehobene Vorlabel-Sperre (kette.py, kisicht.py,
  vorlabeln.js, galerie.js, labeln.js, test_kisicht). Im selben Baum liegt fremde uncommittete Arbeit; beim
  Sammel-Commit nur diese Pfade nehmen (~/agenten/commit.sh).
- Risse als Linie: Klassen crack, riss_klebefuge, fuge haben eine Mittellinie l (Anteile) und Breite w (Anteil der
  Bildbreite), p entsteht daraus (linien.umriss, im Browser gleich). risse_als_linie.py macht aus alten Umrissen Linien.
  Schlaufen im Umriss behoben (Jan 02.12.2026): 166 von 1022 gespeicherten Risslinien hatten einen sich selbst
  kreuzenden Umriss, fast alle Vorlabel. Ursache: die gleichmäßige Catmull-Rom-Kurve schoss auf kurzen Stücken
  zwischen langen weit über (z. B. 67 px zwischen 961 und 470 px). Jetzt zentripetal (linien.spline, labeln.js
  crPunkte/spline/stueck), dazu entfernt ohne_schlaufen bzw. ohneSchlaufen Schlaufen, wo die Linie enger biegt als die
  halbe Breite (an jeder Kreuzung fällt der kürzere Teil weg). Neu gerechnet: 0 von 1022 kreuzen, Fläche gegen die
  Sollfläche höchstens 2 % kleiner. Tests: test_linien, test_labeln_js (Node rechnet wie Python, tests/js/labeln_kurve.mjs).
  Offen: Die in den Label-Dateien gespeicherten Umrisse p sind noch die alten; der Editor rechnet p beim Anzeigen
  neu und speichert es beim nächsten Speichern, das Training liest bis dahin die alten p.
- Klebefugen-Raster (Jan, Felix 28.11.2026): Knopf mit drei Lamellen in der Werkzeugleiste (F), an jedem Balken.
  Anzahl und Abstand (Jan 28.11.2026 nachmittags, „viel zu viele Fugen“, „nur löschen außerhalb, dort wird es zum
  Spline“): Felder Anzahl × Abstand mm, n Linien im gleichen Abstand ab der ersten; ohne Fugen und Vorschlag startet
  das Raster mit drei Linien um die Mitte statt das ganze Bild zu füllen. Letzte Linie ziehen = Abstand (Linien
  strecken sich ab der ersten). Außerhalb des Rasters verschiebt Ziehen an einer Fuge (2 Punkte) die ganze Linie,
  kein neuer Punkt. Geprüft per Playwright an einer Kopie (1440/390, axe ohne Befund), uncommittet (Speed mode).
  Schar paralleler Linien: Linie ziehen verschiebt alle, Quadrat in der Mitte nur diese (Randlamellen sind oft anders
  dick), runder Griff dreht, Doppelklick ins Bild fügt an, Doppelklick aufs Quadrat entfernt, Feld = Lamellendicke
  (gleicher Abstand). Enter übernimmt: jede Linie wird ein Objekt der Klasse Fuge (17), vorhandene Fugen des Fotos
  werden ersetzt. Die Lamellendicke und die Ausrichtung merkt der Balken (balken.json lamelle_mm, fugen_winkel,
  POST /api/lamelle). Ausrichtung frei (Jan 28.11.: „Raster falsch orientiert“, „nicht nur 90 grad“): Gradfeld,
  Knopf 90° (D), runder Griff, Pfeil links/rechts 0,25°. Länge für Endstücke: Querstriche an den Enden der mittleren
  Linie ziehen (gilt für alle Linien), Doppelklick darauf = wieder ganz. Ein Vorschlag des Finders, der mehr als 20°
  von der gemerkten Ausrichtung abweicht, wird nicht genommen.
  BSH = „BSH“ oder „Brettschicht…“ in der Holzart. Bei BSH oder bekannter Lamellendicke holt der Editor beim Öffnen
  einen Vorschlag (GET /api/fugen, fugen.finden über bilder.py fugen: Profil quer zu den Linien, Kamm, je Fuge
  einzeln nachgerückt, Randfugen weiter außen gesucht) und legt ihn als offene Vorlabel an (q fugen), nur wenn das Foto
  noch offen ist und keine Fuge hat. An echten Fotos (B021, B007, Vorschau ohne Zuschnitt): innere Fugen getroffen,
  Balkenkanten teils mit; B025 (nur eine Fuge sichtbar) kein Vorschlag (braucht drei). Schwelle MIN_GUETE 6 an
  künstlichen Bildern gewählt, an echten nicht geeicht.
- Fuge ist Trainingsklasse, keine Fehlstelle: auswertung.py zählt sie nicht (AUSGEBLENDET, Klassennamen per
  --namen data.yaml, sonst Kodytek 0-9). Eine Fehlstellen-Ausgabe für Kunden gibt es noch nicht; dort später ebenso.
- Vorlabel mit wenigen Punkten (Jan 28.11.2026 „sonst schwer zu korrigieren“): vorlabeln.vereinfachen (Douglas-Peucker,
  Toleranz relativ zur Objektgröße). Stufen grob (Vorgabe, etwa 8 bis 24 Punkte), mittel, fein; neue Vorlabel tragen
  ihre Stufe als v. Jedes offene Vorlabel vereinfacht der Server beim Ausliefern nach seiner Stufe (kette.fuer_editor). Im Editor sind bei bis zu 26
  Punkten alle Punkte Griffe und Ziehen bewegt nur den einen Punkt; gezeichnete Umrisse (ab 28 Punkte) wie bisher.
- Vorlabel-Menü ··· (Jan 28.11.2026): Mindest-Konfidenz (Schieber, Vorgabe 25 %, geht als conf= an yolo), Umriss
  grob/mittel/fein (gezeichnet), Klassen aufklappbar. Der Browser merkt sich die Wahl (localStorage vlEinst), das
  Modell-Etikett zeigt „·“ bei Abweichung. Das Menü erscheint auch, wenn der Mac nicht erreichbar ist. Knopf und Menü
  stehen zusätzlich im Kopf neben der Balkenwahl (Jan fand sie in der Bilderleiste nicht). Eine Modellwahl im Menü
  merkt der Browser (vlModell). altholz-1 (Ablaufprobe, keine Prüfzahl) wählt der Mac nicht von selbst. Server prüft (vorlabeln.einstellungen_pruefen). Wirkt erst, wenn der Mac
  den neuen Code hat (rsync aufnahme/, launchctl kickstart); ein alter Mac ignoriert die Felder.
- Geprüft: Tests (test_fugen, test_vorlabeln, test_auswertung, test_neurolign_server), node --check, Ruff. Nicht
  geprüft: Bedienung im Browser (kein Browser auf dem Server), echter Vorlabel-Lauf auf dem Mac mit den neuen Feldern,
  Finder an Zuschnitten echter BSH-Fotos. Python wirkt erst nach systemctl --user restart fehlstellenscan-neurolign.
- Claude-Vorlabel (claudelabel.py) dünnt weiter auf 120 Punkte aus; was über 60 liegt, vereinfacht der Server beim
  Ausliefern.

## Labeln: Rückmeldung Jan nach B023 S1 001 (28.11.2026, 39 Befunde)
- Ebenfalls NICHT COMMITTET (Sammel-Commit, Pfade aufnahme/seite/labeln.js, labeln.html, massstab.js, labeln.css).
- Tempo: form, mass, mitte haben einen Zwischenspeicher bis Ende der Aufgabe (Microtask leert, Schlüssel b, l, r, g, w,
  Foto). Grund war doppelt() je Objekt gegen alle anderen bei jedem Zeichnen, nicht offene Befunde. Gemessen an B023
  (39 Objekte, Testkopie): bildZ 907 ms -> 45 ms. Schieben zeichnet höchstens einmal je Bildschirmbild.
- Schilder kleben am Bild (vorher am Ausschnitt geklemmt, wanderten beim Schieben).
- Enter hält Ausschnitt und Zoom: nach eigenem (schon geprüftem) Befund das nächste offene im Ausschnitt, sonst nur
  abwählen; nach Bestätigen das nächste offene im Ausschnitt, erst ohne eines dort das erste offene (mit Hinschieben).
- Zollstock = Messmodus: Befunde gesperrt (Klick setzt neuen Zollstock, Ziehen schiebt, keine Taste ändert Befunde),
  Entf löscht ihn, Aus (L, Knopf, Esc) löscht ihn auch. Zahlen als skalierte Schrift (bei starkem Zoom liefen Ziffern
  ineinander).
- Geprüft per Playwright an einer Kopie mit B023 (scratchpad, Port 8899 nur lokal): Abläufe oben, keine JS-Fehler,
  test_kette. Nicht geprüft: Touch, Mac.
- Formen: beim Zeichnen Gruppe Polygon/Ellipse/Rechteck neben dem Knopf (wie die Rasterweiten), Tasten P, E, Q
  (auch außerhalb des Zeichnens), N nimmt die letzte Form (localStorage nl-form). Aufziehen, Umschalt = Kreis/Quadrat,
  Alt = von der Mitte, unter 6 px Bildschirm nichts. Ergebnis ist ein normaler Umriss b (Rechteck mit Ecken als
  Punkten, nicht neu verteilt).
- Nummern je Bauteilseite: Foto-Seite 1-4 = A-D, A.01 ff. über alle Fotos dieser Seite des Balkens (Fotoreihenfolge,
  im Foto entlang der langen Bildseite), Fugen F1, F2. Gerechnet, nicht gespeichert (verschiebt sich, wenn weiter
  vorn ein Befund dazukommt); Fotos mit 25 % Überlappung zählen denselben Befund doppelt. Mit Seite folgen Liste und
  Enter der Nummer, ohne Seite (Kodytek) wie bisher Buchstaben nach Konfidenz.
- Geprüft per Playwright an der Kopie (Formen, Nummern über zwei Fotos, 1440/390 ohne Überlauf, axe ohne Befund).
- Offen: Loch gegen umliegende Druckstelle des Verbindungsmittels (Klassenfrage, Labelrichtlinie, Gruppe); ID nach
  Konstruktionsart (BSH/KVH); später Toleranzaufschlag für relevant/nicht relevant (19,8 mm gemessen, Grenze 20 mm ->
  trotzdem relevant); feste, gespeicherte Nummern statt gerechneter, falls die Doku stabile Nummern braucht.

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

## Aufbau
- Code: fehlstellenscan/agent.py (Einstieg), datensatz.py, masken.py, balken.py, auswertung.py, konfig/ (Einstellungen im Repo)
- .venv: fehlstellenscan/.venv, agentkit per .pth eingebunden
- Dienst: fehlstellenscan-gruppe.service (Gruppen-Bot). Für agent.py noch keiner (später oneshot auf Auftrag).
- Zugangsdaten: fehlstellenscan/.env (Bot-Token, Gruppe, HNEE-Login), Vorlage .env.example
- Laufzeitdaten: fehlstellenscan/data/ (nicht im Repo) mit rohbilder/, annotationen/,
  datensaetze/<name>-<version>/, laeufe/<zeitstempel>/, modelle/. Logs: fehlstellenscan/logs/
- Auftrag von Hand anlegen, solange die Zentrale den Agenten nicht kennt:

      cd ~/agenten/fehlstellenscan
      .venv/bin/python -c "from agentkit import auftraege; print(auftraege.neuer_auftrag('fehlstellenscan', 'TEXT', quelle='hand'))"
      .venv/bin/python agent.py

## Entscheidungen
- 11.11.2026 (Jan): Eigener Agent, nicht in uni/ oder holzbalkenscan/.
- 11.11.2026 (Jan): Training von Hand auf Jans Mac (M4 Pro, PyTorch mit device="mps", 640 GB frei). Die Rohbilder
  liegen auf dem Mac. Der Server (keine GPU, 7,8 GB RAM ohne Swap, 70 GB frei) baut und prüft Datensätze nur in
  kleinem Umfang, wertet Läufe aus und macht später Vorhersagen. Nie den ganzen Datensatz auf den Server.
- 11.11.2026 (Jan): Lizenz ultralytics AGPL-3.0 vorerst angenommen, weil nur Jan es nutzt. Bei Weitergabe oder
  Zugang anderer (z. B. Portal) neu prüfen; Alternative YOLOX (Apache 2.0).
- 12.11.2026 (Jan): datensatz.py im Mittelweg: 10 Klassen (overgrown bleibt, in der Auswertung weglassen),
  Mindestgröße 2 px, Gruppen-Aufteilung 80/10/10 eingefroren, Manifest, Prüfung mit ultralytics und
  Überanpassungstest auf dem Mac.
- 12.11.2026 (Jan): Erstes Training auf kodytek-1 mit imgsz=1280 (nicht 640), Gründe siehe Befunde 12.11.2026.
- 12.11.2026 (Jan): Bild-ZIPs (157 GB) auf dem Mac auch nach dem Bau von kodytek-1 vorerst behalten (238 GB frei).
- 11.11.2026: Läufe nur auf Auftrag, ohne Claude, Rechenschritte später in systemd-run --scope mit MemoryMax wie
  holzbalkenscan. Tests importieren kein PyTorch (Test prüft das).

## Datensatz 1: Kodytek et al.
- Kodytek, Bodzas, Bilik: „A large-scale image dataset of wood surface defects for automated vision-based quality
  control processes“, F1000Research 10:581 (v2 2022). Daten: Zenodo 10.5281/zenodo.4694695, CC BY 4.0
  (Namensnennung nötig).
- 20.275 Farbbilder BMP 2800 x 1024, Schnittholz aus einer Sägewerkslinie (Zeilenkamera, Holzart nicht genannt),
  1.992 ohne Fehler. 10 Klassen mit Box und Maske, stark ungleich (Live_knot rund 42.000 Objekte, overgrown 10,
  blue_stain 192).
- Rund 155 GB in 10 ZIPs je etwa 15 GB: Download auf den Mac, nicht auf den Server.
- Ob alle sichtbaren Fehler markiert sind, sagt das Paper nicht. Kaggle-Spiegel (nomihsa965) nicht nutzen (ohne
  Login nicht lesbar, Lizenz und Inhalt unbekannt), Original von Zenodo nehmen.
- Zenodo (nur eine Version, 15.04.2021): 13 Dateien, 156,6 GB. Bouding_Boxes.zip (so geschrieben, 5,0 MB, md5
  9b9e9745bc220188faeb4065e4bcd101), Semantic Maps.zip (207 MB, md5 b06ab6c11b82eb906f64e8bc032cbc66, entpackt
  174 GB, nie ganz entpacken), Semantic Map Specification.txt (430 Byte, md5 045123a74ed25224737ec165328c5bb6),
  Images1–10.zip je 15,3–17,6 GB (Images1 md5 cba808d221d78c46e79958efd4785bca; alle md5 in der Zenodo-API
  https://zenodo.org/api/records/4694695). Bilder entpackt ebenfalls rund 174 GB (BMP 8,6 MB je Bild).
- Zenodo liefert nur etwa 300–400 KB/s und bricht ab: ein Bild-ZIP rund 13 Stunden, alles rund 5 Tage. Download mit
  Wiederholschleife (curl -C -, siehe Download-Stand).

### Box-Format (geprüft 11.11.2026 an allen 20.276 Dateien und der Maske zu 100000000)
- Je Bild <nummer>_anno.txt, je Fehlstelle eine Zeile: Klasse TAB x1 TAB y1 TAB x2 TAB y2, Windows-Zeilenende.
  Werte 0..1 = Pixel geteilt durch Breite 2800 bzw. Höhe 1024; (x1, y1) links oben, (x2, y2) rechts unten
  ausschließlich (Maske 100000000 deckt sich pixelgenau: Box 1231..1412 x 304..1024, Maske 1231–1411 x 304–1023).
- 1.992 leere Dateien (Bilder ohne Fehler), 43.974 Boxen, keine Werte außerhalb 0..1, keine vertauschten Ecken.
- 132 Dateien mit Dezimalkomma (0,902500) statt Punkt: beim Einlesen Komma durch Punkt ersetzen.
- Nicht alle Bilder sind 2800 breit: 155 Dateien passen zu Breiten 2709–2799 (z. B. 100000061: 2799,
  100000062: 2780). Die Masken haben genau diese Breite, und die Boxen sind auf die echte Breite bezogen (an beiden
  Masken pixelgenau geprüft). Für YOLO also unkritisch, die Breite immer aus dem Bild lesen, nie 2800 annehmen.
- 524 Boxen sind in einer Richtung unter 2 px (757 unter 5 px, 926 unter 10 px), z. B. 1 x 1 px; vermutlich
  Klickfehler beim Annotieren. Darunter 6 der 10 overgrown-Boxen. datensatz.py sortiert unter 2 px aus (Jan 12.11.).
- Klassennamen in den Dateien (Boxen / Bilder): Live_Knot 21.224 / 11.912, Dead_Knot 11.985 / 8.350,
  resin 3.455 / 2.624, knot_with_crack 2.276 / 1.835, Crack 2.169 / 1.578, Marrow 1.181 / 1.061,
  Quartzity 1.075 / 847, Knot_missing 503 / 478, Blue_Stain 96 / 77, overgrown 10 / 6. Schreibweise weicht von der
  Specification ab (dort Live_knot, Death_know, Blue_stain, Nummern 1–8, 10, 11 mit Maskenfarben).
- 20.276 Bilder, Box-Dateien und Masken, jede Nummer passt zu genau einem Bild (die 20.275 im Paper sind falsch gezählt).
- Sichtprüfung 12.11.2026 an 11 Bildern aus Images1 (data/rohbilder/, Boxen eingezeichnet in data/pruefung/,
  Skript noch nicht im Repo): Alle Boxen sitzen auf den Fehlstellen, auch bei schmalen Bildern (2799, 2780) und
  Dezimalkomma. Auffällig: schwarzer Hintergrund links und rechts neben dem Brett; senkrechte Nahtstellen mit
  Helligkeitssprung in manchen Bildern (Zeilenkamera); 100000022 („ohne Fehler“) zeigt einen dunklen Streifen
  ähnlich Quartzity ohne Box, also sind wohl nicht alle sichtbaren Merkmale markiert.

### Download-Stand (12.11.2026): vollständig
- Mac: ~/fehlstellenscan/daten/kodytek/ mit zip/ (alle 13 Dateien von Zenodo, 157 GB, alle md5 geprüft),
  bilder/Images1/ bis bilder/Images10/ (20.276 BMP, jedes mit Box-Datei und umgekehrt, abgeglichen mit comm),
  boxen/ (alle Box-Dateien), masken/ (nur 100000000, 100000061, 100000062). Danach 238 GB frei.
  Images1 enthält die Nummern 100–105, 106 zum Teil, 991, 993, 999 (ohne Blue_Stain und overgrown).
- Laden mit Neustart langsamer Verbindungen (im Ordner zip/, je Fenster eine Liste von ZIPs):

      for z in 3 4 5 6; do for i in {1..1000}; do curl -L --fail -C - --speed-limit 1000000 --speed-time 60 -o Images$z.zip "https://zenodo.org/api/records/4694695/files/Images$z.zip/content" && break; sleep 20; done; done

- Tempo: Zenodo begrenzt je Verbindung. Vom Server 2,1 MB/s je Verbindung, 4 gleichzeitig zusammen fast 10 MB/s.
  Auf dem Mac je Verbindung oft nur 0,25–0,35 MB/s, nach einem Neustart der Verbindung (Nacht 12.11.) aber
  3–7 MB/s: langsame Verbindungen früh abbrechen und neu ansetzen lohnt sich. Nicht über den Server umleiten (69 GB frei, Regel: nie den ganzen Datensatz dort).
- Spiegel: Hugging Face iluvvatar/wood_surface_defects (2023, Privatperson, CC BY 4.0), 2,2 GB Parquet, aber Bilder
  als JPEG Qualität 50 neu gespeichert und Boxen selbst ins YOLO-Format umgerechnet (README behauptet „alle
  2800 x 1024“, stimmt nicht). Höchstens für schnelle Vorversuche, nicht als Grundlage.
- Server: data/annotationen/ mit Bouding_Boxes.zip, Specification, Masken 100000000, 100000061, 100000062 (per scp, Jans Okay
  11.11.2026), entpackt nach data/annotationen/boxen/. data/rohbilder/: 11 Probebilder (Jans Okay 12.11.2026):
  100000000, 100000002, 100000005, 100000006, 100000022, 100000033, 100000061, 100000062, 100000069, 100100027,
  99100031 (je Klasse aus Images1 eins, ohne Fehler, schmal, Dezimalkomma).

## Offene Punkte
1. Pakete, Entscheidung Jan (Pillow, numpy und opencv-python-headless auf dem Server sind installiert):
   a) Server, später für Vorhersagen: ultralytics. Zieht torch nach sich (CPU-Fassung rund 1 GB, braucht beim
      Rechnen spürbar RAM).
   b) Mac: erledigt 11.11.2026, siehe Abschnitt Mac.
2. Datensatz Kodytek vollständig auf dem Mac (12.11.2026). Bild-ZIPs (157 GB) bleiben auch nach dem Bau von
   kodytek-1 vorerst (Jan 12.11.2026). Bei Platzmangel erneut fragen; Löschen macht Jan selbst auf dem Mac,
   nur Images*.zip, die kleinen ZIPs (Boxen, Masken, Specification) bleiben.
3. Erstes Training fertig (15.11.2026): Mac ~/fehlstellenscan,
   `yolo detect train data=datensaetze/kodytek-1/data.yaml model=yolo11n.pt epochs=100 imgsz=1280 batch=8
   device=mps name=kodytek1-n1280`, nach Pause bei Epoche 90 per resume fortgesetzt (letzte 10 Epochen
   3,6 h, rund 21 min je Epoche, GPU 9,4 GB). Gewichte Mac runs/detect/kodytek1-n1280/weights/ (best.pt 5,5 MB).
   - Epoche 100 (val): P 0,697, R 0,729, mAP50 0,749, mAP50-95 0,453. Ohne Mosaik kein Sprung mehr
     (Epoche 90: 0,749 / 0,455). Seit Epoche 40 praktisch Plateau: yolo11n ist an seiner Grenze.
   - best.pt auf val: P 0,726, R 0,690, mAP50 0,751, mAP50-95 0,460. Je Klasse (Bilder/Boxen, P, R, mAP50,
     mAP50-95): live_knot 1277/2204 0,83 0,82 0,874 0,45; dead_knot 812/1147 0,84 0,76 0,864 0,49;
     knot_missing 47/48 0,89 0,67 0,854 0,49; knot_with_crack 187/242 0,70 0,84 0,840 0,59; crack 162/215
     0,66 0,71 0,730 0,44; quartzity 110/127 0,64 0,51 0,630 0,40; resin 283/352 0,80 0,71 0,782 0,41;
     marrow 110/117 0,74 0,88 0,874 0,65; blue_stain 5/12 0,43 0,32 0,314 0,22 (nur 12 Boxen, Zufall groß).
     overgrown fehlt in val (gewollt). Inferenz 0,4 ms je Bild auf mps (ohne Nachbearbeitung 4,7 ms).
   - Test-Teil noch unberührt; erst am Ende für das gewählte Modell auswerten.
   - Dateien auf dem Server: data/laeufe/kodytek1-n1280/ (results.csv, args.yaml, Kurven, Matrizen,
     val_batch0-2 labels/pred, best.pt). Optimierer laut args.yaml MuSGD, lr0 0,01, Mosaik 1,0.
   - Verlauf (results.csv): beste Epoche 74 (mAP50 0,752, mAP50-95 0,460). Ab etwa Epoche 40 sinken die
     train-Verluste weiter, val box_loss und cls_loss steigen leicht (1,497 -> 1,537): leichte Überanpassung,
     bei gleichbleibendem mAP. 50-60 Epochen hätten gereicht.
   - Verwechslungsmatrix (Spalten = wahr, Anteil richtig): live_knot 0,91, dead_knot 0,80, knot_missing 0,75,
     knot_with_crack 0,81, crack 0,95, quartzity 0,72, resin 0,87, marrow 0,93, blue_stain 0,92 (11 von 12).
     Hauptverwechslungen: dead_knot als live_knot 16 % (188), live_knot als dead_knot 5 % (120),
     knot_missing als dead_knot 21 % (10), knot_with_crack als live_knot 10 % (25), quartzity als marrow
     20 % (26). Übersehen (Zeile background) nur 1-8 %. Die Hintergrundspalte (z. B. 10.726 live_knot ohne
     Label) ist vermutlich mit sehr niedriger Konfidenzschwelle gezählt (conf in args.yaml leer), also keine
     echte Fehlalarmrate. Das ist nicht geprüft. Der Recall in der Matrix liegt deshalb höher als R 0,69.
   - Sichtprüfung val_batch0 und 1 (32 Bilder, Schwelle der Bilder 0,25): Boxen sitzen fast immer richtig.
     Fehler sind meist live/dead an kleinen Ästen (wenige Pixel, auch am Label schwer zu entscheiden)
     und knot_with_crack auf Ästen, die als live_knot markiert sind, aber einen Riss zeigen könnten. Echte
     Aussetzer sind selten: ein winziger Ast (153200021) und Harz am rechten Brettrand (val_batch0, Zeile 3 rechts) fehlen.
     Schluss: Ein großer Teil der Fehler liegt an der Grenze der Klassen und an Labels, nicht an
     fehlender Erkennung. live/dead bleibt die wichtigste Schwäche (ob die
     Sortierung das braucht, hängt vom Normtext ab, noch nicht geprüft). val_batch2 noch nicht angesehen.
   Nächstes: über größere Modelle entscheiden (yolo11s etwa 3-fach, yolo11m etwa 10-fach Rechenaufwand; Mac oder gemietete
   GPU, Jans Entscheidung).
   Zurückgestellt bis nach
   dem ersten Modell (Jan 12.11.2026, Mittelweg): voller Abgleich Boxen gegen Masken, cleanlab/FiftyOne,
   Blindprüfung einer Stichprobe durch Prof. Böhme.
4. Läufe vergleichen (results.csv und args.yaml lesen) fehlt in auswertung.py noch; gehört zu Phase 3 der Werkbank
   (docs/plan-trainingswerkzeug.md). Fehler je Objekt und Messung am Holz sind gebaut (Abschnitt Auswertung).
5. Austausch Mac und Server festlegen (z. B. rsync oder scp nur für Annotationen, Läufe und Gewichte).
6. Zentrale kennt den Agenten noch nicht (AGENTEN in shared/telegram/logik.py), Bedarf steht in der Haupt-STATUS.md
   Punkt 40. Dienst systemd/fehlstellenscan.service fehlt noch, braucht Jans Okay.
7. Gewerbliche Nutzung (Ausschreibung, Werke): Lizenz ultralytics AGPL-3.0 neu prüfen, bevor ein Prototyp
   weitergegeben wird (Enterprise-Lizenz oder z. B. YOLOX, Apache 2.0). Kodytek CC BY 4.0 gewerblich erlaubt
   mit Namensnennung. Rechte an den Ergebnissen des HNEE-Projekts für eine Bewerbung mit Prof. Böhme bzw. der
   Hochschule klären. Ausschreibungstext der TU fehlt noch (Durchsatz, Abmessungen, Merkmale, Genauigkeit).
8. Segmentierung (Jan 19.11.2026): erstes Seg-Modell fertig und ausgewertet (21.11.2026, Abschnitt „Erstes
   Seg-Modell“). Nächstes: Maße aus den Umrissen (gekippte Box, Ellipse, kleinster Durchmesser) als getestete
   Funktion. Test-Teil weiter unberührt.
9. Stückliste Linearführung (04.12.2026): docs/konstruktion/stueckliste-linearfuehrung.md, echte Angebote vom
   04.12. mit Link. Teil A 455,73 EUR mit Pi bzw. 320,73 EUR mit Laptop und USB-Kamera, Teil B 311,33 EUR; mit
   Laptop passt alles knapp in 700 EUR (Versand teils offen). HQ Camera überall ausverkauft (Reichelt ab
   15.01.2027). Mit dem lieferbaren 6-mm-Objektiv braucht es etwa 300 statt 250 mm Arbeitsabstand. Offen: Holz,
   Versorgung 4,5-V-Laser und 12-V-Hubmagnet, Kugellager der V-Rollen.
10. Simulation Ebene 1 (Jan 05.12.2026, „speedmode“): simulation/ (optik.py Sichtfeld, Schärfe, Tiefe je Pixel;
   balken.py Balken mit Krümmung, Verdrehung, Baumkante; lichtschnitt.py Laserlinie abbilden, verrauschen,
   zurückrechnen, auswerten; lauf.py schreibt docs/simulation-ebene1.md), Tests tests/test_simulation.py. Nur numpy.
   Lauf: `systemd-run --user --scope -p MemoryMax=1500M .venv/bin/python -m simulation.lauf` (rund 5 min).
   Befunde für Henris Linearführung: 2028x1520 mit 40/s ist der passende Modus (Querschnitt alle 1,25 mm bei
   50 mm/s); 1332x990 mit 120/s sieht die 240er Seite nicht ganz; Zufallsrauschen ist für Krümmung/Verdrehung
   nach Norm kein Problem, begrenzen werden systematische Fehler (Ebene 2); beim Drehen eines 240x180-Balkens an
   einem hinteren Anschlag springt die Seite 60 mm und fällt aus der Schärfe (f/4). Annahmen: Laser 30°, f/4,
   Linienrauschen 0,3 px blau / 1 px rot, ideale Kalibrierung.
   Ebene 2 (05.12.2026): simulation/mechanik.py (Schiene aus 1-m-Profilen mit Stößen, Holzunterbau-Verzug,
   Durchbiegung unter dem Kopf, Rollenspiel mit Hebel, Ausleger-Schwingung durch den Schrittmotor, Weggeber
   Schritte/Messrad, Durchbiegung des Balkens), Kopflage in lichtschnitt.scanne (stoerung), Referenzfahrt
   (lage_je_stand, korrigiere). lauf_ebene2.py schreibt docs/simulation-ebene2.md (rund 3 min), Tests
   tests/test_simulation_mechanik.py. Befunde: Unterbau-Verzug dominiert (2 mm -> 1 mm Krümmungsfehler), Referenzfahrt
   mit geradem Prüfbalken nimmt ihn heraus; Rollenspiel ab 0,1° nicht korrigierbar; Ausleger-Resonanz bei rund
   54 mm/s (30 oder 80 mm/s fahren); Messrad nur kalibriert (sonst 6 mm am Ende), Schritte zählen 0,5 mm. Alle
   Mechanikwerte geschätzt.
   Ebene 3 (05.12.2026): simulation/gesamt.py (vier Durchgänge mit Drehfehlern von Hand, Auswertung nur aus den
   Laserpunkten: Kanten über Tiefensprung, Baumkanten, Ausrichtung längs an den Balkenenden, Breite/Höhe,
   Baumkante je Ecke, Volumen, Krümmung in beiden Richtungen, Verdrehung), balken.py jetzt mit vier Seiten und
   Ecken (baumkanten, krummung_p, drehung_lage, versatz_*). lauf_ebene3.py schreibt docs/simulation-ebene3.md
   (einige Minuten), Tests tests/test_simulation_gesamt.py. Offen: Stirnflächen/schräge Enden, Oberflächenfehler,
   Anschluss an aufnahme/form.py (3D-Ansicht), Schatten an Rissen, Anfahren/Bremsen.
   3D-Modell (05.12.2026, Jan „mit den Originalteilen, die wir kaufen wollen“, dann „bau das mit bd warehouse“):
   simulation/modell.py, OpenBuilds-Teile aus bd_warehouse 0.4.0 (neu in requirements.txt, Jans Okay 05.12.):
   VSlotLinearRail 2040, CBeamGantryPlate (77 x 77 x 6), XtremeSolidVWheel (Maß wie Dual-V, Form nicht exakt),
   StepperMotor Nema17 40, LBracket. Kamera, Objektiv, Laser, Montageplatten nach Shopmaßen. Dazu der simulierte
   Balken, die Oberseite nach Messfehler eingefärbt (nach Referenzfahrt, Spiel 0,1°: Querstreifen = Rollenspiel).
   Schwarzer Hintergrund (Jan: Modelle sind auf Oberflächen vor Schwarz trainiert): Balken auf zwei schwarzen
   Leisten (40) auf matt schwarzer Platte; hintergrund_mass rechnet die Platte aus dem Sichtfeld, kamerabild und
   anteil_fremd prüfen je Kamerastand, dass nur Holz und Schwarz im Bild sind. Befunde: Platte mindestens 648 breit
   und je Ende 248 länger als der Balken (bei 240er Maß senkrecht, Kamera 300 über der Oberseite); halbe
   Siebdruckplatte 2500 x 625 reicht bis 2 m Balken; Böcke der Schiene müssen außerhalb der Platte stehen
   (Schiene 300 neben dem Balken); viertes Profil: Säule 396 + Ausleger 330 + Längsstück 272 = 998 mm, sehr knapp.
   Platte matt streichen (Siebdruck glänzt). Erzeugen: `systemd-run --user --scope -p MemoryMax=2500M
   .venv/bin/python -m simulation.modell` (auf dem Server) -> docs/simulation-modell/ (GLB, USDZ, vier Bilder).
   Tests tests/test_simulation_modell.py.
   Blender (05.12.2026, Jan „in blender packen, auch die Bewegung bzw. Steuerung simulieren, Balken aus der
   Galerie“, Blender auf Jans Mac): simulation/steuerung.py = Ablauf als Befehle wie später am Pi (Referenzfahrt
   zweistufig, je Seite Eilgang zum Anfang, Laser+Kamera an, Scan 30 mm/s, aus, zurück, Drehen von Hand 20 s),
   ausfuehren() mit Trapezrampen und den Prüfungen der echten Steuerung (Referenz zuerst, Endschalter,
   Schrittfrequenz, Drehen nur mit Laser aus), keyframes() für Blender. simulation/blender_export.py schreibt nach
   data/blender/<Balken>/ (nicht im Repo): fest.glb, schlitten.glb (Schlitten bei x = 0), bilder/ (Seitenkacheln
   der Galerie), szene.json, blender_szene.py. Ohne Argument der erste Galerie-Balken mit vier brauchbaren Seiten
   (koerper.json ohne „grund“): auf dem Server nur B006 (2023 x 203 x 80; B004/B007/B008 haben verworfene Seiten,
   B009 ff. ohne Körper auf dem Server). Am Mac: `Blender --python blender_szene.py` baut die Szene (Laserlinie
   per Material an der geneigten Laserebene, HQ-Kamera mit echten Maßen, Marker je Abschnitt) und speichert
   scanner_B006.blend. Ergebnis B006: 7,2 min je Balken (Scan 4,6, Drehen 1,0), 11.036 Bilder, alle 0,75 mm.
   Kamera bleibt auf fester Höhe: liegt die schmale Seite (80) oben, ist sie 123 mm weiter weg (423 statt 300),
   die Laserlinie trifft 71 mm früher (Scanbereich verschoben). In Blender 5.3 am Mac geprüft. Dazu
   blender_halle.py (Halle Spandau um den Aufbau), blender_render.py (ohne Oberfläche: `Blender -b scanner_B006.blend
   --python blender_render.py -- probe|kamera|aussen|alle`, EEVEE, nach render/: Probebilder, kamera.mp4 6-fach,
   aussen.mp4 12-fach schneller; echtes Tempo 30 mm/s Scan, 150 mm/s Eilgang). Laserfächer nur von außen sichtbar.
   Licht und Aussteifung (Jan 05.12.2026, Vorschlag, nicht in Henris Stückliste): zwei LED-Leisten 300 mm neben der
   Kamera (Befehl Licht in steuerung.py, an mit Laser und Kamera, Drehen nur mit Licht aus), Säule 4040, Gantry-Platte
   XLarge, Streben 2020; Bedarf und offene Frage LED gegen Laserlinie (im Wechsel je Bild oder zwei Durchgänge, Jan
   entscheidet) in docs/simulation-ebene2.md. Torsion der Säule und Gelenke nicht gerechnet: Ausschwingmessung am
   Aufbau. Am Mac gesteuert über die Python-Konsole von Blender (im Hintergrund reagiert sie nicht, Vollbild nötig).
   Tests tests/test_simulation_steuerung.py, tests/test_simulation_modell.py.
   Offen (06.12.2026, Übergabe): modell.py ist auf Variante 3 „Fachwerk“ umgebaut, aber NICHT committet (Jan
   fand die Galgen-Variante mit Säule 4040 „katastrophal unstabil“): zwei Säulen 2040 auf der Gantry-Platte XLarge,
   Ausleger zwischen ihnen, je Säule Strebe 2020 unten schräg und oben waagerecht zum Knoten bei y = -70, Kreuz
   zwischen den Säulen, LED-Hänger direkt am Ausleger (Ausleger reicht dafür bis y = led_y + 20); Test angepasst,
   Tests und ruff grün. Offene Frage an Jan: LED-Leisten quer (in y) vor und hinter der Kamera (x etwa ±150),
   Ausleger wieder kurz, Nachteil Licht längs der Faser (Risse schwächer); Vorschlag quer plus Testbild mit Riss.
   Danach: Bild zeigen (modell.main nach Scratchpad), erst nach Jans Freigabe exportieren und am Mac rendern
   (die Videos in data/blender/B006/render/ zeigen noch die Galgen-Variante), Abschnitt Steifigkeit in
   docs/simulation-ebene2.md (nennt noch 4040, 1238 mm 2020) und diesen Abschnitt nachziehen, Sammel-Commit.

## Gelernte Regeln
- 19.11.2026: Rüdiger schreibt in der Gruppe im Stil der Gruppe: Du, locker, kurz, ohne Floskeln, fachlich genau (Anlass: Jan „so wie wir im Stil“).
- 19.11.2026: Mail-Entwürfe aus der Gruppe zeigt Rüdiger dort genau wie in der Zentrale; alle in der Gruppe können per Antwort ändern, freigeben nur Jan, auch per Knopf in der Gruppe (Anlass: Jan „mail entwurf soll aber in der gruppe sein“, „so dass andere änderungen machen können. freigeben nur ich“).
- 21.11.2026: Rüdiger hält Gruppen-Texte wirklich kurz, lieber Bilder als lange Erklärung (Anlass: Jan „der letzte text war aber zu lang von ihm“).
- 21.11.2026: Beispielbilder des Modells für die Gruppe nur mit Masken, keine Bounding Boxen (Anlass: Jan „die bounding boxes wollen wir nicht mehr sehen. nur die masken“).
- 19.11.2026: Rüdiger bleibt bei der Frage: keine ungefragten Verweise auf andere Verfahren, Teilprojekte oder Personen, keine internen Ordner- oder Dateinamen (Anlass: Jan „der Verweis zu Felix müsste nicht sein“).
- 24.11.2026: Jan will die Materie beim Arbeiten verstehen (5-6 h je Woche, kaum Python): Bei jedem Schritt an Daten und Training kurz erklären, was er da tut und warum (Anlass: Jan „bei jedem schritt auch nochmal besser zu verstehen was ich da überhaupt mache“).
