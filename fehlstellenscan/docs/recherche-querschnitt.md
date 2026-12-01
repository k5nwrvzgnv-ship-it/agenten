# Aufnahme des Querschnitts (Stirnseite, Hirnholz): Was bringt sie?

Stand 01.12.2026, Recherche von Claude (Opus) für Jan. Ergänzt docs/recherche-normfrage-ast.md (Normwerte) und
docs/reports/Scanaufbau mit vier Kameras.md (Aufbau ohne Stirnseiten). Kennzeichnung wie dort: **[belegt]** mit
Quelle, **[Suchauszug]** (nur Zusammenfassung einer Suche, Volltext nicht gelesen), **[Rechnung]**, **[Bewertung]**
(Urteil von Claude), **[Fachwissen]** (Lehrbuchwissen von Claude, nicht nachgeschlagen). Nicht gegengeprüft in
frischem Kontext. DIN-4074-1-Text nicht gelesen, Normwerte aus der KVH-Vereinbarung 03/2026 [Q1].

## Frage
Lohnt es sich, je Balken zusätzlich den Querschnitt (beide Stirnseiten) zu fotografieren, und was fehlt dem
Datensatz ohne diese Bilder?

## Kurzantwort
- **Ja, es lohnt sich, aber nicht für die Fehlstellen-Erkennung auf den Flächen, sondern für die Sortierung
  [Bewertung].** Die YOLO-Klassen (Äste, Risse, Löcher usw.) sieht man auf den vier Längsseiten. Mehrere
  Sortiermerkmale nach DIN 4074-1 bzw. KVH sieht man dagegen nur oder am besten am Querschnitt: Jahrringbreite,
  Lage der Markröhre (Einschnitt), Ringschäle, Querschnittsmaß und Baumkante im Profil, dazu die Holzart.
  Ohne sie ist der Datensatz für Ziel 2 (Altholz-Sortierhilfe, TU-Bewerbung) nicht vollständig.
- **Aufwand klein [Bewertung]:** zwei Fotos je Balken mit Maßstab, etwa eine Minute. Bei Altholz ist die
  Stirnseite aber oft verschmutzt, angegraut, bemalt oder durch Zapfen gestört. Dann sind die Jahrringe erst nach
  frischem Kappschnitt oder Anschleifen lesbar. Das ist die eigentliche Hürde, nicht die Kamera.
- **Grenze:** Zwei Querschnitte liegen an den Enden. Risse und Feuchte sind dort nicht typisch für den Balken
  (die KVH-Vereinbarung misst Feuchte und Maße deshalb 50 cm vom Hirnholzende entfernt [Q1]). Was zwischen den
  Enden passiert, zeigen nur die Längsseiten.
- **Zusatznutzen für später:** Die Markröhrenlage aus den Stirnseiten ist die Grundwahrheit, mit der man ein Modell
  lehren kann, sie aus den vier Längsseiten zu schätzen. So arbeiten die Industrie (MiCROTEC) und die Forschung
  in Växjö [Q4, Q5].

## Was der Querschnitt zeigt, Merkmal für Merkmal

| Merkmal | Am Querschnitt | Auf den Längsseiten | Wozu | Kennz. |
|---|---|---|---|---|
| Jahrringbreite | direkt messbar, Strecke rechtwinklig zu den Ringen, 25 mm um die Markröhre bleiben außer Betracht, Mittelwert | nur indirekt (Ringabstände auf der Fläche, Modell nötig [Q5]) | Sortiermerkmal: S10 bis 6 mm, Douglasie bis 8 mm [Q1]; S13 bis 4 mm laut Lehrbuch [Q2]. Engere Ringe, höhere Dichte und Steifigkeit bei Fichte [Q8] | belegt |
| Markröhre, Einschnitt | Lage direkt sichtbar (herzhaltig, herzgetrennt, herzfrei) | nur wenn sie an einer Fläche austritt (Klasse 7 marrow) | KVH verlangt einen Einschnitt, bei dem die Markröhre eines ideal gewachsenen Stamms bei zweistieligem Einschnitt durchschnitten wird (herzgetrennt) [Q1]; S13 ohne Markröhre [Q2]. Herzhaltige Balken reißen stärker (Kernrisse) [Q9] | belegt |
| Ringschäle, Blitzrisse | Ringschäle als Riss entlang eines Jahrrings gut sichtbar | kaum | KVH: nicht zulässig [Q1] | belegt / Fachwissen (Sichtbarkeit) |
| Querschnittsmaß, Maßhaltigkeit, Rechtwinkligkeit | mit Maßstab im Bild direkt | nur Breite der jeweiligen Seite | KVH ±1 mm bis 10 cm, ±1,5 mm bis 30 cm [Q1]; ein Messwert, kein Platzhalter (B501 trägt 230 mm als Platzhalter, STATUS.md) | belegt |
| Baumkante | Profil der Fehlkante direkt | als Fläche, aber ohne Tiefe | KVH ≤ 10 % der kleineren Querschnittsseite [Q1] | belegt |
| Holzart | beste Schnittebene für die Bestimmung | schlechter | Grenzwerte hängen an der Holzart (Douglasie 8 mm) [Q1]; CNN-Bestimmung am Querschnitt 96 % gegen 79 bis 88 % an Radial- und Tangentialschnitt (eine kleine Studie, drei Arten) [Q6]; im Feld deutlich schlechter (97 % Labor, 72 % Praxis) [Q6] | Suchauszug |
| Druckholz | exzentrische Ringe, breites dunkles Spätholz | als Streifen an der Oberfläche | KVH misst an der Oberfläche, V ≤ 2/5 [Q1]; am Querschnitt leichter zu erkennen | belegt (Grenze) / Fachwissen (Sichtbarkeit) |
| Risstiefe | nur am Ende, dort nicht typisch | Riss sichtbar, Tiefe nicht | KVH misst die Tiefe mit Fühlerlehre (0,1 mm) an drei Stellen längs des Risses [Q1], nicht an der Stirnseite | belegt |
| Fäule, Insektenfraß im Inneren | am Ende sichtbar, falls es bis dorthin reicht | nur an der Oberfläche | innere Fäule sieht keine Kamera auf den Flächen (docs/recherche-hardware-training.md) | Bewertung |
| Kern- und Splintholz | Farbgrenze bei Kiefer, Lärche, Douglasie | teils | Dauerhaftigkeit, Holzschutz | Fachwissen |

## Was andere damit machen

- **Markröhre aus Stirnseitenfotos:** Gelöst, auch mit YOLO. Marichal u. a. (2024) erkennen die Markröhre mit
  YOLOv8n auf 582 Querschnittsbildern (Kiefer, Douglasie, Tanne, eine Laubholzart, teils iPhone 6S im Labor), mittlerer
  Fehler 0,33 % des Scheibenradius, 3 Ausfälle; Daten und Code offen [Q3] **[belegt]**. Decelle u. a. schätzen sie auf
  Fotos von Stammenden im Sägewerk ohne vorherige Segmentierung [Q7] **[Suchauszug]**.
- **Markröhre aus den Längsseiten:** Habite, Olsson u. a. (Linnaeus-Universität, mit MiCROTEC) schätzen Markröhre und
  Jahrringbreite aus Scans der vier Brettseiten. Älteres Verfahren an 104 Brettern: Median-Abweichung 3,9 und 5,4 mm
  gegen von Hand bestimmte Lage [Q5] **[Suchauszug]**. Ein MiCROTEC-Patent erzeugt die Trainingsdaten dafür aus
  virtuellen Stämmen, deren Jahrringprofile auf 390 echten Stammquerschnitten beruhen [Q4] **[belegt, Patent teilweise
  gelesen]**. Heißt: Auch die Industrie braucht Querschnitte als Referenz.
- **Festigkeitsmodelle:** 3D-FE-Modelle von Brettern brauchen Astlage und Markröhrenlage als Eingabe; die genaue Lage
  der Markröhre ist wichtig, sonst stimmen die Faserabweichungen um die Äste großflächig nicht [Q10]
  **[Suchauszug]**. Ein Modell, das aus Ästen auf vier Seiten auf den Ast im Inneren schließen soll, braucht also die
  Markröhre.
- **Altholz:** Aus Ringfrequenz und Dichte wurde in einer Arbeit (Northumbria) ein vor Ort nutzbares Modell für E-Modul
  und Sortierklasse entwickelt, unabhängig von der Holzart [Q9] **[Suchauszug]**. FPL-Berichte nennen Anstrich,
  innere Fäule und Kernrisse um die Markröhre als typische Probleme bei Altholz [Q9] **[Suchauszug]**.
- **Wiedererkennung:** Das Jahrringbild der Stirnseite funktioniert als Fingerabdruck eines Stamms [Q11]
  **[Suchauszug]**. Für uns kaum nötig (Balken-ID per Kurzbefehl), aber eine Prüfung, ob Fotos dem richtigen Balken
  zugeordnet sind **[Bewertung]**.

## Bewertung für unser Projekt

1. **Ziel 1, YOLO auf den Flächen:** geringer direkter Nutzen. Mittelbar hilft die Markröhrenlage beim Labeln
   (Riss läuft zur Markröhre, also Schwindriss; runder kleiner Ast nahe der Markröhre) und erklärt Fehler des Modells
   **[Bewertung]**.
2. **Ziel 2, Altholz-Sortierhilfe:** hoher Nutzen. Ohne Querschnitt fehlen Jahrringbreite, Einschnitt, Ringschäle und
   die Holzart, also Merkmale, die die Klasse S7/S10/S13 mitbestimmen. Mit den Flächen allein kann der Scanner nur
   Teile der Sortierung liefern **[Bewertung]**.
3. **Ziel 3, BSH vor dem Kappen:** In einer Kappanlage ist die Stirnseite der Lamelle im Lauf nicht zugänglich;
   die Industrie schätzt die Markröhre deshalb aus den Seiten [Q4]. Für das Training eines solchen Schätzers sind
   unsere Querschnittsbilder aber genau die Labels **[Bewertung]**.
4. **Felix' Streifenbild und die 3D-Galerie:** Das zweite Querschnittsmaß kommt dann aus dem Bild statt als
   Platzhalter. Die Stirnseiten in der Galerie (jetzt grau) könnten das Foto zeigen **[Bewertung]**.

## Vorschlag zur Aufnahme (nicht entschieden)

- Je Balken beide Stirnseiten (A und B, in derselben Richtung wie die Seitennummern), Kamera rechtwinklig, Lineal oder
  Marker in der Schnittebene, diffuses Licht. Die LED-Box passt nur bei kleinen Querschnitten; sonst Handy mit
  Halter auf festen Abstand **[Bewertung]**.
- Oberfläche: Bei Altholz zuerst prüfen, ob die Ringe lesbar sind. Wenn nicht, wenige Zentimeter frisch kappen oder mit
  Körnung 80 bis 120 anschleifen; Anfeuchten hebt den Kontrast **[Fachwissen]**. Kappen kostet Länge und ist Felix'
  Entscheidung (Eigentümer der Balken).
- Labels je Stirnseite, wenige und einfach: Markröhre (Punkt, auch außerhalb des Querschnitts als Schätzung),
  Umriss (Polygon, daraus Maße und Baumkante), Risse (Linie), Messstrecke Jahrringbreite (zwei Punkte, Anzahl
  Ringe), Holzart, Druckholz ja/nein, Kern/Splint. Markröhre und Ringe könnten später vorgelabelt werden ([Q3], Code offen).
- Kontrolle von Hand an einigen Balken: Jahrringbreite mit Lineal nach KVH-Verfahren messen und mit dem Bild
  vergleichen (gleiches Vorgehen wie „Am Holz gemessen“ bei Ästen).
- Wenn ohnehin gekappt wird: Die Scheibe ist eine Probe für Dichte (wiegen, ausmessen) und Darr-Feuchte. Sie liegt
  aber am Ende, nicht 50 cm innen wie bei KVH [Q1] **[Bewertung]**.

## Offen
- DIN-4074-1-Text: Messvorschrift Jahrringbreite und Markröhre im Original (hier nur KVH und Lehrbuch).
- Mit Felix: Darf gekappt werden? Wie sehen die Stirnseiten seiner Balken aus (Farbe, Zapfen, Schmutz)?
- Zuständigkeit im Code: Aufnahme-App und Neurolign kennen bisher keine Stirnseite (kein Bildtyp, keine Klassen).
  Nichts gebaut.

## Quellen
- [Q1] Vereinbarung über Konstruktionsvollholz KVH, Stand März 2026, S. 2 bis 5, gelesen:
  https://www.holzbau-deutschland.de/fileadmin/user_upload/eingebundene_Downloads/2026-04-02_KVH-Vereinbarung.pdf
- [Q2] HPT, Fachkunde für Zimmerei 1, S. 22 Sortiermerkmale Nadelholz (ÖNORM DIN 4074-1), nur Suchauszug:
  https://www.hpt.at/sites/default/files/fileadmin/documents/SchulbuchPlus/165815_SBP_Fachkunde_fuer_Zimmerei_1/S._22_Sortiermerkmale_Nadelholz.pdf
- [Q3] Marichal, Passarella, Randall: Automatic Wood Pith Detector (2024), gelesen: https://arxiv.org/html/2404.01952v1,
  Code und Daten: http://github.com/hmarichal93/apd
- [Q4] Microtec AB, US 12645938 (Trainingsdatensatz aus virtuellen Stämmen), teilweise gelesen:
  https://patents.google.com/patent/US12645938; dazu US 12450711 (Markröhre aus den Brettseiten), nicht lesbar
- [Q5] Habite, Abdeljaber, Olsson, Wood Sci. Technol. 55 (2021) 461-488, Volltext gesperrt, nur Suchauszug:
  https://link.springer.com/10.1007/s00226-021-01266-w
- [Q6] Holzartenbestimmung mit CNN, Suchauszüge: https://arxiv.org/html/2404.08585v1,
  https://bioresources.cnr.ncsu.edu/?p=46829
- [Q7] Decelle u. a., Markröhre auf Stammend-Fotos, Suchauszug: https://core.ac.uk/download/362229335.pdf
- [Q8] Jahrringbreite, Dichte, E-Modul bei Fichte, Suchauszüge: https://static02.nmbu.no/mina/studier/moppgaver/2015-Granli.pdf,
  https://pub.epsilon.slu.se/id/document/1707
- [Q9] Altholz-Sortierung, Suchauszüge: https://nrl.northumbria.ac.uk/id/eprint/21436,
  https://webarchive.library.unt.edu/eot2008/20090305004538/http:/www.fpl.fs.fed.us/documnts/pdf2001/green01a.pdf
- [Q10] Lukacevic u. a., Materials & Design 2019, Suchauszug: https://www.doaj.org/article/c2dc5ec189c74255a6e419ae9f922d47
- [Q11] Schraml, Hofbauer, Uhl, Stammend-Wiedererkennung, Suchauszug:
  https://www.plus.ac.at/wp-content/uploads/2021/02/2015-01_Schraml_Hofbauer_Uhl2.pdf
