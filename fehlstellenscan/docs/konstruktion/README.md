# Konstruktion: gekippter Vierseiten-Scanner, Bauform C (Gleitleisten statt Rollen)

Stand 02.12.2026, Index C, nicht freigegeben. Grundlage: Henris Feedback vom 02.12.2026 (über Jan): Rollen sind
für krumme oder verdrehte Balken ungünstig, weil sie auf den einzelnen Rollen kippeln. Mit Gleitleisten (PTFE)
liegt der Balken auf einer festen Fläche, daraus ließe sich seine Form genau zurückrechnen. Davor Index B
(Kaufrollen, Henri 01.12.2026, in Git bis 0b03d87) und Index A (Rollenböcke, Archiv
`data/konstruktion/archiv-index-A-vor-henri.tar.gz`). Konzept Kameras, Licht, Laser, Messrad:
`docs/reports/Scanaufbau mit vier Kameras.md`. Das Modell rechnet `konstruktion/` (build123d), neu erzeugen mit

    systemd-run --user --scope -p MemoryMax=2500M .venv/bin/python -m konstruktion.bauen --pruefen

## Was gegenüber Index B anders ist

- **Keine Rollen mehr.** Der Balken gleitet auf Leisten 40 x 10: zwei unter dem Balken (quer bei y 20 bis 60
  und 140 bis 180, ein Balken ab 200 breit liegt auf beiden), eine am Anschlag (z 8 bis 48, ab 80 hoch).
  Station und Bahn haben denselben Querschnitt.
- **Station: PTFE.** Die Leisten sitzen auf Gleitholmen 40x40 (Motedis), zwei auf den Unterholmen, einer am
  Anschlagstiel, Senkschrauben M6 mit Nutenstein alle 150, Kopf 2 mm versenkt. Je Seite reichen sie von
  x 230 bis 410. Das **Kamerafenster** ±230 bleibt frei, darin sehen Unter- und Anschlagkamera ganz auf den Balken
  (Bildfeld längs 442 bzw. 338). Die Oberfläche der Leisten ist die Bezugsebene (z = 0, y = 0). Klötze, Arme und
  Kaufrollen fallen weg, die Station ist innen 10 mm kleiner (Unterholm und Anschlagstiel 50 statt 55/60 von der
  Bezugskante).
- **Ein-/Auslauf: PE-UHMW (PE 1000).** Je Segment 2000 zwei Bodenschienen und eine Anschlagschiene (zwei Kanthölzer
  übereinander) aus Kantholz 60x60, darauf durchgehende Leisten, 2 mm unter bzw. hinter der Station, Enden zur
  Station gefast. PE-UHMW statt PTFE, weil es in Förderern als Gleitleiste üblich ist, Sand und Splitter aus
  Altholz besser verträgt (PTFE ist weich und kriecht) und etwa ein Viertel kostet. Wer überall PTFE will: rund
  250 EUR mehr (12 m Leiste).
- **Kürzester Balken 1,0 m** (Henris Wunsch vom 01.12.): Einzige Lücke ohne Auflage ist das Kamerafenster
  mit 460 mm. Ein Balken ab 920 mm liegt immer mit dem Schwerpunkt über einer Leiste. Henris Teil 1 ist damit
  erledigt, ohne zusätzliche Rollen.
- **Messrad** jetzt innen am Einlaufjoch auf der Unterseite, zwischen den beiden Bodenleisten (vorher an der
  Anschlagseite, dort liegt jetzt die Anschlagschiene der Bahn).
- **Bock der Bahn schmaler:** Fußtraverse 650 (Y -250 bis 400) statt 850, weil die Schienen näher am Anschlag
  liegen.

### Was die Leisten bringen und was sie kosten

| Größe (70 kg, 20°) | Rollen (Index B) | PTFE | PE-UHMW |
|---|---:|---:|---:|
| Reibwert, angenommen | Rollen ~0,03 | 0,10-0,20 | 0,15-0,30 |
| Schiebekraft (Boden und Anschlag) | ~26 N | 88-176 N | 132-264 N |
| Schiebekraft, Balken 1 m / 25 kg | ~9 N | 31-63 N | 47-94 N |
| Rutscht quer von selbst an den Anschlag (μ < 0,36) | nur bei glattem Holz (Holz auf Stahl 0,2-0,6) | ja | ja |
| Auflage eines krummen oder verdrehten Balkens | wechselnd auf einzelnen Rollen | fest auf der Leiste | fest auf der Leiste |

- **Für die Leisten spricht:** Der Balken liegt immer auf derselben Fläche. Unter- und Anschlagseite sind an der
  Kamera auf wenige Zehntel bekannt: Die Leisten enden 230 neben der Kameraebene. Ein Balken mit 10 mm
  Säbelwuchs auf 2,5 m weicht auf den 460 mm des Fensters nur um etwa 0,3 mm von der Sehne ab. Außerdem rutscht
  der Balken quer zuverlässig an den Anschlag. Bei Rollen hing das vom Reibwert Holz auf Stahl ab (siehe
  Abschnitt Neigung).
- **Dagegen spricht:** Man muss den Balken deutlich fester schieben. Bei 70 kg sind es etwa 9 bis 27 kg
  Handkraft statt 3. Beim Anschieben ist es mehr (Haftreibung). Stockt der Balken, macht das nichts, weil die
  Kameras im Stillstand auslösen (Messrad).
- **Reibwerte sind Annahmen.** Für Holz auf PTFE oder PE-UHMW haben wir keine Messwerte gefunden (02.12.2026).
  PTFE auf Stahl liegt bei etwa 0,04 bis 0,1, auf rauen Flächen steigt der Wert. Vor dem Bau messen: ein
  Stück Altholz auf ein Leistenstück legen und kippen, bis es rutscht (tan des Winkels = μ).
- **Form zurückrechnen (Henris Idee):** Der untere Laser misst je Schnitt den Abstand von Unter- und
  Anschlagseite zur Bezugsebene der Leisten. Weil der Balken immer auf denselben Leisten liegt, entsteht über den
  Vorschub (Messrad) ein Verlauf, aus dem sich Krümmung und Verdrehung schätzen lassen. Das ist eine Idee, keine
  Rechnung: Die Auflagepunkte wechseln beim Schieben, die Auswertung ist nicht gebaut und nicht geprüft.

### Länge der Bahn

Je Seite ein Segment 2000 ab 420 vor der Station, Gesamtlänge 4,84 m. In der Startlage (Spitze 50 hinter dem
Einlaufjoch) liegt der Schwerpunkt eines 2,5-m-Balkens 1.550 vor der Kameraebene, die Leiste reicht bis 2.420
(Bedingung: mindestens Schwerpunkt + 200). Weil die Leisten durchgehen, trüge dieselbe Bahn Balken bis etwa 3,8 m.

### Kippsicherheit beim seitlichen Auflegen

Ein Bahnbock steht ohne Verankerung. Gerechnet (`auslegung.kipp_bahn`) mit dem ganzen Balken (70 kg) auf einem
Bock, Eigengewicht des Bocks 100 N (geschätzt) und einer waagerechten Stoßkraft von 25 % des Balkengewichts
(Annahme):

| Fall | Resultierende bis zur Kippkante |
|---|---:|
| Balken von der freien Seite auf die Außenkante der freien Bodenschiene gelegt, Stoß nach außen | 52 mm |
| Balken liegt, Stoß gegen den Anschlag oben an der Anschlagschiene | 166 mm |

Dafür reicht die Fußtraverse von Y -250 bis +400 (650 lang). Die Holzschiene biegt sich zwischen den Böcken
(1.400) unter 70 % der Bodenlast als Einzellast um 2,2 mm (E 11.000, Annahme). Weil die Leiste die Last verteilt,
ist es eher weniger.

### Neigung 15° statt 20° (Henri 01.12.2026): geprüft mit Rollen (Index B), bleibt 20°

Gerechnet mit `auslegung` bei beiden Winkeln (70 kg, G = 687 N; kurzer Balken 1 m mit 25 kg):

| Größe | 20° | 15° |
|---|---:|---:|
| Kraft an den Anschlag, 70 kg (G·sin) | 235 N | 178 N |
| Kraft an den Anschlag, 25 kg | 84 N | 63 N |
| Last auf die Bodenrollen, 70 kg (G·cos) | 645 N | 663 N |
| Balken gleitet quer von selbst an den Anschlag, wenn μ unter | 0,36 | 0,27 |
| Bildfelder, Kameraabstände, Laserfächer | unverändert | unverändert |

- **Entscheidend ist das Quergleiten.** Die Bodenrollen drehen nur längs. Quer muss der Balken auf ihnen
  gleiten. Von selbst an den Anschlag rutscht er nur bei μ < tan(Neigung). Für Holz auf Stahl liegt μ nach
  Tabellenwerten etwa bei 0,2 bis 0,6. Für raues Altholz ist eher das obere Ende zu erwarten. Gemessen ist das
  nicht. Nötige Neigung nach μ: 0,25 → 14°, 0,30 → 17°, 0,40 → 22°, 0,50 → 27°. Bei 15° rutscht der Balken
  also nur auf glatter Oberfläche nach. Bei 20° reicht es bis μ 0,36.
- **Liegt der Balken am Anschlag, hält er bei beiden Winkeln.** Reibung und Hangabtrieb drücken dann in
  dieselbe Richtung. Kritisch ist das Nachrutschen: beim Auflegen, wenn der Balken beim Schieben seitlich
  weggedrückt wird und wenn ein krummer (Säbelwuchs) oder verdrehter Balken wandert, weil die Anlagepunkte am
  Anschlag beim Vorschub wechseln. Dann liegt die Fläche nicht mehr am Anschlag an. Die seitliche Kamera
  (Abstand 260) und der Laser messen dann falsch.
- **Krumme Balken legt die Schwerkraft bei keinem Winkel gerade.** Ein Balken mit Säbelwuchs liegt an zwei
  Punkten an. Der Spalt dazwischen bleibt gleich, egal wie steil die Bahn ist.
- **Geometrie:** Alle Kamera- und Laserlagen sind im Balkensystem festgelegt und ändern sich nicht. In der Welt
  verschieben sie sich um weniger als 30 mm. Die untere Kamera liegt bei 15° auf 453 mm Höhe, bei 20° auf 472 mm.
  Die Kippsicherheit der Böcke bleibt praktisch gleich.
- **Was 15° bringt:** 3 % mehr Last auf die Bodenrollen (unkritisch, Sicherheit 2,4). Der Balken liegt etwas
  flacher und lässt sich leichter auflegen. Sonst nichts Messbares.

Ergebnis: bei 20° bleiben. Mit 15° gewinnt man fast nichts und verliert ein Viertel der Kraft, die den Balken an
den Anschlag zieht. Bei Altholz mit μ über 0,27 rutscht er dann gar nicht mehr von selbst nach. Klären lässt
sich das mit einem einfachen Versuch: ein Stück typisches Altholz quer auf eine Stahlrolle oder ein Stahlrohr
legen und neigen, bis es rutscht. Der Winkel, bei dem es rutscht, ist die Mindestneigung. Liegt er bei 20° oder
darüber, braucht es mehr Neigung, eine Gleitleiste mit kleinem μ unter dem Balken oder eine Andruckrolle.

Mit Gleitleisten (Index C) wird das Quergleiten günstiger: Auf PTFE (μ 0,10 bis 0,20 angenommen) rutscht der
Balken auch bei 15° (Grenze 0,27) nach, auf PE-UHMW (0,15 bis 0,30) bei 15° nicht sicher, bei 20° (Grenze 0,36)
schon. Darum bleibt es bei 20°.

### Ansichten (ansichten/)

Schattierte Ansichten aus dem 3D-Modell (`python -m konstruktion.ansicht3d ZIEL [--kipp GRAD] [NAME ...]`, mit
Speichergrenze wie bauen.py, etwa 40 s): `anlage-isometrie.png` (Gesamtanlage, Balken 2,5 m mitten im Durchlauf),
`station-schraeg-vorn.png` und `station-stirn.png` (`--kipp` dreht nur das Bild, die Auslegung bleibt bei
KIPP_GRAD). Die Vergleichsbilder 20° gegen 15° gehören zu Index B (in Git bis 0b03d87). Gerendert ohne CAD-Programm (Tiefenpuffer in
numpy). Für die Ansichten gibt es keinen Connector.

3D-Modell fürs Handy (modell3d/): `scanner.usdz` öffnet auf dem iPhone in der Vorschau (Quick Look), lässt sich
drehen und zoomen und per AR in Originalgröße auf den Boden stellen. `scanner.glb` ist für Android und Browser.
Maßstab 1:1 in Metern, rund 10.000 Dreiecke, Farben wie in den Ansichten (Gleitleisten naturweiß). Erzeugen: `python -m
konstruktion.ansicht3d --modell docs/konstruktion/modell3d` (`konstruktion/modell3d.py`, ohne neues Paket).
`bauen.py` erzeugt Ansichten und Modell bei jedem Lauf mit (auch für jede neue Version über Rüdiger), Rüdiger
schickt sie mit Zeichnungssatz und Kostenliste in die Gruppe.

## Blätter (zeichnungssatz-scanner.pdf)

| Nr. | Inhalt |
|---|---|
| FS-010 | Auslegung: Lasten, Gleitleisten, Bahn, Kippen, Kameras, Laser |
| FS-100 | Gesamtanordnung, Balken 2,5 m in der Startlage |
| FS-200 | Scanstation in Gebrauchslage, Stückliste, Positionsnummern |
| FS-210 | Station ungekippt: Kameralage, Bildfelder, Balkenbereich, Kameratabelle |
| FS-220 | Bock des Untergestells aus Kantholz mit Knotenblech |
| FS-500 | Gleitbahn-Segment 2000 (Ein- und Auslauf), Stückliste |
| FS-900 | Zuschnittliste Profil und Kantholz |
| FS-910 | Kostenliste (Bestellliste Mechanik, Summen je Baugruppe) |

Normen wie bisher (ISO 5457, 7200, 7573, 128, 129-1). Verbinder sind nicht gezeichnet, sie stehen in den
Stücklisten. 3D-Modelle für Fusion und Rhino: `step/` (nicht im Repo).

## Kosten Mechanik (Variante D, EUR brutto)

| Baugruppe | EUR |
|---|---:|
| Station (Rahmen, Kameraarme, Gleitholme, PTFE-Leisten 1,1 m) | 254 |
| Untergestell (Kantholz, Stellfüße, Schrauben) | 38 |
| Ein-/Auslauf: 2 Segmente 2000 (PE-UHMW-Leisten 12 m, Schrauben) | 117 |
| Kantholz (16 Stangen 2000) | 107 |
| Druckteile (Filament) | 20 |
| Lichtabschluss (Molton, Klett) | 39 |
| Versand Motedis und Kunststoffhandel | 39 |
| **Summe** | **614** (Index B: 662) |
| davon mit Shoppreis belegt | 377 |

Liste mit Quellen: `listen/bestellliste-D.csv`, Übersicht `listen/uebersicht.md`. Preise nicht im Warenkorb
geprüft. **Die Leisten sind geschätzt** (PTFE 28, PE-UHMW 7 EUR je m für 40 x 10, Versand 15): Ein Meterpreis
für den Flachstab 40 x 10 war online nicht zu finden, darum vor der Bestellung ein Angebot einholen. Außerdem
geschätzt: Schrauben, Einschlagmuttern, Filament, Molton. Restholz (Knotenbleche) und 3D-Drucker sind vorhanden und
nicht eingerechnet.

**Ergebnis:** Die Mechanik wird 48 EUR billiger (614 statt 662), vor allem weil 16 Kaufrollen (198 EUR) und deren
Versand wegfallen. Dafür kommen 12 m PE-UHMW, 1,1 m PTFE, 2 Gleitholme je Seite und 3 Kantholzstangen dazu.
Ganz in PTFE wären es rund 870 EUR. Mit Elektronik-Stufe 0 (rund 260 EUR) sind es etwa 875 EUR.

## Geprüft

- Rechnungen ohne CAD (`tests/test_konstruktion.py`, `tests/test_konstruktion_aenderungen.py`): Lasten,
  Schiebekraft, Quergleiten, Kamerafenster gegen den kürzesten Balken und gegen die Bildfelder, Startlage des
  längsten Balkens, Kippsicherheit, Schienenbiegung, Kamerafelder, Laserfächer.
- Am Modell (`bauen.py --pruefen`, 02.12.2026, Index C): keine Kollision (Station für sich, Ein- und Auslauf gegen
  sich und die Station), Balken 240 x 180 läuft durch die ganze Anlage, ohne ein Teil zu berühren.

Nicht geprüft: Reibwerte Holz auf PTFE und PE-UHMW (Kippversuch), Verschleiß der Leisten durch Sand und
Nagelreste, Steifigkeit der Kameraarme beim Schieben, Holzschienen über die Zeit (Verzug), Laserfächer am
gelieferten Gerät, Kippen bei größerem Stoß als 25 % des Balkengewichts.

## Offene Fragen

1. **Reibwert messen:** Altholz auf PTFE und auf PE-UHMW kippen, bis es rutscht. Ist die Schiebekraft zu hoch,
   kann die Bahn wieder Rollen bekommen und nur die Station Leisten behalten. Auf den 460 mm vor der Kamera liegt der
   Balken dann trotzdem fest.
2. **Leistenpreis:** Angebot für Flachstab 40 x 10 einholen (PTFE etwa 1,1 m, PE 1000 etwa 12 m).
3. **Linienlaser:** ein Modell mit mindestens 70° Fächer und Klasse 1 suchen.
4. **Bezugshöhe 750 mm**: Arbeitshöhe passt? Alle Höhen hängen daran.

Maße ändert Rüdiger auf Zuruf aus der Gruppe (Schlüssel `station.*` inkl. `fenster_x`, `balken.*` inkl.
`laenge_min`, `laenge_max`, `masse_max`, `bahn.segment`, `bahn.stuetzen`, `bahn.fuss`; `bahn.rollen` gibt es seit
Index C nicht mehr).
