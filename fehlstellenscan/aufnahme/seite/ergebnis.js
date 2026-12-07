'use strict';
/* Trainingsseite, Abschnitt Ergebnis (Jan 30.11.2026): was das Modell auf ein Foto legt, gegen die Markierung.
   Markierung weiß umrandet, Modell in Klassenfarbe mit Füllung und Strichmuster wie im Labeln. Härtetest zuerst (kein
   Modell hat ihn gesehen), dann die Prüfgruppe des Modells. Daten: /api/versuche (Liste umrisse), /versuch/<Lauf>/
   umrisse.json (aufnahme/ergebnis.py), Foto /zuschnitt/<Foto>.jpg, Klassen /api/klassen. Nutzt $, esc, dez, zahl,
   ruf aus training.js. Ohne umrisse.json bleibt der Abschnitt aus. */
const ET={haerte:'Härtetest',pruef:'Prüfung'},ETEILE=['haerte','pruef'];
const ETIPP={haerte:'Nie im Training, Balken je Datensatz (kreuz/nacht B023/B025, altholz-3 B019/B020/B027)',pruef:'Nicht im Training dieses Modells, je Modell andere Balken'};
/* Klassenfarben wie labeln-optik.js (Jans Wahl: Satz „neon“, Gruppe n -> Farbe [0,3,1,4,5,2][n]) */
/* altholz-3 V2/V3 (6 Klassen, kreuz.K6_NAMEN): Farbe der Hauptklasse */
const ENEON=['#00e0ea','#ff3fa4','#a48dff','#ff9a3d','#5c9dff','#6bea7f'],EALIAS={ast:'live_knot',riss:'crack',loch:'nagelloch',ast_mit_riss:'knot_with_crack'},EDUNKEL='#111318';
const EG={lauf:null,teil:'haerte',foto:null,konf:.25,mark:true,modell:true,nur:null,daten:{},klassen:{},laeufe:[],z:1,x:0,y:0};
const eKlasse=s=>EG.klassen[EALIAS[s]||s]||{name:s,farbe:'#cccccc',muster:''};
const eName=f=>f.replace(/^(B\d+)_(S\d)_(\d+).*$/,'$1 $2 $3');
function eFotos(){const d=EG.daten[EG.lauf];return d?ETEILE.flatMap(t=>Object.keys(d[t]||{}).map(f=>({teil:t,foto:f}))):[]}
function eAktuell(){const d=EG.daten[EG.lauf];return d&&d[EG.teil]&&d[EG.teil][EG.foto]}

function eLeiste(){
 const F=eFotos(),fk=document.activeElement&&document.activeElement.dataset.ef;
 $('efotos').innerHTML=ETEILE.filter(t=>F.some(f=>f.teil===t)).map(t=>`<div class="vgruppe"><span class="vteil" title="${ETIPP[t]}">${ET[t]}</span>${F.filter(f=>f.teil===t).map(f=>{const n=eName(f.foto);
  return `<button type="button" class="vfoto" data-ef="${esc(t+'|'+f.foto)}" aria-pressed="${t===EG.teil&&f.foto===EG.foto}" title="${esc(n)}" aria-label="${esc(ET[t]+' '+n)}"><img src="/zuschnitt/${encodeURIComponent(f.foto)}_k.jpg" alt="" loading="lazy"></button>`}).join('')}</div>`).join('');
 if(fk)document.querySelector(`[data-ef="${CSS.escape(fk)}"]`)?.focus()}

function ePfad(p,w,h){return 'M'+p.map(([x,y])=>`${(x*w).toFixed(1)} ${(y*h).toFixed(1)}`).join('L')+'Z'}
function eBild(){
 const e=eAktuell();if(!e){$('ebuehne').hidden=true;return}$('ebuehne').hidden=false;
 const img=$('efoto'),u=`/zuschnitt/${encodeURIComponent(EG.foto)}.jpg`;if(img.dataset.u!==u){const box=$('ebox');box.classList.add('laedt');img.onload=()=>{if(img.dataset.u!==u)return;box.classList.remove('laedt');if($('efehler').textContent==='Foto nicht geladen.')$('efehler').textContent=''};img.onerror=()=>{if(img.dataset.u===u)$('efehler').textContent='Foto nicht geladen.'};img.src=u;img.dataset.u=u;img.alt=eName(EG.foto);EG.z=1;EG.x=EG.y=0;if(img.complete&&img.naturalWidth)box.classList.remove('laedt')}
 const {w,h}=e,sv=$('esvg');sv.setAttribute('viewBox',`0 0 ${w} ${h}`);
 const nur=k=>!EG.nur||(EALIAS[k]||k)===EG.nur;let s='';
 // Markierung zuerst, Modell darüber: sonst verdeckt das Weiß die Funde auf demselben Riss
 if(EG.mark)for(const o of e.markiert){if(!nur(o.k))continue;const d=ePfad(o.p,w,h);
  s+=`<g class="ek"><title>${esc(eKlasse(o.k).name)}, markiert</title><path d="${d}" fill="none" stroke="${EDUNKEL}" class="s"/><path d="${d}" fill="none" stroke="#fff" class="l"/></g>`}
 if(EG.modell)for(const o of [...e.modell].reverse()){if(o.c<EG.konf||!nur(o.k))continue;const K=eKlasse(o.k),d=ePfad(o.p,w,h);
  s+=`<g class="em"><title>${esc(K.name)} ${Math.round(o.c*100)} %</title><path d="${d}" fill="${K.farbe}" fill-opacity=".28" stroke="${EDUNKEL}" class="s"/><path d="${d}" fill="none" stroke="${K.farbe}" class="l" ${K.muster?`stroke-dasharray="${K.muster.split(' ').map(x=>x/EG.z).join(' ')}"`:''}/></g>`}
 sv.innerHTML=s;eMass();eZoom();eKlassen()}

function eKlassen(){
 const e=eAktuell();if(!e){$('eklassen').innerHTML='';return}
 const z={};for(const o of e.markiert){const k=EALIAS[o.k]||o.k;(z[k]=z[k]||[0,0])[0]++}
 for(const o of e.modell){if(o.c<EG.konf)continue;const k=EALIAS[o.k]||o.k;(z[k]=z[k]||[0,0])[1]++}
 const L=Object.entries(z).sort((a,b)=>(b[1][0]+b[1][1])-(a[1][0]+a[1][1]));
 if(EG.nur&&!z[EG.nur])EG.nur=null;
 $('eklassen').innerHTML=`<thead><tr><th><span class="nurvor">Klasse</span></th><th title="Markiert vom Menschen"><svg class="esym" viewBox="0 0 20 14" aria-label="Markiert vom Menschen" role="img"><rect x="2" y="2" width="16" height="10" rx="1" fill="none" stroke="#fff" stroke-width="1.5"/></svg></th><th title="Funde des Modells ab Schwelle"><svg class="esym" viewBox="0 0 20 14" aria-label="Funde des Modells ab Schwelle" role="img"><rect x="2" y="2" width="16" height="10" rx="1" fill="#a48dff" fill-opacity=".35" stroke="#a48dff" stroke-width="1.5"/></svg></th></tr></thead><tbody>${L.map(([k,[m,v]])=>{const K=eKlasse(k);
  return `<tr><td><button type="button" class="ekl" data-ek="${esc(k)}" aria-pressed="${EG.nur===k}" title="${EG.nur===k?'Alle Klassen':'Nur diese Klasse'}"><svg class="mu" viewBox="0 0 24 8" aria-hidden="true"><path d="M0 4H24" stroke="${K.farbe}" stroke-width="3" ${K.muster?`stroke-dasharray="${K.muster}"`:''}/></svg>${esc(K.name)}</button></td><td>${m||'<span class="nichts">–</span>'}</td><td>${v||'<span class="nichts">–</span>'}</td></tr>`}).join('')}</tbody>`;
 $('ekonfw').textContent=`${Math.round(EG.konf*100)} %`}

/* Zoom und Verschieben: Rad oder Pinch um den Zeiger, Ziehen verschiebt, Doppelklick zurück */
function eMass(){const e=eAktuell();if(!e)return;const r=$('ebuehne').getBoundingClientRect(),f=Math.min(r.width/e.w,r.height/e.h);
 $('ebox').style.width=`${Math.floor(e.w*f)}px`;$('ebox').style.height=`${Math.floor(e.h*f)}px`}
addEventListener('resize',()=>{eMass();eGrenzen();eZoom()});$('efoto').addEventListener('load',eMass);
function eZoom(){$('ezoom').style.transform=`translate(${EG.x}px,${EG.y}px) scale(${EG.z})`;$('esvg').style.setProperty('--ez',EG.z);$('ebuehne').classList.toggle('gezoomt',EG.z>1)}
function eGrenzen(){const r=$('ebuehne').getBoundingClientRect();EG.x=Math.min(0,Math.max(r.width*(1-EG.z),EG.x));EG.y=Math.min(0,Math.max(r.height*(1-EG.z),EG.y))}
let eRahmen=0;
function eZoomUm(px,py,f){const z=Math.max(1,Math.min(12,EG.z*f));EG.x=px-(px-EG.x)*z/EG.z;EG.y=py-(py-EG.y)*z/EG.z;EG.z=z;eGrenzen();eZoom();
 cancelAnimationFrame(eRahmen);eRahmen=requestAnimationFrame(eBild)}  // Strichmuster neu, sonst wächst es mit
$('ebuehne').addEventListener('wheel',e=>{e.preventDefault();const r=$('ebuehne').getBoundingClientRect();eZoomUm(e.clientX-r.left,e.clientY-r.top,Math.exp(-e.deltaY*.0015))},{passive:false});
{const zeiger=new Map;let start=null;
 $('ebuehne').addEventListener('pointerdown',e=>{zeiger.set(e.pointerId,[e.clientX,e.clientY]);$('ebuehne').setPointerCapture(e.pointerId);start=null});
 $('ebuehne').addEventListener('pointermove',e=>{if(!zeiger.has(e.pointerId))return;const alt=zeiger.get(e.pointerId);zeiger.set(e.pointerId,[e.clientX,e.clientY]);
  if(zeiger.size===1){EG.x+=e.clientX-alt[0];EG.y+=e.clientY-alt[1];eGrenzen();eZoom();return}
  const [a,b]=[...zeiger.values()],d=Math.hypot(a[0]-b[0],a[1]-b[1]);if(start){const r=$('ebuehne').getBoundingClientRect();eZoomUm((a[0]+b[0])/2-r.left,(a[1]+b[1])/2-r.top,d/start)}start=d});
 const los=e=>{zeiger.delete(e.pointerId);start=null};$('ebuehne').addEventListener('pointerup',los);$('ebuehne').addEventListener('pointercancel',los)}
$('ebuehne').addEventListener('dblclick',()=>{EG.z=1;EG.x=EG.y=0;eBild()});
$('ebuehne').addEventListener('keydown',e=>{const r=$('ebuehne').getBoundingClientRect();
 if(e.key==='+'||e.key==='=')eZoomUm(r.width/2,r.height/2,1.4);else if(e.key==='-')eZoomUm(r.width/2,r.height/2,1/1.4);else if(e.key==='0'){EG.z=1;EG.x=EG.y=0;eBild()}else return;e.preventDefault()});

async function eLauf(name){
 EG.lauf=name;$('elauf').value=name;
 if(!EG.daten[name]){try{EG.daten[name]=await ruf(`/versuch/${encodeURIComponent(name)}/umrisse.json`)}catch(x){$('efehler').textContent=x.message;return}}
 const F=eFotos();if(!F.some(f=>f.teil===EG.teil&&f.foto===EG.foto)){const f=F.find(x=>x.foto===EG.foto)||F[0];EG.teil=f?f.teil:'haerte';EG.foto=f?f.foto:null}
 const v=(typeof VE!=='undefined'&&VE&&VE.pixel||[]).find(p=>p.name===name);EG.konf=v?v.schwelle:.25;$('ekonf').value=EG.konf;
 eLeiste();eBild()}
$('elauf').onchange=e=>eLauf(e.target.value);
$('efotos').onclick=e=>{const b=e.target.closest('[data-ef]');if(!b)return;const [t,f]=b.dataset.ef.split('|');EG.teil=t;EG.foto=f;eLeiste();eBild()};
$('efotos').onkeydown=e=>{if(!['ArrowLeft','ArrowRight'].includes(e.key))return;const F=eFotos(),i=F.findIndex(f=>f.teil===EG.teil&&f.foto===EG.foto);
 const j=Math.max(0,Math.min(F.length-1,i+(e.key==='ArrowRight'?1:-1)));if(j===i)return;e.preventDefault();EG.teil=F[j].teil;EG.foto=F[j].foto;eLeiste();eBild();
 document.querySelector(`[data-ef="${CSS.escape(EG.teil+'|'+EG.foto)}"]`)?.focus()};
$('ekonf').oninput=e=>{EG.konf=+e.target.value;eBild()};
$('emark').onclick=()=>{EG.mark=!EG.mark;$('emark').setAttribute('aria-pressed',EG.mark);eBild()};
$('emodell').onclick=()=>{EG.modell=!EG.modell;$('emodell').setAttribute('aria-pressed',EG.modell);eBild()};
$('eklassen').onclick=e=>{const b=e.target.closest('[data-ek]');if(!b)return;EG.nur=EG.nur===b.dataset.ek?null:b.dataset.ek;eBild();document.querySelector(`[data-ek="${CSS.escape(b.dataset.ek)}"]`)?.focus()};
/* Modell in der Liste gewählt: Ergebnis zeigt es mit, wenn es Umrisse hat */
$('liste').addEventListener('click',e=>{const m=e.target.closest('[data-m]');if(m&&EG.laeufe.includes(m.dataset.m)&&WAHL===m.dataset.m)eLauf(m.dataset.m)});

(async()=>{let v,k;try{[v,k]=await Promise.all([ruf('/api/versuche'),ruf('/api/klassen')])}catch(x){return}
 if(!v.umrisse||!v.umrisse.length)return;
 const g=k.gruppen;for(const x of k.klassen){const n=Math.max(0,g.indexOf(x.gruppe));EG.klassen[x.schluessel]={name:x.name,farbe:x.farbe||(n<6?ENEON[[0,3,1,4,5,2][n]]:`hsl(${(n*137)%360} 85% 66%)`),muster:x.muster||''}}
 EG.laeufe=v.umrisse;$('elauf').innerHTML=v.umrisse.map(n=>`<option>${esc(n)}</option>`).join('');
 $('ergebnis').hidden=false;eLauf(['altholz-3-v2-k6','nacht-n150'].find(n=>v.umrisse.includes(n))||v.umrisse[0])})();
