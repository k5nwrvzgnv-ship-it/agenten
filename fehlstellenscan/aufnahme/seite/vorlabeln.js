/* Vorlabeln per Modell (Jan 26.11.2026, docs/plan-vorlabeln.md), gemeinsam für Labeln und Galerie. Gerechnet wird auf
   Jans Mac; auf neurolign.meldro.de reicht der Server durch den Tunnel weiter. Knöpfe nur als Symbol, Fortschritt je
   Balken als Zeichnung. Ist der Mac nicht da, sperrt das durchgestrichene Notebook den Knopf (wie Training).
   Modell ohne Schalter (der Mac wählt), ein anderes über ···; alle Balken, auch Prüfbalken (Jan 28.11.2026). Dort auch (Jan 28.11.2026)
   Mindest-Konfidenz, Klassen und Umriss-Genauigkeit (Punkte je Vorlabel); der Browser merkt sie sich.
   KI-Sicht (Jan 28.11.2026, aufnahme/kisicht.py): letzter Eintrag der Modellliste, rechnet auf dem Server, geht ohne
   Mac. Vor dem Start eine Klappe am Stab mit Fotozahl und geschätzten Kosten, gestartet wird erst mit dem Haken. */
'use strict';
const VL=(()=>{
 const S='fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"';
 const svg=(d,k='')=>`<svg class="vli ${k}" viewBox="0 0 24 24" aria-hidden="true" ${S}>${d}</svg>`;
 const STAB=svg('<path d="M4 20l10-10M12.5 8.5l3 3"/><path d="M17 2.8v3.4M15.3 4.5h3.4M20.5 9v2.4M19.3 10.2h2.4M9.5 3.5v2M8.5 4.5h2"/>');
 const STABGUT=svg('<path d="M4 20l10-10M12.5 8.5l3 3"/><path d="M17 2.8v3.4M15.3 4.5h3.4M9.5 3.5v2M8.5 4.5h2"/><path class="zg" d="M14.5 18l2.3 2.3 4.7-5"/>');
 const STABWARN=svg('<path d="M4 20l10-10M12.5 8.5l3 3"/><path d="M17 2.8v3.4M15.3 4.5h3.4M9.5 3.5v2M8.5 4.5h2"/><path class="zw" d="M18 14v3.5M18 20.5v.01"/>');
 const AUS=svg('<path d="M5 6h14v9H5zM3 18h18M4 3l16 16"/>','aus');
 const PUNKTE='<svg class="vli" viewBox="0 0 24 24" aria-hidden="true" fill="currentColor"><circle cx="5" cy="12" r="1.8"/><circle cx="12" cy="12" r="1.8"/><circle cx="19" cy="12" r="1.8"/></svg>';
 const HAKEN=svg('<path d="M5 12.5l4.5 4.5L19 7.5"/>','gut');
 const WARN=svg('<path d="M12 3l10 18H2zM12 10v5M12 18v.01"/>','warn');
 const KREUZ=svg('<path d="M6 6l12 12M18 6L6 18"/>'),FOTO=svg('<rect x="3" y="6" width="18" height="13" rx="1.5"/><circle cx="12" cy="12.5" r="3.5"/><path d="M8.5 6l1.5-2.5h4L15.5 6"/>');
 const STOPP=svg('<rect x="6.5" y="6.5" width="11" height="11" rx="1"/>'),AUGE=svg('<path d="M2 12s3.6-6.5 10-6.5S22 12 22 12s-3.6 6.5-10 6.5S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>');
 const MAC=['localhost','127.0.0.1'].includes(location.hostname);
 const esc=t=>String(t).replace(/[&<>"]/g,c=>'&#'+c.charCodeAt(0)+';');
 let stand=null,aus='',wahl=localStorage.getItem('vlModell')||null,uhr=null,fertigGemeldet=new Set,beiFertig=()=>{},beiStand=()=>{},KLS=null;
 const VOR={konf:.25,klassen:null,genau:'grob'};let einst={...VOR};try{einst={...VOR,...JSON.parse(localStorage.getItem('vlEinst')||'{}')}}catch(e){}
 const merken=()=>localStorage.setItem('vlEinst',JSON.stringify(einst));
 const FORM={grob:5,mittel:9,fein:16},form=n=>{const p=[...Array(n)].map((_,i)=>{const w=i/n*2*Math.PI-Math.PI/2;return[12+8*Math.cos(w),12+8*Math.sin(w)].map(x=>x.toFixed(1))});
  return`<svg class="vli" viewBox="0 0 24 24" aria-hidden="true"><polygon points="${p.join(' ')}" fill="none" stroke="currentColor" stroke-width="1.5"/>${p.map(q=>`<circle cx="${q[0]}" cy="${q[1]}" r="1.4" fill="currentColor"/>`).join('')}</svg>`};
 async function klassenHolen(){if(!KLS)KLS=await ruf('/api/klassen');return KLS}
 const aktiv=()=>KLS?KLS.klassen.filter(k=>k.aktiv):[];
 const ki=()=>wahl=='ki'&&!!(stand&&stand.ki),weg=()=>ki()?'':aus;   // KI-Sicht braucht den Mac nicht
 const vg=b=>(stand&&stand.vorgelabelt&&stand.vorgelabelt[b])||0;   // Fotos des Balkens, schon vorgelabelt (bleibt)
 const lauf=()=>stand&&(ki()?stand.ki.lauf:stand.lauf),laeuft=()=>!!lauf()&&['holen','rechnen'].includes(lauf().status);
 const modell=()=>ki()?stand.ki.name:(wahl&&(!stand||!stand.modelle||stand.modelle.includes(wahl))?wahl:null)||(stand&&stand.modell)||'';   // gemerkte Wahl gilt, solange es das Modell gibt
 async function ruf(weg,daten){let a;try{a=await fetch(weg,daten===undefined?{}:{method:'POST',headers:{'X-Aufnahme':'1'},body:JSON.stringify(daten)})}
  catch(e){throw Object.assign(Error(MAC?'Das Programm auf dem Mac antwortet nicht.':'Keine Verbindung zu Neurolign.'),{mac:false})}
  let j={};try{j=await a.json()}catch(e){}if(!a.ok)throw Object.assign(Error(j.fehler||`Fehler ${a.status}`),{mac:j.mac});return j}
 function neu(j){stand=j;aus=j.mac===false?j.fehler||'Mac nicht erreichbar.':'';
  for(const l of [j.lauf,j.ki&&j.ki.lauf])if(l)for(const[b,e]of Object.entries(l.balken)){const k=l.id+b;if(e.status=='fertig'&&!fertigGemeldet.has(k)){fertigGemeldet.add(k);beiFertig(b,e)}}
  zeige();takt()}
 /* Laufanzeige in der Kopfzeile (Felix 29.11.2026): Ring mit fertigen von allen Balken, solange er läuft; danach
    Haken oder Warnzeichen bis 12 h nach dem Start. Führt in die Galerie. */
 function kopf(){const k=document.getElementById('vllauf');if(!k)return;const l=lauf();
  const alt=l&&!laeuft()&&(()=>{const m=/^(\d{4})(\d\d)(\d\d)-(\d\d)(\d\d)/.exec(l.id||'');return!m||Date.now()-new Date(+m[1],m[2]-1,+m[3],+m[4],+m[5])>12*3600e3})();
  if(!l||alt||!Object.keys(l.balken||{}).length){k.hidden=true;return}
  const e=Object.entries(l.balken),fertig=e.filter(([,x])=>x.status=='fertig').length,fehl=e.filter(([,x])=>x.status=='fehler'),jetzt=e.find(([,x])=>x.status=='rechnen'),a=fertig/e.length,w=a*2*Math.PI;
  const ring=`<svg class="vli ring" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="8.5" fill="none" stroke="currentColor" stroke-opacity=".3" stroke-width="2"/>${a>=1?'<circle cx="12" cy="12" r="8.5" fill="none" stroke="currentColor" stroke-width="2"/>':a>0?`<path d="M12 3.5A8.5 8.5 0 ${a>.5?1:0} 1 ${(12+8.5*Math.sin(w)).toFixed(2)} ${(12-8.5*Math.cos(w)).toFixed(2)}" fill="none" stroke="currentColor" stroke-width="2"/>`:''}</svg>`;
  const z=laeuft()?ring:fehl.length||l.status=='fehler'?STABWARN:STABGUT;
  const t=laeuft()?`Vorlabeln läuft: ${fertig} von ${e.length} Balken fertig${jetzt?`, ${jetzt[0]} ${jetzt[1].n??0} von ${jetzt[1].m??'?'}`:''}`:
   `Vorlabeln ${l.status=='fehler'?'abgebrochen: '+(l.fehler||'Fehler'):'fertig'}: ${fertig} von ${e.length} Balken${fehl.length?`, Fehler bei ${fehl.map(x=>x[0]).join(', ')}`:''}`;
  k.hidden=false;k.classList.toggle('arbeit',laeuft());k.title=t;k.setAttribute('aria-label',t);k.innerHTML=`${z}<b>${fertig}/${e.length}</b>${jetzt?`<small>${esc(jetzt[0])}</small>`:''}`}
 function zeige(){kopf();beiStand()}
 function takt(){clearTimeout(uhr);uhr=setTimeout(laden,laeuft()?2500:aus?30000:60000)}
 async function laden(){if(document.hidden){takt();return}try{neu(await ruf('/api/vorlabeln'))}catch(e){aus=e.mac===false?e.message:'';if(!aus)console.warn(e.message);stand=stand&&e.mac===false?null:stand;zeige();takt()}}
 /* balken: Liste IDs; fotos: Namen (leer = alle) */
 async function start(balken,fotos){if(weg()||laeuft())return false;const an=document.activeElement;
  if(balken.length>1&&!fotos){const neuB=balken.filter(b=>!vg(b));if(!neuB.length)throw Error('Alle schon vorgelabelt. Einzeln über ··· nochmal.');balken=neuB}
  const d={balken,fotos:fotos||[],konf:einst.konf,genau:einst.genau};if(!ki()&&wahl&&modell()==wahl)d.modell=wahl;
  if(einst.klassen){try{await klassenHolen()}catch(e){}const ids=new Set(aktiv().map(k=>k.id)),l=einst.klassen.filter(i=>!KLS||ids.has(i));if(l.length)d.klassen=l}
  if(ki()){const s=await ruf('/api/kisicht-schaetzen',d);if(!s.fotos)throw Error('Keine Fotos zum Vorlabeln.');if(!await klappe(an,s))return false;d.usd=s.usd}
  try{const j=ki()?{...stand,ki:{...stand.ki,lauf:await ruf('/api/kisicht',d)}}:await ruf('/api/vorlabeln',d);for(const b of balken)fertigGemeldet.delete(((ki()?j.ki.lauf:j.lauf)||{}).id+b);neu(j);return true}
  catch(e){if(e.mac===false){aus=e.message;zeige()}throw e}}
 const geld=x=>x.toLocaleString('de-DE',{minimumFractionDigits:2,maximumFractionDigits:2})+' $';
 /* Kosten bestätigen: Klappe am Knopf, Haken startet, Kreuz, Esc oder Klick daneben nicht. */
 function klappe(an,s){return new Promise(fertig=>{document.getElementById('vlklappe')?.remove();
  const k=document.createElement('div');k.id='vlklappe';k.className='vlklappe';k.setAttribute('role','dialog');k.setAttribute('aria-label','KI-Sicht: Kosten bestätigen');
  k.innerHTML=`<span class="vlkf" title="Fotos">${FOTO}<b>${s.fotos}</b></span><span class="vlkg" title="Geschätzte Kosten, etwa ${geld(s.je_foto)} je Foto">≈ ${geld(s.usd)}</span>`+
   `<button class="ib vlja" aria-label="Starten, etwa ${geld(s.usd)}" title="Starten">${HAKEN}</button><button class="ib vlnein" aria-label="Nicht starten" title="Nicht starten">${KREUZ}</button>`;
  document.body.append(k);const r=(an&&an.isConnected?an:document.body).getBoundingClientRect(),w=k.offsetWidth,h=k.offsetHeight;
  k.style.left=Math.max(8,Math.min(r.left,innerWidth-w-8))+'px';k.style.top=(r.bottom+h+6>innerHeight?Math.max(8,r.top-h-6):r.bottom+6)+'px';
  const zu=ja=>{k.remove();removeEventListener('pointerdown',daneben,true);removeEventListener('keydown',taste,true);an&&an.isConnected&&an.focus();fertig(ja)};
  const daneben=e=>{if(!k.contains(e.target))zu(false)};addEventListener('pointerdown',daneben,true);
  k.querySelector('.vlja').onclick=()=>zu(true);k.querySelector('.vlnein').onclick=()=>zu(false);
  const taste=e=>{if(e.key=='Escape'){e.preventDefault();e.stopPropagation();zu(false)}else if(e.key=='Tab'){e.preventDefault();const b=[...k.querySelectorAll('button')];b[(b.indexOf(document.activeElement)+1)%b.length].focus()}};addEventListener('keydown',taste,true);k.querySelector('.vlja').focus()})}
 /* Zustand eines Balkens: [Text, Zeichnung] */
 function zustand(b){const l=lauf(),e=l&&l.balken[b];
  if(e&&(e.status=='wartet'||e.status=='rechnen'&&!e.m)&&laeuft())return['wartet',`<svg class="vli ring warte" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="8.5" fill="none" stroke="currentColor" stroke-width="2" stroke-dasharray="3 3.7"/></svg>`];
  if(e&&e.status=='rechnen'){const a=e.n/e.m,w=a*2*Math.PI,x=12+8.5*Math.sin(w),y=12-8.5*Math.cos(w);
   return[`${e.n} von ${e.m} ${l.ki?'Fotos':'Kacheln'}`,`<svg class="vli ring" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="8.5" fill="none" stroke="currentColor" stroke-opacity=".3" stroke-width="2"/>${a>=1?'<circle cx="12" cy="12" r="8.5" fill="none" stroke="currentColor" stroke-width="2"/>':`<path d="M12 3.5A8.5 8.5 0 ${a>.5?1:0} 1 ${x.toFixed(2)} ${y.toFixed(2)}" fill="none" stroke="currentColor" stroke-width="2"/>`}</svg>`]}
  if(e&&e.status=='fertig')return[`fertig, ${e.neu??0} neu${l.ki&&l.usd?', '+geld(l.usd):''}`,STABGUT];
  if(e&&e.status=='fehler')return[e.fehler||'Fehler',STABWARN];
  if(vg(b))return[`schon vorgelabelt, ${vg(b)} ${vg(b)==1?'Foto':'Fotos'}`,STABGUT];
  return['',STAB]}
 /* Knopf für einen Balken oder ein Foto. attr: data-Attribute */
 function knopf(b,attr,titel){const[t,z]=zustand(b),l=lauf(),e=l&&l.balken[b],arbeit=laeuft()&&e&&['wartet','rechnen'].includes(e.status);
  const aus=weg(),sperr=!!aus||laeuft()||!stand,txt=aus?aus:arbeit||e&&e.status=='fehler'?t:`${titel}${modell()?' mit '+modell():''}${e&&e.status=='fertig'?` (zuletzt ${t})`:vg(b)?` (${t})`:''}`;
  return`<button class="ib vlk${arbeit?' arbeit':''}" ${attr} aria-label="${esc(txt)}" title="${esc(txt)}" ${sperr?'aria-disabled="true"':''}>${aus?AUS:e&&e.status=='fertig'||vg(b)&&!arbeit?STABGUT:z}</button>`}
 /* Etikett mit Modellname und ···: anderes Modell, Einstellungen */
 function etikett(){if(!stand&&!aus)return'';   // Einstellungen auch ohne Mac (Jan 28.11.2026)
  const abw=[einst.konf!=VOR.konf&&`≥ ${Math.round(einst.konf*100)} %`,einst.genau!=VOR.genau&&`Umriss ${einst.genau}`,einst.klassen&&`${einst.klassen.length} Klassen`].filter(Boolean);
  return`<span class="vle"><span class="vlm" title="Modell fürs Vorlabeln${abw.length?', '+esc(abw.join(', ')):''}">${esc(modell()||'kein Modell')}${abw.length?' ·':''}</span><button class="ib vlmehr" aria-haspopup="true" aria-expanded="false" aria-label="Modell und Einstellungen" title="Modell und Einstellungen">${PUNKTE}</button></span>`}
 function menueZu(knopf,fokus){document.getElementById('vlmenue')?.remove();for(const k of document.querySelectorAll('.vlmehr[aria-expanded=true]'))k.setAttribute('aria-expanded','false');
  if(!fokus)return;const i=[...document.querySelectorAll('.vlmehr')].indexOf(knopf);zeige();const z=knopf.isConnected?knopf:document.querySelectorAll('.vlmehr')[i];z&&z.focus()}
 function menue(knopf){let m=document.getElementById('vlmenue');if(m){menueZu(knopf);return}
  m=document.createElement('div');m.id='vlmenue';m.className='vlmenue';m.setAttribute('role','dialog');m.setAttribute('aria-label','Vorlabeln: Modell und Einstellungen');
  const ms=(stand&&stand.modelle)||[];
  m.innerHTML=ms.map(n=>`<button aria-pressed="${!ki()&&n==modell()}" data-m="${esc(n)}">${!ki()&&n==modell()?HAKEN:'<i></i>'}<span>${esc(n)}</span>${n==stand.modell?'<small>★</small>':''}</button>`).join('')+
   (stand&&stand.ki?`<button aria-pressed="${ki()}" data-m="ki">${ki()?HAKEN:'<i></i>'}<span>${esc(stand.ki.name)}</span><small>${AUGE}</small></button>`+
    (ki()&&laeuft()?`<button data-stopp="1" aria-label="${esc(stand.ki.name)} anhalten" title="${esc(stand.ki.name)} anhalten">${STOPP}<span></span></button>`:''):'')+
   `<hr><label class="vlz" title="Mindest-Konfidenz"><span>≥</span><input type="range" id="vlkonf" min="5" max="95" step="5" value="${Math.round(einst.konf*100)}" aria-label="Mindest-Konfidenz"><output for="vlkonf">${Math.round(einst.konf*100)} %</output></label>`+
   `<div class="vlg" role="group" aria-label="Umriss-Genauigkeit">${Object.keys(FORM).map(g=>`<button aria-pressed="${einst.genau==g}" data-g="${g}" aria-label="Umriss ${g}" title="Umriss ${g}">${form(FORM[g])}</button>`).join('')}</div>`+
   `<details class="vlkl"><summary><span>Klassen</span><small id="vlkz"></small></summary><div id="vlkll"></div></details>`;
  document.body.append(m);const r=knopf.getBoundingClientRect(),w=m.offsetWidth,h=m.offsetHeight;
  m.style.left=Math.max(8,Math.min(r.right-w,innerWidth-w-8))+'px';m.style.top=(r.bottom+h+4>innerHeight?Math.max(8,r.top-h-4):r.bottom+4)+'px';knopf.setAttribute('aria-expanded','true');
  const kz=()=>{const n=aktiv().length,w=einst.klassen?einst.klassen.filter(i=>aktiv().some(k=>k.id==i)).length:n;m.querySelector('#vlkz').textContent=w==n?'alle':`${w}/${n}`};
  const kliste=()=>{if(!KLS)return;const gew=new Set(einst.klassen||aktiv().map(k=>k.id));m.querySelector('#vlkll').innerHTML=KLS.gruppen.map(g=>{const l=aktiv().filter(k=>k.gruppe==g);
   return l.length?`<fieldset><legend>${esc(g)}</legend>${l.map(k=>`<label><input type="checkbox" data-k="${k.id}" ${gew.has(k.id)?'checked':''}><span>${esc(k.name)}</span></label>`).join('')}</fieldset>`:''}).join('');kz()};
  klassenHolen().then(kliste).catch(()=>{m.querySelector('#vlkz').textContent='–'});
  m.addEventListener('input',e=>{if(e.target.id!='vlkonf')return;einst.konf=+e.target.value/100;e.target.nextElementSibling.textContent=`${e.target.value} %`;merken();zeige()});
  m.addEventListener('change',e=>{const t=e.target;if(!t.dataset.k)return;const ids=aktiv().map(k=>k.id),gew=new Set(einst.klassen||ids);t.checked?gew.add(+t.dataset.k):gew.delete(+t.dataset.k);
   if(!gew.size){t.checked=true;return}einst.klassen=gew.size==ids.length?null:[...gew];merken();kz();zeige()});
  m.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;
   if(b.dataset.g){einst.genau=b.dataset.g;merken();for(const x of m.querySelectorAll('[data-g]'))x.setAttribute('aria-pressed',x==b);zeige();return}
   if(b.dataset.stopp){ruf('/api/kisicht-abbrechen',{}).then(laden,e=>alert(e.message))}
   if(b.dataset.m){wahl=b.dataset.m==stand.modell?null:b.dataset.m;wahl?localStorage.setItem('vlModell',wahl):localStorage.removeItem('vlModell')}menueZu(knopf,true)});
  m.addEventListener('keydown',e=>{const k=[...m.querySelectorAll('button')],i=k.indexOf(document.activeElement);if(e.key=='Escape'){e.preventDefault();menueZu(knopf);knopf.focus()}
   if(e.key=='ArrowDown'){e.preventDefault();k[(i+1)%k.length].focus()}if(e.key=='ArrowUp'){e.preventDefault();k[(i+k.length-1)%k.length].focus()}});
  m.querySelector('button').focus()}
 addEventListener('pointerdown',e=>{if(document.getElementById('vlmenue')&&!e.target.closest('#vlmenue,.vlmehr'))menueZu()});
 document.addEventListener('visibilitychange',()=>{if(!document.hidden)laden()});
 return{laden,start,knopf,etikett,menue,zustand,laeuft,get aus(){return weg()},get stand(){return stand&&{...stand,lauf:lauf()}},
  set beiFertig(f){beiFertig=f},set beiStand(f){beiStand=f}};
})();
