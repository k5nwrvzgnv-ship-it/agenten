// Oberfläche des Schichtplans. Knöpfe nur als Symbol (Name als Tooltip und für Vorleseprogramme),
// sichtbar nur, wenn sie gerade etwas bewirken. Regeln und Rechte prüft der Server, hier wird nur gezeigt.

const $ = (id) => document.getElementById(id);
const TAGE = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"];
const MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"];
const ARTEN = { minijob: "Minijob", werkstudent: "Werkstudent", sv: "Fest" };
const ZEICHEN = { cafe: "tasse", halle: "griff" };

let ich = null;
let sicht = { art: "", betrieb: "", montag: "", monat: null };
let gewaehlt = null; // [erster, letzter] Tag, der im Monat gerade markiert ist

// --- Hilfen ---------------------------------------------------------------------------------------------------

function h(tag, werte = {}, ...kinder) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(werte)) {
    if (v === null || v === undefined || (v === false && !k.startsWith("aria-"))) continue;
    if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k.startsWith("--")) el.style.setProperty(k, v);
    else el.setAttribute(k, v === true && !k.startsWith("aria-") ? "" : v);
  }
  el.append(...kinder.flat().filter((x) => x !== null && x !== undefined && x !== false));
  return el;
}

function z(name) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("class", "z");
  svg.setAttribute("aria-hidden", "true");
  const use = document.createElementNS("http://www.w3.org/2000/svg", "use");
  use.setAttribute("href", `/zeichen.svg#${name}`);
  svg.append(use);
  return svg;
}

const knopf = (zeichen, name, onclick, mehr = {}, ...kinder) =>
  h("button", { type: "button", class: "knopf", title: name, "aria-label": name, onclick, ...mehr }, z(zeichen), ...kinder);

const datum = (text) => new Date(`${text}T00:00:00Z`);
const iso = (d) => d.toISOString().slice(0, 10);
const plus = (text, tage) => iso(new Date(datum(text).getTime() + tage * 864e5));
const wochentag = (text) => (datum(text).getUTCDay() + 6) % 7;
const kurz = (text) => `${TAGE[wochentag(text)]} ${+text.slice(8)}.${+text.slice(5, 7)}.`;
const monatsname = (m) => MONATE[+m.slice(5) - 1];
const uhr = (m) => { const s = Math.floor(m / 60); return (s > 24 ? s - 24 : s) + (m % 60 ? `:${String(m % 60).padStart(2, "0")}` : ""); };
const spanne = (von, bis) => `${uhr(von)}–${uhr(bis)}`;
const feldzeit = (m) => `${String(Math.floor(m / 60) % 24).padStart(2, "0")}:${String(m % 60).padStart(2, "0")}`;
const minuten = (t) => { const [a, b] = t.split(":").map(Number); return a * 60 + b; };
const stunden = (m) => (m / 60).toLocaleString("de-DE", { maximumFractionDigits: 1 });
const von_soll = (ist, soll) => `${stunden(ist)} / ${Math.round(soll / 60)} h`;
const euro = (cent) => Math.round(cent / 100).toLocaleString("de-DE") + " €";

// Verfügbarkeit in Kurzform: "ab 14", "bis 18", "10–14"
const nurzeit = (von, bis) => (bis === 1440 ? `ab ${uhr(von)}` : von === 0 ? `bis ${uhr(bis)}` : spanne(von, bis));

let uhrMeldung;
function melde(text) {
  $("meldung").replaceChildren(h("div", {}, z("warnung"), text));
  // Ein offener Dialog liegt über der Seite, darum wandert die Meldung mit hinein
  ($("blatt").open ? $("blatt") : document.body).append($("meldung"));
  clearTimeout(uhrMeldung);
  uhrMeldung = setTimeout(() => $("meldung").replaceChildren(), 5000);
}

async function ruf(pfad, daten) {
  let antwort, inhalt;
  try {
    antwort = await fetch(`/api/${pfad}`, { method: daten ? "POST" : "GET", body: daten && JSON.stringify(daten) });
    inhalt = await antwort.json();
  } catch {
    melde("Keine Verbindung");
    throw new Error("Verbindung");
  }
  if (!antwort.ok) {
    if (antwort.status === 401) anmeldeseite();
    else melde(inhalt.fehler);
    throw new Error(inhalt.fehler);
  }
  return daten ? inhalt.ergebnis : inhalt;
}

// Ändern und danach neu zeichnen. Auch nach einem Fehler, damit der echte Stand dasteht.
// Dasselbe doppelt getippt zählt einmal, etwas anderes wartet, bis es dran ist (Pause tippen und gleich eine Person antippen).
const laufend = new Set();
let reihe = Promise.resolve();
async function tu(pfad, daten, danach, sonst) {
  const was = pfad + JSON.stringify(daten);
  if (laufend.has(was)) return;
  laufend.add(was);
  const gilt = nochDasselbeBlatt(), davor = reihe;
  let frei;
  reihe = new Promise((r) => { frei = r; });
  await davor;
  try {
    const ergebnis = await ruf(pfad, daten);
    daten.nimm?.(ergebnis);
    await losgelassen();
    if (danach && gilt()) await danach(ergebnis);
  } catch (e) {
    if (e instanceof TypeError) throw e;
    if (sonst && gilt()) await sonst().catch(() => {});
  } finally {
    laufend.delete(was);
    frei();
  }
  await zeichne();
}

// Solange ein Finger oder die Maus drückt, wird nichts ausgetauscht, sonst geht der Tipp ins Leere
let gedrueckt = 0;
addEventListener("pointerdown", () => { gedrueckt = performance.now(); }, true);
["pointerup", "pointercancel"].forEach((art) => addEventListener(art, () => setTimeout(() => { gedrueckt = 0; }, 60), true));
async function losgelassen() {
  while (gedrueckt && performance.now() - gedrueckt < 1500) await new Promise((r) => setTimeout(r, 20));
}

// Nur die jüngste Anfrage darf zeichnen, sonst steht bei langsamem Netz die vorletzte Ansicht unter dem neuen Knopf
let runde = 0;
async function lade(pfad) {
  const meine = ++runde;
  const ueberholt = () => { if (meine !== runde) throw new Error("Überholt"); };
  try { return await ruf(pfad); } finally { ueberholt(); }
}

// Beim Tippen meldet Chrome jede Ziffer als Änderung, aus 10:30 wird erst 01:00. Getipptes gilt darum mit Enter oder beim
// Verlassen des Feldes, eine Auswahl im Kalender oder an der Uhr sofort. Escape verwirft.
// iPhone und iPad melden jede Drehung am Rad, dort gilt der Wert erst, wenn das Rad zu ist
const RAD = navigator.maxTouchPoints > 0 && /Apple/.test(navigator.vendor);
addEventListener("pointerdown", (e) => { const a = document.activeElement; if (RAD && a?.matches("dialog input") && !a.closest("label")?.contains(e.target)) a.blur(); }, true);
function getippt(sichere) {
  let tippt = false, alt = null;
  const los = ({ target: x }) => { tippt = false; if (x.value && x.value !== alt) { alt = x.value; sichere(x.value); } };
  return { onfocus: (e) => { alt = e.target.value; }, onblur: los, onchange: (e) => { if (!tippt && !RAD) los(e); },
    onkeydown: (e) => { if (e.key === "Enter") los(e); else if (e.key === "Escape") alt = e.target.value; else if (e.key !== "Tab") tippt = true; } };
}

// Wer ein Blatt schließt, dem setzt es eine späte Antwort nicht wieder vor
let geschlossen = 0;
function nochDasselbeBlatt() {
  const offen = $("blatt").open, stand = geschlossen;
  return () => !offen || stand === geschlossen;
}
async function fuersBlatt(pfad) {
  const gilt = nochDasselbeBlatt(), inhalt = await ruf(pfad);
  if (!gilt()) throw new Error("Überholt");
  return inhalt;
}

// Was die Leitung vor sich sieht, geht mit: Hat inzwischen jemand anders daran geändert, lehnt der Server ab
// (war gilt beim Senden, nicht beim Tippen: Zweimal schnell geändert ist kein Widerspruch zu sich selbst)
const aendern = (s, neu) => ["schicht", Object.defineProperty({ id: s.id, neu, get war() { return Object.fromEntries(Object.keys(neu.weg ? { person: 0 } : neu).map((k) => [k, s[k]])); } },
  "nimm", { value: (stand) => Object.assign(s, stand) })];

function zeige(...inhalt) {
  const fokus = document.activeElement?.dataset?.f;
  $("app").replaceChildren(...inhalt.flat().filter(Boolean));
  $("app").removeAttribute("aria-busy");
  if (fokus && !$("blatt").open) document.querySelector(`#app [data-f="${CSS.escape(fokus)}"]`)?.focus({ preventScroll: true });
}

let vorBlatt = null;
function blatt(titel, inhalt, ...knoepfe) {
  const d = $("blatt"), meldung = $("meldung"), aktiv = document.activeElement;
  if (!d.open) vorBlatt = aktiv?.dataset?.f;
  // Wird das offene Blatt neu gezeichnet, bleibt der Fokus auf demselben Feld (bei gleichem Namen auf dem gleichen der Reihe)
  const gleiche = () => [...d.querySelectorAll(`[aria-label="${CSS.escape(aktiv.getAttribute("aria-label"))}"]`)];
  const stelle = d.open && d.contains(aktiv) && aktiv.hasAttribute("aria-label") ? gleiche().indexOf(aktiv) : -1;
  d.replaceChildren(h("div", { class: "innen" }, h("div", { class: "blatt-kopf" }, h("h2", { id: "blatt-titel" }, titel), knoepfe,
    knopf("kreuz", "Schließen", () => d.close())), inhalt), ...(d.contains(meldung) ? [meldung] : [])); // eine Meldung im Blatt gehört nicht zum Inhalt
  if (!d.open) d.showModal();
  else if (stelle >= 0) gleiche()[stelle]?.focus({ preventScroll: true });
}
const zu = () => $("blatt").close();
$("blatt").addEventListener("click", (e) => { if (e.target === $("blatt")) zu(); });
$("blatt").addEventListener("close", () => {
  geschlossen += 1;
  document.body.append($("meldung"));
  if (vorBlatt) document.querySelector(`#app [data-f="${CSS.escape(vorBlatt)}"]`)?.focus();
});

async function teile(text) {
  if (navigator.share && matchMedia("(pointer: coarse)").matches) {
    try { await navigator.share({ text }); return true; } catch { return false; }
  }
  return window.open(`https://wa.me/?text=${encodeURIComponent(text)}`, "_blank", "noopener") !== undefined;
}

const feld = (zeichen, name, werte, einheit, klasse = "") =>
  h("label", { class: `feld ${klasse}`, title: name }, zeichen && z(zeichen), h("input", { "aria-label": name, ...werte }), einheit);

// Über dem Soll wird der Balken nicht länger, dafür rückt die Kerbe nach links: rechts davon ist zu viel
const fuellung = (ist, soll) => h("span", { class: `balken ${ist > soll * 1.05 ? "ueber" : ""}`, "--voll": `${Math.min(100, soll ? (ist / soll) * 100 : 0)}%`, "--soll": `${ist > soll ? (soll / ist) * 100 : 100}%` },
  h("i"), ist > soll && h("b"));

// --- Leitung: Woche -------------------------------------------------------------------------------------------

let woche = null; // Daten der gezeigten Woche oder des gezeigten Monats (beide tragen denselben Stand, siehe _stand in plan.py)

const VORSCHLAEGE = 6;
const ausgeklappt = new Set();

// Wer an diesem Tag kann, steht direkt unter den Schichten: hochziehen, oder antippen und dann die Schicht antippen
function vorschlaege(t) {
  const zeigen = ausgeklappt.has(t.tag) || t.vorschlaege.length <= VORSCHLAEGE ? t.vorschlaege : t.vorschlaege.slice(0, VORSCHLAEGE - 1);
  const rest = t.vorschlaege.length - zeigen.length;
  return h("div", { class: "vorschlaege", role: "group", "aria-label": `Kann am ${kurz(t.tag)}` }, zeigen.map((v) => {
    const m = woche.team.find((x) => x.id === v.id);
    const el = h("button", { type: "button", class: "passend", "data-person": m.id, "data-nur": t.tag, "data-f": `v-${t.tag}-${m.id}`, "aria-pressed": "false",
      title: `${m.name}${v.zeit ? `, kann ${nurzeit(...v.zeit)}` : ""}, ${stunden(m.minuten)} von ${stunden(m.soll)} Stunden`, onclick: () => nimm(m, t.tag) },
    h("span", { class: "name" }, m.name), v.zeit && h("small", {}, nurzeit(...v.zeit)), fuellung(m.minuten, m.soll));
    ziehbar(el, "person", m);
    return el;
  }), rest > 0 && h("button", { type: "button", class: "passend mehr", "aria-label": `${rest} weitere zeigen`, title: `${rest} weitere zeigen`, onclick: () => { ausgeklappt.add(t.tag); zeichne(); } }, `+${rest}`));
}

// Angetippte Person: Die offenen Schichten des Tages zeigen, ob sie passen, der nächste Tipp darauf teilt ein
let griff = null;
function nimm(m, tag) {
  const gleich = griff?.id === m.id && griff.tag === tag;
  legeWeg();
  if (gleich) return;
  griff = { id: m.id, tag };
  const bereich = document.querySelector(`section[data-tag="${tag}"]`);
  bereich.classList.add("waehlt");
  bereich.querySelector(`[data-person="${m.id}"]`).setAttribute("aria-pressed", "true");
  bereich.querySelectorAll(".schicht.offen").forEach((s) => markiere(s, s.daten.passt[m.id]));
}
function legeWeg() {
  if (!griff) return;
  griff = null;
  document.querySelectorAll('.passend[aria-pressed="true"]').forEach((x) => x.setAttribute("aria-pressed", "false"));
  document.querySelectorAll(".waehlt").forEach((x) => x.classList.remove("waehlt"));
  raeumeAuf();
}
document.addEventListener("click", (e) => { if (griff && !e.target.closest(".passend, .schicht")) legeWeg(); });

async function zeichneWoche() {
  woche = await lade(`woche?betrieb=${sicht.betrieb}&montag=${sicht.montag}`);
  griff = null;
  const alle = woche.tage.flatMap((t) => t.schichten);
  const von = Math.floor(Math.min(540, ...alle.map((s) => s.von)) / 120) * 2;
  const bis = Math.ceil(Math.max(1320, ...alle.map((s) => s.bis)) / 120) * 2;
  const breite = bis - von;
  const letzter = woche.tage[6].tag;
  const f = woche.fenster;
  const fertig = woche.veroeffentlicht;

  const marken = [];
  for (let s = von; s <= bis; s += 4) marken.push(h("span", { ref: s }, uhr(s * 60)));
  marken.forEach((m, i) => { m.style.left = `${(i * 4 / breite) * 100}%`; m.removeAttribute("ref"); });

  const titel = `${+woche.montag.slice(8)}.${woche.montag.slice(5, 7) === letzter.slice(5, 7) ? "" : `${+woche.montag.slice(5, 7)}.`}–${+letzter.slice(8)}.${+letzter.slice(5, 7)}.`;
  const kopf = kopfLeitung("Woche", blaettere, titel, "kalender", "zum Monat", () => zeigeMonat(woche.monat),
    h("div", { class: "leiste-achse" }, h("div", { class: "achse", "aria-hidden": "true" }, marken)));

  const tage = woche.tage.map((t) => {
    const spuren = [];
    const balken = t.schichten.map((s) => {
      let spur = spuren.findIndex((ende) => ende <= s.von);
      if (spur < 0) spur = spuren.push(0) - 1;
      spuren[spur] = s.bis;
      const warnt = s.hinweise.length > 0;
      const text = `${s.wer || "offen"}, ${s.name} ${spanne(s.von, s.bis)}${warnt ? `, ${s.hinweise.map((x) => x.text).join(", ")}` : ""}${s.entwurf ? ", noch nicht veröffentlicht" : ""}`;
      const vorbei = t.tag < woche.heute;
      const el = h("button", { type: "button", class: `schicht ${s.wer ? "" : "offen"} ${warnt ? "warn" : ""} ${s.neu ? "neu" : ""} ${s.entwurf ? "entwurf" : ""}`, title: text, "aria-label": `${kurz(t.tag)}, ${text}`, disabled: vorbei,
        "data-f": `s-${s.id}`, "--spur": spur, "--links": `${((s.von / 60 - von) / breite) * 100}%`, "--breite": `${((s.bis - s.von) / 60 / breite) * 100}%`, onclick: () => {
          if (!s.person && griff?.tag === s.tag) return tu(...aendern(s, { person: griff.id }));
          legeWeg();
          return schichtBlatt(s.id);
        } },
      h("span", {}, s.wer && h("b", {}, s.wer), h("small", {}, `${s.name} ${spanne(s.von, s.bis)}`)), warnt && z("warnung"));
      el.daten = s;
      if (!vorbei) ziehbar(el, "schicht", s);
      return el;
    });
    return h("section", { "data-tag": t.tag, class: `tag ${t.tag === woche.heute ? "heute" : ""} ${t.tag < woche.heute ? "vorbei" : ""}` },
      h("div", { class: "tag-kopf" }, h("h2", {}, kurz(t.tag)),
        t.minuten > 0 && h("span", { class: "summe klein leise", title: `Kosten geschätzt, ${stunden(t.minuten)} h` }, euro(t.kosten)),
        t.tag >= woche.heute && knopf("plus", `Schicht am ${kurz(t.tag)}`, () => neueSchicht(t), { "data-f": `plus-${t.tag}`, class: `knopf ${t.minuten > 0 ? "" : "aussen"}` })),
      h("div", { class: "bahn", "--spuren": Math.max(1, spuren.length), "--stunden": breite, "data-von": von * 60, "data-breite": breite * 60 }, balken),
      t.vorschlaege.length > 0 && vorschlaege(t));
  });

  const team = h("section", { class: "team", "aria-label": `Team im ${monatsname(woche.monat)}` }, h("h2", {}, monatsname(woche.monat)),
    h("ul", {}, woche.team.map((m) => {
      const el = h("button", { type: "button", class: "zeile mensch", "data-person": m.id, "data-f": `m-${m.id}`, onclick: () => personBlatt(m.id, woche.monat),
        title: `${m.name}: ${stunden(m.minuten)} von ${stunden(m.soll)} Stunden${m.da ? "" : ", seit Beginn des Fensters nicht da gewesen"}` },
      h("span", { class: "name" }, m.name, !m.da && f.zustand !== "bald" && !fertig && z("auge-aus")),
      h("span", { class: "stunden klein" }, von_soll(m.minuten, m.soll), fuellung(m.minuten, m.soll)));
      ziehbar(el, "person", m);
      return h("li", {}, el);
    })));

  zeige(kopf, h("main", {}, wartendes(), h("div", { class: "zwei" }, h("div", {}, tage), team)));
}

function blaettere(richtung) {
  sicht.montag = plus(sicht.montag, 7 * richtung);
  zeichne();
}

// Woche und Monat haben denselben Kopf. Der Titel wechselt zwischen beiden, sein Zeichen zeigt, wohin
function kopfLeitung(was, blaettern, titel, zeichen, ziel, wechsle, ...darunter) {
  document.documentElement.dataset.betrieb = sicht.betrieb;
  return h("header", {},
    h("div", { class: "leiste" },
      ich.leitet.length > 1 && h("div", { class: "gruppe" }, ich.leitet.map((b) =>
        knopf(ZEICHEN[b.id] || "kalender", b.name, () => { sicht.betrieb = b.id; merke(); zeichne(); }, { "aria-pressed": b.id === sicht.betrieb, "data-f": `b-${b.id}` }))),
      h("div", { class: "blaettern" },
        knopf("links", `${was} davor`, () => blaettern(-1), { "data-f": "davor" }),
        h("h1", { class: "titel" }, h("button", { type: "button", title: ziel, "aria-label": `${titel}, ${ziel}`, "data-f": "titel", onclick: wechsle }, titel, z(zeichen))),
        knopf("rechts", `${was} danach`, () => blaettern(1), { "data-f": "danach" })),
      h("div", { class: "gruppe rechts" },
        woche.zurueck && knopf("zurueck", "Rückgängig", () => tu("rueckgaengig", { betrieb: woche.betrieb }, (tag) => { if (tag) Object.assign(sicht, { montag: montagVon(tag), planmonat: tag.slice(0, 7) }); }), { "data-f": "zurueck" }),
        woche.aenderungen > 0 && knopf("senden", woche.veroeffentlicht ? `${woche.aenderungen} Änderungen veröffentlichen` : `${monatsname(woche.monat)} veröffentlichen`, sendenBlatt,
          { class: "knopf haupt", "data-f": "senden" }, woche.veroeffentlicht && h("span", { class: "zahl" }, String(woche.aenderungen))),
        knopf("mehr", "Mehr", menue, { "data-f": "mehr", "aria-haspopup": "dialog" }))),
    ...darunter);
}

// Je Schicht eine Zeile: von wem zu wem
const wege = (t, von, an) => h("div", { class: "haupttext" }, h("span", { class: "wechsel" }, von, z("pfeil"), an),
  h("div", { class: "klein leise" }, `${kurz(t.tag)} ${spanne(t.von_zeit, t.bis_zeit)} ${t.name}${t.betrieb ? `, ${t.betrieb}` : ""}`),
  t.g_tag && [h("span", { class: "wechsel" }, an, z("pfeil"), von), h("div", { class: "klein leise" }, `${kurz(t.g_tag)} ${spanne(t.g_von, t.g_bis)} ${t.g_name}`)]);

// Tausche, die auf die Leitung warten, und Nachrichten, die noch zu verschicken sind
function wartendes() {
  const bitten = [
    ...woche.tausch.map((t) => h("li", { class: "zeile" },
      wege(t, t.von, t.an),
      knopf("kreuz", t.g_tag ? "Tausch ablehnen" : `Tausch ablehnen, bleibt bei ${t.von}`, () => tu("tausch", { id: t.id, aktion: "ablehnen" })),
      knopf("haken", t.g_tag ? "Tausch bestätigen" : `Tausch bestätigen, ${t.an} übernimmt`, () => tu("tausch", { id: t.id, aktion: "bestaetigen" }), { class: "knopf haupt" }))),
    ...woche.nachrichten.map((n) => h("li", { class: "zeile" },
      h("div", { class: "haupttext" }, h("b", {}, n.name || "Alle"), h("div", { class: "klein leise" }, n.text)),
      knopf("kreuz", "Nicht schicken", () => tu("nachricht", { id: n.id })),
      knopf("teilen", `An ${n.name || "alle"} schicken`, async () => { if (await teile(n.text)) tu("nachricht", { id: n.id }); }))),
  ];
  return bitten.length > 0 && h("ul", { class: "zeilen bitten" }, bitten);
}

// --- Leitung: Monat -------------------------------------------------------------------------------------------
// Nur zum Überblicken: gefüllt = besetzt, gestrichelt = offen, wie in der Woche. Ein Tag öffnet seine Woche, dort wird eingeteilt

const montagVon = (tag) => plus(tag, -wochentag(tag));

function zeigeMonat(monat) {
  sicht.art = "monat";
  sicht.planmonat = monat;
  scrollTo(0, 0);
  return zeichne();
}

async function zeigeWoche(tag) {
  sicht.art = "woche";
  sicht.montag = montagVon(tag);
  await zeichne();
  const ziel = document.querySelector(`section[data-tag="${tag}"]`);
  if (!ziel) return;
  scrollTo(0, ziel.getBoundingClientRect().top + scrollY - document.querySelector("header").offsetHeight - 8);
  ziel.classList.add("ziel"); // leuchtet kurz auf, beim nächsten Zeichnen ist die Klasse weg
}

async function zeichneMonat() {
  woche = await lade(`monat?betrieb=${sicht.betrieb}&monat=${sicht.planmonat}`);
  const erster = woche.tage[0].tag;
  // Zurück in die Woche, aus der man kam, sonst in die laufende oder die erste des Monats
  const zurueck = () => zeigeWoche([sicht.montag, plus(sicht.montag, 6), woche.heute].find((t) => t.slice(0, 7) === woche.monat) || erster);
  const zellen = woche.tage.map((t, i) => {
    const offen = t.schichten.filter((s) => !s.wer).length;
    const vorbei = t.tag < woche.heute;
    const text = `${kurz(t.tag)}: ${t.schichten.length === 0 ? "keine Schichten" : `${t.schichten.length - offen} besetzt, ${offen} offen`}`;
    const el = h("button", { type: "button", "data-tag": t.tag, "data-f": `t-${t.tag}`, title: text, "aria-label": text, onclick: () => zeigeWoche(t.tag),
      class: `zelle ${vorbei ? "vorbei" : ""} ${t.tag === woche.heute ? "heute" : ""}` },
    h("span", { class: "nr" }, String(i + 1)),
    h("span", { class: "belegt" }, t.schichten.map((s) =>
      h("i", { class: `${s.wer ? "" : "offen"} ${s.entwurf ? "entwurf" : ""} ${s.hinweis ? "warn" : ""}` }, h("span", {}, `${s.wer || s.name} ${spanne(s.von, s.bis)}`)))));
    if (i === 0) el.style.gridColumnStart = wochentag(t.tag) + 1;
    return el;
  });
  zeige(kopfLeitung("Monat", (richtung) => {
    const [jahr, m] = [+woche.monat.slice(0, 4), +woche.monat.slice(5) - 1 + richtung];
    sicht.planmonat = iso(new Date(Date.UTC(jahr, m, 1))).slice(0, 7);
    zeichne();
  }, monatsname(woche.monat), "woche", "zur Woche", zurueck),
  h("main", {}, wartendes(), h("div", { class: "monat plan", role: "group", "aria-label": monatsname(woche.monat) }, TAGE.map((t) => h("span", { class: "kopf", "aria-hidden": "true" }, t)), zellen)));
}

// --- Ziehen (Finger, Stift, Maus) ---
// Person auf Schicht: einteilen. Schicht auf Schicht: Personen tauschen. Schicht auf Person: einteilen.
// Schicht auf einen anderen Tag: verschieben, am selben Tag seitlich: andere Uhrzeit. Antippen kann alles auch.
// Mit dem Finger hebt kurzes Halten oder seitliches Ziehen an, senkrecht bleibt Scrollen.

let zug = null;
const RASTER = 30;

function ziehbar(el, art, daten) {
  let start = null, halten = 0, gezogen = false;
  const heben = () => {
    clearTimeout(halten);
    if (!start || zug || laufend.size || $("blatt").open) return;
    try { el.setPointerCapture(start.id); } catch { return; }
    hebe(el, art, daten, start);
    gezogen = true;
  };
  const ende = (ablegen) => {
    clearTimeout(halten);
    start = null;
    if (zug?.el === el) lasse(ablegen);
  };
  el.addEventListener("pointerdown", (e) => {
    gezogen = false;
    if (e.button || !e.isPrimary) return;
    start = { id: e.pointerId, x: e.clientX, y: e.clientY, jetztX: e.clientX, jetztY: e.clientY, finger: e.pointerType === "touch" };
    if (start.finger) halten = setTimeout(heben, 250);
  });
  el.addEventListener("pointermove", (e) => {
    if (!start || e.pointerId !== start.id) return;
    Object.assign(start, { jetztX: e.clientX, jetztY: e.clientY });
    if (!zug) {
      const dx = Math.abs(e.clientX - start.x), dy = Math.abs(e.clientY - start.y);
      if (start.finger ? dx > 10 && dx > dy : Math.hypot(dx, dy) > 5) heben();
      else if (Math.hypot(dx, dy) > 10) clearTimeout(halten);
    }
    if (zug) bewege(e.clientX, e.clientY);
  });
  // Ist etwas angehoben, darf der Browser nicht mehr scrollen
  el.addEventListener("touchmove", (e) => { if (zug && e.cancelable) e.preventDefault(); }, { passive: false });
  el.addEventListener("pointerup", () => ende(true));
  el.addEventListener("pointercancel", () => ende(false));
  el.addEventListener("contextmenu", (e) => { if (start?.finger) e.preventDefault(); });
  el.addEventListener("click", (e) => { if (gezogen) { e.stopImmediatePropagation(); gezogen = false; } }, true);
}

const markiere = (knoten, [rang] = [0]) => {
  knoten.classList.add(["passt", "hakt", "zu"][rang]);
  if (rang) (knoten.querySelector(".name") || knoten).append(h("span", { class: "marke" }, z(rang === 2 ? "sperre" : "warnung")));
};
const raeumeAuf = () => {
  document.querySelectorAll(".marke").forEach((m) => m.remove());
  document.querySelectorAll(".passt, .hakt, .zu, .ziel").forEach((m) => m.classList.remove("passt", "hakt", "zu", "ziel"));
};
// Kann diese Person die gezogene Schicht bekommen? Ein Vorschlag gilt nur für seinen Tag
const nimmt = (el, schicht) => +el.dataset.person !== schicht.person && (!el.dataset.nur || el.dataset.nur === schicht.tag);

function hebe(el, art, daten, start) {
  legeWeg();
  $("meldung").replaceChildren();
  const text = h("span"), bild = h("div", { class: "hand", "aria-hidden": "true" }, h("b", {}, art === "person" ? daten.name : daten.wer || daten.name), text);
  const vorschau = h("div", { class: "vorschau", hidden: true });
  document.body.append(bild);
  zug = { el, art, daten, start, bild, text, vorschau, ziel: null, x: start.jetztX, y: start.jetztY };
  document.body.classList.add("zieht");
  el.classList.add("gehoben");
  // Sofort zeigen, wo es passt
  if (art === "person") document.querySelectorAll(".schicht:not(:disabled)").forEach((s) => s.daten.person !== daten.id && markiere(s, s.daten.passt[daten.id]));
  else document.querySelectorAll("[data-person]").forEach((m) => nimmt(m, daten) && markiere(m, daten.passt[m.dataset.person]));
  // Vom Server geprüft ist nur der jetzige Stand. Beim Umsetzen wird die alte Schicht frei, darum hier nur, was sicher passt
  if (art === "schicht" && daten.person) document.querySelectorAll(".schicht.offen:not(:disabled)").forEach((s) => !s.daten.passt[daten.person] && s.classList.add("passt"));
  navigator.vibrate?.(12);
  bewege(zug.x, zug.y);
  requestAnimationFrame(rolle);
}

function bewege(x, y) {
  Object.assign(zug, { x, y });
  zug.bild.style.transform = `translate(${Math.min(innerWidth - 60, Math.max(60, x))}px, ${y}px) translate(-50%, ${zug.start.finger ? "calc(-100% - 22px)" : "12px"})`;
  const ziel = suche(x, y);
  if (zug.ziel?.el !== ziel?.el) {
    zug.ziel?.el.classList.remove("ziel");
    ziel?.el.classList.add("ziel");
    if (ziel) navigator.vibrate?.(5);
  }
  zug.ziel = ziel;
  zug.text.replaceChildren(...[ziel?.rang && z(ziel.rang === 2 ? "sperre" : "warnung"), ziel?.text].filter(Boolean));
  zug.bild.classList.toggle("zu", ziel?.rang === 2);
  zug.vorschau.hidden = !ziel?.lage;
  if (ziel?.lage) {
    ziel.bahn.append(zug.vorschau);
    zug.vorschau.style.setProperty("--links", `${ziel.lage[0]}%`);
    zug.vorschau.style.setProperty("--breite", `${ziel.lage[1]}%`);
  }
}

function suche(x, y) {
  const unten = document.elementFromPoint(x, y);
  const { art, daten } = zug;
  const tag = unten?.closest("section.tag");
  if (art === "person") {
    // Nicht auf den Punkt zielen müssen: Es gilt die nächste Schicht des Tages
    let bester = null, naehe = 64;
    for (const s of tag?.querySelectorAll(".schicht:not(:disabled)") || []) {
      const r = s.getBoundingClientRect();
      const d = Math.hypot(Math.max(r.left - x, 0, x - r.right), Math.max(r.top - y, 0, y - r.bottom));
      if (d < naehe) [bester, naehe] = [s, d];
    }
    if (!bester || bester.daten.person === daten.id) return null;
    const [rang, grund] = bester.daten.passt[daten.id] || [0, ""];
    return { el: bester, rang, text: grund || (bester.daten.wer ? `statt ${bester.daten.wer}` : `${bester.daten.name} ${spanne(bester.daten.von, bester.daten.bis)}`), tu: aendern(bester.daten, { person: daten.id }) };
  }
  const mensch = unten?.closest("[data-person]");
  if (mensch && nimmt(mensch, daten)) {
    const id = +mensch.dataset.person;
    const [rang, grund] = daten.passt[id] || [0, ""];
    return { el: mensch, rang, text: grund || mensch.querySelector(".name").textContent, tu: aendern(daten, { person: id }) };
  }
  const andere = unten?.closest(".schicht:not(:disabled)");
  if (andere && andere !== zug.el && (andere.daten.person || daten.person)) {
    if (andere.daten.person === daten.person) return null;
    return { el: andere, rang: 0, text: andere.daten.wer ? `tauscht mit ${andere.daten.wer}` : `${andere.daten.name} ${spanne(andere.daten.von, andere.daten.bis)}`, tu: ["schicht/umsetzen", { von: daten.id, auf: andere.daten.id, war: [daten.person, andere.daten.person] }] };
  }
  if (!tag || tag.dataset.tag < woche.heute) return null;
  const bahn = tag.querySelector(".bahn");
  const [ab, breite] = [+bahn.dataset.von, +bahn.dataset.breite];
  const lage = (von) => [((von - ab) / breite) * 100, ((daten.bis - daten.von) / breite) * 100];
  if (tag.dataset.tag !== daten.tag) return { el: tag, bahn, lage: lage(daten.von), text: `${kurz(tag.dataset.tag)} ${spanne(daten.von, daten.bis)}`, tu: aendern(daten, { tag: tag.dataset.tag }) };
  const schritte = Math.round((((x - zug.start.x) / bahn.clientWidth) * breite) / RASTER) * RASTER;
  const von = Math.min(1440 - RASTER, Math.max(0, daten.von + schritte));
  if (von === daten.von) return null;
  const bis = von + daten.bis - daten.von;
  return { el: tag, bahn, lage: lage(von), text: spanne(von, bis), tu: aendern(daten, { von, bis, pause: daten.pause }) };
}

// Am Rand weiterscrollen, solange etwas in der Hand ist. Erst nach kurzem Verweilen, damit die Ziele beim Anheben stehen bleiben.
function rolle() {
  if (!zug) return;
  const oben = document.querySelector("header").getBoundingClientRect().bottom + 40;
  const unten = innerHeight - 60;
  const weg = zug.y < oben ? zug.y - oben : zug.y > unten ? zug.y - unten : 0;
  if (!weg) zug.amRand = 0;
  else if (!zug.amRand) zug.amRand = performance.now();
  if (weg && performance.now() - zug.amRand > 350) {
    scrollBy(0, Math.max(-14, Math.min(14, weg / 4)));
    bewege(zug.x, zug.y);
  }
  requestAnimationFrame(rolle);
}

function lasse(ablegen) {
  const { el, bild, vorschau, ziel } = zug;
  zug = null;
  document.body.classList.remove("zieht");
  bild.remove();
  vorschau.remove();
  el.classList.remove("gehoben");
  raeumeAuf();
  if (!ablegen || !ziel) return zeichne();
  if (ziel.rang === 2) { melde(ziel.text); return zeichne(); }
  return tu(...ziel.tu);
}

addEventListener("keydown", (e) => {
  if (e.key !== "Escape") return;
  if (zug) lasse(false);
  else legeWeg();
});

async function neueSchicht(tag) {
  // Vorschlag: gleiche Länge wie die letzte Schicht des Tages, direkt danach oder abends
  const letzte = tag.schichten.at(-1);
  const daten = { betrieb: woche.betrieb, tag: tag.tag, name: letzte?.name || "Schicht", von: letzte ? letzte.von : 540, bis: letzte ? letzte.bis : 900 };
  await tu("schicht/neu", daten, (id) => schichtBlatt(id));
}

async function schichtBlatt(id) {
  const k = await fuersBlatt(`kandidaten?schicht=${id}`);
  const s = k.schicht;
  const nochmal = () => schichtBlatt(id);
  const aendere = (neu) => tu(...aendern(s, neu), nochmal, nochmal);
  const zeit = (name, wert, setze) => feld(null, name, { type: "time", step: 900, value: feldzeit(wert), ...getippt((wert) => aendere(setze(minuten(wert)))) });
  blatt(kurz(s.tag), [
    h("div", { class: "felder" },
      feld(null, "Name der Schicht", { value: s.name, maxlength: 40, onchange: (e) => e.target.value.trim() && aendere({ name: e.target.value }) }, null, "halb"),
      feld(null, "Tag", { type: "date", min: woche.heute, value: s.tag, ...getippt((tag) => aendere({ tag })) }, null, "halb"),
      zeit("Beginn", s.von, (von) => ({ von, bis: s.bis > 1440 ? s.bis - 1440 : s.bis })), "–", zeit("Ende", s.bis, (bis) => ({ bis })),
      feld("pause", "Pause in Minuten", { type: "number", min: 0, max: 180, step: 5, inputmode: "numeric", value: s.pause, onchange: (e) => aendere({ pause: +e.target.value }) }, "min")),
    h("ul", { class: "zeilen" }, k.personen.map((p) => {
      const drin = p.id === s.person;
      const gesperrt = p.rang === 2 && !drin;
      return h("li", {}, h("button", { type: "button", class: "zeile mensch", disabled: gesperrt, "aria-pressed": drin,
        onclick: () => tu(...aendern(s, { person: drin ? null : p.id }), zu, nochmal) },
      h("span", { class: "haupttext" }, h("span", { class: "name" }, p.name, drin && z("haken")),
        p.hinweise.length > 0 && h("span", { class: "grund klein" }, z(p.rang === 2 ? "sperre" : "warnung"), p.hinweise.map((x) => x.text).join(", "))),
      h("span", { class: "klein leise" }, euro(p.kosten)),
      h("span", { class: "stunden klein" }, von_soll(p.minuten, p.soll), fuellung(p.minuten, p.soll))));
    })),
  ], knopf("muell", "Schicht löschen", () => tu(...aendern(s, { weg: true }), zu, nochmal)));
}

function sendenBlatt() {
  const titel = woche.veroeffentlicht ? `${woche.aenderungen} ${woche.aenderungen === 1 ? "Änderung" : "Änderungen"}` : monatsname(woche.monat);
  blatt(titel, h("div", { class: "felder" },
    h("span", { class: "leise" }, woche.monat_offen ? `${woche.monat_offen} Schichten im ${monatsname(woche.monat)} noch offen` : `${monatsname(woche.monat)} ist voll besetzt`),
    knopf("senden", "Veröffentlichen", () => tu("veroeffentlichen", { betrieb: woche.betrieb, monat: woche.monat }, zu), { class: "knopf haupt rechts-aus" })));
}

function fensterBlatt() {
  const f = woche.fenster;
  const setze = (neu) => tu("fenster", { betrieb: sicht.betrieb, monat: woche.monat, oeffnet: f.oeffnet, schliesst: f.schliesst, ...neu }, () => { zu(); });
  const eingabe = (name, wert, feldname) => feld(feldname === "oeffnet" ? "schloss-offen" : "schloss", name, { type: "datetime-local", value: wert, ...getippt((neu) => setze({ [feldname]: neu })) }, null, "breit");
  blatt(monatsname(woche.monat), h("div", { class: "felder" }, eingabe("Eintragen ab", f.oeffnet, "oeffnet"), eingabe("Eintragen bis", f.schliesst, "schliesst")));
}

function menue() {
  const punkt = (name, f) => h("button", { type: "button", onclick: f }, name);
  blatt(ich.leitet.find((b) => b.id === sicht.betrieb).name, h("div", { class: "menue" },
    ich.vertrag && punkt("Meine Schichten", () => { zu(); sicht.art = "mein"; zeichne(); }), punkt("Team", teamBlatt), punkt("Schichten je Woche", vorlagenBlatt), punkt(`Eintragen ${kurz(woche.fenster.oeffnet.slice(0, 10))} bis ${kurz(woche.fenster.schliesst.slice(0, 10))}`, fensterBlatt), punkt(`Stunden ${monatsname(woche.monat)} als Tabelle`, exportiere), punkt("Zugang", kontoBlatt), punkt("Abmelden", abmelden)));
}

async function exportiere() {
  const { csv } = await ruf(`export?betrieb=${sicht.betrieb}&monat=${woche.monat}`);
  const url = URL.createObjectURL(new Blob(["\ufeff", csv], { type: "text/csv" }));
  h("a", { href: url, download: `stunden-${sicht.betrieb}-${woche.monat}.csv` }).click();
  setTimeout(() => URL.revokeObjectURL(url), 10000);
  zu();
}

async function teamBlatt() {
  const t = await fuersBlatt(`team?betrieb=${sicht.betrieb}`);
  blatt("Team", h("ul", { class: "zeilen" }, t.team.map((m) => h("li", { class: "zeile" },
    h("button", { type: "button", class: "zeile mensch haupttext", onclick: () => menschBlatt(m, t) },
      h("span", { class: "name" }, m.name, Boolean(m.leitung) && z("leitung")),
      h("span", { class: "klein leise" }, m.art ? `${ARTEN[m.art]}, ${m.wochenstunden.toLocaleString("de-DE")} h, ${(m.lohn / 100).toLocaleString("de-DE", { minimumFractionDigits: 2 })} €` : "Leitung")),
    m.zugang !== "da" && m.einladbar && knopf(m.zugang ? "eingeladen" : "einladen", m.zugang ? `${m.name} ist eingeladen, noch einmal einladen` : `${m.name} einladen`, () => einladenBlatt(m))))),
  knopf("plus", "Person hinzufügen", () => menschBlatt({ name: "", art: "minijob", wochenstunden: 10, lohn: t.mindestlohn }, t)));
}

// Der Link gilt für eine einzige Einrichtung. Teilen ist ein eigener Tipp, sonst öffnet das iPhone das Teilen-Menü nicht
async function einladenBlatt(m) {
  const { code, bis } = await ruf("person/einladen", { betrieb: sicht.betrieb, id: m.id });
  const link = `${location.origin}/#e=${code}`;
  blatt(m.name, h("div", { class: "felder" }, feld("link", "Einladungslink", { readonly: true, value: link, onfocus: (e) => e.target.select() }, null, "breit"),
    h("span", { class: "wechsel klein leise" }, z("uhr"), `1 × bis ${kurz(new Date(bis * 1000).toLocaleDateString("sv-SE"))}`),
    knopf("kopieren", "Link kopieren", async (e) => {
      const k = e.currentTarget;
      try { await navigator.clipboard.writeText(link); k.replaceChildren(z("haken")); } catch { melde("Kopieren geht hier nicht"); }
    }, { class: "knopf rechts-aus" }),
    knopf("teilen", `Einladung an ${m.name} schicken`, () => teile(`${m.name}, hier richtest du deinen Zugang zum Schichtplan ein: ${link}`), { class: "knopf haupt" })));
}

function menschBlatt(m, t) {
  const el = {};
  const f = (k, ...rest) => { const x = feld(...rest); el[k] = x.querySelector("input"); return x; };
  const speichern = () => el.art.value === "leitung" ? tu("person/nurleitung", { betrieb: sicht.betrieb, id: m.id ?? null, name: el.name.value }, teamBlatt) : tu("person", { betrieb: sicht.betrieb, id: m.id, name: el.name.value, art: el.art.value, wochenstunden: +el.stunden.value,
    lohn: Math.round(+el.lohn.value * 100), aufschlag: m.aufschlag ?? null, volljaehrig_ab: el.jung.value || null }, teamBlatt);
  el.jung = h("input", { type: "date", "aria-label": "Unter 18 bis, nur bei Minderjährigen", value: m.volljaehrig_ab || "" });
  el.art = h("select", { "aria-label": "Vertragsart" }, Object.entries(m.id && m.art ? ARTEN : { ...ARTEN, leitung: "Nur Leitung" }).map(([k, v]) => h("option", { value: k, selected: k === (m.art || "leitung") }, v)));
  const vertrag = [
    f("stunden", null, "Stunden pro Woche", { type: "number", min: 1, max: 48, step: 0.5, inputmode: "decimal", value: m.wochenstunden ?? 10 }, "h/Woche", "halb"),
    f("lohn", null, "Stundenlohn", { type: "number", min: 1, step: 0.01, inputmode: "decimal", value: ((m.lohn ?? t.mindestlohn) / 100).toFixed(2) }, "€/h", "halb"),
    h("label", { class: "feld breit" }, h("span", { class: "leise" }, "unter 18 bis"), el.jung)];
  const passend = () => vertrag.forEach((x) => { x.hidden = el.art.value === "leitung"; });
  el.art.addEventListener("change", passend);
  passend();
  blatt(m.name || "Neu", [
    h("datalist", { id: "bekannt" }, t.bekannt.map((n) => h("option", { value: n }))),
    h("div", { class: "felder" },
      f("name", "person", "Name", { value: m.name, maxlength: 40, list: m.id ? false : "bekannt", autocomplete: "off" }, null, "breit"),
      h("label", { class: "feld halb" }, el.art),
      vertrag,
      knopf("haken", "Speichern", speichern, { class: "knopf haupt rechts-aus" })),
  ], m.zugang === "da" && m.einladbar && knopf("neu", `${m.name} neu einladen, danach gilt der alte Zugang nicht mehr`, () => einladenBlatt(m)),
  m.id && m.art && !m.ich && knopf("leitung", `Leitet ${ich.leitet.find((b) => b.id === sicht.betrieb).name}`, () => tu("person/leitung", { betrieb: sicht.betrieb, id: m.id, an: !m.leitung }, async () => {
    const neu = await fuersBlatt(`team?betrieb=${sicht.betrieb}`);
    menschBlatt(neu.team.find((x) => x.id === m.id), neu);
  }), { "aria-pressed": Boolean(m.leitung) }),
  m.id && !m.ich && knopf("muell", `${m.name} aus dem Team nehmen`, () => tu("person/entfernen", { betrieb: sicht.betrieb, id: m.id }, teamBlatt)));
}

async function vorlagenBlatt() {
  const liste = await fuersBlatt(`vorlagen?betrieb=${sicht.betrieb}`);
  const zeile = (v) => {
    const speichere = (neu) => tu("vorlage", { betrieb: sicht.betrieb, ...v, pause: null, ...neu }, vorlagenBlatt);
    const zeit = (name, k) => feld(null, name, { type: "time", step: 900, value: feldzeit(v[k]), ...getippt((wert) => speichere({ bis: v.bis % 1440, [k]: minuten(wert) })) });
    return h("li", { class: "vorlage" }, h("div", { class: "felder" },
      feld(null, "Name der Schicht", { value: v.name, maxlength: 40, onchange: (e) => speichere({ name: e.target.value }) }, null, "neben"),
      knopf("muell", `${v.name} löschen`, () => tu("vorlage/entfernen", { betrieb: sicht.betrieb, id: v.id }, vorlagenBlatt)), zeit("Beginn", "von"), "–", zeit("Ende", "bis"),
      h("div", { class: "bedarf" }, TAGE.map((t, i) => h("button", { type: "button", class: v.bedarf[i] ? "an" : "", "aria-label": `${t}: ${v.bedarf[i]} Personen`,
        onclick: () => speichere({ bedarf: v.bedarf.map((n, j) => (i === j ? (n + 1) % 5 : n)) }) }, h("span", { class: "klein leise" }, t), h("b", {}, String(v.bedarf[i])))))));
  };
  blatt("Schichten je Woche", h("ul", { class: "zeilen" }, liste.map(zeile)),
    knopf("plus", "Neue Schicht", () => tu("vorlage", { betrieb: sicht.betrieb, name: "Schicht", von: 540, bis: 900, bedarf: [0, 0, 0, 0, 0, 0, 0] }, vorlagenBlatt)));
}

// --- Monat: eigene Tage und Schichten -------------------------------------------------------------------------

async function personBlatt(id, monat) {
  gewaehlt = null;
  const zeichneHier = async () => {
    const m = await fuersBlatt(`mein?person=${id}&monat=${monat}`);
    blatt(`${m.name}, ${monatsname(monat)}`, monatsraster(m, async (eintraege) => {
      try { await ruf("verfuegbar", { person: id, eintraege }); } catch { /* gemeldet */ }
      await zeichneHier().catch(() => {}); // schon geschlossen: dann nur die Woche dahinter
      await zeichne();
    }));
  };
  await zeichneHier();
}

function monatsraster(m, speichere) {
  const erster = `${m.monat}-01`;
  const anzahl = new Date(Date.UTC(+m.monat.slice(0, 4), +m.monat.slice(5), 0)).getUTCDate();
  const tage = Array.from({ length: anzahl }, (_, i) => plus(erster, i));
  const zellen = new Map();
  const raster = h("div", { class: `monat ${m.darf ? "darf" : ""}`, role: "group", "aria-label": monatsname(m.monat) }, TAGE.map((t) => h("span", { class: "kopf", "aria-hidden": "true" }, t)));

  for (const tag of tage) {
    const e = m.eintraege[tag];
    const schichten = m.schichten.filter((s) => s.tag === tag);
    const nicht = e && e[0] === null;
    const zustand = nicht ? "kann nicht" : e ? `kann ${nurzeit(...e)}` : "kann";
    const vorbei = tag < m.heute;
    const el = h(m.darf ? "button" : "div", { type: m.darf && "button", "data-tag": tag, "data-f": `t-${tag}`, disabled: m.darf && vorbei, "aria-pressed": m.darf ? "false" : null,
      role: m.darf ? false : "img", title: `${kurz(tag)}: ${zustand}`, "aria-label": `${kurz(tag)}: ${[zustand, ...schichten.map((s) => `${s.name} ${spanne(s.von, s.bis)}`)].join(", ")}`,
      class: `zelle ${nicht ? "nicht" : ""} ${vorbei ? "vorbei" : ""} ${tag === m.heute ? "heute" : ""}` },
    h("span", { class: "nr" }, String(+tag.slice(8))),
    schichten.length > 0 ? schichten.map((s) => h("em", {}, spanne(s.von, s.bis)))
      : e && !nicht && h("span", { class: "teil", "--links": `${e[0] / 14.4}%`, "--breite": `${(Math.min(1440, e[1]) - e[0]) / 14.4}%` }, h("i")));
    if (tag === erster) el.style.gridColumnStart = wochentag(tag) + 1;
    zellen.set(tag, el);
    raster.append(el);
  }
  if (!m.darf) return raster;

  // Erst markieren, dann entscheiden: Tippen markiert einen Tag, Wischen zur Seite (und dann weiter nach unten) mehrere.
  // Gespeichert wird erst mit einem der drei Felder darunter.
  const auswahl = h("div", { class: "wahl" });
  const tippbar = tage.filter((t) => t >= m.heute);
  const drin = ([a, b]) => tippbar.filter((t) => t >= (a < b ? a : b) && t <= (a < b ? b : a));
  let start = null, bereich = null;
  const zeige = (markiert) => zellen.forEach((el, t) => {
    const an = Boolean(markiert) && drin(markiert).includes(t);
    el.classList.toggle("gewaehlt", an);
    el.setAttribute("aria-pressed", String(an));
  });
  const insBild = () => auswahl.scrollIntoView({ block: "nearest" }); // auf kleinen Handys liegt sie sonst unter dem Rand
  const setze = (wahl) => { gewaehlt = wahl; zeige(wahl); auswahl.replaceChildren(...(wahl ? entscheiden(drin(wahl)) : [])); if (wahl) insBild(); };

  // Die drei Felder sehen aus wie der Tag danach im Monat: frei, teils schraffiert, ganz schraffiert
  const entscheiden = (gemeint) => {
    const e = gemeint.length === 1 ? m.eintraege[gemeint[0]] : null;
    const art = !e ? "" : e[0] === null ? "nicht" : "zeit";
    const fertig = (neu) => { gewaehlt = null; zellen.get(gemeint[0]).focus({ preventScroll: true }); speichere(gemeint.map((tag) => ({ tag, ...neu }))); };
    const zeit = h("div", { class: "felder" });
    const zeigeZeit = ([von, bis]) => {
      const eingabe = (name, wert) => feld(null, name, { type: "time", step: 900, value: feldzeit(wert) });
      const [ab, ende] = [eingabe("Kann ab", von), eingabe("Kann bis", bis)];
      const wert = (x) => minuten(x.querySelector("input").value || "00:00");
      zeit.replaceChildren(h("span", { class: "leise" }, "kann"), ab, "–", ende,
        knopf("haken", "Diese Zeit eintragen", () => {
          const [a, b] = [wert(ab), wert(ende) || 1440]; // 18 bis 2 Uhr geht über Mitternacht, 18 bis 12 Uhr ist vertippt
          if (a === b || (b < a && b > 360)) return melde("Ende liegt vor dem Beginn");
          fertig({ kann: true, von: a, bis: b });
        }, { class: "knopf haupt", "data-f": "w-ok" }));
    };
    const wahl = (k, zeichen, name, tun) => h("button", { type: "button", class: `art ${k}`, title: name, "aria-label": name, "aria-pressed": art === k, "data-f": `w-${k}`,
      onclick: (x) => {
        auswahl.querySelectorAll(".art").forEach((el) => el.setAttribute("aria-pressed", String(el === x.currentTarget)));
        tun();
      } }, z(zeichen), k === "zeit" && h("span", { class: "teil", "--links": "60%", "--breite": "40%" }, h("i")));
    if (art === "zeit") zeigeZeit(e);
    return [h("div", { class: "entscheiden" },
      h("div", { class: "haupttext" }, h("b", {}, gemeint.length === 1 ? kurz(gemeint[0]) : `${kurz(gemeint[0])} – ${kurz(gemeint.at(-1))}`),
        art && h("div", { class: "klein leise" }, art === "nicht" ? "kann nicht" : `kann ${nurzeit(...e)}`)),
      h("div", { class: "gruppe", role: "group", "aria-label": "Verfügbarkeit" }, wahl("kann", "haken", "Kann", () => fertig({ kann: true })),
        wahl("zeit", "uhr", "Kann nur zu einer Zeit", () => { zeigeZeit(art === "zeit" ? e : [960, 1440]); insBild(); }), wahl("nicht", "sperre", "Kann nicht", () => fertig({ kann: false })))), zeit];
  };

  raster.addEventListener("pointerdown", (e) => {
    const t = e.target.closest(".zelle")?.dataset.tag;
    if (!t || t < m.heute || e.button) return;
    start = t;
    bereich = [t, t];
    raster.setPointerCapture(e.pointerId);
    zeige(bereich);
  });
  raster.addEventListener("pointermove", (e) => {
    const t = start && document.elementFromPoint(e.clientX, e.clientY)?.closest(".zelle")?.dataset.tag;
    if (t && t !== bereich[1]) { bereich = [start, t]; zeige(bereich); }
  });
  const nochmal = (t) => gewaehlt?.[0] === t && gewaehlt[1] === t; // derselbe Tag noch einmal: Markierung weg
  raster.addEventListener("pointerup", () => {
    if (!start) return;
    start = null;
    setze(bereich[0] === bereich[1] && nochmal(bereich[0]) ? null : drin(bereich).length ? bereich : null);
  });
  raster.addEventListener("pointercancel", () => { start = null; zeige(gewaehlt); }); // Der Browser scrollt: nichts ändern
  raster.addEventListener("keydown", (e) => {
    const t = e.target.dataset.tag;
    if (t && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); setze(nochmal(t) ? null : [t, t]); }
  });
  setze(gewaehlt?.[0].startsWith(m.monat) ? gewaehlt : null);
  return [raster, auswahl];
}

async function zeichneMein() {
  const m = await lade(sicht.monat ? `mein?monat=${sicht.monat}` : "mein");
  sicht.monat = m.monat;
  const stelle = m.monate.indexOf(m.monat);
  const blaettern = (n) => { sicht.monat = m.monate[n]; gewaehlt = null; zeichne(); };
  const f = m.fenster;
  const schloss = f.zustand === "offen" ? `Eintragen bis ${kurz(f.schliesst.slice(0, 10))}` : f.zustand === "bald" ? `Eintragen ab ${kurz(f.oeffnet.slice(0, 10))}` : `Eintragen bis ${kurz(f.schliesst.slice(0, 10))}, beendet`;

  const kopf = h("header", {}, h("div", { class: "leiste schmal" },
    h("span", { class: "leise" }, m.name),
    h("div", { class: "gruppe rechts" }, ich.leitet.length > 0 && knopf("woche", "Zur Planung", () => { sicht.art = "woche"; merke(); zeichne(); }),
      knopf("kalender", "In meinen Kalender", kalenderAbo, { "data-f": "abo" }),
      knopf("mehr", "Mehr", () => blatt(m.name, h("div", { class: "menue" }, h("button", { type: "button", onclick: kontoBlatt }, "Zugang"), h("button", { type: "button", onclick: abmelden }, "Abmelden"))),
        { "data-f": "mehr", "aria-haspopup": "dialog" })),
    h("div", { class: "blaettern" }, knopf("links", "Monat davor", () => blaettern(stelle - 1), { disabled: stelle < 1, "data-f": "davor" }),
      h("div", { class: "titel" }, h("h1", {}, monatsname(m.monat))), knopf("rechts", "Monat danach", () => blaettern(stelle + 1), { disabled: stelle < 0 || stelle > 2, "data-f": "danach" }))));

  const anfragen = m.anfragen.map((a) => h("li", { class: "zeile" },
    wege(a, a.von, "du"),
    knopf("kreuz", "Absagen", () => tu("tausch", { id: a.id, aktion: "absagen" })), knopf("haken", a.g_tag ? "Tauschen" : "Übernehmen", () => tu("tausch", { id: a.id, aktion: "zusagen" }), { class: "knopf haupt" })));

  const liste = m.kommende.map((s) => h("li", { class: "zeile" }, h("span", { class: "datum" }, kurz(s.tag)),
    h("div", { class: "haupttext" }, h("b", {}, spanne(s.von, s.bis)), h("div", { class: "klein leise" }, `${s.name}, ${s.betrieb}`),
      s.tausch && h("div", { class: "wechsel klein" }, z(s.tausch.gegen ? "tausch" : "pfeil"),
        h("span", { class: "mit" }, h("span", {}, s.tausch.mit), s.tausch.gegen && h("span", { class: "leise" }, `${kurz(s.tausch.gegen[0])} ${spanne(...s.tausch.gegen.slice(1))}`)), s.tausch.zustand === "zugesagt" && z("haken"), z("uhr"))), // zugesagt wartet noch auf die Leitung
    s.neu && h("span", { class: "punkt", role: "img", "aria-label": "neu", title: "neu" }),
    !s.begonnen && (!s.tausch ? knopf("tausch", `${kurz(s.tag)} tauschen oder abgeben`, () => tauschBlatt(s), { "data-f": `k-${s.id}` })
      : s.tausch.von_mir && [s.tausch.zustand === "angefragt" && knopf("teilen", `${s.tausch.mit} Bescheid geben`, () => teile(bitte(s)), { "data-f": `b-${s.id}` }),
        knopf("kreuz", "Anfrage zurückziehen", () => tu("tausch", { id: s.tausch.id, aktion: "zurueckziehen" }), { "data-f": `k-${s.id}` })])));

  zeige(kopf, h("main", { class: "schmal" }, anfragen.length > 0 && h("ul", { class: "zeilen bitten" }, anfragen),
    h("p", { class: "wechsel klein leise", title: schloss }, z(f.zustand === "offen" ? "schloss-offen" : f.zustand === "bald" ? "uhr" : "schloss"),
      f.zustand === "bald" ? `ab ${kurz(f.oeffnet.slice(0, 10))}` : `bis ${kurz(f.schliesst.slice(0, 10))}`),
    monatsraster(m, async (eintraege) => { try { await ruf("verfuegbar", { eintraege }); } catch { /* gemeldet */ } await zeichne(); }), h("ul", { class: "zeilen" }, liste)));
}

// Die App kann niemanden benachrichtigen, darum schickt man die Bitte selbst
function bitte(s) {
  const [meine, g] = [`${kurz(s.tag)} ${spanne(s.von, s.bis)}`, s.tausch.gegen];
  return `${s.tausch.mit}, ${g ? `tauschst du? Meine Schicht ${meine} gegen deine ${kurz(g[0])} ${spanne(...g.slice(1))}` : `kannst du meine Schicht ${meine} übernehmen`}? ${location.origin}`;
}

// Name mit Pfeil: übernimmt die Schicht. Darunter die Schichten, die man dafür bekommen könnte, die nächsten zuerst
const GEGEN_ZUERST = 4;
async function tauschBlatt(s) {
  const kollegen = await fuersBlatt(`kollegen?schicht=${s.id}`);
  const frage = (an, gegen) => tu("tausch/neu", { schicht: s.id, an, gegen }, zu);
  const gegen = (k) => {
    const felder = h("div", { class: "gegen" });
    const fuelle = (anzahl) => felder.replaceChildren(...k.schichten.slice(0, anzahl).sort((a, b) => a.tag.localeCompare(b.tag) || a.von - b.von).map((g) => {
      const text = `${kurz(g.tag)} ${spanne(g.von, g.bis)}`;
      return h("button", { type: "button", title: `Gegen ${text} von ${k.name} tauschen`, "aria-label": `Gegen ${text} ${g.name} von ${k.name} tauschen`, onclick: () => frage(k.id, g.id) }, z("tausch"), h("span", {}, text));
    }), ...(k.schichten.length > anzahl ? [h("button", { type: "button", class: "mehr", "aria-label": `${k.schichten.length - anzahl} weitere Schichten von ${k.name}`, onclick: () => { fuelle(k.schichten.length); felder.children[anzahl].focus(); } }, `+${k.schichten.length - anzahl}`)] : []));
    fuelle(k.schichten.length > GEGEN_ZUERST + 1 ? GEGEN_ZUERST : k.schichten.length);
    return felder;
  };
  blatt(`${kurz(s.tag)} ${spanne(s.von, s.bis)}`, kollegen.length === 0 ? h("p", { class: "leise felder" }, "Gerade kann niemand übernehmen") : h("ul", { class: "zeilen" }, kollegen.map((k) =>
    h("li", { class: "kollege" }, k.kann ? h("button", { type: "button", class: "zeile mensch", title: `${k.name} übernimmt`, "aria-label": `${k.name} übernimmt`, onclick: () => frage(k.id, null) }, h("span", { class: "name" }, k.name), z("pfeil"))
      : h("div", { class: "zeile mensch" }, h("span", { class: "name" }, k.name)), k.schichten.length > 0 && gegen(k)))));
}

function kalenderAbo() {
  const ziel = `${location.host}/kalender/${ich.kalender}.ics`;
  // Android kennt webcal nicht, dort übernimmt der Google Kalender das Abo
  if (/Android/i.test(navigator.userAgent)) window.open(`https://calendar.google.com/calendar/r?cid=${encodeURIComponent(`webcal://${ziel}`)}`, "_blank", "noopener");
  else location.href = `webcal://${ziel}`;
}

// --- Anmeldung ------------------------------------------------------------------------------------------------
// Einmal einrichten mit dem Einladungslink, danach mit Passkey (Face ID, Fingerabdruck) oder Nutzername und Passwort

const ausText = (text) => Uint8Array.from(atob(text.replaceAll("-", "+").replaceAll("_", "/")), (c) => c.charCodeAt(0));
const alsText = (puffer) => btoa(String.fromCharCode(...new Uint8Array(puffer))).replaceAll("+", "-").replaceAll("/", "_").replaceAll("=", "");
const PASSKEY = Boolean(window.PublicKeyCredential && navigator.credentials);
const GESICHT = /iPhone|iPad/.test(navigator.userAgent) ? "gesicht" : "finger"; // was das Gerät gleich vermutlich sehen will

// Fragen liegen schon bereit, wenn getippt wird: Safari zeigt Face ID nur direkt nach dem Tippen. Nach 4 Minuten kommt eine neue
function bereit(hole, da) {
  let frage = da && { am: Date.now(), wert: da };
  const frisch = async () => { frage = { am: Date.now(), wert: await hole() }; return frage.wert; };
  if (!frage) frisch().catch(() => {});
  return async () => (frage && Date.now() - frage.am < 240000 ? frage.wert : frisch());
}

// Abgebrochen ist kein Fehler, dann passiert einfach nichts
async function geraet(tun) {
  try { return await tun(); } catch (e) {
    if (e.name === "InvalidStateError") melde("Passkey ist schon eingerichtet");
    else if (e.name !== "NotAllowedError" && e.name !== "AbortError") { melde("Passkey geht hier nicht"); }
    return null;
  }
}

const passkeyNeu = (f) => geraet(async () => {
  const k = await navigator.credentials.create({ publicKey: {
    rp: { id: f.rp, name: "Schichtplan" }, user: { id: ausText(f.handle), name: f.anzeige, displayName: f.anzeige }, challenge: ausText(f.frage),
    pubKeyCredParams: [-7, -257].map((alg) => ({ type: "public-key", alg })), excludeCredentials: f.vorhanden.map((id) => ({ type: "public-key", id: ausText(id) })),
    authenticatorSelection: { residentKey: "required", requireResidentKey: true, userVerification: "required" }, attestation: "none", timeout: 120000 } });
  return { id: alsText(k.rawId), schluessel: alsText(k.response.getPublicKey()), daten: alsText(k.response.getAuthenticatorData()), client: alsText(k.response.clientDataJSON) };
});

const passkeyHolen = (f) => geraet(async () => {
  const k = await navigator.credentials.get({ publicKey: { challenge: ausText(f.frage), rpId: f.rp, userVerification: "required", timeout: 120000 } });
  return { id: alsText(k.rawId), daten: alsText(k.response.authenticatorData), client: alsText(k.response.clientDataJSON), signatur: alsText(k.response.signature) };
});

// Großes Gesicht oder Finger, darunter Nutzername und Passwort. Für neue Passwörter füllt sich der Strich bis zur Mindestlänge
function zugangsfelder({ nutzer = "", neu, hat = {}, name, mitPasskey, mitPasswort }) {
  let laeuft = false;
  const einmal = (tun) => async () => {
    if (laeuft) return;
    laeuft = true;
    try { await tun(); } catch (e) { if (e instanceof TypeError) throw e; } finally { laeuft = false; }
  };
  const wort = h("input", { type: "password", name: "password", "aria-label": "Passwort", placeholder: hat.passwort ? "••••••••••" : neu ? "Neues Passwort" : "Passwort", autocomplete: neu ? "new-password" : "current-password", required: true, minlength: neu ? 10 : false, maxlength: 200 });
  const auge = knopf("auge", "Passwort zeigen", () => {
    const offen = wort.type === "password";
    wort.type = offen ? "text" : "password";
    auge.setAttribute("aria-pressed", String(offen));
    auge.replaceChildren(z(offen ? "auge-aus" : "auge"));
  }, { "aria-pressed": "false" });
  const strich = neu && h("span", { class: "balken", "--voll": "0%" }, h("i"));
  if (strich) wort.addEventListener("input", () => strich.style.setProperty("--voll", `${Math.min(100, wort.value.length * 10)}%`));
  const nutzerfeld = h("input", { name: "username", "aria-label": "Nutzername", placeholder: "Nutzername", value: nutzer, autocomplete: "username", autocapitalize: "none", autocorrect: "off", spellcheck: "false", required: true, minlength: 3, maxlength: 60 });
  return [
    PASSKEY && mitPasskey && h("button", { type: "button", class: `gesicht ${hat.passkey ? "da" : ""}`, title: name, "aria-label": name, "data-f": "gesicht", onclick: einmal(mitPasskey) }, z(GESICHT), hat.passkey && h("span", { class: "marke" }, z("haken"))),
    h("form", { class: "zugang", onsubmit: (e) => { e.preventDefault(); einmal(() => mitPasswort({ name: nutzerfeld.value, passwort: wort.value }))(); } },
      h("label", { class: "feld breit" }, z("person"), nutzerfeld), h("div", { class: "feld breit wort" }, z("schloss"), wort, auge, strich),
      h("button", { class: "knopf", title: neu ? "Mit Passwort einrichten" : "Anmelden", "aria-label": neu ? "Mit Passwort einrichten" : "Anmelden", "data-f": "passwort" }, z("haken"))),
  ];
}

function anmeldefelder(fertig) {
  const frage = bereit(() => ruf("anmelden/frage", {}));
  return zugangsfelder({
    name: "Anmelden mit Gesicht, Fingerabdruck oder Passkey",
    mitPasskey: async () => {
      const f = await frage(), antwort = await passkeyHolen(f);
      if (!antwort) return;
      try { await ruf("anmelden/passkey", antwort); } catch (e) {
        // Den Passkey gibt es hier nicht mehr: Das Gerät soll ihn auch nicht mehr anbieten
        if (e.message === "Passkey unbekannt") PublicKeyCredential.signalUnknownCredential?.({ rpId: f.rp, credentialId: antwort.id }).catch(() => {});
        throw e;
      }
      await fertig();
    },
    mitPasswort: async (d) => { await ruf("anmelden/passwort", d); await fertig(); },
  });
}

function anmeldeseite() {
  if ($("blatt").open) zu();
  ich = null;
  document.title = "Schichtplan";
  if (!document.querySelector("#app .tuer")) zeige(h("main", { class: "tuer" }, h("h1", {}, "Schichtplan"), anmeldefelder(start)));
}

async function einrichten(code) {
  let e;
  try { e = await ruf("einladung", { code }); } catch (f) {
    if (f.message !== "Verbindung") { history.replaceState(null, "", "/"); start(); }
    return;
  }
  const frage = bereit(() => ruf("einladung", { code }), e);
  const fertig = () => { history.replaceState(null, "", "/"); return start(); };
  document.title = "Schichtplan";
  zeige(h("main", { class: "tuer" }, h("div", {}, h("h1", {}, e.name), h("p", { class: "leise" }, e.betriebe.join(" und "))), zugangsfelder({
    nutzer: e.nutzer, neu: true, name: "Einrichten mit Gesicht, Fingerabdruck oder Passkey",
    mitPasskey: async () => { const p = await passkeyNeu(await frage()); if (p) { await ruf("einladung/passkey", { code, ...p }); await fertig(); } },
    mitPasswort: async (d) => { await ruf("einladung/passwort", { code, ...d }); await fertig(); },
  })));
}

// Eigener Zugang: Passkey dazu, Passwort setzen oder ändern. Liegt die Anmeldung länger zurück, erst noch einmal anmelden
async function kontoBlatt() {
  const k = await ruf("konto", {});
  if (!k.frisch) return blatt("Zugang", h("div", { class: "tuer klein-tuer" }, anmeldefelder(async () => { ich = await ruf("ich"); await kontoBlatt(); zeichne(); })));
  const frage = bereit(() => ruf("konto", {}), k);
  return blatt("Zugang", h("div", { class: "tuer klein-tuer" }, zugangsfelder({
    nutzer: k.nutzer, neu: true, hat: { passkey: k.passkeys > 0, passwort: k.passwort }, name: k.passkeys ? "Eingerichtet, noch einen Passkey hinzufügen" : "Gesicht, Fingerabdruck oder Passkey einrichten",
    mitPasskey: async () => { const p = await passkeyNeu(await frage()); if (p) { await ruf("konto/passkey", p); await kontoBlatt(); } },
    mitPasswort: async (d) => { await ruf("konto/passwort", d); zu(); },
  })));
}

async function abmelden() {
  try { await ruf("abmelden", {}); } catch { return; }
  anmeldeseite();
}

// --- Start ----------------------------------------------------------------------------------------------------

const speicher = { lies: (k) => { try { return localStorage.getItem(k); } catch { return null; } }, setze: (k, v) => { try { localStorage.setItem(k, v); } catch { /* privates Fenster */ } } };
const merke = () => { speicher.setze("betrieb", sicht.betrieb); speicher.setze("art", sicht.art); };

let gezeigt = null; // die Ansicht, die wirklich dasteht. Scheitert das Laden, gilt sie weiter
async function zeichne() {
  if (zug) return; // nach dem Loslassen wird neu gezeichnet
  try {
    await (sicht.art === "woche" ? zeichneWoche() : sicht.art === "monat" ? zeichneMonat() : zeichneMein());
    gezeigt = { ...sicht };
  } catch (e) {
    if (gezeigt && e.message !== "Überholt") Object.assign(sicht, gezeigt);
    if (e instanceof TypeError || e instanceof ReferenceError) { melde("Anzeige fehlgeschlagen"); throw e; }
  }
}

async function start() {
  if (location.hash.startsWith("#e=")) return einrichten(location.hash.slice(3));
  try { ich = await ruf("ich"); } catch { return; }
  document.title = `Schichtplan ${ich.name}`;
  const heute = (await ruf("mein")).heute;
  const gemerkt = speicher.lies("betrieb");
  gezeigt = null;
  sicht = { art: ich.leitet.length > 0 ? "woche" : "mein", betrieb: ich.leitet.some((b) => b.id === gemerkt) ? gemerkt : ich.leitet[0]?.id, montag: montagVon(heute), monat: null, planmonat: heute.slice(0, 7) };
  await zeichne();
  ruf("gesehen", {}).catch(() => {});
}

addEventListener("hashchange", start);
document.addEventListener("visibilitychange", () => { if (!document.hidden && ich && !$("blatt").open && !gewaehlt) zeichne(); });
start();
