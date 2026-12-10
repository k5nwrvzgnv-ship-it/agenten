// Stift-Strich aus labeln.js in Node (Jan 02.12.2026, iPad mit Pencil): löst dp und strichForm aus der echten Datei
// und prüft erfundene Striche (Kreis, Kreis mit Lücke und mit Überstand, Gerade, Zickzack, Halbkreis, Tupfer).
// Aufruf: node labeln_stift.mjs <seiten-ordner>. Ausgabe JSON {prüfung: true/false}, tests/test_labeln_js.py wertet aus.
import vm from 'node:vm';
import {readFileSync} from 'node:fs';
const quelle = readFileSync(process.argv[2] + '/labeln.js', 'utf8');
function funktion(name) {
  const start = quelle.indexOf('function ' + name + '(');
  if (start < 0) throw new Error(name + ' fehlt in labeln.js');
  let tiefe = 0;
  for (let i = quelle.indexOf('{', start); i < quelle.length; i++) {
    if (quelle[i] == '{') tiefe++;
    else if (quelle[i] == '}' && --tiefe == 0) return quelle.slice(start, i + 1);
  }
  throw new Error(name + ' nicht geschlossen');
}
const ctx = vm.createContext({});
vm.runInContext(['dp', 'strichForm', 'naheStelle'].map(funktion).join('\n'), ctx);
const {dp, strichForm, naheStelle} = ctx;
const px = 0.5;                                          // mm je Bildschirmpunkt
const bogen = (cx, cy, r, von, bis, n) => [...Array(n + 1)].map((_, i) => {
  const w = von + (bis - von) * i / n; return [cx + r * Math.cos(w), cy + r * Math.sin(w)] });
const wackel = p => p.map(([x, y], i) => [x + 0.2 * Math.sin(i * 1.7), y + 0.2 * Math.cos(i * 2.3)]);
const nahKreis = (p, cx, cy, r, t) => p.every(([x, y]) => Math.abs(Math.hypot(x - cx, y - cy) - r) < t);
const erg = {};
const ring = strichForm(wackel(bogen(100, 100, 40, 0, 2 * Math.PI, 200)), px);
erg.kreis_umriss = ring.art == 'umriss' && ring.p.length >= 8 && ring.p.length < 80 && nahKreis(ring.p, 100, 100, 40, 1.5);
const luecke = strichForm(bogen(100, 100, 40, 0, 2 * Math.PI - 0.3, 150), px);     // 12 mm = 24 Punkte offen
erg.kreis_mit_luecke_umriss = luecke.art == 'umriss';
const ueber = strichForm(bogen(100, 100, 40, 0, 2 * Math.PI + 1.2, 240), px);       // gut ein Sechstel zu weit
const w = ueber.p.map(([x, y]) => Math.atan2(y - 100, x - 100));      // Umlauf über alle Stücke: einmal, nicht 1,2-mal
const umlauf = w.slice(1).reduce((s, x, i) => s + Math.abs(((x - w[i] + 3 * Math.PI) % (2 * Math.PI)) - Math.PI), 0);
erg.ueberstand_abgeschnitten = ueber.art == 'umriss' && nahKreis(ueber.p, 100, 100, 40, 1.5) && umlauf < 2 * Math.PI;
const gerade = strichForm(wackel([...Array(100)].map((_, i) => [10 + i, 20 + 0.5 * i])), px);
erg.gerade_linie_zwei_punkte = gerade.art == 'linie' && gerade.p.length == 2;
const zz = [[0, 0], [30, 20], [60, 0], [90, 20]].flatMap((a, i, l) => i ? [...Array(30)].map((_, k) =>
  [l[i - 1][0] + (a[0] - l[i - 1][0]) * (k + 1) / 30, l[i - 1][1] + (a[1] - l[i - 1][1]) * (k + 1) / 30]) : [a]);
const zick = strichForm(zz, px);
erg.zickzack_ecken_bleiben = zick.art == 'linie' && zick.p.length == 4 &&
  zick.p.every((q, i) => Math.hypot(q[0] - [0, 30, 60, 90][i], q[1] - [0, 20, 0, 20][i]) < 1e-6);
erg.halbkreis_linie = strichForm(bogen(100, 100, 40, 0, Math.PI, 100), px).art == 'linie';
erg.tupfer_nichts = strichForm([[5, 5], [6, 5], [7, 6]], px).art == null && strichForm([[5, 5]], px).art == null;
erg.dp_endpunkte = JSON.stringify(dp([[0, 0], [1, 0.01], [2, 0]], 0.1)) == '[[0,0],[2,0]]';
// Mittelpunkt am Riss (Jan 03.12.2026): neuer Punkt kommt ins nächste gerade Stück, hinter dem Ende keiner
const riss = [[0, 0], [100, 0], [100, 100]];
const n1 = naheStelle(riss, [50, 3]), n2 = naheStelle(riss, [97, 60]), n3 = naheStelle(riss, [104, 130]);
erg.mittelpunkt_stueck = n1.j == 1 && Math.abs(n1.d - 3) < 1e-9 && n2.j == 2 && Math.abs(n2.d - 3) < 1e-9 &&
  n3.j == -1 && naheStelle(riss, [103, -2]).j > 0 && naheStelle([[1, 1]], [0, 0]).j == -1;
// Punkt am Umriss einer Fläche (Jan 04.12.2026): auch das schließende Stück zählt, kein Ende
const q = [[0, 0], [100, 0], [100, 100], [0, 100]];
const r1 = naheStelle(q, [-3, 50], true), r2 = naheStelle(q, [50, 2], true);
erg.umriss_ring = r1.j == 4 && Math.abs(r1.d - 3) < 1e-9 && r2.j == 1 && naheStelle(q, [-3, 50]).j == -1;
console.log(JSON.stringify(erg));
