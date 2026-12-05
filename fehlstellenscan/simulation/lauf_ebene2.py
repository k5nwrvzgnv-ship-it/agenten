"""Simulationslauf Ebene 2 (Bewegung und Mechanik) für Henris Aufbau. Schreibt einen Markdown-Bericht.

Aufruf: systemd-run --user --scope -p MemoryMax=1500M .venv/bin/python -m simulation.lauf_ebene2 [ziel.md]
"""

import math
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

from simulation import lichtschnitt as ls
from simulation import mechanik as m
from simulation.balken import Balken
from simulation.lauf import NORM_KRUMMUNG, NORM_VERDREHUNG_GRAD, z

ZEILEN = 8  # jede 8. Bildzeile, spart Zeit; die Kennzahlen ändern sich dadurch kaum


def fahrt(aufbau, balken, mech, seed):
    st = m.stoerung(aufbau.geschwindigkeit, **mech) if mech else None
    return ls.scanne(aufbau, balken, stoerung=st, zeilen_schritt=ZEILEN, rng=np.random.default_rng(seed))


def mit_seed(mech, seed):
    """Gleiche Führung (wiederholbar), aber neues Spiel, neuer Schlupf (jede Fahrt anders)."""
    neu = dict(mech)
    for k in ("wagen", "weggeber"):
        if k in neu:
            neu[k] = replace(neu[k], seed=seed)
    return neu


def fall(aufbau, balken, mech):
    roh = fahrt(aufbau, balken, mech, 0)
    ref_b = Balken(laenge=balken.laenge, seite=balken.seite, tiefe=balken.tiefe)
    ref = ls.lage_je_stand(fahrt(aufbau, ref_b, mit_seed(mech, 7), 7), ref_b.seite)
    return ls.auswerten(aufbau, balken, roh), ls.auswerten(aufbau, balken, ls.korrigiere(roh, ref))


def bericht():
    zeilen = []
    p = zeilen.append
    a = ls.Aufbau()
    f = m.Fuehrung()
    w = m.Wagen()
    s = m.Schwingung()
    wg = m.Weggeber()
    p("# Simulation Ebene 2: Bewegung und Mechanik des Scanners mit Linearführung")
    p("")
    p("Erzeugt mit `python -m simulation.lauf_ebene2` (Code `simulation/mechanik.py`, Tests "
      "`tests/test_simulation_mechanik.py`). Baut auf Ebene 1 auf (docs/simulation-ebene1.md): gleicher Aufbau "
      "(HQ Camera 2028x1520, 40/s, 300 mm Abstand, Laser 30°, 50 mm/s), jetzt fährt der Messkopf aber nicht mehr "
      "ideal. Er sitzt schief, schwingt, und das System kennt seinen Stand nur ungefähr. Zurückgerechnet wird "
      "trotzdem mit der Sollage, so wie es die echte Auswertung auch täte.")
    p("")
    p("## Annahmen (alle geschätzt, nichts gemessen)")
    p("")
    p(f"- Schiene: drei 1-m-Profile 2040 (Stückliste A1.1) auf Holz, Schrauben alle {z(f.auflage_abstand, 0)} mm. Je "
      f"Profil Pfeil bis {z(f.geradheit, 1)} mm, Versatz bis {z(f.stoss_versatz, 1)} mm, Schräge bis "
      f"{z(f.stoss_knick_grad, 2)}°. Flächenmoment {z(f.profil_I / 1e4, 1)} cm⁴ (Datenblatt prüfen). Kopf "
      f"{z(f.kopf_masse, 1)} kg, Rollenabstand {z(f.radstand, 0)} mm.")
    p("- Holzunterbau: im Fall „Unterbau verzogen“ 2 mm Pfeil über die 3 m, je Richtung.")
    p(f"- Kamera blickt von oben auf die Seite (Säule und Ausleger), {z(w.hebel_w, 0)} mm über und "
      f"{z(w.hebel_u, 0)} mm neben der Schienenachse. Spiel der Rollen bis {z(w.spiel_grad, 2)}° Kippen, jede "
      "Fahrt anders.")
    p(f"- Ausleger {z(s.arm_laenge, 0)} mm, Kamera und Laser {z(s.masse, 1)} kg, Dämpfung {z(s.daempfung * 100, 0)} %. "
      f"Der Schrittmotor regt mit {z(s.anregung * 1000, 0)} µm alle {z(s.periode, 1)} mm Weg an "
      "(eine elektrische Periode, 4 Vollschritte zu 0,2 mm).")
    p(f"- Riemen GT2 6 mm, Dehnsteifigkeit {z(wg.riemen_EA, 0)} N, Zugkraft beim Fahren {z(wg.zugkraft, 0)} N, "
      f"Rundlauffehler der Scheibe {z(wg.exzentrizitaet * 1000, 0)} µm.")
    p(f"- Messrad am Balken: Durchmesser unkalibriert {z(wg.messrad_massfehler * 100, 1)} % daneben, Schlupf als "
      f"Zufallsweg {z(wg.messrad_schlupf, 2)} mm je Wurzel-mm.")
    p("")
    p("## 1. Kennwerte ohne Scan")
    p("")
    p(f"- Durchbiegung der Schiene unter dem Kopf zwischen zwei Schrauben: höchstens "
      f"{z(float(m.durchbiegung_last(f, f.auflage_abstand / 2)), 3)} mm.")
    p(f"- Ausleger: Eigenfrequenz {z(s.eigenfrequenz(), 0)} Hz. Resonanz bei "
      f"{z(s.resonanz_geschwindigkeit(), 0)} mm/s Schlittengeschwindigkeit.")
    p("")
    p("| Geschwindigkeit (mm/s) | Anregung (Hz) | Schwingweite Kamera (mm) |")
    p("|---|---|---|")
    for v in (20, 30, 40, 50, round(s.resonanz_geschwindigkeit()), 60, 80, 100, 150):
        p(f"| {v} | {z(s.anregungsfrequenz(v), 0)} | {z(s.amplitude(v), 3)} |")
    p("")
    lang = 2500
    riemen = wg.zugkraft * (wg.riemen_vorlauf + lang) / wg.riemen_EA - wg.zugkraft * wg.riemen_vorlauf / wg.riemen_EA
    p("Längenfehler über 2,5 m, je nach Weggeber:")
    p("")
    p(f"- Schritte zählen: Riemendehnung {z(riemen, 2)} mm (gleichmäßig über die Länge, wiederholbar), dazu "
      f"±{z(wg.exzentrizitaet, 2)} mm Welligkeit alle {z(wg.weg_je_umdrehung, 0)} mm.")
    p(f"- Messrad unkalibriert: {z(lang * wg.messrad_massfehler, 1)} mm, dazu Schlupf rund "
      f"±{z(wg.messrad_schlupf * math.sqrt(lang), 1)} mm.")
    p(f"- Messrad kalibriert: nur noch Schlupf, rund ±{z(wg.messrad_schlupf * math.sqrt(lang), 1)} mm.")
    p("")
    p("Durchbiegung des Balkens unter Eigengewicht auf zwei Böcken (Fichte 450 kg/m³, E 11.000 N/mm², "
      "Einfeldträger). Blickt die Kamera von oben, misst sie diese Durchbiegung als Krümmung mit.")
    p("")
    p("| Balken | Länge | Böcke Abstand | Durchbiegung (mm) |")
    p("|---|---|---|---|")
    for seite, tiefe in ((240, 180), (180, 240), (100, 100), (60, 60)):
        for laenge, boecke in ((2500, 2300), (2500, 1500), (1000, 800)):
            d = m.durchbiegung_balken(seite, tiefe, laenge, boecke)
            p(f"| {seite} breit x {tiefe} hoch | {laenge} | {boecke} | {z(d, 2)} |")
    p("")

    p("## 2. Scan mit Störungen")
    p("")
    p(f"Balken 2 m, 240 x 180, Krümmung {z(NORM_KRUMMUNG, 0)} mm und Verdrehung {z(NORM_VERDREHUNG_GRAD, 2)}° "
      "(Normgrenze), 30 mm Baumkante. „Referenz“ = vorher einen geraden Prüfbalken auf derselben Schiene "
      "abfahren und dessen Lage je Stand abziehen (wiederholbare Fehler gehen raus, das Spiel nicht). Tiefe: "
      "Fehler je Oberflächenpunkt in der Seitenmitte, P99 = 99 % der Punkte liegen darunter. Längs: wie weit "
      "ein Punkt in Fahrtrichtung falsch liegt.")
    p("")
    p("| Fall | Tiefe RMS (mm) | Tiefe P99 (mm) | Längs P99 (mm) | Krümmung Abw. (mm) | Verdrehung Abw. (°) | mit Referenz: Tiefe RMS | Krümmung Abw. | Verdrehung Abw. |")
    p("|---|---|---|---|---|---|---|---|---|")
    b = Balken(laenge=2000, seite=240, tiefe=180, krummung=NORM_KRUMMUNG,
               verdrehung_grad=NORM_VERDREHUNG_GRAD, baumkante=30)
    alles = dict(fuehrung=replace(f, unterbau_pfeil=2.0), wagen=w, weggeber=wg, schwingung=s)
    faelle = (
        ("ideal (Ebene 1)", {}, a),
        ("Schiene wie gekauft", dict(fuehrung=f), a),
        ("Unterbau 2 mm verzogen", dict(fuehrung=replace(f, unterbau_pfeil=2.0)), a),
        ("Spiel 0,02°", dict(wagen=w), a),
        ("Spiel 0,1°", dict(wagen=replace(w, spiel_grad=0.1)), a),
        ("Schwingung, 30 mm/s", dict(schwingung=s), replace(a, geschwindigkeit=30)),
        (f"Schwingung, {z(s.resonanz_geschwindigkeit(), 0)} mm/s (Resonanz)", dict(schwingung=s),
         replace(a, geschwindigkeit=s.resonanz_geschwindigkeit())),
        ("Weggeber Schritte", dict(weggeber=wg), a),
        ("Messrad unkalibriert", dict(weggeber=replace(wg, art="messrad")), a),
        ("Messrad kalibriert", dict(weggeber=replace(wg, art="messrad", messrad_massfehler=0)), a),
        ("alles zusammen (Schritte, Unterbau verzogen)", alles, a),
        ("alles zusammen, Spiel 0,1°", dict(alles, wagen=replace(w, spiel_grad=0.1)), a),
    )
    for name, mech, auf in faelle:
        roh, korr = fall(auf, b, mech)
        p(f"| {name} | {z(roh['tiefe_rms'], 3)} | {z(roh['tiefe_p99'], 2)} | {z(roh['laengs_p99'], 2)} "
          f"| {z(roh['krummung_gemessen'] - b.krummung, 2)} | {z(roh['verdrehung_gemessen'] - b.verdrehung_grad, 3)} "
          f"| {z(korr['tiefe_rms'], 3)} | {z(korr['krummung_gemessen'] - b.krummung, 2)} "
          f"| {z(korr['verdrehung_gemessen'] - b.verdrehung_grad, 3)} |")
    p("")
    p("## Befunde (unter den Annahmen oben)")
    p("")
    p("1. **Der Unterbau entscheidet, nicht die Schiene.** Profile, Stöße, Durchbiegung und Riemen bleiben unter "
      "0,1 mm Krümmungsfehler. Ein um 2 mm verzogener Holzunterbau macht 1 mm Krümmungsfehler und 1,6 mm "
      "Tiefenfehler je Punkt. Mit einer Referenzfahrt (gerader Prüfbalken, z. B. Alu-Richtlatte oder "
      "Stahlvierkant) geht das fast ganz raus, solange sich das Holz zwischen Referenz und Scan nicht verzieht. "
      "Also: Referenzfahrt zu Beginn jeder Sitzung.")
    p("2. **Spiel der Rollen kann die Referenz nicht korrigieren.** 0,02° Spiel ist harmlos. Ab etwa 0,1° wird der "
      "Tiefenfehler je Punkt doppelt so groß und die Referenz macht ihn sogar größer, weil sie ein anderes Spiel "
      "abzieht. Exzenter der Rollen sauber einstellen; Krümmung und Verdrehung bleiben trotzdem weit innerhalb "
      "der Norm.")
    p(f"3. **Nicht bei {z(s.resonanz_geschwindigkeit(), 0)} mm/s fahren.** Dort schwingt der Ausleger mit "
      "Eigenfrequenz. 30 mm/s oder 80 mm/s sind ruhig. Wer 50 mm/s will, braucht einen steiferen Ausleger "
      "(kürzer, Profil hochkant) oder eine leichtere Kamera, dann wandert die Resonanz nach oben.")
    p("4. **Messrad am Balken nur kalibriert.** Unkalibriert liegen Punkte am Balkenende rund 6 mm falsch. Schritte "
      "zählen ist bei Henris Aufbau genauer (0,5 mm), weil der Balken stillliegt und der Riemen kaum dehnt.")
    p("5. **Eigengewicht des Balkens ist egal**, außer bei dünnen, langen Hölzern auf weit auseinander stehenden "
      "Böcken (60 x 60, 2,3 m Abstand: 0,5 mm). Böcke näher zusammen.")
    p("")
    p("## Was Ebene 2 nicht kann")
    p("")
    p("- Rollen und Profil sind nicht im Einzelnen modelliert, nur als Abweichung der Kopflage. Die Zahlen hängen "
      "direkt an den Annahmen oben; wichtig sind die Verhältnisse, nicht die dritte Nachkommastelle.")
    p("- Anfahren und Bremsen fehlen (Scan nur bei konstanter Geschwindigkeit). Feuchte und Temperatur ändern "
      "den Holzunterbau zwischen Referenzfahrt und Scan; das ist nicht drin.")
    p("- Verdrehung der Schiene selbst (Rollen auf verwundenem Profil) steckt nur im Spiel.")
    return "\n".join(zeilen) + "\n"


def main():
    ziel = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "docs" / "simulation-ebene2.md"
    ziel.write_text(bericht(), encoding="utf-8")
    print(ziel)


if __name__ == "__main__":
    main()
