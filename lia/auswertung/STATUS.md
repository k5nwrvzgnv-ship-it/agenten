# Status: Werkzeug auswertung (Lias Instanz)

## Zweck
Aus Lias Chats in claude.ai (über Jans Konto) ableiten, welche wiederkehrenden Aufgaben sich für ihre
Agenten lohnen und wie gut die Agenten sie lösen müssen. Ergebnis: Rangliste, Beispiele, Prüfsatz und
Regelvorschläge für lia/unterricht bzw. neue Agenten. Kein Agent: Jan startet es von Hand.

## Stand (23.10.2026)
- Schritt 1 erledigt: Gerüst (.venv ohne Pakete, agentkit per .pth, ablage.py mit Tests, Eintrag in pruefen.sh).
- Schritt 2 erledigt: Lia hat am 23.10.2026 der Erklärung in einwilligung.md ohne Einschränkungen
  zugestimmt (mündlich an Jan, Jan hat es im Chat weitergegeben).
- Schritt 3 vorbereitet: anleitung-export.md (für Jan), Befehle entpacken und struktur. Export fehlt noch.
- Schritt 4 vorbereitet: Befehl chatliste (Vorschlag Lia/Jan/unklar nach Stichwörtern, nur Titel).
  Mit einem Kunst-Export durchgespielt.
- Schritt 3 erledigt (23.10.): Export in data/export/ (conversations, projects, light_metadata; memories-ZIP
  liegt ungeöffnet im Upload-Ordner der App). Befund conversations.json:
  - 247 Chats, 5.687 Nachrichten, nur 26.07.–23.10.2026 (Projekte reichen bis April zurück: ältere Chats
    fehlen im Export oder wurden gelöscht, ungeklärt).
  - Felder je Chat: uuid, name, summary, created_at, updated_at, account, chat_messages. Je Nachricht: uuid,
    sender (human/assistant), text, content[] (Typen text, thinking, tool_use, tool_result, document, image,
    injected_prompt_block), files[] (nur Name und uuid, kein Inhalt), attachments[] (mit extracted_content),
    parent_message_uuid (Wurzel 00000000-0000-4000-8000-000000000000).
  - Text steht in .text, bei 912 Nachrichten nur in content[] (auswahl.nachricht_text).
  - Bearbeitete Prompts: enthalten, 7 Stellen in 6 Chats, alle Äste mit Antwort.
    Verworfene (neu erzeugte) Antworten: keine Geschwister unter Assistent-Antworten, also nicht enthalten.
  - 25 Chats ohne Titel sind komplett leer (760 Nachrichten ohne Text): wer = leer.
  - Kein Feld, das einen Chat einem Projekt zuordnet. projects: 25 Projekte (name, description,
    prompt_template, docs[].content), eindeutig Lias nur „Lia Schule“.
  - light_metadata: users.json, login_history.json (IP-Adressen, nicht nötig, Löschung vorgeschlagen).
- Schritt 4 erledigt (23.10.): 27 Chats von Lia nach data/lia/chats.json, dazu Projekt „Lia Schule“
  (Unterrichtsbesuch DS, 2 Dokumente) nach data/lia/projekte/. Alle übrigen Chats und Projekte gelöscht,
  data/chatliste.tsv enthält nur noch Lias 27 Zeilen.
  Entscheidungen: privat = Haushalt, Familie, Gesundheit (auch Lias Verbeamtung/Amtsarzt), Psychotherapie,
  Beihilfe (Jan) – egal von wem, nicht ausgewertet. Lucy ist die Mitbewohnerin (dritte Person, keine
  Einwilligung): ihre Projekte und alle Chats, die zu ihr passen könnten, sind draußen. Die letzten
  10 unklaren hat Claude entschieden (Jan 23.10.), im Zweifel gegen Lia: aufgenommen nur der
  Teilzeitantrag (Formular im Referendariat).
- Gelöscht (Jan 23.10.): login_history.json, memories-ZIP. Noch da, nicht gebraucht: data/export/light_metadata-000/users.json.
- Schritt 5 (23.10.): anonymisiert nach data/lia/anonym.json (aufbereitet: nur Titel, Datum, Zusammenfassung,
  Nachrichten mit Text, Anhängen, Dateinamen; ohne Werkzeugaufrufe und Suchergebnisse). 1.031 Ersetzungen,
  77 Platzhalter: Lehrkraft, Partner, Person 1–3, Schule A–C, Schüler 1–67, dazu E-Mail, Telefon, Adresse,
  PLZ Ort, Nummer (5+ Ziffern außer ISBN), Schulnummer. Namensliste data/namen.json (97 Einträge, nicht im
  Repo), Zuordnung data/lia/zuordnung.json. Liste gebaut aus: Großwörtern ohne Artikel, Lias kleingeschriebener
  Anwesenheitsliste, Aufzählungen und Tabellenspalten mit bekannten Namen. Restsuche: keine Namen der Liste mehr,
  keine Mails/Telefon/Adressen. Absichtlich nicht ersetzt: Autoren, öffentliche Personen, Figuren aus Stücken und
  Romanen, von Claude erfundene Namen in Beispielaufgaben (Elif, Lukas, Mara ...). Bezirke bleiben.
  Stichprobe (12 Ausschnitte) in data/stichprobe.md, wartet auf Jans Kontrolle.
  Grenze: Namen, die nur einmal im Fließtext stehen und in keiner Liste, können fehlen. Original data/lia/chats.json
  bleibt bis zum Löschtermin (für Nachbesserungen).

- Schritt 6 vorbereitet (23.10.): verlauf.py zerlegt Chats in Runden (Hauptpfad, Bearbeitungen gezählt) und
  baut eine kompakte Fassung (Lias Prompts ganz, Claudes Antworten auf 300 Zeichen). 1.142 Runden, ca. 165.000
  Tokens (geschätzt: Zeichen/3,5). Zwei Chats machen die Hälfte aus (308 und 255 Runden).
  Kostenschätzung (Preise je 1 Mio. Tokens Ein/Aus: Haiku 5.5 0,10/0,50 USD, Sonnet 5.5 2/10, Opus 5.5 4/20):
  ca. 9 Läufe mit je ~20.000 Tokens Daten + ~8.000 Grundlast/Anleitung, Ausgabe ~30.000 Tokens gesamt.
  Haiku ca. 0,05–0,10 USD, Sonnet ca. 1–1,50 USD, Opus ca. 2–3 USD (Pro-Abo: nur Kontingent, kein Geld).
  Kontrolle: 30 Aufgaben zusätzlich mit Sonnet einordnen und vergleichen, ca. 0,20 USD.
  Jan 23.10.: Sonnet (art routine), kein Warten auf Haiku.
  Schema: schema.md (aus 9 Chats, ca. 230 Runden, in diesem Chat abgeleitet), von Jan bestätigt.
  9 Kategorien, Felder je Aufgabe, 9 Arten von Korrekturen. Geht wörtlich in den Prompt.
  Hindernis: claude_lauf wählt Haiku nur in der Stufe sparen (art routine = Sonnet). Bedarf in Haupt-STATUS.

- Schritt 6 erledigt (23.10.): 11 Pakete mit Sonnet eingeordnet (12 Läufe, eine Nachbesserung, 2,54 USD,
  ca. 557.000 Tokens, 5h-Auslastung 32 % -> 42 %). Schätzung war 1–1,50 USD: je Lauf fielen ~2x so viele Tokens an
  (Grundlast und Ausgabe). 245 Aufgaben nach Zusammenführen, alle Antworten gültig. Ergebnisse in data/ergebnis/:
  aufgaben.json, kategorien.json (Kennzahlen), korrekturen.json (284 Korrekturen von Lia mit Zitat).

  | Kategorie | Aufg. | Runden | Median | Korr. | automatisierbar hoch/mittel/gering |
  |---|---|---|---|---|---|
  | material | 80 | 395 | 3 | 148 | 33/36/11 |
  | planung | 47 | 239 | 4 | 46 | 2/15/30 |
  | fachklaerung | 37 | 150 | 3 | 11 | 19/15/3 |
  | eigener_text | 28 | 89 | 2 | 25 | 8/20/0 |
  | auswahl | 24 | 134 | 4,5 | 34 | 13/3/8 |
  | bewertung | 13 | 87 | 5 | 17 | 7/4/2 |
  | verwaltung | 9 | 25 | 2 | 0 | 5/3/1 |
  | sonstiges | 5 | 19 | 3 | 2 | 2/3/0 |
  | kommunikation | 2 | 4 | 2 | 1 | 2/0/0 |

  Häufigste Korrekturen bei material: form 38, fachlich 20, umfang 19, niveau 17, missverstanden 15,
  anwendbarkeit 14, stil 12. Bei planung: fachlich 14, missverstanden 13, anwendbarkeit 9.
  Fächer: Ethik deutlich vor DS. Belastung (Frust, Zeitdruck) in 31 Aufgaben, am häufigsten bei planung (9).
  Stichprobe der Korrekturen plausibel, Zuordnung der Art teils strittig (wird in Schritt 8 mit Lia geprüft).

- Schritt 7 (23.10.): Ergebnisse in data/ergebnis/: rangliste.json, beispiele.md (je Top-Typ 2 Aufgaben mit
  Auftrag und Korrekturen), pruefsatz.json (22 echte Aufträge mit Kontext, Kriterien aus Lias Korrekturen und
  ihrem alten Ergebnis). Alles anonymisiert. Zusammenfassung unten.

## Ergebnis: Rangliste und Empfehlung (Stand 23.10.2026, UNGEPRÜFT)
Jan 23.10.: Lias Prüfung (Schritt 8) vorerst ausgesetzt. Die Einordnung stammt allein von Claude (Sonnet) und
ist nicht mit Lias Sicht abgeglichen. Rangliste und Zahlen als Orientierung nutzen, nicht als Messung.
Wert = Runden x Automatisierbarkeit (hoch 1, mittel 0,6, gering 0,2), also etwa die Runden, die ein Agent
Lia abnehmen könnte. Typen per Stichwort aus Titel/Ausgabe (rangliste.py), Zuordnung teils grob.

| # | Typ | Kat. | Aufg. | Runden | Korr./Aufg. | Wert | Empfehlung |
|---|---|---|---|---|---|---|---|
| 1 | Philosophie und Quellen klären | fachklaerung | 34 | 137 | 0,26 | 89 | unterricht, Weg „Frage stellen“ |
| 2 | UB-Entwurf und eigene Texte prüfen | eigener_text | 28 | 89 | 0,89 | 59 | unterricht, später (Text prüfen) |
| 3 | AB-Bausteine (Aufgaben, Kärtchen, EH) | material | 14 | 74 | 1,43 | 54 | unterricht, Material |
| 4 | Argumentieren üben (BBB, Erörterung) | material | 14 | 80 | 2,14 | 50 | unterricht, Material |
| 5 | AB-Text zu einer Position, Merksatz | material | 21 | 87 | 1,90 | 41 | unterricht, Material |
| 6 | Stunde und UB planen | planung | 26 | 152 | 1,15 | 41 | nicht automatisieren, nur Kontext liefern |
| 7 | Bewertungsbögen und Noten | bewertung | 10 | 54 | 1,70 | 36 | eigener Agent später, erst Datenschutz |
| 8 | Reihe und RLP | planung | 21 | 87 | 0,76 | 35 | unterricht mit RLP-Wissensbasis |
| 9 | Mitarbeit auswerten | bewertung | 3 | 33 | 0 | 33 | Python-Werkzeug, erst Datenschutz |
| 10 | Stücke zusammenfassen | material | 12 | 39 | 1,67 | 32 | unterricht, Material (DS) |
| 11 | Positionen und Fälle auswählen | auswahl | 13 | 85 | 1,69 | 31 | unterricht, schwer |
| 12 | Fallbeispiel | material | 9 | 64 | 2,44 | 31 | unterricht, Material |
| 13 | Stücke, Filme, Themen auswählen | auswahl | 11 | 49 | 1,09 | 30 | unterricht, „Frage stellen“ |
| 14 | Theatermaterial (Szenen, Chortext) | material | 10 | 51 | 1,60 | 26 | unterricht, braucht DS-Profil |
| 15 | Verwaltung (Formulare, Bewerbung) | verwaltung | 9 | 25 | 0 | 19 | späterer Agent buero |

Rest (sonstiges, Stück/Film klären, Nachrichten) unter 15.
Fazit: Rund drei Viertel der Aufgaben gehören zu lia/unterricht (Material, Fragen, Auswahl, Texte prüfen).
Material ist dort schon gebaut, muss aber die hohe Korrekturrate (1,4–2,4 je Aufgabe) senken. Am meisten
fehlt: Wissen über die laufende Reihe (Reihenfrage, Klasse, behandelte Positionen): 43 Korrekturen „missverstanden“
und 14 „einseitig“ gehen darauf zurück. Neue Agenten lohnen sich nur für Bewertung (Bögen, Noten, Mitarbeit:
gut automatisierbar, aber Schülerdaten, siehe docs/lia-architektur.md Abschnitt 0) und später buero (selten).
Planung (Wert 41 + 35) bleibt Lias Gespräch; ein Agent hilft dort nur mit Kontext und Belegen.

Beispiele (Details in data/ergebnis/beispiele.md): Aristoteles-Merksatz für Klasse 8 (14 Runden, 11 Korrekturen),
Singers Argument als BBB-Schnipsel (25 Runden, 7 Korrekturen), Fallbeispiel Familie vs. Fremde (17 Runden),
Zentrale Themen zu Dramen als einfache Kommaliste (9 Runden, 6 Korrekturen), Mitarbeit Theaterkurs (2 x 16 Runden,
eine Frage je Schüler, keine Korrektur).

Prüfsatz (data/ergebnis/pruefsatz.json, für den unterricht-Chat in Schritt 8): 22 Aufträge, P01–P04 AB-Text,
P05–P07 Argumentieren, P08–P10 Fallbeispiel, P11–P13 AB-Bausteine, P14–P15 Stücke zusammenfassen, P16–P17
Theater, P18–P20 Fachfragen, P21–P22 Bewertung. Je Eintrag: auftrag, kontext (bis zu 3 Prompts davor),
anhaenge (nur Namen, Inhalte sind nicht im Export), kriterien (Lias Korrekturen), altes_ergebnis.
Grenze: Aufträge mitten im Chat brauchen den Kontext; vor dem Lauf zu einem vollständigen Auftrag umschreiben.

## Schritt 8: Prüfung durch Lia (vorbereitet 23.10.2026, ausgesetzt)
Jan 23.10.: vorerst ausgesetzt, der unterricht-Chat legt ohne sie los. Bogen und Befehle bleiben für später.
pruefung.py, Befehle in auswertung.py. Bögen sind einzelne HTML-Dateien ohne Netz: Lia öffnet sie im Browser
(Handy oder Rechner), tippt die Antworten an, „Antworten speichern“ lädt eine CSV herunter, die sie Jan schickt.
Geprüft: Skript mit node --check und Attrappe, Ablauf mit Platzhaltertexten durchgespielt (danach gelöscht).

A. Kodierung (fertig zum Versand): data/pruefung/kodierbogen.html, 25 Aufgaben (jede Kategorie mindestens
   einmal, höchstens 12 Runden, fester Seed), Stichprobe in data/pruefung/kodier_stichprobe.json. Lia sieht nur den
   Chatausschnitt (Claudes Antworten auf 700 Zeichen gekürzt), nicht Claudes Einordnung. Sie wählt Kategorie,
   Ergebnis, Automatisierbarkeit, Zahl und Art der Korrekturen. Dauer geschätzt 45–60 Minuten.
   Die Aufgabengrenzen sind vorgegeben, die Zerlegung selbst wird nicht geprüft.
   Auswertung: `auswertung.py kodierung <csv>` -> Anteil gleich und Cohens Kappa je Feld, Korrekturzahl
   (gleich, höchstens 1 daneben), Überlappung der Korrekturarten, Liste der abweichenden Kategorien.
   Faustregel: Kappa ab 0,6 brauchbar; darunter Schema schärfen, bevor die Rangliste gilt.
B. Blindvergleich (wartet auf den unterricht-Chat):
   1. Der unterricht-Chat lässt lia/unterricht die Prüfsatz-Aufträge P01–P17 (Material) bearbeiten, je als eigener
      Auftrag mit dem Kontext ausformuliert, ohne Lia etwas zu schicken. P18–P20 (Fachfragen) erst, wenn es „Frage
      stellen“ gibt; P21–P22 (Bewertung) entfallen, dafür gibt es keinen Agenten.
   2. Er legt die Textfassung jedes Ergebnisses ab als lia/unterricht/data/pruefung/P01.txt usw. (agentkit.textfassung).
   3. `auswertung.py vergleichsbogen /home/agent/agenten/lia/unterricht/data/pruefung` baut den Bogen: je Auftrag
      A und B in zufälliger Reihenfolge, beide als Text ohne Markdown und ohne claude.ai-Reste angeglichen. Schlüssel
      in data/pruefung/vergleich_schluessel.json (Lia bekommt ihn nicht).
   4. Lia bewertet je Paar: besser (A/B/gleich), so verwendbar (ja/mit Änderungen/nein) je Fassung, welche ihrer
      früheren Wünsche (Kriterien aus den Korrekturen) jede Fassung erfüllt.
   5. `auswertung.py vergleich <csv>` -> wie oft neu besser, Verwendbarkeit, Anteil erfüllter Kriterien alt/neu.
   Grenze: Das alte Ergebnis ist Lias Endstand nach ihren Korrekturen, das neue ein erster Versuch. Ziel ist,
   dass neu mindestens gleichauf liegt; ein Rückstand zeigt, wo Regeln und Reihenkontext fehlen.

## Zweiter Durchgang „luecken“: Was fehlt der Web-App? (seit 09.11.2026)
Anlass (Jan 09.11.): Lia nutzt die Web-App kaum und chattet weiter in claude.ai („das Chatten fehlt“). Aus ihren
Chats seit 24.10. ablesen, was sie dort tut und was die Web-App dafür nicht bietet.
- Lias Okay 09.11.2026 ohne Einschränkungen (einwilligung.md), gleiche Regeln und Löschtermine.
- Export vom 09.11. (nur conversations, 30 Tage) entpackt, ZIP auf dem Server gelöscht. 103 Chats ab 10.10.,
  davon 41 ab 24.10. Zuordnung nach Titeln von Jan bestätigt (data/luecken/chatliste.tsv): Lia 9, Jan 16, privat 15,
  leer 1. Unklare Titel zählen als privat (im Zweifel gegen Lia). Lias 9 Chats in data/luecken/chats.json, die
  conversations.json des Exports ist gelöscht.
- Umfang: 188 Runden, kompakt ca. 27.000 Tokens. Ein Chat (07.11., Straftheorien, 93 Runden) ist die Hälfte;
  am selben Tag stellte Lia im Web-App-Chat zwei Fragen zum selben Ort (Ethik › 8 › Straftheorien).
- Befehle (auswertung.py): luecken-liste <datum>, luecken-filtern, luecken-roh (ohne Namensersetzung),
  luecken-anonym (Namensliste aus Durchgang 1), luecken-lauf. Code luecken.py, Tests tests/test_luecken.py.
- Jan 09.11.: Namen werden in diesem Durchgang NICHT ersetzt (Aufwand), vermerkt in einwilligung.md.
- Lauf 09.11. erledigt (Opus, lia/instanz): 2 Pakete für die Aufgaben (eine Nachbesserung wegen eines Fehlers), dann
  ein Lauf für die Lücken. 2,34 USD, ca. 260.000 Tokens (Schätzung war 0,50–1,20). Jedes Zitat ist von Python als
  wörtlich in Lias Runden geprüft. Ergebnis data/luecken/ergebnis.json und bericht.md (mit Zitaten, nicht im Repo).
  Grenze: Einschätzung von Claude, nicht mit Lia abgeglichen; 9 Chats, die Hälfte der Runden aus einem Chat.

### Ergebnis (53 Aufgaben, 188 Runden)
Ginge heute in der Web-App: ja 15, teilweise 152, nein 21 Runden. Hin und Her war wichtig in 140 Runden.
| Lücke | Runden | Kern |
|---|---|---|
| Langes Gespräch mit vollem Verlauf | 99 | Chat merkt sich nur 6 Fragen, Ortswechsel setzt zurück (lia/chat/chatverlauf.py am_ort) |
| Lange Antworten und Tabellen im Chat | 59 | schmale Spalte, Antworten gekürzt, keine Tabellen |
| Fotos, Screenshots, weitere Formate | 39 | nur PDF/Word/PowerPoint |
| Schnelle Textarbeit ohne neue Datei | 39 | Bausteine kopierbar im Chat verfeinern statt Auftrag mit Fassung |
| Dateien dauerhaft als Material ablegen | 26 | Datei bei jeder Frage neu hochladen |
| Eigene Texte und Planungen prüfen | 22 | kein Weg |
| Mehrere Chats, Chat ohne Ort | 19 | Themenwechsel und Rückkehr über Tage |
| Reihen selbst anlegen, Reihenfrage ändern | 19 | macht nur Jan |
| Gezielte Änderung an einer Stelle | 11 | jede Änderung ist eine neue Fassung |
| Noten berechnen | 10 | Python statt Claude rechnen lassen, Schülerdaten |
| Langen Text einfügen | 7 | nur über Datei |
| Auftrag vor dem Start ordnen | 2 | Diktat erst ordnen, dann abschicken |
| Verlaufsplan als Auftragsart | 2 | nicht in der Galerie |
Kurz: Lia will einen richtigen Chat (breit, langes Gedächtnis, mehrere Gespräche, Fotos, langer Text), kein
Auftragsformular. Bedarf als Punkt 36 in der Haupt-STATUS.

## Dritter Durchgang „dezember“: Stand nach dem Examen (seit 14.12.2026)
Anlass (Jan 13.12.): Examen vorbei, Lias Agenten sollen auf einen neuen Stand. Bis dahin hat sie claude.ai genutzt.
- Lias Okay über Jan am 13.12.2026 (einwilligung.md), gleiche Regeln und Löschtermine.
- Export vom 13.12. entpackt (235 Chats ab 15.09., 25 Projekte), beide ZIPs auf dem Server gelöscht. „Lia Schule“ ist
  seit April unverändert, Projekte werden also nicht gebraucht.
- 88 Chats seit 09.11. geändert, 16 von Lia (Jan 14.12. nach Titeln bestätigt, data/dezember/chatliste.tsv). Nur diese
  liegen noch in data/dezember/chats.json, alle übrigen Chats und die Projekte des Exports sind gelöscht.
- Namen werden ersetzt wie im ersten Durchgang; data/namen.json um 14 Namen ergänzt (Kurs DS, Noten).
- Befehle dezember-anonym und dezember-lauf (auswertung.py): schon ausgewertete Runden aus data/luecken/ fallen weg,
  lange Chats werden geteilt, Felder dauerhaft und korrekturen kommen dazu, am Ende Regelvorschläge. Vergleich mit
  dem Stand der Web-App vom 14.12. (luecken.WEBAPP_DEZEMBER, aus shared/webapp, lia/chat und lia/schnell gelesen).
- Lauf 14.12. erledigt (Opus, Agenten-Konto über `--konto token`, Jan 14.12.: Token, nicht Login): 6 Pakete, Lücken,
  Regeln, 7,02 USD. Ergebnis data/dezember/ergebnis.json und bericht.md (mit Zitaten, nicht im Repo).
  Grenze: Einschätzung von Claude nach der Beschreibung der Web-App, nicht mit Lia abgeglichen, nicht ausprobiert.
- Befund nebenbei: In den Gesprächen der Web-App (umgebaut 10.11.) gibt es laut lia/chat/logs/chat.log seit dem
  10.11. keine einzige Nachricht.

### Ergebnis (152 Aufgaben, 629 Runden)
Ginge heute in der Web-App: ja 441, teilweise 177, nein 11 Runden. Auch nach dem Examen wiederkehrend: 432 Runden.
Hin und Her wichtig: 509. Lücken (Runden, überschneiden sich):
| Lücke | Runden |
|---|---|
| Eigene Word-Datei im Gespräch ändern | 81 |
| Ergebnis aus dem Gespräch in Reihe und Stunde übernehmen | 56 |
| Datei direkt aus dem Gespräch erzeugen | 53 (mit der ersten zusammen 113) |
| Mehrere Fassungen gleichzeitig ändern oder vergleichen | 30 |
| Sichtbar, welche Unterlagen ein Gespräch kennt | 27 |
| Mehr Anhänge (10 Dateien, 50 Fotos) | 26 |
| Feste Vorgaben und Bezugsunterlagen je Klasse oder Reihe | 26 |
| Listen aus Fotos in Tabellen | 17 |
| Planungsstand an der Stunde | 14 |
| Lange Gespräche fortsetzen | 12 |
| Noten und Mitarbeit ausrechnen | 11 |
Kleiner: Übergang zum Auftrag (9), frühere Gespräche durchsuchen (3), HTML als Anhang (2).
15 Regelvorschläge aus Lias Korrekturen in data/dezember/regeln.json. Jan 14.12.: alle 15 eingetragen, 2 und 5
aufeinander abgestimmt (nachfragen nur bei einer Lücke, die das Ergebnis entscheidet, sonst eindeutige Empfehlung).
11 allgemeine in lia/instanz/regeln.md, 4 für unterricht (9, 11, 13, 14) unter „Gelernte Regeln“ in
lia/unterricht/STATUS.md, je mit Datum und Anlass.

## Übernahme in die Web-App (14.12.2026, Jan: „direkt live“)
Anlass (Jan 14.12.): Der Stand aus allen drei Durchgängen soll in Lias Web-App sichtbar sein, Dokumente und Gespräche
an ihren Orten, um zu sehen, ob der Aufbau Fach → Klasse/Kurs → Reihe → Stunde Lias Bestand abbilden kann. Lias Okay
über Jan (einwilligung.md).
- uebernahme.py (Tests tests/test_uebernahme.py): `plan` rechnet nur, `ausfuehren` schreibt; Bericht mit Titeln in
  data/uebernahme/bericht.md, Zuordnung der Chats in data/uebernahme/zuordnung.json (beides nicht im Repo, von Claude
  im Chat nach Titel, Zusammenfassung und erstem Prompt gesetzt, Lia kann in der Web-App umhängen). Dokumente nach
  ORDNER im Code. Wiederholbar, vorhandene Gespräche und Dateien bleiben.
- Gespräche: Hauptpfad, Lias Text mit eingefügten Anhängen, Claudes Text ohne Denken und Werkzeuge. Kennzeichen
  `herkunft: claude.ai` = keine 30-Tage-Frist (lia/chat). Ohne claude-Sitzung: schreibt Lia weiter, geht der Verlauf
  als Text mit (ältestes fällt bei Überlänge weg).
- Ergebnis live 14.12.: 44 Gespräche (Stunde 10, Reihe 15, Klasse 11, ohne Ort 8), 6 nicht übernommen (4 mit Noten
  oder Anwesenheit, 1 leer, 1 war Jans Entwicklungs-Chat, im zweiten Durchgang fälschlich Lia zugeordnet). 299
  Dokumente an 17 Orten (unterricht/data/wissen/eingang, theater/data). Neu in reihen.toml (strukturpflege, eigene
  Commits): DS Kurs 11 Reihe „Spiel mit Status“ mit Stunde „Statuswechsel“ (Marke Prüfung, Examensstunde 30.11.).
- Geprüft: Rundgang 781 Seiten gegen 127.0.0.1:8791 ohne Fehler; größtes Gespräch (344 Runden, 750 KB) lädt in
  0,6 s; Bilder per Headless-Chromium über DevTools (Reihe, Klasse, Stunde, Gespräch Anfang und Ende) in Ordnung.
  `--screenshot` allein liefert bei langen Gesprächen eine weiße Seite (Grenze des Werkzeugs, nicht der Seite).
  Nicht geprüft: auf Lias Geräten, Weiterschreiben in einem übernommenen Gespräch.

### Stunden und Teile (15.12.2026, Jan: „Stunden anlegen und die Gespräche an die Stunden hängen“)
- Struktur von Hand aus Lias Chats (strukturpflege, von „Jan, Übernahme aus Lias claude.ai-Chats“, eigene Commits):
  Helfen 7 Stunden (Einstieg Nepal, Singer erarbeiten, Singer anwenden, Aristoteles statt Walzer, UB 5, Erörterung
  üben, Erörterung schreiben; Daten nicht sicher, darum ohne), Spiel mit Status 5 Stunden (Examen ist Stunde 3,
  Reihentabelle laut Lias Entwurf), Der nackte Wahnsinn 6 Stunden (Stückwahl, Statusspiel, Figuren, Freytag,
  Konfliktarten, Rollenverteilung). Neue Reihen: Ethik 8 „Projekttag Deeskalation“ (2 Stunden), „Gefühl und
  Vernunft“ und „Social-Media-Verbot“ (verworfene Ideen, archiviert, damit die Gespräche einen Ort haben), DS Kurs 11
  „Chorisches Sprechen“ (UB 5 DS, Lautstärke). ids in data/uebernahme/neue_ids.json.
- uebernahme.py kann Teile: zuordnung.json `{"teile": [{"ab": Runde, "ort", "name"} | {"ab", "weg"}]}`. Das ganze
  Gespräch weicht seinen Teilen (nur, wenn Lia nicht weitergeschrieben hat), Teile haben feste ids (uuid#Runde).
  Schon übernommene Gespräche werden umgehängt, solange Lia sie nicht selbst umgehängt hat (Feld ort_uebernahme).
- Ergebnis live 15.12.: 60 Gespräche, 3 lange Chats (255–344 Runden) und 2 mit klarem Themenwechsel in 21 Teile
  zerlegt (der vierte lange, „Gedicht durch Remixing“, gehört ganz zum UB 5 DS); an Stunden 38, an Reihen 12
  (Reihenplanung, verworfene Ideen, Deeskalation), an der Klasse 2 (Raumlauf, Standbild), ohne Ort 8 (Verwaltung,
  Referendariat, Beziehungsszenen). Weggelassen: Teil 5 von „Aristoteles für
  Ethikunterricht“ (Runden 266–308, Noten einzelner Schülerinnen und Schüler), wie Jans Regel 14.12. für
  Noten-Chats. Zurückholen geht nur, solange die Rohdaten da sind (bis 31.12.). Rundgang 468 Seiten ohne Fehler.
  Sicherung der Gespräche vor dem Umbau nur im Scratchpad dieser Sitzung.
- Offene Fragen an Jan (in data/uebernahme/bericht.md „unsicher“): Kurs der Stückwahl (der Chat nennt die 11.
  Klasse, angenommen 12); Freytag und Konfliktarten als Stunden der Stück-Reihe oder eigene Reihe; Raumlauf und
  Standbild (Sept.) in Kurs 11 und ob dazu eine Reihe „Grundlagen Körper“ gehört; Kurs der Beziehungsszenen (12.11.);
  Rollenverteilung mit 14 SuS in Kurs 12; Daten der Helfen-Stunden.

### Fehlende Dateien nachreichen (15.12.2026, nachreichen.py, Tests tests/test_nachreichen.py)
- `liste`: data/uebernahme/fehlende.json und fehlende.md (je Ort). Stand 15.12.: 488 Stellen, 41 von Claude
  erstellte Dateien (31 Namen), 151 von Lia angehängte Dokumente (72 Namen), 296 Fotos; 19 Namen liegen gleichnamig
  schon in Lias Material auf dem Server. Dazu 3 Artefakt-/Docs-Links aus Jans claude.ai-Konto (von hier nicht
  lesbar, Jan kann sie im Browser öffnen und als Word laden).
- `einspielen <zip|ordner> [--probe]`: Zuordnung über den Namen (jüngste Stelle), Ablage am Ort ohne Überschreiben
  und ohne Grenze zu reißen, Lias Anhänge zusätzlich an ihre Nachricht im Gespräch, Hinweis im Text angepasst.
  Probe mit Lias Server-Material zeigte: allgemeine Namen (AB_1.docx) treffen fremde Dateien. Darum nicht
  automatisch vom Server einspielen, nur ZIPs mit Dateien aus diesen Chats.
- fehlende.json braucht den Export nicht mehr und bleibt nach dem 31.12. (nur Dateinamen und Orte).

### Befund: was der Aufbau nicht abbildet
Stand 15.12.: 3 (Themen ohne Reihe) und 4 (lange Gespräche) erledigt, siehe oben. Für 1, 2, 5, 6, 8, 9 und die
.gitignore-Zeile liegt der Vorschlag in plan-webapp-gleichstand.md (A1–A7) bei Jan, 7 ist nachreichen.py.
1. Kein Ort für Referendariat und Verwaltung: 6 Gespräche ohne Ort (Bewerbung, Gehalt, Teilzeit, Übernahme,
   Einladung zu UBs, Korrekturlast) und 19 Dokumente ohne Ort (UB-Entwürfe, Feedbacks der Seminarleitungen,
   Fachseminar). Ein fachübergreifender Ort „Referendariat“ würde beides tragen.
2. Fach-Ebene: Gespräche können nicht am Fach hängen (nur Klasse, Reihe, Stunde). Dateien am Fach (8 bei Ethik,
   u. a. RLP) liest lia/chat mit, die Fach-Seite der Web-App zeigt sie aber nicht.
3. Themen ohne Reihe: geplante oder verworfene Reihen, Einzelstunden (Projekttag), UB-Stunden, Übungen hängen an der
   Klasse (11 Gespräche). Für einen DS-Chat ist der Kurs unklar (ohne Ort), bei 4 weiteren geschätzt.
4. Ein Gespräch, ein Ort: 4 sehr lange Gespräche (117–344 Runden) laufen über mehrere Stunden oder die ganze Reihe
   und hängen deshalb an der Reihe.
5. Grenze 30 Dateien je Ort: 4 Orte liegen darüber (33–41 Dateien). Lias Material ist nach ABs/Powerpoints geordnet,
   nicht nach Stunden; archivierte Reihen haben keine Stunden. Dort kann sie nichts mehr hochladen.
6. Formate: .pages, .txt, .dotx, .md gehen nicht in die Ablage, PDFs über 20 MB auch nicht (Praxis Schultheater,
   Nikomachische Ethik). Zusammen 26 Dateien nicht abgelegt.
7. Was in claude.ai an Dateien hing, fehlt: Der Export hat nur Namen, Lias Anhänge (Fotos, Word, PDF) und rund 60
   von Claude erzeugte Word-Dateien sind nicht da. Die Gespräche nennen sie im Text.
8. Die Reihenübersicht der Klasse zählt keine Gespräche („Noch nichts“ bei „Spiel mit Status“ trotz 3 Gesprächen an
   der Stunde).
9. Zwei Prüfungsstunden: Lia hatte am 30.11. Examen in Ethik und in DS. lia/examen (grundlagen.pruefungsreihe)
   erwartet genau eine Reihe mit Marke „Prüfung“ und bricht jetzt mit ReiheOffen ab. Das Examen ist vorbei; für ein
   nächstes Mal müsste examen die Reihe über den Ort wählen.
Bedarf an shared/webapp und lia/chat: Punkt 50 der Haupt-STATUS.

## Regelvorschläge (aus 284 Korrekturen, noch nicht freigegeben)
Erst nach Okay von Jan/Lia in lia/instanz/regeln.md (allgemein) oder lia/unterricht/STATUS.md eintragen.
1. Was einem Philosophen zugeschrieben wird, braucht einen Beleg (Werk, Stelle). Eigene didaktische Vereinfachung
   als solche kennzeichnen. Nichts erfinden, Unsicherheit sagen. (fachlich: 52)
2. Vor jeder Antwort Reihenfrage, Klasse und gewählte Positionen der laufenden Reihe beachten, nicht stillschweigend
   wechseln. Schon behandelte Positionen nicht wieder vorschlagen. (missverstanden: 43, einseitig: 14)
3. Texte für Schülerinnen und Schüler: Fließtext in ganzen Sätzen, ohne Zwischenüberschriften und ohne Stellenangaben;
   Belege gehören in den Begleittext für Lia. BBB: je Teil genau ein vollständiger Satz. (form: 48)
4. Sprache für die 8. Klasse (lernschwach, mehrsprachig): kurze Sätze, keine Redewendungen, abstrakte Wörter
   (schulden, Pflicht, zustehen, Kosten tragen) vermeiden oder erklären, nichts voraussetzen, was nicht behandelt
   wurde. Nicht „eloquent“. (niveau: 26, stil)
5. Ein Merksatz oder eine Regel muss sich auf einen Fall anwenden lassen und ihn eindeutig entscheiden. Vor der
   Ausgabe an einem Beispiel prüfen. (anwendbarkeit: 30)
6. Fallbeispiele: alltagsnah, logisch stimmig, eindeutige Entscheidung (entweder/oder), keine Tötung, kein Femizid,
   keine Gewalt, die man rechtfertigen müsste; Strafen realistisch. (anwendbarkeit, andere)
7. Zwei Positionen für eine Reihe müssen sich klar widersprechen; nah beieinander liegende Positionen sagen. (fachlich)
8. Auswahllisten breit streuen, nicht nur eine Richtung. (einseitig)
9. Lieber kurz; auf Wunsch länger. Arbeitsblatt passt auf eine Seite, wenn nicht anders gesagt. (umfang: 31)
10. Geschlechtergerecht schreiben (nicht männlich tonnotiert). Texte, die Lia selbst abgibt, in ihrem Ton, ohne
    Umgangssprache und nicht geschwollen. (stil: 18)
11. Bewertung: Lias Gewichtungen übernehmen, jede Skala auf erreichbare Noten prüfen, Rechnungen nachvollziehbar. (bewertung)

## Aufbau
- Einstieg: auswertung.py (`.venv/bin/python auswertung.py <befehl>`, Befehle im Kopf der Datei).
- ablage.py: data/ mit chmod 700, Dateien mit chmod 600 (atomar), lehnt ungeschützte Ordner ab.
- export.py: ZIP sicher entpacken (keine Pfade nach oben, keine Symlinks, höchstens 2 GB), Strukturbericht
  ohne Inhalte, Verzweigungen über parent_message_uuid.
- schema.md: Kategorien und Felder für die Einordnung (keine personenbezogenen Daten).
- pruefung.py: Stichprobe, HTML-Bögen, Übereinstimmung (Kappa), Blindvergleich.
- rangliste.py: Aufgabentypen und Rangliste. pruefsatz.py: Prüfsatz.
- einordnen.py: Pakete, Prompt, Prüfung, Zusammenführen. statistik.py: Kennzahlen, Korrekturliste.
- verlauf.py: hauptpfad(), runden(), kompakt(), tokens_geschaetzt().
- uebernahme.py: Chats als Gespräche nach lia/chat, Dokumente in lia/instanz/ablage (Abschnitt Übernahme).
- nachreichen.py: fehlende Dateien je Ort auflisten und per ZIP einspielen (Abschnitt Übernahme).
- anonym.py: aufbereiten() und Ersetzer (Namensliste + Muster), reste() für die Restsuche.
- auswahl.py: Chatliste data/chatliste.tsv mit Spalte wer (Lia/Jan/privat/leer/unklar), bestaetigte_lia()
  liest sie zurück und bricht ab, solange etwas unklar ist; filtern() behält nur Lias Chats. Stichwortlisten LIA/JAN oben in der Datei.
- Arbeitsdaten: data/lia/chats.json (Lias 27 Chats im Exportformat), data/lia/projekte/, data/chatliste.tsv,
  data/struktur.txt (nur Feldnamen). Der Export kam als 6 ZIPs, geladen nur conversations, projects, light_metadata.
- .venv: auswertung/.venv, keine Pakete (requirements.txt leer), agentkit per agentkit.pth.
- Kein Dienst, kein Timer, keine .env.
- Rohdaten und Ergebnisse nur in data/ (nicht im Repo, .gitignore `data/`), Logs in logs/.

## Datenschutz
- Weiter geht es erst mit Lias Einwilligung (einwilligung.md). Lias Chats können Schülerdaten enthalten.
  Ihr Okay wird hier mit Datum und Einschränkungen vermerkt. Widerruft sie, wird alles gelöscht, auch Ergebnisse.
- Jans eigene Chats im Export werden nach der Auswahl (Schritt 4) nicht weiter verarbeitet.
- Löschtermine (mit Lias Okay vom 23.10.2026 verbindlich): Jans Chats nach Schritt 4; Lias Originalchats nach
  Schritt 8, spätestens 31.12.2026; die ZIP-Datei auf Jans Rechner nach dem Hochladen. Es bleiben nur
  anonymisierte Ergebnisse, die Beispiele erst nach Lias Durchsicht.

## Plan (je Schritt erst nach Jans Okay, danach ein Commit)
1. Gerüst – erledigt.
2. Einwilligung: kurze Erklärung für Lia (was ausgewertet wird, was nicht, wo die Daten liegen, Löschung).
3. Export: Anleitung für Jan (claude.ai-Export anfordern, auf den Server laden), dann Struktur prüfen:
   Felder, verworfene Antworten, bearbeitete Prompts.
4. Lias Chats herausfiltern: Vorschlagsliste, Lia oder Jan bestätigen.
5. Anonymisieren: getestetes Skript (Namen, Schulen, Schüler, Kontaktdaten), Stichprobe für Jan.
6. Analyse: Chats in Aufgaben zerlegen, Kategorienschema an einer Stichprobe, Einordnung über
   agentkit.claude_lauf (mehrere Aufgaben je Lauf, günstiges Modell, vorher Kostenschätzung),
   je Kategorie Häufigkeit, Runden, Korrekturen, typische Eingaben; Lias Korrekturen gesondert.
7. Ergebnisse in data/ und Zusammenfassung hier: Rangliste (Häufigkeit × Aufwand × Automatisierbarkeit)
   mit Empfehlung unterricht oder neuer Agent, anonymisierte Beispiele, Prüfsatz, Regelvorschläge.
   Bedarf anderswo nur als Vorschlag in die Haupt-STATUS.md.
8. Prüfung durch Lia: 20–30 Aufgaben selbst kodieren, Übereinstimmung vergleichen; danach blinde
   Bewertung von lia/unterricht gegen ihre alten Ergebnisse (Läufe macht der unterricht-Chat).

## Offene Punkte
1. Jan/Lia entscheiden über die Regelvorschläge (einzeln). Eingetragen in lia/unterricht/STATUS.md: 1, 2 (gekürzt),
   3, 4 (Lia, 24.10.; 4 nur für Klasse 8, mit zwei bis drei schwierigeren Wörtern je Text;
   5 mit fachlicher Korrektheit zuerst und Testfall im Begleittext; 6 vorerst für alle Klassen; 7; 8; 9; 10 mit Paarform in Entwürfen, sonst Sternchen). Offen: 11.
2. Schritt 8 ausgesetzt (Jan 23.10.). Wieder aufnehmen: Lia bekommt data/pruefung/kodierbogen.html, ihre CSV mit
   `kodierung` auswerten; Blindvergleich, sobald der unterricht-Chat P01–P17 abgelegt hat.
5. Übernahme: Jan beantwortet die offenen Fragen (Abschnitt Stunden und Teile) und entscheidet über
   plan-webapp-gleichstand.md (A Befund, C Gleichstand mit claude.ai, je Punkt, Neustart von webapp.service nur mit
   seinem Okay). Lia schaut die Zuordnung an; umhängen geht in der Web-App. Weiterschreiben in einem übernommenen
   Gespräch einmal echt ausprobieren. Fehlende Dateien: Jan bekommt fehlende.md, Lia liefert ein ZIP.
4. Löschung der Rohdaten spätestens 31.12.2026 (auch wenn Schritt 8 ausfällt): data/lia/chats.json, data/luecken/chats.json, data/dezember/chats.json, data/namen.json,
   data/lia/zuordnung.json, data/export/ (users.json), data/chatliste.tsv. Danach nur Anonymisiertes.
3. Instanz für die claude-Läufe in Schritt 6: Vorschlag AGENTKIT_INSTANZ=lia/instanz (es sind Lias Daten).

## Gelernte Regeln
- (noch keine)
