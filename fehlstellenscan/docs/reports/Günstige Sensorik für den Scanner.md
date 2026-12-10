# Günstige Sensorik für den Scanner

Stand 04.12.2026. Grundlage: sechs Recherchenotizen in `docs/research_notes/Günstige Sensorik für den Scanner/`, das Exposé FP 1/FP 2 vom 03.12.2026 und die Besprechung von Jan, Henri und Felix am 03.12.2026. Nicht wiederholt wird, was schon steht in `docs/reports/Scanaufbau mit vier Kameras.md` (Kameras, Licht, Laser, Messrad), `docs/reports/Maschinelle Sortierung von Altholz.md` (Eigenfrequenz, E-Modul, Normlage) und `docs/konstruktion/README.md` (Bauform C: 20° gekippt, Gleitleisten).

Kennzeichnung: **[belegt]** mit Quelle, **[Rechnung]**, **[Schätzung]** ohne Quelle, **[Bewertung]** Urteil. „Suchauszug“ heißt: Volltext nicht gelesen. Steht [belegt] ohne Link, ist die Quelle in den Notizen verlinkt (gekürzt für die Lesbarkeit). Preise sind Momentaufnahmen vom Dezember 2026, nicht im Warenkorb geprüft, viele nur geschätzt.

## Kurzfassung

Frage: Welche billigen Teile werden mit Eigenbau und Software zu Sensoren, die sonst viel kosten, damit der Scanner je Balken möglichst viele Signale liefert?

- **Ausbaustufe 2 kann mehr, ohne Neukauf.** Nehmen die Kameras beim Schieben reine Laserbilder auf, entsteht alle 2 bis 3 mm ein Querschnitt statt alle 190 mm. Daraus folgen Kubatur, Baumkante und Krümmung. Die überlappenden Fotos dienen als zweiter, schlupffreier Weggeber. Für die Verdrehung braucht es eine Marke oder einen Lagesensor an der Stirn.
- **E1, zuerst, geschätzt 400 bis 700 EUR:** Metallsuche mit Pulsinduktions-Spulen (verdeckte Nägel, Schrauben), ein Wiegeplatz neben der Bahn (Masse, Schwerpunkt, mit Volumen die Rohdichte), Klopfton (dynamischer E-Modul), Feuchte-Handgerät, Kraftmessung am Schiebegriff. Rohdichte und E-Modul sind die Größen, nach denen die Industrie maschinell sortiert.
- **E2, Versuche zu je 30 bis 300 EUR:** Tracheiden-Laser (Faserwinkel, Äste), Wärmebild mit Halogenstrahler (oberflächennahe Risse), UV-Licht, Spektralsensor, drehender Polfilter, kapazitive Feuchte.
- **E3, Projekte zum Knacken:** Hyperspektral-Zeile im Messradtakt, Mikrowellen-Durchstrahlung. Extern per Leihe oder Referenzmessung: NIR über 1100 nm, XRF, Röntgen.
- **Nicht verfolgen:** eigenes Röntgen, LIBS, Geruchssensoren, Event- und Polarisationskameras, Ultraschall durch den ganzen Querschnitt, Impedanztomografie.

Die Grenze setzen kaum die Chips. Sie setzen Mechanik und Holz: Schlupf am Rad, Reibung am gekippten Anschlag, Metall in der Station, Patina vor dem Laserpunkt. Keiner der Sensoren ist an Altholz in einem Durchschub-Aufbau erprobt.

## Einordnung: Exposé und Besprechung

- **Zwei Ausbaustufen im Exposé.** Stufe 1: vier günstige Kameras, Textur aller Seiten. Stufe 2: Linienlaser und Messrad, Kontur und Kubatur. FP 1 fragt nach einer Kubatur „mit quantifizierbarer Messgenauigkeit“. Alles weitere hier ist Erweiterung über Stufe 2 hinaus und heißt deshalb E1 bis E3. Laut Jan mag Prof. Böhme eine ausbaubare Plattform **[belegt, Transkript]**.
- **Kubatur mit Krümmung** ist Henris Hauptwunsch: gefedertes Wegrad plus Profillinienlaser, ohne Förderband **[belegt, Transkript]**. Das Exposé nennt Krümmung und Verdrehung aus den Laserdaten ausdrücklich als ungeprüft.
- **Metall zählt mehr als bei Neuholz.** FP 2 hat Metallreste als Klasse, Entnageln ist eine Anwendung. Henris Faustregel: Nagellöcher bis etwa 5 mm sind egal, eine dicke Schraube oder ein Bolzen sortiert aus **[belegt, Transkript]**. Verdeckt sieht das keine Kamera.
- **Querschnitt bis 260 x 180 mm** (Exposé). Bildfelder und Laserfächer müssen 20 mm mehr Breite abdecken als bisher gerechnet.
- **Tiefenkamera und iPhone-Scan** (Henris Tests): gute Textur, aber verrundete Kanten, keine scharfe Ecke **[belegt, Transkript]**. Das spricht für den Linienlaser bei Kanten.
- **Zwei Abnehmer.** Der Altholzhändler will Balken auf seiner Website zeigen, etwa ±5 mm genau, Budget nach Henris Vermutung um 10.000 EUR **[belegt, Transkript]**; dafür reichen Stufe 1 und 2. Die Erweiterungen zielen auf einen Scanner für Forschungsprojekte, nach Henri für 20.000 bis 50.000 EUR denkbar.
- **Balken oder Sensor bewegt sich.** Für Spulen, Tracheiden-Laser, Wärmebild und Hyperspektral-Zeile ist das egal: Sie brauchen nur eine Relativbewegung mit Weggeber **[Bewertung]**.
- **Nicht besprochen** wurden Gewicht, Dichte, Tracheiden, Feuchte und die übrigen Sensoren. Sie stammen aus Jans Auftrag vom 04.12. Ob sie ins Exposé gehören, ist offen.

## Woran sich jeder Sensor messen lassen muss

**Normgrenzen.** Laut einem Lehrbuchauszug zur DIN 4074-1 (nicht der Normtext) gelten für Kantholz **[belegt]** ([HPT Fachkunde Zimmerei](https://www.hpt.at/sites/default/files/fileadmin/documents/SchulbuchPlus/165815_SBP_Fachkunde_fuer_Zimmerei_1/S._22_Sortiermerkmale_Nadelholz.pdf)):

| Merkmal | S7 | S10 | S13 |
|---|---|---|---|
| Baumkante | bis 1/3 | bis 1/3 | bis 1/4 |
| Krümmung, Verdrehung (Pfeil auf 2 m) | 12 mm | 8 mm | 8 mm |
| Faserneigung | 16 % = 9,1° | 12 % = 6,8° | 7 % = 4,0° |

Die Gradzahlen sind umgerechnet **[Rechnung]**. Ein Faserwinkel auf ±4° trennt S13 nicht sicher von S10. Eine Krümmung auf ±1 mm trennt alle Klassen.

**Industrie.** Maschinelle Sortierung nach EN 14081 nutzt Dichte und dynamischen E-Modul, nicht das Bild. Weinig EScan misst den E-Modul per Laserinterferometer und die Dichte per Waage und Maßen oder Röntgen **[belegt]** ([Weinig](https://www.weinig.com/en/solid-wood/scanner-systems/solid-scan-e-mod.html)); Brookhuis MTG 960 und Fakopp PLG haben eine Waage eingebaut **[belegt]** ([Napier CWST](https://blogs.napier.ac.uk/cwst/grading-machines-speeds/), [alatuji](https://alatuji.co.id/?p=4941)).

**Kombinieren lohnt.** Röntgen und Sortiermaschine erklärten an 131 Fichtenstämmen je r² 0,44 und 0,43, zusammen 0,56 **[belegt]** ([core.ac.uk](https://core.ac.uk/works/17742975)). Faserwinkel plus E-Modul erklärten die Biegefestigkeit von Fichte mit R² 0,64 bis 0,69 **[belegt]** ([Olsson et al. 2013](https://link.springer.com/doi/10.1007/s00107-013-0684-5)). Eine Fusionsstudie an Altholz gibt es nicht.

**Bei Altholz** verschiebt sich das Gewicht **[Bewertung]**: Metall wird Vorbedingung jeder Bearbeitung, Fäule häufiger, Farbe durch Patina und Anstrich unzuverlässiger. Signale unter der Oberfläche gewinnen.

## Ausbaustufe 2: Weg, Kontur, Kubatur

### Messrad und Bildabgleich

Ein Drehgeber mit 600 Impulsen kostet 17,59 EUR (eBay), ein Industriegeber Nidec 87,65 EUR netto **[belegt]** ([eBay](https://www.ebay.de/itm/203066360146), [RS](https://de.rs-online.com/web/p/optische-drehgeber/2444107)). Der teure Geber bringt nur bessere Lager gegen Staub. Die Genauigkeit begrenzt der Schlupf. In Bauform C sitzt das Rad unten zwischen den Leisten, wo Sand liegt, und braucht eine eigene Feder **[Bewertung]**.

Der zweite Weggeber kostet nichts. Oben und unten überlappen die Fotos je Halt um etwa 60 %. Ein Abgleich per Phasenkorrelation (OpenCV) liefert den Versatz geschätzt auf 0,01 bis 0,05 mm je Halt **[Schätzung]**. Systematisch zählt der Maßstab: 0,3 % Fehler sind 11 mm auf 3,6 m **[Rechnung]**. Das Rad bleibt, weil es auslöst. Weichen Rad und Bild um mehr als 1 % ab, gibt es eine Meldung **[Bewertung]**.

Maussensoren passen nicht. Der PMW3360 braucht 2 bis 3 mm Abstand zur Fläche **[belegt]** ([Datenblatt](https://wmsc.lcsc.com/wmsc/upload/file/pdf/v2/lcsc/2404021016_PixArt-PMW3360DM-T2QU_C20612443.pdf)), sägeraues Altholz schwankt mehr. Der PAA5100JE arbeitet auf 15 bis 35 mm **[belegt]** ([Pimoroni](https://shop.pimoroni.com/en-us/products/paa5100je-optical-tracking-spi-breakout)), ein Forenbericht nennt aber rund 10 % Fehler **[belegt, anekdotisch]** ([Forum](https://forums.pimoroni.com/t/pmw3901-optical-flow-for-ground-based-robot/13600/4)). Der Bildabgleich leistet mehr.

### Laserbilder beim Schieben

Bisher ist je Halt ein Laserbild geplant, also ein Querschnitt alle 190 mm. Für Volumen, Zapfenlöcher und Krümmung ist das zu grob. Ein Laserbild braucht keinen Stillstand: kurze Belichtung, LEDs aus. Bei 10 cm/s und 30 bis 50 Bildern je Sekunde entsteht alle 2 bis 3 mm ein Querschnitt **[Rechnung, Bildrate angenommen]**. Welche Bildrate das IMX708 mit verkleinertem Bildausschnitt schafft, ist **nicht geprüft**; daran hängt dieser Abschnitt. Die Auswertung ist Standard: Linienschwerpunkt je Bildspalte, über die kalibrierte Laserebene in Stationskoordinaten. FabScanPi zeigt die Kalibrierung offen **[belegt]** ([FabScanPi](https://github.com/zogtrog/FabScanPi-Server)). Gemessene Genauigkeiten solcher Pi-Bauten an Holz gibt es nicht.

Aus den Querschnitten folgen:

- **Baumkante** je Schnitt aus Soll-Rechteck minus Ist-Kontur. Bei 1 mm Profilfehler auf 160 mm ist sie auf ±0,006 genau, weit unter den Grenzen 1/4 und 1/3 **[Rechnung]**. Risiko: Abschattung an runden Ecken; dagegen hilft, dass sich beide Laser an jeder Ecke überlappen.
- **Längskrümmung** als Pfeil gegenüber der Sehne. Weil die Auflagepunkte beim Schieben wechseln, braucht die Rückrechnung ein Modell; Henris Idee ist plausibel, aber nicht gerechnet **[Bewertung]**. Robuster: der seitliche Versatz der Querschnittsmitte je Schnitt, gestützt durch den Bildabgleich.
- **Verdrehung** ist schwerer. 8 mm über 180 mm Breite sind 2,5° **[Rechnung]**. Ein verdrehter Balken kippelt auf ebenen Leisten, der Winkel zur Leiste ist also nicht die Verdrehung. Lösbar nur mit einer Referenz, die mitfährt: ArUco-Marke an der Stirn, von einer festen Kamera gesehen, oder ein Lagesensor (z. B. BNO085, Preis nicht geprüft). Erwartet ±0,3 bis 1,5 mm über 180 mm **[Schätzung]**.

### Referenz für die Validierung

Das Exposé validiert gegen Prüfkörper und Handmaße. Eine unabhängige Profilreferenz wäre ein gebrauchter LMI Gocator: 2420A ab 759 USD mit Kabel, 2320C für 1.999,90 USD, neu kostet ein 2350 laut Liste 9.870 EUR **[belegt]** ([eBay 2420A](https://www.ebay.com/itm/395171984697), [eBay 2320C](https://ebay.com/itm/155400567461), [Stemmer](https://www.stemmer-imaging.com/en/lmi-gocator-23502revd)). Für die Kalibrierung reicht ein Stück **[Bewertung]**.

## E1: Metall, Masse, Klopfton, Feuchte

### Metallsuche mit Spulen an jeder Seite

Der Scanaufbau-Bericht verwarf einen Metalldetektor, weil Arduino-Detektoren Münzen nur auf 7 bis 15 cm finden. Für einen großen Rahmen um den Balken stimmt das. Für Spulen direkt an den Flächen nicht **[Bewertung]**. Der Protovale „Imp“, ein Pulsinduktions-Gerät für Altholz, findet laut Hersteller einen 25-mm-Nagel in 90 mm Tiefe (4-Zoll-Spule) bzw. 140 mm (8-Zoll-Spule), einen 5-Zoll-Nagel in 130 bzw. 200 mm **[belegt, Herstellerangabe]** ([Protovale](https://orpheusweb.co.uk/protovale/brochures/impmp.html)). Bei 260 x 180 mm liegt kein Punkt weiter als 90 mm von der nächsten Fläche **[Rechnung]**. Spulen mit 100 bis 150 mm Durchmesser an allen vier Seiten erreichen also die Mitte **[Bewertung]**. Handgeräte wie der Lumber Wizard reichen dafür nicht: Ein Test fand Metall erst ab etwa 38-mm-Nägeln zuverlässig **[belegt]** ([Fine Woodworking](https://www.finewoodworking.com/2001/12/01/wood-scan-wizard-metal-detector-review)).

**Eigenbau:** Ein Pico erzeugt die Pulse und misst das Abklingen. Offene Vorlagen gibt es für RP2040 (nur über eine Spiegelseite gefunden), ATtiny13 und Arduino Nano **[belegt]** ([RP2040](https://al1r3n.pages.dev/projects/metal-detector-based-on-rp2040/), [ATtiny13](https://www.hackster.io/lpodkalicki/attiny13-pi-metal-detector-621852), [FoxyPI](https://www.hackster.io/FoxyLab/foxypi-arduino-nano-based-pulse-metal-detector-faa2d6)). Die Spulen werden nacheinander gepulst, damit sie sich nicht stören. Das Messrad gibt die Lage längs, quer nur die Seite, die Tiefe grob aus gegenüberliegenden Spulen. Größe und Tiefe sind gekoppelt: großer Nagel tief sieht aus wie kleiner flach **[Bewertung]**. Teile 50 bis 150 EUR **[Schätzung]**. Für Nagelköpfe und Klammern nahe der Oberfläche kommt ein LDC1614 (TI) dazu; Reichweite etwa halber Spulendurchmesser, Holz ist für ihn unsichtbar **[belegt]** ([TI](https://www.ti.com/document-viewer/lit/html/SLYA048B/GUID-243374F3-0A0B-4E9B-BD58-6B1A4E95C65D)).

**Einbau:** Die Alu-Station stört. Mesutronic baut Holzdetektoren eigens „mit metallfreier Zone“ **[belegt]** ([Mesutronic](https://www.mesutronic.de/en/products/wood)). Die Spulen gehören in die Bahn vor die Station, auf Kantholz und PE-UHMW, mit Kunststoff- oder Messingschrauben, genullt bei leerer Bahn. Als Referenz: gebrauchte Industriedetektoren (6.000 bis 36.000 USD **[belegt]**, [Lumbermen's Online](https://www.lumbermenonline.com/find-for-sale/Conveyors-Decks-?page=259)) oder eine Vergleichsmessung bei Mesutronic.

### Wiegen, aber nicht am gekippten Anschlag

Die Elektronik ist billig und genau genug. HX711 und ADS1232 liefern etwa 16 bis 17 rauschfreie Bit; die Genauigkeit begrenzt die Wägezelle **[belegt]** ([TI](https://www.ti.com/document-viewer/lit/html/SBAS350G/GUID-365E43F1-752C-446C-8F9F-37725BD8DF15), [TI E2E](https://e2e.ti.com/support/data-converters-group/data-converters/f/data-converters-forum/1514864/ads1231-hx711-replacement)). Plattform-Wägezellen wie Bosche H30A gibt es bis 300 kg in Klasse C3 **[belegt]** ([Datenblatt](https://www.mikrocontroller.net/attachment/361296/H30A.pdf)), 200 kg nach einer schwachen Quelle für 55 EUR **[belegt, schwach]**. Zwei Zellen schaffen im Stillstand geschätzt 0,1 bis 0,5 % **[Schätzung]**.

**Die Falle ist die Neigung.** Bei 20° drückt der Balken mit 34 % seines Gewichts gegen den Anschlag. Bei μ = 0,2 kann die Reibung dort bis 6,8 % der Last aufnehmen, die an Zellen unter den Bodenleisten vorbeigeht **[Rechnung]**. Beim Schieben kommt die Schubkraft dazu (31 bis 264 N laut README). Zellen in der Station messen deshalb falsch.

**Lösung: ein Wiegeplatz neben der Bahn** **[Bewertung]**. Zwei Böcke mit je einer 200-kg-Zelle und einem Rundstab, Abstand verstellbar. Die Summe ist die Masse, das Verhältnis gibt den Schwerpunkt auf etwa ±4 mm **[Rechnung]**. Ein Schwerpunkt weit neben der Mitte weist auf Fäule, Metall oder Ausnehmungen hin. Kostet einen Handgriff, außer die Böcke sind ohnehin die Ablage. Überlastanschlag und Tara vor jedem Balken nicht vergessen.

**Rohdichte.** Für 200 x 160 x 3000 mm und 45 kg ist die Rohdichte bei ±1 mm Profilfehler auf etwa ±0,9 % genau, bei ±2 mm auf ±1,7 % **[Rechnung]**. Größer sind zwei andere Fehler:

- **Löcher:** Ein Zapfenloch 60 x 120 x 100 mm sind 0,75 % Volumen **[Rechnung]**. Sie müssen aus den Bildern erkannt und abgezogen werden.
- **Feuchte:** Zwischen 12 und 18 % Holzfeuchte steigt die Masse um 5,4 % **[Rechnung]**, die Rohdichte nach Quellung geschätzt um 0,4 bis 0,6 % je Prozentpunkt **[Schätzung]**. EN 384 rechnet auf 12 % um **[belegt]** ([EN 384](https://cdn.standards.iteh.ai/samples/38070/98536ce4a53b452ebf187910834911ea/SIST-EN-384-2016.pdf)); den Faktor konnten wir nicht abrufen.

Mit Feuchtewert und Lochabzug sind ±2 bis 3 % realistisch **[Schätzung]**.

### Klopfton: dynamischer E-Modul

Prinzip und Kalibrierung stehen im Bericht „Maschinelle Sortierung von Altholz“. Hier nur Bauteile und Einbau. E_dyn = ρ·(2·L·f₁)². Bei 3 m Länge liegt f₁ bei etwa 820 Hz, bei 1 m bei etwa 2.470 Hz **[Rechnung]**. Handymikrofone versagen über 2.000 Hz (App SMART THUMPER gegen BING) **[belegt]** ([Kumar et al. 2021](https://bioresources.cnr.ncsu.edu/?p=36116)). Nötig sind 10 bis 20 kHz Abtastung: USB-Audiointerface, I²S-Mikrofon oder Piezo am Pico **[Bewertung]**. Eine Sekunde Aufnahme ergibt E auf etwa 0,3 % **[Rechnung]**; der Engpass sind Dichte und Länge, nicht die Frequenz.

Vorlagen: IETeasy (Pi 4, offen) und TimbR der Napier University **[belegt]** ([IETeasy](https://research.uniupo.it/en/publications/ieteasy-an-open-source-and-low-cost-instrument-for-impulse-excita/), [Napier](https://blogs.napier.ac.uk/cwst/iet/)). Ein mechanischer Hammer senkte in einem Hackaday-Projekt die Streuung von über 200 µs auf 10 bis 20 µs **[belegt]** ([Hackaday](https://hackaday.io/project/193030-exploring-the-internals-of-trees-with-sound)); daher ein Hubmagnet statt der Hand. Teile 60 bis 200 EUR **[Schätzung]**.

**Einbau am Wiegeplatz:** Dort liegt der Balken frei, ohne Neigung, ohne Handkontakt. Masse, Schwerpunkt und Klopfton entstehen in einem Schritt. Am gekippten Bahnende ginge f₁ noch, die Dämpfung nicht **[Bewertung]**. Die Dämpfung ist interessant: Pilzbefall erhöhte sie an 55 Weißtannen **[belegt]** ([Barré et al. 2018](https://hal.archives-ouvertes.fr/hal-01824007)), Temperatur und Feuchte beeinflussen sie aber stark **[belegt]** ([Csoka 2003](https://agris.fao.org/search/en/records/647242432c1d629bc9790cd9)). Volles Spektrum mit Dämpfung an Altholzbalken gibt es nur im Labor; hier liegt der größte Neuigkeitswert **[Bewertung]**.

### Feuchte und Schiebekraft

**Feuchte:** Für die Dichtekorrektur reicht eine Stichprobe je Balken mit einem Handgerät, etwa Gann Hydromette Compact für 157 EUR, Messtiefe 20 bis 25 mm **[belegt]** ([Galaxus](https://www.galaxus.de/en/s4/product/gann-woodplaster-moisture-meter-hydromette-compact-hygrometers-21809197), [Dictum](https://www.dictum.com/en/gann-electrode-moisture-meter-measuring-range-5-20/707314)). Ein eigener Widerstandsmesser lohnt nicht: sehr hohe Widerstände, Kennlinien je Holzart **[Bewertung]**.

**Schiebekraft:** Eine S-Kraftzelle zwischen Griff und Schiebeplatte, über HX711 am Pico, kostet geschätzt 15 bis 30 EUR **[Schätzung]**. Als Formmaß ist sie unbelegt. Sie misst aber den Reibwert jedes Balkens auf den Leisten, μ = F / (G·(cos 20° + sin 20°)) **[Rechnung]**. Das ist die erste offene Frage der Konstruktions-README. Nebenbei zeigt sie Klemmen und Nagelköpfe unten als Kraftspitzen **[Bewertung]**.

## E2: Versuche an der Oberfläche

### Tracheiden-Laser: Faserwinkel und Äste

Ein runder Laserpunkt wird auf Nadelholz zur Ellipse, deren lange Achse in Faserrichtung liegt **[belegt]** ([Besseau et al. 2019](https://open.lnu.se/index.php/compwood/article/download/1794/1788/4681)). Um Äste kippen die Ellipsen, daraus entsteht ein Astsignal. Gemessen wird nur der Winkel in der Fläche, nicht der Tauchwinkel.

**Belege.** Ein Sägewerksscanner aus 660-nm-Diode mit 5 mW und Graustufenkamera erreichte allein aus Tracheidendaten R² 0,34 bis 0,40 für die Biegefestigkeit, laut Autoren „grob“ **[belegt]** ([Brännström et al. 2008](https://bioresources.cnr.ncsu.edu/BioRes_03/BioRes_03_2_0437_Brannstrom_MO_Sawn_Wood_Strength_Predict.pdf)). Mit dichter Faserwinkelkarte erreichten Olsson et al. 0,68 bis 0,71 **[belegt, Suchauszug]**. Genauigkeit des Winkels:

| Holz, Oberfläche | Fehler | Quelle |
|---|---|---|
| Labor, 1064 nm, NIR-Kamera | unter 1° | [Besseau 2019](https://open.lnu.se/index.php/compwood/article/download/1794/1788/4681) **[belegt]** |
| Kiefer, roter Laser | 1,16° | [Tan et al. 2023](https://springerlink.bibliotecabuap.elogim.com/10.1007/s00107-023-01980-1) **[belegt, Suchauszug]** |
| Sugi, sägerau | bis 4,6° | Hu et al. 2004 **[belegt, Zuordnung unsicher]** |
| Meranti gefräst, roter Laser | 7,89°, rau unbrauchbar | Tan et al. 2023 **[belegt, Suchauszug]** |
| Eiche, roter Laser | ungeeignet | Besseau 2019 **[belegt]** |

Erwartung mit Pi-Kamera: 1 bis 3° auf hellem, gehobeltem Nadelholz, 3 bis 5° sägerau **[Bewertung]**. Das reicht für S7 und S10, für S13 sägerau knapp nicht. **An Altholz gibt es keine Studie**, auch keinen veröffentlichten Pi-Nachbau. Die Auswertung (Schwellwert, Momente, Ellipse) ist mit OpenCV schnell gebaut. Nebennutzen: Wo keine Ellipse entsteht, liegt Ast, Fäule, Anstrich oder Schmutz **[Bewertung]**.

**Teile:** Punktlaser 650 nm, 0,4 mW, Klasse 1 für 37 bis 43 EUR **[belegt, Suchauszug]** ([Picotronic](https://picotronic.de/picopage/de/product/detail/id/357371)). Punktgitter (DOE) in Klasse 1 nur mit 635 nm und 1 mW; ab Klasse 3R ist ein Laserschutzbeauftragter Pflicht **[belegt]** ([LUBW](https://www.lubw.baden-wuerttemberg.de/documents/10184/731821/6_Anwendung+der+OStrV+-+techn.+Regeln+zur+Laserstrahlung.pdf/b5503c4a-cbd8-4feb-9efb-e591cfade7c0)). Prüfaufbau 100 bis 200 EUR **[Schätzung]**.

**Einbau:** Ein Punkt alle 190 mm ergibt keine Karte. Nötig sind Punktreihen quer und Messungen alle 1 bis 5 mm längs, also in Bewegung **[Bewertung]**. Der Rolling Shutter schert dann die Ellipse um bis zu 3° **[Rechnung]**. Abhilfe: Bewegung parallel zu den Sensorzeilen oder Global-Shutter-Modul (Arducam IMX296, 64,99 USD **[belegt, Suchauszug]**). Am saubersten ist ein eigenes kleines Modul je Seite.

### Wärmebild mit Halogenstrahler

Die Topdon TC001 (256 x 192 Pixel, 199 USD) ist baugleich mit der InfiRay P2 Pro. Ihr Protokoll ist offengelegt: unter Linux ein UVC-Gerät mit 16-bit-Rohwerten **[belegt]** ([Global Test Supply](https://www.globaltestsupply.com/product/topdon-tc001-thermal-imager-camera), [P2Pro-Viewer](https://github.com/LeoDJ/P2Pro-Viewer)). Das ergibt quer etwa 1 mm je Pixel **[Rechnung]**. Der MLX90640 (32 x 24) ist zu grob, ein FLIR Lepton 3.5 auf PureThermal kostet 249,99 USD **[belegt]**.

Passiv zeigt ein Balken kaum mehr als Feuchteunterschiede **[Bewertung]**. Mit Erwärmung (Step-Heating) sind Äste, Risse und Hohlräume im Labor belegt **[belegt]** ([Kucharska 2021](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC7957529/), [PMC6983030](https://pmc.ncbi.nlm.nih.gov/articles/PMC6983030)). Im Durchschub: Halogenstrahler quer über dem Balken, Kamera dahinter, das Messrad gibt die Zeit seit der Erwärmung. Die Wärme dringt nach 2 s etwa 0,5 mm ein, nach 60 s etwa 3 mm **[Rechnung, Stoffwert angenommen]**. Zu erwarten sind also oberflächennahe Risse und Klebfugen, keine innere Fäule. Der Wert: Risse bestätigen, die im Farbbild schwach sind, die schwächste Klasse im Training **[Bewertung]**. Teile 230 bis 280 EUR.

### Licht und Spektrum

- **UV 365 nm:** LED-Zeile plus Langpassfilter vor einer vorhandenen Kamera, unter 60 EUR. Robinie fluoresziert hellgelb **[belegt]** ([InsideWood](https://www.delta-intkey.com/wood/en/www/papropse.htm)), Sonnenlicht verändert die Fluoreszenz aber **[belegt]** ([Holzforschung 2021](https://doi.org/10.1515/hf-2021-0102)). Plausibel für Robinie, Anstrich und Klebstoffe **[Bewertung]**, für Holzschutzmittel nicht belegt. UV-A abschirmen.
- **Spektralsensor AS7265x:** 18 Kanäle, 71,90 EUR **[belegt]** ([BerryBase](https://www.berrybase.de/en/sparkfun-qwiic-triad-spectroscopy-sensor-as7265x)). Keine Holzstudie; nützlich als Farbreferenz gegen Drift.
- **Drehender Polfilter:** Servo plus Filter vor einer Kamera, unter 30 EUR **[Schätzung]**. Trennt Glanz, Anstrich und Harz vom matten Holz **[Bewertung]**; belegt nur in Patenten **[belegt]** ([US 8780360](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/8780360)). Polarisationskameras kosten rund 2.530 USD **[belegt]** und lohnen nicht.
- **Speckle:** Der Speckle-Kontrast im ohnehin aufgenommenen Laserbild ist ein kostenloser Rauheitskanal **[Bewertung]**; Rauheit an Holz ist belegt **[belegt, Suchauszug]**, Fäule nicht.
- **Kapazitive Feuchte FDC2214:** 4 Kanäle, 0,3 fF Rauschen, Evaluationsboard mit eigenen Elektroden **[belegt]** ([TI](https://www.ti.com/tool/FDC2214EVM)). Kupferelektroden in Leistenhöhe ergäben ein Feuchteprofil längs. Feuchte und Dichte sind im Signal gekoppelt, kalibriert werden muss gegen Darrproben. Kein fertiges Holzdesign gefunden. Vorbilder: Brookhuis FMI-5, Lignomat Inline **[belegt]**.

## E3 und extern: knacken oder leihen

**Hyperspektral-Zeile 400 bis 1000 nm.** Der Durchschub passt genau zu einer Push-Broom-Kamera: Das Messrad löst Zeile für Zeile aus. Ein DIY-System mit Pi und Gitter kostete 194,56 EUR **[belegt]** ([Pechlivani 2023](https://mdpi.com/2410-390X/7/4/32)), OpenHSI liefert die Software für kalibrierte Reflektanz (Apache 2.0) **[belegt]** ([OpenHSI](https://github.com/openhsi/openhsi/blob/master/README.md)). Bei 1 Zeile je mm und 10 cm/s sind es 100 Zeilen je Sekunde, für den Pi 5 machbar **[Rechnung]**. Nötig: Mono-Global-Shutter-Kamera ohne IR-Filter, Spalt, Gitter, Halogenlicht, Weißreferenz im Bild. Was Silizium an Altholz sieht, ist offen; plausibel Anstrich, grobe Holzart, Bläue, nasse Stellen **[Bewertung]**. Eher eine Abschlussarbeit als Projektpflicht.

**Mikrowelle.** Durchstrahlung mit Polarisation misst Faserwinkel, Feuchte und Dichte zugleich. Ein Prototyp der UBC erreichte beim Faserwinkel 0,9 bis 2,5°, bei der Feuchte 1,2 bis 1,9 % **[belegt]** ([UBC](https://rrl.mech.ubc.ca/?p=344)). Industriell hat sie sich nicht durchgesetzt **[belegt, Suchauszug]**. Die Belege nutzen wenige GHz; für billige 60-GHz-Radarchips (Acconeer XE121 132 EUR, TI IWR6843ISK 181 EUR **[belegt]**) gibt es an Bauholz kein Paper, und 180 mm Holz dämpfen bei 60 GHz stark **[Schätzung]**. Weg: Laboraufbau aus zwei Hornantennen und einem NanoVNA, validiert gegen den Tracheiden-Laser.

**Holzschutzmittel und Altholzkategorie.** Belegt nur mit NIR über 1000 nm: Fraunhofer WKI sortierte behandelte Hackschnitzel in Echtzeit aus **[belegt, Zusammenfassung]** ([Mauruschat 2016](https://link.springer.com/10.1007/s00226-015-0785-x)). Die starken Banden liegen bei 1430 bis 2350 nm **[belegt, Sekundärzitat]**. Silizium-Sensoren bis 1000 nm erkennen Schutzmittel nach keiner Quelle. Wege: Leihe über das WIn-Altholz-Umfeld oder Fraunhofer WKI, gebrauchte InGaAs-Zeilen, Fotodioden mit Bandpassfiltern als Punktmessung **[Bewertung]**. Für chromhaltige Mittel: Handheld-XRF gebraucht ab 10.500 USD oder gemietet **[belegt]**; LIBS sortierte CCA-Holz zu 92 bis 100 % richtig **[belegt]**, arbeitet aber mit Laser Klasse 4. Erst fragen, ob die HNEE schon ein XRF hat (nicht geprüft).

**Röntgen.** Industriell das Leitsignal für Dichte und Äste. Selbst bauen geht nicht: Röntgenbetrieb ist genehmigungspflichtig, eine Anzeige reicht nur für bauartzugelassene Vollschutzgeräte, eine offene Durchschub-Station ist das Gegenteil **[belegt]** ([§ 12](https://www.gesetze-im-internet.de/strlschg/__12.html), [§ 19](https://www.gesetze-im-internet.de/strlschg/__19.html), [§ 45 StrlSchG](https://www.gesetze-im-internet.de/strlschg/__45.html)). Sinnvoll: eine Stichprobe extern messen lassen (Thünen, WKI, Herstellerzentrum) als Referenz für die billigen Kanäle **[Bewertung]**.

**Gebrauchtmarkt.** Lohnt für einzelne Sensoren, nicht für ganze Scanner. WoodEye-Anlagen tauchen nur als Teil ganzer Linien auf **[belegt]** und laufen ohne Support kaum. Gebrauchte Industriekameras lassen sich mit Aravis (LGPL) am Pi ansteuern **[belegt]** ([Aravis](https://github.com/AravisProject/aravis)). Das beste Muster bleibt Consumer-Technik mit offengelegtem Protokoll wie die TC001.

## Nicht verfolgen

| Verfahren | Grund |
|---|---|
| Eigenes Röntgen oder Gamma | genehmigungspflichtig, siehe oben |
| LIBS | Laser Klasse 4 |
| Luftgekoppelter Ultraschall | über etwa 40 mm Holz nicht einsetzbar **[belegt, Suchauszug]** |
| Ultraschall-Rollsonden | nur Patente, Kopplung auf rauem, genageltem Altholz riskant |
| Ultraschall-Laufzeit allgemein | an Altholz schlechter als Längsschwingung (R² 0,60–0,66 gegen 0,75–0,77) **[belegt]** ([Llana 2023](https://www.ndt.net/article/construction_and_building_materials/papers/1-s2.0-S0950061823021566-main.pdf)) |
| Schalltomografie, Bohrwiderstand, Pilodyn | nur als Stichprobe an verdächtigen Enden; Pilodyn erfasst nur 2–3 cm, Bohrnadel bricht an Nägeln |
| Maussensoren | Abstand zu klein, Bildabgleich besser |
| 60-GHz-Radarmodule | kein Holzbeleg, Durchdringung fraglich |
| Event- und Polarisationskameras | teuer, kein Nutzen gegenüber Global Shutter bzw. Polfilter |
| Impedanztomografie | braucht Elektroden rundum |
| Geruchssensoren (BME688) | an Holz nicht belegt, offene Station verdünnt |
| Schleifgeräusch als Signal | nirgends belegt |

## Rangliste

Gewichtet nach Forschungsfrage FP 1 (Kubatur mit Genauigkeit), Klassen in FP 2 (auch Metall), Bezug zu DIN 4074 und EN 14081, Beleglage, Preis und Einbau **[Bewertung]**. Rang 1 bis 4 gehören zur Ausbaustufe 2.

| Rang | Sensor | Liefert | Teile ca. EUR | Reifegrad |
|---|---|---|---:|---|
| 1 | Bildabgleich als zweiter Weggeber | Länge, Schlupf | 0 | Verfahren belegt, an Holz nicht gemessen |
| 2 | Laserbilder beim Schieben | Kubatur, Baumkante, Krümmung, Löcher | 0 | Bildrate prüfen |
| 3 | Gebrauchter Gocator | Referenz für die Kubatur | ab 700 | Industrie |
| 4 | ArUco-Marke oder IMU an der Stirn | Verdrehung | 10–30 | an Bauholz unbelegt |
| 5 | Pulsinduktions-Spulen je Seite | Nägel, Schrauben, Bolzen | 50–150 | Handgeräte belegt, Array nicht |
| 6 | Wiegeplatz, 2 Zellen + HX711 | Masse, Schwerpunkt, Rohdichte | 120–130 | Elektronik belegt |
| 7 | Klopfton, Hubmagnet + Mikrofon | E_dyn, Dämpfung | 60–200 | industrielles Prinzip, DIY-Vorbilder |
| 8 | Feuchte-Handgerät | Dichtekorrektur | 157 | Kaufgerät |
| 9 | Kraftzelle am Schiebegriff | Reibwert, Klemmen | 20–35 | als Formmaß unbelegt |
| 10 | Tracheiden-Punktlaser | Faserwinkel, Äste | 40–200 | Neuholz belegt, Altholz offen |
| 11 | Wärmebild TC001 + Halogen | oberflächennahe Risse | 230–280 | Labor belegt |
| 12 | UV 365 nm | Robinie, Anstrich, Klebstoff | 30–60 | Holzart belegt |
| 13 | AS7265x | Farbreferenz | 72 | kein Holzbeleg |
| 14 | Drehender Polfilter | Glanz, Anstrich, Harz | unter 30 | Patente |
| 15 | Kapazitiv FDC2214 | Feuchteprofil | 50–100 | kein Holzdesign |
| 16 | Hyperspektral-Zeile bis 1000 nm | Holzart, Bläue, Anstrich | 200–550 | DIY belegt, Holz nicht |
| 17 | Mikrowelle, Hörner + NanoVNA | Faserwinkel, Feuchte, Dichte | 150–400 | Labor gut belegt |
| 18 | Ultraschall, Bohrnadel, Pilodyn | Fäule lokal | 50–700 | nur Stichprobe |
| 19 | InGaAs-NIR, XRF | Altholzkategorie, Schutzmittel | Leihe | belegt, extern |
| 20 | Röntgen | Dichte, Äste, Nägel innen | extern | nur Referenzmessung |

## Plan

**Ausbaustufe 2 (Software, kaum Teile).** Laserbilder beim Schieben, Bildabgleich gegen das Messrad, Marke oder IMU für die Verdrehung. Validieren gegen Prüfkörper und Handmaße, optional gegen einen Gocator. Zuerst prüfen: Bildrate des IMX708 im Laser-Videomodus.

**E1 (geschätzt 400 bis 700 EUR).**
1. Metall: eine Spule an einer Fläche gegen eingeschlagene Nägel bekannter Größe und Tiefe. Ziel: 25-mm-Nagel in 90 mm Tiefe. Dann je Seite, in der Bahn vor der Station.
2. Wiegeplatz mit zwei Zellen, Klopfton am selben Platz, Feuchte-Stichprobe, Kraftzelle am Griff.
3. Ein Pico sammelt Messrad, HX711 und Hubmagnet und schickt Rohwerte an den Pi; gerechnet wird in getesteten Python-Funktionen.

Ergebnis je Balken: Länge, Volumen, Masse, Schwerpunkt, Feuchte, Rohdichte bei 12 %, E_dyn, Dämpfung, Reibwert, Metallfunde mit Position. Entscheidungsregeln **[Bewertung]**: Weichen Rad und Bild um mehr als 1 % ab, wird das Rad überarbeitet. Streut E_dyn bei fünf Wiederholungen am selben Balken um mehr als 1 %, wird die Lagerung geändert. Kalibrieren gegen ein geliehenes MTG.

**E2 (je Versuch 30 bis 300 EUR).** Jeder Versuch zuerst an 5 bis 10 Balken mit bekannter Wahrheit.
- Tracheiden: Punktlaser auf gehobelt, sägerau, vergraut, angestrichen, verschmutzt; Fichte, Kiefer, Eiche; Referenz Ritzprobe. Weiter nur, wenn sägeraues Nadel-Altholz unter 4° Fehler bleibt.
- Wärmebild an Balken mit bekannten, im Foto schwachen Rissen. Ziel: mehr Treffer bei der Klasse Riss.
- UV und Polfilter als zusätzliche Lichtzustände; AS7265x als Farbreferenz; FDC2214 an Proben mit Darrwert.

**E3.** Hyperspektral-Zeile als Abschlussarbeit, Mikrowelle im Labor, NIR und XRF über Leihe, Röntgen als externe Stichprobe. Dazu kostenlose Anfragen: Mesutronic (Vergleich Metall), MTG-Leihe, XRF und Strahlenschutz an der HNEE.

## Offene Punkte

- Viele Preise sind geschätzt: Wägezellen bei deutschen Händlern, Kraftzelle, IMU, DOE-Module, FDC2214EVM, NanoVNA.
- Die Bildrate des IMX708 im Laser-Videomodus ist nicht geprüft. Davon hängen dichte Querschnitte und eine Faserwinkelkarte ab.
- Kein Sensor ist an Altholz im Durchschub erprobt. Die Literatur stammt fast ganz von frischem Schnittholz.
- Jeder Sensor bringt Kabel an eine Anlage, an der geschoben und gestoßen wird, und Metall in die Nähe der Spulen.
- Ausbaustufe 2 hängt laut Exposé schon vom Budget ab. Jede Erweiterung braucht danach eine eigene Entscheidung. Offen ist, ob die Erweiterungen ins Exposé gehören oder Ausblick bleiben.

## Fazit

Die meisten zusätzlichen Signale kommen nicht aus neuen Chips, sondern aus zwei Entscheidungen. Erstens: Aufnahmen auch beim Schieben, mit ausgeschalteten LEDs. Dieselben Laser und Kameras liefern dann dichte Profile, später auch eine Faserwinkelkarte und eine Spektralzeile. Zweitens: ein ebener Messplatz neben der Bahn, an dem Masse, Schwerpunkt, Klopfton und Feuchte in einem Schritt entstehen. Damit stehen Rohdichte und E-Modul neben den Bildern, also die Größen der zugelassenen Maschinensortierung. Dazu kommt die Metallsuche, die bei Altholz Vorbedingung jeder Bearbeitung ist. Eine mögliche Forschungsfrage für die Erweiterungen: Wie viel der teuren Industriesensorik lässt sich bei Altholz durch kombinierte billige Kanäle ersetzen, mit Röntgen nur als externer Referenz? Dazu fand die Recherche keine Arbeit.
