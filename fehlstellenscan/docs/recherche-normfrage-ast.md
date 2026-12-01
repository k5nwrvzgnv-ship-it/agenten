# Recherche Normfrage: Was zählt als Ast, und wie wird er gemessen?

Stand 01.12.2026, Recherche von Claude, nur Doku. Gehört zur offenen Frage „Normfrage, was zum Ast zählt“ in
STATUS.md, zu docs/labelrichtlinie.md und docs/messprotokoll-27-11.md. Nichts entschieden, nichts am Code geändert.
Gegengeprüft in frischem Kontext (Subagent, 6 Fehler und 18 Hinweise), eine Korrekturrunde eingearbeitet.

Kennzeichnung je Aussage:
- **[B] belegt**: aus einer Primärquelle gelesen (DIN-Media-Seite, Inhaltsverzeichnis der Norm vom DIN, Leitfaden
  selbst).
- **[S] Sekundärquelle**: Lehrbuch, Herstellerblatt, Blog, Forschungsbericht, der die Norm wiedergibt. Wortlaut der
  Norm damit nicht geprüft.
- **[E] Schätzung / eigene Folgerung**: von Claude abgeleitet, nicht belegt.

## 1. Kurzfassung
1. Den Normtext von DIN 4074-1 habe ich nicht gelesen (kostenpflichtig, online nur Inhaltsverzeichnis). Die Regeln
   unten stammen aus einem österreichischen Lehrbuch zur ÖNORM DIN 4074-1 und decken sich mit älteren Berichten.
   Sie müssen vor dem Festlegen am Normtext geprüft werden, am besten Abschnitt 5.1 der Ausgabe 2026-05 (Henri).
2. Seit Mai 2026 gilt DIN 4074-1:2026-05. Sie ersetzt die Ausgabe 2012-06 [B]. Die Änderungsliste nennt die Äste
   nicht. Neu sind dort die kapazitive Holzfeuchtemessung und ein überarbeiteter Abschnitt 7 (apparativ
   unterstützte Sortierung) [B]. Dass sich bei den Ästen nichts geändert hat, schließe ich nur daraus, dass die
   Liste sie nicht nennt [E].
3. Was als Ast zählt [S]: Verwachsene und nicht verwachsene Äste werden nicht unterschieden. Ein Astloch zählt wie
   ein Ast. Die Astrinde wird dem Ast zugerechnet. Von der Ring-Frage der Labelrichtlinie ist damit nur der Teil mit
   der Rinde beantwortet: Astrinde gehört zur Maske. Ein dunkler Ring ohne Rinde bleibt offen.
4. Wie gemessen wird, hängt von der Holzart ab [S]:
   - Kantholz und Balken: kleinster sichtbarer Durchmesser d je Seite, geteilt durch die Breite dieser Seite. Beim
     Kantenast gilt die Bogenhöhe, wenn sie kleiner ist. Maßgebend ist der größte Ast. Ein Kriterium Astansammlung
     nennt der Auszug für Kantholz nicht. Nach Glos & Diebold (1987) sollte es für die Neufassung gestrichen werden.
     Am Normtext ist das noch zu bestätigen.
   - Bretter, Bohlen und Pfosten (also auch einzelne BSH-Lamellen): Astmaß kantenparallel, summiert über alle
     Flächen, auf denen der Ast zutage tritt, geteilt durch 2b. Dazu Astansammlung auf 150 mm Länge und
     Schmalseitenast. Äste bis 5 mm bleiben unberücksichtigt, zumindest bei der Astansammlung.
5. Grenzwerte, nur Sekundärquelle [S]: Kantholz S7 bis 3/5, S10 bis 2/5, S13 bis 1/5. Pfosten, Bretter (und Latten)
   Einzelast 1/2, 1/3, 1/5; Astansammlung 2/3, 1/2, 1/3; Schmalseitenast –, 2/3, 1/3 (S7, S10, S13).
6. „Flügelast“ kommt in DIN 4074-1:2026 nicht vor, weder als Abschnitt noch in der Bilderliste [B]. Der Begriff
   taucht in Sortierungen nach dem Aussehen auf, etwa in den österreichischen optischen Sortierklassen für Bretter
   [S, nur Suchauszug]. Was damit gemeint ist, bitte mit Henri klären (Abschnitt 8).
7. Für Altholz gibt es keine Norm. Die einzige deutsche Regel ist der BW-Leitfaden 2025. Er wendet DIN 4074-1 an
   und ergänzt zwei Kriterien: Schwächungen müssen Abstand zum Ast halten, und Löcher werden wie Äste bewertet [B,
   laut Recherche vom 01.12.]. WIn-Altholz (HNEE/FNR) sortiert Altholz nach Kategorie (A I bis A IV), nicht nach
   der Tragfähigkeit [B].
8. Für das Projekt folgt daraus [E]: Die Maske muss die Astrinde einschließen und an der Kante exakt enden. Bei
   Brettern und Lamellen müssen Kantenäste und durchgehende Äste sich über die Seiten verbinden lassen, beim
   Kantholz nach dem Auszug nicht. Kleine Äste werden trotzdem gezeichnet; die 5-mm-Grenze wendet die Regel in Python
   an. Die kurze Ellipsenachse, mit der der Code heute misst, ist nicht in jedem Fall das Normmaß (Abschnitt 7.3).

## 2. Quellenlage
- DIN 4074-1:2026-05: Produktseite bei DIN Media mit Änderungsliste und Inhaltsverzeichnis (PDF vom DIN) gelesen
  [B]. Normtext nicht.
- DIN 4074-1:2012-06: nur das Inhaltsverzeichnis gelesen [B].
- DIN 4074-3:2025-06: Produktseite mit Änderungsliste und Inhaltsverzeichnis gelesen [B].
- Regeln zu Ästen: Lehrbuchauszug HPT „Fachkunde für Zimmerei 1“, Weiterführende Texte 7.3, „Sortierung von
  Nadelholz nach der Tragfähigkeit ÖNORM DIN 4074-1“ [S]. Die Ausgabe der Norm wird darin nicht genannt (Datei von
  2014, also vermutlich nach der Ausgabe 2012 [E]). Bestätigt teils durch Glos & Diebold 1987 (TU München, IRB T 2401)
  [S] und das KVH-Blatt [S].
- Nicht lesbar: Lehrbuchauszug bei Lehmanns (403), TUM-Dissertation auf mediaTUM (gesperrt), frischeis.at (403),
  Leseprobe EN 14081-1 (endet vor Anhang A).
- Altholz: BW-Leitfaden 2025 und Praxishandbuch StoGBau 2026, beide im Volltext gelesen für die Recherche vom
  01.12.2026 (docs/research_notes/Maschinelle Sortierung von Altholz/projekte_normen.md), hier daraus übernommen.

## 3. DIN 4074-1: was als Ast zählt und wie gemessen wird

### 3.1 Ausgabe und Gliederung [B]
- DIN 4074-1:2026-05, „Sortierung von Holz nach der Tragfähigkeit – Teil 1: Nadelschnittholz“, 24 Seiten. „Dieses
  Dokument ersetzt DIN 4074-1:2012-06.“ Sortiert wird „visuell (nach Abschnitt 6)“ oder „visuell mit apparativer
  Unterstützung (nach Abschnitt 7)“.
- Die Änderungen gegenüber 2012 nach DIN Media sind: (a) Anwendungsbereich redaktionell überarbeitet, (b)
  Verweisungen aktualisiert, (c) und (d) „Brettsperrholz“ in den Fußnoten zu Tabelle 1 und 3 ergänzt, (e) in 5.12
  das kapazitive Messverfahren nach DIN EN 13183-3, (f) Abschnitt 7 „technisch überarbeitet“ und an DIN EN 14081-1
  angepasst. Zu Abschnitt 5.1 (Äste) und zu Altholz enthält die Liste nichts.
- Gliederung 5.1 Äste in der Ausgabe 2026: 5.1.1 Allgemeines, 5.1.2 Äste in Kanthölzern, 5.1.3 Äste in Brettern
  und Bohlen, 5.1.4 Äste in Latten [B]. Das Inhaltsverzeichnis von 2012 zeigt nur „5.1 Äste“ (S. 7–12) [B]. Es
  zeigt allerdings überall nur zwei Ebenen. Ob 2012 Unterabschnitte fehlten, folgt daraus nicht [E].
- Bilder 2026: Bild 1 „Astmaße und Berechnung der Ästigkeit in Kanthölzern“, Bild 2 „Astmaße in Brettern und
  Bohlen“, Bild 3 bis 6 „Einzelast: durchgehender Ast / durchgehender Kantenast / Kantenast / Schmalseitenast“, Bild 7
  „Astansammlung“, Bild 8 und 9 „projizierte Astlänge e1 / ei bei einem / mehreren Schmalseitenästen“, Bild 10
  „Messung der Äste … bei Latten“.
- Tabellen 2026: Tabelle 1 Schnittholz-Einteilung, Tabelle 2 Kanthölzer und vorwiegend hochkant (K)
  biegebeanspruchte Bretter und Bohlen, Tabelle 3 Bretter und Bohlen, Tabelle 4 Latten. Tabelle 3 trägt den Zusatz
  „vorwiegend hochkant biegebeanspruchte Bretter und Bohlen sind wie Kantholz zu sortieren“.
- Weitere Sortiermerkmale nach dem Inhaltsverzeichnis, die für unsere Klassen zählen: 5.3 Markröhre, 5.5 Risse,
  5.6 Baumkante, 5.8 Verfärbungen, Fäule, 5.10 Insektenfraß durch Frischholzinsekten, 5.11 Sonstige Sortiermerkmale.
  Nach dem Lehrbuch gehören zu den weiteren Punkten auch „mechanische Schäden“ und „Rindeneinschluss“. In der
  Tabelle steht: „sonstige Merkmale sind in Anlehnung an die übrigen Sortiermerkmale sinngemäß zu berücksichtigen“
  [S].

### 3.2 Was zum Ast gehört [S, HPT 7.3.4.2 „Allgemeines“]
- „Zwischen verwachsenen und nicht verwachsenen Ästen wird nicht unterschieden.“
- „Astlöcher werden im Sinne dieser Norm mit Ästen gleichgesetzt.“
- „Astrinde wird dem Ast hinzugerechnet.“
- Wo der Ast aufhört, wenn kein Rindenring da ist, regelt der Auszug nicht. Dass die Grenze der Übergang Ast zu Holz
  ist, wie die Labelrichtlinie sagt, ist naheliegend, aber nicht belegt [E].
- Ob verfärbtes Holz oder Faserablenkung um den Ast zum Ast zählt, steht im Auszug nicht. Nach dem Wortlaut zählt
  nur die Rinde dazu [E].
- „Verwachsen / nicht verwachsen“ ist der Normbegriff. Er entspricht unseren Klassen 0 („verwachsen“) und 1 („nicht
  verwachsen“). Dass das dasselbe ist wie lebend und tot, setze ich gleich [E].
- Astrinde ist nicht dasselbe wie Rindeneinschluss. Ein Rindeneinschluss ist ein eigenes Sortiermerkmal [S, HPT,
  KVH-Blatt; EN 14081-1 „included bark“]. Er gehört nicht zur Ast-Maske, wenn er abseits des Asts liegt.

### 3.3 Kantholz und Balken [S, HPT, Bild 2 dort]
- „Maßgebend ist der kleinste sichtbare Durchmesser d der Äste. Bei Kantenästen gilt die Bogenhöhe (siehe d1 in
  Bild 2), wenn diese kleiner als der Durchmesser ist.“
- „Die Ästigkeit A berechnet sich aus dem … bestimmten Durchmesser d geteilt durch das Maß b bzw. h der
  zugehörigen Querschnittsseite. Maßgebend ist der größte Ast.“ Formel im Bild: A = max(d1/b; d2/b; d3/h; d4/h).
  Die Textschicht des Bildes ist verstümmelt, die Formel ist daraus rekonstruiert [E].
- Bezugsgröße ist also die Breite der Seite, auf der der Ast sichtbar ist, nicht der Querschnitt. Es wird je Seite
  gerechnet, nichts wird über Seiten summiert.
- Ein Kriterium Astansammlung nennt der Auszug für Kantholz nicht. Glos & Diebold (1987) verglichen DIN-KE, den
  kleinsten Durchmesser je Einzelast, mit DIN-KA, der Summe der Verhältniszahlen auf einer Seite in 150 mm. Ihr
  Ergebnis: „The criterion "knot cluster" has no effect on grading results and can be deleted“, die Ergebnisse
  seien in die Neufassung der DIN 4074 eingeflossen [S]. Am Normtext 2026 ist das zu bestätigen. Offen bleibt, wie
  das zu EN 14081-1 A.1.1 passt, nach der Astgruppen berücksichtigt werden müssen (Abschnitt 5).
- Ältere Berichte bestätigen das Messprinzip [S, Glos & Diebold 1987, S. 2]: DIN 4074 verwendet „den kleinsten
  Durchmesser einer Astsichtfläche“, SIA 164 (Schweiz) den kantenparallelen Durchmesser, die ECE-Regel die
  projizierte Astfläche (KAR).
- Die Bogenhöhe ist nach dem Wortlaut beim Kantenast das Maß senkrecht zur Kante, also wie weit der Ast von der
  Kante in die Fläche reicht. Das ist aus Bild 2 erschlossen, das ich nur als Text gesehen habe [E].

### 3.4 Bretter, Bohlen und Pfosten, also auch einzelne BSH-Lamellen [S, HPT]
Das Lehrbuch überschreibt den Absatz mit „Astmaße von Ästen in Brettern, Pfosten und Latten“.
- „Äste werden kantenparallel und dort gemessen, wo der Astquerschnitt zutage tritt.“ „Der auf einer inneren
  (rechten) Seite sichtbare Teil eines Kantenastes (a1 in Bild 3) bleibt unberücksichtigt, wenn das auf der
  Schmalseite vorhandene Astmaß (a2), auf die Schmalseite bezogen, die in Tabelle 2 angegebenen Werte nicht
  überschreitet.“ Dass mit der „inneren Seite“ die Breitseite gemeint ist, ist meine Deutung [E].
- Einzelast: A = Summe der Astmaße a auf allen Schnittflächen, auf denen der Ast auftritt, geteilt durch 2b.
- Astansammlung: Summe der Astmaße aller Astschnittflächen, „die sich überwiegend innerhalb einer Messlänge von 150
  mm befinden“, geteilt durch 2b. „Astmaße, die sich überlappen, werden nur einfach berücksichtigt.“
- „Äste, deren kleinster Durchmesser an keiner Schnittfläche 5 mm übersteigt, bleiben unberücksichtigt.“ Im Auszug
  ist das der letzte Satz im Absatz Astansammlung. Offen ist, ob er nur dort gilt oder für alle Äste in Brettern,
  und ob er auch für Kantholz gilt.
- Schmalseitenast: Die Summe der auf die Breitseite projizierten Längen der Äste, bezogen auf die Breite, ist ein
  zusätzliches Sortiermerkmal. Nach der Fußnote gilt es nicht für Bretter für Brettschichtholz.
- „Kantenparallel“ heißt nach Glos & Diebold „senkrecht zur Kantholzachse“ gemessen, also quer zur Faser [S].

### 3.5 Latten
In DIN 4074-1:2026 gibt es einen eigenen Abschnitt 5.1.4, Bild 10 und Tabelle 4 dazu [B]. Den Inhalt habe ich nicht
lesen können. Für unser Projekt ist das kaum wichtig.

### 3.6 Begriffe aus dem Auftrag
| Begriff | Stand |
|---|---|
| kleinster Durchmesser | Kantholz: Maß d, kleinster sichtbarer Durchmesser je Seite [S] |
| Astansammlung | Bretter/Bohlen: Summe in 150 mm Messlänge, Überlappung einfach [S]; Kantholz: im Auszug nicht, 1987 zur Streichung empfohlen [S], Normtext offen |
| Kantenast | Kantholz: Bogenhöhe, wenn kleiner als d [S]; Bretter: Teil auf der Breitseite bleibt unter Bedingung außer Betracht [S]; eigene Bilder 4 und 5 in der Norm [B] |
| durchgehender Ast | eigenes Bild 3 in der Norm (Einzelast über mehrere Flächen) [B]; Rechnung nur für Bretter bekannt [S] |
| Schmalseitenast | Bretter/Bohlen, projizierte Länge auf die Breitseite [S], Bilder 6, 8, 9 [B] |
| Flügelast | nicht in DIN 4074-1:2026 (Gliederung, Bilderliste) [B]; kommt in Sortierungen nach dem Aussehen vor [S, Suchauszug]; Bedeutung offen |
| Astloch | zählt wie ein Ast [S] |
| Astrinde | wird dem Ast hinzugerechnet [S] |

### 3.7 Grenzwerte je Sortierklasse

Alle Werte stammen aus dem Lehrbuch (ÖNORM DIN 4074-1) und sind nicht am deutschen Normtext geprüft [S]. Die
Tabellennummern im Lehrbuch (1 und 2) passen nicht zu denen der Ausgabe 2026 (2 bis 4).

| Merkmal | S7 | S10 | S13 | Quelle |
|---|---|---|---|---|
| Kantholz und hochkant biegebeanspruchte Bretter/Bohlen (K): Äste | bis 3/5 | bis 2/5 | bis 1/5 | HPT Tab. 1 [S] |
| Pfosten, Bretter (Latten): Einzelast | bis 1/2 | bis 1/3 | bis 1/5 | HPT Tab. 2 [S] |
| Pfosten, Bretter (Latten): Astansammlung | bis 2/3 | bis 1/2 | bis 1/3 | HPT Tab. 2 [S] |
| Pfosten, Bretter (Latten): Schmalseitenast (nicht für BSH-Bretter) | – | bis 2/3 | bis 1/3 | HPT Tab. 2 [S] |
| KVH (Vereinbarung BDZ/Überwachungsgemeinschaft), S10 | | A ≤ 2/5, nicht über 70 mm | | KVH-Blatt [S] |

- Die HPT-Tabelle 2 heißt „Pfosten, Bretter und Latten“. Danach steht: „In der DIN 4074-1 sind weitere
  Sortierkriterien … für Latten angeführt.“ Die Ausgabe 2026 hat eine eigene Latten-Tabelle 4.
- Die 70-mm-Grenze gehört zur KVH-Vereinbarung, nicht zu DIN 4074-1. Ob DIN 4074-1 selbst Höchstmaße in mm nennt,
  habe ich nicht gefunden.
- Festigkeitsklassen: Laut Lehrbuch (Tab. 3, Verweis auf ÖNORM EN 338) entspricht S7 C16, S10 C24 und S13 C30, für
  Fichte, Tanne, Kiefer, Lärche und Douglasie [S]. Geregelt wird die Zuordnung in DIN EN 1912 [S, KVH-Blatt,
  Fußnote 1].
- Weitere Werte, die für unsere Klassen zählen. Alle sind [S] aus HPT Tab. 1 (Kantholz), sonst angegeben.
  - Baumkante bis 1/3, 1/3, 1/4 (auch Tab. 2), „auf die jeweilige Querschnittseite projiziert“ gemessen. Nach der
    KVH-Vereinbarung höchstens 10 % der kleineren Querschnittsseite.
  - Schwindrisse bis 3/5, 1/2, 2/5 (nur bei trockensortiertem Holz). Blitzrisse und Ringschäle nicht zulässig.
  - Markröhre bei S13 nicht zulässig, bei Kantholz über 120 mm Breite zulässig.
  - Nagelfeste braune und rote Streifen bis 3/5, 2/5, 1/5. Braun- und Weißfäule nicht zulässig, Bläue zulässig.
  - Insektenfraß durch Frischholzinsekten: Fraßgänge bis 2 mm Durchmesser zulässig.

## 4. DIN 4074-3:2025-06 [B]
- Titel: „Apparate zur Unterstützung der visuellen Sortierung von Schnittholz – Anforderungen und Prüfung“, 5 Seiten,
  ersetzt DIN 4074-3:2008-12. Gilt für „Apparate zur Erfassung zusätzlicher Sortiermerkmale bei der visuellen
  Sortierung von Schnittholz“ nach DIN 4074-1 und DIN 4074-5.
- Gliederung: 4 Anforderungen; 5 Prüfung mit 5.1 „Nachweis der mechanischen Eigenschaften“, 5.2 „Nachweis der
  Reproduzierbarkeit der Messwerte der apparativen Unterstützung“, 5.3 Prüfbericht.
- Änderungen: Der Anwendungsbereich und die Prüfung sind an DIN EN 14081-1 angepasst. „apparativ unterstützte
  Sortierverfahren sind nicht mehr auf bestimmte Sortierklassen begrenzt“.
- Teil 3 regelt das Gerät, nicht, was ein Ast ist. Welche Merkmale ein Apparat erfassen darf und wie genau er sein
  muss, steht im Normtext, den ich nicht gelesen habe. Auf der Produktseite wird als Beispiel die Rohdichte genannt.
- Folgerung [E]: Soll unser Scanner einmal als Apparat nach Teil 3 Äste messen, braucht es zwei Nachweise: die
  mechanischen Eigenschaften (5.1, vermutlich Festigkeitsprüfungen) und die Reproduzierbarkeit der Messwerte (5.2).
  Für 5.2 sind die Doppelmessung im Messprotokoll und der Vergleich Mensch gegen Mensch die richtige Vorarbeit.
  Welche Prüfgröße und welcher Umfang gefordert sind, ist offen.
- Abgrenzung, offen [E]: „Apparativ unterstützte visuelle Sortierung“ ist es vermutlich nur, solange ein Mensch
  sortiert und das Gerät ihm Messwerte liefert. Misst der Scanner selbst und vergibt die Klasse, wäre es eher
  maschinelle Sortierung nach EN 14081-1/-2.

## 5. EN 14081-1 und EN 1611-1, soweit sie für Äste anderes festlegen
- EN 14081-1 legt die Messmethode nicht selbst fest. Nach Anhang A.1.1 muss jede Sortierregel ihre Messmethode
  angeben und die Höchstgrößen für Äste und Astlöcher auf eine von drei Arten festlegen: linear zur Breite oder Dicke,
  als Fläche zum Querschnitt oder absolut für einen Bereich von Querschnitten. Astgruppen („knot groupings“) müssen
  berücksichtigt werden [S, Napier-Blog Ridley-Ellis 2023, für EN 14081-1:2005+A1:2011 und 2016+A1:2019]. Nach
  A.4.2 sind „mechanical damage, included bark, damage to the living tree“ „in line with“ den übrigen
  festigkeitsmindernden Merkmalen zu begrenzen [S, ebenda]. Daraus folgt für die Messung am Ast, dass DIN 4074-1
  maßgebend ist, weil EN 14081-1 keine eigene Messart vorgibt [E].
- EN 1611-1 regelt die Sortierung nach dem Aussehen, nicht nach der Tragfähigkeit. Sie hat eigene Asttabellen,
  getrennt für Sortierung auf zwei Flächen und auf vier Seiten [S, Suchauszug BSI/SAI]. Die Messung steht in EN
  1309-3:2018, die EN 1310 ersetzt [S, iTeh]. Die Messregel selbst habe ich nicht gesehen. Für die Sortierung nach
  der Tragfähigkeit spielt EN 1611-1 keine Rolle [E].

## 6. Altholz: eigene Regeln und Leitfäden
- Norm: Es gibt keine EN und keine DIN zur Sortierung von Altholz. DIN 4074-1 enthält keine Kriterien für Merkmale
  aus der Vornutzung [S, TUM-Abstract]. Die Änderungsliste von 2026 nennt dazu nichts [B]. Anknüpfen kann man an
  die Zeile „sonstige Merkmale … sinngemäß zu berücksichtigen“ (Abschnitt 3.1). Daran schließt der BW-Leitfaden mit
  „Astgrenzwerte gelten sinngemäß“ an [E]. Im Ausland gibt es NS 3691-3 (Norwegen, 2025) und FWPA G01 (Australien,
  2025), aus der Recherche vom 01.12.2026.
- BW-Leitfaden zur Wiederverwendung tragender Bauteile (MLW Baden-Württemberg 2025, KIT/TUM, nicht
  rechtsverbindlich) [B laut Recherche vom 01.12.2026, hier nicht erneut gelesen]:
  - wendet DIN 4074-1:2012-06 an;
  - Zusatzkriterium 1: In der Nähe von Ästen dürfen keine weiteren Schwächungen aus Erstnutzung oder Demontage
    liegen. Als Nähe gilt ein Abstand bis zum größeren Querschnittsmaß;
  - Zusatzkriterium 2: Schwächungen dürfen die Tragfähigkeit nicht stärker mindern als die größte Ästigkeit. Die
    Astgrenzwerte gelten sinngemäß. Bohrungen im Randbereich zählen mit doppeltem Durchmesser, faserparallele
    Absplitterungen an den Kanten werden wie Baumkante bewertet;
  - wer das nicht erfüllt, ist ungeeignet oder teils S7.
- Das Praxishandbuch StoGBau (HFR Rottenburg, 2026) übernimmt diese Regeln für Kantholz [B laut Recherche vom
  01.12.2026].
- TU München: Latten aus Altsparren. Vorschlag eines Kriteriums „SRC“ für das Zusammenwirken von Ästen und Löchern
  und einer Klasse „W10+“ [S, Abstract]. Löcher wurden in 50-mm-Zonen erfasst: unter 2 mm nicht, 2 bis 5 mm gezählt,
  ab 5 mm mit Lage [S, Böhm et al. 2025, nach der Recherche vom 01.12.2026].
- WIn-Altholz (BMEL/FNR, Laufzeit 11/2021 bis 03/2025, Projektleitung Prof. Pfriem, Ansprechpartner Christian Müller,
  HNEE) [B, HNEE-Projektseite]. Der Index bewertet Maße, Verunreinigung und Qualität. Der Scanner ist ein tragbarer
  NIR-Prototyp, der Altholz in die Kategorien A I bzw. A II bis A IV einteilt (Trefferquote etwa 75 %) [B, ebenda].
  Er sortiert also nach Altholzkategorie, nicht nach der Tragfähigkeit. Eine Sortierregel für tragende
  Wiederverwendung habe ich dort nicht gefunden. Nachfragen wäre günstig, weil die Kontakte im eigenen Haus sitzen
  [E]. Eine andere Projektseite (FH Eberswalde) nennt laut Suchauszug das Kennzeichen 2220HV044A und das Ende
  31.10.2024; das ist nicht geprüft.
- TU Braunschweig, Projekt „Recycling for Re-Use“ (RefoRe): 243 Querschnitte mit Goldeneye gescannt, Ergebnisse
  nicht veröffentlicht (laut Recherche vom 01.12.2026). Für die Astfrage ohne Belang.

## 7. Folgen fürs Projekt

### 7.1 Was unsere Balken sind [E]
Die Altholzbalken sind nach DIN 4074-1 vermutlich Kantholz, also gilt 3.3: d je Seite durch die Seitenbreite,
Kantenast mit Bogenhöhe. Dasselbe gilt für hochkant biegebeanspruchte Bretter und Bohlen (Zusatz zu Tabelle 3).
Einzelne BSH-Lamellen vor dem Verkleben sind Bretter, dort gilt 3.4: kantenparallel, Summe über die Flächen durch 2b,
150 mm. Am fertigen BSH-Träger sind die Breitseiten der inneren Lamellen nicht zu sehen; dort lässt sich 3.4 nicht
anwenden. Die Grenzen der Schnittholzarten stehen in Tabelle 1, die ich nicht gelesen habe. Beide Wege sollte die
Regel-Logik später kennen, jeweils getrennt vom Modell.

### 7.2 Was eine Maske liefern muss, damit Python das Normmaß rechnen kann [E]
1. Den Umriss genau dort, wo die Norm misst, also mit Rinde (3.2), ohne Verfärbung im Holz drumherum.
2. Die Seite, auf der der Ast liegt, und die Breite dieser Seite in mm. Die Breite kommt aus dem Streifenbild bzw. der
   Körpererkennung, nicht aus dem Label.
3. Ob die Maske an der Kante endet (Kantenast). Dafür muss sie genau bis zur Kante gezeichnet sein. Erstens
   entscheidet das, ob es ein Kantenast ist (bei Brettern fällt dann unter Umständen der Teil auf der Breitseite
   weg). Zweitens ergibt sich daraus die Bogenhöhe selbst. Die kleinste Breite der Teilfläche senkrecht zur Kante
   ist ungefähr die Bogenhöhe. Falsch wird es vor allem mit der Ellipse (Abschnitt 7.3).
4. Bei Brettern und Lamellen: Erscheint ein Ast auf mehreren Seiten (durchgehender Ast, Kantenast), braucht es die
   Zuordnung zu einem Ast, denn summiert wird über alle Flächen. Beim Kantholz wird je Seite gerechnet, die Norm
   braucht das Verbinden dort nach dem Auszug nicht. Für andere Ziele ist es trotzdem nützlich, etwa für den
   Astverlauf im Körper. Das kann die Geometrie über die vier Seiten leisten (Lage längs), wenn die Masken je Seite
   getrennt und kantengenau sind.
5. Getrennte Objekte für berührende Äste. Das steht schon in der Richtlinie. Nötig ist es für den Einzelast: Der
   größte Ast ist maßgebend, und eine Sammelmaske ergäbe ein zu großes d. Für die Astansammlung muss Python dann die
   Überlappung der Einzelmaße auflösen, weil sie nur einfach zählt.
6. Auch kleine Äste unter 5 mm. Die Norm lässt sie bei Brettern weg, aber diese Grenze wendet die Regel an, nicht das
   Labeln. Weggelassene Äste lernt das Modell sonst als Holz.

### 7.3 Messen aus der Maske, Hinweis für den Code (keine Änderung, nur Notiz) [E]
- auswertung.py und balken.py nehmen heute die kurze Achse der angepassten Ellipse als kleinsten Durchmesser. Für
  runde und ovale Äste in der Fläche ist das eine brauchbare Näherung.
- Für Kantenäste trifft das nicht zu. Die Maske ist dort eine abgeschnittene Ellipse. cv2.fitEllipse (masken.py)
  ergänzt sie zu einer ganzen Ellipse, die Norm will aber die Bogenhöhe senkrecht zur Kante.
- Bei unregelmäßigen Ästen weicht die kurze Ellipsenachse von der kleinsten Breite der Maske ab (minimaler Feret-
  Durchmesser).
- Für Bretter und Lamellen ist das Normmaß die Ausdehnung quer zur Längsachse (kantenparallel), nicht die kurze
  Achse.
- Vorschlag: In der Regel-Logik je Ast drei Maße führen, nämlich kleinste Breite, Ausdehnung quer zur Längsachse und
  Abstand zur Kante. Ob die Ellipse genügt, zeigt der Vergleich mit dem Messschieber (messprotokoll-27-11.md).
- Der Docstring in auswertung.py (Zeile 20) sagt ohne Einschränkung „Bei Ästen ist das der kleinste Durchmesser, den
  die Norm misst“. Auch die Größenklassen (GROESSEN_MM) laufen über die kurze Achse. Das sollte in die STATUS.md als
  Notiz für den Code, ändern soll es ein Code-Chat.

### 7.4 Vorschläge für docs/labelrichtlinie.md (nur Vorschlag, gemeinsam festlegen)
- **V1 Ring und Rinde**: Bisher steht dort „ohne Ring zeichnen, ‚Ring‘ eintragen“. Vorschlag: Die Astrinde (der
  Rindenring um den Ast) gehört zur Maske, weil sie nach DIN 4074-1 zum Ast zählt [S]. Ein dunkler Saum, der nur
  verfärbtes Holz ist, gehört nicht dazu. Ein Rindeneinschluss abseits des Asts gehört ebenfalls nicht zur
  Ast-Maske. Ist unklar, was der Ring ist: mit Ring zeichnen und „Ring unsicher“ eintragen. Vor dem Festlegen den
  Satz im Normtext 5.1.1 prüfen.
- **V2 lebend und tot**: Die Norm unterscheidet verwachsene und nicht verwachsene Äste nicht [S]. Das Zusammenlegen zu
  „Ast“ vom 30.11.2026 (STATUS.md) passt damit zur Norm. Vorschlag: Den Satz „fassen wir 0 und 1 zusammen, wenn …“
  durch die Begründung aus der Norm ersetzen.
- **V3 Astloch**: Es zählt wie ein Ast [S], gemessen wird also gleich. Klasse 2 bleibt getrennt (für Altholz und das
  Modell nützlich). Maske: Rand des Lochs. Ist im Loch Rinde zu sehen, gehört sie dazu (folgt aus V1).
- **V4 Kante**: neue Zeile unter „Stil der Masken“: Ein Ast, der eine Kante berührt, wird auf jeder Seite als
  eigenes Objekt bis exakt an die Kante gezeichnet, nicht darüber hinaus und nicht kurz davor. Wenn die Kante
  bestoßen oder gefast ist: bis zum sichtbaren Ende des Asts, Beschreibung „Kante bestoßen“.
- **V5 kleine Äste**: Ergänzung „auch Äste unter 5 mm zeichnen, die Norm-Regel filtert später“.
- **V6 Ast mit Riss**: Die Norm hat getrennte Abschnitte für Risse (5.5) und Äste (5.1) [B, nur Gliederung, Inhalt
  nicht gelesen]. Ob es eine eigene Regel für Risse durch Äste gibt, ist offen. Die bisherige Regel
  (Ast-Klasse 3, Riss außerhalb als eigenes Objekt) passt dazu. Für das Astmaß zählt der Umriss des Asts, der Riss
  ändert ihn nicht [E].
- **V7 Überwallung (9)**: Die Norm misst sichtbare Äste. Wie eine Überwallung zu bewerten ist, steht im gelesenen
  Auszug nicht. Klasse 9 bleibt, Frage an Henri.
- **V8 Altholz-Schwächungen**: Für die BW-Kriterien braucht die Regel den Lochdurchmesser, die Lage am Rand und den
  Abstand zum nächsten Ast. Nagelloch (12), Bohrloch (10) und Verbindung (16) brauchen dafür eng gezeichnete
  Lochränder, also nicht nur eine Markierung. Faserparallele Absplitterungen an Kanten werden nach dem BW-Leitfaden
  wie Baumkante bewertet, also über die Breite, die auf die Seite projiziert wird [B laut Recherche vom 01.12.].
  Andere Abplatzungen (Stoß, Werkzeug, Ausriss) fallen unter Zusatzkriterium 2. Vorschlag: Bei Klasse 18 an einer
  Kante die Maske bis an die Kante führen (wie V4) und „faserparallel“ eintragen, wenn es zutrifft.

### 7.5 Vorschläge für docs/messprotokoll-27-11.md (nur Vorschlag, für den nächsten Termin)
- Bei Kantenästen zusätzlich die Bogenhöhe messen, also den Abstand der Kante zum weitesten Punkt des Asts in der
  Fläche. Bemerkung „Kante“.
- Bei Ring die Zeile „mit Ring“ zur Hauptzeile machen, wenn V1 so festgelegt wird. Die Zeile ohne Ring bleibt für den
  Vergleich.
- Für Lamellen (BSH) das kantenparallele Maß, also quer zur Längsachse, als eigene Spalte oder Bemerkung.

## 8. Offen, für Henri oder den Normtext
1. Normtext DIN 4074-1:2026-05, Abschnitt 5.1.1 bis 5.1.3, und die Bilder 1 und 3 bis 7. Zu prüfen: Rinde, ein
   dunkler Ring ohne Rinde, Astloch, verwachsen/nicht verwachsen, Bogenhöhe, die 5-mm-Grenze (nur Astansammlung, alle
   Brett-Äste oder auch Kantholz?), Astansammlung im Kantholz, Höchstmaße in mm. Zugang vermutlich über die
   Hochschulbibliothek (Normenportal) [E, nicht geprüft].
2. Hat Kantholz keine Astansammlung? Wie passt das zu EN 14081-1 A.1.1, nach der Astgruppen berücksichtigt werden
   müssen?
3. Tabelle 1 Schnittholz-Einteilung: Sind unsere Balken Kantholz? Und gilt für einzelne BSH-Lamellen die Brett-Regel?
4. Was ist mit „Flügelast“ gemeint? Ist es ein Begriff aus der Sortierung nach dem Aussehen, oder dasselbe wie
   Kantenast oder Schmalseitenast?
5. Abschnitt 7 (neu gefasst) und DIN 4074-3:2025 Abschnitt 4, 5.1 und 5.2: Was muss ein Apparat für Äste nachweisen?
   Ab wann ist ein Scanner nicht mehr „apparativ unterstützt“, sondern maschinelle Sortierung?
6. WIn-Altholz: Gibt es einen Abschlussbericht mit Sortierkriterien? Kontakt an der HNEE: Christian Müller.

## Quellen
- DIN Media, DIN 4074-1:2026-05 (Änderungsliste, Einführung): https://www.dinmedia.de/de/norm/din-4074-1/400221980
- DIN, Inhaltsverzeichnis DIN 4074-1:2026-05: https://www.din.de/de/mitwirken/normenausschuesse/nhm/wdc-beuth:din21:400221980/toc-3681261/download
- DIN, Inhaltsverzeichnis DIN 4074-1:2012-06: https://www.din.de/de/mitwirken/normenausschuesse/nhm/wdc-beuth:din21:151716980/toc-1887004/download
- DIN Media, DIN 4074-3:2025-06: https://www.dinmedia.de/de/norm/din-4074-3/391549127
- DIN, Inhaltsverzeichnis DIN 4074-3:2025-06: https://www.din.de/de/mitwirken/normenausschuesse/nhm/wdc-beuth:din21:391549127/toc-3619640/download
- HPT, Fachkunde für Zimmerei 1, Weiterführende Texte 7.3 (ÖNORM DIN 4074-1): https://www.hpt.at/sites/default/files/fileadmin/documents/SchulbuchPlus/165815_SBP_Fachkunde_fuer_Zimmerei_1/S._22_Sortiermerkmale_Nadelholz.pdf
- Glos, Diebold 1987, Einfluß verschiedener Sortierbedingungen auf die Biegefestigkeit von Bauholz (Kantholz), IRB T 2401: https://www.irbnet.de/daten/rswb/92009500560.pdf
- Sortierungskriterien KVH (Händlerblatt, Quelle kvh.eu): https://www.scs-holzshop.de/media//pdf_documents/KVH-Lager/Sortierungskriterien_KVH.pdf
- Ridley-Ellis, Visual grading standards and EN14081-1 (Mai 2023): https://blogs.napier.ac.uk/cwst/visual-grading-standards-and-en14081-1
- EN 1309-3:2018 (ersetzt EN 1310), Katalog: https://standards.iteh.ai/catalog/standards/cen/800dfb80-b50b-4f0a-8e8d-258724935b59/en-1309-3-2018
- frischeis.at, Optische Sortierklassen Bretter und Pfosten (nur Suchauszug, Begriff Flügelast): https://www.frischeis.at/pim/10%20Holzbau/datenblaetter/Holzbau/Optische%20Sortierklassen%20Bretter%20und%20Pfosten%20Fichte%20Tanne%20%C3%96HHU.pdf
- EN 1611-1, BSI-Katalog: https://knowledge.bsigroup.com/products/sawn-timber-appearance-grading-of-softwoods-european-spruces-firs-pines-and-douglas-fir
- BW-Leitfaden 2025: https://mlw.baden-wuerttemberg.de/fileadmin/redaktion/m-mlw/intern/Dateien/06_Service/Publikationen/Bauen_und_Wohnen/2025-04-30-MLW_Broschuere_TragendeBauteile-BF_LNF.pdf
- StoGBau 2026: https://www.hs-rottenburg.net/fileadmin/user_upload/Aktuelles/Meldungen/2026/handbuch_gebrauchtholz/Praxishandbuch_StoGBau.pdf
- TUM, Latten aus Altsparren (Abstract): https://portal.fis.tum.de/en/publications/the-visual-strength-grading-of-norway-spruce-battens-processed-fr/
- Böhm et al. 2025 (TU Delft Repository): https://repository.tudelft.nl/file/File_99191e3f-805d-42f7-b3be-3e1dfcb42420?preview=1
- HNEE, WIn-Altholz: https://www.hnee.de/en/research/research-projects/reuse-and-recycling-index-for-waste-timber
- TU Braunschweig, Recycling for Re-Use: https://www.tu-braunschweig.de/en/ibholz/news/maschinelle-sortierung-von-altholz-im-rahmen-des-forschungsprojektes-recycling-for-re-use
- Recherche vom 01.12.2026 (Altholz, NS 3691, FWPA): docs/reports/Maschinelle Sortierung von Altholz.md und docs/research_notes/Maschinelle Sortierung von Altholz/projekte_normen.md
