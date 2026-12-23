# Status: Schichtplan Welle

## Zweck
Gemeinsamer Schichtplan für ein Café und eine Boulderhalle mit einer Buchhaltung. Er ersetzt Shiftbase:
Das Team trägt ein, wann es nicht kann, die Leitung teilt ein und veröffentlicht, danach wird nur noch getauscht.

## Stand (23.12.2026)
- Die Demo mit erfundenen Daten läuft unter https://schicht.jan.meldro.de (Abschnitt „Im Netz“). Noch keine echten Daten.
- Erste Rückmeldung aus dem Ausprobieren eingebaut (23.12.2026): Eintragen markiert erst und speichert danach, Vorschläge
  stehen unter jedem Tag.
- Geprüft: Tests (Regeln, Abläufe, Rechte), Bedienung mit simulierten Fingergesten in Chromium bei 390 px und mit Maus
  bei 1440 px, hell und dunkel, axe ohne Befund (außer dem blassen Original, während man es zieht).
- Nicht geprüft: echtes iPhone und Android-Gerät, echte Verträge, Kalender-Abo auf einem Handy (braucht eine Adresse im Netz).

## Ausprobieren
`.venv/bin/python app.py --demo` legt jedes Mal frische Demodaten an (Demo-Tag ist der 20.01.2027) und gibt je Person einen
Link aus. Februar ist in Planung, für März ist das Eintragen offen. Port 8798, nur 127.0.0.1, mit `--port` änderbar.

## Im Netz
Adresse der Demo: https://schicht.jan.meldro.de (Jan 23.12.2026: „auf eine von meinen Subdomains“). Der DNS-Platzhalter
`*.jan.meldro.de` zeigt schon auf den Server. Eingerichtet am 23.12.2026 als root mit `netz/einrichten.sh`: Dienst
`schichtplan.service` (User agent, Port 8798, `--demo`), Block `netz/caddy-block` in der Caddyfile, Prüfung von außen.
- Kein Passwort davor, Zugang ist der persönliche Link. Ohne Link zeigt die Seite nichts.
- Der Dienst liest den Code aus diesem Ordner: statisch/ wirkt sofort, Python nach `systemctl --user restart schichtplan`.
  Jeder Neustart setzt die Demodaten zurück, die Links bleiben gleich.
- Solange der Dienst läuft, braucht eine Demo von Hand einen anderen Port, etwa `--port 8797`.
- Zurück: `systemctl --user disable --now schichtplan`, als root /etc/caddy/Caddyfile.vor-schichtplan zurückkopieren und
  `systemctl reload caddy`. Vorher prüfen, ob in der Caddyfile seither etwas dazukam.

## Aufbau
- app.py: Server (http.server, nur Bordmittel), Routen LESEN und SCHREIBEN, statische Dateien nur aus der Liste STATISCH
- plan.py: Klasse Planer, alle Abläufe und Rechte. regeln.py: reine Prüfungen und Kosten. speicher.py: SQLite, Zugänge
- netz/: Dienst, Caddy-Block und Einrichtungsskript
- kalender.py: Kalender-Abo je Person (nur lesen). demo.py: erfundene Daten
- statisch/: eine Seite ohne Framework. Ziehen ist selbst gebaut (`ziehbar`, `hebe`, `suche`, `lasse` in app.js), weil das
  Ziehen des Browsers auf Handys nicht geht
- .venv ohne Pakete, data/ (Datenbank und Schlüssel, chmod 600) nicht im Repo

## Wie es sich verhält
- Monat der Leitung (`monat` in plan.py, `zeichneMonat` in app.js): Tipp auf den Titel wechselt zwischen Woche und Monat. Je
  Schicht ein Kästchen, gefüllt = besetzt, umrandet = noch nicht veröffentlicht, gestrichelt = offen; am Rechner mit Name und
  Zeit. Ein Tag öffnet seine Woche, eingeteilt wird nur dort. Kopf, Tausche und Nachrichten teilen sich beide Ansichten.
- Unter jedem Tag mit offenen Schichten steht, wer kann (`_vorschlaege` in plan.py): wer ohne Hinweis passt zuerst, darin
  die mit den meisten offenen Stunden. Wer nur zu einer Zeit kann, trägt sie dabei („ab 14“). Wer nicht kann oder an dem Tag
  gesperrt ist, fehlt. Höchstens sechs, der Rest hinter „+n“. Ziehen, oder Person antippen und dann die Schicht.
- Eintragen: Tag antippen oder mehrere überstreichen markiert nur. Erst eines der drei Felder darunter speichert (kann, nur zu
  einer Zeit, kann nicht). Die Felder sehen aus wie der Tag danach im Monat.
- Mit dem Finger hebt kurzes Halten oder seitliches Ziehen an, senkrecht bleibt Scrollen.
- Leitung zieht eine Person auf eine Schicht, eine Schicht auf eine Person, auf eine andere Schicht (Personen tauschen), auf
  einen anderen Tag oder seitlich auf eine andere Uhrzeit. Antippen kann alles außer Tauschen in einem Schritt auch.
- Beim Ziehen zeigt jedes Ziel, ob es passt, einen Hinweis hat oder gesperrt ist. Die Entscheidung trifft immer der Server.
- Gesperrt: doppelt eingeteilt, über 10 h am Tag, zu wenig Ruhezeit, Jugendschutz. Alles andere ist nur ein Hinweis, die
  Leitung entscheidet (auch bei „kann nicht“).
- Geprüft wird immer über beide Betriebe hinweg.
- Die Leitung arbeitet an einer eigenen Fassung. Das Team sieht Änderungen erst nach dem Veröffentlichen. Schichten mit Rand
  kennt das Team noch nicht, gefüllte sind veröffentlicht.
- Durchgestrichenes Auge am Namen: Die Person war seit Beginn des Fensters nicht da, „kann“ ist also nicht sicher.
- Kein Eintrag heißt „kann“. Ist das Fenster zu, kann niemand aus dem Team mehr etwas eintragen. Standard ist die zweite
  Woche des Vormonats.
- Aus einem veröffentlichten Plan kommt man nur per Tausch: Kollegin oder Kollege sagt zu, dann bestätigt die Leitung.
- Nachrichten verschickt niemand automatisch: Der Text liegt bereit und wird übers Teilen-Menü des Handys verschickt.
- Hell oder dunkel folgt dem Gerät.

## Entscheidungen
- Dezember 2026, Jan: eigener Bau statt Shiftbase, eine Oberfläche für beide Betriebe.
- Dezember 2026, Jan: keine iPhone-Kurzbefehle, persönlicher Link im Browser reicht.
- Dezember 2026, Jan: Ziehen und Bedienung am Handy auf hohem Niveau.
- Nicht gebaut: Warenwirtschaft, Stempeluhr, automatische Verteilung, Chat, Urlaubsverwaltung, Bewertung von Mitarbeitenden.

## Offene Punkte
1. Echter Betrieb: Dienst ohne `--demo`, erste Leitung anlegen, Datensicherung für data/. Nur nach Jans Okay.
2. Auf echten Handys weiter ausprobieren, vor allem Halten und Ziehen in Safari.
3. Mit dem Betreiber klären: eine Firma oder zwei (Minijob-Grenze, Arbeitszeit), wer leitet welchen Betrieb, echte
   Schichten, Verträge und Löhne. Echte Daten nie ins Repo.
4. Personenbezogene Daten des Teams: vor dem echten Betrieb klären, wer verantwortlich ist und wo die Daten liegen.
5. Stempelzeiten der Kasse einlesen, sobald das Format bekannt ist. Der Export enthält bis dahin nur geplante Stunden.
6. Rechtswerte stehen in regeln.py (`WERTE`) und müssen jedes Jahr geprüft werden (Mindestlohn, Minijob-Grenze, Umlagen).
   Die Aufschläge für Festangestellte (22 %) und Werkstudenten (11 %) sind Schätzwerte. Keine Rechtsberatung.

## Gelernte Regeln
- (noch keine)
