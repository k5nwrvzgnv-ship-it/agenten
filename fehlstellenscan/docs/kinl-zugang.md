# Zugang zum KI-Labor der HNEE (KINL) – für Felix und Henri

Stand 04.12.2026. Jan hat es so gemacht, es hat funktioniert. Jeder braucht ein eigenes Konto mit eigenem Schlüssel,
Schlüssel nie teilen. Alle Befehle im Terminal auf dem eigenen Laptop (Mac: Programm „Terminal“).

## 1. VPN der HNEE
Wer schon den HNEE-VPN hat (z. B. für Nautos), ist fertig. Sonst: Zammad-Wissensdatenbank, Artikel „VPN/Drives“,
Anmeldung mit dem HNEE-Konto (WireGuard).

Prüfen, mit eingeschaltetem VPN:

    nc -vz olive.aisl.c4ds.hnee.de 22

Ergebnis „succeeded“ = in Ordnung.

## 2. SSH-Schlüssel erzeugen

    ssh-keygen -t ed25519 -f ~/.ssh/kinl -C "vorname.nachname KINL"

- Passphrase = Passwort für den Schlüssel. Frei ausgedacht, mindestens 5 Zeichen, besser ein kurzer Satz aus
  4 bis 5 Wörtern, keine Umlaute. Pflicht beim KINL, nicht leer lassen.
- Beim Tippen erscheint nichts auf dem Bildschirm, das ist normal. Enter, dann dieselbe Passphrase noch einmal.
- Vergessen = Schlüssel unbrauchbar, dann neu erzeugen und neu schicken.

## 3. Öffentlichen Schlüssel an Prof. Müller

    pbcopy < ~/.ssh/kinl.pub

kopiert ihn (Mac). Mit Cmd+V in eine Mail an jens.mueller@hnee.de einfügen, kurz dazuschreiben: Projekt Fehlstellen
an Holz bei Prof. Böhme, Zugang zu olive. Nur die Datei mit `.pub` schicken, `~/.ssh/kinl` bleibt privat.
Jan hat Müller angekündigt, dass ihr euch meldet.

## 4. Anmelden (nach seiner Bestätigung)

    ssh -i ~/.ssh/kinl vorname.nachname@olive.aisl.c4ds.hnee.de

Benutzername aus dem Namen, Umlaute als ue, ß als ss. Müller bestätigt ihn. Danach einmal lesen:
`cat /usage_notes.md`.

## Regeln (aus dem Onboarding)
- olive: 2 GPUs (RTX A6000), reicht für unsere Modelle. carrot (8x H100) ist für uns zu groß.
- Keine Warteschlange: vor jedem Lauf `nvidia-smi`, nur eine freie GPU nehmen.
- Kein Backup: Daten und Ergebnisse immer auch woanders sichern.
- In jeder Arbeit und jedem Poster Danksagung an das KINL (Text im Onboarding-PDF, Seite 3), Veröffentlichung dem
  Labor melden.
