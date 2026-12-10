# Tracheideneffekt und weitere optische Oberflächenverfahren für den Vier-Seiten-Scanner (Stand 04.12.2026)

Vorbemerkung: Der Bericht „Scanaufbau mit vier Kameras“ nennt den Tracheideneffekt bereits als Ausbauidee (US 3976384, Pan et al. 2021) und die Kreuzpolarisation mit Polfolie. Das wird hier nicht wiederholt, sondern vertieft. Mehrere Springer-Volltexte waren für den Abruf gesperrt. Zahlen daraus stammen aus Suchauszügen; das ist jeweils vermerkt.

## 1. Lässt sich der Tracheideneffekt mit Pi-Kamera und billiger Laserdiode nachbauen, und wie genau ist der Faserwinkel?

### Takeaway
Ja, physikalisch ist das plausibel: Industrie und Forschung nutzen für Nadelholz einfache Hardware, etwa einen Punktlaser mit 660 nm und 5 mW und eine Graustufen-CMOS-Kamera. Auf gehobeltem Nadelholz sind Fehler unter 1° bis etwa 1° belegt. Auf sägerauem Holz steigt der Fehler auf bis zu 4,6°, auf Laubholz mit rotem Laser auf etwa 8° oder mehr, bis zur Unbrauchbarkeit. Einen Nachbau mit Raspberry Pi und Genauigkeitsangabe fand die Recherche nicht. Die Genauigkeit mit Pi-Kamera ist darum unbelegt und muss gemessen werden.

### Cited Findings
**Physik und Messgröße**
- Ein runder Laserpunkt senkrecht auf Holz wird zu einer Ellipse, deren große Achse in Faserrichtung liegt. Ursache: Licht wird längs der Fasern besser geleitet als quer. Das Verfahren misst nur den Faserwinkel in der Oberfläche, nicht den Tauchwinkel (dive angle). [belegt] — [Besseau et al. 2019, LaBoMaP/COMPWOOD](https://open.lnu.se/index.php/compwood/article/download/1794/1788/4681); [Besseau et al. 2020, J Wood Sci](https://link.springer.com/10.1186/s10086-020-01922-y)
- Bei größerem Tauchwinkel wird auch der Oberflächenwinkel ungenauer: bis zu 10° Fehler bei 10° Tauchwinkel. Der Achsenverhältnis-Wert (klein/groß) dient als Schätzer des Tauchwinkels. [belegt, Suchauszug] — [Hu, Tanaka, Ohtani 2004, J Wood Sci 50:321–326](https://jwoodscience.springeropen.com/counter/pdf/10.1007/s10086-003-0569-z.pdf); [Besseau et al. 2020](https://link.springer.com/10.1186/s10086-020-01922-y)
- Anwendungen in Nadelholz sind Faserwinkel, Äste (Törmänen & Mäkynen 2009) und Markröhre (Briggert et al. 2018). Rund um Äste zeigen Ellipsen auf beiden Seiten des Asts in verschiedene Richtungen. Daraus entsteht das Astsignal. [belegt, Suchauszug] — [Wood Sci Technol 2025](https://link.springer.com/article/10.1007/s00226-025-01653-7); [Wood Sci Technol 2024](https://link.springer.com/10.1007/s00226-024-01586-7)
- Feuchte vergrößert die Ellipsen; nasses Holz ist leichter zu messen als trockenes. [belegt, Suchauszug] — [Besseau et al. 2020](https://link.springer.com/10.1186/s10086-020-01922-y)
- Ursprung: Patent US 3976384 (1976), Erkennung von Holzfehlern über die Lichtstreuung. [belegt] — [USPTO 3976384](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/3976384). MiCROTEC nennt 1997 als Einführung des „laser scattering effect (tracheid effect)“ in seine Scanner. [belegt, Suchauszug] — [LIGNA 2019, MiCROTEC-Meilensteine](https://www.messe.de/apollo/ligna_2019/obs/Binary/A922893/922893_01820507.pdf)

**Genauigkeit**
- Hu et al. 2004 (Sugi und japanische Buche, modifizierte Hough-Ellipsenanalyse, Hauptkomponentenanalyse für den Winkel): Gehobelte Proben waren genauer als gesägte. Für sägeraues Sugi ist ein Höchstfehler von 4,6° zitiert. Ob diese Zahl von Hu stammt, ist im Auszug nicht eindeutig. [belegt, Suchauszug, Zuordnung unsicher] — [Hu et al. 2004](https://jwoodscience.springeropen.com/counter/pdf/10.1007/s10086-003-0569-z.pdf)
- LaBoMaP-Scanner (1064 nm, regelbar bis 1 W, NIR-Kamera Basler acA2000-340km NIR, 2048 x 1088 px, 340 fps): Bei europäischen Laub- und Nadelhölzern liegt der Messfehler des Faserwinkels unter 1°. [belegt] — [Besseau et al. 2019](https://open.lnu.se/index.php/compwood/article/download/1794/1788/4681); Kamera: [Suchauszug zu Besseau 2020](https://link.springer.com/10.1186/s10086-020-01922-y)
- Tan et al. 2023 (Dark Red/Light Red Meranti, Laserpunktprojektoren mit 650 und 808 nm, Industrie-Farbkamera Hikrobot MV-CE200-10UC, Winkel per PCA in 30°-Schritten): Roter Laser auf gefrästem Meranti RMSE 7,89°, auf Kiefer 1,16°. Auf rauem Meranti ist der rote Laser „praktisch unbrauchbar“. Der Rotkanal lieferte für beide Wellenlängen das beste Ergebnis. 808 nm wurde gewählt, weil er auf allen drei Farbkanälen gleich anspricht. [belegt, Suchauszug] — [Tan et al. 2023, Eur J Wood Prod 81:1413–1426](https://springerlink.bibliotecabuap.elogim.com/10.1007/s00107-023-01980-1)
- 60 malaysische Holzarten mit 650-nm-Laser: Holzfarbe und Dichte bestimmen, ob sich der Winkel bestimmen lässt. [belegt, Suchauszug] — [Wood Sci Technol 2025, 10.1007/s00226-025-01653-7](https://link.springer.com/article/10.1007/s00226-025-01653-7)
- Birke: Laserstreuung und Bruchflächenwinkel korrelierten mit r = 0,94 (kleine Proben). [belegt, Suchauszug] — [Materials and Structures 2022](https://link.springer.com/content/pdf/10.1617/s11527-022-01995-9.pdf)

**Belege für billige Hardware**
- Brännström et al. 2008: Der Tracheidenscanner im Sägewerk besteht aus Laser, Kamera und Rechner. Eine runde Punkt-Laserdiode mit 660 nm und 5 mW, dazu eine Graustufen-CMOS-Kamera (CCF 15), misst eine Linie je Brett mit 250 Hz. Ausgewertet werden die Exzentrizität e = (a−b)/b, die Ellipsenfläche sowie Mittelwert, Median und Streuung des Faserwinkels. [belegt] — [Brännström et al. 2008, BioResources 3(2)](https://bioresources.cnr.ncsu.edu/BioRes_03/BioRes_03_2_0437_Brannstrom_MO_Sawn_Wood_Strength_Predict.pdf)
- Ergebnis dort an Fichte: Allein aus den Tracheidendaten erreichte die Biegefestigkeit (MOR) R² = 0,40 (Training, erstes Brett) bzw. 0,34 (Vorhersage). Zusammen mit anderen Größen stieg der Wert auf 0,44 bis 0,51. Am Stamm lag er bei 0,15. Fazit der Autoren: Das reicht für eine „grobe Festigkeitsschätzung“. [belegt] — [Brännström et al. 2008](https://bioresources.cnr.ncsu.edu/BioRes_03/BioRes_03_2_0437_Brannstrom_MO_Sawn_Wood_Strength_Predict.pdf)
- Schlotzhauer et al. (zitiert): Ein roter Scanner mit 660 nm und 100 mW wirkt sehr gut auf Fichte, aber nicht auf Eiche. [belegt] — [Besseau et al. 2019](https://open.lnu.se/index.php/compwood/article/download/1794/1788/4681)
- Ein DIY-, Webcam- oder Pi-Nachbau mit veröffentlichter Genauigkeit wurde nicht gefunden, ebenso wenig Open-Source-Code auf GitHub. Hu et al. 2004 beschreiben den Algorithmus (Sobel, Hough-Ellipse, PCA) so genau, dass man ihn nachbauen kann. [belegt, Fehlbefund] — [Suche/Hu et al. 2004](https://jwoodscience.springeropen.com/counter/pdf/10.1007/s10086-003-0569-z.pdf)

**Faserwinkel und Festigkeitsmodell**
- Olsson et al. 2013 (105 Fichtenbretter 45 x 145 x 3600 mm): Mit Punktlaserscannen wird der lokale Faserwinkel auf Breit- und Schmalseiten gemessen. Daraus folgt ein lokaler E-Modul längs des Bretts, und dessen Minimum dient als Indikator. Erreicht wird R² = 0,68 bis 0,71 gegen die Biegefestigkeit. [belegt, Suchauszug] — [Olsson et al. 2013, Eur J Wood Prod 71:319–333](https://link.springer.com/doi/10.1007/s00107-013-0684-5); [LUP](https://lup.lub.lu.se/record/4770321)
- Zum Vergleich der dynamische E-Modul allein: bei Fichte R² etwa 0,5 bis 0,58. Briggert et al. 2020 (Zugfestigkeit): Indikator R² = 0,69, dynamischer E-Modul 0,53. Scannen sägerauer Bretter sortiert fast so genau wie Scannen gehobelter Bretter. [belegt, Suchauszug] — [Briggert, Olsson, Oscarsson 2020, Mater Struct](https://link.springer.com/content/pdf/10.1617/s11527-020-01460-5.pdf); [Ann For Sci 2018](https://annforsci.biomedcentral.com/articles/10.1007/s13595-018-0781-z)
- Für Buche gibt es ein 3D-Faserwinkelmodell für die Zugfestigkeit. [belegt, nur Titel] — [Constr Build Mater 2021](https://www.sciencedirect.com/science/article/abs/pii/S0950061821002877)

### Inferences
- [Rechnung] Bei 35 cm Abstand liefert das Camera Module 3 etwa 10 px/mm (Bericht „Scanaufbau“). Eine Ellipse mit einer großen Achse von 3 bis 8 mm hat dann 30 bis 80 px Länge. Für den Winkel per PCA (Hauptkomponentenanalyse) reicht das. Der Laser muss im eigenen Bild mit ausgeschalteten LEDs liegen, wie beim Abstandslaser.
- [Bewertung] Eine Genauigkeit von 1 bis 3° auf gehobeltem, hellem Nadelholz ist mit Pi-Kamera und 5-mW-Diode realistisch, auf sägerauem Holz eher 3 bis 5°. Das ist aus den Laborwerten übertragen, nicht gemessen. Laubholz (Eiche) mit rotem Laser wird vermutlich nicht gehen. 808/850/980 nm mit NoIR-Kamera ist der billige Versuch, 1064 nm braucht InGaAs- oder NIR-optimierte Sensoren.
- [Bewertung] Ein Einzelpunkt misst nur eine Spur. Olsson/WoodEye-artige Karten brauchen Punktreihen quer über die Fläche (DOE-Punktgitter oder mehrere Dioden) und eine dichte Abtastung längs, zum Beispiel einen Halt alle 1 bis 5 mm. Bei Halten im Abstand von 10 bis 30 cm (Messrad-Takt) entsteht keine Faserwinkelkarte. Das passt nicht zum Stopp-und-Foto-Ablauf und würde Aufnahmen in Bewegung verlangen (Abschnitt 4).
- [Bewertung] Für die Festigkeit ist der lokale Faserwinkel um Äste der Wert mit Belegen (Olsson). Ohne dichte Karte bleibt nur eine grobe Schätzung (Brännström, R² ≈ 0,3 bis 0,4).

### Gaps
- Volltexte von Hu 2004, Besseau 2020, Tan 2023, Olsson 2013 und der Malaysia-Studie 2025 ließen sich nicht abrufen. Genaue Fehlertabellen je Art und Oberfläche fehlen.
- Nicht gefunden: Simonaho 2004 und Nyström 2003 mit Zahlen, Zhou & Shen 2003 nur zitiert. Ellipsen auf Druckholz, Fäule und als Dichteschätzer sind nicht belegt. Ein Patent nennt Druckholz als tracheidbasiert erkennbares Merkmal, das durch Harz und Bläue gestört wird ([US 7679752](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/7679752)). Eine Studie zur Treffsicherheit fand sich nicht.
- Keine Studie mit Raspberry-Pi-Kamera oder Webcam.

## 2. Welche Bauteile (Preise in EUR, Dezember 2026) und welche Software?

### Takeaway
Ein Tracheiden-Prüfaufbau kostet unter 100 EUR zusätzlich zum geplanten Scanner: Punkt- oder DOE-Lasermodul 35 bis 60 EUR, optional eine NoIR-Kamera und ein Filter. Software gibt es nicht fertig. Ein Ellipsenfit mit OpenCV/numpy (Schwellwert, Momente oder PCA, `cv2.fitEllipse`) ist schnell geschrieben. Industriescanner (MiCROTEC Goldeneye/WoodEye, Weinig LuxScan) haben keine öffentlichen Preise.

### Cited Findings
- Picotronic Mikro-Punktlasermodul, 650 nm, 0,4 mW, Laserklasse 1, 5 x 12 mm: etwa 36,89 bis 42,77 EUR je Bauform. [belegt, Suchauszug] — [Picotronic](https://picotronic.de/picopage/de/product/detail/id/357371)
- DOE-Module 650 nm, 5 mW (Gitter 10 x 10) sind als Klasse 1M oder 3R eingestuft. Klasse-1-DOE-Module gibt es bei 635 nm, 1 mW, 24 V (Kreis aus 72 Punkten und andere Muster). [belegt, Suchauszug] — [Picotronic DOE 635 nm Klasse 1](https://www.picotronic.de/picopage/en/product/detail/id/358660/category/2); [Picotronic Übersicht](https://picotronic.de/picopage/de/product/detail/id/85974)
- Laserfuchs-Punktlaser im Handel (Voelkner). [belegt, ohne geprüften Preis] — [Voelkner](https://www.voelkner.de/products/8475999/Laserfuchs-Punktlaser.html)
- Global-Shutter-Kameras für den Pi: Arducam IMX296 Farbe mit M12 für 64,99 USD, Arducam Mira220 Mono für 109,99 USD. [belegt, Suchauszug] — [Arducam GS](https://www.arducam.com/blog/product-category/embedded-camera-module/cameras-for-raspberrypi/raspberry-pi-camera-raspistill-raspvivid/gs-camera/)
- MiCROTEC: Goldeneye 300/800 mit „grain deviation (laser scatter)“, Goldeneye 900 (Querförderung) mit Laserstreuung, 3D-Laser und Farbe. Woodeye kombiniert Streulaser, 3D-Laser, Farbe, Röntgen und Hyperspektral. Preise gibt es nur auf Anfrage. [belegt] — [LIGNA-Datenblätter](https://www.messe.de/apollo/ligna_2019/obs/Binary/A922892/922892_01820493.pdf); [MiCROTEC Woodeye Wide](https://microtec.eu/en/products/woodeye-wide); [MiCROTEC Goldeneye](https://www.microtec.eu/en/products/goldeneye-900)
- Weinig EasyScan C (LuxScan-Linie, Kappoptimierung): Punktlaser und Farbkameras sind als Option ergänzbar. [belegt] — [Höchsmann-Lexikon](https://wtp.hoechsmann.com/en/lexikon/35829/weinig_easyscan_c)
- Patente: US 6624883 (Faserrichtung), US 7466403 („Grain angle sensor“), US 7499171 (Tauchwinkel aus Reflexionsmustern), US 7715011 (Markröhre/Jahrringkrümmung), US 8780360 (MiCROTEC, polarisierter Strahl). [belegt, Titel] — [US 6624883](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/6624883), [US 7466403](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/7466403), [US 7499171](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/7499171), [US 7715011](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/7715011), [US 8780360](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/8780360)

### Inferences
- [Schätzung] Prüfaufbau Stufe 0c: ein Klasse-1-Punktlaser 650 nm (~40 EUR), ein 635-nm-DOE-Modul Klasse 1 (~50 bis 80 EUR, Preis nicht belegt), optional ein Camera Module 3 NoIR mit 850- oder 808-nm-Diode für Laubholz (~60 bis 80 EUR). Zusammen 100 bis 200 EUR.
- [Bewertung] Software: Je Punkt ein Bildausschnitt, Hintergrund (LED aus, Laser aus) abziehen, Schwellwert bei einem Anteil des Maximums, gewichtete Momente zweiter Ordnung, daraus Winkel, Achsenverhältnis und Fläche. Das ist robuster als ein Kantenfit und entspricht der PCA in Tan 2023 und Hu 2004. Gesättigte Pixel verfälschen die Ellipse; Belichtung so regeln, dass der Kern knapp unter der Sättigung liegt. RAW/DNG bevorzugen, Rotkanal (bei Bayer-Sensor) verwenden, wie in Tan 2023.
- [Bewertung] „Teure Optionen knacken“: Die Industrie nutzt dasselbe Prinzip mit Diodenlaser und Flächenkamera. Der Preis steckt in Durchsatz (bis 450 m/min), Robustheit und Sortiersoftware. Für den langsamen Durchschub sind dichte Punktreihen der Ersatz: ein DOE mit 72 Punkten oder ein 10 x 10-Gitter plus Messrad-Takt.

### Gaps
- Keine Preise für MiCROTEC, Weinig oder Finscan, auch keine Preise für DOE-Module in EUR für Dezember 2026.
- Keine Prüfung, ob die Picotronic-Angaben aktuell sind.

## 3. Funktioniert es an Altholz (verwittert, gehobelt vs. sägerau, Farbe, Anstrich)?

### Takeaway
Dazu gibt es keine Studie. Alle Belege zeigen, dass raue Oberflächen, dunkle Farbe und Extraktstoffe das Signal schwächen. Bei gehobeltem Nadelholz klappt es gut, sägerau schlechter. Für verwittertes Altholz mit Vergrauung, aufgestellten Fasern, Anstrich oder Schmutz ist daher ein schwaches oder gestörtes Signal zu erwarten. Ein Anstrich wird das Signal vermutlich ganz verdecken; das ist eine Bewertung, kein Beleg.

### Cited Findings
- Auf rauem Laubholz ist der Effekt stark gestört. Messungen auf geschliffenem und gehobeltem Holz sind besser als auf sägerauem. [belegt, Suchauszug] — [Besseau et al. 2020](https://link.springer.com/10.1186/s10086-020-01922-y); [Hu et al. 2004](https://jwoodscience.springeropen.com/counter/pdf/10.1007/s10086-003-0569-z.pdf)
- Rotes Licht wird von Färbungen durch Extraktstoffe oder Beize absorbiert, die den Tracheideneffekt überdecken können. Chromophore Extraktstoffe gelten als Ursache der Unterdrückung im Laubholz. [belegt, Suchauszug] — [HAL hal-02454697, Messung an trockenem und sägerauem grünem Laubholz](https://hal.science/hal-02454697); [Wood Sci Technol 2025](https://link.springer.com/article/10.1007/s00226-025-01653-7)
- Harz („pitch“) und Bläue können tracheidbasierte Merkmale stören. [belegt] — [US 7679752](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/7679752)
- Sägeraue Fichtenbretter lassen sich nach Faserwinkel fast so gut sortieren wie gehobelte (Briggert 2020). Das gilt für frisches Bauholz, nicht für Altholz. [belegt, Suchauszug] — [Briggert et al. 2020](https://link.springer.com/content/pdf/10.1617/s11527-020-01460-5.pdf)
- Eine Studie von 1992 untersuchte Laserprofilmessung an verwittertem Holz, nicht den Tracheideneffekt. [belegt, Suchauszug] — Quelle im Suchergebnis nicht verlinkt; nur als Hinweis.

### Inferences
- [Bewertung] Am HNEE-Altholz zuerst an je fünf Stellen pro Zustand prüfen: gehobelt hell, sägerau, vergraut, angestrichen, verschmutzt; Fichte/Kiefer gegen Eiche. Als Referenz dient der Faserwinkel per Ritzprobe (scribe test) oder an einer Spaltfläche.
- [Bewertung] Vergraute Oberflächen sind oberflächlich abgebaut (Lignin), mit losen Fasern. Das kann die Ellipse auffächern. Eine tiefer eindringende NIR-Wellenlänge (808/850 nm) ist dort wohl günstiger als 650 nm, weil sie auch bei Meranti besser war.
- [Bewertung] Nebennutzen auch ohne Winkel: Wo die Ellipse fehlt (Achsenverhältnis ≈ 1), liegt ein Ast, Fäule, Anstrich oder Schmutz vor. Das ist ein billiger Zusatzkanal für das Netz.

### Gaps
- Keine Messung an Altholz, an verwittertem oder angestrichenem Holz. Fäuleerkennung per Tracheideneffekt ist nicht belegt.

## 4. Laserschutz (Klasse, Augen) und Einbau im Durchschub

### Takeaway
Für 650 nm gibt es Punktlaser mit 0,4 mW in Klasse 1. Rote 5-mW-Punktlaser und DOE-Module sind meist 1M oder 3R, 635-nm-DOE mit 1 mW gibt es in Klasse 1. Die Industrie nimmt 5 mW (Brännström). Bei Klasse 1 ist das Signal schwächer; das gleicht im Stillstand eine längere Belichtung aus. Für eine Faserwinkelkarte muss in Bewegung aufgenommen werden. Das geht beim Laserpunkt eher als bei Fotos, weil kurze Belichtungen reichen.

### Cited Findings
- Klasseneinstufungen am Markt: 650 nm/0,4 mW Klasse 1; 650 nm/5 mW DOE Klasse 1M oder 3R; 635 nm/1 mW DOE Klasse 1. [belegt, Suchauszug] — [Picotronic](https://picotronic.de/picopage/de/product/detail/id/357371); [Picotronic DOE](https://www.picotronic.de/picopage/en/product/detail/id/358660/category/2)
- Ab 3R ist ein Laserschutzbeauftragter Pflicht. Der Lidschlussreflex bei Klasse 2 trat nur bei unter 20 % der Testpersonen auf. [belegt, schon im Bericht „Scanaufbau“] — [LUBW](https://www.lubw.baden-wuerttemberg.de/documents/10184/731821/6_Anwendung+der+OStrV+-+techn.+Regeln+zur+Laserstrahlung.pdf/b5503c4a-cbd8-4feb-9efb-e591cfade7c0); [Uni Heidelberg](https://www.uni-heidelberg.de/en/node/43569)
- Der Industriescanner misst online mit 250 Hz im Durchlauf. [belegt] — [Brännström et al. 2008](https://bioresources.cnr.ncsu.edu/BioRes_03/BioRes_03_2_0437_Brannstrom_MO_Sawn_Wood_Strength_Predict.pdf)
- Der Laborscanner BobiScan zeichnet Punktlagen beim Vorschub auf; Auflösung längs 1 mm. [belegt, Suchauszug] — [Wood Sci Technol 2024](https://link.springer.com/article/10.1007/s00226-024-01583-w)

### Inferences
- [Rechnung] Bewegung: Bei 0,2 m/s und 100 µs Belichtung wandert der Balken 0,02 mm. Die Ellipse verschmiert nicht. Der Rolling Shutter des IMX708 braucht etwa 27 µs je Zeile (69 ms für rund 2600 Zeilen, Forenwert aus dem Bericht). Eine 5 mm hohe Ellipse bei 10 px/mm überdeckt 50 Zeilen, also 1,3 ms; der Balken wandert dabei 0,27 mm. Liegt die Bewegung quer zur Zeilenrichtung, wird die Ellipse leicht geschert, um bis zu etwa 3° bei 5 mm Achse. Abhilfe: Bewegungsrichtung parallel zu den Sensorzeilen legen (dann nur Versatz), Geschwindigkeit aus dem Messrad herausrechnen, oder ein Global-Shutter-Modul für den Laser (IMX296, ~65 USD).
- [Bewertung] Einbau: Ein eigenes, kleines Modul je Seite (Laser plus Global-Shutter-Kamera dicht an der Fläche, z. B. 10 bis 15 cm) mit Bandpass 650 nm im Dauerlauf mit 30 bis 60 fps, getrennt von den Fotokameras. Laser senkrecht auf die Fläche, Kamera schräg daneben, damit Spiegelreflexe nicht ins Bild fallen. Ein Gehäuse mit Bürstenvorhang am Ein- und Auslauf verhindert, dass Streulicht austritt, und hilft bei der Einstufung.
- [Bewertung] Klasse 1 bevorzugen. 1M- oder 3R-DOE-Module nur nach Gefährdungsbeurteilung und mit Gehäuse. Die bloße Verkapselung macht ein Gerät nicht formal zu Klasse 1; dafür wäre eine Bewertung der fertigen Anlage nötig.

### Gaps
- Keine gemessenen Signal-Rausch-Werte für 0,4-mW-Laser auf Holz mit der Pi-Kamera.
- Die Klassengrenzen nach EN 60825-1 wurden nicht als Primärquelle gelesen.

## 5. Weitere Verfahren: Polarisation, photometrisches Stereo und Streifenprojektion, Event-Kameras, Speckle

### Takeaway
Polarisationskameras (IMX250MZR/IMX264MZR) kosten als Industriekamera etwa 2.500 USD und mehr. Für den Pi gibt es kein fertiges Modul. Billig ist nur ein Polfilter vor dem Pi oder ein drehender Filter im Stillstand. Streifenprojektion mit Beamer ist als DIY verbreitet, bringt aber für Risse unter 1 mm wenig gegenüber Streiflicht. Event-Kameras kosten 2.400 EUR und mehr (akademisch) und bieten beim langsamen Durchschub keinen klaren Nutzen. Speckle-Verfahren messen Rauheit und Mikrorisse im Labor, ein Nutzen für Fäule ist nicht belegt.

### Cited Findings
**(b) Polarisation**
- Sony IMX250MZR: 5 MP, Global Shutter, Polarisatoren in vier Richtungen auf dem Chip. Der IMX264MZR bietet dieselbe Leistung „zu reduzierten Kosten“ (Lucid Phoenix). [belegt] — [DirectIndustry/Sony](https://www.directindustry.com/prod/sony-semiconductors/product-29226-2018577.html); [Lucid Phoenix IMX264MZR](https://thinklucid.com/?p=70179)
- Preis: SVS-Vistek/Allied Vision exo250ZU3 (IMX250MZR, USB3) 2.530 USD, nur in Nordamerika. Lucid Phoenix/Triton bei Edmund nur auf Anfrage. [belegt] — [Machine Vision Store](https://machinevisionstore.com/catalog/details/12316); [Edmund Optics Triton TRI050S-PC](https://www.edmundoptics.com/p/lucid-vision-labs-tritontrade-tri050s-pc-sony-imx264-50mp-polarized-monochrome-camera/41828/)
- Kein Arducam/Pi-Polarisationsmodul gefunden. [belegt, Fehlbefund] — [Arducam GS-Kategorie](https://www.arducam.com/blog/product-category/embedded-camera-module/cameras-for-raspberrypi/raspberry-pi-camera-raspistill-raspvivid/gs-camera/)
- Polarisation am Holz ist in Patenten belegt: Ein MiCROTEC-Patent misst den Faserwinkel aus der Polarisationsänderung des reflektierten Strahls und markiert unzuverlässige Punkte als Fehler (US 8780360). Ein Patent des NRC Kanada trennt elliptisch polarisiertes Licht mit Faserinformation von linear polarisiertem Licht mit Rauheitsinformation (US 6624883). Finnische und österreichische Patente ab 1981 prüfen Holzoberflächen mit linear polarisiertem HeNe-Licht (632,8 nm). [belegt] — [US 8780360](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/8780360); [US 6624883](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/6624883); [US 4764017](https://patents.google.com/patent/US4764017); [AT394780B](https://patents.google.com/patent/AT394780B/esLanguage)

**(c) Photometrisches Stereo, strukturiertes Licht, Streifenprojektion**
- DIY-Streifenprojektion: Ein Raspberry Pi steuert einen DLP LightCrafter 4500 (GitHub samvrocks), dazu ein Endoskop-Scanner mit Pi 2 (MDPI Electronics 2016) und ein Drehteller-Projekt. Genauigkeitswerte geben sie nicht an. [belegt] — [GitHub 3D-dlp-scanner-system](https://github.com/samvrocks/3D-dlp-scanner-system); [MDPI Electronics 5(3):43](https://www.mdpi.com/2079-9292/5/3/43); [GitHub turntable](https://github.com/marcelbonnici/turntable)
- OpenScan (Pi): Hackster nennt 10 µm mit der HQ-Kamera. Das ist Photogrammetrie, keine Streifenprojektion, und die Herkunft der Zahl ist unklar. [belegt, schwach] — [Hackster](https://www.hackster.io/news/thomas-megel-s-openscan-offers-10-micron-3d-scanning-on-a-raspberry-pi-and-hq-camera-module-308a2540c5b8); [Tom's Hardware](https://www.tomshardware.com/uk/news/raspberry-pi-openscan-arducam-update)
- Photometrisches Stereo: Belege und Code stehen schon im Bericht „Scanaufbau“ (Soukup 2022, NickBuryak/PhotometricStereo); hier nicht wiederholt.

**(d) Event-Kameras**
- Prophesee EVK4 HD: Sony IMX636, 1280 x 720, USB 3.0, 40 g. Preis nur auf Anfrage (auch bei 1stVision). [belegt] — [Prophesee EVK4 Brief 2026](https://www.prophesee.ai/wp-content/uploads/2026/03/EVK4-HD-Prophesee-Evaluation-Kit-Brief-2026.pdf); [1stVision](https://1stvision.com/cameras/EVK4-HD-USB-event-camera-evaluation-kit)
- iniVation DVXplorer Micro (640 x 480) kostet akademisch 2.400 EUR, der DVXplorer akademisch 3.500 EUR. [belegt, Suchauszug] — [iniVation Shop Micro](https://shop.inivation.com//products/dvxplorer-micro-academic-rate); [iniVation Shop DVXplorer](https://shop.inivation.com/products/dvxplorer-acadamic-rate)

**(e) Speckle**
- Speckle-Interferometrie schätzt die Rauheit von Holzbrettern (1,55 bis 12,69 µm) übereinstimmend mit klassischen Verfahren; laut Autoren für die Linie denkbar. [belegt, Suchauszug] — [Surface roughness estimation of wood boards using speckle interferometry, 2020](https://ouci.dntb.gov.ua/works/4KodvyJ4)
- Mikrorisse durch Trocknung wurden über Änderungen der Speckle-Intensität erkannt; die Rissmenge korrelierte mit der Trocknungsstärke. [belegt] — [Opt Eng 40(5), 2001](https://proceedings.spiedigitallibrary.org/journals/optical-engineering/volume-40/issue-05/0000/Investigation-of-microcracks-in-wood-with-laser-speckle-intensity/10.1117/1.1358297.full)
- Autokorrelation von Speckle als „einfache, billige“ qualitative Oberflächenbeschreibung, auch zur Artunterscheidung. Speckle plus Thermografie für Quellen und Schwinden (Sensors 2020). [belegt, Suchauszug] — [PMC6983030](https://pmc.ncbi.nlm.nih.gov/articles/PMC6983030); [Repositorio U. Chile](https://repositorioslatinoamericanos.uchile.cl/handle/2250/4441860)

### Inferences
- [Bewertung] Polarisation: Ein drehender Polfilter (Servo, Stillstand, 3 bis 4 Winkel) vor dem Camera Module 3 ist der billige Weg (<30 EUR). Er ergibt Grad und Winkel der linearen Polarisation, um Glanz von Anstrich und Harz zu trennen. Für den Faserwinkel ist der Tracheidenlaser direkter belegt. Eine IMX264MZR-Kamera würde ich nur leihen (Hersteller-Demo), nicht kaufen.
- [Bewertung] Streifenprojektion braucht einen Beamer je Seite oder eine lange Folge mehrerer Muster im Stillstand. Gegenüber Laserlinie (Profil) und Streiflicht (Risse) bringt sie für 1,0 bis 3,6 m lange Balken wenig Zusatzwert. Höchstens für eine Tiefenkarte von Rissen und Löchern an ausgewählten Stellen.
- [Bewertung] Event-Kameras lohnen bei schnellen Vorgängen. Beim Durchschub von Hand (5 bis 20 cm/s) leistet ein Global-Shutter-Modul für 65 USD dasselbe. Event-Kameras sehen nur Änderungen, also Kanten in Bewegungsrichtung, und liefern kein Farbbild für das Labeln. Nicht empfehlenswert.
- [Bewertung] Speckle braucht kohärentes Licht, Ruhe und Vergleichsbilder (Laborverfahren). Ein billiger Nebenkanal ist der Speckle-Kontrast im vorhandenen Laserbild als Rauheitsmaß. Fäuleerkennung damit ist Spekulation.

### Gaps
- Keine Studie zu Polarisationsbildern für Anstrich oder Verwitterung an Altholz.
- Keine Preise für Prophesee EVK4/EVK5 und Lucid in Dezember 2026.
- Keine Belege für Speckle oder Biospeckle zur Fäuleerkennung an Holz.
