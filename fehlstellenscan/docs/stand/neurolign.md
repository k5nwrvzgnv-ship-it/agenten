# Neurolign (Labeln- und Trainingsseite)

Aus STATUS.md ausgelagert (09.12.2026), Text unverändert. Aktueller Stand und offene Punkte: ../../STATUS.md.

## Neurolign-Server (ab 26.11.2026)
- Jans Wahl 26.11.2026 nachts: Neurolign läuft zusätzlich auf dem Server, immer an, für Henri und Felix; Server ist
  Hauptablage für Fotos und Labels, Training bleibt auf dem Mac. Adresse https://neurolign.meldro.de, Passwort je Person
  (Caddy basicauth jan, henri, felix). Plan: docs/plan-neurolign-server.md, Jans Schritte: docs/neurolign-einrichten.md.
- Stand 26.11.2026 morgens: Dienst fehlstellenscan-neurolign läuft (Vorlage systemd/, 127.0.0.1:8796, MemoryMax 768M,
  OnFailure=ausfall@), Ablage data/neurolign/aufnahmen. Passwörter in .env (NEUROLIGN_PASSWORT_JAN/_HENRI/_FELIX),
  Caddy-Block data/caddy-neurolign.txt (Hashes). DNS und Caddy eingerichtet (26.11.), https://neurolign.meldro.de
  antwortet 401 ohne Passwort, Jan ist angemeldet. Passwörter an Henri und Felix gibt Jan selbst weiter.
- Oberfläche = Klon der Mac-Oberfläche (Jan 26.11.2026 abends „einfach ein clon“): dieselben Seiten Aufnahme,
  Galerie, Körper, Labeln, Training, dieselben Wege (server.mac_wege), /api/stand im Mac-Format ohne iPhone-Adressen.
  Auslösen und Kamera melden auf dem Server „iPhone nicht verbunden“ (iPhone-Wege /h/ und /live.jpg gibt es dort
  nicht); Fotos kommen über „Foto vom Mac“ (···) in einen Abschnitt. Teil in der Galerie: gilt auf dem Mac (Tunnel)
  und wird bei Erfolg auch auf dem Server gesetzt. Die frühere Seite Hochladen ist entfernt (/api/hochladen bleibt).
  Jan 26.11.2026 nachts: Aufnahme mit dem iPhone nur am Mac, die Domain dient zum Labeln. iPhone über die Domain
  ginge nur mit drei Änderungen (App nimmt nur http, Caddy-basicauth auch auf /h/, Server sperrt /h/), verworfen.
  Galerie auf dem Server versucht für rein hochgeladene Balken (B501) einen Körper; koerper.py scheitert dort an
  fehlendem flaeche_mm (nur Logeintrag, Vorschlag: vorher abfangen, nicht umgesetzt).
  Offen: Balken löschen auf dem Server löscht nicht auf dem Mac (Abgleich lässt fremde gleicher ID stehen); Körper
  auf dem Server rechnet in der Grenze von 768 MB, mit großen Fotos ungeprüft; Seiten im Browser auf der Domain nicht
  angesehen (nur Auslieferung und Tests geprüft).
- Code: server.py --server (gleiches Programm wie auf dem Mac, Mac-Modus unverändert), zugang.py (Rechte, rein,
  tests/test_neurolign_server.py). Nutzer kommt aus X-Nutzer, die Caddy setzt; geglaubt nur von
  127.0.0.1 mit Host neurolign.meldro.de. POST nur mit Origin https://neurolign.meldro.de und X-Aufnahme. Henri und
  Felix dürfen alles wie Jan (vollwertige Kollegen, Jan 26.11.2026): anlegen, hochladen, labeln, Fotos verwerfen,
  Maße ändern, Training starten. iPhone-Wege und Kodytek-Auswahl gibt es im Servermodus nicht.
- Training vom Server, gerechnet auf Jans Mac (Jan 26.11.2026 „so bauen“): tunnel.py. Der Mac hält per launchd
  (de.meldro.neurolign, mac/neurolign_dienst.sh, eingerichtet mit mac/neurolign_einrichten.sh) Neurolign mit
  --tunnel-port 8766 (zweiter Eingang nur 127.0.0.1, nur GET/POST /api/training, /api/abbrechen, /api/teil, nur mit
  Kopfzeile X-Tunnel = NEUROLIGN_TUNNEL_SCHLUESSEL aus .env beider Seiten) und ssh -R 127.0.0.1:8797 zum Server offen,
  dazu caffeinate -s (wach nur am Netzteil). Der Server reicht diese Wege an 127.0.0.1:8797 weiter (--mac-port,
  --env); Mac nicht da: 503 mit mac:false, die Seite zeigt ein durchgestrichenes Notebook und sperrt den Start.
  Vor jedem Start (auch lokal am Mac) holt Neurolign mit --abgleich die Labels vom Server (neurolign_abgleich.sh
  runter); scheitert das, startet kein Training. Ergebnis und Läufe bleiben auf dem Mac.
  Geprüft: Tests mit Mac, Eingang und Server in einem Prozess; Seite gerendert mit und ohne Mac, axe ohne Befunde.
  Nicht geprüft: echter Mac, launchd, ob sshd auf dem Server -R erlaubt (zeigt neurolign_einrichten.sh am Ende),
  ssh unter launchd ohne Passwortabfrage. neurolign_einrichten.sh lief am 27.11.2026 auf dem Mac durch (Tunnel steht);
  Neurolign läuft dort jetzt als Dienst, neuer Code: rsync aufnahme/ (ohne app/), dann launchctl kickstart -k gui/$(id -u)/de.meldro.neurolign.
- Hochladen: Seite auf dem Balkenbild wählen, Fotos einzeln hoch (je höchstens 40 MB, Caddy 50 MB). Hochgeladene Seiten
  haben einen freien Plan (frei, ohne Abschnitte, ohne Zuschnitt, Maße in Pixeln); Fotobox-Seiten nimmt der Server
  nicht an, der Mac zeigt freie Seiten ohne Plan und fotografiert dort nicht. JPEG, PNG und HEIC (pillow-heif in
  requirements.txt, Arbeit vom 28.11., noch uncommittet). Server vergibt Balken ab B501 (Mac ab B001).
- Fotos verwerfen (Jan 28.11.2026): im Browser alle Fotos, auch Fotobox (z. B. nur schwarzer Hintergrund), Entf in der
  Bilderleiste, Strg Z holt zurück. Server: Werk.fotobox_weg/fotobox_zurueck (Datei nach verworfen/, Eintrag mit von
  und Zeit in geloescht). Der Abgleich runter bringt es auf den Mac. Lücke: abgleich hoch schickt einen Fotobox-Balken
  neu, solange der Server für ihn noch keine Labels hat, dann wäre das Foto wieder da.
- Labels tragen von (Name). Speichern schickt den geladenen Stand mit; hat inzwischen jemand anderes gespeichert, kommt
  ein Fehler mit Namen statt stillem Überschreiben (auch im Mac-Modus).
- Herkunft der Labels (Jan 28.11.2026 „zurückverfolgbar zur labelnden bzw. korrigierenden Person“): jedes Objekt trägt
  a (angelegt von: Name, "vorlabel" oder auf dem Mac "mac") und g (zuletzt geändert von), kette.herkunft_setzen
  vergleicht mit dem alten Stand (Umriss auf 1e-4 gerundet). Jedes Speichern und Vorlabeln hängt den ganzen Stand mit
  Zeit und Name an labels/<Foto>.verlauf.jsonl (nur anhängen). Labels von vor dem 28.11. haben kein a. a kommt vom
  Browser zurück und ist nicht fälschungssicher, g und der Verlauf schon (Name aus der Anmeldung). Oberfläche zeigt
  a und g noch nicht. labeln.js reicht a und g im Mac-Pfad durch (eine Zeile, liegt mit der offenen Live-Arbeit
  uncommittet in labeln.js).
- Kodytek-Auswahl auf dem Server (Jan 26.11.2026 „immer die Randfälle Kodytek auf der Domain“): abgleich hoch schickt
  die ausgewählten Bilder mit Originalumrissen nach aufnahmen/kodytek/quelle/{images,labels}/<teil>/, Korrekturen
  und einmessung.json mit --ignore-existing, auswahl.json zuletzt; runter holt kodytek/labels und einmessung.json.
  kette.kodytek_bild nimmt den Mac-Pfad aus auswahl.json oder die Kopie in quelle/. Lokal mit nachgestelltem ssh
  durchgespielt, mit dem echten Mac noch nicht. Offen bei Jan: neues Skript auf den Mac holen und hoch laufen lassen.
- Abgleich: mac/neurolign_abgleich.sh hoch (neue Fotobox-Balken auf den Server; lässt Balken mit Labels auf dem Server
  und fremde gleicher ID aus) und runter (alle Balken vom Server auf den Mac, ohne zuschnitt/, einstellungen.json und
  teile.json; fremde gleicher ID bleiben auf dem Mac). Lokal mit nachgestelltem ssh durchgespielt, nicht mit dem echten Mac.
- Geprüft: Tests; Dienst lokal (403 ohne Nutzer); Probe-Caddy ohne root auf Port 18950 mit dem echten Block (401 ohne und
  mit falschem Passwort, Henri bleibt Henri trotz eigener X-Nutzer-Kopfzeile); Seiten gerendert 1440 und 390 px als henri
  und jan, axe ohne Befunde. Nicht geprüft: echtes HTTPS und Zertifikat (erst nach DNS), Hochladen vom iPhone (HEIC?),
  Fotobox-Balken vom Mac auf dem Server (Fotos der iPhone-App als HEIC wären dort nicht zuschneidbar).
- Offen: Datenschutz: Fotos liegen bei
  Contabo, Henri und Felix sehen alle Balken.

## Neurolign: Nachtschicht 01.12.2026 (Jan: Nutzbarkeit, Ladezeiten, Face-Login, Cyberpunk)
- Offen für Jan: (1) Anmeldung umstellen, zwei Schritte mit root für Caddy: docs/neurolign-anmeldung.md. Bis dahin
  läuft alles wie vorher (Caddy-basicauth), die neue Anmeldung ist gebaut, getestet und schlummert hinter --anmeldung.
  (2) Face ID am echten iPhone/Mac/Windows ausprobieren (geht erst nach der Umstellung, Passkeys nur unter der echten
  Adresse). (3) Henri und Felix entscheiden selbst, ob sie ein Gerät einrichten (Gesicht bleibt auf dem Gerät).
- Face-Login = Passkey (WebAuthn), kein neues Paket: aufnahme/anmeldung.py (CBOR, P-256- und RSA-Prüfung von Hand,
  gegengeprüft mit cryptography, Passwort scrypt aus der .env, Sitzungen 30 Tage, Sperre nach 8 Fehlversuchen),
  tests/test_anmeldung.py (23). server.py --anmeldung: X-Nutzer zählt nicht mehr, Seiten leiten nach /anmelden,
  API 401, Cookie __Host-nl (HttpOnly, Secure, SameSite=Lax). Ablage data/neurolign/zugang/ (0600). Seite
  anmelden.html/css/js (Scanner = Neurolign-N mit Ecken; scannen Lichtlinie, Erfolg N verbindet sich grün, Fehler rot
  mit Ruck, einrichten pink), sitzung.js in allen Seiten (Kontoknopf rechts oben: Geräte, hinzufügen, entfernen,
  abmelden; 401 führt zur Anmeldung und zurück). Kamera-Gesichtserkennung auf dem Server (OpenCV YuNet/SFace) wäre
  ohne neues Paket gegangen, braucht aber Modelldateien aus dem Netz und speichert Gesichtsmerkmale: verworfen.
- Ladezeiten: ETag und 304 für Seiten, Skripte, Fotos (aus Zeit und Größe, ohne Lesen) und API-Listen, Cache-Control
  private, no-cache; zweiter Besuch Labeln 3,2 MB -> 9 kB, Training 3,1 MB -> 5 kB. kette: bild() und klassen_zahl()
  je Datei gemerkt (stempel = mtime, Größe, Inode): /api/bilder warm 1,8 s -> 0,07 s, /api/klassen 0,46 -> 0,01 s.
  Tunnel: Mac schläft (sshd hält den Port, keine Antwort) kostete jede Seite 15 s; jetzt nach dem ersten Fehlschlag
  sofort 503, ein Faden fragt alle 15 s nach (tunnel.MERKEN_S, PROBE_S, LESEN_S 8 s für GET). Warteschlange des
  Servers 64 statt 5. Labeln lädt Klassen und Bilder gleichzeitig und das nächste und vorige Foto im Hintergrund vor:
  Bild ab bei 20 Mbit/s 0,1 s statt etwa 1 s.
- Nutzbarkeit: Labeln speichert ein nie gespeichertes Foto ohne Befund erst beim zweiten Enter (Hinweis), Enter zählt
  0,6 s nach dem Öffnen nicht (behebt den offenen Fehler „zweites Enter speichert leer“). Tastenübersicht mit ? oder
  Tastatur-Knopf (tasten.js). Körper ohne Maße zeigt nichts statt „null × null × null mm“. Trainingsseite ohne Mac
  dimmt nur die Haken, Zahlen bleiben lesbar (axe-Befund behoben).
- Neon (neon.css, neon.js, alle Seiten): Markierung und Cursor cyan, Scrollleisten dunkel, Logo zieht bei Berührung
  das N in Cyan nach, Lichtlinie über die Bühne beim Laden und einmal beim Speichern (Ereignisse nl-laedt,
  nl-gesichert aus labeln.js), dreimal aufs Logo: 2,5 s Netrunner-Flackern. Bewegung nur bei Zustandswechsel,
  prefers-reduced-motion aus.
- Geprüft: Tests (Anmeldung, Servermodus mit Anmeldung, 304, schlafender Mac), Testinstanz auf einer Kopie der echten
  Daten, Anmeldung Ende zu Ende mit virtuellem Authenticator bei 1440 und 390 px, axe auf allen Seiten ohne Befund.
  Prüfer in frischem Kontext (12 Befunde), eine Korrekturrunde: Werkzeugleiste in Labeln springt beim ersten
  Bestätigen nicht mehr (Rückgängig, Wiederholen, Speichern halten den Platz), Abmelden führt nach der Anmeldung
  zurück auf die Seite, Passkey entfernen mit Rückgängig (eine Stunde), Kontoknopf auf allen Seiten rechts oben,
  Tasten-Knopf auf Touchgeräten aus, Übersicht sagt bei S „Speichern, weiter“, Kopf „Objekte“ am Handy nicht mehr
  durchgestrichen. Nicht geprüft: echtes Gerät mit Face ID, echter Mac im Tunnel.
- Offen aus der Prüfung (Vorschläge, nicht umgesetzt): (a) Zählungen widersprechen sich: Galerie-Tooltip „0 von 101
  gelabelt“ gegen Labeln „1/101 fertig“ (B004 17/45 gegen 19/45); Training „Altholz 0 Bilder“ ohne Mac statt „—“.
  (b) Etiketten verdecken einander und Befunde (A.12 unter A.10/A.11), am Handy besonders; Vorschlag versetzen oder
  am Handy nur das gewählte beschriften. (c) Enter springt im Ausschnitt zum nächsten offenen Objekt statt in
  Listenreihenfolge (so gewollt seit Jan 28.11.2026, Prüfer fand A.04 übersprungen). (d) Aufnahme am Handy: Auslöser
  unter dem sichtbaren Bereich. (e) Bilderleiste: „Mac nicht erreichbar“-Symbol 27 Mal, „kein Modell ···“ doppelt,
  Balkennamen abgeschnitten. (f) Kopf am Handy auf Aufnahme, Galerie, Training dreizeilig, Labeln kompakt. (g) Leeres
  Foto: drei verschiedene Hinweistexte; Vorschlag ein Zustand, zweiter Schritt als Zeichnung am Hauptknopf.

## Neurolign: Trainingsseite mit Modellregister (Jan 30.11.2026)
- Anlass (Jan 30.11.): Kreuz- und Nachtläufe gingen nur per Terminal. Die Seite soll zeigen, welche Daten bereitstehen,
  wie man sie aufteilt (mit Hilfe), welche Modelle es gibt, was sie können und was in sie eingeflossen ist (auch
  Labelstand), und wie man Modelle durch Weitertrainieren kombiniert. Keine Vorgaben aus dem Wochenende fest verdrahtet.
- aufnahme/modelle.py (Bordmittel, tests/test_modelle.py): Fingerabdruck je Foto (Klasse und Umriss auf 1e-4, ohne
  ok/a/g/m), Datenstand eines Modells (aus aufnahmen/altholz-N.json; bei kreuz-/nacht-Läufen aus der data.yaml und
  dem Verlauf der Labels zur Bauzeit des Datensatzes), Vergleich mit heute (gleich, geaendert, teil, weg, neu,
  unbekannt), alle Abschlusstabellen eines Logs (Training, dann Härtetest), Prüf- und Härtetest-Menge mit Kennung
  (Hash der Fotonamen), Prüfliste zur Aufteilung und Vorschlag (gierig mit Tausch, je Klasse nahe 20 % Prüfung,
  feste, Nur Test und Raus bleiben; ohne Härtetest wird erst einer mit etwa 15 % gezogen).
- kette.py: daten() (je Balken Teil, fest, fertig, offen, Objekte je Klasse; jetzt = Fingerabdrücke; gemerkt je
  Labeldatei), register() (alle runs/segment/*/weights/best.pt, Logs aus aufnahmen/ oder datensaetze/*/plaene/),
  starten nimmt start (Grundmodell yolo11n/s/m-seg oder eigener Lauf = weitertrainieren) und epochen (60 oder 150 mit
  patience 50). Jedes Training baut die fertigen Fotos der Balken „Nur Test“ als images/test und haerte.yaml mit und
  prüft best.pt danach darauf (Zustand „haerte“, Log aufnahmen/altholz-N-haerte.log). bilder.py: Teil test.
- Wege: GET /api/daten (immer lokal, auf dem Server aus der Hauptablage), GET /api/modelle (Mac: Register mit
  Vergleich; Server: durch den Tunnel, letzter Stand in aufnahmen/modelle-mac.json, Vergleich gegen die Labels des
  Servers, ohne Mac mac:false und stand_vom). tunnel.WEGE um GET /api/modelle ergänzt.
- Seite training.html/js/css: links Daten (Teilleiste, Prüfliste, Vorschlag mit Haken und Rückgängig, Klassen je
  Teil, Balken mit Teil oder Schloss), rechts neues Training und Modellliste (sortierbar nach Zeit oder Güte; Güte =
  Masken-mAP50-95 auf dem Härtetest, Recall der vier häufigsten Klassen mit Balken, bestes je Klasse umrandet,
  andere Härtetest-Menge blass), Detail mit Stammbaum, Kurve, R/P je Klasse für Prüfung und Härtetest, Datenstand
  als Kästchen je Foto, Knopf Weitertrainieren. Teilfarben: Training hell, Prüfung cyan, Nur Test magenta.
- Befund an echten Daten (Kopie): 14 der bestätigten Fotos gelten gegenüber den Kreuzläufen als „Label geändert“,
  weil das Zusammenlegen von Ast tot in Ast die Labels ohne Verlaufseintrag umgeschrieben hat (echte Änderung).
- Geprüft: 413 Tests (neu: test_modelle, Kette mit Härtetest/Start/Weitertrainieren, Server ohne Mac), ruff;
  Seite an einer Kopie der echten Labels und der 18 Läufe (Prüfmengen aus plan.json nachgebaut) bei 1440 und 390 px
  gerendert, axe ohne Befund. Nicht geprüft: echter Mac (Logs und data.yaml dort, yolo val auf dem Härtetest),
  Dienst auf dem Server nicht neu gestartet (Python-Änderung wirkt erst nach Neustart, Seite sofort).
- Offen (Vorschläge): Nachprüfen alter Modelle auf dem heutigen Härtetest (damit alle vergleichbar bleiben, Klassen
  der Modelle müssen dafür zugeordnet werden); Kreuzprobe (kreuz.py) als Lauf von der Seite; Zusammenlegen von
  Klassen fürs Training wählbar; Notiz je Modell; Vorlabel-Modell direkt aus dem Detail wählen.

## Neurolign: Übergabe an Henri und Felix, Barrierefreiheit (28.11.2026)
- Zugänge stehen: /etc/caddy/Caddyfile hat den Block neurolign.meldro.de mit basicauth jan, henri, felix (bcrypt),
  Passwörter in .env (NEUROLIGN_PASSWORT_*). Am 28.11. geprüft: alle drei melden sich an (200), ohne 401.
  Passwörter gibt Jan selbst weiter. Übergabetext: docs/neurolign-uebergabe.md, Bedienung: docs/neurolign-anleitung.md.
- Rüdiger beantwortet Bedienungsfragen aus docs/neurolign-anleitung.md (Ordnerbeschreibung und eine Zeile in
  gruppe_logik.ROLLE, Test test_neurolign_anleitung_lesbar), Dienst am 28.11. neu gestartet. Bei neuen Knöpfen
  die Anleitung mitpflegen.
- Barrierefreiheit geprüft an einer lokalen Kopie im Servermodus (zwei Balken, Playwright mit axe, 1440/390/720/320 px,
  Tastatur): axe ohne Befund auf Aufnahme, Galerie, Labeln, Körper, Training, ···-Menü und KI-Sicht-Klappe; kein
  Überlauf bei 200 % Zoom und 320 px; alle Knöpfe erreichbar, Fokus sichtbar, Esc schließt Menüs.
  Behoben: ···-Menü ist ein Dialog mit Umschaltknöpfen (aria-pressed) statt role=menu (aria-required-children),
  aria-expanded wird bei jedem Schließen zurückgesetzt, Fokus bleibt nach der Modellwahl am ···-Knopf, KI-Sicht-Klappe
  hält Tab zwischen Haken und Kreuz und schließt mit Esc auch bei Fokus außerhalb; Touch-Ziele am Handy 44 px
  (Navigation, Aufnahme-Knöpfe, Körper). Dateien: vorlabeln.js/.css, stil.css, labeln.css, koerper.css (uncommittet).
- Offen (Vorschläge an Jan): Körper ohne Maße behoben 01.12.2026; Galerie-Auswahl wird nur über den Namen der Karte angesagt („gewählt“), nicht als Zustand; Anleitung
  von Henri und Felix gegenlesen lassen. Nicht geprüft: echter Bildschirmleser (nur Rollen und Namen per axe).
