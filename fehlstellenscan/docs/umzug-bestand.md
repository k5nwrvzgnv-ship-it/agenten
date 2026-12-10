# Bestandsaufnahme Server-Umzug Fehlstellen-Scan (09.12.2026)

Grundlage für den Umzug nach docs/plan-server-umzug.md. Nur gelesen, nichts geändert. Alter Server 84.247.188.205
(Ubuntu 24.04.5, Python 3.12.3), neuer Server Contabo Cloud VPS 6, noch leer.

## Zusammenfassung
- Zieht um: Neurolign (Dienst fehlstellenscan-neurolign, 127.0.0.1:8796 hinter Caddy), der ganze Code, rund
  10 GB Daten (data/neurolign/aufnahmen 8,0 GB, export 0,9 GB, laeufe 0,6 GB, Rest klein), Konten und Passkeys.
- Rüdiger zieht mit (Jan 09.12.2026, vorher „bleibt“). Dafür muss die Anbindung an Jans Zentrale raus
  (Freischalten, „Ändern“ aus der Zentrale, Ausfallmeldung, gemeinsame Warteschlangen), Mails laufen je
  Auftraggeber über ein eigenes Postfach, Claude vorerst über Jans Abo. Einzelheiten in Abschnitt 5.
- Fällt weg: KI-Sicht und Claude-Vorlabeln (kisicht.py, vorlabel_claude.py, claudelabel.py, data/vorlabel-claude
  204 MB, data/neurolign/ki-sicht 797 MB). aufnahme/vorlabeln.py darf nicht weg: kette.py und bilder.py nutzen es.
- Neurolign braucht kein agentkit (nur agent.py, test_umgebung.py, Rüdiger und KI-Sicht). Passkeys hängen an
  rp_id neurolign.meldro.de: Name bleibt, also bleiben Passkeys gültig, wenn data/neurolign/zugang mitzieht.
- Größte Risiken: (1) Rüdiger braucht Umbau (agentkit-Teile, Postfach je Person, Claude-Abo); (2) Abgleich beim
  Umschalten (Labels, Konten) ohne Labelpause verliert Arbeit; (3) Mac-Tunnel, Abgleich und GPU-Board zeigen auf
  agents-user bzw. agent@ und Pfad agenten/fehlstellenscan; (4) im Git-Verlauf stehen Telegram-IDs und
  HNEE-Mailadressen (vor einem späteren GitHub-Push prüfen); (5) keine automatische Sicherung der Labels.

## 1. Dienste und Zeitsteuerung
Keine Timer, keine crontab (`no crontab for agent`). Units in ~/.config/systemd/user, Vorlagen in systemd/.

| Unit | Einordnung | Was | Grenzen |
|---|---|---|---|
| fehlstellenscan-neurolign.service | zieht um | aufnahme/server.py --server --anmeldung --port 8796 --mac-port 8797 --env .env --python .venv/bin/python data/neurolign/aufnahmen | MemoryMax=768M, Restart=on-failure, StartLimit 5/300 s, OnFailure=ausfall@ |
| fehlstellenscan-gruppe.service | zieht um (nach Umbau) | gruppe.py (Rüdiger, Long-Polling, claude -p als Kind) | MemoryMax=1G, StartLimit 5/600 s, OnFailure=ausfall@ |
| ausfall@fehlstellenscan-*.service | fällt weg, Ersatz neu (Meldung in die Gruppe) | shared/systemd/ausfall@.service, python3 -m agentkit.ausfall (Meldung über Zentrale) | MemoryMax=200M |
| systemd-run --scope fehlstellenscan-kisicht-* | fällt weg | aufnahme/kisicht.py:122 | Scope mit MemoryMax |
| systemd-run --scope konstruktion.bauen | zieht mit Rüdiger um | konstruktion/hintergrund.py:20 | MemoryMax=SPEICHER |

- Abweichung: systemd/fehlstellenscan-neurolign.service:16 im Repo hat kein `--anmeldung`, die installierte Unit
  schon (seit 01.12.). Auf dem neuen Server die installierte Fassung nehmen, Vorlage im Repo nachziehen.
- Beide Units: WorkingDirectory und ExecStart fest /home/agent/agenten/fehlstellenscan.
- Ports: 8796 Neurolign (nur 127.0.0.1), 8797 Ende des Mac-Tunnels (lauscht sshd, ohne Prozess bei agent sichtbar).
  Mac: 8765 Neurolign lokal, 8766 Tunnel-Eingang. Andere Dienste hier (8787 kcalbot, 8791 lia, 8793, 8794 uni)
  bleiben.
- Fünf fehlgeschlagene run-u*.scope stehen in `systemctl --user list-units` (alte Scratchpad-Läufe aus
  simulation, B004-B007), harmlos, ziehen nicht um.

## 2. Web und Netz
Caddy (/etc/caddy/Caddyfile, root, lesbar), Block heute:
```
neurolign.meldro.de {
	request_body { max_size 50MB }
	header Strict-Transport-Security "max-age=31536000"
	reverse_proxy 127.0.0.1:8796 { header_up -X-Nutzer }
}
```
- Seit 01.12. keine basicauth mehr: Anmeldung macht Neurolign selbst (Passwort scrypt, Passkeys). `header_up
  -X-Nutzer` entfernt den Kopf, damit niemand einen Namen vortäuscht. Dieser Block geht 1:1 auf den neuen Server.
- Veraltet mit Basic-Auth-Hashes (jan, henri, felix): /etc/caddy/Caddyfile.vor-anmeldung, data/caddy-neurolign.txt,
  data/Caddyfile.neu (Kopie mit kcal, lia, uni). Ziehen nicht um.
- Andere Blöcke (kcal, lia, uni) betreffen fehlstellenscan nicht.
- DNS (Nameserver INWX, Zone meldro.de): neurolign A -> 84.247.188.205 und AAAA -> 2a02:c207:3020:9076::1 (alter
  Server), TTL seit 09.12.2026 300 (vorher 3600). Platzhalter *.meldro.de und meldro.de -> 185.181.104.242 (nicht
  dieser Server). Beim Umschalten beide Einträge ändern: A -> 77.216.234.154, AAAA -> 2a02:c207:3021:6011::1.
  Keine Probe-Adresse: Neurolign hat neurolign.meldro.de fest (aufnahme/zugang.py:9, Herkunftsprüfung), unter
  anderem Namen ginge keine Anmeldung. Probe drüben per SSH-Tunnel, dann direkt umschalten.
- SSH von außen (~/.ssh/authorized_keys, nur Kommentare):
  - Zeile 1 `jan-mac->contabo-agents`, keine Optionen: Mac (Host agents-user), Tunnel ssh -R 8797, Abgleich,
    Werkbank, Training über Tunnel.
  - Zeile 2 `jan-work`, Zeile 3 `kumpel-dashboard`: nicht fehlstellenscan.
  - Zeile 4 `gpu-fehlstellenscan`: `command="/usr/bin/rrsync -ro /home/agent/agenten/fehlstellenscan/data/export",restrict`.
    Das GPU-Board holt damit `agent@neurolign.meldro.de:altholz-3/` und `:gewichte/` (docs/prompt-gpu-training.md:15,
    docs/prompt-gpu-varianten.md:13). Ziel liegt in data/export (altholz-3, gewichte, kodytek-seg-1 u. a.), nicht in
    ~/gewichte. Offener Punkt 11 der STATUS (Zeile entfernen) gilt weiter.
  - Neuer Server braucht: rrsync (Paket rsync) und eine gleichwertige Zeile für den Nutzer, der data/export hält.
- sshd (ohne root lesbar): PasswordAuthentication no, PermitRootLogin prohibit-password; AllowTcpForwarding,
  GatewayPorts nicht gesetzt (Vorgabe: Weiterleitung erlaubt, GatewayPorts no, passt zu -R 127.0.0.1:8797).
  /etc/ssh/sshd_config.d/50-cloud-init.conf nicht lesbar -> Jan prüft (unten Nr. 1).

## 3. Code und Abhängigkeiten
Fest verdrahtet (im Python-Code kein /home/agent und kein ~/agenten; Pfade über HIER = Path(__file__)):
- Server-Pfade: systemd/fehlstellenscan-neurolign.service:16, systemd/fehlstellenscan-gruppe.service:15-16,
  .venv/lib/python3.12/site-packages/agentkit.pth (-> /home/agent/agenten/shared).
- Domain: aufnahme/zugang.py:9 `HOST = "neurolign.meldro.de"` (rp_id der Passkeys, Herkunftsprüfung),
  aufnahme/server.py:13 (Doku), tests/test_neurolign_server.py:18, tests/test_anmeldung.py:14 (Testdaten mit rp_id),
  gruppe_logik.py:61 und :329 (Rüdiger-Prompt, nennt auch Vorlabeln und KI-Sicht).
- Ports: aufnahme/tunnel.py:16-17 (8797, 8766), aufnahme/server.py:1642, :1650 (8766, 8796),
  mac/neurolign_dienst.sh:14, :24, mac/neurolign_einrichten.sh:76.
- Server-Name und Fernpfad (Mac): mac/neurolign_dienst.sh:11, mac/neurolign_einrichten.sh:9-10,
  mac/neurolign_abgleich.sh:16-17, mac/werkbank_val.sh:8-9, mac/werkbank_einrichten.sh:7 (alle `agents-user`,
  `agenten/fehlstellenscan/...`). GPU: docs/prompt-gpu-training.md:15, docs/prompt-gpu-varianten.md:13 (`agent@`).
- Hauptordner: gruppe.py:52 `WURZEL = HIER.parent`, gruppe_logik.py:46 NIE_LESEN, :49-76 lese_ordner_karte
  (liest auch ../uni und ../holzbalkenscan). Nur Rüdiger.
- Mac-lokal, bleibt: mac/*.sh `HIER=$HOME/fehlstellenscan`, mac/riss_unet.py:32.

agentkit-Importe:
| Datei | Module | Teil |
|---|---|---|
| agent.py:30 | auftraege, log | Einstieg für Aufträge der Zentrale; auf dem neuen Server ohne Zentrale sinnlos |
| gruppe.py:44 | auftraege, claude_lauf, config, freigabe, imap, log, mail, mailauftrag, meldungen | zieht um, Abschnitt 5 |
| gruppe_logik.py:21 | entwurfsanzeige | zieht um |
| vorlabel_claude.py:27 | claude_lauf, einstellungen | fällt weg |
| tests/test_gruppe_logik.py:296 | entwurfsanzeige | zieht um |
| tests/test_kisicht.py:16 | claude_lauf | fällt weg |
| tests/test_umgebung.py:9 | auftraege | zieht um, Import muss raus |

Ergebnis: Der umziehende Teil (aufnahme/, datensatz.py, masken.py, balken.py, auswertung.py, werkbank.py,
risse_als_linie.py, konstruktion/, simulation/, mac/) braucht kein agentkit-Modul, nur Rüdiger (Abschnitt 5).
Ausfallmeldung kommt neu (Plan).

Python und Pakete:
- Python 3.12.3 (System und .venv), include-system-site-packages=false. .venv 1,2 GB, auf dem neuen Server neu bauen.
- requirements.txt: numpy 2.5.4, pillow 13.0.0, opencv-python-headless 5.0.0.93, pillow-heif 1.9.0,
  build123d 0.13.0, bd_warehouse 0.4.0. pip freeze stimmt dazu; alle weiteren Pakete (scipy, scikit-learn,
  requests, ipython, ocp ...) kommen über build123d und bd_warehouse. Kein ultralytics, kein torch auf dem Server.
- Systempakete hier vorhanden und gebraucht: python3-venv 3.12.3, git 2.43, rsync (mit /usr/bin/rrsync), caddy,
  node (JS-Tests tests/js/*.mjs, sonst übersprungen), curl (mac/neurolign_einrichten.sh prüft per ssh ... curl),
  libgl1 und libheif1 installiert (opencv-headless und pillow-heif bringen eigene Bibliotheken mit, ob die
  System-Pakete nötig sind, ist nicht geprüft). systemd-run --user (Scopes für Konstruktion).
- Linter: ruff aus /home/agent/agenten/.venv mit ruff.toml im Hauptordner (extend-exclude data, logs). Das neue
  Repo braucht eigene ruff.toml, eigenes Prüfskript und Hook.

Tests (tests/, 41 Python-Dateien, 4 JS):
- In pruefen.sh:43 als `"fehlstellenscan|.venv/bin/python|tests"`. shared/pruefung/auswahl.py ist allgemein
  (Bereich aus pruefen.sh), fehlstellenscan nur als Beispiel in shared/pruefung/tests/test_auswahl.py:7, :24-25.
- Rüdiger: test_gruppe_logik.py (agentkit) zieht mit, muss zum Umbau aus Abschnitt 5 passen.
- Fallen weg: test_kisicht.py (agentkit), test_claudelabel.py. test_vorlabeln.py prüft auch Hilfsfunktionen, die
  kette.py nutzt (vereinfachen, NAME, namen_aus_yaml): nur kürzen, nicht ganz streichen.
- Muss geändert werden: test_umgebung.py (agentkit-Import).
- Unklar: test_textprompt.py (aufnahme/textprompt.py, YOLOE/SAM-3-Test auf dem Mac, nutzt vorlabeln.py, kein Claude).
- Alle übrigen ziehen um, ohne agentkit oder shared. test_konstruktion*.py und test_simulation*.py brauchen build123d.

## 4. Was wegfällt (Vorlabeln und KI-Sicht)
Dateien: vorlabel_claude.py, aufnahme/kisicht.py, claudelabel.py, tests/test_kisicht.py, tests/test_claudelabel.py,
docs/plan-vorlabeln.md. Daten: data/vorlabel-claude (204 MB), data/neurolign/ki-sicht (797 MB).

Stellen im Code:
- aufnahme/server.py:42, :50 (import kisicht), :1379-1384 (/api/kisicht-schaetzen, /api/kisicht,
  /api/kisicht-abbrechen), :1615-1617 (KiSicht mit vorlabel_claude.py im Servermodus).
- aufnahme/zugang.py:49-51 (Rechte der kisicht-Wege).
- Modell-Vorlabeln (über den Mac-Tunnel): server.py:989-1061 (vorlabeln_fern, vorlabel_abholen, vorlabel_stand),
  :1323-1329, :1385-1391, :1437-1445, :1484-1485, :1557-1558; zugang.py:47-48; tunnel.py:6, :23; kette.py:1259-1470
  (vorlabeln_stand, _starten, _vorlabeln, _ab, vorlabel_einfuegen, _abbrechen).
- Seiten: aufnahme/seite/vorlabeln.js, vorlabeln.css; galerie.html:17 (Knopf), :30 (Skript); galerie.js:39-48, :99,
  :109; labeln.html:30; labeln.js:422, :596-605 (Knopf vlkopf); labeln.css.
- Rüdiger-Prompt gruppe_logik.py:329 nennt Vorlabeln und KI-Sicht.

Was bricht, wenn man zu viel entfernt:
- aufnahme/vorlabeln.py ist Grundlage für kette.py (vl.vereinfachen :62, GENAUIGKEIT :142, NAME :1226,
  namen_aus_yaml :1256), bilder.py:157 (Kacheln) und textprompt.py. Bleibt, nur die Lauf-Teile können raus.
- 692 Label-Dateien in data/neurolign/aufnahmen enthalten `"vorlabel"` (von bzw. a). kette.py:569, :899, :1424,
  :1454 behandeln diese Objekte (offene Vorlabel). Die Logik muss bleiben, solange solche Labels existieren.
- server.py startet KiSicht im Servermodus fest: ohne kisicht.py bricht der Start, also Import und :1615-1617 zusammen
  entfernen. JS: vorlabeln.js definiert VL, labeln.js und galerie.js rufen VL.* auf.
- Ob "Vorlabeln fällt weg" auch das Modell-Vorlabeln über den Mac meint oder nur die Claude-Teile: offene Entscheidung.

## 5. Rüdiger zieht mit (Jan 09.12.2026)
Was er heute nutzt:
- Liest (gruppe_logik.py:49-76): data/gruppe/spiegel, unterlagen/, docs/, konfig/, data/laeufe, annotationen,
  rohbilder, pruefung, datensaetze, modelle, gruppe/dateien, konstruktion, dazu ../uni (Normen DIN 4074, EN 14080/14081,
  Kursunterlagen) und ../holzbalkenscan. Die zwei letzten liegen drüben nicht.
- Schreibt: data/gruppe (verlauf.jsonl, stand.json, unbekannt.jsonl, mails/, dateien/, spiegel/), logs/gruppe.log,
  data/konstruktion und über konstruktion.bauen docs/konstruktion (konstruktion/bauen.py:31-32). Mit Rüdiger drüben
  liegt das wieder in einem Repo; Bauten aus der Gruppe ändern Dateien im Dienst-Ordner, die committet werden müssen.
- Code: gruppe.py:47-48 importiert konstruktion/ (braucht build123d, bd_warehouse).

Anbindung an Jans Zentrale (fällt weg, Ersatz nötig):
| Stelle | Heute | Ersatz (Vorschlag) |
|---|---|---|
| gruppe.py:739-771 Freischalten | meldungen.melden an Jan über die Zentrale, Knopf dort | Knopf in der Gruppe oder im Einzelchat mit Rüdiger, wirkt nur für Jan (wie Freigeben) |
| gruppe.py:461-476, :571-576 „Ändern“ | Auftrag aus der Zentrale (quelle telegram-aendern) | entfällt, Ändern nur per Antwort in der Gruppe (geht schon) |
| freigabe.* (gruppe.py:324-334, :483, :522, :540-556) | Warteschlange shared/freigabe, anzeige=GRUPPE | eigene Ablage im Projekt (agentkit kennt Instanzen per AGENTKIT_INSTANZ, Ordner neben dem Agenten) |
| ausfall@ | Meldung an Jan über Zentrale | neuer kleiner Melder in die Gruppe (Plan) |
| claude_lauf | shared/einstellungen.toml ([werkzeuge] fehlstellenscan, [konto] quelle "login" = Jans Abo), verbrauch, regeln, ereignis (Leitstand), KONTINGENT_DIR | eigene einstellungen.toml im Projekt; Konto siehe unten |

agentkit-Module, die mitmüssen (Abhängigkeiten nachgezogen): auftraege, claude_lauf, config, freigabe, imap, log,
mail, mailauftrag, meldungen, entwurfsanzeige, dazu _ablage, einstellungen, ereignis, regeln, verbrauch. Ein Teil davon
wird nach dem Ersatz oben überflüssig (meldungen, auftraege, ereignis). Vorschlag: nur die nötigen Module als Kopie
ins neue Repo (eigener Ordner, eigene Tests), nicht als Verweis auf ../shared.

Mails im Namen der Person (Jan 09.12.2026):
- Heute ein Postfach: HNEE_NUTZER, HNEE_KENNWORT, IMAP_HOST, IMAP_PORT, MAIL_ABSENDER, MAIL_NAME (gruppe.py:302,
  :307; agentkit/mail.py:224-231). Freigeben nur JAN_ID (gruppe.py:75, gl.freigabe_erlaubt :512).
- Neu: Zuordnung Telegram-ID -> eigenes Postfach. Jans bleibt wie heute. Henri und Felix tragen ihres vorher ein, ohne
  Eintrag schreibt Rüdiger für sie keine Mail und sagt das. Freigeben darf nur der Inhaber des Postfachs, ändern per
  Antwort weiter alle. Suche im Postfach (imap.suchen, data/gruppe/mails) nur im Postfach des Auftraggebers.
- Offen: wie Henri und Felix ihr Kennwort eintragen, ohne es in die Gruppe zu schreiben (z. B. selbst per SSH in eine
  eigene Datei mit chmod 600, die nur der Dienst-Nutzer liest).
- Risiko: Wer den Code ändern kann, den der Dienst ausführt, kann die Postfach-Kennwörter auslesen. Bei drei Personen
  mit Schreibrecht aufs Repo heißt das: alle drei vertrauen einander mit ihren Hochschul-Logins.

Claude für Rüdiger (Jan 09.12.2026: vorerst nur Jans Abo):
- Ein Token aus Jans Abo (`claude setup-token` in Jans Claude Code), abgelegt beim Dienst-Nutzer mit chmod 600.
  claude_lauf kennt quelle "token" schon (shared/agentkit/claude_lauf.py:194-200).
- Je Lauf mitschreiben, wer gefragt hat (Telegram-ID, Name), damit der Verbrauch je Person nachvollziehbar ist.
- Rüdigers Läufe zählen gegen Jans Kontingent. Reicht es nicht, später Tokens je Person (Auswahl nach Telegram-ID).
- Risiko: Wer den Code des Dienstes ändern kann, kann den Token lesen.

Was Rüdiger drüben fehlt: ../uni (Normen) und ../holzbalkenscan. Vorschlag: Normen-PDFs mit Textfassung ins Projekt
(unterlagen/normen, nicht ins Repo, falls Urheberrecht), holzbalkenscan weglassen oder STATUS als Kopie.

## 6. Daten (data/ 13 GB, Platte hier 30 GB frei)
| Ordner | Größe | Einordnung |
|---|---|---|
| neurolign/aufnahmen | 8,0 GB | zieht um (48 Einträge: B004..., kodytek 4,1 GB, papierkorb 30 MB, einstellungen.json, klassen.json, teile.json, modelle-mac.json) |
| neurolign/zugang | 12 KB | zieht um, zuletzt (konten.json, sitzungen.json, chmod 600) |
| neurolign/ki-sicht | 797 MB | fällt weg |
| neurolign/sicherung-labels-20261202-095727.tar.gz, sicherung-klassen-20261130-113003 | 17 MB | zieht um oder weg (alte Handsicherungen) |
| neurolign-probe | 1,6 GB | unklar (B003..., Stand bis 08.12., kein Code und kein docs-Verweis) |
| export | 924 MB | zieht um (GPU-Board per rrsync: altholz-3, gewichte, kodytek-seg-1, ...) |
| laeufe | 562 MB | zieht um (Rüdiger liest auch) |
| vorlabel-claude | 204 MB | fällt weg |
| annotationen | 102 MB | zieht um (Rüdiger liest) |
| datensaetze | 91 MB | zieht um (Rüdiger liest) |
| proben | 68 MB | zieht um |
| blender | 57 MB | zieht um (B006-* veraltet) |
| ergebnis-altholz-3.tar.gz | 31 MB | zieht um |
| besprechungen | 26 MB | unklar (kein Code liest es) |
| gruppe | 15 MB | zieht mit Rüdiger um (darin Mails aus Jans Postfach, mails/ nur für den Dienst lesbar) |
| pruefung | 13 MB | zieht um (Rüdiger liest) |
| konstruktion | 268 KB | zieht um (Rüdiger schreibt) |
| messung | 92 KB | zieht um |
| rohbilder, modelle | je 4 KB (rohbilder mit Hardlinks) | zieht um |
| B028_S1_001_einzeln_...jpg (lose), simulation-ebene3.log, lauf.lock (leer) | 3,6 MB | zieht um bzw. entsteht neu |
| caddy-neurolign.txt, Caddyfile.neu | klein | fällt weg (alte Basic-Auth-Hashes) |

- Keine Symlinks. Hardlinks: 2107 Dateien in neurolign/aufnahmen (jpg, heic, bmp), dazu rohbilder/ und
  datensaetze/kodytek-probe. Partner der Aufnahmen liegen nicht unter ~/agenten (vermutlich alte Scratchpads,
  Suche abgebrochen). Kopieren mit `rsync -aH`, sonst doppelter Platz bei Partnern innerhalb data/.
- Außerhalb data/: logs/gruppe.log (zieht mit Rüdiger um), commit.sperre (nicht im Repo), __pycache__.
- Keine automatische Sicherung der Labels und Konten; nur die zwei Handsicherungen oben.
- Beim Umschalten zuletzt abgleichen (Dienst hier gestoppt): data/neurolign/aufnahmen ganz (Labels, balken.json,
  *.verlauf.jsonl, einstellungen.json mit letzte_nr, klassen.json, teile.json, papierkorb), data/neurolign/zugang
  (konten.json mit Passwörtern und Passkeys, sitzungen.json: dann bleiben alle angemeldet), data/export und
  data/laeufe, falls inzwischen neue Läufe kamen.

## 7. Zugangsdaten (.env, chmod 600, nur Namen)
| Schlüssel | Einordnung | Gelesen in |
|---|---|---|
| GRUPPE_BOT_TOKEN | zieht um (Rüdiger) | gruppe.py:71, :73-74 |
| GRUPPE_CHAT_ID, GRUPPE_NUTZER_IDS | zieht um | gruppe_logik.py:105, :108 |
| GRUPPE_JAN_ID | zieht um (wird Teil der Postfach-Zuordnung) | gruppe.py:75 |
| HNEE_NUTZER, HNEE_KENNWORT, IMAP_HOST, IMAP_PORT | zieht um als Jans Postfach | gruppe.py:302, :307 |
| MAIL_ABSENDER, MAIL_NAME | zieht um als Jans Postfach | shared/agentkit/mail.py:224-231 (cfg aus gruppe.py:71) |
| NEUROLIGN_PASSWORT_JAN, _HENRI, _FELIX | zieht um | aufnahme/anmeldung.py:370-377, :417 (nur Startwert, wenn ein Konto in konten.json fehlt) |
| NEUROLIGN_TUNNEL_SCHLUESSEL | zieht um, gleicher Wert wie auf dem Mac | aufnahme/tunnel.py:18, :28; server.py:1647; mac/neurolign_einrichten.sh:35 (holt ihn per ssh) |

- .env.example kennt die NEUROLIGN_*-Schlüssel nicht. Neue Ausfallmeldung braucht zusätzlich eigenen Bot-Token und
  Chat (neu).
- Weitere Geheimnisse: data/neurolign/zugang/konten.json (scrypt-Hashes, Passkey-Schlüssel), sitzungen.json
  (Sitzungen); Basic-Auth-Hashes in /etc/caddy/Caddyfile.vor-anmeldung, data/caddy-neurolign.txt, data/Caddyfile.neu
  (veraltet); ~/.ssh/authorized_keys Zeile 4 (öffentlicher Schlüssel GPU-Board); privater Schlüssel des Boards
  liegt dort als ~/.ssh/fehlstellenscan; Mac: ~/fehlstellenscan/.env mit Tunnel-Schlüssel.
- ~/.ssh hier enthält github_sicherung und kumpel_dashboard: nicht fehlstellenscan.

## 8. Git-Verlauf für das neue Repo
- 219 von 1056 Commits berühren fehlstellenscan/, erster 330ed35 (11.11.2026). 6 davon berühren auch andere Pfade:
  afaff68, 8adeb80 (11.11., Haupt-STATUS.md), 88fab16, c875550, 83f3a02 (19.11., shared/agentkit/entwurfsanzeige.py,
  mail.py, claude_lauf.py, shared/telegram/logik.py, shared/einstellungen.toml), da3ca32 (02.12., Haupt-STATUS.md).
  Beim Herauslösen bleiben nur die fehlstellenscan-Teile.
- Keine Dateien aus anderen Ordnern nach fehlstellenscan/ verschoben. Verlauf klein: 1028 Blobs, 52,5 MB
  unkomprimiert, ganzes .git 55 MB. Größte: docs/simulation-modell/scanner-linearfuehrung.usdz (5,3 MB und 2,2 MB),
  ...glb (2,0 und 0,8 MB), docs/konstruktion/modell3d/scanner.usdz (1,9 und 1,1 MB), unterlagen/werkbank-looks/
  uebersicht.jpg (1,1 MB), unterlagen/kodytek2022_f1000research_10-581_v2.pdf (0,8 MB), schriftvergleich.jpg (0,8 MB),
  scanner.glb (0,7 und 0,4 MB), Rest unter 0,6 MB (png der Ansichten).
- Keine .env, Schlüssel, data/ oder Mails je im Verlauf. Privates (nur Fundstelle):
  - Telegram-Gruppen-ID: STATUS.md (825df9b), docs/stand/ruediger.md (b056a2d, auch heute).
  - Jans Telegram-ID: STATUS.md (825df9b); weitere Telegram-ID: STATUS.md (5c88ded).
  - HNEE-Mailadressen (Prof. Böhme u. a.): STATUS.md und tests/test_gruppe_logik.py (630d5c3),
    docs/kinl-zugang.md (273bcbd, auch Rechnername des KI-Labors).
  - Test-Passwörter (Platzhalter) in tests/test_anmeldung.py, tests/test_neurolign_server.py (9bb848a): harmlos.
  - Verweise auf uni/ und lia/: STATUS.md, gruppe_logik.py, docs/stand/ruediger.md, docs/plan-rechenzentrum.md,
    .env.example (nur Text).
  Für ein Repo nur auf dem eigenen Server unkritisch; vor GitHub entscheiden (filter-repo --replace-text).
- Uncommittet heute (28 Einträge, andere Chats): geändert STATUS.md, aufnahme/seite/labeln.js, gruppe.py,
  simulation/{blender_export,blender_szene,modell,optik,steuerung}.py, tests/js/labeln_stift.mjs,
  tests/test_labeln_js.py, tests/test_simulation_{modell,steuerung}.py. Unversioniert: docs/konstruktion/
  {stueckliste-linearfuehrung,vergleich-seite-portal}.md, docs/plan-server-umzug.md, docs/prompt-gpu-varianten.md,
  docs/prompt-umzug-bestand.md, docs/umzug-bestand.md, docs/reports/Günstige Sensorik* (3), docs/research_notes/
  Günstige Sensorik für den Scanner/, docs/simulation-modell/{portal,seite}/, docs/training-pruefliste.md,
  unterlagen/vorfuehrung/, unterlagen/werkbank-looks/neurolign-looks-einzeldatei.html,
  unterlagen/werkbank-startansicht/werkbank-start-einzeldatei.html, commit.sperre (nie committen).
- git filter-repo fehlt (weder Befehl noch Python-Modul; pip3 24.0 da). git subtree vorhanden:
  `git subtree split --prefix=fehlstellenscan -b fehlstellenscan-allein` behält den Verlauf, kann aber nichts aus
  dem Verlauf entfernen. Für Rüdiger-Dateien oder Privates im Verlauf filter-repo (in einer eigenen venv) nötig.

## 9. Verweise im Hauptordner (nach dem Umzug aufräumen)
- CLAUDE.md:15 (Rüdiger-Freigabe), :75-83 (Abschnitt fehlstellenscan, nennt Neurolign nicht), :85 (Reihenfolge).
- pruefen.sh:43.
- shared/einstellungen.toml:47-49 ([werkzeuge] fehlstellenscan für Rüdiger, fällt nach dem Umzug weg).
- shared/telegram/logik.py: kein Eintrag (AGENTEN kennt fehlstellenscan nicht).
- shared/agentkit/claude_lauf.py:104 (ohne_projekt, Rüdiger), shared/agentkit/entwurfsanzeige.py:3,
  shared/agentkit/tests/test_schreibschutz.py:26, test_warteschlangen.py:51, shared/telegram/tests/
  test_zentrale_verfall.py:139: Rüdiger, nach dem Umzug aufräumen.
- shared/pruefung/tests/test_auswahl.py:7, :24-25 (nur Beispielname).
- shared/orte-verweise.json:5, :16, :20, :23 und shared/arbeitsplatz (test_app.py:1168-1201, test_unterlagen.py:21-70,
  STATUS.md:126, :220): Arbeitsplatz verweist auf fehlstellenscan/docs, /unterlagen, /data/gruppe/dateien. Nach dem
  Umzug veralten docs und unterlagen hier.
- shared/orte-aktionen.json, shared/arbeitsplatz/bildschirmfotos.py:24: Ort „Forschungsprojekt Fehlstellen“.
- shared/ausfall/stand.json:7 (fehlstellenscan-gruppe), shared/leitstand: kein Verweis gefunden.
- Haupt-STATUS.md:110, :114, :217-230, :1026, :1240-1243 (Punkt 40), :1296-1302 (44), :1315, :1326-1327.
- githooks: kein Verweis. Warteschlangen (shared/freigabe/erledigt, meldungen) enthalten alte Einträge, bleiben.

## 10. Mac-Seite (Jan prüft)
- launchd de.meldro.neurolign (~/Library/LaunchAgents/de.meldro.neurolign.plist) startet mac/neurolign_dienst.sh:
  Neurolign lokal 8765, Eingang 8766, Tunnel `ssh -N -R 127.0.0.1:8797:127.0.0.1:8766 agents-user`.
- Host agents-user in ~/.ssh/config (zeigt vermutlich auf 84.247.188.205, Nutzer agent).
- mac/neurolign_abgleich.sh: FERN=agenten/fehlstellenscan/data/neurolign/aufnahmen (runter/hoch, kodytek-Auswahl).
- mac/neurolign_einrichten.sh: holt aufnahme/ und mac/*.sh per rsync vom Server, Tunnel-Schlüssel aus Server-.env.
- mac/werkbank_einrichten.sh (scp der Werkbank-Dateien), mac/werkbank_val.sh (ZIEL=agenten/fehlstellenscan/data/
  laeufe/kodytek-seg1-n1280).
- GPU-Board: ~/.ssh/fehlstellenscan, Ziel agent@neurolign.meldro.de. Folgt der DNS-Umstellung, braucht aber Nutzer
  agent oder neuen Nutzer, die rrsync-Zeile und neuen Host-Schlüssel in known_hosts.
Nach dem Umzug ändern: SERVER= in vier Skripten (oder nur HostName/User von agents-user in ~/.ssh/config),
FERN/ZIEL-Pfade, launchd-Dienst neu starten, known_hosts (neuer Host-Schlüssel für neurolign.meldro.de).

## Jan muss liefern oder prüfen
1. sshd-Einstellungen hier (Server alt, als root): `sudo sshd -T | grep -Ei 'allowtcpforwarding|gatewayports|permitopen|permitrootlogin'`
2. Mac (lokal): `ssh -G agents-user | grep -Ei '^(hostname|user|identityfile) '`
3. Mac (lokal): `launchctl list | grep meldro` und `cat ~/Library/LaunchAgents/de.meldro.neurolign.plist`
4. Mac (lokal): `grep -c '^NEUROLIGN_TUNNEL_SCHLUESSEL=' ~/fehlstellenscan/.env` (1 erwartet) und `ls ~/fehlstellenscan/mac`
5. Mac (lokal): `grep -rn 'agents-user\|agenten/fehlstellenscan' ~/fehlstellenscan/mac ~/fehlstellenscan/*.sh 2>/dev/null`
   (weitere Stellen außer den Repo-Skripten?)
6. GPU-Board (dort): `ssh -G neurolign.meldro.de | grep -Ei '^(hostname|user|identityfile) '` und
   `grep -n neurolign ~/.ssh/known_hosts | wc -l`
7. DNS (INWX, Browser): TTL von neurolign.meldro.de vor dem Umschalten auf 300 senken; prüfen: `dig neurolign.meldro.de +noall +answer` (Server oder Mac).
8. data/neurolign-probe (1,6 GB) und data/besprechungen (26 MB): was ist das, umziehen oder nicht?
   Nachsehen (Server alt): `ls -la ~/agenten/fehlstellenscan/data/neurolign-probe | head` und `ls -R ~/agenten/fehlstellenscan/data/besprechungen | head`
9. Neuer Server: welcher Nutzer hält data/export für das GPU-Board (agent oder neurolign)? Davon hängt
   docs/prompt-gpu-*.md ab.

## Offene Entscheidungen
1. Vorlabeln: fällt nur der Claude-Teil (KI-Sicht, vorlabel_claude, claudelabel) weg oder auch Modell-Vorlabeln über
   den Mac (Knöpfe in Galerie und Labeln)? vorlabeln.py bleibt in jedem Fall.
2. Rüdiger: wo Token und Postfach-Kennwörter liegen (Datei je Person, nur Dienst-Nutzer liest).
3. Rüdiger: wie Henri und Felix ihr Postfach eintragen; Normen aus ../uni mitnehmen?
4. agentkit-Teile für Rüdiger: als Kopie ins neue Repo (Vorschlag) oder als eigenes kleines Paket.
5. agent.py (Aufträge der Zentrale): weglassen oder ohne agentkit neu fassen.
6. Privates im Verlauf (Telegram-IDs, HNEE-Mails, kinl-zugang.md): jetzt bereinigen oder erst vor GitHub.
7. Alte Daten: data/vorlabel-claude und data/neurolign/ki-sicht nicht kopieren (löschen hier erst nach Jans Okay),
   neurolign-probe und besprechungen siehe Nr. 8 oben.
8. Ausfallmeldung neu: eigener Bot in die Gruppe (Plan) mit eigenem Token.
9. Sicherung der Labels und Konten auf dem neuen Server (Snapshots reichen? zusätzlich täglich tar nach außerhalb).
