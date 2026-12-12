# Uni

## Wo alles liegt
- /home/agent/agenten/uni: Uni-Agent mit Unterlagen und Mitschnitten (data/), Portal, Dienste
- /home/agent/upload/bafoeg-2027: BAföG-Unterlagen
- Web: https://uni.meldro.de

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
