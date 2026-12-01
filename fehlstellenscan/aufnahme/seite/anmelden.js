/* Anmeldung (anmeldung.py): Passkey mit dem Gerät (Face ID, Touch ID, Windows Hello) oder Passwort. Nach dem
   Passwort bietet die Seite einmal an, das Gerät als Schlüssel einzurichten. Merker im Browser: nl-passkey = Name,
   wenn auf diesem Gerät eingerichtet (dann ist der Scanner der erste Weg, sonst das Passwort). */
'use strict';
const $=i=>document.getElementById(i),an=$('an'),meld=$('meldung');
const weiter=(()=>{const w=new URLSearchParams(location.search).get('weiter')||'/';return w.startsWith('/')&&!w.startsWith('//')&&!w.startsWith('/\\')?w:'/'})();
const ua=navigator.userAgent,geraet=/iPhone|iPad/.test(ua)?'Face ID':/Macintosh/.test(ua)?'Touch ID':/Windows/.test(ua)?'Windows Hello':/Android/.test(ua)?'Entsperren':'Passkey';
const kann=!!(window.PublicKeyCredential&&navigator.credentials);
const merker=()=>{try{return localStorage.getItem('nl-passkey')}catch(e){return null}},merken=(n,id)=>{try{localStorage.setItem('nl-passkey',n);if(id)localStorage.setItem('nl-passkey-id',id)}catch(e){}};
const b2a=s=>{const b=atob(s.replace(/-/g,'+').replace(/_/g,'/')+'==='.slice((s.length+3)%4));return Uint8Array.from(b,c=>c.charCodeAt(0)).buffer};
const a2b=a=>btoa(String.fromCharCode(...new Uint8Array(a))).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'');
let warte=null;
function zustand(z,text,fehler){clearTimeout(warte);an.dataset.zustand=z;meld.textContent=text||'';meld.classList.toggle('fehler',!!fehler);
 if(z=='fehler')warte=setTimeout(()=>{if(an.dataset.zustand=='fehler')an.dataset.zustand='ruhe'},1400)}
async function post(weg,daten){const a=await fetch(weg,{method:'POST',headers:{'X-Aufnahme':'1','Content-Type':'application/json'},body:JSON.stringify(daten||{})});
 let j={};try{j=await a.json()}catch(e){}if(!a.ok)throw new Error(j.fehler||'Server antwortet nicht ('+a.status+').');return j}
function sperren(an_){document.querySelectorAll('button,input').forEach(b=>b.disabled=an_)}
function fertig(name){zustand('ok',name?'Hallo '+name.charAt(0).toUpperCase()+name.slice(1):'');
 setTimeout(()=>{document.body.classList.add('weg');setTimeout(()=>location.replace(weiter),360)},matchMedia('(prefers-reduced-motion:reduce)').matches?150:700)}
const geraetFehler=e=>e&&e.name=='NotAllowedError'?'Abgebrochen.':e&&e.name=='InvalidStateError'?'Auf diesem Gerät schon eingerichtet.':e&&e.name=='SecurityError'?'Passkeys gehen nur über https://neurolign.meldro.de.':(e&&e.message)||'Ging nicht.';

/* Mit Passkey: Gerät fragt nach Gesicht, Finger oder PIN und unterschreibt die Herausforderung des Servers */
async function scannen(){sperren(true);zustand('scan','');
 try{const o=await post('/api/anmelden/optionen');
  const c=await navigator.credentials.get({publicKey:{challenge:b2a(o.challenge),rpId:o.rpId,userVerification:o.userVerification,timeout:o.timeout,allowCredentials:[]}});
  const r=c.response,j=await post('/api/anmelden/passkey',{antwort:{id:c.id,clientDataJSON:a2b(r.clientDataJSON),authenticatorData:a2b(r.authenticatorData),signature:a2b(r.signature),userHandle:r.userHandle?a2b(r.userHandle):null}});
  merken(j.name,c.id);return fertig(j.name)}
 catch(e){zustand('fehler',geraetFehler(e),true)}finally{sperren(false)}}

/* Gerät als Schlüssel einrichten (nach Passwort, Sitzung besteht schon) */
async function einrichten(name){sperren(true);zustand('scan','');
 try{const o=await post('/api/konto/passkey-optionen');
  const c=await navigator.credentials.create({publicKey:{...o,challenge:b2a(o.challenge),user:{...o.user,id:b2a(o.user.id)},excludeCredentials:o.excludeCredentials.map(x=>({...x,id:b2a(x.id)}))}});
  await post('/api/konto/passkey',{antwort:{id:c.id,clientDataJSON:a2b(c.response.clientDataJSON),attestationObject:a2b(c.response.attestationObject)}});
  merken(name,c.id);return fertig(name)}
 catch(e){zustand('neu',geraetFehler(e),true)}finally{sperren(false)}}

function pwZeigen(an_){$('pw').hidden=!an_;$('schl').setAttribute('aria-expanded',String(an_));if(an_)($('name').value?$('pass'):$('name')).focus()}
$('schl').onclick=()=>pwZeigen($('pw').hidden);
$('face').onclick=scannen;
$('pw').onsubmit=async e=>{e.preventDefault();sperren(true);zustand('scan','');
 try{const j=await post('/api/anmelden/passwort',{name:$('name').value,passwort:$('pass').value});
  if(kann&&merker()!=j.name){$('pw').hidden=$('wege').hidden=true;$('neu').hidden=false;zustand('neu',geraet+' einrichten?');
   $('einrichten').onclick=()=>einrichten(j.name);$('spaeter').onclick=()=>fertig(j.name);sperren(false);return $('einrichten').focus()}
  fertig(j.name)}
 catch(err){sperren(false);zustand('fehler',err.message,true);$('pass').select()}};
addEventListener('keydown',e=>{if(e.key=='Escape'&&!$('pw').hidden&&kann)pwZeigen(false)});

for(const [id,t] of [['face','Mit '+geraet+' anmelden'],['einrichten',geraet+' einrichten']]){$(id).setAttribute('aria-label',t);$(id).title=t}
if(!kann){$('face').hidden=$('schl').hidden=true;pwZeigen(true)}
else if(merker())$('face').focus();
else pwZeigen(true);
