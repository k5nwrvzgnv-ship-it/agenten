# Neurolign: Anmeldung mit Face ID statt Passwortfenster (01.12.2026)

## Was es ist
- Neue Anmeldeseite https://neurolign.meldro.de/anmelden statt des grauen Passwortfensters des Browsers.
- Erster Weg: Passkey mit dem Gerät. Am iPhone und iPad ist das Face ID, am Mac Touch ID, unter Windows Windows
  Hello (Gesicht, Finger oder PIN). Der Scanner auf der Seite ist das Neurolign-Zeichen, beim Scannen läuft eine
  Lichtlinie, bei Erfolg verbindet sich das N grün.
- Zweiter Weg (Schlüssel-Knopf): Name und Passwort, dieselben Passwörter wie bisher (aus der .env übernommen,
  gespeichert nur als scrypt-Hash). Nach dem Passwort fragt die Seite einmal je Gerät, ob sie Face ID einrichten soll.
- Rechts im Kopf jeder Seite ein runder Knopf mit dem Anfangsbuchstaben: Liste der eingerichteten Geräte (dieses
  Gerät mit cyanfarbenem Punkt), Gerät hinzufügen, Gerät entfernen, Abmelden.
- Sitzung 30 Tage, verlängert sich bei Benutzung. Nach 8 falschen Passwörtern je Name oder Adresse 15 Minuten Pause.

## Datenschutz
- Das Gesicht verlässt das Gerät nie. Der Server speichert je Gerät nur einen öffentlichen Schlüssel (WebAuthn),
  keine Fotos, keine Gesichtsmerkmale. Henri und Felix entscheiden selbst, ob sie es einrichten.
- Ablage: data/neurolign/zugang/ (konten.json, sitzungen.json, 0600, nicht im Repo). Gespeichert wird je Sitzung nur
  ein Hash des Cookies.

## Technik
- aufnahme/anmeldung.py (Bordmittel, tests/test_anmeldung.py): CBOR, Signaturprüfung P-256 (ES256) und RSA (RS256)
  von Hand, gegengeprüft mit der Bibliothek cryptography; WebAuthn-Prüfung (Herausforderung einmalig und 3 min gültig,
  Adresse, rpId, Nutzer anwesend und bestätigt, Zähler), Passwörter, Sitzungen, Sperre.
- server.py --anmeldung: nur dann. Ohne den Schalter bleibt alles wie bisher (Caddy-basicauth, X-Nutzer).
  Mit Schalter glaubt Neurolign X-Nutzer nicht mehr; Seiten ohne Sitzung leiten zur Anmeldung, die API antwortet 401,
  frei sind nur /anmelden, anmelden.js, anmelden.css, sitzung.js und die Schrift.
- Geprüft: Tests (Servermodus mit Anmeldung, Umleitung, 401, X-Nutzer zählt nicht, Cookie Secure/HttpOnly/SameSite,
  fremde Herkunft, Abmelden auf gehaltener Verbindung); Ende zu Ende in Chrome mit virtuellem Authenticator
  (Passwort falsch, richtig, Gerät einrichten, zurück zur gewünschten Seite, Kontomenü, abmelden, mit Passkey wieder
  an) bei 1440 und 390 px. Nicht geprüft: echtes iPhone, echter Mac, Windows Hello (nur nach der Umstellung möglich,
  Passkeys gehen nur unter der echten Adresse).

## Umstellen (Jan, zwei Schritte, zusammen etwa 2 Minuten)
Reihenfolge egal; zwischen den Schritten fragt die Seite doppelt (erst Browserfenster, dann Neurolign), geht aber.

1. Neurolign mit Anmeldung starten (Server als agent, `ssh agents-user`):

       sed -i 's|--server --port 8796|--server --anmeldung --port 8796|' ~/.config/systemd/user/fehlstellenscan-neurolign.service
       systemctl --user daemon-reload && systemctl --user restart fehlstellenscan-neurolign

2. Caddy ohne Passwortfenster (Server als root, `ssh agents`). Erst sichern:

       cp /etc/caddy/Caddyfile /etc/caddy/Caddyfile.vor-anmeldung

   Dann im Block `neurolign.meldro.de` den ganzen Abschnitt `basicauth { ... }` löschen und die Zeile
   `header_up X-Nutzer {http.auth.user.id}` ersetzen durch `header_up -X-Nutzer` (entfernt die Kopfzeile, falls ein
   Browser sie selbst schickt). Der Block sieht danach so aus:

       neurolign.meldro.de {
       	request_body {
       		max_size 50MB
       	}
       	header Strict-Transport-Security "max-age=31536000"
       	reverse_proxy 127.0.0.1:8796 {
       		header_up -X-Nutzer
       	}
       }

   Prüfen und laden:

       caddy validate --config /etc/caddy/Caddyfile && systemctl reload caddy

3. Ansehen: https://neurolign.meldro.de öffnen, mit Passwort anmelden, Face ID einrichten lassen.

Zurück: `cp /etc/caddy/Caddyfile.vor-anmeldung /etc/caddy/Caddyfile && systemctl reload caddy` (root), dann in der
Unit `--anmeldung` wieder entfernen und neu starten (agent).

Wichtig: Schritt 2 nie ohne Schritt 1. Ohne `--anmeldung` würde Neurolign hinter einem Caddy ohne basicauth niemanden
hereinlassen (403), aber auch keinem Fremden etwas zeigen.
