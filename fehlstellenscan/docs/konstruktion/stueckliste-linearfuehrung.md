# Stückliste Scanner-Prototyp „seitliche Linearführung“

Stand: 04.12.2026. Alle Preise in EUR inklusive Mehrwertsteuer, wenn nicht anders vermerkt. Jeder Preis wurde an diesem Tag auf der verlinkten Shopseite abgelesen, außer wo „Suchauszug“ steht. Es wurde nichts bestellt.

Grundlage ist Henris Aufbau: Kamera und Linienlaser fahren auf einem Schlitten an einer etwa 3 m langen Führung am stillliegenden Balken vorbei, der Balken wird viermal um 90° gedreht. Die Sensoren in Teil B stammen aus `docs/reports/Günstige Sensorik für den Scanner.md`.

Die Spalte „Ohne Kauf?“ zeigt, ob sich eine Position mit Geräten ersetzen lässt, die wir vermutlich schon haben (Laptop, Personenwaage, Werkstattholz). Ob die Geräte wirklich da sind, muss die Gruppe prüfen.

## Kurz gesagt

- Teil A kostet mit Raspberry Pi 455,73 EUR. Mit dem Laptop statt Pi und einer USB-Kamera sind es 320,73 EUR.
- Teil B kostet 311,33 EUR. Allein die zwei Markenwägezellen machen davon 192,78 EUR aus.
- Zusammen sind das 767,06 EUR (Pi) bzw. 632,06 EUR (Laptop). Dazu kommen Versandkosten, die nicht überall feststehen, und Kleinteile ohne geprüftes Angebot.
- Mit Laptop und Personenwaagen statt Wägezellen bleiben 436,78 EUR. Das passt mit Abstand in die 700 EUR.
- Die Raspberry Pi HQ Camera ist im Moment fast überall ausverkauft. Reichelt nennt als Liefertermin den 15.01.2027.

## Teil A: Aufbau mit Linearführung

### A1 Führung, Schlitten, Antrieb (eine Bestellung bei Roboter-Bausatz)

Fast alle Mechanik- und Antriebsteile gibt es bei Roboter-Bausatz. Der Shop versendet in Deutschland ab 99 EUR Warenwert frei, sonst für 4,45 EUR ([Versandseite](https://www.roboter-bausatz.de/c/information/versand-und-zahlung/)). Diese Bestellung liegt bei 171,03 EUR, der Versand ist also frei. Alle Positionen waren „Sofort verfügbar, Lieferzeit 1–3 Tage“.

| Pos. | Artikel | Menge | Shop | Link | Preis | Lieferbarkeit | Ohne Kauf? |
|---|---|---|---|---|---|---|---|
| A1.1 | V-Slot-Profil 2040, 1 m, schwarz (3 Stück für die Schiene, 1 Stück für Säule und Ausleger) | 4 | Roboter-Bausatz | [Link](https://www.roboter-bausatz.de/p/v-slot-aluminiumprofil-2040-1-meter-schwarz) | 4 × 15,09 = 60,36 | sofort, 1–3 Tage | nein |
| A1.2 | C-Beam-Gantry-Platte für V-Slot (laut Shop für 2020 bis 2080) als Schlitten | 1 | Roboter-Bausatz | [Link](https://www.roboter-bausatz.de/p/c-beam-gantry-platte-fuer-v-slot-aluminiumprofile) | 8,05 | sofort, 1–3 Tage | nein |
| A1.3 | Dual-V-Slot-Führungsrolle | 4 | Roboter-Bausatz | [Link](https://www.roboter-bausatz.de/p/dual-v-slot-fuehrungsrolle) | 4 × 1,99 = 7,96 | sofort, 1–3 Tage | nein |
| A1.4 | Exzentrischer Abstandshalter für V-Slot-Rollen, 5 mm | 2 | Roboter-Bausatz | [Link](https://www.roboter-bausatz.de/p/exzentrischer-abstandshalter-fuer-v-slot-rollen-5mm-bohrung) | 2 × 1,55 = 3,10 | sofort, 1–3 Tage | nein |
| A1.5 | Schrittmotor Nema 17, 17HS4417P1, 1,7 A, 40 mm | 1 | Roboter-Bausatz | [Link](https://www.roboter-bausatz.de/p/nema-17-schrittmotor-17hs4417p1-2.6v-1.7a-40mm) | 14,58 | sofort, 1–3 Tage | nein |
| A1.6 | Treiber Bigtreetech TMC2209 V1.3 | 1 | Roboter-Bausatz | [Link](https://www.roboter-bausatz.de/p/bigtreetech-tmc2209-v1.3-schrittmotortreiber-uart) | 6,27 | sofort, 1–3 Tage | nein |
| A1.7 | GT2-Zahnriemen, 6 mm, offen, 10 m | 1 | Roboter-Bausatz | [Link](https://www.roboter-bausatz.de/p/10-meter-gt2-zahnriemen-offen-6mm) | 14,34 | sofort, 1–3 Tage | nein |
| A1.8 | GT2-Riemenscheibe, 20 Zähne, 5 mm Bohrung (am Motor) | 1 | Roboter-Bausatz | [Link](https://www.roboter-bausatz.de/p/gt2-riemenscheibe-20-zaehne-5mm-bohrung-fuer-6mm-riemen) | 1,50 | sofort, 1–3 Tage | nein |
| A1.9 | GT2-Umlenkrolle, 20 Zähne, 5 mm, zwei Kugellager (am anderen Ende) | 1 | Roboter-Bausatz | [Link](https://www.roboter-bausatz.de/p/gt2-riemenscheibe-20-zaehne-5mm-bohrung-mit-dual-kugellager) | 2,18 | sofort, 1–3 Tage | nein |
| A1.10 | Netzteil 24 V, 15 A (360 W) für den Motor | 1 | Roboter-Bausatz | [Link](https://www.roboter-bausatz.de/p/netzteil-24v-15a-360w-fuer-3d-drucker-led-technik) | 31,34 | sofort, 1–3 Tage | vielleicht, wenn ein 12–24-V-Labornetzteil da ist |
| A1.11 | Raspberry Pi Pico (RP2040) für die Schrittpulse | 1 | Roboter-Bausatz | [Link](https://www.roboter-bausatz.de/p/raspberry-pi-pico-rp2040) | 6,05 | sofort, 1–3 Tage | nein |
| A1.12 | Montageplatte 2040, 8 Löcher, silber (Halter für Kamera und Laser an der Säule) | 2 | Roboter-Bausatz | [Link](https://www.roboter-bausatz.de/p/montageplatte-2040-8-fuer-aluminiumprofile-silber) | 2 × 3,15 = 6,30 | sofort, 1–3 Tage | nein |
| A1.13 | Winkel 2040 mit Nutführung (Säule auf Schlitten, Ausleger) | 4 | Roboter-Bausatz | [Link](https://www.roboter-bausatz.de/p/2040-winkel-fuer-aluminiumprofile-mit-nutfuehrung-silber) | 4 × 1,29 = 5,16 | sofort, 1–3 Tage | nein |
| A1.14 | Nutensteine M5, Nut 6, einschwenkbar, 20 Stück | 1 | Roboter-Bausatz | [Link](https://www.roboter-bausatz.de/p/20x-nutenstein-m5-nut-6-einschwenkbar-mit-feder) | 3,84 | sofort, 1–3 Tage | nein |
| | **Summe A1** | | | | **171,03** | | |

Hinweise zu A1:

- Die Schiene besteht aus drei 1-m-Stücken mit zwei Stößen. Sie muss deshalb durchgehend auf einem geraden Träger (Kantholz oder Plattenstreifen, siehe A4) verschraubt werden, sonst rumpeln die Rollen an den Stößen.
- Ein durchgehendes 3-m-Profil gibt es bei Dold Mechatronik für 14,00 EUR/m plus 0,50 EUR Schnitt, also 42,50 EUR, sofort verfügbar ([Link](https://www.dold-mechatronik.de/Aluminiumprofil-20x40-V-Typ-Nut-6-062kg-m-Zuschnitt-50-6000mm)). Teile bis 3 m Länge verschickt Dold aber nur per Spedition für 170 EUR ([Versandseite](https://www.dold-mechatronik.de/Versandinformationen)). Das lohnt sich nicht.
- Ein Kompromiss mit nur einem Stoß sind zwei 1,5-m-Stücke von Dold: 2 × (21,00 + 0,50) = 43,00 EUR, Versand per DPD bis 1,5 m 12,90 EUR (gleiche Quellen). Das sind 55,90 EUR statt 45,27 EUR für drei 1-m-Stücke bei Roboter-Bausatz, plus eine zweite Versandrechnung.
- Ob die Dual-V-Slot-Rollen (A1.3) Kugellager haben, zeigt die Shopseite nicht eindeutig. Vor der Bestellung prüfen. Mit Kugellager gibt es bei Roboter-Bausatz nur ein 5er-Set „klein“ für 6,38 EUR ([Link](https://www.roboter-bausatz.de/p/5x-v-slot-fuehrungsrolle-mit-kugellager-klein)); ob es zum 2040-Profil passt, ist offen.
- Schrauben M5 und M3 sind nicht eingepreist, die Werkstatt hat sie vermutlich.
- Eine Schleppkette für das Kamerakabel kostet 7,15 EUR je Meter ([Link](https://www.roboter-bausatz.de/p/1-meter-schleppkette-zur-kabelfuehrung-10x10mm)). Sie ist nicht eingerechnet, weil am Anfang auch ein lose geführtes Kabel reicht.

### A2 Kamera und Linienlaser

| Pos. | Artikel | Menge | Shop | Link | Preis | Lieferbarkeit | Ohne Kauf? |
|---|---|---|---|---|---|---|---|
| A2.1 | Raspberry Pi HQ Camera, C/CS-Fassung (RASP CAM HQ) | 1 | Reichelt | [Link](https://www.reichelt.de/de/de/shop/produkt/raspberry_pi_-_kamera_12mp_sony_imx477r-276919) | 57,40 | nicht lieferbar, voraussichtlich ab 15.01.2027 | nein |
| A2.2 | 6-mm-Weitwinkelobjektiv, CS-Fassung (63° Bildwinkel laut Shop) | 1 | BerryBase | [Link](https://www.berrybase.de/en/6mm-wide-angle-lens-cs-mount) | 28,90 | begrenzt lieferbar | nein |
| A2.3 | Linienlaser rot, 650 nm, 110°, 3 mW, 4,5 V, Laserklasse 1, Fokus einstellbar | 1 | Picotronic | [Link](https://shop.picotronic.de/de/p/70140866) | 60,90 | sofort, 1–2 Tage | nein |
| | **Summe A2** | | | | **147,20** | | |

Die HQ Camera war am 04.12.2026 auch bei BerryBase (59,90 EUR, [Link](https://www.berrybase.de/en/raspberry-pi-high-quality-camera)), Kiwi Electronics (M12-Version 54,13 EUR, [Link](https://www.kiwi-electronics.com/en/raspberry-pi-hq-camera-m12-mount-11243)) und Pimoroni (58,74 EUR, [Link](https://shop.pimoroni.com/en-eu/products/raspberry-pi-high-quality-camera)) ausverkauft. Ein lieferbares Angebot bei einem deutschen oder EU-Händler habe ich nicht gefunden.

**Objektiv, Rechnung.** Die HQ Camera hat 4056 × 3040 Pixel mit je 1,55 µm Kantenlänge (laut [Conrad](https://www.conrad.de/de/o/kameramodule-2420154.html)). Der Sensor ist also 6,29 × 4,71 mm groß. Das Sichtfeld ist näherungsweise Sensorlänge × Abstand / Brennweite. Mit dem 6-mm-Objektiv und hochkant gedrehter Kamera ergibt das bei 250 mm Abstand nur 262 mm Höhe, zu wenig für 300 mm. Ab etwa 290 mm Abstand reicht es (300 mm × 6 mm / 6,29 mm = 286 mm). **Vorschlag: Arbeitsabstand auf rund 300 mm vergrößern.** Wenn 250 mm bleiben sollen, braucht es ein kürzeres Objektiv. Lieferbar war nur ein 3,2-mm-Objektiv mit M12-Gewinde bei Kiwi für 25,57 EUR ([Link](https://www.kiwi-electronics.com/en/m12-high-resolution-lens-12mp-160-fov-3-2mm-focal-length-11269)). Es passt nur an die M12-Version der Kamera, zeigt 491 mm Höhe und verzeichnet bei 160° Bildwinkel stark. Ein 4-mm-Objektiv mit CS-Fassung habe ich bei keinem EU-Händler gefunden.

**Laser, Rechnung.** Bei 110° Fächerwinkel ist die Linie in 250 mm Abstand 2 × 250 mm × tan 55° = 714 mm lang, also mehr als genug für 260 mm Balkenhöhe. Ein billigerer Picotronic-Linienlaser mit 90° für 31,90 EUR ([Link](https://shop.picotronic.de/de/p/70154566)) läuft laut Shop mit Knopfzellen und ist fest auf 1 m fokussiert. Er eignet sich deshalb schlechter für den Dauerbetrieb. Der gewählte Laser braucht 4,5 V. Am Pi gibt es 5 V und 3,3 V, eine passende Versorgung ist noch zu klären.

Picotronic versendet ab 100 EUR Warenwert in der EU kostenfrei (laut Produktseite). Mit dem Tracheiden-Laser aus Teil B (46,90 EUR) zusammen sind es 107,80 EUR, also frei Haus. Die Versandkosten darunter habe ich nicht gefunden.

### A3 Rechner: Raspberry Pi oder Laptop

**Variante Pi** (für einen Aufbau, der allein läuft):

| Pos. | Artikel | Menge | Shop | Link | Preis | Lieferbarkeit | Ohne Kauf? |
|---|---|---|---|---|---|---|---|
| A3.1 | Raspberry Pi 5, 4 GB | 1 | BerryBase | [Link](https://www.berrybase.de/en/raspberry-pi-5-4gb-ram) | 123,90 | begrenzt lieferbar | ja, Laptop (Variante Laptop) |
| A3.2 | Raspberry Pi 27-W-USB-C-Netzteil, schwarz | 1 | BerryBase | [Link](https://www.berrybase.de/en/raspberry-pi-27w-usb-c-power-supply-power-supply-unit-black) | 12,40 | begrenzt lieferbar | ja, mit Laptop entfällt es |
| A3.3 | Kamerakabel Standard auf Mini, 200 mm (für den Pi 5 nötig) | 1 | BerryBase | [Link](https://www.berrybase.de/en/raspberry-pi-camera-cable-standard-mini-200mm) | 1,20 | begrenzt lieferbar | entfällt mit Laptop |
| A3.4 | microSD-Karte 32 GB | 1 | – | kein Angebot geprüft | – | – | vermutlich vorhanden |
| | **Summe A3 Pi** | | | | **137,50** | | |

Ein Raspberry Pi 5 mit 2 GB kostet 84,90 EUR, war aber ausverkauft ([Link](https://www.berrybase.de/en/raspberry-pi-5-2gb-ram)). BerryBase versendet ab 200 EUR Warenwert frei (laut Produktseite). Diese Bestellung (A2.2 plus A3) liegt mit 166,40 EUR darunter; die Versandkosten darunter habe ich nicht gefunden.

**Variante Laptop.** Die HQ Camera hängt an der Kamerabuchse (CSI) des Pi und lässt sich nicht an einen Laptop anschließen. Wer den Laptop nutzen will, braucht eine USB-Kamera mit Wechselobjektiv. Bei BerryBase gibt es die Waveshare IMX577 mit USB-C und C/CS-Fassung für 59,90 EUR, sie war aber ausverkauft ([Link](https://www.berrybase.de/waveshare-imx577-12mp-usb-kamera-usb-c-mjpg-yuy2-1-2-3-zoll-4k-30fps-3840-3024-c-cs-mount-5v)). Das 6-mm-Objektiv (A2.2) passt auch hier. Der Pico (A1.11) bekommt die Fahrbefehle dann per USB vom Laptop. In dieser Variante entfallen A2.1 und A3, dafür kommt die USB-Kamera hinzu. Der Laptop muss während des Scans neben dem Aufbau stehen, und das USB-Kabel fährt mit dem Schlitten mit.

### A4 Holzteile: Böcke, Anschläge, Träger für die Schiene

| Pos. | Artikel | Shop | Preis | Ohne Kauf? |
|---|---|---|---|---|
| A4.1 | Zwei Auflagerböcke, schmaler als 180 mm, für bis zu 70 kg | kein geprüftes Angebot | – | ja, aus Kantholz-Resten der Werkstatt |
| A4.2 | Längsanschlag und Seitenanschlag, niedrig | kein geprüftes Angebot | – | ja, aus Resten |
| A4.3 | Gerader Träger 3 m für die Schiene, dazu Grundplatte | kein geprüftes Angebot | – | wahrscheinlich, wenn ein gerades Kantholz oder eine Platte da ist |

Für Holz habe ich keine Online-Preise gefunden, die ich prüfen konnte. Toom führt Konstruktionsvollholz 3000 × 100 × 60 mm, die Seite zeigte aber keinen Preis ([Link](https://toom.de/p/konstruktionsvollholz-gehobelt-3000-x-100-x-60-mm/7200170)). Hornbach nennt für eine Siebdruckplatte 2500 × 1250 × 18 mm 93,59 EUR, das ist ein Suchauszug, und für den Zuschnitt gilt ein anderer Preis. An der HNEE als Holz-Hochschule gibt es dafür sehr wahrscheinlich Reste. Das muss jemand vor Ort klären.

### Summe Teil A

| Variante | Rechnung | Summe |
|---|---|---|
| Pi | A1 171,03 + A2 147,20 + A3 137,50 | **455,73 EUR** |
| Laptop | A1 171,03 + Objektiv 28,90 + Laser 60,90 + USB-Kamera 59,90 | **320,73 EUR** |

Nicht enthalten: Versand bei BerryBase, Reichelt und Picotronic (unter 100 EUR), Holz, SD-Karte, Schrauben, Versorgung für den 4,5-V-Laser.

## Teil B: Erweiterungen

### B1 Gewicht: zwei Wägezellen unter den Böcken

| Pos. | Artikel | Menge | Shop | Link | Preis | Lieferbarkeit | Ohne Kauf? |
|---|---|---|---|---|---|---|---|
| B1.1 | Sauter/Kern CP 100-3P2, Single-Point-Wägezelle, Aluminium, 100 kg, Klasse C3 | 2 | Kern & Sohn | [Link](https://www.kern-sohn.com/shop/en/products/measuring-technology-components/measuring-cells/cp-100-3p2/) | 2 × 81,00 netto = 2 × 96,39 brutto = 192,78 | „Available on stock“, Versand nicht angegeben | ja, zwei Personenwaagen (siehe unten) |
| B1.2 | HX711 24-bit A/D-Wandler | 2 | BerryBase | [Link](https://www.berrybase.de/en/hx711-24-bit-a-d-weight-sensor) | 2 × 1,25 = 2,50 | begrenzt lieferbar | nein |
| | **Summe B1** | | | | **195,28** | | |

Kern verkauft laut Shop nur an Unternehmen und öffentliche Einrichtungen, die HNEE dürfte also bestellen können. Der Bruttopreis ist mit 19 % Mehrwertsteuer gerechnet.

Billige 100-kg-Zellen gibt es bei eBay, etwa „100KG Digital Wägezelle mit HX711“ ([Link](https://www.ebay.de/itm/233665173839)). eBay hat das automatische Abrufen der Seite verweigert, deshalb kenne ich weder Preis noch Lieferbarkeit. BerryBase hat 50-kg-Halbbrücken-Zellen für 7,20 EUR, sie waren aber ausverkauft ([Link](https://www.berrybase.de/en/load-cell-general-50kg)). Je Bock bräuchte man zwei davon.

**Ohne Kauf:** Zwei gleiche Personenwaagen, je eine unter einem Bock, liefern Masse und Schwerpunkt schon heute, nur von Hand abgelesen. Für einen ersten Versuch zur Rohdichte reicht das.

### B2 Klopfton (dynamischer E-Modul)

| Pos. | Artikel | Menge | Shop | Link | Preis | Lieferbarkeit | Ohne Kauf? |
|---|---|---|---|---|---|---|---|
| B2.1 | Behringer U-Phoria UM2, USB-Audiointerface, 48 kHz, Gitarreneingang | 1 | Thomann | [Link](https://www.thomann.de/de/behringer_u_phoria_um2.htm) | 29,00 (Versand frei ab 29 EUR) | auf Lager | teilweise, siehe unten |
| B2.2 | Piezo-Elemente Ø 35 mm, 10 Stück (als Kontaktaufnehmer am Balken) | 1 | Roboter-Bausatz | [Link](https://www.roboter-bausatz.de/p/10-stueck-piezo-element-summer-lautsprecher-buzzer-oe35mm) | 3,75 | sofort, 1–3 Tage | nein |
| B2.3 | Hubmagnet RED MAGNETICS 2560 Z, 12 V, 10 W, ziehend | 1 | Reichelt | [Link](https://www.reichelt.de/de/de/shop/produkt/zylindermagnet_2560_z_12_v_dc_10_w_zugmagnet_mit_litze-402415) | 19,70 | auf Lager, 1–2 Werktage | ja, Schlag von Hand |
| B2.4 | MOSFET-Schaltmodul 5–36 V, 15 A (schaltet den Hubmagneten) | 1 | Roboter-Bausatz | [Link](https://www.roboter-bausatz.de/p/hochleistungs-mosfet-pwm-schaltmodul-5-36v-15a-400w-dc-treiber-fuer-arduino) | 1,40 | sofort, 1–3 Tage | nein |
| | **Summe B2** | | | | **53,85** | | |

48 kHz reichen: Gefordert sind mindestens 20 kHz Abtastung, und die Grundfrequenz liegt laut Recherche bei 1 bis 2,5 m Länge zwischen etwa 820 und 2.470 Hz. Der Hubmagnet braucht 12 V; das 24-V-Netzteil aus A1 passt nicht direkt. Eine 12-V-Quelle ist nicht eingepreist.

**Ohne Kauf:** Ein erster Versuch geht mit dem Laptop allein. Viele Laptops haben eine kombinierte Kopfhörer-Mikrofon-Buchse, an die sich ein Piezo anschließen lässt; geschlagen wird von Hand. Ob die Buchse des jeweiligen Laptops einen Mikrofoneingang hat, muss man ausprobieren. Die Recherche warnt nur vor Handy-Apps, die über 2.000 Hz versagen, nicht vor Laptop-Eingängen. Das Interface lohnt sich erst, wenn der Versuch klappt.

### B3 Tracheiden-Laser (Faserwinkel)

| Pos. | Artikel | Menge | Shop | Link | Preis | Lieferbarkeit | Ohne Kauf? |
|---|---|---|---|---|---|---|---|
| B3.1 | Punktlaser rot, 650 nm, 0,4 mW, Laserklasse 1, kollimiert, 5 V, 8 × 21 mm | 1 | Picotronic | [Link](https://shop.picotronic.de/de/p/70105803) | 46,90 | sofort, 1–2 Tage | nein |
| | **Summe B3** | | | | **46,90** | | |

Die Recherche nannte 37 bis 43 EUR aus einem Suchauszug. Auf der Shopseite stehen heute 46,90 EUR. Die Kamera aus Teil A nimmt den Streufleck auf.

### B4 Metallsuche per Pulsinduktion

Als Bauanleitung passt **FoxyPI** von FoxyLab: ein Pulsinduktions-Detektor mit Arduino Nano, Schaltplan und Teileliste offen auf [Arduino Project Hub](https://projecthub.arduino.cc/FoxyLab/foxypi-arduino-nano-based-pulse-metal-detector-d92e7f) und [Hackaday](https://hackaday.io/project/167704-foxypi-arduino-nano-metal-detector). Die Teileliste dort: 1 Arduino Nano, 2 BC547, 1 Dual-Operationsverstärker, 1 IRF840, 1 BC557, 1 LM385Z-1.2. Eine Pico-Vorlage nennt die Recherche nur über eine Spiegelseite, deshalb hier der Nano-Bau. Ein Umbau auf den Pico wäre eigene Arbeit.

| Pos. | Artikel | Menge | Shop | Link | Preis | Lieferbarkeit | Ohne Kauf? |
|---|---|---|---|---|---|---|---|
| B4.1 | Nano-kompatibles Board (ATmega328P, USB-C, CH340G) | 1 | Roboter-Bausatz | [Link](https://www.roboter-bausatz.de/p/nano-mega328p-v3.0-board-usb-c-ch340g) | 5,16 | sofort, 1–3 Tage | vielleicht, falls ein Nano in der Werkstatt liegt |
| B4.2 | MOSFET IRF840, 500 V, 8 A, TO-220 | 1 | Reichelt | [Link](https://www.reichelt.de/mosfet-n-ch-500v-8a-125w-to-220ab-irf-840-p8805.html) | 1,03 | auf Lager, 1–2 Werktage | nein |
| B4.3 | Transistor BC547B | 2 | Reichelt | [Link](https://www.reichelt.de/de/de/bipolartransistor-npn-45v-0-1a-0-5w-to-92-bc-547b-p5006.html) | 2 × 0,06 = 0,12 | auf Lager, 1–2 Werktage | nein |
| B4.4 | Kupferlackdraht 0,50 mm, 100 g (44 m), CUL 100/0,50 | 1 | Reichelt | [Kategorie](https://reichelt.de/Kupferlackdraht/2/index.html?ACTION=2&GROUPID=4484&LA=3) | 8,99 (Suchauszug, Seite nicht direkt geprüft) | laut Suchauszug auf Lager | nein |
| B4.5 | BC557, LM385Z-1.2, Dual-Operationsverstärker, Widerstände, Kondensatoren, Lochrasterplatine | je 1 | – | kein Angebot gefunden | – | – | vermutlich aus Werkstattbestand |
| | **Summe B4 (nur B4.1 bis B4.4)** | | | | **15,30** | | |

Für vier Spulen, je eine pro Balkenseite, würde man den Bau viermal brauchen oder eine Umschaltung bauen. Eingepreist ist hier ein Detektor mit einer Spule für den ersten Test mit eingeschlagenen Nägeln.

### B5 Nur zur Info, nicht im Budget

- Holzfeuchte: Gann Hydromette Compact, laut der früheren Recherche 157 EUR bei Galaxus ([Link](https://www.galaxus.de/en/s4/product/gann-woodplaster-moisture-meter-hydromette-compact-hygrometers-21809197)). Heute nicht neu geprüft.
- Wärmebildkamera Topdon TC001: kein aktuelles Angebot geprüft.

### Summe Teil B

| | Summe |
|---|---|
| B1 Gewicht | 195,28 |
| B2 Klopfton | 53,85 |
| B3 Tracheiden-Laser | 46,90 |
| B4 Metallsuche | 15,30 |
| **Teil B** | **311,33 EUR** |

## Vergleich mit dem Budget von 700 EUR

| Kombination | Teil A | Teil B | Summe | Passt? |
|---|---|---|---|---|
| Pi, alle Erweiterungen | 455,73 | 311,33 | 767,06 | nein, 67,06 EUR darüber |
| Laptop, alle Erweiterungen | 320,73 | 311,33 | 632,06 | ja, 67,94 EUR Luft |
| Pi, Personenwaagen statt Wägezellen | 455,73 | 116,05 | 571,78 | ja |
| Laptop, Personenwaagen statt Wägezellen | 320,73 | 116,05 | 436,78 | ja |

In allen Summen fehlen noch Versandkosten, die ich nicht feststellen konnte (BerryBase unter 200 EUR, Reichelt, Kern, Picotronic unter 100 EUR), außerdem Holz, SD-Karte, Schrauben, Bauteile aus B4.5 und eine 12-V-Quelle für den Hubmagneten. Mit 60 bis 70 EUR Luft ist die Laptop-Variante mit allen Erweiterungen deshalb knapp.

## Vorschlag zur Reihenfolge

1. **Teil A in der Laptop-Variante.** Ohne Führung, Kamera und Laser gibt es keinen Scanner. Der Laptop spart 135 EUR. Den Pi kann man nachkaufen, wenn der Aufbau später allein laufen soll.
2. **Metallsuche (B4, 15,30 EUR).** Bei Altholz ist sie laut Recherche Vorbedingung jeder Bearbeitung und kostet am wenigsten.
3. **Klopfton (B2), zuerst ohne Kauf.** Erst mit Laptop und Piezo probieren, dann Interface und Hubmagnet für 53,85 EUR.
4. **Tracheiden-Laser (B3, 46,90 EUR).** Am besten zusammen mit dem Linienlaser bestellen, dann fällt bei Picotronic kein Versand an. Er ist an Altholz ungeprüft und deshalb ein Versuch.
5. **Wägezellen (B1) zuletzt.** Zuerst mit zwei Personenwaagen messen. Die Markenzellen für 195 EUR erst kaufen, wenn die Rohdichte gebraucht wird und Geld übrig ist.

## Offene Punkte

- Die HQ Camera ist erst ab 15.01.2027 bei Reichelt angekündigt. Die USB-Kamera für die Laptop-Variante war ebenfalls ausverkauft. Bis zur Bestellung neu prüfen.
- Arbeitsabstand: Mit dem lieferbaren 6-mm-Objektiv braucht es etwa 300 statt 250 mm. Das sollte Henri in der Skizze ändern oder ein anderes Objektiv wählen.
- Versorgung des 4,5-V-Linienlasers und 12 V für den Hubmagneten klären.
- Prüfen, ob die Dual-V-Slot-Rollen Kugellager haben.
- Alle Preise sind vom 04.12.2026 und können sich ändern.
