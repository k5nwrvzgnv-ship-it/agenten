/* Geometrie, Maße, Doppelerkennung und Speichern nach werkbank-looks/bedienung.js, Oberfläche neu. */
'use strict';
const $=i=>document.getElementById(i),B={};let IDS=[];
/* Klasse: Name, Farbe, Strichmuster (zweites Merkmal neben der Farbe). Liste kommt aus klassen.json (/api/klassen),
   änderbar unter Klassen bearbeiten. Eine Farbe je Gruppe (Jan 25.11.2026), je Klasse überschreibbar; die letzte Gruppe
   ist eingeklappt. Gelöschte Klassen bleiben in K, damit alte Objekte bis zum Neuladen zeichnen. */
let K={},GRUPPEN=[],KL=[],HAUPT=0,KD=null,ICH='mac',LID=new Set,RISS=null,FUGE=null;
/* Risse als Linie (Jan 28.11.2026, linien.py): diese Klassen zeichnen eine Mittellinie mit Breite statt eines Umrisses */
const LINIE_S=new Set(['crack','riss_klebefuge','fuge']);
const GF=n=>KF(n<6?[0,3,1,4,5,2][n]:n);
function klassenSetzen(d){KD=d;ICH=d.ich||ICH;K={};const g=d.gruppen;GRUPPEN=g.map(n=>d.klassen.filter(k=>k.aktiv&&k.gruppe==n).map(k=>k.id));
 for(const k of d.klassen){const n=g.indexOf(k.gruppe);K[k.id]=[k.name,'',k.muster||''];Object.defineProperty(K[k.id],1,{get:()=>k.farbe||GF(n<0?0:n)})}
 LID=new Set(d.klassen.filter(k=>k.aktiv&&LINIE_S.has(k.schluessel)).map(k=>k.id));RISS=(d.klassen.find(k=>k.aktiv&&k.schluessel=='crack')||d.klassen.find(k=>LID.has(k.id))||{}).id??null;FUGE=(d.klassen.find(k=>k.aktiv&&k.schluessel=='fuge')||{}).id??null;
 KL=GRUPPEN.flat().map(String);HAUPT=GRUPPEN.length>1?KL.length-GRUPPEN.at(-1).length:KL.length}
const DUNKEL='#111318';
const kl=(x,a,b)=>Math.max(a,Math.min(b,x)),fix=x=>x.toFixed(1).replace('.',',').replace('-','−'),esc=s=>String(s).replace(/[&<>"]/g,c=>'&#'+c.charCodeAt(0)+';');
const ic=n=>`<svg class="i" aria-hidden="true"><use href="#i-${n}"/></svg>`,muster=k=>`<svg class="mu" viewBox="0 0 24 8" aria-hidden="true"><path d="M0 4H24" stroke="${K[k][1]}" stroke-width="${Math.max(2,Math.min(4,W().strich*1.6))}" ${K[k][2]&&W().muster=='an'?`stroke-dasharray="${K[k][2]}"`:''}/></svg>`;
const flae=p=>p.reduce((s,a,i)=>{const b=p[(i+1)%p.length];return s+a[0]*b[1]-b[0]*a[1]},0);
function ber(p,n){const L=[0];p.forEach((a,i)=>{const b=p[(i+1)%p.length];L.push(L[i]+Math.hypot(b[0]-a[0],b[1]-a[1]))});const o=[];let j=0;for(let k=0;k<n;k++){const t=L[p.length]*k/n;while(j<p.length-1&&L[j+1]<t)j++;const a=p[j],b=p[(j+1)%p.length],f=(t-L[j])/((L[j+1]-L[j])||1);o.push([a[0]+f*(b[0]-a[0]),a[1]+f*(b[1]-a[1])])}return o}
const obj=(k,c,p)=>({k,c,b:ber(flae(p)<0?[...p].reverse():p,kl(Math.round(p.reduce((s,a,i)=>{const q=p[(i+1)%p.length];return s+Math.hypot(q[0]-a[0],q[1]-a[1])},0)/B[id].lmm*80),28,120)),r:0,g:0,ok:false});
const st={};
/* Apple Pencil (Jan 02.12.2026): sobald ein Stift da war, zeichnet nur er. Finger (Jan 03.12.2026): tippen wählt
   (Fläche, Linie oder Schild), das gewählte Objekt ziehen verschiebt es ganz, sonst schieben und zoomen.
   Stift: Punkte des gewählten Objekts ziehen, nah an einem gewählten Riss oder Umriss tippen oder ziehen setzt einen Punkt;
   sonst zeichnet er. Strich am Stück = Umriss oder Linie (strichForm), zweimal tippen = Riss von Start bis Ende. */
let strich=null,stiftDa=false,tipp=false;
/* Nächstes gerades Stück einer Linie zu Punkt a: {j: Index des neuen Punkts, d: Abstand}; j -1, wenn a vor dem
   Anfang oder hinter dem Ende liegt (dort kein Mittelpunkt, der Riss würde zurücklaufen). ring: geschlossener Umriss
   einer Fläche (Jan 04.12.2026), dann zählt auch das Stück vom letzten zum ersten Punkt und es gibt kein Ende */
function naheStelle(L,a,ring){if(ring)L=[...L,L[0]];let best={j:-1,d:Infinity};for(let s=0;s<L.length-1;s++){const[p,q]=[L[s],L[s+1]],dx=q[0]-p[0],dy=q[1]-p[1],n=dx*dx+dy*dy,r=n?((a[0]-p[0])*dx+(a[1]-p[1])*dy)/n:0,t=Math.max(0,Math.min(1,r)),d=Math.hypot(p[0]+t*dx-a[0],p[1]+t*dy-a[1]);if(d<best.d)best={j:!ring&&(!s&&r<0||s==L.length-2&&r>1)?-1:s+1,d}}return best}
let letzte=1,id=null,sel=-1,pkt=0,zeich=null,maus=null,zieh=null,pan=null,nur=false,mehr=false,auf=false,messAuf=false,V=null,uhr,tab='liste';
const S=()=>st[id],akt=()=>S().o[sel],px=()=>!!B[id].px,name=i=>B[i].name||i,offen=i=>st[i].o.filter(o=>!o.ok).length;
/* Catmull-Rom zentripetal (Abstände hoch 0,5), wie linien.spline: die gleichmäßige Fassung schoss bei ungleich langen
   Nachbarstücken über und gab Schlaufen (Jan 02.12.2026). crPunkte: Punkte für t=k/n, k=1..n, auf dem Stück b->c */
function crPunkte(a,b,c,d,n){const D=(u,v)=>Math.hypot(v[0]-u[0],v[1]-u[1])**.5,d1=D(b,c),o=[];if(d1<1e-9){for(let k=1;k<=n;k++)o.push([...c]);return o}
 let d0=D(a,b),d2=D(c,d);if(d0<1e-9)d0=d1;if(d2<1e-9)d2=d1;
 const m1=[0,1].map(j=>((b[j]-a[j])/d0-(c[j]-a[j])/(d0+d1)+(c[j]-b[j])/d1)*d1),m2=[0,1].map(j=>((c[j]-b[j])/d1-(d[j]-b[j])/(d1+d2)+(d[j]-c[j])/d2)*d1);
 for(let k=1;k<=n;k++){const t=k/n,t2=t*t,t3=t2*t;o.push([0,1].map(j=>(2*t3-3*t2+1)*b[j]+(t3-2*t2+t)*m1[j]+(3*t2-2*t3)*c[j]+(t3-t2)*m2[j]))}return o}
/* Stift-Strich (Jan 02.12.2026, iPad mit Pencil): dp dünnt nach Douglas-Peucker mit Toleranz t aus. strichForm sagt,
   was ein Strich in einem Zug ist: Ende nah am Anfang (unter 30 Bildschirmpunkten oder einem Fünftel der Länge) heißt
   Umriss, sonst Linie (Riss); kürzer als 8 Punkte heißt nichts. px = mm je Bildschirmpunkt. */
function dp(p,t){if(p.length<3)return p.map(q=>[...q]);const a=p[0],b=p.at(-1),dx=b[0]-a[0],dy=b[1]-a[1],L=Math.hypot(dx,dy);let m=0,j=0;
 for(let i=1;i<p.length-1;i++){const d=L<1e-9?Math.hypot(p[i][0]-a[0],p[i][1]-a[1]):Math.abs(dy*(p[i][0]-a[0])-dx*(p[i][1]-a[1]))/L;if(d>m){m=d;j=i}}
 if(m<=t)return[[...a],[...b]];return[...dp(p.slice(0,j+1),t).slice(0,-1),...dp(p.slice(j),t)]}
/* Über den Anfang hinaus gezogen: geschnitten wird in der zweiten Hälfte am Punkt, der dem Anfang am nächsten liegt. */
function strichForm(p,px){const c=[0];for(let i=1;i<p.length;i++)c.push(c[i-1]+Math.hypot(p[i][0]-p[i-1][0],p[i][1]-p[i-1][1]));const L=c.at(-1);if(p.length<2||L<8*px)return{art:null,p:[]};
 let j=p.length-1,luecke=Infinity;for(let i=0;i<p.length;i++)if(c[i]>=L/2){const d=Math.hypot(p[i][0]-p[0][0],p[i][1]-p[0][1]);if(d<luecke){luecke=d;j=i}}
 if(luecke<Math.max(30*px,.2*c[j])){const q=dp(p.slice(0,j+1),px);if(q.length>3&&Math.hypot(q.at(-1)[0]-q[0][0],q.at(-1)[1]-q[0][1])<2*px)q.pop();return q.length>=3?{art:'umriss',p:q}:{art:null,p:[]}}
 return{art:'linie',p:dp(p,1.5*px)}}
function spline(p,st){if(p.length<2)return p.map(q=>[...q]);const q=[p[0],...p,p.at(-1)],o=[[...p[0]]];for(let i=1;i<q.length-2;i++){const b=q[i],c=q[i+1];
 o.push(...crPunkte(q[i-1],b,c,q[i+2],Math.max(1,Math.ceil(Math.hypot(c[0]-b[0],c[1]-b[1])/Math.max(st,1e-9)))))}return o}
/* Stück s der Kurve (zwischen Punkt s und s+1), mit denselben Tangenten wie spline() */
function stueck(p,s,st){const q=[p[0],...p,p.at(-1)],b=q[s+1],c=q[s+2];return[[...b],...crPunkte(q[s],b,c,q[s+3],Math.max(1,Math.ceil(Math.hypot(c[0]-b[0],c[1]-b[1])/Math.max(st,1e-9))))]}
/* Umriss ohne Selbstkreuzung, wie linien.ohne_schlaufen: an jeder Kreuzung fällt der kürzere Teil weg, der Schnittpunkt
   bleibt. Schlaufen entstehen, wo die Linie enger biegt als die halbe Breite. Raster in Stücklänge. */
function ohneSchlaufen(p){const X=(a,b,c,d)=>{const r0=b[0]-a[0],r1=b[1]-a[1],s0=d[0]-c[0],s1=d[1]-c[1],N=r0*s1-r1*s0;if(Math.abs(N)<1e-12)return null;
  const t=((c[0]-a[0])*s1-(c[1]-a[1])*s0)/N,u=((c[0]-a[0])*r1-(c[1]-a[1])*r0)/N;return t>0&&t<1&&u>0&&u<1?[a[0]+t*r0,a[1]+t*r1]:null};
 for(let r=0;r<50;r++){const n=p.length;if(n<4)return p;let z=0;for(let k=0;k<n;k++){const a=p[k],b=p[(k+1)%n];z=Math.max(z,Math.abs(b[0]-a[0]),Math.abs(b[1]-a[1]))}z=z||1;
  const G=new Map();let T=null;
  for(let k=0;k<n&&!T;k++){const a=p[k],b=p[(k+1)%n],Z=new Set();for(const x of[a[0],b[0]])for(const y of[a[1],b[1]])Z.add(Math.floor(x/z)+','+Math.floor(y/z));
   for(const c of Z){for(const i of G.get(c)||[]){if(i==k-1||(i==0&&k==n-1))continue;const x=X(p[i],p[i+1],a,b);if(x){T=[i,k,x];break}}if(T)break;G.has(c)?G.get(c).push(k):G.set(c,[k])}}
  if(!T)return p;const[i,j,x]=T;p=j-i<=n-(j-i)?[...p.slice(0,i+1),x,...p.slice(j+1)]:[x,...p.slice(i+1,j+1)]}return p}
const minW=()=>3*B[id].lmm/(B[id].nw||1000),breiteL=o=>Math.max(o.w,minW());
/* Breiten-Regler logarithmisch (Jan 03.12.2026, iPad): 0 bis 1000 von der kleinsten Breite bis 20 mm, feine Risse
   bekommen so den größten Teil des Wegs statt weniger Pixel */
const WMAX=20,wPos=(w,lo)=>Math.round(1000*Math.log(Math.max(lo,Math.min(WMAX,w))/lo)/Math.log(WMAX/lo)),wAus=(v,lo)=>Math.round(lo*(WMAX/lo)**(v/1000)*100)/100;
// Schritt mindestens Länge/700: lange, dünne Linien (Fugen über das ganze Foto) gaben sonst über 2000 Umrisspunkte,
// der Server lehnt das ab („Umriss nicht lesbar“, Jan 29.11.2026)
function umrissL(l,w){const h=w/2,lang=l.reduce((s,q,i)=>i?s+Math.hypot(q[0]-l[i-1][0],q[1]-l[i-1][1]):0,0);let p=spline(l,Math.max(h,lang/700,1e-6)).filter((q,i,a)=>!i||Math.hypot(q[0]-a[i-1][0],q[1]-a[i-1][1])>1e-9);if(p.length<2){const m=p[0]||[0,0];return[...Array(8)].map((_,i)=>[m[0]+h*Math.cos(i*Math.PI/4),m[1]+h*Math.sin(i*Math.PI/4)])}
 const n=p.map((q,i)=>{const a=p[Math.max(0,i-1)],b=p[Math.min(p.length-1,i+1)],x=b[0]-a[0],y=b[1]-a[1],l=Math.hypot(x,y)||1;return[-y/l,x/l]}),L=p.map((q,i)=>[q[0]+n[i][0]*h,q[1]+n[i][1]*h]),R=p.map((q,i)=>[q[0]-n[i][0]*h,q[1]-n[i][1]*h]);
 const kappe=(m,v)=>{const w0=Math.atan2(v[1]-m[1],v[0]-m[0]);return[1,2,3].map(k=>[m[0]+h*Math.cos(w0-k*Math.PI/4),m[1]+h*Math.sin(w0-k*Math.PI/4)])};
 return ohneSchlaufen([...L,...kappe(p.at(-1),L.at(-1)),...R.reverse(),...kappe(p[0],R.at(-1))]).map(q=>[kl(q[0],0,B[id].lmm),kl(q[1],0,B[id].qmm)])}
const laengeL=l=>{const p=spline(l,.5);return p.reduce((s,q,i)=>i?s+Math.hypot(q[0]-p[i-1][0],q[1]-p[i-1][1]):0,0)};
/* nächster Punkt auf den Linien anderer Objekte (und der eigenen, außer den Nachbarstücken von j), in mm */
function treffer(i,j,a,r){let best=null;S().o.forEach((o,k)=>{if(!o.l)return;const p=o.l;for(let s=0;s<p.length-1;s++){if(k==i&&(s==j-1||s==j))continue;
  const sp=stueck(p,s,.25);
  for(let m=1;m<sp.length;m++){const u=sp[m-1],v=sp[m],dx=v[0]-u[0],dy=v[1]-u[1],t=kl(((a[0]-u[0])*dx+(a[1]-u[1])*dy)/((dx*dx+dy*dy)||1),0,1),q=[u[0]+t*dx,u[1]+t*dy],d=Math.hypot(q[0]-a[0],q[1]-a[1]);if(d<r&&(!best||d<best.d))best={d,q,o:k}}}});return best}
/* Zwischenspeicher (Jan 28.11.2026, ab 20 Befunden hakelig): form, mass und mitte gelten bis zum Ende der laufenden
   Aufgabe, danach leert ein Microtask. Schlüssel zusätzlich die Merkmale, damit eine Änderung in derselben Aufgabe greift. */
let ZW=new WeakMap,ZWM=new WeakMap,zwLeer=false;
const zwPlan=()=>{if(!zwLeer){zwLeer=true;queueMicrotask(()=>{ZW=new WeakMap;ZWM=new WeakMap;zwLeer=false})}};
/* Dauerspeicher dahinter (Jan 02.12.2026, Tempo: B021 mit 98 Befunden rechnete bei jedem Klick 0,4 s neu). Er gilt über
   Ereignisse hinweg, aber nur, solange die Eingabe Zahl für Zahl gleich ist: gemerkt wird eine Kopie der Zahlen, nicht
   das Array. Änderungen an Ort und Stelle (o.l[j]=..., splice) machen ihn darum nie falsch, der Vergleich kostet einen
   Durchlauf über die Punkte. Zahl unbekannter Art = NaN, NaN ist nie gleich: dann wird immer neu gerechnet. */
const DW=new WeakMap,DM=new WeakMap;
function zahlen(kopf,p){const a=new Float64Array(kopf.length+1+2*p.length);kopf.forEach((v,i)=>a[i]=typeof v=='number'?v:v==null?-1e300:NaN);a[kopf.length]=p.length;
 for(let i=0,j=kopf.length+1;i<p.length;i++,j+=2){const q=p[i];a[j]=q&&typeof q[0]=='number'?q[0]:NaN;a[j+1]=q&&typeof q[1]=='number'?q[1]:NaN}return a}
const gleich=(a,b)=>{if(a.length!==b.length)return false;for(let i=0;i<a.length;i++)if(a[i]!==b[i])return false;return true};
function form(o){const s=[o.b,o.l,o.r,o.g,o.w,o.e,id,B[id].lmm],z=ZW.get(o);if(z&&z.s.every((x,i)=>x===s[i]))return z.p;
 const e=o.e||[],k=zahlen([B[id].lmm,B[id].qmm,B[id].nw,o.r,o.g,o.w,o.l?1:0,e.length,...e],o.l||o.b),d=DW.get(o);let p;
 if(d&&gleich(d.k,k))p=d.p;else{p=formRoh(o);DW.set(o,{k,p})}ZW.set(o,{s,p});zwPlan();return p}
/* je Umriss p (Ausgabe von form): Maß, Mitte, Pfad und Rahmen, gültig solange p dieselben Zahlen hat */
function dauerP(p){let z=ZWM.get(p);if(z)return z;const k=zahlen([],p);z=DM.get(p);if(!z||!gleich(z.k,k)){z={k};DM.set(p,z)}ZWM.set(p,z);zwPlan();return z}
function formRoh(o){if(o.l)return umrissL(o.l,breiteL(o));let p=o.b;const E=new Set(o.e||[]);for(let t=0;t<o.g;t++)p=p.map((a,j)=>{if(E.has(j)||amRand(a))return a;const n=p.length,v=p[(j+n-1)%n],w=p[(j+1)%n];return[a[0]*.5+(v[0]+w[0])*.25,a[1]*.5+(v[1]+w[1])*.25]});
 return p.map((a,j)=>{const n=p.length,v=p[(j+n-1)%n],w=p[(j+1)%n],x=w[0]-v[0],y=w[1]-v[1],l=Math.hypot(x,y)||1;return[kl(a[0]+o.r*y/l,0,B[id].lmm),kl(a[1]-o.r*x/l,0,B[id].qmm)]})}
/* Kante (Jan 30.11.2026): die Fotos sind auf das Bauteil zugeschnitten, der Bildrand ist die Holzkante. Punkte auf dem Rand
   sind Ecken (zwischen zwei Randpunkten gerade), die Stützpunkte bleiben im Bild, also auch die Kurve (konvexe Hülle).
   Gespeichert werden die Punkte selbst: am Rand stimmen Bild und Label damit überein. */
/* bis 3 Pixel vor dem Rand zählt als Rand: Vorlabel-Masken enden oft 1 bis 3 Pixel davor */
const amRand=q=>{const e=3*B[id].lmm/(B[id].nw||1000);return q[0]<e||q[1]<e||q[0]>B[id].lmm-e||q[1]>B[id].qmm-e};
/* Ecken von Hand (o.e, Indizes in b): Alt-Klick auf einen Punkt oder Knopf im Punkt-Abschnitt, für Kanten im Bild */
/* Zahlen im Pfad auf 0,001 mm (Jan 02.12.2026, Tempo): mit allen 17 Stellen war das SVG von B021 5 MB groß. Stärkster
   Zoom sind 12 mm auf die Bildbreite, 0,001 mm ist dort unter 0,1 Bildschirmpunkt. Der Pfad ist nur Anzeige, gespeichert
   werden die Punkte. Gemerkt je Umriss (dauerP), solange Punkte, Ecken und Bildmaße gleich sind. */
const r3=x=>Math.round(x*1e3)/1e3;
const pfad=(p,e)=>{const z=dauerP(p),k=`${(e||[]).join()}|${B[id].lmm}|${B[id].qmm}|${B[id].nw}`;if(z.pk!==k){z.pd=pfadRoh(p,e);z.pk=k}return z.pd};
const pfadRoh=(p,e)=>{const n=p.length,E=new Set(e||[]),r=p.map((q,i)=>E.has(i)||amRand(q)),c=q=>`${r3(kl(q[0],0,B[id].lmm))} ${r3(kl(q[1],0,B[id].qmm))}`;return p.reduce((d,a,i)=>{const j=(i+1)%n,z=p[(i+n-1)%n],b=p[j],cc=p[(i+2)%n],u=r[i]?a:[a[0]+(b[0]-z[0])/6,a[1]+(b[1]-z[1])/6],v=r[j]?b:[b[0]-(cc[0]-a[0])/6,b[1]-(cc[1]-a[1])/6];return d+`C${c(u)} ${c(v)} ${r3(b[0])} ${r3(b[1])}`},`M${r3(p[0][0])},${r3(p[0][1])}`)+'Z'};
function mass(p){const z=dauerP(p);return z.m||(z.m=massRoh(p))}
function massRoh(p){let m={w:1e9},x=0;for(let g=0;g<180;g+=2){const u=[Math.cos(g*Math.PI/180),Math.sin(g*Math.PI/180)],q=p.map(a=>a[0]*u[0]+a[1]*u[1]),lo=Math.min(...q),hi=Math.max(...q);if(hi-lo<m.w)m={w:hi-lo,u,lo,hi};x=Math.max(x,hi-lo)}m.x=x;
 /* Kleinster Durchmesser wie mit der Schieblehre (Jan 04.12.2026, Messlinie ragte bei Abplatzungen weit über den Umriss):
    über jede Kante der konvexen Hülle, die engste gewinnt. Die Linie geht von der fernsten Ecke senkrecht auf diese Kante,
    berührt also beide Backen. Vorher: Richtung in 2-Grad-Schritten, Linie in der Mitte der Form. */
 const h=huelle(p);let f=null;for(let i=0;i<h.length&&h.length>2;i++){const a=h[i],b=h[(i+1)%h.length],l=Math.hypot(b[0]-a[0],b[1]-a[1]);if(l<1e-9)continue;const r=[(b[0]-a[0])/l,(b[1]-a[1])/l],n=[-r[1],r[0]],t=h.map(q=>Math.abs((q[0]-a[0])*n[0]+(q[1]-a[1])*n[1])),d=Math.max(...t);if(f&&d>=f.d)continue;
  /* Liegt gegenüber eine parallele Kante, alle ihre Ecken nehmen und die Linie in die Mitte der Überlappung legen */
  const s=h.filter((q,j)=>t[j]>d-1e-9*(1+d)).map(q=>(q[0]-a[0])*r[0]+(q[1]-a[1])*r[1]),s0=Math.max(0,Math.min(...s)),s1=Math.min(l,Math.max(...s)),x=s0<=s1?(s0+s1)/2:Math.min(...s)>l?l:0;f={d,n,e:[a[0]+r[0]*x,a[1]+r[1]*x]}}
 if(f&&f.d>0){const u=f.n,q=p.map(a=>a[0]*u[0]+a[1]*u[1]);m={w:f.d,u,lo:Math.min(...q),hi:Math.max(...q),x:Math.max(x,f.d)};m.v=[-u[1],u[0]];m.m=f.e[0]*m.v[0]+f.e[1]*m.v[1];return m}
 m.v=[-m.u[1],m.u[0]];const q=p.map(a=>a[0]*m.v[0]+a[1]*m.v[1]);m.m=(Math.min(...q)+Math.max(...q))/2;return m}
/* Konvexe Hülle (Andrew), gegen den Uhrzeigersinn ohne doppelten Endpunkt */
function huelle(p){const s=[...p].sort((a,b)=>a[0]-b[0]||a[1]-b[1]),k=(o,a,b)=>(a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0]),u=[],l=[];
 for(const q of s){while(l.length>1&&k(l[l.length-2],l[l.length-1],q)<=0)l.pop();l.push(q)}for(let i=s.length-1;i>=0;i--){const q=s[i];while(u.length>1&&k(u[u.length-2],u[u.length-1],q)<=0)u.pop();u.push(q)}
 return l.slice(0,-1).concat(u.slice(0,-1))}
const angs=p=>p.some(a=>a[0]<.8||a[1]<.8||a[0]>B[id].lmm-.8||a[1]>B[id].qmm-.8);
const wert=x=>px()?Math.round(x*B[id].px)+' px':fix(x)+' mm',gr=p=>angs(p)?'am Rand':wert(mass(p).w),wr=o=>(o.r>0?'+':'')+wert(o.r);
const folge=()=>{const l=S().o.map((o,i)=>i);if(!seiteL())return l.sort((a,b)=>(S().o[a].c??2)-(S().o[b].c??2));const o=S().o,f=j=>o[j].k==FUGE;return l.sort((a,b)=>f(b)-f(a)||(f(a)?a-b:lageB(o[a])-lageB(o[b])))},bu=i=>{const m=nummer(i);if(m)return m;const n=folge().indexOf(i);return String.fromCharCode(65+n%26)+(n>25?Math.floor(n/26):'')};
/* Nummern je Bauteilseite (Jan 28.11.2026, „A.01 Bohrloch“): Seite S1-S4 = A-D, laufende Nummer über alle Fotos
   dieser Seite des Balkens, in Fotoreihenfolge und im Foto entlang der langen Bildseite (Balkenachse). Liste und
   Enter folgen dann dieser Reihenfolge, sonst wie bisher der Konfidenz. Fugen sind keine Befunde (F1, F2).
   Nicht gespeichert, sondern aus der Lage gerechnet: ein neuer Befund weiter vorn verschiebt die Nummern dahinter. */
let NUMV=null;
const seiteL=()=>'ABCD'['1234'.indexOf(String(B[id].seite||''))]||null,lageB=o=>mitte(form(o))[B[id].qmm>B[id].lmm?1:0];
function nummer(i){const s=String(B[id].seite||''),L=seiteL();if(!L||!S().o[i])return null;const o=S().o[i];
 if(o.k==FUGE)return'F'+(S().o.slice(0,i+1).filter(x=>x.k==FUGE).length);
 if(!NUMV||NUMV.id!==id){let v=0;for(const j of gruppe(B[id].balken)){if(j==id)break;if(String(B[j].seite||'')!=s)continue;v+=((st[j]&&st[j].o)||B[j].roh||[]).filter(x=>x.k!=FUGE).length}NUMV={id,v};queueMicrotask(()=>NUMV=null)}
 const x=lageB(o),r=S().o.filter((q,j)=>q.k!=FUGE&&q!==o&&(lageB(q)<x||lageB(q)==x&&j<i)).length;return L+'.'+String(NUMV.v+r+1).padStart(2,'0')}
const mitte=p=>{const z=dauerP(p);return z.c||(z.c=[p.reduce((s,a)=>s+a[0],0)/p.length,p.reduce((s,a)=>s+a[1],0)/p.length])};
const doppelt=i=>{const p=form(S().o[i]),m=mitte(p),w=mass(p).w;return S().o.findIndex((o,j)=>{if(j==i)return false;const q=form(o),n=mitte(q);return Math.hypot(m[0]-n[0],m[1]-n[1])<Math.min(w,mass(q).w)*.4})};
const streit=i=>{if(i<0)return-1;const d=doppelt(i);return d>=0&&!S().o[i].ok&&!S().o[d].ok?d:-1};
const erstes=()=>folge().find(j=>!S().o[j].ok)??-1;
/* nächstes offenes Objekt im Ausschnitt, am nächsten zu o (Enter soll nicht wegspringen, Jan 28.11.2026) */
const imAusschnitt=o=>{const c=o?mitte(form(o)):[V[0]+V[2]/2,V[1]+V[3]/2];let b=-1,d=1e18;S().o.forEach((x,j)=>{if(x.ok)return;const m=mitte(form(x));if(m[0]<V[0]||m[1]<V[1]||m[0]>V[0]+V[2]||m[1]>V[1]+V[3])return;const e=Math.hypot(m[0]-c[0],m[1]-c[1]);if(e<d){d=e;b=j}});return b};
const naechstes=o=>{const b=imAusschnitt(o);return b>=0?b:erstes()};
function merk(){ewZug++;fwegZuletzt=gzurZuletzt=false;const s=S();s.h.push(JSON.stringify([s.o,sel]));if(s.h.length>80)s.h.shift();s.v=[];s.dreck=true}
function sag(t,k,f,bleibt){$('hin').hidden=false;$('hint').textContent=t;$('hink').hidden=!k;$('hink').innerHTML=k?ic({Rückgängig:'arrow-counter-clockwise',Schließen:'check'}[k]||'arrow-left')+`<span class="vs">${k}</span>`:'';$('hink').title=k||'';$('hink').onclick=()=>{stumm();f&&f()};clearTimeout(uhr);if(!bleibt)uhr=setTimeout(stumm,5000)}
function stumm(){$('hin').hidden=true;clearTimeout(uhr)}
function fehler(t){$('fehl').hidden=false;$('fehlt').textContent=t}$('fehlz').onclick=()=>$('fehl').hidden=true;
/* Bild */
const voll=()=>V[2]>=B[id].lmm-.01;
function ganz(){V=[0,0,B[id].lmm,B[id].qmm]}
// Rand frei (Felix 29.11.2026): Bild bis zu einem Viertel der Ansicht über den Rand hinaus schieben, weiter rauszoomen
function rand(){const L=B[id].lmm,Q=B[id].qmm,m=Math.max(V[2],V[3]*L/Q)*.25;V[0]=kl(V[0],Math.min(0,L-V[2])-m,Math.max(0,L-V[2])+m);V[1]=kl(V[1],Math.min(0,Q-V[3])-m*Q/L,Math.max(0,Q-V[3])+m*Q/L)}
function zoom(f,x,y,bald){x??=V[0]+V[2]/2;y??=V[1]+V[3]/2;const w=kl(V[2]*f,12,B[id].lmm*1.6),q=w/V[2];V=[x-(x-V[0])*q,y-(y-V[1])*q,w,V[3]*q];rand();if(!bald)return bildZ();
 /* Rad (Jan 02.12.2026): Trackpads schicken mehrere Ereignisse je Bildschirmbild. Der Ausschnitt gilt sofort (das nächste
    Ereignis rechnet seinen Ort damit), neu gezeichnet wird einmal vor dem nächsten Bild. */
 $('bild').setAttribute('viewBox',V.join(' '));if(!bildBald)bildBald=requestAnimationFrame(()=>{bildBald=0;if(id)bildZ()})}
function schwenk(x,y){V[0]+=x*V[2]*.15;V[1]+=y*V[3]*.15;rand();bildZ()}
/* Das Foto bleibt ein festes <image>, neu gebaut wird nur die Ebene darüber (Jan 01.12.2026: bei jedem Zoomen und
   Punktsetzen flackerte das Bild, weil der Browser das neu angelegte <image> erst wieder laden und dekodieren musste). */
function hgBild(sv){let im=sv.querySelector(':scope>image.hg'),eb=sv.querySelector(':scope>g.eb');
 if(!im||!eb){sv.innerHTML='<image class="hg" preserveAspectRatio="none"/><g class="eb"></g>';im=sv.firstChild;eb=sv.lastChild}
 if(im.getAttribute('href')!=B[id].src)im.setAttribute('href',B[id].src);im.setAttribute('width',B[id].lmm);im.setAttribute('height',B[id].qmm);return eb}
/* Schriftname nur neu holen, wenn die Optik neu gerechnet wurde (W() ist dann ein neues Objekt, gestalte() setzt
   --font-heading); getComputedStyle bei jedem Zeichnen zwang den Browser, das ganze SVG neu durchzurechnen. Breiten der
   Schilder je Schrift und Text gemerkt. Rahmen (links, rechts, oben, unten) je Umriss gemerkt. */
let SCHRIFT={w:null,s:''};const BREITE=new Map;
/* Zähler: jedes Zeichnen und jedes merk() zählt hoch. Die Entwurfssicherung rechnet nur, wenn er sich bewegt hat. */
let ewZug=0,bildBald=0;
function breiteT(f,t){const k=f+'|'+t;let b=BREITE.get(k);if(b===undefined){const c=document.createElement.ctx||=document.createElement('canvas').getContext('2d');c.font=f;b=c.measureText(t).width;if(document.fonts&&document.fonts.status=='loaded'){if(BREITE.size>5000)BREITE.clear();BREITE.set(k,b)}}return b}   // vor dem Laden der Schrift nicht merken
if(document.fonts)document.fonts.addEventListener('loadingdone',()=>BREITE.clear());
function rahmen(p){const z=dauerP(p);if(!z.r){let li=Infinity,re=-Infinity,ob=Infinity,un=-Infinity;for(const q of p){if(q[0]<li)li=q[0];if(q[0]>re)re=q[0];if(q[1]<ob)ob=q[1];if(q[1]>un)un=q[1]}z.r=[li,re,ob,un]}return z.r}
function bildZ(){ewZug++;const sv=$('bild'),r=sv.getBoundingClientRect();if(!r.width||!r.height)return;sv.setAttribute('viewBox',V.join(' '));const z=Math.max(V[2]/r.width,V[3]/r.height),T=matchMedia('(pointer:coarse)').matches;
 const w=W(),sw=w.strich;let s=MS.rasterSvg(z),tags='';
 if(SCHRIFT.w!==w)SCHRIFT={w,s:`600 ${w.sgr}px ${getComputedStyle(document.documentElement).getPropertyValue('--font-heading')}`};const schrift=SCHRIFT.s;
 const tag=(x,y,t,f,anker,i)=>{if(w.schild=='aus')return'';const k=w.sgr/13,h=20*k*z,b=(breiteT(schrift,t)+12*k)*z;x=kl(anker=='m'?x-b/2:x,0,Math.max(0,B[id].lmm-b));y=kl(y,0,Math.max(0,B[id].qmm-h));const ka=w.schild=='kasten';const dz=i==null?'pointer-events="none"':`class="schild" data-o="${i}"`;return`<g ${dz} transform="translate(${x} ${y}) scale(${z})">${ka?`<rect ${i==null?'':`data-o="${i}" `}width="${b/z}" height="${h/z}" rx="${Math.min(w.ecken,10)}" fill="${DUNKEL}" stroke="${f}" stroke-width="1"/>`:''}<text ${i==null?'':`data-o="${i}" `}x="${6*k}" y="${14.5*k}" font-size="${w.sgr}" fill="${ka?'#E5E7EB':'#fff'}" ${ka?'':'stroke="#000" stroke-width="4" paint-order="stroke" stroke-linejoin="round"'}>${t}</text></g>`};
 if(!nur){const G_=grp(),reihe=S().o.map((o,i)=>i).sort((a,b)=>(a==sel||mw.has(S().o[a]))-(b==sel||mw.has(S().o[b])));for(const i of reihe){if(F&&S().o[i].k==FUGE)continue;const o=S().o[i],a=i==sel&&!G_,h=a||G_&&mw.has(o),p=form(o),f=K[o.k][1],d=pfad(p,o.l?null:o.e),da=K[o.k][2]&&w.muster=='an'?`stroke-dasharray="${K[o.k][2].split(' ').map(x=>x*z).join(' ')}"`:'';
 s+=`<path class="o${a?' zg':''}" data-o="${i}" d="${d}" fill="${f}" fill-opacity="${h?w.fuell*.4:w.fuell}" stroke="${h?W().auswahl:DUNKEL}" stroke-width="${(h?sw+1.500*w.saum+2*w.ring:sw+2.500*w.saum)*z}"/>${h?`<path d="${d}" fill="none" stroke="${DUNKEL}" stroke-width="${(sw+1.500*w.saum)*z}" pointer-events="none"/>`:''}<path d="${d}" fill="none" stroke="${f}" stroke-width="${sw*z}" ${da} pointer-events="none"/>`;
 const[li,re,ob,un]=rahmen(p);
 if(!a)tags+=tag((li+re)/2,doppelt(i)>=0?un+8*z:ob-26*z,bu(i)+(o.ok?' ✓':''),f,'m',i);
 else if(!zeich&&o.l){const L=o.l,mp=`M${spline(L,Math.max(.2,2*z)).map(q=>q.join(' ')).join('L')}`;s+=`<path d="${mp}" fill="none" stroke="${DUNKEL}" stroke-width="${3.5*z}" pointer-events="none"/><path d="${mp}" fill="none" stroke="${W().auswahl}" stroke-width="${1.5*z}" pointer-events="none"/>`;
  for(let j=0;j<L.length-1;j++){const sp=stueck(L,j,Math.max(.2,2*z));s+=`<path class="ln" data-ln="${j}" d="M${sp.map(q=>q.join(' ')).join('L')}" fill="none" stroke="transparent" stroke-width="${(T?24:14)*z}"/>`}
  if(zieh&&zieh.t){const q=zieh.t.q;s+=`<circle cx="${q[0]}" cy="${q[1]}" r="${(w.pgr+6)*z}" fill="none" stroke="${W().akzent}" stroke-width="${2*z}" pointer-events="none"/>`}
  L.forEach((q,j)=>{const hier=j==pkt,g=(hier||!j||j==L.length-1?w.pgr+2:w.pgr)*z;s+=`<rect x="${q[0]-g}" y="${q[1]-g}" width="${2*g}" height="${2*g}" rx="${w.punkte=='rund'||j&&j<L.length-1?g:0}" fill="${hier?W().akzent:W().auswahl}" stroke="${DUNKEL}" stroke-width="${z}" pointer-events="none"/><circle class="pk" data-p="${j}" cx="${q[0]}" cy="${q[1]}" r="${(T?16:11)*z}" fill="transparent"/>`});
  tags+=tag((li+re)/2,ob-32*z<0?un+12*z:ob-32*z,w.schild=='kurz'?bu(i):`${bu(i)} ${K[o.k][0]}, ${wert(breiteL(o))}`,W().auswahl,'m',i)}
 else if(!zeich){if(w.linieM=='an'&&!angs(p)){const m=mass(p),P=x=>[m.u[0]*x+m.v[0]*m.m,m.u[1]*x+m.v[1]*m.m],A=P(m.lo),E=P(m.hi);s+=`<path d="M${A}L${E}" stroke="${DUNKEL}" stroke-width="${(w.mlin+2.500*w.saum)*z}" pointer-events="none"/><path d="M${A}L${E}" stroke="${W().auswahl}" stroke-width="${w.mlin*z}" pointer-events="none"/>`}
  if(p.length<=WENIG)for(let j=0;j<p.length;j++){const r=p[(j+1)%p.length];s+=`<path class="ln" data-lp="${j}" d="M${p[j].join(' ')}L${r.join(' ')}" fill="none" stroke="transparent" stroke-width="${(T?24:14)*z}"/>`}
  const dp=streit(i);if(dp>=0)s+=`<path d="${pfad(form(S().o[dp]),S().o[dp].e)}" fill="none" stroke="${K[S().o[dp].k][1]}" stroke-width="${sw*z}" stroke-dasharray="${6*z} ${8*z}" pointer-events="none"/>`;
  const E=new Set(o.e||[]);p.forEach((q,j)=>{const hier=auf&&j==pkt,ek=E.has(j)||amRand(q);if(p.length>WENIG&&j%(T?4:2)&&!hier&&!ek)return;const g=(hier?w.pgr+3:w.pgr)*(ek?1.2:1);if(w.punkte!='aus'||hier||ek)s+=`<rect x="${q[0]-g*z}" y="${q[1]-g*z}" width="${2*g*z}" height="${2*g*z}" rx="${ek?0:w.punkte=='rund'?g*z:0}" ${ek?`transform="rotate(45 ${q[0]} ${q[1]})"`:''} fill="${hier?W().akzent:W().auswahl}" stroke="${DUNKEL}" stroke-width="${z}" pointer-events="none"/><circle class="pk" data-p="${j}" cx="${q[0]}" cy="${q[1]}" r="${(T?16:11)*z}" fill="transparent"/>`});
  tags+=tag((li+re)/2,ob-32*z<0?un+12*z:ob-32*z,w.schild=='kurz'?bu(i):`${bu(i)} ${K[o.k][0]}, ${gr(p)}`,W().auswahl,'m',i)}}
 s+=tags;if(F)s+=fSvg(z,T);
 if(zeich&&zeich.length){const l=[...zeich,maus||zeich.at(-1)].join(' ');s+=`<polyline points="${l}" fill="none" stroke="${DUNKEL}" stroke-width="${(sw+2.500*w.saum)*z}"/><polyline points="${l}" fill="none" stroke="${W().auswahl}" stroke-width="${sw*z}"/>`;(strich?zeich.slice(0,1):zeich).forEach((q,i)=>{const g=(i?4:8)*z;s+=`<rect x="${q[0]-g}" y="${q[1]-g}" width="${2*g}" height="${2*g}" fill="${W().auswahl}" stroke="${DUNKEL}" stroke-width="${z}"/>`})}}
 if(zf){const d=pfad(zfPunkte(zf));s+=`<path d="${d}" fill="none" stroke="${DUNKEL}" stroke-width="${(sw+2.500*w.saum)*z}" pointer-events="none"/><path d="${d}" fill="none" stroke="${W().auswahl}" stroke-width="${sw*z}" pointer-events="none"/>`}
 s+=MS.linealSvg(z);hgBild(sv).innerHTML=s;sv.classList.toggle('zeichnen',!!zeich);$('fit').hidden=voll()&&V[2]<=B[id].lmm+.01&&Math.abs(V[0])<.01&&Math.abs(V[1])<.01;$('minus').disabled=V[2]>=B[id].lmm*1.6-.01;$('plus').disabled=V[2]<=12.01;
 const ein=px()?B[id].px:1,ziel=90*z*ein,e=10**Math.floor(Math.log10(ziel)),n=[5,2,1].find(x=>x*e<=ziel)*e;$('mstt').textContent=n+(px()?' px':' mm');$('mstb').style.width=n/ein/z+'px';knoepfe()}
function knoepfe(){MS.leiste();const s=S();$('rueck').hidden=F?!F.h.length:zeich?!zeich.length:!s.h.length;fLeiste();$('wieder').hidden=!!zeich||!s.v.length;$('sp').hidden=!s.dreck||!offen(id)}
/* Liste, Bearbeiten, Bilderleiste */
function liste(){const s=S(),n=s.o.length,g=n-offen(id);$('stand').textContent=n?`${g} von ${n} geprüft`:'';$('fort').max=n||1;$('fort').value=n?g:0;
 const G_=grp();$('liste').innerHTML=n?folge().map(i=>{const o=s.o[i],p=form(o),c=o.c===null?'neu':Math.round(o.c*100)+' %',un=o.c!==null&&o.c<.7;return`<li><button class="zl${G_&&mw.has(o)?' mw':''}" data-i="${i}" data-f="z${i}" aria-pressed="${G_?mw.has(o):i==sel}"><span class="n"><span class="bu">${bu(i)}</span><span class="kw" title="Alle offenen ${esc(K[o.k][0])} wählen (K)">${muster(o.k)}</span><span>${K[o.k][0]}</span></span><span class="mx">${gr(p)}</span><span class="ki ${o.ok?'ok':''}"${o.c==null?'':` title="Alle offenen ab ${Math.round(o.c*100)} % wählen (G)"`}>${o.ok?ic('check')+'<span class="vs">geprüft, </span>':un?ic('warning')+'<span class="vs">unsicher, </span>':''}<span class="kz">${c}</span>${o.c===null?'':`<i class="bk" style="--p:${o.c}"></i>`}</span></button></li>`}).join(''):`<li class="leer">Keine Objekte. Mit Zeichnen anlegen oder so speichern.</li>`}
const kacheln=(o,p)=>o.l?`<div><span>Länge</span><b>${wert(laengeL(o.l))}</b></div><div><span>Breite</span><b>${wert(breiteL(o))}</b></div>`:`<div><span>kleinster ⌀</span><b>${gr(p)}</b></div><div><span>größter ⌀</span><b>${angs(p)?'–':wert(mass(p).x)}</b></div>`;
/* Am Holz gemessen (Messschieber): je Person eine Zeile, Abweichung Bild minus Holz in mm, nur mit Maßstab */
const meine=o=>(o.m||[]).find(m=>m.von==ICH)||{},dz=x=>x==null?'':String(x).replace('.',',');
function abw(bild,holz){if(holz==null||px())return'';const d=bild-holz,pz=d/holz*100,gross=Math.abs(d)>1&&Math.abs(pz)>10;return`<output class="dv${gross?' gross':''}" title="Bild minus Holz">${d>0?'+':''}${fix(d)} mm</output>`}
function messung(o,p){const m=meine(o),ms=mass(p),an=angs(p),bild=[an?null:ms.w,an?null:ms.x],an2=(o.m||[]).filter(x=>x.von!=ICH);
 return`<details class="mess" ${messAuf||(o.m||[]).length?'open':''}><summary data-f="mess">${ic('caret-right')}Am Holz gemessen</summary><div class="mz">${[['min','kleinster ⌀',0],['max','größter ⌀',1]].map(([f,n,j])=>`<label for="m-${f}">${n}</label><span class="me"><input id="m-${f}" data-f="m-${f}" data-m="${f}" type="number" inputmode="decimal" min="0.1" max="5000" step="0.1" value="${m[f]??''}"><span>mm</span></span>${bild[j]==null?'<output></output>':abw(bild[j],m[f])}`).join('')}</div>${an2.map(x=>`<p class="an">${esc(x.von)}: ${dz(x.min)||'–'} / ${dz(x.max)||'–'} mm</p>`).join('')}</details>`}
const rg=(i,n,a,lo,hi,s,t,k,g)=>`<div class="rg"><div><label for="${i}">${n}</label><output id="${i}v" for="${i}">${t}</output></div><div><button class="ib" data-s="${i}" data-v="-1" data-f="${i}-" aria-label="${n}: ${k}">${ic('minus')}</button><input id="${i}" data-f="${i}" type="range" min="${lo}" max="${hi}" step="${s}" value="${a}" aria-valuetext="${t}"><button class="ib" data-s="${i}" data-v="1" data-f="${i}+" aria-label="${n}: ${g}">${ic('plus')}</button></div></div>`;
function insp(){const o=akt(),e=$('p-insp');if(grp())return inspGruppe(e);if(!o){e.innerHTML=`<p class="leer">${!S().o.length?'Kein Objekt im Bild.':offen(id)?'Objekt im Bild oder in der Liste wählen.':$('gut').hidden?'Alle Bilder geprüft und gespeichert.':'Alle Objekte geprüft.'}</p>`;return}
 const p=form(o);e.innerHTML=`<h2 class="titel">${bu(sel)} ${muster(o.k)} ${K[o.k][0]}${o.ok?' '+ic('check-circle'):''}</h2><div class="kpi">${kacheln(o,p)}</div>${messung(o,p)}
${o.l?`<fieldset><legend>Linie</legend>${rg('w','Breite',wPos(o.w,minW()),0,1000,1,wert(breiteL(o)),'schmaler','breiter')}</fieldset>`:`<fieldset><legend>Umriss</legend>${rg('r','Größe',o.r,-4,4,.1,wr(o),'kleiner','größer')}${rg('g','Glätten',o.g,0,8,1,o.g,'weniger','mehr')}</fieldset>`}
<fieldset><legend>Klasse<button type="button" class="ib klb" id="klb" data-f="klb" aria-label="Klassen bearbeiten" title="Klassen bearbeiten">${ic('pencil-simple')}</button></legend>${(R=>`<div class="kl">${R(KL.slice(0,HAUPT),0)}</div><details class="mehr" ${mehr||KL.indexOf(String(o.k))>=HAUPT?'open':''}><summary data-f="mehr">${ic('caret-right')}Weitere</summary><div class="kl">${R(KL.slice(HAUPT),HAUPT)}</div></details>`)((l,v)=>l.map((k,j)=>{const n=v+j;return`<label><input type="radio" name="kl" value="${k}" data-f="k${k}" ${k==o.k?'checked':''}>${muster(k)}<span>${K[k][0]}</span>${n<9?`<kbd aria-hidden="true">${n+1}</kbd>`:''}</label>`}).join(''))}</fieldset>
<details ${auf?'open':''}><summary data-f="det">${ic('caret-right')}Einzelnen Punkt verschieben</summary><p>Punkte im Bild ziehen oder hier schrittweise, 0,5 mm je Klick.</p><div class="pkt"><button class="ib" data-n="-1" data-f="n-" aria-label="Voriger Punkt">${ic('arrow-left')}</button><span class="mono">Punkt ${pkt+1}</span><button class="ib" data-n="1" data-f="n+" aria-label="Nächster Punkt">${ic('arrow-right')}</button>${o.l?'':`<button class="ib" data-ecke="1" data-f="ecke" aria-pressed="${(o.e||[]).includes(pkt)}" aria-label="Ecke" title="Ecke (Alt-Klick auf den Punkt)"><svg class="i" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 20V5h15" fill="none" stroke="currentColor" stroke-width="2"/><rect x="2.5" y="2.5" width="5" height="5" fill="currentColor"/></svg></button>`}${o.l?`<button class="ib" data-schere="1" data-f="schere" aria-label="Hier teilen" title="Hier teilen (X)" ${pkt>0&&pkt<o.l.length-1?'':'disabled'}>${ic('scissors')}</button>`:''}</div><div class="pkt" style="margin-top:8px">${[['Links',-1,0],['Rechts',1,0],['Hoch',0,-1],['Runter',0,1]].map(([t,x,y])=>`<button class="b" data-x="${x}" data-y="${y}" data-f="m${t}" aria-label="Punkt nach ${t.toLowerCase()}">${ic({Links:'arrow-left',Rechts:'arrow-right',Hoch:'arrow-left',Runter:'arrow-left'}[t]).replace('class="i"',`class="i" style="transform:rotate(${{Hoch:90,Runter:-90}[t]||0}deg)"`)}</button>`).join('')}</div></details>`}
function dopp(){const d=grp()?-1:streit(sel);$('dopp').hidden=d<0;if(d<0){$('dopp').innerHTML='';return}$('dopp').innerHTML=`<p>${ic('warning')}<span>${bu(sel)} und ${bu(d)} liegen auf derselben Stelle.</span></p><div>${[sel,d].sort((a,b)=>bu(a)<bu(b)?-1:1).map(i=>`<button class="b" data-weg="${i==sel?d:sel}" data-f="w${i}" title="${bu(i)} behalten">${ic('check')}<b class="bs" aria-hidden="true">${bu(i)}</b><span>${bu(i)} behalten</span></button>`).join('')}</div>`}
function fuss(){const s=S(),n=IDS.indexOf(id),o=akt(),g=$('gut'),fertig=!offen(id);$('kop').hidden=!!zeich||!o&&!grp();$('einf').hidden=!!zeich||!ablage();$('lo').hidden=!o;$('lo').querySelector('.bs').textContent='';
 if(grp()){const z=zahlG();g.hidden=!!zeich||!z;$('lo').hidden=!z;const nf=weit?ziel().size:0,bz=weit?` auf ${nf} ${nf==1?'Foto':'Fotos'}`:'';g.querySelector('span').textContent='';g.querySelector('.bs').innerHTML=z+(weit?BALKENW+nf:'');g.classList.toggle('weit',weit);g.title=`${z} bestätigen${bz}${weit?'':' (Enter)'}`;g.setAttribute('aria-label',g.title);g.querySelector('use').setAttribute('href','#i-check');
  $('lo').querySelector('.bs').innerHTML=z+(weit?BALKENW+nf:'');$('lo').title=`${z} verwerfen${bz}${weit?'':' (Entf)'}`;$('lo').setAttribute('aria-label',$('lo').title);fussRest(s,n);return}
 g.classList.remove('weit');g.removeAttribute('aria-label');$('lo').title='Löschen (Entf)';$('lo').removeAttribute('aria-label');g.hidden=!!zeich||fertig&&!s.dreck&&!!s.zeit&&!IDS.some(i=>i!=id&&(!st[i].zeit||st[i].dreck||offen(i)));const t=o?(o.ok?(fertig?'Speichern, nächstes Bild':'Nächstes Objekt'):streit(sel)>=0?'Beide lassen':'Stimmt'):fertig?'Speichern, nächstes Bild':'Erstes offenes Objekt';g.querySelector('span').textContent=t;g.title=t+' (Enter)';{const d=streit(sel);g.querySelector('.bs').textContent=o&&!o.ok&&d>=0?[bu(sel),bu(d)].sort().join(' + '):''}g.querySelector('use').setAttribute('href',fertig?'#i-floppy-disk':o&&!o.ok?'#i-check':'#i-arrow-right');
 fussRest(s,n)}
function fussRest(s,n){const sp=$('spstand');sp.textContent=s.dreck?'Nicht gespeicherte Änderungen':s.zeit?`Gespeichert ${s.zeit}`:'Noch nicht gespeichert';sp.title=sp.textContent;sp.dataset.stand=s.dreck?'dreck':s.zeit?'gut':'neu';
 kopfBalken();$('vor').disabled=!n;$('nach').disabled=n==IDS.length-1;
 film();knoepfe()}
/* Balken wählen im Kopf (Jan 27.11.2026): ID des aktuellen Balkens als Knopf, Liste aller Balken mit Fortschritt.
   Wahl springt zum ersten offenen Foto des Balkens. Kopf zeigt Foto ohne Balken-ID und Stelle im Balken. */
const ohneB=i=>{const n=name(i),b=B[i].balken;return n.startsWith(b+' ')?n.slice(b.length+1):n};
function kopfBalken(){vlKopf();const b=B[id].balken,l=gruppe(b),[f,n]=kopfZahl(b),k=$('bw'),nb=B[id].nb;k.querySelector('b').textContent=b;k.querySelector('.fn').textContent=nb;
 k.querySelector('.fz span').textContent=`${f}/${n}`;k.querySelector('.fz i').style.setProperty('--p',f/n);k.setAttribute('aria-label',`Balken ${b}${nb?' '+nb:''}, ${f} von ${n} fertig. Balken wählen`);
 $('pos').innerHTML=`<b>${esc(ohneB(id))}</b> <span>${l.indexOf(id)+1} von ${l.length}</span>`;if($('bwl').matches(':popover-open'))bwListe()}
function bwListe(){const g=new Map;for(const i of IDS){const b=B[i].balken;g.has(b)||g.set(b,[]);g.get(b).push(i)}const cur=B[id].balken;
 $('bwl').innerHTML=[...g].map(([b,l])=>{const f=l.filter(fertigF).length,nb=B[l[0]].nb;return`<button role="menuitem" class="bwz" data-bw="${esc(b)}" ${b==cur?'aria-current="true"':''} aria-label="${esc(b)}${nb?' '+esc(nb):''}, ${f} von ${l.length} fertig"><b>${esc(b)}</b><span class="fn">${esc(nb)}</span><span class="fz"><span>${f}/${l.length}</span><i style="--p:${f/l.length}"></i></span>${f==l.length?'<svg class="i" aria-hidden="true"><use href="#i-check"/></svg>':'<i class="lz"></i>'}</button>`}).join('')}
function bwLage(){const r=$('bw').getBoundingClientRect(),p=$('bwl'),schmal=innerWidth<1024;p.style.left=(schmal?8:Math.max(8,Math.min(r.left,innerWidth-p.offsetWidth-8)))+'px';p.style.top=(r.bottom+4)+'px';p.style.width=schmal?`calc(100vw - 16px)`:''}
$('bwl').addEventListener('beforetoggle',e=>{if(e.newState=='open')bwListe()});
$('bwl').addEventListener('toggle',e=>{const a=e.newState=='open';$('bw').setAttribute('aria-expanded',a);if(a){bwLage();const c=$('bwl').querySelector('[aria-current]')||$('bwl').firstChild;c&&(c.focus(),c.scrollIntoView({block:'nearest'}))}});
$('bwl').onclick=e=>{const t=e.target.closest('[data-bw]');if(!t||speichert)return;$('bwl').hidePopover();const b=t.dataset.bw;if(b==B[id].balken)return;const l=gruppe(b);oeffne(l.find(i=>!st[i].zeit||offen(i))||l[0])};
$('bwl').addEventListener('keydown',e=>{const d={ArrowDown:1,ArrowUp:-1}[e.key];if(!d&&e.key!='Home'&&e.key!='End')return;e.preventDefault();e.stopPropagation();const z=[...$('bwl').querySelectorAll('.bwz')],j=z.indexOf(document.activeElement);
 (e.key=='Home'?z[0]:e.key=='End'?z.at(-1):z[(j+d+z.length)%z.length]).focus()});
addEventListener('resize',()=>{if($('bwl').matches(':popover-open'))bwLage()});
/* Bilderleiste (Jan 26.11.2026): Balken > Seite > Foto. Der aktuelle Balken ist offen, die anderen zu; zugeklappte
   Balken zeichnen keine Bilder, darum bleibt die Leiste auch bei vielen Balken schnell. Neu gebaut wird nur bei
   Wechsel, Auf/Zu, Verwerfen; sonst ändert sich nur das aktuelle Foto. */
let filmAuf=new Set,filmFuer=null,filmId=null;const fweg=[];let fwegZuletzt=false;
const fertigF=i=>!!st[i].zeit&&!st[i].dreck&&!offen(i),gruppe=b=>IDS.filter(i=>B[i].balken==b);
const darfWeg=i=>!SATZ_L;          // alle Fotos, auch Fotobox, auch im Browser (Jan 28.11.2026); Recht prüft der Server
function zust(i){const t=st[i],n=t.o.length,of=offen(i);
 if(t.dreck)return['geändert','<circle cx="7" cy="7" r="4" class="zd"/>'];
 if(t.zeit&&!of)return['geprüft','<circle cx="7" cy="7" r="6" class="zg"/><path d="M4.2 7.2l2 2 3.6-4" class="zh"/>'];
 if(!n)return['leer','<circle cx="7" cy="7" r="5" class="zr"/>'];
 const a=(n-of)/n,w=a*2*Math.PI,x=7+5*Math.sin(w),y=7-5*Math.cos(w);
 return[`${of} von ${n} offen`,`<circle cx="7" cy="7" r="5" class="zo"/>${a>0?`<path d="M7 7V2A5 5 0 ${a>.5?1:0} 1 ${x.toFixed(2)} ${y.toFixed(2)}Z" class="zp"/>`:''}`]}
const zsvg=i=>`<svg class="zs" viewBox="0 0 14 14" aria-hidden="true">${zust(i)[1]}</svg>`,flab=i=>`${name(i)}: ${zust(i)[0]}`;
function kopfZahl(b){const l=gruppe(b),f=l.filter(fertigF).length;return[f,l.length]}
function filmBau(still){const e=$('p-film'),cur=B[id].balken;if(filmFuer!=cur){filmFuer=cur;filmAuf=new Set([cur])}filmId=id;
 const g=new Map;for(const i of IDS){const b=B[i].balken;g.has(b)||g.set(b,[]);g.get(b).push(i)}let h=SATZ_L?'':`<div class="vlkopf">${VL.etikett()}</div>`;
 for(const[b,l]of g){const auf=filmAuf.has(b),f=l.filter(fertigF).length,nb=B[l[0]].nb;
  h+=`<section class="fg${auf?' auf':''}${b==cur?' akt':''}" data-g="${esc(b)}"><div class="fkr"><button class="fk" data-k="${esc(b)}" data-f="g${esc(b)}" aria-expanded="${auf}" aria-label="${esc(b)}${nb?' '+esc(nb):''}, ${f} von ${l.length} fertig">${ic('caret-right')}<b>${esc(b)}</b>${nb?`<span class="fn">${esc(nb)}</span>`:''}<span class="fz"><span>${f}/${l.length}</span><i style="--p:${f/l.length}"></i></span></button>${SATZ_L?'':VL.knopf(b,`data-vl="${esc(b)}" data-f="vl${esc(b)}"`,'Balken vorlabeln')}${b==cur?kopfKnoepfe(b,l):''}</div>`;
  if(auf){const s=new Map;for(const i of l){const k=B[i].seite||'';s.has(k)||s.set(k,[]);s.get(k).push(i)}
   h+='<div class="fi">'+[...s].map(([k,li])=>`<div class="fs" role="group" aria-label="${k?'Seite '+k:esc(b)}">${k?`<span class="sl" aria-hidden="true">S${k}</span>`:''}${li.map(i=>`${i==id?'<span class="fc">':''}<button class="fb" data-b="${i}" data-f="b${i}" aria-label="${esc(flab(i))}" title="${esc(flab(i))}${darfWeg(i)?' (Entf verwirft)':''}" ${i==id?'aria-current="true"':''}><img src="${B[i].klein}" loading="lazy" alt="" width="56" height="40">${zsvg(i)}</button>${i==id&&darfWeg(i)?`<button class="ib fweg" data-weg="${i}" aria-label="Foto verwerfen" title="Foto verwerfen (Entf)"><svg class="i fx" viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="5" width="18" height="14"/><path d="M9.5 9.5l5 5M14.5 9.5l-5 5"/></svg></button>`:''}${i==id&&!SATZ_L?VL.knopf(b,`data-vlf="${i}" data-f="vlf"`,'Foto vorlabeln'):''}${i==id?'</span>':''}`).join('')}</div>`).join('')+'</div>'}
  h+='</section>'}
 const f=document.activeElement&&e.contains(document.activeElement)?document.activeElement.dataset.f:null;
 e.innerHTML=h;const c=e.querySelector('[aria-current]');if(!still)c&&c.scrollIntoView({block:'nearest',inline:'nearest'});if(f){const x=e.querySelector(`[data-f="${CSS.escape(f)}"]`);x&&x.focus({preventScroll:true})}}
/* Balkenebene: Auswahl (Regel) auf alle Fotos des Balkens ausdehnen. Zeichnung: Balken mit Haken. */
const BALKENW='<svg class="i" viewBox="0 0 24 24" aria-hidden="true"><path d="M2.5 9.5h19v8h-19zM8.5 9.5v8M14.5 9.5v8" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M8 5.2l2.2 2.2L15.5 2.8" fill="none" stroke="currentColor" stroke-width="1.8"/></svg>';
function kopfKnoepfe(b,l){const of=l.reduce((s,i)=>s+offen(i),0);if(!of&&!weit)return'';const t=weit?'Nur dieses Foto (B)':'Auswahl auf den ganzen Balken (B)';
 return`<button class="ib fwb" data-weit="1" data-f="weit" aria-pressed="${weit}" aria-label="${t}" title="${t}">${BALKENW}${weit?`<b class="bs">${zahlG()}</b>`:''}</button>`}
function film(){if(filmId!=id||!$('p-film').firstChild)return filmBau();{const w=$('p-film').querySelector('.fwb'),neu=kopfKnoepfe(B[id].balken,gruppe(B[id].balken));if(!!w!=!!neu||w&&w.getAttribute('aria-pressed')!=String(weit))return filmBau();if(w&&weit)w.querySelector('.bs').textContent=zahlG()}const b=$('p-film').querySelector(`[data-b="${CSS.escape(id)}"]`);if(!b)return;
 const l=flab(id);if(b.getAttribute('aria-label')==l)return;b.setAttribute('aria-label',l);b.title=l+(darfWeg(id)?' (Entf verwirft)':'');b.querySelector('.zs').innerHTML=zust(id)[1];
 const k=$('p-film').querySelector(`.akt .fk`),[f,n]=kopfZahl(B[id].balken),nb=B[id].nb;if(k){k.querySelector('.fz span').textContent=`${f}/${n}`;k.querySelector('.fz i').style.setProperty('--p',f/n);k.setAttribute('aria-label',`${B[id].balken}${nb?' '+nb:''}, ${f} von ${n} fertig`)}}
async function ruf(weg,d){const a=await fetch(weg,{method:'POST',headers:{'X-Aufnahme':'1'},body:JSON.stringify(d)});let j={};try{j=await a.json()}catch(e){}if(!a.ok)throw new Error(j.fehler||'Fehler '+a.status);return j}
async function fotoWeg(i){if(!i||!B[i]||speichert||zeich&&i==id)return;if(!darfWeg(i))return;const b=B[i],fl=[...$('p-film').querySelectorAll('.fb')],war=document.activeElement&&document.activeElement.closest&&document.activeElement.closest('#p-film')?fl.findIndex(x=>x.dataset.b==i):-2;
 try{await ruf(ICH=='mac'?'/api/loeschen':'/api/foto-weg',{balken:b.balken,seite:b.seite,nr:b.nr})}catch(e){return fehler('Nicht verworfen: '+(e instanceof TypeError?'Keine Verbindung zu Neurolign.':e.message))}
 const n=IDS.indexOf(i);IDS.splice(n,1);fweg.push({i,n});fwegZuletzt=true;zurKnopf();
 if(!IDS.length){id=null;$('p-film').innerHTML='';$('leerseite').hidden=false;$('leerseite').innerHTML='<p>Noch keine Fotos.</p>';$('bild').innerHTML='';return}
 if(i==id){const g=gruppe(b.balken);await oeffne(g.find(x=>IDS.indexOf(x)>=n)||g.at(-1)||IDS[Math.min(n,IDS.length-1)])}else filmBau();
 if(war>-2){const n2=[...$('p-film').querySelectorAll('.fb')],f=i==id||war<0?$('p-film').querySelector('[aria-current]'):n2[Math.min(war,n2.length-1)];(f||$('p-film').querySelector('.fb,.fk')).focus()}}
async function fotoZurueck(){const w=fweg.at(-1);if(!w||speichert)return;const b=B[w.i];
 try{await ruf(ICH=='mac'?'/api/zurueck':'/api/foto-zurueck',{balken:b.balken,seite:b.seite,nr:b.nr})}catch(e){return fehler('Nicht zurückgeholt: '+(e instanceof TypeError?'Keine Verbindung zu Neurolign.':e.message))}
 fweg.pop();IDS.splice(Math.min(w.n,IDS.length),0,w.i);zurKnopf();$('leerseite').hidden=true;await oeffne(w.i)}
function zurKnopf(){const z=$('fzur'),w=fweg.at(-1);z.hidden=!w;document.body.classList.toggle('mitzur',!!w);if(!w)return;const l=`${name(w.i)} zurückholen`;z.title=l+' (Strg Z)';z.setAttribute('aria-label',l);z.querySelector('img').src=B[w.i].klein}
function mal(){const f=document.activeElement&&document.activeElement.dataset?document.activeElement.dataset.f:null,y=$('p-insp').scrollTop;bildZ();liste();fuss();insp();dopp();$('p-insp').scrollTop=y;if(f&&!(document.activeElement&&document.activeElement.dataset.f==f)){const e=document.querySelector(`[data-f="${f}"]`);e&&e.focus({preventScroll:true})}}
function fokus(){const b=document.querySelector('.zl[aria-pressed=true]');if(b&&b.offsetParent){b.focus({preventScroll:true});b.scrollIntoView({block:'nearest'})}else $('gut').focus({preventScroll:true})}
function zeig(i){const p=form(S().o[i]),m=mitte(p);if(!voll()&&(m[0]<V[0]||m[1]<V[1]||m[0]>V[0]+V[2]||m[1]>V[1]+V[3])){V[0]=m[0]-V[2]/2;V[1]=m[1]-V[3]/2;rand()}}
function waehle(i,f){leeren();if(i!=sel){pkt=0;auf=false}sel=i;if(i>=0)zeig(i);mal();if(f)fokus()}
async function oeffne(i,f){const n=++lfd,lang=!B[i].qmm;if(lang)dispatchEvent(new CustomEvent('nl-laedt',{detail:true}));try{await messen(i)}catch(e){fehler(name(i)+': '+e.message);return}finally{if(lang&&n==lfd)dispatchEvent(new CustomEvent('nl-laedt',{detail:false}))}if(n!=lfd)return;id=i;geoeffnet=performance.now();leerHinweis=null;zeich=null;F=null;fz=null;leeren();werk();stumm();ganz();MS.foto();pkt=0;auf=false;sel=erstes();mal();if(f)fokus();fugenVorschlag(i);vorladen(i)}
/* Nachbarn vorladen (Ladezeiten, Jan 01.12.2026): Bild auf/ab zeigt das volle Foto sofort. Erst wenn das aktuelle
   steht, eins nach dem anderen, damit es nicht um die Leitung konkurriert. */
async function vorladen(i){const j=IDS.indexOf(i);for(const k of [IDS[j+1],IDS[j-1]]){if(!k||B[k].qmm||i!=id)continue;try{await messen(k)}catch(e){}}}
function reiter(t,f){tab=t;if(t=='film')requestAnimationFrame(()=>{const c=$('p-film').querySelector('[aria-current]')||$('p-film').querySelector('.akt');c&&c.scrollIntoView({block:'center',inline:'nearest'})});for(const n of['liste','insp','film']){$('p-'+n).classList.toggle('an',n==t);$('t-'+n).setAttribute('aria-selected',n==t);$('t-'+n).tabIndex=n==t?0:-1}if(f)$('t-'+t).focus()}
document.querySelector('.tabs').addEventListener('click',e=>{const b=e.target.closest('button');b&&reiter(b.id.slice(2))});
document.querySelector('.tabs').addEventListener('keydown',e=>{const d={ArrowRight:1,ArrowLeft:-1}[e.key];if(d){const r=['liste','insp','film'];reiter(r[(r.indexOf(tab)+d+3)%3],true);e.stopPropagation()}});
/* Aktionen */
function werk(){$('neu').setAttribute('aria-pressed',!!zeich);$('neu').querySelector('span').textContent=zeich?'Abbrechen':'Zeichnen';$('neu').title=zeich?'Abbrechen (Esc)':'Neues Objekt zeichnen (N)';$('neu').querySelector('use').setAttribute('href',zeich?'#i-x':FORMEN[FORM]);$('formen').hidden=!zeich;for(const b of $('formen').querySelectorAll('button'))b.setAttribute('aria-pressed',b.dataset.form==FORM)}
function umrisse(aus){nur=aus;$('aus').setAttribute('aria-pressed',aus);bildZ()}
function zeichnen(an,f){tipp=false;if(an&&MS.an())MS.zoll();if(f)FORM=f;zeich=an?[]:null;maus=null;zf=null;if(an){F=null;fz=null;sel=-1;umrisse(false);werk();formWahl(FORM)}else stumm();werk();mal()}
function zstand(){bildZ();$('hink').hidden=!zeich||zeich.length<3}
function linieFertig(){if(!zeich)return;if(RISS==null)return schliess();if(zeich.length<2)return sag('Mindestens zwei Punkte setzen.');const l=zeich.filter((q,i,a)=>!i||Math.hypot(q[0]-a[i-1][0],q[1]-a[i-1][1])>.05);if(l.length<2)return sag('Mindestens zwei Punkte setzen.');
 zeichnen(false);merk();const k=LID.has(letzte)?letzte:RISS;S().o.push({k,c:null,ok:true,r:0,g:0,b:null,l,w:LW??Math.max(1,minW()),m:[]});pkt=0;waehle(S().o.length-1,true)}
function schliess(){if(!zeich)return;if(zeich.length<3){sag('Mindestens drei Punkte setzen.','Schließen',schliess,true);$('hink').hidden=true;return}const p=zeich;zeichnen(false);merk();{const o=obj(letzte,null,p);o.ok=true;S().o.push(o)};waehle(S().o.length-1,true)}
/* Leeres Foto nie aus Versehen als fehlerfrei speichern (Fehler aus STATUS.md: Enter nach dem letzten Objekt springt zum
   nächsten Foto, ein zweites Enter speicherte es ungesehen leer). Kurz nach dem Öffnen zählt Enter nicht; ein nie
   gespeichertes Foto ohne Befund braucht ein zweites Enter nach dem Hinweis. */
let geoeffnet=0,leerHinweis=null;
function gut(taste){if(grp())return taste&&weit?sag('Für den ganzen Balken bitte klicken.'):gruppeTun('ok');const o=akt();if(taste&&performance.now()-geoeffnet<600)return;if(!o&&!S().o.length&&!S().zeit&&leerHinweis!==id){leerHinweis=id;return sag('Kein Befund. Noch mal Enter speichert das Foto als fehlerfrei.')}if(!o&&!offen(id)||o&&o.ok&&!offen(id))return speich();if(o&&o.ok){const f=imAusschnitt(o);waehle(f);return f<0?$('gut').focus({preventScroll:true}):fokus()}if(o&&!o.ok){merk();o.ok=true}const f=naechstes(o);waehle(f);f<0?$('gut').focus({preventScroll:true}):fokus()}
function weg(j){const s=S(),bl=s.o[j==sel?doppelt(j):sel],n=`${bu(j)} ${K[s.o[j].k][0]}`;merk();s.o.splice(j,1);waehle(s.o.indexOf(bl),true);sag(n+' gelöscht.','Rückgängig',rueck)}
function loesch(taste){if(grp()&&!zeich)return taste&&weit?sag('Für den ganzen Balken bitte klicken.'):gruppeTun('weg');if(!akt()||zeich)return;const n=`${bu(sel)} ${K[akt().k][0]}`;merk();S().o.splice(sel,1);waehle(erstes(),true);sag(n+' gelöscht.','Rückgängig',rueck)}
function hin(von,nach){const s=S(),h=von.pop();if(!h)return;nach.push(JSON.stringify([s.o,sel]));[s.o,sel]=JSON.parse(h);leeren();if(sel>=s.o.length)sel=-1;s.dreck=true;mal()}
function rueck(){if(F)return fRueck();if(zeich){zeich.pop();maus=null;return zstand()}stumm();hin(S().h,S().v)}
function wieder(){if(!zeich)hin(S().v,S().h)}
/* Plus/Minus an den Reglern (Jan 04.12.2026, Skala sprang auf dem iPad): nur Regler, Wert, Kacheln, Bild, Liste und Fuß
   neu, das Bearbeiten-Feld bleibt stehen wie beim Ziehen. */
function schritt(k,d){const o=akt(),n=k=='w'?Math.round(kl(o.w+d*.1,minW(),20)*100)/100:k=='r'?Math.round(kl(o.r+d*.1,-4,4)*10)/10:kl(o.g+d,0,8);if(n==o[k])return;merk();o[k]=n;if(k=='w')LW=n;
 if(!reglerZeig(k,o))return mal();bildZ();liste();fuss()}
function reglerZeig(k,o){const t=$(k),a=$(k+'v'),kp=I.querySelector('.kpi');if(!t||!a||!kp)return false;if(k=='w')t.value=wPos(o.w,minW());else t.value=o[k];
 const w=k=='r'?wr(o):k=='w'?wert(breiteL(o)):o.g;a.textContent=w;t.setAttribute('aria-valuetext',w);kp.innerHTML=kacheln(o,form(o));return true}
function setK(k){if(grp())return gruppeTun('k',+k);const o=akt();if(o&&o.k!=k){merk();o.k=letzte=+k;mal()}}
/* Stift tippt auf einen Punkt des gewählten Objekts: Punkt weg (Jan 04.12.2026); Riss behält 2, Fläche 3 Punkte */
function punktWeg(j){const o=akt();if(!o||o.k==FUGE&&o.l)return false;if(o.l){if(o.l.length<=2)return false;merk();o.l.splice(j,1);pkt=Math.min(j,o.l.length-1);mal();return true}
 if(form(o).length<=3)return false;merk();backe(o);o.b.splice(j,1);if(o.e)o.e=o.e.filter(x=>x!=j).map(x=>x>j?x-1:x);pkt=Math.min(j,o.b.length-1);mal();return true}
function backe(o){if(o.l)return;o.b=form(o);o.r=0;o.g=0}
function ecke(j){const o=akt();if(!o||o.l||!o.b[j])return;merk();backe(o);const e=new Set(o.e||[]);e.has(j)?e.delete(j):e.add(j);o.e=[...e].sort((a,b)=>a-b);if(!o.e.length)delete o.e;pkt=j;mal()}
/* Kopieren und Einfügen (Jan 30.11.2026): ein Befund, der aufs nächste Foto reicht, kommt mit Strg+C/Strg+V an dieselbe
   Stelle (Anteile der Bildseiten) und wird dort am Körper zurechtgeschoben. Ablage im Browser: übersteht Fotowechsel
   und Neuladen. Eingefügt heißt bestätigt, wie selbst gezeichnet. */
const ablage=()=>{try{const a=JSON.parse(localStorage.getItem('nl-ablage'));return Array.isArray(a)&&a.length?a:null}catch(e){return null}};
function kopieren(){if(zeich)return;const l=grp()?[...mw]:akt()?[akt()]:[];if(!l.length)return;const L=B[id].lmm,Q=B[id].qmm,rel=q=>[q[0]/L,q[1]/Q];
 const a=l.map(o=>o.l?{k:o.k,l:o.l.map(rel),w:o.w/L}:{k:o.k,p:form(o).map(rel),...(o.e&&o.e.length?{e:o.e}:{})});try{localStorage.setItem('nl-ablage',JSON.stringify(a))}catch(e){return fehler('Nicht kopiert.')}
 fuss();sag(a.length==1?`${bu(sel)} ${K[l[0].k][0]} kopiert.`:`${a.length} kopiert.`)}
function einfuegen(){if(zeich||F)return;const a=(ablage()||[]).filter(x=>K[x.k]);if(!a.length)return;const L=B[id].lmm,Q=B[id].qmm,ab=q=>drin([q[0]*L,q[1]*Q]);merk();
 const neu=a.map(x=>x.l?{k:x.k,c:null,ok:true,r:0,g:0,b:null,l:x.l.map(ab),w:Math.max(x.w*L,minW()),m:[]}:{k:x.k,c:null,ok:true,r:0,g:0,b:x.p.map(ab),...(Array.isArray(x.e)?{e:x.e.filter(j=>j<x.p.length)}:{}),m:[]});S().o.push(...neu);
 if(neu.length==1)waehle(S().o.length-1,true);else{leeren();mw=new Set(neu);sel=S().o.length-1;mal()}sag(neu.length==1?'Eingefügt.':`${neu.length} eingefügt.`,'Rückgängig',rueck)}
let LW=null;
/* Formen (Jan 28.11.2026): Polygon, Ellipse, Rechteck. Ellipse und Rechteck aufziehen, Umschalt = Kreis/Quadrat,
   Alt = von der Mitte. Ergebnis ist ein normaler Umriss (b), danach bearbeitbar wie gezeichnet. */
const FORMEN={poly:'#i-polygon',ell:'#i-ell',rect:'#i-rect'};let FORM='poly',zf=null;
try{const f=localStorage.getItem('nl-form');if(FORMEN[f])FORM=f}catch(e){}
function formWahl(f){FORM=f;try{localStorage.setItem('nl-form',f)}catch(e){}zf=null;werk();if(zeich)sag(f=='poly'?'Erster Punkt schließt den Umriss, Doppelklick oder Enter beendet einen Riss.':`Aufziehen. Umschalt: ${f=='ell'?'Kreis':'Quadrat'}, Alt: von der Mitte.`,f=='poly'?'Schließen':null,schliess,true),$('hink').hidden=true;bildZ()}
function zfKasten(f){const a=f.a;let dx=f.b[0]-a[0],dy=f.b[1]-a[1];if(f.s){const m=Math.max(Math.abs(dx),Math.abs(dy));dx=Math.sign(dx||1)*m;dy=Math.sign(dy||1)*m}
 const p=f.m?[a[0]-dx,a[1]-dy]:a,q=[a[0]+dx,a[1]+dy];return[kl(Math.min(p[0],q[0]),0,B[id].lmm),kl(Math.min(p[1],q[1]),0,B[id].qmm),kl(Math.max(p[0],q[0]),0,B[id].lmm),kl(Math.max(p[1],q[1]),0,B[id].qmm)]}
function zfPunkte(f){const[x0,y0,x1,y1]=zfKasten(f),w=x1-x0,h=y1-y0;if(FORM=='ell')return[...Array(72)].map((_,i)=>[x0+w/2+w/2*Math.cos(i*Math.PI/36),y0+h/2+h/2*Math.sin(i*Math.PI/36)]);
 const n=kl(Math.round(2*(w+h)/B[id].lmm*80),28,120),st=2*(w+h)/n,o=[];for(const[a,b]of[[[x0,y0],[x1,y0]],[[x1,y0],[x1,y1]],[[x1,y1],[x0,y1]],[[x0,y1],[x0,y0]]]){const L=Math.hypot(b[0]-a[0],b[1]-a[1]),k=Math.max(1,Math.round(L/st));for(let j=0;j<k;j++)o.push([a[0]+(b[0]-a[0])*j/k,a[1]+(b[1]-a[1])*j/k])}return o}
/* Nur geklickt statt aufgezogen (Jan 04.12.2026, am Laptop kein neuer Befund, weil Rechteck gemerkt war): weiter als
   Polygon mit diesem ersten Punkt, Klicken setzt also immer Punkte. */
function zfFertig(f){const[x0,y0,x1,y1]=zfKasten(f),z=sv.getScreenCTM().a;if((x1-x0)*z<6||(y1-y0)*z<6){if(!zeich)return bildZ();formWahl('poly');zeich.push(f.a);return zstand()}const p=zfPunkte(f);zeichnen(false);merk();const o=obj(letzte,null,p);if(FORM=='rect'){o.b=flae(p)<0?[...p].reverse():p;o.e=o.b.map((q,j)=>j).filter(j=>(o.b[j][0]==x0||o.b[j][0]==x1)&&(o.b[j][1]==y0||o.b[j][1]==y1))}o.ok=true;S().o.push(o);waehle(S().o.length-1,true)}
/* Riss: Punkte einzeln, Teilen an einem Punkt (beide Teile behalten Klasse und Zustand), Einrasten an anderen Linien */
function teilen(i,j){const s=S(),o=s.o[i];if(!o||!o.l||j<=0||j>=o.l.length-1)return false;const b={...JSON.parse(JSON.stringify(o)),l:o.l.slice(j).map(q=>[...q]),m:[]};o.l=o.l.slice(0,j+1);s.o.push(b);return true}
function schere(){const o=akt();if(!o||!o.l)return;if(pkt<=0||pkt>=o.l.length-1)return sag('Einen Punkt zwischen den Enden wählen.');merk();teilen(sel,pkt);pkt=o.l.length-1;mal();sag('Geteilt.','Rückgängig',rueck)}
/* Wenige Punkte (Vorlabel, vl.vereinfachen): jeder ist ein Griff und bewegt nur sich, die Kurve bleibt glatt */
const WENIG=26;            // gezeichnete Umrisse haben mindestens 28 Punkte und behalten das weiche Ziehen
function schieb(basis,j,dx,dy){const n=basis.length;return basis.map((q,i)=>{let t=Math.abs(i-j);t=Math.min(t,n-t);const f=n<=WENIG?+(t==0):Math.exp(-t*t/3);return[kl(q[0]+f*dx,0,B[id].lmm),kl(q[1]+f*dy,0,B[id].qmm)]})}
let speichert=false;
/* Objekt so, wie der Server es speichert. Geöffnete Fotos haben Bearbeitungsform (b, r, g in mm), nie geöffnete noch
   die Form vom Server (p in Anteilen). form() rechnet mit dem aktuellen Foto, darum kurz umschalten. */
function zumServer(o,i){if(!B[i].qmm)return{...o,c:o.c??undefined};const alt=id;id=i;try{return{...o.x,k:o.k,ok:o.ok,c:o.c??undefined,m:o.m&&o.m.length?o.m:undefined,e:!o.l&&o.e&&o.e.length?o.e:undefined,p:form(o).map(q=>[q[0]/B[i].lmm,q[1]/B[i].qmm]),...(o.l?{l:o.l.map(q=>[q[0]/B[i].lmm,q[1]/B[i].qmm]),w:o.w/B[i].lmm}:{})}}finally{id=alt}}
/* Entwurf im Browser (Jan 02.12.2026, Felix labelt ohne Jan): ungespeicherte Änderungen alle 4 s und beim Verlassen in
   localStorage nl-entwurf:<Foto>, mit dem Server-Stand, auf dem sie beruhen. Nach Absturz, leerem Akku oder Neuladen kommen
   sie zurück, wenn der Server-Stand noch derselbe ist; sonst bleibt der Entwurf liegen und es kommt ein Hinweis.
   Gespeichert (nicht mehr geändert) = Entwurf weg. Entwürfe älter als 14 Tage fallen weg. */
const EW='nl-entwurf:',ewFremd=new Set(),ewText={};let ewVoll=false,ewBereit=false,ewZugGesehen=-1;
function ewSchluessel(){const l=[];try{for(let j=0;j<localStorage.length;j++){const k=localStorage.key(j);if(k&&k.startsWith(EW))l.push(k)}}catch(e){}return l}
/* Nur wenn seit dem letzten Mal gezeichnet oder gemerkt wurde (ewZug): sonst kostete jeder Takt bei B021 über 10 ms
   (Text aller geänderten Fotos bauen und vergleichen), auch ohne Änderung. Aufräumen läuft immer. */
function entwurfSichern(){if(!ewBereit)return;const neu=ewZug!==ewZugGesehen;ewZugGesehen=ewZug;if(neu)for(const i of IDS){if(!st[i].dreck||ewFremd.has(i))continue;let t;
  try{t=JSON.stringify({zeit:Date.now(),stand:B[i].zv||null,objekte:st[i].o.map(o=>zumServer(o,i))})}catch(e){console.error('Entwurf',i,e);continue}
  if(ewText[i]&&ewText[i].slice(ewText[i].indexOf(',"stand"'))==t.slice(t.indexOf(',"stand"')))continue;  // ohne Zeit verglichen
  try{localStorage.setItem(EW+i,t);ewText[i]=t}catch(e){if(!ewVoll){ewVoll=true;fehler('Ungespeicherte Änderungen konnten im Browser nicht zwischengesichert werden. Bitte öfter speichern.')}}}
 for(const k of ewSchluessel()){const i=k.slice(EW.length);if(B[i]&&!st[i].dreck&&!ewFremd.has(i)){try{localStorage.removeItem(k)}catch(e){}delete ewText[i]}}}
function entwurfHolen(){const da=[],alt=[];for(const k of ewSchluessel()){const i=k.slice(EW.length);let d=null;try{d=JSON.parse(localStorage.getItem(k))}catch(e){}
  if(!d||!Array.isArray(d.objekte)||Date.now()-(+d.zeit||0)>14*864e5){if(!d||Date.now()-(+d.zeit||0)>14*864e5)try{localStorage.removeItem(k)}catch(e){}continue}
  if(!B[i])continue;                                   // anderes Foto-Set (Kodytek) oder Foto verworfen: liegen lassen
  if((d.stand||null)!==(B[i].zv||null)){ewFremd.add(i);alt.push(i);continue}
  st[i].o=d.objekte;st[i].dreck=true;ewText[i]=localStorage.getItem(k);da.push(i)}
 ewBereit=true;
 if(alt.length)fehler(`Ältere ungespeicherte Änderungen an ${alt.map(name).join(', ')} nicht übernommen: dort wurde inzwischen gespeichert. Sie bleiben im Browser liegen.`);
 return da}
setInterval(entwurfSichern,4000);addEventListener('pagehide',entwurfSichern);document.addEventListener('visibilitychange',()=>{if(document.hidden)entwurfSichern()});
async function sichern(i){const t=st[i],j=await ruf('/api/label',{name:i,stand:B[i].zv,objekte:t.o.map(o=>zumServer(o,i))});t.zeit=uhrzeit(j.zeit);B[i].zv=j.zeit;t.dreck=false}

/* Gruppiert annehmen (Jan 26.11.2026): mehrere offene Vorlabel auf einmal bestätigen, verwerfen oder umklassifizieren.
   Auswahl in Liste und Bild: Strg/Cmd-Klick einzeln, Umschalt-Klick Bereich, Klick aufs Klassenmuster alle offenen
   dieser Klasse (K), Klick auf die Konfidenz alle offenen ab diesem Wert (G), Strg+A alle offenen. Eine Regel lässt
   sich auf den ganzen Balken ausdehnen (B, Knopf im Kopf der Bilderleiste); das wird sofort gespeichert. Rückgängig
   statt Nachfrage. */
let mw=new Set,regel=null,weit=false;const gzur=[];let gzurZuletzt=false;
const trifft=(o,r)=>!o.ok&&(r.art=='alle'||r.art=='k'&&o.k==r.k||r.art=='c'&&o.c!=null&&o.c>=r.c-1e-9);
function grp(){return mw.size>1||weit}
function leeren(){mw=new Set;regel=null;weit=false}
function ziel(){if(!weit)return new Map([[id,[...mw]]]);const m=new Map;for(const i of gruppe(B[id].balken)){const l=st[i].o.filter(o=>trifft(o,regel));if(l.length)m.set(i,l)}return m}
function zahlG(){let n=0;for(const l of ziel().values())n+=l.length;return n}
function einzeln(){const o=[...mw][0];leeren();sel=o?S().o.indexOf(o):-1}
function waehleRegel(r){if(zeich)return;regel=r;weit=false;mw=new Set(S().o.filter(o=>trifft(o,r)));if(mw.size<2)einzeln();mal();lFokus();if(sel<0&&!mw.size)sag('Nichts offen.')}
function umschalten(i){const o=S().o[i];if(!grp()){mw=new Set(sel>=0?[S().o[sel]]:[])}regel=null;weit=false;mw.has(o)?mw.delete(o):mw.add(o);sel=i;if(mw.size<2)einzeln();mal();lFokus()}
function bereich(i){if(sel<0)return waehle(i,true);const f=folge(),a=f.indexOf(sel),b=f.indexOf(i);regel=null;weit=false;mw=new Set(f.slice(Math.min(a,b),Math.max(a,b)+1).map(j=>S().o[j]));if(mw.size<2){leeren();return waehle(i,true)}mal()}
function balkenweit(){if(zeich)return;if(!weit&&!gruppe(B[id].balken).some(i=>offen(i)))return sag('Nichts offen.');if(weit){weit=false;mw=new Set(S().o.filter(o=>trifft(o,regel)));if(mw.size<2)einzeln()}else{regel=regel||{art:'alle'};weit=true;mw=new Set(S().o.filter(o=>trifft(o,regel)))}mal()}
function lFokus(){const b=document.querySelector('.zl.mw')||document.querySelector('.zl[aria-pressed=true]');if(b&&b.offsetParent&&document.activeElement&&document.activeElement.closest&&document.activeElement.closest('#liste'))b.focus({preventScroll:true})}
async function gruppeTun(art,k){const z=ziel(),n=zahlG();if(!n||speichert)return;const wort={ok:'bestätigt',weg:'verworfen',k:'→ '+(K[k]||[''])[0]}[art];
 if(!weit){merk();const s=S();if(art=='weg')s.o=s.o.filter(o=>!mw.has(o));else for(const o of mw)art=='ok'?o.ok=true:o.k=k;
  if(art=='k'){letzte=+k;mal()}else{leeren();sel=erstes();mal();fokus()}sag(`${n} ${wort}`,'Rückgängig',rueck);return}
 const vor=[];for(const[i,l]of z){const t=st[i],w=new Set(l);vor.push([i,JSON.stringify(t.o)]);if(art=='weg')t.o.splice(0,t.o.length,...t.o.filter(o=>!w.has(o)));else for(const o of l)art=='ok'?o.ok=true:o.k=+k;t.dreck=true}
 gzur.push(vor);fwegZuletzt=false;gzurZuletzt=true;if(art=='k')letzte=+k;leeren();sel=erstes();mal();filmBau();
 const fehl=await alleSichern(vor.map(v=>v[0]));mal();filmBau();if(fehl)return fehler('Nicht gespeichert: '+fehl);sag(`${n} ${wort}, ${z.size} ${z.size==1?'Foto':'Fotos'}`,'Rückgängig',gruppeRueck,true)}
async function alleSichern(l){speichert=true;let f='';try{for(const i of l){try{await sichern(i)}catch(e){f=`${name(i)}: ${e instanceof TypeError?'Keine Verbindung zu Neurolign.':e.message}`}}}finally{speichert=false}return f}
async function gruppeRueck(){const vor=gzur.pop();if(!vor||speichert)return;gzurZuletzt=gzur.length>0;stumm();for(const[i,j]of vor){const t=st[i];t.o.splice(0,t.o.length,...JSON.parse(j));t.dreck=true}
 leeren();sel=erstes();mal();filmBau();const fehl=await alleSichern(vor.map(v=>v[0]));mal();filmBau();if(fehl)fehler('Nicht gespeichert: '+fehl)}
function inspGruppe(e){const z=ziel(),je={};let n=0;for(const l of z.values())for(const o of l){je[o.k]=(je[o.k]||0)+1;n++}const ks=Object.keys(je),eins=ks.length==1?ks[0]:null;
 e.innerHTML=`<h2 class="titel gt"><span class="mono">${n}</span>${weit?`<span class="gw" title="Fotos dieses Balkens">${BALKENW}<span class="mono">${z.size}</span></span>`:''}</h2>
<ul class="gk">${ks.sort((a,b)=>je[b]-je[a]).map(k=>`<li>${muster(k)}<span>${esc(K[k][0])}</span><span class="mono">${je[k]}</span></li>`).join('')}</ul>
<fieldset><legend>Klasse</legend>${(R=>`<div class="kl">${R(KL.slice(0,HAUPT),0)}</div><details class="mehr" ${mehr||eins&&KL.indexOf(eins)>=HAUPT?'open':''}><summary data-f="mehr">${ic('caret-right')}Weitere</summary><div class="kl">${R(KL.slice(HAUPT),HAUPT)}</div></details>`)((l,v)=>l.map((k,j)=>{const m=v+j;return`<label><input type="radio" name="kl" value="${k}" data-f="k${k}" ${k==eins?'checked':''}>${muster(k)}<span>${K[k][0]}</span>${m<9?`<kbd aria-hidden="true">${m+1}</kbd>`:''}</label>`}).join(''))}</fieldset>
<div class="gb"><button class="b" data-weit="1" data-f="weit2" aria-pressed="${weit}" aria-label="${weit?'Nur dieses Foto':'Auswahl auf den ganzen Balken'}" title="${weit?'Nur dieses Foto':'Auswahl auf den ganzen Balken'} (B)">${BALKENW}</button><button class="b" data-leer="1" data-f="leer" aria-label="Auswahl aufheben" title="Auswahl aufheben (Esc)">${ic('x')}</button></div>`}
async function speich(){if(zeich)return sag('Erst den Umriss schließen oder abbrechen.');if(speichert)return;speichert=true;const alt=id,s=S(),vor=JSON.stringify(s.o);
 try{const a=await fetch('/api/label',{method:'POST',headers:{'X-Aufnahme':'1'},body:JSON.stringify({name:alt,stand:B[alt].zv,objekte:s.o.map(o=>zumServer(o,alt))})}),j=await a.json();if(!a.ok)throw Error(j.fehler);s.zeit=uhrzeit(j.zeit);B[alt].zv=j.zeit}
 catch(e){speichert=false;return fehler('Nicht gespeichert: '+(e instanceof TypeError?'Keine Verbindung zu Neurolign.':e.message))}
 speichert=false;s.dreck=JSON.stringify(s.o)!=vor;$('fehl').hidden=true;dispatchEvent(new CustomEvent('nl-gesichert'));if(id!=alt||s.dreck)return mal();
 const n=IDS.indexOf(alt),of=offen(alt),t=`${name(alt)} gespeichert${of?`, ${of} noch offen`:''}.`,naechst=[...IDS.slice(n+1),...IDS.slice(0,n)].find(i=>!st[i].zeit||st[i].dreck||offen(i));
 if(naechst){await oeffne(naechst,true);sag(t,'Dorthin zurück',()=>oeffne(alt,true))}else{mal();sag(of?t:t+' Alle Fotos fertig.')}}
$('liste').onclick=e=>{const b=e.target.closest('.zl');if(!b||zeich)return;const i=+b.dataset.i,o=S().o[i];if(e.shiftKey)return bereich(i);if(e.ctrlKey||e.metaKey)return umschalten(i);
 if(e.target.closest('.kw'))return waehleRegel({art:'k',k:o.k});if(e.target.closest('.ki')&&o.c!=null)return waehleRegel({art:'c',c:o.c});waehle(i,true)};
$('dopp').onclick=e=>{const b=e.target.closest('button');if(!b)return;weg(+b.dataset.weg)};
const I=$('p-insp');I.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;const d=b.dataset;if(d.weit)return balkenweit();if(d.leer){leeren();return mal()}if(d.s)return schritt(d.s,+d.v);if(d.schere)return schere();if(d.ecke)return ecke(pkt);const o=akt(),n=(o.l||o.b).length;if(d.n){pkt=(pkt+ +d.n+n)%n;return mal()}if(d.x){merk();if(o.l){const q=o.l[pkt];o.l[pkt]=drin([q[0]+d.x*.5,q[1]+d.y*.5])}else{backe(o);o.b=schieb(o.b,pkt,d.x*.5,d.y*.5)}mal()}});
I.addEventListener('toggle',e=>{if(e.target.classList.contains('mehr')){mehr=e.target.open;return}if(e.target.classList.contains('mess')){messAuf=e.target.open;return}if(e.target.open!=auf){auf=e.target.open;bildZ()}},true);
let gem=null;I.addEventListener('input',e=>{const t=e.target;if(t.type!='range')return;if(gem!==t){merk();gem=t}const o=akt();o[t.id]=t.id=='w'?wAus(+t.value,minW()):+t.value;if(t.id=='w')LW=o.w;const w=t.id=='r'?wr(o):t.id=='w'?wert(breiteL(o)):o.g;$(t.id+'v').textContent=w;t.setAttribute('aria-valuetext',w);I.querySelector('.kpi').innerHTML=kacheln(o,form(o));bildZ()});
I.addEventListener('change',e=>{const t=e.target;if(t.name=='kl')setK(t.value);else if(t.dataset.m)messen_holz(t.dataset.m,t.value);else if(t.type=='range'){gem=null;liste();fuss()}else{gem=null;mal()}});
function messen_holz(f,roh){const o=akt();if(!o)return;const w=roh===''?null:+String(roh).replace(',','.');if(w!=null&&!(w>0&&w<=5000))return mal();merk();o.m=(o.m||[]).map(x=>({...x}));let m=o.m.find(x=>x.von==ICH);if(!m){m={von:ICH,min:null,max:null};o.m.push(m)}m[f]=w;o.m=o.m.filter(x=>x.min!=null||x.max!=null);mal()}
I.addEventListener('click',e=>{if(e.target.closest('#klb'))klDialog()});
$('neu').onclick=()=>zeichnen(!zeich);$('formen').onclick=e=>{const b=e.target.closest('button');if(!b)return;const l=[...$('formen').querySelectorAll('button')],eng=matchMedia('(max-width:1023px)').matches&&b.dataset.form==FORM;formWahl((eng?l[(l.indexOf(b)+1)%l.length]:b).dataset.form);werk();if(eng)$('formen').querySelector('[aria-pressed=true]').focus()};$('rueck').onclick=rueck;$('wieder').onclick=wieder;$('minus').onclick=()=>zoom(1/.6);$('plus').onclick=()=>{const o=akt();zoom(.6,...(o?mitte(form(o)):[]))};$('fit').onclick=()=>{ganz();bildZ()};$('aus').onclick=()=>umrisse(!nur);
$('raster').onclick=()=>MS.raster();$('zoll').onclick=()=>MS.zoll();$('weiten').onclick=e=>{const b=e.target.closest('button');if(!b)return;const l=[...$('weiten').querySelectorAll('button')],eng=matchMedia('(max-width:1023px)').matches&&b.getAttribute('aria-pressed')=='true';MS.weite(+(eng?l[(l.indexOf(b)+1)%l.length]:b).dataset.w);if(eng)$('weiten').querySelector('[aria-pressed=true]').focus()};$('zl-ok').onclick=()=>MS.einmessen();$('zl-l').addEventListener('keydown',e=>{if(e.key=='Enter'){e.preventDefault();MS.einmessen()}else if(e.key=='Escape'){e.preventDefault();e.target.value='';$('bild').focus()}});
const wechsel=d=>{const i=IDS[IDS.indexOf(id)+d];if(i)oeffne(i)};$('vor').onclick=()=>wechsel(-1);$('nach').onclick=()=>wechsel(1);$('p-film').onclick=e=>{const b=e.target.closest('button');if(!b)return;const d=b.dataset;if(d.k){filmAuf.has(d.k)?filmAuf.delete(d.k):filmAuf.add(d.k);filmBau();const k=$('p-film').querySelector(`[data-k="${CSS.escape(d.k)}"]`);k&&k.focus();return}if(d.weg)return fotoWeg(d.weg);if(d.weit)return balkenweit();if(b.classList.contains('vlmehr'))return VL.menue(b);
 if((d.vl||d.vlf)&&b.getAttribute('aria-disabled')!='true')return vorlabeln(d.vl||B[d.vlf].balken,d.vlf);if(d.vl||d.vlf)return;if(d.b&&!speichert)oeffne(d.b)};$('fzur').onclick=fotoZurueck;$('sp').onclick=speich;$('gut').onclick=()=>gut();$('lo').onclick=()=>loesch();$('kop').onclick=kopieren;$('einf').onclick=einfuegen;

/* Klassen bearbeiten (Jan 26.11.2026): umbenennen, Farbe, Gruppe, neu, löschen. Jede Änderung gilt sofort für alle.
   Löschen mit Objekten heißt zusammenlegen; Rückgängig unten im Fenster. */
const D=$('kld'),hexvon=f=>{const c=document.createElement.ctx2||=document.createElement('canvas').getContext('2d');c.fillStyle='#000';c.fillStyle=f;return c.fillStyle};
let kWeg=null;
function klDialog(){kWeg=null;klMal();$('klh').hidden=true;D.showModal()}
function klMal(){const d=KD,z=d.zahl||{},g=d.gruppen,akt_=d.klassen.filter(k=>k.aktiv),f=document.activeElement&&D.contains(document.activeElement)?document.activeElement.dataset.f:null;
 $('kll').innerHTML=g.map((gn,n)=>`<section><input class="gn" type="text" value="${esc(gn)}" data-g="${esc(gn)}" data-f="g${n}" aria-label="Gruppe ${esc(gn)}" maxlength="20"><ul>${akt_.filter(k=>k.gruppe==gn).map(k=>{const zahl=z[k.id]||0;
  if(kWeg==k.id)return`<li class="weg-zeile">${muster(k.id)}<span class="nm">${esc(k.name)}</span><span class="zz">${zahl}</span>${ic('arrow-right')}<select data-f="ziel" id="klziel" aria-label="Objekte von ${esc(k.name)} zu">${akt_.filter(x=>x.id!=k.id).map(x=>`<option value="${x.id}">${esc(x.name)}</option>`).join('')}</select><button type="button" class="ib prim" data-ok="${k.id}" data-f="ok${k.id}" aria-label="Zusammenlegen" title="Zusammenlegen">${ic('check')}</button><button type="button" class="ib" data-nein="1" data-f="nein" aria-label="Abbrechen" title="Abbrechen">${ic('x')}</button></li>`;
  return`<li><input type="color" value="${hexvon(K[k.id][1])}" data-c="${k.id}" data-f="c${k.id}" aria-label="Farbe ${esc(k.name)}" title="Farbe">${muster(k.id)}<input type="text" value="${esc(k.name)}" data-n="${k.id}" data-f="n${k.id}" aria-label="Name" maxlength="30"><select data-gr="${k.id}" data-f="gr${k.id}" aria-label="Gruppe von ${esc(k.name)}">${g.map(x=>`<option ${x==gn?'selected':''}>${esc(x)}</option>`).join('')}</select><span class="zz" title="Objekte">${zahl||''}</span><button type="button" class="ib weg" data-w="${k.id}" data-f="w${k.id}" aria-label="${esc(k.name)} löschen" title="Löschen" ${akt_.length<2?'disabled':''}>${ic('trash')}</button></li>`}).join('')}</ul><button type="button" class="ib" data-neu="${esc(gn)}" data-f="neu${n}" aria-label="Neue Klasse in ${esc(gn)}" title="Neue Klasse">${ic('plus')}</button></section>`).join('')+`<section><button type="button" class="b" data-neu="" data-f="neug" aria-label="Neue Gruppe" title="Neue Gruppe">${ic('plus')}${ic('list-bullets')}</button></section>`;
 if(f){const e=D.querySelector(`[data-f="${f}"]`);e&&e.focus()}else if(kWeg!=null)$('klziel').focus()}
function frei(basis,liste){let n=basis,i=2;while(liste.some(x=>x.toLowerCase()==n.toLowerCase()))n=`${basis} ${i++}`;return n}
async function klPost(daten,hin){try{const a=await fetch('/api/klassen',{method:'POST',headers:{'X-Aufnahme':'1'},body:JSON.stringify(daten)}),j=await a.json();if(!a.ok)throw Error(j.fehler);klassenSetzen(j);klMal();mal();if(hin)klHin(...hin);else $('klh').hidden=true;return j}
 catch(e){klHin(e instanceof TypeError?'Keine Verbindung zu Neurolign.':e.message);klMal()}}
function klHin(t,undo){$('klh').hidden=false;$('klht').textContent=t;$('klhz').hidden=!undo}
function umhaengen(alt,neu,zurueck){for(const i of IDS){for(const o of st[i].o){if(!zurueck&&o.k==alt){o.k=neu;o.x={...o.x,kv:alt}}else if(zurueck&&o.k==neu&&o.x&&o.x.kv==alt){o.k=alt;o.x={...o.x,kv:undefined}}}for(const o of B[i].roh||[]){if(!zurueck&&o.k==alt){o.k=neu;o.kv=alt}else if(zurueck&&o.k==neu&&o.kv==alt){o.k=alt;delete o.kv}}}}
D.addEventListener('change',e=>{const t=e.target,d=t.dataset;
 if(d.n!==undefined){const v=t.value.trim();if(!v||v==K[d.n][0]){t.value=K[d.n][0];return}klPost({art:'aendern',id:+d.n,name:v})}
 else if(d.c!==undefined)klPost({art:'aendern',id:+d.c,farbe:t.value});
 else if(d.gr!==undefined)klPost({art:'aendern',id:+d.gr,gruppe:t.value});
 else if(d.g!==undefined){const v=t.value.trim();if(!v||v==d.g){t.value=d.g;return}klPost({art:'gruppe',alt:d.g,neu:v})}});
D.addEventListener('keydown',e=>{if(e.key=='Enter'&&e.target.matches('input[type=text]')){e.preventDefault();e.target.blur()}});
D.addEventListener('click',async e=>{const b=e.target.closest('button');if(!b)return;const d=b.dataset;
 if(d.w){const id_=+d.w,lokal=IDS.reduce((s,i)=>s+st[i].o.filter(o=>o.k==id_).length,0);if((KD.zahl||{})[id_]||lokal){kWeg=id_;return klMal()}const n=K[id_][0];await klPost({art:'weg',id:id_},[`${n} gelöscht`,true])}
 else if(d.ok){const alt=+d.ok,neu=+$('klziel').value,n=K[alt][0],z=Math.max(KD.zahl[alt]||0,IDS.reduce((s,i)=>s+st[i].o.filter(o=>o.k==alt).length,0));kWeg=null;const j=await klPost({art:'weg',id:alt,in:neu},[`${n} → ${K[neu][0]}: ${z}`,true]);if(j){umhaengen(alt,neu);mal()}}
 else if(d.nein){kWeg=null;klMal()}
 else if(d.neu!==undefined){const gr=d.neu||frei('Neue Gruppe',KD.gruppen),n=frei('Neue Klasse',KD.klassen.filter(k=>k.aktiv).map(k=>k.name));const j=await klPost({art:'neu',name:n,gruppe:gr});if(j){const k=j.klassen.find(x=>x.aktiv&&x.name==n);const f=k&&D.querySelector(`[data-n="${k.id}"]`);if(f){f.focus();f.select()}}}});
$('klhz').onclick=async()=>{const l=KD.zurueck;const j=await klPost({art:'zurueck'});if(j&&l&&l.in!=null){umhaengen(l.id,l.in,true);mal()}};
$('klx').onclick=()=>D.close();D.addEventListener('close',()=>{const b=$('klb');b&&b.focus()});

/* Klebefugen-Raster (Jan 28.11.2026, fugen.py): Schar paralleler Linien über das Bild. Ziehen an einer Linie
   verschiebt alle, das Quadrat in der Mitte einer Linie nur diese (Randlamellen sind manchmal anders dick, Felix),
   der runde Griff dreht um die Bildmitte. Doppelklick ins Bild fügt eine Linie an, Doppelklick aufs Quadrat nimmt sie
   weg, aus dem Bild gezogen fällt sie weg. Felder Anzahl und Abstand (Jan 28.11.2026 „viel zu viele Fugen“): n Linien
   im gleichen Abstand ab der ersten; die letzte Linie ziehen stellt den Abstand ein (die erste bleibt). Außerhalb des
   Rasters verschiebt Ziehen an einer Fuge die ganze Linie, statt einen Punkt einzufügen.
   Enter übernimmt: jede Linie wird ein Objekt der Klasse Fuge, vorhandene Fugen des Fotos werden ersetzt.
   Bei BSH (Holzart) oder bekannter Lamellendicke kommt der Vorschlag des Finders beim Öffnen als offene Vorlabel. */
let F=null,fz=null;const VORS={},VOLL=[-1e9,1e9];
const fGeo=w=>{const r=w*Math.PI/180;return{d:[Math.cos(r),Math.sin(r)],n:[-Math.sin(r),Math.cos(r)],c:[B[id].lmm/2,B[id].qmm/2]}};
/* a: Grenzen längs der Linien (zur Bildmitte), für Endstücke; ohne a über das ganze Bild */
function fSeg(x,w,a=VOLL){const{d,n,c}=fGeo(w),m=[c[0]+x*n[0],c[1]+x*n[1]];let lo=a[0],hi=a[1];
 for(const[a,r,g]of[[m[0],d[0],B[id].lmm],[m[1],d[1],B[id].qmm]]){if(Math.abs(r)<1e-12){if(a<0||a>g)return null;continue}const t1=-a/r,t2=(g-a)/r;lo=Math.max(lo,Math.min(t1,t2));hi=Math.min(hi,Math.max(t1,t2))}
 return hi-lo>2?[[m[0]+lo*d[0],m[1]+lo*d[1]],[m[0]+hi*d[0],m[1]+hi*d[1]]]:null}
const fProj=(p,w)=>{const{n,c}=fGeo(w??F.w);return(p[0]-c[0])*n[0]+(p[1]-c[1])*n[1]};
function fGleich(a,x0,w){const R=Math.hypot(B[id].lmm,B[id].qmm)/2,o=[];for(let k=Math.floor((-R-x0)/a);k<=Math.ceil((R-x0)/a);k++){const x=x0+k*a;if(fSeg(x,w))o.push(x)}return o}
const fReihe=(n,a,x0)=>[...Array(Math.max(1,n))].map((_,k)=>x0+k*a);   // n Linien im Abstand a ab x0 (Jan 28.11.2026)
function fAbstand(){const d=F.s.slice(1).map((x,i)=>x-F.s[i]).sort((a,b)=>a-b);return d.length?d[d.length>>1]:fLamDef()}
const fLamDef=()=>px()?B[id].lmm/8:B[id].lam||(VORS[id]&&VORS[id].lamelle_mm)||40;
function fugenAn(){if(FUGE==null||zeich)return;if(F)return fugenAus();leeren();sel=-1;const eig=S().o.filter(o=>o.k==FUGE&&o.l&&o.l.length>1);let w=0,s;
 if(eig.length){const a=eig[0].l[0],b=eig[0].l.at(-1);w=Math.atan2(b[1]-a[1],b[0]-a[0])*180/Math.PI;if(w>90)w-=180;if(w<=-90)w+=180;s=eig.map(o=>fProj(mitte([o.l[0],o.l.at(-1)]),w))}
 else if(VORS[id]&&passt(VORS[id],id)){w=VORS[id].winkel;s=VORS[id].lagen.map(x=>x*B[id].lmm)}
 else{w=B[id].fw??0;const l=fLamDef();s=fReihe(3,l,-l)}   // drei Linien um die Mitte, Anzahl und Abstand im Feld
 let a=[...VOLL];if(eig.length){const{d,c}=fGeo(w),t=eig.flatMap(o=>[o.l[0],o.l.at(-1)]).map(p=>(p[0]-c[0])*d[0]+(p[1]-c[1])*d[1]);a=[Math.min(...t)-.01,Math.max(...t)+.01]}
 F={w,s:s.sort((a,b)=>a-b),h:[],a};$('lam-l').value='';$('lam-n').value='';mal();$('bild').focus({preventScroll:true})}
function fugenAus(){F=null;fz=null;mal()}
function fMerk(){F.h.push(JSON.stringify([F.w,F.s,F.a]));if(F.h.length>80)F.h.shift()}
function fRueck(){const h=F.h.pop();if(!h)return;[F.w,F.s,F.a]=JSON.parse(h);mal()}
function fLeiste(){const b=$('fugen');b.hidden=FUGE==null||!!zeich;b.setAttribute('aria-pressed',!!F);b.title=F?'Klebefugen verwerfen (Esc)':'Klebefugen (F)';$('lam').hidden=!F;
 if(!F)return;const f=$('lam-l');f.hidden=f.nextElementSibling.hidden=px();if(document.activeElement!=f)f.placeholder=fix(fAbstand());
 const g=$('lam-w');if(document.activeElement!=g)g.value=Math.round(F.w*10)/10;const nf=$('lam-n');if(document.activeElement!=nf)nf.value=F.s.filter(x=>fSeg(x,F.w,F.a)).length}
function fSvg(z,T){const spann=i=>F.s.length>1&&i==F.s.length-1,w=W(),f=K[FUGE]?K[FUGE][1]:w.akzent,h=(w.pgr+2)*z;let s='',mi=-1;
 F.s.forEach((x,i)=>{if(fSeg(x,F.w,F.a)&&(mi<0||Math.abs(x)<Math.abs(F.s[mi])))mi=i});
 F.s.forEach((x,i)=>{const g=fSeg(x,F.w,F.a);if(!g)return;const d=`M${g[0]}L${g[1]}`,m=mitte(g);
  s+=`<path d="${d}" stroke="${DUNKEL}" stroke-width="${(w.strich+2.5*w.saum)*z}" pointer-events="none"/><path d="${d}" stroke="${f}" stroke-width="${w.strich*z}" pointer-events="none"/><path data-fz="${i}" d="${d}" stroke="transparent" stroke-width="${(T?24:14)*z}" style="cursor:${spann(i)?'col-resize':'move'}">${spann(i)?'<title>Ziehen: Abstand</title>':''}</path>`+
   `<rect x="${m[0]-h}" y="${m[1]-h}" width="${2*h}" height="${2*h}" fill="${w.auswahl}" stroke="${DUNKEL}" stroke-width="${z}" pointer-events="none"/><circle data-fl="${i}" cx="${m[0]}" cy="${m[1]}" r="${(T?16:11)*z}" fill="transparent" style="cursor:ns-resize"/>`;
  if(i==mi){const{n:nv}=fGeo(F.w),l=(w.pgr+6)*z;g.forEach((p,k)=>{s+=`<path d="M${p[0]-nv[0]*l} ${p[1]-nv[1]*l}L${p[0]+nv[0]*l} ${p[1]+nv[1]*l}" stroke="${DUNKEL}" stroke-width="${5*z}" pointer-events="none"/><path d="M${p[0]-nv[0]*l} ${p[1]-nv[1]*l}L${p[0]+nv[0]*l} ${p[1]+nv[1]*l}" stroke="${w.akzent}" stroke-width="${2.5*z}" pointer-events="none"/><circle data-fe="${k}" cx="${p[0]}" cy="${p[1]}" r="${(T?18:13)*z}" fill="transparent" style="cursor:ew-resize"/>`});
   const q=[g[0][0]+.7*(g[1][0]-g[0][0]),g[0][1]+.7*(g[1][1]-g[0][1])],r=(w.pgr+4)*z;s+=`<circle cx="${q[0]}" cy="${q[1]}" r="${r}" fill="${w.akzent}" stroke="${DUNKEL}" stroke-width="${z}" pointer-events="none"/><circle data-fr="1" cx="${q[0]}" cy="${q[1]}" r="${(T?18:13)*z}" fill="transparent" style="cursor:grab"/>`}});
 return s}
function fRunter(e,a,d){if(d.fr!==undefined){fMerk();fz={art:'dreh',a,w0:F.w};return true}
 if(d.fe!==undefined){fMerk();if(e.detail>1){F.a=[...VOLL];fz=null;bildZ();return true}fz={art:'ende',k:+d.fe};return true}
 if(d.fl!==undefined){fMerk();if(e.detail>1){F.s.splice(+d.fl,1);fz=null;bildZ();return true}fz={art:'eine',i:+d.fl,a,s0:[...F.s]};return true}
 if(d.fz!==undefined){fMerk();fz={art:F.s.length>1&&+d.fz==F.s.length-1?'spann':'alle',a,s0:[...F.s]};return true}
 if(e.detail>1){fMerk();F.s.push(fProj(a));F.s.sort((x,y)=>x-y);bildZ();return true}return false}
function fZieh(e){const a=ort(e);if(fz.art=='ende'){const{d,c}=fGeo(F.w),t=(a[0]-c[0])*d[0]+(a[1]-c[1])*d[1];if(fz.k)F.a[1]=Math.max(t,F.a[0]+5);else F.a[0]=Math.min(t,F.a[1]-5);return bildZ()}if(fz.art=='dreh'){const c=[B[id].lmm/2,B[id].qmm/2];F.w=fz.w0+(Math.atan2(a[1]-c[1],a[0]-c[0])-Math.atan2(fz.a[1]-c[1],fz.a[0]-c[0]))*180/Math.PI}
 else if(fz.art=='spann'){const s0=fz.s0,x0=s0[0],b=s0.at(-1)-x0,L=fProj(a)-x0;if(Math.abs(b)>1e-9&&Math.abs(L)>=5*(s0.length-1))F.s=s0.map(x=>x0+(x-x0)*L/b)}
 else{const ds=fProj(a)-fProj(fz.a);if(fz.art=='alle')F.s=fz.s0.map(x=>x+ds);else{F.s=[...fz.s0];F.s[fz.i]+=ds}}bildZ()}
function fFertig(){F.s=F.s.filter(x=>fSeg(x,F.w,F.a)).sort((a,b)=>a-b);mal()}
/* Ausrichtung einstellbar (Jan 28.11.2026 „Raster falsch orientiert“, „nicht nur 90 grad“): 90° drehen, Gradfeld,
   runder Griff, Pfeil links/rechts. Länge (Endstücke): Querstriche an den Enden der mittleren Linie ziehen, Doppelklick
   darauf = wieder ganz. */
function fWinkel(){const v=+String($('lam-w').value).replace(',','.');if(!isFinite(v)||!F)return;fMerk();F.w=((v+90)%180+180)%180-90;if(F.w==-90)F.w=90;mal()}
/* Vorschlag nur, wenn er zur gemerkten Ausrichtung des Balkens passt (höchstens 20° daneben) */
const passt=(v,i)=>{if(B[i].fw==null)return true;const d=Math.abs(((v.winkel-B[i].fw)%180+180)%180);return Math.min(d,180-d)<=20};
function f90(){if(!F)return;fMerk();const a=fAbstand(),k=F.s.length;F.w=F.w+90>90?F.w-90:F.w+90;F.s=fReihe(k,a,-a*(k-1)/2);F.a=[...VOLL];mal()}
function fLam(){const v=+String($('lam-l').value).replace(',','.');if(!(v>=5&&v<=300)||!F)return;fMerk();F.s=fReihe(F.s.length,v,F.s[0]??0);mal()}
function fAnzahl(){const v=Math.round(+$('lam-n').value);if(!(v>=1&&v<=60)||!F)return;fMerk();F.s=fReihe(v,fAbstand(),F.s[0]??0);mal()}
async function fUebernehmen(){if(!F)return;const linien=F.s.map(x=>fSeg(x,F.w,F.a)).filter(Boolean),getippt=+String($('lam-l').value).replace(',','.'),
  lam=px()?null:Math.round((getippt>=5&&getippt<=300?getippt:fAbstand())*2)/2,b=B[id].balken,i=id,fw=Math.round(F.w*10)/10;
 F=null;fz=null;merk();const s=S();s.o=s.o.filter(o=>o.k!=FUGE);for(const g of linien)s.o.push({k:FUGE,c:null,ok:true,r:0,g:0,b:null,l:g.map(drin),w:Math.max(1,minW()),m:[]});
 sel=erstes();mal();sag(`${linien.length} Fugen`,'Rückgängig',rueck);
 const neuL=lam&&linien.length>1&&lam>=5&&lam<=300&&lam!=B[i].lam;if(!neuL&&fw==B[i].fw)return;
 try{const d={balken:b,winkel:fw,lamelle_mm:neuL?lam:B[i].lam};await ruf('/api/lamelle',d);for(const j of IDS)if(B[j].balken==b){B[j].lam=d.lamelle_mm;B[j].fw=fw}}catch(e){fehler('Lamellendicke nicht gespeichert: '+(e instanceof TypeError?'Keine Verbindung zu Neurolign.':e.message))}}
async function fugenVorschlag(i){const b=B[i];if(FUGE==null||SATZ_L||!(b.bsh||b.lam)||i in VORS)return;VORS[i]=null;let j;
 try{const a=await fetch('/api/fugen?name='+encodeURIComponent(i));j=await a.json();if(!a.ok)throw Error(j.fehler)}catch(e){delete VORS[i];return fehler('Fugen-Vorschlag: '+(e instanceof TypeError?'Keine Verbindung zu Neurolign.':e.message))}
 VORS[i]=j.vorschlag;if(!j.vorschlag||!passt(j.vorschlag,i)||id!=i||F||zeich||st[i].o.some(o=>o.k==FUGE)||fertigF(i))return;const v=j.vorschlag;
 for(const x of v.lagen){const g=fSeg(x*b.lmm,v.winkel);if(g)st[i].o.push({k:FUGE,c:Math.min(.99,Math.round(v.guete/15*100)/100),ok:false,r:0,g:0,b:null,l:g.map(drin),w:Math.max(1,minW()),x:{q:'fugen'},m:[]})}
 if(sel<0)sel=erstes();mal()}
$('fugen').onclick=fugenAn;$('lam-90').onclick=f90;$('lam-ok').onclick=()=>fUebernehmen();$('lam-l').addEventListener('keydown',e=>{if(e.key=='Enter'){e.preventDefault();fLam()}else if(e.key=='Escape'){e.preventDefault();e.target.value='';$('bild').focus()}});
$('lam-l').addEventListener('change',fLam);$('lam-n').addEventListener('change',fAnzahl);$('lam-n').addEventListener('keydown',e=>{if(e.key=='Enter'){e.preventDefault();fAnzahl()}else if(e.key=='Escape'){e.preventDefault();$('bild').focus()}});$('lam-w').addEventListener('change',fWinkel);$('lam-w').addEventListener('keydown',e=>{if(e.key=='Enter'){e.preventDefault();fWinkel()}else if(e.key=='Escape'){e.preventDefault();$('bild').focus()}});

/* Zeiger */
const sv=$('bild'),ort=e=>{const q=new DOMPoint(e.clientX,e.clientY).matrixTransform(sv.getScreenCTM().inverse());return[q.x,q.y]},drin=a=>[kl(a[0],0,B[id].lmm),kl(a[1],0,B[id].qmm)];
/* Näher als 8 Bildschirmpunkte am Bildrand (Holzkante): genau auf den Rand, dort wird der Punkt eine Ecke */
const fang=q=>{const r=8/sv.getScreenCTM().a,L=B[id].lmm,Q=B[id].qmm;return[q[0]<r?0:q[0]>L-r?L:q[0],q[1]<r?0:q[1]>Q-r?Q:q[1]]};
/* Doppelklick auf einen Punkt selbst erkennen: Chrome meldet bei pointerdown oft detail 0 (Jan 30.11.2026) */
let doppelLetzt={t:0,j:null},doppelZuletzt=false;
function doppel(e,j){const n=performance.now(),d=e.detail>1||(n-doppelLetzt.t<450&&doppelLetzt.j===j);doppelLetzt={t:d?0:n,j};doppelZuletzt=d;return d}
sv.onpointerdown=e=>{if(e.button)return;const a=ort(e),d=e.target.dataset;if(e.pointerType=='pen')stiftDa=true;else if(e.pointerType=='touch'&&stiftDa){const frei=!zeich&&!F,o=d.o!==undefined?+d.o:(d.p??d.ln??d.lp)!==undefined?sel:-1;
  if(frei&&o>=0&&o==sel&&!grp()&&akt()){zieh={j:0,a,x:e.clientX,y:e.clientY,an:false,ganz:true};sv.setPointerCapture(e.pointerId);return}
  pan={x:e.clientX,y:e.clientY,v:[...V],w:false,o,finger:true,still:!frei};sv.setPointerCapture(e.pointerId);return}if(F&&!zeich&&fRunter(e,a,d)){sv.setPointerCapture(e.pointerId);return}if(!zeich&&MS.runter(e,drin(a))){sv.setPointerCapture(e.pointerId);return}if(!zeich&&MS.an()){pan={x:e.clientX,y:e.clientY,v:[...V],w:false,o:-1,mess:drin(a)};sv.setPointerCapture(e.pointerId);return}if(zeich&&FORM!='poly'){zf={a:fang(drin(a)),b:fang(drin(a)),s:e.shiftKey,m:e.altKey};sv.setPointerCapture(e.pointerId);return}if(zeich&&FORM=='poly'&&e.pointerType=='pen'&&(!zeich.length||tipp&&zeich.length==1)){strich={p:[drin(a)],x:e.clientX,y:e.clientY,an:false,leer:false,vor:zeich.length?zeich[0]:null};sv.setPointerCapture(e.pointerId);return}if(zeich){const z=sv.getScreenCTM().a;if(zeich.length>2&&Math.hypot(a[0]-zeich[0][0],a[1]-zeich[0][1])*z<16){e.preventDefault();return schliess()}if(e.detail>1&&zeich.length>=2){e.preventDefault();return linieFertig()}zeich.push(fang(drin(a)));if(tipp&&e.pointerType=='pen'&&zeich.length==2)return linieFertig();return zstand()}
 if(d.p!==undefined&&e.altKey&&akt()&&!akt().l)return ecke(+d.p);
 if(d.p!==undefined&&doppel(e,d.p)&&akt()&&!akt().l){const o=akt(),j=+d.p;if(form(o).length>3){merk();backe(o);o.b.splice(j,1);if(o.e)o.e=o.e.filter(x=>x!=j).map(x=>x>j?x-1:x);pkt=Math.min(j,o.b.length-1);mal()}return}
 if(d.lp!==undefined&&akt()&&!akt().l){const o=akt(),j=+d.lp+1;merk();backe(o);o.b.splice(j,0,fang(drin(a)));if(o.e)o.e=o.e.map(x=>x>=j?x+1:x);pkt=j;zieh={j,a,x:e.clientX,y:e.clientY,an:true,neu:true,s:o.b.map(q=>[...q])};sv.setPointerCapture(e.pointerId);return bildZ()}
 if(d.p!==undefined){if(doppelZuletzt&&akt()&&akt().l){const o=akt(),j=+d.p;if(o.l.length>2){merk();o.l.splice(j,1);pkt=Math.min(j,o.l.length-1);mal()}return}zieh={j:+d.p,a,x:e.clientX,y:e.clientY,an:false,stift:e.pointerType=='pen'};sv.setPointerCapture(e.pointerId);return}
 if(d.ln!==undefined&&akt()&&akt().l&&akt().k==FUGE&&akt().l.length==2){zieh={j:0,a,x:e.clientX,y:e.clientY,an:false,ganz:true};sv.setPointerCapture(e.pointerId);return}
 if(d.ln!==undefined&&akt()&&akt().l){const o=akt(),j=+d.ln+1;merk();o.l.splice(j,0,drin(a));pkt=j;zieh={j,a,x:e.clientX,y:e.clientY,an:true,neu:true,s:o.l.map(q=>[...q])};sv.setPointerCapture(e.pointerId);return bildZ()}
 if(e.pointerType=='pen'&&!F&&!MS.an()&&!grp()&&akt()&&akt().l&&akt().k!=FUGE){const o=akt(),n=naheStelle(o.l,a);
  if(n.j>0&&n.d*sv.getScreenCTM().a<48){merk();o.l.splice(n.j,0,drin(a));pkt=n.j;zieh={j:n.j,a,x:e.clientX,y:e.clientY,an:true,neu:true,s:o.l.map(q=>[...q])};sv.setPointerCapture(e.pointerId);return bildZ()}}
 /* Stift nah am Umriss einer gewählten Fläche setzt dort einen Punkt, wie beim Riss (Jan 04.12.2026) */
 if(e.pointerType=='pen'&&!F&&!MS.an()&&!grp()&&akt()&&!akt().l){const o=akt(),p=form(o),n=p.length>2?naheStelle(p,a,true):{j:-1};
  if(n.j>0&&n.d*sv.getScreenCTM().a<48){merk();backe(o);o.b.splice(n.j,0,fang(drin(a)));if(o.e)o.e=o.e.map(x=>x>=n.j?x+1:x);pkt=n.j;zieh={j:n.j,a,x:e.clientX,y:e.clientY,an:true,neu:true,s:o.b.map(q=>[...q])};sv.setPointerCapture(e.pointerId);return bildZ()}}
 /* Das gewählte Objekt am Körper ziehen verschiebt es ganz (Jan 30.11.2026, für eingefügte Befunde); mit Stift nicht */
 if(d.o!==undefined&&+d.o==sel&&e.pointerType!='pen'&&!grp()&&!e.ctrlKey&&!e.metaKey&&!e.shiftKey&&akt()){zieh={j:0,a,x:e.clientX,y:e.clientY,an:false,ganz:true};sv.setPointerCapture(e.pointerId);return}
 pan={x:e.clientX,y:e.clientY,v:[...V],w:false,o:d.o===undefined?-1:+d.o};if(e.pointerType=='pen'&&!MS.an()&&!F)pan.stift=drin(a);sv.setPointerCapture(e.pointerId)};
sv.onpointermove=e=>{if(strich)return strichZieh(e);if(pan&&(pan.finger||pan.stift))return panZieh(e);if(fz)return fZieh(e);if(!zeich&&MS.zieh(e,drin(ort(e))))return;if(zf){zf.b=fang(drin(ort(e)));zf.s=e.shiftKey;zf.m=e.altKey;return bildZ()}if(zeich){maus=e.pointerType=='touch'?null:drin(ort(e));if(zeich.length)bildZ();return}
 if(zieh){const o=akt();if(!zieh.an){if(Math.hypot(e.clientX-zieh.x,e.clientY-zieh.y)<4)return;merk();backe(o);zieh.s=(o.l||o.b).map(q=>[...q]);zieh.an=true}const a=ort(e);
  if(zieh.ganz&&o.l&&o.k==FUGE){o.l=zieh.s.map(q=>drin([q[0]+a[0]-zieh.a[0],q[1]+a[1]-zieh.a[1]]));return bildZ()}
  /* Über den Bildrand schieben schneidet ab (Jan 01.12.2026): jeder Punkt wird an den Rand gelegt, mindestens ein Fünftel
     des Befunds bleibt im Bild. Gerechnet wird immer von der Ausgangslage, zurückschieben stellt die Form wieder her. */
  if(zieh.ganz){const s=zieh.s,xs=s.map(q=>q[0]),ys=s.map(q=>q[1]),x0=Math.min(...xs),x1=Math.max(...xs),y0=Math.min(...ys),y1=Math.max(...ys),L=B[id].lmm,Q=B[id].qmm,
   dx=kl(a[0]-zieh.a[0],.2*(x1-x0)-x1,L-.2*(x1-x0)-x0),dy=kl(a[1]-zieh.a[1],.2*(y1-y0)-y1,Q-.2*(y1-y0)-y0),n=s.map(q=>drin([q[0]+dx,q[1]+dy]));if(o.l)o.l=n;else o.b=n;return bildZ()}
  if(o.l){const z=sv.getScreenCTM().a,q=drin([zieh.s[zieh.j][0]+a[0]-zieh.a[0],zieh.s[zieh.j][1]+a[1]-zieh.a[1]]),t=treffer(sel,zieh.j,q,12/z);zieh.t=t;o.l[zieh.j]=t?t.q:q;return bildZ()}
  {const s0=zieh.s[zieh.j],q=fang(drin([s0[0]+a[0]-zieh.a[0],s0[1]+a[1]-zieh.a[1]]));o.b=schieb(zieh.s,zieh.j,q[0]-s0[0],q[1]-s0[1])}return bildZ()}
 if(pan)panZieh(e)};
function panZieh(e){const z=sv.getScreenCTM().a,dx=e.clientX-pan.x,dy=e.clientY-pan.y;if(Math.hypot(dx,dy)>4)pan.w=true;
 if(pan.w&&pan.stift){const q=pan.stift;pan=null;zeichnen(true);strich={p:[q],x:e.clientX,y:e.clientY,an:true,leer:true};zeich=strich.p;return strichZieh(e)}
 if(pan.w){V[0]=pan.v[0]-dx/z;V[1]=pan.v[1]-dy/z;rand();if(!pan.rf)pan.rf=requestAnimationFrame(()=>{if(pan)pan.rf=0;bildZ()})}}
/* Stift: Strich sammeln (alle Zwischenpunkte des Pencils), Vorschau einmal je Bild */
function strichZieh(e){const s=strich;if(!s.an){if(Math.hypot(e.clientX-s.x,e.clientY-s.y)<4)return;s.an=true;zeich=s.p;maus=null}
 const l=e.getCoalescedEvents?e.getCoalescedEvents():[];for(const c of l.length?l:[e])s.p.push(drin(ort(c)));if(!s.rf)s.rf=requestAnimationFrame(()=>{s.rf=0;if(strich===s)bildZ()})}
function strichAus(){const s=strich;strich=null;if(!s.an){if(s.vor){zeich=[s.vor,fang(s.p[0])];return linieFertig()}zeich=[fang(s.p[0])];tipp=true;return zstand()}const f=strichForm(s.p,1/sv.getScreenCTM().a);
 if(!f.art){if(s.leer)return zeichnen(false);zeich=[];return zstand()}zeich=f.p;return f.art=='umriss'?schliess():linieFertig()}
sv.onpointerup=e=>{if(strich)return strichAus();if(zf){const f=zf;zf=null;f.s=e.shiftKey;f.m=e.altKey;return zfFertig(f)}if(fz){fz=null;return fFertig()}if(MS.hoch())return;if(zieh){const w=zieh;zieh=null;if(!w.an&&w.stift&&punktWeg(w.j))return;pkt=w.j;if(w.an&&w.t&&teilen(sel,w.j))sag('Geteilt.','Rückgängig',rueck);mal()}else if(pan){const p=pan;pan=null;if(p.w||p.still)return;if(p.stift){zeichnen(true,'poly');stumm();zeich.push(fang(p.stift));tipp=true;return zstand()}if(p.mess)return MS.neu(p.mess);if(p.o>=0&&(e.ctrlKey||e.metaKey))return umschalten(p.o);if(p.o>=0&&e.shiftKey)return bereich(p.o);if(grp()||p.o!=sel)waehle(p.o)}};
sv.onpointercancel=()=>{if(strich){const s=strich;strich=null;if(s.leer)zeichnen(false);else if(zeich){zeich=[];zstand()}}zf=null;if(fz){fz=null;fFertig()}MS.hoch();if(zieh&&zieh.an)mal();zieh=pan=null};
sv.addEventListener('wheel',e=>{e.preventDefault();const a=ort(e);zoom((e.deltaY||e.deltaX)<0?.85:1/.85,a[0],a[1],true)},{passive:false});
const fin=new Map;let zwei=null;const lage=()=>{const[a,b]=[...fin.values()];return{x:(a[0]+b[0])/2,y:(a[1]+b[1])/2,d:Math.hypot(a[0]-b[0],a[1]-b[1])||1}};
sv.addEventListener('pointerdown',e=>{if(e.pointerType!='touch')return;fin.set(e.pointerId,[e.clientX,e.clientY]);if(fin.size==2){if(zieh&&zieh.an)return;zieh=pan=zf=null;if(zeich&&!stiftDa){zeich.pop();zstand()}zwei=lage();e.stopPropagation()}else if(fin.size>2)e.stopPropagation()},true);
sv.addEventListener('pointermove',e=>{if(!fin.has(e.pointerId))return;fin.set(e.pointerId,[e.clientX,e.clientY]);if(!zwei)return;e.stopPropagation();if(fin.size<2)return;const n=lage(),z=sv.getScreenCTM().a;V[0]-=(n.x-zwei.x)/z;V[1]-=(n.y-zwei.y)/z;rand();const m=ort({clientX:n.x,clientY:n.y});zoom(zwei.d/n.d,m[0],m[1]);zwei=n},true);
for(const t of['pointerup','pointercancel'])sv.addEventListener(t,e=>{fin.delete(e.pointerId);if(zwei){e.stopPropagation();if(!fin.size)zwei=null}},true);
addEventListener('beforeunload',e=>{if(IDS.some(i=>st[i].dreck)||zeich&&zeich.length){e.preventDefault();e.returnValue=''}});
addEventListener('keydown',e=>{if(!id)return;const t=e.target;if(t.closest&&t.closest('dialog,input[type=number],input[type=text],select'))return;const tk=e.key.toLowerCase(),strg=e.ctrlKey||e.metaKey,hat=s=>t.closest&&t.closest(s);
 if(e.repeat&&(['Enter','Delete','Backspace'].includes(e.key)||'snu'.includes(tk)))return e.preventDefault();
 if(strg&&(tk=='y'||tk=='z'&&e.shiftKey)){e.preventDefault();return wieder()}if(strg&&tk=='z'){e.preventDefault();return F?fRueck():gzurZuletzt&&gzur.length?gruppeRueck():fwegZuletzt&&fweg.length?fotoZurueck():rueck()}if(strg&&(tk=='c'||tk=='v')&&!zeich&&!F&&!MS.an()){if(tk=='c'&&String(getSelection()))return;e.preventDefault();return tk=='c'?kopieren():einfuegen()}if(strg&&tk=='a'&&!zeich){e.preventDefault();return waehleRegel({art:'alle'})}if(strg||e.altKey)return;
 if(F&&!zeich){if(e.key=='Escape'){e.preventDefault();return fugenAus()}if(e.key=='Enter'){if(hat('button'))return;e.preventDefault();return fUebernehmen()}if(tk=='f')return fugenAus();if(tk=='d')return f90();
  const fp={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key];if(fp&&(t==sv||t==document.body)){e.preventDefault();fMerk();if(fp[0])F.w+=fp[0]*.25;else F.s=F.s.map(x=>x+fp[1]*.5);return bildZ()}}
 if(e.key=='Escape'&&zeich)return zeichnen(false);if(e.key=='Escape'&&MS.abbrechen())return;
 /* Messmodus (Zollstock an): nur Ansicht und Zollstock, keine Taste ändert Befunde (Jan 28.11.2026) */
 if(MS.an()&&!zeich){if(e.key=='Delete'||e.key=='Backspace'){e.preventDefault();return MS.loeschen()}if(!(['l','r','n','u','w','0','+','-'].includes(tk)||/^(Arrow|Page)/.test(e.key)))return}if(e.key=='Escape'&&grp()){leeren();return mal()}
 if((e.key=='Delete'||e.key=='Backspace')&&hat('#p-film .fb,#p-film .fweg')){e.preventDefault();return fotoWeg(t.dataset.b||t.dataset.weg)}
 if(e.key=='Enter'){if(zeich){if(hat('button'))return;e.preventDefault();return linieFertig()}if(t==document.body||t==sv||hat('.zl[aria-pressed=true]')||hat('#p-insp input')){e.preventDefault();gut(true)}return}
 if(zeich){if(e.key=='Backspace'){e.preventDefault();rueck()}else if(tk=='n')zeichnen(false);else if({p:'poly',e:'ell',q:'rect'}[tk])formWahl({p:'poly',e:'ell',q:'rect'}[tk]);return}
 const k=KL[+e.key-1];if(k)return setK(k);if(tk=='r')return MS.raster();if(tk=='l')return MS.zoll();if(tk=='f'&&FUGE!=null)return fugenAn();
 if(tk=='k'&&akt())return waehleRegel({art:'k',k:akt().k});if(tk=='g'&&akt()&&akt().c!=null)return waehleRegel({art:'c',c:akt().c});if(tk=='b')return balkenweit();if(tk=='w'&&!strg){e.preventDefault();return $('bwl').showPopover()}
 if(e.key=='PageUp'||e.key=='PageDown'){e.preventDefault();return wechsel(e.key=='PageUp'?-1:1)}
 const pf={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key];if(pf&&(t==sv||t==document.body)){e.preventDefault();return schwenk(...pf)}
 if(e.key=='Delete'||e.key=='Backspace')loesch(true);else if(e.key=='+')zoom(.6);else if(e.key=='-')zoom(1/.6);else if(e.key=='0'){ganz();bildZ()}else if(tk=='n')zeichnen(true);else if({p:'poly',e:'ell',q:'rect'}[tk])zeichnen(true,{p:'poly',e:'ell',q:'rect'}[tk]);else if(tk=='x')schere();else if(tk=='u')umrisse(!nur);else if(tk=='s')speich()});
/* Fotos vom Server */
let lfd=0;const uhrzeit=t=>t.slice(11,16);
const dichtE=(p,e)=>!Array.isArray(e)||!e.length||p.length>120?{}:{e:flae(p)<0?e.map(i=>p.length-1-i).sort((a,b)=>a-b):e},dicht=p=>{const q=flae(p)<0?[...p].reverse():p;return q.length>120?ber(q,120):q},messen=i=>new Promise((ja,nein)=>{const b=B[i];if(b.qmm)return ja();const im=new Image;im.onerror=async()=>{let t='Bild nicht ladbar.';try{const a=await fetch(b.src);if(!a.ok)t=(await a.json()).fehler}catch(e){t='Keine Verbindung zu Neurolign.'}nein(Error(t))};
 im.onload=()=>{b.nw=im.naturalWidth;const l=b.mmpx?b.nw*b.mmpx:b.laengs||168;b.lmm=l;b.qmm=l*im.naturalHeight/im.naturalWidth;if(b.mmpx||b.laengs)delete b.px;else b.px=im.naturalWidth/l;
  const d=!!st[i].dreck;st[i]={o:((d?st[i].o:b.roh)||[]).map(o=>({k:o.k,c:o.c??null,ok:o.ok,r:0,g:0,b:o.l?null:dicht(o.p.map(q=>[q[0]*b.lmm,q[1]*b.qmm])),...(o.l?{}:dichtE(o.p,o.e)),...(o.l?{l:o.l.map(q=>[q[0]*b.lmm,q[1]*b.qmm]),w:o.w*b.lmm}:{}),x:{q:o.q,kv:o.kv,a:o.a,g:o.g,v:o.v},m:o.m||[]})),zeit:st[i].zeit,dreck:d,h:[],v:[]};ja()};im.src=b.src});
const SATZ_L=new URLSearchParams(location.search).get('satz')=='kodytek';
/* Vorlabeln (vorlabeln.js): Knopf im Kopf jeder Balken-Gruppe und am aktuellen Foto. Ist ein Balken fertig, holt die
   Seite seine Labels neu; Fotos mit ungespeicherten Änderungen bleiben (ihr Speichern meldet dann den Konflikt). */
async function vorlabeln(b,foto){try{await VL.start([b],foto?[foto]:[])}catch(e){fehler('Nicht vorgelabelt: '+e.message)}}
async function nachVorlabeln(b){let a;try{a=await(await fetch('/api/bilder')).json()}catch(e){return}let neuAuf=false;
 for(const x of a){const i=x.name;if(x.balken!=b||!B[i]||st[i].dreck)continue;if((B[i].zv||null)==(x.zeit||null))continue;
  B[i].roh=x.objekte;B[i].zv=x.zeit||null;delete B[i].qmm;st[i]={o:(x.objekte||[]),zeit:x.zeit&&uhrzeit(x.zeit),dreck:false,h:[],v:[]};if(i==id)neuAuf=true}
 if(neuAuf)await oeffne(id);else if(id)filmBau(true)}
/* Vorlabeln auch im Kopf neben der Balkenwahl (Jan 28.11.2026: in der Bilderleiste nicht gefunden) */
function vlKopf(){if(SATZ_L||!id)return;const b=B[id].balken;$('vlkopf').innerHTML=VL.knopf(b,`data-vl="${esc(b)}"`,'Balken vorlabeln')+VL.etikett()}
$('vlkopf').onclick=e=>{const b=e.target.closest('button');if(!b)return;if(b.classList.contains('vlmehr'))return VL.menue(b);if(b.dataset.vl&&b.getAttribute('aria-disabled')!='true')vorlabeln(b.dataset.vl)};
if(!SATZ_L){VL.beiStand=()=>{if(id){filmBau(true);vlKopf()}};VL.beiFertig=b=>nachVorlabeln(b);VL.laden()}
(async()=>{try{const n=(await(await fetch('/api/saetze')).json()).kodytek;$('satz').hidden=!n;$('satz').value=SATZ_L?'kodytek':''}catch(e){}})();
$('satz').onchange=()=>{const w=$('satz').value;$('satz').value=SATZ_L?'kodytek':'';location.href='/labeln'+(w?'?satz='+w:'')};
addEventListener('pageshow',()=>$('satz').value=SATZ_L?'kodytek':'');
gestalte();reiter('liste');
(async()=>{let a;try{const kp=fetch('/api/klassen'),bp=fetch('/api/bilder'+(SATZ_L?'?satz=kodytek':''));klassenSetzen(await(await kp).json());a=await(await bp).json()}catch(e){return fehler('Keine Verbindung zu Neurolign.')}
 for(const x of a){IDS.push(x.name);B[x.name]={src:`/zuschnitt/${x.name}.jpg`,klein:`/zuschnitt/${x.name}_k.jpg`,name:x.titel,balken:x.balken,seite:x.seite,nr:x.nr,nb:x.name_b||'',frei:!!x.frei,laengs:x.laengs_mm,mmpx:x.mm_je_px||null,roh:x.objekte,zv:x.zeit||null,bsh:!!x.bsh,lam:x.lamelle_mm||null,fw:x.fugen_winkel??null};st[x.name]={o:(x.objekte||[]),zeit:x.zeit&&uhrzeit(x.zeit),dreck:false,h:[],v:[]}}
 if(!IDS.length){$('leerseite').hidden=false;$('leerseite').innerHTML='<p>Noch keine Fotos.</p><a href="/">Zur Aufnahme</a>';$('aktion').hidden=$('sp').hidden=true;return}
 const wieder=entwurfHolen();
 const w=new URLSearchParams(location.search).get('balken'),l=w?a.filter(x=>x.balken===w).map(x=>x.name):IDS;
 const fo=new URLSearchParams(location.search).get('foto'); // aus der 3D-Ansicht: genau dieses Foto (Jan 30.11.2026)
 await oeffne(fo&&st[fo]?fo:wieder[0]||(l.length?l:IDS).find(i=>!st[i].zeit||offen(i))||(l[0]||IDS[0]));if(id)new ResizeObserver(()=>bildZ()).observe(sv);
 if(wieder.length){filmBau();sag(`Ungespeicherte Änderungen zurückgeholt (${wieder.length==1?name(wieder[0]):wieder.length+' Fotos'}). Prüfen und speichern.`,null,null,true)}})();

/* Bereiche ein- und ausklappen (Jan 03.12.2026, iPad): l Objekte, r Bearbeiten, f Bilderleiste */
{const app=$('app'),zu=new Set;try{for(const k of(localStorage.getItem('nl-zu')||'').split(' '))if('lrf'.includes(k)&&k)zu.add(k)}catch(e){}
 const zeigZu=()=>{app.dataset.zu=[...zu].join(' ');for(const k of'lrf')$('zu-'+k).setAttribute('aria-pressed',String(!zu.has(k)))};
 for(const k of'lrf')$('zu-'+k).onclick=()=>{zu.has(k)?zu.delete(k):zu.add(k);try{localStorage.setItem('nl-zu',[...zu].join(' '))}catch(e){}zeigZu();requestAnimationFrame(()=>{if(id)bildZ()})};zeigZu()}
