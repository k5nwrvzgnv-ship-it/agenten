/* Sitzung in jeder Seite (anmeldung.py, nur mit --anmeldung auf dem Server; sonst antwortet /api/konto 404 und hier
   passiert nichts). (1) Läuft die Sitzung ab, führt jede Antwort 401 zurück zur Anmeldung, danach zurück hierher.
   (2) Kontoknopf rechts im Kopf: Passkeys dieses Kontos (dieses Gerät markiert), Gerät hinzufügen, entfernen, abmelden. */
(()=>{'use strict';
const roh=window.fetch.bind(window);let weg=false;
window.fetch=async(...a)=>{const r=await roh(...a);
 if(r.status==401&&!weg){try{if((await r.clone().json()).anmelden){weg=true;location.href='/anmelden?weiter='+encodeURIComponent(location.pathname+location.search)}}catch(e){}}
 return r};
const b2a=s=>{const b=atob(s.replace(/-/g,'+').replace(/_/g,'/')+'==='.slice((s.length+3)%4));return Uint8Array.from(b,c=>c.charCodeAt(0)).buffer};
const a2b=a=>btoa(String.fromCharCode(...new Uint8Array(a))).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'');
const esc=s=>String(s).replace(/[&<>"]/g,c=>'&#'+c.charCodeAt(0)+';');
const ls=(k,v)=>{try{if(v===undefined)return localStorage.getItem(k);if(v===null)localStorage.removeItem(k);else localStorage.setItem(k,v)}catch(e){return null}};
const ua=navigator.userAgent,geraet=/iPhone|iPad/.test(ua)?'Face ID':/Macintosh/.test(ua)?'Touch ID':/Windows/.test(ua)?'Windows Hello':'Passkey';
const IC={face:'<path d="M7 3H5a2 2 0 0 0-2 2v2M17 3h2a2 2 0 0 1 2 2v2M7 21H5a2 2 0 0 1-2-2v-2"/><path d="M9 9v1.5M15 9v1.5M12 9v4.2h-1M9.2 16.2a4.4 4.4 0 0 0 5.6 0"/><path d="M19 15v6M16 18h6"/>',
 weg:'<path d="M14 4h4a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-4M9 16l-4-4 4-4M5 12h10"/>',zur:'<path d="M9 14 4 9l5-5"/><path d="M4 9h10.5a5.5 5.5 0 0 1 0 11H11"/>',
 eimer:'<path d="M4 7h16M10 11v6M14 11v6M6 7l1 12a2 2 0 0 0 2 2h6a2 2 0 0 0 2-2l1-12M9 7V4h6v3"/>'};
const ic=n=>`<svg viewBox="0 0 24 24" aria-hidden="true">${IC[n]}</svg>`;
const stil=`.nlk{margin-left:auto;flex:none;width:34px;height:34px;min-height:34px;padding:0;border-radius:50%;display:grid;place-items:center;background:#1d1d1f;border:1px solid #343437;color:#fff;font:600 14px/1 "Familjen Grotesk",system-ui,sans-serif;text-transform:uppercase;cursor:pointer;position:relative}
.nlk:hover{background:#343437}.nlk[aria-expanded=true]{border-color:#fff}
.nlk::after{content:"";position:absolute;right:-1px;bottom:-1px;width:9px;height:9px;border-radius:50%;background:#00e0ea;box-shadow:0 0 0 2px #000;opacity:0}.nlk.pk::after{opacity:1}
.weg-nav~.nlk,.ich~.nlk{margin-left:12px}
@media(max-width:800px){body>header:not(.kopf){position:relative;padding-right:58px}body>header:not(.kopf)>.nlk{position:absolute;top:10px;right:12px;margin:0}}
#nlkonto{position:fixed;inset:52px 12px auto auto;margin:0;width:min(320px,calc(100vw - 24px));background:#0d0d0e;color:#e8e8ea;border:1px solid #343437;border-radius:6px;padding:14px;box-shadow:0 12px 32px #000c;font:400 14px/1.4 "Familjen Grotesk",system-ui,sans-serif}
#nlkonto b{display:block;color:#fff;font-weight:500;font-size:15px;margin-bottom:8px}
#nlkonto ul{list-style:none;padding:0;margin:0 0 12px;display:grid;gap:2px}
#nlkonto li{display:grid;grid-template-columns:14px minmax(0,1fr) auto;gap:8px;align-items:center;min-height:40px;border-bottom:1px solid #1d1d1f}
#nlkonto li i{width:8px;height:8px;border-radius:50%;background:#343437}#nlkonto li.hier i{background:#00e0ea}
#nlkonto small{color:#a3a3a9;display:block;font-size:12px;font-variant-numeric:tabular-nums}
#nlkonto .zeile{display:flex;gap:8px;justify-content:flex-end}
#nlkonto button{width:40px;height:40px;min-height:40px;padding:0;display:grid;place-items:center;background:#1d1d1f;border:1px solid transparent;border-radius:3px;color:#e8e8ea;cursor:pointer}
#nlkonto button:hover{background:#343437}#nlkonto button.rot:hover{color:#ff7b7b}
#nlkonto svg{width:20px;height:20px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
#nlkonto p{color:#ff7b7b;margin:0 0 8px}#nlkonto p:empty{display:none}`;
async function post(w,d){const a=await roh(w,{method:'POST',headers:{'X-Aufnahme':'1','Content-Type':'application/json'},body:JSON.stringify(d||{})});let j={};try{j=await a.json()}catch(e){}if(!a.ok)throw new Error(j.fehler||'Ging nicht.');return j}
const datum=t=>new Date(t*1000).toLocaleDateString('de-DE',{day:'2-digit',month:'2-digit',year:'2-digit'});
async function start(){let k;try{const a=await roh('/api/konto');if(!a.ok)return;k=await a.json()}catch(e){return}
 const kopf=document.querySelector('header');if(!kopf)return;
 const st=document.createElement('style');st.textContent=stil;document.head.append(st);
 const kn=document.createElement('button');kn.className='nlk';kn.type='button';kn.textContent=k.name.charAt(0);
 kn.setAttribute('aria-label','Konto '+k.name);kn.title=k.name;kn.setAttribute('aria-expanded','false');kn.setAttribute('aria-controls','nlkonto');
 const pop=document.createElement('div');pop.id='nlkonto';pop.setAttribute('popover','');pop.setAttribute('role','dialog');pop.setAttribute('aria-label','Konto');
 kopf.append(kn);document.body.append(pop);
 /* rechts an den Rand: steht davor nichts, das nach rechts schiebt, schiebt der Knopf selbst (Prüfer 01.12.2026) */
 const rand=()=>{if(getComputedStyle(kn).position=='absolute')return;kn.style.marginLeft='';const r=kopf.getBoundingClientRect(),k=kn.getBoundingClientRect(),pr=parseFloat(getComputedStyle(kopf).paddingRight)||0;if(r.right-pr-k.right>24)kn.style.marginLeft='auto'};
 rand();addEventListener('resize',rand);
 const hier=()=>ls('nl-passkey-id');
 let zurueck=null;
 function bau(liste,fehler){kn.classList.toggle('pk',liste.some(p=>p.id==hier()));
  pop.innerHTML=`<b>${esc(k.name.charAt(0).toUpperCase()+k.name.slice(1))}</b><p role="alert">${esc(fehler||'')}</p><ul>${liste.map(p=>`<li class="${p.id==hier()?'hier':''}"><i aria-hidden="true"></i><span>${esc(p.geraet)}${p.id==hier()?'<span class="nurvor"> (dieses Gerät)</span>':''}<small>${datum(p.seit)}${p.zuletzt?' · zuletzt '+datum(p.zuletzt):''}</small></span><button class="rot" data-weg="${esc(p.id)}" aria-label="Passkey ${esc(p.geraet)} entfernen" title="Entfernen">${ic('eimer')}</button></li>`).join('')}</ul>`+
   `<div class="zeile">${zurueck?`<button data-zur aria-label="Entfernen rückgängig" title="Rückgängig">${ic('zur')}</button>`:''}${window.PublicKeyCredential&&!liste.some(p=>p.id==hier())?`<button data-neu aria-label="${geraet} einrichten" title="${geraet} einrichten">${ic('face')}</button>`:''}<button data-ab aria-label="Abmelden" title="Abmelden">${ic('weg')}</button></div>`}
 bau(k.passkeys);
 kn.onclick=()=>pop.togglePopover();
 pop.addEventListener('toggle',e=>kn.setAttribute('aria-expanded',String(e.newState=='open')));
 pop.onclick=async e=>{const b=e.target.closest('button');if(!b)return;
  try{if(b.dataset.weg){const j=await post('/api/konto/passkey-weg',{id:b.dataset.weg});zurueck={id:b.dataset.weg,hier:b.dataset.weg==hier()};if(zurueck.hier){ls('nl-passkey-id',null);ls('nl-passkey',null)}k.passkeys=j.passkeys;bau(j.passkeys);pop.querySelector('[data-zur]').focus()}
   else if(b.hasAttribute('data-zur')){const j=await post('/api/konto/passkey-zurueck');if(zurueck&&zurueck.hier){ls('nl-passkey',k.name);ls('nl-passkey-id',zurueck.id)}zurueck=null;k.passkeys=j.passkeys;bau(j.passkeys);kn.focus()}
   else if(b.hasAttribute('data-neu')){const o=await post('/api/konto/passkey-optionen');
    const c=await navigator.credentials.create({publicKey:{...o,challenge:b2a(o.challenge),user:{...o.user,id:b2a(o.user.id)},excludeCredentials:o.excludeCredentials.map(x=>({...x,id:b2a(x.id)}))}});
    const j=await post('/api/konto/passkey',{antwort:{id:c.id,clientDataJSON:a2b(c.response.clientDataJSON),attestationObject:a2b(c.response.attestationObject)}});
    ls('nl-passkey',k.name);ls('nl-passkey-id',c.id);k.passkeys=j.passkeys;bau(j.passkeys)}
   else if(b.hasAttribute('data-ab')){await post('/api/abmelden');location.href='/anmelden?weiter='+encodeURIComponent(location.pathname+location.search)}}
  catch(x){bau(k.passkeys,x&&x.name=='NotAllowedError'?'Abgebrochen.':x&&x.name=='InvalidStateError'?'Schon eingerichtet.':x.message)}};
}
if(document.readyState=='loading')addEventListener('DOMContentLoaded',start);else start();
})();
