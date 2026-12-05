"""Simulationslauf Ebene 3 (Gesamtablauf, vier Seiten) für Henris Aufbau. Schreibt einen Markdown-Bericht.

Aufruf: systemd-run --user --scope -p MemoryMax=1500M .venv/bin/python -m simulation.lauf_ebene3 [ziel.md]
"""

import sys
from dataclasses import replace
from pathlib import Path

from simulation import gesamt as g
from simulation import lichtschnitt as ls
from simulation import mechanik as m
from simulation.balken import Balken
from simulation.lauf import NORM_KRUMMUNG, NORM_VERDREHUNG_GRAD, z


def bericht():
    zeilen = []
    p = zeilen.append
    a = ls.Aufbau(geschwindigkeit=30)  # Ebene 2: 50 mm/s liegt nah an der Resonanz des Auslegers
    f = g.Drehfehler()
    b = Balken(laenge=2000, seite=240, tiefe=180, krummung=NORM_KRUMMUNG, krummung_p=-4.0,
               verdrehung_grad=NORM_VERDREHUNG_GRAD, baumkanten=(30.0, 0.0, 15.0, 0.0))
    mech = dict(fuehrung=m.Fuehrung(unterbau_pfeil=2.0), wagen=m.Wagen(), weggeber=m.Weggeber(),
                schwingung=m.Schwingung())
    p("# Simulation Ebene 3: Gesamtablauf, vier Seiten zum Balken")
    p("")
    p("Erzeugt mit `python -m simulation.lauf_ebene3` (Code `simulation/gesamt.py`, Tests "
      "`tests/test_simulation_gesamt.py`). Baut auf Ebene 1 und 2 auf (docs/simulation-ebene1.md, -ebene2.md).")
    p("")
    p("Ablauf wie an Henris Aufbau: Balken auflegen, Seite abfahren, von Hand um 90° drehen, nächste Seite, vier "
      "Mal. Die Auswertung kennt nur die zurückgerechneten Laserpunkte, nicht die wahre Lage des Balkens. Sie")
    p("")
    p("1. findet je Stand die ebene Fläche, die Kanten (Sprung zur Nachbarseite) und die Baumkanten (Bereich, "
      "der unter die Fläche abfällt),")
    p("2. richtet die vier Durchgänge längs an den Balkenenden aus (erster und letzter Laserpunkt auf dem Holz),")
    p("3. setzt daraus zusammen: Breite aus Seite 0 und 2, Höhe aus Seite 1 und 3, jede Baumkante aus den beiden "
      "Seiten, die sie sehen, Fläche und Volumen, Krümmung in beiden Richtungen aus gegenüberliegenden Seiten, "
      "Verdrehung als Mittel der vier Seiten.")
    p("")
    p("## Annahmen")
    p("")
    p(f"- Balken 2 m, 240 x 180, Krümmung {z(NORM_KRUMMUNG, 0)} mm hochkant und 4 mm seitlich, Verdrehung "
      f"{z(NORM_VERDREHUNG_GRAD, 2)}° (Normgrenze), Baumkante 30 mm an Ecke 0 und 15 mm an Ecke 2 (45°).")
    p(f"- Drehen von Hand: bis {z(f.winkel_grad, 0)}° schief, {z(f.versatz_x, 0)} mm längs, {z(f.versatz_u, 0)} mm "
      f"quer, {z(f.versatz_w, 0)} mm in der Höhe daneben (geschätzt).")
    p("- Die Kamera wird je Seite auf die Fläche nachgestellt (sonst Schärfeproblem aus Ebene 1, Abschnitt 4).")
    p(f"- Schlitten {z(a.geschwindigkeit, 0)} mm/s (Ebene 2: 50 mm/s liegt nah an der Resonanz), jede 2. Bildzeile "
      "(0,31 mm Abstand längs der Linie).")
    p("- Mechanik wie Ebene 2 „alles zusammen“: Unterbau 2 mm verzogen, Spiel 0,02°, Schritte zählen, Schwingung.")
    p("")
    p("## Ergebnis")
    p("")
    p("Abweichung Messung minus Wahrheit. Breite/Höhe: 95 % der Querschnitte liegen darunter. Baumkante: "
      "schlechteste der vier Ecken.")
    p("")
    p("| Fall | Länge (mm) | Breite P95 (mm) | Höhe P95 (mm) | Baumkante (mm) | Volumen (%) | Krümmung hoch (mm) | Krümmung seitlich (mm) | Verdrehung (°) |")
    p("|---|---|---|---|---|---|---|---|---|")
    ref = g.referenzfahrt(a, mech, b.laenge + 150)
    ref_spiel = g.referenzfahrt(a, dict(mech, wagen=replace(mech["wagen"], spiel_grad=0.1)), b.laenge + 150)
    faelle = (
        ("ideal: Mechanik ideal, exakt gedreht", dict(), None, None),
        ("von Hand gedreht", dict(fehler=f), None, None),
        ("gedreht + Mechanik, ohne Referenz", dict(fehler=f, mech=mech), None, None),
        ("gedreht + Mechanik, mit Referenzfahrt", dict(fehler=f, mech=mech, referenz=ref), None, None),
        ("wie oben, roter Laser (1 px)", dict(fehler=f, mech=mech, referenz=ref), replace(a, rauschen_px=1.0), None),
        ("wie oben, Spiel 0,1°", dict(fehler=f, mech=dict(mech, wagen=replace(mech["wagen"], spiel_grad=0.1)),
                                     referenz=ref_spiel), None, None),
        ("wie Referenz, aber schief gedreht bis 5°", dict(fehler=replace(f, winkel_grad=5.0), mech=mech, referenz=ref),
         None, None),
    )
    for name, kw, auf, _ in faelle:
        e = g.scanne_balken(auf or a, b, **kw)
        v = g.vergleich(b, e)
        ecke = max(v["ecken"], key=abs)
        p(f"| {name} | {z(v['laenge'], 1)} | {z(v['breite_p95'], 2)} | {z(v['hoehe_p95'], 2)} | {z(ecke, 2)} "
          f"| {z(v['volumen_prozent'], 2)} | {z(v['krummung'], 2)} | {z(v['krummung_p'], 2)} | {z(v['verdrehung'], 3)} |")
    p("")
    p("## Befunde")
    p("")
    p("- **Die vier Durchgänge lassen sich ohne Marken über die Balkenenden ausrichten.** Das klappt, weil der Balken "
      "während eines Durchgangs stillliegt und die Laserlinie am Ende scharf abbricht. Bei Altholz mit "
      "ausgefransten oder schrägen Enden wird das schwerer. Dann braucht es eine Marke an der Stirn (Sensorik-Bericht, "
      "Stufe 2).")
    p("- **Schiefes Drehen von Hand schadet kaum**, auch 5° nicht. Breite, Höhe und Baumkante werden in der Ebene der "
      "jeweiligen Seite gemessen, die Krümmung wird mit der gemessenen Schräge jeder Seite verrechnet. Für die Messung "
      "braucht es also kein Drehgestell.")
    p("- **Für die Krümmung ist mit vier Seiten keine Referenzfahrt nötig.** Gegenüberliegende Seiten sehen die "
      "Krümmung des Balkens mit entgegengesetztem Vorzeichen, den Bogen der Schiene aber gleich. Im Ausgleich fällt der "
      "Schienenbogen heraus und wird nebenbei mitgemessen. Das gilt, solange die Schiene zwischen den vier "
      "Durchgängen gleich bleibt. Die Referenzfahrt aus Ebene 2 braucht es weiter für die Form einer einzelnen "
      "Fläche (Tiefe je Punkt).")
    p("- **Die Baumkante wird etwas zu klein gemessen**: um die Schwelle, ab der ein Punkt als unter der Fläche "
      "liegend zählt. Beim blauen Laser sind das 0,3 bis 0,4 mm, beim roten wegen des größeren Rauschens rund 1 mm. "
      "Für die Sortierung ist das egal, weil die Baumkante dort in Bruchteilen der Seite zählt.")
    p("- **Ein roter Laser ist für die Kanten kein Problem mehr**, seit die Schwelle für einen Kantensprung mit dem "
      "Rauschen mitwächst. Eine erste Fassung mit fester Schwelle von 1 mm hat beim roten Laser Rauschen für "
      "Kanten gehalten und ist gescheitert. Bei echten Daten muss die Schwelle deshalb aus dem gemessenen Rauschen "
      "kommen.")
    p("")
    p("## Was Ebene 3 nicht kann")
    p("")
    p("- Stirnflächen und schräge Enden fehlen im Balkenmodell (Ende = gerader Schnitt).")
    p("- Echte Oberflächen: Risse, Astlöcher, Rauheit, Nägel. Eine Fehlstelle in der Fläche würde hier als Tiefe "
      "auftauchen, gezählt wird sie noch nicht.")
    p("- Die Ergebnisse gehen noch nicht in die Form für die 3D-Ansicht (aufnahme/form.py); das wäre der nächste "
      "Schritt, wenn der Scanner echte Daten liefert.")
    return "\n".join(zeilen) + "\n"


def main():
    ziel = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "docs" / "simulation-ebene3.md"
    ziel.write_text(bericht(), encoding="utf-8")
    print(ziel)


if __name__ == "__main__":
    main()
