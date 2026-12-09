# Gruppen-Bot Rüdiger

Aus STATUS.md ausgelagert (09.12.2026), Text unverändert. Aktueller Stand und offene Punkte: ../../STATUS.md.

## Gruppen-Bot Rüdiger (Jan 19.11.2026)
- Telegram-Bot @nichtsotiefruedigerbot („Rüdiger“, eigener Token, Privacy mode an) für die Gruppe des
  Forschungsprojekts. Jan, Henri und Felix fragen mit /frage <Text> oder per Antwort auf Rüdiger. Code: gruppe.py
  (Telegram per urllib, Long-Polling, kein neues Paket), gruppe_logik.py (rein, tests/test_gruppe_logik.py).
- Lesezugriff auf uni/ (Jan 01.12.2026, Datenschutz kein Thema): Normen liegen in uni/data/normen/ (DIN 4074-1 bis -5,
  EN 14080/14081 mit Textfassung). Nur NIE_LESEN-Rest (finance, lia, ...) bleibt gesperrt; .env immer gesperrt.
- Vorbereitete Mail-Entwürfe (Jan 03.12.2026 „schick mir den Entwurf“ soll reichen): Ein Chat legt den Wortlaut als
  data/gruppe/mailvorlagen/<name>.txt ab (Kopf An:/Kopie:/Betreff:, Leerzeile, Text; Name nur A-Z a-z 0-9 - _).
  Rüdiger kennt die offenen Vorlagen aus dem Prompt, meldet {"mail_vorlage": name}, Python legt den Wortlaut ohne
  Claude in die Freigabe und zeigt ihn mit Knöpfen; nach erfolgreichem Senden nach mailvorlagen/gesendet/.
  Antworten darauf ändern wie sonst (dann formuliert Claude). Tests in test_gruppe_logik.py.
  Der Müller-Entwurf (docs/plan-rechenzentrum.md) wurde am 03.12. einmalig per Skript gezeigt (Freigabe
  20261203-110320-fehlstellenscan-56f5e2), nicht als Vorlage.
- Nachsuche bei Änderungen (03.12.2026, Fall „in den cc noch prof böhme“: Rüdiger fand keine Adresse, weil
  Änderungen nur den Kontext des ersten Entwurfs kannten, beim per Skript gezeigten Müller-Entwurf leer):
  gruppe.nachsuchen sucht vor jeder Änderung neu im Postfach, was der Wunsch nennt (ein Claude-Lauf mehr), und
  hängt bis zu 10 Mails an (gl.kontext_ergaenzen, alte Schlüssel bleiben). Echt geprobt: findet Thomas.Boehme@hnee.de.
- Rückfrage bei Änderung (03.12.2026, „Über den Entwurf ist schon entschieden“): Der alte Entwurf ist dann schon
  „aendern“, es gab keinen offenen mehr. Jetzt legt gruppe.wiedervorlegen ihn unverändert neu vor, die Rückfrage
  kommt darüber. Müller-Entwurf mit Böhme in Kopie neu gezeigt: 20261203-124745-fehlstellenscan-58a84f.
- Dienst fehlstellenscan-gruppe.service (Vorlage systemd/, dauerhaft, MemoryMax 1G, OnFailure=ausfall@).
- Zugang (.env): GRUPPE_BOT_TOKEN, GRUPPE_CHAT_ID (-1004382420400, „Forschungsprojekt: Lamellen-Scan“),
  GRUPPE_NUTZER_IDS (Jan 486792619). Henri und Felix: Spricht jemand Rüdiger in dieser Gruppe an, der nicht
  eingetragen ist, bekommt Jan eine Meldung mit „Freischalten“ / „Nicht freischalten“ (einmal je Person), die Gruppe
  „Jan schaltet dich frei“. Der Klick kommt als Auftrag (Feld meldung) zurück, gruppe.py trägt die Person in
  data/gruppe/stand.json (freigeschaltet) ein. Andere Chats: nur Log und data/gruppe/unbekannt.jsonl.
- Stil (Jan 19.11.2026): wie die Gruppe, Du, locker, kurz, ohne Floskeln, fachlich genau. Stilproben sind die
  letzten eigenen Nachrichten der Gruppe aus dem Verlauf (nicht Rüdigers Antworten).
- Fragen: claude_lauf mit lese_ordner, suchen=True, ohne_projekt=True (läuft in ~/.cache/agentkit/nur_lesen/,
  keine CLAUDE.md), Modell anspruchsvoll, Werkzeuge Read/Glob/Grep/WebSearch/WebFetch ([werkzeuge] fehlstellenscan,
  WebFetch ohne Domainliste, Jan „full power“). Lesen darf Rüdiger (gruppe_logik.lese_ordner_karte): Spiegel
  data/gruppe/spiegel/ (STATUS.md und Code, vor jedem Lauf frisch kopiert), unterlagen/ (Kodytek-Paper PDF und
  Text), docs/, konfig/, data/{laeufe,annotationen,rohbilder,pruefung,datensaetze,modelle,gruppe/dateien},
  holzbalkenscan/. Nie: andere Agenten, .env, data/gruppe/mails/ (Postfach-Kontext). Henri und Felix dürfen alles
  zum Projekt sehen, auch Wettbewerb und Markt (Jan 19.11.2026). Echter Lauf 19.11.: keine CLAUDE.md im Kontext,
  uni/STATUS.md abgelehnt, Paper richtig gelesen.
- Gespräch: Antwort auf eine Rüdiger-Nachricht setzt dessen Sitzung fort; sonst stehen die letzten 12 Wechsel
  (data/gruppe/verlauf.jsonl) im Prompt. Fotos und Dateien (auch zitierte) landen in data/gruppe/dateien/<id>/.
  Höchstens 40 Anfragen je Person und Tag. Antworten als Telegram-HTML (gruppe_logik.als_html, Jan 01.12.2026): Claude schreibt
  sparsames Markdown (**fett**, ## Zwischenüberschrift, - Aufzählung, `Code`), lange Antworten gegliedert; lehnt
  Telegram das HTML ab, geht Klartext raus. Geteilt ab 3500 Zeichen Klartext.
- Geprüft 19.11.2026 (offline simuliert): Freischalt-Klick trägt die Person ein; Henris Klick auf Freigeben wird
  abgewiesen, seine Antwort auf den Entwurf ergibt einen neuen, Jans Klick gibt frei, Mail geht genau einmal raus,
  Ergebnis einmal in die Gruppe. Echt: Henri am 19.11. per Knopf freigeschaltet. Offen: Felix (ID 2036658844)
  hat Rüdiger noch nicht angesprochen (Rüdiger ist kein Admin, Datenschutzmodus an: Telegram
  stellt nur /frage und Antworten auf ihn zu, @-Erwähnungen nicht; Jan 19.11.). Echter Mail-Test mit dem neuen Ablauf steht aus; Jans Testmail an Henri (20261119-140812-...-d37e77)
  entstand noch mit der alten Fassung und liegt nur in der Zentrale.
- Mails: Claude antwortet {"mail_auftrag": ...}; dann agentkit.mailauftrag mit Jans HNEE-Postfach (Login aus
  uni/.env kopiert, Jan 19.11.2026), Läufe ohne Netz. Entwurf in die Freigabe (typ mail) und in die Gruppe,
  genau wie in der Zentrale (telegram.logik.entwurf_als_text, Jan 19.11.2026), mit Knöpfen Freigeben/Ablehnen.
  Die Knöpfe wirken nur für Jan (GRUPPE_JAN_ID in .env, Telegram-ID im Klick), Freigabe mit dem Fingerabdruck des
  in der Gruppe gezeigten Entwurfs. Entwürfe tragen anzeige=gruppe und erscheinen nicht in der Zentrale (Jan
  19.11.: „der entwurf soll in der gruppe landen“). Antwortet jemand aus der Gruppe auf den Entwurf, ist
  das ein Änderungswunsch: alter Entwurf wird „aendern“, neuer Entwurf (überarbeitet) kommt in Gruppe und Freigabe.
  Zuordnung Nachricht -> Entwurf in stand.json (entwuerfe).
  Nach Freigabe sendet gruppe.py genau einmal (SMTP HNEE, Kopie in
  „Gesendete Elemente“) und meldet der Gruppe das Ergebnis, ebenso Ablehnen, Ablauf, Ändern. „Ändern“ kommt als
  Auftrag quelle telegram-aendern; agent.py lässt diese liegen, gruppe.py überarbeitet sie.
- Konstruktion ändern (Jan 01.12.2026, „Ja, so umbauen“, committet 8ad878e): Bittet jemand
  Freigeschaltetes um eine Änderung an der Konstruktion, antwortet Claude {"konstruktion_auftrag": ...}. Ein
  zweiter Lauf (ohne Werkzeuge, gl.prompt_konstruktion mit ae.werte_tabelle) gibt nur JSON: {"werte", "begruendung"},
  {"wunsch", ...}, {"rueckfrage"} oder {"senden": true} (auch leere werte; 01.12. nach Jans „hau die neue Version
  raus“: aktueller Satz ohne Neubau in die Gruppe, PDF, Kosten, beim Code-Stand auch README aus docs/konstruktion). Python prüft Schlüssel, Art und Grenzen (konstruktion/aenderungen.py,
  SCHLUESSEL: Kameraabstände, z0_welt, joch_x, Balkenbereich mit laenge_min/laenge_max/masse_max,
  bahn.segment/rollen/stuetzen/fuss), Bedingungen (auslegung.bahn_probleme: Rollenlücke <= laenge_min/2, Rolle
  hinter dem Schwerpunkt in der Startlage, Böcke im Segment und neben den Rollen, Kippsicherheit) und
  auslegung.sichtpruefung. Code-Stand ist Index B (aenderungen.CODE_INDEX), neue Versionen ab C. Dann eigener Faden bau_arbeiter:
  konstruktion/hintergrund.py (einziger Prozessaufruf, fester Befehl systemd-run --scope MemoryMax=2500M
  `-m konstruktion.bauen --pruefen --ohne-step --werte --aus`), der prüft Kollisionen (konstruktion/pruefung.py:
  Bounding-Box-Paare, Schnittvolumen > 1 mm³, ohne Laser/Halter und Messrad/Arm/Geber; Station einmal, Ein-/Auslauf
  gegen sich und die Station) und den Durchlauf des Balkens b_max x h_max, Rückgabe 3 = durchgefallen
  (pruefung.json). Erst bei Erfolg wird die Version in data/konstruktion/aenderungen.json eingetragen (nur
  Abweichungen vom Code, Index B = Code, dann C, D …, Basis je Version) und Text (Werte alt -> neu, Kosten je
  Variante mit Differenz) plus PDF und uebersicht.md gehen in die Gruppe. Satz je Version in
  data/konstruktion/versionen/<Index>/. Bauform-Wünsche (z. B. Holz-Untergestell) nach data/konstruktion/wuensche.jsonl,
  die setzt ein Konstruktions-Chat um. /zurueck nur Jan (GRUPPE_JAN_ID): zurück auf die Basis der aktuellen
  Version, Satz aus versionen/ (fehlt er, neu gebaut), Verlauf bleibt. bauen.py ohne --werte nimmt die aktuelle
  Version aus aenderungen.json (Index im Schriftfeld). Tests: tests/test_konstruktion_aenderungen.py,
  TestKonstruktion in test_gruppe_logik.py. Rüdiger liest data/konstruktion/ mit.
