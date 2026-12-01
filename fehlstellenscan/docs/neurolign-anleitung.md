# Neurolign bedienen (Labeln-Seite des Projekts)

Stand 01.12.2026. Nachschlagen für Fragen zur Bedienung, auch für Rüdiger. Gilt für https://neurolign.meldro.de.
Jeder Knopf zeigt seinen Namen als Tooltip (Maus drauf halten), Tastenkürzel stehen in Klammern dahinter.

## Anmeldung und Rechte
- Adresse: https://neurolign.meldro.de, im Browser am Rechner oder Handy. Labeln geht am Rechner am besten.
- Benutzername klein geschrieben: jan, henri oder felix. Das Passwort gibt Jan jedem persönlich, es steht nirgends
  im Chat. Der Browser fragt einmal und kann es sich merken. Falsches Passwort: Fenster kommt erneut.
- Neue Anmeldung (gebaut 01.12.2026, gilt erst, wenn Jan umgestellt hat, docs/neurolign-anmeldung.md): eigene Seite
  mit Scanner statt Browserfenster. Erster Weg ist der große runde Knopf: Face ID (iPhone), Touch ID (Mac) oder
  Windows Hello. Dafür das Gerät einmal einrichten: mit dem Schlüssel-Knopf Name und Passwort eingeben, danach fragt
  die Seite „Face ID einrichten?“ (runder Knopf mit Plus; Pfeil heißt später). Das Gesicht bleibt auf dem Gerät,
  Neurolign speichert nur einen Schlüssel. Angemeldet bleibt man 30 Tage. Nach 8 falschen Passwörtern 15 Minuten
  Pause.
- Konto: runder Knopf mit dem Anfangsbuchstaben rechts oben. Zeigt die eingerichteten Geräte (dieses Gerät mit
  cyanfarbenem Punkt, auch am Knopf), Gerät hinzufügen, Gerät entfernen (Mülleimer), Abmelden (Pfeil aus der Tür).
- Alle drei dürfen dasselbe: Balken anlegen und ändern, Fotos hochladen und verwerfen, labeln, vorlabeln,
  Training starten. Alle sehen alle Balken.
- Jede Änderung trägt den Namen der Person (wer ein Objekt angelegt und wer es zuletzt geändert hat).
  Speichern zwei Leute dasselbe Foto, bekommt der Zweite einen Fehler mit dem Namen des Ersten statt eines stillen
  Überschreibens. Dann Seite neu laden und die Änderung noch einmal machen.

## Seiten (Leiste oben)
- Aufnahme: Balken wählen oder mit + neu anlegen (Maße, Holzart, Name). Fotos hochladen: ··· oben rechts
  (Einrichtung), dann „Foto vom Mac“, gilt für den aktuellen Abschnitt; JPEG, PNG oder HEIC, je bis 40 MB.
  Fotografieren mit dem iPhone geht nur an Jans Mac, auf der Webseite zeigt das Handy-Symbol „nicht verbunden“.
- Galerie: eine Karte je Balken, sortiert nach Training, Prüfung und Nur Test. ··· an der Karte: Aufnahme,
  Labeln, Vorlabeln, Bearbeiten, Balken löschen. Mehrere Balken wählen: Strg- oder Umschalt-Klick, mit der
  Tastatur Leertaste auf der Karte; unten erscheint eine Leiste zum gemeinsamen Vorlabeln. Gelöschter Balken:
  Strg Z holt ihn zurück. Klick auf die Karte öffnet den Körper, ohne Körper die Aufnahme.
- Körper: der Balken räumlich aus seinen Fotos. Hand verschiebt (H), Globus dreht (G), auch mit den Pfeiltasten.
  Einzelaufnahmen ohne Abschnitte haben keinen Körper.
- Labeln: hier wird markiert (unten).
- Training, links „Daten“: nur von Menschen bestätigte Fotos zählen. Farbleiste = Objekte in Training (hell),
  Prüfung (cyan) und Nur Test (magenta, der Härtetest: nie im Training, alle Modelle werden darauf verglichen).
  Prüfliste darunter: gelbes Dreieck = Aufteilung taugt so nicht (z. B. keine Prüfung, Klasse fehlt in der
  Prüfung). „Vorschlag Aufteilung“ verteilt die Balken so, dass je Klasse etwa 20 % in der Prüfung liegen (Haken
  übernimmt, Pfeil zurück holt die alte Aufteilung). Teil je Balken in der Tabelle unten; ein Schloss heißt: mit
  dem Balken wurde schon trainiert, sein Teil bleibt. Immer ganze Balken, nie einzelne Fotos (Nachbarfotos überlappen).
- Training, rechts „Modelle“: oben ein neues Training (Start = Grundmodell oder ein eigenes Modell zum
  Weitertrainieren, Dauer, Datensätze, Dreieck startet). Rechnet auf Jans Mac; ist er nicht erreichbar, ist der
  Start gesperrt und die Liste zeigt den letzten bekannten Stand. Vor dem Start holt der Mac alle Labels vom Server.
  Liste: alle Modelle mit Startmodell, Zahl der Fotos (Leiste: grau unverändert, gelb Label seitdem geändert, cyan
  Teil geändert, grün neu bestätigt, rot nicht mehr dabei), Güte und Recall je häufiger Klasse auf dem Härtetest.
  Blass = auf einem anderen Härtetest geprüft, nicht vergleichbar. Umrandet = bestes Modell dieser Klasse.
  Klick auf einen Namen: Stammbaum, Prüf- und Härtetest-Balken, Verlauf, Recall und Precision je Klasse und je
  Foto ein Kästchen, ob es seit dem Training geändert wurde. Verzweigungs-Symbol: mit den heutigen Daten von diesem
  Modell weitertrainieren.

## Labeln
- Alle Tasten auf einen Blick: Taste ? oder Tastatur-Knopf am Ende der Werkzeugleiste.
- Balken wählen: Feld oben (W). Fotos wechseln: Bilderleiste unten oder Bild auf / Bild ab. Das nächste und vorige
  Foto lädt Neurolign im Hintergrund vor, der Wechsel geht darum sofort.
- Rechts bzw. am Handy unter dem Bild: Liste der Objekte des Fotos. „0 von 6 geprüft“ zählt, was schon bestätigt
  ist. Vorlabel und unsichere Objekte haben ein Warndreieck und eine Prozentzahl.
- Prüfen: Objekt anklicken, Klasse und Umriss ansehen, Enter (Haken „Stimmt“) bestätigt und springt zum nächsten.
  Sind alle geprüft, speichert Enter das Foto. Sonst speichert S. Ein noch nie gespeichertes Foto ohne Befund
  speichert erst das zweite Enter (Hinweis „Kein Befund …“), damit kein Foto aus Versehen als fehlerfrei gilt.
  Eine Lichtlinie über das Bild heißt: gespeichert (beim ersten Laden eines großen Fotos läuft sie, bis es da ist).
- Klasse ändern: Zahlentaste 1 bis 9 oder Klick in der Klassenliste. Löschen: Entf. Neues Objekt: N, dann Punkte
  setzen, Enter schließt. Esc bricht ab.
- Risse, Riss Klebefuge und Fuge sind Linien mit einer Breite statt Flächen.
- Klebefugen-Raster (F, Knopf mit drei Lamellen): parallele Linien über das Brettschichtholz legen. Oben stehen
  Anzahl, Abstand (mm) und Winkel; Anzahl und Abstand eintippen, Enter. Ziehen an einer Linie verschiebt alle,
  Ziehen an der letzten Linie stellt den Abstand ein (die erste bleibt stehen), das Quadrat in der Mitte verschiebt
  nur diese eine Linie (für anders dicke Randlamellen), runder Griff dreht, D dreht um 90°. Enter übernimmt alle
  Linien als Klasse Fuge und ersetzt die alten Fugen des Fotos. Außerhalb des Rasters verschiebt Ziehen an einer
  Fuge die ganze Linie.
- Ansicht: + und - zoomen, 0 zeigt das ganze Bild, U blendet Umrisse aus, Pfeiltasten schieben.
- Messen: R Raster, L Zollstock (zwei Klicks; auf einem Foto echte Länge in cm eingeben, Enter übernimmt sie als
  Maßstab für den Balken).
- Rückgängig Strg Z, wiederholen Strg Y. Foto verwerfen (z. B. nur Hintergrund): in der Bilderleiste Entf,
  Strg Z holt es zurück.
- Was wie markiert wird, steht in der Labelrichtlinie (Entwurf, wird zu dritt festgelegt).

## Vorlabeln
Ein Modell schlägt Umrisse vor, wir prüfen sie danach wie oben. Vorlabel sind offen, bis jemand sie bestätigt.
- Knopf Zauberstab: im Kopf von Labeln für den ganzen Balken, in der Bilderleiste für ein Foto, in der Galerie
  im ··· der Karte oder in der Leiste für mehrere Balken. Ring = läuft, Haken = fertig, Ausrufezeichen = Fehler.
- Schloss: Balken in Prüfung oder Nur Test werden nicht vorgelabelt (sonst wäre die Prüfung verfälscht).
- Das normale Modell rechnet auf Jans Mac. Ist er nicht erreichbar, ist der Knopf durchgestrichen und gesperrt.
- ··· neben dem Modellnamen öffnet die Einstellungen: anderes Modell (Stern = das, was der Mac selbst nimmt),
  KI-Sicht, Prüf- und Testbalken einmal mit einbeziehen, Mindest-Konfidenz (Schieber, Vorgabe 25 %),
  Umriss grob / mittel / fein (wie viele Punkte ein Vorschlag hat; grob ist leichter zu korrigieren), Klassen.
  Der Browser merkt sich die Wahl; weicht sie von der Vorgabe ab, steht „·“ hinter dem Modellnamen. Esc schließt.
- KI-Sicht (Auge im Menü): Claude sieht sich die Fotos an und schlägt Umrisse vor. Rechnet auf dem Server, geht
  also auch ohne Jans Mac, kostet aber Geld. Vor dem Start erscheint eine Klappe mit Fotozahl und geschätzten
  Kosten: Haken startet, Kreuz oder Esc nicht. Läuft sie, steht im Menü ein Stopp-Knopf.

## Häufige Fragen
- Knopf grau oder durchgestrichen: Jans Mac ist nicht erreichbar (Vorlabeln mit Modell, Training). KI-Sicht geht.
- „Fremde Herkunft“ oder „Nicht erlaubt“: Seite neu laden; hilft das nicht, Jan fragen.
- Fehler beim Speichern mit einem Namen: jemand anderes hat dasselbe Foto gespeichert, neu laden.
- Labels löschen ist nicht endgültig: Strg Z, solange die Seite offen ist; außerdem führt der Server zu jedem
  Foto einen Verlauf aller gespeicherten Stände.
