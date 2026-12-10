# Günstige Spektral-Sensorik für den Durchschub-Scanner (NIR, Push-Broom, UV, XRF/LIBS, Farbe, VOC)

Stand: Recherche 04.12.2026, 20 Tool-Aufrufe. Kennzeichnung: [belegt] = Quelle verlinkt; [Rechnung]; [Schätzung]; [Bewertung] = Einschätzung ohne eigene Quelle, aus Fachwissen, vor Verwendung prüfen.
Wichtig: Mehrere Volltexte (ResearchGate, Springer, univpm) waren gesperrt (403/Login). Aussagen dazu stammen aus Suchtreffer-Zusammenfassungen, nicht aus dem Volltext. Die Vorlage für den Bericht sollte das so übernehmen.

## Frage 1: Welche Bauteile (Preise), Ansteuerung, Open-Source-Repos?

### Takeaway
Im Siliziumbereich (bis ca. 1000 nm) ist alles billig und Pi-tauglich: AS7265x-Triade ca. 72 EUR, Hamamatsu C12880MA ca. 200–540 EUR (Chip) bzw. ca. 300 EUR (Board), DIY-Push-Broom mit Pi-Kamera und Gitter ca. 200–550 EUR. Alles oberhalb 1100 nm (InGaAs/MEMS-FT-NIR) kostet in der Regel ein bis mehrere Tausend Euro, und für NeoSpectra und NIRONE habe ich keine aktuellen Preise gefunden. Ein gebrauchter Handheld-XRF kostet ab etwa 10.000 USD.

### Cited Findings
**Multispektral-Punktsensoren (Si)**
- SparkFun Triad AS7265x (SEN-15050, Qwiic/I2C): 69,95 USD bei SparkFun, Berrybase 71,90 EUR zzgl. MwSt./Versand — [SparkFun](https://www.sparkfun.com/sparkfun-triad-spectroscopy-sensor-as7265x-qwiic.html), [Berrybase](https://www.berrybase.de/en/sparkfun-qwiic-triad-spectroscopy-sensor-as7265x) [belegt]
- AS7265x: 18 Kanäle, etwa 410–940 nm, je ca. 20 nm Halbwertsbreite, mit eingebauten LEDs (weiß, UV, IR) — [Bewertung, Datenblatt nicht abgerufen]
- AS7341: 11 Kanäle im Sichtbaren plus NIR- und Clear-Kanal, Breakout von Adafruit/SparkFun etwa 15–20 EUR — [Bewertung/Schätzung, nicht abgerufen]

**Mini-Spektrometer (Si)**
- Hamamatsu C12880MA (Chip, ca. 340–850 nm laut Hamamatsu): RS UK 203,29 GBP netto, Farnell 538,72 USD netto, Element14 UK 384,72 GBP — Preise stark händlerabhängig — [element14](https://my.element14.com/hamamatsu/c12880ma/image-sensor-module-10-pins/dp/3134750), [RS](https://uk.rs-online.com/web/p/sensor-development-tools/0482444?gb=s) [belegt Preise]; Spektralbereich [Bewertung]
- GroupGets-Board BO-HAMA-C12880-V2-SENSOR (mit C12880MA): 302,29 EUR netto bei DigiKey DE — [DigiKey](https://www.digikey.de/en/products/detail/groupgets-llc/BO-HAMA-C12880-V2-SENSOR/14306449) [belegt]. Ansteuerung per Takt/Start-Signal und ADC; am Pico (PIO + ADC) gut machbar [Bewertung]
- C14384MA (Nachfolger mit Gitter, ca. 640–1050 nm): Preis nicht gefunden — Lücke.

**InGaAs / >1100 nm**
- Keine aktuellen Preise für NeoSpectra (Si-Ware, MEMS-FT-NIR ca. 1350–2550 nm), Spectral Engines NIRONE, SCiO gefunden — Lücke. [Schätzung] NIRONE-Module und NeoSpectra-Scanner bewegen sich nach älteren Angaben im Bereich ca. 1.000–3.000 EUR; SCiO (740–1070 nm) ist trotz NIR-Ruf ein Si-Gerät.
- Weg, teure Optionen zu „knacken“ [Bewertung]: (1) eBay/Surplus für gebrauchte InGaAs-Zeilen (Hamamatsu G92xx, Sensors Unlimited) und ausgemusterte Prozess-NIR-Köpfe; (2) Leihe/Kooperation mit Fraunhofer WKI oder dem WIn-Altholz-Konsortium; (3) Punktmessung statt Bild: ein einzelner InGaAs-Punktsensor (oder Fotodioden mit 2–4 Bandpassfiltern bei z. B. 1450/1650/1940/2100 nm) reicht für eine Kategorien-Vorentscheidung je Balken, wenn der Balken an einer Stelle angefahren wird.

**DIY-Hyperspektral**
- HypRaspCam (Salazar-Vazquez & Mendez-Vazquez, HardwareX 2019): Pi 3B+, Pi NoIR v2, Doppelachsen-Gitter 13.500 Linien/Zoll, 35-mm-C-Mount-Objektiv, ca. 550 USD, ca. 400–1052 nm (beste Leistung 415–920 nm), bis 2,07 nm Auflösung / 315 Bänder, aber nur 116 x 110 Pixel räumlich; GPL; Repo https://github.com/JairoSalazarV/HypRaspCam, Konstruktionsdaten OSF — [PMC9041255](https://pmc.ncbi.nlm.nih.gov/articles/PMC9041255) [belegt]. Hinweis: das ist ein Snapshot-/Gitterbild-Verfahren, kein Spalt-Push-Broom.
- OpenHSI: Push-Broom aus Kaufteilen + Python-Bibliothek (Apache 2.0, `pip install openhsi`) für kalibrierte Reflektanz; Originalkamera XIMEA MX031MG-SY2 (Sony IMX252, mono) an Jetson über PCIe, 233 fps bei 12 bit; spätere Datenerfassung mit Mikrocontroller + Platine + Pi 4B/Jetson, Gesamtsystem 735 g — [Remote Sensing 2022](https://mdpi.com/2072-4292/14/9/2244), [GitHub](https://github.com/openhsi/openhsi/blob/master/README.md), [PyPI](https://pypi.org/project/openhsi/), [UNE/Sensors 2023](https://rune.une.edu.au/web/bitstream/1959.11/58822/1/openpublished/ACustomisableEvans2023JournalArticle.pdf) [belegt]
- Pechlivani et al. (Instruments 2023): DIY-Hyperspektral mit Raspberry Pi, Beugungsgitter und Kaufobjektiv, Baukosten 194,56 EUR — [MDPI Instruments 7(4):32](https://mdpi.com/2410-390X/7/4/32) [belegt]
- Riihiaho et al.: DIY-Push-Broom mit 3D-Druckteilen, ca. 2000 EUR, 400–600 nm (laut Zitat in Pechlivani 2023) — [MDPI Instruments](https://mdpi.com/2410-390X/7/4/32) [belegt, Sekundärzitat]
- Sigernes (UNIS, 3D-gedruckte Push-Broom-Kameras): per Suche nicht gefunden — Lücke. PiSpec ebenfalls nicht geprüft.

**XRF**
- Gebraucht: Olympus/Innov-X DE-2000 Delta Element 10.500 USD (Händler) — [ucghdd](https://ucghdd.com/collections/miscellaneous/products/used-innov-x-olympus-de-2000-delta-element-alloy-precious-metal-xrf-analyzer-stock-number-o1) [belegt]; Delta Element ist abgekündigt — [Olympus](https://olympus-ims.com/element) [belegt]
- Neu (alte Liste 2019/2020, Drittseite): Niton XL2 800 25.000 USD, XL3t 800 39.100 USD, Delta Pro 40.000 USD — [911metallurgist](https://www.911metallurgist.com/blog/portable-xrf-analyzer-price) [belegt, alt]
- Thermo bietet ein Mietprogramm für Niton an — [Thermo Rental PDF](https://assets.thermofisher.com/TFS-Assets/CAD/brochures/niton-rental-program-fl1391-en.pdf) [belegt, Konditionen nicht gelesen]

**VOC**
- BME688 (Bosch, 4 Heizprofile, BME AI-Studio) und SGP40 (Sensirion, VOC-Index) als Breakouts ca. 15–30 EUR — [Schätzung, nicht abgerufen]

### Inferences
- [Bewertung] Für den Prototyp reicht ein Budget von unter 1.000 EUR für eine Si-Spektralstrecke: AS7265x (Punkt, Referenz für Farbe/NIR bis 940 nm) plus eine eigene Push-Broom-Zeile mit Pi-Kamera.
- [Bewertung] Die Pi Camera Module 3 hat ein IR-Sperrfilter; für NIR bis ca. 1000 nm braucht es die NoIR-Variante oder eine Mono-Industriekamera. Für Push-Broom ist eine Mono-Global-Shutter-Kamera (z. B. Pi Global Shutter Camera, IMX296) wegen fehlender Bayer-Maske deutlich besser als die Farbkamera.

### Gaps
- Aktuelle Preise (Dez. 2026) für NeoSpectra, NIRONE, SCiO, C14384MA, gebrauchte InGaAs-Zeilen: nicht gefunden.
- Gebrauchtpreise in EUR für Handheld-XRF in DE: nicht gefunden.

## Frage 2: Was ist an Altholz belegt, was Wunsch? Grenzen Si (bis ~1000 nm) gegenüber NIR 1100–2500 nm

### Takeaway
Belegt ist die Erkennung von Holzschutzmitteln und Altholzkategorien mit NIR im Bereich oberhalb 1000 nm (Fraunhofer WKI, Mancini 2023), mit LIBS und XRF für CCA und mit Fluoreszenzlebensdauer (405 nm) für Kategorien A I bis A IV im Labor. Für billige Si-Sensoren bis 1000 nm fand ich keinen Beleg, dass sie Holzschutzmittel an Altholz erkennen. Dort bleibt es ein Wunsch, plausibel nur für Anstriche, Holzart, Feuchte (grob) und sichtbare Fäule/Bläue.

### Cited Findings
**NIR an Alt-/Recyclingholz**
- Fraunhofer WKI (Mauruschat, Plinke, Aderhold, Gunschera, Meinlschmidt, Salthammer), Wood Sci Technol 2016: NIR zur schnellen Erkennung und Sortierung von WPC und Altholz mit Holzschutzmitteln; behandelte Hackschnitzel in Echtzeit mit NIR-Spektrometer erkannt und per Druckluftdüsen ausgeschleust; verglichen wurden Hyperspektralkamera, miniaturisiertes Spektrometer und Sortieranlage — [Springer s00226-015-0785-x](https://link.springer.com/10.1007/s00226-015-0785-x) [belegt, nur Zusammenfassung; Erkennungsraten nicht gefunden]
- Mauruschat, Dissertation TU Braunschweig: behandelte Hackschnitzel trotz unterschiedlicher Holzarten und Feuchte in Echtzeit von unbehandelten unterscheidbar — [TU Braunschweig leopard](https://leopard.tu-braunschweig.de/receive/dbbs_mods_00060374) [belegt, Suchtreffer]
- KIT-Tagungsband 2015: NIR-Spectral-Imaging kann organische und anorganische Holzschutzmittel qualitativ und quantitativ unterscheiden („has the potential“) — [KIT](https://ksp.kit.edu/site/chapters/e/10.58895/ksp/1000044906-9), [ResearchGate](https://researchgate.net/publication/269642845_NIR_Spectral_Imaging_for_the_In-line_Detection_of_Preservatives_in_Recovered_Wood) [belegt; Formulierung ist Potenzial, kein Feldnachweis]
- Hollstein et al. (Hyperspektral): spektrale Unterschiede meist groß genug für automatische Holzklassifikation, auch bei anorganischen Holzschutzmitteln — [KIT](https://ksp.kit.edu/site/chapters/e/10.58895/ksp/1000063696-20) [belegt, Suchtreffer]
- Mancini et al. 2023 (Analytica Chimica Acta): FT-NIR + Chemometrie, Altholz nach bester Wiederverwendung in drei Kategorien eingeteilt; Schluss: NIR für Echtzeitsortierung geeignet — [Zenodo PDF](https://zenodo.org/records/8188568/files/1-s2.0-S0003267023007857-main.pdf), [ResearchGate](https://www.researchgate.net/publication/372126347_Classification_of_waste_wood_categories_according_to_the_best_reuse_using_FT-NIR_spectroscopy_and_chemometrics) [belegt; Volltext gesperrt, Genauigkeit nicht gelesen]
- SIMCA-Studie: 90 % Klassifikationsrate für unbehandeltes, 86,7 % für behandeltes Holz — laut Suchtreffer, Quelle in der Trefferliste nicht eindeutig zuzuordnen (vermutlich [ResearchGate 278302825](https://www.researchgate.net/publication/278302825_Untersuchung_Weiterentwicklung_und_Adaption_prozessanalytischer_Methoden_zur_Erkennung_von_Kontaminationen_beim_Recycling_von_Altholz)) [belegt nur indirekt, vor Zitat prüfen]
- Europäische Recyclingholzproben: über 85 % überschritten für mindestens einen Stoff den AltholzV-Grenzwert — [Waste Management 2018](https://www.sciencedirect.com/science/article/abs/pii/S0956053X18304859) [belegt]
- USDA FPL: NIR an anorganisch behandeltem Holz (CCA, ACZA, ACQ) per PCA unterscheidbar — [USDA 52981](https://research.fs.usda.gov/download/treesearch/52981.pdf), [WFS](https://wfs.swst.org/index.php/wfs/article/view/772) [belegt]. [Bewertung] Metallsalze selbst haben keine NIR-Banden; NIR sieht die Wechselwirkung mit der Holzmatrix bzw. organische Co-Komponenten — daher anfällig.
- LTU (WoodCenter North): Hyperspektral-NIR-Modelle für Holzart und gesund/Pilzbefall — [LTU](https://www.ltu.se/en/research/centres-of-excellence-and-collaborations/woodcenter-north/project/project/2023-12-11-detection-of-wood-species-and-defects-by-nir) [belegt]
- SWIR-Hyperspektral: Masseverlust durch Fäule aus 1460–1600 nm vorhersagbar (Celluloseabbau) — Suchtreffer-Zusammenfassung 2022, Quelle in der Liste nicht eindeutig [prüfen]

**Wo die Banden liegen**
- Schwanninger et al. (Review, 70 Jahre NIR-Bandenzuordnung Holz) — [J Near Infrared Spectrosc 2011, via scite](https://scite.ai/reports/cellulose-studies-prbNwe) [belegt Existenz]; daraus zitiert: ca. 1430–1450 nm Wasser + amorphe Polysaccharide (überlappend), ca. 1550 nm Cellulose-OH, Lignin-CH bei ca. 1170 und 1790 nm — [arXiv 2611.34581](https://arxiv.org/pdf/2611.34581) [belegt, Sekundärzitat]
- [Bewertung] Die starken Kombinationsbanden (Wasser 1940 nm, Cellulose/Lignin 2000–2350 nm, aromatische Teeröl-/PCP-Signale) liegen im Bereich 1100–2500 nm. Si-Sensoren sehen nur die schwachen 3. Obertöne (ca. 900–1000 nm, z. B. Wasser ~970 nm) — für Feuchte grob nutzbar, für Holzschutzmittel nicht belegt.

**Fluoreszenzlebensdauer (Hochschule Rosenheim / Uni Bayreuth)**
- FD-FLIM bei 405 nm: 16 von 19 Proben der richtigen Altholzkategorie zugeordnet (Entscheidungsbäume) — [JSSS 11, 129, 2022](https://jsss.copernicus.org/articles/11/129/2022/) [belegt, kleine Stichprobe]
- 365 Altholzproben A1–A4, schnelles FLIM + neuronales Netz (IEEE-Tagung 2023); behandelte Oberflächen unterscheidbar bei 405 und 445 nm — [Rosenheim OPUS](https://opus4.kobv.de/opus4-rosenheim/frontdoor/index/index/year/2023/docId/2266), [VDE](https://vde-verlag.de/proceedings-en/455835077.html) [belegt, Laborstand; Genauigkeit nicht gelesen]

**AS7265x an Holz**
- Keine Studie gefunden, die AS7265x für Holzart oder Fäule nutzt — Suchergebnis negativ [belegt als Fehlbefund]

### Inferences
- [Bewertung] Kategorie A I–A IV per Kamera bis 1000 nm ist nicht belegt; das bleibt Aufgabe eines InGaAs-/FT-NIR-Geräts (WIn-Altholz-Ersatz) oder von XRF/LIBS für Metallsalze.
- [Bewertung] Plausibel mit Si-Push-Broom 400–1000 nm: Anstrich ja/nein (deutliche Spektralform im VIS), Holzart grob (Nadel/Laub, Eiche, Robinie), Bläue/Verfärbung, Rotfäule-Verfärbung, nasse Stellen (970 nm). Jeweils eigene Trainingsdaten nötig.

### Gaps
- Erkennungsraten Fraunhofer WKI je Holzschutzmittel (PCP, Lindan, Teeröl, CKB) nicht gelesen (Volltext gesperrt).
- Wood K plus, BAM: keine Treffer in dieser Runde.
- Studie zu Si-NIR (bis 1000 nm) gegen Holzschutzmittel an Altholz: keine gefunden.

## Frage 3: Einzelmethoden – Einbau in den Durchschub und Risiken

### Takeaway
Push-Broom passt mechanisch ideal zum Messrad (Zeilentrigger), UV-Fluoreszenz ist billig und belegt für Holzart (Robinie), weniger für Fäule. XRF und LIBS sind für Chrom/Kupfer/Arsen belegt, aber teuer bzw. als Laser Klasse 4 kritisch. VOC-Sensoren sind für Holz nur mit Laborgeräten belegt, nicht mit BME688.

### Cited Findings
**(b) Push-Broom**
- Push-Broom braucht Bewegung (Translation/Rotation) für das 2D-Bild — [OpenHSI README](https://github.com/openhsi/openhsi/blob/master/README.md) [belegt]
- HypRaspCam-Kalibrierung: Leuchtstofflampe (Linien 440, 545, 613 nm) für die Wellenlänge, Glühlampe für das kontinuierliche Spektrum, Ergebnis als XML — [PMC9041255](https://pmc.ncbi.nlm.nih.gov/articles/PMC9041255) [belegt]
- [Rechnung] Datenrate: Balken 3,6 m, Zeile alle 1 mm → 3.600 Zeilen. Bei 0,5 m/s Schubgeschwindigkeit 500 Zeilen/s nötig. Bei Pi-Kameras (CSI, je nach Sensor und ROI grob 60–200 fps) heißt das: entweder langsamer schieben (0,1 m/s → 100 fps) oder gröbere Zeilen (5 mm → 100 fps bei 0,5 m/s). Pro Zeile z. B. 1456 x 200 Pixel mono 10 bit ≈ 0,36 MB → 100 fps ≈ 36 MB/s, für den Pi 5 machbar.
- [Bewertung] Einbau: Pico zählt Messrad-Impulse und triggert die Kamera (Pi Global Shutter Camera hat einen externen Trigger-Eingang) oder stempelt die Zeit; Zeilenzuordnung über Position statt Zeit gleicht ungleichmäßiges Schieben aus. Halogen-Zeilenbeleuchtung (breitbandig bis 1000 nm) statt weißer LED (Lücke um 480 nm, kaum NIR). Weißreferenz-Kachel (PTFE/Spectralon-Ersatz) fest im Bild für jede Zeile. Spalt ~25–50 µm (Rasierklingen oder gekaufter Spalt), Transmissionsgitter 300–600 Linien/mm.

**(c) UV-Fluoreszenz**
- Robinie: Kernholz fluoresziert hellgelb (Bestimmungsmerkmal) — [DELTA InsideWood/intkey](https://www.delta-intkey.com/wood/en/www/papropse.htm) [belegt]; Prüfung an frisch angefeilter Oberfläche unter langwelligem UV — [Myanmar Forest Dept. 1991](https://www.forestdepartment.gov.mm/sites/default/files/Research%20Books%20file/9%281991%29.pdf) [belegt]
- Farbe und Fluoreszenz ändern sich unter Sonnenlicht schnell; jede Holzart hat eigene Fluoreszenz aus Grundbestandteilen und Extraktstoffen — [Holzforschung 2021, hf-2021-0102](https://doi.org/10.1515/hf-2021-0102) [belegt]
- Fäule: Fluoreszenzbilder von braun- und weißfaulem Kernholz bei 330–385 nm Anregung (Frontiers Plant Sci 2022) — [PMC9133955 Fig. 4](https://pmc.ncbi.nlm.nih.gov/articles/PMC9133955/figure/fig4) [belegt, Labor, Querschnitte]
- 365/395-nm-Schwarzlicht besser als Weißlicht für Schimmel — nur Lebensmittel-Studie 2024, nicht Holz [Suchtreffer, Quelle nicht eindeutig zugeordnet; nicht als Beleg für Holz nutzen]
- [Bewertung] Altholz ist bewittert und verschmutzt: die gelbe Robinien-Fluoreszenz ist an der vergrauten Oberfläche schwach; Anstriche und viele Klebstoffe (optische Aufheller, PVAc) fluoreszieren deutlich anders als Holz. Für Holzschutzmittel fand ich keinen Beleg mit 365-nm-Kamera, nur die Lebensdauer-Methode (FLIM, s. Frage 2), die eine Laborkamera braucht.
- [Bewertung] Einbau: 365-nm-LED-Zeile (UV-A), Kamera mit Langpass ab ~420 nm, abgedunkelter Tunnel (Fluoreszenz ist schwach gegen Umgebungslicht). Schutz: UV-A-Exposition nach Arbeitsschutz (OStrV, Augen/Haut) begrenzen — Abschirmung, Verriegelung beim Öffnen, keine offene Sicht auf die LEDs.

**(d) XRF / LIBS**
- LIBS online an einem Bauschutt-Recyclinghof: CCA-behandelt vs. unbehandelt 92–100 % richtig, Leitlinie Chrom — [Arizona/USDA 33703](https://research.fs.usda.gov/treesearch/33703), [Arizona](https://experts.arizona.edu/en/publications/on-line-sorting-of-wood-treated-with-chromated-copper-arsenate-us/) [belegt]; wirksam für 1–8 cm Dicke, hohe Effizienz mit 10 Schüssen je Stück [belegt, gleiche Quellen]
- XRF und LIBS im Vergleich: beide vielversprechend; Probleme bei stark verrottetem und nassem Holz, mit höherer Pulsenergie lösbar — [Arizona XRF/LIBS](https://experts.arizona.edu/en/publications/evaluation-of-xrf-and-libs-technologies-for-on-line-sorting-of-cc/) [belegt]
- Handheld-XRF für Arsen-behandeltes Holz evaluiert; Sichtsortierung bei bewittertem Holz unzuverlässig — [PMC2556294](https://pmc.ncbi.nlm.nih.gov/articles/PMC2556294) [belegt]; Herstellerangabe 2–3 s je Messung — [Evident App Note](https://ims.evidentscientific.com/en/applications/xrf-screening-arsenic-chromium-copper-cca-wood-treatments) [Herstellerangabe]
- Evidenz überwiegend 2000–2010, keine neueren Feldstudien gefunden [belegt als Fehlbefund]
- [Bewertung] DIY-XRF ist nicht sinnvoll (Röntgenröhre oder radioaktive Quelle, Genehmigung/Anzeige nach Strahlenschutzgesetz/StrlSchV, Strahlenschutzbeauftragter). Handgeräte mit Röhre sind in DE anzeige-/genehmigungspflichtig; Prüfen, ob die HNEE bereits einen Strahlenschutzbeauftragten und ein Gerät hat (Bodenkunde/Geologie haben oft Handheld-XRF) — das ist der günstigste Weg.
- [Bewertung] LIBS: Nd:YAG-Pulslaser Laserklasse 4, im Durchschub nur vollgekapselt mit Verriegelung; DIY-LIBS existiert in Hobbykreisen, für ein Projekt mit Studierenden nicht empfehlenswert. CCA (Chrom, Kupfer, Arsen) ist in DE als Altholz-Problem vor allem bei Außenholz (Masten, Zäune) relevant; in Dachbalken eher PCP/Lindan (organisch, für XRF nur über Chlor schwer sichtbar).

**(e) Farbmessung**
- [Bewertung] Farbkarte (z. B. X-Rite/Calibrite ColorChecker, ca. 70–100 EUR) im Bild bzw. bei jedem Lauf; der AS7265x kann als 18-Kanal-Referenz einen Fleck des Balkens messen und Weißabgleich-Drift der Kamera erkennen. Holzart allein aus RGB ist an bewittertem Altholz unzuverlässig, nach Anhobeln deutlich besser (gilt auch für Fluoreszenz, s. Holzforschung 2021).

**(f) VOC / Geruch**
- E-Nase unterscheidet gesundes von künstlich infiziertem, faulem Holz (2010, drei kommerzielle Geräte) — [PMC3244004 (Sensors 2010)](https://pmc.ncbi.nlm.nih.gov/articles/PMC3244004/table/t8-sensors-10-01062) [belegt]
- Cyranose 320 erkennt den Holzfäulepilz Fulvifomes siamensis (2023) — Suchtreffer, Quelle nicht eindeutig [prüfen]
- BME688 nur in einem Multisensor-Prototyp für luftgetragene Pilze (Penicillium) in Innenräumen, nicht für Holz — [Sensors 26(11):3521, 2026](https://www.mdpi.com/1424-8220/26/11/3521/htm) [belegt]
- [Bewertung] In einer offenen Durchschubstation verdünnt sich die Luft zu stark; VOC-Messung bräuchte eine Haube mit Ansaugung und Ruhezeit je Balken. Für Holzschutzmittel (Lindan, PCP) sind Metalloxid-Sensoren nicht selektiv; für Teeröl (Geruch nach Naphthalin/Phenolen) evtl. als Ja/Nein-Hinweis brauchbar, aber unbelegt.

### Inferences
- [Bewertung] Reihenfolge nach Nutzen/Kosten für den Scanner: 1) Si-Push-Broom 400–1000 nm mit Messrad-Trigger (eigene Forschung, gut publizierbar), 2) UV-365-Kanal im abgedunkelten Tunnel (billig, Holzart/Anstriche/Klebstoff), 3) AS7265x als Farb-/Driftreferenz, 4) Kategorie/Holzschutzmittel extern: InGaAs-Punktmessung oder WIn-Altholz-Ersatzgerät, XRF über Leihe/HNEE-Bestand. VOC zuletzt.

### Gaps
- Sigernes, PiSpec, konkrete fps-Werte der Pi-Kameras bei ROI: nicht recherchiert.
- Belege für UV-365-Kamera gegen Holzschutzmittel oder Bläue an Altholz: keine gefunden.
- Deutsche Regelung für Handheld-XRF (Anzeige vs. Genehmigung nach StrlSchG) nicht nachgeschlagen.
- ASKIVIT (Fraunhofer) eingesetzte Sensoren nicht geprüft (im Bericht „Altholz Markt und KI Scanner“ schon erwähnt).
