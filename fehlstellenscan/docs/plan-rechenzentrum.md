# Plan: Training im HNEE-KI-Labor (Entwurf 03.12.2026, nicht entschieden)

Quellen: Mail Prof. Böhme 26.11.2026 (uni/data/mails/11217.json), Onboarding AISL/KINL Version 3 vom 18.11.2026 und
Einführungspräsentation (beide verlinkt auf hnee.de/kinl), docs/recherche-training-optimierung.md (E1 bis E8),
docs/plan-trainingsagent.md (Messlatte, Seeds, Stoppregeln). Nichts davon ist eingerichtet, nichts gekauft, keine Mail
verschickt.

## 1. Was feststeht
- Böhme: Es gibt Kapazität. Ansprechpartner Prof. Jens Müller (Environmental Big Data Analytics), schon informiert.
  Vorgesehen sind Onboarding mit Zugang und eine kurze Schulung, „wie Sie Aufträge auf dem Rechner einsteuern“.
- Rechner laut Onboarding: `carrot` (Nvidia DGX H100, 8 H100, 640 GB Grafikspeicher, 2 TB RAM), `olive`
  (2 RTX A6000), `potato` (Speicher, rund 400 TB).
- Zugang: nur aus dem HNEE-Netz, von zuhause über das HNEE-VPN (WireGuard, Anleitung „VPN/Drives“ in der Zammad-
  Wissensdatenbank). Anmeldung per SSH-Schlüssel, der öffentliche Schlüssel geht an Müller, er legt das Konto an.
  Benutzername aus dem Namen (Umlaute als ue usw.).
- Software selbst: venv oder uv, Conda, Docker; JupyterLab im Browser möglich.
- Regeln: geteilter Rechner, „nicht übernutzen“, Prozesse, die Probleme machen, können beendet werden. Kein Backup,
  keine Verschlüsselung. Danksagung an das KINL in jeder Veröffentlichung (auch Abschlussarbeit, Poster), Meldung der
  Veröffentlichung an das Labor, auf Anfrage Bericht auf hnee.de/kinl.
- Nicht beschrieben: Warteschlange (SLURM o. ä.), Kontingent, Höchstdauer, Datenregeln. Weitere Regeln stehen in
  `/usage_notes.md` auf dem Server, lesbar erst nach dem Login.

## 2. Einrichtung (einmal, vom Mac)
1. **VPN** nach der Zammad-Anleitung einrichten und einmal verbinden.
2. **SSH-Schlüssel nur für das Labor** auf dem Mac erzeugen (eigener Schlüssel, nicht der für unseren Server):

       ssh-keygen -t ed25519 -f ~/.ssh/kinl -C "kinl"

   Erzeugt `~/.ssh/kinl` (privat, bleibt auf dem Mac, mit Passwort schützen) und `~/.ssh/kinl.pub` (öffentlich).
3. **Mail an Müller** mit `~/.ssh/kinl.pub` im Anhang und den Fragen aus Abschnitt 5 (Entwurf in Abschnitt 6).
4. Nach seiner Bestätigung einen Kurznamen in `~/.ssh/config` eintragen (Benutzername von Müller):

       Host kinl
           HostName carrot.aisl.c4ds.hnee.de
           User vorname.nachname
           IdentityFile ~/.ssh/kinl

   Danach reicht `ssh kinl` (VPN muss an sein). Als Erstes `cat /usage_notes.md` und `nvidia-smi` lesen.
5. Auf dem Labor-Rechner: eigener Ordner `~/fehlstellenscan`, eigene Umgebung mit genau der Mac-Version von
   ultralytics (8.4.210, sonst sind Läufe nicht vergleichbar):

       python3.11 -m venv .venv && . .venv/bin/activate && pip install ultralytics==8.4.210

## 3. Arbeitsweise
- **Daten hin:** Nur die fertigen Datensätze (Kacheln aus `kreuz.py bauen`, später Kodytek), nicht alle Rohbilder.
  Vom Mac per `rsync -a datensaetze/kreuz-1 kinl:fehlstellenscan/datensaetze/`. Skripte (`aufnahme/kreuz.py`,
  `mac/riss_unet.py`) gleich mit.
- **Lauf starten:** in einer `tmux`-Sitzung (läuft weiter, wenn der Laptop zugeklappt oder das VPN weg ist), mit
  `device=0` statt `mps`. Gibt `/usage_notes.md` eine Warteschlange vor, gilt die.
- **Ergebnisse zurück:** nach jedem Lauf sofort `runs/` und die Vorhersagen auf den Mac bzw. per scp auf unseren Server
  (data/laeufe/), weil das Labor kein Backup hat. Ausgewertet wird wie bisher am Server (`kreuz.py auswerten`).
- **Vergleichbarkeit:** CUDA rechnet anders als mps. Referenz und Experiment einer Frage laufen auf derselben
  Hardware. Wechselt das Training ins Labor, wird E1 dort neu gerechnet und gilt als Referenz; Mac-Zahlen bleiben
  nur als Vorgeschichte.
- **Fernsteuerung (Jan 03.12.2026: mit Müller klären, Voraussetzung für sinnvolle Nutzung):** Die Läufe sind klein
  (Mac ca. 30 min, im Labor vermutlich Minuten), von Hand je Lauf VPN, Login, Kopieren und Abholen lohnt kaum. Ziel:
  Unser Server startet Läufe selbst per SSH und holt die Ergebnisse ab (später Knopf in Neurolign). Braucht Müllers
  Okay, Zugang für einen Server außerhalb der HNEE (laut Onboarding gibt es ein eigenes AISL-VPN für Externe über
  support@hnee.de), einen eigenen Schlüssel nur dafür und feste Grenzen (eine GPU, nur der eigene Ordner). Auf dem
  Contabo-Server braucht ein VPN vermutlich root, also Plan und Jans Okay vor dem Einrichten. Mail-Entwurf Abschnitt 6.

## 4. Erste Läufe (Reihenfolge)
Vorher im Code nötig (Liste aus docs/plan-trainingsagent.md Abschnitt 10, nicht gebaut): Seeds in kreuz.py,
patience gleich Epochen, Vorhersage mit last.pt; in riss_unet.py das Modell der letzten Epoche speichern; Gerät
wählbar statt fest `mps`.

| Schritt | Was | Wozu | Mac-Zeit bisher |
|---|---|---|---|
| L0 | Überanpassungstest probe20 und ein nacht-n150-Lauf (g2) | Läuft alles? Ergebnis nahe am Mac? Echte Laufzeit auf H100 messen | probe20 6,5 min, n150 ca. 32 min |
| L1 | E1: n150 auf g1 bis g4 mit 3 Seeds (12 Läufe), U-Net auf g1 bis g4 mit 2 Seeds (8 Läufe) | Referenz und Seed-Rauschen; ohne sie ist kein Vergleich entscheidbar | 12,9 h |
| L2 | E7: Kodytek-Start mit 150 Epochen gegen COCO-Start, Seed-Zahl nach E1 | Bringt Kodytek als Startpunkt bei Altholz etwas (Ast-F1 +0,05)? | 4,3 bis 6,4 h |
| L3 | Nur wenn L2 einen Gewinn zeigt: Kodytek-seg in Größe s neu trainieren (16.073 Trainingsbilder, imgsz 1280), dann wie L2 gegen COCO-s | Die Frage „größeres Kodytek-Modell“ mit Zahlen statt Vermutung | Mac zu langsam |

Laufzeiten im Labor sind nicht gemessen; L0 liefert die Zahl. Die Läufe einer Stufe sind unabhängig und könnten auf
mehreren GPUs gleichzeitig laufen, wie viele gleichzeitig erlaubt sind, klärt Frage 2.

Einordnung (docs/ergebnis-training-30-11.md): s und m waren bei der jetzigen Datenmenge nicht besser als n. Der
Gewinn des Labors liegt vorerst in vielen parallelen Läufen mit Seeds, nicht in großen Modellen. Engpass bleiben
bestätigte Altholz-Fotos (E4, E5) und die Labelrichtlinie (E3).

## 5. Fragen an Prof. Müller
1. Welcher Rechner für uns: carrot oder olive? Wie viele GPUs dürfen wir gleichzeitig belegen, wie lange ein Lauf?
2. Gibt es eine Warteschlange (SLURM o. ä.) oder starten wir Läufe direkt (tmux)? Ruhezeiten oder Absprachen?
3. Kontingent: Stunden je Woche, Speicherplatz im Home-Ordner und auf potato?
4. Datenregeln: Holzfotos aus einem Studienprojekt, keine Personen. Gibt es Auflagen (Speicherort, Löschfristen)?
5. Zugang auch für Henri von Mulert und Felix Frankowiak (je eigenes Konto)?
6. Termin für Onboarding und Schulung, und ob sie vor Ort oder online geht.

## 6. Mail-Entwurf an Prof. Müller (Jan 03.12.2026, Absender Jan, nicht gesendet)
An: jens.mueller@hnee.de, Kopie: Henri von Mulert (hatte Böhme am 27.11. angekündigt, dass wir uns melden)
Betreff: Nutzung KI-Nachhaltigkeitslabor – Projekt Fehlstellenerkennung an Holz

    Sehr geehrter Herr Professor Müller,

    Prof. Böhme hat Ihnen sicher schon von unserem Projekt erzählt: Henri von Mulert, Felix Frankowiak und ich
    arbeiten an einer Fehlstellenerkennung an Holz (Bildsegmentierung mit YOLO, Daten sind Fotos von Holzbalken).
    Wir würden dafür gern das KI-Nachhaltigkeitslabor nutzen und haben vorab eine Frage zur Arbeitsweise.

    Unsere Trainingsläufe sind eher klein: Auf meinem Laptop dauert einer etwa eine halbe Stunde, bei Ihnen
    vermutlich nur Minuten. Wir brauchen aber viele davon, weil wir Einstellungen mit mehreren Wiederholungen
    vergleichen müssen, und sie kommen nicht auf einmal, sondern verteilt über die Woche: Wir labeln neue Fotos,
    ändern eine Einstellung, starten ein paar Läufe und sehen uns die Ergebnisse an, bevor wir über den nächsten
    Schritt entscheiden. Müssten wir dafür jedes Mal nach Eberswalde fahren und vor Ort warten, bis die Läufe
    durch sind, würde die Fahrt deutlich länger dauern als das Rechnen selbst, und die Nutzung würde sich für uns
    kaum lohnen.

    Darum zunächst eine grundsätzliche Frage: Wäre es nach Absprache erlaubt, Läufe von zuhause aus zu starten,
    auch ohne dass jemand die ganze Zeit angemeldet danebensitzt, und die Ergebnisse später abzuholen? Auf die
    genaue technische Umsetzung können wir gern später eingehen. Und gibt es bei Ihnen dafür vielleicht schon
    etwas, zum Beispiel eine Warteschlange oder einen anderen Weg, Aufträge aus der Ferne einzureichen? Dann
    würden wir uns natürlich danach richten.

    Dazu noch ein paar praktische Fragen:
    1. Welchen Rechner sollen wir nutzen, und wie viele GPUs dürfen wir gleichzeitig belegen?
    2. Wie viel Rechenzeit und Speicherplatz stehen uns zur Verfügung?
    3. Gibt es Auflagen für die Daten (Holzfotos, keine Personen)?
    4. Können Henri von Mulert und Felix Frankowiak ebenfalls einen Zugang bekommen?
    5. Wann wäre ein Termin für das Onboarding möglich?

    Vielen Dank und viele Grüße
    Jan Kleinke

Fassung 03.12.2026 auf Jans Wunsch: nur die Grundsatzfrage (Starten von zuhause erlaubt? Was gibt es schon?), keine
Technik. SSH-Schlüssel und Server-Zugang erst nach Müllers Antwort.
