# Simulation des Scanners

Aus STATUS.md ausgelagert (09.12.2026), Text unverändert. Aktueller Stand und offene Punkte: ../../STATUS.md.

## Simulation Ebene 1-3, 3D-Modell, Blender (05.-06.12.2026, früher offener Punkt 10)

10. Simulation Ebene 1 (Jan 05.12.2026, „speedmode“): simulation/ (optik.py Sichtfeld, Schärfe, Tiefe je Pixel;
   balken.py Balken mit Krümmung, Verdrehung, Baumkante; lichtschnitt.py Laserlinie abbilden, verrauschen,
   zurückrechnen, auswerten; lauf.py schreibt docs/simulation-ebene1.md), Tests tests/test_simulation.py. Nur numpy.
   Lauf: `systemd-run --user --scope -p MemoryMax=1500M .venv/bin/python -m simulation.lauf` (rund 5 min).
   Befunde für Henris Linearführung: 2028x1520 mit 40/s ist der passende Modus (Querschnitt alle 1,25 mm bei
   50 mm/s); 1332x990 mit 120/s sieht die 240er Seite nicht ganz; Zufallsrauschen ist für Krümmung/Verdrehung
   nach Norm kein Problem, begrenzen werden systematische Fehler (Ebene 2); beim Drehen eines 240x180-Balkens an
   einem hinteren Anschlag springt die Seite 60 mm und fällt aus der Schärfe (f/4). Annahmen: Laser 30°, f/4,
   Linienrauschen 0,3 px blau / 1 px rot, ideale Kalibrierung.
   Ebene 2 (05.12.2026): simulation/mechanik.py (Schiene aus 1-m-Profilen mit Stößen, Holzunterbau-Verzug,
   Durchbiegung unter dem Kopf, Rollenspiel mit Hebel, Ausleger-Schwingung durch den Schrittmotor, Weggeber
   Schritte/Messrad, Durchbiegung des Balkens), Kopflage in lichtschnitt.scanne (stoerung), Referenzfahrt
   (lage_je_stand, korrigiere). lauf_ebene2.py schreibt docs/simulation-ebene2.md (rund 3 min), Tests
   tests/test_simulation_mechanik.py. Befunde: Unterbau-Verzug dominiert (2 mm -> 1 mm Krümmungsfehler), Referenzfahrt
   mit geradem Prüfbalken nimmt ihn heraus; Rollenspiel ab 0,1° nicht korrigierbar; Ausleger-Resonanz bei rund
   54 mm/s (30 oder 80 mm/s fahren); Messrad nur kalibriert (sonst 6 mm am Ende), Schritte zählen 0,5 mm. Alle
   Mechanikwerte geschätzt.
   Ebene 3 (05.12.2026): simulation/gesamt.py (vier Durchgänge mit Drehfehlern von Hand, Auswertung nur aus den
   Laserpunkten: Kanten über Tiefensprung, Baumkanten, Ausrichtung längs an den Balkenenden, Breite/Höhe,
   Baumkante je Ecke, Volumen, Krümmung in beiden Richtungen, Verdrehung), balken.py jetzt mit vier Seiten und
   Ecken (baumkanten, krummung_p, drehung_lage, versatz_*). lauf_ebene3.py schreibt docs/simulation-ebene3.md
   (einige Minuten), Tests tests/test_simulation_gesamt.py. Offen: Stirnflächen/schräge Enden, Oberflächenfehler,
   Anschluss an aufnahme/form.py (3D-Ansicht), Schatten an Rissen, Anfahren/Bremsen.
   3D-Modell (05.12.2026, Jan „mit den Originalteilen, die wir kaufen wollen“, dann „bau das mit bd warehouse“):
   simulation/modell.py, OpenBuilds-Teile aus bd_warehouse 0.4.0 (neu in requirements.txt, Jans Okay 05.12.):
   VSlotLinearRail 2040, CBeamGantryPlate (77 x 77 x 6), XtremeSolidVWheel (Maß wie Dual-V, Form nicht exakt),
   StepperMotor Nema17 40, LBracket. Kamera, Objektiv, Laser, Montageplatten nach Shopmaßen. Dazu der simulierte
   Balken, die Oberseite nach Messfehler eingefärbt (nach Referenzfahrt, Spiel 0,1°: Querstreifen = Rollenspiel).
   Schwarzer Hintergrund (Jan: Modelle sind auf Oberflächen vor Schwarz trainiert): Balken auf zwei schwarzen
   Leisten (40) auf matt schwarzer Platte; hintergrund_mass rechnet die Platte aus dem Sichtfeld, kamerabild und
   anteil_fremd prüfen je Kamerastand, dass nur Holz und Schwarz im Bild sind. Befunde: Platte mindestens 648 breit
   und je Ende 248 länger als der Balken (bei 240er Maß senkrecht, Kamera 300 über der Oberseite); halbe
   Siebdruckplatte 2500 x 625 reicht bis 2 m Balken; Böcke der Schiene müssen außerhalb der Platte stehen
   (Schiene 300 neben dem Balken); viertes Profil: Säule 396 + Ausleger 330 + Längsstück 272 = 998 mm, sehr knapp.
   Platte matt streichen (Siebdruck glänzt). Erzeugen: `systemd-run --user --scope -p MemoryMax=2500M
   .venv/bin/python -m simulation.modell` (auf dem Server) -> docs/simulation-modell/ (GLB, USDZ, vier Bilder).
   Tests tests/test_simulation_modell.py.
   Blender (05.12.2026, Jan „in blender packen, auch die Bewegung bzw. Steuerung simulieren, Balken aus der
   Galerie“, Blender auf Jans Mac): simulation/steuerung.py = Ablauf als Befehle wie später am Pi (Referenzfahrt
   zweistufig, je Seite Eilgang zum Anfang, Laser+Kamera an, Scan 30 mm/s, aus, zurück, Drehen von Hand 20 s),
   ausfuehren() mit Trapezrampen und den Prüfungen der echten Steuerung (Referenz zuerst, Endschalter,
   Schrittfrequenz, Drehen nur mit Laser aus), keyframes() für Blender. simulation/blender_export.py schreibt nach
   data/blender/<Balken>/ (nicht im Repo): fest.glb, schlitten.glb (Schlitten bei x = 0), bilder/ (Seitenkacheln
   der Galerie), szene.json, blender_szene.py. Ohne Argument der erste Galerie-Balken mit vier brauchbaren Seiten
   (koerper.json ohne „grund“): auf dem Server nur B006 (2023 x 203 x 80; B004/B007/B008 haben verworfene Seiten,
   B009 ff. ohne Körper auf dem Server). Am Mac: `Blender --python blender_szene.py` baut die Szene (Laserlinie
   per Material an der geneigten Laserebene, HQ-Kamera mit echten Maßen, Marker je Abschnitt) und speichert
   scanner_B006.blend. Ergebnis B006: 7,2 min je Balken (Scan 4,6, Drehen 1,0), 11.036 Bilder, alle 0,75 mm.
   Kamera bleibt auf fester Höhe: liegt die schmale Seite (80) oben, ist sie 123 mm weiter weg (423 statt 300),
   die Laserlinie trifft 71 mm früher (Scanbereich verschoben). In Blender 5.3 am Mac geprüft. Dazu
   blender_halle.py (Halle Spandau um den Aufbau), blender_render.py (ohne Oberfläche: `Blender -b scanner_B006.blend
   --python blender_render.py -- probe|kamera|aussen|alle`, EEVEE, nach render/: Probebilder, kamera.mp4 6-fach,
   aussen.mp4 12-fach schneller; echtes Tempo 30 mm/s Scan, 150 mm/s Eilgang). Laserfächer nur von außen sichtbar.
   Licht und Aussteifung (Jan 05.12.2026, Vorschlag, nicht in Henris Stückliste): zwei LED-Leisten 300 mm neben der
   Kamera (Befehl Licht in steuerung.py, an mit Laser und Kamera, Drehen nur mit Licht aus), Säule 4040, Gantry-Platte
   XLarge, Streben 2020; Bedarf und offene Frage LED gegen Laserlinie (im Wechsel je Bild oder zwei Durchgänge, Jan
   entscheidet) in docs/simulation-ebene2.md. Torsion der Säule und Gelenke nicht gerechnet: Ausschwingmessung am
   Aufbau. Am Mac gesteuert über die Python-Konsole von Blender (im Hintergrund reagiert sie nicht, Vollbild nötig).
   Tests tests/test_simulation_steuerung.py, tests/test_simulation_modell.py.
   Offen (06.12.2026, Übergabe): modell.py ist auf Variante 3 „Fachwerk“ umgebaut, aber NICHT committet (Jan
   fand die Galgen-Variante mit Säule 4040 „katastrophal unstabil“): zwei Säulen 2040 auf der Gantry-Platte XLarge,
   Ausleger zwischen ihnen, je Säule Strebe 2020 unten schräg und oben waagerecht zum Knoten bei y = -70, Kreuz
   zwischen den Säulen, LED-Hänger direkt am Ausleger (Ausleger reicht dafür bis y = led_y + 20); Test angepasst,
   Tests und ruff grün. Offene Frage an Jan: LED-Leisten quer (in y) vor und hinter der Kamera (x etwa ±150),
   Ausleger wieder kurz, Nachteil Licht längs der Faser (Risse schwächer); Vorschlag quer plus Testbild mit Riss.
   Danach: Bild zeigen (modell.main nach Scratchpad), erst nach Jans Freigabe exportieren und am Mac rendern
   (die Videos in data/blender/B006/render/ zeigen noch die Galgen-Variante), Abschnitt Steifigkeit in
   docs/simulation-ebene2.md (nennt noch 4040, 1238 mm 2020) und diesen Abschnitt nachziehen, Sammel-Commit.
