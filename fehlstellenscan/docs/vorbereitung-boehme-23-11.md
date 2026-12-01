# Vorbereitung Mo 23.11.2026: Henri 9:00, Prof. Böhme 9:30

Stand 22.11.2026, für Jan und Henri. Grundlage: Exposé vom 04.11., docs/plan-erster-test-altholz.md,
docs/entwurf-aufnahme-apparatur.md, docs/recherche-hardware-training.md und unsere Kodytek-Läufe. Was mit
**Vorschlag** markiert ist, ist noch nicht entschieden.

## Auf einen Blick

- Es ist das erste richtige Gespräch mit Böhme (1 h online). Er kennt das Exposé (Lamellen vor der Keilzinkung).
- Neu seit dem Exposé: Die TU bietet an, dass wir die Software machen und sie Ausrüstung und Material stellt. Thema
  wäre ein Altholz-Scanner, mit Ausblick auf BSH- oder KVH-Werke.
- Wir entscheiden nicht morgen, sondern nach einem kurzen Machbarkeitstest: Fotos bei Felix (Fr 27.11.), labeln,
  trainieren, auswerten. Trägt es, sagen wir der TU zu und wechseln das Thema. Sonst weiter wie im Exposé.
- Von Böhme brauchen wir: Okay für diesen Weg mit Entscheidungspunkt, und dass ein Themenwechsel im Modul geht.
- Der Kern bleibt in beiden Fällen gleich: KI erkennt Fehlstellen auf Fotos, wir prüfen das ehrlich gegen eine
  Referenz an Holz, das das Modell nie gesehen hat.

---

## 1. Ablauf morgen

### 9:00 bis 9:30 mit Henri

1. Fahrplan durchgehen (Abschnitt 2) und einig werden: Test, Erfolgskriterium, Termine.
2. Offene Punkte klären, die Böhme fragen könnte (Abschnitt 7), vor allem: Was genau bietet die TU an, und was
   ist der Referenzscanner?
3. Rollen im Call: Wer stellt vor, wer erklärt das Fachliche (Sortierung, Holz), wer zeigt Bilder?
   **Vorschlag:** Jan führt durch und zeigt Modell und Bilder, Henri übernimmt Sortierung, Holzmerkmale und
   Praxis (Werke, Microtec-Gespräch).
4. Bildschirm vorbereiten: zwei, drei Ergebnisbilder (Masken auf Kodytek, Kartenausschnitt vom Felix-Balken).

### 9:30 bis 10:30 mit Böhme (Tagesordnung zum Vorschlagen)

1. Kurz: wo wir stehen (5 min)
2. Neue Gelegenheit TU und warum Altholz (10 min)
3. Plan: Machbarkeitstest mit Entscheidungspunkt (10 min)
4. Seine Fragen und Einschätzung (20 min)
5. Was wir von ihm brauchen, nächste Schritte, nächster Termin (10 min)

---

## 2. Der Fahrplan: zwei Wege, ein Test

```
                 Machbarkeitstest Altholz
          (Fotos 27.11. -> labeln -> trainieren)
                           |
             trägt es? (Kriterium vorher festlegen)
              /                                \
            ja                                 nein
   Weg A: Altholz-Scanner                Weg B: Exposé wie geplant
   mit der TU (Software von uns,         Lamellen vor der Keilzinkung,
   Ausrüstung und Material von TU),      BSH- und KVH-Werke anfragen,
   Ausblick BSH/KVH                      Versuche mit Lamellen
```

### Warum Altholz zuerst (unsere Gründe)

1. **Ausrüstung und Material:** Die TU stellt beides, wir bringen die Software. Im Exposé müssten wir Lamellen
   erst als Spende bei Werken anfragen.
2. **Referenz:** Es gibt einen funktionierenden Scanner im Einsatz, dessen Funktion belegt ist. Daran können wir
   unser Ergebnis messen.
3. **Schwer zuerst:** Altholz ist schwieriger als frische Lamellen (Schmutz, Farbe, Nägel, Verwitterung, alte
   Verbindungen). Wer Altholz kann, kommt mit frischen Lamellen leichter zurecht als umgekehrt.
4. **Lücke:** Einen öffentlichen Altholz-Datensatz gibt es nach unserer Recherche nicht. Ein sauber gelabelter
   eigener Datensatz ist schon für sich ein Ergebnis.
5. **Anknüpfung an der HNEE:** WIn-Altholz (FNR, von der HNEE koordiniert, abgeschlossen) hat einen
   NIR-Handscanner für die Altholzkategorien gebaut und einen Wiederverwendungsindex mit dem Baustein „Schäden“.
   Unser optischer Scanner würde genau diesen Baustein liefern.

### Der Machbarkeitstest

| Schritt | Wann (Vorschlag) | Wer | Ergebnis |
|---|---|---|---|
| Klassenliste und Leitfaden (1 Seite) | bis Do 26.11. | Jan, Henri | Was labeln wir, und wo ist die Grenze? |
| Fotobox besorgen, umbauen, Probebilder | bis Do 26.11. | Jan | feste App-Werte, Kalibrierbild |
| Fotos bei Felix auf der Arbeit | Fr 27.11. | alle | viele verschiedene Balken, alle Seiten |
| Erste 50 Bilder labeln, Zeit messen | Wochenende danach | Jan, Henri | Aufwand pro Bild, Hochrechnung |
| Rest labeln, 20 Bilder doppelt | bis etwa 06.12. | alle | Datensatz, Einigkeit zwischen uns |
| Training auf dem Mac | etwa 07. bis 10.12. | Jan | Modell, Zahlen je Klasse |
| Auswertung, Entscheidung, Böhme und TU informieren | etwa 11.12. | alle | Weg A oder Weg B |

Aufwand laut Plan (Schätzung): 1 Tag Fotos, 2 bis 5 Personentage Labeln, 1 bis 2 Tage Datensatz und Training.

### Erfolgskriterium (Vorschlag, vor dem Labeln festlegen)

Vorher festlegen ist wichtig, sonst redet man sich jedes Ergebnis schön. Gemessen nur an Balken, die nicht im
Training waren:

1. **Häufige, gut sichtbare Klassen** (Äste, Bohr- und Nagellöcher, sichtbare Nägel und Schrauben): Das Modell
   findet einen klar überwiegenden Teil (Zielwert gemeinsam festlegen, z. B. Recall um 0,7) bei vertretbaren
   Fehlalarmen.
2. **Lernkurve steigt:** Training mit der Hälfte der Bilder gegen alle Bilder. Wird es mit mehr Bildern deutlich
   besser, lohnt sich mehr Aufwand, und das Thema trägt über ein Projektsemester.
3. **Typische Fallen im Griff:** Schmutz, Farbe, Fugen und Maserung werden nicht massenhaft als Riss gemeldet
   (genau das ist auf Felix' BSH-Balken passiert, siehe 4.8).
4. **Labeln ist leistbar:** Die Zeit pro Bild passt zu unserer Zeit (mindestens ein Arbeitstag pro Woche und Person
   laut Exposé).

Seltene Klassen (Fäule, Insektenfraß, alte Verbindungen) entscheiden den Test nicht. Mit wenigen Dutzend
Beispielen lernt das Modell sie kaum, das wäre Arbeit für das eigentliche Projekt.

Außerhalb des Modells gehört zur Entscheidung: Was genau stellt die TU (Gerät, Material, Zeitraum), wem gehören
die Ergebnisse, und passt der Wechsel formal ins Modul (Böhme).

---

## 3. Der Pitch für Böhme

### Kernbotschaft (zwei Sätze)

> Die TU bietet uns an, die Software für einen Altholz-Scanner zu entwickeln, und stellt Ausrüstung, Material und
> einen funktionierenden Referenzscanner. Bevor wir zusagen, prüfen wir in etwa zwei Wochen mit einem kleinen
> eigenen Datensatz, ob unsere Methode bei Altholz trägt. Wenn ja, wechseln wir das Thema, wenn nein, machen wir
> wie im Exposé weiter.

### Gesprächslinie

1. **Wo wir stehen (Ergebnis zeigen, nicht erzählen).** Wir haben YOLO auf dem großen offenen Datensatz von
   Kodytek trainiert (rund 16.000 Trainingsbilder, 10 Merkmalsklassen). Ergebnis: mAP50 0,75, also auf dem
   Niveau veröffentlichter Arbeiten. Ein zweites Modell zeichnet statt Kästen den Umriss jeder Fehlstelle, genauso
   gut. Den Umriss brauchen wir, weil die Norm Äste am kleinsten Durchmesser misst. Bild zeigen.
2. **Erster Blick auf echtes Altholz.** Wir haben das Modell auf ein Streifenbild eines alten BSH-Balkens
   losgelassen. Äste, die es findet, sitzen richtig und haben plausible Maße (7 bis 21 mm). Aber es hält die
   Klebefugen für Risse und übersieht etliche Äste. Schluss: Ein Modell aus frischem Schnittholz reicht für Altholz
   nicht, es braucht eigene Bilder. Das ist genau der Test, den wir jetzt machen wollen.
3. **Die Gelegenheit.** TU-Angebot, Gründe 1 bis 5 aus Abschnitt 2, kurz.
4. **Der Plan.** Machbarkeitstest mit Datum und Kriterium. Klare Ansage: Wir wechseln nur, wenn die Zahlen es
   hergeben.
5. **Was gleich bleibt.** Methode (Erkennen, Verorten, Vergleich mit Referenz an unbekanntem Holz), Ziel
   (niedrigschwellige Technik), Übertragbarkeit auf BSH- und KVH-Lamellen als Ausblick.
6. **Die Bitte.** Siehe nächste Liste.

### Was wir von Böhme brauchen

1. Sein Okay für den Weg mit Entscheidungspunkt.
2. Formal: Geht ein Themenwechsel im laufenden Modul, und reicht dann ein angepasstes Exposé?
3. Kooperation mit der TU: Gibt es aus seiner Sicht etwas zu beachten (Rechte an Ergebnissen, Vereinbarung,
   Nennung der HNEE)?
4. Kontakt zu WIn-Altholz an der HNEE (wer, ansprechbar?).
5. Fachlich: Nach welchen Regeln wird Altholz sortiert, wenn es wieder verbaut werden soll? Welche Merkmale sind
   ihm am wichtigsten?
6. Nächster Termin, etwa nach der Entscheidung Mitte Dezember.

### Mögliche Fragen und ehrliche Antworten

| Frage | Antwort |
|---|---|
| Was ist dann die Forschungsfrage? | **Vorschlag:** Wie zuverlässig erkennt und verortet eine KI-gestützte Bilderkennung Fehlstellen an Altholzbalken, verglichen mit dem Referenzscanner und einer sorgfältigen Sortierung von Hand? Unterfragen: Welche Altholzmerkmale sind auf Fotos erkennbar, welche nicht? Wie viel bringt das Vortraining auf frischem Schnittholz (Kodytek)? Was lässt sich auf frische Lamellen übertragen? |
| Ist das in einem Semester zu schaffen? | Training kostet Stunden, nicht Tage. Der Engpass ist das Labeln. Deshalb messen wir die Zeit an den ersten 50 Bildern und rechnen hoch, bevor wir zusagen. |
| Was kann eine Kamera grundsätzlich nicht? | Verdeckte Nägel, innere Fäule, Festigkeit und die Altholzkategorien A I bis A IV (Holzschutzmittel sind Chemie, nicht Farbe). Dafür braucht es Metalldetektor, NIR oder andere Verfahren. Wir sagen das offen und beschränken uns auf sichtbare Merkmale. |
| Handyfotos, ist das nicht zu einfach? | Für den Machbarkeitstest bewusst: billig und schnell. Licht und Abstand sind durch die Fotobox fest. Für den echten Scanner müssen die Trainingsbilder später mit der Kamera und dem Licht des Scanners entstehen. |
| Was, wenn der Test schiefgeht? | Dann bleiben wir beim Exposé. Verloren ist wenig: Klassen, Labelwerkzeug, Datensatz-Skripte und das Kodytek-Modell nutzen wir auch für Lamellen. |
| Wie vergleicht ihr fair? | Aufteilung nach Balken, nicht nach Bild. Testbalken sieht das Modell nie. Vergleich gegen Referenzscanner und Handerfassung nach DIN 4074-1 (Merkmale und Messregeln, ohne Sortierklasse). |
| Warum YOLO? | Verbreitet in der Holzfehler-Forschung, schnell, frei verfügbar, läuft auf einfacher Hardware. Bei Weitergabe an Dritte müssen wir die Lizenz prüfen (AGPL), Alternativen gibt es. |
| Gibt es das nicht schon? | Für frische Lamellen ja (Microtec, WEINIG), teuer. Für Altholzbalken optisch haben wir kein Produkt in Deutschland gefunden. Am nächsten: Urban Machine (USA, entnagelt Altholz) und eine Cornell-Arbeit 2025 (Volltext gesperrt, nicht geprüft). |

### Fallen im Gespräch

- Nicht überverkaufen. mAP50 0,75 gilt für Kodytek-Bilder, nicht für Altholz. Für Altholz haben wir noch keine Zahl.
- Wenn er nach Details zum TU-Angebot fragt, die wir nicht kennen: offen sagen und nachliefern.
- Nicht in Technik verlieren (Epochen, Optimierer). Er will Frage, Methode, Machbarkeit und Zeitplan.

---

## 4. Grundlagen einfach erklärt

### 4.1 Was YOLO macht

YOLO ist ein neuronales Netz, das in einem Bild Dinge findet und benennt. Es gibt zwei Arten:

- **Erkennung (Box):** Ein Kasten um jede Fehlstelle, dazu Klasse („toter Ast“) und Sicherheit (Konfidenz, 0 bis 1).
- **Segmentierung (Maske):** Statt des Kastens der genaue Umriss. Daraus lassen sich Maße rechnen, z. B. der
  kleinste Durchmesser eines Astes. Unser Seg-Modell erkennt gleich gut wie das Box-Modell.

Das Netz „weiß“ nichts über Holz. Es lernt nur aus Beispielen, die wir ihm zeigen. Deshalb sind die Beispiele (die
Labels) das Wichtigste am ganzen Projekt.

### 4.2 Der Weg vom Foto zum Modell

```
1 Aufnehmen -> 2 Klassen festlegen -> 3 Labeln -> 4 Aufteilen -> 5 Trainieren -> 6 Auswerten
                                          ^                                          |
                                          +---- 7 Fehler ansehen, Labels verbessern -+
```

1. **Aufnehmen:** gleichbleibende Fotos (Abschnitt 5).
2. **Klassen festlegen:** Welche Merkmale unterscheiden wir? Für jede Klasse ein Beispielbild und eine klare
   Grenze („ab wann ist es ein Riss?“). Ohne diese Regeln labelt jeder anders.
3. **Labeln:** In jedem Bild jede Fehlstelle markieren und benennen (Abschnitt 6).
4. **Aufteilen:** Die Bilder kommen in drei Töpfe (4.3).
5. **Trainieren:** Das Netz sieht die Trainingsbilder immer wieder und passt sich an (4.4).
6. **Auswerten:** Auf den Prüfbildern messen, wie gut es ist (4.5).
7. **Schleife:** Fehlerbilder ansehen. Oft liegt der Fehler im Label, nicht im Modell. Später labelt das Modell neue
   Bilder vor, wir korrigieren nur noch. Das spart viel Zeit.

### 4.3 Aufteilung: Training, Validierung, Test

| Topf | Anteil bei Kodytek | Wozu | Vergleich |
|---|---|---|---|
| train | 80 % | Daraus lernt das Modell. | Übungsaufgaben |
| val | 10 % | Nach jeder Runde prüfen wir hiermit, ob es besser wird, und wählen das beste Modell. | Probeklausur |
| test | 10 % | Wird erst ganz am Ende einmal benutzt, für die ehrliche Endzahl. | echte Klausur |

Zwei Regeln, die man leicht falsch macht:

- **Nach Balken aufteilen, nicht nach Bild.** Bilder vom selben Balken sehen sich ähnlich (gleiches Holz, derselbe
  Ast über die Bildgrenze). Landen sie in train und test, kennt das Modell die Prüfung schon, und die Zahl sieht
  besser aus, als sie ist. Bei Kodytek haben wir deshalb nach Gruppen aufgeteilt (vermutlich je ein Brett).
- **Den Test-Topf nicht anfassen,** bis das Modell feststeht. Wer immer wieder am Test misst und nachbessert,
  macht den Test zur Übungsaufgabe. Unser Kodytek-Test ist bis heute unberührt.

Bei wenigen Altholzbalken (etwa 40) heißt das konkret: rund 30 Balken train, 5 val, 5 test. Seltene Merkmale
gezielt auf alle Töpfe verteilen, sonst fehlt eine Klasse in der Prüfung (bei Kodytek: overgrown nur in train).

### 4.4 Training: die wichtigsten Begriffe

- **Epoche:** einmal alle Trainingsbilder gesehen. Kodytek: 21 min je Epoche auf dem Mac, ab etwa Epoche 40 kaum
  noch besser.
- **Überanpassung:** Das Modell lernt die Trainingsbilder auswendig statt das Allgemeine. Man sieht es daran, dass
  der Fehler auf train weiter sinkt, auf val aber steigt. Bei Kodytek leicht ab Epoche 40. Ultralytics merkt sich
  automatisch das beste Modell (best.pt).
- **Vortraining (Transfer):** Wir starten nicht bei null, sondern mit einem Modell, das schon etwas kann. Für
  Altholz vergleichen wir: Start vom Kodytek-Modell (kennt Äste und Risse) gegen Start vom Standardmodell. Das ist
  zugleich eine Forschungsfrage.
- **Modellgröße:** n (nano, klein, schnell) und s (small, etwa dreimal so viel Rechenaufwand). Kodytek mit n war
  an seiner Grenze. Für Altholz: n gegen s vergleichen.
- **Bildgröße (imgsz):** Das Netz verkleinert jedes Bild auf diese Größe. Bei Kodytek haben wir 1280 statt 640
  genommen, sonst wären die Hälfte der Äste unter 16 Pixel geschrumpft. Bei großen Fotos lieber in Kacheln
  schneiden statt verkleinern, sonst verschwinden Nagellöcher.
- **Augmentierung:** Das Programm verändert Trainingsbilder zufällig (drehen, spiegeln, Helligkeit). So lernt das
  Modell mehr aus wenigen Bildern.

### 4.5 Kennzahlen verstehen

- **Precision (P):** Von allem, was das Modell meldet, wie viel stimmt? Niedrig heißt viele Fehlalarme.
- **Recall (R):** Von allen echten Fehlstellen, wie viele findet es? Niedrig heißt viel übersehen.
- **Konfidenzschwelle:** Ab welcher Sicherheit zählt eine Meldung. Höher: weniger Fehlalarme, mehr Übersehenes.
  Das ist genau die Exposé-Frage „lieber übersehen oder lieber zu viel herausschneiden“. Im BSH-Werk wiegt
  Übersehen schwerer.
- **mAP50:** Eine Gesamtnote von 0 bis 1 über alle Schwellen. „50“ heißt: Ein Treffer zählt, wenn Kasten oder Umriss
  zu mindestens 50 % mit dem Label übereinstimmt. Unser Kodytek-Modell: 0,75.
- **mAP50-95:** dieselbe Note, aber mit strengeren Anforderungen an die genaue Lage (50 bis 95 % Übereinstimmung).
  Sagt, wie genau die Form sitzt. Kodytek: 0,46 (Box) bzw. 0,41 (Maske).
- **Verwechslungsmatrix:** Tabelle, welche Klasse für welche gehalten wird. Bei Kodytek: toter Ast als lebender
  Ast in 16 % der Fälle, das ist unsere größte Schwäche.

Kodytek je Klasse (mAP50, Box-Modell): lebender Ast 0,87, toter Ast 0,86, Mark 0,87, Ast mit Riss 0,84, Harz 0,78,
Riss 0,73, Quartzity 0,63, Bläue 0,31 (nur 12 Prüfobjekte). Muster: Was häufig ist und klar aussieht, lernt das
Modell gut. Was selten ist oder unscharfe Ränder hat, schlecht.

### 4.6 Der Überanpassungstest vorab

Bevor das große Training startet, trainieren wir mit 20 Bildern und prüfen an genau diesen 20. Das Modell muss sie
fast perfekt lernen (bei uns mAP50 0,97). Wenn nicht, ist beim Umwandeln der Labels etwas kaputt (z. B. Kästen
verschoben). Kostet 10 Minuten und erspart einen nutzlosen Nachtlauf. Für Altholz genauso machen.

### 4.7 Was wir aus Kodytek gelernt haben

1. **Viele Fehler sind Label-Fragen, nicht Modell-Fragen.** Kleiner Ast, lebend oder tot? Da sind sich auch Menschen
   uneinig. Klare Klassengrenzen von Anfang an.
2. **Nicht alles Sichtbare war markiert** (ein Bild „ohne Fehler“ zeigt einen dunklen Streifen). Das Modell lernt
   dann: „das ist kein Fehler“. Bei uns: jedes sichtbare Merkmal markieren.
3. **Seltene Klassen bringen nichts:** overgrown hatte 10 Beispiele, Bläue 96. Faustregel aus der Recherche
   (Schätzung): 200 bis 500 Beispiele je Klasse für erste brauchbare Ergebnisse, unter etwa 50 kaum etwas.
4. **Mehr vom Gleichen hilft wenig:** 16.000 Bilder brachten nicht mehr als veröffentlichte Arbeiten mit 3.500.
   Vielfalt schlägt Menge.
5. **Masken eng zeichnen:** Die Kodytek-Masken sind mit dem Pinsel großzügig gemalt, Maße daraus fallen zu groß aus.
   Wer messen will, muss eng labeln.
6. **Auflösung zählt:** Kleine Fehler dürfen nach dem Verkleinern nicht unter etwa 8 bis 16 Pixel fallen.

### 4.8 Was der Felix-Balken gezeigt hat

Kodytek-Modell auf einem alten BSH-Balken (6,5 m, Handy-Streifenbild): 196 „Risse“, davon 137 genau auf den
Klebefugen. Äste richtig verortet, aber etwa 4 übersehen auf 6 gefundene (grob, Meter 1 bis 2), niedrige
Konfidenzen. Lehre: Das Modell kennt nur, was es gesehen hat. Fugen, Schmutz, altes dunkles Holz muss es aus
eigenen Bildern lernen.

---

## 5. Worauf es bei den Aufnahmen ankommt

Grundsatz: Das Modell soll Fehlstellen lernen, nicht Licht, Kamera oder Hintergrund. Alles, was nicht Holz ist,
muss in jedem Bild gleich sein.

**Gleich halten**
- Licht: geschlossene Fotobox mit eigenen LEDs, kein Hallen- oder Sonnenlicht.
- Abstand und Winkel: Box liegt auf dem Balken, Handy auf der Box, Blick senkrecht (bei der 40-cm-Box 25 cm Höhe,
  rund 22 Pixel je mm, feiner als Kodytek).
- Kamera: feste Werte für Belichtung, Weißabgleich, Fokus, immer dieselbe Linse, kein HDR, kein Nachtmodus. Eine
  App, die das sperrt (Probe vorher).
- Hintergrund neben den Kanten schwarz.

**Vielfalt hineinbringen**
- Viele verschiedene Balken statt viele Bilder von wenigen (lieber 40 Balken als 300 Bilder von fünf).
- Alle Seiten, auch verschmutzte, angestrichene, kaputte Stücke. Auch Flächen ohne Fehler.
- Seltene Merkmale gezielt suchen (Insektenfraß, Fäule, alte Verbindungen, Nägel), sonst bleiben sie unlernbar.

**Ordnung halten**
- Jeder Balken eine Nummer, erstes Bild jeder Seite eine Karte mit Nummer und Seite („Klappe“).
- Balkendaten einmal erfassen (Länge, Höhe an drei Stellen, Holzart, Notiz), Zuordnung über die Uhrzeit.
- Morgens ein Kalibrierbild (Maßband oder Schachbrett), dann ist der Maßstab für alle Bilder bekannt.
- Etwa 30 % Überlappung zwischen Bildern einer Seite (Schritt 25 cm).

**Wahrheit festhalten**
- Was man vor Ort sieht, aber im Foto schwer erkennt (Nagel unter Farbe, weiche Stelle), gleich notieren.
  Ein Handmetalldetektor wäre die Wahrheit für Nägel.

Zeit grob: 10 bis 15 Minuten je Balken mit Drehen.

---

## 6. Labeln: wie es läuft

**Werkzeug:** X-AnyLabeling mit SAM. SAM schlägt nach einem Klick einen Umriss vor, wir korrigieren nur. Ohne
Hilfe kostet ein Umriss rund 80 Sekunden, mit Vorschlag geschätzt 15.

**Klassen (Vorschlag aus dem Testplan, gemeinsam festlegen):** Ast, Bohrloch, Nagel/Schraube, Nagelloch, Riss,
Farbe/Beschichtung, Fäule/Verfärbung, Insektenfraß, alte Verbindung (Zapfenloch, Kerve), Verschmutzung. Neu dazu
nach dem Felix-Balken: **Fuge** (bei BSH-Altholz), damit das Modell sie nicht für Risse hält.
Weniger Klassen sind besser als zu feine. Lebend/tot beim Ast nur, wenn wir es für die Sortierung brauchen.

**Regeln**
1. Jedes sichtbare Merkmal markieren, auch kleine. Was nicht markiert ist, gilt für das Modell als „kein Fehler“.
2. Umriss eng an die Fehlstelle, nicht großzügig.
3. Unsicher? Nicht raten, sondern Bild merken und gemeinsam klären. Die Klärung wird eine Zeile im Leitfaden.
4. Erst 50 Bilder labeln und die Zeit stoppen, dann hochrechnen und aufteilen.
5. 20 Bilder labeln zwei Personen unabhängig. Wo wir uns nicht einig sind, kann auch das Modell es nicht sein.
6. Aufteilung in train/val/test nach Balken, bevor trainiert wird, und dann nicht mehr ändern.
7. Nach dem ersten Training labelt das Modell die nächsten Bilder vor, wir korrigieren.

---

## 7. Mit Henri klären (vor 9:30)

1. **TU-Angebot konkret:** Welche Ausrüstung, welches Material, ab wann, wie lange? Wer ist Ansprechpartner? Gibt
   es einen schriftlichen Ausschreibungstext (Durchsatz, Abmessungen, Merkmale, Genauigkeit)?
2. **Referenzscanner:** Wessen Scanner ist das, was misst er, und dürfen wir seine Ergebnisse als Vergleich nutzen?
   Das ist im Pitch ein starkes Argument, deshalb sollten wir es genau beschreiben können.
3. **Rechte:** Wem gehören Software und Datensatz, wenn TU, HNEE und wir beteiligt sind?
4. **Termin bei Felix 27.11.:** Erlaubnis des Arbeitgebers, Strom, Böcke, wer dreht mit, welches Handy (48 MP ab
   iPhone 14 Pro).
5. **Fotobox:** bestellen wir sie heute? Umbau und Probe bis Donnerstag.
6. **Klassenliste und Erfolgskriterium:** Zielwerte festlegen.
7. **Wer labelt was:** Sortierschulung bei Henri? Er wäre der Richtige für den Leitfaden und die Handerfassung als
   Vergleich.
8. **Weg B nicht einschlafen lassen:** Anfragen an BSH- und KVH-Werke jetzt schon schicken oder erst nach der
   Entscheidung?

---

## Kurzes Glossar

| Begriff | Bedeutung |
|---|---|
| Label | von Hand gezeichneter Kasten oder Umriss mit Klasse, die „richtige Antwort“ fürs Modell |
| Klasse | Art der Fehlstelle, z. B. Ast, Riss, Nagelloch |
| Datensatz | Bilder plus Labels plus Aufteilung |
| train / val / test | Übungs-, Probe-, Endprüfungstopf |
| Epoche | ein Durchgang durch alle Trainingsbilder |
| Überanpassung | Auswendiglernen statt Verstehen |
| Vortraining | mit einem Modell starten, das schon etwas kann |
| Precision / Recall | wie viel Gemeldetes stimmt / wie viel Echtes gefunden wird |
| mAP50 | Gesamtnote 0 bis 1 für Finden und Benennen |
| Konfidenz | Sicherheit des Modells für eine Meldung |
| Kachel | Ausschnitt eines großen Bildes, damit Kleines nicht verschwindet |
| SAM | Hilfsmodell, das beim Labeln Umrisse vorschlägt |
| BSH / KVH | Brettschichtholz / Konstruktionsvollholz |
