# Konstruktion: gekippter Vierseiten-Scanner, Bauform B (autark, Kaufrollen)

Stand 01.12.2026, Index B, nicht freigegeben. Grundlage: Henris Wunsch vom 01.12.2026 (Projektgruppe, über Rüdiger),
davor Index A (Rollenböcke, Balken bis 3,6 m; Archiv `data/konstruktion/archiv-index-A-vor-henri.tar.gz`).
Konzept Kameras, Licht, Laser, Messrad: `docs/reports/Scanaufbau mit vier Kameras.md`. Das Modell rechnet
`konstruktion/` (build123d), neu erzeugen mit

    systemd-run --user --scope -p MemoryMax=2500M .venv/bin/python -m konstruktion.bauen --pruefen

## Was gegenüber Index A anders ist

- **Balkenbereich** (Henri): Länge bis 2,5 m, Querschnitt bis 240 x 180 (b_max 240 liegend, h_max 180 an der
  Anschlagseite), Fichte. Kleinste Maße unverändert 200 x 80. Kürzester Balken 1,4 m ist eine **Annahme**:
  Zwischen den Jochen liegen 700 mm ohne Rolle, ein Balken muss mindestens doppelt so lang sein, damit sein
  Schwerpunkt immer zwischen zwei Rollen liegt.
- **Auslegungslast 70 kg** statt 90 kg (Henris Vorschlag: 0,108 m³, bei 600 kg/m³ feuchtem Altholz 65 kg).
  Bei 20° Neigung 645 N auf die Bodenrollen und 235 N an den Anschlag (bisher 830 und 302 N).
- **Kaufrollen statt Druckrollen**: Stahl-Tragrolle verzinkt Ø50x1,5, Konuskugellager, Achse Ø12 mit Innengewinde
  M8, **160 kg je Rolle** (Torwegge 0022777 EL 300, 0022776 EL 200, Shopseiten 01.12.2026; rollenmarkt.de nennt für
  dieselbe Rolle ebenfalls 160 kg). Staffelpreis ab 6 Stück 12,92 bzw. 11,51 EUR brutto. Keine Lagerböcke mehr: Die
  Rollen sind mit je zwei M8 durch ihre Halter in die Achse geschraubt. Ungünstigster Fall (ganzer Balken auf einer
  Rolle): Sicherheit 2,4 am Boden, 6,7 seitlich.
- **Station** (Alu bleibt, sie trägt Kameras und Bezugsflächen): Bodenrolle EL 300 zwischen zwei Klötzen 40x40x40
  auf dem Unterholm, Seitenrolle EL 200 senkrecht zwischen zwei Armen an den Längsholmen der Anschlagseite, 60 mm
  innen vom Joch. Dafür innen höher und breiter: Unterholm 55 unter, Oberholm 225 über der Unterseite, Anschlagstiel
  60 neben der Anschlagfläche.
- **Kameraabstände** für 240 x 180: oben/unten 340 statt 370 (Feld quer 254 deckt 240; Arme kürzer), seitlich 260
  statt 220/200 (mit 220 wäre das Feld quer nur 164 mm, zu klein für 180). Auflösung oben/unten 10,4 px/mm,
  seitlich 13,6 px/mm (frei bei schmalen Balken 11,8).
- **Linienlaser**: oben/frei braucht 68°, unten/Anschlag 61° Fächer. Ein Gerät mit mindestens 70° bleibt nötig.
- **Autark, ohne BS-Rollenböcke**: Adapter, Keil und die Messung an den Rollenböcken entfallen. Ein- und Auslauf
  sind je ein Segment 2000 aus **Kantholz Fichte 60x60** (Hornbach, 6,70 EUR je 2-m-Stange): zwei Schienen mit
  den Rollen dazwischen, 4 Bodenrollen EL 300, 2 Böcke mit je einer Seitenrolle EL 200 an Stiel und Arm.
  Rollen 2 mm tiefer bzw. zurück als in der Station (die Station führt).
- **Untergestell aus Kantholz** statt Profil (Böcke mit Knotenblech aus Restholz, Stellfüße Motedis unter der
  Station, Stellschrauben M8 in Einschlagmuttern unter den Bahnböcken).

### Länge der Bahn

Henri hatte je Seite etwa 2,5 m angesetzt. Nötig ist weniger: Ein Balken liegt sicher, wenn hinter seinem
Schwerpunkt noch eine Rolle trägt. In der Startlage (Spitze 50 hinter dem Einlaufjoch) liegt der Schwerpunkt eines
2,5-m-Balkens 1.550 vor der Kameraebene, die letzte Einlaufrolle bei 2.270 (Bedingung im Code: mindestens
Schwerpunkt + 200). Am Ende im Auslauf gespiegelt. Je Seite reicht also eine Kantholzstange (2.000 ab 420 vor
der Station), Gesamtlänge 4,84 m. Größte Rollenlücke 700 (Joche), Bahnteilung 567.

### Kippsicherheit beim seitlichen Auflegen

Ein Bahnbock steht ohne Verankerung. Gerechnet (`auslegung.kipp_bahn`) mit dem ganzen Balken (70 kg) auf einem
Bock, Eigengewicht des Bocks 100 N (geschätzt aus den Holzmaßen) und einer waagerechten Stoßkraft von 25 % des
Balkengewichts (Annahme):

| Fall | Resultierende bis zur Kippkante |
|---|---:|
| Balken von der freien Seite auf die Außenkante der freien Schiene gelegt, Stoß nach außen | 55 mm |
| Balken liegt, Stoß gegen den Anschlag oben am Arm der Seitenrolle | 179 mm |

Dafür reicht die Fußtraverse von Y -300 bis +550 (850 lang). Mit 700 wie in Index A kippt der Bock beim Auflegen.
Die Holzschiene biegt sich zwischen den Böcken (1.400) unter 70 % der Bodenlast um 2,2 mm (E 11.000, Annahme).

## Blätter (zeichnungssatz-scanner.pdf)

| Nr. | Inhalt |
|---|---|
| FS-010 | Auslegung: Lasten, Rollen, Bahn, Kippen, Kameras, Laser |
| FS-100 | Gesamtanordnung, Balken 2,5 m in der Startlage |
| FS-200 | Scanstation in Gebrauchslage, Stückliste, Positionsnummern |
| FS-210 | Station ungekippt: Kameralage, Bildfelder, Balkenbereich, Kameratabelle |
| FS-220 | Bock des Untergestells aus Kantholz mit Knotenblech |
| FS-500 | Rollenbahn-Segment 2000 (Ein- und Auslauf), Stückliste |
| FS-900 | Zuschnittliste Profil und Kantholz |
| FS-910 | Kostenliste (Bestellliste Mechanik, Summen je Baugruppe) |

Normen wie bisher (ISO 5457, 7200, 7573, 128, 129-1). Verbinder sind nicht gezeichnet, sie stehen in den
Stücklisten. 3D-Modelle für Fusion und Rhino: `step/` (nicht im Repo).

## Kosten Mechanik (Variante C, EUR brutto)

| Baugruppe | EUR |
|---|---:|
| Station (Rahmen, Kameraarme, Kaufrollen) | 261 |
| Untergestell (Kantholz, Stellfüße, Schrauben) | 38 |
| Ein-/Auslauf: 2 Segmente 2000 (Kaufrollen, Schrauben) | 187 |
| Kantholz (13 Stangen 2000) | 87 |
| Druckteile (Filament) | 20 |
| Lichtabschluss (Molton, Klett) | 39 |
| Versand Motedis und Torwegge | 31 |
| **Summe** | **662** |
| davon mit Shoppreis belegt | 550 |

Liste mit Quellen: `listen/bestellliste-C.csv`, Übersicht `listen/uebersicht.md`. Preise nicht im Warenkorb
geprüft. Geschätzt sind Schrauben, Einschlagmuttern, Filament, Molton. Restholz (Knotenbleche) und 3D-Drucker
sind vorhanden und nicht eingerechnet.

**Ergebnis:** Die Mechanik bleibt unter 700 EUR (662), aber nicht unter 440. Mit Elektronik-Stufe 0 (rund
260 EUR) sind es etwa 920 EUR. Größte Posten: Aluprofil der Station 153, Bodenrollen 129, Kantholz 87,
Stellfüße 28, Seitenrollen 69.

### Hebel Richtung 440 EUR (nicht gezeichnet)

| Hebel | spart etwa EUR | Grundlage |
|---|---:|---|
| Seitenrollen der Bahn weglassen, Anschlag dort als glatte Gleitleiste (Balken rutscht, ~0,3 x 235 N) | 46 | 4 x 11,51 |
| Lichtabschluss mit der vorhandenen Stoffhülle der LED-Box statt Molton | 33 | Liste |
| Kameraarme aus Kantholz statt Profil und 10 Winkeln | 40 | Profil- und Winkelpreise, geschätzt |
| Längsholme der Station stirnseitig verschrauben statt 16 Winkelsätzen | 20 | Winkelsatz 1,70, M8x60 0,40 geschätzt |
| Bahnsegmente 1.500 statt 2.000 mit 3 Rollen (Balken bis 2,0 m) | 30 | Rollen, Holz |
| **zusammen** | **≈ 170** | dann **≈ 490 EUR** |

Unter 440 kommt man nur, wenn auch die Station selbst billiger wird (Holzrahmen statt Alu). Das kostet
Genauigkeit an den Bezugsflächen.

## Geprüft

- Rechnungen ohne CAD (`tests/test_konstruktion.py`, `tests/test_konstruktion_aenderungen.py`): Lasten,
  Rollensicherheit, Rollenlücke gegen den kürzesten Balken, Startlage des längsten Balkens, Kippsicherheit,
  Schienenbiegung, Kamerafelder, Laserfächer, Staffelpreise.
- Am Modell (`bauen.py --pruefen`, 01.12.2026): keine Kollision (Station für sich, Ein- und Auslauf gegen sich und die
  Station), Balken 240 x 180 läuft durch die ganze Anlage, ohne ein Teil zu berühren.

Nicht geprüft: Einschraubtiefe des Innengewindes der Rollenachse (Schraubenlänge M8x50/70 vor dem Kauf an der
Rolle messen), Steifigkeit der Kameraarme beim Schieben, Holzschienen über die Zeit (Verzug), Laserfächer am
gelieferten Gerät, Kippen bei größerem Stoß als 25 % des Balkengewichts.

## Offene Fragen

1. **Kürzester Balken:** 1,4 m angenommen (folgt aus dem Jochabstand 700). Kürzere Balken kippen zwischen den
   Jochen nach vorn. Stimmt das für eure Balken?
2. **Linienlaser:** ein Modell mit mindestens 70° Fächer und Klasse 1 suchen.
3. **Bezugshöhe 750 mm**: Arbeitshöhe passt? Alle Höhen hängen daran.
4. **Unter 440 EUR**: welche Hebel? (Tabelle oben)

Maße ändert Rüdiger auf Zuruf aus der Gruppe (Schlüssel `station.*`, `balken.*` inkl. `laenge_min`,
`laenge_max`, `masse_max`, `bahn.segment`, `bahn.rollen`, `bahn.stuetzen`, `bahn.fuss`).
