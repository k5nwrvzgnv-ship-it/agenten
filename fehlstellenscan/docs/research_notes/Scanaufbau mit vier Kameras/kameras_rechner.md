# Kameras und Rechner für einen Vier-Seiten-Balkenscanner (Stand 01.12.2026)

Hinweis zu Preisen: Shop-Preise stammen aus Such-Snapshots, das Abrufdatum ist meist unklar. Deutsche Shops (BerryBase, Geizhals, Heise-Preisvergleich) nennen Preise inkl. 19 % MwSt., zzgl. Versand. Britische Preise (The Pi Hut) inkl. UK-VAT, US-Preise ohne Steuer. Vor dem Kauf alle Preise direkt im Shop prüfen. Eigene Rechnungen (Sichtfeld, Abstand, Verzerrung durch Rolling Shutter) stehen unter "Inferences" und sind keine Quellenangaben.

## 1. Raspberry Pi Camera Module 3 (IMX708): Sichtfeld, Fokus festsetzen, Raw, Preis, Arbeitsabstand

### Takeaway
Das Camera Module 3 (Standard, 66° HFOV) erreicht 10 px/mm über die lange Bildseite bei etwa 35 cm Abstand (Bildfeld ca. 46 x 27 cm, deckt eine 240-mm-Balkenseite ab). Der Fokus lässt sich per `LensPosition` (Dioptrien) im manuellen Modus festsetzen, Raw kommt als DNG. Preis bei BerryBase ca. 28,90 EUR (Standard) bzw. 36,50 bis 39,90 EUR (Wide).

### Cited Findings
- Camera Module 3 Standard: Sony IMX708, 12 MP, 4608 x 2592, Pixel 1,4 µm, HFOV 66°, VFOV 41°, motorischer Fokus ca. 10 cm bis unendlich, Objektiv 4,74 mm F1.8. Wide: gleicher Sensor, HFOV 102°, VFOV 67°, 2,75 mm F2.2, Fokus ab ca. 5 cm — [Raspberry Pi Doku Camera](https://www.raspberrypi.com/documentation/accessories/camera.html)
- `--autofocus-mode manual` "does not move the lens at all unless manually configured with lens-position". `--lens-position` setzt eine feste Fokusdistanz "normally given in dioptres", 0.0 = unendlich, 2.0 ≈ 0,5 m — [Raspberry Pi Doku Camera software](https://www.raspberrypi.com/documentation/computers/camera_software.html)
- Warnung zur Reproduzierbarkeit: "Lens calibration is imperfect, so different camera modules of the same model might vary." Wie genau eine Linsenposition über Neustarts wiederkehrt, steht nicht in der Doku — [Raspberry Pi Doku Camera software](https://www.raspberrypi.com/documentation/computers/camera_software.html)
- `rpicam-still --raw` speichert zusätzlich ein DNG (mit Schwarzwert, Weißabgleich, Farbmatrix in den Metadaten); Raw-Bittiefe standardmäßig 12 Bit. Auf dem Pi 5 gibt es ein gepacktes Raw-Format mit "visually lossless compression" auf 8 Bit pro Pixel und ein ungepacktes Format mit 2 Byte pro Pixel — [Raspberry Pi Doku Camera software](https://www.raspberrypi.com/documentation/computers/camera_software.html)
- Preis BerryBase.de: Camera Module 3 (Standard) 28,90 EUR inkl. MwSt. (im Snapshot "derzeit nicht verfügbar"), NoIR 28,90 EUR; Wide 36,50 EUR (eine Seite zeigte 39,90 EUR) — [BerryBase CM3](https://www.berrybase.de/en/raspberry-pi-camera-module-3-12mp), [BerryBase CM3 Wide](https://www.berrybase.de/en/raspberry-pi-camera-module-3-wide-12mp), [BerryBase NoIR](https://www.berrybase.de/en/raspberry-pi-camera-module-3-noir-12mp)
- Geizhals listet das Kameramodul V3 (NoIR) ab 28,50 EUR (Seitenstand 2025, älter) — [Geizhals](https://geizhals.de/raspberry-pi-kameramodul-v3-a2913983.html)
- Volle Auflösung 4608 x 2592 läuft mit max. 15 fps über 2 MIPI-Lanes; Shutter: rolling — [Luxonis IMX708](https://docs.luxonis.com/hardware/sensors/IMX708)

### Inferences
- Arbeitsabstand Standard (66° HFOV): Bildbreite = 2·d·tan(33°). 10 px/mm (Bildbreite 461 mm) bei d ≈ 35,5 cm; 7 px/mm (649 mm) bei d ≈ 50 cm; 14 px/mm (325 mm) bei d ≈ 25 cm. Kurze Bildseite bei 35,5 cm: ca. 265 mm, also passt die breite Balkenseite (200 bis 240 mm) quer hinein, wenn die Balkenachse entlang der langen Bildseite liegt. Ein Bild deckt dann ca. 46 cm Balkenlänge ab, für 3,6 m sind ca. 8 bis 9 Bilder je Seite mit Überlappung nötig.
- Wide (102° HFOV): 10 px/mm schon bei ca. 19 cm Abstand, aber stärkere Verzeichnung und Perspektive an den Bildrändern; für maßhaltige Fehlstellen-Erkennung eher ungünstig. Nur sinnvoll, wenn die Box klein bleiben muss.
- Fokus in Dioptrien: 35 cm ≈ 2,9 dpt. Weil Balken 80 bis 240 mm Querschnitt haben, ändert sich der Abstand der Kamera zur Oberfläche je nach Balkenmaß, sofern die Kameras nicht nachgeführt werden. Der motorische Fokus kann je Balkenmaß einen festen, gespeicherten `LensPosition`-Wert anfahren; das ist ein Vorteil gegenüber Festobjektiven. Pixeldichte ändert sich dabei mit (z. B. 20 mm näher ≈ +6 %).
- Unbelegt, aber physikalisch plausibel: Schwingspulen-Fokus (VCM) kann je nach Einbaulage (Kamera schaut nach oben vs. nach unten) leicht anders stehen. Vor dem Aufbau mit einer Fokus-Testkarte je Kamera und Einbaulage prüfen.
- DNG umgeht die ISP-Verarbeitung (Schärfen, Rauschfilter); damit sind Bilder unabhängig von späteren Tuning-Updates. Für JPEG-Ausgabe die Tuning-Datei und die Softwareversion festhalten.

### Gaps
- Offizielle Zusage, bis wann das Camera Module 3 gebaut wird (Lebensdauer wichtig, weil Trainingskamera = Endkamera): in dieser Recherche nicht belegt.
- Messdaten zur Wiederholgenauigkeit der Linsenposition nach Neustart: nicht gefunden.
- Verzeichnungswerte (Distortion in %) für Standard und Wide: nicht gefunden.

## 2. Raspberry Pi HQ Camera (IMX477) mit C/CS- und M12-Objektiven; Global Shutter Camera (IMX296)

### Takeaway
Mit dem offiziellen 6-mm-CS-Objektiv erreicht die HQ Camera 10 px/mm bei ca. 39 cm, mit einem 8-mm-M12-Objektiv bei ca. 52 cm; 12 und 16 mm sind für eine 240-mm-Seite bei 25 bis 45 cm zu eng. HQ kostet bei BerryBase 59,90 EUR (M12-Variante 51,90 EUR) plus Objektiv, also für vier Kameras deutlich teurer als das Camera Module 3. Die Global Shutter Camera (1,6 MP) ist für 0,1 mm/px zu niedrig auflösend.

### Cited Findings
- HQ Camera: IMX477, 12,3 MP, 4056 x 3040, Pixel 1,55 µm, Fokus/Sichtfeld je nach Objektiv, C/CS- oder M12-Mount. Global Shutter Camera: IMX296, 1,6 MP, 1456 x 1088, Pixel 3,45 µm, C/CS-Mount — [Raspberry Pi Doku Camera](https://www.raspberrypi.com/documentation/accessories/camera.html)
- Empfohlene Objektive (Hersteller CGL): 6 mm Weitwinkel CS-Mount, an der HQ 55° x 45° (71° diagonal), F1.2, 3 MP; 16 mm Tele C-Mount, 22,2° x 16,7°, F1.4 bis F16, 10 MP; beide mit 0,2 m Mindestabstand — [Raspberry Pi Doku HQ Camera](https://www.raspberrypi.com/documentation/accessories/high-quality-camera.html)
- Empfohlene M12-Objektive (Gaojia Optotech): 8 mm 49° x 36°, F1.8, 12 MP; 25 mm 14,4° x 10,9°, F2.4, 5 MP; Fisheye. Keine Preise auf der Seite — [Raspberry Pi Doku HQ Camera](https://www.raspberrypi.com/documentation/accessories/high-quality-camera.html)
- HQ Camera nutzt einen Hoya-CM500-IR-Filter — [Raspberry Pi Doku HQ Camera](https://www.raspberrypi.com/documentation/accessories/high-quality-camera.html)
- Preis BerryBase.de: HQ Camera 59,90 EUR (Snapshot "derzeit nicht verfügbar"), HQ Camera M12-Mount 51,90 EUR; eBay-Angebot HQ 61,10 EUR — [BerryBase HQ](https://www.berrybase.de/en/raspberry-pi-high-quality-camera), [BerryBase HQ M12](https://www.berrybase.de/en/raspberry-pi-high-quality-camera-m12-mount), [eBay](https://www.ebay.de/p/2313732590)
- In Arducams Quad-Kit-Tabelle läuft der IMX477 bei 4056 x 3040 mit 10 fps — [Arducam Multi-Camera](https://docs.arducam.com/Raspberry-Pi-Camera/Multi-Camera-CamArray/Multi-Camera-CamArray/)

### Inferences
- Sensorbreite HQ = 4056 · 1,55 µm ≈ 6,29 mm. Bildbreite ≈ 6,29 mm · d / f. Für 10 px/mm (Bildbreite 406 mm) gilt d ≈ 64·f: 6 mm → ca. 39 cm, 8 mm → ca. 52 cm, 12 mm → ca. 77 cm, 16 mm → ca. 103 cm.
- Tabelle (Pixeldichte über die lange Bildseite, Bildbreite in Klammern):
  - 6 mm: 25 cm 15,5 px/mm (262 mm); 35 cm 11,1 px/mm (367 mm); 45 cm 8,6 px/mm (472 mm)
  - 8 mm: 25 cm 20,6 px/mm (196 mm); 35 cm 14,7 px/mm (275 mm); 45 cm 11,5 px/mm (354 mm)
  - 12 mm: 25 cm 31 px/mm (131 mm); 45 cm 17,2 px/mm (236 mm) – breite Balkenseite passt erst ab ca. 45 cm quer hinein
  - 16 mm: 45 cm 22,9 px/mm (177 mm) – breite Seite passt nicht, nur bei schmalen Seiten (80 bis 120 mm) sinnvoll
- Die Gegenprobe mit dem offiziellen 6-mm-HFOV (55°) ergibt 10 px/mm bei ca. 39 cm, passt also zur Rechnung.
- Das offizielle 6-mm-Objektiv ist nur als "3 MP" spezifiziert; an einem 12-MP-Sensor ist es vermutlich der begrenzende Faktor für feine Risse. Das 8-mm-M12 (12 MP) und das 16-mm-C (10 MP) sind höher spezifiziert. Für ein Vier-Kamera-System mit HQ: 4 x ca. 52 bis 60 EUR plus 4 Objektive; liegt deutlich über dem Kamera-Anteil des Budgets.
- Vorteil HQ: kein beweglicher Fokus (Fokus und Blende mechanisch fixierbar), größere Pixel, Abblenden für mehr Schärfentiefe möglich (wichtig, weil Balkenmaß und damit Abstand variieren). Nachteil: Fokus muss bei wechselnder Balkendicke von Hand nachgestellt oder per Schärfentiefe abgedeckt werden.
- Global Shutter IMX296: 1456 px → bei 10 px/mm nur 146 mm Bildbreite; für 240 mm Seitenbreite wären nur ca. 6 px/mm (über 1088 px Bildhöhe ca. 4,5 px/mm) möglich. Für die Zielauflösung zu gering; mehrere GS-Kameras je Seite würden das Budget sprengen.

### Gaps
- Aktuelle EUR-Preise der Objektive (CGL 6 mm, 16 mm; Gaojia 8 mm M12) bei deutschen Shops: nicht ermittelt.
- Verzeichnung der Objektive: in der offiziellen Doku nicht angegeben.
- Preis der Global Shutter Camera in EUR: nicht ermittelt.

## 3. Arducam-Optionen (64 MP, IMX519, Multiplexer, Quad-Kits) und Pi-5-Tauglichkeit

### Takeaway
Arducam-Einzelkameras (IMX519 16 MP ca. 24 GBP, 64 MP Hawk-eye ca. 58 GBP) laufen auf dem Pi 5 mit Bookworm. Der umschaltende Multi-Camera-Adapter V2.2 ist für das Camera Module 3 auf Bookworm ausdrücklich nicht nutzbar und nimmt nur eine Kamera zur Zeit, damit für vier gleichzeitige Ansichten ungeeignet. Die synchronen Quad-Kits (CamArray) gibt es für IMX708, IMX519, IMX477 und 64 MP, Preise und Pi-5-Status stehen aber nicht in der Doku.

### Cited Findings
- 64 MP Hawk-eye: Arducam-Listenpreis 59,99 USD, The Pi Hut 57,60 GBP inkl. VAT, SparkFun 109,95 USD; Fokus ab 8 cm; volle 64 MP nur auf Pi 5, Pi 4, CM4 (andere Boards 16 MP) — [The Pi Hut Hawk-eye](https://thepihut.com/collections/raspberry-pi-camera-modules/products/64mp-hawk-eye-autofocus-camera-module-for-raspberry-pi), [SparkFun](https://www.sparkfun.com/arducam-64mp-autofocus-camera-module.html), [Core Electronics](https://core-electronics.com.au/arducam-64mp-pi-hawk-eye-camera-module.html.plain.md)
- Es gibt zusätzlich die "OwlSight" 64 MP mit OV64A40 (1/1,32") — [The Pi Hut OwlSight](https://thepihut.com/products/arducam-owlsight-64mp-ov64a40-autofocus-camera-for-raspberry-pi), [Arducam](https://www.arducam.com/?p=99987)
- 64-MP-Modus im Quad-Kit: 9152 x 6944 bei 2,7 fps — [Arducam Multi-Camera](https://docs.arducam.com/Raspberry-Pi-Camera/Multi-Camera-CamArray/Multi-Camera-CamArray/)
- IMX519 16 MP Autofokus: The Pi Hut 24,10 GBP inkl. VAT (nur 4 Stück auf Lager im Snapshot), Arducam 24,99 USD (Jetson-Listung), SparkFun 46,95 USD; mit 22-auf-22-Pin-Kabel für Pi 5; Pi 5 unter Bookworm mit rpicam unterstützt — [The Pi Hut IMX519](https://thepihut.com/collections/raspberry-pi-camera-modules/products/arducam-imx519-autofocus-camera-module-for-raspberry-pi), [Arducam](https://www.arducam.com/?p=78113)
- Multi-Camera-Adapter V2.2 (SKU B012001): bis zu 4 Kameras an einem CSI-Port, "only activates one camera at a time" — [Arducam Multi-Camera](https://docs.arducam.com/Raspberry-Pi-Camera/Multi-Camera-CamArray/Multi-Camera-CamArray/)
- Adapter: Pi 5 nur unter Bookworm; "IMX708 camera module doesn't work with the Multi-Camera Adapter Board on Bookworm OS currently"; IMX477 und IMX519 werden mit eigenem Treiber unterstützt; Trixie wird nicht erwähnt; bekannter Zeitfehler auf dem Pi 5 im Troubleshooting — [Arducam Quick Start Multi Adapter](https://docs.arducam.com/Raspberry-Pi-Camera/Multi-Camera-CamArray/Quick-Start-Guide-for-Multi-Adapter-Board/)
- Händlerlistungen zum Adapter: Kameras arbeiten nacheinander, nicht gleichzeitig; keine Mischung verschiedener Sensoren; belegt 3 GPIOs — [Arducam Produkt](https://www.arducam.com/product/multi-camera-v2-1-adapter-raspberry-pi/), [Newegg](https://www.newegg.com/p/0PD-00WR-00011)
- CamArray-Quad-Kits (synchron, Takt und I2C über das HAT): IMX708 B0440 (4608 x 2592 @ 10 fps), IMX477 B0397 (4056 x 3040 @ 10 fps), IMX519 B0388 (4656 x 3496 @ 10 fps), 64 MP B0402. Keine Preise, kein Pi-5-Hinweis auf der Seite — [Arducam Multi-Camera](https://docs.arducam.com/Raspberry-Pi-Camera/Multi-Camera-CamArray/Multi-Camera-CamArray/)

### Inferences
- 64 MP (9152 px): 10 px/mm über 915 mm Bildbreite oder 15 px/mm über 610 mm. Auflösung ist reichlich, aber die sehr kleinen Pixel (Hawk-eye nach meinem Wissen 0,8 µm, nicht belegt) rauschen stärker, und Bilder sind 4- bis 5-mal größer. Bei 2,7 fps ist jede Aufnahme langsam auszulesen (Rolling Shutter, siehe Frage 6). Für einen Prüfstand wahrscheinlich nicht besser als 12 MP bei passendem Abstand.
- IMX519 (16 MP, 4656 px) ist billiger als das Camera Module 3 und etwas höher auflösend, aber Drittanbieter-Treiber; Risiko, dass ein OS-Update die Unterstützung bricht. Für eine Kamera, die über Jahre Trainingsdaten liefern soll, ist das Camera Module 3 (Treiber im offiziellen Kernel) die sicherere Wahl.
- CamArray-Quad-Kits fassen vier Bilder zu einem breiten Rahmen zusammen; das ist für Stereo gedacht, verlangt kurze Kabel zum HAT und ist mit unklarem Pi-5-Status ein Risiko.

### Gaps
- EUR-Preise der Arducam-Kameras bei deutschen Shops (Welectron, BerryBase, Amazon.de): nicht gefunden.
- Preise und Pi-5-/Bookworm-Status der CamArray-Quad-Kits: nicht gefunden.
- Pixelgröße und HFOV des 64 MP Hawk-eye: nicht belegt.

## 4. Rechnertopologie und Kabellängen

### Takeaway
Am einfachsten und offiziell unterstützt: (a) zwei Pi 5 mit je zwei Camera Module 3 an den beiden CSI-Ports, synchronisiert per Software über das Netz. Die Pi-5-Preise sind durch die DRAM-Krise stark gestiegen (4 GB im Vergleich Ende Nov. 2026 ab ca. 125 bis 160 EUR); für reine Aufnahme reicht vermutlich ein kleineres RAM-Modell. Pi Zero 2 W wären billig (ca. 19 EUR), sind aber seit Monaten meist ausverkauft. Offizielle Pi-5-Kamerakabel gibt es bis 500 mm, längere Strecken über Arducams CSI-zu-HDMI-Adapter (3 bis 5 m).

### Cited Findings
- Pi 5 hat zwei MIPI-Anschlüsse: "For Raspberry Pi 5, you can connect two cameras directly to the board using the dual MIPI connectors." Zwei Kameras laufen als getrennte Prozesse, Belichtung/Weißabgleich/Fokus werden nicht gemeinsam geregelt — [Raspberry Pi Doku Camera software](https://www.raspberrypi.com/documentation/computers/camera_software.html)
- Mit Picamera2 lassen sich am Pi 5 zwei Bilder gleichzeitig an den beiden Anschlüssen aufnehmen — [Tom's Hardware](https://www.tomshardware.com/uk/raspberry-pi/how-to-use-dual-cameras-on-the-raspberry-pi-5)
- Preiserhöhungen wegen DRAM: Pi 5 16 GB ab 02.11.2026 offiziell 385 USD (vorher 305 USD); Pi 5 2 GB seit 01.10.2026 77,50 USD (vorher 65 USD); 1-GB-Modell unverändert 45 USD; 8 GB nach früheren Erhöhungen 175 USD (Datum unklar); 4 GB im Februar 2026 85 USD (spätere Erhöhungen nicht erfasst). LPDDR4-Preis hat sich laut Raspberry Pi in einem Jahr etwa versiebenfacht — [PCGH](https://www.pcgameshardware.de/Raspberry-Pi-Hardware-257637/News/5-16-gb-ram-preiserhoehung-385-dollar-1558655/), [Pasquale Pillitteri](https://pasqualepillitteri.it/de/news/20085/raspberry-pi-preiserhoehung-2gb-8gb-2023), [Notebookcheck](https://www.notebookcheck.com/Raspberry-Pi-5-kostet-wegen-DRAM-Krise-jetzt-bis-zu-205-US-Dollar.1218203.0.html), [Notebookcheck 2](https://www.notebookcheck.com/DRAM-Krise-Raspberry-Pi-5-wird-weitere-80-US-Dollar-teurer.1440327.0.html)
- Pi 5 4 GB in Deutschland/Österreich: Heise-Preisvergleich ab 134,45 EUR (Preis vom 30.11.2026); Geizhals.at ab 125,00 EUR (20.11.2026); Geizhals.de-Snapshot 118,50 EUR (11.10.2026); andere Geizhals-Seite ab 159,47 EUR; raspberry.tips: "now costs around €140" nach drei Erhöhungen seit Dezember 2025 — [Heise Preisvergleich](https://preisvergleich.heise.de/raspberry-pi-5-modell-b-a3029965.html), [Geizhals.at](https://geizhals.at/raspberry-pi-5-modell-b-a3029965.html), [Geizhals.de](https://geizhals.de/raspberry-pi-5-modell-b-a3081796.html), [raspberry.tips](https://raspberry.tips/en/raspberrypi-tutorials/raspberry-pi-alternatives-2026-orange-pi-5-rock-5b-odroid-n2-compared)
- Pi Zero 2 W: Listenpreis 15 USD, "seit Monaten nahezu überall ausverkauft" (Stand September 2026); ein Händlerangebot 19,28 EUR inkl. MwSt. (Datum unklar); braucht Mini-CSI-Kabel (Kamera 15-Pin auf 22-Pin) — [raspberry.tips Zero 2 W](https://raspberry.tips/raspberrypi-infos/raspberry-pi-zero-2-w-alternative-ausverkauft), [raspberry.tips FAQ](https://raspberry.tips/faq/raspberry-pi-zero-oft-gestellte-fragen), [Bürklin](https://www.buerklin.com/en/p/raspberry-pi/single-board-computer/raspberry-pi-zero-2w/64S4750)
- Offizielles Raspberry-Pi-Kamerakabel für den 22-poligen FPC-Anschluss des Pi 5: Längen 200, 300 und 500 mm — [Raspberry Pi Camera Cable](https://www.raspberrypi.com/products/camera-cable/)
- Arducam CSI-zu-HDMI-Adapterset (SKU B0091): Kamera "up to 3~5 meters away", abhängig von Board, Kamera und HDMI-Kabel; für über 5 m Ethernet-Extension-Kit (U6248, bis 15 m); kompatibel mit Pi 5. Eine andere Arducam-Seite wirbt mit "up to 10-meter" — [Arducam CSI-to-HDMI](https://www.arducam.com/product/camera-csi-to-hdmi-adapter-set-2/), [Core Electronics B0091](https://core-electronics.com.au/arducam-csi-to-hdmi-cable-extension-module.html.md), [Arducam 64MP-Set](https://www.arducam.com/product/camera-cable-extension-kit/)
- Direkte FFC-Verlängerung laut Community stabil bis ca. 70 cm (nicht offiziell, schwache Quelle) — [Industrial Monitor Direct](https://industrialmonitordirect.com/blogs/knowledgebase/extending-raspberry-pi-camera-ffc-cable-alternatives)

### Inferences
- Variante (a) 2 x Pi 5 + 4 x Camera Module 3: 4 x 28,90 = ca. 116 EUR Kameras + 2 Pi 5. Mit 4 GB (ca. 125 bis 160 EUR) also ca. 370 bis 440 EUR plus Netzteile, SD-Karten, Pi-5-Kabel – über dem Zielrahmen 250 bis 400 EUR. Mit 2-GB- oder 1-GB-Modell (45 bis 77,50 USD Listenpreis, EUR-Preise nicht ermittelt) ca. 220 bis 300 EUR. Ein 12-MP-Raw-Bild hat unkomprimiert ca. 24 MB (16 Bit), 2 GB reichen für Aufnahme und Speichern auf SSD/Netz sehr wahrscheinlich; vor dem Kauf mit einem Pi testen.
- Geometrie: Zwei Pi je zwei benachbarte Seiten (oben + links, unten + rechts). Bei ca. 35 cm Kameraabstand reichen 500-mm-Kabel, wenn der Pi in der Ecke zwischen seinen beiden Kameras sitzt.
- Variante (b) 1 Pi 5 + Multiplexer: für Camera Module 3 auf Bookworm laut Arducam nicht unterstützt, nur sequentiell. Nicht empfehlenswert.
- Variante (c) 4 x Pi Zero 2 W: rechnerisch am billigsten (4 x ca. 19 EUR + 4 Kameras ≈ 195 EUR + 4 Netzteile/SD), aber 512 MB RAM, langsame Verarbeitung, schlechte Verfügbarkeit, viermal Wartung. Software-Sync über WLAN funktioniert grundsätzlich (siehe Frage 5).
- Variante (d) Compute Module 4/5 mit IO-Board: zwei CSI-Ports wie beim Pi 5, aber CM + IO-Board kosten mehr und unterliegen denselben RAM-Preiserhöhungen; kein Vorteil für vier Kameras.

### Gaps
- Aktuelle EUR-Preise von Pi 5 1 GB/2 GB/8 GB bei Reichelt/BerryBase im Dezember 2026: nicht direkt abgerufen.
- CM5-IO-Board: Anzahl CSI-Ports und Preis nicht belegt (nach meinem Wissen zwei Kamera-Anschlüsse, unverifiziert).
- Preis des offiziellen 500-mm-Kabels und des CSI-zu-HDMI-Sets in EUR: nicht ermittelt.

## 5. Gleichzeitiges Auslösen und Synchronisation

### Takeaway
Raspberry Pi bietet seit 2025 eine Software-Synchronisation in libcamera (`--sync server/client`, auch in Picamera2), die Kameras am selben oder an anderen Pis über das Netz auf wenige zehn Mikrosekunden genau taktet. Für die HQ Camera gibt es zusätzlich Hardware-Sync über den XVS-Pin; die Doku empfiehlt aber Software-Sync.

### Cited Findings
- "The Raspberry Pi libcamera implementation has the ability to synchronise the frames of different cameras using only software." Ein Server sendet Zeitinformationen (standardmäßig jede Sekunde), Clients auf demselben Pi oder anderen Pis im selben Netz gleichen ihre Bildstartzeiten an. Gleiche nominale Bildrate nötig; bei mehreren Geräten Systemuhren per NTP synchronisieren. Am selben Pi mit gleichem Kameramodell: Bildstart innerhalb von "several tens of microseconds"; verschiedene Modelle driften. Funktioniert mit allen Raspberry-Pi-Kameramodulen. Clients zuerst mit `--sync client`, dann Server mit `--sync server` starten — [Raspberry Pi Doku Camera software](https://www.raspberrypi.com/documentation/computers/camera_software.html)
- Bei Erreichen der "ready time" signalisieren Server und Clients das über Metadaten; ein Moduswechsel stoppt die Kamera und bricht die Synchronisation — [libcamera Patch](https://patchwork.libcamera.org/patch/22504/), [libcamera Cover](https://patchwork.libcamera.org/cover/21511/)
- HQ Camera: Synchronisation mehrerer HQ Cameras über den XVS-Pin (eine Quelle, mehrere Senken, XVS und GND verbinden, `dtoverlay=imx477,always-on,sync-source` bzw. `sync-sink`, am Pi 5 CAM0 mit `,cam0`). Wired Sync nur für räumlich nahe Kameras, Software-Sync für entfernte empfohlen. GS und HQ lassen sich nicht miteinander synchronisieren — [Raspberry Pi Doku HQ Camera](https://www.raspberrypi.com/documentation/accessories/high-quality-camera.html)
- Drittquelle: bis 100 µs Versatz mit Standard-Pi ohne Zusatzhardware (gemessen bei 100 fps, ältere Hardware) — [Medium inatech](https://medium.com/inatech/synchronize-multiple-cameras-to-capture-at-the-same-time-c285b520bd87)
- Arducam hat eine Doku zu "External Trigger Mode" für seine Kameras — [Arducam External Trigger](https://docs.arducam.com/Raspberry-Pi-Camera/Multi-Camera-CamArray/external-trigger/)

### Inferences
- Für einen Stop-and-Shoot-Aufbau (Balken steht still) ist Synchronität auf Mikrosekunden nicht nötig; es reicht, alle vier Kameras per Netzbefehl auf dasselbe Bild auslösen zu lassen. Die Software-Sync wird erst wichtig, wenn der Balken während der Aufnahme bewegt wird.
- Für Camera Module 3 gibt es keinen dokumentierten Hardware-Trigger-Pin; Software-Sync ist der vorgesehene Weg.

### Gaps
- Gemessene Genauigkeit der Software-Sync über zwei Pis (Netz, NTP) bei Vollauflösung 12 MP: nicht gefunden.
- Ob Picamera2 die Sync-Funktion im Still-Modus (volle Auflösung, Raw) gleich gut unterstützt wie rpicam-vid: nicht geprüft.

## 6. Rolling Shutter: Auslesezeit, Bewegungsunschärfe und Verzerrung bei 5 bis 20 cm/s

### Takeaway
Das IMX708 braucht bei 4608 x 2592 ca. 26,5 µs pro Zeile, also rund 69 ms für ein Vollbild (Forenrechnung, ca. 14 fps). Bei 5 bis 20 cm/s Balkengeschwindigkeit wandert der Balken während des Auslesens 3,4 bis 14 mm (34 bis 140 px bei 10 px/mm). Bewegt scannen ist damit nur mit Blitz im Dunkeln sinnvoll; einfacher und robuster ist Stop-and-Shoot.

### Cited Findings
- 12-MP-Modus IMX708: Zeilenlänge 15648 Pixel bei 590 MHz Pixelrate → ca. 26,5 µs pro Zeile (Forenrechnung); andere Angabe 585,6 MHz — [Pi Forum t=353450](https://forums.raspberrypi.com/viewtopic.php?t=353450), [Pi Forum t=356137](https://forums.raspberrypi.com/viewtopic.php?t=356137)
- Zeilenzeit x (Höhe + Austastung) ≈ 70 ms, ca. 14,2 fps, nahe an den 14,35 fps, die rpicam-hello meldet — [Pi Forum t=385290](https://forums.raspberrypi.com/viewtopic.php?t=385290)
- Jede Zeile wird zeitversetzt belichtet; eine LED muss mindestens Belichtungszeit plus Auslesezeit leuchten, um das ganze Bild gleich auszuleuchten — [Pi Forum p=2373445](https://forums.raspberrypi.com/viewtopic.php?p=2373445)
- Abweichende Angabe (0,926 µs pro Zeile) in einem Thread, passt nicht zum Vollbildmodus — [Pi Forum t=356137](https://forums.raspberrypi.com/viewtopic.php?t=356137)
- IMX708 max. 15 fps bei voller Auflösung, Shutter rolling — [Luxonis IMX708](https://docs.luxonis.com/hardware/sensors/IMX708)
- IMX477 bei voller Auflösung 10 fps (Arducam-Quad-Tabelle) — [Arducam Multi-Camera](https://docs.arducam.com/Raspberry-Pi-Camera/Multi-Camera-CamArray/Multi-Camera-CamArray/)

### Inferences
- Auslese-Versatz (Skew) IMX708: 2592 Zeilen x 26,5 µs ≈ 69 ms. Läuft der Balken entlang der langen Bildseite, entsteht eine Scherung: 5 cm/s → 3,4 mm (34 px), 10 cm/s → 6,9 mm, 20 cm/s → 13,7 mm (137 px) zwischen oberer und unterer Bildzeile. Für maßhaltige Labels und überlappende Bilder ist das störend.
- Bewegungsunschärfe unter 1 px (0,1 mm): Belichtung ≤ 2 ms bei 5 cm/s, ≤ 0,5 ms bei 20 cm/s. Das braucht sehr viel Licht.
- Blitz-Trick: In der schwarzen Box (kein Fremdlicht) Belichtung länger als die Auslesezeit (> ca. 70 ms) wählen und einen kurzen Blitz (≤ 0,5 bis 2 ms) in das Zeitfenster legen, in dem alle Zeilen gleichzeitig belichten. Dann friert der Blitz Bewegung und Scherung ein. Braucht Blitz-Elektronik und präzises Timing; für das IMX477 (ca. 100 ms Auslesung) gilt dasselbe mit längerem Fenster.
- Empfehlung aus den Zahlen: Stop-and-Shoot (Balken anhalten, ca. 0,5 s ruhig, auslösen) ist mit Dauerlicht und ohne Zusatzelektronik machbar und passt zur heutigen Arbeitsweise mit Rollenböcken.

### Gaps
- Offizielle Zeilenzeit/Auslesezeit für IMX708 und IMX477 aus Sony- oder Raspberry-Pi-Dokumenten: nicht gefunden; nur Forenrechnungen.

## 7. Alternativen: USB-UVC-Kameras, gebrauchte Android-Handys, gebrauchte DSLR/Systemkameras

### Takeaway
USB-UVC-Kameras mit 16 MP (z. B. Arducam IMX298) liefern laut Spezifikation nur MJPG/YUY2, also kein Raw und eine nicht steuerbare Kamera-Bildverarbeitung; für stabile Trainingsdaten ungünstig. Zu gebrauchten Pixel-Handys und gphoto2-Kameras hat diese Recherche keine belegten Quellen gefunden; die Bewertung unten ist daher Einschätzung.

### Cited Findings
- Arducam 16 MP IMX298 USB (B0290/A298): 1/2,8", 4656 x 3496, Autofokus 10 cm bis unendlich, UVC, USB 2.0, Ausgabe nur MJPG und YUY2 — [Arducam IMX298 USB](https://www.arducam.com/?p=34314), [Arducam A298](https://www.arducam.com/16mp-autofocus-usb-camera-with-metal-housing-1-2-8-mini-uvc-usb2-0-4k-video-webcam-a298.html), [RobotShop EU](https://eu.robotshop.com/products/arducam-16mp-imx298-usb-camera-module-w-autofocus-built-in-microphone)
- Eine Arducam-Blogseite behauptet "no on-board ISP"; das widerspricht der MJPG-Ausgabe (JPEG-Kodierung braucht Verarbeitung im Modul) und ist vermutlich ein Fehler der Seite — [Arducam Blog](https://www.arducam.com/blog/?p=105914)

### Inferences
- USB-UVC: Vorteil Plug-and-play, ein Pi 5 könnte vier USB-Kameras bedienen (USB 2.0 Bandbreite bei 16-MP-MJPG-Einzelbildern ausreichend, Bildrate niedrig). Nachteil: keine Raw-Daten, Firmware-Schärfung/Rauschfilter nicht abschaltbar, Fokus und Belichtung oft nur eingeschränkt steuerbar. Widerspricht dem Ziel "unverarbeitete, stabile Bilder".
- Gebrauchte Android-Handys (z. B. Pixel mit Camera2-RAW): Raw (DNG) möglich, gute Sensoren, aber vier Geräte mit Akkus, App-Steuerung und OS-Updates, die die Verarbeitung ändern können; Gebrauchtpreise und Synchronisation nicht recherchiert.
- Gebrauchte DSLR/Systemkameras mit gphoto2: echtes Raw, große Sensoren, gute Objektive; aber vier Bodies plus Objektive plus Netzteile übersteigen mit großer Wahrscheinlichkeit 250 bis 400 EUR, und Mechanik-Verschluss verschleißt bei vielen Aufnahmen. Nicht belegt.
- Domänenwechsel: Die heutigen Trainingsbilder kommen vom iPhone 16 (48 MP HEIC, ca. 15 px/mm). Jede neue Kamera bringt einen Domänenwechsel; deshalb sollte die neue Kamera früh feststehen und dann für alle weiteren Trainingsbilder genutzt werden. Camera Module 3 mit DNG und fester Softwareversion erfüllt "Raw, stabil, ohne OS-Verarbeitung" am besten im Budget.

### Gaps
- Gebrauchtpreise Pixel-Handys und DSLRs in Deutschland Dezember 2026: nicht recherchiert.
- Raw-Unterstützung von ELP-USB-Kameras: nicht gefunden.

## 8. Berichte zu IMX708/IMX477 bei Holz- oder Oberflächenprüfung um 0,1 mm/px

### Takeaway
Keine Studie gefunden, die die HQ Camera (IMX477) oder das Camera Module 3 für Holzfehlstellen nutzt. Nächster Treffer ist ein Hobbyprojekt mit Camera Module 3 und Pi 5 zur Oberflächenfehler-Erkennung an Kunststoff.

### Cited Findings
- Hobbyprojekt: Camera Module 3 an Raspberry Pi 5 mit Edge-KI-Anomalieerkennung für Kunststoffoberflächen (UV-Belichtung) — [Hackster](https://www.hackster.io/kutluhan-aktar/ai-driven-plastic-surface-defect-detection-via-uv-exposure-0abbbd)
- Übersichtsartikel zur Holzfehlererkennung: manuelle Sortierung langsam und teuer, Deep Learning als Richtung — [BioResources Review](https://bioresources.cnr.ncsu.edu/resources/review-of-the-current-state-of-application-of-wood-defect-recognition-technology/)
- Röntgen-Bildgebung mit Raspberry-Pi-Kamera (IMX477-Basis), Empfindlichkeit im Bereich 400 bis 700 nm — [arXiv 2602.20668](https://arxiv.org/pdf/2602.20668)

### Inferences
- Für die eigene Entscheidung ist ein kurzer Vorversuch belastbarer als Literatur: ein Camera Module 3 bei 35 cm über einem bekannten Balkenstück mit feinen Rissen, DNG gegen iPhone-Aufnahme vergleichen (Erkennbarkeit, Modell-Ergebnis).

### Gaps
- Keine Veröffentlichungen zu IMX708/IMX477 bei 0,1 mm/px auf Holz gefunden; Suche nur auf Englisch, nicht in Konferenzbänden (z. B. Holztechnik) vertieft.
