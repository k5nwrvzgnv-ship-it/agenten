# Industriekamera und kontrolliertes Licht: Bringt das schon fürs Training etwas?

Stand 01.12.2026, Recherche von Claude für Jan (Frage vom 01.12.2026). Ergänzt docs/recherche-hardware-training.md
(20.11.2026), die den direkten Vergleich iPhone gegen Industriekamera offen gelassen hatte. Kennzeichnung:
**[belegt]** mit Quelle, **[Rechnung]** aus eigenen Zahlen gerechnet, **[Schätzung]** ohne Quelle,
**[Bewertung]** Urteil von Claude. Für Holz gibt es keine Studie, die iPhone und Industriekamera direkt vergleicht;
die Größenordnungen stammen aus anderen Fächern.

## Frage
Bringt eine Industriekamera gegenüber dem iPhone 16 mit eigener App (Belichtung, Weißabgleich und Fokus fest)
schon für das Training etwas, nicht erst für das Endprodukt? Gleiches für das Licht. Sind Kamera und Licht schon
beim Training wichtig?

## Kurzantwort
- **Licht: ja, schon jetzt wichtig, wichtiger als die Kamera [Bewertung].** Die Richtung des Lichts bestimmt, wie ein
  Riss im Bild aussieht (diffus: dunkle Linie über Farbe; Streiflicht: Schatten über Relief). Helligkeit allein ist
  harmlos, sie lässt sich augmentieren. Die Lichtgeometrie des Endprodukts sollte vor der großen Datensammlung
  entschieden werden.
- **Kamera: Für Klassen, Labelrichtlinie und Vortraining reicht das iPhone. Für das Endmodell müssen die meisten
  Bilder mit der Endkamera entstehen [Bewertung].** Ein Gerätewechsel kann die Erkennungsleistung etwa halbieren
  [belegt, aus der Pathologie], er kann aber auch fast nichts kosten (mAP 0,86 zu 0,83 bei großen Produkten im
  Handel [belegt]). Das Ausmaß hängt von der Aufgabe ab; feine, kontrastarme Risse sind vermutlich empfindlich
  [Bewertung]. Eine Industriekamera lernt nicht grundsätzlich besser, sie liefert aber unverarbeitete Bilder, die
  über Jahre gleich bleiben.
- **Jetzt kaufen lohnt nicht.** Engpass sind gelabelte Fotos (22 bestätigt, 384 warten), nicht der Sensor
  (docs/ergebnis-training-30-11.md). Erst ein billiger Versuch an den eigenen Balken (unten), dann entscheiden.

## Ausgangslage im Projekt
- Aufnahme: Fotobox 60 x 60 x 60 cm, schwarz, iPhone 16 (nicht Pro) oben, Hauptkamera, eigene App Neurolign (Belichtung und
  Weißabgleich gesperrt, Fokus je Seite), Fotos als HEIC, seit 25.11.2026 mit 48 MP (STATUS.md, Fotobox-Aufnahme).
- Gemessen 25.11.2026: Bei 12 MP hält das iPhone die eingestellte Belichtung (1/41 s, ISO 32 bei eingestellt 1/41 s,
  ISO 33), bei 48 MP nicht (1/73 und 1/65 s, ISO 50), Schwankung etwa 12 % (STATUS.md).
- Maßstab: 7,74 px/mm bei 39 cm Abstand mit 12 MP, gemessen an B002 (STATUS.md). Daraus Bildfeld lange Seite
  4032 / 7,74 ≈ 52 cm, mit 48 MP etwa 15,5 px/mm **[Rechnung]**. Gilt nur bei 39 cm Abstand; die Maßhaltigkeit
  ist noch offen (Abweichung 2 bis 4 %, STATUS.md).
- Licht: LED-Licht in der Box, diffus. Kein Streiflicht.
- Ergebnis 30.11.2026: Risse sind die schwächste große Klasse (Recall 0,2 bis 0,5 je nach Lauf). Kodytek-Vorwissen
  (Zeilenkamera, Industrielicht, Schnittholz) hilft bei Ästen, bei Rissen nicht (docs/ergebnis-training-30-11.md).
  Das kann an den fremden Aufnahmebedingungen liegen **[Bewertung]**; das Ergebnisdokument nennt als Grund aber
  eine andere Label-Definition („Kodytek kennt Risse nicht als dünne Linien“). Beides lässt sich hier nicht trennen.

## Wie stark schadet ein Wechsel von Gerät oder Aufnahmebedingungen?

| Befund | Zahl | Quelle |
|---|---|---|
| Mitosen-Erkennung (RetinaNet), gleiche Tumorart und Färbung, andere Fälle je Scanner | F1 0,683 im selben Scanner, im Mittel 0,33 bis 0,36 auf einem anderen (Paper uneinheitlich: 0,325 im Abstract, 0,359 im Text), je Scannerpaar 0,14 bis 0,57 | [Aubreville 2021] **[belegt]** |
| Produkterkennung im Handel (Faster R-CNN), trainiert auf Industriekamera, geprüft auf Smartphone, gleiche Produkte | mAP 0,86 gegen 0,83 | [Retail 2019] **[belegt, Gegenbeleg]** |
| Pflanzenkrankheiten, Labor-Aufnahmen gegen Bilder aus anderen Quellen | 99,35 % gegen 31,4 % Genauigkeit | [Mohanty 2016] **[belegt]** |
| Hautkrebs, Dermatoskop- gegen Smartphone-Bilder, verschiedene Patientengruppen (165 gegen 198), kein Übertragungstest | Sensitivität 95,3 % gegen 75,3 % | [Springer 2021] **[belegt, schwächster Beleg]** |
| Holzrisse (YOLOv8s), anderes Holz (Esche zu Bubinga) | mAP50 0,922 zu 0,885, Recall 0,881 zu 0,830 | [TDDC-YOLO 2026] **[belegt]** |
| Holzrisse, hell gegen dunkel im selben Aufbau (nur Helligkeit, nicht Lichtrichtung) | mAP50 höchstens etwa 0,01 weniger, bei mAP50:95 mehr; nicht sauber gegen eine Basis gemessen | [TDDC-YOLO 2026] **[belegt, schwach]** |
| Holzrisse, Gauß-Rauschen bis 10 dB | mAP50 0,915 zu 0,871 | [TDDC-YOLO 2026] **[belegt]** |
| Bildfehler allgemein (Klassifikation) | Unschärfe und Rauschen schaden am meisten, JPEG und Kontrast wenig | [Dodge & Karam 2016] **[belegt]** |

Lesart **[Bewertung]**:
- Helligkeit, Holzart und leichtes Rauschen kosten wenige Prozent.
- Ein anderes Aufnahmegerät mit eigener Bildverarbeitung kann die Leistung halbieren, muss aber nicht: Bei großen,
  farbigen Produkten kostete der Wechsel Industriekamera zu Smartphone nur 3 Punkte mAP. Das Pathologie-Beispiel
  ist eine saubere Messung, aber mit verschiedenen Fällen je Gerät. Feine, kontrastarme Strukturen wie Risse sind
  vermutlich empfindlicher als große Objekte.
- Der Abfall lässt sich verkleinern. Vortraining auf Dermatoskopbildern plus Feintuning mit 30 % der Klinikdaten
  hob die Klinik-Genauigkeit von 22 % auf 75 % (volles Klinik-Training: 81 %); dafür fiel die Dermatoskop-Genauigkeit
  von 84 % auf 66 %, und auf einem zweiten Klinik-Datensatz blieb sie bei 18 % [Dermatologie 2025] **[belegt]**.
  Feintuning mit wenigen Zielbildern ist ein etabliertes Verfahren, mit Überanpassung als bekanntem Risiko
  [Wang 2019] **[nicht selbst geprüft, Seite gesperrt]**. Im MIDOG-Wettbewerb ging es genau um Scanner-Robustheit,
  die Siegerlösung erreichte F1 0,748 [MIDOG]; welche Methoden den Ausschlag gaben, ist hier nicht geprüft.
  **Wie viele Zielbilder bei Holz reichen, ist nirgends belegt.**

## Was das iPhone mit dem Bild macht (auch bei festen Werten)
- ProRAW gibt es nur auf Pro-Modellen [Apple ProRAW] **[belegt]**. Für Jans iPhone 16 bleiben also 48 MP als HEIC
  oder RAW in der 12-MP-Klasse. Echtes Bayer-RAW liefert das iPhone fremden Apps nur gebinnt (12-MP-Klasse); 48 MP
  gibt es für fremde Apps nur als ProRAW (Pro-Modelle), und das ist laut Entwicklerforum schon entmosaikt,
  linearisiert und kann mehrere Aufnahmen verrechnen [Apple-Forum Quad Bayer], [Apple Community]
  **[belegt, Forenquellen, nicht von Apple bestätigt]**. Ob das iPhone 16 ohne Pro fremden Apps Bayer-RAW anbietet,
  ist nicht belegt und am Gerät zu prüfen (availableRawPhotoPixelFormatTypes).
- Ob Rauschunterdrückung und Schärfung im Bayer-RAW ganz aus sind, ist nicht belegt [Apple-Forum Bayer RAW]. Apple
  hat dort im Okt. 2026 die eigene Aussage zurückgenommen, Bayer-RAW verhalte sich belichtungsproportional
  ("The documentation doesn't support that").
- Auch die Entwicklung von RAW-Dateien ändert sich mit iOS- und macOS-Versionen: Für iOS 27 wird ein neues
  Entrauschen und Entmosaiken per maschinellem Lernen in Core Image gemeldet [Digital Camera World]
  **[belegt, Pressebericht; betrifft die RAW-Entwicklung, nicht nachweislich die HEIC-Aufnahme]**. Ein einzelner
  Entwickler meldet schlechtere Modellwerte nach iOS 14 und vermutet geänderte Kamerabilder, ohne Antwort, Ursache
  ungeklärt [Apple-Forum iOS 14] **[Einzelfall, unbestätigt]**.
- Folge **[Bewertung]**: Auch mit gesperrter Belichtung sind iPhone-Bilder ein Produkt aus Sensor und Software, die
  sich mit Updates ändern kann. Ein Update mitten in der Datensammlung könnte den eigenen Datensatz in zwei
  Domänen teilen. RAW-Dateien darum mit einem fest versionierten Decoder entwickeln, nicht mit Apples Core Image.
- Vermutung, nicht belegt: Die Schärfung erzeugt Säume an Maserkanten, die wie feine Risse aussehen können.

## Was eine Industriekamera fürs Training bringt
1. **Unverarbeitete, gleichbleibende Pixel.** Rohdaten ohne Schärfung, Rauschunterdrückung und örtliche
   Kontrastregelung, feste Belichtung auf die Mikrosekunde, keine Updates, die das Bild ändern **[Bewertung]**.
2. **Festes Objektiv.** Brennweite und Blende frei wählbar und arretierbar; Verzeichnung selbst kalibrierbar statt
   unbekannter Softwarekorrektur. Wichtig für Messungen in mm (docs/messprotokoll-27-11.md) **[Bewertung]**.
3. **Gleiche Domäne wie das Endprodukt**, wenn es dieselbe Kamera ist. Das ist der eigentliche Gewinn: Bilder, die
   jetzt damit entstehen, zählen später voll **[Bewertung]**.
4. Trigger und Blitz: erst im Durchlauf wichtig, nicht beim Training am stehenden Balken.

Was sie **nicht** bringt: mehr Pixel. Rechnung für das Bildfeld der Box (lange Seite etwa 52 cm) **[Rechnung]**:

| Kamera | Pixel lange Seite | px/mm bei 52 cm | Preis |
|---|---|---|---|
| iPhone 16, 48 MP HEIC | 8064 | 15,5 | vorhanden |
| iPhone 16, 12 MP (HEIC, Bayer-RAW falls verfügbar) | 4032 | 7,7 | vorhanden |
| Basler ace 2 5 MP (a2A2448-23gcBAS / -23gcPRO) | 2448 | 4,7 | BAS 639 EUR, PRO 759 EUR netto [Basler ace 2 5 MP] |
| Basler ace 2 R 24 MP (a2A5328-15ucPRO) | 5328 | 10,2 | 2.419 EUR netto [Basler ace 2 R 24 MP] |

Preise nur über Suchtreffer des Basler-Shops bestätigt, die Shopseiten blockieren den Abruf; vor einem Kauf prüfen.

- Zielauflösung laut Recherche vom 20.11.2026: 0,1 bis 0,15 mm/px, also etwa 7 bis 10 px/mm **[Schätzung dort]**.
  Kodytek: 16,7 px/mm quer.
- Eine 5-MP-Kamera reicht nur mit kleinerem Bildfeld: etwa 25 x 20,5 cm statt 52 x 39 cm, dann etwa 10 px/mm
  **[Rechnung]**. Die Fläche je Foto sinkt auf etwa ein Viertel. Doppelt so viele Fotos genügen nur, wenn die
  Balkenfläche quer höchstens etwa 20 cm breit ist; sonst sind es zwei Bahnen und etwa viermal so viele Fotos.
- Die 48 MP des iPhone sind zum Teil hochgerechnet (Quad-Bayer-Sensor) **[Bewertung]**. Dass 12-MP-RAW etwa gleich
  viel Detail zeigt wie 48-MP-ProRAW, berichten Nutzer laut Suchergebnis; die Quelle war nicht abrufbar
  **[unbestätigt]**.
- Objektiv für den 24-MP-Sensor (1,2 Zoll, C-Mount): 400 bis 900 EUR **[Schätzung, nicht geprüft]**.
- Anschluss am Mac: Basler bietet pylon auch für macOS an; ob USB3 und GigE dort mit dem nötigen Funktionsumfang
  laufen, ist **nicht geprüft**. Die Recherche vom 20.11. hält GigE unter macOS für schlecht unterstützt.

## Licht: Was es fürs Training bedeutet
- **Diffuses Licht zeigt Farbe, Streiflicht zeigt Relief.** Feine Risse haben auf Holz wenig Kontrast zur Maserung.
  Streiflicht macht Risse über Schatten sichtbar ("raking light ... cracks and checks through shadow contrast")
  [Qualitas] **[belegt, nur eine Herstellerquelle]**.
- **Gegenhinweis:** Ein Leitfaden von Teledyne DALSA empfiehlt flaches Licht für erhabene Fehler und diffuses Licht
  für flache Fehler; Holz und Risse unter Streiflicht behandelt er nicht [Quality Magazine Risse] **[belegt, schwach]**.
- **Gerichtetes Licht schlägt diffuses bei Rissen, belegt an Beton:** Risssegmentierung mit gerichtetem Licht
  Trefferquote +10 %, IoU +12 %, F1 +10 %, bei Rissbreiten 0,07 bis 0,4 mm; klassische Bildverarbeitung, kein Deep
  Learning [Dow 2025] **[belegt]**. Eine Holzstudie zu diffusem gegen Streiflicht mit Deep Learning wurde nicht gefunden.
- **Mehrere Lichtrichtungen helfen bei Rissen.** Bei geschliffenen Stahlknüppeln (vier Lichtquellen, Photometric
  Stereo) stieg die Trefferquote im Labor von 19,07 auf 40,55 und bei der Prüfung vor Ort an neuen, großen
  Werkstücken von 11,50 auf 26,83 [Electronics 2022] **[belegt]**. Die Vergleichsbasis ist der Mittelwert der vier
  Bilder, also nahezu diffuses Licht wie in unserer Box. Die absolute Trefferquote vor Ort bleibt mit 27 % niedrig.
  Dass der Zugewinn je weiterer Lichtquelle stark abnimmt, ist dort eine Literaturangabe zur Normalenschätzung,
  nicht gemessen. Bei Holz machte Photometric Stereo feine Eindrücke sichtbar, die im normalen Bild in der Maserung
  untergehen [Sirris] **[belegt, ohne Zahlen, ein Testteil]**.
- **Helligkeit allein** (nicht Lichtrichtung) kostet bei Holz-YOLO wenig mAP50, aber mehr bei enger Lage
  (mAP50:95): "photometric variation mainly challenges tight localization of thin cracks rather than coarse
  detection" [TDDC-YOLO 2026] **[belegt]**. Über diffuses gegen Streiflicht sagt das nichts.
- **In Vision-Projekten ist Licht der heikelste Teil.** Es verursacht die meisten Verzögerungen und kostet oft mehr
  als Kamera und Objektiv [NI/Advanced Illumination], [Quality Magazine Licht] **[belegt, Fachpresse]**.
- Folge für uns **[Bewertung]**: Die Box liefert konstantes, aber diffuses Licht. Risse sind unsere schwächste Klasse.
  Bekommt das Endprodukt Streiflicht, gilt das unter diffusem Licht Gelernte dort nur bedingt. Helligkeit und Farbe
  sind gelöst, offen ist die Richtung.

## Empfehlung mit Kosten
1. **Jetzt, unter 50 EUR:** Streiflicht in der Box nachrüsten und den Lichtversuch unten machen. LED-Streifen
   CRI 95+, Tageslichtweiß, 12 V, 5 m: etwa 26 EUR laut Suchtreffer [eBay CRI95] **[unbestätigt, Seite nicht
   abrufbar]**; Alu-Profil mit Diffusor 10 bis 25 EUR **[Schätzung]**. Für 1 m reicht ein kleines 12-V-Netzteil;
   die ganze Rolle braucht 4 bis 5 A (etwa 60 W). Eine Powerbank geht nur mit 12-V-Ausgang und kurzem Stück.
2. **Jetzt, ohne Kosten:** Während der Datensammlung kein iOS-Update einspielen, die iOS-Version je Foto in
   balken.json speichern. Am iPhone prüfen, ob die App Bayer-RAW (DNG, 12-MP-Klasse) bekommt, und es dann als zweite
   Aufnahmeart testen (Versuch B), weil es näher an einer Industriekamera liegt. Die Entscheidung für 48 MP vom
   25.11.2026 bleibt, bis der Versuch etwas anderes zeigt.
3. **Nach dem Versuch, wenn die Lichtgeometrie steht:** Industriekamera als Zielkamera anschaffen, nicht als
   Ersatz fürs Labeln. Sinnvoll im Maßstab der Box ist die 24-MP-Klasse: 2.419 EUR netto plus Objektiv
   400 bis 900 EUR **[Schätzung]**, zusammen etwa 2.800 bis 3.300 EUR netto. Die 5-MP-Klasse (639 bzw. 759 EUR
   netto plus Objektiv 200 bis 400 EUR **[Schätzung aus der Recherche vom 20.11.]**) nur mit etwa halb so langem
   Bildfeld.
   Vorher eine Leihkamera bei einem Händler oder an der HNEE anfragen **[Annahme: Leihgeräte gibt es, nicht geprüft]**.
4. **Endmodell:** gemischt trainieren, Schwerpunkt Bilder der Endkamera, iPhone-Daten als Vortraining und Zusatz.
5. **Einschränkung:** Wird das Endprodukt eine Zeilenkamera (Empfehlung vom 20.11.2026 für den Kappscanner), ist auch
   eine Flächen-Industriekamera nicht exakt die Zieldomäne. Zeilenbilder entstehen mit Lichtlinie und in Bewegung.
   Dann lohnt die Flächenkamera vor allem für den Altholz-Demonstrator.

## Versuch an den eigenen Balken
Ziel: mit eigenen Zahlen statt Literatur entscheiden, ob Licht und Kamera fürs Training zählen. Kein neues Training
nötig für die erste Antwort, nur die vorhandenen Modelle und Labels.

### Versuch A: Licht (sofort, unter 50 EUR)
- Aufbau: Box wie heute. Eine LED-Leiste flach an einer offenen Seite, etwa 10 bis 20 Grad über der Balkenfläche,
  quer zur Faser leuchtend. Wenn möglich eine zweite gegenüber.
- Auswahl: 2 Balken, die nicht im Training waren, 10 bis 15 Stellen mit Rissen, dazu einige mit Ästen und Löchern.
- Je Stelle drei Fotos, iPhone und Balken unverändert: (1) diffus wie bisher, (2) nur Streiflicht links,
  (3) nur Streiflicht rechts. Belichtung je Lichtart einmal einmessen und dann sperren.
- Auswertung:
  1. Ein Mensch labelt Risse auf dem diffusen und auf dem Streiflichtbild getrennt (ohne das andere zu sehen).
     Zahl und Länge der gefundenen Risse vergleichen: Sieht der Mensch unter Streiflicht mehr?
  2. Das beste vorhandene Modell (Nachtlauf 30.11.) auf allen drei Varianten laufen lassen: Recall und Precision
     für Risse je Lichtart. Das zeigt die Größe des Lichtwechsels für ein Modell, das nur diffus gelernt hat.
  3. Kontrast messen (numpy, ohne Training): mittlere Helligkeit in der Rissmaske gegen einen Ring von 2 mm darum,
     je Lichtart.
- Entscheidung **[eigene Schwelle, Vorschlag]**: Findet der Mensch unter Streiflicht deutlich mehr Risse (etwa ein
  Viertel mehr) oder fällt der Modell-Recall beim Lichtwechsel um mehr als ein Fünftel, dann Lichtgeometrie des
  Endprodukts jetzt festlegen und alle weiteren Trainingsbilder damit machen, gern diffus plus Streiflicht als Paar.
- Aufwand: Aufbau 1 Stunde, Aufnahme 1 Stunde, Labeln 2 bis 3 Stunden, Auswertung wenige Minuten **[Schätzung]**.

### Versuch B: iPhone-Verarbeitung (ohne Kosten, braucht eine App-Änderung)
- Dieselben Stellen zusätzlich als 12-MP-Bayer-RAW (DNG) aufnehmen. Die App müsste dafür Bayer-RAW über
  AVCapturePhotoOutput anbieten, nur Hauptkamera, ohne Zoom. Erst prüfen, ob das iPhone 16 (nicht Pro) fremden Apps
  Bayer-RAW anbietet; wenn nicht, entfällt der RAW-Teil und es bleibt 48 MP gegen 12 MP HEIC.
- Vergleich: 48 MP HEIC gegen 12 MP HEIC gegen 12 MP RAW, mit demselben Modell auf denselben Stellen, und die
  Stabilität der Belichtung (EXIF) über eine Serie von 20 Fotos.
- RAW-Dateien auf dem Server mit einem fest versionierten Decoder entwickeln (nicht Core Image), sonst ändert ein
  Update die Bilder nachträglich.
- Zeigt, wie viel allein die Bildverarbeitung des iPhone ausmacht. Fällt der Recall zwischen HEIC und RAW deutlich,
  ist auch beim Wechsel zur Industriekamera ein großer Abfall zu erwarten **[Bewertung]**.

### Versuch C: Industriekamera (erst mit Leih- oder Kaufgerät)
- Dieselben Stellen mit Industriekamera in der Box, gleiches Bildfeld, gleiches Licht.
- Modell, das nur auf iPhone-Bildern gelernt hat, auf den Industriebildern prüfen. Dann mit 20, 50 und 100
  Industriebildern feintunen und erneut prüfen. Das ergibt die eigene Kurve "wie viele Zielbilder holen den
  Abfall auf". Diese Zahl liefert keine Quelle.

## Annahmen und offene Punkte
- Keine Quelle vergleicht iPhone und Industriekamera an Holz. Die Abfall-Zahlen stammen aus Pathologie,
  Pflanzenbildern, Dermatologie und Handel und sind nur Größenordnungen; sie reichen von fast nichts bis halbiert.
- Gegenprüfung (01.12.2026, frischer Kontext): Zahlen gegen die Quellen geprüft, Fehler korrigiert. Nicht abrufbar
  waren: Basler-Shopseiten (Preise nur aus Suchtreffern), eBay-Angebot, Apple Community, MIDOG-Volltext, Wang 2019.
- Wie sich die iPhone-Bildverarbeitung bei gesperrter Belichtung genau verhält, ist nur aus Entwicklerforen bekannt.
- Preise: Basler-Listenpreise netto, Datum nicht angegeben; vor einem Kauf aktuell prüfen. Objektivpreise geschätzt.
- Ob das Endprodukt Flächen- oder Zeilenkamera bekommt, ist nicht entschieden. Davon hängt ab, wie viel eine
  Flächen-Industriekamera fürs Training wirklich bringt.

## Quellen (abgerufen 01.12.2026)
Gerätewechsel und Domain Shift:
- [Aubreville 2021] Quantifying the Scanner-Induced Domain Gap in Mitosis Detection: https://arxiv.org/abs/2103.16515
- [MIDOG] Mitosis domain generalization, MIDOG-Challenge: https://pubmed.ncbi.nlm.nih.gov/36463832/
- [Mohanty 2016] Using Deep Learning for Image-Based Plant Disease Detection: https://arxiv.org/pdf/1604.03169.pdf
- [Springer 2021] Non-melanoma skin cancer diagnosis, dermoscopic vs smartphone images: https://link.springer.com/article/10.1007/s00432-021-03809-x
- [Dermatologie 2025] Lücke Dermatoskop gegen Klinikbilder: https://arxiv.org/html/2501.08962v1
- [Wang 2019] Few-shot Adaptive Faster R-CNN: https://openaccess.thecvf.com/content_CVPR_2019/papers/Wang_Few-Shot_Adaptive_Faster_R-CNN_CVPR_2019_paper.pdf
- [Dodge & Karam 2016] Understanding How Image Quality Affects Deep Neural Networks: https://arxiv.org/abs/1604.04004
- [Retail 2019] Faster R-CNN, Industriekamera gegen Smartphone (Abschnitt 4.2, Tabelle 1): https://arxiv.org/pdf/1904.09781

Holz und Licht:
- [TDDC-YOLO 2026] Sci Rep 16:23935, doi 10.1038/s41598-026-53507-2: https://pmc.ncbi.nlm.nih.gov/articles/PMC13434790/
- [Electronics 2022] Industry-Fit AI Usage for Crack Detection in Ground Steel: https://doi.org/10.3390/electronics11172643
- [Sirris] How light finds defects in wood without AI: https://www.sirris.be/en/inspiration/how-detect-wood-defects-without-ai
- [Qualitas] Wood Plank Measurement & Defect Inspection: https://qualitastech.com/app-notes/smart-wood-plank-measurement-defect-inspection-automation/
- [Dow 2025] Gerichtetes gegen diffuses Licht bei Betonrissen, Infrastructures 10(6):129: https://strathprints.strath.ac.uk/92947/
- [Quality Magazine Risse] Detecting Cracks and Scratches (Ben Dawson, Teledyne DALSA): https://www.qualitymag.com/articles/91538-detecting-cracks-and-scratches
- [Quality Magazine Licht] Why Machine Vision Lighting Is So Hard: https://www.qualitymag.com/articles/98411-why-machine-vision-lighting-is-so-hard-and-what-you-can-do-about-it
- [NI/Advanced Illumination] A Practical Guide to Machine Vision Lighting: https://www.ni.com/en/shop/choosing-the-right-hardware-for-your-vision-applications/a-practical-guide-to-machine-vision-lighting.html

iPhone:
- [Apple ProRAW] About Apple ProRAW (nur Pro-Modelle): https://support.apple.com/en-gb/119916
- [Apple-Forum Quad Bayer] https://developer.apple.com/forums/thread/853978?answerId=912839022
- [Apple-Forum Bayer RAW] https://developer.apple.com/forums/thread/825883
- [Apple Community] RAW photo apps for iPhone 16 and 17's 48 MP sensor: https://discussions.apple.com/thread/256154612
- [Apple-Forum iOS 14] https://developer.apple.com/forums/thread/688837
- [Digital Camera World] Core Image RAW 9 in iOS 27: https://www.digitalcameraworld.com/tech/iphones/iphone-photos-are-about-to-get-a-lot-less-noisy-even-if-youve-never-heard-of-core-image-raw-9-ios-27-and-macos-27-hide-a-key-editing-update

Preise:
- [Basler ace 2 R 24 MP] a2A5328-15ucPRO: https://baslerweb.com/en/shop/a2A5328-15ucPRO
- [Basler ace 2 5 MP] a2A2448-23gcBAS 639 EUR: https://www.baslerweb.com/it-it/shop/a2a2448-23gcbas, a2A2448-23gcPRO 759 EUR: https://www.baslerweb.com/ru-ru/shop/a2a2448-23gcpro
- [eBay CRI95] LED-Streifen CRI 95+, 12 V, 5 m (Seite nicht abrufbar): https://www.ebay.de/itm/173052714164
