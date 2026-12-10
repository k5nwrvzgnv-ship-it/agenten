# Anleitung: Die Mindmap im Board „enginirs“

Für Jan. Stand 10.12.2026. Board: https://board.meldro.de, Projekt Fehlstellen-Scan, links „Mindmap“.
Angesehen und nur gelesen. Was ich nicht selbst gesehen habe, steht als „nicht geprüft“ dabei.

## 1. Die Idee in drei Sätzen

Die Mindmap ist eine Landkarte von unserem Projekt.
Jedes Thema ist eine Karte.
Aus einer Karte kann man eine Aufgabe für einen Agenten machen oder einen Punkt zum Besprechen.

## 2. Karte und Gruppe

**Karte:** ein Zettel mit Titel und Notizen. Beispiel: „Index C: Reibwert, Leisten, Laser“.

**Gruppe:** eine besondere Karte, die Titelkarte. Andere Karten hängen hinter ihr.
Verschiebt man die Titelkarte, wandern ihre Karten mit.
Auf der Fläche sieht eine Gruppe aus wie eine Spalte.
Beispiel: Gruppe „Konstruktion Scanner“ mit 5 Karten.

Eine Gruppe ist also nur Ordnung auf der Fläche. Sie ist kein eigenes Projekt.

## 3. Die Leiste oben

| Knopf | Was er tut |
|---|---|
| Map | Karten auf der Fläche, so wie man sie hingelegt hat |
| List | dasselbe als Liste: ein Abschnitt je Gruppe, eine Zeile je Karte |
| + Card | neue Karte |
| + Group | neue Gruppe (Titelkarte) |
| All kinds | nur Karten einer Art zeigen |
| Hide done | Karten ausblenden, deren Aufgabe fertig ist (gemergt und abgeschlossen) |
| − 30 % + / Fit | kleiner, größer / alle Karten ins Bild |

Unten steht die Bedienung: Ziehen auf leerer Fläche verschiebt das Bild.
Mausrad zoomt. Eine Karte ziehen verschiebt sie. Doppelklick auf leere Fläche legt eine neue Karte an.
Vorsicht: Ein Doppelklick aus Versehen macht also eine leere Karte.

## 4. Eine Karte öffnen

Einmal auf die Karte klicken. Es öffnet sich ein Fenster mit zwei Reitern.

**Read (Lesen):** Notizen und vier Zeilen.
- Group: zu welcher Gruppe sie gehört.
- Waits on: auf welche andere Karte sie wartet.
- Needed by: welche Karte auf sie wartet.
- On the board: ob es schon eine Aufgabe dazu gibt („not yet“ = nein).

**Edit (Bearbeiten):** die Felder zum Ändern.
- Title: kurzer Name.
- Kind (Art): Topic, Design, Art, Audio, Tech, Other. Das Board kommt aus der Spiele-Entwicklung.
  Wir nehmen immer **Topic**.
- Importance (Wichtigkeit): Critical, High, Medium, Low. Wird später die Priorität der Aufgabe.
  Heute stehen alle Karten auf Medium.
- Group: Gruppe wählen.
- Notes: freier Text (Markdown). Hier steht, was zu tun ist und wo es im Repo liegt.
- Waits on: „+ It waits on…“ wählt eine Karte, die vorher fertig sein muss.
- Files and pictures: Dateien anhängen. Bei uns: keine Fotos und keine Labels (siehe 7 E).
- Kästchen „A group's title card“: macht die Karte zur Titelkarte einer Gruppe.

Schließen mit Escape. Ob Änderungen im Edit-Reiter sofort gespeichert werden, habe ich nicht geprüft.

**Drei Knöpfe oben im Fenster:**
- **→ To the board:** macht aus der Karte eine Aufgabe in der Warteschlange („Later“).
  Die Wichtigkeit wird zur Priorität. „Waits on“ wird zur Abhängigkeit der Aufgabe.
  Gestartet wird sie erst, wenn jemand sie startet (Autopilot ist aus).
- **◈ To the agenda:** stellt die Karte zur Besprechung auf die Agenda.
- **Delete:** löscht die Karte. Was auf sie gewartet hat, wartet dann auf ihren Vorgänger.

## 5. Die Agenda (kurz)

Die Agenda ist eine Liste von Punkten, über die wir reden und entscheiden müssen.
Man legt dort direkt einen Punkt an oder drückt ◈ an einer Karte.
Ein Punkt endet als **Decided** (entschieden) oder **Parked** (geparkt, später).
„Show decided & parked“ zeigt die erledigten Punkte wieder.
Aus einem Punkt kann man eine Karte machen („Make it a card on the mindmap“)
oder direkt eine Aufgabe („Make it a task in the backlog“).
Wo genau man die Agenda öffnet und wie man „decided“ setzt, habe ich nicht geklickt: nicht geprüft.

Heute offen (5 Punkte): Seite gegen Portal, größere Modelle (yolo11s/m, Mac oder GPU),
ab wann das Repo auf dem Projektserver führt, Exposé ins Repo, Lizenz ultralytics und Rechte HNEE.

## 6. Unser Aufbau: 10 Gruppen, 22 Karten

| Gruppe | Karten heute |
|---|---|
| Recherchen | Ausschreibungstext TU fehlt; Berichte: Altholz Markt und KI-Scanner, Günstige Sensorik, Maschinelle Sortierung, Scanaufbau mit vier Kameras |
| Konstruktion Scanner | Seite gegen Portal entscheiden; Index C: Reibwert, Leisten, Laser; Stückliste offen; Kosten und Bestellungen; Simulation: offene Punkte |
| Daten und Labeln | Austausch Mac und Server festlegen; Labelrichtlinie und Stand der Datensätze |
| Training und GPU | Größere Modelle (yolo11s/m); Läufe vergleichen in auswertung.py; Werkbank / Ergebnis-Ansicht; Segmentierung: Maße aus Umrissen |
| Fotobox und Aufnahme | Stand Aufnahme |
| Exposés | Exposé FP1/FP2 |
| Ziele und Ausschreibung | Lizenz ultralytics und Rechte HNEE |
| Zeitplanung | FP1 und FP2 fertig: März 2027 |
| Neurolign | Änderungen über das Board live |
| Rüdiger | Gruppen-Bot bleibt draußen |

Eine Karte trägt schon eine Aufgabe: „Bericht: Günstige Sensorik für den Scanner“ (liegt im Backlog).
Noch keine Karte wartet auf eine andere. Noch keine Datei hängt an einer Karte.

**Warum Gruppen und nicht mehrere Projekte?** Ein Projekt im Board ist ein Git-Repo.
Wir haben ein Repo für alles. Mehrere Projekte hießen mehrere Repos, und die Suche wäre zerrissen.
Darum: ein Projekt, und die Bereiche sind Gruppen auf der Mindmap.

## 7. Beispiele aus unserer Arbeit

**A. Neue Frage zur Sensorik.** Henri fragt: „Reicht ein günstiger Laser-Linienmodul für Risse?“
1. In der Gruppe „Recherchen“ eine Karte anlegen, Titel „Laser-Linie für Risse?“, Kind Topic.
2. In die Notizen die Frage und den Verweis auf den Bericht „Günstige Sensorik“ schreiben.
3. „→ To the board“. Die Aufgabe liegt jetzt in „Later“.
4. Den Text der Aufgabe mit „Recherche: …“ beginnen. Dann lädt der Agent den Skill `recherche`.
5. Aufgabe starten. Der Agent schreibt Bericht, Kurzfassung und Notizen und veröffentlicht sie als Plan.
6. Ihr lest den Plan und mergt. Ob die Aufgabe den Kartentext als Auftrag übernimmt: nicht geprüft.

**B. Seite gegen Portal entscheiden.** Das ist eine Entscheidung, keine Arbeit für einen Agenten.
1. Die Karte „Seite gegen Portal entscheiden“ steht in „Konstruktion Scanner“, der Punkt schon auf der Agenda.
2. Für das Treffen kann ein Agent vorbereiten: Aufgabe „Konstruktion: Vergleich Seite gegen Portal als Plan“
   (Skill `konstruktion`, Grundlage docs/konstruktion/vergleich-seite-portal.md).
3. Im Treffen entscheidet ihr. Der Punkt wird „Decided“, mit einer Zeile, warum.
4. Danach in der Karte die Entscheidung in die Notizen schreiben.

**C. Index C wartet auf die Reibwert-Messung.** So würde es gehen (heute noch nicht so angelegt):
1. Neue Karte „Reibwert per Kippversuch messen“ in „Konstruktion Scanner“.
2. In „Index C: Reibwert, Leisten, Laser“ bei „Waits on“ diese Karte wählen.
3. Jetzt zeigt Index C „Waits on: Reibwert …“ und die Messkarte „Needed by: Index C“.
4. Macht ihr beide zu Aufgaben, kennt das Board die Reihenfolge.
   Die Messung selbst macht ein Mensch an der Fotobox. Die Karte ist dann nur eine Erinnerung.

**D. Trainingsplan prüfen lassen.** Vor einem neuen Lauf, z. B. yolo11s am Mac:
1. Karte „Größere Modelle (yolo11s/m)“ in „Training und GPU“ öffnen.
2. Plan oder Prompt in die Notizen oder als Datei im Repo.
3. Aufgabe mit „Training prüfen: …“ beginnen. Der Agent lädt `training-pruefen`
   und prüft gegen docs/training-pruefliste.md (Vorwissen, Klassen, Maßstab).
4. Das Training selbst läuft am Mac oder auf der GPU, nicht im Board.

**E. Was NICHT ins Board gehört.** Agenten im Board laufen ohne Rückfrage. Darum bleibt draußen:
- Fotos, Labels, Rohbilder, Modellgewichte, Besprechungs-Transkripte (Böhme).
- Mails, Bestellungen, Käufe, Abgaben. Im Board entsteht nur ein Entwurf. Abschicken tun Menschen.
  Beispiel: Karte „Kosten und Bestellungen“ heißt planen, nicht bestellen.
- Rüdiger. Er bleibt in Telegram, Mails nur mit Jans Freigabe. Seine Karte ist nur ein Hinweis.
- Zugangsdaten und Server-Betrieb.

## 8. Kurz gemerkt

- Karte = Thema. Gruppe = Spalte mit Titelkarte. Bereiche sind Gruppen.
- Kind immer Topic. Wichtigkeit wird Priorität.
- Waits on = „erst das andere“.
- To the board = Arbeit für einen Agenten. Text mit „Recherche:“, „Konstruktion:“, „Training prüfen:“,
  „Exposé:“ oder „Stand:“ beginnen, dann nimmt er den passenden Skill.
- To the agenda = erst reden, dann entscheiden (Decided oder Parked).
