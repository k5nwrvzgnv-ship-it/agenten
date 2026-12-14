# Status: Agent schnell (Lia)

## Zweck
Der schnelle Weg neben dem gründlichen (Plan docs/schnell-dokument-plan.md, Jan 10.11.2026): kleine Änderungen an
Lias Dokumenten und schnelle Dokumente, je ein claude-Lauf (Sonnet, ohne Werkzeuge) und danach der Renderer. Ziel unter
einer Minute. Was zu groß ist, geht von selbst als gründliche Nachbesserung an unterricht bzw. theater. Handelt nie
nach außen.

## Stand (10.11.2026)
- Gebaut mit Tests ohne Netz (tests/, 37 Tests, in pruefen.sh). Dienste installiert und eingeschaltet (Jans Okay
  10.11.2026): lia-schnell.path wartet auf data/wuensche/. Probe über den Dienst mit einem Wunsch an einen
  unbekannten Auftrag (ohne claude, Lias Daten unberührt): Antwort „ungueltig“ 0,4 s nach dem Ablegen, also kostet der
  Start des Dienstes fast nichts. Die Web-App nutzt den Agenten noch nicht (Plan Schritt 3, eigener Chat).
- Echter Lauf an Kopien (10.11., claude und Renderer echt, Kette und Agenten-Ordner als Kopie, Lias Instanz
  unberührt). Zeit = vom Lesen des Wunschs bis zur abgelegten Fassung, ohne Start des Dienstes:

  | Wunsch | Ergebnis | Zeit | davon claude | Kosten |
  |---|---|---|---|---|
  | Arbeitsblatt (echt, Spielfassung Entwurf 2, 31 KB, 12 Seiten): „B03 2 Min statt 1,5“ | genau dieser Block | 12,8 s | 5,6 s | 0,008 USD |
  | dasselbe: „Strichübersicht am Ende weglassen, mit Seitenumbruch“ | 4 Blöcke weg | 23,2 s | 7,3 s | 0,007 USD |
  | dasselbe: „Absatz unter ‚Worum es geht‘ höchstens zwei Sätze“ | genau dieser Absatz | 17,7 s | 10,4 s | 0,008 USD |
  | Folien (Beispiel aus FORMAT.md, Lias Stunde Singer/Aristoteles; echte Folien gibt es noch nicht): Satzanfang auf Folie „Unsere Leitfrage“ | Element ergänzt | 13,1 s | 6,3 s | 0,003 USD |
  | Schnelles Dokument an der Reihe Straftheorien: Handout drei Straftheorien mit Zuordnungstabelle | Arbeitsblatt, 2 Seiten, Lias Stil | 64,7 s | 59,2 s | 0,010 USD |

  Alle Änderungen minimal (übriger Inhalt wörtlich gleich), keine Korrekturrunde nötig. Renderer mit Vorschau für das
  große Blatt 4,7 s (ohne 1,1 s); der Rest der Zeit sind Start von claude und Warten auf einen Platz. Kosten weit
  unter der Schätzung (0,03–0,10 USD), vermutlich durch den Prompt-Cache. Das schnelle Dokument liegt mit 65 s knapp
  über dem Ziel (Claude schreibt das ganze Dokument). Inhaltlich brauchbar, ein Grammatikfehler („Welcher Grund
  findest du“); Claude bot wegen Lias Regel „drei Niveaus“ an, einfache und schwere Fassung nachzureichen.

## Lias eigene Word-Dateien (14.12.2026, Plan lia/chat/plan-word-im-gespraech.md, Schritt 1)
- worddatei.py (rein): nummeriert die Absätze mit Text (auch in Tabellen und Textkästen, alte Form der Textkästen
  nicht doppelt), fett und kursiv als <b>/<i> (keine Sternchen: Lia gendert mit *). Claude antwortet mit ersetzen,
  einfuegen_nach, loeschen, zeile_einfuegen_nach, zeile_loeschen an Nummern oder zu_gross. Python ändert eine Kopie,
  beide Formen eines Textkastens gleich, Läufe am Rand mit gleichem Text bleiben samt Schrift (Ankreuzkästchen „p“ in
  Wingdings), geänderte Textkästen wachsen mit (spAutoFit). Fest (nicht änderbar): Absätze mit Feld, Link,
  nachverfolgter Änderung, Inhaltssteuerelement; Löschen nicht bei Bild oder Abschnittswechsel.
- pruefen: Datei frisch lesen, kein Teil fehlt, Bilder/Tabellen/Textkästen/Abschnitte gleich viele, Absatztexte
  genau wie aus den Nummern berechnet, beide Formen der Textkästen gleich.
- agent.worddatei_aendern(quelle, wunsch, ziel, u, lauf_id, name): ein Lauf, eine Korrektur in derselben Sitzung,
  Seitenzahl vorher/nachher (LibreOffice), Hinweis an Lia, wenn das Blatt länger wird. Über die Warteschlange als
  Wunsch-Art worddatei (schnittstelle.worddatei, nur aus dem Gespräch in lia/chat; Schritt 2, 14.12.2026).
- Einfügen mit `"wie": m`: neuer Absatz nach n im Format von m (z. B. neue Aufgabe nach den Schreiblinien, fett wie
  der Aufgabentext darüber), den Absatzrahmen bekommt er von n (Word zeichnet Folgeabsätze mit gleichem Rahmen als
  einen Block; sonst stand eine Trennlinie plötzlich über der neuen Aufgabe). Nicht in Textkästen.
- Ohne Claude an Kopien aller 113 Word-Dateien Lias (je 3 ersetzen, einfügen, löschen, Tabellenzeile): 112 bestehen
  die Prüfung, 1 richtig abgelehnt (Absatz mit Bild löschen).
- Echt an Kopien von 10 ihrer Dateien (14.12., Konto token): 9 Änderungen fertig, 1 Layout-Wunsch richtig
  „zu groß“ mit Angebot zum Neubau. Keine Korrekturrunde. Gesamt 18–48 s, davon claude 7–38 s; der Rest ist Start
  von claude und zweimal LibreOffice für die Seitenzahl (je 3–4 s). Diese Läufe liefen mit Haiku (Sparstufe, das
  Kontingent stand bei 82 %), 0,003–0,008 USD. Mit Sonnet (Schritt 2, 6 Läufe): 21–25 s, meist 0,05–0,06 USD je
  Änderung (ca. 15.000 Tokens, Prompt-Cache selten warm), einmal 0,01 USD. Inhaltlich
  passend (Ankreuzoption, Checklistenpunkt, Kant-Text vereinfacht, Fragen einfacher, Tabellenblock und
  Tabellenzeile auf Türkisch, Niveaus markiert). Gefunden und behoben: neuer Punkt im Textkasten unsichtbar (feste
  Höhe), Kästchen fehlte, neue Aufgabe in den Hinweisen statt bei den Aufgaben, Absatznummern und
  Quellenbemerkungen in der Antwort an Lia. Ein Blatt wuchs von 1 auf 2 Seiten (Hinweis kam).
- Grenzen: andere Schriftmerkmale als fett/kursiv (Farbe, Unterstreichung) gehen in einem geänderten Absatz
  verloren, außer am unveränderten Rand. Aussehen umbauen geht nicht. Nur LibreOffice-Bild geprüft, nicht Word.
  Wie gut Claude Lias Absicht trifft (z. B. Merksatz als Aufgabe: einmal ohne Schreiblinie), zeigt erst die Probe
  mit Lia.

## Aufbau
- Code: agent.py (Einstieg, Warteschlange, claude, Renderer, Ablage, Weitergabe; worddatei_aendern), logik.py (rein:
  Beschreibung finden, Übersicht, Prompts, Antwort lesen, Änderungen anwenden), worddatei.py (rein: Lias eigene
  Word-Dateien), schnittstelle.py (für die Web-App, nur Bordmittel), tests/.
- .venv: lia/schnell/.venv, agentkit und renderer per agentkit.pth, Pakete aus requirements.txt (Versionen wie die
  .venv von lia/unterricht, Jan 10.11.2026).
- Dienste (Vorlagen in systemd/): lia-schnell.path (startet, sobald data/wuensche/ nicht leer ist),
  lia-schnell.service (oneshot, AGENTKIT_INSTANZ=lia/instanz, MemoryMax=600M, OnFailure=ausfall@). Kein Timer:
  Aufräumen am Anfang jedes Laufs (Antworten und worddateien/ nach 30 Tagen, liegengebliebene Arbeitsordner und
  Uploads nach 1 Tag).
- Laufzeitdaten data/: wuensche/, antworten/, dateien/<id>/ (Uploads bis zum Lauf), arbeit/<id>/ (während des
  Laufs), tmp/, worddateien/<id>/ (geänderte Word-Dateien Lias mit `<stem>-vorschau/`, 30 Tage wie die Antworten), fassungen/<ursprung>/eigene-<n>/ (Beschreibung, Datei und Vorschau jeder schnell geänderten Fassung,
  Grundlage weiterer schneller Änderungen), dokumente/<auftrag>/ (schnelle Dokumente mit <Name>.json daneben),
  eingang/ (Lias Dateien zu schnellen Dokumenten, über agentkit.auftraege). Logs: logs/schnell.log (ohne Lias Texte).
- claude-Sitzungen: werden nach jedem Wunsch gelöscht (nur die eigenen, per Sitzungs-ID).

## Ablauf
- Änderung: Fassung finden (Datei nr von bezug, oder eigene Fassung n der Kette), Beschreibung dazu
  (logik.beschreibung_finden: `<Name>.json` daneben wie bei theater und schnell, sonst `beschreibung.json` bzw.
  `beschreibung-<zusatz>.json` wie bei unterricht; bei eigener Fassung die Kopie in data/fassungen/). Claude bekommt
  Wunsch, Beschreibung mit Übersicht der Pfade, den passenden Abschnitt aus FORMAT.md und die Gelernten Regeln von
  unterricht bzw. theater, und antwortet mit Änderungen (setzen, loeschen, einfuegen an Pfaden des Originals),
  ganzer Beschreibung oder „zu groß“ (Format: logik.py oben). Python wendet an, prüft und baut mit dem Profil des
  Agenten der Kette (`profil.toml`); ein Fehler (Antwort, Änderung, BeschreibungUngueltig) geht einmal an Claude
  zurück. Die Datei kommt mit `fassungen.eigene_dazu` als eigene Fassung in dieselbe Kette (Notiz „Schnell geändert:
  <Wunsch>“, Art fassung), die alte bleibt.
- Zu groß, keine Beschreibung (z. B. theater/rollentabelle) oder auch nach der Korrektur ungültig:
  `auftraege.weitergeben(schnell, <agent>, …, bezug=<letztes erledigtes Ergebnis>, nachbesserung=True, still=True)`,
  danach startet der Agent lia-<agent>.service selbst. War die Grundlage eine schnell geänderte Fassung, hängt sie an.
  An schnellen Dokumenten gibt es keinen gründlichen Agenten: Lia bekommt „zu groß, bitte Auftrag unter Neu“.
- Lernen: nach jeder Änderung (auch zu groß) geht der Wunsch mit `feedback_modus = nur_lernen` still an feedback,
  der Agent startet lia-feedback.service. Nur wenn [weitergabe] schnell feedback erlaubt (lia/instanz/einstellungen.toml).
- Schnelles Dokument: Auftrag des Agenten schnell (quelle schnell-dokument, ort) in Lias Warteschlange, Lias Dateien
  per agentkit.auftraege nach data/eingang/<auftrag>/. Kontext: Ort über agentkit.struktur, Text der Dateien
  (agentkit.textfassung), Fotos per Read nur in diesem Ordner (lese_ordner), Gelernte Regeln von unterricht.
  Claude wählt arbeitsblatt, folien oder arbeitsmappe. Gebaut mit dem Profil von unterricht. Der Auftrag wird
  erledigt mit der Datei, Ergebnistext mit „Schnell erstellt, ohne Quellenprüfung.“, daten {"kern", "pruefen":
  Hinweis}. Damit erscheint er wie jedes Ergebnis (Web-App, Lias Zentrale) und lässt sich schnell ändern.

## Schnittstelle (für shared/webapp)
`sys.path` um lia/schnell ergänzen, dann `import schnittstelle` (nur Bordmittel). Alle Funktionen haben `ordner=`
(Standard lia/schnell/data). Ungültiges: `schnittstelle.WunschFehler` (ValueError), Text ist ein Satz für Lia.
- `aendern(bezug, text, nr=0, eigene=None, seite=None) -> id` (12 Hex). bezug: ID eines erledigten Auftrags von
  unterricht, theater oder schnell; nr: Index der Datei in dessen `ergebnis_dateien` (wie `dnr` der Web-App).
  `eigene=n`: statt dessen die eigene Fassung n der Kette von bezug (schnell geänderte haben eine Beschreibung;
  Lias hochgeladene nicht, sie gehen gründlich). seite: 1–999, nur als Hinweis an Claude. text bis 4.000 Zeichen.
  Ohne Datei: Rückmeldungen mit Datei schickt die Web-App weiter an den Feedback-Dienst.
- `dokument(text, ort=None, dateien=None) -> id`. ort: id aus agentkit.struktur (Fach, Klasse, Reihe, Stunde).
  dateien: `[(Name wie hochgeladen, Pfad)]`, bis 5, .pdf/.docx/.pptx/.xlsx/.jpg/.jpeg/.png je bis 20 MB, werden nach
  data/dateien/<id>/ verschoben (bei WunschFehler bleibt alles liegen).
- `worddatei(text, name, pfad) -> id`: Lias eigene Word-Datei ändern (nur .docx, text bis 12.000 Zeichen). Ruft
  lia/chat (worddateien.py) auf, nicht die Web-App. pfad wird nach data/dateien/<id>/ kopiert, nicht verschoben.
  Antwort wie unten mit `art` "worddatei", `stand` "fertig" | "zu_gross" (Aussehen, nichts geändert) | "fehler"
  (`fehler` zusätzlich "aenderung": auch nach der Korrektur keine gültige Änderung), dazu `datei` (absoluter Pfad
  in data/worddateien/<id>/, nur bei fertig), `pdf`, `vorschau` (Liste der PNG), `seiten` ([vorher, nachher]),
  `geaendert` (Absatznummern).
- `antwort_holen(id) -> dict | None` (None = noch nicht fertig; Vorschlag: alle 2 s), `wartet(id) -> bool`.
  Antwort: `{"id", "art": "aenderung"|"dokument", "zeit", "ok", "stand", "text", "fehler", "wieder_frei",
  "fassung", "auftrag", "sekunden", "usd"}`.
  - `stand`: "fertig" (neue Fassung bzw. Dokument da), "gruendlich" (läuft als Nachbesserung, `auftrag` = deren ID,
    `text` = „Das ist eine größere Änderung. Sie läuft jetzt gründlich und dauert länger.“), "zu_gross" (schnelles
    Dokument, nichts weitergegeben), "fehler".
  - `fehler`: None, "limit" (`wieder_frei` z. B. "31.10. 14:30"), "belegt", "zeit", "technik" (Jan hat eine
    Meldung), "ungueltig" (Dokument oder Wunsch unbekannt). Bei Fehlern steht in `text` ein Satz für Lia.
  - `fassung` (bei fertig): `{"agent" (der Kette), "bezug", "ursprung", "eigene" (n der neuen eigenen Fassung, bei
    schnellen Dokumenten None), "name", "datei" (relativ zum Ordner von agent), "vorschau" (relativ zum Ordner von
    agent, oder None)}`. Schnelles Dokument: `auftrag` = ID des erledigten Auftrags.
  - Seitenbilder: neben jeder Datei liegt `<stem>-vorschau/` mit `<stem>.pdf` und `<stem>-seite-NN.png`, wie bei
    Ergebnisdateien, auch neben der eigenen Fassung im Ordner des Agenten der Kette (`<agent>/<eintrag["datei"]>`,
    kopiert gleich nach `eigene_dazu`, also wenige Millisekunden später als der Eintrag). dateien.vorschau_info geht.
    Zugesichert (die Web-App liest dort, 10.11.2026): die Kopie in lia/schnell unter
    `data/fassungen/<ursprung>/eigene-<n>/<stem>-vorschau/` (daneben Datei und beschreibung.json) bleibt ebenfalls.
- Kennzeichen „von schnell“ (zugesichert): Die Notiz jeder schnell geänderten eigenen Fassung beginnt mit
  `schnittstelle.NOTIZ_PRAEFIX` („Schnell geändert: “, danach Lias Wunsch, zusammen bis 300 Zeichen). Fester:
  `schnittstelle.schnell_fassung(ursprung, n) -> bool` (True, wenn schnell ihre Beschreibung hat; nur diese
  lassen sich mit `aendern(…, eigene=n)` wieder schnell ändern).
- Welche Dokumente: `aendern()` nimmt Ergebnisse von unterricht, theater und schnell an (andere Agenten:
  „ungueltig“). Rückmeldungen mit Datei und zu anderen Agenten schickt die Web-App wie bisher an feedback.
  - `text`: Claudes Satz, was geändert ist (bzw. was das Dokument enthält, mit dem Hinweis am Ende).
- Zeiten: Änderung meist 13–25 s, schnelles Dokument um 1 min; Grenze je Lauf 4 min, höchstens 2 Läufe, plus bis
  1 min Warten auf einen Platz.

## Entscheidungen
- 10.11.2026 (Jan, Plan Abschnitt 6): eigener Agent, Rückmeldung am Dokument zuerst schnell, groß geht von selbst
  gründlich, schnelle Dokumente ohne Recherche mit Hinweis, Sonnet (`art="routine"`, in der Sparstufe Haiku),
  Pakete wie lia/unterricht.
- 10.11.2026: Claude schreibt Änderungen an Pfaden statt der ganzen Beschreibung (die ganze bleibt erlaubt). Grund:
  Lias Beschreibungen sind bis 38 KB; sie ganz neu ausgeben dauerte Minuten. Pfade beziehen sich auf das Original,
  damit die Reihenfolge gleichgültig ist.
- 10.11.2026: Eigene Warteschlange data/wuensche/ mit Pfad-Unit wie lia/chat (Start in Sekunden, die Web-App muss
  keinen Dienst starten). Neue Fassungen als eigene Fassung der Kette (agentkit.fassungen kennt nur Aufträge
  desselben Agenten in einer Kette); die gründliche Nachbesserung findet sie über fassungen.grundlage.
- 10.11.2026: Der Hinweis „schnell erstellt, ohne Quellenprüfung“ steht im Ergebnistext, nicht im Dokument (das
  Blatt geht an Schüler*innen). Auf Wunsch leicht änderbar.
- 10.11.2026: Auch nach der Korrektur ungültige Änderungen gehen gründlich statt als Fehler (Lias Wunsch geht nicht
  verloren).

## Offene Punkte
0. Plan Word im Gespräch, Schritt 2 (lia/chat): Wunsch mit Lias Datei über die Warteschlange, Fassungen je
   Gespräch, „nimm das zurück“. Seitenzahl vorher einmal je Datei merken spart 3–4 s.
1. Vor der ersten echten Weitergabe (zu groß, Lernen) die Zentralen neu starten (Haupt-STATUS Punkt 37, Jans
   Okay). Speicher-Spitze eines echten Laufs über den Dienst (claude und Renderer) ist noch nicht gemessen.
2. Web-App (Plan Schritt 3, eigener Chat, baut gerade): Anbinden; schnell geänderte Fassungen oben mit
   Seitenbildern statt als „von dir“ (Kennzeichen siehe Schnittstelle).
3. Gründliche Nachbesserung nach schnellen Änderungen: unterricht kopiert die Beschreibung des letzten eigenen
   Ergebnisses, theater baut aus seinem Ablauf neu. Schnelle Änderungen kommen dort nur über die angehängte Datei
   (fassungen.grundlage bzw. Anhang) an und können verloren gehen. Bedarf in Haupt-STATUS Punkt 37.
4. Schnelle Dokumente gehen als erledigter Auftrag auch an Lias Zentrale (Telegram). Eine Antwort dort würde ein
   Auftrag an schnell, den dieser Agent nicht abarbeitet (er liest nur data/wuensche/). Bedarf in Punkt 37.
5. Lias Formatvorlage (lia/unterricht/data/vorlagen/, formatvorlage.py) nutzt schnell nicht; heute gibt es keine.
6. Nach der Probe mit Lia: schnelles Dokument über 1 min (Sonnet schreibt alles), Haiku in der Sparstufe, wie oft
   „zu groß“ falsch eingeschätzt wird.

## Gelernte Regeln
- (noch keine)
