// Prüft den Dauerspeicher in labeln.js (Jan 02.12.2026, Tempo): lädt die echten Seitenskripte in Node mit einer
// DOM-Attrappe und erfundenen Daten. Aufruf: node labeln_zwischenspeicher.mjs <seiten-ordner>. Ausgabe: JSON mit
// den Prüfungen, Ende mit Code 0. tests/test_labeln_js.py wertet aus.
import vm from 'node:vm';
import {readFileSync} from 'node:fs';
const SEITE = process.argv[2];
const KLASSEN = {gruppen: ['Ast', 'Riss'], ich: 'jan', zahl: {}, klassen: [
  {id: 0, schluessel: 'live_knot', name: 'Ast', gruppe: 'Ast', muster: '', farbe: null, aktiv: true},
  {id: 4, schluessel: 'crack', name: 'Riss', gruppe: 'Riss', muster: '', farbe: null, aktiv: true}]};
const kreis = (cx, cy, r, n) => [...Array(n)].map((_, i) => [cx + r * Math.cos(2 * Math.PI * i / n), cy + r * Math.sin(2 * Math.PI * i / n)]);
const BILDER = ['B900_S1_001', 'B900_S1_002'].map((name, j) => ({name, balken: 'B900', seite: '1', nr: j, titel: 'B900 Seite 1, ' + (j + 1),
  laengs_mm: 300, name_b: '', frei: false, mm_je_px: null, zeit: null, bsh: false, lamelle_mm: null, fugen_winkel: null,
  objekte: [{k: 0, ok: false, c: 0.8, p: kreis(0.3, 0.5, 0.1, 40)}, {k: 0, ok: true, c: null, p: kreis(0.7, 0.4, 0.05, 12)},
    {k: 4, ok: true, c: 0.7, l: [[0.1, 0.1], [0.4, 0.2], [0.8, 0.15]], w: 0.004}]}));
function el() {
  const st = {dataset: {}, style: {setProperty() {}, removeProperty() {}}, attrs: {}};
  return new Proxy(function () {}, {
    get(t, k) {
      if (k in st) return st[k];
      switch (k) {
        case 'getBoundingClientRect': return () => ({width: 1000, height: 700, left: 0, top: 0, right: 1000, bottom: 700});
        case 'getAttribute': return a => st.attrs[a] ?? null;
        case 'setAttribute': return (a, v) => { st.attrs[a] = String(v) };
        case 'classList': return {toggle() {}, add() {}, remove() {}, contains: () => false};
        case 'querySelectorAll': return () => [];
        case 'getContext': return () => ({measureText: t => ({width: String(t).length * 7}), set font(v) {}, set fillStyle(v) {}, get fillStyle() { return '#000000' }});
        case 'getScreenCTM': return () => ({a: 1, inverse: () => ({})});
        case 'matches': case 'contains': return () => false;
        case 'closest': return () => null;
        case 'offsetWidth': case 'offsetHeight': case 'scrollTop': return 0;
        case 'hidden': case 'disabled': case 'open': return false;
        case 'value': case 'textContent': case 'title': case 'innerHTML': return '';
        case Symbol.toPrimitive: return () => '';
        case 'then': return undefined;
        default: return () => el();
      }
    },
    set(t, k, v) { st[k] = v; return true },
    apply() { return el() },
  });
}
const els = {}, ls = new Map(), takte = [];
const k = {
  console, performance, queueMicrotask, URLSearchParams, structuredClone,
  setTimeout: (f, t) => t > 1000 ? 0 : setTimeout(f, t), clearTimeout, setInterval: f => { takte.push(f); return 0 }, clearInterval() {},
  requestAnimationFrame: f => setTimeout(() => f(0), 0), cancelAnimationFrame() {},
  location: {search: ''}, navigator: {userAgent: 'node', platform: 'Linux'},
  localStorage: {get length() { return ls.size }, key: i => [...ls.keys()][i] ?? null, getItem: x => ls.has(x) ? ls.get(x) : null, setItem: (x, v) => ls.set(x, String(v)), removeItem: x => ls.delete(x)},
  matchMedia: () => ({matches: false, addEventListener() {}}), getComputedStyle: () => ({getPropertyValue: () => 'x'}),
  addEventListener() {}, dispatchEvent() {}, CustomEvent: class {}, ResizeObserver: class { observe() {} },
  DOMPoint: class { matrixTransform() { return this } }, CSS: {escape: s => s}, innerWidth: 1440, innerHeight: 900,
  Image: class { set src(v) { this.naturalWidth = 3000; this.naturalHeight = 1000; setTimeout(() => this.onload(), 0) } },
  fetch: async u => ({ok: true, status: 200, json: async () => structuredClone(u.startsWith('/api/bilder') ? BILDER : u.startsWith('/api/klassen') ? KLASSEN : {vorschlag: null})}),
};
k.window = k;
k.document = {getElementById: i => els[i] ||= el(), querySelector: () => el(), querySelectorAll: () => [], createElement: () => el(),
  documentElement: el(), body: el(), head: el(), hidden: false, activeElement: null, addEventListener() {},
  fonts: {status: 'loaded', addEventListener() {}}};
vm.createContext(k);
for (const f of ['labeln-optik.js', 'vorlabeln.js', 'massstab.js', 'labeln.js']) vm.runInContext(readFileSync(SEITE + '/' + f, 'utf8'), k, {filename: f});
const ev = c => vm.runInContext(c, k), aufgabe = () => new Promise(r => setTimeout(r, 0));
for (let i = 0; i < 200 && !ev('typeof id!="undefined"&&id&&B[id].qmm'); i++) await new Promise(r => setTimeout(r, 10));
const erg = {};
// je Objekt: gemerkt == frisch gerechnet (Form, Maß, Mitte, Pfad)
const frisch = `JSON.stringify(S().o.map(x=>{const p=formRoh(x);return[p,massRoh(p).w,[p.reduce((s,a)=>s+a[0],0)/p.length,p.reduce((s,a)=>s+a[1],0)/p.length],pfadRoh(p,x.e)]}))`;
const gemerkt = `JSON.stringify(S().o.map(x=>{const p=form(x);return[p,mass(p).w,mitte(p),pfad(p,x.e)]}))`;
ev(gemerkt); await aufgabe();
erg.anfang = ev(gemerkt) == ev(frisch);
// Änderungen an Ort und Stelle in einer späteren Aufgabe: Linienpunkt, Umrisspunkt, Ecke, Größe, Breite
await aufgabe(); ev(`S().o[2].l[1]=[S().o[2].l[1][0]+5,S().o[2].l[1][1]+3]`); await aufgabe();
erg.linie = ev(gemerkt) == ev(frisch);
await aufgabe(); ev(`{const o=S().o[0];backe(o);o.b[3]=[o.b[3][0]+2,o.b[3][1]-1];o.b.splice(7,1)}`); await aufgabe();
erg.umriss = ev(gemerkt) == ev(frisch);
await aufgabe(); ev(`S().o[1].e=[0,3];S().o[1].r=1.2;S().o[2].w=3`); await aufgabe();
erg.merkmale = ev(gemerkt) == ev(frisch);
await aufgabe(); ev(`S().o[1].e.push(5)`); await aufgabe();
erg.ecke_dazu = ev(gemerkt) == ev(frisch);
// Pfad: Zahlen höchstens drei Nachkommastellen, Abweichung zur ungerundeten Rechnung unter 0,0006 mm
erg.pfad_kurz = ev(`(()=>{const d=pfad(form(S().o[0]),S().o[0].e);return !/\\.\\d{4}/.test(d)})()`);
erg.pfad_nah = ev(`(()=>{const p=form(S().o[0]),d=pfad(p,null).match(/-?\\d+(\\.\\d+)?/g).map(Number).slice(-2);const q=p[0];return Math.abs(d[0]-q[0])<6e-4&&Math.abs(d[1]-q[1])<6e-4})()`);
// Entwurf: ohne Änderung kein neuer Text, nach Änderung schon
ev(`st[id].dreck=true;merk()`); takte.forEach(f => f());
const t1 = ev(`localStorage.getItem(EW+id)`);
ev(`ewText[id]=null;localStorage.removeItem(EW+id)`); takte.forEach(f => f());
erg.entwurf_ruht = ev(`localStorage.getItem(EW+id)`) === null;
ev(`S().o[1].ok=false;bildZ()`); takte.forEach(f => f());
const t2 = ev(`localStorage.getItem(EW+id)`);
erg.entwurf_nach_aenderung = !!t1 && !!t2 && t1 != t2;
// Schildbreite: gemerkt je Schrift und Text
erg.breite = ev(`breiteT('600 13px x','A.01')`) === 28 && ev(`BREITE.has('600 13px x|A.01')`);
console.log(JSON.stringify(erg));
process.exit(0);
