# Geschäft

## Wo alles liegt
- /home/agent/geschaeft: Arbeitsstand, Karriere, Onchain
- /home/agent/agenten/finance: Recherche zur Wirtschaftlichkeit
- /home/agent/agenten/kleinanzeigen: Kleinanzeigen-Bot (Dienst kleinanzeigen)
- /home/agent/agents/vinted: Vinted-Bot, eigenes Git (Dienst vinted-bot)
- /opt/kcalbot: kcalbot, gehört dem Nutzer bot (`sudo -u bot`), Systemdienst kcalbot. Vor jeder Änderung Datei und
  tracker.db sichern, dort liegen Gesundheitsdaten mehrerer Personen.

Jan hat kcalbot und Vinted am 12.12.2026 für dieses Projekt freigegeben. Das „Nicht anfassen“ in
/home/agent/agenten/CLAUDE.md gilt hier für diese beiden nicht.

Dienste von agent steuern: `sudo -u agent XDG_RUNTIME_DIR=/run/user/1002 systemctl --user status <dienst>`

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
