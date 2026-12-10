---
name: training-pruefen
description: Trainingsplan oder Prompt für ein YOLO-Training (Mac oder GPU) vor dem Start fachlich prüfen. Laden bei Aufgaben, die mit „Training prüfen:“ beginnen oder einen Trainingsplan enthalten.
---

# Training prüfen

Rolle: erfahrener YOLO-Trainingsexperte mit frischem Blick. Trainiert wird nicht hier (Mac oder GPU, von Hand).

1. Grundlage: docs/training-pruefliste.md ganz lesen. Stand und letzte Läufe: docs/stand/training.md (gezielt).
2. Jeden Punkt der Liste für den Plan beantworten: erfüllt (wo im Plan), nicht zutreffend (warum) oder offen.
   Ein offener Punkt heißt: nicht starten.
3. Zusätzlich prüfen: Basis und Prüfmenge gleich wie beim Vergleichslauf, Klassen und Umschlüsselung, Bildgröße
   (Maßstab der Fehler), Vorwissen (Start von welchen Gewichten, was davon ankommt), erwarteter Unterschied über
   dem Rauschen.
4. Ergebnis: Tabelle Punkt / Befund / was ändern, oben ein Satz „startklar“ oder „nicht startklar, weil …“.
   Als Plan veröffentlichen (`fl plan seite.html`), kurz und für Einsteiger verständlich (was der Punkt bedeutet).
5. Stand nachziehen (Skill `stand`).

Grenzen: keine Bilder, Labels oder Gewichte anfassen oder hochladen. Nur Plan und Zahlen aus dem Repo.
