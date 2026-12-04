// Kleinster Durchmesser aus labeln.js in Node (Jan 04.12.2026, Messlinie ragte bei Abplatzungen über den Umriss):
// massRoh und huelle aus der echten Datei, geprüft an Rechteck, schräger Ellipse, L-Form, Abplatzung und Hantel.
// Aufruf: node labeln_mass.mjs <seiten-ordner>. Ausgabe JSON {prüfung: true/false}, tests/test_labeln_js.py wertet aus.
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
vm.runInContext(['massRoh', 'huelle'].map(funktion).join('\n'), ctx);
const {massRoh, huelle} = ctx;
const dKante = (q, a, b) => { const x = b[0] - a[0], y = b[1] - a[1], t = Math.max(0, Math.min(1, ((q[0] - a[0]) * x + (q[1] - a[1]) * y) / (x * x + y * y)));
  return Math.hypot(q[0] - a[0] - t * x, q[1] - a[1] - t * y) };
const dRand = (q, p) => Math.min(...p.map((a, i) => dKante(q, a, p[(i + 1) % p.length])));
const enden = m => [m.lo, m.hi].map(x => [m.u[0] * x + m.v[0] * m.m, m.u[1] * x + m.v[1] * m.m]);
// Beide Enden liegen auf der konvexen Hülle (die Backen der Schieblehre berühren die Form), Länge = w
const beruehrt = p => { const m = massRoh(p), h = huelle(p), [a, b] = enden(m);
  return dRand(a, h) < 1e-6 && dRand(b, h) < 1e-6 && Math.abs(Math.hypot(b[0] - a[0], b[1] - a[1]) - m.w) < 1e-6 };
const dreh = (p, g) => p.map(([x, y]) => [x * Math.cos(g) - y * Math.sin(g), x * Math.sin(g) + y * Math.cos(g)]);
const erg = {};
const rechteck = dreh([[0, 0], [40, 0], [40, 10], [0, 10]], 0.3);
erg.rechteck_breite = Math.abs(massRoh(rechteck).w - 10) < 1e-6 && Math.abs(massRoh(rechteck).x - Math.hypot(40, 10)) < 0.1;
const ellipse = dreh([...Array(72)].map((_, i) => [20 * Math.cos(i / 72 * 2 * Math.PI), 8 * Math.sin(i / 72 * 2 * Math.PI)]), 0.7);
erg.ellipse_breite = Math.abs(massRoh(ellipse).w - 16) < 0.05;
const abplatzung = [[10, 20], [30, 18], [38, 10], [39, 3], [40, 23], [39, 28], [33, 25], [28, 27], [18, 23]];
const L = [[0, 0], [30, 0], [30, 5], [5, 5], [5, 30], [0, 30]];
const hantel = [...Array(30)].map((_, i) => { const t = i / 30 * 2 * Math.PI; return [20 + 18 * Math.cos(t), 20 + 9 * Math.sin(t) + 3 * Math.sin(3 * t)] });
erg.abplatzung_beruehrt = beruehrt(abplatzung);
erg.l_form_beruehrt = beruehrt(L);
erg.hantel_beruehrt = beruehrt(hantel);
erg.ellipse_beruehrt = beruehrt(ellipse);
// nie breiter als die alte Rechnung in 2-Grad-Schritten
erg.nicht_breiter = [rechteck, ellipse, abplatzung, L, hantel].every(p => { let w = 1e9;
  for (let g = 0; g < 180; g += 2) { const u = [Math.cos(g * Math.PI / 180), Math.sin(g * Math.PI / 180)], q = p.map(a => a[0] * u[0] + a[1] * u[1]); w = Math.min(w, Math.max(...q) - Math.min(...q)) }
  return massRoh(p).w <= w + 1e-9 });
const drei = massRoh([[0, 0], [1, 1], [2, 2]]);                       // entartet: Punkte auf einer Geraden
erg.gerade_ohne_fehler = Number.isFinite(drei.w) && Number.isFinite(drei.m);
console.log(JSON.stringify(erg));
