# Pi-Kamera gegen Industriekamera: Welche Signale fehlen fürs Training?

Stand 01.12.2026, Recherche von Claude (Opus) für Jan. Ergänzt docs/recherche-kamera-licht.md (iPhone gegen
Industriekamera, Licht) und docs/reports/Scanaufbau mit vier Kameras.md (Vorschlag 4 x Camera Module 3).
Kennzeichnung wie dort: **[belegt]** mit Quelle, **[Rechnung]**, **[Schätzung]**, **[Bewertung]** (Urteil von Claude).
Nicht gegengeprüft in frischem Kontext.

## Frage
Was büßen wir an Bildsignal fürs Training ein, wenn die Trainingsbilder vom Raspberry Pi Camera Module 3
(Sony IMX708) statt von einer Industriekamera (z. B. Basler/FLIR mit Sony-Pregius-Sensor) kommen? Farbtreue und
alles andere, was das Modell sehen könnte.

## Kurzantwort
- **Farbtreue ist nicht der große Verlust [Bewertung].** Für YOLO zählt, dass dieselbe Holzfarbe immer gleich
  aussieht und Klassen sich trennen, nicht dass Delta E stimmt. Das erreicht der Pi mit festem Licht, festem
  Weißabgleich und einer Farbkarte im Bild genauso. Absolute Farbe ist bei keiner der beiden Kameras ab Werk
  kalibriert; die Farbmatrix gilt je Sensortyp, nicht je Exemplar.
- **Die echten Verluste liegen bei feinen Strukturen, also bei Rissen [Bewertung]:**
  1. Das 12-MP-Rohbild des IMX708 ist kein echtes Bayer-Rohbild. Der Sensor ist Quad-Bayer und rechnet die volle
     Auflösung im Chip um (Remosaic), mit einer Linienkorrektur, die bekannte Artefakte in farbigen Texturen
     macht **[belegt]**. Das betrifft genau die Pixelebene, auf der feine Risse liegen.
  2. Kleine Pixel (1,4 µm gegen 2,74 bis 3,45 µm): weniger Signal je Pixel, mehr Rauschen, geringerer
     Dynamikumfang **[Rechnung, IMX708-Werte nicht veröffentlicht]**.
  3. 10 Bit statt 12 Bit Rohdaten **[belegt]**: weniger Graustufen in dunklen Rissen und hellen Flächen zugleich.
  4. Smartphone-Objektiv mit fester Blende f/1,8 und Motorfokus: Schärfe am Rand unbekannt, Fokus kann wandern,
     Vignettierung im Rohbild **[belegt/Bewertung]**.
- **Ausgleichbar ist viel, weil wir im Stillstand scannen [Bewertung]:** mehrere Bilder mitteln (Rauschen),
  Flat-Field je Kamera (Vignettierung), Farbkarte (Farbe), Fokus fest. Nicht ausgleichbar: Remosaic-Artefakte und
  die Objektivschärfe. Die müssen in Stufe 0b gemessen werden.
- **Domäne:** Wer mit dem Pi trainiert und später mit einer Industriekamera prüft, hat einen Gerätewechsel. Der kann
  laut Literatur fast nichts bis die Hälfte kosten (docs/recherche-kamera-licht.md). Das gilt in beide Richtungen
  und ist kein Pi-spezifischer Nachteil, solange Trainings- und Endkamera dieselbe sind.

## Signal für Signal

| Signal | Camera Module 3 (IMX708) | Industriekamera (Beispiel) | Was es fürs Training heißt |
|---|---|---|---|
| Pixelgröße | 1,4 µm [Pi-Doku] **[belegt]** | 3,45 µm (5 MP, IMX264-Klasse), 2,74 µm (24 MP, IMX540-Klasse) **[belegt, Sensorzuordnung aus Datenblatt-Werten erschlossen]** | Je Pixel 4- bis 6-mal weniger Fläche **[Rechnung]**, also weniger Licht und mehr relatives Rauschen |
| Sättigungskapazität | nicht veröffentlicht | rund 11.000 e- (5 MP) und 9.600 e- (24 MP) [FLIR EMVA] **[belegt]** | Bei gleicher Ladungsdichte etwa 1.800 bis 2.500 e- für den IMX708 **[Schätzung nach Fläche]**; Schrotrauschen am hellsten Punkt dann etwa halb so gutes SNR (rund 6 dB) |
| Dynamikumfang | nicht veröffentlicht; HDR nur im gebinnten 3-MP-Modus [Treiber] **[belegt]** | 70,7 bis 71,9 dB [FLIR EMVA] **[belegt]** | Dunkle Risse und helle Hirnholz- oder Lackflächen im selben Bild: beim Pi eher abgesoffen oder ausgebrannt **[Bewertung]** |
| Rohbit-Tiefe | 10 Bit in allen Modi [Treiber] **[belegt]** | 12 Bit üblich, teils 10/8 wählbar **[Bewertung, Produktwissen, hier nicht einzeln belegt]** | 4-mal gröbere Stufen im Rohbild. YOLO bekommt am Ende ohnehin 8 Bit; zählt nur, wenn wir vor dem Umwandeln Kontrast dehnen (Gamma, Streiflicht-Gradienten) **[Bewertung]** |
| Farbfilter-Anordnung | Quad-Bayer, volle Auflösung wird im Sensor zu Bayer umgerechnet; Linienkorrektur `qbc_adjust`, Standard 2, vorher 4 machte "ladder/spots artefacts in coloured textures" [Treiber-Patch] **[belegt]** | Klassisches Bayer, kein Remosaic | Feine Linien an der Pixelgrenze können verfälscht werden: Risse ausgefranst, Maser mit Leiterstruktur. Wirkliche Auflösung unter 12 MP **[Bewertung]** |
| Was im DNG steckt | "exactly what came out of the sensor, with no processing from the ISP" [Pi-Doku] **[belegt]**; also ohne Schärfung, Entrauschen, Lens Shading, aber nach dem Remosaic im Sensor | Rohbild nach Wahl, meist ohne Verarbeitung | Gut: Updates ändern das DNG nicht. Schlecht: Vignettierung bleibt drin und muss von uns korrigiert werden |
| Vignettierung und Farbe am Rand | Rohbild am Rand deutlich dunkler; mit dem Originalobjektiv durch die Mikrolinsen ausgeglichen. Bei fremdem Objektiv sinkt am Rand die Farbsättigung (Übersprechen zwischen Grün und Rot/Blau), messbar an v2 (IMX219) [Bowman 2019] **[belegt, anderes Modul]** | Objektiv passend zum Sensor wählbar, Randabfall meist kleiner **[Bewertung]** | Ohne Flat-Field lernt das Modell: "Rand = dunkler = anders". Objektiv des Pi nicht tauschen, sonst auch Farbverlust am Rand. Korrektur der Farbe am Rand kostet laut Bowman Rauschen (bis 2,3-mal bei voller Entmischung) **[belegt]** |
| Farbtreue | Farbmatrix (CCM) je Sensortyp im Tuning, abhängig von geschätzter Farbtemperatur [Pi Tuning Guide, Forum] **[belegt]** | Ebenfalls Werks-Matrix je Typ, ohne Kalibrierung je Exemplar **[Bewertung]** | Für beide gilt: eigene Matrix aus Farbkarte unter unserem LED-Licht, AWB aus. Exemplarstreuung ist bei Pi-Modulen nicht gemessen; Branchenregel: Exemplare streuen, darum Kalibrierung je Modul [Image Engineering] **[belegt, allgemein]** |
| Spektrale Empfindlichkeit | anders als bei jedem anderen Sensor | ebenso | Modelle, die auf einem Sensor Farbe lernen, übertragen schlecht auf einen anderen [Afifi 2021] **[belegt, Farbkonstanz, nicht Fehlererkennung]**. Bläue, Fäule, Farbe, Harz hängen an Farbe und sind dafür am anfälligsten **[Bewertung]** |
| Objektiv | 4,74 mm, f/1,8 fest, Motorfokus ab 10 cm [Pi-Doku] **[belegt]**; MTF nicht veröffentlicht | Festbrennweite C-Mount, Blende und Fokus arretierbar | Schärfentiefe bei 35 cm etwa 3 bis 5 cm **[Rechnung, Zerstreuungskreis 1 bis 2 Pixel]**: reicht für eine ebene Fläche, knapp bei verzogenem Altholz. Beugung bei f/1,8 kein Problem, die Grenze ist eher die Linse **[Bewertung]** |
| Fokus-Stabilität | Motorfokus (Schwingspule), kann nach Neustart oder Lage abweichen; im Scanaufbau als Test vorgesehen **[Bewertung]** | mechanisch fest | Unscharfe Bilder schaden Modellen am stärksten [Dodge & Karam 2016] **[belegt]** |
| Verschluss | Rolling Shutter, etwa 69 ms Auslesen (Forenwert) | Global Shutter (Pregius) | Im Stillstand egal. Im Durchlauf klarer Nachteil |
| Pi-5-Rohdaten im Speicher | Gepackt heißt auf dem Pi 5 komprimiert (PISP_COMP1, 8 Bit je Wert, "visually lossless") [Kernel-Doku, picamera2-Diskussion] **[belegt, Verlust nicht beziffert]** | entfällt | Für DNG ausdrücklich ungepackt (16 Bit je Wert) anfordern; sonst ist das Rohbild schon verlustbehaftet. Am Gerät prüfen |

## Was davon fürs Training wirklich zählt, je Klasse [Bewertung]
- **Risse (schwächste Klasse):** am stärksten betroffen. Remosaic, Rauschen in dunklen Spalten und Objektivschärfe
  wirken alle auf feine, kontrastarme Linien. Ausgleich vor allem über Licht (Streiflicht schafft Kontrast, gegen
  den das Kamerarauschen klein wird) und Mittelung. Alternative im Pi-Rahmen: gebinnter Modus 2304 x 1296 (echtes
  Binning, kein Remosaic, besseres SNR, HDR möglich), dafür halbe Auflösung, also bei 35 cm nur etwa 5 px/mm
  **[Rechnung]**. Dann müsste die Kamera näher heran.
- **Bläue, Fäule, Farbe, Harz:** hängen an Farbe. Hier zählt Konstanz: festes Licht mit hohem CRI, AWB aus, eigene
  Farbmatrix aus einer Farbkarte, Farbkarte regelmäßig mitfotografieren. Dann ist der Pi für diese Klassen kaum
  schlechter als eine Industriekamera **[Bewertung]**. Ob Farbe bei tiefen Netzen für Holzfehler viel bringt, ist
  nicht sauber untersucht; bei CT-Bildern von Holz lagen RGB-Eingaben 2 bis 5 Punkte über Grau [Forests 2026],
  bei klassischen Merkmalen kein Unterschied [Oliveira 2006] **[belegt, nur teilweise vergleichbar]**.
- **Äste, Astlöcher, Löcher, Metall, Verbindungen:** groß, kontrastreich. Hier kostet der Pi vermutlich wenig
  **[Bewertung]**; vergleichbar mit dem kleinen Abfall großer Objekte im Handel (mAP 0,86 zu 0,83 beim Wechsel
  Industriekamera zu Smartphone, docs/recherche-kamera-licht.md).

## Was wir mit dem Pi tun sollten, damit wenig verloren geht
1. Nur DNG speichern, ungepackt (16 Bit je Wert), nicht JPEG. Am Pi 5 nachprüfen, welches Rohformat ankommt.
2. Entwickeln auf dem Server mit fest versioniertem Code: Schwarzwert, eigenes Flat-Field je Kamera (weiße Fläche
   unter Box-Licht), eigene Farbmatrix aus Farbkarte, dann erst 8 Bit für YOLO.
3. Belichtung, Verstärkung, Weißabgleich und Fokus fest; Fokus nach jedem Neustart mit einem Schärfe-Wert prüfen.
4. Im Stillstand 4 Bilder je Lichtzustand mitteln: halbiert das Rauschen **[Rechnung]**, kostet Zeit je Halt.
   Ob nötig, zeigt Stufe 0b.
5. Kamera-Seriennummer, Modus und `qbc_adjust` je Foto speichern (Feld `kamera` im Scanaufbau-Konzept ergänzen).
6. Objektiv nicht tauschen, ohne Flat-Field und Farbentmischung neu zu messen.

## Messen statt glauben: Ergänzung für Stufe 0b
Stufe 0b im Scanaufbau-Bericht vergleicht schon Camera Module 3 gegen iPhone. Drei Messungen dazu, ohne
Zusatzkosten außer einer Farbkarte (etwa 20 bis 100 EUR **[Schätzung]**):
- **Remosaic:** dieselben Rissstellen in voller Auflösung mit `qbc_adjust` 0, 2 und 4 und im gebinnten Modus
  (bei halbem Abstand, gleiche px/mm). Risszahl beim Labeln und Kontrast in der Rissmaske vergleichen.
- **Rauschen:** 20 Bilder derselben Stelle, Standardabweichung je Pixel in einem dunklen Riss und auf heller
  Fläche, einzeln und gemittelt über 4.
- **Farbe und Rand:** Farbkarte in Mitte und Ecke, Delta E und Sättigung nach eigener Matrix und Flat-Field.
Ist danach noch eine Leih-Industriekamera da (Versuch C), dieselben drei Messungen damit. Erst das sagt, wie groß
der Unterschied an unserem Holz wirklich ist; eine Studie dazu gibt es nicht.

## Grenzen dieser Recherche
- Für den IMX708 gibt es keine veröffentlichten EMVA-1288-Werte (Sättigung, Rauschen, Quanteneffizienz) und keine
  MTF des Objektivs. Die Zahlen zu Rauschen und Dynamik sind darum Schätzungen aus der Pixelfläche.
- Keine Studie vergleicht Pi-Kamera und Industriekamera an derselben Erkennungsaufgabe.
- Die Flat-Field-Studie betrifft das ältere Modul v2 (IMX219), meist mit fremder Optik.
- Nicht abrufbar: Raspberry-Pi-Tuning-Guide (über 10 MB), Basler-Seite zu Farbartefakten, picamera2-Diskussion zur
  Pi-5-Kompression (nur Suchtreffer). Die Pi-Kamera-Doku nur teilweise wörtlich gelesen.

## Quellen (abgerufen 01.12.2026)
- [Treiber-Patch] IMX708-Treiber, Quad Bayer, 10 Bit, Modi, HDR: https://lists.snapcraft.io/archives/kernel-team/2025-October/164039.html
- [Treiber-Patch] Broken line correction, qbc_adjust: https://lists.snapcraft.io/archives/kernel-team/2025-October/164048.html
- [Pi-Doku] Camera Module 3, Objektiv und Pixel: https://www.raspberrypi.com/documentation/accessories/camera.html
- [Pi-Doku] DNG ohne ISP-Verarbeitung: https://www.raspberrypi.com/documentation/computers/camera_software.html
- [Kernel-Doku] PiSP-komprimierte Bayer-Formate: https://docs.kernel.org/userspace-api/media/v4l/pixfmt-srggb8-pisp-comp.html
- [picamera2-Diskussion] Pi 5, gepackt = komprimiert (nur Suchtreffer): https://github.com/raspberrypi/picamera2/discussions/1335
- [Bowman 2019] Flat-field and colour correction for the Raspberry Pi camera module: https://arxiv.org/abs/1911.13295
- [Pi Tuning Guide] Raspberry Pi Camera Algorithm and Tuning Guide: https://datasheets.raspberrypi.com/camera/raspberry-pi-camera-guide.pdf
- [Forum] AWB und CCM: https://forums.raspberrypi.com/viewtopic.php?p=2330234
- [libcamera CTT] CCM-Anpassung nach Delta E: https://patchwork.libcamera.org/patch/18816/
- [FLIR EMVA] 5 MP: https://softwareservices.flir.com/BFS-U3-50S5/latest/EMVA/EMVA.html, 24,5 MP: https://softwareservices.flir.com/BFS-U3-244S8/latest/EMVA/EMVA.html
- [Image Engineering] Production Line Camera Color Calibration: https://www.image-engineering.de/content/library/technotes/2019_03_25/SpectralBPf_EW.pdf
- [Afifi 2021] Cross-Camera Convolutional Color Constancy: https://openaccess.thecvf.com/content/ICCV2021/papers/Afifi_Cross-Camera_Convolutional_Color_Constancy_ICCV_2021_paper.pdf
- [Forests 2026] Neural Networks in Automated Detection of Wood Features in CT Images: https://doi.org/10.3390/f17040425
- [Oliveira 2006] Wood Defect Detection using Grayscale Images and an Optimized Feature Set: https://www.inf.ufpr.br/lesoliveira/download/IECON2006.pdf
- [Dodge & Karam 2016] Image quality and deep networks: https://arxiv.org/abs/1604.04004
