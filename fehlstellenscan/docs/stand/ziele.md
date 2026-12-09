# Ziele, Wettbewerb, Ideen

Aus STATUS.md ausgelagert (09.12.2026), Text unverändert. Aktueller Stand und offene Punkte: ../../STATUS.md.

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
