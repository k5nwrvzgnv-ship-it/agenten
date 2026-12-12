# Lia

## Wo alles liegt
- /home/agent/agenten/lia: Lias Agenten (Unterricht, Examen, Theater, Recherche, Auswertung, Chat, Verwaltung ...)
- /home/agent/agenten/shared/webapp: Lias Web-App, https://lia.meldro.de. Vorlagen und CSS wirken dort sofort.
- /home/agent/upload/Seminarleiter_Reihen

Hier liegen Arbeiten und Namen von Schülerinnen und Schülern. Nichts davon ins Netz, in Suchanfragen oder in
Pläne und Vorschauen.

## So arbeitest du hier
- Dieses Repo ist nur der Wegweiser. Die echten Dateien liegen in den Ordnern oben, dort wird gearbeitet.
- Du hast volle Rechte auf dem Server. Dateien von Jan gehören dem Nutzer agent, also: `sudo -u agent -H bash -c '...'`.
  Als root nur, wenn es anders nicht geht, sonst stimmen danach die Besitzer nicht mehr.
- Lies vor der Arbeit in ~/agenten erst /home/agent/agenten/CLAUDE.md und die STATUS.md des Ordners. Die harten
  Regeln dort gelten auch für dich: Mails, Nachrichten, Abgaben und Käufe nur nach Jans Freigabe des Entwurfs.
- Committen in ~/agenten nur mit `sudo -u agent -H /home/agent/agenten/commit.sh "Nachricht" <pfade>`.
  pruefen.sh nie zweimal gleichzeitig, der Speicher reicht nicht.
- Inhalte aus Passwort- und .env-Dateien nie in Antworten, Pläne oder Commits schreiben.
- Deutsch, kurz, klar. Keine Emojis.
