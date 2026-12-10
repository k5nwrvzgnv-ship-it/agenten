# Günstige Sensorik für den Scanner

Frage: Welche billigen Teile werden mit Eigenbau und Software zu Sensoren, die sonst viel kosten? Die Langfassung mit allen Belegen steht in docs/reports/Günstige Sensorik für den Scanner.md.

## Das Wichtigste

- **Ausbaustufe 2 kann mehr, ohne Neukauf.** Die Kameras nehmen auch beim Schieben Laserbilder auf. Dann gibt es alle 2 bis 3 mm einen Querschnitt statt alle 19 cm. Daraus folgen Kubatur, Baumkante und Krümmung. Die überlappenden Fotos prüfen das Messrad auf Schlupf.
- **Metall ist bei Altholz Pflicht.** Pulsinduktions-Spulen an jeder Balkenseite finden einen 25-mm-Nagel laut Hersteller noch in 90 mm Tiefe, also bis zur Balkenmitte. Die frühere Absage galt nur für einen großen Rahmen um den Balken.
- **Waage und Klopfton bringen die Industriegrößen.** Rohdichte und dynamischer E-Modul sind das, wonach Sortiermaschinen sortieren. Gewogen wird auf einem eigenen, ebenen Platz neben der Bahn. In der gekippten Station verfälscht die Reibung am Anschlag das Gewicht um bis zu 7 %.
- **Tracheiden-Laser ist billig, aber an Altholz ungeprüft.** Ein Punktlaser für rund 40 EUR misst an Nadel-Neuholz den Faserwinkel auf 1 bis 5°. Ob das auf vergrautem oder gestrichenem Holz geht, weiß niemand.
- **Teure Technik leihen statt bauen.** Holzschutzmittel erkennt man erst mit NIR über 1100 nm oder XRF. Röntgen ist genehmigungspflichtig und geht nur als externe Referenzmessung.

## Was wann kommt

| Stufe | Was | Liefert | Teile ca. EUR |
|---|---|---|---|
| Stufe 2 | Laserbilder beim Schieben, Fotoabgleich, Marke an der Stirn | Kubatur, Baumkante, Krümmung, Verdrehung | fast 0 |
| E1, zuerst | Pulsinduktions-Spulen in der Bahn | verdeckte Nägel, Schrauben, Bolzen | 50–150 |
| E1, zuerst | Wiegeplatz mit 2 Wägezellen, Hubmagnet und Mikrofon, Feuchte-Handgerät | Masse, Schwerpunkt, Rohdichte, E-Modul | 350–550 |
| E2, Versuch | Tracheiden-Punktlaser | Faserwinkel, Äste | 40–200 |
| E2, Versuch | Wärmebildkamera TC001 mit Halogenstrahler | feine Risse nahe der Oberfläche | 230–280 |
| E2, Versuch | UV-Licht, Polfilter, Spektralsensor | Anstrich, Robinie, Harz, Farbreferenz | je unter 75 |
| E3, knacken | Hyperspektral-Zeile im Messradtakt, Mikrowelle | Holzart, Bläue; Faserwinkel, Feuchte | 150–550 |
| extern | NIR über 1100 nm, XRF, Röntgen | Holzschutzmittel, innere Dichte | Leihe |

**Nicht verfolgen:** eigenes Röntgen, LIBS, Geruchssensoren, Event- und Polarisationskameras, Ultraschall durch den ganzen Balken, Impedanztomografie.

## Nächste Schritte

1. Prüfen, ob die Pi-Kamera im Laser-Videomodus 30 bis 50 Bilder je Sekunde schafft. Davon hängen die dichten Querschnitte ab.
2. Eine Metallspule an einem Balken mit eingeschlagenen Nägeln bekannter Tiefe testen.
3. Wiegeplatz mit zwei Wägezellen bauen, Klopfton am selben Platz.
4. Tracheiden-Laser an fünf Altholz-Oberflächen probieren. Weiter nur, wenn der Fehler auf sägerauem Nadelholz unter 4° bleibt.

## Grenzen

Viele Preise sind geschätzt. Kein Sensor ist an Altholz in einem Durchschub-Aufbau erprobt. Offen ist, ob die Erweiterungen ins Exposé gehören oder Ausblick bleiben.
