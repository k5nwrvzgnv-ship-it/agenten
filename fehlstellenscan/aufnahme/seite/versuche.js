'use strict';
/* Trainingsseite, Abschnitt Risse (Jan 30.11.2026): Vergleich der Rissmodelle nach Pixeln und Objekten, dazu je Foto
   Markierung und Vorhersage nebeneinander. Daten: /api/versuche, Bilder /versuch/<Lauf>/<Foto>.jpg, Vorschau
   /zuschnitt/<Foto>_k.jpg. Nutzt $, esc, dez, zahl, ruf aus training.js. Ohne Daten bleibt der Abschnitt aus. */
const VT={pruef:'Prüfung',haerte:'Härtetest'},VTEILE=['pruef','haerte'];
let VE=null,VFOTO=null;
const vname=f=>f.replace(/^(B\d+)_(S\d)_(\d+).*$/,'$1 $2 $3');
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
function vFotos(){
 const F=VE.fotos;if(!F.some(f=>f.foto===VFOTO))VFOTO=(F.find(f=>f.teil==='haerte')||F[0])?.foto;
 const fk=document.activeElement&&document.activeElement.dataset.vf;
 $('vfotos').innerHTML=VTEILE.filter(t=>F.some(f=>f.teil===t)).map(t=>`<div class="vgruppe"><span class="vteil">${VT[t]}</span>${F.filter(f=>f.teil===t).map(f=>
  `<button type="button" class="vfoto" data-vf="${esc(f.foto)}" aria-pressed="${f.foto===VFOTO}" title="${esc(vname(f.foto))}" aria-label="${esc(vname(f.foto))}"><img src="/zuschnitt/${encodeURIComponent(f.foto)}_k.jpg" alt="" loading="lazy"></button>`).join('')}</div>`).join('');
 if(fk)document.querySelector(`[data-vf="${CSS.escape(fk)}"]`)?.focus();
 const f=F.find(x=>x.foto===VFOTO);if(!f){$('vbild').innerHTML='';return}
 const sw=Object.fromEntries(VE.pixel.map(e=>[e.name,e.schwelle]));
 $('vbild').innerHTML=f.laeufe.map(l=>{const u=`/versuch/${encodeURIComponent(l)}/${encodeURIComponent(f.foto)}.jpg`;
  return `<figure><figcaption><b>${esc(l)}</b> <small>${dez(sw[l])}</small></figcaption><a href="${u}" target="_blank" rel="noopener"><img src="${u}" alt="${esc(vname(f.foto))}, ${esc(l)}: Markierung und Vorhersage"></a></figure>`}).join('')}
$('vfotos').onclick=e=>{const b=e.target.closest('[data-vf]');if(!b)return;VFOTO=b.dataset.vf;vFotos()};
$('vfotos').onkeydown=e=>{if(!['ArrowLeft','ArrowRight'].includes(e.key))return;const F=VE.fotos,i=F.findIndex(f=>f.foto===VFOTO);
 const j=Math.max(0,Math.min(F.length-1,i+(e.key==='ArrowRight'?1:-1)));if(j===i)return;e.preventDefault();VFOTO=F[j].foto;vFotos();document.querySelector(`[data-vf="${CSS.escape(VFOTO)}"]`)?.focus()};
(async()=>{try{VE=await ruf('/api/versuche')}catch(x){return}
 if(!VE.pixel.length&&!VE.objekte.length)return;
 $('vstand').textContent=`Mittellinie ±${dez(VE.toleranz_px,0)} px`;
 if(VE.pixel.length)vPixel();else $('vpixelbox').hidden=true;
 vObjekte();vFotos();$('vlegende').hidden=!VE.fotos.length;$('versuche').hidden=false})();
