# Plan: Word-Dateien direkt im Gespräch (Lia)

Stand 14.12.2026. Schritt 1 und 2 gebaut und an Kopien echt geprüft (lia/schnell/STATUS.md, lia/chat/STATUS.md).
Offen: Schritt 3 (Anzeige in der Web-App), Schritt 4 (Probe mit Lia), Fall 4 in Abschnitt 2 (neues Dokument aus dem
Gespräch) und Entscheidung 1 in Abschnitt 6. Betrifft lia/schnell, lia/chat und shared/webapp.

## 1. Anlass
Dritter Durchgang der Auswertung (lia/auswertung/STATUS.md): Von 629 Runden in claude.ai seit dem 09.11. hängen 113
daran, dass Lia im Gespräch eine Word-Datei ändern lassen (81) oder direkt bekommen will (53, überschneiden sich).
Heute liest ein Gespräch der Web-App ihre Datei nur. Ändern können die Agenten nur Dokumente, die sie selbst gebaut
haben (schnell, 13–25 s); Lias eigene Datei geht den gründlichen Weg (Minuten bis eine Stunde).

## 2. Was Lia erlebt
1. Sie hängt ihr Blatt an und schreibt: „Aufgabe 2 einfacher, und der Merksatz kürzer.“
2. Claude antwortet im Gespräch. Darunter erscheint das geänderte Blatt: Seitenbild, Name, Fassung, Symbole zum
   Herunterladen (Word, PDF). Dazu ein Satz, was geändert ist.
3. Sie schreibt weiter: „Doch lieber drei Aufgaben.“ Es entsteht die nächste Fassung. „Nimm das zurück“ holt die vorige.
4. Ohne Datei: „Mach mir daraus ein Arbeitsblatt.“ Claude baut es aus dem Stand des Gesprächs, danach weiter wie oben.

Kein Schalter und keine Auswahl: Claude erkennt, ob Lia reden oder etwas an der Datei ändern will. Im Zweifel ändert es
nichts und fragt. Ihre hochgeladene Datei bleibt immer unverändert liegen, jede Änderung ist eine neue Fassung.

## 3. Technik
Grundsatz bleibt: Claude denkt, Python handelt. Das Gespräch bekommt kein Schreibrecht.

1. **Gespräch (lia/chat)**: Claude hängt an seine Antwort einen Block an: welche Datei, was genau zu ändern ist, mit den
   vereinbarten Formulierungen wörtlich. Python nimmt den Block heraus (Lia sieht ihn nicht), prüft ihn und legt einen
   Wunsch bei lia/schnell ab. Claudes Text steht sofort im Gespräch, die Datei kommt nach.
2. **Ändern (lia/schnell), zwei Wege:**
   - Datei von den Agenten: wie heute über die Beschreibung und den Renderer.
   - **Neu, Lias eigene Word-Datei:** Python nummeriert alle Absätze (auch in Tabellen und Textkästen) und gibt sie
     Claude als Text. Claude antwortet mit Änderungen an Nummern: Text ersetzen, Absatz löschen, Absatz oder
     Tabellenzeile einfügen (Format vom Nachbarn). Python ändert nur diese Stellen in einer Kopie. Schriften, Bilder,
     Tabellen und Kopfzeilen werden nicht angefasst.
3. **Prüfen (Python)**: Nur die genannten Absätze haben sich geändert, kein Teil der Datei fehlt, Seitenzahl vorher und
   nachher. Wächst ein einseitiges Blatt auf zwei Seiten, sagt die Antwort das.
4. **Neues Dokument**: gibt es schon (`schnittstelle.dokument`), der Wunsch kommt nur aus dem Gespräch statt aus „Neu“.

### Geprüft am 14.12. (nur lesend bzw. an Kopien, ohne Claude)
- Lias 113 Word-Dateien in lia/unterricht/data/wissen/eingang: alle lesbar, längste 52.000 Zeichen (passt in einen Lauf),
  Median 35 Absätze. 84 haben Tabellen, 32 Bilder, 17 Textkästen. Nur 416 von 7.913 Absätzen (5 %) sind in sich gemischt
  formatiert (z. B. ein fettes Wort im Satz).
- Probe an 10 davon (3 mit Textkästen, 3 mit Bildern, 4 mit Tabellen), je ein Absatz gekürzt: kein Teil ging verloren,
  Seitenzahl gleich, Ändern unter 0,1 s, PDF 2,5–3,8 s.
- Befund: Word speichert Textkästen doppelt (neue und alte Form). Beide Stellen müssen geändert werden.
- Nicht geprüft: ein echter Claude-Lauf an einer eigenen Datei, Einfügen und Löschen, das Bild in Word selbst (der
  Server zeigt LibreOffice mit Ersatzschriften).

### Grenzen
- Aussehen umbauen („das Blatt ist überladen“, zwei Spalten, Bild verschieben) geht so nicht. Claude sagt das und bietet
  an, das Blatt neu zu bauen. Dann sieht es aus wie die Blätter der Agenten, nicht wie Lias Original. Ein Teil der
  113 Runden bleibt also offen.
- PDF lässt sich nicht ändern, nur neu bauen. PowerPoint und Excel erst später.
- In gemischt formatierten Absätzen gehen einzelne fette Wörter verloren, wenn Claude sie nicht mitliefert. Darum sieht
  Claude fett und kursiv im nummerierten Text und gibt beides wieder mit aus.

## 4. Zeit, Kosten, Risiken
- Zeit (Schätzung aus gemessenen Läufen): Gesprächsantwort 10–20 s, Datei 15–25 s danach.
- Kosten (Schätzung): je Änderung etwa 0,01 USD zusätzlich zur Nachricht (0,16–0,33 USD mit Lias Wissen).
- Schülernamen in Lias Dateien: wie bisher im Gespräch, keine neue Stelle bekommt die Daten.
- Claude könnte eine Änderung auslösen, die Lia nur erwogen hat. Darum die Fassungen und „nimm das zurück“.
- Läuft der Claude-Login ab (wie ab 09.12.), geht nichts davon. Lia bekommt dann einen klaren Satz.

## 5. Schritte
Je Schritt Tests ohne Netz und ein Commit, erst nach Jans Okay.
1. **lia/schnell (erledigt 14.12.):** eigene Word-Datei lesen, ändern, prüfen. Danach echte Läufe an Kopien von 10 ihrer Dateien:
   Zeit, Kosten, stimmt das Ergebnis. **Hier entscheidet sich, ob der Weg trägt.** Wenn nicht, halten wir an.
2. **lia/chat (erledigt 14.12.):** Block im Prompt, Wunsch ablegen, Fassungen je Gespräch, „nimm das zurück“.
   Echt an einer Kopie in einem Gespräch mit 6 Nachrichten geprüft. Kosten höher als geschätzt: je Änderung
   0,05–0,06 USD (Sonnet) statt 0,01, die Läufe in Schritt 1 waren Haiku (Sparstufe).
3. **shared/webapp:** Anzeige der Datei im Gespräch. Vorher eine Skizze für Jan. Neustart mit Jans Okay.
4. **Probe mit Lia:** eine echte Aufgabe aus ihrer Woche, Jan schaut zu. Danach nachbessern.

## 6. Entscheidungen für Jan
1. **Wo bleiben die Dateien?** Gespräche werden 30 Tage nach der letzten Nachricht gelöscht. Empfehlung: Hängt das
   Gespräch an einer Reihe oder Stunde, legt Python die neueste Fassung dort in „Deine Dateien“ ab, sie bleibt dauerhaft.
   Ohne Ort wird sie mit dem Gespräch gelöscht, die Anzeige sagt das.
2. **Ändern ohne Nachfrage?** Empfehlung: ja, weil das Original bleibt und jede Fassung zurückholbar ist.
3. **Wer baut?** Nach der Regel „ein Chat pro Ordner“ wären es drei Chats. Empfehlung: Schritt 1 und 2 in diesem
   Chat (Ordner lia/), Schritt 3 im Chat von shared/webapp.
