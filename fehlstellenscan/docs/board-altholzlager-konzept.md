# Board als Altholzlager: Ideen (10.12.2026, Entwurf, nichts gebaut)

Vincents Board zeigt die Agenten als Pixel-Crew auf einem Raumschiff-Deck (public/crew.js, `CrewDeck`). Idee: Für
uns wird daraus das Altholzlager mit Hallen je Aufgabe. Alles andere am Board (Aufträge, „Needs you“, Liste, Merges) bleibt, wie
es ist. Nur die Szene und die Figuren werden unsere.

Klickbarer Entwurf mit echten Aufträgen: unterlagen/board-hof/altholzlager-entwurf.html (im Browser öffnen, Figuren anklicken).

## Bild (Jan 10.12.: Pixel-Look abgelehnt, Vorbild Meme-Man-Sticker „Enginir“)
Lagerplatz mit Balkenstapeln, hinten vier Hallen. Figuren als Meme-Sticker: glatter grauer Steinkopf, schräger
Blick, schmales Grinsen, dicker weißer Rand, darunter ein Wort im Meme-Stil in der Zustandsfarbe (Riserch,
Enginir, Tischlr, Trainr, Knecht). Heller, ruhiger Grund.

Rüdiger (Vorbild Jans Bild „Enginir“): blauer Bauhelm, grauer Anzug, blaues Hemd, Schlips, Bauplan-Rolle unterm
Arm, Kippe im Mundwinkel. Spricht Berlinerisch, Leitspruch „Erstma eene roochen.“ (Vorbild Instagram
erstmaleeneroochen; ohne Anmeldung nicht lesbar, Jan liefert Screenshots und Sprüche als Text nach
unterlagen/ruediger-vorbild/). Ob Rüdiger auch in der Telegram-Gruppe so spricht, entscheidet Jan.

| Haus | Figur (Name Vorschlag) | Macht | Typisch |
|---|---|---|---|
| Schreibstube | Grete, Archivarin mit Brille und Dutt | Recherche, Normen (DIN 4074, EN 14081), Förderung, Wettbewerb, Berichte | „Günstige Sensorik“, Ausschreibungen |
| Zeichenstube (Ingenieurbüro) | Konrad, Konstrukteur, Bleistift hinterm Ohr | Konstruktion Scanner, Stückliste, Simulation, Blender | Index C, Seite gegen Portal |
| Werkstatt | Holm, Tischler mit Bart und Schürze | Fotobox, Datensätze bauen und prüfen, Labeln | altholz-3 aufteilen, Klebefugen |
| Trockenkammer | Trude, mit Schutzbrille | Training und Auswertung (GPU-Agent, Ergebnis-Ansicht) | V0 bis V4, mAP |
| Lagerplatz | Rüdiger, der Knecht mit Bauhelm und Anzug | Telegram-Gruppe, Mails, alles, was sonst anfällt | steht vorne, Kippe, Bauplan |
| Bank am Rand | Ede, Nachtwächter mit Laterne | nächtliche Prüfung, Sicherung, Server-Zustand | sitzt tagsüber, macht nachts Runden |

Bild für das Training: Ein Lauf ist eine Ladung Holz in der Trockenkammer. Das Thermometer im Fenster zeigt den
Fortschritt (Epochen), am Ende kommt die Messung (mAP) als Ergebnis heraus.

## Zustände als Zeichnung (die Farben des Boards bleiben)
- arbeitet: Figur wippt, Wort blau, über der Halle raucht der Schornstein
- fragt: Figur hebt die Hand, Sprechblase mit Fragezeichen (lila)
- fertig zum Prüfen: Sprechblase mit P, Werkstück liegt vor der Tür (grün)
- hängt: Wort rot
- Pause: Wort grau, Rüdiger raucht dann sichtbar mehr
- Freigaben (Mail-Entwürfe): Fähnchen am Briefkasten. Rüdiger steht dort und wartet auf Jans Stempel.
- Abos: je Person ein Holzstapel am Platz. Sie schrumpft mit dem Verbrauch der Woche.
  Jan, Henri, Felix sieht man so auf einen Blick, wer noch Holz hat.

## Weitere Figuren (später, wenn es den Bedarf gibt)
- Lotte, Postbotin: liest das HNEE-Postfach mit, sortiert, was für das Projekt wichtig ist (Rüdiger schreibt, Lotte liest)
- Der Sachverständige (Gutachter mit Klemmbrett): prüft fertige Arbeit der anderen vor dem Merge, gegen
  docs/training-pruefliste.md und die Normen. Würde die Sprechblase „P“ zuerst ansehen.
- Hedwig, Chronistin: schreibt nach jedem Treffen das Protokoll und freitags den Wochenrückblick für Prof. Böhme
- Förster: Holzproben und Material besorgen (Käufe nur mit Freigabe und Limit, wie überall)
- Fotograf: Fotobox-Aufnahmen begleiten, Bilder prüfen (Schärfe, Licht), bevor sie in die Werkstatt gehen

## Wie eine Figur zu ihrem Auftrag kommt
Keine Auswahl beim Anlegen (schlau statt Schalter): Das Board ordnet den Auftrag nach Inhalt einem Haus zu
(Stichworte oder ein kurzer Claude-Lauf), umstellen nur im ···-Menü des Auftrags. Aufträge aus der Telegram-Gruppe
landen bei Rüdiger, er gibt sie an das passende Haus weiter. Mehrere Aufträge im selben Haus: weitere Gesellen
(gleiche Kleidung, anderes Gesicht) stehen dazu.

## Umsetzung im Board, ohne Vincents Code zu verändern
Das Board hat eine Plugin-Schnittstelle (docs/plugins.md im Board-Repo): „Settings › Plugins › New plugin“ legt ein
eigenes Plugin an, ein Agent schreibt es als normale Aufgabe, eine Person prüft und führt zusammen. Ein Plugin kann
einen eigenen Reiter oder ein Feld auf dem Dashboard einbauen (`board.tab`, `board.panel("below-crew")`), Chips an
Aufträge hängen (`cardChip`) und Gruppen in „Needs you“ (`inboxGroup`). Außerdem kennt die Crew-Ansicht Themen
(`deck-themes.js`, `CrewDeck.setPalette`, `setDeckName`).

Weg in kleinen Schritten:
1. Plugin „Altholzlager“ mit eigenem Reiter Lager, Inhalt wie der Entwurf, Daten aus der Aufgabenliste des Boards.
2. Zuordnung Auftrag zu Haus als Chip am Auftrag (sichtbar auch in der Liste).
3. Rüdiger als Figur: Zustand aus gruppe.py (offene Freigaben, letzte Frage). Dazu braucht Rüdiger eine kleine
   lesende Schnittstelle, die das Plugin abfragt. Rüdiger bleibt eigener Dienst, das Board ersetzt ihn nicht.
4. Später: Holzmiete aus den Abo-Zahlen des Boards (usage.js), Nacht und Ede aus der nächtlichen Prüfung.

Offen, für Jan:
- Namen der Figuren und Häuser (alle oben sind Vorschläge).
- Plugin oder eigener Reiter in Neurolign? Plugin ist näher dran (Aufträge, Abos sind schon im Board).
- Soll das Lager die Crew-Ansicht ersetzen oder daneben als eigener Reiter stehen?
