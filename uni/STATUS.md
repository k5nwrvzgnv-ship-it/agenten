# Status: Agent uni

## Zweck
Moodle und Unipostfach überwachen, Fristen, Zusammenfassungen, Lernsessions.

## Prüfungsphase WS 26/27 (Board-Auftrag 27.12.2026, Stand 28.12., 15:10 Uhr)
- Grundlage mit Wortlaut und Fundstellen: data/lernen/pruefungsphase/ (faktenblatt.md, szenarien.md, briefe/, quellen/ mit VwV). Board-Plan 1
  mit Rechner: https://jan.meldro.de/plan1 (Quelle im Board-Repo uni, docs/pruefungsphase-plan.html).
- **Entschieden (Jan 27.12., 22:31):** Praxis-Modul, Holzschutz, Computerbasierte Planung (CP), FP1 und FP2 dieses Semester;
  Nachhaltigkeit ins Sommersemester (in emma bis 02.02. abmelden, bis 17.05.2027 neu anmelden); Schwelle 70 %; Spracheingang
  nach dem 03.01., wenn die Schleifen stabil laufen; Token erzeugt Jan mit shared/pflege/token_erneuern.py.
- **Rechnung:** Aus FS 1 sind laut Jan 12 ECTS bestanden (AIW, AKH/Ingenieurholzbau), nach Februar also höchstens 48. Die
  Masterarbeit (ab 54 ECTS, SPO § 8 Abs. 3) beginnt in jedem Fall frühestens nach den Prüfungen im Juli 2027, Abschluss
  frühestens etwa April 2028. Nur ein Sonderstudienplan (RSPO § 7 Abs. 2, § 13 Abs. 1) könnte das vorziehen.
- **Briefe:** drei Entwürfe seit 27.12., 23:15 Uhr in der Freigabe (Prüfungsamt, Prüfungsausschuss, BAföG-Amt), laufen am 03.01.
  abends ab. Prüfungsausschuss tagt am 20.01. Antworten kommen ins HNEE-Postfach.
- **Offen bei Jan:** Formblatt 3 der Mutter in BAföG-digital nachgereicht (Frist 31.12.)? Token (siehe Token-Umstellung).
- **Offen ab 03.01.:** emma abgleichen (12 ECTS, Fachsemester, Versuche, Termine BIM/CAM und FP1) und mit
  pruefungen.json vergleichen; nach dem Eingangstest die Stunden in arbeit.json anpassen (sind Schätzungen).
- **Tägliche Schleifen, Dienst uni-lernen** (ohne Claude, Timer alle 15 min, Einstieg lernen.py, **läuft seit 28.12., 08:08 Uhr**,
  vier Proben am 28.12. um 8:12 Uhr zugestellt; am 28.12. auch lia-zentrale, leitstand, arbeitsplatz, webapp neu gestartet):
  lernplan.py (Formate, Fristen, Entscheidungen, Planer, Schichtplan nur lesend, Kalenderdatei), abfrage.py (Karten aller
  Module), eingangstest.py (20 Karten + 4 mündliche Fragen, höchstens 30 min), schleifen.py (Morgen 8 Uhr, Abend 20:30,
  Herzschlag), lerntexte.py (Aufbau Erledigt / Wartet auf dich / Als Nächstes). Regeln, die leicht übersehen werden:
  - Erst messen: Karten eines Moduls erst nach seinem Eingangstest (vorrang_bis), Tests Di 29.12.
  - Entscheidungstage gehen vor: Fragen mit Abmeldefrist kommen an ihrem Tag immer, sonst höchstens eine am Tag.
    CP Mo 18.01. (eine Entscheidung fürs ganze Modul), Holzschutz Di 19.01., Praxis Di 09.02., FP2 Mi 17.02.
    „Abmelden“ nimmt das ganze Modul aus dem Plan und fragt am nächsten Morgen und am Fristtag „in emma abgemeldet?“.
    Für Nachhaltigkeit kommt diese Frage am 31.01. und 02.02.
  - Ergebnis der Proben (Probeklausur, mündliche Probe, Vortrag) fragt uni nach „Erledigt“ ab, es steht am Entscheidungstag.
  - Konflikte je Modul einer, erst ab 4 fehlenden Stunden und nur vor der Abmeldefrist, nie enger gepackt. Für Holzschutz (22 h)
    und CP (15 h) ist „Antreten mit dem, was passt“ schon eingetragen (Jans Notiz); gefragt wird erst wieder, wenn sich
    die Fehlstunden um mehr als die Hälfte ändern.
  - **Telegram schickt von selbst nur Plan und Rückblick** (Jan 28.12.: „Immer nur Plan und Rückblick“; woche.json "telegram_lernen":
    "nie"), dazu die Fragen der Entscheidungstage. Tests, Grundlagen und Karten laufen im Gespräch. Die Knöpfe im Plan gehen weiter,
    damit startet Jan Test und Grundlage auch in Telegram. Die Frage nach Karten am Wochenende ist damit entfallen.
  - Karten kommen am Anfang des Gesprächs (unterricht.dran), fällige und bis zu 8 neue je Modul. Fällig ist eine Karte ab dem
    Tag, nicht ab der Uhrzeit (lernmodell.faellige). Ohne Anruf gibt es also keine neuen Einträge in verlauf.jsonl.
  Daten in data/lernen/: woche.json, pruefungen.json, arbeit.json, entscheidungen.json, meldungen.json (Knopf-Zuordnung
  120 Tage), schleifen.json (Herzschlag 30 Tage), <modul>/eingangstest/<datum>.json, <modul>/verlauf.jsonl.
  Probelauf 27.12. über alle Tage bis 28.02. an einer Kopie, dreimal (alles, nichts, die Hälfte erledigt): Entscheidungstage
  kamen jedes Mal am richtigen Tag, höchstens 5 Nachrichten am Tag. Plan: 117 h Bedarf, 79,5 h passen.
  Probe am Handy: `.venv/bin/python lernen.py --probe morgen|abfrage|abend|test|grundlage` (echte Nachricht, kein Herzschlag, beginnt
  mit „Probe ·“, die Abfrage hat nur 3 Karten).
- **Erst verstehen, dann Karten** (Jan 28.12.: „bevor ich mit lernkarten lerne, muss das wissen erstmal in seinen grundlagen gelegt
  werden“, „neugierde wecken“, „nicht auf cringe“, „bitte kein ki slop“): grundlagen.py. Je Thema ein Text in Schritten (echter Fall
  mit Schätzfrage, Auflösung und wofür, Prinzip, Begriffe, selbst erklären), Karten zu einem Thema erst nach „Ja, sitzt“. Ablauf:
  Eingangstest, dann je Lernblock die Grundlage zum schwächsten Thema, zur Abfragezeit ohne freie Karten die nächste Grundlage.
  Texte: data/lernen/{holzschutz,computerbasierte-planung}/grundlagen.json (14 und 15, alle Themen ab Score 3, Handarbeit 28.12.),
  Stand daneben in grundlagen_stand.json. belege.py prüft Fundstellen, Länge und Floskeln. Neue Texte im selben Ton schreiben.
  Holzschutz-Blätter liegen seit 28.12. auch in data/lernen/holzschutz/blaetter/ (vorher hing an keinem Lernblock ein Blatt).
- **Lernen im Gespräch** (Jan 28.12., 9:36: „mir gefällt meine instanz übehaupt nicht. ich glaube ich würde lieber mit Claude code
  telefonieren und auf anfrage dann auch schemas oder bilder bekommen.“): Das ist ab jetzt der erste Weg zum Lernen.
  - Claude Code kann seit 15.12.2026 Sprachanrufe (Knopf „Talk to Claude“, fünf Balken im Eingabefeld, Beta, auch Pro; Quelle:
    code.claude.com/docs/en/desktop, Abschnitt „Talk to Claude in a voice call“). Belegt für Chats am eigenen Rechner und in der
    Cloud, am Handy nur in der Cloud. Zu SSH-Chats und zu Deutsch steht dort nichts, das zeigt Jans erster Anruf.
  - Ordner telefon/ (eigener Chat, Modell Sonnet): CLAUDE.md = Gesprächsregeln, ./lernen.sh = Befehle (unterricht.py),
    .claude/settings.json lässt agenten/CLAUDE.md und Hooks weg, damit der Chat klein und schnell bleibt.
  - unterricht.py: gleicher Lernstand wie Telegram (lernen.Lauf ohne Versand, gleiche Sperre). start, thema, sitzt, test, karten,
    pruefung, bewerten, bild, suche, merken, abhaken, ende. Ein Befehl braucht etwa 0,5 s.
  - anruf.py: Gesprächsbuch data/lernen/telefon.json. Telegram ist während eines Anrufs still und schickt nach dem Lernen im
    Gespräch an dem Tag keine Texte, Tests und Karten mehr. Schalter woche.json "telegram_lernen": ohne_anruf (Vorgabe) | immer | nie
    (eingestellt seit 28.12., siehe oben).
  - seiten.py: Folien und Fotos als Bilder mit Textsuche, data/lernen/<modul>/seiten/ (index.json). Neue Unterlagen aufnehmen:
    ../dokumente/.venv/bin/python seiten.py bauen <modul> (nur dort gibt es pypdfium2).
  - Fehlt der Knopf im SSH-Chat: Chat auf Jans Mac, Befehle über `ssh agents-user` (letzter Abschnitt der CLAUDE.md dort).
    Nicht agent@uni.meldro.de: Den Namen kennt Jans Mac nicht mit dem richtigen Schlüssel (28.12., Permission denied).
  - Umfang 28.12.: 2.119 Seiten und 46 Fotos als Bild (280 MB, data/), dazu 277 Seiten Transkript nur als Text. 32 gesprochene
    Bildwünsche geprüft: bei 27 passt einer der ersten drei Treffer. Kanban, Exoskelett und Bohrwiderstand sind auf keiner Folie zu finden.
  - Zwei Proben 28.12. mit einem Unterauftrag als Chat, an einer Kopie, getippt: Grundlage Fäuletypen mit Foto und Schema, mündliche
    Prüfung mit Nachhaken. Kurze Antworten nach etwa 3 s, mit Bild oder Auswertung bis zu einer halben Minute. Echter Anruf: noch keiner.
  - Handy unterwegs: bräuchte ein privates GitHub-Repo mit Lerntexten und Folien (Cloud-Sitzung). Nicht gebaut. Jan will „erst am
    Rechner ausprobieren“ (28.12.), also erst nach dem ersten Anruf wieder ansprechen.
  - ElevenLabs (sprachpruefung.py) wird dafür nicht mehr gebraucht: `./lernen.sh pruefung holzschutz` nimmt dieselben Fragen.
- **Gebaut, aber nicht eingeschaltet** (Jan hat sich dagegen entschieden, siehe oben; nicht noch einmal anbieten) (Jan 28.12.: „möglichst flexibel und interaktiv … schnell auf mein feedback reagieren“):
  - Knopf „Plan ändern“ (nur ein Block, nur Karten, ganz frei, Modul zuerst; data/lernen/tageswunsch.json) und „Anderes Thema“.
  - Lernhilfe tutor.py + gespraeche.py, Dienst uni-tutor (Pfad-Unit, Vorlagen in systemd/): beantwortet frei Geschriebenes in etwa
    5 bis 10 s, bewertet eigene Erklärungen, schreibt einen Schritt auf Wunsch um (alte Fassung unter „geaendert“) und merkt sich
    Vorlieben (data/lernen/vorlieben.json). Claude routine ohne Werkzeuge, höchstens 0,5 % des 5-h-Fensters je Antwort.
    Schalter: woche.json "freie_antworten", aus. Nie mit echtem Claude gelaufen.
  - Browser: https://uni.meldro.de/lernen (portal/lernraum.py), gleicher Stand wie Telegram, Fotos groß, Fragefeld. Wirkt nach dem nächsten Neustart von uni-portal.
  - Zentrale verschickt Meldungen in etwa 1 s statt im Mittel 18 s, getippter Text geht ohne „Antworten“ an die letzte Lernfrage
    (../shared, Commit acb995f). Wirkt nach dem nächsten Neustart von agentenzentrale.
- **Token-Umstellung (offen):** Jan startet am Mac `ssh -t agents-user agenten/shared/pflege/token_erneuern.py`. Das Skript trägt
  ein, prüft und stellt auf [konto] quelle = "token" um. Danach shared/einstellungen.toml committen. Der Login endet am
  12.01.2027, 10:51 Uhr.
  Rückweg: systemctl --user disable --now uni-lernen.timer, quelle zurück auf "login".
- Fehlt der Zentrale (Bedarf in ../STATUS.md): Entwurf auf Wunsch erneut mit Freigabe-Knöpfen zeigen, Sprachnachrichten,
  eigenes Feld "still" statt nur_freigabe.

## Aus der Untersuchung 11/2026 (16.11.2026, Hauptordner-Chat mit Jans Okay)
- Der Lauf, der neue Mails liest (post_pruefen), bekommt kein WebSearch und kein WebFetch mehr
  (claude_lauf.werkzeuge_ohne_netz).
- Schreibschutz für Claude gilt jetzt auch für portal/vorlagen, portal/statisch, portal/systemd, tests/ und
  data/vorlagen/ (Vorlagen sind Eingaben, keine Ausgaben).
- Der Test test_nur_erster_lauf_und_nur_mit_ausloeser startete bei jeder Prüfung einen echten Lauf (mail_auftrag hat
  laufen= als Vorgabewert). Behoben; pruefen.sh macht so etwas künftig rot. Für neue Tests: Funktionen mit
  laufen=claude_lauf.laufen am Namen ersetzen, nicht nur claude_lauf.laufen.

## Stand (27.10.2026)
- Uni: HNE Eberswalde (HNEE). Studiengang laut Moodle: Holzingenieurwesen M.Sc.
- Moodle: https://lms.hnee.de (Moodle 4.5). App-Login direkt mit HNEE-Nutzername/Kennwort (typeoflogin=1),
  kein SSO. Zugriff über login/token.php (service moodle_mobile_app) + webservice/rest/server.php. Getestet: geht.
  Token liegt in data/moodle_token.json (600). Jan kann ihn im Moodle-Profil unter Sicherheitsschlüssel widerrufen.
- Fristen: core_calendar_get_action_events_by_timesort lieferte 0 Einträge, obwohl eine Aufgabe fällig war.
  Fristen daher über mod_assign_get_assignments (+ mod_assign_get_submission_status) und Tests prüfen.
- Unipostfach: Exchange der HNEE, IMAP mail.hnee.de:993, Login mit Nutzername. Getestet: geht.
  Posteingang ca. 6000 Mails, über 5000 ungelesen: "ungelesen" taugt nicht als Filter.
- Zugangsdaten in uni/.env (600), Vorlage uni/.env.example. .venv angelegt, agentkit eingebunden.
- lesetest.py: liest Kurse, Termine, ungelesene Mails. Verändert nichts.
- Alle 26 Kurse gelten als wichtig (Jan).
- Gebaut und von Hand getestet (16.10.):
  - moodle.py: Anmeldung wie die App, Kurse, Fristen (Aufgaben inkl. Nachfrist und Abgabestatus, Tests).
  - fristen.py: Erinnerung 7 Tage, 2 Tage, am Tag selbst; je Frist und Stufe einmal (data/erinnert.json).
  - postfach.py: nur neue Mails seit Marke (data/postfach.json), readonly + BODY.PEEK, max. 50 pro Lauf.
    Seit 27.10. dünn: das Lesen steckt in agentkit.imap (Tests dort), postfach.py gibt nur HNEE-Zugang mit.
  - agent.py: Freigaben (nur Typ regel), Aufträge (erledigen: protokolle/<id>.md; lernen: Sitzung in
    data/sitzungen/, Ergebnis enthält `claude --resume`), Fristen (ohne Claude), Post (Claude routine,
    nur bei neuen Mails, Antwort KEINE = nichts melden; ca. 11.000 Tokens pro Lauf).
  - Tests: `.venv/bin/python -m unittest discover -s tests -t .` (10 grün).
- Meldungen an Jan: agentkit.meldungen (shared/meldungen/), die Zentrale verschickt sie alle 30 s per
  Telegram mit Präfix [uni]. Am 16.10. auf Jans Wunsch ("alles erledigen") in diesem Chat gebaut.
- uni.service/uni.timer laufen (Kopie der Vorlagen in ~/.config/systemd/user/, Timer 8, 13, 19 Uhr).
  Logs: `journalctl --user -u uni.service` und uni/logs/.
- protokolle/ ist per uni/.gitignore vom Repo ausgeschlossen (persönliche Inhalte).
- kurse.py: spiegelt Kursmaterial nach data/kurse/<Kurs>/ (uebersicht.md + Dateien je Abschnitt), nur
  neue/geänderte Dateien (data/kurse/.stand.json). Nicht geladen: ZIP und Dateien > 100 MB.
  Stand 16.10.: 191 Dateien, 731 MB, erster Abgleich 6,5 min, danach Sekunden. Läuft in jedem agent.py-Lauf
  vor den Aufträgen; neues Material wird pro Kurs gemeldet. Gleichnamige Dateien eines Abschnitts
  bekommen die Moodle-Modul-ID angehängt.
- Textfassungen: Zu docx/pptx/xlsx legt kurse.py <datei>.txt daneben (pptx mit Foliennummern, xlsx mit
  Blattnamen). Bibliotheken python-docx, python-pptx, openpyxl in uni/.venv (Jans Okay 16.10.),
  Stand in uni/requirements.txt. Alte Formate doc/ppt/xls nicht lesbar (bräuchte LibreOffice, kein sudo).
- Office-Dateien ERSTELLEN und FORMATIEREN macht nicht uni, sondern der Agent dokumente (Jan, 16.10.).
- Erster echter Auftrag 16.10. (CASCADOS-Datei): Ergebnis gut und mit Quellen, aber 16 Schritte Opus,
  ca. 490.000 Tokens, 5h-Auslastung 43 % -> 59 %. Daraufhin:
  - WebSearch wurde in claude -p abgelehnt: in shared/agentkit/claude_lauf.py jetzt ausdrücklich erlaubt
    (nur WebSearch/WebFetch, nie Write/Edit pauschal). Getestet: geht.
  - ZIPs bis 50 MB werden geladen und sicher nach <name>_entpackt/ entpackt (Inhaltsliste <name>.zip.txt).
  - Prompt: sparsam arbeiten (uebersicht.md, Grep in .txt, PDFs seitenweise, Websuche zuletzt).
  - PDF-Textfassungen mit "--- Seite N" per pypdf (Jans Okay 16.10.). 167 PDFs, 3 Scans ohne Text,
    erste Umwandlung ca. 13 min, danach nur neue. Formelreiche PDFs: Textfassung lückenhaft.
  - Namen aus Moodle werden HTML-dekodiert (&amp; -> &).
  - Zweiter Auftrag (GEG-Frage): 10 Schritte Opus, ca. 177.000 Tokens (vorher 488.000), aber ohne Antwort,
    weil Aufgabentexte fehlten. Seitdem: data/kurse/<Kurs>/aufgaben.md (Beschreibung, Fristen, Abgabeart,
    Teamabgabe, Abgabestatus, Arbeitsanweisungen, Anhänge).
  - Vorfall 16.10.: Jans Antwort "Ja mitladen" kam als neuer Auftrag; der Agent baute daraufhin kurse.py und
    STATUS.md selbst um (ungetestet, kaputt). Zurückgenommen. Seitdem sperrt claude_lauf Schreiben auf Code,
    STATUS.md, Regeln und Einrichtung (getestet). Ursache bleibt: Rückfragen brauchen den Gesprächskanal.
- BFH Biel (16.10.): Modul "Computerbasierte Planung" der HNEE läuft an der BFH als "Fertigung im Holzbau 1"
  [BBHbf01], Prof. Stefan Jack, online per Teams. BFH-Moodle https://moodle.bfh.ch (Moodle 5.2), Kurs-ID 45291.
  Login nur per Shibboleth/SWITCH edu-ID, login/token.php geht nicht. Token einmal im Browser geholt:
  angemeldet launch.php?service=moodle_mobile_app&passport=<zahl>&urlscheme=moodlemobile aufrufen, in
  Chrome-DevTools (Network, Keep log) die Adresse moodlemobile://token=<base64> kopieren; base64 =
  md5(wwwroot+passport):::token. Liegt als BFH_MOODLE_TOKEN in uni/.env. Lesend getestet: Kursinhalt geht.
  Laufzeit des Tokens unbekannt. Eingebunden (agent.py: moodles(), _je_moodle): Kursmaterial, aufgaben.md,
  Fristen (IDs mit Präfix bfh-). Abgelaufener Schlüssel -> Meldung, HNEE läuft weiter.
  Neuer Kurs meldet beim ersten Abgleich kein Material als neu (kurse.py).
- Transkription (transkription.py, faster-whisper 1.2.1, Modell small int8, Jans Okay 16.10.):
  Ton/Video bis 300 MB lädt kurse.py, nachts entsteht <datei>.txt mit Zeitmarken. Faktor ~1,7
  (90 min Vorlesung ~2,5 h). Keine Datei, die nicht vor 7 Uhr fertig wird. Modell in data/modelle/.
  Ton liest av selbst (faster-whisper 1.2.1 passt nicht zu av 19). Qualität: gut lesbar, Hörfehler
  bei Fachbegriffen (Schweizer Färbung). Speicher ~1 GB pro 42 min Aufnahme.
  Dienst/Timer uni-transkript (1 Uhr), Vorlage in uni/systemd/, von Jan am 17.10. eingerichtet
  (Claude darf keine Dienste anlegen und keine Pakete installieren: Sicherheitsprüfung, Jan per `!`-Befehl).
  21.10.: Seit 17.10. jede Nacht OOM-Kill an derselben 69-min-Aufnahme (DL 260914), die als älteste
  alle weiteren blockierte. Ursache gemessen: faster-whisper berechnet die Merkmale für den ganzen
  Ton auf einmal (~50 MB/min, 20 min = 1,45 GB). Seitdem Stücke von 10 min, Schnitt an der leisesten
  Stelle ±15 s, Zeitmarken mit Versatz (Kontext zwischen Stücken geht verloren, an den Schnitten
  evtl. ein Hörfehler mehr). data/transkript_versuche.json zählt Starts, nach 2 Abbrüchen ohne
  Ergebnis: Fehler-.txt und Meldung. agent.py meldet fehlgeschlagene Schritte einmal am Tag.
  Echttest 21.10. (12 min aus DL 260914, voller Ton im Speicher, MemoryMax=3G): 2 Stücke, Schnitt
  bei 9:51, Spitze 1,2 GB, 30 min Rechenzeit (Faktor 2,5 statt 1,7, lief mit nice parallel zu anderem).
  Liegt Faktor nachts auch über 2,0, FAKTOR in transkription.py anheben.
- Jans eigene Transkripte (transkripte.py, 17.10.): Auftrag "Transkript <Kurs> [TT.MM.]" mit .txt-Datei
  (Jans Format) oder Text darunter. Python legt nach data/kurse/<Kurs>/transkripte/<datum>_transkript.txt
  ab (Kurs per Namensteil, bei Mehrdeutigkeit Rückfrage mit Kandidaten), Claude (routine) meldet
  Prüfungshinweise, Fristen, Organisatorisches. KONTEXT verweist auf Transkripte. Noch nicht echt
  über Telegram getestet.
- Gruppen (17.10.): uebersicht.md zeigt Belegung jeder Gruppenwahl (mod_choicegroup_get_choicegroup_options,
  nur choicegroupid+userid, sonst "Ungültiger Parameterwert"), aufgaben.md Jans Gruppe bei Teamabgaben,
  Fristen-Erinnerung warnt bei Teamabgabe ohne Gruppe. Mitglieder anderer zeigt Moodle nicht.
- Angehängte Dateien eines Auftrags bekommen vorab eine Textfassung (kurse.textfassung).
- Links im Auftrag (termine.py, 23.10.): Python lädt bis zu 3 Links selbst (Claude hat keinen Seitenabruf),
  liest schema.org-Events aus JSON-LD (auch subEvent) und gibt Termin + Seitentext in den Prompt. Je Termin
  entsteht data/termine/<auftrag>/<datum>_<titel>.ics und hängt an der Antwort; Jan tippt sie in Telegram an.
  In Jans Kalender schreibt der Agent nicht selbst (iCloud nur lesend). Echt getestet mit webinargeek
  (Pollmeier-Webinar 17.11.2026 10:00, Termin danach in Jans Kalender). Seiten, die Termine nur per
  JavaScript nachladen und kein JSON-LD haben, liefern keinen Termin.
- Mails senden (mail.py, 24.10., Plan von Jan freigegeben; seit 28.10. über agentkit.mail; Entwürfe seit 28.10.
  mit Kontext und Stil aus dem Postfach, siehe Offene Punkte 9. Ursprünglich:) Claude schrieb Entwürfe nach
  data/entwuerfe/<schluessel>/mail_<n>.json (an, cc, betreff, text, antwort_auf_uid, begruendung): in
  erledigen-Aufträgen (Schlüssel = Auftrags-ID), in post_pruefen (post-<zeit>, nur wenn Jan offensichtlich
  antworten muss) und bei neuem Material (material-<zeit>-<kurs>). Python prüft (Adressen, höchstens 5
  Empfänger, Betreff/Text), Gesprächsbezug (In-Reply-To/References) kommt aus data/mails/<uid>.json, nie von
  Claude. Dann freigabe.neuer_entwurf(typ "mail"), Datei wird .eingereicht bzw. .ungueltig. Nach Freigabe:
  ausfuehren() -> mail.senden: SMTP mail.hnee.de:587 STARTTLS mit HNEE-Login (AUTH LOGIN), Absender
  MAIL_ABSENDER=jkl298@hnee.de, MAIL_NAME in uni/.env, Kopie per IMAP APPEND nach "Gesendete Elemente".
  Ändern in Telegram -> Auftrag quelle "telegram-aendern", bezug = Entwurf: aenderung_bearbeiten (routine)
  schreibt neuen Entwurf (vorgaenger, alter Gesprächsbezug bleibt) und optional regel.json ->
  regeln.regel_vorschlagen. Bezieht sich der Ändern-Auftrag auf einen früheren Ändern-Auftrag statt auf den
  Entwurf (Nachbesserung aus dem Feedback, z. B. Antwort auf eine Rückfrage), folgt aenderungs_entwurf der Kette
  bis zum Entwurf und nimmt dessen jüngsten Nachfolger. Ablehnen ohne Kommentar: kein Regelvorschlag (Zentrale fragt keinen Grund ab).
  post_pruefen legt jede gelesene Mail in data/mails/<uid>.json ab. Lernmodus bekommt keinen Mail-Hinweis.
  Echttest 24.10. erfolgreich: Entwurf an jkl298@hnee.de per Telegram freigegeben, 5 s später gesendet,
  genau einmal im Posteingang und in Gesendete Elemente (gleiche Message-ID). Ändern noch nicht echt getestet.
- Termin-Vorschläge (27.10., Jans Wunsch: Agent entscheidet, was in den Kalender kommt, Jan bestätigt kurz):
  ENTWURF_HINWEIS (Aufträge erledigen, post_pruefen, Material, Ändern) lässt Claude je Termin
  data/entwuerfe/<schluessel>/termin_<n>.json schreiben (titel, beginn, ende, ort, notiz, erinnerungen_min,
  quelle, begruendung; Zeit ohne Zone = deutsche Zeit, nur Datum = ganztägig). termine.entwurf_pruefen prüft
  (nicht vergangen, höchstens 24 h bzw. 14 Tage, höchstens 3 Erinnerungen), Standard-Erinnerungen 1 Tag und 2 Std.
  vorher, ganztägig Vortag 9 Uhr. agent.termine_einreichen gleicht mit agentkit.kalender ab (gleicher Beginn ±15 min
  und ein Titel im anderen enthalten = steht schon drin), schlägt jede UID nur einmal vor
  (data/termine/vorgeschlagen.json), legt data/termine/<schluessel>/<datei>.ics ab und hängt sie an die Meldung
  bzw. das Auftragsergebnis. Jan tippt die .ics an. Kalender nicht lesbar: Vorschlag ohne Abgleich.
  Nur Unit-Tests, erster echter Lauf ab Timer 27.10. 13 Uhr steht aus.
  Direkt eintragen (Freigeben = Termin in iCloud) wartet auf ../STATUS.md Punkt 9 (CalDAV, App-spezifisches
  Passwort von Jan). Dann Entwurfstyp "termin" in die Freigabe und ausfuehren() -> kalender.eintragen.
- Mail-Entwürfe als Einzelnachrichten (27.10., Jan): entwuerfe_einreichen schickt vor jedem Entwurf eine Meldung
  mit dem Wortlaut der Originalmail (mail.wortlaut: Von, Datum, Betreff, Anhänge, Text; nicht bei Überarbeitung)
  und eine mit dem reinen Entwurfstext (zum Kopieren/Weiterleiten), wartet bis die Zentrale beide verschickt hat
  (bis_gesendet, max. 120 s, sonst trotzdem weiter; die Zentrale zeigt Entwürfe vor Meldungen), dann erst die
  Freigabe. post_pruefen meldet die Übersicht zuerst. postfach.py speichert dafür "wortlaut" (Absätze erhalten,
  zitierter Verlauf ab "Von:/Gesendet:", "Am ... schrieb", "Ursprüngliche Nachricht" abgeschnitten, max. 20.000
  Zeichen). Mails vor dem 27.10. haben nur den zusammengezogenen text. Die Freigabe-Nachricht der Zentrale zeigt
  den Text weiterhin noch einmal mit Kopf.
- Lernblätter als PDF (lernblatt.py, 27.10., Plan von Jan freigegeben): Vorher schrieb Claude Lernblätter als .md
  nach data/kurse/<Kurs>/transkripte/ und Jan bekam nur den Pfad. Jetzt sagt LERNBLATT_HINWEIS (Aufträge erledigen
  und Antworten darauf): Lernblatt als Renderer-Beschreibung (Art zusammenfassung) nach
  data/lernblaetter/<erster Auftrag der Kette>/blatt_<n>.json, Änderungen per Antwort in derselben Datei. Das Format
  legt Python vor jedem Lauf als data/lernblaetter/FORMAT.md ab (Abschnitte Allgemein und Zusammenfassung aus
  shared/renderer/FORMAT.md), damit es nicht in jedem Prompt steht. agent.lernblaetter_bauen baut nach dem Lauf
  jedes neue oder geänderte Blatt (Prüfsumme in <ordner>/.gebaut.json) nach blatt_<n>/<Titel>.docx und .pdf
  (renderer.bauen ohne Bildvorschau + vorschau.als_pdf, also ohne pypdfium2; LibreOffice ~3 s, ~220 MB) und hängt
  das PDF an das Ergebnis. Ungültige Beschreibung: eine Nachbesserung in derselben Sitzung, bleibt sie ungültig,
  stehen die Fehler im Ergebnis. PDF-Fehler (LibreOffice) stehen im Ergebnis und im Log, nächster Lauf versucht
  es neu. Profil: uni/profil-lernblatt.toml (Kopie von Jans Zusammenfassungs-Profil, HNEE-Farben).
  Abgrenzung: "Dokument:"-Aufträge (zum Weitergeben, mit Belegprüfung in dokumente) bleiben wie sie sind.
  Nur Unit-Tests und ein Probebau mit LibreOffice; echter Lauf steht aus (Offene Punkte 7).
- Exposé (expose.py, 02.11., Plan von Jan freigegeben): Auftrag beginnt mit "Exposé:" oder "Expose:", dazu das
  Besprechungstranskript als Datei (Teams: .docx mit Sprechern, Textfassung entsteht vorab; .vtt geht direkt).
  Läuft vor der Mail-Erkennung. Claude (anspruchsvoll) liest Transkript, Schriftwechsel (data/mails/,
  data/mailauftraege/*/kontext.json) und Kursmaterial, schreibt data/expose/<kette>/expose.json (Format
  expose.FORMAT, ohne Quellen, Lücken als [OFFEN: ...]) und protokolle/<kette>.md (Beschlossen mit Sprecher und
  Zeitmarke, Offen/uneinig, eigene Ergänzungen, Prüfschritte). Python prüft (expose.pruefen), eine Nachbesserung in
  derselben Sitzung, baut mit shared/renderer (Art "expose") data/expose/<kette>/fassung/<Titel>.docx und .pdf
  und hängt beide an. Antworten auf das Ergebnis überarbeiten dasselbe Exposé (Nachtrag im Protokoll).
  Umfang (Jan 02.11.: 2 bis 4 Seiten, kurz und knapp): expose.umfang, 650 bis 1500 Wörter in den Blöcken,
  höchstens 12 Literaturangaben, höchstens 6 Überschriften Ebene 2; sonst Nachbesserung.
  Formatvorlage (Jan 02.11. abends): Jans Studienbeleg "Quercus" in data/vorlagen/ (PDF, Logo, Deckblatt-Angaben
  expose_vorlage.md mit Matrikelnummern; nicht im Repo). expose.VORLAGE_REGELN: Deckblatt (einrichtung =
  Fachbereich, autoren mit Matr.-Nr., rahmen mehrzeilig bis 400 Zeichen), Zitierweise APA 7 im Text und im
  Literaturverzeichnis. Gilt im ersten Lauf (FORMAT) und bei jeder Überarbeitung (PROMPT_EXPOSE_ANTWORT).
  Bau (03.11., Plan von Jan freigegeben, .md-Fassung entfällt): agent.expose_bauen lädt uni/profil-expose.toml
  (Kopie von shared/renderer/beispiele/profil-jan-expose.toml: Arial 11, Ränder der Vorlage), macht logo
  (data/vorlagen/hnee_logo.png, nicht im Repo) zum Pfad unter uni/, expose.bauen prüft zuerst selbst (Format
  und Umfang, den der Renderer nicht prüft; Literatur gegen die Recherche), dann renderer.bauen ohne Bildvorschau
  + vorschau.als_pdf (wie Lernblätter, ohne pypdfium2). BeschreibungUngueltig -> Nachbesserung an Claude;
  Profil-, Logo- oder LibreOffice-Fehler -> Zeile "Exposé: ..." im Ergebnis und Log, kein Claude-Lauf, der Stand
  (.gebaut.json) bleibt offen, nächster Lauf der Kette baut neu. Ohne PDF geht die docx trotzdem an Jan.
  Abnahme 03.11.: expose.json der Kette 20261102-165741-uni-ac9dcc ohne Claude-Lauf gebaut, docx (mit Logo)
  und PDF (6 Seiten) liegen in fassung/, nicht per Telegram verschickt. Formatabnahme in Word: Renderer-STATUS.
- Recherche vor dem Exposé (recherche.py, 02.11., Jan: "aufwendig, Ergebnis verlässlich"), nur beim ersten
  Auftrag der Kette, Ablage data/expose/<kette>/recherche/: eckpunkte.json (Claude stellt Fragen aus Transkript und
  Mails, je Frage ein Suchfenster: literatur, methoden, daten, projekte, markt, regelwerk), je Fenster eigene
  Opus-Sitzung mit zwei Durchgängen (<fenster>.json), Python prüft jeden Beleg (Zitat wörtlich nach NFKC auf der
  Seite bzw. im PDF über agentkit.abruf, lokale Dateien unter data/ seitengenau, DOI gegen Crossref), eine
  Nachbesserung, dann gegenpruefung.json (neue Sitzung: trägt das Zitat die Aussage?), geprueft.json und
  Recherchebericht.md (hängt am Ergebnis). Status je Aussage: gesichert, teilweise, verworfen, unbelegt,
  einschaetzung. Das Exposé darf nur Gesichertes als Tatsache nennen, Literatur nur zitierfähige Quellen mit DOI
  oder Adresse bzw. verwendete Normen (recherche.literatur_pruefen, sonst Nachbesserung).
  Kostengrenze GRENZE_USD = 50 je Recherche (Jan 02.11.), ein Fenster startet nur,
  wenn danach 5 USD Reserve frei sind. stand.json hält Kosten und fertige Stufen: Ein neuer Anlauf (Kontingent,
  Lauffehler) setzt fort und bezahlt nichts doppelt. Scheitert die Recherche ganz, kein Exposé (fehlgeschlagen).
  Dauer: bis zu etwa 20 Läufe zu je höchstens 15 Minuten, nacheinander (2,5 bis 4 Stunden), in der Zeit
  blockiert der uni-Lauf (Fristen, Post). Deshalb TimeoutStartSec=8h in uni/systemd/uni.service (Jan 02.11.).
  Erster echter Lauf 02.11. (Auftrag 20261102-165741-uni-ac9dcc, Transkript Jan/Felix/Henri): 24 Fragen, 163
  Aussagen (36 gesichert, 87 teilweise, 1 verworfen, 9 unbelegt), 89 zitierfähige Quellen, mit Scopus 35,23 USD,
  zweimal vom Kontingent unterbrochen (17:30, 19:20) und fortgesetzt. Exposé-Lauf endete an der Schrittgrenze
  (30) nach dem Schreiben: seitdem wird eine geschriebene Fassung trotzdem gebaut. Überarbeitung nach Vorlage
  (Auftrag 20261102-232434-uni-e64053): 1190 Wörter, 12 Quellen aus der Recherche, 13 [OFFEN] (u. a. Felix'
  Matrikelnummer, Forschungsprojekt 1 oder 2, fehlende APA-Angaben bei 7 Quellen).
  Kürzung nach Jans Anmerkungen in der PDF (03.11., Auftrag 20261103-114706-uni-c85257, im Chat aus den
  PDF-Kommentaren abgeschrieben): etwa 900 Wörter, 10 Quellen, 11 [OFFEN].
  Normen nachgereicht (03.11., Auftrag 20261103-120228-uni-187226, data/normen/Normen_Forschungsprojekt/): EN 14080,
  EN 14081-1 und DIN 4074-3 eingearbeitet, Werk heißt best wood Schneider, Eberhardzell. Etwa 1.000 Wörter,
  12 Quellen, 10 [OFFEN]. Der Lauf scheiterte an literatur_pruefen (nur Normen aus geprueft.json zählten);
  seitdem zählen auch alle Normen der Ablage (normen.kennungen, Nautos-Dateiname). Die geschriebene Fassung
  danach ohne Claude gebaut und per Meldung an Jan geschickt. Offen: ob die 6 Beschäftigten bei Schneider
  wirklich fürs Markieren eingesetzt sind (steht so im Text, von Jan nicht bestätigt).
  Schwäche: expose.bauen ruft die Literaturprüfung erst, wenn Format und Umfang stimmen. Die eine Nachbesserung
  ging deshalb nur an "13 statt 12 Angaben", der Literaturfehler kam erst danach. Vorschlag: beide auf einmal melden.
- Recherche als Projekt (15.11., docs/recherche-plan.md Bauschritt 3): rechercheprojekt.py macht aus einem fertigen
  Laufordner (geprueft.json, gegenpruefung.json, stand.json) den Eingang für agentkit.recherche.einarbeiten und legt
  data/projekte/<id>/wissen.json an (nur neu, nie doppelt; der Laufordner bleibt unverändert). Abbildung im Modulkopf:
  Fenster -> gruppe, Gegenprüfung -> traegt, offen -> rueckfragen, Kosten aus stand.json, modell opus. Lokale Belege
  als Quelle mit register "norm:<Kennung>:<Ausgabe>" (Nautos-Dateiname) bzw. "datei:<Pfad ohne .txt>" (art werk),
  Seite im Beleg. Frage-Kennungen in Lücken und Rückfragen sind die des Laufs; einlesen bricht ab, wenn die Basis
  andere vergibt. Tests: tests/test_rechercheprojekt.py gegen tests/daten/recherche_klein/ (7 echte Aussagen der
  Exposé-Recherche, Fragen auf F1..F5 umnummeriert). Aufruf: `.venv/bin/python rechercheprojekt.py <laufordner>
  <auftrag> <projekt-id> "<titel>"`.
  Eingelesen 15.11. (kein Claude-Lauf): Kette 20261102-165741-uni-ac9dcc als Projekt 20261102-uni-expose-fehlstellen,
  1 Lauf (suche, 02.11. 19:19, 35,23 USD): 24 Fragen, 163 Aussagen (36 gesichert, 87 teilweise, 1 verworfen,
  9 unbelegt, 30 Einschätzungen, Status je Aussage gleich wie in geprueft.json), 89 Quellen (84 Adressen aus
  90 Einträgen, 4 Adressen standen in mehreren Fenstern; dazu 4 Normen und Blass/Sandhaas), 62 Lücken,
  7 Widersprüche, 22 Rückfragen. Der Nachtrag vom 04.11. (MiCROTEC von Hand, art produkt) ist enthalten.
- Recherche am Ort (17.11., Bauschritt 6b): Nach jedem fertigen Auftrag der Art recherche (Arbeitsplatz „+ →
  Recherche …“) schreibt agent.projekt_schreiben das Projekt selbst (rechercheprojekt.aus_auftrag): Titel aus Thema
  (sonst Fragestellung, sonst erste Textzeile), Feld `ort` aus dem Auftrag, Projekt-ID
  `<JJJJMMTT>-uni-<Titel als Kennung, höchstens 40 Zeichen>-<Endung der Auftrags-ID>` (rechercheprojekt.projekt_id,
  gleich für denselben Auftrag, gibt es das Projekt schon: nichts doppelt). Fehler beim Schreiben: Log und Meldung,
  der Auftrag bleibt erledigt, das Ergebnis steht dann nur als Dokument am Ort. Tests in test_rechercheprojekt.py
  (AusAuftrag) und test_arten.py (TestRecherche). Noch nicht mit einem echten Auftrag aus dem Arbeitsplatz geprüft.
  Offen: Exposé-Recherchen (recherche.durchfuehren im Exposé-Ablauf) schreiben noch kein Projekt; weitere Läufe
  in ein bestehendes Projekt (Ausweiten) kommen mit Bauschritt 7/8.
- Mail mit Anhang (05.11., aus dem Hauptordner-Chat mit Jans Okay): Jan schickt die Datei in Telegram an uni, der
  Auftrag steht in der Bildunterschrift ("schick das Böhme"). mail_auftrag gibt a["dateien"] als anhaenge bis zu
  agentkit.mail.pruefen weiter, Claude bestimmt keine Anhänge und bekommt nur die Namen (mailablauf.anhang_hinweis).
  Die Dateien stehen im gespeicherten Kontext und gelten nach einer Rückfrage weiter. Beim Ändern bleiben sie, eine
  neue Datei ersetzt sie; entfernen geht nur über Ablehnen und einen neuen Auftrag. Erkennt Claude den Auftrag nicht
  als Mail, läuft der normale Ablauf, und ein Mail-Wunsch von dort hat keinen Anhang. Nennt der Text einen Anhang
  und keine Datei ist dabei, steht das unter "Bitte prüfen" in der Freigabe (mail.anhang_warnung, nur Hinweis).
  Erster echter Test am 05.11. ging ohne Anhang raus: Die Weiterleitung kam als zwei Nachrichten, der Auftrag lag vor
  der Datei an. Seitdem wartet die Zentrale kurz auf nachkommende Dateien. Echt geprüft am 05.11.: Weiterleitung mit
  Kommentar, Mail an Jan selbst, Anhang im Eingang und in "Gesendete Elemente" in voller Größe. Eine vergessene Datei
  im Eingang der Zentrale geht mit dem nächsten Auftrag mit, auch doppelt (Test 09:39); gleiche Dateien aussortieren
  wäre in agentkit.mail möglich, noch nicht entschieden.
- Link zum Online-Treffen (18.11., pilos.py): Die HNEE nimmt neue Webkonferenzen nur noch über HNEE Meeting
  (https://pilos.hnee.de, PILOS 4.20, BigBlueButton) an, bbb.hnee.de (Greenlight) sagt das nach der Anmeldung.
  Anmeldung per LDAP mit HNEE_NUTZER/HNEE_KENNWORT über die JSON-API wie im Browser. Fester Raum "Forschungsprojekt
  Fehlstellen" (Typ Meeting, von Jan gewählt): https://pilos.hnee.de/rooms/4ws-fom-9z5, gemerkt in
  data/sitzungsraum.json (600). Gäste erlaubt, jeder darf starten, ohne Zugangscode und ohne Warteraum (Jan 18.11.:
  Code am 18.11. per API abgeschaltet, von außen ohne Anmeldung geprüft). Einen Code setzen nur in PILOS selbst, danach
  data/sitzungsraum.json löschen; der Hinweis an Claude nennt ihn dann wieder.
  Ablauf: Nennt Jans Mail-Auftrag ein Online-Treffen (pilos.braucht_link: BBB, Online-Treffen, Einwahl, "Link" mit
  Sitzung/Treffen/Meeting ...), holt mail_entwerfen den Raum (aus der Datei, sonst Anmeldung, finden oder einmal
  anlegen) und hängt Link und gegebenenfalls Zugangscode an den Auftrag (pilos.hinweis); der Raum steht auch in
  kontext.json. Beim Ändern ersetzt der aktuelle Raum den alten Hinweis (pilos.raum_auffrischen). mail_einreichen lehnt Konferenzlinks (pilos, bbb, Zoom, Teams, Meet, Webex) ab, die weder der Raum
  noch in Auftrag oder Kontext stehen; fehlt der Link trotz Vorgabe, steht das unter "Bitte prüfen". PILOS nicht
  erreichbar: Mail-Auftrag fehlgeschlagen mit Grund, kein Entwurfslauf. Raum in PILOS gelöscht: data/sitzungsraum.json
  löschen, der nächste Bedarf legt ihn neu an. Echt geprüft 18.11.: Auftrag 20261118-162048-uni-718077 (Antwort an
  Böhme). Nach Jans Ändern (9:30) und dem Ändern ohne Code liegt Entwurf 20261118-220845-uni-c2cd6c zur Freigabe
  (Mo 23.11., 9:30, 1 h, nur Link).
  Nicht gebaut: Kalendereintrag/.ics für den Termin, eigener Raum je Projekt (heute ein Raum für alle Treffen).
- Kommentare in Anhängen (03.11.): auftrag_bearbeiten hängt Kommentare aus angehängten PDF- und Word-Dateien
  (kurse.kommentare_block über agentkit.textfassung.kommentare) als Block "Kommentare in <datei> (Seite, markierte
  Stelle: Kommentar)" an den Auftragstext, nur für die Prompts. Jan kann eine kommentierte PDF also einfach als
  Antwort schicken. Noch nicht mit echtem Telegram-Anhang geprüft, nur Test und Jans Exposé-PDF.
- Scopus (scopus.py, 02.11.): Keine API (die Uni gibt kein Institutional Token heraus). Jan sucht selbst in Scopus
  (Claude in Chrome auf dem Mac, Prompt mit Suchstrings S1.., Export CSV mit Abstract, höchstens 300 je Suche,
  Protokoll "S1 | Treffer | exportiert | Datei | Vermerk"). Ablage recherche/scopus/ (*.csv, suchen.json,
  protokoll.txt). Liegt sie vor, läuft nach den Suchfenstern ein Fenster "scopus" für die Fragen aus literatur,
  methoden, daten mit der Kandidatenliste recherche/scopus.md (ohne Doppelte, nach Zitationen). Zitate aus dem
  Abstract prüft Python gegen den Export ("Zitat im Abstract laut Scopus-Export"), sonst wie bisher die Seite.
  geprueft.json bekommt literatursuche, der Recherchebericht den Abschnitt "Systematische Literatursuche".
  Nachtrag: Eine Antwort auf das Exposé mit CSV-Anhang (oder Dateien in data/scopus/, z. B. per scp; Protokoll im
  Text oder als .txt) legt sie in die Kette, die Recherche läuft weiter (Gegenprüfung neu) und das Exposé wird
  überarbeitet. data/scopus/ wird bei jeder Exposé-Antwort geleert, also nur für das laufende Exposé nutzen.
  Kette 20261102-165741-uni-ac9dcc: Export vom 02.11. (9 Suchen, 1441 Arbeiten) liegt bereit. Das Protokoll aus
  Chrome fehlte, die Zuordnung der Dateien zu S1 bis S9 ist aus dem Inhalt bestimmt, die Trefferzahlen gesamt
  fehlen (stehen als ?). Die Recherche pausierte wegen des Kontingents und wertet Scopus beim Fortsetzen gleich mit
  aus. Noch nicht mit echtem Claude-Lauf geprüft, nur Unit-Tests und Einlesen des echten Exports.
- Scopus-Suchen vom Agenten (02.11., Jan): Nach den Eckpunkten schlägt Claude 3 bis 10 Suchen vor
  (recherche/scopus/suchen.json, Lauf "anspruchsvoll"), Python prüft sie grob (scopus.suchstring_fehler: beginnt
  mit TITLE-ABS-KEY(, Klammern und Anführungszeichen paarig, nur TITLE-ABS-KEY und DOCTYPE), eine Nachbesserung,
  dann geht chrome-prompt.txt als Meldung mit Anleitung an Jan (pbpaste fürs Protokoll, scp nach data/scopus/).
  Dateien in data/scopus/ übernimmt schon der erste Durchgang vor dem Scopus-Fenster, später nur eine Antwort aufs
  Exposé. Läuft nur einmal je Kette (stand "scopus_suchen") und nicht, wenn suchen.json schon da ist (so bei der
  Kette 20261102-165741-uni-ac9dcc). Ob Scopus die Suchstrings so annimmt, ist erst mit dem nächsten Exposé geprüft.
- WebFetch für uni und [webfetch] uni (36 Domains: Literatur, Verlage, Daten, Förderung, Weinig, Microtec) stehen
  seit 02.11. in shared/einstellungen.toml (../STATUS.md Punkt 27). Python prüft Belege nur auf diesen Domains,
  andere zählen als ungeprüft: fehlende Herstellerseiten nach dem ersten Lauf ergänzen. Normen fürs Exposé liegen
  seit 03.11. in data/normen/Normen_Forschungsprojekt/ (DIN EN 14080, 14081-1 bis -3, DIN 4074-1/-2/-3/-5,
  DIN 20000-3; DIN 4074-1 und -5 doppelt bzw. in zwei Ausgaben auch in material/). Versand an Böhme war für
  Mittwoch 04.11. geplant.
- Tests mit Meldungen: von OhneTelegram (tests/test_agent.py) erben, sonst landen sie echt in Telegram
  (passiert am 27.10. mit zwei Testnachrichten).
- Tests schreiben nicht ins echte logs/*.log: tests/__init__.py richtet die Logger uni, uni-lernen und
  uni-transkript vorab ohne Datei ein (hole_logger hängt dann nichts mehr an). Neuer Logger-Name: dort ergänzen.
- Aufträge während eines Laufs (23.10.): systemctl start auf einen laufenden uni.service startet keinen zweiten
  Lauf. auftraege_abarbeiten holt deshalb so lange nach, bis nichts Neues kommt, und läuft am Ende des Laufs
  noch einmal. Kommt ein Auftrag erst in den letzten Millisekunden, wartet er bis zum nächsten Timer.
- Neues Material wird eingeordnet (agent.material_meldung, 23.10.): je Kurs ein Claude-Lauf (routine,
  zeitgesteuert): Einstufung HANDELN/LESEN/NUR ABLEGEN, was tun bis wann, was nötig (Software, Remote),
  gilt es für HNEE (Terminplan und Intro, Grep nach hnee/Eberswalde/Biel). Ohne Claude (Kontingent, Fehler)
  kommt die Dateiliste mit Hinweis. Echttest LIGNOCAM-Material: 9 Schritte, ca. 83.000 Tokens, 0,13 USD, 26 s.
- BFH: Abgabe "Vortrag (Eberswalde)" steht in Moodle mit Frist 03.02.2026 (vergangen), vermutlich 2027 gemeint.
  Prüfung laut Intro-Folie 15: Vortrag (Eberswalde) 20 %, Vorbereitungsübung CAD 10 % und Bericht ImW5.2 nur Biel.
- Normen (normen.py, 23.10.): Jan legt PDFs aus Nautos (HNEE-VPN) nach data/normen/ (Unterordner erlaubt,
  nicht im Repo). Jeder agent.py-Lauf (Schritt normen_aufbereiten nach kurse_spiegeln) schreibt zu neuen
  Dateien die Textfassung und data/normen/uebersicht.md (Kennung und Ausgabe von Seite 1, Seiten, Datei;
  unlesbare PDFs als KEIN TEXT) und meldet neue Normen. KONTEXT, PROMPT_DOKUMENT und karten.py verweisen
  darauf. Nautos-PDFs sind ungeschützt und gut lesbar (getestet 23.10. mit DIN 68800-1:2019-06, 34 Seiten;
  nur das Deckblatt hat Tabs statt Leerzeichen; jede Seite trägt einen Ausdruckvermerk mit Datum).
  Kennung und Ausgabe kommen aus dem Nautos-Dateinamen (<Kennung>_<JJJJ-MM>-00_DE_<Nr>.pdf, -NA/-A2 werden
  /NA, /A2), das Deckblatt nur als Ersatz. Doppelte Downloads haben dieselbe Nautos-Nr. (Endung " (1)").
  Liegen vor (24.10., 48 Dateien, Text aus allen, Doppel gelöscht): holzschutz/ (DIN 68800-1 bis -4, DIN EN 335, 350 mit
  Berichtigung 1, 351-1/-2, 460, 599-1), eurocode5/ (DIN EN 1995-1-1 2010-12 + A2 2014-07 + NA 2013-08 und
  2026-09; DIN EN 1995-1-2 2010-12 + NA 2010-12 und 2026-10), bauphysik_lca/ (DIN 4108-2, 4108-3, 276, 277,
  DIN EN 15804, 15978 2012 und 2026, DIN EN ISO 14040, 14044), fertigung_bfh/ (DIN 199-1, 6763, 66025-1),
  eurocode_grundlagen/ (DIN EN 1990/NA + NA/A1 – Grundnorm DIN EN 1990 selbst FEHLT; DIN EN 1991-1-1 bis -4
  2010-12 mit NA, Änderungen, Berichtigung), eurocode5/ zusätzlich DIN EN 1995-2 + NA, material/ (DIN EN 338
  2016-07, DIN 4074-1 2026-05, DIN 4074-5 2026-11). Noch FEHLT: DIN EN 17121 (Modulhandbuch SHB).
  Jan lädt aus Nautos in den Hauptordner data/normen/, dabei entstehen Doppel (gleiche Nautos-Nr., Endung
  " (1)"). aus_dateiname macht aus -NA-A1 "/NA/A1".
  Eurocode 5: Die Kurse (SHB 02) nutzen die 1. Generation (2010-12, 8.2 = Abscheren). In 2026-09 ist 8.2 der
  Knicknachweis, Verbindungen in Kap. 11; alte Fassung wird bis April 2028 zurückgezogen, NA zu 2026 fehlt.
  KONTEXT: bei mehreren Ausgaben die nehmen, auf die das Kursmaterial verweist. Skript SHB 01 S. 5
  "DIN EN 399-1" ist ein Tippfehler für DIN EN 599-1. Holzschutz-Prüfungsplan: Fundstellen eingetragen.
  Liste der Normen für dieses Semester an Jan gegeben (aus Kurs-Textfassungen gezählt und Normen.xlsx in
  Lifecycle-orientierte Bilanzierung/09 Normen).
- Literatur (literatur.py, 24.10.): PDFs in data/literatur/<herkunft>/ (nicht im Repo). Jeder agent.py-Lauf
  (Schritt literatur_aufbereiten nach normen_aufbereiten) schreibt Textfassungen und data/literatur/uebersicht.md
  (Herkunft, Titel aus Dateiname, Seiten) und meldet Neues. Gemeinsame Schleife mit Normen:
  normen.ablage_aufbereiten. KONTEXT, PROMPT_DOKUMENT und karten.py verweisen darauf (ergänzend zu Kurs und Normen).
  Liegen vor: informationsdienst_holz/ (holzbau handbuch R05 T01 F01, R05 T02 F01, R05 T02 F02 Holzschutz bauliche
  Maßnahmen, IDH spezial serielles Sanieren, StGHlb Merkblatt und Muster-Ausschreibung Sanierung BSH),
  kit/ (Blaß/Sandhaas, Ingenieurholzbau, 658 S.; Textfassung oft ohne Leerzeichen, Grep nach Einzelwörtern).
  Gewünscht, nur als E-Book-PDF sinnvoll (Scans ohne Textebene nützen nichts, kein OCR): Scheiding u. a.
  Holzschutz (Hanser), Huckfeldt/Schmidt Hausfäule- und Bauholzpilze, Werner/Zimmer Holzbau 1+2.
- BFH-Postfach (jan.kleinke@students.bfh.ch): Weiterleitung ins HNEE-Postfach am 17.10. von Jan
  eingerichtet, Ankunft noch nicht geprüft (Testmail an die BFH-Adresse, dann im HNEE-Postfach suchen).
- Zurückgestellt: myCampus-App HNEE (Stundenplan, Noten, Prüfungen). Datenquelle dahinter noch unbekannt.
- emma (HNEE-Campusportal, CampusNet von Datenlotsen, 24.10. einmal von Hand gelesen, nicht im Agenten):
  Anmeldung nur über SSO dsf.hnee.de (IdentityServer, Formular Username/Password + __RequestVerificationToken),
  geht mit HNEE_NUTZER/HNEE_KENNWORT aus uni/.env; CampusNet leitet danach per Refresh-Header weiter.
  Menü: MYEXAMS, EXAMREGISTRATION (Prüfungen mit Termin und Anmeldestatus), MYREGISTRATIONS, MYMODULES, EXAMRESULTS.
- Prüfungen WS 26/27 (emma + Modulhandbuch-Msc_aktualisiert.pdf, 24.10.), Lernstrategie für alle geplant:
  - Fachplanung im Hochbau 2 / HSS (M.03.R.2515.W, IHS + SHB): Vortrag mit mündlicher Prüfung. Pilot Lernsystem.
  - Computerbasierte Planung (M.03.R.2513.W): Teile BFH "Fertigung im Holzbau 1" und CAM (CAM jetzt mit eigener mündlicher Prüfung, siehe unten).
    Lernmaterial seit 23.11.2026: data/lernen/computerbasierte-planung/ (siehe Abschnitt unten).
    Prüfungsablauf laut Mail Baier/Jack 15.12.2026: Vortrag Mi 27.01.2027 ab 8 Uhr HNEE 12.202 (10 + 5 min,
    Reihenfolge nach Themennummer), Klausur 03.02.2027 bleibt, dazu mündliche Prüfungen BIM und CAM in der
    3. Prüfungswoche (Termin offen). Jans Vortragsthema Nr. 13 „Produktion Holzbau 3 – Maschinenfeedback“
    (Themenliste im Anhang der Mail). Gewichtung BFH-Moodle (Kompetenznachweis): CAD-Übung 10 %, Vortrag 20 %,
    Modulprüfung 70 %. Der vorbereitete Vortrag (Thema 7, Material- und Datenpfad) passt nicht zu Jans Thema.
  - Zusammenstellung je Modul (Moodle, Postfach seit 01.09., emma Stand 22.11.): data/lernen/stand.md, Stand
    21.12.2026, Handarbeit im Chat. Nicht abgedeckt: Nachhaltigkeit und Praxis-Modul nur kurz, FP1/FP2 gar nicht.
  - Feiertagssperre HNEE: emma und lms.hnee.de vom 21.12.2026 bis 02.01.2027 nur per VPN (503 von außen). Der
    HNEE-Teil des Agentenlaufs scheitert bis dahin (nur Log, keine Meldung), BFH läuft weiter.
  - Hochschulpasswort (Pflichtwechsel bis 31.12.2026) ist geändert, die Agenten haben es (Jan 21.12.2026).
  - BFH-Übungen (CAD/CAM, BTLx, Bericht ImW5.2) gelten nicht für HNEE-Studierende (Jan 21.12.2026).
  - Bestimmungskästen Holzschutz: Fotos und Lösungsblatt in data/lernen/holzschutz/bilder/bestimmungskasten/
    (zuordnung.md, handschriftlich gelesen, unsichere Nummern mit [?]). Daraus 43 Bildkarten (21.12.2026, einmaliges
    Skript im Chat, nicht im Repo): Ausschnitte bilder/kasten/kasten-<nr>-frage.jpg, ganzes Kastenfoto als -ganz.jpg,
    Antworten aus dem Lösungsblatt plus Merkmale aus den vorhandenen Karten (gleiche Quellen). Ohne Karte: Nr. 8
    (auf keinem Feld), 30 (Fach nicht erkennbar), 42 (stattdessen Trotzkopf aus der Vitrine). karten.json: 245 Karten.
  - Praxis-Modul (Exkursion + Integrale Planung): in data/lernen/stand.md aufgenommen. Exkursionsbericht laut Moodle
    Prüfungsleistung (Frist und Abgabe offen); emma Klausur 18.02.2027, Moodle Integrale Planung sagt mündlich (Widerspruch).
    Jans Exkursionsbericht (Stand 13.10.2026) liegt in data/lernen/praxis-modul/; Lücken stehen in stand.md.
  - Praxis-Handbuch Holzschutz (Binker u. a., Rudolf Müller 2014, ISBN 978-3-481-02990-6): kein E-Book gefunden.
  - Nachhaltigkeit im Holzingenieurwesen (emma: Sustainability in wood engineering, M.03.R.2505.P): LCA +
    Eilbacher, Vortrag mit mündlicher Prüfung, beide Teilleistungen nötig. Offen: ob die LCA-Teamabgabe GEG
    (fällig 16.10., nicht abgegeben) eine Teilleistung ist.
  - Research project 2 = Forschungsprojekt Fehlstellen; Practical module = Integrale Planung am Projekt + Exkursion (Jan 22.11.).
  - Bio-based materials (mündlich 12.11.2026): Jan lässt es wegen Workload aus (24.10.).
  - Prüfungsanmeldungen laut emma (22.11.2026, lesend abgerufen): Fachplanung im Hochbau 2 mündlich Do 28.01.2027
    11-16 Uhr; Computerbasierte Planung "geänderte Prüfungsform" Mi 03.02.2027 08:30-10:00; Nachhaltigkeit im
    Holzingenieurwesen mündlich Di 09.02.2027 11-14 Uhr; Praxis-Modul Klausur Do 18.02.2027 12:30-14:00;
    Forschungsprojekt 2 mündlich Fr 26.02.2027 8-18 Uhr und Hausarbeit bis So 28.02.2027; Forschungsprojekt 1
    Hausarbeit und mündlich ohne Termin. Module dazu (M.03.R.2504.P, .2505.P, .2506.P, .2513.W, .2515.W) und
    Veranstaltungen: CAM, Computerbasierte Planung, Exkursion, Forschungsprojekt 2 (+ Wiss. Arbeiten), Integrale
    Planung am Projekt, Integrierter Holzschutz, LCA, Nachhaltigkeitsaspekte, Sanierung von Holzbauwerken.
    Praxis-Modul = Integrale Planung am Projekt + Exkursion (Jan 22.11.2026; emma zeigt die Zuordnung nicht).
  - Arbeitsplatz-Ordner dazu (22.11., Jans Wahl): "Modul Fachplanung im Hochbau 2" mit Holzschutz und Sanierung
    darunter, "Modul Computerbasierte Planung", "Modul Nachhaltigkeit im Holzingenieurwesen", "Praxis-Modul";
    Forschungsprojekt 2 = Ordner "Forschungsprojekt Fehlstellen".
  - emma-Login per Skript geht: SSO-Formular braucht zusätzlich button=login; CampusNet-Seiten teils UTF-16.
    Noch nicht im Agenten (kein Code, kein Timer).
  - Mails an Dozenten zu den offenen Punkten: Jan will vorerst keine (24.10.).
- Lernsystem (Umbau ab 20.10., Pilot Modul Holzschutz und Sanierung = IHS Lautner + SHB Jahreis):
  Ziel: Prüfung mit wenig Aufwand bestehen; Maßstab Prüfungssimulation, nicht Informiertheit.
  Prüfung: Vortrag mit mündlicher Prüfung aus beiden Teilen, Januar 2027. Jan war bis 20.10. bei keinem Termin.
  - Prüfungsplan (Schritt 1, fertig): data/lernen/holzschutz/pruefungsplan.json (Quelle) und .md (lesbar),
    Themen mit Score 1-5, Signalen, Lernzielen, Aufgabentyp, Quellen; Liste "fehlt". Nicht im Repo
    (Inhalte aus Skripten). Häufigkeiten unbekannt, keine Prüfungsprotokolle.
  - Infokarten Pilze (6) und Insekten (6) sind Scans mit je 4 Fotos + Merkmalen: Grundlage für Bildkarten.
  - Kalender: Jans Apple-Kalender, KALENDER_ICS_URLS in shared/.env, Termine heißen wie der Kurs,
    Raum in LOCATION. Kalendermodul kommt nach agentkit (Bedarf in ../STATUS.md).
  - fsrs 6.3.2 in .venv (Jans Okay 20.10.). Tägliche Abfrage 18 Uhr, Selbstbewertung mit 4 Knöpfen,
    Claude bewertet nur in der Simulation. Dienst uni-lernen (Timer 15 min) genehmigt, Jan richtet ein.
  - lernmodell.py: Karten (karten.json), FSRS-Stand (zustand.json), Verlauf (verlauf.jsonl) je Modul;
    Planung in Tagen, Auswahl höchstens 13 Karten (~10 min), höchstens 8 neue pro Tag, fällige zuerst,
    reihum über Themen, neue nach Score und schwacher Trefferquote; Status nicht gesehen/wackelig/sitzt.
  - karten.py <modul> [min_score]: schneidet Bildkarten aus den Infokarten (Fotos ohne Beschriftung),
    Claude schreibt karten_entwurf.json, Python prüft und übernimmt (ID aus Thema, Frage und Bild).
    Erster Lauf 20.10.: 61 Karten (Score 4-5, davon 12 Bildkarten), Opus, 29 von 30 Schritten,
    ca. 820.000 Tokens, 7 min; 7-Tage-Auslastung danach 71 % (Stufe sparen). Weitere Läufe kleiner
    halten (ein Thema oder wenige Themen pro Lauf).
  - lernen.py (Dienst uni-lernen, Vorlage systemd/uni-lernen.*, Timer alle 15 min): ab 18 Uhr, wenn kein
    Kalendertermin läuft, Frage mit [Antwort zeigen] [Später], dann Antwort + Quelle mit
    [Nochmal] [Schwer] [Gut] [Leicht]; Nochmal kommt am Ende einmal neu; Später = 1 h, bis 22 Uhr.
    Zustand data/lernen/sitzung.json. Seit 27.12.2026 ersetzt durch die Schleifen der Prüfungsphase (oben); Punkt 6 umgangen
    (Zentrale soll Klick-Aufträge still abschließen), dann richtet Jan den Dienst ein.
  - Nächste Schritte: Dienst einrichten und über Telegram testen, Nachholwege für verpasste Termine,
    Sonntagsbericht, Simulation alle 4 Wochen, zuletzt Trigger vor der Vorlesung.
  - Mündliche Simulation per Stimme (Entscheidung Jan 29.10.): ElevenLabs, Stimme der IHS-Professorin als
    Instant Voice Clone aus einer Vorlesungsaufnahme, Zustimmung der Professorin liegt laut Jan vor.
    Stufe 1: ElevenLabs-Agent in Echtzeit. Jan richtet Konto, Klon und Agent im Web ein. sprachpruefung.py
    <modul> <teil> baut ohne Claude-Lauf das Paket nach data/lernen/<modul>/elevenlabs/<teil>/: prompt.md
    (Rolle aus plan["teile"], Ablauf Vortrag -> Fragen nach Score -> Note), begruessung.txt,
    wissen_themen.md (Themen des Teils + Kartenwissen, Bildkarten als Merkmale), wissen_vorlesung.md
    (Transkripte des Kurses), ANLEITUNG.md. Paket IHS gebaut 29.10., in ElevenLabs noch nicht getestet.
    Die Auswertung des Transkripts läuft über das Portal (siehe Portal, Mündlich üben). Stufe 2: dieselbe Stimme über
    Telegram-Sprachnachrichten (mit Bildkarten, Bericht, FSRS; Zentrale braucht Sprachnachrichten).
    Audio liegt nicht auf dem Server, ffmpeg fehlt.

- Dokument-Aufträge an dokumente (Teil D von Punkt 3a im Hauptordner, gebaut 22.10., nur Unit-Tests):
  - Auslöser: Auftrag beginnt mit "Dokument:" (weitergabe.ist_dokumentauftrag), nur im ersten Lauf, nicht bei
    Antworten darauf. Ohne Auslöser nie Weitergabe.
  - agent.dokument_auftrag: Claude (PROMPT_DOKUMENT, Format-Abschnitt aus shared/renderer/FORMAT.md im Prompt)
    schreibt protokolle/<id>.md (Glossar, Behauptungsliste mit Transkript/Folie/Norm/Status, Abweichungen,
    fehlende Normen, offene Fragen), data/weitergabe/<id>/behauptungen.json (Format von dokumente),
    data/weitergabe/<id>/zusammenfassung.json (Renderer-Beschreibung) und data/weitergabe/<id>.json
    {"text", "dateien"}. Python prüft (weitergabe.uebergabe_pruefen: nur Dateien aus data/weitergabe/<id>/,
    höchstens 5, behauptungen.json und eine Beschreibung Pflicht, beide mit den Renderer-Regeln), bei Fehlern
    eine Nachbesserung in derselben Sitzung, sonst fehlgeschlagen mit den Fehlern. Dann
    auftraege.weitergeben("uni", "dokumente", ..., aus_auftrag=<id>), Merkdatei data/weitergabe/<id>.erledigt.
    Liegt schon eine gültige Übergabe vor (Abbruch nach dem Lauf), wird ohne neuen Claude-Lauf weitergegeben.
  - dokumente (Teil C) schreibt die Zusammenfassung mit eigenem Claude-Lauf neu und prüft sie gegen
    behauptungen.json; zusammenfassung.json dient dort als aufbereitete Fassung. Der ursprüngliche Plan
    (dokumente baut nur) gilt damit nicht. Folien gehen nicht mit, dokumente kann Folienangaben also nicht
    selbst nachprüfen.
  - Offene Fragen an den Dozenten nur in Protokoll und Dokument, kein Forumsbeitrag (bräuchte Freigabe).
  - Quellenlage IHS 20.10.: DIN 68800-1 und EN 350 fehlen, von DIN 68800-4 nur Bild von 4.6
    (data/lernen/holzschutz/quellen/). Folie 81 ist ein Reflexionsauftrag ohne Zahlen: das Beispiel ist
    ein eigenes und wird so gekennzeichnet.
  - Echter Lauf steht aus. Vorschlag für den Auftrag (per /uni):
    "Dokument: Zusammenfassung Integrierter Holzschutz 20.10. für Kommilitonen, Vorbereitung Exkursion 27.10.
    und Prüfung. Quelle: data/eingang/20261022-082205-uni-f0e6f1/Transkribt_20-10-26.pdf (.txt), Folien und
    Infokarten in data/kurse/Integrierter Holzschutz/ (u. a. Folie 65 und 81). Gliederung: Organisatorisches
    mit Exkursion, Prüfungsrelevantes (Abstände, Rückschnitte), Tabelle Gebrauchsklasse -> Dauerhaftigkeitsklasse,
    Übung Folie 81 durchgespielt, Hintergrund, 5-10 Selbsttest-Fragen, offene Fragen an den Dozenten."
    Danach Tokens messen (Schätzung 100.000-200.000 für uni, dazu der Lauf von dokumente).

- Portal (uni/portal/, Teil 1 gebaut 04.11., Grundlage `webapp-plan.md`, Jans Entscheidungen dort Abschnitt 10):
  - Läuft: Dienst uni-portal (Vorlage portal/systemd/, aktiviert), nur 127.0.0.1:8793, MemoryMax=200M. Neustart nach
    Code-Änderung: `systemctl --user restart uni-portal`. Vorlagen und CSS wirken sofort, Python erst nach Neustart.
    Log: `journalctl --user -u uni-portal`. Von außen noch nicht erreichbar: DNS und Caddy macht Jan (Offene Punkte 10).
  - Seiten: /modul/holzschutz (Prüfungsform, Themen mit Score und Lernstand, Liste "fehlt", bewusst ohne Termin),
    /modul/holzschutz/ueben (Karte, Antwort zeigen, vier Knöpfe; Bildkarten zeigen zur Antwort die ganze Infokarte).
    Kein Claude-Lauf, also kein Kontingent. Weitere Module: Eintrag in ablage.MODULE.
  - Aufbau: app.py (dünn), logik.py (Sitzung, Formularschutz, Ansicht), ablage.py (Positivliste), tests/ (in pruefen.sh).
    statisch/ ist eine Kopie von shared/webapp/statisch (ohne einmal.js, ziehen.js), eigene Regeln am Ende von stil.css.
    einmal.js fehlt mit Absicht: Es sperrt den Knopf beim Absenden, sein Wert fehlte dann im Formular. Doppelklicks fängt
    der Server über den Zähler nr ab.
  - Schutz: lädt uni/.env nicht, kein agentkit, liest nur MODUL_DATEIEN und bilder/ der Module, nie data/mails oder
    data/mailauftraege, kein Weg nach außen (tests/test_schutz.py: Köderdateien, Mitschnitt aller geöffneten Dateien,
    Importliste, Routenliste, eigener Prozess mit leerer Umgebung).
  - Lernstand: zustand.json und verlauf.jsonl über lernmodell.Modul, gemeinsam mit lernen.py (Test). Die Sitzung des
    Portals liegt in portal/data/sitzung_<modul>.json, nicht in lernens sitzung.json. Ablauf wie lernen.weiter (Nochmal
    einmal ans Ende), aber nach 13 Karten geht es weiter, solange etwas fällig ist; neue bleiben bei 8 am Tag. Beide Wege
    teilen die Bewertungen, nicht die Warteschlange: Wird uni-lernen eingerichtet, kann eine Karte am selben Tag in
    beiden Warteschlangen stehen und zweimal bewertet werden. Keine gemeinsame Dateisperre mit lernen.py.
  - Zugang: portal/.env (600) mit Benutzer jan, Passwort und Hash, portal/data/caddy-uni.txt (600) mit fertigem Block,
    Block und Hash mit einem kurzzeitigen lokalen Caddy geprüft (401 ohne und mit falschem Passwort, 200 mit richtigem).
  - Gemessen 04.11. (lokal, ohne Caddy, während pruefen.sh lief): Karte 6 bis 19 ms, Bewerten 16 ms, Bild 19 ms,
    MemoryPeak 38 MB. Echte Karte angezeigt und einmal bewertet, die Bewertung danach entfernt: Jans Lernstand ist leer.
  - Ungeprüft: Aussehen im Browser (Headless-Browser startet auf dem Server nicht, fehlende Bibliotheken) und Zugriff
    über uni.meldro.de.
  - Stand vor dem Bau: uni-lernen nicht eingerichtet und laut Plan Abschnitt 10 optional. Bedarf: ../STATUS.md Punkt 29.
  - Mündlich üben (Teil 2, 04.11.): Auf /modul/holzschutz Link zum ElevenLabs-Agenten (ELEVENLABS_AGENT_URL in portal/.env,
    nur https, sonst Hinweis; keine Einbettung, CSP unverändert, keine ElevenLabs-API), Transkript als .txt, .md, .json bis
    512 KB oder eingefügt, 200 bis 60.000 Zeichen. Ablage data/lernen/<modul>/uebungen/<id>/ (transkript.txt, stand.json,
    auswertung.json, kartenstand.json; Ordner 700, nicht im Repo). Das JSON-Format stammt aus der API-Doku von ElevenLabs, der
    Web-Export ist ungeprüft; im Zweifel Text einfügen.
  - Agent uniportal (portal/auswertung_agent.py, Dienst uni-portal-frage, Oneshot, MemoryMax=500M, Pfad-Unit auf
    portal/data/warteschlange/): eigener Ordner, also eigene Sperre portal/data/lauf.lock. Claude (anspruchsvoll, Opus) bekommt
    alles im Prompt und keine Werkzeuge (--tools ""), wie lia/chat. Deshalb kein Eintrag in shared/einstellungen.toml nötig:
    lauf_einstellungen setzt das im Speicher. Ohne diese Zeile fiele ein neuer Name auf [werkzeuge] standard mit Write und Edit
    zurück. Name nur a-z, sonst lehnt agentkit.meldungen ihn ab. Die Regeln aus "Gelernte Regeln" unten gehen mit in den Prompt.
    Claudes Sitzungsdatei wird nach dem Lauf gelöscht. Log: portal/logs/uni-portal-frage.log, ohne Inhalte.
  - Grenze: Der Prompt ist ein Argument von claude -p, Linux erlaubt 128 KiB je Argument (bewertung.MAX_PROMPT_BYTES = 125.000).
    Deshalb bekommt die Auswertung Themen und Karten als Wissensbasis, nicht wissen_vorlesung.md.
  - Stände: wartet, läuft, fertig, fehlgeschlagen mit Grund; die Seite lädt sich dabei alle 10 s neu (ohne JavaScript). Plätze
    belegt: "wartet", neuer Versuch jede Minute, nach 30 min geparkt. Stufe limit oder nur_auftraege: sofort geparkt
    (portal/data/geparkt/, von systemd nicht beobachtet), nichts startet von selbst. Knopf "Jetzt starten" startet auch bei
    nur_auftraege, bei limit nicht. Bleibt ein Auftrag ohne Endstand liegen, höchstens 3 Starts.
  - Rubrik: data/lernen/holzschutz/rubrik.json (nicht im Repo), Entwurf aus Modulhandbuch PDF-S. 41 bis 43, pruefungsplan.json und
    prompt.md, 10 Punkte, davon 3 Annahmen (Fälle begründen, Vortrag, Fachsprache), weil der echte Maßstab unbekannt ist. Thema
    "details-ohne-pruefungsbezug" gehört bewusst zu keinem Punkt. Bestätigung per Knopf auf /modul/holzschutz/rubrik, gilt für genau
    diese Punkte (Prüfsumme). Bis dahin zeigt die Ergebnisseite "Rubrik noch nicht bestätigt". Am 04.11. noch nicht bestätigt.
  - Prüfung der Antwort (bewertung.py): Jedes Zitat muss wörtlich im Transkript stehen (Leerraum und typografische Zeichen
    vereinheitlicht, mindestens 12 Zeichen). Punkt ohne belegtes Zitat wird "unbelegt". Neue Karte nur mit Fundstelle aus der
    Wissensbasis, fällige nur mit vorhandener ID. Eine Nachbesserung in derselben Sitzung. Nicht geprüft: ob das Zitat von Jan
    stammt oder von der Prüferin; der Prompt verlangt Jans Antworten, Python kann die Sprecher nicht sicher trennen.
  - Karten: Vorschläge einzeln oder gesammelt per Knopf. Neue hängt uebungen.uebernehmen an karten.json an (Feld herkunft), fällige
    kommen nach vorgemerkt.json und beim Üben im Portal zuerst, bis sie bewertet sind. zustand.json und verlauf.jsonl ändert nur
    die Bewertung selbst. lernen.py (Telegram) kennt vorgemerkt.json nicht.
  - Probelauf 04.11. mit künstlichem Kurztranskript (816 Zeichen), hochgeladen über den echten Dienst, Agent von Hand gestartet, weil
    die Units noch fehlen. Drei Läufe, zusammen 1,90 USD; danach alles entfernt, karten.json, rubrik.json, pruefungsplan.json
    per Prüfsumme gleich, zustand.json und verlauf.jsonl gibt es weiter nicht. Prompt 41,8 KB. Ein Lauf ohne Nachbesserung: 42 s,
    0,32 USD, 35.910 Tokens, Python-Prozess und claude je höchstens 261 MB. Mit Nachbesserung 73 bis 81 s, 0,76 bis 0,82 USD;
    die Nachbesserungen der ersten zwei Läufe kamen von Karten-IDs mit Klammern, behoben. Alle Zitate der drei Läufe belegt.
    Streuung: Bei gleichem Transkript wichen je Lauf bis zu 2 von 10 Stufen ab (immer "teilweise" gegen "nicht geprüft"), und nur der
    erste Lauf schlug eine neue Karte vor. Eine Auswertung ist also eine Einschätzung, keine Messung.
  - Ungeprüft: Pfad-Unit (Einrichtung war gesperrt, siehe Offene Punkte 11), Aussehen im Browser, echtes ElevenLabs-Transkript, ein
    langes Transkript, Warten und Parken im echten Betrieb (nur Tests), Übernehmen einer neuen Karte am echten Dienst (im letzten
    Lauf gab es keinen Vorschlag; nur Tests. Vormerken am echten Dienst geprüft und entfernt).
  - Forschungsprojekt (Stufe 1, 04.11., Jan: Hier arbeite ich gerade am meisten, deshalb führt / jetzt dorthin): /projekt/fehlstellen,
    nur lesend, kein Claude-Lauf. Reiter Exposé (aktuelle Fassung im Browser, [OFFEN]-Liste aus dem Text, PDF und Word),
    Recherche (Aussagen je Frage mit Statusfilter und Belegen, Quellen, Lücken und Widersprüche, Literatursuche), Protokoll,
    Schriftverkehr. Logik in portal/projekt.py, Dateien nur über ablage.PROJEKTE (feste Kette, keine Namen aus der Adresse).
  - Schriftverkehr (Jans Wunsch 04.11., bewusste Ausnahme von webapp-plan.md Abschnitt 7): Der Agent (schriftverkehr.py, Schritt
    projekt_post_abgleichen, also Timer 8, 13, 19 Uhr) sucht lesend in INBOX, Archive und Gesendete Elemente nur nach den Adressen aus
    data/projekte/fehlstellen/kontakte.json, ab "seit" (2026-10-01, ältere Mails derselben Person gehören nicht zum Projekt), und
    schreibt schriftverkehr.json (600). Das Portal liest nur diesen Auszug, nie data/mails und nie kontakte.json, und hat weiter keinen
    Postfachzugang. Neue Kontaktperson: Zeile in kontakte.json, wirkt beim nächsten Lauf. Anhänge nur als Name, kein Download.
    Eingetragen: Böhme. Echter Abgleich 04.11.: 3 Mails (21., 26., 29.10.).
  - Gesprächswissen (04.11.): data/projekte/fehlstellen/wissen.md (600, nicht im Repo), mündliche Hinweise aus der Praxis, ungeprüft; neue Gespräche als eigener
    Abschnitt. KONTEXT und Exposé-Prompt in agent.py verweisen darauf (nie als Beleg oder Literatur). Das Portal zeigt die Datei nicht. Erster Eintrag: Microtec-Mittagessen,
    von Henri wiedergegeben. Offen bei Jan: Das Exposé sagt "bereits sortierte Lamellen", laut Gespräch wird meist unsortiert eingekauft; Exposé dazu nicht geändert.
  - Gemessen 04.11. am echten Dienst: Seiten 11 bis 68 ms, Recherche mit allen 163 Aussagen 227 KB, MemoryPeak 42 MB, von außen ohne
    Passwort 401. Ungeprüft: Aussehen im Browser.
  - Oberfläche (Jan 04.11.: "furchtbar", zu viel Information, keine Hierarchie): Schritt 1 fertig, Kernaufgaben und Befund in
    portal-oberflaeche.md, nichts umgebaut. Jan 04.11.: Die Recherche soll navigieren und nachfragen können; die Nachfrage kommt als
    eigener Vorschlag (Kosten, Agentenlogik). Schritt 3: Kernaufgaben bestätigt, "Flexibilität" geklärt (Reiter je Strukturebene,
    Dokumente und Recherchen an ihrer Ebene), Lias App als erstes Vorbild, Screenshots ausgewertet (Chromium startet auf dem Server
    nicht). Vorbilder (Notion, Basecamp, Overleaf, Confluence, NotebookLM) stehen in portal-oberflaeche.md, nur aus Dokumentation
    bekannt, nur als Muster; von Jan bestätigt (04.11.). Am Portal nichts geändert. Schritt 4 (Projekte und Ebenen) pausiert bis zu Jans Urteil über den Notion-Test (Jan 04.11., Auftrag in der Haupt-STATUS unter Entscheidungen); Prüfungsseite und Lernen laufen weiter. Bericht dazu: uni/reports/Notion oder Eigenbau für Agenten.md (05.11., nur aus Quellen, nichts getestet), Notizen in uni/research_notes/. Offen bei Jan: die drei Entscheidungen am Ende des Berichts; bis dahin wird nichts gebaut, auch die Notion-Brücke nicht.
    Messung entfällt (Jan 04.11.): keine Zielwerte, Abnahme nach Jans Eindruck (eingetragen in webapp-plan.md Abschnitt 9). Baumtest, fremde Person und Log-Auswertung gestrichen,
    portal/messung.py samt Test gelöscht, die Zeile "mindestens 10 von 14 Tagen geübt" aus Abschnitt 9 ebenfalls (Jan 04.11.). Kommentieren an der Textstelle im Browser: vorerst nicht, Dokumente und Kommentare wie bisher verbessern.
    Vorschlag zu Zugängen (Felix und Henri), Recherche-Start und Nachfrage: Jan 04.11. "erstmal okay", Antworten am Ende von portal-oberflaeche.md, webapp-plan.md "Was nicht gebaut wird" vorläufig angepasst, nichts gebaut. Entschieden: alle dürfen starten und bezahlte Läufe auslösen, ohne Freigabe; Lernstand bleibt gemeinsam; Aufgaben 9 und 10 in Schritt 4 einplanen. Offen bei Jan: die Mail von Böhme vom 26.10. ging nur an ihn, Abrechnung oder eigene Konten.
    Ablauf: 3 Vorbilder (danach Jans Okay), 4 Struktur und Varianten (danach Jans Okay), 5 Umbau auf getrenntem Port (Vorlagen wirken sofort live),
    nur uni/, 6 Abnahme durch Jan.
  - Rückmeldung zum Exposé (Stufe 2, 04.11., gebaut): Formular auf /projekt/fehlstellen (Text und/oder eine PDF/docx bis 20 MB, Text bis 20.000
    Zeichen, Prüfung über Endung und Dateianfang, fester Name kommentare.pdf/.docx). Logik in uni/rueckmeldungen.py, gemeinsam für Web und Agent, ohne
    agentkit (test_schutz belegt: das Portal nutzt nur den Web-Teil). Ablage data/projekte/<projekt>/rueckmeldungen/<id>/ (stand.json, text.txt, Datei,
    vorher/; 700/600), Marke in data/projekte/warteschlange/. Seite /projekt/<p>/rueckmeldung/<id> mit Stand, lädt alle 10 s neu, Zurücknehmen solange
    die Marke liegt. Das Portal liest nur stand.json und text.txt, Datei und vorher/ gibt es nie wieder aus.
    Agent: Schritt rueckmeldungen_abarbeiten direkt nach beiden auftraege_abarbeiten. Zieht den Endstand aus der Aufträge-Ablage in stand.json (fertig,
    fehlgeschlagen, zurückgenommen, Ergebnistext), nimmt je Projekt höchstens eine Marke, sichert expose.json und die Fassungen nach vorher/ und legt den
    Auftrag an (quelle "portal", bezug und sitzung vom neuesten Auftrag der Kette, derzeit 20261103-120228-uni-187226). auftrag_bearbeiten erkennt daran
    den Exposé-Zweig und holt die Kommentare. Das Ergebnis geht zusätzlich wie jedes per Telegram an Jan.
    Abweichungen vom Bauplan, bewusst: Die Marke wird vor dem Sichern gelöscht, nicht danach (höchstens ein Lauf: Absturz in der Übergabe heißt
    "fehlgeschlagen", nie ein zweiter bezahlter Lauf; Zurücknehmen kann sich nicht mit der Übergabe überschneiden). Datei ohne Kommentare und ohne Text:
    kein Lauf, Stand fehlgeschlagen. Liegt in der Kette schon ein offener Auftrag (z. B. Telegram-Antwort bei knappem Kontingent), wartet die Marke.
    Nach "fehlgeschlagen" gibt es keinen Knopf "noch einmal": neu abschicken, der eigene Text steht auf der Seite. Alte Fassung zurückholen geht nur von
    Hand aus vorher/, das Portal hat dafür keinen Knopf.
    Sofortstart: Unit uni-portal-rueckmeldung.path (Vorlage in portal/systemd/, PathChanged auf die Warteschlange, startet uni.service), von Jan am 04.11.
    eingerichtet, aktiv. Der Timer 8, 13, 19 Uhr greift zusätzlich. Kommt eine Marke, während uni.service gerade nach seinem letzten Rückmeldungs-Schritt
    endet, wartet sie bis zum nächsten Timer. Jeder Start ist ein voller Lauf von uni.service (Moodle, Post), wie nach einem Telegram-Auftrag, auch nach
    dem Zurücknehmen, denn PathChanged meldet auch das Löschen.
    Geprüft: Tests (uni/tests/test_rueckmeldungen.py mit echter Aufträge-Ablage im Temp-Ordner, portal/tests/test_rueckmeldung.py, test_schutz.py); am
    echten Dienst (04.11., direkt auf 127.0.0.1:8793) nur abgelehnte Eingaben: zu kurz, leer, falsche Endung, falscher Dateianfang, 20 MB ohne PDF-Anfang,
    21 MB (413), altes Token, fremde Herkunft (403), danach keine Marke und kein Auftrag; MemoryPeak dabei 83 MB (Grenze 200 MB).
    Echter Lauf 04.11. (Rückmeldung 20261104-203439-c2c849, Auftrag 20261104-203511-uni-fde8fe): Marke im Chat mit rueckmeldungen.anlegen gelegt, nur Text
    ohne Datei und ohne Web-Formular. Pfad-Unit löste sofort aus, 2:20 min bis zur Fassung, Stand "fertig" samt Ergebnis, alte Fassung in vorher/. Kosten 10,38 USD
    (7 Schritte, 2 Mio. Tokens, fast alles Verlauf der fortgesetzten Sitzung, Auslastung 7 Tage 69 %), nicht die im Code genannten etwa 1 USD.
    UNGEPRÜFT: Rückmeldung mit Datei, Upload über Formular und Caddy, Aussehen im Browser.
  - Geplant, nicht gebaut (Jan 04.11.: Der Agent schreibt, die Gruppe kommentiert; Word soll auch mal gehen; weitere Bausteine erst, wenn
    die Schritte anstehen): Als Nächstes Interviews vorbereiten (Jan: kommt bald; braucht Claude-Läufe, also wieder nur Datei in die Warteschlange).
    Stufe 3 eigene Word-Fassung über agentkit.fassungen.
    Von Jan noch offen: weitere Kontaktpersonen (Name, Adresse), erstes Interview (wer, wann, Ziel).

- Arten aus dem Arbeitsplatz (09.11., Sitzung B zu docs/arbeitsplatz-plan.md, nur Unit-Tests, kein echter Lauf):
  - Auftrag mit `art` (quelle "arbeitsplatz") geht in auftrag_bearbeiten direkt nach dem Kommentar-Block an agent.art_auftrag,
    vor Transkript-, Dokument-, Änderungs-, Exposé- und Mail-Erkennung: Der Text wird nicht gedeutet. Ohne `art` alles wie bisher.
    Logik ohne Netz in uni/arten.py (Felder lesen, Werte prüfen, daten bauen), Tests in tests/test_arten.py.
  - Felder: arten.feld liest a["felder"] (Name ohne Groß/klein und Umlaute). arten.text_mit_feldern hängt Felder an den Text,
    die dort nicht schon als "Name: Wert" stehen. `ort` bleibt im Auftrag (Log nennt ihn), uni braucht ihn nicht selbst.
  - Ergebnis: abschliessen mit daten {titel, kern, punkte, pruefen}, von Python gebaut (kein Claude-Lauf dafür), bei recherche,
    lernkarten, pruefung zusätzlich daten["ansicht"] (recherche: Ordner mit geprueft.json; lernkarten: modul; pruefung: modul,
    uebung). Ergebnistext = kern, punkte, "Bitte prüfen". Unbekannte Art oder fehlendes Feld: fehlgeschlagen ohne Claude-Lauf.
  - recherche (Research-Bericht): recherche.durchfuehren mit zweck "bericht" (eigener Eckpunkte-Prompt aus Thema/Fragestellung,
    Prompts sagen "für einen Research-Bericht"), Ablage data/recherchen/<auftrag>/recherche/, kein Scopus-Vorschlag. Feld Umfang:
    kurz (Standard: 15 USD, höchstens 8 Fragen in 2 Suchfenstern, Python prüft) oder gründlich (50 USD, 24 Fragen, 6 Fenster).
    Kosten geschätzt, nicht gemessen. Ergebnisdatei nur Recherchebericht.md (kein PDF, gibt es heute nicht).
  - expose: expose_auftrag wie "Exposé:" aus Telegram, Transkript als Datei Pflicht (sonst fehlgeschlagen ohne Lauf). daten nur bei
    Aufträgen mit art (Titel, Gliederung Ebene 1, [OFFEN]-Stellen). Rückmeldung (sitzung, art geerbt) überarbeitet in der Kette.
    Kosten wie bisher: Recherche bis 50 USD, Überarbeitung mit fortgesetzter Sitzung bis etwa 10 USD (04.11. gemessen).
  - lernkarten: karten.erzeugen_ergebnis (neu, karten.erzeugen bleibt für den Aufruf von Hand) mit Themen-Auswahl, Hinweis und
    auftrag_id; nur Module mit pruefungsplan.json (karten.module, heute holzschutz). Keine Ergebnisdatei, Ansicht karten im Portal.
  - pruefung: über den vorhandenen Weg des Portals, ohne die Warteschlange des Portals: uni legt die Übung unter
    data/lernen/<modul>/uebungen/<id>/ an (id aus der Auftrags-ID, stand.json mit "auftrag") und ruft
    portal/auswertung_agent.auswerten direkt (Agent uniportal, ohne Werkzeuge, warten_s=0). Plätze belegt oder Kontingent leer:
    Auftrag bleibt in neu/, Übung "wartet". Schon fertig (z. B. per Knopf im Portal): kein zweiter Lauf. Transkript aus Feld
    Transkript (höchstens 20.000 Zeichen, Grenze agentkit) oder Datei .txt/.md/.json (bis 60.000 Zeichen). Schwäche: Pausiert in
    claude_lauf landet dort als "Technischer Fehler" (fehlgeschlagen), weil _ein_lauf alles Unbekannte so behandelt.
  - Rückmeldung nur bei expose und protokoll. Bei recherche, lernkarten, pruefung: fehlgeschlagen mit Hinweis "neuer
    Auftrag" (kein Lauf).
  - protokoll (19.11., Plan von Jan freigegeben, nur Unit-Tests, kein echter Lauf): Besprechungsprotokoll aus einem
    Transkript (Teams-.docx oder .pdf über die Textfassung, .vtt, .txt; ohne lesbares Transkript, auch Scan-PDF ohne
    Text, fehlgeschlagen ohne Lauf; bei PDF zählen Silbentrennung am Zeilenende und "--- Seite N" nicht), für
    jede Besprechung, ohne Bezug zum Exposé (Jan). agent.protokoll_auftrag: ein Opus-Lauf ohne Netzwerkzeuge schreibt
    data/besprechungen/<kette>/protokoll.json (Format protokoll.FORMAT: Teilnehmende, Kurzfassung, Themen, Beschlüsse,
    Aufgaben mit wer/bis, offene Punkte, nächster Termin, naechste_besprechung mit Ziel, Vorab-Fragen, Tagesordnung und
    höchstens 3 Hinweisen zum Ablauf). protokoll.pruefen: jeder Beschluss, jede Aufgabe, jeder offene Punkt hat einen
    Beleg (3 bis 40 Wörter wörtlich im Transkript, ohne Groß/klein und Satzzeichen), Namen nur aus teilnehmende (oder
    alle, offen), Teilnehmende kommen im Transkript vor, jeder Punkt der Tagesordnung verweist auf O-/A-Nummern oder
    ["neu"], Minuten 1 bis 120, zusammen höchstens 240. Eine Nachbesserung in derselben Sitzung. protokoll.als_bericht
    baut daraus eine Renderer-Beschreibung "bericht" (Belege und Zeitmarken stehen nicht im Dokument, Jan: egal,
    weitergebbar), Profil profil-lernblatt.toml, fassung/<JJJJ-MM-TT> Protokoll <Titel>.docx und .pdf. Der Vorschlag für
    die nächste Besprechung ist der letzte Abschnitt, keine eigene Seite (Renderer-Art bericht kennt kein neue_seite).
    Nächster Termin mit Datum und Uhrzeit: termin_1.json im Entwurfsordner des Auftrags, termine_einreichen hängt die
    .ics an. Rückmeldung überarbeitet dieselbe Datei; unverändert hängt die bisherige Fassung an. Kosten geschätzt
    0,50 bis 1,50 USD je Protokoll, nicht gemessen. Wartet auf den Eintrag in shared/arbeitsplatz/arten.toml
    (../STATUS.md Punkt 43), vorher erscheint die Art nicht in der Galerie.
    Beim Bau startete ein Test einmal versehentlich einen echten Lauf (19.11., Auftrag 20261110-160000-uni-def456,
    0 Tokens, 0 USD, scheiterte an der unbekannten Sitzung s1, Einträge in shared/verbrauch und shared/ereignisse
    stehen noch). Ursache wie oben: laufen= ist beim Definieren gebunden. Behoben im Test.
  - Vorschlag Felder für shared/arbeitsplatz/arten.toml (pflegt der Hauptordner): recherche: Thema (zeile, Pflicht),
    Fragestellung (text), Umfang (auswahl "kurz", "gründlich"). expose: Thema (zeile, Pflicht), Hinweise (text); Datei Pflicht.
    lernkarten: Modul (auswahl "Holzschutz"; Ordnername oder Name aus dem Plan gehen beide), Themen (text), Wichtigkeit ab (auswahl "5", "4", "3"), Hinweis (text).
    pruefung: Modul (auswahl "Holzschutz"), Titel (zeile), Transkript (text); oder Datei. Das Formular braucht Dateien.
  - Echter Lauf je Art steht aus (geplant 10.11. 15 Uhr).

## Literatursuche (literatursuche.py, 21.12.2026, Plan von Jan freigegeben)
- Auslöser: Telegram "Literatur: <Modul>; <Schwerpunkt>" (Modul auch als Namensteil, z. B. "computerbasierte") oder Art
  "literatur" (Felder Modul, Themen, Wichtigkeit ab, Hinweis). Im Arbeitsplatz-Formular noch nicht angeboten (Bedarf
  beim Webapp-Chat). Nur Module mit pruefungsplan.json (holzschutz, computerbasierte-planung, nachhaltigkeit).
- Themen: Score ab 3, sortiert nach Lücke (2*Score, +2 ohne Aufnahme unter den Quellen, +1 bei höchstens 2 Quellen). Nennt
  der Schwerpunkt ein Thema (ID oder erstes Titelwort), nur dieses.
- Bis 3 Runden, je Runde ein Claude-Lauf (anspruchsvoll) mit eigener Nachbesserung, Grenze 30 USD, Ziel 2 gültige Treffer je
  Thema (DOI bei OpenAlex/Crossref bestätigt, oder Buch mit ISBN ohne DOI: ungeprüft, zählt). Folgerunden nur für offene
  Themen, mit bisherigen Treffern und erfolglosen Suchen. Springer = DOI 10.1007/ oder Verlag/Adresse Springer.
- Ablage data/literatursuche/<auftrag>/ (runde_<n>.json, runde_<n>.geprueft.json, treffer.json, stand.json, Literaturliste.md,
  Springer-Bestellzettel.md; beide hängen am Ergebnis). Neuer Anlauf setzt fort.
- Freie PDFs (OpenAlex best_oa_location, nur Hosts aus [webfetch] uni) nach data/literatur/open_access/; quellen.json
  bekommt sie und die erwarteten springer/<Dateiname> (nur neue Einträge). Springer-PDFs legt Jan nach
  data/literatur/springer/ (scp), literatur.py macht die Textfassung, Lernkarten nutzen data/literatur/ ergänzend.
  Der Zugang der Mitbewohnerin wird nicht benutzt; lizenzierte Werke nur für Jans Lernen.
- Nicht da: ISBN-Prüfung (DNB nicht auf der Liste), automatisches Einarbeiten neuer PDFs in Blätter und Karten (heute per
  Lernkarten-Auftrag mit Hinweis). OpenAlex echt geprüft (21.12.), ganzer Lauf noch nicht.

## Holzschutz-Lernmaterial (Nachtauftrag 22./23.11.2026)
- Transkript IHS 17.11. (data/kurse/Integrierter Holzschutz/transkripte/): .pdf.txt mit "--- Seite N" neu erzeugt (vorher ohne
  Seiten); S. 34-66 ist ein zweiter Erkennungslauf derselben Aufnahme. Dazu _bereinigt.md (alle Stellen, Fachbegriffe
  korrigiert, [?] unsicher, Normabgleich) und _Zusammenfassung.md (Format wie 20.10./27.10.).
- Prüfungsplan: Feld dozent_signale je Thema (36 wörtliche Zitate mit Fundstelle, von belege.py gegen das Transkript geprüft),
  pruefung.ablauf_laut_dozentin, Termin 28.01.2027 (emma). Scores aus dem Transkript angehoben: Insekten 4->5, baulicher
  Holzschutz 4->5, Reparaturanschlüsse 4->5, Holzarten 3->4, Kontamination 3->4, Verfärbungen 2->3 (score_vorher steht dabei).
  pruefungsplan.md aus dem JSON neu erzeugt.
- Lernblätter (Renderer-Format, docx+pdf gebaut, je blatt_<n>.belege.json für transkript/folie):
  data/lernblaetter/20261122-nacht-themen/ blatt_1-14 (alle Themen Score 5, 4, 3, je 5 mündliche Fragen im Selbsttest),
  20261122-nacht-transkripte/ blatt_1 IHS 17.11., blatt_2 IHS 20.10., blatt_3-6 BFH (DL 260914, Lehrvideo Grasshopper,
  DL 260921, DL 260928; Transkript-Seite = 5-Minuten-Abschnitt, Dateien *.mp4.seiten.txt), 20261122-nacht-vortrag/ blatt_1.
- data/lernen/holzschutz/muendlich.json: 70 Fragen (5 je Thema) mit Musterantwort, Fundstellen, Bewertung nach rubrik.json.
  karten.json: +138 Karten (herkunft "nacht-20261122", davon 70 "Mündlich: ...", 9 neue Bildfragen), jetzt 202.
  ElevenLabs-Paket IHS neu gebaut; SHB geht nicht (sprachpruefung braucht Transkripte, SHB hat keine).
- Vortrag: Thema "Echter Hausschwamm im Altbau - vom Befund bis zum Reparaturanschluss" (Begründung und zwei Alternativen im
  Vortragsblatt); Folien data/lernen/holzschutz/vortrag/ (vortrag_folien.json, pptx, pdf, vortrag.belege.json).
- belege.py (Tests tests/test_belege.py): lehnt Aussagen ohne gültige Fundstelle ab ("<Kürzel> S./Folie <n>", Kürzel aus
  data/lernen/holzschutz/quellen_register.json, Seite muss existieren, Zitate wörtlich). Aufruf:
  .venv/bin/python belege.py data/lernen/holzschutz/quellen_register.json [--transkript <Kürzel>] <dateien>
- Literatur: 9 freie Quellen neu in data/literatur/ (hersteller, merkblaetter, behoerden, open_access, informationsdienst_holz),
  Herkunft in data/literatur/quellen.json, literatur.py schreibt sie als "Quelle:" in uebersicht.md. Die PCP-Richtlinie aus
  Moodle ist ein Scan ohne Text; ersetzt durch den amtlichen Auszug (behoerden/). WTA-Merkblätter sind kostenpflichtig, MDPI und
  Springer blocken Skriptabrufe: weggelassen, durch UBA, FLUGS, holzfragen, LAGA ersetzt.
- Abweichungen Vorlesung/Norm (in Blättern markiert): Heißluft Hausschwamm 50 °C 16 h (nicht 60 h); Douglasie/Lärche dürfen nach
  DIN 68800-1 Tab. 4 in GK 2 und 3.1; für Nassfäulepilze nennt DIN 68800-4 keinen Schüttungsabstand.
- Termine ohne Aufnahme (Kalender gegen Transkripte, Stand 22.11.):
  - IHS Do 24.09.2026 (12:30-17:30): keine Aufnahme
  - IHS Di 29.09.2026 (12:30-17:30): keine Aufnahme
  - IHS Di 13.10.2026 (14:15-17:30): keine Aufnahme
  - SHB Fr 25.09.2026: keine Aufnahme
  - SHB Fr 02.10.2026: keine Aufnahme
  - SHB Fr 16.10.2026: keine Aufnahme
  - SHB Fr 23.10.2026: keine Aufnahme
  - SHB Fr 30.10.2026: keine Aufnahme
  - SHB Fr 06.11.2026: keine Aufnahme
  - SHB Fr 13.11.2026: keine Aufnahme
  - SHB Fr 20.11.2026: keine Aufnahme
  Mit Aufnahme: IHS 20.10. (Nr. 1), 27.10. Exkursion, 17.11. (Nr. 3). Moodle IHS: Ordner "Vorlesung 3" leer.

## Lernmaterial Computerbasierte Planung und Nachhaltigkeit (Nachtauftrag 22./23.11.2026)
- Ablage (im Arbeitsplatz an die Modulseiten gehängt, Namen fest): data/lernen/computerbasierte-planung/ und
  data/lernen/nachhaltigkeit/, je pruefungsplan.json/.md, karten.json, rubrik.json, muendlich.json, quellen_register.json,
  vortrag.belege.json, blaetter/ (alle PDF/DOCX/PPTX flach), transkripte/ (bereinigt, CP). Quellen der Blätter (JSON):
  data/lernblaetter/20261123-cp (Themen), 20261123-cp-transkripte (Aufnahmen), 20261123-cp-pruefung (Klausur, Vortrag),
  20261123-nachhaltigkeit. Bauen: lernblatt.bauen_neue je Ordner, danach Kopie nach blaetter/ (Skript war im Scratchpad,
  Ablauf: bauen_neue + shutil.copy2 mit Präfix "CP Thema/Vorlesung/Prüfung - " bzw. "Nachhaltigkeit - ").
- Die alten CP-Blätter data/lernblaetter/20261122-nacht-transkripte/blatt_3-6 sind ersetzt (übernommen und erweitert in
  20261123-cp-transkripte/blatt_1-4).
- Portal: portal/ablage.py MODULE um computerbasierte-planung und nachhaltigkeit ergänzt (der Arbeitsplatz liest die Liste
  per ast); Modul ohne Ordner gibt 404 statt 500 (vorher Absturz im Template). Tests in portal/tests/test_app.py (WeitereModule).
  Telegram-Abfrage (lernen.py) fragt seit 27.12.2026 alle drei Kartenmodule ab (siehe Prüfungsphase WS 26/27).
- CP Prüfungsform ungeklärt, beide vorbereitet: 75-min-Probeklausur mit Lösungen (Aufgaben 1-8, 75 Punkte) und Vortrag
  "Vom 3D-Modell zum Wandelement - Material- und Datenpfad" (Thema 7) mit Folien. Jack: Lernzieltabelle "Product Backlog"
  (04 Betriebsprozesse/bf01 Product Backlog V2) ist prüfungsrelevant und reicht (DL 260928 S. 5, 9); Scrum wird nicht
  geprüft; Folien mit Stempel "Vertiefung" nicht prüfungsrelevant (DL 260914 S. 4).
- Transkripte: *.mp4.seiten.txt der CP-Aufnahmen neu erzeugt (die Fassung vom 22.11. legte alles ab Minute 60 auf Seite 12,
  [h:mm:ss] nicht erkannt); Seiten unter Minute 60 unverändert.
- kurse.py MEDIEN_MAX_MB 300 -> 600: Die BFH-Aufnahme DL 16.11. (343 MB) war nie geladen worden. Am 22.11. von Hand aus dem
  BFH-Moodle geladen (Token des Agenten, lesend), mit transkription.transkribieren umgewandelt (72 min Aufnahme, 69 min
  Rechenzeit), Stand-Eintrag in data/kurse/.stand.json gesetzt, damit sie nicht erneut als neu gemeldet wird.
- Schwere Läufe (Transkription) nur mit systemd-run --user --scope -p MemoryMax=2G -p MemorySwapMax=0, immer nur einer
  (Hinweis der Hauptsitzung 23.11.2026, Speichermangel am 19.11.).
- Stand CP: 16 Themen im Prüfungsplan (Score 5: Stückliste, Arbeitsplan/Terminierung, Vorfabrikation, DfMA; Scrum 1),
  dozent_signale wörtlich aus den Aufnahmen; 15 Themenblätter, 5 Aufnahmeblätter, Probeklausur, Vortragsblatt und Folien
  (46 Dateien in blaetter/), 249 Karten, 80 mündliche Fragen, belege.py 0 Ablehnungen. Widersprüche im Material als offene
  Fragen in den Blättern (z. B. BP2 S. 37 Zuwachs je Stelle vertauscht, Innovation 8 % gegen 10-12 %, ERP-Grenze 10 bzw. 10-15).
- Stand Nachhaltigkeit: 13 Themen (Score 5: LCA-Grundlagen, Module A1-D/GWP, QNG-Bilanzregeln, Holz in der Ökobilanz),
  11 Themenblätter, Vortrag "Holzbau im QNG-Nachweis: Was zählt der biogene Kohlenstoff?" (Blatt und 13 Folien),
  158 Karten, 65 mündliche Fragen, belege.py 0 Ablehnungen. 15 freie Quellen neu in data/literatur/ (EU-Recht CSRD,
  ESRS, Stop-the-clock, Omnibus I, VSME; QNG-Anlagen; DNK; GHG Protocol; IBU-EPD BSH Rubner), Herkunft in quellen.json.
  Eilbacher-Teil (NHI) nur aus Modulhandbuch und Primärquellen. Das Modulhandbuch passt nicht zum gelehrten LCB-Stoff
  (nennt OpenLCA/Dreiner, gelehrt hat Prof. Wünschmann QNG, eLCA, Schadstoffe, Feuchteschutz). Blätter ohne
  blatt_<n>.belege.json, alle Quellen als art "norm" mit Kürzel.
- belege.py-Aufruf mit Glob blatt_*.json erfasst auch die .belege.json und meldet sie als "unbekannte Dateiart": blatt_?.json
  und blatt_??.json übergeben.
- BFH-Aufnahmen (Stand 25.12.2026): 7 Aufnahmen (DL 14.09., 21.09., 28.09., 16.11., 23.11., 07.12., 14.12.), alle geladen und
  transkribiert. DL 07.12. (Maschinenfeedback, Jans Vortragsthema 13) und DL 14.12. (Vision) hat Jack am 22.12. auf Jans
  Nachfrage nachgereicht (Mail 11328, BFH-Moodle section.php?id=651511) und dabei 16.11. und 23.11. in denselben Abschnitt
  verschoben: Diese vier liegen in "12 Video-Aufzeichnungen", 16.11. und 23.11. dadurch auch noch in "10 Video-Aufzeichnungen".
  Stand Lernmaterial: DL 23.11. hat *.mp4.seiten.txt und Eintrag "BFH DL 261123" im quellen_register.json; Karten, Blatt und
  dozent_signale dazu stehen aus. DL 07.12. und 14.12. sind noch gar nicht eingearbeitet (keine seiten.txt, kein
  Registereintrag), die Blätter Maschinenfeedback und Vision beruhen nur auf den Folien HB3/HB4.
  Prüfungshinweise Jack am 07.12.: ISO-OSI-Modell (56:23) und einfache Leitsysteme wie Sinfosy (77:23) nicht
  prüfungsrelevant, große SCADA-Systeme sind Vertiefung (77:48). Vortrag zu Thema 13: Die Gliederung macht Jan
  selbst (Jan 25.12.2026), nicht vorgreifen. Literaturliste vom 21.12. in data/literatursuche/20261221-213510-uni-01d631/.
  Interaktiver Einstieg "Maschinenfeedback" (25.12., Handarbeit im Chat; hieß „Die stumme Halle“, Jan 28.12.: „mega cringe“; die Kopie als privates Artifact hat noch den alten Namen):
  data/lernen/computerbasierte-planung/maschinenfeedback-einstieg/index.html. Auftrag und Zahlen darin sind erfunden,
  Quellen (Minute, Folie, OPC 40550-1) stehen je Szene dabei.
- Termine ohne Aufnahme (Kalender und BFH-Terminplan gegen Transkripte, Stand 23.11.):
  - CP/BFH Mo 05.10.2026 DL 4 CAD Einführung (Berthoud): keine Aufnahme
  - CP/BFH Mo 12.10.2026 DL 5 CAM-Systeme (Maillard): keine Aufnahme (Lehrvideo Grasshopper-Cadwork-Lignocam als Ersatz)
  - CP/BFH Mo 19.10.2026 Kompensation Hausamann (BBHbp03): keine Aufnahme
  - CP/BFH Mo 26.10.2026 DL 7/8 praktische CAD- und CAM-Übung: keine Aufnahme
  - CP/BFH Mo 02.11.2026 DL 9 PPS/ERP, visuelle Planung: keine Aufnahme
  - CAM (HNEE) Do 15.10.2026 Einführung CAx: keine Aufnahme
  - CAM (HNEE) Do 22.10.2026: keine Aufnahme
  - CAM (HNEE) Do 29.10.2026 CAD-Methodik, Fusion-Praxis 1: keine Aufnahme
  - CAM (HNEE) Do 05.11.2026 Exkursion HOMAG/QEU Berlin: keine Aufnahme
  - CAM (HNEE) Do 12.11.2026 CAM-Grundlagen: keine Aufnahme
  - CAM (HNEE) Do 19.11.2026 CAM-Übung Fusion: keine Aufnahme
  - LCA Mo 21.09.2026: keine Aufnahme
  - LCA Mo 28.09.2026: keine Aufnahme
  - LCA Mo 12.10.2026: keine Aufnahme
  - LCA Mo 19.10.2026: keine Aufnahme
  - LCA Mo 26.10.2026: ausgefallen (Moodle-Mail 25.10.)
  - LCA Mo 16.11.2026 (Ersatztermin laut Mail 02.11., 12:30-14:00, 12.202): keine Aufnahme
  - LCA Mo 02.11.2026: keine Aufnahme
  - LCA Mo 09.11.2026 (zwei Blöcke): keine Aufnahme
  - Nachhaltigkeitsaspekte (Eilbacher, ab 10.11.2026): keine Termine im Kalender, kein Moodle-Material, keine Aufnahme
  Mit Aufnahme: CP/BFH siehe oben (7 Aufnahmen; eingearbeitet bis 16.11.), Lehrvideo Grasshopper.
  Noch nicht gehalten: BFH 11.01., 18.01.2027 (im BFH-Moodle unter Video-Aufzeichnungen
  nachsehen; kurse.py lädt sie jetzt bis 600 MB, Transkript nachts).

## Übergabe aus dem Hauptordner (20.10.2026): Kalender und Knöpfe fertig
- agentkit.kalender.termine(von, bis) -> Liste Termin(beginn, ende, titel, ort, ganztags, uid), Zeiten mit
  Zone Europe/Berlin, nach Beginn sortiert. Fehler beim Abruf: KalenderFehler (nennt nur "Kalender N").
- meldungen.melden(AGENT, text, knoepfe=[["Gut", "Schwer"]], dienst="uni-lernen"): Klick oder Text-Antwort
  wird Auftrag (quelle "knopf"/"antwort", text = Beschriftung bzw. Antwort, Felder meldung und dienst),
  die Zentrale startet danach uni-lernen.service. Pro Meldung zählt nur ein Klick.
- Erledigt 20.10.: agent.py holt auftraege.neue(AGENT, dienst=None) (Test in tests/test_agent.py).
  uni-lernen muss auftraege.neue(AGENT, dienst="uni-lernen") holen.
- Ohne uni-lernen.service warten die Klick-Aufträge in shared/auftraege/neu/ (Zentrale loggt das).

## Start im neuen Chat (Übergabe aus dem Hauptordner, 16.10.2026)
Fertig und getestet in shared/ (nicht hier ändern, Änderungen an shared/ im Chat im Hauptordner):
- agentkit: config, log, freigabe (inkl. Ausführung nach Freigabe), auftraege (inkl. modus), regeln,
  einstellungen, verbrauch, claude_lauf. Doku steht jeweils oben im Modul.
- Telegram-Zentrale läuft als Dienst agentenzentrale. Sie legt bei /uni bzw. /unilern Aufträge an und
  startet danach uni.service (falls vorhanden). Ebenso nach Freigabe eines uni-Entwurfs.
- Vorlagen in shared/vorlagen/: STATUS-agent.md, agent.service, agent.timer, agent_beispiel.py (Gerüst).
- Werkzeuge für Claude beim Agenten uni (einstellungen.toml): Read, Write, Edit, Glob, Grep, WebSearch.

Erste Schritte (jeweils mit Jans Okay, siehe CLAUDE.md):
1. Mit Jan klären: Welche Uni, Moodle-Adresse, Login-Art (eigenes Konto oder Single Sign-on)?
   Gibt es Moodle-Webservice-Tokens (/login/token.php, wie die Moodle-App), dann ohne Browser.
   Unipostfach: IMAP/SMTP oder Exchange? Welche Kurse, welche Fristen sind wichtig?
2. .venv anlegen und agentkit einbinden:
   `python3 -m venv .venv && echo /home/agent/agenten/shared > .venv/lib/python3.12/site-packages/agentkit.pth`
3. .env.example und .env (chmod 600) mit Uni-Zugangsdaten.
4. agent.py nach shared/vorlagen/agent_beispiel.py: Aufträge abarbeiten (erledigen mit Protokoll, lernen
   mit Sitzung), Fristen-Prüfung zeitgesteuert.
5. Lernmodus über Telegram: Rückfragen und Antworten laufen über die Zentrale. Dafür braucht die Zentrale
   noch einen Gesprächskanal Agent <-> Jan sowie /pc und /weiter. Das wird im Hauptordner-Chat gebaut,
   wenn uni so weit ist.
6. uni.service und uni.timer aus den Vorlagen, erst nach Jans Okay einrichten.

## Anforderungen (von Jan, 16.10.2026)
Zwei Arbeitsmodi. Jan wählt je nach Zeitdruck; ohne Angabe gilt "erledigen".
- Modus erledigen: Der Agent arbeitet allein und liefert danach ein verständliches Protokoll:
  - was er Schritt für Schritt gemacht hat,
  - welche Quellen er genutzt hat, mit genauer Stelle (Kurs, Datei, Seite/Folie),
  - wo er unsicher ist,
  - wie Jan das Ergebnis selbst nachprüfen kann (konkrete Prüfschritte).
  Kurzfassung per Telegram, volles Protokoll als Datei in uni/protokolle/.
- Modus lernen: Der Agent nimmt Jan an die Hand und arbeitet den Auftrag gemeinsam mit ihm durch
  (erklären, Fragen stellen, auf Antwort warten, Rückmeldung geben). Nicht alles vorlösen.
  Läuft sowohl über Telegram (unterwegs, kurze Nachrichten) als auch im Claude-Code-Chat am PC.
  Technisch: mehrere Runden, Sitzung fortsetzen mit `claude -p --resume`; der Agent merkt sich die Sitzung pro Auftrag.
- Entscheidung 16.10.: Kein automatischer Vorschlag von Modus lernen bei benoteten Abgaben. Jan wählt selbst.
- Der Modus steht im Auftrag (Feld `modus` in agentkit/auftraege.py, Werte `erledigen`/`lernen`).

## Übergabe Telegram <-> PC (Entscheidung 16.10.2026)
- Telegram und PC führen dieselbe Claude-Sitzung fort.
- Pro Lern-Auftrag eine Sitzung; Sitzungs-ID in uni/data/sitzungen/<auftrag-id>.json (nicht im Repo).
- Telegram -> PC: Jan schreibt `/pc`, Bot schickt den Befehl `cd ~/agenten/uni && claude --resume <sitzungs-id>`.
- PC -> Telegram: Jan beendet den PC-Chat und schreibt `/weiter`.
- Sperre: Solange die Sitzung am PC liegt, schreibt der Bot nicht hinein und meldet das.
- Absicherung: Nach jeder Runde schreibt der Agent uni/protokolle/<auftrag-id>-lernstand.md (durchgenommen, gut gekonnt, wo es hakte, nächster Schritt). Lässt sich eine Sitzung nicht fortsetzen, startet er neu mit diesem Lernstand.
- Beide Seiten sollen im Ordner uni/ laufen, damit dieselben Regeln (CLAUDE.md, Rechte) gelten.
- Test 16.10. (Claude Code 2.1.301): Sitzung mit `claude -p --output-format json` gestartet (liefert `session_id`), mit `claude -p --resume <id>` fortgesetzt: Sie erinnerte sich korrekt. Klappte sogar aus einem anderen Ordner. Die Sitzung liegt als .jsonl unter ~/.claude/projects/<ordner>/. Noch nicht getestet: interaktives `claude --resume <id>` am PC (muss Jan einmal selbst ausprobieren).

## Offene Punkte
1. Erledigt 16.10.: uni.service und uni.timer eingerichtet (Jan hat es ausdrücklich angewiesen), Timer 8/13/19 Uhr, Handstart erfolgreich.
2. Gesprächskanal: agent.py setzt seit 17.10. die Sitzung fort (Auftrag mit Feld sitzung): Modus und
   Protokoll-ID vom Ursprung der Antwortkette (ursprung()), Antwort-Prompts kurz, jeder Auftrag
   speichert seine Sitzung. Nur Unit-Tests: echter Test über Telegram steht aus (auf eine neue
   Antwort des Agenten antworten; Aufträge von vor dem 17.10. haben keine Sitzung).
3. Echter Lauf Dokument-Auftrag IHS 20.10. (siehe Stand), dabei Verbrauch messen.
5. Weitere Normen von Jan: je Lieferung Verzeichnis prüfen und im Holzschutz-Prüfungsplan (json und md)
   "fehlt" und Quellen nachziehen. Kernliste des Semesters liegt vollständig vor (24.10.). Nicht in Nautos:
   WTA-Merkblätter (Transkript IHS 20.10. S. 22, Regelsanierung).
7. Lernblatt-PDF: Echttest 27.10. geklappt (Auftrag 20261027-204849-uni-827139, Antwort auf a4ca81, im Chat
   wie eine Telegram-Antwort angelegt, gleiche Sitzung): blatt_1.json gültig im ersten Anlauf, PDF 6 Seiten hing
   am Ergebnis. Verbrauch: Opus, 4 Schritte, ca. 370.000 Tokens, 1,29 USD, 82 s. Offen: derselbe Weg direkt
   über eine Telegram-Antwort, und das Blatt vom 20.10. (2026-10-20_Transkript_Nr1_Zusammenfassung.md).
4. Zu prüfen: Lauf uni-transkript in der Nacht zum 22.10. (DL 260914 sollte fertig werden, danach die
   übrigen Aufnahmen), Weiterleitung BFH-Postfach.
8. Erledigt 28.10.: uni/mail.py nutzt agentkit.mail (pruefen, anzeige, wortlaut, bauen, senden). In uni
   bleiben mail_merken, mail_holen, pruefen mit antwort_auf_uid (holt das Original aus data/mails/) und senden
   mit HNEE-Vorgaben (MAIL_NUTZER/MAIL_KENNWORT = HNEE_NUTZER/HNEE_KENNWORT, GESENDET_ORDNER = "Gesendete
   Elemente"; Einträge in .env gehen vor). Kennwort steht so nur einmal in .env. Nur Unit-Tests, der nächste
   freigegebene Entwurf ist der Echttest (Kopie in Gesendet prüfen).
9. Mail-Ablauf wie posteingang (Plan von Jan 28.10., gebaut 28.10., nur Unit-Tests und lesender Probelauf):
   mailablauf.py (ohne Netz) + agent.py (mail_entwerfen, mail_auftrag, mail_wunsch, aenderung_mit_kontext),
   gemeinsame Logik aus agentkit.mailauftrag, Postfach mailablauf.UNI (INBOX, Archive, "Gesendete Elemente",
   bis 1100 Tage zurück, Unterschrift wie in Jans gesendeten Mails).
   - Aufträge (Jan 28.10.: Claude erkennt selbst, kein Präfix): Jeder neue erledigen-Auftrag bekommt zuerst einen
     kleinen Lauf (routine, prompt_erkennen): {"mail": false} = normaler Ablauf, sonst zugleich die Suchbegriffe.
     Dann sucht Python Schriftwechsel und Stil, Claude (anspruchsvoll) schreibt Entwurf oder Rückfrage, Entwurf
     wie bisher als Wortlaut + Entwurfstext + Freigabe. Antwort auf das Ergebnis (bezug mit gespeichertem Kontext)
     = Nachtrag, ganzer Ablauf neu. Kosten: ein zusätzlicher kleiner Lauf je Auftrag.
   - Andere Läufe (Auftrag mit mehr als einer Mail, neue Mails, Material) schreiben nur einen Mail-Wunsch
     mail_<n>.json {"auftrag", "antwort_auf_uid"}; mail_wunsch macht daraus mit demselben Ablauf den Entwurf, das
     Original aus data/mails/ kommt sicher in den Kontext (m0, falls die Suche es nicht findet). Kann Claude nicht,
     bleibt die Datei liegen, Schritt mail_wuensche_nachholen holt sie im nächsten Lauf. Alte Entwürfe mit "text"
     gehen weiter direkt in die Freigabe.
   - Ändern: Entwürfe aus dem neuen Ablauf (data/mailentwuerfe.json: Freigabe-ID -> Schlüssel) mit demselben
     Kontext (data/mailauftraege/<schlüssel>/kontext.json), Regelvorschlag als Feld "regel" in Claudes JSON.
     Ältere Entwürfe (ohne Kontext, z. B. e7a60a) über den alten Weg.
   - Probelauf 28.10. lesend (Suche Boehme + Holzlamellen): 15 Mails, Böhmes Mail vom 26.10. als m1, 5
     Stilvorlagen aus dem BA-Schriftwechsel (Mär./Apr. 2026) und der Anfrage vom 21.10., Prompt ca. 16.600 Zeichen.
   - Offen: echter Test mit Jans Auftrag an Böhme (Inhalt: Zeitplanung, Termin, Exposé von Jan). Danach Log
     (Erkennung, Suchbegriffe), data/mailauftraege/<id>/kontext.json und Entwurf prüfen, erst dann freigeben.
     Den alten Entwurf 20261027-112951-uni-e7a60a (ohne Stilvorlage, offen in der Freigabe) dann ablehnen.
   - Offen: data/mailauftraege/ (Mailtexte) aufräumen, z. B. nach 30 Tagen löschen (wie posteingang Punkt 8).
10. Portal von außen (Jan): DNS bei INWX für uni.meldro.de (A 84.247.188.205, AAAA 2a02:c207:3020:9076::1; zeigte am
    04.11. auf 185.181.104.242, Jan prüft, ob er das nutzt), dann Block aus portal/data/caddy-uni.txt als root an
    /etc/caddy/Caddyfile anhängen und Caddy neu laden. Danach Aussehen im Browser ansehen.
11. Auswertung mündlicher Übungen einrichten (Jan, Terminal auf dem Server, als agent; für Claude gesperrt, 04.11.): Units aus
    portal/systemd/uni-portal-frage.{service,path} nach ~/.config/systemd/user/ kopieren, `systemctl --user daemon-reload`,
    `systemctl --user enable --now uni-portal-frage.path`. Vorher bleibt jede Auswertung auf "wartet" stehen. Danach Adresse des
    ElevenLabs-Agenten als ELEVENLABS_AGENT_URL in portal/.env, Rubrik im Portal lesen und bestätigen.
12. Exposé-Auftrag am Exposé-Weg vorbei (Vorfall 04.11., Auftrag 20261104-163834-uni-2ee98f, neue Telegram-Nachricht "Exposé überarbeiten ..." mit
    kommentierter PDF): expose.AUSLOESER verlangt "Exposé:", Antwort ohne Exposé-Start in der Kette zählt auch nicht. Der normale Lauf änderte expose.json
    trotzdem, ohne Prüfung und Bau; das Portal zeigte damit vermutlich neuen Text neben alter PDF (aus dem Code, nicht geöffnet). Antworten auf das Ergebnis dieses Auftrags laufen weiter am Exposé-Weg
    vorbei. Fassung im Chat ohne Claude-Lauf gebaut und per Meldung an Jan geschickt, alte Dateien in
    data/expose/20261102-165741-uni-ac9dcc/vorher/20261104-163834-uni-2ee98f/. Stand der Kette: 17 Kommentare (Felix 12, Henri 5), 11 [OFFEN].
    Noch offen, Jan wollte vorerst nur den Bau, nicht behoben. Vorschlag: geänderte expose.json am Laufende prüfen und bauen, egal über welchen Weg; Aufträge
    zum Exposé auch ohne "Exposé:" erkennen; kurse.kommentare_block gibt den Autor mit (agentkit.textfassung liefert ihn, er fehlt im Block,
    deshalb nannte der Lauf falsch nur Henri).
13. Exposé-Druckfassung (04.11., siehe Rückmeldung im Portal-Abschnitt): 24 Kommentare von Jan umgesetzt, kein [OFFEN] mehr, 9 Quellen, 5 Seiten mit Deckblatt, Protokoll
    Nachtrag 5 mit allen Stellen. Der Exposé-Weg mit [OFFEN] ist damit nicht geändert: Druckreif stand nur im Auftragstext. MiCROTEC von Hand als Quelle
    (art produkt, ungeprueft) in recherche/geprueft.json eingetragen, sonst hätte literatur_pruefen abgelehnt; Seite im Chat gelesen, nennt weder Eigenfrequenz noch
    "rechtssicher", Satz deshalb angepasst. Noch offen bei Jan: Felix' Matrikelnummer (XXXXXXXX auf dem Deckblatt), Laser-Satz, "Hierfür" vor Technikum, "die diese Abstände
    einhalten muss" gegen "Kappen nicht Teil des Prototyps". Änderungen daran lassen sich ohne Claude-Lauf in expose.json machen und bauen.
    Schwäche: Fortgesetzte Exposé-Sitzungen sind teuer (10,38 USD für diese kleine Überarbeitung). Vorschlag: Überarbeitungen in neuer Sitzung mit expose.json statt --resume.

- Kurzrecherche statt Recherche-Pipeline (03.11., Henris Frage Kamera oder RealSense, Auftrag
  20261103-104356-uni-49cf67): normaler Auftrag mit Verweis auf die vorhandene Exposé-Recherche, höchstens 5
  Websuchen. 23 Schritte Opus, 0,88 USD, 3,5 min, ca. 600.000 Tokens (vor allem Cache). Antwort als PDF über
  eine Antwort auf den Auftrag: 3 Schritte, aber 1,06 USD, weil die fortgesetzte Sitzung ihren Verlauf neu lädt.
  Lernblatt-Kopf passt nur für Vorlesungen ("Vorlesung vom", Legende [unsicher] = Transkript), fest im
  Renderer (zusammenfassung.py). Jan: Blatt bleibt so, kein Änderungswunsch an den Renderer.

## Gelernte Regeln
- Gruppenarbeiten und Gruppenwahlen (Jan, 17.10.2026): Jan bildet Gruppen mit seinen Freunden. Erste Wahl: Henri von Mulert, Julius von Boehmer, Lennart Blümel; wenn noch Platz ist: Felix Frankowiak. Melde früh, dass eine Gruppenwahl offen ist, nenne die Belegung (aus uebersicht.md bzw. aufgaben.md), empfiehl eine Gruppe mit genug freien Plätzen für alle und erinnere Jan, sich mit ihnen abzusprechen. Trage Jan nie selbst ein.
- Aufnahmen (Jan, 20.10.2026): Jan nimmt Vorlesungen auch auf, wenn der Kurs es verbietet. Weise ihn nicht auf Aufnahmeverbote hin.
- KI-Richtlinie (Jan, 04.11.2026): Jan hat die KI-Richtlinie der HNEE für sich eingeordnet. Weise ihn nicht darauf hin und frage nicht danach.
- Prüfungstermine (Jan, 04.11.2026): Jan ist für Holzschutz angemeldet, Termin irgendwann im Januar. Dränge nicht wegen Datum oder Zeitplan.
  Gilt nicht mehr für die Prüfungsphase (Jan 27.12.2026, Board-Auftrag): Fristen stehen im Plan, und am Entscheidungstag erinnert uni Jan einmal.
- Lerntexte (Jan, 28.12.2026): Erst die Grundlage eines Themas verständlich machen und zeigen, wofür es zählt, dann Karten. Es heißt, was es ist: keine
  Magazin-Titel (Anlass „Die stumme Halle“: „mega cringe“), keine Floskeln, kein Lob, keine Ausrufe, keine Vermenschlichung. Echte Fälle und Zahlen mit Quelle.
- 22.12.2026: Jans Mails enden mit ‚Beste Grüße‘, auch an Empfänger in der Schweiz. Den Gruß nicht an den Stil des Empfängers anpassen. (Anlass: Mail an Prof. Jack (BFH): Jan hat ‚Freundliche Grüsse‘ durch ‚Beste Grüße‘ ersetzt (21.12.2026))
