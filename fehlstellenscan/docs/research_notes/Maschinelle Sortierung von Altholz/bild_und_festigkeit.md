# Bildbasierte Fehlstellenerkennung + Steifigkeit/Dichte für Festigkeitsprognose (Schwerpunkt Altholz)

Hinweis zur Quellenlage: Viele Springer-/Elsevier-Volltexte waren nicht abrufbar (Paywall/403). Zahlen stammen aus
abrufbaren Volltexten (WCTE-2025-Beiträge, Lukovic et al. 2024, Masterarbeit Källstad 2025) oder aus Abstracts/
Suchauszügen; letzteres ist jeweils markiert. Keine Zahl ist ergänzt oder geschätzt.

## 1. Industrielle Mehrsensor-Sortierung: welche optischen Merkmale verbessern MOR über E_dyn hinaus?

### Takeaway
Der stärkste optische Zusatz zu E_dyn ist die lokale Faserrichtung (Tracheiden-Effekt/Laser), daraus ein lokales
MOE-Profil entlang des Bretts und der schwächste Abschnitt als Indikator. Zugewinne liegen typischerweise bei etwa
+0,1 bis +0,25 R² gegenüber E_dyn allein; Astmaße (KAR, DAB über 150-mm-Fenster) sind die klassische Alternative.
Fast alle Zahlen gelten für Bretter/Lamellen aus Frischholz, nicht für Balken.

### Cited Findings
- Olsson, Oscarsson et al. (2013, Eur. J. Wood Prod. 71:319–333): hochauflösendes Laserscanning der Faserrichtung auf
  Breit- und Schmalseiten; mit Holzbasiswerten wird daraus das lokale MOE entlang der Brettlänge berechnet
  (Biegesteifigkeit über ca. 1 m Spannweite, flachkant). Konkrete R²-Werte im Volltext nicht abrufbar. —
  [Springer](https://link.springer.com/doi/10.1007/s00107-013-0684-5)
- Nachfolgestudie (Annals of Forest Science 2018, Fichte, Douglasie, Eiche): mit dynamischem axialem MOE R² = 0,58
  (Fichte), 0,47 (Douglasie), 0,22 (schmale Eichenbretter); ein Indikator auf Basis der Faserrichtung ergab für alle
  drei Arten gute Biegefestigkeitsprognosen; Scannen aller vier Seiten genauer als nur die zwei Breitseiten; für
  Eiche kombiniertes Modell R² = 0,59 für MOR (Werte aus Suchauszügen, Volltext nicht abrufbar). —
  [Ann. For. Sci. 2018](https://annforsci.biomedcentral.com/articles/10.1007/s13595-018-0781-z)
- Briggert, Olsson, Oscarsson (2020, Materials and Structures), Zugfestigkeit Fichte, 967 Bretter, Laserscanning +
  dynamische Anregung: r² = 0,64 bzw. 0,65–0,66 zwischen faserbasiertem IP und Zugfestigkeit (Suchauszug). —
  [Springer PDF](https://link.springer.com/content/pdf/10.1617/s11527-020-01460-5.pdf)
- Buche, 407 Bretter, Faserwinkel auf allen vier Seiten (Tracheiden-Effekt); Indikator = 150-mm-Abschnitt mit größter
  mittlerer Faserabweichung (SOG3D,150,max): r² = 0,47–0,61 für Zugfestigkeit; zusammen mit MOEdyn bis r² = 0,72
  (Abstract). — [TU Delft Repository](https://repository.tudelft.nl/record/uuid:2472b368-9ce7-4239-9374-028673388410)
- Buche, bildbasierte lokale Faserrichtung zur Festigkeitsprognose (ETH). —
  [ETH Research Collection](https://www.research-collection.ethz.ch/entities/publication/7bd6f746-e685-45b6-be7d-6d00a53250b2)
- FE-Ansatz: elementweise lokale Faserrichtungen aus Laserscans im FE-Modell, maximale Spannung gegen gemessene
  Zugfestigkeit (2023). — [TU Delft](https://repository.tudelft.nl/record/uuid:d2e3c6c3-ddc5-4c93-a5ce-2768a26f7d72)
- Astparameter (Definitionen): KAR = Astfläche/Querschnittsfläche; Knot Diameter Ratio = Astdurchmesser/Brettbreite;
  DEB = max(Σ a_i / (2·Breite)) je Einzelast; DAB = max(Σ a_i,Fenster / (2·Breite)) im gleitenden Fenster über mehrere
  Äste, Fenster 150 mm. — [Källstad 2025, LiU, Kap. 2.2](https://www.diva-portal.org/smash/get/diva2:1968635/FULLTEXT01.pdf)
- MiCROTEC GoldenEye analysiert alle vier Seiten mit Kameras und Sensoren und sagt den MOR für jede Stelle des Bretts
  vorher; das Minimum definiert den kritischen Querschnitt (Weakest-Section-Prinzip). — [Källstad 2025](https://www.diva-portal.org/smash/get/diva2:1968635/FULLTEXT01.pdf)
- Maschinensortiersysteme werden über IP-Funktionen eingerichtet, die mit großen Datensätzen (üblich > 1000 Bretter)
  validiert werden müssen; CT wird derzeit nicht zur Festigkeitssortierung eingesetzt. — [Källstad 2025 nach
  Ridley-Ellis et al.](https://www.diva-portal.org/smash/get/diva2:1968635/FULLTEXT01.pdf)
- CT-Literatur (zitiert bei Källstad): Johansson, Berglund, Skog – 59 Fichtenstämme, PLS, CT-Merkmale (Kernholz, Dichte,
  Äste) R² 0,55–0,72 für MOR bei 45×95/45×120, nur 0,24 bei 45×145 (Risse nicht im Modell). Miglioranza – 280 Kiefer-,
  238 Fichtenbretter, R² 0,47–0,59 (MOE/MOR), 0,52–0,57 MOR aus simulierten CT-Brettern. —
  [Källstad 2025, Kap. 2.5](https://www.diva-portal.org/smash/get/diva2:1968635/FULLTEXT01.pdf)

### Inferences
- Für Einzelfotos ohne Laser ist die Faserrichtung schwer messbar; die YOLO-Erkennung liefert eher Astmaße (KAR/DAB),
  also den älteren, schwächeren Merkmalstyp. Mehrwert über E_dyn ist dann eher im Bereich weniger R²-Punkte zu erwarten.
- Rissbefund ist relevant: Johansson et al. führen den Einbruch auf R² 0,24 auf nicht modellierte Risse zurück.

### Gaps
- Exakte R²-Werte von Olsson et al. 2013 (E_dyn allein vs. lokales MOE-IP) nicht verifiziert (Paywall).
- Keine Herstellerangaben (WoodEye, LuxScan/Weinig, GoldenEye) mit R² gefunden.

## 2. Deep Learning / ML für Festigkeit aus Bildern oder Scans (2018–2026)

### Takeaway
Es gibt wenige, meist große Industriedatensätze; die Labels kommen oft vom Sortiergerät statt aus Bruchversuchen.
Ende-zu-Ende-CNNs erreichen dort hohe R², bilden aber nur die Maschine nach. Bei kleinen Laborserien funktionieren
einfache Modelle besser.

### Cited Findings
- Lukovic et al. (2024, J. R. Soc. Interface 21:20230492, Empa/ETH): ca. 15 104 Farbbilder (zusammengesetzte Seitenansichten
  von Fichtenlamellen, bis 5,5 m), Labels vom GoldenEye (MOE, MOEdyn, MOR), nicht aus Bruchversuchen; ResNet50 (BiT,
  ImageNet-21k), lineare Ausgabe; Test-R² ≈ 0,91 im Mittel der drei Größen; Baseline 5-Schicht-CNN 0,84; ohne Augmentierung
  0,88; SVR, ElasticNet, Random Forest, XGBoost auf den Merkmalen nicht besser als linear. Keine Saliency-Analyse; die
  Rolle der Faserrichtung ist Interpretation der Autoren. Genauigkeit ist durch das Sortiergerät gedeckelt. —
  [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC11023017/)
- Abweichende Kennzahl in Sekundärzitaten: "R² 0,83 Biegefestigkeit, 0,93 globales MOE" (Suchauszug); der Volltext
  nennt 0,902 MOR (Validierung) und ≈0,91 Test im Mittel. — [Royal Society](https://royalsocietypublishing.org/doi/10.1098/rsif.2023.0492)
- ConvLSTM/1D-CNN auf optischen Scan-Intensitätsfolgen (2024, Constr. Build. Mater.): schätzt Markröhrenlage und
  Jahrringbreite; mit 409 Fichtenbrettern getestet, ob die Jahrringbreite die Biegefestigkeitsprognose verbessert –
  in bestimmten Situationen nützlich (Abstract). —
  [ScienceDirect](https://www.sciencedirect.com/science/article/pii/S0950061824039977), [DiVA](https://www.diva-portal.org/smash/get/diva2:1914538/FULLTEXT01.pdf)
- Källstad (2025, MSc LiU, mit MiCROTEC): CT-Log-Daten → MOR der Bretter (Label: GoldenEye-Vorhersage), ca. 4 000–6 800
  Bretter je Datensatz; FCNN R² 0,545/0,630 (Kiefer A/B), 1D-CNN 0,267/0,051, Kombination FCNN+1D-CNN 0,653/0,712;
  Fichte 0,31–0,39; Transformer schwach; Transfer zwischen Datensätzen fällt teils auf R² 0,21. —
  [DiVA](https://www.diva-portal.org/smash/get/diva2:1968635/FULLTEXT01.pdf)
- Ein Preprint beschreibt ein Multi-View-CNN für Eiche, das Graustufenbilder und Faserrichtungskarten aller vier
  Seiten nutzt, ein Festigkeitsprofil entlang der Länge ausgibt und per Weakest-Link zur Zugfestigkeit aggregiert
  (nur Suchauszug, Quelle und Ergebnis nicht verifiziert). — [Suchtreffer, ohne verifizierte URL; siehe Gaps]

### Inferences
- Für ein Studierendenprojekt mit wenigen Dutzend geprüften Balken ist Ende-zu-Ende-DL auf die Festigkeit nicht
  belastbar; Lukovic brauchte ~15 000 Bilder mit Maschinenlabels.
- Die physikalische Struktur "Profil entlang der Länge → Minimum" (GoldenEye, Multi-View-CNN) lässt sich mit
  YOLO-Masken + handgemachten Merkmalen nachbauen.

### Gaps
- Multi-View-CNN-Preprint (Eiche) nicht gefunden; keine Zahlen.
- Keine ML-Studie mit Bruchversuchs-Labels an Bauholz-Balken (statt Brettern) gefunden.

## 3. Altholz: Erkennung von Nägeln, Löchern, Zapfenlöchern, Schäden und Kombination mit Sortierung

### Takeaway
Altholz-Studien sind klein (19–45 Balken bzw. einige hundert Latten) und kombinieren E_dyn aus Längsschwingung mit
visuell von Hand gemessenen Ast- und Faserparametern. Automatische Bilderkennung von Löchern/Nägeln mit
Festigkeitsprognose ist kaum publiziert; vorhandene Digitalisierungsprojekte zielen auf Geometrie und Wiederverwendung,
nicht auf Festigkeit.

### Cited Findings
- Llana, Turk, Osuna-Sequera, Íñiguez-González (WCTE 2025, "Recovered timber grading system"):
  - Eiche, 30 Stück 135×150 mm, 3 m, ~200 Jahre (InFutUReWood): MOR = f(E_dyn) R² 51 %; + Breitseiten-Astverhältnis
    (fkr) R² 54 %; MOE 65 % → 69 %.
  - Fichte, 19 Stück 95×145 mm, 2,6 m, 71 Jahre (RECOWERS): MOR R² 72 % nur mit E_dyn; visuelle Parameter nicht signifikant.
  - Salzmann-Kiefer, 45 Stück 150×200 mm, 5,4 m, 240 Jahre: MOR 54 % → 59 % mit Schmalseiten-Astverhältnis (ekr) und
    Faserneigung; MOE 59 % → 68 %.
  - Geräte: MTG, STIG, PLG (Längsschwingung, E_dyn = ρ·v²); visuelle Parameter nach EN 1309-3 (max. Astdurchmesser Breit-
    und Schmalseite, Faserneigung, Risse, Baumkante, Verformung, Befall). MOE bei Altholz ähnlich wie neu, MOR meist niedriger.
  - Wiederverwendungsaspekte: Länge (faule Auflagerenden), unregelmäßiger Querschnitt (beeinflusst auch NDT-Schätzung),
    Verdrehung, Metall (alte, rostige, abgebrochene Nägel kaum entfernbar), Schutzmittel.
  - TiReX (ab 2024, SINTEF u. a.): ca. 800 Altholzproben aus NO, PL, SI, ES als Datenbasis für eine europäische Norm.
  — [WCTE 2025, DOI 10.52202/080513-0424](https://www.proceedings.com/content/080/080513-0424open.pdf)
- Böhm, Jubair, Kovryga, van de Kuilen (WCTE 2025): 54 Sparren aus 10 Rückbaustellen (Süddeutschland, Baujahr 1956–2001),
  zu 447 Latten/Brettern aufgetrennt; Befestigungslöcher in 8 Zonen à 50 mm über die mittleren 400 mm erfasst, < 2 mm
  ignoriert, Gruppe 1 (2 bis < 5 mm) zonenweise gezählt, Gruppe 2 (≥ 5 mm) mit exakter Lage. 44 Latten, 69,3 m: 765 Löcher
  der Gruppe 1 (11,0/m) und 43 der Gruppe 2 (0,6/m); Latten aus der oberen Sparrenlage (Dachschalung genagelt) viel
  stärker betroffen. Flachkant-Biegung (22 Proben): MOR 44 N/mm² (COV 34 %), 82 % Bruch an Ästen, 9 % Löcher zusammen
  mit Ästen; Hochkant 41 N/mm² (COV 31 %). Eine Latte mit Löchern in der Zugzone brach bei 19 N/mm², andere mit
  Lochversagen lagen über dem Mittel. Fazit: Äste bleiben Hauptkriterium, Löcher müssen zusätzlich in die Norm. —
  [TU Delft Repository](https://repository.tudelft.nl/file/File_99191e3f-805d-42f7-b3be-3e1dfcb42420?preview=1)
- Scharpenack, Kovryga, van de Kuilen (2026, Wood Mater. Sci. Eng.): visuelle Sortierung von Fichtenlatten aus
  Altsparren; neues Kriterium SRC für das Zusammenwirken von natürlichen Merkmalen und Befestigungslöchern; Lochhaufen
  senken die Festigkeit in S10, große Löcher in S13; Vorschlag Klasse W10+; S10+S13 = 57 % Ausbeute (Abstract). —
  [TU Delft](https://repository.tudelft.nl/record/uuid:cd6a929a-2933-4f7a-a072-fd046fe16b06)
- Aloisio, De Santis u. a. (2025, Engineering Structures 332B:119218): visuelles Klassifikationsmodell für Altholzbalken
  nach der Geometrie künstlicher Löcher (Dübel, Schrauben); Merkmal = Summe der Lochdurchmesser in zwei Balkenbereichen;
  ein einfaches Bedingungsmodell erreicht in der binären Klassifikation eine ähnliche Leistung wie ML (Abstract,
  Zahlen nicht abrufbar). — [univaq](https://ricerca.univaq.it/handle/11697/277966),
  [ScienceDirect](https://www.sciencedirect.com/science/article/pii/S0141029624017802)
- Australische Arbeit (UTS, Crews-Umfeld): Lage eines Lochs oder einer Kantenkerbe kann so wichtig sein wie seine Größe
  (Suchauszug). — [UTS](https://opus.lib.uts.edu.au/bitstream/10453/11172/1/2008008294OK.pdf)
- Yen, Svilans (WCTE 2025, Royal Danish Academy): Lidar-/Laserscan von Altholzbalken, Ebenensegmentierung (Open3D) →
  automatische Erkennung vorhandener Verbindungen/Ausschnitte, Datenbank für Zuordnung zu neuem Entwurf, robotische
  Bearbeitung; keine Festigkeitsschätzung. Verweist auf Arbeit, die Steifigkeit aus Scans über Faserorientierung aus
  Dichtegradienten (Altholz aus Scheunen) modelliert. — [WCTE 2025, DOI 10.52202/080513-0428](https://www.proceedings.com/content/080/080513-0428open.pdf)
- CT-Scanning für Altholzelemente (LTU, Methode und Rechenmodell-Rahmen, Springer-Kapitel). —
  [DiVA LTU](https://ltu.diva-portal.org/smash/get/diva2:1925761/FULLTEXT01.pdf), [Springer](https://link.springer.com/chapter/10.1007/978-3-031-69626-8_107)
- Fertige KI-Bildsysteme (Finscan) erkennen Nägel nicht von Haus aus, die Erkennung müsste eigens programmiert werden
  (Constr. Build. Mater. 416 (2024) 135096, Suchauszug). — [PDF](https://www.shareyourgreendesign.com/wp-content/uploads/2024/02/text-5.pdf)
- Weitere Projekte: Embraced Wood (Schwingungsmessung + Scan, QR-Code je Stück, digitales Lager) —
  [ResearchGate](https://www.researchgate.net/publication/377934398_Embraced_Wood_Circular_construction_method_for_composite_long-span_beams_from_unprocessed_reclaimed_timber_fibers_and_clay);
  InnoRenew 2025: Sichtprüfung, 3D-Scan als digitaler Zwilling, Nägel von Hand entfernt —
  [InnoRenew 2025](https://www.hippocampus.si/ISBN/978-961-293-509-2/files/basic-html/page13.html).
- Neue Zugfestigkeitsstudie an Fichtenbrettern aus Altholz mit visueller und maschineller Sortierung (Eur. J. Wood Prod.
  2026) existiert, Inhalt nicht abrufbar. — [Springer](https://link.springer.com/article/10.1007/s00107-026-02431-3)

### Inferences
- Für Altholz bringt das Astmaß zu E_dyn je nach Charge 0 bis +5 Prozentpunkte R² (Llana 2025); der Zugewinn ist
  kleiner als bei Frischholz-Faserwinkel-Modellen und datensatzabhängig.
- Lochzählung in 50-mm-Zonen (Böhm) und Lochsumme je Bereich (Aloisio) sind direkt aus YOLO-Masken berechenbar.
- Lage zur Zugzone entscheidet (Böhm: 19 N/mm² bei Löchern in der Zugzone).

### Gaps
- Keine Studie gefunden, die automatische Bilderkennung (CNN/YOLO) von Altholzfehlern direkt mit Bruchversuchen und
  E_dyn zu einem Festigkeitsmodell verbindet.
- Keine Studie mit Metalldetektor + Festigkeitsmodell gefunden.
- Zahlen zu Aloisio et al. 2025 und der Eur.-J.-Wood-Prod.-Studie 2026 fehlen (Paywall).

## 4. Von 2D-Erkennungen auf vier Seiten zu abschnittsweisen Merkmalen entlang des Balkens

### Takeaway
Etabliert sind gleitende Fenster (meist 150 mm) entlang der Länge, Summen über alle vier Seiten, und der Indikator des
schwächsten Abschnitts (Minimum des lokalen MOE/MOR bzw. Maximum von KAR/Faserabweichung).

### Cited Findings
- DAB: Summe der Astdurchmesser aller vier Seiten in 150-mm-Fenster, normiert auf 2× Brettbreite, Maximum über die
  Länge. — [Källstad 2025](https://www.diva-portal.org/smash/get/diva2:1968635/FULLTEXT01.pdf)
- SOG3D,150,max: 150-mm-Abschnitt mit größter mittlerer Faserabweichung über vier Seiten. —
  [TU Delft](https://repository.tudelft.nl/record/uuid:2472b368-9ce7-4239-9374-028673388410)
- Lokales MOE-Profil aus Faserwinkel und Integration über die Spannweite (Olsson et al. 2013). —
  [Springer](https://link.springer.com/doi/10.1007/s00107-013-0684-5)
- GoldenEye: MOR-Vorhersage für jede Stelle, Minimum = kritischer Querschnitt. —
  [Källstad 2025](https://www.diva-portal.org/smash/get/diva2:1968635/FULLTEXT01.pdf)
- Löcher: Zonen à 50 mm über mittlere 400 mm, Lage großer Löcher exakt; Löcher erscheinen auf gegenüberliegenden oder
  benachbarten Seiten (gleiches Loch nicht doppelt zählen). — [Böhm et al. 2025](https://repository.tudelft.nl/file/File_99191e3f-805d-42f7-b3be-3e1dfcb42420?preview=1)
- Lochsumme in zwei Balkenbereichen (Aloisio et al. 2025). — [univaq](https://ricerca.univaq.it/handle/11697/277966)

### Inferences
- Für das Projekt naheliegend: Masken der vier Seiten auf eine gemeinsame Längsachse abbilden (Maßstab), je 150-mm-Fenster
  Ast-Flächenanteil, Riss-Länge, Lochzahl/-fläche, Restquerschnitt (Ausschnitte/Zapfenlöcher) berechnen; Merkmale
  einmal als Maximum über die ganze Länge, einmal nur im Bereich des maximalen Moments (bei 4-Punkt-Biegung nach EN 408
  das mittlere Drittel) und mit Gewicht für die Zugseite.

### Gaps
- Keine publizierte Methode gefunden, die Fotos (statt Laser/Scanner) von vier Seiten zu einem 3D-Astmodell oder KAR
  im Querschnitt zusammenführt.

## 5. Modellwahl für kleine Datensätze

### Takeaway
Bei Dutzenden bis wenigen hundert geprüften Stücken arbeitet die Literatur mit linearer bzw. multipler Regression oder
PLS auf wenigen physikalisch begründeten Merkmalen (E_dyn, Dichte, max. Astmaß, Faserneigung) und Kreuzvalidierung.

### Cited Findings
- Alle Altholzmodelle bei Llana et al. sind lineare Regressionen mit 1–3 Variablen (19–45 Proben). —
  [WCTE 2025](https://www.proceedings.com/content/080/080513-0424open.pdf)
- Kleine CT-Studien (59 Stämme; 280/238 Bretter) nutzen PLS/Lineare Regression bzw. kleine ANN mit Kreuzvalidierung. —
  [Källstad 2025](https://www.diva-portal.org/smash/get/diva2:1968635/FULLTEXT01.pdf)
- Selbst bei 15 000 Bildern war ein linearer Kopf besser als Random Forest/XGBoost/SVR auf CNN-Merkmalen. —
  [Lukovic et al. 2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC11023017/)
- Einfaches Bedingungsmodell (Lochsumme) so gut wie ML bei Altholz-Klassifikation. —
  [univaq](https://ricerca.univaq.it/handle/11697/277966)
- Modelle übertragen sich schlecht zwischen Chargen (Källstad: Training Kiefer A → Test B R² 0,21); Vorsortierung im
  Originalbau verzerrt Modelle für Altholz (Llana). — [Källstad](https://www.diva-portal.org/smash/get/diva2:1968635/FULLTEXT01.pdf), [Llana](https://www.proceedings.com/content/080/080513-0424open.pdf)

### Inferences
- Empfehlung: YOLO nur für Erkennung, daraus 3–6 Merkmale je Balken, dann MOR ~ E_dyn + Dichte + 1–2 Bildmerkmale,
  Leave-one-out- oder gruppierte Kreuzvalidierung (nach Herkunftsbau), Zugewinn gegen das reine E_dyn-Modell berichten.

### Gaps
- Keine Studie mit direktem Vergleich "physikalische Merkmale + Regression" gegen Ende-zu-Ende-DL bei < 100 Balken gefunden.
