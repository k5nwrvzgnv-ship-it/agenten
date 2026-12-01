/* Neon-Feinschliff für alle Seiten (neon.css). (1) Logo: das N bekommt eine zweite Linie, die bei Berührung in Cyan
   nachzieht. (2) Labeln meldet nl-laedt und nl-gesichert (Ereignisse aus labeln.js), hier wird daraus die Lichtlinie.
   (3) Dreimal schnell aufs Logo: 2,5 s Netrunner. Kein Einfluss auf Daten oder Bedienung. */
(()=>{'use strict';
function logo(){for(const svg of document.querySelectorAll('h1 .logo')){if(svg.querySelector('.nl-n'))continue;
  const p=svg.querySelector('path');if(!p)continue;const n=p.cloneNode();n.setAttribute('class','nl-n');n.setAttribute('pathLength','100');p.after(n)}}
function buehneHoehe(){const b=document.getElementById('buehne');if(b)b.style.setProperty('--nl-h',b.clientHeight+'px')}
addEventListener('nl-laedt',e=>{buehneHoehe();document.body.classList.toggle('nl-laedt',!!e.detail)});
addEventListener('nl-gesichert',()=>{const b=document.getElementById('buehne');if(!b)return;buehneHoehe();b.classList.remove('nl-gesichert');void b.offsetWidth;b.classList.add('nl-gesichert');
 setTimeout(()=>b.classList.remove('nl-gesichert'),700)});
let klicks=[];
addEventListener('click',e=>{if(!e.target.closest||!e.target.closest('h1'))return;const t=performance.now();klicks=klicks.filter(x=>t-x<700);klicks.push(t);
 if(klicks.length<3||document.body.classList.contains('nl-netrunner'))return;klicks=[];document.body.classList.add('nl-netrunner');
 setTimeout(()=>document.body.classList.remove('nl-netrunner'),2600)});
if(document.readyState=='loading')addEventListener('DOMContentLoaded',logo);else logo();
})();
