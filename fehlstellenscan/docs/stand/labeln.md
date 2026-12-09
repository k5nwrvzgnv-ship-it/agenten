# Labeln

Aus STATUS.md ausgelagert (09.12.2026), Text unverändert. Aktueller Stand und offene Punkte: ../../STATUS.md.

## Labeln: Risslinien, Klebefugen, Vorlabel-Einstellungen (28.11.2026)
- NICHT COMMITTET (Jan: Sammel-Commit später). Dazu gehören aufnahme/linien.py, risse_als_linie.py, tests/test_linien.py,
  aufnahme/fugen.py, tests/test_fugen.py und Änderungen in labeln.js/.html, vorlabeln.js/.css, kette.py, server.py,
  bilder.py, vorlabeln.py, zugang.py, vorlabel_claude.py, auswertung.py, requirements.txt (pillow-heif) und den Tests
  test_vorlabeln, test_auswertung, test_neurolign_server, dazu die aufgehobene Vorlabel-Sperre (kette.py, kisicht.py,
  vorlabeln.js, galerie.js, labeln.js, test_kisicht). Im selben Baum liegt fremde uncommittete Arbeit; beim
  Sammel-Commit nur diese Pfade nehmen (~/agenten/commit.sh).
- Risse als Linie: Klassen crack, riss_klebefuge, fuge haben eine Mittellinie l (Anteile) und Breite w (Anteil der
  Bildbreite), p entsteht daraus (linien.umriss, im Browser gleich). risse_als_linie.py macht aus alten Umrissen Linien.
  Schlaufen im Umriss behoben (Jan 02.12.2026): 166 von 1022 gespeicherten Risslinien hatten einen sich selbst
  kreuzenden Umriss, fast alle Vorlabel. Ursache: die gleichmäßige Catmull-Rom-Kurve schoss auf kurzen Stücken
  zwischen langen weit über (z. B. 67 px zwischen 961 und 470 px). Jetzt zentripetal (linien.spline, labeln.js
  crPunkte/spline/stueck), dazu entfernt ohne_schlaufen bzw. ohneSchlaufen Schlaufen, wo die Linie enger biegt als die
  halbe Breite (an jeder Kreuzung fällt der kürzere Teil weg). Neu gerechnet: 0 von 1022 kreuzen, Fläche gegen die
  Sollfläche höchstens 2 % kleiner. Tests: test_linien, test_labeln_js (Node rechnet wie Python, tests/js/labeln_kurve.mjs).
  Offen: Die in den Label-Dateien gespeicherten Umrisse p sind noch die alten; der Editor rechnet p beim Anzeigen
  neu und speichert es beim nächsten Speichern, das Training liest bis dahin die alten p.
- Klebefugen-Raster (Jan, Felix 28.11.2026): Knopf mit drei Lamellen in der Werkzeugleiste (F), an jedem Balken.
  Anzahl und Abstand (Jan 28.11.2026 nachmittags, „viel zu viele Fugen“, „nur löschen außerhalb, dort wird es zum
  Spline“): Felder Anzahl × Abstand mm, n Linien im gleichen Abstand ab der ersten; ohne Fugen und Vorschlag startet
  das Raster mit drei Linien um die Mitte statt das ganze Bild zu füllen. Letzte Linie ziehen = Abstand (Linien
  strecken sich ab der ersten). Außerhalb des Rasters verschiebt Ziehen an einer Fuge (2 Punkte) die ganze Linie,
  kein neuer Punkt. Geprüft per Playwright an einer Kopie (1440/390, axe ohne Befund), uncommittet (Speed mode).
  Schar paralleler Linien: Linie ziehen verschiebt alle, Quadrat in der Mitte nur diese (Randlamellen sind oft anders
  dick), runder Griff dreht, Doppelklick ins Bild fügt an, Doppelklick aufs Quadrat entfernt, Feld = Lamellendicke
  (gleicher Abstand). Enter übernimmt: jede Linie wird ein Objekt der Klasse Fuge (17), vorhandene Fugen des Fotos
  werden ersetzt. Die Lamellendicke und die Ausrichtung merkt der Balken (balken.json lamelle_mm, fugen_winkel,
  POST /api/lamelle). Ausrichtung frei (Jan 28.11.: „Raster falsch orientiert“, „nicht nur 90 grad“): Gradfeld,
  Knopf 90° (D), runder Griff, Pfeil links/rechts 0,25°. Länge für Endstücke: Querstriche an den Enden der mittleren
  Linie ziehen (gilt für alle Linien), Doppelklick darauf = wieder ganz. Ein Vorschlag des Finders, der mehr als 20°
  von der gemerkten Ausrichtung abweicht, wird nicht genommen.
  BSH = „BSH“ oder „Brettschicht…“ in der Holzart. Bei BSH oder bekannter Lamellendicke holt der Editor beim Öffnen
  einen Vorschlag (GET /api/fugen, fugen.finden über bilder.py fugen: Profil quer zu den Linien, Kamm, je Fuge
  einzeln nachgerückt, Randfugen weiter außen gesucht) und legt ihn als offene Vorlabel an (q fugen), nur wenn das Foto
  noch offen ist und keine Fuge hat. An echten Fotos (B021, B007, Vorschau ohne Zuschnitt): innere Fugen getroffen,
  Balkenkanten teils mit; B025 (nur eine Fuge sichtbar) kein Vorschlag (braucht drei). Schwelle MIN_GUETE 6 an
  künstlichen Bildern gewählt, an echten nicht geeicht.
- Fuge ist Trainingsklasse, keine Fehlstelle: auswertung.py zählt sie nicht (AUSGEBLENDET, Klassennamen per
  --namen data.yaml, sonst Kodytek 0-9). Eine Fehlstellen-Ausgabe für Kunden gibt es noch nicht; dort später ebenso.
- Vorlabel mit wenigen Punkten (Jan 28.11.2026 „sonst schwer zu korrigieren“): vorlabeln.vereinfachen (Douglas-Peucker,
  Toleranz relativ zur Objektgröße). Stufen grob (Vorgabe, etwa 8 bis 24 Punkte), mittel, fein; neue Vorlabel tragen
  ihre Stufe als v. Jedes offene Vorlabel vereinfacht der Server beim Ausliefern nach seiner Stufe (kette.fuer_editor). Im Editor sind bei bis zu 26
  Punkten alle Punkte Griffe und Ziehen bewegt nur den einen Punkt; gezeichnete Umrisse (ab 28 Punkte) wie bisher.
- Vorlabel-Menü ··· (Jan 28.11.2026): Mindest-Konfidenz (Schieber, Vorgabe 25 %, geht als conf= an yolo), Umriss
  grob/mittel/fein (gezeichnet), Klassen aufklappbar. Der Browser merkt sich die Wahl (localStorage vlEinst), das
  Modell-Etikett zeigt „·“ bei Abweichung. Das Menü erscheint auch, wenn der Mac nicht erreichbar ist. Knopf und Menü
  stehen zusätzlich im Kopf neben der Balkenwahl (Jan fand sie in der Bilderleiste nicht). Eine Modellwahl im Menü
  merkt der Browser (vlModell). altholz-1 (Ablaufprobe, keine Prüfzahl) wählt der Mac nicht von selbst. Server prüft (vorlabeln.einstellungen_pruefen). Wirkt erst, wenn der Mac
  den neuen Code hat (rsync aufnahme/, launchctl kickstart); ein alter Mac ignoriert die Felder.
- Geprüft: Tests (test_fugen, test_vorlabeln, test_auswertung, test_neurolign_server), node --check, Ruff. Nicht
  geprüft: Bedienung im Browser (kein Browser auf dem Server), echter Vorlabel-Lauf auf dem Mac mit den neuen Feldern,
  Finder an Zuschnitten echter BSH-Fotos. Python wirkt erst nach systemctl --user restart fehlstellenscan-neurolign.
- Claude-Vorlabel (claudelabel.py) dünnt weiter auf 120 Punkte aus; was über 60 liegt, vereinfacht der Server beim
  Ausliefern.

## Labeln: Rückmeldung Jan nach B023 S1 001 (28.11.2026, 39 Befunde)
- Ebenfalls NICHT COMMITTET (Sammel-Commit, Pfade aufnahme/seite/labeln.js, labeln.html, massstab.js, labeln.css).
- Tempo: form, mass, mitte haben einen Zwischenspeicher bis Ende der Aufgabe (Microtask leert, Schlüssel b, l, r, g, w,
  Foto). Grund war doppelt() je Objekt gegen alle anderen bei jedem Zeichnen, nicht offene Befunde. Gemessen an B023
  (39 Objekte, Testkopie): bildZ 907 ms -> 45 ms. Schieben zeichnet höchstens einmal je Bildschirmbild.
- Schilder kleben am Bild (vorher am Ausschnitt geklemmt, wanderten beim Schieben).
- Enter hält Ausschnitt und Zoom: nach eigenem (schon geprüftem) Befund das nächste offene im Ausschnitt, sonst nur
  abwählen; nach Bestätigen das nächste offene im Ausschnitt, erst ohne eines dort das erste offene (mit Hinschieben).
- Zollstock = Messmodus: Befunde gesperrt (Klick setzt neuen Zollstock, Ziehen schiebt, keine Taste ändert Befunde),
  Entf löscht ihn, Aus (L, Knopf, Esc) löscht ihn auch. Zahlen als skalierte Schrift (bei starkem Zoom liefen Ziffern
  ineinander).
- Geprüft per Playwright an einer Kopie mit B023 (scratchpad, Port 8899 nur lokal): Abläufe oben, keine JS-Fehler,
  test_kette. Nicht geprüft: Touch, Mac.
- Formen: beim Zeichnen Gruppe Polygon/Ellipse/Rechteck neben dem Knopf (wie die Rasterweiten), Tasten P, E, Q
  (auch außerhalb des Zeichnens), N nimmt die letzte Form (localStorage nl-form). Aufziehen, Umschalt = Kreis/Quadrat,
  Alt = von der Mitte, unter 6 px Bildschirm nichts. Ergebnis ist ein normaler Umriss b (Rechteck mit Ecken als
  Punkten, nicht neu verteilt).
- Nummern je Bauteilseite: Foto-Seite 1-4 = A-D, A.01 ff. über alle Fotos dieser Seite des Balkens (Fotoreihenfolge,
  im Foto entlang der langen Bildseite), Fugen F1, F2. Gerechnet, nicht gespeichert (verschiebt sich, wenn weiter
  vorn ein Befund dazukommt); Fotos mit 25 % Überlappung zählen denselben Befund doppelt. Mit Seite folgen Liste und
  Enter der Nummer, ohne Seite (Kodytek) wie bisher Buchstaben nach Konfidenz.
- Geprüft per Playwright an der Kopie (Formen, Nummern über zwei Fotos, 1440/390 ohne Überlauf, axe ohne Befund).
- Offen: Loch gegen umliegende Druckstelle des Verbindungsmittels (Klassenfrage, Labelrichtlinie, Gruppe); ID nach
  Konstruktionsart (BSH/KVH); später Toleranzaufschlag für relevant/nicht relevant (19,8 mm gemessen, Grenze 20 mm ->
  trotzdem relevant); feste, gespeicherte Nummern statt gerechneter, falls die Doku stabile Nummern braucht.
