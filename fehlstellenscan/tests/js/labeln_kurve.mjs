// Kurve und Umriss aus labeln.js in Node (Jan 02.12.2026, Schlaufen bei Rissen): löst crPunkte, spline, stueck und
// ohneSchlaufen aus der echten Datei und rechnet sie für die Eingabe von stdin (JSON {spline: [[pkt, schritt]...],
// stueck: [[pkt, s, schritt]...], schlaufen: [umriss...]}). Ausgabe JSON mit denselben Schlüsseln.
// Aufruf: node labeln_kurve.mjs <seiten-ordner> < eingabe.json. tests/test_labeln_js.py vergleicht mit linien.py.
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
vm.runInContext(['crPunkte', 'spline', 'stueck', 'ohneSchlaufen'].map(funktion).join('\n'), ctx);
const ein = JSON.parse(readFileSync(0, 'utf8'));
ctx.ein = ein;
const aus = vm.runInContext(`({spline: ein.spline.map(([p, s]) => spline(p, s)),
  stueck: ein.stueck.map(([p, s, st]) => stueck(p, s, st)), schlaufen: ein.schlaufen.map(p => ohneSchlaufen(p))})`, ctx);
console.log(JSON.stringify(aus));
