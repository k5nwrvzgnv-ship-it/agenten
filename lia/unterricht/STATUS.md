# Status: Agent unterricht (Lias Instanz)

## Zweck
Material auf Zuruf für Lia (docs/lia-architektur.md, Schritt 1): Lia tippt in ihrer Zentrale „Neues Material“
oder legt es in der Web-App an, beschreibt ihren Wunsch und bekommt ein Arbeitsblatt (docx), Folien (pptx), eine
Arbeitsmappe (xlsx, z. B. Notentabelle), einen Reihenentwurf, einen Stundenentwurf (mit Arbeitsblatt) oder eine
Lernerfolgskontrolle mit Erwartungshorizont in ihrem Stil mit Begleittext, auf Wunsch mit Varianten in einem Lauf.
Woche und Frage sind noch Platzhalter („kommt bald“, ohne Claude).

## Aus der Untersuchung 11/2026 (16.11.2026, Hauptordner-Chat mit Jans Okay)
- Lias Telegram-Menü legt nur noch portal-material an: "Meine Woche" und "Frage stellen" sind entfernt, jeder Text
  ist ein Materialwunsch und geht ohne Rückfrage los. Der Agent antwortet auf alte Aufträge anderer Art mit einem
  ehrlichen Satz statt "kommt bald". Wirkt in Telegram erst nach dem Neustart von lia-zentrale.
- Schreibschutz für Claude gilt jetzt auch für skills/, leitfaden.md und data/vorlagen/.

## Stand (30.10.2026)
- Board „Desktop“ (shared/webapp/board-plan.md 1 bis 7, 30.10.): gebaut, mit Tests und je einem echten Probelauf
  geprüft (Jans Okay 30.10., direkt mit material.bearbeiten, Lia bekam nichts; Skript im Chat-Scratchpad):
  - Reihenentwurf Straftheorien Kl. 8: 1 docx, 4 Seiten, 2 Läufe, 2,15 USD, 540k Tokens, 5:22 min. Reihenfrage als
    Vorschlag gekennzeichnet, Positionen-Tabelle, Lerngruppe, Fall ohne Gewalt (ersetzte Lias Fälle), Stunden,
    Merksätze mit Testfall; meldet Unsicherheit zu von Liszt. Ordner data/arbeit/20261030-233001-unterricht-a0be01/.
  - LEK Straftheorien: LEK (3 S.) + Erwartungshorizont (3 S., Tabelle Aufgabe/Erwartung/Punkte, 26 P.), 2 Läufe,
    1,91 USD, 657k Tokens, 3:26 min. Schwäche: Anwendungsfall mit Schubsen und Krankenhaus (gegen Regel
    „keine Gewalt“). Ordner ...-a0be02/.
  - Varianten einfach, Hilfekarten, Level zum Blatt vom 23.10.: 6 docx (Original unverändert, Niveau 2 = Original),
    2 Läufe, 1,73 USD, 447k Tokens, 3:35 min (sonst 5 Läufe zu je ca. 1 USD). Schwächen: alle Fassungen außer
    den Hilfekarten 2 Seiten statt 1, Begleittext einmal in Sie-Form. Ordner ...-a0be03/.
  - Nachbesserung mit eigener Fassung (Word mit 3 Kommentaren und einer Textänderung, von Claude im Chat als
    Ersatz für Lia geschrieben): alles umgesetzt, Kommentare entfernt, Rückfrage zum Strafmaß; 2 Läufe,
    1,04 USD, 326k Tokens, 57 s. Ordner ...-a0be04/.
  - Zusammen 6,83 USD Kontingent. Für alle: Dateinamen beginnen mit „Arbeitsblatt“ auch bei Reihenentwurf und LEK,
    Kopf mit Name/Datum (Renderer-Bedarf), Begleittexte länger als 2–4 Sätze. Jan und Lia haben die Dateien
    noch nicht angesehen.
  Inhalt:
  - Reihen in lia/instanz/reihen.toml (eine Datei für Web-App und Agenten, siehe Ablauf). Eingetragen: Ethik 8
    Straftheorien (laufend, agenten examen), Darstellendes Spiel Kurs 12 „Der nackte Wahnsinn“ (agenten
    theater), Kurs 11 2026/27 (laufend, noch ohne Einheiten), Archiv 2025/26: Klasse 7 (5 Reihen) und Kurs 11
    (6 Einheiten aus Lias Ordnern). Stunden: noch keine eingetragen.
  - Arten Reihenentwurf und Lernerfolgskontrolle (Erwartungshorizont immer als eigene Datei, Jan 30.10.),
    Varianten einfach, Hilfekarten, Level (Niveau 1–3) in einem Lauf; Türkisch entfällt (Jan 30.10.).
  - Nachbesserung auf Grundlage von Lias eigener Fassung mit Word-Kommentaren.
  - Eigene Formatvorlage aus data/vorlagen/ (liegt noch keine).
- Reihenkontext (23.10., Schritt 1 aus der Auswertung): reihen.toml wird gelesen und jedem Material-Lauf
  mitgegeben. Eingetragen nach Lias Angaben (23.10.): Ethik Klasse 8, Lerngruppe, frühere Reihen aus Kl. 7/8,
  behandelte Philosoph*innen, nächste Reihe Straftheorien (Reihenfrage noch offen). Merksätze fehlen noch.
  Noch kein echter Lauf mit Reihen.
- Lias Material als Nachschlagewerk (23.10., Stufe A): wissen.py legt Textfassungen in data/wissen/text/ an und
  schreibt data/wissen/katalog.md (211 Dateien, 21.760 Zeichen, ca. 6k Tokens; gekürzt 23.10. von 40.400: Ordner
  einmal je Reihe, Anfang 60 Zeichen, Türkisch/Feedback/Bewertung nur als Dateinamen). Jeder Material-Lauf bekommt den Katalog und liest
  höchstens drei passende Beispiele mit Read.
- Echter Lauf mit Reihen und Katalog (23.10., direkt mit material.bearbeiten, Lia bekam nichts):
  „Arbeitsblatt 8. Klasse, Einstieg Reihe Strafe, Vergeltung oder Besserung, Fallbeispiel, 45 min“, Opus:
  2 Läufe, 89 s, 304.176 Tokens, umgerechnet 1,06 USD (erster Lauf ohne Katalog: 0,61 USD). Claude las
  Reihe_Strafe (Lias Planung), AB_1 Strafe (nur Kopf) und AB_1 Helfen als Vorbild. Ergebnis 2 Seiten: BBB-Merksatz,
  Fall Tim, zwei Meinungen, Zuordnungstabelle, Aufgaben mit Satzanfängen und Hilfen, Zusatzaufgabe; kurze Sätze,
  Partnerarbeit, Medienwechsel-Tipp und „Reihenfrage noch offen“ aus dem Reihenkontext übernommen; Belege
  (Kant, von Liszt) im Begleittext. Schwächen: Begleittext zu lang (7 Sätze statt 2–4). Ordner:
  data/arbeit/20261023-195619-unterricht-test02/. Jan und Lia haben das Blatt noch nicht angesehen.
  Mehrkosten real eher 0,30–0,45 USD je Auftrag (mit dem langen Katalog). Katalog danach gekürzt (siehe oben);
  die Wirkung auf die Kosten ist noch nicht in einem echten Lauf gemessen.
- Material läuft (Code fertig, Tests grün, Dienst eingerichtet). Noch kein Auftrag von Lia über Telegram.
- Echter Lauf 22.10. (direkt mit material.bearbeiten, ohne Warteschlange, damit Lia nichts bekam):
  „Arbeitsblatt kategorischer Imperativ, Klasse 10, 45 min“ mit Opus: 2 Claude-Läufe, 90 s, 129.430 Tokens,
  umgerechnet 0,61 USD (Pro-Abo, also nur Kontingent). Beschreibung gleich gültig; in der Kontrolle sah Claude
  den Überlauf auf eine 4. Seite und kürzte, Python baute neu (3 Seiten: Merksatz, Text, Fälle, 5 Aufgaben mit
  Satzanfängen und Hilfen, Tabelle quer). Inhalt fachlich ordentlich, Jan hat die Datei noch nicht angesehen:
  data/arbeit/20261022-231000-unterricht-a1b2c3/.
- Folien sind nur mit Tests geprüft, noch nicht im echten Lauf.
- Arbeitsmappe (Excel) freigeschaltet 30.10.: Skill Version 2 (Art wählen, nur leere Vorlagen ohne Schülerdaten),
  FORMAT-Abschnitt Arbeitsmappe im Prompt, Kontrolle mit Vorschau (Calc) und Hinweis auf die Probe-Zeilen des
  Renderers (Python rechnet die Formeln an Beispielwerten nach). Erster echter Lauf 30.10. (Auftrag von Jan in
  Lias Namen angelegt, Lia wollte die Tabelle ohne neuen Auftrag): Notentabelle Ethik, 35 Zeilen, Note 1–5 und LEK
  0–15, Endnote 2/3 Schnitt + 1/3 LEK, ohne LEK der Schnitt; eine Seite. 2 Läufe, 0,77 USD, 179.883 Tokens.
  Über Lias Zentrale zugestellt. Begleittext mit 6 Sätzen länger als die 2–4 vorgegebenen.
  Ordner: data/arbeit/20261030-123903-unterricht-ef0a90/. Excel selbst (statt Calc) noch nicht geprüft.
- Angehängte Dateien (22.10.): Lias Zentrale nimmt Dateien und Fotos an, sie kommen im Feld dateien mit.
  Aufbereitung mit echtem LibreOffice geprüft, ein echter Claude-Lauf mit Anhang fehlt noch.

## Ablauf (material.py)
1. Prompt = Lias Wunsch + Art des Auftrags (Reihenentwurf, Lernerfolgskontrolle, Varianten; aus dem Text) +
   Reihen (lia/instanz/reihen.toml) + Anhänge + Katalog (data/wissen/katalog.md) +
   Leitfaden (leitfaden.md) + skills/einzelmaterial/SKILL.md + Abschnitte Allgemein/Arbeitsblatt/Folien/Arbeitsmappe aus
   shared/renderer/FORMAT.md (zur Laufzeit gelesen, bleibt aktuell). Claude schreibt mit Write
   data/arbeit/<auftrag>/beschreibung.json, weitere Dateien desselben Ergebnisses als beschreibung-<name>.json
   (erwartungshorizont, einfach, hilfekarten, niveau-1 bis -3; höchstens 6 Dateien, mehr baut Python nicht).
2. Python baut alle mit renderer.bauen (Profil profil.toml, Vorlage aus data/vorlagen/, falls da). Fehler (Datei
   fehlt, kein JSON, falsche art, BeschreibungUngueltig) gehen gesammelt je Datei in derselben Sitzung an Claude
   zurück, höchstens 3 Korrekturen. Dateiname „Arbeitsblatt Titel (Niveau 1).docx“, bei Reihenentwurf und LEK
  „Lernerfolgskontrolle Titel (Erwartungshorizont).docx“ (Art aus dem Wunsch, bei Nachbesserungen aus den
  Dateinamen des alten Ergebnisses).
3. Kontrolle: Claude sieht Kontrolltext (je Datei ein Abschnitt) und alle Vorschau-PNGs. Hat eine Variante mehr
   Seiten als die Hauptdatei (Erwartungshorizont ausgenommen), steht das als „Zu lang“ im Kontrollprompt. Ändert Claude die Beschreibung, baut Python neu
   (eine Kontrollrunde, die neue Vorschau sieht Claude nicht mehr).
4. Claudes letzte Antwort ist der Begleittext, die Dateien (Hauptdatei zuerst) gehen über
   auftraege.abschliessen(..., dateien=).
- Stundenentwurf (Jan 14.12.2026, Skill Version 5): Text beginnt mit „Stundenentwurf:“. Hauptdatei = Entwurf für
  Lia (Ziel, Verlaufsplan mit Minuten, Tafelbild, Erwartungshorizont, Differenzierung, Reserve, Worauf achten),
  dazu beschreibung-arbeitsblatt.json („Arbeitsblatt <Titel>.docx“, Varianten als arbeitsblatt-einfach usw.),
  Folien nur bei Bedarf. Medien nur, wenn belegt, sonst „Fehlt noch“. Stunde über ort (Stunden-id) wählen,
  Lias Planung steht in den Notizen der Reihe. Web-App kennt die Art noch nicht (Haupt-STATUS Punkt 49), über
  Telegram geht sie schon (Text mit „Stundenentwurf:“ beginnen).
- Erster echter Stundenentwurf (14.12.2026): Kant-Stunde 15.12., Probelauf direkt mit material.bearbeiten (2 Läufe,
  3,77 USD), Ordner data/arbeit/20261214-160500-unterricht-st1512/ (Entwurf 7 S., Arbeitsblatt 4 normal und einfach,
  13 Folien). Auf Jans Okay als Auftrag 20261214-160838-unterricht-2c9bd7 (quelle jan) an Lia, Zentrale hat gesendet.
  Schwächen: Spalte Zeit im Verlaufsplan zu breit, Entwurf länger als „knapp“. Der von Hand geschriebene
  Begleittext war der Sprachprüfung der Zentrale zu lang (770 statt 600 Zeichen, Satz mit 20 Wörtern).
- Anhänge müssen unter lia/unterricht liegen (anhaenge_vorbereiten rechnet relativ), sonst ValueError; für
  Probeläufe vorher nach data/eingang/<id>/ kopieren.
- Arten (Schnittstelle Web-App): Text beginnt mit „Reihenentwurf:“ bzw. „Lernerfolgskontrolle:“; beide werden
  als Arbeitsblatt gebaut (Kopf mit Name/Datum, Bedarf renderer: Art ohne Namensfeld). Zeile „Varianten: …“ oder
  „Auch als: …“ (einfach, Hilfekarten, Level; Unbekanntes setzt Claude sinnvoll um). Varianten zu fertigem
  Material: Auftrag mit bezug (und sitzung) wie eine Nachbesserung, Claude schreibt nur die neuen Dateien.
- Eigene Fassung (board-plan.md 6): Der Feedback-Dienst hängt Lias hochgeladene Fassung an die Nachbesserung
  (dateien). Sie ist dann die Grundlage; Textfassung, Seitenbilder und Word-Kommentare (agentkit.textfassung,
  mit kommentierter Stelle) stehen im Prompt, auch beim Fortsetzen der Sitzung.
- Formatvorlage (formatvorlage.py, board-plan.md 7): .dotx/.docx für Arbeitsblätter, .potx/.pptx für Folien in
  data/vorlagen/, die neueste gilt (Hinweis im Log nennt die anderen). Für Reihenentwurf und LEK (auch
  Erwartungshorizont) gehen data/vorlagen/reihenentwurf/ bzw. lernerfolgskontrolle/ vor (Jan 30.10.: Lia soll
  Vorlagen später selbst in der Web-App hochladen, Bedarf in Punkt 24). Die Name/Datum-Tabelle bleibt auch mit
  Vorlage (Renderer-Bedarf); .dotx/.potx wandelt der Renderer nach
  data/vorlagen/umgewandelt/ um. Kaputte Vorlage: ohne sie bauen, Jan bekommt eine Meldung.
- Nachbesserungen (30.10., aus Lias Feedback, Auftrag mit bezug und sitzung, quelle wie das Original): Python
  kopiert alle Beschreibungen aus data/arbeit/<bezug>/ in den neuen Arbeitsordner. Mit sitzung setzt Claude die alte
  Sitzung fort (kurzer Prompt: Rückmeldung, Pfad der Kopie, nur ändern, was Lia will); ohne sitzung oder wenn das
  Fortsetzen scheitert ein neuer Lauf mit vollem Startprompt und Abschnitt „Lias bisheriges Material“. Danach
  Bauen und Kontrolle wie oben. Bleibt die Beschreibung unverändert (Lia hat nur gefragt), bekommt Lia nur den
  Text, ohne Datei. Fehlt die alte Beschreibung: MaterialFehler, Jan bekommt eine Meldung. Kein Kostenlimit
  (Jan 30.10.: Lias Nachbesserungen ohne Grenzen). Nur mit Tests geprüft, noch kein echter Lauf.
- Anhänge (Vorlage für genau diesen Auftrag, Jan 22.10.): anhaenge_vorbereiten legt für pdf/docx/pptx neben die
  Datei eine Textfassung (<datei>.txt, agentkit.textfassung, pypdf) und Seitenbilder (<datei>-seiten/, über
  renderer.vorschau, auch für Scans; höchstens 8 je Datei im Prompt). Grund: Claudes Read öffnet PDFs auf dem
  Server nicht (kein poppler). Bilder öffnet Claude direkt, andere Formate versucht Claude mit Read.
- Reihenkontext (reihen.py): lia/instanz/reihen.toml liest seit 03.11.2026 nur agentkit.struktur (Strukturplan
  docs/struktur-pflege-plan.md, Bauschritt 2; Format, Prüfung, altes und neues Format im Kopf von
  shared/agentkit/struktur.py). reihen.laden(config.SHARED_DIR) gibt die Struktur, bei kaputter Datei (auch
  lerngruppen.toml) StrukturFehler: das Material läuft ohne Reihen, Jan bekommt eine Meldung. Laufend im Prompt
  sind stand geplant und laufend (voll, mit Stunden aus reihe["stunden"], nr gezählt; „Probe“ bei agenten
  theater); abgeschlossene und archivierte (auch geerbt von der Klasse) nur als kurze Liste. Gewählte Reihe
  (reihen.wahl): Feld ort des Auftrags über s.ort (Stunden- oder Reihen-id), sonst Feld reihe; ort auf Klasse,
  Fach oder unbekannt -> Feld reihe. Die gewählte Reihe steht zuerst und markiert, eine Stunde aus ort als Zeile
  „- Lia hat den Auftrag zugeordnet: Stunde n: Thema (Marke)“ darunter; ohne ort liest Claude die Stunde wie
  bisher aus „Stunde n: …“ im Text. Sonst nimmt Claude die passende und nennt seine Annahme im Begleittext.
  Prompt für die echte Datei vor und nach der Umstellung gleich (03.11. verglichen: ohne Wahl und mit jeder der
  14 Reihen als Wahl, 15 von 15 byte-gleich). Regel 22 in tests/test_reihen.py: altes Format (eingefrorene
  Kopie shared/agentkit/tests/daten/reihen_alt.toml) und dieselben Reihen im neuen Format
  (tests/daten/reihen_neu.toml) ergeben denselben Prompt, auch mit ort = Stunden-id.
  Nach der Migration (Bauschritt 3) ändert sich der Prompt absichtlich: Titel „Straftheorien“ ohne „(in
  Planung)“, und der Block „### Darstellendes Spiel, Kurs 11“ (Platzhalter-Reihe) fällt weg, wenn Kurs 11 eine
  Klasse ohne Reihe wird. reihen.toml ist für Claude schreibgeschützt (*.toml in claude_lauf.GESCHUETZT).
  lia/unterricht/reihen.toml ist ein Symlink darauf, nur für ältere Leser (löschen, sobald keiner mehr den alten
  Pfad liest).
- Opus (art="anspruchsvoll"), Zeitbudget 18 min für neue Läufe, Dienst-Timeout 25 min.
- Fehler: Lia bekommt „nicht erstellen, Jan ist informiert“ (ihre Zentrale zeigt bei fehlgeschlagen
  ohnehin ihren eigenen Text), Jan eine Meldung in seiner Zentrale (jan_melden, Jans shared/meldungen).
  Kontingent erschöpft: ebenso, mit Uhrzeit im Ergebnis. Unerwartete Fehler: dasselbe, der Dienst läuft weiter.
- Dateiname aus art und titel (Arbeitsblatt <Titel>.docx), am Wortende auf 60 Zeichen gekürzt.

## Aufbau
- Instanz: AGENTKIT_INSTANZ=/home/agent/agenten/lia/instanz (Warteschlangen, Regeln, .env dort)
- Code: agent.py (Verteilung nach quelle, Fehler, Meldung an Jan), material.py (Ablauf, ohne Netz testbar),
  reihen.py (Reihenkontext über agentkit.struktur, gewählte Reihe/Stunde, Prompt-Abschnitt), formatvorlage.py (Lias Vorlage wählen), wissen.py (Textfassungen, Katalog, Prompt-Abschnitt),
  leitfaden.py (Leitfaden-Entwurf per Claude, freigegebenen Leitfaden laden, Prompt-Abschnitt). leitfaden.md ist
  für Claude noch nicht schreibgeschützt (Bedarf in Haupt-STATUS)
- Wissen: data/wissen/eingang/ (Lias Dateien), text/ (Textfassungen), katalog.md, alles nicht im Repo.
  Nach neuen Dateien von Hand: .venv/bin/python wissen.py (liest nur Neues, entfernt Textfassungen gelöschter
  Quellen; ca. 2 min beim ersten Mal). Neue Dateien vorher auf Schülerdaten prüfen.
- Skill: skills/einzelmaterial/SKILL.md (Version 4: Art wählen, Reihenentwurf, Lernerfolgskontrolle, Varianten,
  Qualitätskriterien). Version steht in material.py.
- Profil: profil.toml (Kopie von shared/renderer/beispiele/profil-lia-stil.toml, Ethik, Frau Pohlmann)
- .venv: Pakete aus requirements.txt (Versionen wie shared/renderer), agentkit und renderer per agentkit.pth
- Dienst: lia-unterricht.service (oneshot, Vorlage systemd/, MemoryMax 1500M), gestartet von Lias Zentrale.
  Nach Änderung: Vorlage nach ~/.config/systemd/user/ kopieren, systemctl --user daemon-reload.
- Laufzeitdaten: data/arbeit/<auftrag>/ (Beschreibung, Datei, Vorschau), Logs: logs/ (beide nicht im Repo)
- Kosten je Auftrag: logs/ (Zeile „fertig: ... USD, Tokens“) und shared/verbrauch/ (instanz lia).

## Entscheidungen (Jan, 22.10.2026)
- Der Agent löst den Platzhalter unterricht ab (Weg material), kein eigener Agent; portal_logik bleibt unverändert.
- Fach Ethik, Lehrkraft Frau Pohlmann. Modell Opus.
- Formate docx und pptx, keine PDF-Ausgabe an Lia (Renderer-Entscheidung).

## Umsetzung der Auswertung (lia/auswertung, 23.10.2026, Rangliste UNGEPRÜFT)
Reihenfolge mit Jan abgestimmt, je Schritt erst nach seinem Okay:
Wissen aus Lias Dokumenten (Jan 23.10., Budget einmalig ca. 10–15 USD Kontingent):
A. Katalog und Nachschlagen: gebaut und im echten Lauf geprüft 23.10. (Claude las drei passende Dateien).
B. Leitfaden „So unterrichtet Lia“ (leitfaden.py): Entwurf erzeugt 23.10. in data/wissen/leitfaden-entwurf.md
   (780 Wörter, 6 Abschnitte, jede Regel mit Quelle) aus 28 Quellen, ein Opus-Lauf: 3,16 USD, 2,73 Mio. Tokens
   (meist Cache-Lesen). Claude meldete: Quellen dünn zu Klasse 8 und zu Methoden, die nicht funktionieren; bei Strafe
   kommt erst Kant, dann von Liszt (Lia 24.10., in reihen.toml). Von Jan freigegeben 23.10., liegt als
   leitfaden.md im Repo und geht in jeden Material-Lauf (nach dem Katalog, vor dem Skill). Noch kein echter Lauf
   damit. Verbraucht für A, B, B2 und C1 bisher ca. 7 USD.
B2. Entwicklungsverlauf (verlauf.py, Jan 23.10., Lia einverstanden): data/wissen/entwicklung.md (nicht im Repo, eine
   Auswertung über Lia, gehört zuerst ihr). Ein Opus-Lauf aus 16 Quellen (6 Entwürfe, 7 Rückmeldungen, Notizen,
   Kriterien): 1,82 USD, 664.918 Tokens. Inhalt: Zeitleiste, 12 Kriterien x 6 Entwürfe (–/o/+ mit Beleg), Kritik
   und was daraus wurde, Richtung je Kriterium, Vermutung (ausdrücklich keine Prognose), Folgen für den Agenten,
   Grenzen. Unsicher: Datum UB 5 (Kopf 18.05.2026, vermutlich Sept. 2026), Kurzentwurf ohne Datum, einige
   Rückmeldungen nur über den Dateinamen zugeordnet. Die Datei selbst geht nicht in die Läufe. Ihre „Folgen für
   den Agenten“ 2–5 hat Jan am 23.10. als Abschnitt 7 in leitfaden.md übernommen; Punkt 1 nicht (nannte noch
   Helfen als laufende Reihe). Belege mit Werk und Stelle gehören in den Begleittext, nicht aufs Blatt
   (Regelvorschlag 3, von Lia freigegeben 24.10.).
C. Beispielsammlung (beispiele.py), Teil 1 erledigt 23.10.: Vorschlag data/wissen/beispiele-vorschlag.md (ein
   Opus-Lauf, 24 Blätter gelesen, 0,86 USD): je Materialtyp 1–2 Musterblätter mit Warum gut / Nachahmen / Schwäche,
   Schwerpunkt Klasse 8 Helfen (AB_4, BBB_AB, AB_5.1/5.2, Sicherungszettel A/B, Erörterung leicht/mittel/schwer,
   Präsentation_5, EH der LEK Lügen). Fehlt ganz: DS, Reihe Strafe, Sprachbildungs-Rubrik, Aufgabe zu Grenzen einer
   Position, EH zur Erörterungs-LEK, Belege auf Blättern. Stellenangaben im Vorschlag sind Claudes eigene Kenntnis,
   ungeprüft. Auswahl durch Lia 24./25.10. (Blatt für Blatt), übernommen: AB_4 (ab_text_position),
   AB_2 (ab_text_position, Muster für den Aufbau: erst Alltagsfall, dann die Regel daraus ableiten),
   BBB_AB mit Lösungen und AB_6_Erörterung (argumentieren),
   AB_5.1/5.2 und AB_3.1 (fallbeispiel; AB_3.2 nicht, Ergebnis nach Singer nicht eindeutig),
   Sicherungszettel A/B (bausteine; Lia: gut sind Farben, Satzanfänge, klare Operatoren, möglichst kurz).
   Erwartungshorizont UB_5 kein Muster (Lia: unwichtig; Erwartungshorizont nur für UBs, im Leitfaden geändert).
   AB_5.1 vs. 5.2 auch als Muster für differenzierung (Zuteilung der Position nach Schwierigkeit).
   Erörterung leicht/mittel/schwer (differenzierung; Abbau der Hilfen, nicht die mittlere Stufe nachahmen).
   Präsentation_5 und Präsentation_6 (folien). LEK Klasse 8 Erörterung vom 13.10. (lek). LEK Lügen mit
   Erwartungshorizont kein Muster (Lia 25.10.: auch bei LEKs kein Erwartungshorizont; seit Jan 30.10.
   doch: zu jeder LEK ein Erwartungshorizont als eigene Datei). Auswahl abgeschlossen 25.10.
   Teil 2: gewählte Blätter ins Renderer-JSON übertragen (Claude, gegen
   das Original geprüft) und als skills/einzelmaterial/beispiele/ ablegen, ca. 0,40–0,60 USD je Blatt.
D. Prüfsatz aus Lias echten Stunden (Reihenplanung + Stundenthema -> Blatt, blind gegen ihr echtes Blatt),
   ca. 0,60 USD je Aufgabe; misst, ob A–C helfen.
1. Reihenkontext: gebaut und gefüllt 23.10. Strafe: erst Kant, dann von Liszt (Lia 24.10.). Merksätze der Reihe Helfen
   eingetragen (24.10.). Offen: Reihenfrage und Merksätze zu Straftheorien (Lia sucht noch, 24.10.).
   Lias Planung Reihe_Strafe.docx enthält Kandidaten („Sollen Gefängnisse Täter:innen bestrafen oder bessern?“,
   Kant vs. von Liszt); erst nach Lias Bestätigung in reihen.toml.
2. Regelvorschläge (lia/auswertung/STATUS.md, „Regelvorschläge“): 23.10. Jan vorgelegt. Eingetragen: 1, 2 (ohne
   „nicht wieder vorschlagen“). Eingetragen 24.10.: 3–10 (Lia). Offen: 11 (Bewertung, gehört nicht zu unterricht). Freigegebene in „Gelernte Regeln“ (gehen über claude_lauf in jeden Lauf). Für Material wichtig: 3, 4, 5, 6, 9, 10; für
   Fragen: 1, 2, 7, 8; 11 (Bewertung) gehört nicht hierher.
3. „Frage stellen“ als Fachfragen mit Belegpflicht (eigener Ablauf und Skill, Reihenkontext mit).
4. Änderungswünsche: gebaut 30.10. über die Nachbesserung aus Lias Feedback (siehe Ablauf).
5. Profil für Darstellendes Spiel (zweites Profil, Wahl über die Reihe).
Weitere Wünsche von Lia (23.10.), noch nicht umgesetzt:
- Vorgaben ihrer Seminarleitung, was eine gute Reihenfrage ausmacht, und Schulvorgaben (schulinternes
  Curriculum/RLP): Lia schickt sie, sie sollen dem Agenten beigegeben werden (Fragen, Auswahl).
- Lias Dokumente aus dem Referendariat (23.10.): Sammelstelle data/wissen/eingang/ (nicht im Repo, nur für agent
  lesbar). Dort bisher: Fachseminar_Ethik_Notizen.pages mit Textfassung (.pages.txt, Sitzungen 09.09.2025 bis
  21.04.2026: Reihenplanung, Problemfragen, Entwürfe, Methoden; aus der Pages-Datei grob entpackt, Tabellen und
  Bilder fehlen) und Kriterien_gute_Unterrichtseinheit.txt (aus Jans Screenshot). Dazu per scp (23.10.):
  Ethik/ (7. Klasse: Reihen Lügen, Gerechtigkeit, Freundschaft + Operatoren, Glück, Tierethik; 8. Klasse:
  Helfen Fremde/Familie, Anfang Reihe Strafe; Operatorentraining Jg. 7; Einzelnes) und UBs+Feedback/
  (Feedbacks der Seminarleitungen, Aristoteles Nikomachische Ethik als PDF mit Text, Entwürfe UE 1–3, UB 4, UB 5
  und Kurzentwurf 7.15 nur als anonymisierte Textfassungen *.anonym.txt; nachgeschärft 23.10., nachdem der
  Leitfaden-Lauf Reste meldete: von der PDF-Umwandlung zerlegte Vornamen (Fa0ma, FaDma, Motomaj, Zenep),
  Seminarleitung und Schule ersetzt). Lehrkräfte und Schulname stehen weiter in Lias Material und Notizen
  (z. B. Folienkopf, LEK-Kopf); Schülerdaten wurden bei der letzten Suche keine mehr gefunden. Aufgeräumt nach Jans Auftrag:
  Schülerdaten gelöscht (Einzelbewertungen, Noten-, Mitarbeits-, Materiallisten, Sitzpläne, Gruppenlisten,
  Original-Entwürfe mit Lerngruppenanalyse), dazu die Zip-Kopie, Vorfassungen, Sperrdateien und PDFs, deren Text zu
  mind. 85 % einer docx/pptx gleichen Namens entspricht (docx/pptx behalten). Stand: 211 lesbare Dateien. Vornamen in
  Fallbeispielen (z. B. Yagmur, Berat) sind geblieben. Noch offen und erst nach Jans Okay: Wie der Agent das
  Wissen nutzt (auswählen, kürzen, in den Prompt oder als Dateien zum Lesen). Schülerdaten gehören nicht hierher.
- Quellen: Lia möchte Dokumente als Quellen hinzufügen. Bei der Wahl zweier gegensätzlicher Positionen soll die
  Quellenlage zählen: als Gelernte Regel eingetragen (23.10.). Ablage bis auf Weiteres über Jan (Chat lädt hoch):
  Vorgaben nach data/wissen/eingang/Vorgaben/ (Katalog-Art „Vorgabe (RLP/Curriculum)“), Quellen nach
  eingang/Quellen/ (Art „Quelle“), danach `.venv/bin/python wissen.py`. Liegt dort: RLP_Ethik_Sek_I.pdf
  (Teil C Ethik 7–10, 25.10.); Quellen/Strafe/: Schulbuch Leben leben 2 (Klett), S. 160 Schuld und
  S. 161 Strafzwecke, Fall Freibad (von Claude aus Lias Fotos abgeschrieben, 25.10.; Erscheinungsjahr fehlt).
  Bilder liest der Agent nicht: Scans hier im Chat abschreiben lassen. Seit 25.10. in eingang/Seminar/: zwei Beispiele des
  Fachseminars (Reihenplanung Klasse 8 „Geschlecht – angeboren oder anerzogen?“, Material „Dürfen wir Tiere
  essen?“), von Claude aus Scans abgeschrieben (.txt), Originale in lia/examen/data/vorgaben/seminar/.
  Noch erwartet: ausdrückliche Kriterien des Seminars zur Reihenfrage, schulinternes Curriculum.
6. Optional: Blindvergleich mit lia/auswertung/data/ergebnis/pruefsatz.json (P01–P17, ~10 USD Kontingent).

## Offene Punkte
1. Handtest: Lia tippt „Neues Material“ und schickt einen Wunsch, einmal Arbeitsblatt, einmal Folien.
2. Nachbesserungen sind gebaut (30.10., siehe Ablauf). Offen: echter Handtest (Lia gibt Feedback zu einem
   Ergebnis, z. B. „mach Aufgabe 3 leichter“). Regeln aus Lias Feedback landen mit „(Feedback <id>)“ in „Gelernte
   Regeln“ hier oder in lia/instanz/regeln.md; Wünsche an den Agenten unter „Wünsche aus Feedback“.
   Optional: abschliessen(..., daten={"kern": "1-2 Sätze", "punkte": [...], "pruefen": "..."}) für die Vorlage
   (shared/telegram/vorlagen.py).
3. Dauerhafte Schulvorlage: zurückgestellt (Lia 25.10.: die bisherigen Vorlagen für ABs und Folien passen,
   Schulbranding erst mal egal).
4. Handtest Anhang: Lia schickt einen Text oder ein altes Arbeitsblatt mit „Mach daraus ein Arbeitsblatt“.
   Die Datei von 23:15 (22.10.) wurde noch abgelehnt und muss neu geschickt werden.
5. Ausbau des Skills nach Architektur 2.5 (beispiele/, evals/), sobald Lia Ergebnisse abgenommen hat.
6. Woche und Frage: noch Platzhalter. Dateien an einer Frage werden bisher nur bestätigt.
7. Jan/Lia sehen die vier Probe-Ergebnisse vom 30.10. an. Die drei Schwächen daraus sind gebaut (Jans Okay
   30.10., nur mit Tests geprüft): Dateiname nach der Art, Varianten nicht länger als das Original (Skill und
   Hinweis in der Kontrolle), LEK-Fälle ohne Gewalt (Skill); Begleittext mit du.
8. claude_lauf.Zurueckgezogen (Auftrag von Lia zurückgezogen) in agent.py vor LaufFehler fangen, nur loggen,
   keine Meldung an Jan (Bedarf des Hauptordner-Chats, Punkt 24).
9. Symlink reihen.toml löschen, sobald kein Leser mehr lia/unterricht/reihen.toml liest (examen, recherche
   stellen in Bauschritt 2 um).
10. Einheiten des neuen Kurs 11 (2026/27) und Stunden der laufenden Reihen eintragen, wenn Lia sie nennt.

## Gelernte Regeln
- 23.10.2026: Bei der Wahl zweier gegensätzlicher Positionen zählt die Quellenlage: Es muss Texte dazu geben, möglichst digital verfügbar, kostengünstig und nicht zu nischig. (Anlass: Lias Wunsch, von Jan freigegeben)
- 23.10.2026: Was einem Philosophen zugeschrieben wird, braucht einen Beleg (Werk, Stelle). Eigene didaktische Vereinfachung als solche kennzeichnen. Nichts erfinden, Unsicherheit sagen. (Anlass: Auswertung von Lias Chats, Regelvorschlag 1, fachlich: 52 Korrekturen; von Jan freigegeben)
- 23.10.2026: Vor jeder Antwort Reihenfrage, Klasse und gewählte Positionen der laufenden Reihe beachten, nicht stillschweigend wechseln. (Anlass: Auswertung, Regelvorschlag 2 ohne „behandelte Positionen nicht wieder vorschlagen“, missverstanden: 43, einseitig: 14; von Jan freigegeben)
- 24.10.2026: Texte für Schülerinnen und Schüler: Fließtext in ganzen Sätzen, ohne Zwischenüberschriften und ohne Stellenangaben. Belege (Werk, Stelle) gehören in den Begleittext für Lia. BBB: je Teil genau ein vollständiger Satz. (Anlass: Auswertung, Regelvorschlag 3, form: 48; von Lia freigegeben, über Jan)
- 24.10.2026: Sprache in der 8. Klasse (lernschwach, mehrsprachig), nur dort: kurze Sätze, keine Redewendungen, abstrakte Wörter (schulden, Pflicht, zustehen, Kosten tragen) vermeiden oder erklären, nichts voraussetzen, was nicht behandelt wurde, nicht eloquent. Ausnahme Sprachbildung: zwei bis drei etwas schwierigere Wörter je Text sind gewollt. (Anlass: Auswertung, Regelvorschlag 4, niveau: 26; von Lia freigegeben mit Ergänzung, über Jan)
- 24.10.2026: Ein Merksatz muss zuerst fachlich korrekt sein: Er darf für die Lerngruppe vereinfacht sein, aber die Position nicht verfälschen (Beleg im Begleittext). Außerdem muss er sich auf einen Fall anwenden lassen und ihn eindeutig entscheiden. Vor dem Abschicken beides an einem Beispielfall prüfen; den Testfall mit kurzer Begründung in den Begleittext schreiben. (Anlass: Auswertung, Regelvorschlag 5, anwendbarkeit: 30; von Lia freigegeben mit Ergänzung, über Jan)
- 24.10.2026: Fallbeispiele (vorerst für alle Klassen): alltagsnah, logisch stimmig, eindeutige Entscheidung (entweder/oder), keine Tötung, kein Femizid, keine Gewalt, die man rechtfertigen müsste; Strafen realistisch. (Anlass: Auswertung, Regelvorschlag 6; von Lia freigegeben, über Jan)
- 27.10.2026: Fälle und Themen müssen die Lebenswelt der Lerngruppe treffen (siehe Lerngruppe in reihen.toml). Themen ohne Bezug zu ihr vermeiden, auch wenn sie fachlich gut passen; Beispiel: Containern interessiert Lias Klasse 8 nicht. Keine Fälle, die die Lerngruppe über Herkunft oder Religion stigmatisieren. (Anlass: Lias Auftrag zur Neuausrichtung der Recherche; von Lia freigegeben, über Jan)
- 27.10.2026: Reihenfragen sind allgemein formuliert wie Lias eigene (z. B. „Muss ich fremden Menschen in Not genauso helfen wie Nahestehenden?“), ohne Namen, Orte, Zahlen oder Einzelheiten aus einem Fall. Der konkrete Fall ist der Einstieg, nicht die Frage. (Anlass: Jans Korrektur am Dossier der Fallsuche, Leitfragen mit Namen aus den Fällen; von Jan freigegeben)
- 24.10.2026: Zwei Positionen für eine Reihe müssen sich klar widersprechen; nah beieinander liegende Positionen benennen. (Anlass: Auswertung, Regelvorschlag 7, fachlich; von Lia freigegeben, über Jan)
- 24.10.2026: Auswahllisten (Philosoph*innen, Stücke, Filme, Themen) breit streuen, nicht nur eine Richtung oder nur Klassiker. (Anlass: Auswertung, Regelvorschlag 8, einseitig; von Lia freigegeben, über Jan)
- 24.10.2026: Lieber kurz, auf Wunsch länger. Ein Arbeitsblatt passt auf eine Seite, wenn nicht anders gesagt. (Anlass: Auswertung, Regelvorschlag 9, umfang: 31; von Lia freigegeben, über Jan)
- 24.10.2026: Geschlechtergerecht schreiben, nicht männlich geprägt. In Entwürfen (Unterrichtsentwürfe, die Lia abgibt) die Paarform „Schülerinnen und Schüler“, sonst mit Sternchen (Schüler*innen). Texte, die Lia selbst abgibt, in ihrem Ton, ohne Umgangssprache und nicht geschwollen. (Anlass: Auswertung, Regelvorschlag 10, stil: 18; von Lia freigegeben mit Ergänzung, über Jan)
- 24.10.2026: Musterblätter sind Anregung für ihren Materialtyp, keine Vorlage für jedes Blatt. Form und Aufgaben richten sich nach der Phase der Reihe (z. B. Einstieg, Erarbeitung, Anwendung, Urteil). Passt kein Muster zur Phase, wird das Blatt frei gestaltet, nach den übrigen Regeln. (Anlass: Lia bei der Auswahl der Beispielsammlung; von Lia freigegeben, über Jan)
- 25.10.2026: Arbeitsblätter standardmäßig in drei Niveaus (einfach, mittel, schwer) zur selben Aufgabe, damit alle am selben Inhalt arbeiten. Unterschieden wird über die Hilfen (Satzanfänge, vorgegebene Teile, Hilfen zum Umknicken), die Schwierigkeit des Falls oder die Zuteilung der Position. Die schwere Fassung verlangt mehr eigenes Denken, nicht mehr Arbeit. (Anlass: Lia bei der Auswahl der Beispielsammlung, Differenzierung; von Lia freigegeben, über Jan)
- 14.12.2026: Stundenfragen, Positionen, Einstiege und Arbeitsmaterial müssen direkt auf die aktuelle Reihenfrage antworten oder zu ihr führen, nicht auf eine verworfene Frage oder eine Randbedingung. Eine Reihenfrage muss ohne Umdeutung zu beiden Positionen passen, alltagsnah formuliert sein, und ihr Schlüsselbegriff muss zu Beginn der Reihe definiert werden. (Anlass: Auswertung von Lias Chats bis 13.12., Regelvorschlag 9; von Jan freigegeben)
- 14.12.2026: Fälle enthalten nur Informationen, die für die Entscheidung gebraucht werden, und machen das zu prüfende Merkmal scharf erkennbar. Das Delikt ist nicht banal und erinnert nicht an einen Vorfall in der Klasse. Strafen sind sachlich logisch, und es gibt eine Mischung aus passenden und unpassenden. Echte Fälle stammen aus seriösen Medien, wenn möglich als Video, nie nachgestellt. (Anlass: Auswertung von Lias Chats bis 13.12., Regelvorschlag 11; von Jan freigegeben)
- 14.12.2026: Für lernschwache Schüler*innen dürfen Hilfen, Begriffe und Darstellungen der Positionen nicht abstrakt sein. Sie müssen so einfach formuliert sein, dass auch die Schwächsten sie wirklich befolgen können. Zusätzliche Kriterien für die zweite Position nur, wenn die Klassenstufe sie tragen kann. (Anlass: Auswertung von Lias Chats bis 13.12., Regelvorschlag 13; von Jan freigegeben)
- 14.12.2026: Texte, die Lia abgibt (z. B. Sachanalyse, Präkonzepte), sind sachlich und schlicht, ohne Abkürzungen für Gesetze. Die Höhe der Sprache richtet sich nach ihrer Vorlage oder ihrem früheren Entwurf. Ob die Stilvorlage eingehalten wurde, prüfst du vor dem Abschicken. (Anlass: Auswertung von Lias Chats bis 13.12., Regelvorschlag 14; von Jan freigegeben)
