# Konstruktion des Scanners

Aus STATUS.md ausgelagert (09.12.2026), Text unverändert. Aktueller Stand und offene Punkte: ../../STATUS.md.

## Gekippter Vierseiten-Scanner, Index C (02.12.2026)

- Konstruktion gekippter Vierseiten-Scanner, Index C = Gleitleisten statt Rollen (02.12.2026, Henris Feedback über
  Jan: Rollen sind schlecht für krumme oder verdrehte Balken, PTFE-Leisten geben eine feste Auflage; Jan „speedmode“,
  nicht entschieden, nichts gesendet). Balken 1,0 bis 2,5 m, bis 240 x 180, 70 kg, 20°. Je zwei Bodenleisten
  40 x 10 (y 20-60, 140-180) und eine Anschlagleiste (z 8-48): in der Station PTFE auf Gleitholmen 40x40 von x ±230
  bis ±410 (Kamerafenster ±230 frei, einzige Lücke 460 = Henris Teil 1, kürzester Balken 1 m erfüllt), in Ein-/Auslauf
  PE-UHMW auf Kantholz (2 Boden-, 1 Anschlagschiene aus zwei Kanthölzern), 2 mm tiefer. Messrad auf der Unterseite
  zwischen den Leisten. Fußtraverse Bahn 650. Mechanik 614 EUR (B: 662), Leistenpreise geschätzt (kein Meterpreis
  40 x 10 gefunden), ganz PTFE rund 870. Nachteil: Schiebekraft 88-264 N statt ~26 N (μ angenommen: PTFE 0,10-0,20,
  PE-UHMW 0,15-0,30, keine Messwerte gefunden); Vorteil: rutscht quer sicher an den Anschlag. Henris „Form
  zurückrechnen“ steht als Idee in der README, nicht gebaut. Alles in docs/konstruktion/README.md, Blatt FS-010,
  zeichnungssatz-scanner.pdf (FS-500 jetzt Gleitbahn-Segment), listen/bestellliste-D.csv, ansichten/, modell3d/,
  step/. Code konstruktion/ (auslegung.py: auflage_luecke, schiebekraft, gleitet_an, MU_GLEIT; katalog.gleitleiste;
  modell.gleitholme, gleitbahn_b/_welt; aenderungen CODE_INDEX C, neuer Schlüssel station.fenster_x, bahn.rollen
  entfällt, joch_x höchstens 380), Tests tests/test_konstruktion*.py. Erzeugen: `systemd-run --user --scope -p
  MemoryMax=2500M .venv/bin/python -m konstruktion.bauen --pruefen` (Prüfung bestanden 02.12., rund 90 s).
  Kaufrollen-Funktionen in katalog.py bleiben (falls die Bahn wieder Rollen bekommt). Index B steht in Git bis
  0b03d87, Index A im Archiv data/konstruktion/archiv-index-A-vor-henri.tar.gz. Henris Wunsch Index B in
  wuensche.jsonl ist „erledigt“ (15° geprüft, bleibt 20°; Ansichten und Handy-Modell; 1 m über Index C).
  Offen: Reibwert per Kippversuch messen (Altholz auf PTFE und PE-UHMW), Angebot für die Leisten, Laser mit 70°
  Fächer, Bezugshöhe 750, Handy-Modell auf echtem iPhone öffnen. Rüdiger am 03.12. 12:32 neu gestartet (Vorlagen, Nachsuche; Jan „Ja, neu starten“), davor 02.12. 09:43 (Jan „Ja, neu
  starten“), kennt Index C und station.fenster_x.
  Maßänderungen setzt Rüdiger selbst um (data/konstruktion/aenderungen.json, Versionen ab Index D); Bauform-Wünsche
  aus data/konstruktion/wuensche.jsonl hier im Code einbauen, erledigte tragen „erledigt“. Rüdiger schickt bei
  „senden“, neuer Version und /zurueck Zeichnungssatz, Kosten, Bilder und Handy-Modell (gruppe_logik.SATZ_DATEIEN).
  pruefen.sh: shared/agentkit test_schreibschutz war vorher rot (aufnahme/app ohne Schreibschutz, Sache des Hauptordners).

## Seite gegen Portal, Kopf, Stückliste Linearführung (04.-08.12.2026, früher offener Punkt 9)

9. Seite gegen Portal (08.12.2026, Jan: kein provisorischer Aufbau mehr, Prototyp mit Linearführung, eher von der
   Seite statt Kragarm von oben): docs/konstruktion/vergleich-seite-portal.md. Ohne Holz, Laptop, Kamera, mit
   Laser und Fotobox-Licht: Seite mit Molton-Rahmen 287,53 EUR, Portal 1 Motor 363,29, 2 Motoren 402,16. „Teure
   Leuchten aus Italien“ vermutlich Opto Engineering (Preis nur auf Anfrage, vergleichbare 435 USD bis 2.365 USD),
   von Jan nicht bestätigt. Nicht entschieden, nicht committet.
   Beide konstruiert (08.12.2026, Jan „beide mal durchkonstruieren“, dann „erstmal fertig sein, Blender kommt,
   wenn ich zufrieden bin“, „alle Winkel optimal“): modell.Anordnung.bauform "galgen" (alt, Fachwerk, nicht weiter
   verfolgt), "portal", "seite". Gerechnet im Scanrahmen (Fläche oben, Kamera darüber); "seite" = um +90° um x gekippte
   Welt (modell.rahmen, in_welt, aus_welt). Bausteine _schiene, _platte, _portal, _seite, Kopf _kopf_rahmen
   (Portal, Seite) mit lichtrahmen, kopfstreben, handy_winkel; _kopf und handy_halter nur noch für galgen.
   Seit 08.12. für alle Bauformen: iPhone 16 (optik.IPHONE16_4K, Maße Apple, Linsenlage und Optik angenommen, Rücken
   zum Balken), Fotobox-Panels längs (500 x 40 angenommen) 300 seitlich, 80 hoch, auf die Mitte gekippt
   (streiflicht: 11-24° auf 240), Laser 45° (Anordnung.laserwinkel), Abstand immer 300 (Seite: Anschläge vorn auf
   den Klötzen, Wand fest wand_y 280; Portal: Traverse verstellbar, Säulen bis hoehe_max 240, Schienen ±460).
   Kopf umgebaut (08.12., Jan „ELEGANTES konstruieren … aussteifung ist gleich anbringung für das licht“, Laser auf
   Profil „total unelegant“, MagSafe als Kaufteil): Handy in einem Druck-Winkel direkt unter dem Träger (Traverse
   bzw. Säule) auf MagSafe-Halter (Vorschlag InLine 48092D, 1/4"-Gewinde, 22,99 EUR laut Suchauszug aio.lv, nicht
   geprüft; Maße angenommen). Lichtrahmen 2020 (Anordnung.rahmen_hoehe 140): zwei Holme über den Panels, Brücke vorn,
   Panels in Druck-Klemmen. Je Seite eine Kopfstrebe 2020 unter 45° vom Träger über den Holm, beim Portal bis an die
   Säule (Dreieck = Aussteifung und Lichthalter zugleich). Laser mit Klemme vorn an der Brücke, rund 100 vor und
   über der Fläche, kein Längsstück mehr; nötiger Fächer dadurch rund 90°, Picotronic 110° passt (60 % auf dem
   Holz). Profile 2040: Seite 4, Portal 9; 2020: Seite 1.814 mm, Portal 2.125 mm (Preis offen). Begründung und Maße: docs/konstruktion/vergleich-seite-portal.md. Bilder:
   `python -m simulation.modell portal|seite` -> docs/simulation-modell/<bauform>/. Blender vorbereitet, aber
   zurückgestellt: blender_export (bauform, rahmen, mitte_quer), Scanrahmen in blender_szene.py; die Ordner
   data/blender/B006-portal|seite sind VERALTET (vor 45°, Panels, Anschlag) und erst nach Jans Okay neu zu exportieren.
   Für Blender dann noch offen: bei "seite" liegt der Balken am vorderen Anschlag statt an der Wand (mitte_z der
   Keyframes passt dafür nicht), beim Portal fährt die Traverse statt der Balken. Nicht gerechnet: Steifigkeit von
   Säule und Lichtrahmen (bei der Seite trägt nur die Säule mit zwei Streben, die Knoten sind nicht dreieckig).
   Jan hat den neuen Kopf noch nicht gesehen bzw. freigegeben.
   Stückliste Linearführung (04.12.2026): docs/konstruktion/stueckliste-linearfuehrung.md, echte Angebote vom
   04.12. mit Link. Teil A 455,73 EUR mit Pi bzw. 320,73 EUR mit Laptop und USB-Kamera, Teil B 311,33 EUR; mit
   Laptop passt alles knapp in 700 EUR (Versand teils offen). HQ Camera überall ausverkauft (Reichelt ab
   15.01.2027). Mit dem lieferbaren 6-mm-Objektiv braucht es etwa 300 statt 250 mm Arbeitsabstand. Offen: Holz,
   Versorgung 4,5-V-Laser und 12-V-Hubmagnet, Kugellager der V-Rollen.
