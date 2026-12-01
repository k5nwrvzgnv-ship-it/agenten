# Plan: Trainings-Agent (Protokoll, Entwurf 01.12.2026)

Gehört zu docs/recherche-training-optimierung.md (Befund und Rangliste der Experimente). Dieses Dokument legt fest,
wie ein späterer Agent Trainingsexperimente plant, auswertet und dokumentiert. Gebaut ist davon noch nichts. Bau,
neue Pakete und jeder Mac-Lauf brauchen Jans Okay.

## 1. Was der Agent kann und was nicht
| Kann (Claude auf dem Server) | Kann nicht |
|---|---|
| Experimente aus der Rangliste vorschlagen, Hypothese mit Zahl vorher festschreiben | Am Mac trainieren: Jan startet jeden Lauf von Hand (mps, `kreuz.py`, `mac/riss_unet.py`) |
| Befehle für den Mac fertig schreiben (Konfiguration, Seeds, Ordner) | Die GPU im Rechenzentrum nutzen: Zugang, Datenregeln und Kosten sind offen (STATUS.md) |
| Vorhersagen auswerten (`kreuz.py auswerten`, `riss_pixel.py auswerten`, Bootstrap) | Sich selbst trainieren oder sein eigenes Urteil eichen: Claude lernt nicht aus den Läufen |
| Fehler je Objekt sortieren (Ursachen wie in Befund A1), Bilder dafür bauen | Labels bestätigen oder ändern: das machen Menschen in Neurolign |
| Laborbuch führen, Stoppregeln prüfen, Jan fragen | Den Härtetest öffnen oder die Messlatte ändern (nur Jan) |
| Literatur lesen und als Hinweis nennen | Rohbilder holen, Pakete installieren |

Grundsatz wie im ganzen System: Claude denkt, Python rechnet. Alle Zahlen im Laborbuch kommen aus Skripten, nicht aus
Claudes Text.

## 2. Feste Messlatte (Messlatte v1, darf der Agent nicht ändern)
- **Datenstand:** Datensatz kreuz-1 (22 bestätigte Fotos, 605 Objekte), Fingerabdruck je Foto wie aufnahme/modelle.py.
  Die Prüfmenge (Fotos und Labels der Gruppen g1 bis g4) ist eingefroren. Neue bestätigte Fotos dürfen als
  Experiment ins Training (Datenzuwachs), nie in die Prüfmenge von v1. Ein Vergleich gilt nur bei gleicher Prüfmenge.
- **Aufteilung eingefroren:** Gruppen g1 bis g4 wie data/laeufe/kreuz/plaene/plan.json (g1 B021; g2 B009, B013, B027;
  g3 B010, B011, B014, B019; g4 B012, B015, B018, B022). Neue Balken bekommen eine eigene, neue Gruppe g5 usw.,
  bestehende Gruppen werden nie umgebaut.
- **Entscheidungen nur auf den Prüfgruppen:** Jede Konfiguration läuft auf allen vier Gruppen, gezählt wird gepoolt
  (jedes Foto genau einmal von einem Modell, das es nicht gesehen hat). Eine einzelne Gruppe (z. B. nur g2 wie die
  Nachtläufe) reicht für keine Entscheidung. Gezählt wird je Foto (Kacheln zusammengesetzt wie Befund A1), nicht je
  Kachel, damit überlappende Objekte nicht doppelt zählen.
- **Keine Auswahl auf der Prüfgruppe:** In kreuz.py ist die Prüfgruppe zugleich ultralytics' val-Teil; best.pt und der
  Abbruch nach 50 Epochen ohne Besserung richten sich nach ihr, beim U-Net das beste Modell nach Prüfgruppen-F1. Das
  schönt jede Prüfgruppen-Zahl. Darum: feste Epochenzahl (150, Geduld aus, also patience 150), ausgewertet wird last.pt
  bzw. das U-Net der letzten Epoche. best.pt wird nur als Nebenwert berichtet.
- **Härtetest gesperrt:** B023 und B025 werden vorhergesagt und gespeichert, aber nicht ausgewertet. Ausgewertet wird
  er nur an einem Meilenstein, den Jan freigibt (z. B. vor einem Bericht), einmal für das dann gewählte Modell und die
  Referenz. Keine Wahl von Modell, Schwelle oder Epoche am Härtetest. Die bisherigen Härtetest-Zahlen (Ergebnisdokument
  30.11.) sind bekannt und damit verbraucht: Sie zählen ab jetzt als Prüfung, nicht mehr als unberührter Test.
- **Zweiter, versiegelter Test (Vorschlag):** Beim nächsten Termin bei Felix vor dem Fotografieren 2 bis 3 Balken als
  „Nur Test 2“ festlegen, gemischt nach Zustand (verwittert grau, frisch, BSH mit Klebefugen). Felix und eine zweite
  Person labeln sie unabhängig (dient zugleich der Messung in Abschnitt 3). Die Fotos liegen in Neurolign mit Teil
  „Nur Test“, der Agent sieht nur die Kennung. Geöffnet wird dieser Test einmal, wenn ein Modell als „fertig für den
  Bericht“ gilt.
- **Kennzahlen je Klasse, immer mit Intervall:** 95-%-Bootstrap über Balken (Prüfgruppen), 4000 Ziehungen, Seed fest.
  - Riss: Pixel-Recall und -Präzision der Mittellinie mit 3 px Toleranz (riss_pixel.toleranz_zaehlen), YOLO bei
    Konfidenz 0,25 (Standard, nicht an unseren Daten gewählt; 0,15 nur Nebenwert, weil am Härtetest gewählt), U-Net
    bei 0,5. Dazu Objekte bei IoU 0,3. Hauptzahl ist Pixel, weil sie Risslänge misst und nicht davon abhängt, wie ein
    Riss in Stücke geteilt ist. Bekannte Schwäche: Bei breiten, offenen Spalten trifft das Modell den Spalt, aber nicht
    auf 3 px die gerechnete Mittellinie (Befund A1, B027); bis zur Labelrichtlinie v2 getrennt ausweisen.
  - Ast: alle Astklassen als eine Gruppe, IoU 0,3, Konfidenz 0,25.
  - Nagel-/Schraubloch: IoU 0,5, Konfidenz 0,25, nur berichten, solange unter 30 Objekte im Training.
  - Schwellen sind fest. Eine neue Schwelle ist ein eigenes Experiment.
- **Rauschband:** Ein Unterschied zählt nur, wenn er außerhalb des Rauschens liegt (Abschnitt 5). Rauschband =
  Standardabweichung der Seeds derselben Konfiguration in der gepoolten Kennzahl, gemessen in Experiment E1 (3 Seeds)
  und danach hier eingetragen. **Bis E1 ist es unbekannt.** Befund A2 kennt nur die Streuung zwischen Modellen mit
  anderen Trainingsbalken (Riss-Pixel-R ohne den Ausreißer g1-standard 0,02 bis 0,04, mit ihm bis 0,19); das ist kein
  Seed-Rauschen. Vor E1 entscheidet der Agent nichts.
- **Obergrenze:** Kein Ziel liegt über der Übereinstimmung zwischen zwei Menschen (Messplan Abschnitt 3). Bis diese
  gemessen ist, setzt der Agent nur relative Ziele (Verbesserung um x), keine absoluten (R 0,7).

## 3. Messplan Übereinstimmung zwischen Menschen (vor dem ersten Experiment)
- 5 Fotos: 3 nach den Fehlern in Befund A1 (B013 mit Abplatzungen und Rissen an Löchern, B027 verwittert mit breiten
  offenen Rissen, B025 S1 001 verwittert grau) und 2 per Los aus den übrigen bestätigten Fotos. Nur nach Fehlern gewählt
  fiele die Obergrenze zu niedrig aus; die Lose zeigen, wie weit sie auf gewöhnlichen Fotos liegt. Beide Teile getrennt
  berichten.
- Abweichung von labelrichtlinie.md §4 (20 Bilder, drei Personen): 5 Fotos, zwei Personen sind der billige erste
  Schritt (1 bis 3 Labelstunden nach den Speicherzeiten im Verlauf, blind eher am oberen Rand). Liegt das Ergebnis
  nahe an einer Entscheidungsgrenze, folgt der volle Plan aus §4.
- Eine zweite Person (Henri oder Jan) labelt diese 5 Fotos blind nach docs/labelrichtlinie.md, ohne Felix' Labels
  und ohne Vorlabel (Vorlabel würden beide in dieselbe Richtung ziehen).
- Das Modell (Referenz aus E1) wird auf denselben 5 Fotos gemessen, damit Modell und Mensch-Mensch vergleichbar sind.
- Gemessen wird mit genau derselben Metrik wie das Modell: Felix als „Markierung“, zweite Person als „Vorhersage“
  (Konfidenz fehlt, zählt als 1), Riss Pixel ±3 px, Objekte IoU 0,3, Äste als Gruppe; und umgekehrt. auswertung.py
  kann Person gegen Person schon (STATUS, Abschnitt Auswertung); für die Pixelzahl reicht riss_pixel.teil_pixel auf
  einem Ordner mit beiden Labels.
- Ergebnis: Mensch-Mensch-R und -P je Klasse mit Intervall über die 5 Fotos. Das ist die Obergrenze; Ziele für das
  Modell liegen darunter. Wo die beiden stark auseinander liegen (erwartet: Risse in Abplatzungen, Grenze Riss gegen
  Verwitterungsrille), wird die Labelrichtlinie nachgeschärft, bevor Experimente zur Labelqualität laufen.
- Dazu, wenn messung.csv vom Termin 27.11. kommt: Abweichung zweier Messender am Messschieber (5 Äste) als Grenze
  für die Astmaße.

## 4. Experimente: genau eine Änderung
- Jedes Experiment ändert gegenüber der Referenz genau eine Sache (ein Trainingsparameter, eine Labelregel, ein
  Datenzuwachs, ein Verlust). Alles andere bleibt wie in der Referenz, auch Epochen, Seed-Liste und Schwellen.
- Referenz zu Beginn (aus E1): nacht-n150-Konfiguration (yolo11n-seg, feste 150 Epochen ohne Abbruch, imgsz 1280,
  batch 2, COCO-Start, Äste getrennt, last.pt) und riss-unet (mac/riss_unet.py, 150 Epochen, letzte Epoche), beide auf
  allen vier Gruppen.
- Mindestens zwei Seeds je Konfiguration (ultralytics `seed=`, U-Net `torch.manual_seed`); E1 läuft für n150 mit drei. Nach E1
  wird die Seed-Zahl für alle weiteren Experimente einmal festgeschrieben (3, wenn das Rauschband über 0,05 liegt,
  sonst 2) und danach nicht mehr geändert. mps ist nicht vollständig deterministisch; das gehört zum Rauschen.
- Ein angenommenes Experiment wird die neue Referenz. Ein verworfenes wird nicht mit anderen Parametern „gerettet“;
  ein Nachfolger braucht eine neue, vorher notierte Hypothese und zählt als eigenes Experiment.
- Reihenfolge: Rangliste in docs/recherche-training-optimierung.md. Abweichen nur mit Begründung im Laborbuch.

## 5. Wann ein Gewinn zählt
Alle drei Bedingungen, sonst „kein Gewinn“:
1. Der gepaarte Bootstrap-Unterschied (gleiche Balken-Ziehung für Referenz und Experiment, Seeds gemittelt) hat ein
   95-%-Intervall, das ganz über 0 liegt.
2. Der Unterschied der Seed-Mittel ist größer als das Doppelte des Rauschbands (Abschnitt 2, Standardabweichung der
   Seeds aus E1).
3. Beide Seeds zeigen einzeln in dieselbe Richtung, und die Präzision derselben Klasse fällt um nicht mehr als die
   in der Hypothese erlaubte Menge (Vorgabe: 0,05).
Ein Gewinn in einer Klasse auf Kosten einer anderen (z. B. Riss besser, Ast schlechter außerhalb des Rauschens) ist
kein Gewinn, sondern eine Abwägung, die Jan entscheidet.

## 6. Laborbuch: eine JSON-Datei je Experiment
Ablage: data/laborbuch/<datum>-<kurzname>.json (data/ ist nicht im Repo). Der Teil „vorher“ wird geschrieben und mit
Zeitstempel und Prüfsumme festgehalten, bevor Jan den Lauf startet; danach ändert der Agent ihn nicht mehr.

```json
{
  "id": "2026-12-03-copy-paste",
  "messlatte": "v1",
  "datenstand": "sha1 der Fingerabdrücke aller Fotos",
  "vorher": {
    "zeit": "2026-12-03T09:12:00",
    "referenz": "ref-n150-v1",
    "aenderung": {"parameter": "copy_paste", "von": 0.0, "auf": 0.5},
    "hypothese": "Ast-Recall der Prüfgruppen (g1-4 gepoolt) steigt um mindestens 0,08 bei Ast-Präzision -0,05 oder besser",
    "kennzahl": {"klasse": "ast", "messung": "objekt_iou0.3_konf0.25", "teil": "pruef_g1-4"},
    "erwartet_delta": 0.08,
    "max_praezisionsverlust": 0.05,
    "seeds": [0, 1],
    "befehle_mac": ["..."],
    "geschaetzt_mac_minuten": 260,
    "geschaetzt_labelstunden": 0,
    "quelle_der_idee": "Ghiasi et al. 2021 (Hinweis), Befund A1"
  },
  "pruefsumme_vorher": "sha256 über den Block vorher",
  "nachher": {
    "zeit": "...",
    "laeufe": ["copy-paste-g1-s0", "..."],
    "je_seed": {"0": {"R": 0.0, "P": 0.0}, "1": {"R": 0.0, "P": 0.0}},
    "gepaart": {"dR": 0.0, "dR_ci": [0.0, 0.0], "dP": 0.0, "dP_ci": [0.0, 0.0]},
    "rauschband": 0.0,
    "andere_klassen": {"riss_pixel": {"dR": 0.0, "dR_ci": [0.0, 0.0]}},
    "fehler_sortiert": {"verwitterung": 0, "kante": 0, "klassengrenze": 0, "kontrast": 0, "unklar": 0},
    "mac_minuten_tatsaechlich": 0,
    "entscheidung": "angenommen | verworfen | unklar",
    "begruendung": "welche der drei Bedingungen erfüllt sind"
  }
}
```

## 7. Ablauf je Experiment
1. Agent: nächstes Experiment aus der Rangliste, Laborbuch „vorher“ schreiben, Befehle für den Mac erzeugen.
2. Meldung an Jan über die Zentrale mit Hypothese, Mac-Dauer und Befehlen. Jan startet am Mac oder lehnt ab.
3. Jan lädt Vorhersagen hoch (wie bisher `kreuz.py vorhersagen`, scp). Der Härtetest wird mit vorhergesagt, aber in
   einen gesperrten Ordner gelegt.
4. Agent: Auswertung mit Speichergrenze (`systemd-run --user --scope -p MemoryMax=1500M`), gepaarter Bootstrap gegen
   die Referenz, Fehler je Objekt sortieren, Laborbuch „nachher“, kurze Meldung an Jan mit Entscheidung.
5. Angenommen: neue Referenz. Verworfen: nächstes Experiment.

## 8. Stoppregeln
- **Experiment:** Entschieden mit der nach E1 festgelegten Seed-Zahl. Kein zusätzlicher Seed, um ein knappes Ergebnis
  über die Linie zu heben; „unklar“ bleibt „unklar“ und kostet keinen weiteren Lauf, außer Jan will es.
- **Serie:** Drei Experimente nacheinander ohne Gewinn: Stopp und Frage an Jan, ob statt weiterer Trainingsänderungen
  Daten (Fotos bestätigen, Labelregeln) dran sind. Nach Befund A ist das die wahrscheinlichste Antwort.
- **Obergrenze:** Liegt eine Klasse im Intervall der Mensch-Mensch-Übereinstimmung, werden für sie keine
  Trainingsexperimente mehr vorgeschlagen.
- **Budget:** Höchstens 10 Mac-Stunden je Woche, solange Jan nichts anderes sagt (E1 mit 12,9 Stunden läuft darum über
  zwei Wochen). Claude-Kosten je Auswertung klein (Auswertung ist Python); Claude-Läufe nur für Planung und
  Fehlersortierung.
- **Fehler:** Weicht ein Lauf ab (weniger als die festen Epochen, andere ultralytics-Version als 8.4.210, andere
  Kachelzahl), wird er nicht ausgewertet, sondern gemeldet. Ein vorzeitiger Abbruch durch „Geduld“ ist mit patience
  150 ausgeschlossen; endet ein Lauf trotzdem früher, ist das ein Fehler.

## 9. Wann der Agent Jan fragt (nie selbst entscheiden)
- Jeder Mac-Lauf (Jan startet ihn ohnehin).
- Härtetest oder zweiten versiegelten Test öffnen.
- Messlatte ändern (Kennzahl, Schwelle, Gruppen, Labelregel für bestehende Fotos). Eine neue Labelregel, die
  bestehende Labels ändert, macht eine Messlatte v2; alte und neue Zahlen werden dann nebeneinander berichtet.
- Neue Pakete (z. B. für selbstüberwachtes Vortraining), andere ultralytics-Version.
- Abwägungen zwischen Klassen, Ergebnisse, die nach außen gehen (Gruppe, Prof. Böhme, Bewerbung).
- Wenn eine Stoppregel greift.

## 10. Was vor dem Bau noch fehlt (Vorschläge, nicht gebaut)
- Bootstrap über Balken und gepaarter Vergleich als getestete Funktion im Repo (heute nur als Skript im Scratchpad
  dieser Recherche), dazu die Fehlersortierung aus Befund A1.
- Seeds in kreuz.py (Parameter `seed`), patience gleich Epochen, Vorhersage mit last.pt, und ein Schalter, der den
  Härtetest getrennt ablegt. In riss_unet.py zusätzlich das Modell der letzten Epoche speichern.
- Zählung je Foto (zusammengesetzte Kacheln) als Funktion, wie in Befund A1 im Scratchpad gerechnet.
- Gruppe g5 für neue Balken in kreuz.py, ohne g1 bis g4 umzubauen.
- Ablage data/laborbuch/ und eine Meldung über die Zentrale (Agent ist dort noch nicht eingetragen, STATUS Punkt 6).
