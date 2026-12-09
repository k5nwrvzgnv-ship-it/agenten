# Fotobox-Aufnahme

Aus STATUS.md ausgelagert (09.12.2026), Text unverändert. Aktueller Stand und offene Punkte: ../../STATUS.md.

## Fotobox-Aufnahme (Mac, ab 25.11.2026)
- Box 60 x 60 x 60 cm, Handy mittig an der Klappe oben, schwarz, zwei Wände offen, vier Rollenböcke (Jan). Ersetzt den
  Reiter-Entwurf der 40er Box.
- aufnahme/logik.py (Rechnung), server.py (nur Bordmittel), seite/ (Oberfläche, Optik „Jans Wahl 25.11.“),
  tests/test_aufnahme.py. Läuft von Hand auf dem Mac, Fotos in ~/fehlstellenscan/aufnahmen/<Balken-ID>/ (balken.json).
- Start (Mac-Terminal): `scp -r agents-user:agenten/fehlstellenscan/aufnahme ~/fehlstellenscan/`, dann
  `python3 ~/fehlstellenscan/aufnahme/server.py`, Seite http://localhost:8765. Die Oberfläche antwortet nur dem Mac
  selbst, das iPhone nur unter /h/<code>/ (Code in einstellungen.json). Port 8765 ist im WLAN unverschlüsselt offen.
- Kurzbefehl: Wiederholen { GET warten; Foto aufnehmen; POST foto }, Schritte und Adressen unter ···. „warten“ endet
  erst beim Auslösen.
- Abstand = Linse bis Rolle (Start 60 cm, ungemessen) minus Balkenhöhe in dieser Lage. Seiten 1/3 breit, 2/4 schmal.
  Bildwinkel Start 24 mm, „Messen“ (Als Maßstab) setzt ihn neu und rechnet die schon gemachten Fotos dieses
  Balkens mit um (Lage der Abschnitte bleibt, nur mm ändern sich; andere Balken nicht). Vorschub automatisch (25 % Überlappung, höchstens 50 cm).
  Mit dem ersten Foto einer Seite ist deren Plan eingefroren, neue Messwerte gelten nur für Seiten ohne Fotos.
- Richtung (Jan 27.11.2026 „selber einstellen“): Einrichtung (···) Balken waagerecht (Vorgabe) oder senkrecht im Bild,
  gilt für Seiten ohne Fotos. Plan: laengs_mm/quer_mm bleiben lange/kurze Bildseite, feld_mm ist das Bildfeld in
  Schieberichtung (Vorschub, Abschnitte, Lücke). Offen: Körper und Streifenbild nehmen weiter die lange Seite als
  Längsrichtung an, für senkrecht noch nicht angepasst. px/mm stehen je Foto nur auf dem Mac (sips).
- In der Halle 27.11.2026 (Jan, nur auf dem Server im Browser geprüft, am Mac nicht): Zuschnitt von Hand (Rahmen bleibt
  beim Öffnen, Kanten/Ecken ziehen, innen verschieben, Maß in cm), Bildfeld anklickbar wie L × B × H (Seiten ohne
  Fotos, Mitte bleibt). Zollstock rastet bis 6 Grad ein (Alt frei), feiner, neu setzbar, echtes Maß auch im Livebild
  (Server nimmt den Maßstab jetzt auch ohne Foto; Annahme: Livebild zeigt denselben Ausschnitt wie das Foto).
  Vorschub (V): zwei Linien quer zur Schieberichtung im Abstand des Vorschubs zum gemeinten Abschnitt.
  Offen: Maßstab rückgängig gibt es nicht (Jan fragte nach „zurücksetzbar“, gebaut ist Zollstock neu setzen).
- Geprüft auf dem Server mit simuliertem iPhone im Browser. Offen, nur am Gerät klärbar: Kurzbefehl, Auflösung und
  Linse von „Foto aufnehmen“ (Makro?), Schärfe, sips mit HEIC, Dauer bis zum Bild. Keine feste Belichtung, kein
  Live-Bild. Rückfall: Foto per AirDrop, dann ··· „Foto vom Mac“.
- Erster Test am iPhone (Jan 25.11.2026): Auslösen und Übertragen per Kurzbefehl klappt, Foto stark überbelichtet
  (Automatik, schwarzer Grund). Darum iPhone-App (Jan 25.11. „Ja, App bauen“): aufnahme/app/ (Swift, Xcode-Projekt,
  iOS 17+), auf dem Server nicht übersetzbar, 25.11. auf Jans Mac in Xcode fehlerfrei gebaut (Simulator), am iPhone noch nie, noch nicht im Repo (Muster für *.swift, *.plist, *.pbxproj, Assets.xcassets fehlt in claude_lauf.GESCHUETZT,
  Bedarf steht in der STATUS.md des Hauptordners). Belichtung und Weißabgleich gesperrt, Fokus je Seite,
  Live-Bild, Bedienung am Mac (dunkler, heller, einmessen, 12/48). Laut Apple-Forum hält iOS feste Werte nur bei
  12 MP ein, bei 48 MP weichen sie ab: je Foto stehen ISO und Zeit in balken.json (kamera), Wahl nach Jans Test.
- Test am iPhone 16 (25.11.2026, je zwei Fotos, gleiche Stelle, eingestellt 1/41 s ISO 33): 12 MP zweimal 1/41 s ISO 32;
  48 MP (8064 x 6048, um 8,5 MB) 1/73 und 1/65 s bei ISO 50, schwankt also um etwa 12 %. Belichtung nach dem Einmessen
  gut. Die Fassung mit selbst nachregelndem Einmessen ist noch nicht auf dem iPhone. px_je_mm noch falsch: Bildwinkel
  ungemessen, Balkenlage im Test vermutlich nicht die gewählte Seite, Balken lag quer zur langen Bildseite.
- Zuschnitt: Rahmen am Bild, Anteile in den Einstellungen, eingefroren im Plan der Seite (zuschnitt). Originale
  bleiben ganz, bilder.py wendet plan.zuschnitt an. mitte_mm ist
  die Mitte des Zuschnitts, px_je_mm gilt fürs ganze Bild. Neben jedem Zuschnitt-JPG liegt <Foto>.zuschnitt (mit
  welchem Zuschnitt es entstand); weicht der Plan ab, entsteht es neu (nur wenn das Original da ist).
- Rand gegen die Alustangen der Fotobox (Jan 27.11.2026, Fotos von B004-B007 oben und unten zu wenig beschnitten):
  POST /api/rand {"oben": 0.03, "unten": 0.07} (Anteile des ganzen Bildes, gemessen: Stange oben bis 1 %, unten bis
  5,5 %) klemmt die Zuschnitte aller Seiten, Einzelfotos und der Einstellungen (logik.rand_klemmen/plan_rand,
  zweimal = einmal), rechnet Labels um (kette.label_umrechnen, Objekte am Rand abgeschnitten, ganz draußen weg).
  kette.label rechnet jedes Label mit anderem Zuschnitt beim Lesen um (auch vom Server geholte). quer_mm und
  feld_mm werden 10 % kleiner: B004 S1 hat jetzt eine Lücke zwischen den Fotos (Vorschub 300 mm, Feld 283 mm).
  Geprüft: Tests, Kopie der echten Balken (16 Seiten, 282 Fotos, ohne Originale). Offen bei Jan (Mac, lokal):
  neurolign_einrichten.sh, dann /api/rand per curl, dann neurolign_abgleich.sh hoch.
- Kette Aufnahme > Labeln > Training in einer Anwendung (Jan 25.11.2026 „alles nur in eine anwdnung“), Navigation oben:
  aufnahme/kette.py (Ablage, Aufteilung, Lauf; Bordmittel), bilder.py (Zuschnitt, Kacheln 1280 px; läuft in der
  Trainings-.venv), seite/labeln.* (Werkbank nach unterlagen/werkbank-regler, Jans Wahl, 18 Klassen der
  Labelrichtlinie), seite/training.*, tests/test_kette.py. Keine neuen Pakete.
  Zuschnitt: aufnahmen/<ID>/zuschnitt/, Original bleibt ganz. Labels: aufnahmen/<ID>/labels/<Foto>.json in Anteilen des
  Zuschnitts; ein gespeichertes Foto ohne Objekte zählt als fehlerfrei. Gekachelt wird erst beim Bau nach
  datensaetze/altholz-N; Lauf in runs/segment/altholz-N, Log aufnahmen/altholz-N.log, 60 Epochen, imgsz 1280, batch 2,
  Start vom Kodytek-Modell, wenn vorhanden. mm im Labeln nur bei gemessenem Bildwinkel, sonst Pixel.
  Aufteilung nach Balken (aufnahmen/teile.json), Vorschlag jeder fünfte Prüfung, änderbar bis zum ersten echten Training;
  Messbalken vom 27.11. vorher auf „Nur Test“ stellen. Geprüft wird nie auf Trainingsbildern (Jan 26.11.2026,
  kette.pruefung): mit Trainings- und Prüfbalken nach Balken (nur dann wird die Aufteilung fest); sonst wird eine
  ganze Seite zurückgehalten (mit Objekten, Training behält Objekte, Fotozahl nahe einem Fünftel); bei nur einer
  Seite die letzten Fotos (ein Fünftel, Nachbarn überlappen um 25 %, also geschönt). Ein einziges Foto: kein Start.
  Altholz wird so auch zusammen mit Kodytek immer mitgeprüft. Die Seite nennt die Art der Prüfung.
  Geprüft auf dem Server im Browser mit yolo-Attrappe. Nicht geprüft: echtes yolo auf dem Mac, HEIC, Durchlauf eines
  ganzen Balkens, Prüfer in frischem Kontext. Nach Neustart des Programms ist die Anzeige
  des Laufs weg, der Lauf selbst geht weiter.
- Ergebnis nach dem Training (Jan 25.11.2026): Seite Training zeigt unter dem Start „Ergebnis altholz-N“, auch nach
  Neustart (letzter altholz-Lauf mit Abschlusstabelle). Quelle nur, was ultralytics und bilder.py schreiben
  (kette.ergebnis_gelesen): Abschlusstabelle im Log (best.pt, je Klasse Box und Maske P, R, mAP50, mAP50-95),
  results.csv (beste Epoche nach Fitness 0,1 mAP50 + 0,9 mAP50-95 für Box und Maske, an kodytek-seg1-n1280 geprüft;
  Dauer = Spalte time), args.yaml (Startmodell, imgsz, batch, Epochen), datensaetze/altholz-N/bericht.json (Kacheln
  train/val, Art der Prüfung; alte Läufe mit probe = train als Prüfung bekommen einen Warnhinweis), aufnahmen/altholz-N.json (Datensätze). Groß die
  Masken-Werte, Boxen in einer Zeile, Klassen mit deutschen Namen. Geprüft mit yolo-Attrappe und gerendert mit den
  echten Dateien von kodytek-seg1-n1280; nicht geprüft mit einem echten altholz-Lauf auf dem Mac.
- Datensätze im Training (Jan 25.11.2026): Häkchen Altholz, Kodytek-Auswahl und jeder Satz in datensaetze/, der Umrisse und
  dieselbe Klassenzählung hat (Box-Sätze wie kodytek-1 und altholz-N fehlen absichtlich). aufnahme/saetze.py (Bordmittel).
  Kodytek-Auswahl: 400 Trainings- und 100 Prüfbilder aus kodytek-seg-1, seltene Klassen zuerst, einmal gezogen und fest
  (aufnahmen/kodytek/auswahl.json), Test nie. Im Labeln über die Auswahl im Kopf („Kodytek-Auswahl“) mit Originalumrissen
  als Vorlage; erst wenn alle Objekte geprüft und gespeichert sind, gilt die Korrektur, sonst das Original. Originale
  bleiben unverändert (Hardlinks, Korrekturen in aufnahmen/kodytek/labels/). Maße dort in Pixeln, weil längs und quer
  verschieden aufgelöst. Ganze Sätze gehen per train.txt ein, Auswahlbilder nicht doppelt. Ganzer Kodytek-Satz: um
  21 min je Epoche auf dem Mac (gemessen am Box-Modell). Mit Kodytek oder anderen Sätzen dabei mischt die Prüfzahl von ultralytics Altholz und Kodytek. Darum (Jan 26.11.2026)
  schreibt bilder.py dann val_altholz.txt und altholz.yaml (nur Altholz-Prüfkacheln), kette.py prüft nach dem Training
  best.pt damit (`yolo segment val`, Zustand „pruefen“, Log aufnahmen/altholz-N-altholz.log, Ausgabe
  runs/segment/altholz-N/pruefung-altholz). Die Seite zeigt groß die Altholz-Zahlen, darunter klein alle Sätze zusammen.
  Scheitert diese Prüfung, bleibt das Training gültig, die Seite meldet den Fehler. Nur mit yolo-Attrappe geprüft.
  Geprüft auf dem Server mit drei echten Kodytek-Bildern und yolo-Attrappe, nicht auf dem Mac.
- Klassen im Labeln (Jan 25.11.2026 „vereinfachen, für die Übersichtlichkeit der Farben“): sechs Farbgruppen (Ast, Riss, Loch,
  Fuge, Metall, Weitere eingeklappt), innerhalb der Gruppe Strichmuster. Nur Anzeige, Zifferntasten 1-9 folgen der
  neuen Reihenfolge. Klassennummern und Training unverändert 18 Klassen; ob fürs Training zusammengelegt wird, ist offen.
- Klassen als Datei (Jan 26.11.2026 „flexibel: umbenennen, löschen, neu, Farbe“): aufnahme/klassen.py (rein,
  tests/test_klassen.py), Ablage aufnahmen/klassen.json (fehlt sie, gilt die Startfassung = die 18 von oben). Jede
  Klasse: feste ID (nie neu vergeben, Labels tragen sie), fester Schlüssel fürs Training (0-9 Kodytek), Name, Gruppe,
  Muster, Farbe (leer = Farbe der Gruppe). Labeln > Bearbeiten > Stift neben „Klasse“ öffnet das Fenster Klassen:
  Name, Farbe, Gruppe je Zeile, Gruppenname änderbar, + je Gruppe und + für eine neue Gruppe, Mülleimer. Löschen mit
  Objekten = zusammenlegen in eine gewählte Klasse (Objekte merken die alte in kv), Rückgängig unten im Fenster.
  Gilt sofort für alle (/api/klassen, Recht labeln). Training: YOLO-Nummer = ID, gelöschte IDs bleiben leer in
  data.yaml. neurolign_abgleich.sh runter holt klassen.json mit. Offene Browser anderer merken eine Änderung erst nach
  Neuladen (Speichern mit gelöschter Klasse wird mit Hinweis abgelehnt).
- Klassen der Gruppe (Telegram 27.11.2026, Felix, Henri, Jan; Jans Okay 28.11.): klassen.gruppenklassen (getestet,
  zweimal ändert nichts) hat am 28.11. auf dem Server aufnahmen/klassen.json angelegt (vorher Startfassung): neu
  18 abplatzung „Abplatzung“ (Gruppe Loch, eine neue Gruppe fiele ans Ende unter „Weitere“), 19 riss_klebefuge „Riss
  Klebefuge“ (hinter Riss); umbenannt 4 crack „Riss Lamelle“, 6 resin „Harzgalle“, 12 nagelloch „Nagel-/Schraubloch“.
  Bohrloch, Metall, Fuge (heile Klebefuge, nötig gegen Fugen als Riss) und der Rest bleiben. Abgrenzungen als Entwurf
  in docs/labelrichtlinie.md. Seite Training zeigt bei IDs ab 18 den Schlüssel (feste Namensliste dort, alte Namen).
  Mac bekommt die Datei mit `neurolign_abgleich.sh runter`.
- Nur noch „Ast“ (Jan 30.11.2026, lebend/tot verwirrt mehr als es hilft, Training legt Äste ohnehin zusammen): auf dem
  Server 0 live_knot heißt „Ast“, 1 dead_knot „Ast tot“ ist gelöscht mit Ziel Ast (425 Objekte, kv 1 gemerkt, jetzt
  943 Ast). „Ast mit Riss“ und „Astloch“ bleiben. Sicherung davor: data/neurolign/sicherung-klassen-20261130-*.
  klassen.wirksam folgt dem Zusammenlegen: Vorlabeln ordnet dead_knot eines Modells dem Ast zu; der KI-Sicht-Prompt
  beschreibt live_knot dann als jeden Ast ohne Riss (claudelabel.AST_ALLE). Beides wirkt erst nach Neustart von
  fehlstellenscan-neurolign. Zurück: Klassenfenster Rückgängig (solange keine andere Klassenänderung folgte).
  Daten (Suche 27.11.): Kodytek deckt Äste, Riss Lamelle, Harzgalle. Für Abplatzung, Nagel-/Schraubloch, Riss
  Klebefuge, Insektenloch kein brauchbarer offener Satz: beschichtetes Holz (Zenodo 15679291, 335 Rohbilder, nur
  Boxen, Platten, CC BY-NC-ND), MVTec AD wood (wenige Bilder, CC BY-NC-SA), Oulu nur Äste, Roboflow-Sätze ungeprüft.
  Nichts geladen. Weg: Vorlabeln mit kodytek-seg1-n1280 (Fugen-„Risse“ per Balken mit Haken umklassifizieren), neue
  Klassen von Hand, dann altholz-1 vom Kodytek-Modell mit Kodytek-Auswahl; danach wählt Vorlabeln altholz-N selbst.
- Test Text-Prompt-Modelle (Jan 28.11.2026 „Test vorbereiten“): aufnahme/textprompt.py (tests/test_textprompt.py,
  ohne torch). Vorlabel nur aus Begriffen (wood knot, crack, resin pocket, nail hole, screw hole, chipped wood, insect
  exit hole, glue line, metal nail; per --begriff ersetzbar), YOLOE (yoloe-26l-seg.pt) und SAM 3 (SAM3SemanticPredictor,
  ~/fehlstellenscan/modelle/sam3.pt). Fotos wie im Labeln gezeigt, je Balken gleichmäßig verteilt, Kacheln und
  Umrechnung wie Vorlabeln. Ausgabe ~/fehlstellenscan/textprompt-test/ (ergebnis.json, bilder/ je Foto oben YOLOE,
  unten SAM 3), nichts geht in die Labels. Nicht gelaufen: echtes ultralytics nie aufgerufen; ob SAM 3 auf mps läuft und
  welche names es liefert, ist ungeprüft (ohne names gilt die Nummer = Stelle des Begriffs).
  Achtung Mac-.venv: Der erste YOLOE-Lauf installiert laut ultralytics-Doku per pip das Paket CLIP (github
  ultralytics/CLIP) und lädt mobileclip2_b.ts (rund 254 MB) ins aktuelle Verzeichnis; SAM 3 ist 3,45 GB.
  Mac (Umgebung an): sam3.pt nach Freigabe auf https://huggingface.co/facebook/sam3 nach ~/fehlstellenscan/modelle/;
  `bash ~/fehlstellenscan/mac/neurolign_einrichten.sh` (holt den Code); `cd ~/fehlstellenscan && python
  aufnahme/textprompt.py --balken B004 B005 --anzahl 10` (ohne sam3.pt: `--modelle yoloe`); danach
  `scp -r textprompt-test agents-user:agenten/fehlstellenscan/data/laeufe/`. Nicht neben Training oder Vorlabeln.
  Lauf 28.11. (nur YOLOE, B004/B005, 20 Fotos, conf 0,2): 24 s, 37 Funde, 0 Risse, 0 Harz, 1 Abplatzung; Bilder in
  data/laeufe/textprompt-test/. Sichtprüfung: übersieht Risse und Abplatzungen fast ganz. Taugt so nicht zum Vorlabeln.
- Vorlabel mit Claude (Jan 28.11.2026 „Baller jetzt die Vorlabels“): claudelabel.py (rein, tests/test_claudelabel.py)
  und vorlabel_claude.py (Server). Claude sieht Zuschnitte mit Lineal 0-100 % und nennt je Fehlstelle Klasse, Kästchen,
  Sicherheit; opencv macht den Umriss (Loch: dunkler Fleck/Otsu, Riss: dunkle Linie zeilenweise verfolgt, Rest: GrabCut,
  sonst Ellipse). Einfügen über Kette.vorlabel_einfuegen (bestätigte bleiben, offene Vorlabel ersetzt), q = Quelle.
  Zuschnitt aus der Vorschau (2400 px), gleiche Anteile wie am Mac.
  - 28.11.: alle 112 gezeigten Fotos von B004/B005 im Chat durchgesehen (q „claude-chat“), 666 offene Vorlabel in den
    Server-Labels: Riss Lamelle 290, Nagel-/Schraubloch 199, Abplatzung 79, Ast tot 33, Ast lebend 29, Insektenfraß 25,
    Ast mit Riss 11. Ersetzt: 16 offene Kodytek-Vorlabel auf B004 S1. Lauf, Funde, Kontrollbilder und Sicherung der alten
    Labels: data/vorlabel-claude/20261128-012117/ (funde_chat.json, ergebnis.json, kontrolle/, sicherung/).
    Zurück: sicherung/B004-labels nach aufnahmen/B004/labels kopieren, B005-Labels löschen (vorher keine).
  - Stärken/Schwächen (Sichtprüfung Kontrollbilder): Löcher und Abplatzungen sitzen gut, gerade Risse gut, schräge Risse
    verfolgt, aber Umriss nur so genau wie Kästchen und Kontrast; lebend/tot und Insektenloch/Nagelloch unsicher;
    Sicherheit ist Claudes Schätzung, keine Wahrscheinlichkeit. Keine Klebefugen (Vollholz).
  - Automatisch (vorlabel_claude.py --balken ...) scheiterte mit dem Agenten-Konto („Your organization has disabled
    Claude subscription access for Claude Code“). Seit 28.11. laufen --auftrag (KI-Sicht) über Jans Login, nur dieser
    Lauf (login_cfg: claude_lauf bekommt cfg mit [konto] quelle = "login"; alle anderen Agenten bleiben beim
    Agenten-Konto, Jan 28.11.). --balken nutzt weiter das eingestellte Konto.
- KI-Sicht in Neurolign (Jan 28.11.2026, Name in der Oberfläche nie „Claude“): letzter Eintrag der Modellliste im ···,
  rechnet auf dem Server ohne Mac. aufnahme/kisicht.py (tests/test_kisicht.py), Wege /api/kisicht-schaetzen,
  /api/kisicht, /api/kisicht-abbrechen (LABELN, alle drei dürfen, Jan 28.11.). Ablauf: Stab -> Schätzung (Fotos wie im
  Labeln gezeigt, Prüf-/Testbalken nur mit dem Schloss im ···) -> Klappe am Stab mit Fotozahl und ≈ Kosten, Haken
  startet, Kreuz/Esc/daneben nicht. Der Server startet nur, wenn die bestätigte Summe die neue Schätzung deckt (+5 %).
  Rechnen: vorlabel_claude.py --auftrag in systemd-Scope (MemoryMax 1500M), je 4 Fotos ein claude-Lauf (Opus), nur
  gewählte Klassen im Prompt, Funde unter der Mindest-Konfidenz fallen weg, Risse als Linien, sonst vereinfacht nach
  Umriss-Stufe (v), q „ki-sicht“. Fertige Balken fügt der Server ein (Kette.vorlabel_einfuegen, bestätigte bleiben).
  Ablage data/neurolign/ki-sicht/<id>/ (auftrag, stand, ergebnis/<Balken>.json, eingefuegt.json, antworten, lauf.log);
  nach einem Dienst-Neustart holt der Server einen laufenden Lauf weiter ab, nichts doppelt. Anhalten: ■ im ···.
  Kosten je Foto: Mittel aus fertigen Läufen (usd/fotos_fertig), bis dahin 0,08 USD (geschätzt: 4 Bilder je Lauf,
  Opus). Über Jans Login sind die USD nur der Gegenwert, wirksam ist das Abo-Kontingent.
  - Erster Lauf 28.11. (Jan): B007, 101 Fotos, 6,18 USD (geschätzt 8,08), 635 offene Vorlabel eingefügt. Einfügen
    scheiterte zuerst: Umriss langer Risse (Linien) über 2000 Punkte; jetzt ausgedünnt (claudelabel.vereinfacht),
    Ergebnis nachträglich eingefügt. Sicherung der Labels davor: data/neurolign/ki-sicht/20261128-130336/sicherung-B007-labels.
  - Risse mit Kacheln (Jan 29.11.2026 „Ja, umbauen“, aufnahme/kacheln.py, tests/test_kacheln.py): Claude verkleinert
    große Bilder, Risse gingen im 2400-px-Vorschau-Zuschnitt unter. Messung an B004 S1_01-05 (45 Risse von Jan, 3 mm):
    ganzes Foto Recall 0,62 / Precision 0,75; 2 x 2 Kacheln (15 % Überlappung, aus dem HEIC-Original, je etwa
    1465 x 1565 px) Recall 0,86 / Precision 0,84; Kosten 0,26 gegen 0,84 USD für 5 Fotos. Umbau: Ist eine Rissklasse
    (crack, riss_klebefuge) gewählt, läuft nach dem ganzen Foto eine zweite Runde nur mit Rissen auf den Kacheln
    (vorlabel_claude.riss_kacheln); ihre Risse ersetzen die vom ganzen Foto, doppelte aus der Überlappung fallen weg.
    Antwortet eine Kachel nicht lesbar, bleiben für dieses Foto die Risse vom ganzen Foto. stand.json trägt
    "kacheln"; Schätzung und je_foto zählen Läufe mit und ohne Kacheln getrennt (Startwert mit Kacheln 0,25 USD,
    ohne 0,08). Nicht gemessen: Äste, Löcher, Abplatzungen mit Kacheln (bleiben beim ganzen Foto); nur ein Balken
    (B004) getestet; Fortschrittsanzeige steht in der Kachelrunde auf 100 %. Messskript lag im Scratchpad.
  GET /api/vorlabeln antwortet im Servermodus jetzt immer 200 (ohne Mac: mac false, fehler, keine Modelle, ki).
- Gespeichert werden jetzt je Objekt auch Konfidenz c und Quelle q (Vorlabel, vorher beim Speichern verloren), kv und m.
- Am Holz gemessen (Jan 26.11.2026, für Prüfbalken): Bearbeiten > „Am Holz gemessen“, kleinster und größter
  Durchmesser in mm je Person (m: von, min, max; auf dem Mac „mac“), daneben Bild minus Holz (hervorgehoben ab 1 mm
  und 10 %). Ersetzt die Zuordnung per Lage aus docs/messprotokoll-27-11.md, wenn die Äste im Foto gelabelt sind;
  Astnummern auf dem Holz helfen beim Finden. Auswertung über alle Messungen fehlt noch (auswertung.py liest nur CSV).
- Streifenbild als Balken (aufnahme/streifen.py, tests/test_streifen.py): schneidet ein holzbalkenscan-Streifenbild
  in gleiche Stücke um 1 m (Seite 1, hochgeladen, px/mm aus kacheln.json, Maße in mm) und speichert die Funde aus
  balken.py karte als offene Vorlabel mit Konfidenz und Modellname. Felix' Testbalken 261019 A (ISO 800,
  kodytek-seg1-n1280, 7 Stücke, 287 Vorlabel) liegt seit 26.11.2026 auf dem Server als B501 „Felix 261019 A“. Zweites
  Querschnittsmaß unbekannt, eingetragen 230 mm als Platzhalter. Training nimmt nur fertig geprüfte Fotos; welcher
  Teil (Training/Prüfung/Nur Test) B501 bekommt, legt Jan in der Galerie auf dem Mac fest.
- Durchlauf (Jan 25.11.2026): Handy nicht drehen, den Balken im Kasten drehen (Länge an der langen Bildseite).
- Raster (Jan 25.11.2026 „dezenter und mehr neopunk“, Kreuzpunkte cyan, Ziel und Ecken magenta; von Jan 25.11. „passt erstmal“): am Mac im Live-Bild, beim Messen und beim Zuschnitt, an der Bildmitte, Weite aus dem Plan (cm
  steht unter dem Bild); auf fertigen Fotos keins. Messlinie rastet bis 6 Grad waagerecht/senkrecht ein, Fadenkreuz am
  Zeiger. iPhone-App (Jan 26.11.2026 „raster wie in webapp“): gleiches Muster und gleiche Weite wie am Mac, Text „Raster 10 cm“
  unter dem Bild. Der Browser hängt die Weite an /live.jpg (r = Anteil der langen Bildseite am ganzen Bild, w mm, g),
  server.py gibt sie per logik.raster_fuers_handy mit jeder Live-Antwort an die App. Ohne Plan oder mit altem
  Mac-Programm: 1/12 der langen Seite ohne Maß. Die App zeigt das ganze Bild, nicht den Zuschnitt. Am 26.11.2026 in
  Xcode gebaut und auf Jans iPhone gespielt, läuft laut Jan. Team-Kennung (DEVELOPMENT_TEAM, Jans Personal Team) steht
  im Projekt, damit scp sie nicht mehr überschreibt; kostenlose Signierung, App läuft 7 Tage, dann in Xcode neu Run.
- Modus roh (Jan 03.12.2026 „Ja, so bauen“, für die Aufnahme am 04.12.): Knopf RAW neben 12/48 am Mac, nur sichtbar,
  wenn die App meldet, dass das iPhone Bayer-RAW gibt (Zustand „roh“; ProRAW nie). Ein Auslösen = 12-MP-HEIC (wie fest)
  plus DNG aus derselben Aufnahme; HEIC läuft wie bisher in die Kette, DNG danach per POST /h/<code>/roh, liegt neben
  dem Foto (gleicher Name, .dng, Eintrag roh/roh_mb), Verwerfen nimmt es mit; ohne passendes Foto nach unzugeordnet/.
  Abgleich lässt *.dng weg (bleiben auf dem Mac, geschätzt um 24 MB je Foto). Mac-Seite getestet (test_app_roh_neben_
  foto), Swift nur auf dem Server geschrieben, in Xcode noch nicht übersetzt, am iPhone nicht geprüft. Offen: DNG
  entwickeln (fest versionierter Decoder, z. B. rawpy = neues Paket, Jans Okay) und Vergleichstraining HEIC gegen RAW.
  Neu ausspielen (auch gegen die 7 Tage): am Mac `scp -r agents-user:agenten/fehlstellenscan/aufnahme/app/Aufnahme
  ~/fehlstellenscan/aufnahme/app/` und rsync aufnahme/ (ohne app/) wie unter Neurolign, iPhone per Kabel, Xcode Run.
- App-Icon und Name (Jan 26.11.2026 „app logo neuro lign“): Logo der Web-App (N mit vier Punkten, weiß auf schwarz) als
  Assets.xcassets/AppIcon (1024 px, mit Pillow aus den SVG-Maßen gezeichnet), Name auf dem Home-Bildschirm „Neurolign“.
- Testdurchlauf B002 (Kästchen 29,5 x 13,5 x 20 cm, Jan 25.11.2026, von Claude per Chrome bedient): Aufnahme, Labeln,
  Training laufen auf dem Mac durch. Vier Seiten je ein Foto, 12 MP: 4032 x 3024 px, 2,2-2,8 MB, 1/46 s ISO 32
  (eingestellt 1/46 s ISO 33), Auslösen bis Bild 1,2-1,4 s, HEIC-Zuschnitt per sips klappt. Linse bis Rolle 59 cm
  (eingetragen, nicht nachgeprüft), Zuschnitt [0,098 0,031 0,722 0,937] ohne die Folienwand. Bildwinkel an Seite 2 mit
  29,5 cm gemessen: Faktor 0,749 (etwa 26 mm KB, passt zur Hauptkamera iPhone 16), 7,74 px/mm bei 39 cm.
  Maßhaltigkeit offen: Seite 3 im Bild etwa 4 % zu groß, Seite 1 etwa 2 % (Höhe der Fläche über der Rolle ungemessen).
  Der erste Maßstab war falsch (an der breiten Fläche gemessen, mit dem Abstand der schmalen gerechnet).
  Labels: Seite 2 und 4 als Entwurf von Claude, von Jan bestätigt (8 Objekte); Seite 1 und 3 ungelabelt (Öffnung,
  Etikett). B001 Seite 2 ist leer gespeichert (ein Enter zu viel, siehe Fehler unten), B001 steht auf „Nur Test“.
  Ablaufprobe altholz-1 (nur Altholz, B002 allein, noch mit train = val, alte Fassung, nichts festgelegt): fehlerfrei, 60 Epochen in knapp
  7 min, 4-7 s je Epoche. Für Freitag reicht so ein Kurzlauf als Kettenprobe.
  Belichtung (Helligkeit 0-255, gedimmte Lampe): Holz Median 175-204, oberstes 1 % 216-227, nichts ausgebrannt. Grund
  an den Seiten 30-50 % heller als in der Mitte (Folienwand). Lampenstufe nebensächlich, wichtiger: feste markierte
  Stufe, matte Wände. Leisten (je 15 cm von der Außenwand): grob gerechnet wären 10 cm gleichmäßiger (87 -> 95 %).
  Auflösung (Jan 25.11.2026 „das passt so“): ab jetzt 48 MP aufnehmen; 12 MP bei Bedarf beim Bau durch 2x2-Mitteln
  rechnen (noch nicht gebaut).
- Maßhaltigkeit (26.11.2026): Rechnung ist das Lochkameramodell, richtig. Ein falscher Abstand Linse-Rolle erklärt
  die 4 % an B002 nicht (1 cm Fehler = 0,36 % zwischen Seite 2 und 3, für 4 % wären 14 cm nötig); Seite 1 und 3
  haben denselben Abstand und weichen trotzdem 2 % voneinander ab. Vermutlich Kästchen (Rand, Deckel, Lage) und
  Messpunkte. Beim echten Balken wiegt die eingetragene Höhe je Lage am meisten (5 mm = 1,2 %). Feineres Raster
  bringt nichts (nur Anzeige). Gegenprobe B002 Seite 4 (an Seite 2 geeicht): Ast B 16,3 x 16,8 mm im Foto, Jan
  „scheint genau genug“. Zollstock-Test am ersten echten Balken Fr 27.11. mit „Messen“.
- Messen (26.11.2026, Jan „elegant, nicht sloppy“): zwei Punkte, Länge steht sofort an der Linie (unter 10 cm in
  mm). Zollstockmaß eingeben, Abweichung live; „Prüfung speichern“ legt sie in balken.json (kontrollen) ab,
  Maßstab bleibt, Rückgängig direkt danach. Mittel steht rechts als „Maßprüfung“. Solange der Bildwinkel nur
  angenommen ist, ist „Als Maßstab übernehmen“ der Hauptknopf. Labeln zeigt weiter den Kreisdurchmesser (gleiche
  Fläche), nicht längs x quer.
- Ablauf (26.11.2026, Jan: nur Symbole, keine Wörter an Knöpfen, auch nicht am Hauptknopf): Seiten als Balken im
  Schrägbild, gemeinte Seite schraffiert, verdeckte Kanten gestrichelt (balken3d in app.js), darunter Fotos/Plan.
  Schritt als Symbol plus Zahl, Rollen als Balken > 90° > Balken, Hauptknopf Kamera (auch beim Weiterrollen), am Ende Etikett zum Labeln.
  Seitenbild mit Kamera bleibt. Einrichtung ohne Kurzbefehl. Geprüft auf dem Server mit Playwright und
  künstlichem Foto, nicht auf dem Mac.
- Behoben 01.12.2026: Ein zweites Enter nach dem Sprung zum nächsten Foto speicherte es leer als fehlerfrei. Jetzt
  braucht ein nie gespeichertes Foto ohne Befund ein eigenes Enter nach dem Hinweis (Abschnitt Nachtschicht).
- Papierkorb (oder Entf) legt ein Foto nach <Balken-ID>/verworfen/, direkt danach zurückholbar (Knopf, Cmd+Z).
- Auswahl fürs Labeln (Jan 27.11.2026: Serien zeigen Fehlstellen doppelt, manche Fotos nur Grund): koerper.py legt je
  Seite in koerper.json `auswahl` ab (je Foto Name, Lage a_mm..b_mm, Schärfe, Wahl drin/doppelt/leer), Logik in
  aufnahme/auswahl.py (tests/test_auswahl.py). So wenige Fotos, dass sie die Seite abdecken und Nachbarn sich um
  mindestens 80 mm überlappen (Jan: 8 cm, etwa die größte Fehlstelle längs); bei fast gleicher Reichweite (30 mm)
  das schärfere (Laplace). Unsichere Lage (Serienschritt ohne Stütze) und unplausible Seiten (grund): alle bleiben.
  Leer: weniger als 15 % Holz oder Fläche dunkel und nicht rot (ist_holz: Helligkeit unter 100, Rot minus Blau unter
  40; vorher galt ein Foto nur mit Grund als Holz übers ganze Bild). Keine Hintergrundbilder als Negativbeispiele (Jan).
  Nichts wird gelöscht: kette.gezeigt blendet leere und doppelte in Labeln, Vorlabeln, Training (Zählung) und Galerie
  (fotos, ausgeblendet im Tooltip) aus; ein Foto mit menschlichem Label (nicht nur Vorlabel) bleibt sichtbar.
  Berechnet wird die Auswahl mit dem Körper (Galerie rechnet veraltete Körper selbst, Vorlabeln am Mac rechnet ihn
  vorher). Server: Vorlabeln schickt die Auswahl mit, der Server legt sie in <Balken>/auswahl.json ab (gilt, wenn
  neuer als koerper.json). Offen: Tauschen einzelner Fotos von Hand (Oberfläche fehlt), Labels der Auswahl per Lage
  auf die ausgeblendeten Fotos übertragen (nach dem ersten Training). Am Mac noch nicht gelaufen.
- Bilderleiste im Labeln (Jan 26.11.2026): gruppiert Balken > Seite S1-S4 > Foto. Der aktuelle Balken ist offen, die
  anderen zu (Kopf: Pfeil, ID, Name, fertig/alle mit kleinem Balken; fertig = gespeichert, nichts offen, nichts
  ungespeichert). Zustand je Foto als Zeichen in der Bildecke: gestrichelter grauer Ring = leer, gelber Ring mit
  blauem Tortenstück = offen (Anteil geprüft), blauer Haken = geprüft, weißer Punkt = geändert. Zugeklappte Balken
  zeichnen keine Bilder, neu gebaut wird nur bei Wechsel, Auf/Zu und Verwerfen (163 Fotos in 41 Balken: 8 ms).
  /labeln?balken=<ID> öffnet den Balken aufgeklappt. Am Handy springt der Reiter Bilder zum aktuellen Foto.
  Balken wählen im Kopf (Jan 27.11.2026): Knopf mit ID, Name, fertig/alle öffnet die Liste aller Balken (Popover,
  Pfeile, Esc, Taste W); Wahl springt zum ersten offenen Foto. Kopf zeigt das Foto ohne Balken-ID und „n von N“ im Balken.
  Geprüft mit Playwright auf einer Kopie (4 Balken), 1440 und 390 px, axe ohne Befunde; nicht auf der Domain.
  Verwerfen: Symbol (Bild mit Kreuz) neben dem aktuellen Foto oder Entf, wenn ein Foto der Leiste den Fokus hat.
  Mac-Modus /api/loeschen und /api/zurueck (jetzt auch für hochgeladene Seiten), Servermodus /api/foto-weg und
  /api/foto-zurueck (neu, Werk.foto_zurueck, nur hochgeladene Seiten; Fotobox-Fotos zeigen dort kein Symbol).
  Rückgängig unten rechts (Pfeil mit Miniatur des Fotos) und Strg/Cmd+Z, mehrfach hintereinander; nach einer
  Objektänderung gehört Strg+Z wieder dem Objekt, der Knopf bleibt. Labels und ungespeicherte Änderungen kommen
  mit zurück. Auch in Serien (logik.gleicher_plan: Platzhalter-Positionen zählen beim Planvergleich nicht).
  Der Knopf lebt nur bis zum Neuladen der Seite; danach geht Zurückholen nur von Hand aus verworfen/.
  Geprüft mit Playwright auf Kopien (B002 als B002-B040, B501) im Mac- und im Servermodus, 1440 und
  390 px, axe ohne Befund, frischer Prüfer (übernommen: Sprung am Handy, deutlichere Zeichen, eigenes Symbol
  statt zweitem Mülleimer, Rückgängig verdeckt die Leiste nicht). Offen aus der Prüfung: Suche bzw. Sprung zu
  einem Balken bei 50 und mehr Balken. Am Mac nicht geprüft.
- Körper (26.11.2026, Ideen in docs/ideen-galerie-3d-und-aufteilung.md): aufnahme/koerper.py (numpy, Pillow,
  tests/test_koerper.py) findet je Zuschnitt die Holzfläche (Rot minus Blau, Otsu), dreht sie gerade, schneidet quer
  auf ihre Kanten, legt mehrere Fotos einer Seite nach mitte_mm überblendet aneinander (Vorschubrichtung aus dem
  Balkenende im ersten Foto, nie gespiegelt) und streckt auf die eingetragenen Maße. Ausgabe <ID>/koerper/S1-S4.jpg
  (4 px/mm, längs höchstens 8000 px) und koerper.json mit gemessenen Maßen und Abweichung in %. Fehlt px_je_mm (nur
  sips misst ihn), gilt Bildbreite / voll_mm. Kette.koerper rechnet in der Trainings-.venv neu, wenn balken.json oder
  ein Zuschnitt neuer ist. Seite /koerper?id=<ID> (nur Mac-Modus, ohne ID der letzte Balken mit Fotos): Quader mit
  CSS 3D, Seite i liegt bei rotateX(90°·i), Stirnseiten grau, ziehen/Pfeiltasten drehen, Rad/+/- zoomen, Tasten 1-4
  und Knöpfe drehen die Seite nach vorn, Knopf zeigt die größere Abweichung (gelb ab 2 %).
  Lage der Seiten: Beim Weiterrollen stößt die nächste Seite an die obere Bildkante (an B002 an den Zapfen des Bodens
  gesehen). Rollt jemand andersherum, liegen 2 und 4 vertauscht: nicht automatisch erkannt.
  B002 (Kopie in data/proben/B002): S1 +1,6 %, S2 ±0,0, S3 +3,3 längs / +3,7 quer (gleichmäßig, Fläche lag etwa
  15 mm näher an der Linse als eingetragen), S4 −0,7 %. Geprüft auf dem Server (Playwright, axe), nicht auf dem Mac.
  Nicht geprüft: echter Balken mit mehreren Fotos je Seite (nur künstlich), Feinabgleich am Bildinhalt fehlt (Lage
  längs nur aus mitte_mm). Kleine Seitenbilder S1_k.jpg bis S4_k.jpg (480 px breit) für die Galerie.
  Ansichtswürfel, hochkant, Koordinatensystem, Fehlstellen (Jan 30.11.2026, „wie bei Fusion 360“): Balken steht
  hochkant, Seite i liegt nach rotateX(90°·(i-1)), Seite 1 vorn, Höhe (Seiten 1/3) senkrecht. Würfel oben rechts dreht
  mit, Flächen 1-4 und Stirnseiten (schraffiert) wie am Balken, jede Fläche 3 x 3 geteilt: Mitte = Fläche, Rand = Kante
  (45°), Ecke = Ecke, 26 Ansichten (blickAuf); Kante leuchtet mit 2, Ecke mit 3 Teilflächen. Drehpfeile rundum (90°
  kippen um die Bildschirmachsen, gefüllte Dreiecke), zwei Bögen oben rechts (rollen), Haus oben links = Startansicht
  (ersetzt den Zurücksetzen-Knopf der Fußleiste). Rahmen 2,8 x Würfelkante, damit nichts den drehenden Würfel
  schneidet. Lage dafür rotateZ rotateX rotateY (drehen zerlegt die Matrix). Abgewandte Würfelflächen nehmen keine Klicks (Chrome trifft sonst Rückseiten).
  Achsen (Taste K, gemerkt): x längs ab dem linken Ende (Bildanfang), y = Breite in die Tiefe, z = Höhe nach oben,
  Ursprung vorn unten links (Kante Seite 1/4), Teilstriche in mm, verdeckte Achsen gestrichelt.
  Fehlstellen (Taste F, gemerkt, Knopf nur wenn gelabelt): koerper.py hält je Foto "abb" fest (Zuschnitt-Anteile ->
  mm auf dem Seitenbild, affin: senkrecht, Drehung, Verkleinern, Lage längs), kette.koerper rechnet bei jeder Anfrage
  mit koerperlabel.py die aktuellen Labels darauf (ohne numpy). Überlappen gelabelte Fotos, gilt jedes bis zur Mitte
  der Überlappung (Streifen), so nichts doppelt; Umrisse bleiben ganz und werden erst beim Zeichnen per clipPath auf
  ihren Streifen begrenzt (sonst sichtbare Schnittkanten). Risse mit Linie als Linie in ihrer Breite (mm). Farbe wie
  Labeln (Klassenfarbe, sonst Gruppe aus Satz "neon"), offene blasser. Würfel-Klick: ry höchstens 90°, Rest über
  rx (Seite 3 sonst kopfüber). Anklicken (kurzer Klick ohne Ziehen, nur zugewandte Flächen, Risse mit breiter
  unsichtbarer Trefferlinie): weiß umrandet, Feld mit Form, Klasse, Maß (Breite x Höhe bzw. Risslänge), Seite und x;
  ··· zeigt Foto, Konfidenz, Quelle, Fläche oder Breite, angelegt/geändert, bestätigt. Knopf öffnet Labeln mit
  ?foto=<Name> (neu in labeln.js). Esc oder Kreuz schließt. An B005 geprüft: Vorlabel-Risse liegen schon im Zuschnitt ein paar mm neben dem Riss. Alte Körper ohne abb rechnen von selbst neu (koerper_veraltet). Tests: test_koerper TestAbbildung
  (gerade, schräg, gespiegelt, senkrecht), test_koerperlabel.
  Durchsicht (Jan 02.12.2026, Regler neben F, nur bei gezeigten Fehlstellen, Taste D, Doppelklick = deckend, gemerkt in
  localStorage kdurch, 0 bis 90 %): Fotos blasser, Rückseiten sichtbar (backface-visibility), Fehlstellen bleiben
  kräftig, die abgewandter Seiten mit 60 % Deckkraft; so sieht man z. B., ob Risse einander gegenüberliegen. Klick
  trifft vorn zuerst, sonst hinten. Per Playwright an B005 geprüft (1440/390 px), keine eigenen Tests (nur Oberfläche).
  Geprüft mit Playwright an B002-Kopie (8 Fehlstellen auf S2/S4 sitzen auf den Ästen; Würfel, Pfeile; 1440/390 px,
  axe ohne Befund), nicht am Mac.
- Echte Form (Jan 03.12.2026: „abweichende Maße beim Aufnehmen berücksichtigen, auch für die 3D-Ansicht“; gewählt:
  Querschnitt ändert sich längs, schräge Enden; Quelle Hand und Fotos). aufnahme/form.py (nur Bordmittel,
  tests/test_form.py) rechnet 9 Querschnitte längs und Anfang/Ende der vier Kanten 12, 23, 34, 41, kette.koerper
  hängt sie bei jeder Anfrage als "form" an. koerper.py misst je Seite "profil" (Flächenbreite je Foto an seiner Lage)
  und "stirn" (Endkante: x unten minus x oben in mm, links/rechts in Bildrichtung, None am Bildrand).
  Regeln: Querschnitt aus Fotos nur mit mindestens zwei Handstellen (Faktor Hand/Foto linear dazwischen), sonst Hand
  linear, sonst Nennmaß. Grund: B004 und B005 zeigen in den Fotos 4 bis 9 % Gang, Breite und Höhe fast im selben
  Verhältnis, also eher Balken schief zur Linse als Verjüngung (nicht am Holz geprüft). Enden aus den Fotos, wenn
  mindestens drei Seiten die Endkante zeigen (Ring geschlossen, Rest gleich verteilt); Handlängen der Kanten setzen die
  Länge, den Unterschied trägt das Ende ohne Fotobefund, sonst beide halb. Seiten mit Grund zählen mit, außer
  „schief“ und „Maß weicht ab“. Befund Kopien: B004 rechts bis 18 mm schräg, B005 links 16 mm.
  Eingabe: Aufnahme, Symbol neben L × B × H (Balken mit Messstellen, gemessene hell) öffnet B und H an Anfang (erstes
  Foto), Mitte, Ende und L je Kante in cm; Enter/Wegklicken speichert (/api/form, logik.form_pruefen, balken.json
  "form"), Esc bricht ab, leer = nicht gemessen. Achtung: Speichern ändert balken.json, der Körper rechnet dann neu.
  3D: ohne Abweichung wie bisher, sonst Vierecke je Seite (ohne Verjüngung eines, sonst 8 Abschnitte) per matrix3d
  (kleinste Quadrate) und clip-path, Kasten nur so groß wie das Viereck (ganze Seitenbilder als Kästen verdeckten
  sich in Chromes Tiefensortierung), innen 1,5 px Überlappung (sonst Haarlinien), Stirnseiten als ein Viereck.
  Chrome trifft beschnittene 3D-Flächen nicht: antippen nimmt clip-path für elementsFromPoint kurz weg.
  Geprüft mit Playwright an Kopien von B002, B004, B005 im Scratchpad (Schrägansicht, Enden, Klick auf Ast, Durchsicht,
  Eingabe 1440/390 px, axe ohne Befund), nicht am Mac, nicht an einem nachgemessenen Balken.
- Galerie (Jan 26.11.2026, „gleichzeitig Gruppen fürs Training zuordnen, per Drag and Drop“): /galerie (nur Mac-Modus,
  in der Navigation nach Aufnahme), Kette.galerie, /api/galerie. Drei Spalten Training / Prüfung / Nur Test (teile.json,
  wie die Trainingsseite), neueste Balken zuerst. Ziehen oder Pfeil links/rechts auf der Karte setzt den Teil
  (/api/teil), gesperrte Balken (schon trainiert) tragen ein Schloss und lassen sich nicht ziehen. Karte: abgewickelter
  Mantel (unten Seite 1, darüber 2 bis 4, je Streifen auf gleiche Höhe gestreckt), ohne Körper ein Zuschnitt, ID,
  Maße in cm, vier Striche = Seiten mit Fotos, gelber Punkt = Maßabweichung über 2 %, grüne Linie = Labelstand.
  Klick öffnet /koerper. Die Seite rechnet fehlende oder veraltete Körper selbst nach (kette.koerper_veraltet: fehlt,
  keine kleinen Bilder, balken.json oder ein Zuschnitt neuer oder fehlend), einer nach dem anderen, neueste zuerst.
  Geprüft auf dem Server mit 13 Kopien von B002 (Playwright: Ziehen, Sperre, Tasten, Neuladen; axe). Am Mac
  (26.11.2026, per Chrome): Galerie, Ziehen mit der Maus (gespeichert, zurückgezogen), Körper B002 in der
  Trainings-.venv gerechnet, gleiche Abweichungen wie auf dem Server, Drehen klappt. B001 Seite 3 brach mit
  KeyError 'zuschnitt' ab (Plan aus älterer Fassung ohne Zuschnitt, auch Ursache von „Vorschaubild B001 Seite 3
  fehlt“): behoben, fehlt der Zuschnitt, gilt das ganze Bild (Zuschnitt und Label speichern). /api/koerper meldet
  jede andere Ausnahme als 500 mit Text statt abgebrochener Verbindung. Am Mac nach dem Fix noch nicht geprüft.
  Neuer Balken bleibt wie bisher: „+“ in der Aufnahme, der alte steht danach in der Galerie.
- Vorlabeln sichtbar (Felix 29.11.2026, „Zeichen verschwindet, mehrere doppelt vorgelabelt“): kette.vorlabel_einfuegen
  merkt je Foto <Balken>/vorgelabelt.json (zeit, Modell q), fehlt die Datei, einmal aus den Labels (Objekte mit
  a=vorlabel). /api/vorlabeln liefert vorgelabelt {Balken: Fotos} (Server: eigener Stand, nicht der des Macs). Karte
  und Knopf zeigen danach dauerhaft den Stab mit Haken; Mehrfachauswahl überspringt schon vorgelabelte (einzeln
  über ··· geht nochmal, ersetzt offene Vorlabel). Kopfzeile von Galerie und Labeln: Ring mit fertig/alle Balken und
  laufendem Balken, danach Haken oder Warnzeichen bis 12 h nach dem Start, Klick führt in die Galerie.
- Labeln (Felix 29.11.2026): Hinweiszeile sitzt in der Werkzeugleiste statt über dem Bild (Handy: eigene Zeile
  darunter). Rauszoomen bis 1,6-fach, das Bild lässt sich bis zu einem Viertel der Ansicht über jeden Rand schieben,
  so liegen Befunde am Rand frei. Geprüft mit Playwright (B005-Kopie, 1440/390), nicht auf dem iPad.
- Vorlabeln vom Server brach am Mac sofort ab: neurolign_abgleich.sh runter, leere Liste weg[@] unter set -u in
  Bash 3.2 (macOS). Behoben in mac/neurolign_abgleich.sh, muss auf den Mac kopiert werden.
- Lange Linien (29.11.2026): Fugen über das ganze Foto gaben über 2000 Umrisspunkte, Speichern scheiterte mit
  „Umriss nicht lesbar“. labeln.js umrissL tastet jetzt mit mindestens Länge/700 ab, kette.objekte_pruefen dünnt
  bis 50000 Punkte auf 2000 aus statt abzulehnen (Test in test_kette).
- Raus (Jan 29.11.2026, „welche ganz rauskommen aus einem Durchlauf ... ausblenden ... wissen, was man labeln muss“):
  vierter Teil "raus" in teile.json (kette.TEILE, NICHT_IM_LAUF wie Nur Test: nie in Training, Prüfung, Zählung).
  Labeln (/api/bilder) zeigt raus-Balken nicht. Galerie: schmale Spalte rechts, eingeklappt Auge mit Zahl, Klick
  klappt auf (pro Tab gemerkt), Karten gedämpft. Rausnehmen per Ziehen, Pfeil rechts aus Nur Test, ··· (Auge
  durchgestrichen) oder Auswahlleiste; ··· an einer raus-Karte holt zurück in den Teil davor ("vorher").
  Gesperrte Balken bleiben. Geprüft mit Playwright auf Kopie von B003-B008, 1440/390 px, axe ohne Befund. Am Mac nicht.
- Balken verwalten (Jan 26.11.2026, für die 50 Balken bei Felix am 27.11.): Balkenwahl, „+“ und ··· stehen oben in
  der Seitenleiste der Aufnahme (nicht mehr in der Kopfzeile). ··· = Bearbeiten (Stift: Maße, Holzart, Name in einem
  Formular, auch Umbenennen), Löschen (Mülleimer); in der Galerie dasselbe am ··· jeder Karte, dazu Aufnahme (Kamera) und Labeln. /?balken=<ID> öffnet
  einen Balken in der Aufnahme; eine Karte ohne Fotos führt dorthin statt in den Körper. 3D-Ansicht: Pfeil zur Galerie
  (kommt man von dort, wie Zurück im Browser). Alle Knöpfe nur Symbol, auch Anlegen (+) und Speichern (Haken).
  Maße direkt rechts (Jan 26.11.2026): Klick auf die Zahlen L × B × H macht drei Felder daraus (Fokus auf der
  angeklickten Zahl), Enter oder Wegklicken speichert, Esc bricht ab, Fehler lässt die Felder offen. Wechsel des Balkens
  beim Ändern speichert erst. Die Zeile steht auch, wenn die Seite keinen Plan hat.
  - Name: feste ID bleibt (steckt in Fotonamen, Labelpfaden, teile.json, gebauten Datensätzen), dazu Feld "name" in
    balken.json (bis 40 Zeichen, leer = keiner), angezeigt als „B003 Name“. Vorschlag, Jan noch nicht vorgelegt.
  - Maße ändern geht auch mit Fotos (Werk.masse_aendern, logik.plan_anpassen), nichts wird verworfen: Abschnitte bis
    zum letzten Foto bleiben, wo sie sind; Abstand und Bildfeld folgen der neuen Höhe dieser Lage (Kamera, Bildwinkel,
    Zuschnitt, Vorschub wie beim ersten Foto); länger gibt neue Abschnitte am Ende, kürzer streicht nur leere am Ende.
    Mit angepasst: px/mm je Foto, Prüfmessungen der Seite, Plan im Foto-Papierkorb. Labels (Anteile) bleiben gültig,
    der Körper rechnet neu. Passt eine Seite nicht mehr in die Box, bleibt alles. Hochgeladene Seiten (frei) bleiben.
    Regel vorgeschlagen, von Jan noch nicht bestätigt.
  - Löschen: aufnahmen/<ID>/ wandert ganz nach aufnahmen/papierkorb/<ID>/ (Fotos, Zuschnitte, Labels, Körper), Eintrag
    in teile.json bleibt (Zurückholen kommt in dieselbe Gruppe). Rückgängig-Knopf „↶ ID“ unten rechts (Aufnahme und
    Galerie), auch Strg/Cmd+Z, solange die Seite offen ist; später nur von Hand zurückschieben. Nicht während Auslösen
    oder Training. Papierkorb wird nie geleert. Nur Mac-Modus (/api/balken-weg, /api/balken-zurueck).
  - Geprüft auf dem Server mit Playwright (Probedaten B002 und drei leeren Balken): Menü, Umbenennen, Löschen mit Strg+Z,
    Galerie-Dialog, Löschen und Zurück, Pfeil aus dem Körper; 1440 und 390 px, axe ohne Befund. Frischer Prüfer: übernommen ein Stift statt Stift und Tt,
    Rückgängig in der Ecke mit ID, größeres ··· am Handy. Offen aus der Prüfung: kein schneller Schritt zum nächsten
    Balken (nur Auswahlliste), drei ähnliche Kreispfeile (Rückgängig, Nochmal, Ansicht zurück). Am Mac nicht geprüft.

- Gruppiert annehmen (Jan 26.11.2026 „vorlabels sollte man auch gruppiert akzeptieren können“): in Labeln
  Mehrfachauswahl in Liste und Bild: Strg/Cmd-Klick einzeln, Umschalt-Klick Bereich (Liste nach Konfidenz sortiert),
  Klick aufs Klassenmuster einer Zeile = alle offenen dieser Klasse (Taste K), Klick auf die Konfidenz = alle offenen
  ab diesem Wert (G), Strg+A = alle offenen, Esc hebt auf. Dann Hauptknopf (Haken mit Zahl, Enter) bestätigt,
  Mülleimer (Entf) verwirft, Klasse im Bereich Bearbeiten (oder Ziffer) klassifiziert alle um. Knopf „Balken mit
  Haken“ im Kopf der aktuellen Balken-Gruppe (B) dehnt die Regel auf alle Fotos des Balkens aus (Zahl am Knopf); das
  wird sofort gespeichert, Rückgängig (Knopf in der Meldung, Strg/Cmd+Z) speichert den alten Stand zurück. Auf einem
  Foto wirkt es wie jede Änderung (Speichern mit Enter). Geprüft mit Playwright auf einer Kopie von B501: 32 Risse
  zu Fuge, 110 Risse auf dem Balken verworfen und zurück (Platte geprüft), 1440 und 390 px.
- Vorlabeln per Modell (Jan 26.11.2026, docs/plan-vorlabeln.md): aufnahme/vorlabeln.py (rein, Bordmittel,
  tests/test_vorlabeln.py), Kette.vorlabeln_* (Mac), bilder.py kacheln, seite/vorlabeln.js und .css (Labeln und
  Galerie). Gerechnet auf dem Mac: Lauf holt im Hintergrund mit neurolign_abgleich.sh runter die Fotos, schneidet zu,
  kachelt wie das Training (1280 px, 256 Überlappung, Objekt zählt im Kern seiner Kachel), `yolo segment predict`
  (imgsz 1280, retina_masks, save_txt, save_conf, device mps) als eigener Prozess in der Trainings-.venv. Server holt
  fertige Balken über den Tunnel ab (GET /api/vorlabeln, Abholer alle 3 s solange ein Lauf läuft) und fügt sie in seine
  Labels ein, dann vergisst der Mac sie (/api/vorlabeln-ab). Im Mac-Modus gehen sie direkt in die Labels auf dem Mac.
  Ein Lauf auf einmal, nicht neben einem Training.
  Regeln: bestätigte und von Hand gezeichnete offene Objekte bleiben, alte offene Vorlabel (mit q) werden ersetzt, neue,
  die ein bleibendes Objekt zur Hälfte überdecken, fallen weg; neu je Objekt k, p, c, q (Modellname), ok false; von
  „vorlabel“. Alle Balken werden vorgelabelt, auch Prüfung und Nur Test (Jan 28.11.2026: Sperre aufgehoben, Vorlabeln
  und KI-Sicht sind Hilfe fürs Labeln; Prüflabels also vom Modell vorgeschlagen und von Hand geprüft).
  Modell: bestes altholz-N nach Altholz-Prüfzahl (Masken-mAP50-95; alte Läufe mit Prüfung auf Trainingsbildern zählen
  nicht), bei Gleichstand das neuere, sonst kodytek-seg1-n1280; Name klein als Etikett, anderes nur über ···.
  Klassen über den Schlüssel (Namen aus aufnahmen/altholz-N.json bzw. der data.yaml aus args.yaml) auf die feste ID.
  Bedienung: Labeln: Zauberstab im Kopf jeder Balken-Gruppe (ganzer Balken) und neben dem aktuellen Foto, Etikett und
  ··· vorn in der Bilderleiste. Galerie (Mac): Karten mit Strg/Cmd/Umschalt-Klick oder Leertaste wählen, unten Leiste
  mit Zahl, Zauberstab, Etikett, ···; dazu im ··· jeder Karte. Fortschritt je Balken als Zeichnung (gestrichelter Ring
  wartet, Tortenring Kacheln, Haken fertig, Dreieck Fehler, Schloss gesperrt), durchgestrichenes Notebook ohne Mac.
  Fertige Balken lädt Labeln neu, Fotos mit ungespeicherten Änderungen bleiben (ihr Speichern meldet den Konflikt).
  Geprüft: Tests mit yolo-Attrappe (Kacheln, Überlappung, Regeln, Sperre, Fehler, Server -> Tunnel -> Mac -> Labels
  des Servers, Mac aus); Galerie und Labeln mit Playwright auf Kopien (B002, B501) und yolo-Attrappe, 1440 und 390 px.
  Nicht geprüft: echtes yolo und Mac (Dauer, Speicher bei 48-MP-Zuschnitten, ob retina_masks-Umrisse gut aussehen),
  Abgleich runter vor dem Vorlabeln holt alle Balken (wie beim Training).
  Offen: Mac-Modus-Vorlabel eines Balkens, den der Server schon labelt, überschreibt das nächste `abgleich runter`.
  Körper für hochgeladene Balken (B501) bricht in der Galerie ab (KeyError flaeche_mm, freier Plan), schon vorher so.
- Mac einrichten für Vorlabeln (offen bei Jan, Mac-Terminal, lokal): `scp agents-user:agenten/fehlstellenscan/mac/neurolign_einrichten.sh ~/fehlstellenscan/mac/`
  und `bash ~/fehlstellenscan/mac/neurolign_einrichten.sh` (holt den neuen Code, startet launchd neu). Auf dem Mac
  müssen runs/segment/kodytek-seg1-n1280/weights/best.pt und datensaetze/kodytek-seg-1/data.yaml liegen. Achtung:
  Vorlabeln auf B501 ersetzt Felix' offene Vorlabel aus balken.py (bestätigte bleiben).
- Frischer Prüfer (26.11.): übernommen Balkenebene nur per Klick (Enter/Entf wirken dort nicht), Balkensymbol mit
  Fotozahl an Haken und Mülleimer, Rückgängig bleibt stehen, Schloss nur im Kopf, Zauberstab ohne Haken als Auslöser,
  deutlichere Auswahl. Offen aus der Prüfung: Konfidenz in der Liste nur als Warnzeichen sichtbar (Optik-Einstellung),
  doppelter Balken-Knopf (Kopf und Bearbeiten), Etikett-Platz in der Leiste.
- Raster und Zollstock in Labeln (Jan 26.11.2026 „Cm raster einstellbar, Digitalen Zollstock einblendbar
  (einmessbar)“), seite/massstab.js: Werkzeugleiste rechts neben Zoom. Raster (R) ab der linken oberen Bildecke,
  Weite 1/2/5/10 cm (am Handy nur die gewählte, Tipp schaltet weiter), jede fünfte Linie kräftiger; Raster und Weite
  merkt sich der Browser. Ohne Maßstab ist der Raster-Knopf gestrichelt und startet den Zollstock. Zollstock (L): zwei
  Klicks setzen ihn, Enden ziehen dreht und verlängert (Umschalt rastet 15°), Band ziehen verschiebt, Esc beim Setzen
  bricht ab. Mit Maßstab gelbes Band mit mm/cm-Teilung und Länge, ohne nur Linie mit px. Einmessen: echte Länge ins
  Feld neben dem Zollstock, Enter oder Haken; gespeichert je Foto als mm je Pixel des Zuschnitts in
  aufnahmen/<Balken>/einmessung.json (POST /api/foto-massstab, Mac und Server, Recht labeln; Abgleich runter holt sie
  mit). Gilt vor Plan- und Streifenbild-Maßstab; Labels bleiben unverändert (Anteile). Rückgängig in der Meldung.
  Geprüft: Tests, Playwright auf Kopien von B501 im Mac- und Servermodus, 1440 und 390 px, axe ohne Befund.
  Offen aus der Prüfung: Maßstab gilt nur je Foto (nicht für die ganze Seite übernehmbar), Einmessen auf einem Foto
  mit Maßstab ersetzt ihn ohne eigenes Zeichen (nur Rückgängig), Zollstock nicht per Tastatur setzbar.
- Raster und Zollstock in der Aufnahme (Jan 26.11.2026 „vor allem fürs Aufnehmen“, „überall die Möglichkeit, ein
  Raster einzuschalten, mit verschiedener Größe, auch den Zollstock“), app.js, Leiste unter dem Bild rechts (#massw):
  Raster-Knopf (R) schaltet die Kreuze im Livebild, beim Messen und Zuschnitt und jetzt auch auf Fotos; Mitte und
  Ecken bleiben im Livebild immer. Weite 1/2/5/10 cm statt nur automatisch (am Handy schaltet die gewählte weiter),
  das iPhone folgt der Weite, Raster aus schickt dem iPhone kein Maß. Zollstock (L, Gliedermaßstab-Symbol, Messen
  behält das Lineal): zwei Klicks, Enden ziehen, Band ziehen; Teilung aus dem Plan der Seite, „≈“ solange der
  Bildwinkel nur angenommen ist. Auf einem Foto: echte Länge in cm, Enter oder Haken übernimmt sie als Maßstab
  (/api/massstab wie Messen, gilt für den Balken). Im Livebild nur Anzeige. Geprüft mit Playwright auf einer Kopie
  (Testbalken mit Foto vom Mac), 1440 und 390 px, axe ohne Befund; Livebild mit iPhone nicht geprüft. Servermodus hat
  keine große Bildansicht (Hochladen nur Vorschaubilder), dort gibt es Raster und Zollstock nur in Labeln.
