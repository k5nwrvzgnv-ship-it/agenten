# Plan: Störungen bis zur Reparatur verfolgen, Server entmüllen

Freigegeben von Jan am 24.12.2026 ("Ganzer Plan", mit den Vorschlägen in Abschnitt 6). Was davon steht und was noch
aussteht, sagt Abschnitt 7. Die Abschnitte 1 bis 3 beschreiben den Stand vor der Umsetzung.
Gemessen aus: laeufe.jsonl, User-Journal, Prüf-Logs, Meldungen, Freigaben, Aufträgen, 7.316 Sitzungsprotokollen,
Dateisystem beider Server. "Belegt" = mit Befehl oder Codestelle gesehen. "Vermutet" steht ausdrücklich dabei.

## 1. Ursachen

### U1 Claude-Anmeldung abgelaufen, fünf Tage Stillstand (belegt)
- 09.12. 06:01 bis 14.12. 09:57: jeder Lauf von kleinanzeigen, uni und posteingang scheiterte mit "OAuth session
  expired and could not be refreshed". Am 27./28.11. dasselbe Bild mit gesperrtem Abo-Zugang des Agenten-Kontos.
- Alle Agenten hängen an einer Datei: ~/.claude/.credentials.json, Jans Login ([konto] quelle = "login").
- **Der nächste Ausfall hat ein Datum: Diese Anmeldung endet am 12.01.2027 um 10:51** (Feld refreshTokenExpiresAt).
  Laut Doku verlängert Benutzung sie nicht.
- Warum daraus 3.101 Fehlläufe wurden: claude_lauf kennt den Fehler nicht als eigene Art und gibt nur ok=False
  zurück. kleinanzeigen versucht es je Suche alle 5 Minuten neu, ohne Bremse.
- Warum es fünf Tage dauerte: posteingang meldete täglich, aber als Technikzeile ohne Handlung ("LaufFehler ...
  OAuth session expired"), bis 63 Mails offen waren. uni schrieb nur ins Log (uni/agent.py:1666) und meldete nichts.

### U2 Nachtprüfung rot seit 01.12. (belegt)
- Jede Nacht derselbe Test: agentkit/tests/test_schreibschutz.py. Er verlangt für jede verfolgte Datei in einem
  Agent-Ordner einen Schreibschutz oder eine begründete Ausnahme.
- Auslöser: Commit c27b202 (01.12., iPhone-App in fehlstellenscan), seitdem weitere. Heute 17 Dateien: 8 aus der App,
  9 Pläne und READMEs in uni und lia. Dazu 27 Bilder, PDFs und Modelle in fehlstellenscan/docs.
- **Eigentliche Ursache:** Der Commit-Hook wählt Tests nach Ordner und überspringt .md ganz
  (shared/pruefung/auswahl.py). Dieser Test gilt für alle Ordner, läuft beim Commit aber fast nie. Er braucht 0,1 s.
- Drei weitere Fehler gingen in der Dauermeldung unter: arbeitsplatz (02.12.), telegram (15. bis 17.12.),
  fehlstellenscan (24.12.). Die Meldung ist auf 3.000 Zeichen gekürzt.
- 7 der 13 Minuten Prüfzeit gehen an fehlstellenscan, einen Ordner, der seit 11.12. umgezogen ist.

### U3 Offene Claude-Chats (Speicher belegt, Grund teils vermutet)
- 50 Prozesse, davon 47 älter als ein Tag. Echter Bedarf 3,5 GB (RAM und Swap), nicht 4,7 GB: Die Summe der
  Einzelwerte zählt geteilten Speicher mehrfach.
- 34 Chats sind seit über 3 Tagen unbenutzt (2,4 GB), keiner davon hat laufende Unterprozesse.
- Passt zu Jans Arbeitsweise: 71 Eingaben zu "neuer Chat" oder Übergabe in 65 Sitzungen. Der alte bleibt offen.
- Die App zeigt nur 22 nicht archivierte Chats, 12 davon mit Prozess. Automatisches Archivieren steht auf "Nie".
  Vermutet: Auch archivierte Chats behalten ihren Prozess. Vor einer Automatik an einem Chat testen.

### U4 /tmp läuft voll (belegt)
- 426.784 Ordner aus eigenen Tests. Ein voller Prüflauf hinterlässt 469, an ruhigen Tagen kommt genau diese Zahl dazu.
- 19,7 GB Arbeitskopien alter Fehlstellen-Chats, davon 13,1 GB in zwei Kopien vom 01.12.
- Offen: Warum die 30-Tage-Regel des Systems für /tmp die Ordner ab 21.10. nicht löscht.

## 2. Agenten an Jans Korrekturen gemessen
25 Mail-Entwürfe (ohne die Folgefassungen): 10 direkt freigegeben, 10 geändert, 2 abgelehnt, 3 abgelaufen.
Die 10 geänderten brauchten zusammen 19 Runden. Zuordnung der 19 Kommentare, von mir gelesen:

| Klasse | Runden | Abhilfe |
|---|---|---|
| Nur Jan wusste es (Termin, Empfänger, neue Tatsache) | 12 | keine, das ist der Zweck der Freigabe |
| Zu lang, falscher Ton, überflüssige Frage | 3 | eine Regelzeile |
| Bezug fehlte (frühere Mail, beteiligte Person) | 2 | eine Regelzeile |
| Gleicher Anhang doppelt | 2 | Python prüft die Prüfsumme (agentkit.mail) |

**Folge:** 7 vermeidbare Fälle sind zu wenig für einen Vorher-Nachher-Vergleich mit zurückgehaltenen Fällen. Schritt 4
schrumpft auf die Anhangprüfung mit Test und zwei Regelvorschläge. Eine Verbesserung behaupte ich daraus nicht.

## 3. Was vom November offen ist
| Befund | Heute |
|---|---|
| B3 offene Chats | 39 Prozesse damals, 50 heute |
| B8 Sicherung nur Git | offen, rund 5 GB Arbeitsdaten nur auf diesem Server |
| B9 kaum genutzte Oberflächen | Journal, 30 Tage: Uni-Portal 4 Zugriffe, Arbeitsplatz 1. Leitstand schreibt keine mit |
| B15 Worktrees | beide noch da, einer mit Kopie einer .env und 23 geänderten Dateien |
| B16 STATUS zu groß | 140 KB im Hauptordner, 94 KB in uni |
| B17 kein Lebenszeichen | offen |
| B20 Meldungen nachts | 34 von 110 seit 24.11., 24 davon die Nachtprüfung |

Warum sie liegen blieben: Sie stehen als "wartet auf Jan" in der STATUS.md. Diese Liste erinnert niemanden.

## 4. Plan

**Vor dem 12.01.: Anmeldung entkoppeln.** Jan erzeugt mit `claude setup-token` ein Token für die Agenten (gilt laut Doku
ein Jahr, braucht Pro). Es kommt nach shared/.env, `[konto] quelle` wird "token". Chats und Agenten hängen dann nicht
mehr am selben Login. Das alte Token dort stammt vom gesperrten Agenten-Konto und wird ersetzt.

**A. Reparieren (keine neue Software)**
1. pruefen.sh legt temporäre Ordner in den Wegwerf-Ordner, den es am Ende selbst löscht (TMPDIR).
2. Der Schreibschutz-Test läuft bei jedem Commit, auch bei .md. Die 9 Pläne und READMEs bekommen je eine Ausnahme mit
   Grund, wie der Test es vorsieht. fehlstellenscan kommt aus der Prüfung, sobald L4 geklärt ist.
3. claude_lauf erkennt "Anmeldung ungültig" als eigene Art von Pausiert: nach dem ersten Fehler pausieren zeitgesteuerte
   Läufe aller Agenten, Probelauf mit wachsendem Abstand (5 Minuten bis 1 Stunde), genau eine Meldung mit dem Befehl,
   der hilft. kleinanzeigen fängt Pausiert schon ab und braucht keine Änderung.
4. Warnung 14 Tage bevor Token oder Anmeldung enden.

**B. Sichern.** restic, verschlüsselt, nachts, ohne Modelle und ladbare Dateien. Dann Rückspielprobe auf dem Mac mit
Prüfsummen. gitleaks über den Git-Verlauf. Beide als einzelne Programmdatei in ~/.local/bin, ohne sudo.

**C. Schleife schließen.** Eine Warteschlange `shared/vorgaenge/`, gebaut wie die bestehenden. Nachtprüfung, ausfall@,
claude_lauf und Sicherung melden dorthin statt direkt an Jan.
- Gleiche Störung = derselbe Vorgang. Nachricht bei: neu, Vorschlag fertig, erledigt. Sonst eine Erinnerung je Woche.
- Claude liest Vorgang und Log, bereitet die Änderung in einem getrennten Worktree mit Test vor. Jan gibt frei wie
  bei einer Mail. Erst danach übernimmt Python und prüft nach. Erledigt ist ein Vorgang nur mit grünem Nachweis.
- Zeitgeber, die nicht mehr feuern, prüft die Zentrale stündlich. Lebenszeichen an einen Dienst außerhalb.

**D. Entmüllen** nach Abschnitt 5, dazu Fristen je Datenart, die Python täglich durchsetzt.

**E. Nachweis.** Fünf ausgelöste Störungen in Testkopien, je unter 2 Stunden erkannt. Sieben grüne Nächte.
Vergleich nach 30 Tagen per Skript.

## 5. Löschliste
Gelöscht wird erst nach der ersten geglückten Rückspielprobe (B). Ausnahme auf Jans Wunsch: L1, reine Testreste.

| Nr | Was | Größe | Letzter Nutzer | Wiederherstellbar | Vorschlag |
|---|---|---|---|---|---|
| L1 | /tmp/tmp* (Ordner von User agent, älter als 1 Tag) | 426.784 Ordner, rund 8 GB | eigene Tests | nicht nötig | löschen |
| L2 | /tmp/claude-1002/-home-agent-agenten-fehlstellenscan, Chats 198a8065 und 7d07bcda | 13,1 GB | Chats, zuletzt 01.12., geschlossen | ja bis auf 143 MB (Bildschirmfotos und Prüfskripte), belegt per Prüfsumme | löschen |
| L3 | Übrige Arbeitsordner dort | 6,6 GB | Chats 26.11. bis 11.12. | teils nicht: rund 600 Bilder in echt/B004 bis B007 (0,8 GB) und Zwischenstände von Berechnungen (0,45 GB) liegen nur dort. HEIC-Fotos sind alle auch woanders (Prüfsummen, 24.12.) | Jan entscheidet über echt/B004 bis B007, dann löschen. Liste: shared/pflege/data/alte-chats-nur-dort.txt |
| L4 | ~/agenten/fehlstellenscan/data | 13 GB | umgezogen 11.12. | bis auf 2,7 GB ja (Name und Größe). Drüben fehlen: neurolign-probe 1,6 GB, Teile von neurolign 0,8 GB, vorlabel-claude 0,2 GB, besprechungen 27 MB | Fehlendes rüberkopieren, Prüfsummen, dann löschen |
| L5 | ~/agenten/fehlstellenscan/.venv | 1,2 GB | keiner | ja, neu installierbar | mit L4 löschen |
| L6 | ~/.cache/pip | 886 MB | pip | ja | löschen |
| L7 | Protokolle der Rüdiger-Läufe (~/.claude/projects/...nur-lesen-fehlstellenscan) | 951 MB | Rüdiger, zuletzt 10.12. | nein | löschen, wenn Jan sie nicht braucht |
| L8 | Protokolle der kleinanzeigen-Läufe | 370 MB | kleinanzeigen | nein, Kennzahlen stehen in laeufe.jsonl | Frist 14 Tage, nur Läufe des Agenten (entrypoint sdk-cli), Jans eigene Chats im selben Ordner bleiben |
| L9 | lia/.claude/worktrees/rollen-... | 6 MB | keiner, alles in main | ja | entfernen |
| L10 | lia/.claude/worktrees/quirky-... | 7 MB | Fertige, nie übernommene Arbeit vom 02.11.: Rollentabelle für lia/theater (8 Dateien, mit Tests), dazu Kopie einer .env | nein | **behalten**, Übernahme im Chat lia/theater entscheiden |
| L11 | commit.sperre im Hauptordner | leer | keiner, die echte liegt in .git/ | ja | löschen |

Zusammen rund 38 GB, die Platte fiele von 73 auf etwa 35 GB belegt. L2 und L4 teilen sich 6 GB über Hardlinks (in der
Summe nur einmal gezählt): L2 allein macht rund 7 GB frei, der Rest erst mit L4.
Nicht auf der Liste, weil benutzt oder unklar: ~/.vscode-server (3,4 GB), uni/data/kurse (3,2 GB), ~/upload,
~/holzbalken-skript, ~/board-vorbereitung, /home/fleet (für mich nicht lesbar).

## 6. Entscheidungen von Jan
1. Plan A bis E so umsetzen?
2. Ort der Sicherung. Vorschlag: Projektserver (157 GB frei). Henri und Felix arbeiten dort, restic verschlüsselt aber
   schon hier, und das Kennwort liegt nur bei Jan. Lias Schülerdaten wären verschlüsselt dabei.
3. Lebenszeichen. Vorschlag: healthchecks.io, dafür legt Jan selbst ein kostenloses Konto an.
4. Die 34 Chats beenden, die seit über 3 Tagen ruhen? Die Protokolle bleiben auf der Platte.

## 7. Stand der Umsetzung (25.12.2026)
| Teil | Stand |
|---|---|
| A1 Testreste | fertig: TMPDIR im Wegwerf-Ordner von pruefen.sh |
| A2 Schreibschutz-Test | fertig: läuft bei jedem Commit. 5 Einträge für 9 Texte. fehlstellenscan ausgenommen (kein Dienst mehr eingeschaltet, test_umgezogen wacht darüber) |
| A3, A4 Anmeldung | fertig: agentkit.anmeldung. Wirkt in Diensten, die dauerhaft laufen, erst nach deren Neustart |
| Token für die Agenten | offen, braucht Jan, vor dem 12.01.2027 |
| B Sicherung | läuft: shared/sicherung/daten.py, jede Nacht nach dem Push. Rückspielprobe auf Jans Mac geglückt am 25.12.2026, 6.691 Dateien per Prüfsumme gleich |
| B gitleaks | fertig: 1.143 Commits, 2 Treffer, beides Prüfdaten eines Tests |
| C Vorgänge | fertig: agentkit.vorgaenge, agentkit.bremse, shared/pflege. Startet stündlich aus der Zentrale, sobald sie neu gestartet ist |
| C Lebenszeichen | fertig bis auf die Adresse: LEBENSZEICHEN_URL in shared/.env, Konto legt Jan an |
| D fehlstellenscan | Fehlendes kopiert nach ~/fehlstellenscan-altbestand auf dem Projektserver, 3.686 Dateien, alle Prüfsummen gleich. Nicht kopiert: 2 Caddy-Dateien mit Passwortzeilen |
| D Löschliste | frei seit der Rückspielprobe. L1 und L8 erledigt shared/pflege/fristen.py, sobald die Zentrale neu gestartet ist. L2 bis L7, L9 und L11 mit Jan |
| E Störungen | alle fünf in Testkopien ausgelöst, erkannt und bis zum Ende geführt |
| E sieben grüne Nächte | zählt ab der Nacht zum 26.12.2026. Die Nacht zum 25.12. war rot: Fehler in shared/pflege (veralteter Python-Zwischenspeicher), behoben |
| E Vergleich | Basis gemessen: shared/pflege/vergleich.py, fällig am 23.01.2027 |

Abweichungen vom Plan:
- ausfall@ schickt den ersten Ausfall weiter selbst (tagsüber sofort, die Zentrale auch nachts), sonst bliebe ein
  Ausfall der Zentrale stumm. Wiederholungen zählen nur noch im Vorgang.
- Ein roter Test fällt beim Commit sofort auf, sonst erst in der Nachtprüfung. "Binnen 2 Stunden" gilt für ihn ab da.
- Zugangsdaten (.env) sind nicht in der Sicherung. Nach einem Totalverlust erneuert Jan sie.
- Reparaturvorschläge gibt es nur für rote Tests. Für andere Störungen nennt der Vorgang Jan den nächsten Schritt.
