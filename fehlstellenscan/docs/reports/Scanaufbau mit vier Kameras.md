# Anschlag und vier Pi-Kameras ersetzen das Wenden

Stand: 01.12.2026. Grundlage sind fünf Recherchenotizen vom 01.12.2026 (`docs/research_notes/Scanaufbau mit vier Kameras/`: Kameras und Rechner, Beleuchtung, Mechanik, Sensoren, vergleichbare Aufbauten), dazu als Projekthintergrund die internen Dokumente `docs/recherche-kamera-licht.md` (01.12.2026) und `docs/recherche-hardware-training.md` (20.11.2026) sowie die Projektdaten aus STATUS.md. Kennzeichnung wie in den internen Dokumenten: **[belegt]** mit Quelle, **[Rechnung]** aus belegten oder eigenen Zahlen gerechnet, **[Schätzung]** ohne Quelle, **[Bewertung]** Urteil. Preise sind Momentaufnahmen aus Shops und Suchtreffern, nicht im Warenkorb geprüft.

Für 700 EUR lässt sich ein Durchlaufscanner bauen, der alle vier Seiten eines Altholzbalkens in einem Durchgang fotografiert, ohne den Balken zu wenden. Er besteht aus vier Raspberry Pi Camera Module 3 an zwei Raspberry Pi 5, einem Aluprofil-Anschlag mit federnden Andruckrollen, einem Messrad, das die Aufnahmen auslöst, 16 schaltbaren LED-Leisten für Streiflicht und zwei Linienlasern, die Abstand und Querschnitt messen. Die Teile kosten nach dieser Rechnung **rund 621 EUR, die Reserve liegt bei rund 79 EUR (11 %)**. Knapp die Hälfte der Summe ist mit Shoppreisen belegt, der Rest ist geschätzt. Die größte Unsicherheit ist der Preis der Pi-Rechner, der wegen der DRAM-Krise seit Monaten steigt. Mehr Pixel bringt der Aufbau oben und unten nicht: Bei 35 cm Abstand liefert das Camera Module 3 etwa 10 px/mm, weniger als das iPhone mit 48 MP. Sein Wert liegt anderswo. Die Geometrie ist fest und bekannt, der Maßstab kommt aus einer Messung statt aus einem geschätzten Abstand. Streiflicht aus vier Richtungen zielt auf die schwächste Klasse, die Risse. Die Rohbilder ändern sich mit keinem Update, und niemand muss mehr 90 kg schwere Balken drehen. Weil bisher nur 22 Fotos bestätigt gelabelt sind, ist ein Kamerawechsel jetzt billig; später wird er teuer. Bevor der Rest gekauft wird, prüft eine Stufe 0 für rund 260 EUR Licht und Kamera gegen das iPhone an einem Balken mit feinen Rissen. Alle Teile dieser Stufe werden danach weiterverwendet.

## Kurzfassung

- **Kameras:** 4 × Camera Module 3 (Standard, 12 MP), je zwei an einem Raspberry Pi 5. Oben und unten 35 bis 39 cm Abstand (9 bis 10 px/mm), seitlich 20 bis 24 cm (15 bis 18 px/mm). Fokus je Kamera fest eingestellt, Rohbild als DNG.
- **Mechanik:** Der Balken liegt flach auf den Rollen. Ein 40x40-Aluprofil vor und hinter der Box dient als Anschlag, federnde Andruckrollen mit 608-Lagern drücken den Balken dagegen. Damit liegen Unterseite und Anschlagseite in festem, einmal kalibriertem Abstand zur Kamera.
- **Abstand der zwei übrigen Seiten:** Zwei Linienlaser Klasse 1 leuchten schräg aus zwei gegenüberliegenden Ecken und zeichnen eine Linie um den ganzen Querschnitt. Daraus folgen der Abstand (px/mm je Bild) und das Profil (Baumkante, Ausbrüche).
- **Licht:** vier LED-Leisten je Seite (CRI 95), per MOSFET geschaltet. Je Halt und Seite entstehen fünf Bilder: alle Leisten an, dann vier Streiflichtrichtungen einzeln. Daraus wird eine Gradientenkarte als Zusatzkanal für das Modell. Dazu kommt ein Laserbild.
- **Auslösen:** Messrad mit Drehgeber am Anschlag, gezählt von einem Raspberry Pi Pico. Alle 19 cm ein Halt, 19 Halte für einen 3,55-m-Balken, geschätzt 2,5 bis 4 min je Balken.
- **Halter:** PETG-Klemmen, auf den gemessenen Durchmesser der Box-Stangen gedruckt, mit Kugelgelenk. Die Unterkamera sitzt unter dem Spalt zwischen den Rollen hinter einer Schutzscheibe. Kalibriert wird mit einer ChArUco-Tafel auf Dibond, jeder Balken trägt ein QR/ArUco-Etikett.
- **Kosten:** 621 EUR Teile plus 79 EUR Reserve gleich 700 EUR. Zuerst Stufe 0 für rund 260 EUR, dann der Rest.
- **Weggelassen:** LiDAR, ToF- und Tiefenkameras, einfache Abstandssensoren, Spiegel für die Unterseite, Multiplexer, Blitz, Farbmultiplex und ein selbstgebauter Metalldetektor-Rahmen. Die Gründe stehen unten.

## Das Projekt braucht feste Geometrie, nicht mehr Pixel

Heute fotografiert ein iPhone 16 von oben in eine schwarze Box von 60 x 60 x 60 cm. Der Balken wird von Hand über vier Rollenböcke geschoben und für jede Seite um 90 Grad gedreht. Drei Schwächen dieses Ablaufs sind gemessen (STATUS.md). Der Maßstab folgt aus einem angenommenen Abstand; bei B002 lag eine Seite etwa 15 mm näher als eingetragen, der Fehler war +3,3 %. Die Stangen der Box ragen ins Bild, oben bis 1 %, unten bis 5,5 %. Bei 48 MP hält das iPhone die gesperrte Belichtung nicht, sie schwankt um etwa 12 %. Dazu kommt, was das iPhone ohne Zutun mit dem Bild macht: Schärfung, Rauschfilter und eine Bildverarbeitung, die sich mit iOS-Updates ändern kann (intern: `docs/recherche-kamera-licht.md`).

Die Modellergebnisse vom 30.11.2026 zeigen, wo es klemmt. Risse sind die schwächste Klasse, der Recall liegt im besten Fall bei etwa 0,4 bis 0,6. Der Engpass sind gelabelte Daten (22 bestätigte Fotos), nicht die Auflösung. Die interne Empfehlung vom 01.12.2026 lautet deshalb: Die Lichtgeometrie zählt mehr als die Kamera, das Endmodell muss überwiegend mit der Endkamera trainiert werden, und vor jedem Kamerakauf kommt ein billiger Lichtversuch (Versuch A). Ein Gerätewechsel kann die Erkennungsleistung nach Belegen aus anderen Fächern zwischen fast nichts und der Hälfte kosten (intern: `docs/recherche-kamera-licht.md`).

Daraus folgen die Anforderungen an den neuen Aufbau **[Bewertung]**. Er muss den Maßstab je Bild messen statt annehmen. Er muss Streiflicht aus mehreren Richtungen liefern, weil gerichtetes Licht bei feinen Rissen nachweislich besser abschneidet als diffuses: An Betonrissen von 0,07 bis 0,4 mm erreichte gerichtetes Licht einen F1-Wert von 78 %, diffuses mit Kontrastverstärkung 68 %, diffuses ohne 28 % **[belegt]** ([Dow et al. 2025](https://www.mdpi.com/2412-3811/10/6/129)). Er muss Rohbilder liefern, die sich über Jahre nicht ändern, und er sollte früh feststehen, solange erst wenige Bilder gelabelt sind. Schneller muss er nicht unbedingt sein. Er muss aber das Drehen schwerer Balken abschaffen: Ein Eichenbalken 120 x 240 mm x 3,6 m wiegt bei 870 kg/m³ rund 90 kg **[Rechnung]** mit der Rohdichte aus [Baunetz](https://www.baunetzwissen.de/glossar/r/rohdichte-6895628).

Für die TU-Ausschreibung ist die Lücke klar. WIn-Altholz, das HNEE-eigene Vorprojekt, baute einen NIR-Handscanner für Holzschutzmittel; Äste, Risse und Krümmung für den Wiederverwendungsindex wurden dort von Hand erfasst **[belegt]** ([FNR Schlussbericht](https://www.fnr.de/fileadmin/projektdatenbank/2220HV044C.pdf)). Die TU Braunschweig nutzte für Altholz einen industriellen MiCROTEC Goldeneye **[belegt]** ([TU Braunschweig](https://www.tu-braunschweig.de/ibholz/aktuelles/maschinelle-sortierung-von-altholz-im-rahmen-des-forschungsprojektes-recycling-for-re-use)). Einen veröffentlichten Billigscanner mit Pi-Kameras für vier Balkenseiten, mit Kosten, px/mm und Genauigkeit, fand die Recherche nicht. Ein Lehrstück liefert der Kodytek-Datensatz: Ohne Trigger entstanden viele Bilder vom leeren Band **[belegt]** ([Kodytek et al. 2022](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9277195/)). Ein WIn-Altholz-Lehrstück ebenso: Der Lieferant des NIR-Sensors ging insolvent, die Hardware ist nicht mehr zu haben **[belegt]** ([FNR Schlussbericht](https://www.fnr.de/fileadmin/projektdatenbank/2220HV044C.pdf)). Standardteile wie Pi-Kameras und Nutprofile sind deshalb mehr als eine Sparmaßnahme **[Bewertung]**.

## Zwei Seiten liegen fest, zwei misst der Laser

### Abstand und Bildfeld je Seite

Das Camera Module 3 (Standard) hat 4608 x 2592 Pixel, 66 Grad horizontalen und 41 Grad vertikalen Bildwinkel und einen motorischen Fokus ab etwa 10 cm **[belegt]** ([Raspberry Pi Doku Camera](https://www.raspberrypi.com/documentation/accessories/camera.html)). Das Bildfeld ist damit 1,30 mal Abstand breit und 0,75 mal Abstand hoch **[Rechnung]**. Die lange Bildseite liegt längs zum Balken. Der Balken liegt flach: Ober- und Unterseite sind die breiten Seiten (200 bis 240 mm), die beiden Seitenflächen die schmalen (80 bis 120 mm).

| Seite | Abstand Objektiv bis Fläche | Bildfeld längs x quer | px/mm | Fokus |
|---|---|---|---|---|
| oben | 35 bis 39 cm, je nach Balkenhöhe 120 bis 80 mm | 455 bis 507 x 262 bis 292 mm | 10,1 bis 9,1 | fest auf 37 cm |
| unten | 35 cm, fest | 455 x 262 mm | 10,1 | fest |
| Anschlagseite | 22 cm, fest | 286 x 165 mm | 16,1 | fest |
| freie Seite | 20 bis 24 cm, je nach Balkenbreite 240 bis 200 mm | 260 bis 312 x 150 bis 180 mm | 17,7 bis 14,8 | zwei feste Stufen |

Alle Werte **[Rechnung]** aus den belegten Bildwinkeln. Oben und unten passt die breite Seite mit mindestens 11 mm Rand quer ins Bild, die schmalen Seiten mit 15 mm oder mehr. Zum Vergleich: Das iPhone liefert heute 7,74 px/mm bei 39 cm mit 12 MP, mit 48 MP etwa 15,5 px/mm (STATUS.md, intern: `docs/recherche-kamera-licht.md`). Die frühere interne Zielauflösung liegt bei 7 bis 10 px/mm (intern: `docs/recherche-hardware-training.md`).

Ein fester Fokus reicht oben. Mit 4,74 mm Brennweite und Blende 1,8 **[belegt]** ([Raspberry Pi Doku Camera](https://www.raspberrypi.com/documentation/accessories/camera.html)) und einem zulässigen Unschärfekreis von zwei Pixeln reicht die Schärfentiefe bei Fokus auf 37 cm von 34 bis 40 cm **[Rechnung]**. Das deckt alle Balkenhöhen. Seitlich ist sie wegen des kurzen Abstands nur etwa 2 cm tief. Die freie Seite braucht deshalb zwei feste Fokusstufen (20,5 cm für Balken 220 bis 240 mm breit, 23 cm für 200 bis 220 mm) **[Rechnung]**. Gesetzt wird der Fokus per `LensPosition` in Dioptrien im manuellen Modus, der die Linse sonst nicht bewegt **[belegt]** ([Raspberry Pi Doku Camera software](https://www.raspberrypi.com/documentation/computers/camera_software.html)). Dieselbe Doku warnt, dass die Linsenkalibrierung ungenau ist und Module desselben Typs streuen. Wie genau eine Linsenposition nach einem Neustart wiederkommt, ist nicht belegt; Stufe 0 misst das.

### Was in die 60-cm-Box passt und was nicht

Bei 35 cm oben und unten reicht die Höhe der Box nicht: 35 + 12 + 35 cm sind 82 cm **[Rechnung]**. Die Lösung: Die Oberkamera hängt etwa 3 cm unter den oberen Stangen, 47 cm über der Rollenoberkante. Die Unterseite des Balkens liegt dann etwa 10 cm über dem Boden der Box. Die Unterkamera sitzt rund 25 cm unter dem Boxboden, unter einem Ausschnitt im Boden, auf einem kleinen eigenen Gestell **[Rechnung, Annahme zur Lage der Box]**. Wie die Box heute steht, beschreiben die Unterlagen nicht. Das muss vor dem Bau geklärt werden; ein Untersatz würde aus der Reserve bezahlt.

Quer passt es knapp. Liegt die Anschlagseite 110 mm links der Boxmitte, reicht der Balken je nach Breite bis 90 oder 130 mm rechts der Mitte. Beide Seitenkameras sitzen dann 3 cm außerhalb der Stangen und schauen durch ein Loch in der Wand. So bleiben sie auch aus der Bahn eines verzogenen Balkens **[Rechnung]**.

Eine Alternative für die Seiten ist das Camera Module 3 Wide mit 102 Grad Bildwinkel und Fokus ab etwa 5 cm **[belegt]** ([Raspberry Pi Doku Camera](https://www.raspberrypi.com/documentation/accessories/camera.html)). Bei 20 cm sieht es 494 mm längs bei 9,3 px/mm **[Rechnung]**. Die Seiten hätten dann dieselbe Feldlänge wie oben und unten, und ein 3,55-m-Balken bräuchte 11 statt 19 Halte. Dagegen stehen stärkere Verzeichnung und Perspektive an den Bildrändern; Zahlen zur Verzeichnung fand die Recherche nicht. Die Empfehlung bleibt deshalb ein einziger Kameratyp für alle vier Seiten. Das heißt eine Kalibrierung, ein Ersatzteil und eine Bildcharakteristik **[Bewertung]**. Ein Wide-Modul (36,50 EUR bei [BerryBase](https://www.berrybase.de/en/raspberry-pi-camera-module-3-wide-12mp) **[belegt]**) kann in Stufe 0 aus der Reserve mitgetestet werden.

### Der Anschlag legt zwei Flächen fest

Der Balken liegt mit der Unterseite auf zwei Rollenböcken direkt vor und hinter der Box. Die lichte Weite zwischen ihnen ist etwa so groß wie die Box, etwa 60 cm. Die Unterkamera sieht in diesem Spalt 455 mm Balkenlänge. Industrielle Vierseiten-Scanner lösen die Unterseite genauso: eigene Kamera, Blick durch einen Spalt zwischen Förderrollen **[belegt]** ([US 8723945](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/8723945)). Weil die Rollenoberkante die Höhe der Unterseite festlegt, ist deren Abstand zur Unterkamera einmal zu kalibrieren und dann bekannt.

Der seitliche Anschlag ist ein 40x40-Profil Nut 8, je 0,8 m vor und hinter der Box. In der Box selbst gibt es keinen Anschlag, sonst verdeckt er das untere Drittel der Anschlagseite. Der Balken ist steif genug, dass die Führung davor und dahinter seine Lage in der Box bestimmt **[Bewertung]**. Federnde Andruckrollen auf der freien Seite, je eine vor und hinter der Box, drücken ihn an. Damit liegt auch die Anschlagseite in festem Abstand. Das 40x40-Profil biegt sich bei 100 N Seitenkraft über 1 m Stützweite um 0,33 mm durch, ein 30x30-Profil um 0,9 mm **[Rechnung]** (Trägheitsmoment 9,0 cm⁴ laut [alu-profil-technik.de](https://www.alu-profil-technik.de/Alu-Profil-40-x-40-Nut-8-leicht.html) **[belegt]**). Rollenböcke mit eingebautem Anschlag fand die Recherche nicht. Fertige Andruckrollen aus der Holzbearbeitung kosten 50 bis 105 USD je Stück und sind für Tischkreissägen gebaut **[belegt]** ([Grizzly W1104](https://www.grizzly.com/products/board-buddies-anti-kickback-hold-down-devices-for-table-saws-yellow/w1104)). Die gelben Modelle mit Einweg-Rädern blockieren zudem, wenn der Balken zurückgezogen wird. Selbstgebaut mit 608-Lagern und Zugfeder kostet eine Andruckrolle unter 15 EUR **[Schätzung]**.

### Der Laser misst die zwei beweglichen Flächen

Ohne Messung bleibt der Fehler von B002. Der Maßstabsfehler ist ungefähr Abstandsfehler geteilt durch Arbeitsabstand. Für 0,3 % bei 30 bis 45 cm muss der Abstand auf etwa 1 bis 1,5 mm stimmen **[Rechnung]**. Billige Abstandssensoren schaffen das nicht (Abschnitt „Was draußen bleibt“). Ein Linienlaser, den die Kamera selbst sieht, schafft es.

Der Kniff: Die Laserebene steht quer zum Balken, 10 cm neben der Ebene, in der die Kameras sitzen. Ein Laser schräg aus der Ecke oben über der freien Seite trifft mit seinem 60-Grad-Fächer die Oberseite und die freie Seite in einem Zug. Ein zweiter aus der Ecke unten am Anschlag trifft Unterseite und Anschlagseite. Zusammen ergibt das eine geschlossene Linie um den Querschnitt, wie bei industriellen Profilscannern **[Bewertung]**. Jede Kamera sieht ihren Teil der Linie. Ändert sich der Abstand der Fläche, wandert die Linie im Bild: oben um 2,3 bis 2,9 px je mm Abstand, an der freien Seite um 6,2 bis 8,9 px je mm **[Rechnung]**. Ein Pixel Linienlage entspricht oben etwa 0,35 mm Abstand oder 0,1 % Maßstab. Das ist rund dreißigmal besser als der Fehler von B002 **[Rechnung]**.

Holz macht es schwerer als die Rechnung. Messungen mit Triangulationssensoren auf dunklen, dichten Holzoberflächen waren „imperfect“; die Genauigkeit hing von Dichte, Farbe und Profilform ab **[belegt]** ([Sandak & Tanaka 2003](https://jwoodscience.springeropen.com/counter/pdf/10.1007/s10086-002-0486-6.pdf)). Laserlicht streut in Nadelholz zudem längs der Faser, die Linie wird breiter **[belegt]** ([Besseau et al. 2020](https://jwoodscience.springeropen.com/track/pdf/10.1186/s10086-020-01922-y)). Ein Pi-Projekt zur Linientriangulation nennt die Kalibrierung als Grenze der Genauigkeit und warnt, dass ein Autofokus die Geometrie verschiebt **[belegt]** ([UMN 2025](https://conservancy.umn.edu/items/f8d24cf9-1db6-4ee1-a7ee-f5d677a81698)). Deshalb bleibt der Fokus fest, und kalibriert wird mit einem Stufenklotz bekannter Höhen. Realistisch sind 0,2 bis 0,5 mm Rauschen **[Schätzung]**; Stufe 0 misst den echten Wert. Die Laserlinie erscheint nur in einem eigenen Bild mit ausgeschalteten LEDs. Das Farbbild für YOLO bleibt sauber.

### Halte, Bilder und Zeit je Balken

Das kleinste Bildfeld längs hat die freie Seite bei breiten Balken: 260 mm. Bei 25 % Überlappung ergibt das einen Schritt von 190 mm. Ein 3,55-m-Balken braucht damit 19 Halte, ein 1,6-m-Balken 9 **[Rechnung]**. Oben und unten überlappen die Bilder dann um etwa 60 %. Das kostet Speicher, hilft aber beim Zusammensetzen und als Schlupfprüfung für das Messrad.

Gescannt wird im Stillstand, nicht im Lauf. Das IMX708 liest ein Vollbild in etwa 69 ms aus, Zeile für Zeile; das ist eine Forenrechnung, keine Herstellerangabe **[belegt, schwach]** ([Pi Forum](https://forums.raspberrypi.com/viewtopic.php?t=385290)). Bei 5 bis 20 cm/s wandert der Balken in dieser Zeit 3,4 bis 13,7 mm. Das Bild wird geschert **[Rechnung]**. Im Stillstand fällt das weg, ebenso Bewegungsunschärfe, und die fünf Lichtbilder bleiben deckungsgleich, wie es photometrisches Stereo verlangt.

Je Halt entstehen zehn Lichtzustände (siehe Licht) zu geschätzt 0,2 bis 0,3 s, also 2 bis 3 s Aufnahme. Dazu kommen 1 bis 2 s Schieben und 0,5 s Beruhigen. Das sind 4 bis 6 s je Halt und **1,3 bis 1,9 min für 19 Halte**, mit Auflegen und Abnehmen 2,5 bis 4 min je 3,55-m-Balken **[Schätzung]**. Wie lange der heutige Ablauf mit drei Drehungen dauert, ist nicht gemessen; eine Notiz schätzt 3 bis 6 min **[Schätzung]**. Der Zeitgewinn ist also unsicher. Sicher sind andere Gewinne: kein Drehen, alle vier Seiten in derselben Geometrie, ein gemessener Maßstab. **Empfehlung: die nächsten drei Balken im heutigen Ablauf mit der Stoppuhr messen**, damit der Vergleich später eine Zahl hat.

Je Halt und Kamera fallen ein DNG von etwa 24 MB (12 MP mal 2 Byte) **[Rechnung]** und fünf JPEG von je etwa 4 MB **[Schätzung]** an. Pro 3,55-m-Balken sind das etwa 3,3 GB, für 100 Balken rund 330 GB **[Rechnung]**. Dafür wird eine externe Platte am Mac nötig; sie steht nicht in der Teileliste.

## Variante empfohlen: 621 EUR Teile, 79 EUR Reserve

### Kameras und Rechner: Camera Module 3 statt HQ, zwei Pi 5 statt Multiplexer

Das Camera Module 3 kostet bei BerryBase 28,90 EUR; im Abruf war es „derzeit nicht verfügbar“ **[belegt]** ([BerryBase](https://www.berrybase.de/en/raspberry-pi-camera-module-3-12mp)). Es speichert Rohbilder als DNG mit Schwarzwert, Weißabgleich und Farbmatrix in den Metadaten **[belegt]** ([Raspberry Pi Doku Camera software](https://www.raspberrypi.com/documentation/computers/camera_software.html)). Das DNG umgeht Schärfung und Rauschfilter des Bildprozessors. Es bleibt deshalb gleich, auch wenn sich später die Tuning-Datei ändert **[Bewertung]**.

Die HQ Camera (IMX477) kostet 59,90 EUR ohne Objektiv **[belegt]** ([BerryBase HQ](https://www.berrybase.de/en/raspberry-pi-high-quality-camera)). Mit dem offiziellen 6-mm-Objektiv erreicht sie 10 px/mm bei etwa 39 cm **[Rechnung]**. Dieses Objektiv ist aber nur für 3 MP spezifiziert **[belegt]** ([Raspberry Pi Doku HQ Camera](https://www.raspberrypi.com/documentation/accessories/high-quality-camera.html)) und begrenzt an 12 MP vermutlich die Schärfe feiner Risse **[Bewertung]**. Das besser spezifizierte 8-mm-M12-Objektiv braucht 52 cm Abstand, das passt nicht in die Box **[Rechnung]**. Ihre Vorteile sind ein mechanisch fester Fokus, eine Blende zum Abblenden und ein Draht zum Synchronisieren. Sie rechtfertigen bei vier Kameras nicht mehr als den doppelten Preis **[Bewertung]**. Die Global Shutter Camera mit 1,6 MP käme auf einer 240-mm-Seite nur auf etwa 6 px/mm und ist zu grob **[Rechnung]**.

Vier Kameras an einem Pi gehen nicht sauber. Der Pi 5 hat zwei Kameraanschlüsse, an denen Picamera2 gleichzeitig aufnehmen kann **[belegt]** ([Raspberry Pi Doku Camera software](https://www.raspberrypi.com/documentation/computers/camera_software.html), [Tom's Hardware](https://www.tomshardware.com/uk/raspberry-pi/how-to-use-dual-cameras-on-the-raspberry-pi-5)). Arducams Multiplexer schaltet nur eine Kamera zur Zeit, und laut Hersteller funktioniert das IMX708 unter Bookworm damit derzeit nicht **[belegt]** ([Arducam Quick Start](https://docs.arducam.com/Raspberry-Pi-Camera/Multi-Camera-CamArray/Quick-Start-Guide-for-Multi-Adapter-Board/)). Also zwei Pi 5. Pi A bedient Oberkamera und Anschlagseite und steuert den Ablauf, Pi B bedient Unterkamera und freie Seite. Kabel für den Pi 5 gibt es offiziell bis 500 mm **[belegt]** ([Raspberry Pi Camera Cable](https://www.raspberrypi.com/products/camera-cable/)). Sitzt jeder Pi zwischen seinen beiden Kameras, reicht das **[Rechnung]**.

Der Preis der Rechner ist die größte Unsicherheit. Der Pi 5 mit 2 GB kostet seit 01.10.2026 offiziell 77,50 USD statt 65 USD, das 1-GB-Modell weiter 45 USD **[belegt]** ([PCGH](https://www.pcgameshardware.de/Raspberry-Pi-Hardware-257637/News/5-16-gb-ram-preiserhoehung-385-dollar-1558655/), [Notebookcheck](https://www.notebookcheck.com/DRAM-Krise-Raspberry-Pi-5-wird-weitere-80-US-Dollar-teurer.1440327.0.html)). Das 4-GB-Modell liegt in Deutschland bei 125 bis 160 EUR **[belegt]** ([Heise Preisvergleich](https://preisvergleich.heise.de/raspberry-pi-5-modell-b-a3029965.html)). Euro-Preise für 1 und 2 GB hat die Recherche nicht ermittelt. Die Teileliste rechnet mit zwei 1-GB-Modellen zu je 50 EUR **[Schätzung]**. Zwei Kameras brauchen bei voller Auflösung nur wenige hundert MB Bildpuffer: Ein Rohbild hat 24 MB, ein YUV-Bild 18 MB **[Rechnung]**. Ob 1 GB im Betrieb reicht, misst Stufe 0 **[Schätzung]**. Reicht es nicht, kostet jedes 2-GB-Modell rund 35 EUR mehr aus der Reserve **[Schätzung]**. Billiger wären Pi Zero 2 W, die aber seit Monaten fast überall ausverkauft sind **[belegt]** ([raspberry.tips](https://raspberry.tips/raspberrypi-infos/raspberry-pi-zero-2-w-alternative-ausverkauft)).

### Licht: 16 Leisten, zwei Gruppen, fünf Bilder je Seite

Jede Seite bekommt vier LED-Leisten. Zwei laufen längs zum Balken an den beiden Längskanten der Fläche und werfen Licht quer zur Faser. Zwei laufen quer an den Enden des Bildfelds und werfen Licht längs zur Faser. Trockenrisse laufen mit der Faser und neben Holzstrahlen **[belegt]** ([Penn State Extension](https://extension.psu.edu/what-are-rays-in-wood)). Schatten im Riss wirft also vor allem das Licht quer dazu. So wurden die Lichtquellen auch bei Stahlknüppeln mit Rissen in Transportrichtung angeordnet **[belegt]** ([Soukup et al. 2022](https://repositum.tuwien.at/bitstream/20.500.12708/80462/1/Soukup-2022-Electronics-vor.pdf)). Die Längsleisten fangen Querrisse, Nagellöcher und Abplatzungen ohne Vorzugsrichtung. Die beste Richtung wechselte bei Betonproben von Probe zu Probe **[belegt]** ([McAlorum et al. 2023](https://strathprints.strath.ac.uk/89023/1/McAlorum-etal-SPIE-2023-Robotic-concrete-inspection-with-illumination.pdf)). Vier Richtungen sind deshalb robuster als eine.

Als Winkel gelten 10 bis 20 Grad über der Fläche als übliche Empfehlung für Streiflicht **[belegt]** ([Woodcraft](https://www.woodcraft.com/blogs/small-projects/expert-answers-shedding-light-on-finishing-flaws)). Auf rauem, sägerauem Altholz macht sehr flaches Licht aber jede Faser zum Schatten. Startpunkt sind deshalb 20 bis 30 Grad, in Stufe 0 mit zwei bis drei Stellungen getestet **[Bewertung]**. Die gedruckten Klemmen der Leisten bekommen dafür ein Langloch. Für Holzrisse ist kein Winkel systematisch gemessen. Belegt ist an Holzbalken nur, dass gerichtete LEDs in einer 3D-gedruckten Kuppel mit Pi 5 Risse zeigten, die im gleichmäßig beleuchteten Datensatz zu dunkel waren **[belegt]** ([Richter et al. 2025](https://isprs-archives.copernicus.org/articles/XLVIII-M-9-2025/1289/2025/isprs-archives-XLVIII-M-9-2025-1289-2025.pdf)).

Die vier Seiten leuchten sich über die Kanten gegenseitig an **[Bewertung]**. Deshalb schalten zwei Gruppen nacheinander: oben und unten (sehen sich nicht), dann die beiden Seiten. Je Halt laufen zehn Lichtzustände. Erst sind alle Leisten an; dieses Bild nehmen alle vier Kameras auf. Es dient als diffuse Referenz, wie bei Dow et al., die dafür alle vier Richtungen gleichzeitig einschalteten **[belegt]** ([Dow et al. 2025](https://www.mdpi.com/2412-3811/10/6/129)). Dann folgen vier Richtungen für Gruppe oben und unten, vier für die Seiten und zuletzt ein Bild nur mit Laser. Jede Kamera behält fünf Lichtbilder und ein Laserbild. Das ergibt acht Schaltkanäle für die LEDs und einen für die Laser.

Fürs Modell zählt, was aus den Bildern gerechnet wird. Bei den Stahlknüppeln erkannte ein Netz mit Normalen aus photometrischem Stereo im Labor 40,6 % der Risse, mit den vier Rohbildern als Kanälen 31,3 %, mit dem gemittelten Graubild 19,1 %. Vor Ort fiel die Rohbild-Variante um 61 %, die Normalen-Variante nur um 34 % **[belegt]** ([Soukup et al. 2022](https://repositum.tuwien.at/bitstream/20.500.12708/80462/1/Soukup-2022-Electronics-vor.pdf)). Deshalb geht nicht der Stapel aus Rohbildern ins Netz, sondern das Farbbild plus eine gerechnete Gradientenkarte. Für Ultralytics-YOLO ist ein vierter Kanal Mehraufwand. Einfacher ist ein Pseudo-RGB aus Normale x, Normale y und Graubild als zweite Bildart **[Bewertung]**. Offener Python-Code für Woodham-Stereo existiert **[belegt]** ([NickBuryak/PhotometricStereo](https://github.com/NickBuryak/PhotometricStereo)); die Lizenzen sind nicht geprüft.

Die Teile: ein 24-V-Streifen mit 5000 K und CRI 95+ (LumiFlex1095, 7,2 W/m, 5 m für 39,90 EUR) **[belegt]** ([lumistrips](https://www.lumistrips.com/catalog/product/view/id/29706/s/lumiflex1095-seoul-led-strip-cold-white-5000k-cri95-5m/)) und zehn Alu-Profile mit opalem Diffusor für 18,98 EUR **[belegt]** ([eBay](https://www.ebay.de/itm/286185329801)). Die Leisten werden 40 cm lang (längs) sowie 25 und 10 cm lang (quer, breite und schmale Seite). Zusammen sind das 4,6 m aus einer Rolle und 33 W **[Rechnung]**. Gedimmt wird nicht. Banding entsteht, wenn PWM-Dimmung auf den Rolling Shutter trifft **[belegt]** ([ENTTEC](https://support.enttec.com/pixel/pixel-general-knowledge/why-do-leds-flicker-on-camera)). Die Leisten werden darum nur ganz an oder ganz aus geschaltet, über Logic-Level-MOSFETs am Pico. Die billigen IRF520-Module schalten bei 3,3 V nicht voll durch; das ist Datenblattwissen aus den Notizen, ohne gelesene Quelle **[Bewertung]**. Die Helligkeit regelt die Belichtungszeit, die für alle Lichtzustände gleich bleibt.

### Messrad und Steuerung: der Pico löst aus

Ein Raspberry Pi Pico zählt einen Inkrementalgeber mit dem offiziellen PIO-Beispiel `quadrature_encoder` **[belegt]** ([Pico PIO Encoder](https://fabacademy.org/2026/labs/ulb/students/Michel-Osee/code/RP2040/pio_quadrature_encoder/quadrature_encoder.pio)). Ein Geber mit 600 Impulsen je Umdrehung an einem Rad mit 65 mm Durchmesser löst 0,085 mm je Zählschritt auf **[Rechnung]**. Das ist weit feiner als nötig. Die Genauigkeit begrenzt nicht der Geber, sondern der Raddurchmesser und der Schlupf: 1 % Fehler im Durchmesser ergibt 36 mm über 3,6 m **[Rechnung]**. Kalibriert wird einmal mit einem Balken bekannter Länge. Der Schlupf wird je Halt gegen die Überlappung der Oberbilder geprüft.

Das Rad ist gedruckt, hat einen O-Ring als Lauffläche, läuft auf zwei 608-Lagern und sitzt an einem Federarm am Anschlag vor der Box. Es drückt gegen die Anschlagseite, die eben und in fester Lage vorbeiläuft. Der Pico meldet die Position an Pi A. Ist der nächste Halt erreicht und steht der Zähler 0,3 s still, startet die Lichtfolge. Industrie und Sägewerke arbeiten genauso mit Gebertakt **[belegt]** ([Balluff](https://assets.balluff.com/documents/DRF_957345_AA_000/UseCases_section_line_scan.html)). Sekundengenaue Kamerasynchronisation braucht der Stillstand nicht. Die Software-Synchronisation von libcamera über das Netz gibt es, sie wird aber erst für bewegte Balken wichtig **[belegt]** ([Raspberry Pi Doku Camera software](https://www.raspberrypi.com/documentation/computers/camera_software.html)).

### Mechanik: Klemmen, Anschlag, Unterkamera

Der Durchmesser der Box-Stangen ist unbekannt; die Notizen schätzen 8 bis 12 mm. Erst mit dem Messschieber messen, dann eine parametrische Klemme (OpenSCAD) genau auf dieses Maß drucken. Die Klemme ist zweiteilig mit M4-Schraube und eingelegter Mutter, dazu eine eingelegte 1/4-Zoll-Mutter für ein Kugelgelenk. Fertige Vorlagen gibt es für Camera-Module-3-Halter **[belegt]** ([Printables 368788](https://www.printables.com/model/368788-raspberry-pi-camera-mount-camera-module-3-version)), Kugelgelenke **[belegt]** ([Printables 36557](https://www.printables.com/model/36557-generic-ball-joints-for-camera-mounts-and-other-ad)) und Rohrklemmen mit Kugelgelenk für 17 bis 25 mm **[belegt]** ([MakerWorld 1514488](https://makerworld.com/models/1514488)). Ein fertiges Modell für 8 bis 12 mm mit Kugelgelenk fand die Recherche nicht. Als Material dient PETG, nicht PLA, weil PLA unter Dauerlast stärker kriecht und schon bei 55 bis 58 °C weich wird **[belegt]** ([Xometry](https://xometry.com/resources/3d-printing/petg-vs-pla-3d-printing)). Gedruckt werden auch die Leistenhalter, die Laserhalter, die Pi-Halter, das Messrad, die Andruckarme und die Rollen. Dass die HNEE einen 3D-Drucker hat, ist eine Annahme. Wackeln die dünnen Stangen unter vier Kameras, kommt später ein 20x20-Rahmen um die Box. Dafür gibt es viele fertige Pi-Kamerahalter **[belegt]** ([Printables 573073](https://www.printables.com/model/573073-raspberry-pi-camera-module-mount-for-extrusions)).

Der Anschlag besteht aus zwei Stücken 40x40 Nut 8 leicht zu je 0,8 m, Zuschnitt inklusive, 1,95 EUR je 100 mm **[belegt]** ([alu-profil-technik.de](https://www.alu-profil-technik.de/Alu-Profil-40-x-40-Nut-8-leicht.html)). Jedes Stück hängt per Winkel an zwei Querträgern aus Kantholzresten. Die Träger werden unter der Rolle an die Böcke geklemmt oder auf eine Bodenplatte geschraubt. Auf der anderen Seite tragen sie den Schwenkarm der Andruckrolle. Profile bis 2 m gehen per Paketdienst, längere per Spedition **[belegt]** ([alu-profil-technik.de](https://www.alu-profil-technik.de/Alu-Profil-40-x-40-Nut-8-leicht.html)). Das ist ein weiterer Grund für kurze Stücke. Damit der Anschlag den Balken leicht laufen lässt, bekommt er drei senkrechte Rollen mit 608-Lager je Stück, zehn Lager kosten 7,98 EUR **[belegt]** ([eBay](https://www.ebay.de/itm/10-Kugellager-608-2RS-8-x-22-x-7-mm/261120115603)). Gegen Nägel im Altholz schützen die Rollen und gedruckte Gleitschuhe besser als blankes Alu **[Bewertung]**.

Die Unterkamera schaut durch den Spalt nach oben, hinter einer schräg gestellten, austauschbaren Polycarbonat-Scheibe. Die Schräge lässt Schmutz abrutschen und lenkt Reflexe aus dem Bild. Ein 45-Grad-Spiegel wäre die Alternative, damit die Kamera nicht im Dreck sitzt. Ein Oberflächenspiegel kostet aber 80 EUR (250 x 150 mm) bis über 200 EUR **[belegt]** ([eBay](https://www.ebay.de/itm/233935648256), [Edmund Optics](https://www.edmundoptics.de/p/300mm-dia-enhanced-aluminum-4-6-mirror/53094/)). Er liegt selbst im Schmutz und verkratzt. Ein billiger Rückseitenspiegel macht Doppelbilder **[Bewertung]**.

Zum Kalibrieren dient eine ChArUco-Tafel, auf Papier gedruckt und vollflächig auf Dibond geklebt. Ein Reststück 300 x 245 mm kostet 2,25 EUR **[belegt]** ([eBay](https://www.ebay.de/b/Dibond-3mm/141296/bn_7005334638)). OpenCV empfiehlt ChArUco, weil dessen Ecken deutlich genauer sind als die Ecken einfacher Marker **[belegt]** ([OpenCV](https://docs.opencv.org/5.0/tutorials/objdetect/aruco_calibration/aruco_calibration.html)). Ein kleiner Fehler in Pixeln garantiert aber keine Genauigkeit in mm **[belegt]** ([OpenCV Forum](https://forum.opencv.org/t/opencv-charuco-detection-off-by-a-few-mm-in-simulation/23488)). Am Ende misst deshalb ein Stahlmaß an drei Stellen den echten Fehler. Das Verfahren: je Kamera und Fokusstufe die inneren Parameter mit vielen Tafellagen bestimmen. Je Seite eine Homographie mit der Tafel in der Flächenebene rechnen; das geht für die festen Flächen direkt auf den Rollen und am Anschlag. Je Bild den Maßstab mit dem Laserabstand korrigieren. Die Laserebene wird mit einem Stufenklotz (0, 10, 20, 40 mm) kalibriert. Jeder Balken trägt vorn auf der Oberseite ein QR/ArUco-Etikett. Die Oberkamera liest daraus beim ersten Halt Balken-ID und Lage, also welche Seite oben liegt.

### Teileliste

| Teil | Menge | Preis EUR | Quelle/Shop | Status |
|---|---|---|---|---|
| **A Kameras und Rechner** | | | | |
| Raspberry Pi Camera Module 3, Standard 66° | 4 | 115,60 | [BerryBase](https://www.berrybase.de/en/raspberry-pi-camera-module-3-12mp), 28,90 je Stück | belegt (im Abruf nicht lieferbar) |
| Raspberry Pi 5, 1 GB | 2 | 100,00 | Listenpreis 45 USD ([PCGH](https://www.pcgameshardware.de/Raspberry-Pi-Hardware-257637/News/5-16-gb-ram-preiserhoehung-385-dollar-1558655/)), EUR-Preis nicht ermittelt | Schätzung |
| USB-C-Netzteil 27 W | 2 | 24,00 | z. B. BerryBase | Schätzung |
| microSD 32 GB | 2 | 14,00 | | Schätzung |
| Kamerakabel Pi 5 (22 auf 15 Pol), 500 mm | 4 | 10,00 | [Raspberry Pi](https://www.raspberrypi.com/products/camera-cable/) (Länge belegt) | Schätzung |
| Switch 5 Port + 3 Patchkabel | 1 | 18,00 | | Schätzung |
| *Summe A* | | *281,60* | | |
| **B Licht und Laser** | | | | |
| LED-Streifen LumiFlex1095, 24 V, 5000 K, CRI 95+, 5 m | 1 | 39,90 | [lumistrips](https://www.lumistrips.com/catalog/product/view/id/29706/s/lumiflex1095-seoul-led-strip-cold-white-5000k-cri95-5m/) | belegt |
| Alu-Profil mit opalem Diffusor, 1 m, 10er-Pack | 1 | 18,98 | [eBay](https://www.ebay.de/itm/286185329801) | belegt |
| Logic-Level-MOSFET-Module (doppelt), 10 Kanäle | 5 | 8,00 | | Schätzung |
| Netzteil 24 V, 100 W | 1 | 22,00 | | Schätzung |
| Kabel, Klemmen, Stecker | – | 15,00 | | Schätzung |
| Linienlaser 650 nm, 60°-Fächer, Klasse 1 (Laserfuchs) | 2 | 77,80 | [Voelkner](https://www.voelkner.de/products/8476057/Laserfuchs-Linienlaser.html), 38,90 je Stück | belegt |
| *Summe B* | | *181,68* | | |
| **C Messrad und Steuerung** | | | | |
| Raspberry Pi Pico | 1 | 5,00 | | Schätzung |
| Inkrementalgeber 600 Impulse/U (Rad wird gedruckt) | 1 | 18,00 | | Schätzung |
| *Summe C* | | *23,00* | | |
| **D Mechanik** | | | | |
| Alu-Profil 40x40 Nut 8 leicht, 2 x 800 mm | 1,6 m | 31,20 | [alu-profil-technik.de](https://www.alu-profil-technik.de/Alu-Profil-40-x-40-Nut-8-leicht.html), 1,95 je 100 mm | belegt |
| Versand Paketdienst | 1 | 8,00 | | Schätzung |
| Winkel 40 Nut 8, Nutensteine M5/M8 | 6 + 20 | 18,00 | | Schätzung |
| Kugellager 608-2RS, 10er-Pack | 2 | 15,96 | [eBay](https://www.ebay.de/itm/10-Kugellager-608-2RS-8-x-22-x-7-mm/261120115603) | belegt |
| Zugfedern, M8-Achsen, Schrauben, 1/4-Zoll-Muttern, O-Ringe | – | 12,00 | | Schätzung |
| PETG-Filament 1 kg | 1 | 20,00 | | Schätzung |
| Polycarbonat 3 mm, etwa 300 x 200 mm (Schutzscheibe unten) | 1 | 5,00 | | Schätzung |
| Molton schwarz (Vorhänge Ein- und Auslauf, Schürze unten) | 1 bis 2 m | 10,00 | | Schätzung |
| *Summe D* | | *120,16* | | |
| **E Kalibrierung und Kennzeichnung** | | | | |
| Alu-Verbund 3 mm, Reststück 300 x 245 mm | 2 | 4,50 | [eBay](https://www.ebay.de/b/Dibond-3mm/141296/bn_7005334638) | belegt |
| Druck ChArUco, Sprühkleber, Etiketten | – | 10,00 | | Schätzung |
| *Summe E* | | *14,50* | | |
| **Summe Teile** | | **620,94** | davon belegt 303,94 (49 %) | |
| **Reserve** | | **79,06** | 11 % von 700 | |
| **Gesamt** | | **700,00** | | |

Vorhanden und nicht eingerechnet sind Mac, Box, die vier Rollenböcke, Kantholz für die Querträger und der 3D-Drucker. Die Reserve deckt in dieser Reihenfolge **[Bewertung]**: erstens 2-GB-Pis, falls 1 GB nicht reicht (etwa +70 EUR); zweitens ein Ersatz-Kameramodul (28,90 EUR), weil die Trainingskamera die Endkamera sein soll und keine Zusage zur Lieferdauer belegt ist; drittens eine zweite LED-Rolle für längere Leisten (39,90 EUR); viertens einen Untersatz für die Box. Alles zusammen übersteigt die Reserve. Stufe 0 entscheidet, was davon nötig ist.

## Was draußen bleibt und warum

**LiDAR, ToF- und Tiefenkameras sehen keine Risse.** Die beste Nahbereichs-Tiefenkamera, RealSense D405, ist auf ±2 % bei 50 cm spezifiziert, rund ±10 mm. Die beworbenen 0,1 mm gelten nur bei sehr kurzem Abstand **[belegt]** ([RealSense D405](https://intelrealsense.com/depth-camera-d405/)). Die Arducam-ToF-Kamera für den Pi hat 240 x 180 Pixel und ±2 bis 4 cm **[belegt]** ([CNX Software](https://www.cnx-software.com/2022/09/01/arducam-tof-camera-adds-depth-sensing-to-raspberry-pi/?amp=1)). Risse unter 1 mm Breite bleiben eine 2D-Bildaufgabe. Grobe Form wie Baumkante und Querschnitt misst die Laserlinie genauer und billiger **[Bewertung]**.

**Einzelpunkt-Abstandssensoren sind für den Maßstab zu ungenau.** Der TF-Luna misst auf ±6 cm zwischen 0,2 und 3 m **[belegt]** ([DFRobot](https://www.dfrobot.com/product-1995.html)). Für den VL53L1X (22,95 EUR) nennt eine ST-Präsentation 1,5 bis 2,5 % plus ±25 mm Versatz **[belegt]** ([ST](https://www.st.com/content/dam/AME/2019/technology-tour-2019/anaheim/presentations/T2S8_Anaheim_Speed_of_Light_J.Kvam.pdf), [BerryBase](https://www.berrybase.de/pololu-vl53l1x-time-of-flight-distanzsensor-mit-spannungsregler-max.-400cm)). Sein breiter Messkegel erfasst auch Rollen und Rahmen. Ultraschall streut noch breiter. JRT-Lasermodule mit ±1 mm stehen nur in Marktplatz-Angeboten, messen etwa 3 Hz und sind auf dunklem Holz nicht geprüft **[belegt, schwach]** ([JRT](https://www.jrt-measure.com/micro-laser-distance-sensor/56946561.html)). Ein optischer Flusssensor (PAA5100JE) braucht 15 bis 35 mm Spalt und taugt höchstens als Schlupfprüfung **[belegt]** ([The Pi Hut](https://thepihut.com/products/paa5100je-near-optical-flow-spi-breakout)).

**Farbmultiplex lohnt nur in Bewegung.** Verschiedene Farben aus verschiedenen Richtungen in einem Bild setzen meist eine gleichmäßig gefärbte Oberfläche voraus **[belegt]** ([Chakrabarti & Sunkavalli](https://arxiv.org/pdf/1609.04079)). Holz wechselt die Farbe an Ästen, Harz und Verfärbungen, und das Farbbild ginge verloren. Im Stillstand liefert Zeitmultiplex mit weißem Licht saubere Kanäle in voller Auflösung **[Bewertung]**.

**Blitz entfällt beim Scannen im Stillstand.** LEDs lassen sich kurz mit dem 4- bis 10-fachen Nennstrom pulsen **[belegt]** ([Quality Magazine](https://www.qualitymag.com/articles/89618-strobe-lighting-for-machine-vision)). Mit Rolling Shutter muss der Blitz aber in ein Zeitfenster fallen, in dem alle Zeilen belichten. Xenonblitze funktionieren mit dem Pi-Modul aus diesem Grund nicht **[belegt]** ([PlanktoScope](https://planktoscope.readthedocs.io/en/latest/update_device-tree/)). Das gehört in den Ausbau.

**Ein selbstgebauter Metalldetektor-Rahmen um den Balken findet einzelne Nägel kaum.** Selbstgebaute Pulsinduktions-Detektoren mit Arduino erkennen Münzen auf 7 bis 15 cm **[belegt]** ([Arduino Blog](https://blog.arduino.cc/2020/10/21/minimal-metal-detector-made-with-an-arduino-and-a-coil-of-wire/)). Ein dünner Nagel in der Mitte eines 24 x 12 cm großen Querschnitts ist dagegen ein winziges Ziel **[Bewertung]**. Realistisch ist ein Handdetektor der Art Lumber Wizard 5. Er findet laut Hersteller einen mittleren Nagel bis etwa 63 mm tief und kostet etwa 150 USD **[belegt]** ([Rockler](https://www.rockler.com/lumber-wizard-5-metal-detector-with-auto-tune)). Deutsche Holzwerker melden, dass Wand-Ortungsgeräte in Altholz Nägel übersehen, ein echter Metalldetektor sie aber findet **[belegt]** ([woodworker.de](https://www.woodworker.de/forum/threads/metall-in-altholz-finden.113440/post-740590)). Der Handdetektor ist optional und steht nicht in der Liste. Treffer bekommen einen Kreide- oder Klebepunkt, den die Kameras sehen.

Ebenfalls draußen bleiben Arducams 64-MP- und IMX519-Module mit Treibern von Drittanbietern, deren Unterstützung ein Systemupdate brechen kann **[Bewertung]**. Draußen bleiben auch USB-Kameras, die nur MJPG und YUY2 liefern, also kein Rohbild **[belegt]** ([Arducam IMX298](https://www.arducam.com/?p=34314)). Kreuzpolarisation gegen Glanz kostet 15 bis 24 EUR für eine Polfolie, schluckt aber viel Licht **[belegt]** ([Calumet](https://www.calumet.de/product/b-i-g-polfilterfolie-fuer-beleuchtungszwecke-din-a4)). Altholz ist meist matt. Sie kommt nur, wenn Harz oder Lack im Test stören.

## Ablauf eines Scans aus Sicht der Bedienung

1. In der Web-App auf dem Mac „Neuer Scan“ öffnen. Balken-ID eingeben oder vom Etikett lesen lassen, Nennbreite und -höhe grob eintragen. Das waagerechte Querschnittsmaß des liegenden Balkens (200 bis 240 mm, in balken.json heute `hoehe_mm`) wählt die Fokusstufe der freien Seite, der Laser misst danach genau.
2. Den Balken auf die Einlauf-Böcke legen, an den Anschlag schieben, bis Andruckrolle und Messrad greifen. Die Vorhänge an Ein- und Auslauf schließen sich um den Balken.
3. Schieben. Ein Piepton und die Anzeige melden den Halt. Loslassen, nach etwa 3 s meldet ein zweiter Ton „weiter“. Wer übers Ziel schiebt, muss nicht zurück: Gespeichert wird die gemessene Position, die Überlappung fängt Abweichungen bis etwa 2 cm auf.
4. Am Balkenende zeigt die App für jede Seite einen Streifen aus Vorschaubildern und meldet Lücken, Bewegungsunschärfe oder einen fehlenden Laserwert.
5. Den Balken auf der Auslaufseite abnehmen. Die Dateien liegen im Balkenordner und erscheinen in Galerie und Labeln.
6. Zu Beginn jeder Sitzung einmal den Referenzbalken mit Marken durchschieben (Selbstprüfung von Maßstab und Fokus).

## Software: ein Dienst je Pi, die Web-App behält die Führung

Auf jedem Pi läuft ein kleiner Python-Dienst mit Picamera2 als systemd-Unit. Er startet beide Kameras in voller Auflösung und setzt Belichtung, Verstärkung, Farbverstärkung und Fokus fest aus einer Datei je Kamera. Automatik ist aus, damit Bilder verschiedener Tage gleich aussehen. Das ist die Hauptlehre aus Mehrkamera-Aufbauten von OpenScan **[belegt]** ([OpenScan Multivid](https://blog.openscan.eu/posts/multivid-devlog-1/)). Ein HTTP-Endpunkt nimmt Balken, Position, Lichtzustand und Kameraliste entgegen. Der Dienst nimmt das erste Bild auf, das ganz nach dem Lichtwechsel belichtet wurde, und schreibt DNG oder JPEG samt Begleitdatei. OpenScan genügt ein Netz-Broadcast für etwa ±5 ms Gleichzeitigkeit, und es rät, alle Knoten aus einem Skript gleich einzurichten **[belegt]** ([OpenScan Blog](https://blog.openscan.eu/posts/prototype-openscan-multi-camera-rig/)). Für den Stillstand reicht das. Die Pis hängen per Kabel an einem Switch, nicht im WLAN. Bei OpenScan war die WLAN-Zuverlässigkeit ein offener Punkt.

Pi A führt zusätzlich die Ablaufsteuerung. Sie liest die Position vom Pico über USB, schaltet über ihn Leisten und Laser, ruft für jeden Lichtzustand die Aufnahme auf beiden Pis ab und gibt den Ton „weiter“. Die bestehende Web-App auf dem Mac (`aufnahme/server.py`) startet und beendet den Scan, zeigt Position und Fortschritt und holt die Dateien nach jedem Halt per HTTP oder rsync in den Balkenordner. Galerie und Labeln brauchen eine Auswahl nach Seite und Lichtart. Ein Umschalter zwischen Farbbild, Streiflicht und Gradientenkarte hilft beim Labeln von Rissen **[Bewertung]**.

Dateinamen: `<balken>_<seite>_p<position mm, 5 Stellen>_<zustand>.<endung>`, zum Beispiel `B025_oben_p01710_diffus.dng`, `B025_oben_p01710_quer-links.jpg`, `B025_oben_p01710_laser.jpg`. Seiten: `oben`, `unten`, `anschlag`, `frei`. Je Kamera und Halt gibt es eine Begleitdatei:

```json
{
  "balken": "B025", "seite": "oben", "position_mm": 1710.4, "zeit": "2026-12-15T10:42:07+01:00",
  "kamera": {"modell": "imx708", "seriennr": "…", "pi": "pi-a", "port": 0},
  "einstellungen": {"ExposureTime": 8000, "AnalogueGain": 1.0, "ColourGains": [1.9, 1.6], "LensPosition": 2.70},
  "software": {"libcamera": "…", "picamera2": "…", "tuning": "imx708.json@…"},
  "kalibrierung": "kal-2026-12-15-a",
  "abstand_mm": {"wert": 352.8, "quelle": "laser"}, "px_pro_mm": 10.07,
  "lichtzustaende": ["diffus", "quer-links", "quer-rechts", "laengs-vorn", "laengs-hinten", "laser"],
  "schaerfe": 412.5, "temperatur_c": 18.5
}
```

Bei den festen Seiten steht als Quelle des Abstands `fest` mit dem Kalibrierwert. Der Laser prüft ihn dann nur. Die Lichtzustände der Seiten heißen entsprechend `quer-oben`, `quer-unten` usw.

## Sparen oder ausbauen: zwei weitere Varianten

| | Sparvariante | Empfohlen | Ausbau später |
|---|---|---|---|
| Kern | iPhone bleibt oben; Anschlag, Andruckrolle, Messrad, Streiflicht für die Oberseite, ArUco-Etikett auf jeder Seite | wie oben beschrieben | Bilder im Lauf: Blitztrick mit den vorhandenen Modulen oder Global-Shutter-Industriekameras |
| Kosten | rund 170 EUR [Rechnung aus der Teileliste: Licht 86, Anschlag 57, Messrad 23, Etiketten 5; mit Filament 190] | 621 EUR + 79 EUR Reserve | Blitztreiber etwa 50 bis 100 EUR [Schätzung]; 4 x Basler ace 2 5 MP zu 639 bis 759 EUR netto plus Objektiv 200 bis 400 EUR [belegt/Schätzung, intern: recherche-hardware-training.md], zusammen 3.400 bis 4.600 EUR netto |
| Gewinn | Fotos an festen Positionen, Maßstab aus dem Etikett in der Bildebene, Streiflicht, gelabelte iPhone-Bilder bleiben gültig | vier Seiten ohne Wenden, gemessener Maßstab, Rohbilder, Profil | 10 bis 30 s je Balken statt Minuten [Schätzung] |
| Preis dafür | Drehen bleibt; iPhone-Verarbeitung und Updates bleiben; Maßstab nur nahe am Etikett genau | neue Kamera-Domäne; Software-Aufwand von geschätzt ein bis zwei Wochen | Blitztrick unerprobt; Global Shutter des Pi mit 1,6 MP zu grob; Industriekameras sprengen das Budget |

Die Sparvariante lohnt, wenn Stufe 0 zeigt, dass das Camera Module 3 feine Risse deutlich schlechter abbildet als das iPhone. Ihr Messrad kann die App am iPhone zum Auslösen nutzen. Der Anschlag aus ihr ist auch der erste Bauschritt der empfohlenen Variante. Für den Blitztrick im Ausbau belichtet die Kamera in der dunklen Box länger als ihre Auslesezeit von etwa 70 ms, und ein LED-Blitz von 0,2 bis 0,5 ms friert die Bewegung ein **[Rechnung, Forenwert zur Auslesezeit]**. Belegt ist das für das Pi-Modul nicht. Für den späteren BSH-Kappscanner empfiehlt die interne Recherche ohnehin Zeilenkameras (intern: `docs/recherche-hardware-training.md`). Der Ausbau dieses Prüfstands ist dafür kein Muss.

## Stufenplan mit Entscheidungsregeln

**Stufe 0a: Licht (rund 90 EUR, eine Woche).** Das ist Versuch A aus `docs/recherche-kamera-licht.md`, nur gleich mit den Endteilen: LED-Rolle, Profile, 24-V-Netzteil, MOSFET-Module. Zwei Balken, die nicht im Training waren, mit 10 bis 15 Rissstellen. Je Stelle iPhone-Fotos mit diffusem Licht und mit Streiflicht aus zwei bis vier Richtungen, bei zwei bis drei Winkeln. Ein Mensch labelt blind, das beste Modell vom 30.11. läuft auf allen Varianten, dazu eine Kontrastmessung. Regel aus dem internen Dokument: Findet der Mensch unter Streiflicht etwa ein Viertel mehr Risse oder fällt der Modell-Recall beim Lichtwechsel um mehr als ein Fünftel, wird die Lichtgeometrie jetzt festgelegt. Zusatzregel **[Bewertung]**: Bringt Streiflicht weniger als etwa 10 % mehr gefundene Risse, entfallen die Richtungsbilder. Dann reicht ein Bild je Halt, und die Steuerung wird einfacher.

**Stufe 0b: Kamera (rund 170 EUR, ein bis zwei Wochen).** Ein Pi 5 mit zwei Camera Module 3, ein Laser. Dieselben Stellen bei 35 cm wie das iPhone. Das ist der billige Ersatz für Versuch C; Versuch B (iPhone-Rohbild) läuft unabhängig weiter. Gemessen wird: Risszahl beim Labeln (DNG gegen iPhone 48 MP HEIC), Modell-Recall, Laserabstand gegen Messschieber (10-mal, drei Höhen), Schärfe nach zehn Neustarts bei gleicher `LensPosition`, Zeit je Lichtzustand, Banding, Speicherbedarf mit zwei Kameras, Gradientenkarte aus DNG gegen aus JPEG. Optional aus der Reserve: ein Wide-Modul im Vergleich. Entscheidungsregeln **[Bewertung, Vorschlag]**: Weiter mit dem Camera Module 3, wenn der Mensch damit mindestens 90 % der Risse findet, die er im iPhone-Bild findet. Außerdem soll der Laserabstand auf ±1,5 mm stimmen (0,4 % Maßstab bei 35 cm), die Schärfe nach Neustarts um höchstens 5 % schwanken und ein Lichtzustand höchstens 0,3 s dauern. Bei unter 75 % der Risse greift die Sparvariante, und der Kamerakauf wartet auf eine Leih-Industriekamera (Versuch C). Bleibt der Speicher mit zwei Kameras unter etwa 70 % von 1 GB, wird der zweite Pi ein 1-GB-Modell.

**Stufe 1: Bau (geschätzt zwei bis vier Wochen neben dem Labeln).** Zuerst die Mechanik: Anschlag, Andruckrollen, Messrad, Böcke ausrichten. Sie nützt sofort auch dem iPhone-Ablauf. Dann die übrigen Kameras, Licht, Laser und Software. Der zweite Pi und die übrigen Kameras werden bald nach der Entscheidung gekauft, weil die Pi-Preise weiter steigen.

**Stufe 2: Messen.** Erstens die Zeit je Balken gegen den heute gestoppten Ablauf, je drei Balken. Zweitens die Wiederholbarkeit: derselbe Balken dreimal gescannt, Abweichung von Position und Maßstab. Drittens die mm-Genauigkeit am Referenzbalken. Viertens der Domänenwechsel: Das nur auf iPhone-Bildern trainierte Modell läuft auf den neuen Bildern. Dann wird mit 20, 50 und 100 neuen Bildern feingetunt. Daraus entsteht die eigene Kurve, die keine Quelle liefert. Ab hier entstehen die Trainingsbilder mit dem Scanner.

## Risiken und offene Fragen

| Risiko | Folge | Gegenmittel |
|---|---|---|
| Domänenwechsel iPhone zu Camera Module 3 | Das Modell aus 22 iPhone-Fotos verliert auf den neuen Bildern; die Größe ist unbekannt, nach Belegen aus anderen Fächern von fast nichts bis zur Hälfte (intern: recherche-kamera-licht.md) | Jetzt wechseln, solange wenig gelabelt ist; iPhone-Daten als Vortraining; Stufe 2 misst die Feintuning-Kurve |
| Pi-Preise steigen weiter (2 GB +19 % im Oktober) | Reserve schrumpft | 1-GB-Modell prüfen, bald nach Stufe 0 kaufen |
| Camera Module 3 nicht lieferbar, keine belegte Liefergarantie | Endkamera fehlt später | Ein Ersatzmodul aus der Reserve; nach Stufe 0 alle auf einmal kaufen |
| Laserklasse | Augenschäden; Pflichten nach OStrV | Klasse 1 wählen und die Klasse am gelieferten Gerät prüfen; trotzdem eine dokumentierte Gefährdungsbeurteilung durch eine fachkundige Person, ab 3R ist ein Laserschutzbeauftragter Pflicht **[belegt]** ([LUBW](https://www.lubw.baden-wuerttemberg.de/documents/10184/731821/6_Anwendung+der+OStrV+-+techn.+Regeln+zur+Laserstrahlung.pdf/b5503c4a-cbd8-4feb-9efb-e591cfade7c0)); bei Klasse 2 löste der Lidschlussreflex laut Uni Heidelberg nur bei unter 20 % der Testpersonen aus **[belegt]** ([Uni Heidelberg](https://www.uni-heidelberg.de/en/node/43569)) |
| Balken bis etwa 90 kg auf Rollenböcken | Kippen, Quetschen | Böcke mit mindestens 90 kg Tragkraft (Billigböcke haben teils nur 50 kg **[belegt]**, [Hornbach Wolfcraft](https://www.hornbach.de/p/rollenbock-wolfcraft-70-100-cm/4061389/)); Balken immer auf zwei Böcken; Böcke gegen die Seitenkraft sichern; Andruckkraft begrenzen; Handschuhe und Sicherheitsschuhe |
| Staub, Sand, Nägel | verschmutzte Schutzscheibe, Kratzer im Bild | Scheibe schräg und austauschbar; Balken vorher abbürsten; Schärfe-Kennzahl je Bild warnt |
| Dünne Box-Stangen | Kameras wackeln beim Schieben | Beruhigungszeit; bei Bedarf 20x20-Rahmen |
| Streiflicht und Stereo auf Altholz nicht untersucht | Nutzen kleiner als bei Beton und Stahl | Stufe 0a entscheidet vor dem Bau |
| Software-Aufwand | ein bis zwei Wochen Arbeit [Schätzung], nicht im Budget | Mechanik zuerst, Software schrittweise |

Offen und vor dem Bau zu klären sind: der Durchmesser der Box-Stangen; wie die Box heute steht und ob Boden und Wände geöffnet werden dürfen; ob die HNEE einen 3D-Drucker und Filament hat; die Tragkraft der vorhandenen Rollenböcke; die Schiebegeschwindigkeit von Hand (angenommen 0,1 bis 0,3 m/s); die Euro-Preise des Pi 5 mit 1 und 2 GB; ob der Mac einen Netzwerkanschluss hat; wie viel Platz die Daten belegen dürfen.

## Ideen für später

Die folgenden Punkte sind Ideen, nicht geprüft.

| Idee | Nutzen | Aufwand |
|---|---|---|
| Gradientenkarte als Ansicht in der Labeln-Seite | Feine Risse sind für Menschen leichter zu sehen; das zielt direkt auf den Engpass Labels | nur Software |
| Laserbilder auf den Tracheideneffekt auswerten | Äste und Faserwinkel bei Nadelholz, ohne neue Hardware. In der Industrie belegt **[belegt]** ([US 3976384](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/3976384)); kleine Äste zwischen Messpunkten werden aber übersehen **[belegt]** ([Pan et al. 2021](https://arxiv.org/pdf/2011.04844)); auf verwittertem Altholz nicht untersucht | Auswertung; nur eine Linie je Halt |
| Wägezellen mit HX711 unter einem Bock | Masse, mit Querschnitt aus dem Laser und Länge aus dem Messrad die Rohdichte; zusammen mit einer Eigenfrequenz die Grundlage für einen dynamischen E-Modul (intern: `docs/reports/Maschinelle Sortierung von Altholz.md`) | 10 bis 30 EUR [Schätzung], nur im Stillstand wiegen |
| ArUco-Marken an Anschlag und Rollen im Bildrand | Selbstprüfung von Maßstab und Kameralage in jedem Bild; meldet eine angestoßene Kamera | Etiketten |
| Referenzbalken mit Marken | Prüft Drift von Fokus und Maßstab je Sitzung | ein gerades Kantholz |
| Handmetalldetektor plus Klebepunkt | Ground Truth für die Klasse „Metall“, Position vom Messrad | etwa 150 USD |
| Hirnholz-Foto mit dem iPhone beim Etikettenlesen | Jahrringe, Kernlage, Endrisse | Bedienschritt |
| Klimasensor und eine Holzfeuchte-Messung je Balken in balken.json | erklärt, warum Risse unterschiedlich gut sichtbar sind; Trockenrisse ändern sich mit der Luftfeuchte **[belegt]** ([Woodworking Network](https://www.woodworkingnetwork.com/magazine/fdmc-magazine/finding-cracks)) | wenige Euro; Feuchtemessgeräte geben Werte nur per App als CSV aus **[belegt]** ([PCE](https://www.pce-instruments.com/us/measuring-instruments/test-meters/moisture-meter-pce-instruments-moisture-meter-pce-wmt-200-det_5982752.htm)) |

## Fazit

Die eigentliche Neuerung steckt nicht in den Kameras, sondern in der Geometrie. Ein Anschlag und eine Rollenkante legen zwei der vier Abstände fest. Ein Laser, den die Kameras selbst sehen, misst die beiden anderen in jedem Bild. Damit wird aus dem heutigen Fehlerbudget von einigen Prozent im Maßstab rechnerisch etwa ein Zehntel Prozent je Pixel Linienlage. Erst damit taugen die Bilder für Messungen in Millimetern, wie sie ein Wiederverwendungsindex oder eine Sortierung brauchen. Die Kameras sind fast Nebensache: Für 29 EUR je Stück sind sie austauschbare Standardware. Das ist für ein Forschungsprojekt, das schon einmal an einem insolventen Sensorlieferanten hing, ein Vorteil.

Ob das Konzept trägt, entscheidet sich nicht beim Bau, sondern in Stufe 0, für rund ein Drittel des Budgets und ohne verlorene Teile. Zwei Fragen sind offen und werden dort beantwortet: Zeigt Streiflicht auf rauem Altholz die Risse, die das Modell heute verpasst? Und verliert das Camera Module 3 gegenüber dem iPhone an feinen Rissen? Fallen beide Antworten günstig aus, ist der richtige Zeitpunkt für den Kamerawechsel jetzt, bevor die 384 wartenden iPhone-Fotos gelabelt sind und den Wechsel teurer machen. Das Labeln dieser Fotos sollte trotzdem weitergehen: für Klassen, Richtlinie und Vortraining.

## Quellen

Interne Dokumente: `docs/recherche-kamera-licht.md` (01.12.2026), `docs/recherche-hardware-training.md` (20.11.2026), `docs/reports/Maschinelle Sortierung von Altholz.md`, STATUS.md des Ordners fehlstellenscan. Notizen: `docs/research_notes/Scanaufbau mit vier Kameras/`. Alle Webquellen wurden laut Notizen am 01.12.2026 abgerufen oder als Suchtreffer gesehen.

Kameras und Rechner
- Raspberry Pi Doku Camera: https://www.raspberrypi.com/documentation/accessories/camera.html
- Raspberry Pi Doku Camera software: https://www.raspberrypi.com/documentation/computers/camera_software.html
- Raspberry Pi Doku HQ Camera: https://www.raspberrypi.com/documentation/accessories/high-quality-camera.html
- Raspberry Pi Doku Global Shutter Camera: https://www.raspberrypi.com/documentation/accessories/global-shutter-camera.html
- Raspberry Pi Camera Cable: https://www.raspberrypi.com/products/camera-cable/
- BerryBase Camera Module 3: https://www.berrybase.de/en/raspberry-pi-camera-module-3-12mp
- BerryBase Camera Module 3 Wide: https://www.berrybase.de/en/raspberry-pi-camera-module-3-wide-12mp
- BerryBase HQ Camera: https://www.berrybase.de/en/raspberry-pi-high-quality-camera
- Arducam Multi-Camera: https://docs.arducam.com/Raspberry-Pi-Camera/Multi-Camera-CamArray/Multi-Camera-CamArray/
- Arducam Quick Start Multi Adapter: https://docs.arducam.com/Raspberry-Pi-Camera/Multi-Camera-CamArray/Quick-Start-Guide-for-Multi-Adapter-Board/
- Arducam IMX298 USB: https://www.arducam.com/?p=34314
- Tom's Hardware, zwei Kameras am Pi 5: https://www.tomshardware.com/uk/raspberry-pi/how-to-use-dual-cameras-on-the-raspberry-pi-5
- PCGH, Pi-5-Preiserhöhung: https://www.pcgameshardware.de/Raspberry-Pi-Hardware-257637/News/5-16-gb-ram-preiserhoehung-385-dollar-1558655/
- Notebookcheck, DRAM-Krise: https://www.notebookcheck.com/DRAM-Krise-Raspberry-Pi-5-wird-weitere-80-US-Dollar-teurer.1440327.0.html
- Heise Preisvergleich Pi 5: https://preisvergleich.heise.de/raspberry-pi-5-modell-b-a3029965.html
- raspberry.tips, Zero 2 W ausverkauft: https://raspberry.tips/raspberrypi-infos/raspberry-pi-zero-2-w-alternative-ausverkauft
- Raspberry Pi Forum, Auslesezeit IMX708: https://forums.raspberrypi.com/viewtopic.php?t=385290
- Picamera2-Handbuch: https://pip-assets.raspberrypi.com/categories/786-raspberry-pi-camera-module-3/documents/RP-008156-DS-2-picamera2-manual.pdf

Licht
- Dow et al. 2025, Infrastructures 10(6):129: https://www.mdpi.com/2412-3811/10/6/129
- McAlorum et al., SPIE 2023: https://strathprints.strath.ac.uk/89023/1/McAlorum-etal-SPIE-2023-Robotic-concrete-inspection-with-illumination.pdf
- Soukup et al. 2022, Electronics 11:2643: https://repositum.tuwien.at/bitstream/20.500.12708/80462/1/Soukup-2022-Electronics-vor.pdf
- Richter et al. 2025, ISPRS Archives: https://isprs-archives.copernicus.org/articles/XLVIII-M-9-2025/1289/2025/isprs-archives-XLVIII-M-9-2025-1289-2025.pdf
- Penn State Extension, Holzstrahlen: https://extension.psu.edu/what-are-rays-in-wood
- Woodcraft, Streiflicht: https://www.woodcraft.com/blogs/small-projects/expert-answers-shedding-light-on-finishing-flaws
- Woodworking Network, Risse finden: https://www.woodworkingnetwork.com/magazine/fdmc-magazine/finding-cracks
- Chakrabarti & Sunkavalli, RGB-Stereo: https://arxiv.org/pdf/1609.04079
- NickBuryak/PhotometricStereo: https://github.com/NickBuryak/PhotometricStereo
- lumistrips LumiFlex1095: https://www.lumistrips.com/catalog/product/view/id/29706/s/lumiflex1095-seoul-led-strip-cold-white-5000k-cri95-5m/
- eBay Alu-Profil mit Diffusor: https://www.ebay.de/itm/286185329801
- ENTTEC, Flimmern: https://support.enttec.com/pixel/pixel-general-knowledge/why-do-leds-flicker-on-camera
- Quality Magazine, Strobe: https://www.qualitymag.com/articles/89618-strobe-lighting-for-machine-vision
- PlanktoScope, Blitz: https://planktoscope.readthedocs.io/en/latest/update_device-tree/
- Calumet Polfilterfolie: https://www.calumet.de/product/b-i-g-polfilterfolie-fuer-beleuchtungszwecke-din-a4

Laser, Sensoren, Sicherheit
- Voelkner Laserfuchs-Linienlaser: https://www.voelkner.de/products/8476057/Laserfuchs-Linienlaser.html
- Sandak & Tanaka 2003, J Wood Sci: https://jwoodscience.springeropen.com/counter/pdf/10.1007/s10086-002-0486-6.pdf
- Besseau et al. 2020, J Wood Sci: https://jwoodscience.springeropen.com/track/pdf/10.1186/s10086-020-01922-y
- UMN 2025, Pi-Linienscanner: https://conservancy.umn.edu/items/f8d24cf9-1db6-4ee1-a7ee-f5d677a81698
- US-Patent 3976384, Tracheiden: https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/3976384
- Pan et al. 2021: https://arxiv.org/pdf/2011.04844
- LUBW, OStrV und TROS Laserstrahlung: https://www.lubw.baden-wuerttemberg.de/documents/10184/731821/6_Anwendung+der+OStrV+-+techn.+Regeln+zur+Laserstrahlung.pdf/b5503c4a-cbd8-4feb-9efb-e591cfade7c0
- Uni Heidelberg, Laserstrahlung: https://www.uni-heidelberg.de/en/node/43569
- Pico PIO Quadratur-Encoder: https://fabacademy.org/2026/labs/ulb/students/Michel-Osee/code/RP2040/pio_quadrature_encoder/quadrature_encoder.pio
- Balluff, Gebertakt: https://assets.balluff.com/documents/DRF_957345_AA_000/UseCases_section_line_scan.html
- The Pi Hut PAA5100JE: https://thepihut.com/products/paa5100je-near-optical-flow-spi-breakout
- BerryBase VL53L1X: https://www.berrybase.de/pololu-vl53l1x-time-of-flight-distanzsensor-mit-spannungsregler-max.-400cm
- ST, VL53L1X-Präsentation: https://www.st.com/content/dam/AME/2019/technology-tour-2019/anaheim/presentations/T2S8_Anaheim_Speed_of_Light_J.Kvam.pdf
- DFRobot TF-Luna: https://www.dfrobot.com/product-1995.html
- JRT Lasermodul: https://www.jrt-measure.com/micro-laser-distance-sensor/56946561.html
- RealSense D405: https://intelrealsense.com/depth-camera-d405/
- CNX Software, Arducam ToF: https://www.cnx-software.com/2022/09/01/arducam-tof-camera-adds-depth-sensing-to-raspberry-pi/?amp=1
- Rockler Lumber Wizard 5: https://www.rockler.com/lumber-wizard-5-metal-detector-with-auto-tune
- woodworker.de, Metall in Altholz: https://www.woodworker.de/forum/threads/metall-in-altholz-finden.113440/post-740590
- Arduino Blog, Metalldetektor: https://blog.arduino.cc/2020/10/21/minimal-metal-detector-made-with-an-arduino-and-a-coil-of-wire/
- PCE-WMT 200: https://www.pce-instruments.com/us/measuring-instruments/test-meters/moisture-meter-pce-instruments-moisture-meter-pce-wmt-200-det_5982752.htm

Mechanik
- alu-profil-technik.de, 40x40 Nut 8 leicht: https://www.alu-profil-technik.de/Alu-Profil-40-x-40-Nut-8-leicht.html
- eBay 608-2RS: https://www.ebay.de/itm/10-Kugellager-608-2RS-8-x-22-x-7-mm/261120115603
- Grizzly Board Buddies W1104: https://www.grizzly.com/products/board-buddies-anti-kickback-hold-down-devices-for-table-saws-yellow/w1104
- Baunetz Rohdichte: https://www.baunetzwissen.de/glossar/r/rohdichte-6895628
- Hornbach Wolfcraft Rollenbock: https://www.hornbach.de/p/rollenbock-wolfcraft-70-100-cm/4061389/
- Printables 368788: https://www.printables.com/model/368788-raspberry-pi-camera-mount-camera-module-3-version
- Printables 573073: https://www.printables.com/model/573073-raspberry-pi-camera-module-mount-for-extrusions
- Printables 36557: https://www.printables.com/model/36557-generic-ball-joints-for-camera-mounts-and-other-ad
- MakerWorld 1514488: https://makerworld.com/models/1514488
- Xometry PETG gegen PLA: https://xometry.com/resources/3d-printing/petg-vs-pla-3d-printing
- US-Patent 8723945: https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/8723945
- eBay Oberflächenspiegel: https://www.ebay.de/itm/233935648256
- Edmund Optics Spiegel 300 mm: https://www.edmundoptics.de/p/300mm-dia-enhanced-aluminum-4-6-mirror/53094/
- eBay Dibond 3 mm: https://www.ebay.de/b/Dibond-3mm/141296/bn_7005334638

Vergleichbare Aufbauten und Kalibrierung
- FNR Schlussbericht WIn-Altholz: https://www.fnr.de/fileadmin/projektdatenbank/2220HV044C.pdf
- TU Braunschweig, Altholz mit Goldeneye: https://www.tu-braunschweig.de/ibholz/aktuelles/maschinelle-sortierung-von-altholz-im-rahmen-des-forschungsprojektes-recycling-for-re-use
- Kodytek et al. 2022: https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9277195/
- OpenScan Mehrkamera-Prototyp: https://blog.openscan.eu/posts/prototype-openscan-multi-camera-rig/
- OpenScan Multivid Devlog: https://blog.openscan.eu/posts/multivid-devlog-1/
- OpenCV ChArUco-Kalibrierung: https://docs.opencv.org/5.0/tutorials/objdetect/aruco_calibration/aruco_calibration.html
- OpenCV Forum, mm-Fehler trotz kleinem Reprojektionsfehler: https://forum.opencv.org/t/opencv-charuco-detection-off-by-a-few-mm-in-simulation/23488
