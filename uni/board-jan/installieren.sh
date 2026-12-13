#!/usr/bin/env bash
# Installiert Jans eigenes Board unter https://jan.meldro.de auf diesem Server (84.247.188.205).
# Als root, vom Mac:  ssh -t agents 'bash /home/agent/agenten/uni/board-jan/installieren.sh'
# Zurück:             ssh -t agents 'bash /home/agent/agenten/uni/board-jan/installieren.sh --zurueck'
# Plan und Entscheidungen: uni/board-jan-plan.md
#
# Was es tut:
#   1. sichert die Caddyfile und merkt sich die Blöcke für lia, uni und kcal
#   2. startet den Installer des Boards (ohne Änderung an Firewall und SSH)
#   3. hängt die Blöcke sofort wieder an, sobald der Installer die Caddyfile ersetzt hat
#   4. gibt den Board-Agenten (fleet-agent) volle Rechte auf dem Server (Jan 12.12.2026: ohne Einschränkungen)
#   5. legt die vorbereiteten Projekt-Repos nach /srv/git
#   6. prüft, ob alles noch läuft
set -euo pipefail

DOMAIN=jan.meldro.de
VORBEREITUNG=/home/agent/board-vorbereitung
CADDYFILE=/etc/caddy/Caddyfile
SICHERUNG=/root/board-jan
SUDOERS=/etc/sudoers.d/board-agenten-voll
PROJEKTE="uni lia geschaeft kreta-haus server"
# Dienste nach dem Paketupdate nicht ungefragt neu starten (kcalbot, Zentrale, Web-Apps)
export NEEDRESTART_MODE=l NEEDRESTART_SUSPEND=1

sage() { printf '\n\033[1m== %s\033[0m\n' "$*"; }
abbruch() { printf '\033[31mABBRUCH: %s\033[0m\n' "$*" >&2; exit 1; }

[ "$(id -u)" = 0 ] || abbruch "läuft nur als root (ssh -t agents ...)"
install -d -m 0700 "$SICHERUNG"

# Node steht hier schon als Paketquelle (nodesource.sources). Der Installer trägt dieselbe Quelle als
# nodesource.list mit anderem Schlüsselpfad ein, dann bricht jedes apt-get ab. Die alte kommt zur Seite.
ALTE_QUELLE=/etc/apt/sources.list.d/nodesource.sources
node_quelle_bereinigen() {
  if [ -f "$ALTE_QUELLE" ] && grep -q 'deb.nodesource.com/node_22.x' "$ALTE_QUELLE"; then
    # im Rückweg nur, wenn die neue Quelle wirklich da ist
    if [ "${1:-}" = "nur-doppelt" ] && [ ! -f /etc/apt/sources.list.d/nodesource.list ]; then return 0; fi
    mv "$ALTE_QUELLE" "$SICHERUNG/nodesource.sources.vorher"
    echo "Doppelte Node-Paketquelle zur Seite gelegt: $SICHERUNG/nodesource.sources.vorher"
  fi
}

if [ "${1:-}" = "--zurueck" ]; then
  sage "Board abschalten, alte Webserver-Datei zurück"
  [ -f "$SICHERUNG/Caddyfile.vorher" ] || abbruch "keine Sicherung in $SICHERUNG"
  systemctl disable --now fleet 2>/dev/null || true
  node_quelle_bereinigen nur-doppelt
  rm -f "$SUDOERS"
  cp "$SICHERUNG/Caddyfile.vorher" "$CADDYFILE"
  # neuere Caddy-Versionen nennen basicauth basic_auth
  caddy validate --config "$CADDYFILE" --adapter caddyfile >/dev/null 2>&1 ||
    sed -i -E 's/^([[:space:]]*)basicauth /\1basic_auth /' "$CADDYFILE"
  caddy validate --config "$CADDYFILE" --adapter caddyfile >/dev/null 2>&1 || abbruch "alte Caddyfile ist ungültig"
  systemctl reload-or-restart caddy
  echo "Fertig. Nutzer fleet und fleet-agent und ihre Ordner sind noch da, aber ohne volle Rechte."
  exit 0
fi

sage "1. Sichern"
grep -q 'lia.meldro.de' "$CADDYFILE" || abbruch "lia.meldro.de fehlt schon jetzt in $CADDYFILE, bitte erst ansehen"
[ -f "$SICHERUNG/Caddyfile.vorher" ] || cp -p "$CADDYFILE" "$SICHERUNG/Caddyfile.vorher"
# Nur die drei gebrauchten Blöcke; der Rest neurolign.meldro.de zeigt längst auf den Projektserver.
awk '
  /^[^ \t}#].*\{[ \t]*$/ { im = ($1 ~ /^(lia|uni|kcal)\.meldro\.de$/) }
  im { print }
  /^\}/ { if (im) print ""; im = 0 }
' "$SICHERUNG/Caddyfile.vorher" >"$SICHERUNG/bloecke.caddy"
for name in lia uni kcal; do
  grep -q "^$name.meldro.de {" "$SICHERUNG/bloecke.caddy" || abbruch "Block $name.meldro.de nicht gefunden"
done
echo "Sicherung: $SICHERUNG/Caddyfile.vorher"
node_quelle_bereinigen

anhaengen() { # ergänzt die Blöcke, wenn der Installer sie entfernt hat
  grep -q "^$DOMAIN {" "$CADDYFILE" || return 1
  grep -q '^lia.meldro.de {' "$CADDYFILE" && return 0
  { cat "$CADDYFILE"; echo; cat "$SICHERUNG/bloecke.caddy"; } >"$SICHERUNG/neu.caddy"
  if ! caddy validate --config "$SICHERUNG/neu.caddy" --adapter caddyfile >"$SICHERUNG/caddy.log" 2>&1; then
    # neuere Caddy-Versionen nennen es basic_auth
    sed -i -E 's/^([[:space:]]*)basicauth /\1basic_auth /' "$SICHERUNG/neu.caddy"
    caddy validate --config "$SICHERUNG/neu.caddy" --adapter caddyfile >"$SICHERUNG/caddy.log" 2>&1 || return 2
  fi
  install -m 0644 "$SICHERUNG/neu.caddy" "$CADDYFILE"
  systemctl reload-or-restart caddy
}

sage "2. Board installieren (dauert einige Minuten)"
install -d -m 0755 /srv/git
if [ ! -d /srv/git/board-quelle.git ]; then
  cp -r "$VORBEREITUNG/board-quelle.git" /srv/git/board-quelle.git
  chown -R root:root /srv/git/board-quelle.git
  chmod -R a+rX /srv/git/board-quelle.git
fi
git -c safe.directory='*' -C /srv/git/board-quelle.git show main:ops/install.sh >"$SICHERUNG/install.sh"

( while sleep 0.3; do anhaengen && break; done ) >/dev/null 2>&1 &
WAECHTER=$!
trap 'kill "$WAECHTER" 2>/dev/null || true' EXIT
ERGEBNIS=0
bash "$SICHERUNG/install.sh" --domain "$DOMAIN" --from /srv/git/board-quelle.git --no-lockdown --yes || ERGEBNIS=$?

sage "3. Lia, Uni und kcal wieder eintragen"
kill "$WAECHTER" 2>/dev/null || true
wait "$WAECHTER" 2>/dev/null || true
if grep -q "^$DOMAIN {" "$CADDYFILE"; then
  anhaengen || { cp "$SICHERUNG/Caddyfile.vorher" "$CADDYFILE"; systemctl reload-or-restart caddy
    abbruch "Blöcke ließen sich nicht anhängen (siehe $SICHERUNG/caddy.log). Alte Datei ist zurück, Lias Seite läuft."; }
fi
[ "$ERGEBNIS" = 0 ] || abbruch "Installer meldet Fehler $ERGEBNIS (Protokoll: /var/log/fleet-install.log)"

sage "4. Volle Rechte für die Board-Agenten"
printf '# Jan 12.12.2026: Board-Agenten dürfen alles auf diesem Server, ohne Rückfrage.\nfleet-agent ALL=(ALL:ALL) NOPASSWD: ALL\n' >"$SICHERUNG/sudoers"
visudo -cf "$SICHERUNG/sudoers" >/dev/null || abbruch "sudoers-Zeile ungültig"
install -m 0440 "$SICHERUNG/sudoers" "$SUDOERS"
sudo -u fleet-agent sudo -n -u agent test -r /home/agent/agenten/STATUS.md && echo "Board-Agenten lesen /home/agent: ja"

sage "5. Projekte bereitlegen"
for p in $PROJEKTE; do
  if [ ! -d "/srv/git/$p.git" ]; then
    cp -r "$VORBEREITUNG/$p.git" "/srv/git/$p.git"
    chown -R fleet-agent:fleet "/srv/git/$p.git"
    chmod -R u+rwX,g+rwX,o-rwx "/srv/git/$p.git"
    find "/srv/git/$p.git" -type d -exec chmod g+s {} +
    git config --file "/srv/git/$p.git/config" core.sharedRepository group
    git config --system --add safe.directory "/srv/git/$p.git"
  fi
  echo "/srv/git/$p.git"
done

sage "6. Prüfen"
pruefe() { # Name, erwarteter Code, Adresse
  local code; code="$(curl -s -o /dev/null -m 20 -w '%{http_code}' "$3" || true)"
  if [ "$code" = "$2" ]; then echo "ok      $1 ($code)"; else echo "PRÜFEN  $1: $code statt $2"; fi
}
sleep 5
pruefe "lia.meldro.de verlangt Passwort" 401 https://lia.meldro.de/
pruefe "uni.meldro.de verlangt Passwort" 401 https://uni.meldro.de/
pruefe "kcal.meldro.de antwortet" 404 https://kcal.meldro.de/
pruefe "$DOMAIN antwortet" 200 "https://$DOMAIN/"
for d in fleet caddy kcalbot; do echo "$d: $(systemctl is-active "$d" || true)"; done
sage "Fertig. Der Einrichtungscode steht weiter oben. Neuer Code: ssh -t agents 'fleet setup-code'"
