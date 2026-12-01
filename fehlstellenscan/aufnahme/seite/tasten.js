/* Tastenübersicht für Labeln (Jan 01.12.2026, Nutzbarkeit): über 25 Kürzel standen nur in Tooltips. Taste ? oder
   Tastatur-Knopf am Ende der Werkzeugleiste. Inhalt nach dem Tastenhandler in labeln.js; bei neuen Kürzeln hier und
   in docs/neurolign-anleitung.md mitpflegen. */
(()=>{'use strict';
const mac=/Mac|iPhone|iPad/.test(navigator.platform||navigator.userAgent),S=mac?'⌘':'Strg';
const T=[
 ['Prüfen',[[['Enter'],'Bestätigen, weiter, am Ende speichern'],[['1','…','9'],'Klasse wählen'],[['Entf'],'Löschen'],[[S,'Z'],'Rückgängig'],[[S,'Y'],'Wiederholen'],[['S'],'Speichern, weiter zum nächsten offenen Foto']]],
 ['Auswahl',[[[S,'A'],'Alle offenen'],[['K'],'Offene dieser Klasse'],[['G'],'Offene ab dieser Konfidenz'],[['B'],'Für den ganzen Balken'],[['Esc'],'Auswahl aufheben'],[[S,'C'],'Kopieren'],[[S,'V'],'Einfügen']]],
 ['Zeichnen',[[['N'],'Neues Objekt, Esc bricht ab'],[['P'],'Freier Umriss'],[['E'],'Ellipse'],[['Q'],'Rechteck'],[['Enter'],'Riss beenden'],[['Alt','Klick'],'Punkt wird Ecke'],[['Doppelklick'],'Punkt entfernen']]],
 ['Ansicht',[[['Bild ↑','Bild ↓'],'Voriges, nächstes Foto'],[['W'],'Balken wählen'],[['+','−'],'Zoom'],[['0'],'Ganzes Bild'],[['←','→','↑','↓'],'Schwenken'],[['U'],'Umrisse aus'],[['R'],'Raster'],[['L'],'Zollstock'],[['F'],'Klebefugen'],[['?'],'Diese Übersicht']]]];
const kbd=l=>l.map(k=>k=='…'?'<span aria-hidden="true">…</span>':`<kbd>${k}</kbd>`).join('');
function bauen(){const d=document.createElement('dialog');d.id='nltasten';d.setAttribute('aria-labelledby','nltasten-t');
 d.innerHTML=`<header><h2 id="nltasten-t"><i aria-hidden="true"></i>Tasten</h2><button type="button" aria-label="Schließen" title="Schließen (Esc)"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg></button></header>`+
  `<div class="spalten">${T.map(([t,z])=>`<section><h3>${t}</h3><dl>${z.map(([k,w])=>`<dt>${kbd(k)}</dt><dd>${w}</dd>`).join('')}</dl></section>`).join('')}</div>`;
 d.querySelector('header button').onclick=()=>d.close();d.addEventListener('click',e=>{if(e.target===d)d.close()});document.body.append(d);return d}
let D=null;const zeigen=()=>{D=D||bauen();if(!D.open)D.showModal()};
addEventListener('keydown',e=>{if(e.key!='?'||e.ctrlKey||e.metaKey||e.altKey)return;const t=e.target;if(t.closest&&t.closest('input,textarea,select,[contenteditable]'))return;e.preventDefault();e.stopPropagation();D&&D.open?D.close():zeigen()},true);
function knopf(){const z=document.getElementById('zoll');if(!z||document.getElementById('nltk'))return;const b=document.createElement('button');b.id='nltk';b.type='button';b.className='ib';
 b.setAttribute('aria-label','Tasten');b.title='Tasten (?)';b.innerHTML='<svg class="i" viewBox="0 0 24 24" aria-hidden="true"><rect x="2.5" y="6" width="19" height="12" rx="2" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M6 9.5h1M9.5 9.5h1M13 9.5h1M16.5 9.5h1M6 12h1M9.5 12h1M13 12h1M16.5 12h1M8 14.8h8" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>';
 b.onclick=zeigen;z.parentElement.append(b)}
if(document.readyState=='loading')addEventListener('DOMContentLoaded',knopf);else knopf();
})();
