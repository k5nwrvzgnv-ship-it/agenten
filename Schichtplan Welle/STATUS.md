# Status: Schichtplan Welle

## Zweck
Gemeinsamer Schichtplan für ein Café und eine Boulderhalle mit einer Buchhaltung. Er ersetzt Shiftbase:
Das Team trägt ein, wann es nicht kann, die Leitung teilt ein und veröffentlicht, danach wird nur noch getauscht.

## Stand (26.12.2026)
- Echter Betrieb unter https://schicht.jan.meldro.de seit 23.12.2026 (Jan: „Ja, umschalten“). Erste Leitung ist Malte, für
  beide Betriebe (über den Einladungslink, der für Jan angelegt war, Eintrag am selben Tag umbenannt). Jan hat
  seit 24.12.2026 einen eigenen Zugang als Mitarbeiter im Café, ohne Leitung.
- Das Eintragen für Januar 2027 war beim Start schon zu (Standard: zweite Woche des Vormonats). Auf Jans Wunsch am 25.12.2026
  direkt in den Daten bis So 27.12.2026, 23:59 verlängert, für Café und Halle. Im Protokoll steht Jan als Auslöser.
- Erste Rückmeldung aus dem Ausprobieren eingebaut (23.12.2026): Eintragen markiert erst und speichert danach, Vorschläge
  stehen unter jedem Tag.
- Anmeldung für das Team ist gebaut (Jan 23.12.2026, Abschnitt „Anmeldung“).
- Geprüft: Tests (Regeln, Abläufe, Rechte, Anmeldung mit nachgebautem Passkey). Am 25. und 26.12.2026 komplett aus beiden Sichten in
  Chromium, Safari-Technik (WebKit) und Firefox, Ergebnis und offene Fehler im Abschnitt „Prüfung“.
- Passkey: am 24.12.2026 hat sich die erste Person mit ihrem eigenen Gerät eingerichtet, das klappt also.
- Nicht geprüft: Chrome auf dem Mac, Ziehen, Zeitrad und Teilen-Menü auf einem echten iPhone oder Android-Gerät,
  echte Verträge, Kalender-Abo auf einem Handy.

## Ausprobieren
`.venv/bin/python app.py --demo` legt jedes Mal frische Demodaten an (Demo-Tag ist der 20.01.2027) und gibt
Nutzernamen und Passwort aus. Emil und Hanne haben noch keinen Zugang, an ihnen lässt sich die Einladung ausprobieren. Februar ist in Planung, für März ist das Eintragen offen. Port 8798, nur 127.0.0.1, mit `--port` änderbar.

## Im Netz
Adresse: https://schicht.jan.meldro.de (Jan 23.12.2026: „auf eine von meinen Subdomains“). Der DNS-Platzhalter
`*.jan.meldro.de` zeigt schon auf den Server. Eingerichtet am 23.12.2026 als root mit `netz/einrichten.sh`: Dienst
`schichtplan.service` (User agent, Port 8798), Block `netz/caddy-block` in der Caddyfile, Prüfung von außen.
- Ohne Anmeldung zeigt die Seite nichts außer den Feldern zum Anmelden.
- Der Dienst liest den Code aus diesem Ordner: statisch/ wirkt sofort, Python nach `systemctl --user restart schichtplan`.
  Achtung, hier arbeitet das Team: erst in einer Kopie des Ordners bauen und prüfen, dann übernehmen und sofort neu starten.
  Ein Neustart lässt Daten und Anmeldungen, wie sie sind. Ändert sich eine Tabelle, braucht die Datenbank eine Umstellung
  (`CREATE TABLE IF NOT EXISTS` ändert keine vorhandene).

## Anmeldung
- Ablauf: Leitung öffnet „···“, Team, und tippt neben dem Namen auf die Person mit Plus. Der Link (`/#e=…`) gilt einmal und 7 Tage,
  verschickt wird er übers Teilen-Menü. Die Person richtet Face ID, Fingerabdruck oder Passkey ein oder wählt Nutzername und Passwort.
  Danach meldet sie sich damit an. Unter „···“, Zugang kommt das jeweils andere dazu.
- Handy weg oder Passwort vergessen: Leitung öffnet die Person, Kreispfeil, neuer Link. Der alte Zugang (auch Kalender-Link und alle
  Geräte) endet, sobald der neue eingerichtet ist. Wer aus dem Team genommen wird, ist sofort abgemeldet.
- Krone am Namen heißt: leitet diesen Betrieb. Vergeben und nehmen kann das jede Leitung des Betriebs, nur nicht bei sich selbst.
  „Nur Leitung“ statt Vertragsart: plant mit, steht aber selbst nicht im Plan.
- Einladen darf nur, wer alles leitet, was die Person leitet. Sonst käme die Café-Leitung über einen neuen Link an die Halle.
- Kommt keine Leitung mehr hinein: `ssh agents-user 'cd "/home/agent/agenten/Schichtplan Welle" && .venv/bin/python app.py --einladen "NAME"'`
- Technik (anmeldung.py): Einladung und Sitzung nur als Hash gespeichert, Passwörter mit scrypt, Passkey-Unterschrift prüft
  openssl. Sitzung 30 Tage ab der letzten Nutzung, höchstens 180. Cookie `__Host-`, HttpOnly, SameSite=Strict. Schreiben nur mit
  passendem Origin, weil alle Seiten unter meldro.de für den Browser zusammengehören. 10 Versuche je Name und 30 je Adresse in 15 Minuten.
- Passkeys hängen an der Adresse (`ADRESSE` in app.py). Zieht die Seite um, braucht jede Person eine neue Einladung.

## Daten und Sicherung
Erster Schritt für die Leitung: Schichten der Woche und Team anlegen, weitere Leitungen bestimmen (Krone), alle einladen.
Die Daten liegen in data/schichtplan.db. Der Server legt jeden Tag eine geprüfte Kopie in data/sicherung/ ab und behält 30. Klappt
das nicht, bekommt Jan eine Meldung. Eine Kopie außerhalb des Servers gibt es noch nicht.
Zurückspielen: Dienst anhalten, data/schichtplan.db samt -wal und -shm beiseitelegen, die Kopie als data/schichtplan.db ablegen, starten.
- Solange der Dienst läuft, braucht eine Demo von Hand einen anderen Port, etwa `--port 8797`.
- Zurück: `systemctl --user disable --now schichtplan`, als root /etc/caddy/Caddyfile.vor-schichtplan zurückkopieren und
  `systemctl reload caddy`. Vorher prüfen, ob in der Caddyfile seither etwas dazukam.

## Aufbau
- app.py: Server (http.server, nur Bordmittel), Routen LESEN, SCHREIBEN, KONTO und TUER (ohne Anmeldung), tägliche Sicherung, statische Dateien nur aus der Liste STATISCH
- plan.py: Klasse Planer, alle Abläufe und Rechte. regeln.py: reine Prüfungen und Kosten. speicher.py: SQLite, Sicherung.
  anmeldung.py: Einladung, Passkey, Passwort, Sitzung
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
- Tauschen (Jan 24.12.2026): Zeichen mit zwei Pfeilen an der eigenen Schicht. Pfeil am Namen heißt abgeben, die Felder darunter
  sind Schichten dieser Person, gegen die man tauschen kann (`kollegen` in plan.py, `tauschBlatt` in app.js). Gezeigt wird nur, was
  für beide passt, höchstens 28 Tage entfernt und im selben Betrieb. Beide Seiten werden bei Zusage und Bestätigung noch einmal
  geprüft und in einem Schritt getauscht. Eine Schicht steckt immer nur in einer Anfrage. Ändert die Leitung eine der beiden, endet sie.
- Die App benachrichtigt niemanden: Wer fragt, schickt die Bitte selbst übers Teilen-Zeichen an der wartenden Schicht.
- Ist das Eintragen zu, sind die Tage im eigenen Monat keine Felder mehr, und am Schloss steht, bis wann es offen war.
- Nachrichten verschickt niemand automatisch: Der Text liegt bereit und wird übers Teilen-Menü des Handys verschickt.
- Hell oder dunkel folgt dem Gerät.

## Prüfung (25. und 26.12.2026)
Geprüft wurde eine Kopie mit erfundenen Namen in Chromium, WebKit (Technik von Safari, auf dem Server) und Firefox, nie die echte App:
alle Wege der Leitung und des Teams, zehn Geräte und Lagen (Handy, iPad, Rechner, hoch, quer, hell, dunkel), Zoom, Tastatur, axe,
langsames und abgebrochenes Netz, zwei Tabs, zwei Leitungen, abgelaufene Sitzung und Links, Monats- und Jahreswechsel, 38 Personen.
Rechte: Mitarbeitende kommen auch direkt an der Schnittstelle an keine Aktion der Leitung und an keine Löhne.
Dazu Zufallstests: rund 31.000 Abläufe mit Nachrechnen, rund 4.300 Bedienschritte in der Oberfläche, 6.800 Unsinnsanfragen, acht
Personen gleichzeitig. Mit der endgültigen Kopie bleibt davon kein Befund.

Die Lösungen für 1 bis 14 sind gebaut und in der Kopie geprüft, aber **noch nicht eingebaut** (Jan hat zugestimmt, geplant für Mo 28.12.
nach der Frist): `/home/agent/schichtplan-pruefung-2026-12-25/loesungen.patch`, Prüfskripte daneben in `skripte/`. Einbauen: Patch in
einer Kopie anwenden, Tests laufen lassen, übernehmen, sofort neu starten. Keine Änderung an den Tabellen. Mit dem echten Datenstand
(nur gelesen) zeigen alte und neue Fassung in allen 92 Ansichten dasselbe.
1. Zeit- und Datumsfelder speichern beim Tippen nach der ersten Ziffer: „1030“ wird zu 1 Uhr (Chrome und Firefox).
2. Jugendschutz geht verloren, wenn eine Person unter 18 über den Namen in den zweiten Betrieb kommt und das Datum dort leer bleibt.
3. Nach einer Fehlermeldung in einem Blatt gehen Ziehen und weitere Meldungen nicht mehr, bis die Seite neu geladen wird.
4. Langsames Netz, schnelles Umschalten: Der Knopf zeigt Café, darunter stehen die Schichten der Halle.
5. Zwei Leitungen überschreiben sich ohne Hinweis.
6. Feld ändern und sofort weitertippen: Der zweite Tipp geht verloren. Bei langsamem Netz geht ein geschlossenes Blatt wieder auf.
7. Monat des Teams: halbe Stunden abgeschnitten, bei zwei Schichten am Tag steht nur eine da.
8. Kleine Handys: Nach dem Antippen eines Tages liegt die Auswahl unter dem Bildrand.
9. Ohne Netz geblättert: Danach springt „weiter“ zwei Wochen.
10. Wochenschicht löschen, neue anlegen: Die neue fehlt an allen Tagen, an denen die alte schon besetzt war (Nummer doppelt vergeben).
11. Wochenschicht löschen und Person aus dem Team nehmen: ein Tipp, kein Zurück. Jetzt über „Rückgängig“, den Zugang gibt es nur neu.
12. „Kann 18 bis 2 Uhr“ wird abgelehnt, die Eingabe ist weg.
13. iPhone-Zeitrad: Meldet es jede Drehung, speichert die App jedes Mal. Nur nachgestellt, am echten iPhone nicht gesehen.
14. Unsinnige Anfragen an die Schnittstelle: Serverfehler statt klarer Absage, Datum in fremder Schreibweise wird angenommen.

Noch ohne Lösung, erst entscheiden:
- Kein Hinweis, wenn ein Lohn ab Januar unter dem neuen Mindestlohn liegt.
- „Nur Leitung“ ist nicht mehr wählbar, sobald die Person einmal einen Vertrag hatte.
- Schriftgröße des Browsers wirkt nicht. Mit der Tastatur sind es vom Tag bis „Kann nicht“ bis zu 31 Schritte.

## Entscheidungen
- Dezember 2026, Jan: eigener Bau statt Shiftbase, eine Oberfläche für beide Betriebe.
- Dezember 2026, Jan: keine iPhone-Kurzbefehle.
- 23.12.2026, Jan: Leitung richtet Zugänge ein, danach Anmeldung per Face-Scan, Passkey oder Nutzername und Passwort. Die persönlichen
  Dauer-Links sind damit abgeschafft.
- Dezember 2026, Jan: Ziehen und Bedienung am Handy auf hohem Niveau.
- 26.12.2026, Jan: Rechte einer Leitung mit nur einem Betrieb bleiben, wie sie sind („So lassen“). Sie kann jemanden aus dem anderen
  Betrieb über den Namen aufnehmen, neu einladen und so dessen Schichten dort sehen, und der Gesamtleitung die Krone für
  ihren Betrieb nehmen.
- Nicht gebaut: Warenwirtschaft, Stempeluhr, automatische Verteilung, Chat, Urlaubsverwaltung, Bewertung von Mitarbeitenden.

## Offene Punkte
1. Tägliche Kopie der Daten außerhalb des Servers einrichten (Ziel entscheidet Jan).
2. Auf echten Handys weiter ausprobieren, vor allem Halten und Ziehen in Safari und ob das Zeitrad beim Drehen offen bleibt.
3. Mit dem Betreiber klären: eine Firma oder zwei (Minijob-Grenze, Arbeitszeit), wer leitet welchen Betrieb, echte
   Schichten, Verträge und Löhne. Echte Daten nie ins Repo.
4. Personenbezogene Daten des Teams: mit dem Betreiber klären, wer verantwortlich ist (Daten liegen auf Jans Server).
5. Stempelzeiten der Kasse einlesen, sobald das Format bekannt ist. Der Export enthält bis dahin nur geplante Stunden.
6. Rechtswerte stehen in regeln.py (`WERTE`) und müssen jedes Jahr geprüft werden (Mindestlohn, Minijob-Grenze, Umlagen).
   Die Aufschläge für Festangestellte (22 %) und Werkstudenten (11 %) sind Schätzwerte. Keine Rechtsberatung.

## Gelernte Regeln
- (noch keine)
