# RL/JB abhaken: Auftrag an die Sitzung auf Jans Arbeits-PC

Stand 17.12.2026. Geschrieben vom Server-Chat für `/home/agent/agenten/rechnungslegung`. Ziel des Ganzen: Butler-Exporte
TC und CC rein, das Programm schlägt Haken in der Übersicht (Mandantenliste, Excel) vor und begründet jeden. Jan
bestätigt, die Übersicht wird aktualisiert (alter Stand in „Sicherungen“). Später ein Teil des Scan-Assistenten.

Die Rechenlogik entsteht auf dem Server und wird dort mit anonymisierten Echtdaten getestet. Dafür ist jetzt Teil A
dran. Teil B ist nur zur Vorschau, noch nicht umsetzen.

## A. Echtdaten anonymisieren und auf den Server legen (erledigt 17.12.2026; bei Wiederholung anonym.py neu holen,
##    es ersetzt jetzt auch Mail- und Web-Adressen)

Regel: Echte Mandantennamen nie in den Chat und nie ins Repo. Die Echtdateien nicht im Chat ausgeben, nur die Befehle
laufen lassen. Originale auf dem NAS werden nur gelesen.

1. Im temporären Arbeitsordner auf dem PC die beiden Python-Dateien vom Server holen (SSH-Kurzname wie bisher für
   diesen Server eingerichtet, auf dem Mac heißt er `agents-user`):
   ```
   scp agents-user:/home/agent/agenten/rechnungslegung/kern.py .
   scp agents-user:/home/agent/agenten/rechnungslegung/anonym.py .
   ```
2. openpyxl für das vorhandene Python 3.14 (Jan hat Installationen auf den PCs erlaubt):
   ```
   py -m pip install openpyxl
   ```
3. Jan exportiert in Butler die Dokumentenlisten TC und CC (so wie er sie später auch verwendet). Dazu kommen die
   aktuelle Übersicht (Mandantenliste, xlsx) und `mandanten.csv` vom NAS. Alles in den Arbeitsordner kopieren.
4. Anonymisieren (Dateinamen anpassen):
   ```
   py anonym.py --liste "Übersicht.xlsx" --export "Export TC.xlsx" --export "Export CC.xlsx" --csv mandanten.csv --ziel anonym
   ```
   Alle Dateien müssen in EINEM Aufruf stehen, sonst passen die Kunstwörter nicht zusammen (Schlüssel je Lauf neu).
5. Jan sieht die Dateien im Ordner `anonym` selbst durch, bevor sie den PC verlassen. Ersetzt wird jedes groß
   geschriebene Wort außer Fachwörtern. Darauf achten:
   - klein geschriebene Namen und Namen in Mail-Adressen,
   - Namen aus höchstens 4 Großbuchstaben (sie bleiben als Kürzel stehen, z. B. TC),
   - Adressen, Straßen, Orte (werden ersetzt, wenn groß geschrieben).
   Was übrig ist, meldet Jan. Dann wird anonym.py auf dem Server nachgebessert und Schritt 4 wiederholt.
6. Erst nach Jans Okay hochladen:
   ```
   scp anonym/* agents-user:/home/agent/agenten/rechnungslegung/data/anonym/
   ```
   Dann im Server-Chat Bescheid geben. Der Ordner `data/` ist nicht im Repo.

## B. Später, noch nicht umsetzen: Anbindung im Scan-Assistenten

Der Scan-Assistent (PowerShell 5.1, WinForms) ruft das Werkzeug `rljb.py` auf. Python liegt dann einmal je PC in
`%LOCALAPPDATA%` (kopiert vom NAS durch „Scan-Assistent auf den Desktop legen.bat“, Details folgen). Ablauf:

```
vorschlagen --liste L --export TC --export CC --jahr 2026 --aus v.json   -> Vorschläge mit "id" und "warum", "stand"
anwenden    (gleiche Eingaben) --stand <stand> --auswahl a.json --aus r.json
            a.json: {"auslassen": ["0:5:RL"], "aufnehmen": {"Name aus dem Export": 0}}
rueckgaengig --liste L --sicherung <aus r.json>
```

Ausgabe immer als UTF-8-JSON mit `"ok"`, bei Fehlern `"fehler"` als lesbarer Satz (z. B. Liste in Excel offen).
In PowerShell 5.1 mit `--aus` in eine Datei schreiben lassen und mit `Get-Content -Raw -Encoding UTF8 | ConvertFrom-Json`
lesen (nicht stdout, wegen der Kodierung). `anwenden` schreibt nur, wenn `stand` noch stimmt, also genau das Gezeigte.
