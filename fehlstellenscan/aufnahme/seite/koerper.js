// Körper eines Balkens: vier Seitenbilder als Mantel um die Längsachse, Stirnseiten grau. Lage der Seiten wie in
// koerper.py: Seite i liegt nach rotateX(90°·(i-1)), die nächste Seite stößt an die obere Bildkante. Hochkant (Jan 30.11.2026):
// Seite 1 vorn, die Höhe (Seiten 1 und 3) steht senkrecht.
const $=s=>document.querySelector(s),buehne=$('#kbuehne'),kk=$('#kk');
const START={rx:-22,ry:-32,rz:0,zoom:1,px:0,py:0};let modus='globus'; // globus = Ziehen dreht, hand = Ziehen verschiebt
let A={...START},M=null,F=null,id=null,bilder={},weg={},gebaut=1,warte=null,pxmm=1,FS={},KLASSE={},fsAn=false,WAHL=null,durch=0,durchZuletzt=.7;
// Fehlstellen (Jan 30.11.2026): Labels der Fotos auf den Seiten (kette.koerper -> koerperlabel.py), Farbe wie in Labeln:
// eigene Farbe der Klasse, sonst Farbe ihrer Gruppe aus Jans Satz "neon" (labeln-optik.js, dort Farbkraft 1).
const NEON=['#00e0ea','#ff3fa4','#a48dff','#ff9a3d','#5c9dff','#6bea7f'],GRUPPENFARBE=n=>n<6?NEON[[0,3,1,4,5,2][n]]:`hsl(${(n*137)%360} 85% ${n%2?72:60}%)`;
// Jedes Foto zeichnet nur in seinem Streifen (clipPath), die Umrisse bleiben ganz: keine Schnittkanten an den
// Fotogrenzen. Risse mit Linie als Linie in ihrer Breite (mm), offene (nicht bestätigte) blasser statt gestrichelt.
function fsSvg(i){const f=FS[i];if(!fsAn||!f)return'';const hoehe=i%2?M.W1:M.W2,pt=q=>q.map(x=>x.join(',')).join(' ');
 const clip=f.streifen.map(([a,b],n)=>`<clipPath id="fs${i}_${n}"><rect x="${a}" y="-1" width="${b-a}" height="${hoehe+2}"/></clipPath>`).join('');
 const teile=f.streifen.map((_,n)=>`<g clip-path="url(#fs${i}_${n})">${f.objekte.filter(o=>o.s===n).map(o=>{const k=KLASSE[o.k]||{name:'Klasse '+o.k,farbe:'#fff'};
  const j=f.objekte.indexOf(o),art=` class="${o.ok?'':'offen'}${WAHL&&WAHL[0]===i&&WAHL[1]===j?' gewaehlt':''}" data-o="${i}:${j}"`;
  // Risse: sichtbare Linie in mm, darüber eine breite unsichtbare zum Treffen
  return o.l?`<polyline points="${pt(o.l)}" style="--f:${k.farbe};stroke-width:${Math.max(1.5,o.w)}"${art}/><polyline class="treffer" points="${pt(o.l)}" data-o="${i}:${j}"/>`
   :`<polygon points="${pt(o.p)}" style="--f:${k.farbe}"${art}/>`}).join('')}</g>`).join('');
 return `<svg class="kfs" viewBox="0 0 ${M.L} ${hoehe}" preserveAspectRatio="none" aria-hidden="true"><defs>${clip}</defs>${teile}</svg>`}
// bilder[i]: Liste der Kacheln {u: Adresse, a: Anfang, b: Breite in Anteilen der Länge}, in Bildrichtung
const zahl=x=>(x>0?'+':x<0?'−':'±')+Math.abs(x).toFixed(1).replace('.',',')+' %';

async function json(weg){let a;try{a=await fetch(weg)}catch(e){throw Error('Das Programm auf dem Mac antwortet nicht. Im Terminal neu starten.')}
 let j={};try{j=await a.json()}catch(e){}if(!a.ok)throw Error(j.fehler||`Fehler ${a.status}`);return j}

function masse(b){const f=n=>b.seiten?.[n]?.plan?.flaeche_mm;
 return {L:b.laenge_mm,W1:f('1')||f('3')||b.hoehe_mm,W2:f('2')||f('4')||b.breite_mm}}

// Echte Form (Jan 03.12.2026, form.py): Querschnitt ändert sich längs, Enden schräg. Jede Seite wird aus Vierecken
// gelegt (ein Abschnitt je Viereck, ohne Verjüngung eines für die ganze Seite). Jedes Viereck zeigt das Seitenbild,
// per matrix3d affin auf seine vier Ecken gebracht (kleinste Quadrate, bei Verjüngung bleibt unter 1 mm Rest) und
// per clip-path beschnitten. Benachbarte Vierecke überlappen innen um UEBER px: Zwei beschnittene Flächen auf Stoß
// zeigen sonst eine Haarlinie (Kantenglättung, an B002 gesehen). Das Seitenbild reicht längs von Endkantenmitte zu
// Endkantenmitte (koerper.py).
const OBEN={1:'12',2:'23',3:'34',4:'41'},UNTEN={1:'41',2:'12',3:'23',4:'34'},TEILE=8,UEBER=1.5;
function querschnitt(x){const s=F.stellen;if(x<=s[0].x)return s[0];
 for(let j=1;j<s.length;j++)if(x<=s[j].x){const a=s[j-1],b=s[j],t=(x-a.x)/((b.x-a.x)||1);return{w1:a.w1+t*(b.w1-a.w1),w2:a.w2+t*(b.w2-a.w2)}}
 return s.at(-1)}
// Punkt auf Kante kn bei x (mm) im CSS-Raum von #kk, wie raum() der Achsen: Querschnitt um die Mitte des Nennquerschnitts
function kantenPunkt(kn,x,k){const q=querschnitt(x),{L,W1,W2}=M,vorn=kn==='12'||kn==='41',oben=kn==='12'||kn==='23';
 const y=(W2+(vorn?-q.w2:q.w2))/2,z=(W1+(oben?q.w1:-q.w1))/2;return[(x-L/2)*k,(W1/2-z)*k,(W2/2-y)*k]}
const sub=(a,b)=>a.map((v,i)=>v-b[i]),kreuz=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],skal=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
// Viereck: Bildpunkte t (px im Seitenbild, Ecken der Reihe nach) -> Raumpunkte P; clip = sichtbarer Umriss in px.
// Der Kasten ist nur so groß wie der Umriss (Bild darin verschoben): ganze Seitenbilder als Kästen bringen Chromes
// Tiefensortierung durcheinander (Seite 1 verdeckte Seite 2 in der Schrägansicht).
function viereck(t,P,clip,innen,klasse,attr,dim,aussen){
 const n4=t.length,tc=[0,1].map(j=>t.reduce((s,q)=>s+q[j],0)/n4),pc=[0,1,2].map(j=>P.reduce((s,q)=>s+q[j],0)/n4);
 let a00=0,a01=0,a11=0;const B=[[0,0],[0,0],[0,0]];
 t.forEach((q,i)=>{const u=q[0]-tc[0],v=q[1]-tc[1],d=sub(P[i],pc);a00+=u*u;a01+=u*v;a11+=v*v;for(let j=0;j<3;j++){B[j][0]+=d[j]*u;B[j][1]+=d[j]*v}});
 const det=a00*a11-a01*a01;if(Math.abs(det)<1e-9)return'';
 const i00=a11/det,i01=-a01/det,i11=a00/det,a=B.map(r=>r[0]*i00+r[1]*i01),b=B.map(r=>r[0]*i01+r[1]*i11);
 let n=kreuz(a,b);const nl=Math.hypot(...n)||1;n=n.map(v=>v/nl);
 if(aussen&&skal(n,aussen)<0)return null;     // Vorderseite zeigt nach innen: Aufrufer spiegelt das Bild
 const bx=Math.floor(Math.min(...clip.map(q=>q[0]))-1),by=Math.floor(Math.min(...clip.map(q=>q[1]))-1);
 const bw=Math.ceil(Math.max(...clip.map(q=>q[0]))-bx)+1,bh=Math.ceil(Math.max(...clip.map(q=>q[1]))-by)+1;
 const T=[0,1,2].map(j=>pc[j]-a[j]*(tc[0]-bx)-b[j]*(tc[1]-by));
 const m=[...a,0,...b,0,...n,0,...T,1].map(v=>+v.toFixed(5)).join(',');
 const umriss=clip.map(([x,y])=>`${(x-bx).toFixed(2)}px ${(y-by).toFixed(2)}px`).join(',');
 return`<div class="kf tri${klasse}"${attr} style="width:${bw}px;height:${bh}px;transform:matrix3d(${m});clip-path:polygon(${umriss})"><b class="kt" style="left:${-bx}px;top:${-by}px;${dim}">${innen}</b></div>`}
function formFlaechen(k){const {L,W1,W2}=M,fl=[],st=F.stellen;
 // ohne Verjüngung (alle Querschnitte gleich) ist jede Seite eben und affin: ein Viereck reicht
 const teile=st.every(s=>Math.abs(s.w1-st[0].w1)<=.5&&Math.abs(s.w2-st[0].w2)<=.5)?1:TEILE;
 for(let i=1;i<=4;i++){const w=L*k,h=(i%2?W1:W2)*k,[ao,eo]=F.kanten[OBEN[i]],[au,eu]=F.kanten[UNTEN[i]],cl=(ao+au)/2,cr=(eo+eu)/2;
  const tx=x=>(x-cl)/((cr-cl)||1)*w,innen=(bilder[i]||[]).map(q=>`<i style="left:${q.a*w}px;width:${q.b*w+.6}px;background-image:url('${q.u}')"></i>`).join('')+fsSvg(i);
  const kl=`${bilder[i]?' bild':''}${weg[i]?' weg':''}`,dim=`width:${w}px;height:${h}px;`;
  for(let j=0;j<teile;j++){const xo=[ao+(eo-ao)*j/teile,ao+(eo-ao)*(j+1)/teile],xu=[au+(eu-au)*j/teile,au+(eu-au)*(j+1)/teile];
   const l=j?UEBER:0,r=j<teile-1?UEBER:0;
   const t=[[tx(xo[0]),0],[tx(xo[1]),0],[tx(xu[1]),h],[tx(xu[0]),h]];
   const P=[kantenPunkt(OBEN[i],xo[0],k),kantenPunkt(OBEN[i],xo[1],k),kantenPunkt(UNTEN[i],xu[1],k),kantenPunkt(UNTEN[i],xu[0],k)];
   const clip=[[t[0][0]-l,0],[t[1][0]+r,0],[t[2][0]+r,h],[t[3][0]-l,h]];
   fl.push(viereck(t,P,clip,innen,kl,` data-s="${i}"`,dim))}}
 // Stirnseiten: vier Kantenenden, schraffiert wie bisher. Bildpunkte aus y/z, bei Bedarf gespiegelt, damit die
 // Vorderseite nach außen zeigt (backface-visibility).
 for(const [s,ix] of[[-1,0],[1,1]]){const P=['12','23','34','41'].map(kn=>kantenPunkt(kn,F.kanten[kn][ix],k)),gw=W2*1.3*k,gh=W1*1.3*k,dim=`width:${gw}px;height:${gh}px;`;
  const bildpkt=sp=>P.map(p=>{const x=p[2]+W2*.65*k,y=p[1]+W1*.65*k;return[sp?gw-x:x,y]});
  let d=viereck(bildpkt(false),P,bildpkt(false),'',' ende','',dim,[s,0,0]);
  if(d===null)d=viereck(bildpkt(true),P,bildpkt(true),'',' ende','',dim,[s,0,0]);fl.push(d||'')}
 return fl}

function bauen(){
 if(!M)return;const {L,W1,W2}=M,r=buehne.getBoundingClientRect();
 // Zoom steckt in den Maßen (gebaut), nicht nur in scale(): sonst zeichnet der Browser die Flächen klein und
 // bläst sie auf (Jan 27.11.2026: verschwommen). scale() deckt nur die Zeit bis zum Neuzeichnen ab.
 gebaut=A.zoom;const k=pxmm=gebaut*Math.min(.68*r.width/L,.62*r.height/Math.hypot(W1,W2));
 const fl=F&&!F.quader?formFlaechen(k):[];
 if(!fl.length)for(let i=1;i<=4;i++){const w=L*k,h=(i%2?W1:W2)*k,d=(i%2?W2:W1)/2*k;
  fl.push(`<div class="kf${bilder[i]?' bild':''}${weg[i]?' weg':''}" data-s="${i}" style="width:${w}px;height:${h}px;left:${-w/2}px;top:${-h/2}px;transform:rotateX(${90*(i-1)}deg) translateZ(${d}px)">${(bilder[i]||[]).map(q=>`<i style="left:${q.a*w}px;width:${q.b*w+.6}px;background-image:url('${q.u}')"></i>`).join('')}${fsSvg(i)}</div>`)}
 if(!F||F.quader)for(const s of[1,-1]){const w=W2*k,h=W1*k;
  fl.push(`<div class="kf ende" style="width:${w}px;height:${h}px;left:${-w/2}px;top:${-h/2}px;transform:rotateY(${90*s}deg) translateZ(${L*k/2}px)"></div>`)}
 // ohne Übergang, sonst läuft scale() zurück auf 1, während die Maße schon springen
 durchSetzen();const frei=!kk.classList.contains('ziehen');kk.classList.add('ziehen');kk.innerHTML=fl.join('');zeigen();
 if(frei)requestAnimationFrame(()=>requestAnimationFrame(()=>{if(!zug)kk.classList.remove('ziehen')}))}

function vorn(){ // Fläche, die am meisten zum Betrachter zeigt: '1' bis '4' oder Stirnseite 'e-1' (links), 'e1' (rechts)
 const g=Math.PI/180,rx=A.rx*g,ry=A.ry*g;let best='',bz=-2;
 for(let i=1;i<=4;i++){const t=90*(i-1)*g,y=-Math.sin(t),z=Math.cos(t),z1=z*Math.cos(ry),zz=Math.sin(rx)*y+Math.cos(rx)*z1;if(zz>bz){bz=zz;best=String(i)}}
 for(const s of[1,-1]){const zz=-s*Math.sin(ry)*Math.cos(rx);if(zz>bz){bz=zz;best='e'+s}}
 return best}

function zeigen(){clearTimeout(warte);if(A.zoom!==gebaut)warte=setTimeout(bauen,180);kk.style.transform=`translate(${A.px}px,${A.py}px) scale(${A.zoom/gebaut}) rotateZ(${A.rz}deg) rotateX(${A.rx}deg) rotateY(${A.ry}deg)`;const v=vorn();
 for(const b of document.querySelectorAll('#kseiten button'))b.setAttribute('aria-pressed',String(b.dataset.s===v));
 // Durchsicht: abgewandte Seiten markieren, ihre Fehlstellen liegen blasser dahinter
 if(durch)kk.querySelectorAll('.kf[data-s]').forEach(el=>el.classList.toggle('ab',!seiteZu(+el.dataset.s)));
 kw.style.transform=`rotateZ(${A.rz}deg) rotateX(${A.rx}deg) rotateY(${A.ry}deg)`;wuerfelKlick();
 achsenBald()}

const naechst=(alt,ziel)=>ziel+360*Math.round((alt-ziel)/360);
function seiteNachVorn(i){A.rx=naechst(A.rx,-90*(i-1));A.ry=naechst(A.ry,0);A.rz=naechst(A.rz,0);zeigen()}
// Ansichtswürfel (Jan 30.11.2026, „wie bei Fusion 360“): dreht mit dem Balken, Seiten 1-4 und Stirnseiten (schraffiert)
// liegen wie am Balken. Jede Fläche ist 3 x 3 geteilt: Mitte = Fläche, Rand = Kante, Ecke = Ecke, zusammen 26 Ansichten.
// Richtung d (CSS-Raum von #kk) zum Betrachter: erst rotateY, dann rotateX, wie in zeigen().
// ry höchstens 90° (sonst stünde z. B. Seite 3 nach einer halben Drehung um die Senkrechte auf dem Kopf), den Rest
// übernimmt rx um die Längsachse, wie beim Rollen des Balkens.
function blickAuf(d){const [x,y,z]=d,g=180/Math.PI,ry=Math.abs(z)<1e-9?(x?-Math.sign(x)*Math.PI/2:0):Math.atan(-x/z),
 z1=-x*Math.sin(ry)+z*Math.cos(ry),rx=Math.atan2(y,z1);
 A.rx=naechst(A.rx,rx*g);A.ry=naechst(A.ry,ry*g);A.rz=naechst(A.rz,0);zeigen()}
// Drehpfeile am Würfel: 90° um eine Achse des Bildschirms (wie Fusion). Neue Lage = Drehung · alte, dann zurück in
// die Winkel rotateZ(rz) rotateX(rx) rotateY(ry). Zeile 3 der Matrix ist (-cos rx·sin ry, sin rx, cos rx·cos ry).
function drehen(wie){const g=Math.PI/180,R=new DOMMatrix(`rotateZ(${A.rz}deg) rotateX(${A.rx}deg) rotateY(${A.ry}deg)`),N=new DOMMatrix(wie).multiply(R);
 const sx=Math.max(-1,Math.min(1,N.m23)),rx=Math.asin(sx);let ry,rz;
 if(Math.abs(sx)>.9999){ry=0;rz=Math.atan2(N.m12,N.m11)}else{ry=Math.atan2(-N.m13,N.m33);rz=Math.atan2(-N.m21,N.m22)}
 A.rx=naechst(A.rx,rx/g);A.ry=naechst(A.ry,ry/g);A.rz=naechst(A.rz,rz/g);zeigen()}
const kw=$('#kw'),FL=[];
for(let i=1;i<=4;i++){const t=(i-1)*Math.PI/2,c=Math.round(Math.cos(t)),sn=Math.round(Math.sin(t));
 FL.push({n:String(i),tf:`rotateX(${90*(i-1)}deg)`,u:[1,0,0],v:[0,c,sn],w:[0,-sn,c]})}
for(const e of[-1,1])FL.push({n:'',ende:1,tf:`rotateY(${90*e}deg)`,u:[0,0,-e],v:[0,1,0],w:[e,0,0]});
kw.innerHTML=FL.map(f=>`<div class="wf${f.ende?' ende':''}" style="transform:${f.tf} translateZ(calc(var(--s)/2))">${
 [-1,0,1].flatMap(r=>[-1,0,1].map(c=>{const d=[0,1,2].map(k=>f.w[k]+c*f.u[k]+r*f.v[k]),mitte=!r&&!c;
  const name=mitte?(f.ende?`Stirnseite ${f.w[0]<0?'links':'rechts'}`:`Seite ${f.n}`):(!r||!c?'Kante':'Ecke');
  return `<button type="button" data-d="${d}"${mitte?' class="mitte"':' tabindex="-1"'} aria-label="${name}" title="${name}">${mitte?f.n:''}</button>`})).join('')}</div>`).join('');
// Chrome trifft auch abgewandte Flächen (backface-visibility hilft beim Klicken nicht): die nehmen keine Klicks
function wuerfelKlick(){const g=Math.PI/180,rx=A.rx*g,ry=A.ry*g;
 kw.querySelectorAll('.wf').forEach((el,i)=>{const [x,y,z]=FL[i].w,z1=-x*Math.sin(ry)+z*Math.cos(ry);el.classList.toggle('ab',y*Math.sin(rx)+z1*Math.cos(rx)<.02)})}
$('#kwuerfel').addEventListener('pointerdown',e=>e.stopPropagation());
$('#kwuerfel').addEventListener('dblclick',e=>e.stopPropagation());
for(const b of kw.querySelectorAll('button')){b.onclick=()=>{blickAuf(b.dataset.d.split(',').map(Number));buehne.focus({preventScroll:true})};
 const hell=an=>kw.querySelectorAll(`button[data-d="${b.dataset.d}"]`).forEach(x=>x.classList.toggle('hell',an));
 b.onpointerenter=b.onfocus=()=>hell(true);b.onpointerleave=b.onblur=()=>hell(false)}
for(const b of document.querySelectorAll('#kwuerfel [data-dreh]'))b.onclick=()=>drehen(b.dataset.dreh);

// Koordinatensystem (Jan 30.11.2026): x längs ab dem linken Ende (Bildanfang der Seiten), y in die Tiefe, z nach oben,
// Ursprung an der Kante vorn unten links (zwischen Seite 1 vorn und 4 unten), z = Höhe, y = Breite. Gezeichnet als SVG über der Bühne, aus
// der aktuellen Matrix von #kk (auch während des Übergangs); Achsen auf verdeckten Kanten gestrichelt.
const achsen=$('#kachsen');const aus=()=>achsen.hasAttribute("hidden");let achsenBis=0,achsenLauf=false;
const SCHRITTE=[1,2,5,10,20,25,50,100,200,250,500,1000,2000,5000];
const schritt=(mm,n)=>SCHRITTE.find(x=>mm/x<=n)||10000;
function achsenBald(){if(aus())return;achsenBis=performance.now()+320;if(achsenLauf)return;achsenLauf=true;
 const f=()=>{achsenZeichnen();if(performance.now()<achsenBis)requestAnimationFrame(f);else achsenLauf=false};requestAnimationFrame(f)}
function achsenZeichnen(){
 if(aus()||!M)return;const r=buehne.getBoundingClientRect(),P=parseFloat(getComputedStyle(buehne).perspective)||1800;
 const T=new DOMMatrix(getComputedStyle(kk).transform),k=pxmm,{L,W1,W2}=M;
 achsen.setAttribute('viewBox',`0 0 ${r.width} ${r.height}`);
 // Körperpunkt in mm (x, y, z wie oben) -> CSS-Raum von #kk -> Bildschirm
 const raum=(x,y,z)=>T.transformPoint(new DOMPoint((x-L/2)*k,(W1/2-z)*k,(W2/2-y)*k));
 const bild=(x,y,z)=>{const p=raum(x,y,z),f=P/(P-p.z);return[r.width/2+p.x*f,r.height/2+p.y*f]};
 // Fläche zeigt zum Auge, wenn ihre Normale zum Betrachter (0, 0, P) weist
 const sicht=(c,n)=>{const a=raum(...c),b=raum(c[0]+n[0],c[1]+n[1],c[2]+n[2]);return (b.x-a.x)*-a.x+(b.y-a.y)*-a.y+(b.z-a.z)*(P-a.z)>0};
 const vorne=sicht([L/2,0,W1/2],[0,-1,0]),unten=sicht([L/2,W2/2,0],[0,0,-1]),links=sicht([0,W2/2,W1/2],[-1,0,0]);
 const ACH=[{n:'x',d:[1,0,0],l:L,frei:vorne||unten,aus:[0,0,-1],teile:10},
  {n:'y',d:[0,1,0],l:W2,frei:links||unten,aus:[-1,0,0],teile:4},
  {n:'z',d:[0,0,1],l:W1,frei:links||vorne,aus:[-1,0,0],teile:4}];
 const o=bild(0,0,0),f2=v=>v.toFixed(1);let s='';
 for(const a of ACH){const pt=t=>bild(a.d[0]*t,a.d[1]*t,a.d[2]*t),e=pt(a.l),ueber=pt(a.l*1.08+12);
  s+=`<g class="a${a.n}"><path d="M${f2(o[0])} ${f2(o[1])}L${f2(e[0])} ${f2(e[1])}"${a.frei?'':' class="verdeckt"'}/><path d="M${f2(e[0])} ${f2(e[1])}L${f2(ueber[0])} ${f2(ueber[1])}"/>`;
  // Pfeilspitze und Buchstabe am Ende, in Bildschirmrichtung
  let dx=ueber[0]-e[0],dy=ueber[1]-e[1],dl=Math.hypot(dx,dy)||1;dx/=dl;dy/=dl;
  s+=`<path class="spitze" d="M${f2(ueber[0])} ${f2(ueber[1])}l${f2(-9*dx-4*dy)} ${f2(-9*dy+4*dx)}l${f2(8*dy)} ${f2(-8*dx)}z"/>`;
  s+=`<text x="${f2(ueber[0]+dx*12)}" y="${f2(ueber[1]+dy*12)}">${a.n}</text>`;
  // Teilstriche nach außen, Zahlen in mm
  const st=schritt(a.l,a.teile),q=pt(0),w=bild(...a.aus.map(v=>v*Math.max(L,W1,W2)*.01));let ox=w[0]-o[0],oy=w[1]-o[1],ol=Math.hypot(ox,oy)||1;ox/=ol;oy/=ol;
  // Zahl nur, wenn sie auf dem Bildschirm Platz hat (verkürzte Achse in der Stirnansicht)
  let zuletzt=q;for(let t=st;t<=a.l+1e-6;t+=st){const p=pt(t),platz=Math.hypot(p[0]-zuletzt[0],p[1]-zuletzt[1])>=30;
   s+=`<path class="strich" d="M${f2(p[0])} ${f2(p[1])}l${f2(ox*6)} ${f2(oy*6)}"/>`;
   if(platz){zuletzt=p;s+=`<text class="zahl" x="${f2(p[0]+ox*16)}" y="${f2(p[1]+oy*16)}">${Math.round(t)}</text>`}}
  s+='</g>'}
 s+=`<circle cx="${f2(o[0])}" cy="${f2(o[1])}" r="3"/>`;
 achsen.innerHTML=s}
function achsenAn(an){achsen.toggleAttribute("hidden",!an);$('#kachse').setAttribute('aria-pressed',String(an));try{localStorage.kachsen=an?'1':''}catch(e){}if(an)achsenBald()}
$('#kachse').onclick=()=>achsenAn(aus());


function knoepfe(K){const box=$('#kseiten');box.innerHTML='';
 for(let i=1;i<=4;i++){const s=K?.seiten?.[i],b=document.createElement('button');b.dataset.s=i;
  if(s?.grund){b.innerHTML=`<b>${i}</b><span class="ab weg">!</span>`;b.title=`Seite ${i}: ${s.grund}, nicht aufgeklebt`}
  else if(s){const a=s.abweichung_prozent,werte=[a.laenge,a.flaeche].filter(x=>x!=null),gross=werte.reduce((m,x)=>Math.abs(x)>Math.abs(m)?x:m,0);
   b.innerHTML=`<b>${i}</b><span class="ab${Math.abs(gross)>2?' warn':''}">${zahl(gross)}</span>`;
   b.title=`Seite ${i}: längs ${a.laenge==null?'nicht ganz im Bild':zahl(a.laenge)}, quer ${zahl(a.flaeche)} gegen die eingetragenen Maße`}
  else{b.innerHTML=`<b>${i}</b><span class="ab">–</span>`;b.title=`Seite ${i}: keine Fotos`}
  b.setAttribute('aria-label',`Seite ${i} nach vorn`);b.onclick=()=>seiteNachVorn(i);
  const hell=an=>kk.querySelectorAll(`.kf[data-s="${i}"]`).forEach(el=>el.classList.toggle('hell',an));
  b.onpointerenter=b.onfocus=()=>hell(true);b.onpointerleave=b.onblur=()=>hell(false);box.append(b)}
 zeigen()}

async function laden(){
 try{const st=await json('/api/stand'),mit=st.balken.filter(b=>Object.values(b.seiten||{}).some(s=>Object.keys(s.fotos||{}).length));
  id=new URLSearchParams(location.search).get('id')||mit.at(-1)?.id;
  const b=st.balken.find(x=>x.id===id);if(!b)throw Error(id?`${id} gibt es nicht.`:'Noch kein Balken mit Fotos.');
  M=masse(b);$('#kid').textContent=b.name?`${id} ${b.name}`:id;/* ohne Maße (Einzelaufnahmen, hochgeladen) kein „null × null × null mm“ (offener Punkt aus der Prüfung 28.11.2026) */
 $('#kmass').textContent=[M.L,b.breite_mm,b.hoehe_mm].every(x=>x!=null&&x!==''&&!Number.isNaN(+x))?`${M.L} × ${b.breite_mm} × ${b.hoehe_mm} mm`:'';document.title=`Neurolign ${id}`;
  knoepfe(null);bauen();
  const [K,kl]=await Promise.all([json('/api/koerper?id='+encodeURIComponent(id)),json('/api/klassen').catch(()=>null)]);
  if(kl)for(const k of kl.klassen){const n=kl.gruppen.indexOf(k.gruppe);KLASSE[k.id]={name:k.name,farbe:k.farbe||GRUPPENFARBE(n<0?0:n)}}
  F=K.form&&K.form.stellen?.length?K.form:null;
  FS=Object.fromEntries(Object.entries(K.fehlstellen||{}).map(([n,f])=>[n,Array.isArray(f)?{streifen:[[0,M.L]],objekte:f.map(o=>({...o,s:0}))}:f])); // Liste = älteres Programm am Mac
  const zahl=Object.values(FS).reduce((a,f)=>a+f.objekte.length,0);$('#kfehl').hidden=!zahl;$('#kdurch').hidden=!zahl||!fsAn;
  $('#kfehl').title=`Fehlstellen: ${zahl} (F)`;$('#kfehl').setAttribute('aria-label',`Fehlstellen, ${zahl}`);
  // unplausible Seiten (schief, falsches Maß) nicht aufkleben, sondern rot markiert schraffieren
  for(const [n,s] of Object.entries(K.seiten)){if(s.grund)weg[n]=s.grund;else{const km=s.kacheln_mm,L=km?km.reduce((x,y)=>x+y,0):1;let a=0;
   bilder[n]=km?km.map((m,j)=>{const q={u:`/koerper/${id}/S${n}_${j}.jpg?v=${K.stand}`,a:a/L,b:m/L};a+=m;return q}):[{u:`/koerper/${id}/S${n}.jpg?v=${K.stand}`,a:0,b:1}]}}
  await Promise.all(Object.values(bilder).flat().map(({u})=>new Promise(f=>{const i=new Image();i.onload=i.onerror=f;i.src=u})));
  knoepfe(K);bauen()}
 catch(e){$('#kfehler').textContent=e.message}
 finally{buehne.setAttribute('aria-busy','false')}}

let zug=null,druck=null;
// Fehlstelle anklicken (Jan 30.11.2026): oberste getroffene auf einer zugewandten Fläche (Chrome trifft sonst auch
// Rückseiten), daneben ein Feld mit Klasse, Maßen und Lage; ··· zeigt Foto, Konfidenz, Quelle, Fläche, wer.
const zNorm=([x,y,z])=>{const g=Math.PI/180,rx=A.rx*g,ry=A.ry*g;return y*Math.sin(rx)+(-x*Math.sin(ry)+z*Math.cos(ry))*Math.cos(rx)};
const seiteZu=i=>{const t=(i-1)*Math.PI/2;return zNorm([0,-Math.sin(t),Math.cos(t)])>.02};
const mm=v=>Math.round(v).toLocaleString('de-DE'),proz=v=>Math.round(100*v)+' %';
// Chrome trifft 3D-Flächen mit clip-path nicht (echte Form): für die Trefferprüfung kurz ohne Beschnitt, gezeichnet
// wird dazwischen nicht. Die Überstände tragen dieselben Fehlstellen an derselben Stelle.
function treffer(x,y){const tri=[...kk.querySelectorAll('.kf.tri')],alt=tri.map(e=>e.style.clipPath);tri.forEach(e=>{e.style.clipPath='none'});
 try{return document.elementsFromPoint(x,y)}finally{tri.forEach((e,n)=>{e.style.clipPath=alt[n]})}}
function antippen(x,y){
 // durchsichtig: vorn getroffene zuerst, sonst die auf der Rückseite
 const alle=(fsAn?treffer(x,y):[]).filter(e=>e.dataset?.o),vorn=e=>seiteZu(+e.dataset.o.split(':')[0]);
 const el=alle.find(vorn)||(durch?alle[0]:null);
 if(!el)return infoZu();const [i,j]=el.dataset.o.split(':').map(Number);WAHL=[i,j];bauen();infoAuf(i,FS[i].objekte[j],x,y)}
function infoAuf(i,o,x,y){const k=KLASSE[o.k]||{name:'Klasse '+o.k,farbe:'#fff'},box=$('#kinfo'),xs=o.p.map(q=>q[0]),ys=o.p.map(q=>q[1]);
 const laenge=o.l?o.l.slice(1).reduce((s,q,n)=>s+Math.hypot(q[0]-o.l[n][0],q[1]-o.l[n][1]),0):0;
 const flaeche=Math.abs(o.p.reduce((s,q,n)=>{const w=o.p[(n+1)%o.p.length];return s+q[0]*w[1]-w[0]*q[1]},0))/2;
 const mass=o.l?`${mm(laenge)} mm`:`${mm(Math.max(...xs)-Math.min(...xs))} × ${mm(Math.max(...ys)-Math.min(...ys))} mm`;
 // Form als kleine Zeichnung, in der Farbe der Klasse
 const bx=Math.min(...xs),by=Math.min(...ys),s=Math.max(Math.max(...xs)-bx,Math.max(...ys)-by,1),pt=q=>q.map(p=>[(p[0]-bx)/s*20+2,(p[1]-by)/s*20+2].map(v=>v.toFixed(1)).join(',')).join(' ');
 const form=`<svg viewBox="0 0 24 24" aria-hidden="true" style="--f:${k.farbe}">${o.l?`<polyline points="${pt(o.l)}"/>`:`<polygon points="${pt(o.p)}"/>`}</svg>`;
 const zeilen=[['Foto',o.foto],o.c!=null&&['Konfidenz',proz(o.c)],o.q&&['Quelle',o.q],!o.l&&['Fläche',`${mm(flaeche)} mm²`],o.l&&['Breite',`${o.w.toLocaleString('de-DE')} mm`],
  o.a&&['Angelegt',o.a],o.g&&['Geändert',o.g],['Bestätigt',o.ok?'ja':'nein']].filter(Boolean);
 box.innerHTML=`<div class="kopf">${form}<b>${k.name}</b>${o.ok?'':'<span class="offen" title="Nicht bestätigt" aria-label="nicht bestätigt"></span>'}
  <button class="sy zu" type="button" aria-label="Schließen" title="Schließen (Esc)"><svg class="ic" viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18"/></svg></button></div>
  <p>${mass}<span class="leise">Seite ${i} · x ${mm((Math.min(...xs)+Math.max(...xs))/2)} mm</span></p>
  <dl hidden>${zeilen.map(([a,b])=>`<dt>${a}</dt><dd>${String(b).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]))}</dd>`).join('')}</dl>
  <div class="tun"><button class="sy" type="button" data-mehr aria-expanded="false" aria-label="Mehr" title="Mehr">···</button>
  <a class="sy" href="/labeln?balken=${encodeURIComponent(id)}&foto=${encodeURIComponent(o.foto)}" aria-label="In Labeln öffnen" title="In Labeln öffnen"><svg class="ic" viewBox="0 0 24 24"><path d="M3 3h8l10 10-8 8L3 11zM7.5 7.5h.01"/></svg></a></div>`;
 box.hidden=false;const r=$('#koerper').getBoundingClientRect(),w=box.offsetWidth,h=box.offsetHeight;
 box.style.left=Math.max(8,Math.min(x-r.left+14,r.width-w-8))+'px';box.style.top=Math.max(8,Math.min(y-r.top+14,buehne.offsetHeight-h-8))+'px';
 box.querySelector('.zu').onclick=infoZu;
 box.querySelector('[data-mehr]').onclick=e=>{const d=box.querySelector('dl'),auf=d.hidden;d.hidden=!auf;e.currentTarget.setAttribute('aria-expanded',auf);
  const hh=box.offsetHeight;if(box.offsetTop+hh>buehne.offsetHeight-8)box.style.top=Math.max(8,buehne.offsetHeight-hh-8)+'px'}}
function infoZu(){$('#kinfo').hidden=true;if(WAHL){WAHL=null;bauen()}}
addEventListener('keydown',e=>{if(e.key==='Escape'&&!$('#kinfo').hidden){infoZu();buehne.focus()}});
// Hand verschiebt, Globus dreht; Shift, rechte oder mittlere Taste nehmen jeweils das andere Werkzeug
buehne.addEventListener('contextmenu',e=>e.preventDefault());
buehne.addEventListener('pointerdown',e=>{if(e.button===3||e.button===4)return;const anders=e.shiftKey||e.button>0;
 druck={x:e.clientX,y:e.clientY,t:e.button};zug={x:e.clientX,y:e.clientY,hand:(modus==='hand')!==anders};buehne.classList.toggle('schiebt',zug.hand);buehne.setPointerCapture(e.pointerId);kk.classList.add('ziehen');kw.classList.add('ziehen')});
buehne.addEventListener('pointermove',e=>{if(!zug)return;const dx=e.clientX-zug.x,dy=e.clientY-zug.y;if(zug.hand){A.px+=dx;A.py+=dy}else{A.ry+=dx*.4;A.rx-=dy*.4}zug.x=e.clientX;zug.y=e.clientY;zeigen()});
buehne.addEventListener('pointerup',e=>{if(druck&&!druck.t&&Math.hypot(e.clientX-druck.x,e.clientY-druck.y)<5)antippen(e.clientX,e.clientY);druck=null});
for(const t of['pointerup','pointercancel'])buehne.addEventListener(t,()=>{zug=null;kk.classList.remove('ziehen');kw.classList.remove('ziehen');buehne.classList.remove('schiebt')});
buehne.addEventListener('wheel',e=>{e.preventDefault();A.zoom=Math.min(8,Math.max(.3,A.zoom*Math.exp(-e.deltaY*.0015)));zeigen()},{passive:false});
buehne.addEventListener('dblclick',()=>{A={...START};zeigen()});
buehne.addEventListener('keydown',e=>{const s=(modus==='hand')!==e.shiftKey?{ArrowLeft:['px',-40],ArrowRight:['px',40],ArrowUp:['py',-40],ArrowDown:['py',40]}[e.key]:{ArrowLeft:['ry',-15],ArrowRight:['ry',15],ArrowUp:['rx',15],ArrowDown:['rx',-15]}[e.key];
 if(e.key==='h'||e.key==='g'){return werkzeug(e.key==='h'?'hand':'globus')}
 if(s){A[s[0]]+=s[1]}else if(e.key==='+'||e.key==='='){A.zoom=Math.min(8,A.zoom*1.2)}else if(e.key==='-'){A.zoom=Math.max(.3,A.zoom/1.2)}
 else if(e.key==='0'||e.key==='Home'){A={...START}}else if(/^[1-4]$/.test(e.key)){return seiteNachVorn(+e.key)} else if(e.key==='k'){return achsenAn(aus())}else if(e.key==='f'&&!$('#kfehl').hidden){return fehlAn(!fsAn)}else if(e.key==='d'&&!$('#kdurch').hidden){return durchAuf(durch?0:durchZuletzt)}else return;
 e.preventDefault();zeigen()});
// Zurück in die Galerie: kommt man von dort, wie Zurück im Browser (Lage in der Liste bleibt)
$('#kgalerie').onclick=e=>{try{if(new URL(document.referrer).pathname==='/galerie'&&new URL(document.referrer).host===location.host&&history.length>1){e.preventDefault();history.back()}}catch(x){}};
function werkzeug(m){modus=m;buehne.dataset.modus=m;for(const b of document.querySelectorAll('#kwerkzeug button'))b.setAttribute('aria-pressed',String(b.dataset.m===m))}
for(const b of document.querySelectorAll('#kwerkzeug button'))b.onclick=()=>{werkzeug(b.dataset.m);buehne.focus()};
werkzeug(modus);
$('#kzurueck').onclick=()=>{A={...START};zeigen()};
addEventListener('resize',bauen);
try{achsenAn(!!localStorage.kachsen)}catch(e){achsenAn(false)}
function fehlAn(an){fsAn=an;$('#kdurch').hidden=!an;if(!an){$('#kinfo').hidden=true;WAHL=null}$('#kfehl').setAttribute('aria-pressed',String(an));try{localStorage.kfehl=an?'1':''}catch(e){}bauen()}
$('#kfehl').onclick=()=>fehlAn(!fsAn);
try{fsAn=!!localStorage.kfehl}catch(e){}$('#kfehl').setAttribute('aria-pressed',String(fsAn));
// Durchsicht (Jan 02.12.2026): bei gezeigten Fehlstellen den Balken durchsichtig machen, um Fehlstellen dahinter zu sehen,
// z. B. ob Risse einander gegenüberliegen. 0 = deckend, höchstens 90 %. Rückseiten werden sichtbar (Fehlstellen dort
// liegen an ihrer echten Stelle im Raum), Doppelklick oder D stellt auf deckend und zurück.
const durchRegler=$('#kdurch input');
function durchSetzen(){const an=fsAn&&durch>0;kk.classList.toggle('durch',an);kk.style.setProperty('--durch',an?durch:0);
 if(!an)kk.querySelectorAll('.kf.ab').forEach(el=>el.classList.remove('ab'))}
function durchAuf(w){durch=Math.max(0,Math.min(.9,w));if(durch)durchZuletzt=durch;durchRegler.value=Math.round(durch*100);
 durchRegler.setAttribute('aria-valuetext',Math.round(durch*100)+' %');try{localStorage.kdurch=durch}catch(e){}durchSetzen();zeigen()}
durchRegler.oninput=()=>durchAuf(durchRegler.value/100);
durchRegler.ondblclick=()=>durchAuf(0);
$('#kdurch').hidden=true;
try{durch=Math.max(0,Math.min(.9,+localStorage.kdurch||0));if(durch)durchZuletzt=durch}catch(e){}durchRegler.value=Math.round(durch*100);
laden();
