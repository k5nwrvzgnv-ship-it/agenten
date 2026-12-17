# Status: rechnungslegung (RL/JB abhaken)

## Ziel und Weg (Jan 17.12.2026)
Ziel: Butler-Dokumentenlisten TC und CC rein, Vorschläge mit Begründung, Jan bestätigt, die Übersicht
(Mandantenliste) bekommt die Haken als neuer Stand (alter in „Sicherungen“). Eingebaut in Jans Scan-Assistenten, dem
„Schattensystem“ neben Butler, wo auch neue Mandanten gepflegt werden. Laufen soll es auf allen Büro-PCs.
- Scan-Assistent: PowerShell 5.1 + WinForms, liegt auf dem NAS (`\\192.168.1.3\Czaja\Skript Scan Beschriftung`),
  Daten dort (regeln.json, mandanten.csv, ...). Daran arbeitet eine Claude-Sitzung auf Jans PC (Arbeitskopie,
  aufs NAS erst nach Jans „ok“). Dieser Server-Chat sieht das NAS nicht.
- Aufteilung: Rechenteil hier (rljb.py + kern.py, JSON rein/raus), Oberfläche im Scan-Assistenten (PC-Sitzung).
- Python auf den PCs: eingebettetes Python mit openpyxl, einmal je PC nach %LOCALAPPDATA% kopiert (Einrichtungs-bat),
  Version auf dem NAS, neu kopiert wenn neuer. Rückfall: winget. Installation auf PCs erlaubt (Jan 17.12.).
  Download (python.org, PyPI) noch nicht gemacht.
- Testumgebung: anonymisierte Echtdaten in data/anonym/. Prüfmaßstab sind Jans Handhaken in der Übersicht:
  `rljb.py vergleich` zählt gleich / neu / nur_liste; Abweichungen selbst durchgehen und verbessern, Unklares
  gesammelt Jan vorlegen.
- Auftrag an die PC-Sitzung: uebergabe-pc.md (A: anonymisieren und hochladen, erledigt 17.12.; B: Vorschau Anbindung).

## Test mit anonymisierten Echtdaten (17.12.2026)
- data/anonym/: „Butler export  anonym.xlsx“ (EIN Export, Blätter „Dokumente TC“ 9.700 und „Dokumente CC“ 34.800
  Zeilen), „Liste_RE-JB_Watufi anonym.xlsx“ (Übersicht TC/CC, dazu Nebenblätter „RL TC“, „JB CC“, „Liste BT …“
  mit eingefügten Butler-Auszügen, aus denen die Spalte Amtsgericht per Formel liest), „mandanten anonym.csv“
  (nachname;vorname;geburtsdatum;betreuer;aktenzeichen). Mail-Adressen waren nicht anonymisiert (1.800 Zellen),
  hier nachträglich ersetzt; anonym.py ersetzt sie jetzt selbst.
- Die Übersicht ist Stand etwa Ende August 2026 (Nebenblätter enden 30.08.). Vergleich nur mit Dokumenten bis
  31.08.2026 (Analyse-Skript, nicht im Repo): 100 gleich, 23 neu, 4 nur in der Liste. Von den 23 sind 17
  Anfangsbericht/Vermögensverzeichnis neuer Mandanten (Jan hakt die in der Liste nicht ab, Notiz „1. RL/JB ab
  <Datum>“), 6 echte Berichte vom August, die in der Liste fehlen. Nur in der Liste: 3 ohne passendes Dokument im
  Export (CC: 1 JB, 2 RL), 1 Messfehler der Analyse (Dokument ohne Datum).
- Laufzeit vorschlagen: 9 s (vorher 48 s; Spaltenerkennung per Stichprobe, Vergleichstext zwischengespeichert).
- Behoben: Verweise („zur/für/auf/wegen/der … Rechnungslegung“) zählen nicht; Mandant im anderen Übersichtsblatt
  als das Export-Blatt wird gefunden (mit Hinweis); ISO-Daten im Namen; Namenswechsel „(ehemals …)“ über
  Geburtsdatum + gemeinsamen Namen; Legendenzeile unter der Liste ist kein Mandant, neue Mandanten kommen über
  Leerzeile und Legende; Unbekannte mit Hinweis (verstorben †, Schlussbericht, ohne Geburtsdatum) und „empfohlen“.

## Zweck
Hakt in Jans Mandantenliste (Excel, Blätter z. B. „Übersicht TC“ und „Übersicht CC“, je Blatt: Betreuung | Monat RL |
… | RL | JB | …) die Spalten RL und JB ab, wenn der Butler-Export einen passenden Eintrag im gewählten Jahr zeigt.
Kein Agent: läuft ohne Claude. Bisher als Maske im Browser auf Jans Mac (app.py), künftig über rljb.py im
Scan-Assistenten.

## Stand (16.12.2026)
- Umbau nach Jans Vorgabe 16.12.2026 fertig und getestet (tests/, Linter grün), nur mit erfundenen Daten.
  Auf Jans Mac und mit echtem Butler-Export noch nicht gelaufen.
- Bedienung: Export reinziehen (Excel mit beliebig vielen Blättern, oder mehrere Dateien). Unter „Blätter“ je
  Export-Blatt das Ziel-Blatt der Mandantenliste wählen (Vorschlag über gemeinsame Wörter, „alle Blätter“, „nicht
  verwenden“). Unter „Filter“ Regeln: Spalte, enthält Text, Ziel RL/JB; Zahl der Treffer im Jahr daneben, ein Klick
  zeigt die getroffenen Export-Zeilen (anderes Jahr und nicht gefunden durchgestrichen). Vorschau je Blatt, Häkchen
  per Klick auslassen, ein Knopf trägt ein, Rückgängig über die Meldung. Unter „Nicht in der Mandantenliste“ je Name
  eine Blattauswahl: gewählte Namen werden beim Eintragen unter dem letzten Mandanten angelegt, so vollständig wie
  möglich (Format, Formeln, Auswahllisten der Zeile darüber, Excel-Tabelle verlängert, Monat RL aus dem
  Zeitraumbeginn, gleichnamige Spalten aus dem Export, z. B. Amtsgericht).
- ··· „Anonymisiert speichern“ (anonym.py): Kopien von Liste und Export im Ordner „Anonym“ neben der Liste. Jedes groß
  geschriebene Wort außer Fachwörtern -> festes Kunstwort (gleich in beiden Dateien, Schlüssel je Lauf neu, nicht
  gespeichert), Geburtsdaten vor 2000 mit anderem Tag/Monat, lange Ziffernfolgen -> Nullen, Kommentare entfernt.
  Kopfzeilen, Blattnamen, Dokumentarten, Daten, Status bleiben. Test: gleiche Haken wie mit den echten Daten.
  Jan prüft die Dateien und schickt sie nach rechnungslegung/data/anonym/ (nicht im Repo).
- Aussehen wie der Arbeitsplatz (ruhig.css: Inter eingebettet, Weiß/Grau, Blau nur für Hauptknopf und neue Häkchen).

## Aufbau
- rljb.py: Kommandozeile für den Scan-Assistenten (vorschlagen, anwenden, vergleich, rueckgaengig), Ausgabe JSON
  mit "ok"/"fehler". Vorschlag mit id „<Blatt>:<Zeile>:<RL|JB>“ und „warum“ (Dokument, Regel, Zeitraum bzw.
  Versanddatum/Monat RL -> Berichtsjahr, Zahl der Treffer). anwenden nur mit passendem „stand“ (Fingerabdruck von
  Liste, Exporten, Jahr, Einstellungen). Einstellungen wie app.py als JSON-Datei (--einstellungen).
- rljb mandanten: Übersicht gegen mandanten.csv (nur_uebersicht, nur_scan mit Hinweis/empfohlen/blatt_index,
  anderes_blatt, betreuer_blatt). rljb aufnehmen: Mandanten ohne Dokument eintragen (Sicherung wie beim Eintragen).
- paket_bauen.py: baut das Windows-Paket (siehe Offene Punkte 3). rljb.py probe prüft, ob alles läuft.
- anonym.py auch als Kommandozeile (--liste, --export, --csv, --ziel), CSV z. B. mandanten.csv mit denselben
  Kunstwörtern; alle Dateien in einem Aufruf.
- kern.py: Logik ohne Netz. Oben EINSTELLUNGEN: STANDARD_REGELN (erster Start), EINTRAG („✓“), ANGEFANGEN („x“ wird ersetzt), Status- und Kopfwörter.
- app.py: lokaler HTTP-Server auf 127.0.0.1 (Zufallsport), öffnet den Browser, beendet sich 60 s nach Schließen des
  Fensters. Liste, Regeln, Blattzuordnung und Spalten in ~/.rl_jb_abhaken.json (nicht im Browser: der Port wechselt).
- maske.html: die Oberfläche (ohne externe Dateien, Schrift Inter als data-URL, Lizenz LIZENZ-OFL.txt).
  Zeichen: blau gefüllt = wird eingetragen, gestrichelt leer = ausgelassen, grau = steht schon drin,
  kleiner gestrichelter Kreis = Status nicht versendet (z. B. Entwurf), Status im Tooltip.
- "RL-JB abhaken.command": Start per Doppelklick auf dem Mac (sucht ein Python mit openpyxl, z. B. Anaconda).
- .venv nur für die Tests; requirements.txt: openpyxl.
- Sicherungen: Ordner "Sicherungen" neben der Mandantenliste, vor jedem Eintragen eine Kopie.

## Regeln (kern.py)
- Spalten (Jan 17.12.2026): Rechnungslegung und Schlussrechnung -> RL, Jahresbericht -> JB, Anfangsbericht -> AB,
  Vermögensverzeichnis -> VV, Schlussbericht -> SB. RL/JB jährlich (gewähltes Jahr), AB/VV/SB einmal je Mandant,
  Jahr egal. Erkannt über die Kopfzeile, Lage egal. Fehlen sie, hängt rljb sie beim Eintragen hinten an jedes
  Übersichtsblatt an (Liste.spalten_ergaenzen: Kopf, Breite, Zellformat wie JB; hinten, damit sich keine Formel
  verschiebt; vorschlagen meldet „neue_spalten“). Jan kann sie danach in Excel verschieben. kern.abgleichen allein
  (Mac-Maske) legt nichts an und meldet „ohne_spalte“. Unbekannte Mandanten nur
  aus Dokumenten des gewählten Jahres.
- Blattvorschlag: das Blatt der Liste, in dem die Mandanten des Export-Blatts stehen; sonst gemeinsame Wörter im
  Namen; sonst Kürzel aus Personennamen (Thomas Chaya -> TC) in Blatt-, Dateiname oder einer Spalte des Exports.
  Eine von Hand gewählte Zuordnung ist gespeichert und geht vor.
- Zuordnung Mandant: Spalte mit Namen + Geburtsdatum, die zur Spalte Betreuung passt (Reihenfolge, Leerzeichen,
  Akzente egal); nur im zugeordneten Blatt der Mandantenliste.
- Regel trifft, wenn der Text in der gewählten Spalte vorkommt (Groß/klein, Akzente, Satzzeichen egal).
- Jahr (berichtsjahr): Ende des Zeitraums im Dokumentnamen („vom 15.10.2024 bis 14.10.2025“, „10/2025“, „2025“;
  Daten mehr als 3 Jahre vom Versand weg wie Geburtsdaten zählen nicht). Ohne Zeitraum das Versanddatum („gesendet
  am“, sonst „Briefdatum“, im ··· änderbar); liegt es vor dem Monat RL des Mandanten, zählt es fürs Vorjahr.
  Zählt, wenn es im oben gewählten Jahr liegt; die Trefferliste zeigt das Jahr je Eintrag.
  Mehrere Treffer je Mandant und Spalte: der neueste.
- Eintrag „✓“. „x“ in der Zelle heißt angefangen und wird durch den Haken ersetzt; alles andere bleibt stehen.
  Ist die Liste in Excel offen (~$-Datei), wird nicht geschrieben.
- Schlussbericht/Schlussrechnung (NOTIZ_BEI): in die Spalte Notiz kommt „Schlussbericht zum <Ende des Zeitraums>“
  (z. B. Sterbedatum), angehängt, je Datum nur einmal. Ohne Notizspalte keine Notiz.

## Entscheidungen
- 17.12.2026 (Jan): eigene Spalten AB, VV, SB statt Anfangsbericht/VV unter RL/JB; Schlussrechnung bleibt RL;
  AB/VV/SB zählen unabhängig vom Jahr.
- 17.12.2026 (Jan): Einbau in den Scan-Assistenten, auf allen Büro-PCs, Installation dort erlaubt. Übersicht wird
  fortgeschrieben (kein neu erzeugtes Blatt). Erst mit anonymisierten Daten hier selbständig zum Laufen bringen.
- 16.12.2026 (Jan): Status entscheidet nichts, höchstens kleine Markierung. In die Zelle kommt ein Haken, „x“ steht
  in der Liste für angefangen. Getrennt: jedes Dokument hakt nur seine Spalte ab (Rechnungslegung und
  Vermögensverzeichnis RL, Berichte JB). Berichtsjahr aus dem Zeitraum, nicht aus dem Versanddatum. Schlussbericht
  mit Datum in die Notiz. Fehlende Namen lassen sich in die Liste aufnehmen.
- 16.12.2026 (Jan): Export hat mehrere Blätter (TC, CC), Mandantenliste auch; Zuordnung und Filter wählbar und
  sichtbar, „so parametrisch wie möglich“.
- 16.12.2026: Testdaten nur mit erfundenen Namen, echte Mandanten nie ins Repo.

## Offene Punkte
1. Probe an der anonymisierten Kopie ohne AB/VV/SB: Spalten angelegt, 132 Vorschläge (RL 33, JB 35, AB 28, VV 31,
   SB 5) eingetragen, zweiter Lauf 0. Mit der echten Übersicht noch nicht gelaufen.
   Die Mac-Maske (maske.html) zeigt nur RL/JB, trägt aber alle Spalten ein: Altlast, wird durch den Scan-Assistenten
   ersetzt. Gespeicherte alte Regeln (~/.rl_jb_abhaken.json, Anfangsbericht -> JB) dort ggf. löschen.
2. Abgleich mit mandanten.csv gebaut (rljb mandanten / aufnehmen, kern.mandanten_abgleichen): Anonymisiert 275 im
   Scan-Assistenten, 143 in der Übersicht, alle 143 auch im Scan-Assistenten. Nicht in der Übersicht: 18 mit
   Dokument 2026 (empfohlen), 37 verstorben, 10 Schlussbericht, 64 ohne Dokument im Export, 2 nur ältere Dokumente.
   Blatt je Betreuer aus der Mehrheit seiner Mandanten (kein Kürzel nötig); 1 Mandant steht im anderen Blatt.
   Jan soll an echten Daten prüfen, ob die 18 wirklich in die Übersicht gehören (oder z. B. keine Betreuung sind).
3. Python-Paket gebaut (Jans Okay 17.12.2026): `paket_bauen.py` -> data/paket/RL-JB/ und RL-JB-<version>.zip
   (eingebettetes Python 3.14.11 amd64, openpyxl 3.1.5, et_xmlfile 2.0.0, Prüfsummen fest im Skript; app/ im ._pth).
   Auf dem Server isoliert geprüft (nur app/ im Pfad: probe ok, 132 Vorschläge). Windows-Probelauf steht aus:
   uebergabe-pc.md Teil C (Jans PC, dann ein zweiter Büro-PC über installieren.bat nach %LOCALAPPDATA%\RL-JB).
   Nach jeder Änderung an kern/rljb/anonym: Paket neu bauen (Version = Datum + Git-Kürzel).
4. Oberfläche im Scan-Assistenten (PC-Sitzung), danach Test mit echten Daten auf zwei PCs.
5. app.py/maske.html (Mac-Maske) bleiben bis dahin, danach mit Jan klären, ob sie weg können. ansicht-neu/ und
   RL-JB-abhaken.zip im Ordner sind alte Reste (nicht im Repo), löschen nach Jans Okay.
   Nicht verwechseln: `/home/agent/datenpflege/berichte_abhaken/` und die ZIP/tar.gz dort sind alte Stände vom
   16.12. vormittags. Gültig ist nur dieser Ordner.

## Gelernte Regeln
- (noch keine)
