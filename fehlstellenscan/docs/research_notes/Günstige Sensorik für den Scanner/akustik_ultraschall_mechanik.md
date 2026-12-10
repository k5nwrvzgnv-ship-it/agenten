# Günstige Akustik-, Ultraschall- und Mechanik-Sensorik für den Durchschub-Scanner (Altholzbalken)

Stand: 04.12.2026. Rahmen: Balken 1,0–3,6 m, bis 240 x 180 mm, 25–90 kg, von Hand auf PTFE-Gleitleisten geschoben, Pi 5 + Pico vorhanden.
Bereits bekannt und hier nicht wiederholt: Bericht „Maschinelle Sortierung von Altholz“ (MTG misst erste Längs-Eigenfrequenz, E_dyn = ρ·(2fL)², R² 0,5–0,77 an Altholz; Uppsala-Prototyp mit Beschleunigungsaufnehmer < 0,3 % Wiederholbarkeit; Laufzeitgeräte überschätzen Geschwindigkeit um Faktor 1,11–1,31; Feuchtekorrektur; Roohnia-Ansätze zur Fehlerortung über mehrere Moden).

Kennzeichnung: [belegt] mit URL, [Rechnung], [Schätzung], [Bewertung].
Wichtige Einschränkung: Diese Notizen beruhen auf 17 Such-/Abrufschritten. Viele Volltexte (Springer, Smart-Thumper-PDF verschlüsselt) und praktisch alle Herstellerpreise waren nicht abrufbar. Bauteilpreise sind deshalb durchgehend [Schätzung] und vor Bestellung zu prüfen.

## Frage 1: Was kann man DIY mit Pi/Pico und welchen Bauteilen erreichen, wie gut im Vergleich zu kommerziellen Geräten?

### Takeaway
Die Längs-Eigenfrequenz (Klopfen + Beschleunigungsaufnehmer/Mikrofon + FFT) ist der einzige DIY-Messweg mit gutem Verhältnis von Aufwand zu Aussagekraft; physikalisch identisch zum MTG, Rohsignal frei auswertbar (Dämpfung, Biegemoden). Ultraschall-Laufzeit, Schalltomografie und Bohrwiderstand sind DIY machbar, liefern aber an Altholz nur lokale bzw. grobe Fäule-/Hohlraum-Hinweise, keine bessere Festigkeitsprognose.

### Cited Findings

**(a) Eigenfrequenz / Klopfton DIY**
- [belegt] CIRAD BING (Beam Identification by Nondestructive Grading): Impuls am Balkenende regt die Eigenmoden an, aus den Eigenfrequenzen werden mechanische Eigenschaften abgeleitet; CIRAD nennt sehr gute Korrelation mit 3- und 4-Punkt-Biegeversuchen; Vertrieb durch CIRAD selbst, auch maßgeschneiderte Anwendungen und Schulung — [CIRAD BING](https://www.cirad.fr/en/work-with-us/cirad-innov-solutions/products-and-services/bing); Messprinzip-PDF: [CIRAD Principe de mesure](https://ur-biowooeb.cirad.fr/content/download/4741/35006/version/2/file/Principe+de+mesure,+la+m%C3%A9thode+BING.pdf). Kein Preis gefunden. BING ist kein Open Source.
- [belegt] PLS-Regression direkt auf dem Schwingungsspektrum (statt nur f1) schätzte E-Modul, Biegefestigkeit und Dichte „sehr gut“ (2002, CIRAD-Umfeld) — [AGRIS: A new grading process ... PLS ... acoustic vibrations spectra](https://agris.fao.org/search/es/records/64745b9d2437ad1e5b961ca1) (nur Abstract/Suchauszug, keine Zahlen gesehen).
- [belegt] An Eiche verbesserten Schwingungsverfahren (BING) die MOR-Prognose deutlich — [Faydi et al. 2017, BioResources](https://bioresources.cnr.ncsu.edu/wp-content/uploads/2017/07/BioRes_12_3_5913_Faydi_BPC_Prediction_Oak-Wood_Mechanical_Property_Statistic_11891.pdf) (Suchauszug).
- [belegt] An gebohrten Balken hängt der Frequenzeinfluss eines Fehlers von seiner Lage relativ zur Modenform ab (Knoten/Bauch) — Grundlage für Ortung über mehrere Moden — [CIRAD/Bois et Forêts des Tropiques](https://revues.cirad.fr/index.php/BFT/article/view/19949/38580) (Suchauszug).
- [belegt] Smartphone-App SMART THUMPER (Mississippi State): Vergleich gegen BING an Längen 0,8–4,8 m, Southern Pine, vier Eukalyptusarten, Sperrholz; zuverlässig nur bei Resonanzfrequenz < 2000 Hz, darüber Fehler durch das Handy-Mikrofon; die Einleitung zitiert R² = 0,91 für BING gegen statische Biegung (aus anderer Studie) — [Kumar et al. 2021, BioResources 16(3) 5838](https://bioresources.cnr.ncsu.edu/?p=36116). Konkrete Abweichungen App vs. BING im Volltext nicht gelesen (PDF verschlüsselt).
- [Rechnung] Konsequenz für den Scanner: f1 = v/(2L). Mit v ≈ 4000–5500 m/s (typisch Nadelholz längs, [Schätzung]) liegt f1 bei L = 3,6 m bei ca. 560–760 Hz, bei L = 1,0 m bei ca. 2000–2750 Hz. Kurze Balken liegen damit über der 2-kHz-Grenze eines Handy-Mikrofons; ein MEMS-Beschleunigungssensor oder Messmikrofon mit ≥ 20 kHz Abtastung hat dieses Problem nicht.
- [belegt] Zwei Android-Apps im Biegeschwingungs-Versuch an Ceiba pentandra: Korrelation mit statischem E-Modul 0,5–0,79, „Resonance Vibration Analysis“ in Kragarm-Anordnung am besten — [DergiPark](https://dergipark.org.tr/tr/download/article-file/5832635) (Suchauszug).
- [belegt] Open-Source-IET mit Raspberry Pi: EMM-ARM (Uni Minho) mit Pi, Beschleunigungsaufnehmer und 16-bit-ADC (max. 860 Hz Abtastrate in der Mörtelanwendung), Kosten ein Zwanzigstel des klassischen Systems ohne Verlust an Zuverlässigkeit — [Russo, Zenodo](https://zenodo.org/records/11122052/files/Thomas_Russo_Uminho2.pdf); IETeasy (Uni Piemonte Orientale 2021) mit Pi 4 und Audioaufnahme — [IETeasy](https://research.uniupo.it/en/publications/ieteasy-an-open-source-and-low-cost-instrument-for-impulse-excita/).
- [belegt] Edinburgh Napier (Centre for Wood Science & Technology) stellt R-Funktionen „TimbR“ für Impact-Excitation an Holz bereit — [Napier IET-Blog](https://blogs.napier.ac.uk/cwst/iet/).
- [Bewertung] 860 Hz Abtastrate wie bei EMM-ARM reicht für Holzbalken nicht (Nyquist 430 Hz < f1). Nötig: ≥ 10–20 kHz, d. h. USB-Audiointerface/MEMS-Mikro (I²S) am Pi oder Pico-ADC (500 kS/s, 12 bit) mit Piezo/analogem Beschleunigungssensor; digitale ADXL345 (max. 3,2 kHz Ausgaberate) ist zu langsam für kurze Balken [Schätzung zur ADXL345-Rate aus Datenblattwissen, nicht abgerufen].
- [belegt] Dämpfung als Fäule-Indikator: An 55 Weißtannen-Stämmen kleinen Durchmessers senkte Pilzbefall den E-Modul und erhöhte den Dämpfungsgrad; Indikatoren aus der ersten Mode am nützlichsten; Validierung an Bauholzmaßen und Vergleich mit EN 152 noch offen; Dämpfung oberhalb Fasersättigung unabhängig von Feuchte — [Barré et al. 2018, Wood Sci Technol, HAL](https://hal.archives-ouvertes.fr/hal-01824007).
- [belegt] Logarithmisches Dekrement von Holz: Frequenz wenig Einfluss, Temperatur und Holzfeuchte signifikant — [Csoka 2003, AGRIS](https://agris.fao.org/search/en/records/647242432c1d629bc9790cd9).
- [Bewertung] Lagerung: Die Dämpfung wird von der Auflagerung (PTFE-Leisten, Reibung, Balkengewicht 25–90 kg) mitbestimmt. Für f1 reicht Lagerung auf zwei Leisten nahe den Enden meist aus (Uppsala/MTG-Praxis, siehe Bericht); für Dämpfungsvergleiche als Fäule-Indikator braucht es feste, wiederholbare Auflagerpositionen (ideal bei ca. 0,224 L von den Enden = Knoten der 1. Biegemode; für Längsmode Knoten in Balkenmitte). Das ist eine Ableitung, nicht an Altholz belegt.

**(b) Ultraschall / Schalllaufzeit**
- [belegt] Hackaday-Projekt „Exploring the internals of trees with sound“: Raspberry Pi Pico (µs-Zeitmessung), drei Piezo-Schwingungsdetektoren von AliExpress mit Schwellwert, Nocken-Hammer aus Pappe für reproduzierbare Schläge; an Kiefernbrett A→B ca. 250 µs auf 45 cm, A→C ca. 659 µs auf 75 cm; Handklopfen streute 855–1095 µs auf 30 cm, mechanischer Hammer nur noch 10–20 µs; ungeklärte Zweiteilung der Messwerte (Reflexion oder Ast). Code: [github.com/saintaardvark/tree_tomography](https://github.com/saintaardvark/tree_tomography) — [Hackaday.io 193030](https://hackaday.io/project/193030-exploring-the-internals-of-trees-with-sound).
- [Rechnung] 450 mm / 250 µs = 1800 m/s — für Längsrichtung Kiefer unplausibel niedrig (erwartet 4000+ m/s [Schätzung]); vermutlich Schwellwert-Trigger mit Verzögerung bzw. Oberflächen-/Biegewelle. Zeigt: Schwellwertdetektoren ohne echte Signalaufzeichnung und Einsatzpunkt-Erkennung sind für E-Modul-Schätzung unbrauchbar, für relative Vergleiche bestenfalls grob.
- [belegt] Schalltomografie (PiCUS, Arbotom, ArborSonic 3D): Sensoren rund um den Querschnitt, längere Laufzeit = mehr Abbau; PiCUS ca. 4 kg, Messpunkte per eingeschlagenem Nagel — [Wikipedia Stress wave tomography](https://en.wikipedia.org/wiki/Stress_wave_tomography); [ISA Gocke Tomography](https://wwv.isa-arbor.com/events/schedule/resources/167/Gocke_Tomography.pdf). Keine Preise gefunden.
- [belegt] Grenzen der Schalltomografie: unterschätzt Kernfäule, überschätzt Defekte bei inneren Rissen (Black Cherry) — [USDA Treesearch 33263](https://research.fs.usda.gov/treesearch/33263) (Suchauszug); Gerätevergleich und Streuung an Eiche — [Cristini et al. 2021, BioResources](https://bioresources.cnr.ncsu.edu/wp-content/uploads/2021/03/BioRes_16_2_3046_Cristini_TVP_Comparison_Variability_Acoustic_Tomographs_Oak_18420.pdf).
- [belegt] Luftgekoppelter Ultraschall (ACU) an Holz: Composite-Pulse-Anregung ca. 90 % Trefferquote für Äste im Labor — [Sensors 2024, PMC11644374](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11644374/); Golay-Code-Pulse: Äste und Löcher erkannt, Überdeckungsfläche 85 %, Grenzen durch axiale Auflösung und Eindringtiefe — [Sensors 2025, PMC12115981](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12115981/); Durchschallung von Eiche/Fichte-Brettern mit Ferroelektret-Sensoren für Äste, Risse, Harzgallen, Ringschäle — [Wood Sci Technol 2020](https://link.springer.com/article/10.1007/s00226-020-01189-y); ACU bei Chinesischer Spießtanne über 40 mm Dicke wegen Dämpfung nicht mehr einsetzbar — [MDPI Appl Sci 14/434](https://mdpi.com/2076-3417/14/1/434) (Suchauszug); Brettschichtholz mit 120 kHz ACU (Delaminationen) — [Sanabria et al. 2011, ETH](https://research-collection.ethz.ch/bitstream/handle/20.500.11850/36154/2/hf.2011.050.pdf).
- [Bewertung] ACU quer durch 180–240 mm Altholz ist nach diesen Belegen (Grenze ~40 mm) aussichtslos. Ultraschall braucht Kontakt.
- [belegt] Trockengekoppelte Radsonden: Patente für Gummi-Radsonden ohne Flüssigkeit mit getrenntem Sender/Empfänger — [US11841344](https://patents.google.com/patent/US11841344); Rollen-Array für Holzeigenschaften — [US6684705](https://patents.google.com/patent/US6684705); „Sonic lumber tester“ mit federnd (Luftfeder) angedrückten Rollwandlern an bewegtem Schnittholz, misst Spannungswellengeschwindigkeit je Abschnitt — [US-Patent 9383341](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/9383341); Luft koppelt schlecht ins Holz — [US6688178](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/6688178). Älteres Patent nennt Radwandler von James Instruments (Chicago). Nur Patente, keine Produkt-/Leistungsdaten.
- [belegt] Ultraschall (Laufzeit) schneidet bei Altholz schlechter ab als Längsschwingung (R² 0,66/0,60 vs. 0,75/0,77) — siehe Bericht, [Llana et al. 2023](https://www.ndt.net/article/construction_and_building_materials/papers/1-s2.0-S0950061823021566-main.pdf).

**(c) Nadeleindringung, Bohrwiderstand**
- [belegt] Pilodyn: Korrelation Eindringtiefe zu Dichte r = 0,40–0,92 je nach Art und Messanzahl (andere Quelle 0,74–0,92); Nadel erfasst nur äußere 2–3 cm; Resistograph für Dichte zuverlässiger als Pilodyn (Waldkiefer) — [Gonzalez et al. 2015, BioResources 10(2) 2256](https://bioresources.cnr.ncsu.edu/wp-content/uploads/2016/06/BioRes_10_2_2256_Gonzalez__InSitu_Assess_Struct_Timber_Density_Non_Semi_6694.pdf); [Karlinasari et al. 2021, BioResources 16(2) 3032](https://bioresources.cnr.ncsu.edu/wp-content/uploads/2021/03/BioRes_16_2_3032_Karlinasari_OAODS_Use_Pin_Penetration_Determin_Wood_Density_Indonesian_Species_18321.pdf) (Suchauszüge). Kein Preis gefunden.
- [belegt] Bohrwiderstand: korreliert mit Dichte/Härte, völlig zersetztes Holz zeigt keinen Widerstand; USDA FPL: erkennt zuverlässig, ob am Messpunkt Abbau vorliegt; Zusammenhang Bohrwiderstand–mechanische Eigenschaften jedoch schwach; Nadel 1,5–3 mm — [USDA FPL GTR-159 (Archiv)](https://webarchive.library.unt.edu/web/20090304232657/http://www.fpl.fs.fed.us/documnts/fplgtr/fpl_gtr159.pdf); [Springer-Kapitel 10.1007/978-94-007-0560-9_5](https://link.springer.com/content/pdf/10.1007%2F978-94-007-0560-9_5.pdf) (Suchauszüge).
- [belegt] IML-RESI MD300 nutzt einen Akkubohrer als Antrieb, vom Hersteller als kostensparendes Gerät für Voruntersuchungen auf Hohlräume, Fäule und Risse beworben — [DirectIndustry](https://directindustry.com/prod/iml/product-4569558-2573717.html). Patente zu Aufsätzen für handelsübliche Akkubohrer, explizit mit Ziel niedriger Kosten — [US6290437](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/6290437); [US10928377](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/10928377).
- Keine Open-Source-Bauanleitung für Bohrwiderstand gefunden (Lücke).

**Kommerzielle Preise**
- [belegt] Gebrauchte stationäre Sortiermaschine Dynalyse Dynagrade: 12.000 EUR netto EXW — [Machineseeker](https://www.machineseeker.ie/dynalyse-dynagrade/i-17542298). Brookhuis bewirbt das MTG als „low cost“, Klassen per Lizenz nachrüstbar, ohne Preis — [DirectIndustry Brookhuis](https://www.directindustry.com/prod/brookhuis-micro-electronics/product-63933-1265855.html). Fakopp PLG: E-Modul und Rohdichte nach EN 338 in ca. 1 s je Brett, Waage 30–500 kg, Preis nur auf Anfrage — [alatuji.co.id](https://alatuji.co.id/?p=4941).
- Keine öffentlichen Preise gefunden für: MTG, BING, Fakopp Microsecond Timer, Sylvatest Duo, Pundit, PiCUS, ArborSonic, Arbotom, Pilodyn, Resistograph/IML-RESI.

### Inferences
- [Schätzung, Bauteile Dez 2026, ungeprüft] DIY-Eigenfrequenz-Set: Piezo-Scheibe/Kontaktmikrofon 2–10 EUR; analoger MEMS-Beschleunigungssensor (z. B. ADXL1002-Breakout, Bandbreite im kHz-Bereich) 30–60 EUR; USB-Audiointerface 24 bit/48 kHz 30–100 EUR; I²S-MEMS-Mikrofon 5–15 EUR; Hubmagnet 12–24 V + MOSFET-Treiber 15–40 EUR; Gummihammer/Stahlkugel als Schläger 5 EUR. Summe ca. 60–200 EUR plus Pi/Pico (vorhanden).
- [Schätzung] DIY-Laufzeit: 2 Piezo-Wandler 40 kHz (Luft-Wandler wie HC-SR04-Kapseln sind für Holzkontakt ungeeignet; Kontaktwandler 50–100 kHz aus Industrie kosten eher 100–500 EUR das Paar), HV-Pulser (100–400 V) Eigenbau 30–80 EUR, Erfassung mit Pico-ADC (500 kS/s reicht für ~1 µs Auflösung nur grob) oder Red Pitaya/USB-Oszilloskop (ca. 200–700 EUR). Einsatzpunkt-Detektion per Software (Kreuzkorrelation, AIC-Picker).
- [Schätzung] DIY-Bohrwiderstand: Akkubohrer mit 1,5–3-mm-Nadelbohrer, Strommessung (INA226/ACS712, 3–10 EUR) am Motor, Wegmessung per Linearführung + Encoder; Vorschub muss konstant sein, sonst misst der Strom vor allem die Andruckkraft — die Patente zeigen, dass genau die Vorschubführung der eigentliche Aufwand ist.
- [Bewertung] Gegenüber kommerziell: Eigenfrequenz DIY ≈ gleichwertig (Frequenz ist sehr genau messbar, Fehler sitzt in ρ und L; Validierung gegen MTG möglich, siehe Bericht). Laufzeit DIY deutlich schlechter (Trigger, Kopplung, Totzeit; schon kommerziell Faktor 1,11–1,31 Überschätzung). Bohrwiderstand DIY qualitativ (Fäule ja/nein) machbar, quantitativ schwer.
- [Bewertung] Teure Optionen knacken: (1) MTG/BING durch Pi-Eigenbau ersetzen und gegen ein geliehenes MTG kalibrieren (Hochschulen/Napier/CIRAD/TUM besitzen solche Geräte); (2) Schalltomografie statt PiCUS: Pico + 8–12 Piezos + Nägel + Hammer-Kontaktschalter, Rekonstruktion mit vorhandener Software aus der Baumforschung (z. B. Repo saintaardvark/tree_tomography als Startpunkt) — sinnvoll nur als Stichprobe an verdächtigen Enden; (3) Resistograph: IML-RESI MD300-Prinzip (Akkubohrer) mit Strommessung nachbauen, gegen eine Leihmessung kalibrieren.

### Gaps
- Keine Herstellerpreise öffentlich (MTG, BING, Fakopp, Sylvatest, Pundit, PiCUS, ArborSonic, Pilodyn, Resistograph) — Angebote anfragen.
- Volltext Smart Thumper (Abweichung App vs. BING in %) nicht gelesen (PDF verschlüsselt).
- Kein gegen EN 408 validierter Pi-Eigenbau an Bauholz gefunden (deckt sich mit Bericht).
- Keine Open-Source-Bauanleitung für DIY-Ultraschall-Pulser an Holz oder DIY-Bohrwiderstand gefunden (nur Patente).
- Bauteilpreise Dez 2026 nicht recherchiert, nur geschätzt.

## Frage 2: Belege (Paper, Repos) und Bezug zur Sortierung (DIN 4074, EN 14081, Altholz)

### Takeaway
Normativ ist nur die Eigenfrequenz/Laufzeit als Maschinensortierung (EN 14081) anschlussfähig, und auch nur über gerätespezifische Einstellungen; Dämpfung, Ultraschall-Tomografie, Pilodyn und Bohrwiderstand sind Diagnosewerkzeuge (Fäule, Hohlräume, Dichte lokal) ohne Sortiernorm. Für Altholz ist ihr Wert als Ausschluss-/Abschlagskriterium (faule Enden, Hohlräume) zu sehen, nicht als Klassenvergabe.

### Cited Findings
- [belegt] MTG lässt sich per Festigkeitsklassen-Lizenz erweitern, als Handgerät oder für Hochgeschwindigkeits-Maschinensortierung — [DirectIndustry Brookhuis](https://www.directindustry.com/prod/brookhuis-micro-electronics/product-63933-1265855.html).
- [belegt] Fakopp PLG sortiert nach E-Modul und Rohdichte gegen die EN-338-Tabelle — [alatuji.co.id](https://alatuji.co.id/?p=4941).
- [belegt] Barré et al. verweisen für Fäule-Indikatoren aus Dämpfung auf noch fehlenden Abgleich mit EN 152 — [HAL](https://hal.archives-ouvertes.fr/hal-01824007).
- [belegt] Bohrwiderstand zeigt Abbau am Messpunkt zuverlässig, ist aber schwach mit mechanischen Eigenschaften korreliert — [USDA FPL GTR-159](https://webarchive.library.unt.edu/web/20090304232657/http://www.fpl.fs.fed.us/documnts/fplgtr/fpl_gtr159.pdf).
- [belegt] Repos/Code: [saintaardvark/tree_tomography](https://github.com/saintaardvark/tree_tomography) (Pico, MicroPython, Laufzeit); [Napier TimbR (R)](https://blogs.napier.ac.uk/cwst/iet/); EMM-ARM-Dokumentation auf [Zenodo](https://zenodo.org/records/11122052/files/Thomas_Russo_Uminho2.pdf).
- Norm-Bezug Altholz (Leitfaden BW, EN 14081, keine Altholznorm): siehe Bericht, nicht wiederholt.

### Inferences
- [Bewertung] DIN 4074 (visuelle Sortierung) kennt Fäule und Insektenbefall als Ausschluss; ein DIY-Fäulehinweis (Dämpfung, Laufzeitanomalie, Bohrwiderstand) kann daher als Hinweis zur Nachprüfung dienen, nicht als Messwert in der Klassenvergabe. Normtext nicht geprüft.
- [Bewertung] Für die Projektpublikation bringt das volle Spektrum (f1, f2, f3, Biegemoden, Dämpfung) aus dem Eigenbau den größten Neuigkeitswert, weil die Literatur hier nur Labor (Roohnia, CIRAD-Bohrungen) und Stämme (Barré) kennt.

### Gaps
- DIN 4074-1-Text zu Fäule/Insekten und EN 14081-2 Anforderungen an Maschinenverfahren nicht abgerufen.
- Keine Studie gefunden, die Dämpfung oder Bohrwiderstand an verbautem Altholz gegen Bruchversuche prüft.

## Frage 3: Einbau in den Durchschub, akustische Emission beim Schieben, Risiken (Nägel, Kopplung)

### Takeaway
Am besten passt ein Messplatz am Ende der Bahn: Balken steht still auf zwei Leisten, ein Hubmagnet schlägt längs auf die Stirnseite, ein federnd angedrückter Kontaktsensor (oder Mikrofon vor der Stirn) nimmt auf. Ultraschall-Rollensonden im Durchlauf sind patentiert, aber für raue, genagelte Altholzoberflächen riskant; Roll-/Schleifgeräusch beim Schieben als Messsignal ist unbelegt.

### Cited Findings
- [belegt] Ein mechanischer Nockenhammer verringerte die Streuung der Laufzeit von 855–1095 µs (Handklopfen) auf 10–20 µs — [Hackaday.io 193030](https://hackaday.io/project/193030-exploring-the-internals-of-trees-with-sound). Spricht für automatischen Schlag (Hubmagnet/Fallhammer) statt Hand.
- [belegt] Industrielle Durchlaufprüfung: Rollwandler per einstellbarer Luftfeder an bewegtes Schnittholz gedrückt, Geschwindigkeit je Abschnitt — [US 9383341](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/9383341); Rad mit Spikes, um Rinde zu durchdringen, die Ultraschall sonst sperrt — [US6092418/6457363](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/6092418).
- [belegt] Trockengekoppelte Gummiräder mit akustischer Trennung Sender/Empfänger — [US11841344](https://patents.google.com/patent/US11841344).
- [belegt] Nägel/Metall in Altholz und faule Enden: siehe Bericht (Llana et al. 2025), dort werden faule Enden vor Messung gekappt.
- [belegt] Temperatur und Feuchte beeinflussen die Dämpfung deutlich — [Csoka 2003, AGRIS](https://agris.fao.org/search/en/records/647242432c1d629bc9790cd9).
- Akustische Emission / Rollgeräusch beim Schieben: keine Quelle gefunden, die Gleit- oder Rollgeräusche als Holzqualitätsmerkmal nutzt.

### Inferences
- [Bewertung] Durchschub-Konzept Eigenfrequenz: Endanschlag am Bahnende mit Hubmagnet (Schlag längs auf Stirn, Kunststoff-/Stahlkappe, 5–10 Schläge, Mittelung); Sensor A: Piezo/Beschleunigungssensor an Federarm gegen Stirnfläche oder Seitenfläche nahe Ende; Sensor B: Messmikrofon 2–5 cm vor der anderen Stirn. Balken währenddessen still, nicht geschoben, weil Handkontakt die Schwingung dämpft. Masse über Wägezellen unter den Leisten, Länge aus Kamerabild/Endschalter → E_dyn vollständig im Durchgang.
- [Rechnung] Aufwand f-Auflösung: Bei 1 s Aufnahme Frequenzauflösung 1 Hz, bei f1 ≈ 600 Hz entspricht das 0,17 %, E-Fehler aus f also ≈ 0,33 % (E ∝ f²); mit Interpolation der Spitze deutlich besser. Frequenz ist nicht der Engpass.
- [Bewertung] Biegemoden für lokale Schäden: mit 2–4 Sensoren entlang des Balkens (Federarme) lassen sich Biegemoden hochkant/flachkant trennen; Modalanalyse mit Modenformen braucht aber Messpunkte über die Länge und still liegenden Balken — als Forschungsoption, nicht für jeden Durchgang.
- [Bewertung] Ultraschall im Durchlauf: Rollensonden auf rauer, rissiger, verschmutzter Altholzoberfläche mit Nagelköpfen → Kopplung schwankt stark, Verschleiß/Beschädigung des Gummirads; Hand-Schiebegeschwindigkeit ungleichmäßig. Wenn überhaupt, dann quer an Stichprobenstellen (Balkenenden) mit Spitzen-/Nagelkopplung im Stillstand.
- [Bewertung] Nägel: Beim Schlag auf die Stirn harmlos (vorher Stirn prüfen), bei Bohrwiderstand und Pilodyn Bruchgefahr der Nadel; Metalldetektor (separat) vorschalten. Für Bohrwiderstand und Pilodyn ohnehin nur Stichprobe an verdächtigen Stellen (Enden, dunkle Zonen aus der Bilderkennung), da sie Löcher hinterlassen.
- [Bewertung] Rollgeräusch/Akustische Emission beim Schieben: PTFE-Gleiten ist leise und von Hand ungleichmäßig; das Signal wäre von Oberfläche und Schiebekraft dominiert. Ohne Beleg nicht verfolgen; höchstens als Nebenprodukt aufzeichnen, wenn das Mikrofon ohnehin da ist.

### Gaps
- Keine Belege zu Einfluss von Gleitleisten-/PTFE-Lagerung auf f1 und Dämpfung bei 25–90-kg-Balken.
- Keine Belege zu akustischer Emission oder Gleitgeräusch als Qualitätsmerkmal.
- Keine Erfahrungswerte zu Rollensonden an Altholz.
- Einfluss eingeschlossener Nägel auf Ultraschall-Laufzeit nicht beziffert gefunden.
