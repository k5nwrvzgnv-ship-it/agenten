# Plan: Web-App auf den Stand von claude.ai bringen (15.12.2026, zur Entscheidung für Jan)

Anlass (Jan 15.12.): „Alles, was man im Claude-Chat bekommt, sollte auch in dieser App dargestellt werden, sonst wird
Lia sie niemals nutzen. Ergebnisse sollen möglichst reproduzierbar und ähnlich wie im Claude-Chat sein.“
Grundlage: Lias übernommene claude.ai-Chats (44 Chats, 60 Gespräche nach dem Zerlegen, 1.847 Antworten), der Befund
in STATUS.md (Abschnitt Übernahme) und die Lücken der Dezember-Auswertung. Zahlen nur aus übernommenen Chats (ohne
Noten- und Anwesenheits-Chats).

Alles unter A und B ändert Python in shared/webapp bzw. lia/chat. Wirksam erst nach einem Neustart von
webapp.service (lia/chat startet je Nachricht neu). Gebaut wird nur, was Jan freigibt, je Punkt mit Tests,
danach Rundgang gegen 127.0.0.1:8791.

## A. Befund aus der Übernahme (Teil 2)

| Nr | Was fehlt | Vorschlag | Aufwand |
|---|---|---|---|
| A1 | Kein Ort für Referendariat und Verwaltung: 8 Gespräche ohne Ort (Bewerbung, Gehalt, Teilzeit, Übernahme, Einladung zu UBs, Korrekturlast, Platz auf Arbeitsblättern, Beziehungsszenen), 19 Dokumente ohne Ort (UB-Entwürfe, Feedbacks, Fachseminar) | Gespräche dürfen auch am Fach hängen (A2), dazu ein Fach „Referendariat“ ohne Klassen. Dort liegen Gespräche und Dateien; der Baum zeigt es wie ein Fach. | mittel |
| A2 | Gespräche können nicht am Fach hängen; die Fach-Seite zeigt Dateien am Fach nicht (8 bei Ethik, u. a. RLP), obwohl lia/chat sie liest | lia/chat: Ebene „fach“ (gespraechablage.EBENEN, Kontext: Fach und seine Klassen). Web-App: Fach-Seite zeigt Gespräche und Ablage und hat „+ Gespräch“ und „+ Datei“ wie Klasse und Reihe. | mittel |
| A3 | Reihenübersicht der Klasse zählt keine Gespräche („Noch nichts“, obwohl Gespräche an den Stunden hängen) | Gespräche der Reihe und ihrer Stunden mitzählen. | klein |
| A4 | Grenze 30 Dateien je Ort: 4 Orte darüber (33 bis 41 Dateien), dort geht kein Hochladen mehr | Grenze auf 60 (ablage.MAX_JE_ORT). Sie schützt nur die Übersicht; lia/chat liest Dateien erst bei Bedarf. | klein |
| A5 | Formate: .txt, .md, .dotx, .pages und PDFs über 20 MB gehen nicht in die Ablage (26 Dateien) | .txt und .md als Text annehmen, .dotx wie Word (gleiches Format), PDFs bis 50 MB in der Ablage (im Gespräch weiter 20 MB). .pages nicht (Apple-Format, Lia exportiert als Word; betrifft 2 Dateien). | klein |
| A6 | lia/examen erwartet genau eine Reihe mit Marke „Prüfung“, Lia hatte am 30.11. zwei (Ethik und DS) | Nicht bauen: Das Examen ist vorbei. Erst wenn examen wieder gebraucht wird, Reihe über den Ort wählen. | – |
| A7 | lia/instanz/ablage/ steht nur in einer eigenen .gitignore im Ordner | Zeile in die zentrale .gitignore, sobald shared grün ist (siehe STATUS.md). | klein |

## B. Was Lia in claude.ai bekommt und die Web-App nicht zeigt oder kann (Teil 4)

Aus den Werkzeugaufrufen und Antworten der übernommenen Chats:

| Nr | In claude.ai | Wie oft | Web-App heute |
|---|---|---|---|
| B1 | Tabellen in Antworten (Raster, Verlaufspläne, Vergleiche) | 93 Antworten | als Text mit senkrechten Strichen, schwer lesbar |
| B2 | Kopierblöcke (```), „Text zum Kopieren“ mit Kopieren-Knopf | 76 Antworten | Backticks als Text, kein Kopieren-Knopf |
| B3 | Kursiv, Überschriften, Zwischenüberschriften | 315 bzw. 3 Antworten | kursiv fehlt (Sternchen sichtbar), Überschriften nur fett |
| B4 | Claude erstellt Word-Dateien im Gespräch (Arbeitsblätter, Raster, Entwürfe) und schickt sie als Karte zum Herunterladen | 41 Dateien in 9 Chats, dazu 2 Docs und 3 Artefakte | geht nicht; nur der Umweg „Daraus Auftrag machen“ |
| B5 | Lia schickt ihre Word-Datei, Claude ändert sie und schickt die neue Fassung | Dezember-Lücke 81 Runden; UB_5.docx allein 6-mal angehängt | gebaut in lia/chat (worddateien.py), aber aus, bis die Web-App Fassungen zeigt |
| B6 | Websuche und Webseiten lesen, ohne Häkchen, Claude entscheidet selbst, Quellen als Links | 123 Suchen, 60 Abrufe in 23 Chats | nur mit Häkchen „im Netz“ je Nachricht |
| B7 | Viele Anhänge auf einmal (Buchseiten als Fotos) | 18 Nachrichten mit mehr als 5 Dateien, 6 mit mehr als 10 | höchstens 5 Fotos und 3 Dateien je Nachricht |
| B8 | Antworten mit Opus | alle Chats | Standard Sonnet, Opus nur mit „gründlich“ |
| B9 | Rückfragen mit Auswahl-Knöpfen | 3 | Rückfrage nur als Text |
| B10 | Link-Vorschau (Video-Karten, Tagesschau, Filosofix) | 3 | Link als Text |
| B11 | Gedächtnis über Chats (claude.ai-Memory, Suche in früheren Chats) | 12 Lese-, 1 Schreibvorgang, 3 Suchen | Lias Wissen (lia/-Ordner, Übersicht der anderen Gespräche) deckt das weitgehend ab |
| B12 | Nachricht bearbeiten, Antwort neu erzeugen | 7 Stellen in 6 Chats | geht nicht |

Was die Web-App besser kann und bleiben soll: Gespräche hängen an Stunde, Reihe, Klasse; Claude kennt Lias Ablage und
Reihenplanung; lange Gespräche laufen weiter, wo Lia in claude.ai viermal einen neuen Chat mit Zusammenfassung
anfangen musste („maximale Anzahl überschritten“).

## C. Plan: Ergebnisse sehen aus wie in claude.ai und landen von selbst am Ort

Reihenfolge nach Nutzen für Lia; je Schritt eigener Neustart, nach jedem Schritt mit einem übernommenen Gespräch im
Browser angesehen (Skill ui-arbeit, Bild vorher und nachher).

1. **Darstellung (B1, B2, B3).** logik.markdown_bloecke kennt Tabellen, Kopierblöcke (mit Kopieren-Symbol),
   kursiv, nummerierte Listen und Überschriften; Vorlage _markdown.html und ruhig.css. Betrifft sofort 169
   übernommene Antworten und alles Neue. Nur Web-App.
2. **Dateien aus dem Gespräch (B4) mit Ablage am Ort.** Wie bei worddateien: Claude hängt einen Block
   ```` ```dokument ```` mit dem Wunsch an (Art, Titel, Inhalt), Python gibt ihn an lia/schnell (Weg „Anderes
   Dokument“, schnittstelle.dokument, schon gebaut), das Ergebnis erscheint unter der Antwort als Karte mit
   Seitenbild, Word und PDF und liegt automatisch in der Ablage des Ortes (kein Überschreiben, bei gleichem Namen
   „_2“). Ohne Ort: nur im Gespräch. Claude bekommt im Prompt Lias Regeln (eine Seite, Fließtext usw.), damit die
   Dateien wie in claude.ai ausfallen. lia/chat und Web-App.
3. **Eigene Word-Datei ändern (B5).** Web-App zeigt die Fassungen unter der Antwort (Schritt 3 aus
   lia/chat/plan-word-im-gespraech.md), dann worddateien.AN = True. Nach Schritt 2, weil dieselbe Karte.
4. **Opus als Standard (B8).** Gespräche laufen mit „anspruchsvoll“ (Opus), „gründlich“ gibt mehr Zeit. Kosten:
   heute 0,05 bis 0,24 USD je Nachricht mit Sonnet, mit Opus spürbar mehr (nach den ersten Tagen messen; Jans
   Grundsatz „Qualität vor Kosten“, 29.10.). Nur eine Zeile in lia/chat.
5. **Websuche ohne Häkchen (B6).** Claude darf in jedem Gespräch suchen; WebFetch bleibt auf der Liste
   [webfetch] recherche. Die Suchanfrage formuliert Claude, nicht Lias Text; der Prompt verbietet Namen von
   Schülerinnen und Schülern in Suchanfragen. **Datenschutz: nur mit Jans ausdrücklichem Okay.**
6. **Mehr Anhänge (B7).** 20 Fotos und 10 Dateien je Nachricht (wie claude.ai), mit Prüfung der Gesamtgröße.
7. **Rückfragen mit Auswahl (B9).** Block ```` ```auswahl ```` mit 2 bis 4 Antworten, die Web-App zeigt sie
   als Knöpfe; ein Klick schickt die Antwort. Klein, selten.
8. **Reproduzierbarkeit messen.** 10 echte Fragen aus Lias Chats (je Art: Arbeitsblatt, Merksatz, Entwurfstext,
   Bewertungsraster, Recherche) in einem Test-Gespräch neu stellen, Antworten blind gegen claude.ai vergleichen
   (wie pruefung.py). Kosten etwa 3 bis 5 USD. Danach Prompt nachschärfen.

Nicht vorgeschlagen: Link-Vorschau (B10), Bearbeiten und Neu erzeugen (B12), eigenes Gedächtnis (B11), weil selten
oder durch Lias Wissen abgedeckt. Kommen sie in Lias Rückmeldung vor, wieder aufnehmen.

## D. Dateien nachreichen (Teil 3, gebaut)

nachreichen.py: `liste` schreibt data/uebernahme/fehlende.md (je Ort: von Claude erstellt, von Lia angehängt, Fotos
gezählt, gleichnamige Dateien auf dem Server markiert). `einspielen <zip>` ordnet über den Dateinamen zu, legt in die
Ablage am Ort (nie über eine vorhandene Datei) und hängt Lias Anhänge an ihre Nachricht im Gespräch. Weg für Lia:
Dateien (aus Downloads bzw. ihren Ordnern) in ein ZIP, an Jan, Jan lädt es hoch und spielt es ein. Später als
Knopf in der Web-App möglich („Dateien nachreichen“ an einem übernommenen Gespräch), nur wenn Jan es will.
