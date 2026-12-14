# Auswertung deiner Claude-Chats – kurze Erklärung für Lia

Fassung vom 23.10.2026. Lia hat am 23.10.2026 ohne Einschränkungen zugestimmt.
Zweiter Export (Chats ab 24.10.2026, Frage: was fehlt der Web-App): Lia hat am 09.11.2026 ohne Einschränkungen
zugestimmt (an Jan, von Jan im Chat weitergegeben). Es gelten dieselben Regeln und Löschtermine wie unten, mit einer Ausnahme: Jan hat am 09.11.2026
entschieden, die Namen in diesem Durchgang nicht zu ersetzen (Aufwand). Claude sieht die Chats also mit Namen.

Dritter Export (Chats ab 09.11.2026, Frage: was braucht Lia jetzt nach dem Examen von ihren Agenten): Lia hat
zugestimmt (an Jan, von Jan am 13.12.2026 im Chat weitergegeben). Es gelten dieselben Regeln und Löschtermine wie unten.
Übernahme in die Web-App (14.12.2026): Lia hat zugestimmt (von Jan am 14.12.2026 im Chat weitergegeben), dass ihre
Chats aus allen drei Exporten als Gespräche in ihrer Web-App bleiben, ohne Löschfrist, und Dokumente aus ihren
Ordnern an den Orten abgelegt werden (uebernahme.py). Chats mit Noten oder Anwesenheit bleiben draußen. Die
Löschtermine unten gelten weiter für die Kopien in lia/auswertung/data.

## Worum es geht
Du hast über Jans claude.ai-Konto viele Chats für die Schule geführt. Jan möchte daraus lernen, welche
Aufgaben bei dir immer wieder vorkommen. Dann bauen eure Agenten genau diese Aufgaben, und zwar
mindestens so gut, wie du sie mit Claude hinbekommen hast.

## Was ausgewertet wird
- Nur deine Chats. Jan schlägt eine Liste vor, und du kannst sie prüfen und Chats herausnehmen.
- Zuerst werden Namen von Personen und Schulen sowie Kontaktdaten durch Platzhalter ersetzt
  („Schüler 1“, „Schule A“). Das gilt für Schülerinnen und Schüler, Eltern, Kolleginnen und Kollegen,
  dich und Jan.
- Gezählt wird: welche Arten von Aufgaben vorkommen, wie oft, wie viele Runden du bis zum Ergebnis
  gebraucht hast und was du korrigieren musstest.
- Am Ende wählst du 20 bis 30 Aufgaben aus und ordnest sie selbst ein. Dann vergleichst du blind die
  Ergebnisse des Agenten mit deinen alten.

## Was nicht ausgewertet wird
- Jans eigene Chats. Sie stecken im selben Export und werden gelöscht, sobald die Liste deiner Chats
  steht.
- Du selbst: Es gibt keine Bewertung deiner Arbeit und keine Auswertung, wann oder wie viel du
  gearbeitet hast.
- Nichts geht an die Schule oder an andere Personen. Nichts wird veröffentlicht.

## Wer was sieht
- Die Auswertung machen Programme auf Jans Server.
- Jan sieht die Titel deiner Chats, damit er die Liste vorschlagen kann. Er sieht außerdem einzelne
  Stichproben, nachdem die Namen ersetzt wurden, um die Ersetzung zu kontrollieren. Er liest deine
  Chats nicht von vorn bis hinten.
- Claude (Anthropic) sieht Ausschnitte noch einmal. Erstens ordnet Claude die anonymisierten Aufgaben
  ein. Zweitens liest Claude beim Bau der Programme einzelne Stellen, um Filter und Ersetzung zu prüfen.
  Das ist derselbe Anbieter, bei dem die Chats ohnehin liegen. Ein neuer Empfänger kommt nicht dazu.

## Wo die Daten liegen
- Auf Jans gemietetem Server (Contabo), in einem Ordner, auf den nur Jans Benutzer Zugriff hat.
- Die Daten kommen nicht ins Code-Archiv (Git), und es gibt keine Sicherungskopien.
- Den Export lädt Jan als ZIP-Datei herunter. Nach dem Hochladen löscht er sie von seinem Rechner.
- Deine Chats in claude.ai bleiben, wie sie sind. Die Auswertung ändert dort nichts.

## Wann gelöscht wird
- **Jans Chats**: sobald die Liste deiner Chats bestätigt ist.
- **Deine Chats im Original** (vor dem Ersetzen der Namen): nach deiner Prüfung, spätestens am
  **31.12.2026**.
- **Was bleibt**: die Rangliste der Aufgaben, Regeln und einzelne anonymisierte Beispielaufträge, weil
  die Agenten daran getestet werden. Die Beispiele zeigt dir Jan vorher. Was du nicht drin haben
  willst, fliegt raus.
- Du kannst jederzeit Nein sagen oder dein Okay zurücknehmen. Dann wird alles gelöscht, auch die
  Ergebnisse.

## Dein Okay
Ein kurzes „Okay“ an Jan reicht, gern mit Einschränkungen, zum Beispiel „ohne die Chats zu X“.
Jan vermerkt dein Okay mit Datum.
