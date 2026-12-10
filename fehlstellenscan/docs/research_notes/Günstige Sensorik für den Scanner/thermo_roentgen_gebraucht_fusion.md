# Thermografie, Röntgen/Gamma, Gebrauchtmarkt und Sensorfusion für den handgeschobenen Vierseiten-Altholzscanner

Stand: Recherche 04.12.2026 (19 Such-/Abrufschritte, Zeitbudget begrenzt). Kennzeichnung: [belegt] mit URL,
[Rechnung], [Schätzung], [Bewertung]. Preise sind Listen-/Angebotspreise aus Suchtreffern, meist USD, keine
bestätigten Verkaufspreise. Markt der Industrie-Kappscanner steht in docs/markt-kappscanner.md und wird hier nicht
wiederholt.

## (a) Thermografie: Bauteile, Preise, Treiber und Belege an Holz

### Takeaway
Thermografie ist für unter 300 EUR je Kanal mit offenen Linux-Wegen zu haben (MLX90640 ~70 USD, Lepton 3.5 auf
PureThermal ~250 USD, TC001/P2 Pro 256x192 ~200 USD). Die Belege an Holz sind dünn und meist Laborversuche mit
aktiver Erwärmung: Äste, Risse, Klebfehler bis wenige Millimeter Tiefe. Für einen handgeschobenen Durchlauf ist sie
ein Zusatzsignal (Oberflächenrisse, Feuchte-Unterschiede, evtl. Metall), kein Ersatz für Farbe/Laser.

### Cited Findings
Bauteile und Preise
- [belegt] Adafruit MLX90640 (24x32 Pixel, 55° bzw. 110° FoV), I2C, Python-Code für Raspberry Pi verfügbar;
  Adafruit erreicht praktisch max. 16 Hz, theoretisch 32 Hz; Datenblatt: 0,5–64 Hz programmierbar (0,25–32 FPS).
  Preise: Adafruit 4407 74,95 USD; Pimoroni 55° zwischen 69,50 und 124,16 USD (DigiKey, schwankend), Pi Hut £60
  (ausverkauft). — [Adafruit 4407](https://www.adafruit.com/product/4407), [Adafruit 4469](https://www.adafruit.com/products/4469),
  [Pimoroni](https://shop.pimoroni.com/en-eu/products/mlx90640-thermal-camera-breakout),
  [Datenblatt Mouser](https://www.mouser.com/datasheet/2/737/Adafruit_4407_Web-3358137.pdf)
- [belegt] Pimoroni-Treiber in C mit Python-Wrapper, Raspberry-Pi-kompatibel. — [DigiKey/Pimoroni](https://www.digikey.com/en/videos/p/pimoroni/pimoroni-mlx90640-thermal-camera-breakout--digikey-daily)
- MLX90641 (16x12): kein Breakout-Preis gefunden (Gap).
- [belegt] PureThermal 3 (Platine für FLIR Lepton): GroupGets 199,99 USD mit Lepton FS, mit Lepton 3.5 statt FS
  +50 USD = 249,99 USD; SparkFun Board ohne Lepton 129,95 USD; PureThermal Mini Pro mit Lepton 3.5 bei SparkFun
  369,95 USD. USB-UVC, läuft unter Linux/Raspberry Pi; Firmware, Viewer (GetThermal, radiometrisch) und Schaltplan
  Open Source. — [CNX Software](https://www.cnx-software.com/2022/09/06/purethermal-3-board-embeds-flir-lepton-fs-thermal-camera-for-200/),
  [SparkFun PT3](https://www.sparkfun.com/purethermal-3-flir-lepton-smart-i-o-board.html),
  [SparkFun Mini Pro](https://www.sparkfun.com/purethermal-mini-pro-jst-sr-with-flir-lepton-3-5.html),
  [FLIR Lepton Linux](https://oem.flir.com/developer/lepton-family/lepton-integration-with-linux/),
  [FLIR PureThermal 3](https://oem.flir.com/products/purethermal-3/)
- [belegt] Topdon TC001: 256x192, 50 mK, USB-C ohne eigenen Akku, 199 USD im Angebot (regulär 289 USD); TC001 Plus
  229/299 USD; TC001 Max (Dual-Lens, 512x384 „TISR“, d. h. hochgerechnet) 263 USD in einem Angebot.
  — [Global Test Supply](https://www.globaltestsupply.com/product/topdon-tc001-thermal-imager-camera),
  [Topdon US](https://topdon.us/products/tc001), [PCWorld](https://www.pcworld.com/article/3274688/this-usb-c-thermal-camera-finds-home-heat-leaks-and-its-57-off-now.html)
- [belegt] InfiRay P2 Pro: Protokoll per Reverse Engineering offengelegt (P2Pro-Viewer, ohne proprietäre
  InfiRay-Bibliotheken), Linux und Windows. Unter Linux ein normales UVC-Gerät; Rohwerte als gray16le, lesbar mit
  ffmpeg/OpenCV; Gist mit Umrechnung Rohwert -> Temperatur (Kommentar auf EEVblog bestätigt Umrechnung).
  PyThermalCamera (Les Wright) für TC001 = gleiche Hardware wie P2 Pro.
  — [P2Pro-Viewer](https://github.com/LeoDJ/P2Pro-Viewer), [Gist ks00x](https://gist.github.com/ks00x/af520dbba1ada0fbdc5e5d6582b22e55),
  [EEVblog P2 Pro](https://eevblog.com/forum/thermal-imaging/infiray-and-their-p2-pro-discussion/200),
  [Hackaday](https://hackaday.com/2023/07/11/phone-thermal-cameras-get-open-source-desktop-tools),
  [EEVblog TC001/RPi](https://eevblog.com/forum/thermal-imaging/rasbpi-and-topdon-tc001-(guinea-pig)-tester-requested)

Belege an Holz
- [belegt] Kucharska & Jaskowska-Lemańska 2021 (Materials 14:1134): aktive Thermografie schätzt den Astflächenanteil
  (KAR) an überstrichenem Holz (Tanne, Kiefer, Fichte); Literaturteil: aktive Thermografie seltener als passive in
  der Bauwerksdiagnose, Anisotropie und Dichteschwankungen von Holz erschweren sie; Feuchteunterschiede in passiven
  Bildern sichtbar. — [PMC7957529](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC7957529/)
- [belegt] Bremer et al. 2018: externe Erwärmung zeigt Äste und Risse, „machbar als Vordiagnose“.
  — [UFMG](https://repositorio.ufmg.br/bitstream/1843/46593/2/Active%20thermography%20as%20non-destructive%20technique%20in%20the%20diagnosis%20of%20pathological%20manifestations%20in%20wood%20pieces.pdf)
- [belegt] Pitarma et al. 2021: aktive IR-Thermografie findet gebohrte Hohlräume in einer Holzprobe (Labor).
  — [Springer](https://link.springer.com/10.1007/978-3-030-51210-1_359)
- [belegt] 2024: aktive Thermografie kombiniert mit Bohrwiderstand/Penetrometer an Bauholz.
  — [Springer s43452-024-00969-8](https://link.springer.com/article/10.1007/s43452-024-00969-8)
- [belegt] Berglind/Dillenz: Puls-Thermografie für Klebfehler in Lagenholz; an Merbau unter 0,5–4,0 mm Decklage
  Eindringtiefe 3,0 mm (Lock-in) bzw. 2,0 mm (Aufheizen), Puls-Thermografie ohne Kontrast. Lock-in an Furnier: Phasenbild
  bei 0,36 Hz zeigt Delaminationen deutlich. — [Antwerpen-Repositorium](https://repository.uantwerpen.be/docstore/d:irua:76),
  [Lock-in Furnier](https://typeset.io/pdf/lockin-thermography-for-defect-characterization-in-veneered-2g4ray5mow.pdf)
- [belegt] Step-Heating ist an Holz die meistgenutzte aktive Variante (wegen der thermophysikalischen Eigenschaften).
  — [PMC6983030](https://pmc.ncbi.nlm.nih.gov/articles/PMC6983030)
- [belegt] Fraunhofer WKI (Meinlschmidt): Ultraschall-angeregte Thermografie (Sonotrode 20 kHz, Reibungswärme an
  Fehlstellen): Längs-/Querrisse, Klebfehler, Delaminationen, schwarze Äste, ungeleimte Dübel, Fehler unter
  Beschichtung; Tiefe bis 20 mm; Sonotrode hinterlässt kleine Druckstellen. Meinlschmidt 2000: halbindustrielle
  Thermografieprüfung auf Delaminationen in Holzwerkstoffplatten; Patent zur Nutzung der Prozesswärme.
  — [CORDIS](https://cordis.europa.eu/article/id/121489-spotting-weaknesses-in-solid-wood),
  [Fraunhofer Publica](https://publica.fraunhofer.de/entities/patent/c302958c-0e84-47bd-a021-5de18a297330)
- [belegt] USDA FS: Vergleich zerstörungsfreier Verfahren für Feuchtenester und künstliche Fehler in Vollholz und BSH
  in Brückengröße (Thermografie-Ergebnis im Ausschnitt nicht gesehen). — [Treesearch 52588](https://research.fs.usda.gov/treesearch/52588)

### Inferences
- [Bewertung] Passiv (nur Kamera) an einem Altholzbalken, der Tage in derselben Halle lag, liefert fast nur
  Feuchte-/Verdunstungsunterschiede und Reflexe. Nutzbar wird es erst mit Anregung: ein Halogen-/IR-Strahler
  (Step-Heating) quer über dem Balken, die Wärmekamera 0,2–1 m dahinter. Das Messrad liefert die Zeit seit der
  Erwärmung je Längsposition (Zeit = Abstand / Schubgeschwindigkeit). Damit wird aus dem Durchlauf eine
  „Line-Scan-Step-Heating“-Aufnahme, ähnlich wie Hersteller das bei Durchlauf-Thermografie machen (Hersteller-
  belege nicht gesucht, Gap).
- [Rechnung] Thermische Eindringtiefe ~ sqrt(alpha·t). Mit alpha Holz ~1,5·10^-7 m²/s [Schätzung, Lehrbuchwert,
  hier nicht belegt]: t = 2 s -> ~0,5 mm; t = 10 s -> ~1,2 mm; t = 60 s -> ~3 mm. Bei Handschub 0,1–0,3 m/s und
  0,5 m Abstand Strahler–Kamera t ≈ 2–5 s -> nur oberflächennahe Merkmale (Risse, Klebfugen dicht unter der
  Oberfläche, Ast-/Harzzonen mit anderer Wärmeleitung). Passt zu den belegten 2–3 mm (Berglind).
- [Bewertung] Verdeckte Nägel/Schrauben: Stahl leitet Wärme ~300-mal besser als Holz [Schätzung, Lehrbuchwerte
  ~50 vs. ~0,15 W/mK], ein bündiger oder knapp versenkter Nagelkopf sollte sich nach Erwärmung als kühler bzw.
  anders abklingender Punkt zeigen; tief liegende Nägel nicht. Ein Wirbelstrom-/Metalldetektor ist dafür das
  sicherere Signal. Kein Paper zu Thermografie und Nägeln in Altholz gefunden (Gap).
- [Bewertung] Lock-in und Blitz/Puls passen schlecht zum Handschub (brauchen Stillstand bzw. teure Blitzanlage);
  Step-Heating im Durchlauf passt. Ultraschall-Thermografie (WKI) braucht Kontakt und Stillstand, nur als Laborprüfung.
- [Bewertung] Kanalwahl: MLX90640 zu grob (32 Pixel über 180–240 mm = 6–8 mm/Pixel, [Rechnung]); Lepton 3.5
  (160x120) oder P2 Pro/TC001 (256x192) sind die realistische Klasse: 240 mm / 256 Pixel ≈ 1 mm/Pixel quer [Rechnung].
  TC001/P2 Pro bieten das beste Preis-/Pixel-Verhältnis, Lepton/PureThermal die sauberste offene Software.
- [Bewertung] DIN 4074: Thermografie misst kein Sortiermerkmal direkt; Nutzen über bessere Risserkennung,
  Feuchteauffälligkeit und Metall (Altholz) — Plausibilisierung, kein Normweg.

### Gaps
- Keine BAM- oder López-Paper zu aktiver Thermografie an Holz abgerufen (Budget); Lepton-3.5-Bildrate/Exportgrenze
  nicht belegt; MLX90641-Preis nicht gefunden; keine Studie zu Thermografie im Durchlauf an Schnittholz und zu
  Nägeln/Fäule gefunden.

## (b) Röntgen und Gamma: Industrie, Bauteile, Rechtslage Deutschland

### Takeaway
Röntgen ist in der Industrie das Leitsignal für Dichte und Äste, rechtlich und praktisch aber für ein
Hochschulprojekt mit offener, handgeschobener Station kaum machbar: Eigenbau ist ein Störstrahler bzw. eine
Röntgeneinrichtung ohne Bauartzulassung und damit genehmigungspflichtig (Strahlenschutzbeauftragter, Fachkunde,
Sachverständigenprüfung, Abschirmung). Gamma-Quellen sind noch strenger. Realistisch: Kooperation/Messung bei
einer Einrichtung, die schon ein Gerät hat.

### Cited Findings
- [belegt] Purdue-Studie (Goldeneye 300, Laubholz): Röntgen „einer der wichtigsten Sensoren“, kartiert die Dichte;
  Äste dichter als astfreies Holz; Daten aller Sensoren werden korreliert, um Erkennung zu verbessern und
  Fehlalarme zu senken; Sensoren: Farbe, 3D-Lasertriangulation, Laserstreuung, Faserabweichung, Röntgen.
  — [Logan et al. 2018, Comput. Electron. Agric.](https://www.cs.purdue.edu/cgvlab/www/resources/papers/Logan-Computers_and_Electronics_in_Agriculture-2018-Defect_detection_performance_of_automated_hardwood_lumber_gradin.pdf),
  [Gazo et al. 2018](https://www.cs.purdue.edu/homes/bbenes/papers/Gazo18ComElAg.pdf) (Volltextzahlen nicht ausgelesen)
- [belegt] MiCROTEC: Röntgen Standard bei Goldeneye, Option Density bei Transverse; Cordes: Streulaserkameras mit
  Punktlasern für Äste und Faserabweichung. — [MiCROTEC Goldeneye](https://stories.microtec.eu/en/products/goldeneye),
  [Goldeneye Transverse](https://stories.microtec.eu/en/products/goldeneye-transverse),
  [Double Pack](https://stories.microtec.eu/en/references/double-pack-of-scanners)
- [belegt] Röntgen-Dichte ist in der Produktion für Dichtemessung etabliert (Vergleich zu Mikrowelle).
  — [Eur. J. Wood Prod. 2018](https://link.springer.com/10.1007/s00107-017-1203-x)

Bauteile gebraucht
- [belegt] Dental-Intraoralsensoren gebraucht: Sirona Universal 1.2 bei eBay.de 650 und 860 EUR; ein Angebot
  1.499 EUR; Schick 33 in den USA ~1.809 bzw. ~3.000 USD; neu laut Ratgeber 3.000–8.000 EUR.
  — [eBay.de Sirona](https://www.ebay.de/p/4043604314), [eBay.de Kategorie](https://www.ebay.de/b/Rontgensensor/70456/bn_83260821),
  [Atlas Resell Schick 33](https://atlasresell.com/products/sirona-schick-33-size-2-digital-dental-intraoral-x-ray-sensor),
  [medizinio](https://medizinio.de/medizintechnik/roentgen/dental-roentgen-geraet). Linux-Treiber: nichts gefunden.
- [belegt] Detection Technology X-Scan Zeilendetektoren (z. B. TDI T01040512A, U01043379A 30–160 kV): auch gebraucht
  nur „Preis auf Anfrage“. — [emin.vn](https://emin.vn/en_US/dt-detection-technologyx-scan-t01040512a3000031825-dt-detection-technology-x-scan-t01040512a-tdi-x-ray-line-detector-8786330/pr.html),
  [DirectIndustry X-Scan C](https://directindustry.com/prod/detection-technology/product-23662-1640165.html)

Rechtslage
- [belegt] § 12 Abs. 1 StrlSchG: Genehmigung für Betrieb einer Röntgeneinrichtung (Nr. 4), außer wenn Anzeige nach
  § 19 Abs. 1 reicht; Störstrahler genehmigungspflichtig (Nr. 5), außer genehmigungsfrei nach Verordnung (§ 24).
  — [§ 12 StrlSchG](https://www.gesetze-im-internet.de/strlschg/__12.html)
- [belegt] § 19 StrlSchG: Anzeige reicht für (Nr. 1) Röntgeneinrichtungen mit bauartzugelassenem Strahler bzw.
  Medizinprodukt-Kennzeichnung und (Nr. 2) Basis-, Hoch-, Vollschutzgeräte und Schulröntgeneinrichtungen; Anzeige
  spätestens zwei Wochen vor Beginn. Unterlagen Nr. 1: Sachverständigenbescheinigung (§ 172), Zulassungsschein,
  Nachweis Strahlenschutzbeauftragte und deren Fachkunde. Genehmigungspflicht trotzdem u. a. für
  Grobstrukturanalyse in der technischen Radiographie und Betrieb außerhalb eines Röntgenraums.
  — [§ 19 StrlSchG](https://www.gesetze-im-internet.de/strlschg/__19.html)
  (Hinweis: Berlin/NRW-Formulare nennen vier Wochen; die abgerufene Gesetzesfassung zwei Wochen — Behörde fragen.
  [Berlin](https://service.berlin.de/dienstleistung/351018/), [NRW](https://www.mags.nrw/system/files/media/document/file/190123_antrag_anzeige_roee_technik.pdf))
- [belegt] Vollschutzgerät = Bauart nach § 45 Abs. 1 Nr. 5 StrlSchG, genehmigungsfrei ohne Beaufsichtigung; technische
  Anforderungen § 21 StrlSchV; Prüfung durch Sachverständigen alle 5 Jahre (DGUV). Geräte „wie Vollschutz“ ohne
  Bauartzulassung werden anders behandelt. — [§ 45 StrlSchG](https://www.gesetze-im-internet.de/strlschg/__45.html),
  [§ 21 StrlSchV](https://www.gesetze-im-internet.de/strlschv_2018/__21.html),
  [RP BW T3](https://rp.baden-wuerttemberg.de/fileadmin/RP-Internet/Themenportal/Umweltschutz/Strahlenschutz/Roentgeneinrichtungen/Technik/T3-Betrieb-eines-Vollschutzgeraetes.pdf),
  [DGUV FAQ](https://dguv.de/fb-etem/faq/faq_ionisierend/roentgen_stationaer/index.jsp)
- [belegt] Bayern: Störstrahler je nach Bauart genehmigungspflichtig oder genehmigungsfrei, kein Anzeigeverfahren.
  — [Gewerbeaufsicht Bayern](https://www.gewerbeaufsicht.bayern.de/gefahrenschutz/ionisierende_strahlung.htm)
- [belegt, unsicher] Am-241 Freigrenze in älterer Tabelle 1·10^4 Bq (Spalte nicht sicher gelesen); heute
  Anlage 4 Tabelle 1 StrlSchV. — [umwelt-online](https://www.umwelt-online.de/recht/energie/strahlen/ssv9h.htm),
  [BMU-Entwurf Anlage 4](https://www.bundesumweltministerium.de/fileadmin/Daten_BMU/Download_PDF/Glaeserne_Gesetze/19._Lp/artikelvo_strlsch/Entwurf/artikelvo_strlsch_tabelle_1_bf.pdf)

### Inferences
- [Bewertung] Eine offene Station, durch die Menschen Balken schieben, ist das Gegenteil eines Vollschutzgeräts.
  Ein Selbstbau aus Dental-/Gepäckscanner-Teilen wäre ein genehmigungspflichtiger Betrieb (Störstrahler oder
  Röntgeneinrichtung ohne Bauartzulassung, ggf. „technische Radiographie“), mit Strahlenschutzbeauftragtem,
  Fachkunde, Sachverständigenprüfung und Abschirmung. Für das Projekt: nicht empfehlen.
- [Bewertung] Gamma-Dichtemessung (Am-241/Cs-137): Umgang mit radioaktiven Stoffen oberhalb der Freigrenze ist
  genehmigungspflichtig (§ 12 Abs. 1 Nr. 3 StrlSchG [Schätzung der Nummer, nur § 12 allgemein abgerufen]); wirtschaftlich
  und organisatorisch für ein Studienprojekt unrealistisch. Keine Bauhinweise.
- [Bewertung] Dental-Sensoren: 20–40 mm Bildfeld, für 240 mm Balken ungeeignet und ohne Quelle nutzlos.
- [Bewertung] Realistischer Weg zum Röntgen-Signal: Stichproben der Altholzbalken in einer bestehenden, genehmigten
  Anlage messen lassen (Hochschul-/Institutslabore, z. B. Thünen-Institut Hamburg, Fraunhofer WKI, Hersteller-
  Testzentren) und als Referenz („Ground Truth“ für Dichte/Äste/Nägel) zum Training der optischen Kanäle nutzen.
  Ob diese Einrichtungen Altholz messen würden: nicht geprüft.
- [Bewertung] Hochschul-Strahlenschutz: An Hochschulen gibt es i. d. R. eine Strahlenschutzorganisation; bei der HNEE
  ist zu erfragen, ob überhaupt eine genehmigte Röntgeneinrichtung existiert (nicht recherchiert).

### Gaps
- Gebrauchtpreise für Gepäckscanner, X-Scan-Zeilen und Röntgenröhren nicht gefunden (nur „auf Anfrage“).
  Genaue Freigrenze Am-241 und Cs-137 aus aktueller Anlage 4 nicht verifiziert. Purdue-Zahlen zur Erkennungsrate
  nicht ausgelesen (PDF-Text nicht extrahierbar).

## (c) Gebrauchtmarkt, Überschuss, Knacken

### Takeaway
Gebrauchte Laser-Profilsensoren (LMI Gocator) gibt es bei eBay ab rund 760–2.000 USD Angebotspreis, gegenüber
~9.900 EUR Liste neu. GigE-Kameras lassen sich mit Aravis (LGPL) offen ansteuern. Komplette Holzscanner (WoodEye)
tauchen nur als Teil ganzer Linien auf. Für Geometrie/Thermik sind Consumer-Module mit offen gelegtem Protokoll der
günstigste „Knack“-Weg.

### Cited Findings
- [belegt] LMI Gocator neu: 2350-2-REVD Liste 9.870 EUR (Stemmer, nur Firmenkunden). Gebraucht (eBay, Angebote):
  2320C 1.999,90 USD ohne Kabel; 2340C 3.299 USD; 2420A 1.175,13 USD (+100 USD Versand aus China) bzw. 759,05 USD
  mit Kabel; 2512A 6.528,60 USD. Kein gebrauchter 2350 in den Treffern.
  — [Stemmer](https://www.stemmer-imaging.com/en/lmi-gocator-23502revd), [eBay 2320C](https://ebay.com/itm/155400567461),
  [eBay 2420A](https://www.ebay.com/itm/395171984697), [eBay.de 2420A](https://www.ebay.de/itm/177198596802)
- [belegt] Aravis: Bibliothek für GenICam-Kameras über GigE Vision und USB3 Vision, LGPL v2+, herstellerunabhängig
  (ohne Garantie); ROS-Paket camera_aravis mit Basler-Beispiel. Zu Teledyne Dalsa, Zeilenkameras und Pi keine Aussage.
  — [AravisProject](https://github.com/AravisProject/aravis), [camera_aravis](https://index.ros.org/r/camera_aravis/),
  [ICALEPCS 2011](https://jacow.org/icalepcs2011/papers/WEPKS009.pdf)
- [belegt] WoodEye gebraucht: resale.info (WoodEye SortCut in Optimier-/Sortieranlage, WoodEye 6); Höchsmann:
  WoodEye Cross Cut Bj. 2006 nur als Teil einer Lamellenlinie. Surplex: keine WoodEye-Treffer, Holzauktionen mit
  Aufgeld. — [resale.info](https://www.resale.info/en/woodeye/), [Höchsmann](https://www.hoechsmann.com/en/article/77418/holzscanner/woodeye_woodeye_cross_cut),
  [Surplex Holz](https://presse.surplex.com/tag/wood)
- [belegt] InfiRay P2 Pro/TC001: Protokoll per Reverse Engineering offen (siehe a). — [P2Pro-Viewer](https://github.com/LeoDJ/P2Pro-Viewer)

### Inferences
- [Bewertung] Gocator-Profilsensoren haben ein offenes SDK/Ethernet-Protokoll beim Hersteller [nicht hier belegt];
  bei Gebrauchtkauf auf Kabel, Firmware-Version und Lizenzfreiheit achten (ein Angebot ohne Kabel). Vier Seiten
  bräuchten 2–4 Sensoren -> gebraucht grob 3.000–8.000 USD [Rechnung aus obigen Angebotspreisen].
- [Bewertung] Komplette gebrauchte Industriescanner (WoodEye, Goldeneye) bringen Röntgen-Genehmigung, Fördertechnik
  und Lizenzsoftware mit; ohne Herstellersupport kaum lauffähig. Eher als Teilespender (Laser, Kameras) interessant.
- [Bewertung] Günstigster Weg zu „teurer“ Technik: Herstellerkooperation/Leihe (MiCROTEC, WEINIG, LMI, Basler haben
  Forschungs- und Hochschulprogramme [Schätzung, nicht geprüft]) und Messungen bei Instituten mit Anlagen.

### Gaps
- Nicht recherchiert (Budget): SICK Ranger/Ruler-, Keyence-LJ-, Micro-Epsilon-scanCONTROL-Gebrauchtpreise, Basler
  racer/Dalsa-Zeilenkameras gebraucht, Harvester, Specim-Hyperspektral gebraucht, Finscan, Kinect/RealSense-Restposten,
  iPhone-LiDAR, Leihe-Programme konkreter Institute (HNEE, Thünen, TU Braunschweig, WKI). Diese Punkte bleiben offen.

## (d) Sensorfusion in Industrie-Holzscannern und Mehrwert je Sensor

### Takeaway
Belegt ist, dass Fusion den Einzelsensor schlägt: Röntgen- und Biegemaschine je r² ≈ 0,44, zusammen 0,56; Faserwinkel
(Tracheideneffekt/Laserpunkte) plus dynamischer E-Modul erreicht R² 0,64–0,69 für Biegefestigkeit. Für Kamera-only
(Farbe) als Festigkeitssignal fehlen solche Zahlen; Farbe ist Basis der visuellen Merkmale (DIN 4074-3).

### Cited Findings
- [belegt] Fichte, 131 Stämme: Röntgen-Stammscan r² 0,44, Festigkeitssortiermaschine r² 0,43, kombiniert r² 0,56;
  RMSE 7,4 statt ~8,5 MPa. — [core.ac.uk](https://core.ac.uk/works/17742975)
- [belegt] Oja et al. (2000): Korrelation 0,41 zwischen röntgenbasierter Dichte/Astvolumen und Festigkeit (kleine
  Stichprobe, zitiert in Review). — [BioResources Review](https://bioresources.cnr.ncsu.edu/?p=1253)
- [belegt] Combigrade (VTT 2008): Vergleich Röntgen, Eigenfrequenz, Ultraschall, Optik; Astgröße und Dichte starke
  Sortierindikatoren. — [VTT P686](https://sarjaweb.vtt.fi/pdf/publications/2008/P686.pdf)
- [belegt] 2024: Röntgen-Stammdaten plus Brettscan verbessern Festigkeitsvorhersage (Fichte, Kiefer).
  — [BioResources 2024](https://bioresources.cnr.ncsu.edu/?p=45799)
- [belegt] Olsson et al. 2013 / Olsson & Oscarsson 2017: Faserwinkel per Tracheideneffekt -> lokaler E-Modul entlang
  des Bretts; niedrigster lokaler Kanten-Biege-E-Modul plus dynamischer E-Modul: R² 0,64 (Vollversuch) bzw. 0,69
  (>900 Fichten) zur Biegefestigkeit; Tauchwinkel unsicher, Ellipsenverhältnis feuchteabhängig.
  — [Eur. J. Wood Prod. 2013](https://link.springer.com/doi/10.1007/s00107-013-0684-5),
  [Wood Sci Technol 2017](https://link.springer.com/article/10.1007/s00226-017-0952-3),
  [Briggert et al. 2018 SWST](https://wfs.swst.org/index.php/wfs/article/download/2728/2520),
  [Wood Sci Technol 2025](https://link.springer.com/10.1007/s00226-025-01745-4)
- [belegt] Mikrowelle: Faserwinkel, Dichte und Feuchte gleichzeitig, Feuchte-RMSE 0,45 % (eine Frequenz); Schajer/Orhan
  aus Phase, Dämpfung, Depolarisation; Mikrowellen-Zeilensensor mit 8-mm-Pixeln, starkes Rauschen.
  — [Eur. J. Wood Prod. 2018](https://link.springer.com/10.1007/s00107-017-1203-x),
  [J Wood Sci 2005](https://jwoodscience.springeropen.com/counter/pdf/10.1007/s10086-005-0724-9.pdf),
  [Patent Schajer](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/6624883)
- [belegt] Goldeneye 300: Daten aller Sensoren korreliert gegen Fehlalarme. — [Logan et al. 2018](https://www.cs.purdue.edu/cgvlab/www/resources/papers/Logan-Computers_and_Electronics_in_Agriculture-2018-Defect_detection_performance_of_automated_hardwood_lumber_gradin.pdf)

### Inferences
- [Bewertung] Rangliste Signal-Mehrwert für den handgeschobenen Altholzscanner (Mehrwert je Euro und Aufwand):
  1. Farbkamera vier Seiten (Basis aller visuellen DIN-4074-Merkmale, schon vorhanden);
  2. Laserlinie/Profil (Geometrie, Baumkante, Risse als Tiefe; billig selbst gebaut oder gebrauchter Gocator);
  3. Laserpunkt-Streuung/Tracheideneffekt (Faserwinkel -> Äste, Faserabweichung; einziges optisches Signal mit
     belegtem Festigkeitsbezug R² 0,64–0,69 zusammen mit E-Modul);
  4. Eigenfrequenz/Klopfton (dynamischer E-Modul; in den Fusionsbelegen der Partner zum Faserwinkel; nicht hier recherchiert);
  5. Metall-/Wirbelstromdetektor (Altholz: Nägel, Sägensicherheit; nicht hier recherchiert);
  6. Aktive Thermografie (oberflächennahe Risse, Feuchte, evtl. Nagelköpfe; Belege nur Labor);
  7. Mikrowelle (Feuchte/Dichte, teuer, wenig Bausätze);
  8. Röntgen (größter Einzelnutzen für Dichte/Äste innen, aber Rechtslage -> nur als externe Referenzmessung).
- [Bewertung] Für Altholz verschiebt sich die Rangfolge gegenüber Frischholz: Metall und Risse/Fäule werden
  wichtiger, Farbe wird unzuverlässiger (Verschmutzung, Patina) -> Laserstreuung und Geometrie gewinnen.

### Gaps
- Kein Hu-Paper und keine MiCROTEC-Veröffentlichung mit Zahlen zum Mehrwert je Sensor gefunden; Erkennungsraten aus
  Logan/Gazo 2018 nicht ausgelesen; keine Fusionsstudie speziell für Altholz gefunden.
