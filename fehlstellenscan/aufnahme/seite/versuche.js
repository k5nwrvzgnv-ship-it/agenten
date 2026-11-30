'use strict';
/* Trainingsseite, Abschnitt Risse (Jan 30.11.2026): Vergleich der Rissmodelle nach Pixeln und Objekten. Die Fotos dazu
   zeigt der Abschnitt Ergebnis (ergebnis.js). Daten: /api/versuche. Nutzt $, esc, dez, zahl, ruf aus training.js. Ohne Daten bleibt der Abschnitt aus. */
const VT={pruef:'Prüfung',haerte:'Härtetest'},VTEILE=['pruef','haerte'];
let VE=null;
function vPixel(){
 const L=VE.pixel,best={};for(const t of VTEILE){let w=-1;for(const e of L){const k=e.teile[t];if(k&&k.F1>w){w=k.F1;best[t]=e.name}}}
 const kl=L.map(e=>e.teile.haerte).find(k=>k&&k.klebefugen);
 $('vpixel').innerHTML=`<caption class="nurvor">Risse nach Pixeln: Mittellinie mit ${dez(VE.toleranz_px,0)} px Toleranz</caption><thead>
  <tr><th rowspan="2">Modell</th><th rowspan="2" title="Gewählt nach bestem F1 der Prüfung">Schwelle</th>${VTEILE.map(t=>`<th colspan="3" class="gruppe">${VT[t]}</th>`).join('')}${kl?'<th rowspan="2" title="Markierte Klebefugen-Risse, die das Modell als Riss sieht">Klebefugen</th>':''}</tr>
  <tr>${VTEILE.map(()=>'<th>R</th><th>P</th><th>F1</th>').join('')}</tr></thead><tbody>${L.map(e=>`<tr><td>${esc(e.name)}</td><td>${dez(e.schwelle)}</td>
  ${VTEILE.map(t=>{const k=e.teile[t];return k?`<td class="zelle" style="--q:${k.R??0}">${dez(k.R)}</td><td class="zelle" style="--q:${k.P??0}">${dez(k.P)}</td><td class="f1 ${best[t]===e.name?'best':''}">${dez(k.F1)}</td>`:'<td></td><td></td><td></td>'}).join('')}
  ${kl?`<td>${e.teile.haerte?`${zahl(e.teile.haerte.klebefugen_gesehen)} <small>/ ${zahl(e.teile.haerte.klebefugen)}</small>`:''}</td>`:''}</tr>`).join('')}</tbody>`}
function vObjekte(){
 const P=new Set(VE.pixel.map(e=>e.name));
 $('vobjsum').innerHTML=`Objekte <small>IoU ${dez(VE.iou,1)}${VE.konfidenz!=null?`, ab ${dez(VE.konfidenz)}`:''}</small>`;
 $('vobj').innerHTML=`<caption class="nurvor">Risse als Objekte</caption><thead><tr><th rowspan="2">Modell</th>${VTEILE.map(t=>`<th colspan="2" class="gruppe">${VT[t]}</th>`).join('')}</tr>
  <tr>${VTEILE.map(()=>'<th>R</th><th>P</th>').join('')}</tr></thead><tbody>${VE.objekte.map(e=>`<tr class="${P.has(e.name)?'':'blass'}"><td>${esc(e.name)}</td>
  ${VTEILE.map(t=>{const k=e.teile[t];return k?`<td class="zelle" style="--q:${k.R??0}" title="${zahl(k.markiert)} markiert, ${zahl(k.vorhergesagt)} vorhergesagt">${dez(k.R)}</td><td>${dez(k.P)}</td>`:'<td></td><td></td>'}).join('')}</tr>`).join('')}</tbody>`;
 $('vobjekte').hidden=!VE.objekte.length}
(async()=>{try{VE=await ruf('/api/versuche')}catch(x){return}
 if(!VE.pixel.length&&!VE.objekte.length)return;
 $('vstand').textContent=`Mittellinie ±${dez(VE.toleranz_px,0)} px`;
 if(VE.pixel.length)vPixel();else $('vpixelbox').hidden=true;
 vObjekte();$('versuche').hidden=false})();
