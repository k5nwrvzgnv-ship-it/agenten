# Günstige Sensorik für Geometrie, Masse, Dichte und Mechanik im Durchschub-Scanner

Stand 04.12.2026. Baut auf `docs/reports/Scanaufbau mit vier Kameras.md` (Messrad 600 P/R an 65-mm-Rad, Pico-PIO,
zwei Linienlaser, Halt alle 190 mm) und `docs/konstruktion/README.md` (Index C: 20° Neigung, PTFE/PE-UHMW-Leisten,
Messrad innen am Einlaufjoch unten, Schiebekraft 31–264 N je nach Balken und μ) auf und wiederholt sie nicht.
Kennzeichnung: [belegt] mit URL, [Rechnung], [Schätzung], [Bewertung]. Preise sind Momentaufnahmen, nicht im
Warenkorb geprüft. Recherche mit ca. 20 Such-/Abrufschritten; viele Händlerpreise waren nicht direkt abrufbar
(siehe Gaps).

## Welche konkreten Bauteile, welche Genauigkeit, welcher Preis?

### Takeaway
Für Weg, Masse und Profil reichen Bauteile für zusammen grob 60–150 EUR; begrenzend sind nicht die Chips (HX711 und
ADS1232 liefern beide etwa 16–17 rauschfreie Bit), sondern Mechanik: Schlupf am Messrad, Nebenkräfte an den
Wägezellen (Anschlagreibung bei 20° Neigung!) und Laserstreuung im Holz. Der beste zweite Weggeber kostet nichts:
Bildregistrierung der ohnehin überlappenden Kamerabilder.

### Cited Findings
**(a) Weg**
- Optischer Inkrementalgeber 600 P/R, 5–24 V, AB-Phase, 6-mm-Welle: ca. 17,59 EUR (eBay, China-Versand extra); 360-P/R-Variante ca. 8,69 EUR — [eBay 203066360146](https://www.ebay.de/itm/203066360146). Industrieller Nidec RE30E-600 (600 P/R, 24 V): 87,65 EUR netto/Stück bei 5–20 Stück — [RS Online](https://de.rs-online.com/web/p/optische-drehgeber/2444107). [belegt]
- PMW3360 (Maus-Sensor): max. 250 ips (= 6,35 m/s) typ., 12.000 CPI, Beschleunigung 50 g, Lift-off wählbar 2 oder 3 mm bzw. manuell kalibrierbar — [Datenblatt PixArt V1.50 via LCSC](https://wmsc.lcsc.com/wmsc/upload/file/pdf/v2/lcsc/2404021016_PixArt-PMW3360DM-T2QU_C20612443.pdf); 250 ips = 6,35 m/s — [TechPowerUp](https://techpowerup.com/review/ploopy-mouse/5.html). [belegt]
- PMW3360-Modul fertig: 31,41 USD bei Lectronz (Bestand 60, ältere Momentaufnahme „ausverkauft“) — [Lectronz](https://lectronz.com/products/593); Tindie-Module eingestellt — [Tindie](https://www.tindie.com/products/jkicklighter/pmw3360-motion-sensor); nackter Chip 26,48 USD (1 Stk., LCSC, im Abruf 0 auf Lager) — [LCSC](https://www.lcsc.com/product-detail/C20612443.html); offene Platine mit 3,3/1,8-V-Logik — [GitHub siderakb/pmw3360-pcb](https://github.com/siderakb/pmw3360-pcb). [belegt]
- Pimoroni PAA5100JE „Near Optical Flow“: Arbeitsabstand 15–35 mm, 242 fps, max. 1,14 m/s bei 25 mm Abstand, SPI, Python-Bibliothek `pmw3901-python` (`from pmw3901 import PAA5100`), Raspberry-Pi-kompatibel; Preis im Abruf nicht sichtbar — [Pimoroni](https://shop.pimoroni.com/en-us/products/paa5100je-optical-tracking-spi-breakout). [belegt]
- Erfahrung PMW3901 am Boden-Roboter: Fehler „ca. 10 %“, abhängig von der Oberfläche; IR-LED-Beleuchtung verbesserte Tracking deutlich (Forenbericht, anekdotisch) — [Pimoroni Forum](https://forums.pimoroni.com/t/pmw3901-optical-flow-for-ground-based-robot/13600/4). Optical-Flow-Sensoren liefern Pixel/Zeit, Umrechnung in Weg braucht den Abstand zur Fläche — [PX4 Doku](https://docs.px4.io/v1.14/en/sensor/pmw3901). [belegt, schwach]

**(c) Masse**
- ADS1232 (TI): rauschfreie Auflösung ca. 85.000 Counts = 16,3 Bit (1-kΩ-Brücke, 10 mV Signal, Gain 128), mit gleitendem Mittel x4 ca. 135.000 Counts = 17,1 Bit — [TI Datenblatt SBAS350](https://www.ti.com/document-viewer/lit/html/SBAS350G/GUID-365E43F1-752C-446C-8F9F-37725BD8DF15). [belegt]
- HX711: Nutzer berichten ca. 16–17 effektive Bit, 100–200 mg Zittern an einer 5-kg-Zelle — [Arduino Forum](https://forum.arduino.cc/t/noise-reduction-and-adc-precision-tips-for-stm32l031k6-hx711-weighing-system/1453873), [Arduino Forum Tests](https://forum.arduino.cc/t/hx711-noise-free-resolution-tests/351959). Ein Nutzer fand den ADS1232 ungefiltert sogar verrauschter als den HX711 — [TI E2E](https://e2e.ti.com/support/data-converters-group/data-converters/f/data-converters-forum/836296/ads1232-ads1232). TI: Messgenauigkeit hängt an der Wägezelle, nicht am ADC — [TI E2E](https://e2e.ti.com/support/data-converters-group/data-converters/f/data-converters-forum/1514864/ads1231-hx711-replacement). [belegt, Forenqualität]
- HX711-Modul ab ca. 3,80 EUR; Joy-iT SEN-HX711-01-Set 7,01 EUR + 2,95 Versand (laut Suchergebnis-Ausschnitt, Seiten nicht einzeln geprüft) — Suchtreffer BerryBase/Pollin, [BerryBase Wägezelle 50 kg](https://www.berrybase.de/waegezelle-allgemein-50kg). Kits „100 kg Wägezelle + HX711“ auf eBay ohne sichtbaren Preis — [eBay 233665173839](https://www.ebay.de/itm/233665173839). [belegt, schwach]
- Plattform-(Single-Point-)Wägezellen: Bosche H30A, Nennlasten 15–300 kg, Klasse C3 — [Datenblatt H30A](https://www.mikrocontroller.net/attachment/361296/H30A.pdf); Bosche H44A-C3-0100 (100 kg, C3, IP65, ohne Preis) — [casscale](https://casscale.net/products/bosche-single-point-load-cell-h44a/?lang=en); H40A/H30A 200 kg C3 je 55,00 EUR in einer nutzergenerierten Tabelle unbekannten Datums — [Google Sheet](https://docs.google.com/spreadsheets/d/1IpajkE9Aq-uuyTZyK-9AwneivAjbCIJxAW9S5cFhMcU/edit). Mettler-Toledo-Zellen 100 kg (z. B. SLP845-100kg C3, MT1241) existieren, Preise nicht abgerufen — [mt.com](https://www.mt.com/ch/de/home/products/Industrial_Weighing_Solutions/load-cell-and-weigh-module/single-point-load-cell/load-cell-slp845-100kg-3m-c3-y-11000-72244423.html). Fertige Plattformwaage Kern SFB 100K10HIP (100 kg, 10.000 Teilungen) bei RS gelistet — [RS](https://de.rs-online.com/web/p/waagen/0921045). [belegt]

**(b) Laserprofil (Ergänzung zu Bericht)**
- Offene Pi-Laserscanner: FabScanPi (AGPL, Pi + Pi-Kamera, Web-UI) — [GitHub FabScanPi-Server](https://github.com/zogtrog/FabScanPi-Server); `giulioz/laser-scanning` findet die Linie per OpenCV-HSV-Schwelle — [GitHub](https://www.github.com/giulioz/laser-scanning/blob/master/scanner.py); UMN-Projekt Pi 4B + IMX519 + Drehteller, nur relative Genauigkeit — [UMN](https://conservancy.umn.edu/items/f8d24cf9-1db6-4ee1-a7ee-f5d677a81698); Genauigkeit hängt v. a. an Kalibrierung und Mechanik — [NSF-Paper](https://par.nsf.gov/servlets/purl/10174305). Gemessene mm-Genauigkeiten dieser Pi-Bauten fand die Suche nicht. [belegt]

### Inferences
- **Messrad-Auflösung ist kein Thema, Schlupf schon** [Bewertung]: 600 P/R auf 65 mm = 0,085 mm/Schritt (Bericht). Ein Plastik-Billiggeber für 17,59 EUR genügt; ein Industriegeber (87 EUR) bringt bessere Lager/Dichtung gegen Holzstaub, nicht mehr Genauigkeit.
- **Magnetische Absolutgeber (AS5600/AS5047 u. ä.)** wären eine staubunempfindliche Alternative zum optischen Geber; Preise/Daten nicht recherchiert [Schätzung].
- **Maus-Sensor PMW3360 passt schlecht** [Bewertung]: Lift-off 2–3 mm verlangt, dass die Optik wenige mm über der Fläche läuft; sägeraues, gerissenes Altholz mit Nagellöchern schwankt um mehr als das. Ginge nur auf einer gefederten Kufe, die über das Holz schleift (Verschleiß, Splitter). **PAA5100JE (15–35 mm) ist die geeignetere Bauart**, aber 1,14 m/s Grenze reicht (Schieben 5–20 cm/s), Genauigkeit laut Foren um 10 % → nur als Plausibilitäts-/Schlupfwächter, nicht als Maßstab.
- **Kamera-Optical-Flow als zweiter Weggeber ist die beste Option** [Rechnung/Bewertung]: Oben/unten überlappen die Bilder je Halt um ca. 60 % (Bericht). Phasenkorrelation (OpenCV `phaseCorrelate`) zwischen aufeinanderfolgenden Halten liefert den Versatz mit ~0,1–0,5 px Genauigkeit [Schätzung]; bei 10 px/mm sind das 0,01–0,05 mm je Halt, über 19 Halte bei unabhängigen Fehlern ~0,05–0,2 mm [Rechnung]. Systematisch begrenzt durch den Maßstab px/mm (Abstand per Laser, 0,3 %-Ziel ≈ 11 mm auf 3,6 m) [Rechnung]. Damit ist die Kamera als Längenmaß etwa so gut wie ein kalibriertes Messrad, aber schlupffrei; das Messrad bleibt für das Auslösen nötig.
- **Wägezellen-Auflösung** [Rechnung]: C3 = 3000 Teilungen nach OIML; eine 100-kg-C3-Zelle hat damit ~33 g Eichteilung; 16 rauschfreie Bit auf 200 kg Messbereich ≈ 3 g. Die Kette erreicht im Stillstand realistisch ±50–200 g für 25–90 kg, also 0,1–0,5 % [Schätzung]. Billige Halbbrücken-„Personenwaagen“-Zellen (4 × 50 kg) sind schlechter (Kriechen, Temperatur, Querlast): 0,5–1 % [Schätzung].
- **Gesamtkosten Grundausstattung** [Schätzung]: Geber 18, PAA5100JE ~25–30, 2 × Single-Point-Zelle 200 kg ~110 (oder 4 × 50-kg-Halbbrücke + HX711 ~10–15), 2 × HX711 ~8, Kraftzelle S-Typ für Schiebegriff ~15–30 (nicht recherchiert), IMU ~10–30 (nicht recherchiert).

### Gaps
- Keine abrufbaren Shop-Preise (Reichelt, BerryBase, AZ-Delivery, Conrad) für 600-P/R-Geber, 100/200-kg-Single-Point-Zellen, S-Kraftzellen, IMUs (BNO085/ICM-20948), AS5600; Händlerseiten wurden nicht im Einzelnen abgerufen.
- Preis PAA5100JE nicht sichtbar.
- Keine gemessene mm-Genauigkeit eines DIY-Pi-Laserprofils an Holz gefunden (nur Sandak & Tanaka 2003, im Bericht zitiert).
- Keine Messwerte zum Schlupf von O-Ring-Messrädern auf Holz gefunden.

## Wie ansteuern (Pi/Pico, Bibliotheken, Repos)?

### Takeaway
Pico zählt den Geber per PIO und liest die HX711 (Bit-Banging, 10/80 Hz), Pi 5 macht Bildregistrierung und
Laserlinienauswertung in Python/OpenCV; der Optical-Flow-Sensor hängt per SPI direkt am Pi mit Pimorionis
Python-Bibliothek.

### Cited Findings
- Pico-PIO-Beispiel `quadrature_encoder` zählt den Geber ohne CPU-Last — (Bericht) [Pico PIO Encoder](https://fabacademy.org/2026/labs/ulb/students/Michel-Osee/code/RP2040/pio_quadrature_encoder/quadrature_encoder.pio). [belegt]
- PAA5100JE / PMW3901 per SPI, Bibliothek `pimoroni/pmw3901-python` — [Pimoroni](https://shop.pimoroni.com/en-us/products/paa5100je-optical-tracking-spi-breakout). [belegt]
- PMW3360: Treiber existiert u. a. in Nordic nRF Connect SDK (Referenz für Registerfolge, SROM-Upload) — [Nordic Doku](https://nrfconnectdocs.nordicsemi.com/ncs/latest/nrf/drivers/pmw3360.html). [belegt]
- ADS1232 ist zum HX711 nicht pinkompatibel; nächste Verwandte sind ADS1231/ADS1232 — [Arduino Forum](https://forum.arduino.cc/t/ads1231-vs-hx711-as-adc-for-load-cells/222135). [belegt]
- Laserlinie: OpenCV-Farbschwelle wie in `giulioz/laser-scanning` — [GitHub](https://www.github.com/giulioz/laser-scanning/blob/master/scanner.py); FabScanPi als Referenzimplementierung für Kalibrierung Laserebene/Kamera — [GitHub](https://github.com/zogtrog/FabScanPi-Server). [belegt]

### Inferences
- **Architektur** [Bewertung]: Ein Pico (USB an Pi A) bündelt alle Echtzeit-Sensoren: Geber (PIO), 1–2 HX711 (je 2 GPIO), Kraftzelle am Schiebegriff (dritter HX711), Taster. Er sendet Zeilen `t, zaehler, masse_roh_1, masse_roh_2, kraft_roh` an Pi A. Rechnung und Kalibrierung in Python auf dem Pi (testbar, ohne Netz, passend zu den Projektkonventionen).
- **HX711 auf 80 Hz** (RATE-Pin) für dynamische Auswertung, 10 Hz für statisches Wiegen (bessere Rauschunterdrückung) [Schätzung, Datenblattwerte nicht abgerufen].
- **Laserprofil-Pipeline** [Bewertung]: Laserbild (nur Laser an) → je Bildspalte Schwerpunkt der Linie (Subpixel, z. B. Gauß-Fit über Rotkanal) → über Kalibrierung (ChArUco + Ebenen-Fit der Laserebene aus 3–5 Stellungen einer ebenen Tafel) in mm-Koordinaten der Station → Polylinie des Querschnitts. Dazu reicht numpy/OpenCV, keine neuen Pakete außer OpenCV (falls nicht vorhanden: Jans Okay nötig).
- **Dichte Profile statt 19 Schnitte** [Bewertung]: Ein reines Laserbild braucht keinen Stillstand (kurze Belichtung, helle Linie, dunkle Box). Während des Schiebens mit 30–50 fps nur den Laser aufnehmen ergibt bei 10 cm/s alle 2–3 mm einen Querschnitt [Rechnung] — wichtig für Volumen, Zapfenlöcher und Krümmung (siehe unten). Rolling Shutter schert die Linie nur längs, der Querschnitt bleibt ok [Bewertung].

### Gaps
- Kein geprüftes MicroPython-/C-Repo für HX711 auf dem Pico in dieser Recherche abgerufen (es gibt viele, nicht verifiziert).
- PMW3360 braucht einen proprietären SROM-Blob; Verfügbarkeit/Lizenz nicht geprüft.

## Wie genau wird die Rohdichte aus DIY-Masse und Laserprofil?

### Takeaway
Messtechnisch sind ±1–1,5 % erreichbar (Masse 0,3–0,5 %, Volumen 0,8–1 %); die echten Fehler sind systematisch:
Holzfeuchte (Größenordnung 0,5–1 % Dichte je % Feuchte), Zapfenlöcher/Bohrungen/Risse (je bis ~1 % Volumen) und das
Wiegen am gekippten Anschlag (Reibung kann bis ~7 % der Last abfangen). Mit Feuchtemessung je Balken und Wiegen
in senkrechter Richtung ohne Anschlagkontakt sind ±2–3 % realistisch [Schätzung].

### Cited Findings
- Dichte zerstörungsfrei durch Wiegen und Ausmessen; Brookhuis MTG 960 = MTG mit Waage (Dichte + dynamische Steifigkeit über Längsresonanz), MTG 920 ohne Waage — [Napier CWST Grading machines](https://blogs.napier.ac.uk/cwst/grading-machines-speeds/), [Napier TG1](https://blogs.napier.ac.uk/cwst/tg1/). [belegt]
- EN 384 rechnet Prüfwerte auf die Bezugsfeuchte 12 % um; die Fassung 2016 gibt die Anpassungen als Gleichungen, Anwendungsbereich etwa 8–18 % Feuchte — [iTeh EN 384:2016 Muster](https://cdn.standards.iteh.ai/samples/38070/98536ce4a53b452ebf187910834911ea/SIST-EN-384-2016.pdf), [iTeh EN 384 FprA2](https://standards.iteh.ai/catalog/standards/cen/7430a373-9772-4937-a3aa-cda9d18928b1/en-384-2016a1-2018-fpra2). Der genaue Korrekturfaktor für Dichte war nicht abrufbar. [belegt, unvollständig]
- Umrechnung Dichte bei Feuchte w → Darrdichte/Basisdichte braucht Fasersättigung und Volumenschwindmaß; empirisch D_basis = 0,828 × D_12 — [JRC / bioRxiv](https://www.biorxiv.org/content/10.1101/274068.full.pdf), [JRC Repository](https://publications.jrc.ec.europa.eu/repository/handle/JRC112083). Oberhalb ca. 30 % Feuchte ändert sich das Volumen nicht mehr — [FPL GTR-76](https://webharvest.gov/peth04/20041015060522/http://www.fpl.fs.fed.us/documnts/fplgtr/fplgtr76.pdf). [belegt]
- Baumkante wird als projizierte Breite k bezogen auf die Querschnittsseite gemessen: K = (h−h1)/h bzw. (b−b1)/b — [HPT Fachkunde Zimmerei, ÖNORM DIN 4074-1 Auszug](https://www.hpt.at/sites/default/files/fileadmin/documents/SchulbuchPlus/165815_SBP_Fachkunde_fuer_Zimmerei_1/S._22_Sortiermerkmale_Nadelholz.pdf). [belegt]

### Inferences
- **Fehlerrechnung Beispiel** [Rechnung]: Balken 200 × 160 × 3000 mm, V = 0,096 m³, bei 470 kg/m³ m = 45 kg.
  - Querschnitt per Laser ±1 mm je Seite: 0,5 % + 0,63 %; Länge ±5 mm (Messrad/Kamera): 0,17 %. Volumen (quadratisch addiert) ≈ 0,82 %.
  - Masse ±0,15 kg (zwei Single-Point-Zellen, statisch): 0,33 %.
  - Rohdichte (zufällig) ≈ √(0,82² + 0,33²) ≈ 0,9 %. Mit ±2 mm Querschnittsfehler (raues Altholz) ≈ 1,7 %.
  - Bei kleinem Balken 1,0 m, 120 × 100: ±1 mm ergibt 0,83 % + 1 % → Dichte ≈ 1,4 %.
- **Volumen richtig definieren** [Bewertung]: Laserprofil liefert die Hüllkontur. Baumkante ist im Profil enthalten (fehlendes Holz an der Ecke wird mitgemessen, gut). Nicht im Profil: innere Hohlräume, Zapfenlöcher und Bohrungen zwischen den Profilschnitten, tiefe Risse. Ein Zapfenloch 60 × 120 × 100 mm = 0,72 l ist 0,75 % von 96 l [Rechnung]; drei davon 2,2 %. Gegenmittel: dichte Profile im Lauf (alle 2–3 mm), Löcher aus den Kamerabildern segmentieren (Fläche × angenommene/gemessene Tiefe, Tiefe per Laser nur, wenn die Linie hineinfällt) und abziehen; Risse vernachlässigen (Volumenanteil klein [Schätzung]).
- **Wiegen am gekippten Anschlag ist die größte versteckte Falle** [Rechnung]: Bei 20° wirkt G·sin20° = 0,34 G als Normalkraft auf den Anschlag. Haftreibung am Anschlag kann in Richtung „senkrecht zur Bodenleiste“ bis μ·0,34 G aufnehmen, also bei μ = 0,2 bis 6,8 % der Last, die an Zellen unter den Bodenleisten vorbeigeht. Wägezellen nur unter den Bodenleisten messen deshalb nicht G·cos20° zuverlässig. Lösungen: (1) ganze Station/ganzes Segment samt Anschlag senkrecht auf Zellen stellen (misst die Summe aller Auflagekräfte = G, unabhängig von inneren Reibkräften) — braucht aber, dass der Balken ganz auf dem gewogenen Teil liegt (bis 3,6 m!); (2) **eigener Wiegeschritt vor dem Einlauf**: zwei Wiegeböcke (Schneide/Rundholz quer, keine Neigung), je eine Plattformzelle; Summe = Masse, Verhältnis = Schwerpunktlage [Bewertung, empfohlen].
- **Schwerpunkt aus zwei Auflagern** [Rechnung]: x_S = x_1 + L_A · F_2/(F_1+F_2). Bei 0,2 % Kraftfehler und 2 m Auflagerabstand ±4 mm. Ein Schwerpunkt deutlich neben der Längsmitte zeigt Dichtegefälle, Fäulnis, Metall oder einseitige Ausnehmungen; nützlich als Plausibilität gegen das Laservolumen [Bewertung].
- **Feuchte** [Rechnung mit Annahme]: Masse wächst mit (1+u). Zwischen u = 12 % und 18 %: Masse +5,4 %. Das Volumen quillt unterhalb Fasersättigung mit; nimmt man ein Volumenquellmaß von ~0,3–0,5 % je % Feuchte an [Schätzung, nicht belegt], steigt die Rohdichte um ca. 2,4–3,6 % auf diese 6 % Feuchte, also rund 0,4–0,6 % je % Feuchte. Altholz aus Innenräumen liegt typisch nahe 10–15 % [Schätzung]. Ohne Feuchtemessung ist der Feuchtefehler damit größer als der Messfehler. Ein Widerstands-Feuchtemesser (±1–2 % Feuchte [Schätzung]) je Balken an 3 Stellen und Umrechnung auf 12 % nach EN 384 behebt das weitgehend.
- **Dynamisches Wiegen beim Durchschub** [Bewertung]: Möglich nur, wenn der gewogene Abschnitt den Balken ganz trägt; beim Handschieben überlagern Schubkraftschwankungen (31–264 N, also bis ~30 % von G) die Auflagerkraft, sofern die Schubrichtung nicht genau parallel zur Wägeebene liegt. Industrie (Weinig EScan) wiegt dynamisch auf Förderern mit gleichmäßigem Lauf; für Handschub statisch wiegen, mit HX711 10 Hz über 2–3 s mitteln.

### Gaps
- Exakter Feuchte-Korrekturfaktor für Dichte nach EN 384 (oft zitiert 0,5 % je 1 % Feuchte) nicht belegt abrufbar — als ungeprüft behandeln.
- Volumenquellmaße für typische Altholzarten (Fichte, Kiefer, Eiche) nicht recherchiert.
- Keine Studie gefunden, die Rohdichte aus DIY-Waage + Laserprofil an Altholz validiert.

## Was zeigen Paper und Maker-Projekte, was kostet das Industrievorbild?

### Takeaway
Industrie sortiert nach Dichte plus dynamischem E-Modul (Längsresonanz oder Laserinterferometer), gewogen oder
per Röntgen; Preise gibt keiner der Hersteller öffentlich an. Das Kernprinzip (Masse + Länge + Eigenfrequenz) lässt
sich mit Wägezellen, Messrad und einem Mikrofon für wenige Euro nachbauen.

### Cited Findings
- Weinig EScan: dynamischer E-Modul per Laserinterferometer im Durchlauf, Dichte aus dynamischer Wägung + Maßen (optionale Wiegestation) oder per Röntgen (SOLID SCAN 4000), Festigkeitsklasse aus E und Dichte, Biegefestigkeit über statistische Modelle; bis 180 Bretter/min; Ausrichtung ±5 mm; Preis nur auf Anfrage; Prüfung nach EN 14081 — [Weinig EScan](https://www.weinig.com/en/solid-wood/scanner-systems/solid-scan-e-mod.html). [belegt]
- MiCROTEC Viscan (Plus, Compact): bis 240 Takte/min, Breite bis 300 mm, Dicke bis 120 mm, Festigkeitssortier-Zulassung; Preis nur per Kontaktformular — [MiCROTEC Viscan](https://microtec.eu/en/products/viscan). VISCAN-Portable für kleine/mittlere Sägewerke, Kosten deutlich reduziert und teilbar, als Sortiermaschine zertifiziert März 2014 — [Rosewood/Cesefor](https://v4.admin.rosewood.cesefor.com/en/node/718). [belegt]
- Brookhuis MTG 960, MTG 920 und mtgBATCH auf der Liste der nach EN 14081 für maschinengesteuerte Sortierung zugelassenen Maschinen (Stand 16.07.2025, UK/IE-Sicht) — [Napier TG1](https://blogs.napier.ac.uk/cwst/tg1/). [belegt]
- Laser-Tracheideneffekt kombiniert mit dynamischer Anregung und Wägung in einer Sortiermethode — [Eur J Wood Prod 2016, s00107-016-1102-6](https://link.springer.com/article/10.1007/s00107-016-1102-6). [belegt]
- Altholz: wiederverwendete Fichte 48 × 98 mm — Korrelation statischer E-Modul zu Biegefestigkeit 0,67; Ultraschall höchste Korrelation (R = 0,6), andere Verfahren R < 0,3; visuelle Sortierung unterschätzt die Steifigkeit oft — (Suchergebnis-Ausschnitt, Quelle [proceedings.com](https://www.proceedings.com/content/080/080513-0427open.pdf), nicht im Volltext geprüft). Green, Falk & Lantz 2001 (Douglasie 6×8 Zoll, rückgebaut): gute Korrelation Längs-Stoßwellen-E zu statischem E; Kernrisse senken mittlere Biegefestigkeit um etwa 15 %, aber nicht den E-Modul — [FPL Green et al. 2001](https://webarchive.library.unt.edu/eot2008/20090305004538/http:/www.fpl.fs.fed.us/documnts/pdf2001/green01a.pdf). Smith (Northumbria 2012): Jahrringzahl plus Dichte als Prädiktor für E-Modul von Altholz — [Northumbria](https://nrl.northumbria.ac.uk/id/eprint/21436). Huber et al. 2025 (Preprint, 56 ganze Altholzbalken; CT-Dichte- und Faserfelder, visuelle Sortierung INSTA 142/UNI 11119/NS 3691-3, Längs- und Querschwingung, Vierpunktbiegung; Korrelationswerte auf der Seite nicht genannt) — [Zenodo 17704806](https://zenodo.org/records/17704806). [belegt]
- EN 338:2016 nennt je Klasse 5-%-Quantil ρk und Mittelwert ρmean der Dichte — [Napier](https://blogs.napier.ac.uk/cwst/strength-classes-not-in-en338/), [iTeh EN 338](https://standards.iteh.ai/catalog/standards/cen/492c108d-268a-4cbd-9b59-3f31792887c5/en-338-2016). Werte (C24 ρk 350 / ρmean 420 kg/m³) nur aus Gedächtnis bzw. Engineering Toolbox („typical density 420“) — [Engineering Toolbox](https://engineeringtoolbox.com/amp/structural-softwood-strength-classes-d_1804.html); nicht gegen die Norm geprüft. [belegt, schwach]

### Inferences
- **Industriemaße passen nicht zu Balken** [Bewertung]: Viscan ist für Dicke bis 120 mm ausgelegt, die Projektbalken haben bis 180 mm. Die Industrie-Linien zielen auf Brettware im Takt, nicht auf Altholzbalken mit Nägeln.
- **Günstig knacken: MTG-Prinzip selbst bauen** [Rechnung/Bewertung]: E_dyn = ρ · (2 · L · f₁)². Beispiel L = 3,0 m, ρ = 450 kg/m³, E = 11.000 MPa → Schallgeschwindigkeit √(E/ρ) ≈ 4.940 m/s, f₁ ≈ 820 Hz; bei 1,0 m ≈ 2.470 Hz. Hammerschlag auf die Stirn, USB-Mikrofon oder Piezo am Pi, FFT über 0,5 s. f ist auf <0,5 % bestimmbar [Schätzung]; der Fehler von E folgt dann fast nur aus ρ (1–3 %) und L (<0,2 %). Kosten ein Mikrofon (~10–20 EUR [Schätzung]). Masse, Länge und Volumen liefert der Scanner ohnehin. Damit stehen die beiden Hauptparameter der Industriesortierung (Dichte, E_dyn) im Datensatz — als Forschungsdaten, nicht als zugelassene Sortierung.
- Gemessen werden sollte der Balken dafür frei gelagert (auf den Wiegeböcken, nicht eingeklemmt am Anschlag) [Bewertung].
- Zapfenlöcher, Kerven und Bohrungen stören die Längsresonanz nur wenig, die Dichte über das Volumen aber direkt [Bewertung].

### Gaps
- Keine öffentlichen Preise für Weinig EScan, MiCROTEC Viscan/Viscan-Portable oder Brookhuis MTG 960 gefunden (nur „auf Anfrage“). Wer Zahlen braucht: Angebot anfragen oder TU Braunschweig (Goldeneye-Nutzer) fragen.
- Keine konkreten R²-Werte Dichte → Festigkeit für Altholz abgerufen.

## Einbau in den Durchschub-Aufbau, Krümmung, Verdrehung, Baumkante, Kraft beim Schieben, Risiken

### Takeaway
Krümmung, Verdrehung und Baumkante lassen sich aus dichten Laserprofilen direkt nach DIN-4074-Definition messen
(Pfeilhöhe auf 2.000 mm, Baumkante als Anteil der Seite); eine IMU ist nur ein billiger Zusatzwächter, und die
Schiebekraft taugt eher als Klemm-/Sicherheitssignal als als Formmaß.

### Cited Findings
- ÖNORM DIN 4074-1 (Auszug), Kanthölzer und hochkant beanspruchte Bretter/Bohlen: Baumkante S7/S10 bis 1/3, S13 bis 1/4; Längskrümmung S7 bis 12 mm, S10 und S13 bis 8 mm; Verdrehung S7 bis 12 mm, S10/S13 bis 8 mm; Krümmung bleibt bei nicht trockensortiertem Holz unberücksichtigt. Verdrehung und Längskrümmung als Pfeilhöhe an der Stelle größter Verformung, bezogen auf 2.000 mm Messlänge. Für Bretter/Bohlen/Latten: Verdrehung 2 mm (S7) bzw. 1 mm (S10/S13) je 25 mm Breite, Querkrümmung bis 1/20, 1/30, 1/50. Weitere: Äste bis 3/5, 2/5, 1/5; Schwindrisse bis 3/5, 1/2, 2/5; Faserneigung bis 16/12/7 % — [HPT Fachkunde Zimmerei S. 22](https://www.hpt.at/sites/default/files/fileadmin/documents/SchulbuchPlus/165815_SBP_Fachkunde_fuer_Zimmerei_1/S._22_Sortiermerkmale_Nadelholz.pdf). [belegt, Lehrbuchauszug, nicht Normtext]
- KVH-Vereinbarung (März/April 2026) nennt S10 und verweist auf DIN 4074-1 — [Holzbau Deutschland](https://www.holzbau-deutschland.de/fileadmin/user_upload/eingebundene_Downloads/2026-04-02_KVH-Vereinbarung.pdf). [belegt]
- Weinig EScan verlangt Ausrichtung ±5 mm (Hinweis, dass Lagefehler auch industriell die Messung stören) — [Weinig](https://www.weinig.com/en/solid-wood/scanner-systems/solid-scan-e-mod.html). [belegt]

### Inferences
- **Baumkante (g)** [Rechnung/Bewertung]: Aus jedem Laserquerschnitt Rechteck-Soll (aus den vier Flächengeraden) minus Ist-Kontur → je Ecke h−h1 bzw. b−b1 → K. Bei 1 mm Profilfehler auf 160 mm Seite ist K auf ±0,006 genau, weit unter den Stufen 1/4 und 1/3. Risiko: der schräge Laser sieht die abgerundete Ecke eventuell nicht ganz (Abschattung). Gegenmittel: beide Laser überlappen an jeder Ecke; Kamerabild (Rinde, Farbe) als zweite Quelle. Wahnkante = Baumkante mit Rinde → Klasse für YOLO, Lage aus Laser.
- **Verdrehung (f)** [Rechnung]: Jeder Querschnitt liefert den Winkel der Unterseite. Verdrehung 8 mm auf 2 m über eine 180-mm-Fläche entspricht 2,5° Winkeländerung; aus einer 180-mm-Laserlinie mit ±0,5 mm ist der Winkel auf ~±0,2° bestimmbar [Rechnung] → Verdrehung auf ~±0,7 mm genau. Aber: Ein verdrehter Balken liegt auf ebenen Leisten auf drei Punkten und kippelt beim Schieben; der Winkel relativ zur Leiste ist deshalb nicht die Verdrehung selbst. Lösung: Verdrehung als Differenz der Flächenwinkel zueinander zwischen Schnitten nach Abzug der Starrkörperdrehung, die aus dem Vergleich mehrerer Flächen (oben vs. unten vs. Seiten) folgt; einfacher: Winkel der Oberseite minus Winkel der Unterseite ist lagefrei, misst aber nur Querschnittsverzug, nicht Verdrehung. Ehrlich: Für echte Verdrehung braucht es eine Referenz, die mitfährt → IMU.
- **IMU am Balken (f)** [Bewertung]: Eine IMU (z. B. BNO085, Typ/Preis nicht recherchiert) mit Klemme/Magnet an der Stirnseite misst die Rollage des Balkenendes über den Vorschub. Kombiniert mit dem Laser (Rollage der Fläche an der Kameraebene) ergibt die Differenz die Verdrehung zwischen Balkenende und aktuellem Schnitt — mitgeführte Referenz, ~0,1–0,5° statisch [Schätzung], also ±0,3–1,5 mm auf 180 mm. Einfacher Ersatz: zweite ArUco-Marke auf der Stirn, von einer festen Kamera beobachtet.
- **Längskrümmung/Säbelwuchs (f)** [Bewertung]: Der Balken gleitet am Anschlag und auf den Leisten. An der Kameraebene misst der Laser den Abstand Fläche–Bezugsebene. Liegt der Balken an zwei Punkten vor und hinter der Station an, ist dieser Abstand die Pfeilhöhe gegenüber der Sehne der Auflager (Prinzip der Wanderbasis-/Pfeilhöhenmessung, wie bei Gleisgeometrie bekannt; Quelle nicht recherchiert). Wechseln die Auflagepunkte, ändert sich die Sehne; die Rückrechnung braucht dann ein Modell (welche Punkte tragen). Robuster: Lage des Querschnittsmittelpunkts je Schnitt aus dem Laser + IMU-Gierwinkel bzw. Bildregistrierung oben (seitlicher Versatz der Textur zwischen Halten). Die Konstruktions-README nennt das schon als ungeprüfte Idee; hier nichts Belegtes gefunden.
- **Kraft beim Schieben (e)** [Bewertung]: S-Kraftzelle (oder Biegebalken) zwischen Griff und einer Schiebeplatte an der Balkenstirn, HX711 am Pico. Erwartet 31–264 N (README). Schwankungen kommen von Haft/Gleit-Wechsel, Splittern, Nägeln, Sand und Bedienung; Krümmung zeigt sich nur als Anstieg, wenn der Balken am Anschlag klemmt. Nutzen: (1) Reibwert μ = F/(G·(cos20° + sin20°)) beim gleichmäßigen Schieben mit bekannter Masse → misst die Reibwerte, die die README als offene Frage nennt; (2) Klemm- und Stoßerkennung; (3) Hinweis auf Nagel/Metall an der Unterseite (Kratzen = Kraftspitzen). Als Formmaß schwach, keine Quelle gefunden.
- **Messrad unten zwischen den Bodenleisten (Einbau)** [Bewertung]: Vorteil: Last aus G·cos20° hilft der Andruckfeder nicht, das Rad muss mit eigener Feder gegen die Unterseite drücken; Unterseite oft am schmutzigsten (Sand, Mörtelreste) → Schlupf und Verschmutzung. Mit Kamera-Registrierung als Kontrolle ist das tragbar; Abweichung > 1 % zwischen Rad und Bild als Fehlermeldung.
- **Wiegeböcke vor dem Einlauf** [Bewertung]: zwei Böcke mit je einer Single-Point-Zelle (200 kg) und einem querliegenden Rundstab, Abstand verstellbar ~0,6–2,5 m. Balken auflegen → Masse, Schwerpunkt, Klopfton (E_dyn) → dann auf die Bahn. Kostet einen Handgriff, vermeidet alle Neigungs-/Reibungsfehler.
- **Risiken** [Bewertung]: (1) Querkräfte beim Auflegen (25 % Stoß laut README) überlasten 50-kg-Zellen → Überlastanschlag vorsehen, 200-kg-Zellen wählen; (2) Kriechen/Temperatur → vor jedem Balken Tara; (3) Laser auf dunklem, nassem oder verwittertem Holz streut (Bericht), Profilfehler eher 1–2 mm als 0,3 mm; (4) Löcher zwischen Profilschnitten fehlen im Volumen; (5) Holzfeuchte dominiert den Dichtefehler; (6) PAA5100/PMW3360 verlieren auf Rissen/Nagellöchern die Spur; (7) Mehr Sensoren = mehr Kabel an einer Anlage, an der geschoben und gestoßen wird.

### Gaps
- DIN-4074-1-Grenzwerte nur aus einem österreichischen Lehrbuchauszug (ÖNORM DIN 4074-1), nicht aus dem Normtext; Messregeln für Altholz (Sortierung nach DIN 4074-1 gilt für neues Schnittholz) nicht geprüft.
- Keine Quelle zu Schiebekraft/Reibkraft als Formsignal, keine zu IMU-Verdrehungsmessung an Bauholz gefunden.
- Keine Preise/Datenblätter für IMU, S-Kraftzelle, Holzfeuchtemesser in dieser Recherche abgerufen.
