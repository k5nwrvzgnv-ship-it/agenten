'use strict';
/* Trainingsseite: Daten heute (Aufteilung mit Prüfliste und Vorschlag), neues Training, Modellregister mit Herkunft.
   Daten: /api/daten (Labels hier), /api/modelle (Register vom Mac, mit Vergleich gegen heute), /api/training (Lauf). */
const $=i=>document.getElementById(i),esc=t=>String(t??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const zahl=n=>(n??0).toLocaleString('de-DE'),dez=(w,s=2)=>w==null?'–':w.toLocaleString('de-DE',{minimumFractionDigits:s,maximumFractionDigits:s});
const MAC=['localhost','127.0.0.1'].includes(location.hostname);
const TEIL={train:'Training',val:'Prüfung',test:'Nur Test',raus:'Raus'},TEILE=['train','val','test'];
const ZUST={gleich:'unverändert',geaendert:'Label geändert',teil:'Teil geändert',neu:'neu seit dem Training',weg:'nicht mehr dabei',unbekannt:'Labelstand nicht festgehalten'};
const ALIAS={ast:'live_knot'};                    // Modelle mit zusammengelegten Ästen heißen die Klasse "ast"
const I={
 los:'<path d="M7 4.5v15l12.5-7.5z"/>',stopp:'<rect x="6" y="6" width="12" height="12" rx="1"/>',
 ok:'<path d="M5 12.5l4.5 4.5L19 7.5"/>',zurueck:'<path d="M9 14L4 9l5-5"/><path d="M4 9h10.5a5.5 5.5 0 010 11H11"/>',
 warn:'<path d="M12 4l9 16H3z"/><path d="M12 10v4M12 17v.01"/>',info:'<circle cx="12" cy="12" r="8.5"/><path d="M12 11v5M12 8v.01"/>',
 fest:'<rect x="5.5" y="11" width="13" height="9" rx="1"/><path d="M8.5 11V8a3.5 3.5 0 017 0v3"/>',
 weiter:'<circle cx="6" cy="6" r="2.5"/><circle cx="6" cy="18" r="2.5"/><circle cx="18" cy="8" r="2.5"/><path d="M6 8.5v7M18 10.5c0 4-4 5.5-9.5 6.5"/>',
 zu:'<path d="M6 6l12 12M18 6L6 18"/>',macaus:'<path d="M5 6h14v9H5zM3 18h18M4 3l16 16"/>'};
const ic=(n,t)=>`<svg class="ic" viewBox="0 0 24 24" ${t?`role="img" aria-label="${esc(t)}"`:'aria-hidden="true"'}>${t?`<title>${esc(t)}</title>`:''}${I[n]}</svg>`;
let D=null,M=null,S=null,WAHL=null,SORT='zeit',UNDO=null;const SAETZE=new Set(['altholz']);
async function ruf(weg,daten){let a;try{a=await fetch(weg,daten===undefined?{}:{method:'POST',headers:{'X-Aufnahme':'1'},body:JSON.stringify(daten)})}catch(e){throw Error(MAC?'Das Programm auf dem Mac antwortet nicht.':'Keine Verbindung zu Neurolign.')}
 let j={};try{j=await a.json()}catch(e){}if(!a.ok)throw Object.assign(Error(j.fehler||`Fehler ${a.status}`),{mac:j.mac});return j}

/* ---------------------------------------------------------------- Daten heute */
const kname=s=>{const k=D&&D.klassen.find(x=>x.schluessel===(ALIAS[s]||s));return k?k.name:s};
const kid=id=>{const k=D.klassen.find(x=>x.id===+id);return k?k.name:`Klasse ${id}`};
function malDaten(){
 const B=D.balken,su=D.summen,ob=t=>Object.values(su[t]).reduce((a,b)=>a+b,0),gesamt=TEILE.reduce((a,t)=>a+ob(t),0)||1;
 const fertig=B.reduce((a,b)=>a+b.fertig,0),offen=B.filter(b=>b.teil!=='raus').reduce((a,b)=>a+b.offen,0);
 $('dsumme').textContent=`${zahl(fertig)} Fotos bestätigt, ${zahl(offen)} offen`;
 $('teilleiste').setAttribute('aria-label',TEILE.map(t=>`${TEIL[t]} ${ob(t)} Objekte`).join(', '));
 $('teilleiste').innerHTML=`<div class="leiste">${TEILE.map(t=>`<i class="t-${t}" style="flex:${ob(t)}"></i>`).join('')}</div>
  <div class="legende">${TEILE.map(t=>`<span><i class="t-${t}"></i>${TEIL[t]} <b>${zahl(ob(t))}</b> <small>${Math.round(ob(t)/gesamt*100)} %</small></span>`).join('')}</div>`;
 $('hinweise').innerHTML=D.hinweise.map(h=>`<li class="${h.stufe}">${ic(h.stufe==='ok'?'ok':h.stufe==='warn'?'warn':'info')}<span>${esc(h.text)}</span></li>`).join('');
 const V=Object.entries(D.vorschlag);
 $('vorschlag').hidden=!V.length&&!UNDO;
 const anteil=w=>{let tr=0,va=0;for(const b of B){const t=w[b.id]||b.teil,n=Object.values(b.objekte).reduce((a,c)=>a+c,0);if(t==='train')tr+=n;if(t==='val')va+=n}return tr+va?Math.round(va/(tr+va)*100):0};
 $('vorschlag').innerHTML=V.length?`<h3>Vorschlag Aufteilung <small>Prüfung ${anteil({})} % → ${anteil(D.vorschlag)} % der Objekte</small></h3><ul>${V.map(([b,t])=>{const alt=B.find(x=>x.id===b).teil;return `<li><b>${esc(b)}</b> <span class="tag t-${alt}">${TEIL[alt]}</span> → <span class="tag t-${t}">${TEIL[t]}</span></li>`}).join('')}</ul>
  <button type="button" class="sy" id="vuebernehmen" title="Vorschlag übernehmen" aria-label="Vorschlag übernehmen">${ic('ok')}</button>`
  :UNDO?`<button type="button" class="sy" id="vzurueck" title="Aufteilung zurück" aria-label="Aufteilung zurück">${ic('zurueck')}</button>`:'';
 // Klassen je Teil: Zahlen mit Balken, Anteil Prüfung
 const ids=[...new Set(TEILE.flatMap(t=>Object.keys(su[t])))].sort((a,b)=>TEILE.reduce((s,t)=>s+(su[t][b]||0)-(su[t][a]||0),0));
 const max=Math.max(1,...ids.map(i=>TEILE.reduce((s,t)=>s+(su[t][i]||0),0)));
 $('klassen').innerHTML=`<caption class="nurvor">Objekte je Klasse und Teil</caption><thead><tr><th>Klasse</th><th class="spark"><span class="nurvor">Verteilung</span></th>${TEILE.map(t=>`<th><span class="tag t-${t}">${TEIL[t]}</span></th>`).join('')}<th>Anteil Prüfung</th></tr></thead><tbody>${ids.map(i=>{
  const tr=su.train[i]||0,va=su.val[i]||0,te=su.test[i]||0,a=tr+va?va/(tr+va):0,wenig=tr<30;
  return `<tr><td>${esc(kid(i))}</td><td class="spark"><span class="leiste klein" style="width:${Math.max(4,(tr+va+te)/max*100)}%">${TEILE.map(t=>`<i class="t-${t}" style="flex:${su[t][i]||0}"></i>`).join('')}</span></td>
   <td class="${wenig?'wenig':''}" ${wenig?'title="Unter 30 im Training"':''}>${zahl(tr)}</td><td>${zahl(va)}</td><td>${zahl(te)}</td><td class="${tr+va>=10&&(a<.1||a>.35)?'warn':''}">${tr+va?Math.round(a*100)+' %':'–'}</td></tr>`}).join('')}</tbody>`;
 const fd=document.activeElement&&document.activeElement.dataset.b;
 $('balkensum').innerHTML=`Balken <small>${zahl(B.length)}${V.length?`, ${zahl(V.length)} mit Vorschlag`:''}</small>`;
 $('balken').innerHTML=`<caption class="nurvor">Balken</caption><thead><tr><th>Balken</th><th>Bestätigt</th><th>Offen</th><th>Objekte</th><th>Teil</th></tr></thead><tbody>${B.map(b=>{
  const n=Object.values(b.objekte).reduce((a,c)=>a+c,0),neu=D.vorschlag[b.id];
  return `<tr class="${b.fertig?'':'ohne'}"><td>${esc(b.id)}</td><td>${zahl(b.fertig)}</td><td>${zahl(b.offen)}</td><td>${zahl(n)}</td><td>${b.fest
   ?`<span class="festteil"><span class="tag t-${b.teil}">${TEIL[b.teil]}</span>${ic('fest','Schon trainiert, Teil bleibt')}</span>`
   :`<select data-b="${esc(b.id)}" class="t-${b.teil}${neu?' vorgeschlagen':''}" aria-label="Teil von ${esc(b.id)}" ${neu?`title="Vorschlag: ${TEIL[neu]}"`:''}>${Object.entries(TEIL).map(([k,x])=>`<option value="${k}" ${k===b.teil?'selected':''}>${x}</option>`).join('')}</select>`}</td></tr>`}).join('')}</tbody>`;
 if(fd)document.querySelector(`[data-b="${fd}"]`)?.focus();
}
async function teile(liste){for(const [b,t] of liste)await ruf('/api/teil',{balken:b,teil:t});D=await ruf('/api/daten');malDaten();malModelle()}
$('balken').onchange=async e=>{const b=e.target.dataset.b;if(!b)return;const alt=D.balken.find(x=>x.id===b).teil;UNDO=[[b,alt]];
 try{await teile([[b,e.target.value]])}catch(x){$('nfehler').textContent=x.message;D=await ruf('/api/daten');malDaten()}};
$('vorschlag').onclick=async e=>{const k=e.target.closest('button');if(!k)return;
 try{if(k.id==='vuebernehmen'){const V=Object.entries(D.vorschlag);UNDO=V.map(([b])=>[b,D.balken.find(x=>x.id===b).teil]);await teile(V)}
  else if(k.id==='vzurueck'){const u=UNDO;UNDO=null;await teile(u)}}catch(x){$('nfehler').textContent=x.message}};

/* ---------------------------------------------------------------- Modelle */
const guete=e=>(e.haerte||e.pruef)?.gesamt?.map;
const vergleichbar=e=>!!(e.haerte&&D&&D.haerte_id&&e.haertemenge&&e.haertemenge.id===D.haerte_id);
const datum=s=>s?new Date(s*1000).toLocaleString('de-DE',{day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit'}):'–';
function spalten(){// die häufigsten Klassen im Training heute, als Spalten der Fähigkeiten
 if(!D)return[];const tr=D.summen.train;return Object.keys(tr).sort((a,b)=>tr[b]-tr[a]).slice(0,4).map(i=>D.klassen.find(k=>k.id===+i)).filter(Boolean).map(k=>k.schluessel)}
function klasseVon(e,s){const q=e.haerte||e.pruef;if(!q)return null;return q.klassen[s]||Object.entries(q.klassen).find(([k])=>ALIAS[k]===s)?.[1]||null}
function standLeiste(v){const z=v.zahl,n=Object.values(z).reduce((a,b)=>a+b,0)||1;
 return `<span class="leiste stand" role="img" aria-label="${Object.entries(z).filter(([,c])=>c).map(([k,c])=>`${c} ${ZUST[k]}`).join(', ')}">${Object.entries(z).filter(([,c])=>c).map(([k,c])=>`<i class="z-${k}" style="flex:${c}"></i>`).join('')}</span>`}
/* Kreuzvalidierung (Jan 30.11.2026): die vier Läufe einer Art (kreuz-g1-standard ... kreuz-g4-standard) sind eine Zeile mit
   Mittelwerten, aufklappbar. Einzeln sagen sie wenig, zusammen zeigen sie die Streuung über die Balkengruppen. */
const KREUZ=/^kreuz-g\d+-(.+)$/;let OFFEN=new Set;
const mittel=a=>a.length?a.reduce((x,y)=>x+y,0)/a.length:null;
function gruppe(art,glieder){const vg=glieder.every(vergleichbar),q=x=>x.haerte||x.pruef;
 const kl=s=>{const w=glieder.map(e=>klasseVon(e,s)).filter(Boolean);return w.length?{r:mittel(w.map(k=>k.r)),p:mittel(w.map(k=>k.p)),objekte:w[0].objekte,von:Math.min(...w.map(k=>k.r)),bis:Math.max(...w.map(k=>k.r)),n:w.length}:null};
 return{gruppe:true,name:'kreuz-'+art,art,glieder,zeit:Math.max(...glieder.map(e=>e.zeit||0)),eltern:[...new Set(glieder.map(e=>e.eltern))].join(', '),
  fotos:glieder.map(e=>Object.keys(e.stand.fotos).length),map:mittel(glieder.map(guete).filter(x=>x!=null)),vg,kl}}
function malModelle(){
 if(!M)return;const cols=spalten(),arten={},oben=[];
 for(const e of M.modelle){const m=KREUZ.exec(e.name);if(m)(arten[m[1]]=arten[m[1]]||[]).push(e);else oben.push(e)}
 for(const [a,g] of Object.entries(arten))if(g.length>1)oben.push(gruppe(a,g.sort((x,y)=>x.name.localeCompare(y.name))));else oben.push(...g);
 const gw=x=>x.gruppe?x.map:guete(x),vgl=x=>x.gruppe?x.vg:vergleichbar(x),kw=(x,s)=>x.gruppe?x.kl(s):klasseVon(x,s);
 oben.sort(SORT==='guete'?(a,b)=>(vgl(b)-vgl(a))||((gw(b)??-1)-(gw(a)??-1)):(a,b)=>(b.zeit||0)-(a.zeit||0));
 const best={};for(const s of cols){let w=-1;for(const e of oben.filter(vgl)){const k=kw(e,s);if(k&&k.r>w){w=k.r;best[s]=e.name}}}
 $('mstand').innerHTML=M.mac?`${zahl(M.modelle.length)} Modelle`:`${ic('macaus','Mac nicht erreichbar')}<span>Stand vom ${M.stand_vom?new Date(M.stand_vom).toLocaleString('de-DE',{day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit'}):'–'}</span>`;
 const fs=document.activeElement&&(document.activeElement.dataset.m||document.activeElement.dataset.g),fa=document.activeElement&&document.activeElement.dataset.g?'g':'m';
 const zelle=(k,s,name,g)=>`<td class="zelle ${best[s]===name?'best':''}" style="--q:${k?k.r:0}" title="${k?(g?`Mittel aus ${k.n} Läufen: Recall ${dez(k.r)} (${dez(k.von)} bis ${dez(k.bis)}) · Precision ${dez(k.p)} · ${k.objekte} Objekte`:`Recall ${dez(k.r)} · Precision ${dez(k.p)} · ${k.objekte} Objekte`):'Klasse nicht im Modell'}">${k?dez(k.r):'<span class="nichts">–</span>'}${k&&g?`<span class="spanne" style="--a:${k.von};--b:${k.bis}" aria-hidden="true"></span>`:''}</td>`;
 const zeile=(e,glied)=>{const vg=vergleichbar(e);
  return `<tr class="${e.name===WAHL?'gewaehlt':''} ${vg?'':'fremd'} ${glied?'glied':''}"><td><button type="button" class="mname" data-m="${esc(e.name)}" aria-pressed="${e.name===WAHL}">${esc(glied?e.name.replace(/^kreuz-(g\d+)-.*$/,'$1'):e.name)}</button>${glied?'':`<small>${datum(e.zeit)}</small>`}</td>
   <td>${esc(e.eltern)}</td><td>${zahl(Object.keys(e.stand.fotos).length)}${standLeiste(e.vergleich)}</td>
   <td class="guete" ${vg?'':'title="Andere Prüfmenge, nicht vergleichbar"'}>${dez(guete(e),3)}</td>
   ${cols.map(s=>zelle(klasseVon(e,s),s,e.name,false)).join('')}</tr>`};
 $('liste').innerHTML=`<caption class="nurvor">Modelle. Güte und Klassen: Recall auf dem Härtetest, blass auf einer anderen Prüfmenge. Kreuzvalidierung als Mittel über vier Läufe, aufklappbar.</caption><thead><tr>
  <th><button type="button" class="sort" data-sort="zeit" aria-pressed="${SORT==='zeit'}">Modell</button></th><th>Start</th><th title="Fotos im Modell; Leiste: Stand gegen heute">Fotos</th>
  <th><button type="button" class="sort" data-sort="guete" aria-pressed="${SORT==='guete'}" title="Masken-mAP50-95 auf dem Härtetest">Güte</button></th>
  ${cols.map(s=>`<th title="Recall auf dem Härtetest: Anteil der Objekte, die das Modell findet">${esc(kname(s))} <small>R</small></th>`).join('')}</tr></thead><tbody>${oben.map(x=>{
  if(!x.gruppe)return zeile(x,false);const auf=OFFEN.has(x.art)||x.glieder.some(e=>e.name===WAHL),fv=Math.min(...x.fotos),fb=Math.max(...x.fotos);
  return `<tr class="kreuz ${x.vg?'':'fremd'}"><td><button type="button" class="mname kgruppe" data-g="${esc(x.art)}" aria-expanded="${auf}" title="${auf?'Einzelläufe zuklappen':'Einzelläufe aufklappen'}"><svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg>${esc(x.name)} <small class="anzahl">${x.glieder.length}</small></button><small>${datum(x.zeit)}</small></td>
   <td>${esc(x.eltern)}</td><td title="Fotos je Lauf">${fv===fb?zahl(fv):`${zahl(fv)}–${zahl(fb)}`}</td><td class="guete" title="Mittel aus ${x.glieder.length} Läufen">${dez(x.map,3)}</td>
   ${cols.map(s=>zelle(x.kl(s),s,x.name,true)).join('')}</tr>${auf?x.glieder.map(e=>zeile(e,true)).join(''):''}`}).join('')}</tbody>`;
 if(fs)document.querySelector(`[data-${fa}="${CSS.escape(fs)}"]`)?.focus();
 const b=Object.entries(best);$('bester').innerHTML=b.length?'Bestes je Klasse auf dem Härtetest: '+b.map(([s,n])=>`${esc(kname(s))} <b>${esc(n)}</b>`).join(', '):'';
 malStart();malDetail();
}
$('liste').onclick=e=>{const s=e.target.closest('[data-sort]');if(s){SORT=s.dataset.sort;return malModelle()}
 const g=e.target.closest('[data-g]');if(g){const a=g.dataset.g;if(OFFEN.has(a)||g.getAttribute('aria-expanded')==='true'){OFFEN.delete(a);if(WAHL&&KREUZ.exec(WAHL)?.[1]===a)WAHL=null}else OFFEN.add(a);return malModelle()}
 const m=e.target.closest('[data-m]');if(m){WAHL=WAHL===m.dataset.m?null:m.dataset.m;malModelle();if(WAHL)$('detail').scrollIntoView({block:'nearest',behavior:'smooth'})}};

function kurve(w,beste){if(w.length<2)return'';const b=240,h=48,mx=Math.max(...w)||1,x=i=>i/(w.length-1)*b,y=v=>h-2-v/mx*(h-6);
 const i=beste?beste-1:w.indexOf(Math.max(...w));
 return `<svg class="kurve" viewBox="0 0 ${b} ${h}" role="img" aria-label="Güte je Epoche, beste Epoche ${i+1} mit ${dez(w[i],3)}"><polyline points="${w.map((v,j)=>`${x(j).toFixed(1)},${y(v).toFixed(1)}`).join(' ')}"/><circle cx="${x(i)}" cy="${y(w[i])}" r="3"/></svg>`}
function kette(e){const n={};for(const x of M.modelle)n[x.name]=x;const k=[e.name];let p=e.eltern,i=0;while(p&&i++<20){k.unshift(p);p=n[p]?.eltern}
 return k.map(x=>n[x]&&x!==e.name?`<button type="button" class="glied" data-m="${esc(x)}">${esc(x)}</button>`:`<span class="glied${x===e.name?' selbst':''}">${esc(x)}</span>`).join('<span class="pfeil" aria-hidden="true">›</span>')}
function malDetail(){
 const e=M&&M.modelle.find(x=>x.name===WAHL);$('detail').hidden=!e;if(!e){$('detail').innerHTML='';return}
 const zeilen=q=>q?Object.entries(q.klassen).sort((a,b)=>b[1].objekte-a[1].objekte):[];
 const klassen=[...new Set([...zeilen(e.pruef),...zeilen(e.haerte)].map(([k])=>k))];
 const balken={};for(const [f,z] of Object.entries(e.vergleich.fotos)){const b=f.split('_')[0];(balken[b]=balken[b]||[]).push([f,z])}
 const teilVon=f=>(e.stand.fotos[f]||D.jetzt[f]||{}).teil;
 const menge=m=>m?`${m.balken.map(esc).join(', ')}${m.fremde?` und ${zahl(m.fremde)} fremde Bilder`:''}`:'–';
 const z=e.vergleich.zahl,seit=['geaendert','teil','neu','weg'].filter(k=>z[k]).map(k=>`${z[k]} ${ZUST[k]}`).join(', ');
 $('detail').innerHTML=`<div class="dkopf"><h3>${esc(e.name)}</h3>
  <button type="button" class="sy" id="weiter" title="Mit heutigen Daten weitertrainieren" aria-label="Mit heutigen Daten weitertrainieren" ${S&&!S.mac_aus&&!laeuft()?'':'disabled'}>${ic('weiter')}</button>
  <button type="button" class="sy" id="dzu" title="Schließen" aria-label="Schließen">${ic('zu')}</button></div>
  <p class="stamm">${kette(e)}</p>
  <dl class="eck"><div><dt>Trainiert</dt><dd>${datum(e.zeit)}</dd></div><div><dt>Epochen</dt><dd>${e.gelaufen}${e.epochen&&e.gelaufen<e.epochen?` von ${e.epochen}`:''}${e.beste?`, beste ${e.beste}`:''}</dd></div>
   <div><dt>Prüfung</dt><dd>${menge(e.pruefmenge)}</dd></div><div><dt>Härtetest</dt><dd>${menge(e.haertemenge)}${e.haerte&&!vergleichbar(e)?' <span class="warn">(anderer als heute)</span>':''}</dd></div>
   <div><dt>Datensätze</dt><dd>${esc((e.saetze.length?e.saetze:['altholz']).join(', '))}${e.stand.fremde?`, ${zahl(e.stand.fremde)} fremde Bilder`:''}</dd></div><div><dt>Verlauf</dt><dd>${kurve(e.kurve,e.beste)}</dd></div></dl>
  <h4>Fähigkeit je Klasse</h4><div class="breit" tabindex="0" role="region" aria-label="Fähigkeit je Klasse"><table class="zahlen faehig"><thead><tr><th rowspan="2">Klasse</th><th colspan="3">Prüfung</th><th colspan="3">Härtetest</th></tr><tr>${'<th>Objekte</th><th title="Recall: Anteil der Objekte, die das Modell findet">R</th><th title="Precision: Anteil der Funde, die stimmen">P</th>'.repeat(2)}</tr></thead><tbody>${klassen.map(k=>{
   const p=e.pruef?.klassen[k],h=e.haerte?.klassen[k],c=x=>x?`<td class="${x.objekte<10?'klein':''}" ${x.objekte<10?'title="Unter 10 Objekte, Zahl kaum aussagekräftig"':''}>${zahl(x.objekte)}</td><td class="zelle" style="--q:${x.r}">${dez(x.r)}</td><td class="zelle" style="--q:${x.p}">${dez(x.p)}</td>`:'<td>–</td><td>–</td><td>–</td>';
   return `<tr><td>${esc(kname(k))}</td>${c(p)}${c(h)}</tr>`}).join('')}</tbody></table></div>
  <h4>Datenstand</h4><p class="leise">${e.stand.quelle?(seit?`Seit dem Training: ${seit}.`:'Daten unverändert seit dem Training.'):'Labelstand nicht festgehalten, nur Fotos und Teile.'}</p>
  <p class="legende">${Object.keys(ZUST).filter(k=>z[k]).map(k=>`<span><i class="z-${k}"></i>${ZUST[k]} <b>${z[k]}</b></span>`).join('')}</p>
  <div class="raster" role="list">${Object.entries(balken).sort().map(([b,fs])=>`<div class="rzeile" role="listitem"><span class="rb">${esc(b)}</span><span class="tag t-${teilVon(fs[0][0])}">${TEIL[teilVon(fs[0][0])]||''}</span><span class="fotos">${fs.sort().map(([f,s])=>`<i class="z-${s}" title="${esc(f)}: ${ZUST[s]}"></i>`).join('')}</span></div>`).join('')}</div>`;
}
$('detail').onclick=e=>{const k=e.target.closest('button');if(!k)return;
 if(k.id==='dzu'){const w=WAHL;WAHL=null;malModelle();document.querySelector(`[data-m="${CSS.escape(w)}"]`)?.focus();return}
 if(k.id==='weiter'){$('start').value=WAHL;malStart();$('neu').scrollIntoView({block:'nearest',behavior:'smooth'});$('start').focus();return}
 if(k.dataset.m){WAHL=k.dataset.m;malModelle()}};

/* ---------------------------------------------------------------- Neues Training und laufender Lauf */
const laeuft=()=>S&&S.lauf&&['bauen','training','pruefen','haerte'].includes(S.lauf.status);
function malStart(){
 const sel=$('start'),alt=sel.value,eigene=M?M.modelle.map(e=>e.name):[];
 const html=`<optgroup label="Grundmodell">${['yolo11n-seg','yolo11s-seg','yolo11m-seg'].map(n=>`<option>${n}</option>`).join('')}</optgroup>${eigene.length?`<optgroup label="Weitertrainieren">${eigene.map(n=>`<option>${esc(n)}</option>`).join('')}</optgroup>`:''}`;
 if(sel.dataset.h!==html){sel.innerHTML=html;sel.dataset.h=html;sel.value=alt||(eigene.includes('kodytek-seg1-n1280')?'kodytek-seg1-n1280':'yolo11n-seg')}
 if(!S){$('los').innerHTML=ic('los');$('los').disabled=true;return}
 const A=S.altholz,R=[{id:'altholz',name:'Altholz',train:A.train,val:A.val},...S.saetze],fk=document.activeElement&&document.activeElement.dataset.s;
 const h=R.map(x=>`<label><input type="checkbox" data-s="${esc(x.id)}" ${SAETZE.has(x.id)?'checked':''} ${laeuft()?'disabled':''}><span>${esc(x.name)}</span><small>${zahl(x.train+x.val)} Bilder</small></label>`).join('');
 if($('saetze').dataset.h!==h){$('saetze').innerHTML='<legend>Daten</legend>'+h;$('saetze').dataset.h=h}
 if(fk)document.querySelector(`[data-s="${fk}"]`)?.focus();
 const W=R.filter(x=>SAETZE.has(x.id)),sum=t=>W.reduce((n,x)=>n+x[t],0),ok=W.length&&sum('train')&&sum('val')&&!(SAETZE.has('altholz')&&!A.val);
 const test=D?Object.values(D.jetzt).filter(f=>f.teil==='test').length:0;
 $('nsumme').textContent=!W.length?'Mindestens einen Datensatz wählen.':SAETZE.has('altholz')&&!A.val?'Für die Prüfung fehlt ein fertiger Balken auf Prüfung.':`Training ${zahl(sum('train'))}, Prüfung ${zahl(sum('val'))} Fotos${test&&SAETZE.has('altholz')?`, Härtetest ${zahl(test)}`:''}.`;
 const l=laeuft();$('los').disabled=S.mac_aus||(!l&&!ok);$('los').innerHTML=ic(l?'stopp':'los');
 $('los').setAttribute('aria-label',l?'Training abbrechen':'Training starten');$('los').title=l?'Training abbrechen':'Training starten';
 $('start').disabled=$('dauer').disabled=l;
 const L=S.lauf;if(!L){$('lauf').innerHTML='';return}
 const t={bauen:'Datensatz wird gebaut',training:`Epoche ${L.epoche} von ${L.epochen}`,pruefen:'Prüfung nur auf Altholz',haerte:'Härtetest',fertig:'Fertig',fehler:'Fehlgeschlagen',abgebrochen:'Abgebrochen'}[L.status];
 const w=L.werte.map(x=>x.map).filter(x=>x!=null);
 $('lauf').innerHTML=`<p role="status"><b>${esc(L.name)}</b> ${t}</p>${['bauen','training'].includes(L.status)?`<progress max="${L.epochen}" value="${L.epoche}" aria-label="Epochen"></progress>`:''}${kurve(w)}${L.fehler?`<p class="fehler">${esc(L.fehler)}</p>`:''}`;
}
$('saetze').onchange=e=>{const s=e.target.dataset.s;e.target.checked?SAETZE.add(s):SAETZE.delete(s);malStart()};
$('start').onchange=malStart;
$('neu').onsubmit=async e=>{e.preventDefault();$('nfehler').textContent='';
 try{S=await ruf(laeuft()?'/api/abbrechen':'/api/training',laeuft()?{}:{saetze:[...SAETZE],start:$('start').value,epochen:+$('dauer').value});malStart()}catch(x){fehler(x)}};
function fehler(x){if(x.mac===false){S=S||{altholz:{train:0,val:0},saetze:[],lauf:null};S.mac_aus=true;$('nfehler').innerHTML=`<span role="img" title="${esc(x.message)}" aria-label="${esc(x.message)}">${I.macaus?`<svg class="ic macaus" viewBox="0 0 24 24" aria-hidden="true">${I.macaus}</svg>`:''}</span>`;$('neu').classList.add('ohnemac');malStart()}
 else $('nfehler').textContent=x.message}

let vorher=null;
async function puls(){try{if(document.activeElement.tagName!=='SELECT'){S=await ruf('/api/training');S.mac_aus=false;$('neu').classList.remove('ohnemac');if($('nfehler').querySelector('.macaus'))$('nfehler').textContent='';
  const jetzt=S.lauf&&S.lauf.status;if(vorher&&['bauen','training','pruefen','haerte'].includes(vorher)&&jetzt==='fertig'){M=await ruf('/api/modelle');WAHL=S.lauf.name;D=await ruf('/api/daten');malDaten();malModelle()}vorher=jetzt;malStart()}}
 catch(x){fehler(x)}setTimeout(puls,3000)}
malStart();
(async()=>{const d=ruf('/api/daten'),m=ruf('/api/modelle');puls();
 try{D=await d;malDaten()}catch(x){$('nfehler').textContent=x.message}
 try{M=await m;malModelle()}catch(x){$('nfehler').textContent=x.message}})();
