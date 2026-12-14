# Status: Agent chat (Lia)

## Zweck
Gespräche für Lia in der Web-App (shared/webapp, „Gespräch in der Mitte“, Bauplan shared/webapp/bauplan-gespraech.md,
Jans Okay 10.11.2026): mehrere Gespräche, je an einer Klasse, Reihe oder Stunde oder ohne Ort, mit vollem Verlauf
über die claude-Sitzung, Fotos, Dateien, Lias Ablage am Ort, „Was haben wir bisher?“ und „Auftrag ordnen“. Daneben
läuft die alte Spalte „Fragen“ weiter, bis die Web-App umgeschaltet hat. Startet nie einen Auftrag und handelt nie
nach außen; „Daraus Auftrag machen“ macht die Web-App. Plan der Fragen: plan.md (Jan 30.10.2026).

## Word-Dateien im Gespräch (14.12.2026, Plan plan-word-im-gespraech.md, Schritt 2)
- worddateien.py (nur Bordmittel): Hat Lia im Gespräch eine .docx geschickt, bekommt Claude bei jeder Nachricht die
  Liste der Word-Dateien mit ihren Fassungen und die Anleitung. Will Lia eine Änderung, hängt Claude einen Block
  ```` ```aenderung ```` mit `{"datei", "wunsch"}` an (oder `{"datei", "zurueck_zu": k}`). Python nimmt ihn aus der
  Antwort (Lia sieht ihn nicht), legt eine Fassung an und gibt den Wunsch an lia/schnell (Wunsch-Art worddatei).
  Ungültige Blöcke oder fremde Dateinamen: ein Satz unter der Antwort, nichts geändert.
- Fassungen je Datei: 0 = hochgeladen, dann je Änderung eine. Je Datei läuft ein Wunsch, weitere warten und bauen
  auf dem Ergebnis auf. „Zurück“ kopiert eine frühere Fassung als neue, ohne Lauf. Die Datei kommt ins Gespräch
  (data/gespraeche/<id>/fassungen/<Name ohne Endung>/<n>/ mit PDF und Seitenbildern), sobald `gespraech()` oder
  die nächste Nachricht sie abholt; gelöscht mit dem Gespräch. Lias hochgeladene Datei bleibt unverändert.
- Echt 14.12.2026 (Kopie von Arbeitsblatt_4.docx, Gespräch in einem Temp-Ordner, Konto token, mit Lias Wissen):
  Frage „passt Aufgabe 2 zum Text?“: Claude fand die vertauschten Buchstaben und einen Tippfehler, fragte nach,
  kein Block. „Ja, mach das“: Block mit den Zeilen wörtlich, schnell änderte genau diese Absätze (24 s). Aufgabe 4
  angefügt, „nimm das zurück“ (sofort), Aufgabe 4 wieder (fett wie die anderen, nach einer Korrektur in
  worddatei.py: Feld `wie`). Farbe und Schriftgröße: zuerst schickte Claude den Wunsch trotzdem (schnell lehnte
  richtig ab), seit dem geschärften Prompt sagt Claude selbst, dass das nicht geht, und schickt nur den machbaren
  Teil. Gesprächsnachricht 9–17 s, 0,14–0,24 USD (Lias Wissen, steigt mit dem Verlauf); Änderung in schnell
  21–25 s, meist 0,05–0,06 USD. Probe-Sitzungen gelöscht.
- Grenze: Claude sieht im Gespräch nur den Text der Datei (textfassung), nicht fett oder kursiv. In der Probe glaubte
  es die Annahme „Aufgabe 1 ist nicht fett“ und ließ sie fett setzen, obwohl sie es schon war (harmlos).
- **Ausgeschaltet** (`worddateien.AN = False`), bis die Web-App die Fassungen zeigt (Schritt 3, Chat von
  shared/webapp): Die Web-App nutzt die Gespräche schon, Lia läse sonst „die Datei kommt gleich“ und sähe nichts.
  Aus heißt: Claude bekommt keine Anleitung und schickt keine Blöcke; Abholen und Schnittstelle laufen trotzdem.
  Einschalten mit Schritt 3 (Zeile in worddateien.py, lia-chat startet je Nachricht neu).

## Aus der Untersuchung 11/2026 (16.11.2026, Hauptordner-Chat mit Jans Okay)
- systemd/lia-chat-aufraeumen.service hat MemoryMax=300M. Die installierte Unit ist noch die alte, bis Jan das
  Kopieren und daemon-reload freigibt.

## Stand (10.11.2026)
- Lias Wissen im Gespräch (Jan 10.11.2026, „Lias Chat soll alles wissen“, Zugang „Lia + Auswertung“): Claude darf
  mit Read in allen Ordnern unter lia/ lesen außer lia/chat (davon nur data/gespraeche, Lias Gespräche) und Ordnern
  mit Punkt (lia/.claude: Kopien des ganzen Repos). Nicht: Jans Agenten, shared/, ~/.claude; .env sperrt agentkit in
  jedem Lese-Ordner. Neue Lia-Ordner gehören von selbst dazu. In denselben Ordnern auch Glob und Grep
  (claude_lauf suchen=True, agentkit bc71bff): Claude findet und durchsucht Dateien selbst. Die Übersicht
  (wissen.karte: Grundlagen mit einem Satz, Zweck jedes Lia-Agenten, Katalog von lia/unterricht mit absoluten
  Pfaden, Ordner bis Tiefe 3 mit Dateizahl, Lias andere Gespräche) geht mit der ersten Nachricht einer Sitzung mit,
  heute ca. 32 KB; fortgesetzt nur, was seit der letzten Übersicht dazukam (data/gespraeche/<id>/karte.txt). Der
  Prompt sagt: passt die Nachricht, erst suchen und lesen, dann antworten, Quelle nennen, nie „ich sehe nichts“
  ohne nachzusehen. Mit Wissen 15 Schritte und 2 min mehr. Fortsetzen der Sitzung geht weiter: Alle
  Gesprächsläufe sind lese_ordner-Läufe im selben Arbeitsordner data/nur_lesen/, die Zahl der Lese-Ordner ändert
  daran nichts.
- Echt 10.11.2026 über den Dienst (Testgespräch an Straftheorien, danach gelöscht): Lias Frage „hast du alle
  Materialien … Kriterien für eine gute Reihe/Einheit?“: Claude las Kriterien_gute_Unterrichtseinheit.txt, gab die
  12 Kriterien richtig wieder und zählte Lias übrige Grundlagen auf; 15 s, 2 Schritte, 0,16 USD (erste Nachricht mit
  Übersicht). Fehler darin: Katalog-Zeilen „nur Dateinamen“ hielt er für unlesbar, seitdem erklärt die Übersicht
  sie. Folgefrage „was haben mir die Seminarleiter in den Feedbacks … rückgemeldet?“: fortgesetzt, 6 Schritte
  (Feedback-Dateien, entwicklung.md gelesen), 19 s, 0,24 USD, gegliedert nach wiederkehrenden Themen, ohne Namen.
- Echt mit Glob/Grep (10.11.2026, 14:51, Testgespräch gelöscht): „welche fälle hat die recherche … gefunden? und
  welche passen am besten?“: Claude fand selbst recherche/STATUS.md und das Dossier, nannte die fünf Fälle mit
  Eignung und Risiken, Reihenfragen als Bausteine und offene Rückfragen; 27 s, 6 Schritte, 0,29 USD. Danach die
  Kriterien-Frage fortgesetzt: 12 Kriterien richtig, 14 s, 0,33 USD (der Verlauf geht mit). Rest: Er behauptete
  wieder, von einigen Feedbacks gebe es nur den Dateinamen (las sie in dieser Antwort nicht nach).
- Gespräche gebaut, mit Tests ohne Netz (tests/test_gespraech.py) und echtem Lauf über den Dienst (10.11.):
  drei Nachrichten an der Reihe Straftheorien (eine mit Foto, zwei fortgesetzt), dann bisher und auftrag.
  Je 8–15 s Lauf, 0,05–0,09 USD je Nachricht (steigt mit dem Verlauf), Sonderläufe ca. 20 s, 0,07 USD; zusammen
  0,35 USD. Foto richtig gelesen, Gedächtnis über die Sitzung hielt, Bausteine und Überschriften kamen wie verlangt.
  Testgespräch, Sitzung und Antworten danach gelöscht. Die Web-App nutzt die Gespräche noch nicht.
- Read-Grenze: agentkit.claude_lauf `lese_ordner` (Hauptordner-Sitzung „agentkit: Read mit Pfadgrenze testen“).
  Im echten Lauf wollte Claude eine Datei außerhalb gar nicht erst öffnen (lehnte selbst ab); dass die Grenze
  technisch hält, belegt der agentkit-Test, nicht dieser Lauf.
- Websuche in Gesprächen (agentkit 059a9b2: lese_ordner mit WebSearch/WebFetch): lia/chat schaltet sie je Lauf
  über die eigene cfg-Kopie (ohne Häkchen nur Read, mit Häkchen dazu WebSearch und WebFetch auf [webfetch]
  recherche). Echt 10.11.: Frage zur bpb mit Netz 45 s, 5 Schritte, 0,14 USD, mit Quellen; Folgenachricht ohne
  Netz fortgesetzt, 4 s, aber 0,21 USD (die Webinhalte gehen im Verlauf mit). WebFetch auf ein PDF lieferte nur
  unlesbaren Datenstrom, Claude sagte das offen. Testgespräch danach gelöscht.

## Stand der alten Spalte „Fragen“ (03.11.2026)
- Läuft seit 30.10. (Dienste lia-chat.path, lia-chat-aufraeumen.timer täglich 03:40). Die Web-App ist angeschlossen
  (`WEBAPP_CHAT=an`), schickt aber noch kein `netz` und keine `dateien` (Bedarf in Punkt 24 der Haupt-STATUS).
  Lia selbst hat bisher keine Frage gestellt.
- Ausbau 02.11.2026, je mit Tests und echtem Lauf (Testeinträge danach aus dem Verlauf gelöscht):
  - Allgemeine Fragen ohne Ort: kein erzwungener Schulbezug. Echt: 8 s, 0,03 USD.
  - Websuche (`netz`): WebSearch und WebFetch, WebFetch nur auf `[webfetch] recherche`. Echt (KMK und KI):
    23 s, 3 Schritte, 0,07 USD, mit Quellen als Links; kmk.org stand nicht auf der Liste (1 Aufruf abgelehnt), die
    Antwort stützte sich darum auf Berichte darüber.
  - Dateien: Text über agentkit.textfassung in den Prompt. Echt (Word, 4 Aufgaben): 10 s, 0,04 USD, Datei danach weg.
  - „Gründlich“ echt: 138 s, 0,05 USD. Brachte Überschriften und eine Tabelle; seitdem verlangt der Prompt nur
    fett, Listen und Links (schmale Spalte).
- Tests schreiben nicht mehr ins echte logs/chat.log (tests/__init__.py).
- Strukturplan Bauschritt 2 (03.11.2026, docs/struktur-pflege-plan.md): Reihen kommen über agentkit.struktur
  (altes und neues Format), erkannt nur an ihrer id. Lerngruppe im neuen Format von der Klasse
  (lia/instanz/lerngruppen.toml), Stunden aus reihe["stunden"] (nur sichtbare, Nummer zählt struktur). Eigene
  kennung, Ersatzweg über lia/unterricht/reihen.toml und Stück aus theater.toml sind weg. Kontext-Text für alle
  14 echten Reihen byte-gleich wie vorher. Kaputte reihen.toml oder lerngruppen.toml (auch Rechte nicht 600):
  StrukturFehler, Antwort ohne Reihe, Meldung an Jan (ohne Lerngruppen-Text). Kein Neustart nötig
  (lia-chat.service ist oneshot und startet je Frage neu).

## Aufbau
- Code: agent.py (Einstieg, Warteschlange data/fragen/, alte Fragen, Aufräumen), gespraechlauf.py (Gespräche
  beantworten, Ablage, Sonderläufe, Aufräumen der Gespräche), worddateien.py (Word-Dateien im Gespräch, Fassungen,
  Wünsche an lia/schnell; nur Bordmittel, lädt lia/schnell/schnittstelle.py unter eigenem Namen), wissen.py (Lese-Ordner und Übersicht über Lias Wissen;
  rein, Grundlagen-Liste KERN von Hand gepflegt), gespraechablage.py (Gespräch als Datei, Sperre; nur
  Bordmittel), kontext.py (Ort über agentkit.struktur, Prompts; rein), chatverlauf.py (Verlauf der alten Spalte),
  schnittstelle.py (für die Web-App, nur Bordmittel), tests/.
- .venv: lia/chat/.venv, agentkit per .pth, Pakete aus requirements.txt (pypdf, python-docx, python-pptx samt
  Abhängigkeiten, Versionen wie lia/unterricht; Jan 02.11.2026). Kein openpyxl, also kein Excel.
- Dienste: Vorlagen in systemd/, installiert in ~/.config/systemd/user/, AGENTKIT_INSTANZ=lia/instanz. Gespräche
  laufen über dieselben Dienste (lia-chat.path auf data/fragen/), nichts an den Diensten geändert.
- Laufzeitdaten: data/ (fragen/, antworten/, gespraeche/, dateien/<id>/, nur_lesen/ (muss leer bleiben), tmp/,
  verlauf.jsonl). Logs: logs/ (ohne Nachrichtentext, Dateinamen und Adressen).
- claude-Sitzungen: alte Fragen und Sonderläufe in ~/.claude/projects/-home-agent-agenten-lia-chat/ (gleich nach dem
  Lauf gelöscht), Gespräche in ~/.claude/projects/-home-agent-agenten-lia-chat-data-nur-lesen/ (Arbeitsordner der
  lese_ordner-Läufe), gelöscht mit dem Gespräch.

## Gespräche (Schnittstelle für shared/webapp)
`sys.path` um lia/chat ergänzen, dann `import schnittstelle` (nur Bordmittel). Alle Funktionen haben `ordner=`
(Standard lia/chat/data). Ungültiges: `schnittstelle.GespraechFehler` (ValueError), Text ist ein Satz für Lia.
- `ort`: `None` (ohne Ort) oder `{"ebene": "klasse"|"reihe"|"stunde", "id": "<id aus agentkit.struktur>"}`, nur
  diese zwei Felder. Geprüft wird nur die Form; ob es die id gibt, sieht der Agent (sonst Hinweis „Ort gibt es
  nicht mehr“ an Claude). Kontext je Ebene aus lia/instanz/reihen.toml: Klasse = Fach, Klasse, Lerngruppe, Reihen
  mit Stand und Reihenfrage; Reihe = wie bisher (Reihenfrage, Lerngruppe, Notizen, Behandelt, Merksätze, Stunden);
  Stunde = Reihe plus „Gerade offen: Stunde n: Thema“.
- `gespraech_anlegen(name="", ort=None) -> id` (12 Hex). Name bis 80 Zeichen; leer = Name aus der ersten
  Nachricht (erste Zeile, bis ca. 50 Zeichen, `name_vorschlag` bleibt True, bis Lia umbenennt).
- `gespraeche(ort=None) -> list` jüngste zuerst. `ort=None`: alle; `schnittstelle.OHNE_ORT` ("ohne"): nur ohne Ort;
  ein ort-Dict: genau dort (nicht darunter, das setzt die Web-App aus der Struktur zusammen). Je Eintrag:
  `{"id", "name", "ort", "angelegt", "zuletzt", "nachrichten" (Zahl der Einträge), "laeuft" (Antwort steht aus),
  "neu" (Antwort, die Lia noch nicht gesehen hat), "vorschau" (letzter Eintrag, bis 160 Zeichen, ein Absatz)}`.
  Neue Gespräche ohne Nachricht heißen in der Liste „Neues Gespräch“.
- `gespraech(id) -> dict | None`: `{"id", "name", "name_vorschlag", "ort", "angelegt", "zuletzt", "gesehen" (Zahl
  gesehener Antworten), "laeuft", "eintraege": [...], "word": [...] (nur, wenn Lia eine .docx geschickt hat)}`.
  Holt dabei fertige Änderungen aus lia/schnell ab (unter der Sperre). Solange eine Fassung "wartet" oder "laeuft",
  bitte wie bei Antworten alle 2 s neu lesen. `word`: je Datei `{"name", "fassungen": [{"n", "art": "hochgeladen"|
  "aenderung"|"zurueck", "nachricht" (id der Nachricht), "zeit", "stand": "fertig"|"wartet"|"laeuft"|"zu_gross"
  (nichts geändert)|"fehler", "wunsch", "zurueck_zu", "text" (Satz für Lia, was geändert ist bzw. warum nicht),
  "datei", "pdf", "vorschau" (Liste), "seiten" ([vorher, nachher] oder None)}]}`; Pfade relativ zu
  `data/gespraeche/<id>/`. Die jüngste fertige Fassung ist die aktuelle.
  Einträge älteste zuerst:
  - Lia: `{"id": nachricht_id, "rolle": "lia", "zeit", "text", "fotos": [Namen], "dateien": [Namen],
    "gruendlich", "netz", "stand": "wartet"|"fertig"|"fehler", "fehler": None|Fehlerart}`
  - Claude: `{"id": nachricht_id (dieselbe wie Lias Nachricht), "rolle": "claude", "zeit", "text", "gruendlich",
    "netz", "fassungen": [{"datei", "n"}]}` (fassungen: die mit dieser Antwort angestoßenen, unter der Antwort zu
    zeigen; fehlt bei alten Einträgen). Nur erfolgreiche Antworten stehen hier; Fehlertexte nur in der Antwort (antwort_holen).
  - Anhänge liegen in `data/gespraeche/<id>/<nachricht_id>/<Name>` (für Anzeige und Download der Web-App).
- `umbenennen(id, name)`, `umhaengen(id, ort)` (Claude bekommt den neuen Ort mit der nächsten Nachricht),
  `gesehen(id)` (setzt „neu“ zurück), `loeschen(id) -> bool` (Gespräch und Dateien sofort, die claude-Sitzung beim
  nächsten Aufräumen). Unbekannte id: GespraechFehler (loeschen: False).
- `nachricht(id, text, dateien=None, gruendlich=False, netz=False) -> nachricht_id`. text bis 60.000 Zeichen (leer
  nur mit Anhang). `dateien`: Liste `(Name wie hochgeladen, Pfad)`; Fotos .jpg/.jpeg/.png bis 5, .pdf/.docx/.pptx bis
  3, je bis 20 MB. HEIC/HEIF: GespraechFehler mit Satz für Lia (iPhone auf „Maximale Kompatibilität“ oder
  Bildschirmfoto). Die Dateien werden verschoben (bei Fehler bleibt alles liegen). Solange eine Antwort aussteht
  (`laeuft`), ist keine zweite Nachricht möglich (GespraechFehler). `gruendlich` = Opus (Schalter je Gespräch hält
  die Web-App und schickt ihn mit jeder Nachricht), sonst Sonnet.
- `bisher(id) -> nachricht_id` („Was haben wir bisher?“: ### Entschieden, ### Verworfen, ### Offen, Bausteine) und
  `auftrag_ordnen(id) -> nachricht_id` (Auftragstext in Lias Ich-Form, schlichter Text bis ca. 3.000 Zeichen, ohne
  Tabellen und Codeblöcke: Wunsch, entschieden, verworfen, offen; für das Feld in „Neu“). Laufen ohne Sitzung über
  den Verlauf als Text, ihre Antwort kommt nicht ins Gespräch. Gespräch ohne Antwort: GespraechFehler.
- `antwort_holen(nachricht_id) -> dict | None` (None = noch nicht fertig; Vorschlag: alle 2 s):
  `{"id", "gespraech", "art": "nachricht"|"bisher"|"auftrag", "zeit", "ok", "text", "fehler", "wieder_frei",
  "chip" ("Ethik › 8 › Straftheorien › Stunde 2"), "gruendlich", "netz"}`, bei erfolgreichen Nachrichten dazu
  "fassungen" wie im Claude-Eintrag. `fehler`: None, "limit" (`wieder_frei`
  z. B. "31.10. 14:30"), "belegt", "zeit", "technik" (Jan hat eine Meldung), "ungueltig" (Gespräch gelöscht). Bei
  Fehlern steht in `text` ein Satz für Lia, Lias Eintrag hat dann `stand` "fehler" und sie kann neu schicken.
- Antworttext ist Markdown: Überschriften (##, ###), Listen, Tabellen, **fett**, Links, mit Netz „Quellen:“ als
  `[Titel](URL)`. Bausteine als Codeblock mit Sprache `baustein <art>`, art aus reihenfrage, merksatz,
  arbeitsauftrag, fall, text; im Block nur der Text (Absätze, Listen). Bausteine können eingerückt in Listen stehen.
- Zeiten: schnell meist 10–20 s (mit Lesen in Lias Wissen länger), Grenze 6 min (gründlich 10 min, mit Netz je
  2 min mehr), plus bis 1 min Warten auf einen Platz.
- Ablage am Ort: Dateien direkt in `lia/instanz/ablage/<id>/` für den Ort und die Ebenen darüber (Fach, Klasse,
  Reihe, Stunde) gehen mit: PDF/Word/PowerPoint als Text (zusammen bis 40.000 Zeichen), JPG/PNG als Foto (bis 5 je
  Lauf, die jüngsten; in den Gesprächsordner kopiert, weil Read nur dort darf), Excel nur mit Hinweis (kein
  openpyxl). Jede Datei geht einmal je Gespräch mit (geänderte erneut); eine abgelegte Datei, die später dazukommt,
  mit der nächsten Nachricht.
- Aufbewahrung (Jan 09.11.2026): 30 Tage ab der letzten Nachricht, dann Gespräch, Dateien und Sitzung weg (täglich
  03:40, lia-chat-aufraeumen.timer).
  Ausnahme (Jan 14.12.2026): Gespräche mit `"herkunft": "claude.ai"` (aus Lias claude.ai-Chats übernommen,
  lia/auswertung/uebernahme.py) bleiben ohne Frist (`gespraechablage.alt`).

## Alte Spalte „Fragen“ (Schnittstelle bis zum Umschalten)
- `sys.path` um lia/chat ergänzen, dann `import schnittstelle` (nur Python-Bordmittel, Module schnittstelle und
  chatverlauf):
  - `frage_stellen(text, ort=None, gruendlich=False, ordner=ORDNER, netz=False, dateien=None) -> id` (12
    Hex-Zeichen). Ungültig: `FrageFehler` mit Satz für Lia (leer, über 4.000 Zeichen, Ort falsch, Dateien falsch).
  - `ort`: None (ohne Ort) oder `{"reihe": "<id>", "stunde_id": "<id>", "stunde": n, "chip": "Ethik › 8 ›
    Straftheorien", "stunde_thema": "…", "materialien": ["Titel", …]}`; nur `reihe` ist Pflicht. Reihe, Lerngruppe,
    Stunden usw. liest der Agent selbst über agentkit.struktur aus lia/instanz/reihen.toml. `stunde_id` (neu
    03.11.2026, freiwillig): Steht die Stunde mit dieser id in der Reihe, nimmt der Agent Nummer und Thema von dort
    (auch ausgeblendete); sonst wie bisher `stunde` mit `stunde_thema` (oder dem Thema der Stunde mit dieser
    Nummer). Die Web-App schickt heute noch keine `stunde_id`.
  - `netz=True`: Lias Häkchen „Im Netz nachsehen“. Dauert länger (ca. 20–60 s, Grenze 4 bzw. gründlich 6 min).
  - `dateien`: Liste von `(Name wie hochgeladen, Pfad der hochgeladenen Datei)`, höchstens 3, nur .pdf/.docx/.pptx,
    je bis 20 MB. Die Dateien werden nach data/dateien/<id>/ verschoben (Name bereinigt); bei `FrageFehler` bleibt
    alles, wo es war, dann räumt die Web-App ihre Uploads selbst weg.
  - `antwort_holen(id) -> dict | None` (None = noch nicht fertig, Vorschlag: alle 2 s nachfragen),
    `wartet(id) -> bool`, `verlauf() -> list` (beantwortete Fragen, älteste zuerst: id, zeit, reihe, chip,
    gruendlich, netz, frage, antwort, dateien (Namen), dateitext).
- Antwort: `{"id", "zeit", "ok", "text", "gruendlich", "netz", "reihe", "chip", "fehler", "wieder_frei"}`. `fehler`:
  None, "limit" (Kontingent voll, `wieder_frei` z. B. "31.10. 14:30"), "belegt" (alle Plätze besetzt, 1 min
  gewartet), "zeit", "technik" (Jan bekommt eine Meldung), "ungueltig". Bei Fehlern steht in `text` ein fertiger
  Satz für Lia. `text` ist Markdown: fett, Listen und mit `netz` Links `[Titel](URL)` unter „Quellen:“.
- Dateien statt Aufruf: Die Web-App schreibt nur data/fragen/<id>.json (über data/tmp, atomar); systemd startet den
  Agenten. Antwortzeit schnell ca. 10 s, gründlich (Opus) ca. 2–3 min, Zeitgrenze 2 bzw. 5 min.

## Entscheidungen
- 10.11.2026 (Jan): „Lias Chat soll alles wissen“, Zugang „Lia + Auswertung“: alle Lia-Ordner samt UBs+Feedback
  (Namen von Erwachsenen) und lia/auswertung (claude.ai-Export, kann auch Chats von Jan enthalten); nicht der ganze
  Server (Jans Mails, Uni, Zugänge). Schülernamen gibt Claude nie wieder (Prompt).
- 09./10.11.2026 (Jan, gespraech-plan 3 und Bauplan): Sitzung fortsetzen statt letzter 6 Fragen, Read für Fotos
  mit Pfadgrenze, Sonnet Standard und gründlich (Opus) je Gespräch, Kosten auf Lias Kontingent, 30 Tage ab
  letzter Nachricht. HEIC vorerst abgelehnt (bräuchte ein Paket).
- 10.11.2026: Gespräche laufen über dieselbe Warteschlange data/fragen/ (Eintrag mit "art"), also ohne neuen Dienst.
  Eine Nachricht nach der anderen je Gespräch (eine Sitzung verträgt keine zwei Läufe zugleich).
- 10.11.2026: Sonderläufe ohne Sitzung über den Verlauf als Text (bis 90.000 Zeichen, älteste zuerst weg), damit
  sie nicht im Gespräch landen. Geht eine Sitzung verloren oder liefert Fortsetzen nichts, startet der Agent
  einmal neu mit dem Verlauf als Text. Prompt höchstens 120 KB (claude -p: 128 KB), gekürzt wird zuerst Verlauf,
  dann Ablage, dann Dateien, nie Lias Nachricht.
- 30.10.2026 (Jan): Plan wie plan.md, mit Ordner, .venv und Diensten. Verlauf 30 Tage, Wartegrenze auf einen Platz
  1 min (kein eigener Platz für den Chat).
- 30.10.2026: Warteschlange in Dateien statt Unix-Socket (kein Dauerdienst, Muster wie shared/auftraege).
- 30.10.2026: Claude ohne Werkzeuge (`--tools ""` über eine Kopie der Einstellungen in agent.py), höchstens 3
  Schritte. Schnell = art "routine" (Sonnet, in der Sparstufe Haiku), gründlich = "anspruchsvoll" (Opus).
- 30.10.2026: claude legt jede Sitzung unter ~/.claude/projects/-home-agent-agenten-lia-chat/ ab; der Agent löscht
  sie nach jedem Lauf, der Timer täglich alle übrigen.
- 30.10.2026: Hinweis auf „Daraus Auftrag machen“ nur, wenn Lia ausdrücklich Material will (vorher kam er bei
  jeder Antwort).
- 02.11.2026 (Jan, „Ja, so umsetzen“): Websuche nur auf Lias Häkchen, WebFetch nur auf die Domains von Lias Recherche
  (in agent.py übernommen, shared/einstellungen.toml unverändert; fehlt die Liste, nur WebSearch), höchstens 8
  Schritte. Der Text der Frage geht dabei als Suchanfrage hinaus (Hinweis „keine Namen“ macht die Web-App).
  03.11.2026 (Jan): kmk.org auf `[webfetch] recherche` (gilt auch für lia/recherche).
- 02.11.2026 (Jan): Dateien: PDF, Word, PowerPoint (Pakete wie lia/unterricht), kein Excel, keine Fotos (bräuchten
  das Werkzeug Read). Datei gleich nach der Antwort gelöscht (auch bei Fehlern, spätestens nach 24 h vom Aufräumen),
  ihr Text bleibt im Verlauf (30 Tage) und geht bei Folgefragen am selben Ort mit (jeweils der jüngste). Alle
  Dateien einer Frage zusammen höchstens 60.000 Zeichen.

## Offene Punkte
00. Word im Gespräch: Schritt 3 (Anzeige der Fassungen in der Web-App, Chat von shared/webapp, vorher Skizze für
   Jan), Schritt 4 (Probe mit Lia). Offen für Jan: Entscheidung 1 im Plan (neueste Fassung zusätzlich in „Deine
   Dateien“ am Ort ablegen, damit sie die 30 Tage überlebt; heute nur im Gespräch). Fall 4 des Plans (neues
   Dokument aus dem Gespräch) ist nicht gebaut.
0. Kosten mit Lias Wissen (erste Nachricht ca. 0,16–0,29 USD, Folgenachrichten steigen mit dem Gelesenen) nach
   zwei Wochen ansehen. Beobachten: Claude hält Katalog-Zeilen „nur Dateinamen“ manchmal noch für unlesbar.
1. Kosten: Nachrichten nach einer Websuche sind teurer (Webinhalte im Verlauf). Nach zwei Wochen ansehen.
2. Web-App: auf die Gespräche umschalten (Bauplan Schritt 6). Danach als Vorschlag an Jan: frage_stellen,
   chatverlauf, data/verlauf.jsonl und die alten Punkte (stunde_id, Häkchen und Datei-Feld der alten Spalte,
   Punkt 24 der Haupt-STATUS) wegräumen.
3. Echt noch nicht gesehen: lange Gespräche (Kontextgrenze, Kosten nach zwei Wochen ansehen, gespraech-plan 3.4),
   Ablage am Ort mit echten Dateien (die Web-App schreibt sie noch nicht), gründlich (Opus) im Gespräch.
4. Aufräumen löscht in ~/.claude/projects/-home-agent-agenten-lia-chat/ jede Sitzung ohne Gespräch, die älter als
   1 h ist, also auch Sitzungen eines Entwickler-Chats, der in lia/chat gestartet wurde (vorher: alle, täglich).
   Sauberer: `--no-session-persistence` in agentkit.claude_lauf für Läufe ohne Fortsetzen (Hauptordner-Chat).

## Gelernte Regeln
- (noch keine)
