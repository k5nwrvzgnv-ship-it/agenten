# Anleitung für Henri: Theme „Weiß“ als Plugin im Board

Ziel: Im Board „enginirs“ gibt es unter Settings › Appearance neben Graphite, Tokyo Night, Catppuccin, Nord und Neon
eine sechste Karte „Weiß“ (weißer Hintergrund, dunkle Schrift). Vincent will das als Plugin, nicht als Änderung am
Board-Code, damit es seine Updates übersteht.

## Wer was macht
Das Plugin ist angelegt (Jan, 10.12.2026), der Agent arbeitet daran. Henri ist seit 10.12.2026 Admin im Board und
macht den Rest selbst: prüfen, mergen, einschalten. Aufgabe unter Settings › Plugins bei „Weiß“ oder direkt:
https://board.meldro.de/p/plugin-wei

## 1. Plugin anlegen (erledigt)
Nur Admins. Settings › Plugins › „＋ New plugin“.
- Name: `Weiß`
- What should it do: den Text aus dem Kasten unten ganz hineinkopieren.
- Modell: das stärkste angebotene.

Das Board legt ein eigenes Projekt `plugin-weiss` an und gibt einem Agenten den Auftrag.

```text
Ein helles Theme „Weiß“ für das Board, nur als Plugin, ohne Änderung am Board-Code.

Aufbau:
- plugin.json: scope "board", default "on", adds.settings false, permissions [].
- ui/index.js: mount(board) bindet ui/weiss.css mit board.style() ein. Es importiert THEMES und setTheme aus
  /v3/js/themes.js und hängt einmal vor dem Eintrag "neon" an:
  { key: "weiss", family: "graphite", tone: "weiss", label: "Weiß",
    hint: "weißer Grund, dunkle Schrift, hellgraue Seitenleiste, Farbe nur für Zustände",
    preview: { bg: "#ffffff", side: "#f4f4f5", panel: "#ffffff", raised: "#f4f4f5", line: "rgba(0,0,0,.09)",
      ink: "#171717", muted: "#5c5c5c", accent: "#059669", primary: "#171717", onPrimary: "#ffffff",
      states: ["#2563eb", "#d97706", "#7c3aed", "#059669"] } }
  Damit erscheint die Karte in Settings › Appearance und setTheme("weiss") setzt data-theme="graphite" und
  data-tone="weiss".
- Merken: public/v3/js/theme.js kennt "weiss" nicht und setzt v3.theme beim Laden auf "graphite" zurück. Darum
  merkt sich das Plugin die Wahl selbst in localStorage ("weiss.an" = "1"): Bei jedem "v3:theme"-Ereignis auf
  document gilt "an", wenn documentElement.dataset.tone === "weiss", sonst "aus". Beim mount: Ist "weiss.an"
  gesetzt, setTheme("weiss") aufrufen (dann folgen Terminals und Fenster über das Ereignis). unmount: Eintrag aus
  THEMES entfernen, und war Weiß aktiv, data-tone entfernen und das Ereignis "v3:theme" mit detail "graphite"
  feuern. Nichts schreiben, solange niemand Weiß gewählt hat.
- ui/weiss.css: alle Regeln unter :root[data-theme="graphite"][data-tone="weiss"]. Vorbild sind die Nord-Blöcke
  im Board-Code (public/v3/graphite.css, ui.css, files.css, plan-frame.css, workspace.css): dieselben Variablen,
  diese Werte:
  color-scheme: light; --bg #ffffff; --panel #ffffff; --raised #f4f4f5; --line rgba(0,0,0,.08);
  --line-hi rgba(0,0,0,.16); --ink #171717; --muted #5c5c5c; --accent #059669; --on-accent #ffffff;
  --info #2563eb; --warn #ea580c; --danger #dc2626;
  --st-work #2563eb; --st-test #059669; --st-ask #d97706; --st-report #7c3aed; --st-queued #4f46e5;
  --st-build #ca8a04; --st-bake #ea580c; --st-start #0d9488; --st-agent #db2777; --st-asleep #a3a3a3;
  --st-down #dc2626; --st-blocked #e11d48; --st-check #737373; --on-state #ffffff; --sel-ring #171717;
  --money #b45309; --agenda #7c3aed; --event #2563eb; --term-bg #fafafa; --term-sel #dcdcdc; --log-bg #fafafa;
  --meter-bg #e5e5e5; --meter-ok #059669; --meter-warm #d97706; --meter-hot #dc2626; --crew-scroll #d4d4d4;
  --lounge-bg #fbf4ec; --lounge-bg-hi #f6e9da; --lounge-hi #c2410c;
  --primary #171717; --on-primary #ffffff; --primary-hi #404040; --brand-bg #171717; --brand-ink #ffffff;
  --sidebar #f4f4f5; --sidebar-hover #e9e9eb; --sidebar-current #e0e0e3; --ring #737373; --side-ink #262626;
  --hover-line #a3a3a3; --pop-bg #ffffff; --bubble #f0f0f0; --faint #8a8a8a; --reply-bg #f7f7f7;
  --scene-wall #ededed; --scene-floor #e2e2e2; --scene-desk #c4c4c4; --scene-desk-top #d6d6d6;
  --scene-desk-lo #b4b4b4; --scene-skirt #cccccc; --scene-bezel #2a2a2a; --scene-screen #3a3a3a;
  --scene-chair #9a9a9a; --scene-chair-hi #b0b0b0; --scene-chair-lo #808080; --scene-sofa #c9b8a8;
  --scene-sofa-hi #d8c9ba; --scene-sofa-lo #b5a392;
  --shadow 0 1px 2px rgba(0,0,0,.08); --shadow-sm wie --shadow;
  --shadow-pop 0 0 0 1px rgba(0,0,0,.08), 0 12px 32px rgba(0,0,0,.14);
  aus ui.css: --raised-2 #e9e9eb; --prose #262626; --field-bg #ffffff; --link #2563eb; --line-focus rgba(0,0,0,.4).
  aus plan-frame.css (Leiste über Plans): --bar-bg #f4f4f5; --btn-hover #e9e9eb;
  --pop 0 0 0 1px rgba(0,0,0,.06), 0 12px 32px rgba(0,0,0,.14); color-scheme light auch für
  .pf-grid select, .pf-grid input, .ap-form .input.
  Dateien-Tab (files.css), Syntax wie VS Code Light Modern: --syn-kw #af00db; --syn-str #a31515;
  --syn-num #098658; --syn-com #008000; --syn-fn #795e26; --syn-type #267f99; --syn-prop #001080;
  --syn-tag #800000; --syn-def #0070c1; --syn-op #383a42; --syn-meta #b45309; --syn-add #059669;
  --syn-del #dc2626; --ft-cur rgba(37,99,235,.14); --ft-open rgba(0,0,0,.04); --ft-side-bg #f4f4f5.
  Fenster (workspace.css): .dockview-theme-fleet { color-scheme: light;
  --dv-floating-box-shadow: 0 18px 44px -14px rgba(0,0,0,.22), 0 2px 8px rgba(0,0,0,.08) }.
  Dazu: ::selection rgba(37,99,235,.18); .ws-bar .tbar box-shadow 0 10px 20px -14px rgba(0,0,0,.25).
- Danach die Graphite-Regeln nach fest eingetragenen hellen Farben für dunklen Grund durchsuchen
  (rgba(255,255,255,…), #fff, color-scheme: dark) und die, die auf Weiß stören, in weiss.css überschreiben.
- check.mjs: prüft, dass weiss.css jede Variable setzt, die der Nord-Block in graphite.css setzt.
- In der Vorschau prüfen (Bildschirmfotos klein): Dashboard, eine Aufgabe mit Unterhaltung, Dateien-Tab,
  ein Terminal, Settings › Appearance mit der neuen Karte, Neuladen der Seite mit Weiß gewählt (bleibt weiß),
  Wechsel zurück auf Graphite (wieder dunkel). Schrift überall gut lesbar, kein heller Text auf Weiß.
- Bekannte Grenze, nicht lösen: Plan-Seiten (eigene Seite im Rahmen) kennen den Look "weiss" nicht
  (lib/plans.js) und zeigen sich darum in ihrer eigenen Gestaltung statt in Graphite. Das kann ein Plugin nicht
  ändern. Nur prüfen und in der Rückgabe sagen, wie sie aussehen.
```

## 2. Warten und ansehen
Der Agent arbeitet im Projekt `plugin-weiss`. Wenn er fertig ist, gibt er die Aufgabe zurück, mit Vorschau-Link.
In der Vorschau prüfen:
- Settings › Appearance: Karte „Weiß“ da, Klick macht das Board weiß.
- Seite neu laden: bleibt weiß.
- Aufgabe öffnen, Dateien-Tab, Terminal: alles lesbar.
- Zurück auf Graphite: wieder dunkel.

Stimmt etwas nicht: in der Aufgabe schreiben, was (mit Bildschirmfoto), der Agent bessert nach.

## 3. Mergen
Passt alles: die Aufgabe mergen. Damit geht das Plugin live, ist aber erst einmal für das ganze Board aus.

## 4. Einschalten
Settings › Plugins › Whole board: „Weiß“ einschalten.

## 5. Benutzen
Jede Person wählt selbst: Settings › Appearance › Weiß. Die Wahl gilt je Gerät und Browser, wie bei den anderen
Themes. Wer dunkel bleiben will, muss nichts tun.

## Wenn etwas kaputt ist
Unter Settings › Plugins „Weiß“ ausschalten, dann ist alles wie vorher. Eine schlechte neue Version lässt sich dort
mit „Restore“ auf die vorige zurücksetzen. Änderungen später über „Change…“ beim Plugin.
