# Metall, Radar, Feuchte: günstige elektromagnetische Sensorik für den Durchschub-Scanner (Altholzbalken)

Rahmen: Balken 1,0–3,6 m, bis 240 x 180 mm, von Hand geschoben, Messrad, Pi 5 + Pico. Kennzeichnung: [belegt] mit URL, [Rechnung], [Schätzung], [Bewertung]. Stand der Recherche: 04.12.2026, 17 Such-/Abrufschritte; Preise sind Momentaufnahmen von Händlerseiten (teils ohne MwSt.).

## Frage 1: Metalldetektion (Nägel, Schrauben, Klammern) im Durchlauf – und ist die Verwerfung im Bericht haltbar?

### Takeaway
Die Begründung im Bericht („Rahmen findet einzelne Nägel kaum“) ist nur halb haltbar: Ein großer Rahmen um den ganzen Querschnitt ist für kleine Nägel tatsächlich schwach, aber Pulsinduktions-Spulen **an jeder Seitenfläche** reichen laut Herstellerangaben für Altholz-Detektoren 90–200 mm tief, und bei 240 x 180 mm liegt kein Punkt weiter als 90 mm von der nächsten Fläche [Rechnung]. Ein Vierseiten-PI-Spulensatz (je Fläche 1–3 Spulen) ist daher plausibel, Ortung längs per Messrad, quer nur grob (Spulengröße).

### Cited Findings
**Bericht (Stand):**
- Bericht verwirft den Metalldetektor-Rahmen; Begründung: Arduino-PI-Detektoren finden Münzen auf 7–15 cm, ein dünner Nagel mitten im 24 x 12 cm-Querschnitt sei ein „winziges Ziel“ [Bewertung des Berichts]; empfohlen stattdessen Handdetektor Lumber Wizard 5 (mittlerer Nagel bis ca. 63 mm, ca. 150 USD) plus Klebepunkt — Datei `/home/agent/agenten/fehlstellenscan/docs/reports/Scanaufbau mit vier Kameras.md`, Zeile 171 und 255 (Quellen dort: [Rockler](https://www.rockler.com/lumber-wizard-5-metal-detector-with-auto-tune), [Arduino Blog](https://blog.arduino.cc/2020/10/21/minimal-metal-detector-made-with-an-arduino-and-a-coil-of-wire/)).

**Altholz-/Sägewerks-Handgeräte (Pulsinduktion):**
- Protovale „Imp“: Pulsinduktion, für Nägel in Altholz und Nadelholz-Sägeblöcken vor dem Sägen; Herstellerangabe „unbeeinflusst von Feuchte und Temperatur“. Reichweiten in Holz: 1"-Nagel (25 mm) 90 mm mit 4"-Spule / 140 mm mit 8"-Spule; 5"-Nagel 130 / 200 mm; 1½"-Klammer 130 / 200 mm. Eigene Spule „6S“ für Einsatz nahe Metall (Sägebett). Kein Preis genannt. [belegt] — [Protovale Imp](https://orpheusweb.co.uk/protovale/brochures/impmp.html)
- Fine Woodworking-Test der Wizard-Detektoren: zuverlässig ab Metall größer als ein 4d-Nagel (1½", ca. 38 mm); kleinere Teile „manchmal leicht, aber nicht konsistent genug“ für schnelles Scannen. [belegt] — [Fine Woodworking](https://www.finewoodworking.com/2001/12/01/wood-scan-wizard-metal-detector-review)
- Forum: in Fundholz sind fast immer Nägel/Nagelreste, also eisenhaltig. [belegt, Forumsmeinung] — [Fine Homebuilding Forum](https://finehomebuilding.com/forum/finding-nails-in-salvaged-lumber)
- WoodWeb-Forum: ein Stammdetektor meldet eine kleine Klammer 6–8 Zoll (150–200 mm) tief im Stamm. [belegt, Forumsaussage] — [WoodWeb](https://woodweb.com/knowledge_base/Metal_Detector_Sensitivity_and_Power.html)

**Industrie:**
- Mesutronic (DE) für Holz: METRON 05 CO (achteckiger Tunneldetektor für Stämme), METRON 05 D (teilbarer Tunnel), METRON 05 U (Plattendetektor **mit metallfreier Zone**), METRON 05 VT (Platte **ohne** metallfreie Zone), METRON 05 S (Einzelplatte bis 250 mm Schütthöhe), TRANSTRON HL; erkennt laut Seite Eisen, Messing, Aluminium, Edelstahl. Keine Preise, keine Mindestgrößen auf der Seite. [belegt] — [Mesutronic Holz](https://www.mesutronic.de/en/products/wood)
- I.B.H. Sägewerk: METRON 05 CO für Splitter im Rundholz, zweiter Detektor nach der Blockbandsäge; Kanthölzer nach dem Vorschnitt zusätzlich per METRON 05 D geprüft, belastete Stämme markiert und ausgeschleust. [belegt] — [Mesutronic I.B.H.](https://www.mesutronic.de/en/cutting-without-a-break-increasing-process-reliability-in-sawmills-with-metal-detectors/)
- Holz Schiller: METRON 05 CO zum Maschinenschutz. [belegt] — [Mesutronic Schiller](https://www.mesutronic.de/en/success-story-holz-schiller-gmbh-and-mesutronic/)
- Gebrauchte MDI-Ganzstamm-Detektoren auf Lumbermen's Online: ca. 6.000 USD bis 36.000 USD (Inserate undatiert). [belegt] — [Lumbermen's Online](https://www.lumbermenonline.com/find-for-sale/Conveyors-Decks-?page=259)
- Ein Nagel kann ein Bandsägeblatt zerstören (Sägeblattschutz als Hauptmotiv). [belegt] — [Farm Show](https://www.farmshow.com/a_article.php?aid=26187)
- Altholz-Recycling arbeitet mit Röntgen: TOMRA X-TRACT für Altholz [belegt] — [TOMRA](https://inte.tomra.com/waste-metal-recycling/products/machines/x-tract/); US-Patent: Röntgen-3D-Modell von Recyclingholz mit annotierten Metallobjekten, danach Entfernen der Befestiger [belegt] — [USPTO 12583066](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/12583066)

**DIY-Pulsinduktion:**
- RP2040/Pico-PI-Detektor (MIT-Lizenz): Pico erzeugt 3,3-V-Pulse an GPIO, Abklingsignal per ADC gelesen und ausgewertet; Original-Repo nicht bestätigt (Mirror-Seite). [belegt] — [metal detector based on rp2040](https://al1r3n.pages.dev/projects/metal-detector-based-on-rp2040/)
- Weitere offene PI-Projekte: ATtiny13-PI (Code auf GitHub, misst Änderung der Abklingzeit) [belegt] — [Hackster ATtiny13](https://www.hackster.io/lpodkalicki/attiny13-pi-metal-detector-621852); Arduino-PIMD mit Flip-Coil-Modellierung [belegt] — [hackaday.io 179588](https://hackaday.io/project/179588); FoxyPI (Arduino Nano) [belegt] — [Hackster FoxyPI](https://www.hackster.io/FoxyLab/foxypi-arduino-nano-based-pulse-metal-detector-faa2d6); PI-Grundlagen [belegt] — [Conrad GST](https://conrad-gst.github.io/articles/uncategorized/pulseInductionMetalDetector.html)

**TI LDC1612/LDC1614 (Induktivitäts-Digitalisierer):**
- 2-/4-Kanal, 28 bit, Anwendungen u. a. Metall-Annäherung. [belegt] — [TI LDC1614](https://www.ti.com/product/ldc1614)
- Faustregel TI: die meisten LDC erfassen nur bis ca. 50 % des Spulendurchmessers; über 10 cm nicht machbar; Holz ist für den Sensor unsichtbar, nur Metall wirkt. [belegt] — [TI SLYA048B](https://www.ti.com/document-viewer/lit/html/SLYA048B/GUID-243374F3-0A0B-4E9B-BD58-6B1A4E95C65D)
- Kein Beispiel für LDC-Nagelsuche in Holz gefunden. [Lücke]

**Magnetometer-Array:** Keine Quelle zu Magnetometer-Arrays (MLX90393, QMC5883) für Nägel in Altholz gefunden; nächstliegend ein TU-Delft-Bildsensor für Eisenverunreinigungen, aber an Aluminiumschrott getestet. [belegt nur als Nichtfund] — [TU Delft Repository](https://repository.tudelft.nl/file/File_a814dc5e-ad1b-44d8-9f6e-b91d57c846f7)

### Inferences
- [Rechnung] Bei 240 x 180 mm ist der tiefste Punkt 90 mm (Mitte der 180-mm-Richtung) von der nächsten Fläche entfernt. Protovale nennt für einen 25-mm-Nagel 90 mm (4"-Spule) bzw. 140 mm (8"-Spule). Spulen an allen vier Flächen decken also den ganzen Querschnitt ab, wenn eine Spule ~150–200 mm Ø nutzbar ist. Damit ist die Verwerfung „findet einzelne Nägel kaum“ für einen **Flächenspulen-Aufbau** nicht haltbar; für einen **großen Rahmen um den Querschnitt** (Spulenumfang ≫ Ziel) bleibt sie plausibel [Bewertung].
- [Bewertung] Lumber-Wizard-Angabe 63 mm ist für Altholz zu knapp für die Balkenmitte; Protovale-Klasse (PI, große Spule) passt besser. Der Bericht unterschätzt PI leicht, weil er Münzen-Reichweiten eines Minimal-Arduino-Projekts zugrunde legt.
- [Bewertung] Empfohlener DIY-Weg: 4–8 PI-Kanäle (Pico, je Fläche 1–2 Spulen ~100–150 mm Ø), sequentiell gepulst (gegenseitige Kopplung vermeiden), Messrad triggert. Ortung: längs auf ~Spulendurchmesser/2 bzw. besser über Peakschärfe; quer nur „welche Fläche/Spule“; Tiefe grob aus Signalverhältnis gegenüberliegender Spulen [Schätzung]. Größe und Tiefe sind bei PI gekoppelt (großer Nagel tief ≈ kleiner Nagel flach) [Bewertung, physikalisch bekannt, nicht separat belegt].
- [Bewertung] LDC1614-Array: gut für **oberflächennahe** Ortung (Nagelköpfe, Klammern, abgebrochene Schäfte bis ~2–5 cm bei 5–10 cm Spulen nach TI-50-%-Regel) mit feiner Querauflösung; ergänzt PI, ersetzt ihn nicht.
- [Bewertung] Magnetometer (Hall/MLX90393): nur ferromagnetisch, aber Altholz-Nägel sind ganz überwiegend Stahl (Forum). Starke Störung durch Restmagnetisierung, Erdfeld und Stahlteile der Station; ohne Belege zu Holz bleibt das Forschungsrisiko. Gradiometer-Anordnung (Paare) ist der übliche Weg, Gleichfelder zu unterdrücken [Bewertung].
- [Bewertung] Einbau: Mesutronic bietet ausdrücklich Varianten „mit metallfreier Zone“ – d. h. Metall nahe der Spule stört. Für den Durchschub: Spulenträger aus Holz/PTFE/GFK, Aluprofile mindestens ~1–2 Spulendurchmesser Abstand [Schätzung], PTFE-Gleitleisten sind unkritisch, Schrauben im Spulenbereich in Messing/Kunststoff, Abgleich (Nullung) bei leerer Station. Protovale „6S“-Spule zeigt, dass Hersteller für Metallnähe eigene Spulengeometrien brauchen.
- [Bewertung] Bezug DIN 4074 / Altholz: DIN 4074 bewertet Wuchsmerkmale; Fremdkörper sind dort nicht Thema, sondern Arbeits- und Werkzeugschutz (Sägeblatt, Hobel) und Voraussetzung jeder Wiederverwendung. Metallbefund ist daher eher ein Gate (vor Bearbeitung) als ein Sortiermerkmal – passt als eigene Klasse „Metall“ mit Position vom Messrad.
- [Bewertung] Teure Option knacken: gebrauchte Industrie-Detektoren ab ~6.000 USD; alternativ Leihgerät/Kooperation mit Mesutronic (Kontakt sales@mesutronic.de laut Seite) zur Referenzmessung an den eigenen Balken (Ground Truth für den DIY-Aufbau).

### Gaps
- Preise: Protovale Imp, Mesutronic METRON, Lumber Wizard aktuell in EUR, LDC1614-/MLX90393-Chips und EVMs (nicht abgerufen).
- Keine Paper zu Nageldetektion in Altholz-Balken per Array/LDC/Magnetometer gefunden.
- Kein bestätigtes GitHub-Repo für Pico-PI (nur Mirror).
- Keine Angabe zur Querauflösung oder Tiefenschätzung industrieller Detektoren.

## Frage 2: mmWave-Radar und Mikrowellen-Durchstrahlung (Dichte, Feuchte, Faserwinkel, Äste, Metall)

### Takeaway
Mikrowellen-Durchstrahlung mit Polarisation ist für Faserwinkel, Feuchte und Dichte gut belegt (Schajer: Faserwinkel-SE 0,9–2,5°, Feuchte 1,2–1,9 %), aber industriell kaum etabliert; günstige 60-GHz-Radarchips (Acconeer, TI) sind verfügbar, für Holzfeuchte/-dichte bei 60 GHz fand sich jedoch kein Paper. Als Prüfstand-Option interessant, nicht als Sofortlösung.

### Cited Findings
- Schajer & Orhan (2006): Mikrowellenstrahl durch Holz wird depolarisiert, gedämpft und phasenverschoben; daraus gleichzeitig Faserwinkel, Feuchte, Trockendichte. Prototyp: Faserwinkel-Standardfehler 0,9° (Hemlock) und 2,5° (Douglasie), Bereich −90…+90°; 8 schnelle Messungen je Punkt; nur Betrag, nicht Vorzeichen des Faserwinkels. [belegt] — [AGRIS](https://agris.fao.org/search/en/records/65dfb3d30f3e94b9e5db7e11), [UBC RRL](https://rrl.mech.ubc.ca/?p=344), [Springer S11220-005-0014-Z](https://www.doi.org/10.1007/S11220-005-0014-Z)
- UBC-Prototyp: Feuchte-Fehler 1,2 % und 1,9 % (Bereich 7–28 %). [belegt] — [UBC RRL](https://rrl.mech.ubc.ca/?p=344)
- Patent zur Bewertung anisotroper Materialien, ursprünglich als Sortiergerät für Schnittholz gedacht. [belegt] — [US6859046](https://patents.google.com/patent/US6859046)
- USDA FPL: polarisierte 4,81-GHz-Welle, Dämpfung/Phase/Depolarisation → Feuchte, Dichte, Faserwinkel; Aufbau damals „sehr komplex“. [belegt] — [USDA Treesearch 5792](https://research.fs.usda.gov/treesearch/5792)
- Europ. J. Wood Wood Prod. (2017/2018, Fichte): Faserwinkel-RMSE 0,14° (feucht) und 0,4° (darrtrocken); bis dahin keine nachhaltig etablierte industrielle Anwendung der Mikrowellenprüfung in der Holzindustrie. [belegt, aus Suchsnippet; Volltext nicht abgerufen, Paywall] — [Springer s00107-017-1203-x](https://link.springer.com/doi/10.1007/s00107-017-1203-x)
- Bogosanovic, Al-Anbuky, Emms (2010, J Wood Sci), Review berührungsloser Mikrowellenmessung: Äste und innere Schäden können Messungen verfälschen; Herausforderung ist, zu trennen, welcher Holzparameter die Signaländerung verursacht. [belegt] — [J Wood Sci PDF](https://jwoodscience.springeropen.com/counter/pdf/10.1007/s10086-010-1119-0.pdf)
- Kol & Yalçın (2015, BioResources): Mikrowellentransmission hängt von Feuchte, Dichte, Temperatur, inneren Fehlern und Faserwinkel ab; dielektrische Parameter zur Festigkeitsvorhersage. [belegt] — [BioResources](https://bioresources.cnr.ncsu.edu/resources/predicting-wood-strength-using-dielectric-parameters/)
- Kiefer: Feuchte- und Dichteverteilung per Mikrowellenscan von Schnittholz mit hoher Genauigkeit vorhersagbar. [belegt] — [AGRIS Scots pine](https://agris.fao.org/search/en/records/65df597bb766d82b18015cd3)
- MiCROTEC M3 Scan: berührungsloser Feuchtemesser für getrocknetes Schnittholz, kompensiert Dichte automatisch („electric radio wave technology“). Finscan nur als Querförder-Multisensor-Scanner beschrieben. [belegt] — [MiCROTEC M3 Scan](https://stories.microtec.eu/en/products/m3-scan)
- ORNL (IEEE Radar Conf. 2024): CW-Radar für Feuchte in Holzwerkstoffen (OSB), mm-Bereich erforderte neue Auswertemethoden. [belegt] — [ORNL](https://ornl.gov/publication/measuring-moisture-content-wood-sheathing-continuous-wave-radars)
- Kein Paper zu 60-GHz-FMCW für Feuchte/Dichte von Bauholz gefunden; 60-GHz-FMCW-SoCs haben >4 GHz Bandbreite. [belegt als Nichtfund/Snippet] — [arXiv 2604.10185](https://arxiv.org/pdf/2604.10185)

**Hardware und Preise:**
- Acconeer A121 (60 GHz, gepulst kohärent): Chip 16,74 USD; XE121-Eval-Board 155,61 USD (DigiKey US), 132,25 EUR (DigiKey IE); XS121-Satellit 50,05 USD; XC120-Connector-Board (STM32H723, USB) 101,40 USD; XE121 braucht XC120 (keine MCU). [belegt] — [DigiKey XE121](https://www.digikey.ie/en/products/detail/acconeer-ab/XE121/16582348), [DigiKey Produkt-Highlight](https://www.digikey.com/en/product-highlight/a/acconeer-ab/a121-pulsed-coherent-radar-sensor)
- TI IWR6843ISK (60–64 GHz FMCW, Eval): ca. 181 EUR netto (DigiKey DE), 210 USD (Arrow, Lieferzeit 12 Wochen), oft nicht lagernd. [belegt] — [Arrow](https://www.arrow.com/en/products/iwr6843isk/texas-instruments), [DigiKey AT](https://www.digikey.at/en/products/detail/texas-instruments/IWR6843ISK/10434492)
- Funkrecht: 57–64 GHz in der EU über ETSI EN 305 550 (Teil 5, V1.1.1 2025-07, für USRC); TI: für 60-GHz-Radar deckt EN 305 550 Art. 3.2 der RED 2014/53/EU ab. [belegt] — [ETSI EN 305 550-5](https://www.etsi.org/deliver/etsi_EN/305500_305599/30555005/01.01.01_60/en_30555005v010101p.pdf), [TI SPRACP3C](https://www.ti.com/document-viewer/ja-jp/lit/html/SPRACP3C/GUID-4415531C-CFD2-4BF8-A4B7-3FC4AC8699EA.html)

### Inferences
- [Bewertung] Faserwinkel per Mikrowellen-Anisotropie ist das wissenschaftlich stärkste Argument (DIN 4074 bewertet Faserneigung); die Belege nutzen aber Durchstrahlung mit getrenntem Sender/Empfänger und rotierender/umschaltbarer Polarisation bei wenigen GHz, nicht 60-GHz-Monostatik-Radarmodule. Durch 180–240 mm feuchtes Altholz bei 60 GHz ist mit sehr hoher Dämpfung zu rechnen [Schätzung, nicht belegt] → 60-GHz-Module eher für Oberfläche/Reflexion, Durchstrahlung eher 2,4–10 GHz.
- [Bewertung] Weg, das zu knacken: Zwei Hornantennen + günstiger Vektor-Netzwerkanalysator (z. B. NanoVNA-Klasse bis wenige GHz) oder ein Acconeer-Paar im Reflexionsbetrieb, Polarisation mechanisch drehbar; Validierung gegen Faserwinkel aus Kamera (Schwindrisse/Jahrringe). Reiner Laboraufbau, Durchschub-tauglichkeit offen.
- [Bewertung] Metall: Radar reflektiert stark an Metall, Ortung von Nägeln tief im Holz bei 60 GHz unbelegt; PI ist hier robuster. Äste: laut Bogosanovic eher Störgröße als Zielgröße.
- [Bewertung] Funk: 60-GHz-Eval-Kits sind für den Einsatz in EU vorgesehen (EN 305 550); Eigenbau-Sender bei 2,4/5,8 GHz nur mit CE-konformen Modulen bzw. innerhalb SRD-Grenzen; Durchstrahlung im geschirmten Tunnel reduziert Abstrahlung [Bewertung].

### Gaps
- Preise Infineon BGT60TR13C-Kit und Walabot nicht gefunden.
- Kein Paper zu Altholz/Bauholz-Balken mit 60-GHz-Radar; Volltext Springer 2017 nicht gelesen (Paywall), Details (Frequenz, Aufbau) offen.
- Bogosanovic-Arbeit 2013/2014 zu Faserwinkel nur indirekt zitiert gefunden.
- Open-Source-Auswertung: Acconeer liefert Python-Exploration-Tool (nicht in dieser Recherche abgerufen) – zu prüfen.

## Frage 3: Feuchte – Widerstand, kapazitiv, Mikrowelle; Bedeutung für Rohdichte und Wiederverwendung

### Takeaway
Für den Prototyp genügt eine Widerstands-Stichprobe je Balken (Gann-Klasse, ab ca. 157 EUR) plus optional ein kapazitiver Durchlauf-Kanal mit FDC2214 (0,3 fF Rauschen, 4 Kanäle), der aber selbst kalibriert werden muss; Industrie (Brookhuis FMI, MiCROTEC M3) misst dielektrisch berührungslos und kompensiert Dichte.

### Cited Findings
- Gann-Elektrodengerät (Dictum): Widerstandsmessung, 5–20 %, Messtiefe ca. 20–25 mm. [belegt] — [Dictum](https://www.dictum.com/en/gann-electrode-moisture-meter-measuring-range-5-20/707314)
- Gann Hydromette Compact ca. 157 EUR inkl. MwSt. (Galaxus). [belegt] — [Galaxus](https://www.galaxus.de/en/s4/product/gann-woodplaster-moisture-meter-hydromette-compact-hygrometers-21809197)
- Gann-Kits HB 30 ca. 1.059 AUD, M 2050 ca. 1.617 AUD (netto, Australien). [belegt] — [Instrument Choice](https://instrumentchoice.com.au/shop-by-brand/gann)
- Gann-Katalog: nicht isolierte 175-mm-Einschlagelektroden zeigen die feuchteste Stelle im Querschnitt. [belegt] — [Gann Katalog 2020](https://rbmltd.co.il/wp-content/uploads/2021/05/GANN_Catalogue_01.2020_V5.1_EN.pdf)
- Brookhuis FMI-5: Feuchte im Durchlauf, längs und quer, sägerau oder gehobelt; Sortierung nach Feuchteklassen; FMI-III bis 200 Stück/min quer bzw. 600 m/min längs; FMI-IV dielektrisch; FMPA-Zulassung (Brettschichtholz) Fichte/Kiefer/Tanne 6–20 %. Handgerät FMW-T kapazitiv 2–30 %. [belegt] — [LIGNA FMI-5](https://www.ligna.de/product/fmi-5-holzfeuchtemessung-im-durchlauf/438629/E827052), [DirectIndustry Brookhuis](https://directindustry.com/prod/brookhuis-micro-electronics/product-63933-552147.html)
- Lignomat Inline: Sensorköpfe mit Kupferfolien als Teil einer Kapazitätsbrücke, für Förderlinien geeignet. [belegt] — [Lignomat](https://lignomatusa.com/inline-moisture-meters/)
- TI FDC2214: 4 Kanäle, bis 28 bit, Rauschen 0,3 fF bei 100 SPS, Anregung 10 kHz–10 MHz; FDC2214EVM mit abbrechbaren PCB-Sensoren für eigene Elektroden. [belegt] — [TI FDC2214EVM](https://www.ti.com/tool/FDC2214EVM), [TI Datenblatt](https://www.ti.com/lit/gpn/fdc2114)
- Kapazitiver Low-Cost-Feuchtemesser (Palmholz), Platten- und koplanare Elektroden, 5–20 %. [belegt] — [AGRIS](https://agris.fao.org/search/en/records/65df42c50f3e94b9e5d6b6e2)
- Mehrwellenlängen-Kapazitivsensor (Wood Sci Technol 2018): erkennt positive, nicht negative Feuchtegradienten. [belegt] — [Springer s00226-018-0988-z](https://link.springer.com/article/10.1007/s00226-018-0988-z)
- Bericht: Klimasensor und eine Holzfeuchte-Messung je Balken in balken.json; Feuchtemessgeräte geben Werte nur per App/CSV. [belegt im Bericht] — `/home/agent/agenten/fehlstellenscan/docs/reports/Scanaufbau mit vier Kameras.md` Z. 257

### Inferences
- [Bewertung] DIY-Widerstand mit Pi: Holz hat im trockenen Bereich sehr hohe Widerstände (GΩ-Bereich unter ~10 % [Schätzung, nicht belegt]) → braucht Elektrometer-Eingang, Wechselspannung gegen Polarisation, Temperatur- und Holzartkorrektur; DIN EN 13183-2 beschreibt das Widerstandsverfahren als Schätzverfahren. Für die Forschung ist ein gekauftes Gann/Brookhuis-Handgerät mit Holzartkennlinien billiger als die Eigenentwicklung.
- [Bewertung] Federelektroden im Durchschub (Kontakt ohne Einschlagen) messen nur Oberflächenfeuchte (wenige mm) – Altholz ist meist oberflächlich trocken; Aussage zum Kern gering.
- [Bewertung] Kapazitiv im Durchlauf: FDC2214 + große koplanare Kupferelektroden unter dem Balken (Gleitleisten-Ebene), Messrad-getriggert; Eindringtiefe ~ Elektrodenabstand [Schätzung]; Feuchte und Dichte sind im Signal verkoppelt (Industrie kompensiert Dichte, MiCROTEC) → Kalibrierung gegen Darrmethode (DIN EN 13183-1) an eigenen Proben nötig. Luftspalt/Rauheit stört stark [Bewertung].
- [Bewertung] Rohdichte-Korrektur: Festigkeitssortierung nutzt Rohdichte bei Bezugsfeuchte; ohne Feuchtewert ist eine aus Gewicht/Volumen bestimmte Rohdichte fehlerbehaftet. Eine Stichprobe je Balken reicht für die Korrektur, Feuchteprofil ist für Wiederverwendung (Trocknungsbedarf, Schimmel-/Fäulnisrisiko) interessanter.
- NIR-Feuchte: nur Oberfläche (wenige mm) [Bewertung, nicht recherchiert]; Mikrowellen-Feuchte siehe Frage 2 (Schajer: ±1,2–1,9 %).

### Gaps
- DIN EN 13183-2-Konformität einzelner Gann-Geräte nicht belegt; Wagner-Inline-Preise und Brookhuis-Preise nicht gefunden.
- Kein getestetes FDC2214-Holzfeuchte-Design mit Kalibrierdaten gefunden.
- Kein FDC1004-Holzbeispiel (nur unbeantwortete TI-Forenfrage) — [TI E2E](https://e2e.ti.com/support/sensors-group/sensors/f/sensors-forum/633639/fdc1004evm-use-of-fdc1004evm-for-moisture-measurement)

## Frage 4: Kapazitive Bildgebung / Impedanztomografie (EIT) und GPR-artige Verfahren für Fäule und Hohlräume

### Takeaway
Elektrische Widerstands-/Impedanztomografie ist für Fäule an stehenden Bäumen gut belegt und erkennt frühe Fäule besser als Schallwellen-Tomografie, braucht aber Elektrodenkontakt rundum (Nägel in Rinde/Holz) – im Durchschub schwer; berührungslose Varianten (kapazitive Tomografie) und DIY-GPR für Holz sind unbelegt.

### Cited Findings
- EIT an Bäumen: 16 Elektroden um den Stamm, kleine Wechselströme eingespeist, Spannungen gemessen; EIT kann mehrere Fäuleszenarien unterscheiden (2021). [belegt] — [Baztech IM 2-2021](https://yadda.icm.edu.pl/baztech/element/bwmeta1.element.baztech-960110f1-56e8-4b5d-bab7-9e0cf1bd23ec/c/IM_2-2021-v1-a3.pdf)
- Fichte (Silva Fennica 2016): Tomografie als am wenigsten invasive Methode für innere Fäule, Gerät Treetronic (Argus Electronic). [belegt] — [Silva Fennica 1341](https://www.silvafennica.fi/article/1341)
- PeerJ 2019: elektrische Widerstandstomografie besser als Schallwellen-Tomografie im frühen Fäulestadium. [belegt] — [PMC6407501](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC6407501/)
- ERT ist naher Verwandter der EIT (Prozessmesstechnik). [belegt] — [Baztech IM 2-2021](https://yadda.icm.edu.pl/baztech/element/bwmeta1.element.baztech-960110f1-56e8-4b5d-bab7-9e0cf1bd23ec/c/IM_2-2021-v1-a3.pdf)
- Mikrowellen 2–18 GHz an Holzproben: Reflexion steigt mit Feuchte bis zu einer Grenze, Ortsauflösung eher gering. [belegt, Snippet] — [eScholarship](https://escholarship.org/content/qt1x9148wt/qt1x9148wt.pdf)

### Inferences
- [Bewertung] Bei Altholz (trocken, hoher Widerstand) ist EIT schwieriger als am saftführenden Baum; Fäule in Altholz ist oft feucht → Kontrast vorhanden, aber Kontaktierung (Elektrodennägel) widerspricht dem Durchschub-Prinzip. Kapazitiv gekoppelte Elektroden (ECT) wären der berührungslose Weg, für Holz nicht belegt.
- [Bewertung] Hohlräume/Fäule in der Praxis eher per Schall (Klopfen, Laufzeit) oder Gewicht/Dichte detektierbar; für den Prototyp nachrangig.
- [Bewertung] DIY-GPR: 60-GHz-Module haben große Bandbreite (>4 GHz → cm-Auflösung), Eindringtiefe in Holz offen; niedrigere Frequenzen (1–3 GHz) dringen tiefer, lösen aber schlechter auf. Kein Holzbeleg gefunden.

### Gaps
- OpenEIT und Spectra (Mindsensing) nicht abgerufen: Preise, Kanalzahl, Holztests offen.
- Keine Quelle zu kapazitiver Tomografie oder DIY-GPR an Bauholz/Altholz.
