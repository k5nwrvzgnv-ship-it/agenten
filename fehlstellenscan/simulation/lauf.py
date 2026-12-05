"""Simulationslauf Ebene 1 für Henris Aufbau (Schlitten an Linearführung). Schreibt einen Markdown-Bericht.

Aufruf: systemd-run --user --scope -p MemoryMax=1500M .venv/bin/python -m simulation.lauf [ziel.md]
"""

import math
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

from simulation import lichtschnitt as ls
from simulation import optik
from simulation.balken import Balken

# Grenzen nach DIN 4074-1:2026-05 Kantholz laut Gruppenverlauf 04.12. (Normtext nicht gelesen):
# Längskrümmung bis 8 mm auf 2 m, Verdrehung 1 mm je 25 mm Höhe auf 2 m.
NORM_KRUMMUNG = 8.0
NORM_VERDREHUNG_GRAD = math.degrees(math.atan(1 / 25))


def z(v, n=2):
    if v is None or (isinstance(v, float) and not math.isfinite(v)):
        return "–"
    return f"{v:.{n}f}".replace(".", ",")


def ja(b):
    return "ja" if b else "**nein**"


def wiederhole(aufbau, balken, n=3):
    erg = [ls.auswerten(aufbau, balken, ls.scanne(aufbau, balken, np.random.default_rng(s))) for s in range(n)]
    return {k: [e[k] for e in erg] for k in erg[0]}


def spanne(werte, wahr, n=2):
    d = [w - wahr for w in werte]
    return f"{z(min(d), n)} bis {z(max(d), n)}"


def bericht():
    z_ = []
    p = z_.append
    standard = ls.Aufbau()
    p("# Simulation Ebene 1: Geometrie und Optik des Scanners mit Linearführung")
    p("")
    p("Erzeugt mit `python -m simulation.lauf` (Code in `simulation/`, Tests in `tests/test_simulation.py`).")
    p("Henris Aufbau: Kamera senkrecht auf die Balkenseite, Linienlaser daneben, beide auf einem Schlitten, der")
    p("an der stillliegenden Seite entlangfährt; je Seite ein Durchgang, dazwischen wird gedreht.")
    p("Ein künstlicher Balken mit bekannter Krümmung, Verdrehung und Baumkante wird abgefahren, jede Laserlinie")
    p("abgebildet, verrauscht und zurückgerechnet; verglichen wird mit der Wahrheit.")
    p("")
    p("## Annahmen (nicht belegt, bitte prüfen)")
    p("")
    p(f"- Kamera Raspberry Pi HQ (IMX477, 1,55 µm), 6-mm-Objektiv, Blende f/{z(standard.kamera.blende, 1)}, "
      "zulässige Unschärfe 2 Pixel. Bildraten der Sensormodi laut Raspberry-Pi-Doku, nicht geprüft.")
    p(f"- Laserebene um {z(standard.laserwinkel_grad, 0)}° gegen die Kameraachse gekippt (Henris Skizze nennt keinen Winkel).")
    p(f"- Schlitten {z(standard.geschwindigkeit, 0)} mm/s, Belichtung {z(standard.belichtung_s * 1000, 0)} ms.")
    p(f"- Linienschwerpunkt streut um {z(standard.rauschen_px, 1)} px (blauer Laser, gehobelt). Für roten Laser auf "
      "sägerauem Holz ist 1 px angesetzt. Beides geschätzt, nicht gemessen.")
    p("- Kamera ideal kalibriert (keine Verzeichnung), Schlitten fährt ideal gerade, Messrad ohne Fehler. "
      "Das gehört zu Ebene 2.")
    p("")

    # 1 Kameramodi und Abstand
    p("## 1. Sichtfeld, Auflösung, Schärfe")
    p("")
    p("Balken 240 x 180, gescannt wird die 240er Seite.")
    p("")
    p("| Abstand | Modus | Sichtfeld quer x längs (mm) | Seite passt | mm/px | Tiefe mm/px | Schärfe von–bis (mm) | Querschnitt alle (mm) | Unschärfe Bewegung (px) |")
    p("|---|---|---|---|---|---|---|---|---|")
    b = Balken(seite=240, tiefe=180)
    for abstand in (250, 300):
        for k in optik.MODI:
            r = ls.pruefe_aufbau(replace(standard, kamera=k, abstand=abstand), b)
            p(f"| {abstand} | {k.name}, {z(k.bilder_je_s, 0)}/s | {z(r['sichtfeld_quer'], 0)} x {z(r['sichtfeld_laengs'], 0)} "
              f"| {ja(r['seite_passt'])} | {z(r['mm_pro_pixel'], 3)} | {z(r['tiefe_pro_pixel'], 3)} "
              f"| {z(r['schaerfe_nah'], 0)}–{z(r['schaerfe_fern'], 0)} | {z(r['querschnitt_abstand'], 2)} "
              f"| {z(r['unschaerfe_px'], 2)} |")
    p("")
    p("Seite passt = Sichtfeld quer mindestens 5 % größer als die Seite. Bei 250 mm und 240er Seite reicht es knapp, "
      "für 300er Seiten (Stückliste) nicht.")
    p("")

    # 2 Laserwinkel
    p("## 2. Laserwinkel: Tiefengenauigkeit gegen Linienversatz")
    p("")
    p("Gerader Balken, 600 mm Ausschnitt, Modus 2028x1520, 300 mm Abstand. RMS = mittlerer Fehler jedes einzelnen "
      "Oberflächenpunkts. Linienversatz = wie weit die Linie im Bild wandert, wenn die Seite 10 mm näher kommt.")
    p("")
    p("| Laserwinkel | Tiefe mm/px | RMS blau 0,3 px (mm) | RMS rot 1 px (mm) | Linienversatz bei 10 mm (mm) |")
    p("|---|---|---|---|---|")
    kurz = Balken(laenge=600, seite=240, tiefe=180, krummung=2, verdrehung_grad=1)
    for winkel in (15, 30, 45, 60):
        a = replace(standard, laserwinkel_grad=winkel)
        blau = ls.auswerten(a, kurz, ls.scanne(a, kurz))["tiefe_rms"]
        a1 = replace(a, rauschen_px=1.0)
        rot = ls.auswerten(a1, kurz, ls.scanne(a1, kurz))["tiefe_rms"]
        p(f"| {winkel}° | {z(optik.tiefe_pro_pixel(a.kamera, a.abstand, winkel), 3)} | {z(blau, 3)} | {z(rot, 3)} "
          f"| {z(10 * math.tan(math.radians(winkel)), 1)} |")
    p("")
    p("Größerer Winkel = genauere Tiefe, aber die Linie wandert weiter und Kanten werfen längere Schatten "
      "(Schatten an Rissen und Stufen simuliert Ebene 1 noch nicht).")
    p("")

    # 3 Normgrenzen
    p("## 3. Reicht das für Krümmung und Verdrehung nach Norm?")
    p("")
    p(f"Norm (laut Gruppenverlauf, Normtext nicht gelesen): Krümmung bis {z(NORM_KRUMMUNG, 0)} mm auf 2 m, "
      f"Verdrehung 1 mm je 25 mm auf 2 m (= {z(NORM_VERDREHUNG_GRAD, 2)}°). Simuliert: Balken 2 m, genau an der Grenze, "
      "mit 30 mm Baumkante, je 3 Läufe mit anderem Rauschen. Angegeben ist die Abweichung von der Wahrheit.")
    p("")
    p("| Fall | Krümmung Abw. (mm) | Verdrehung Abw. (°) | Seite ohne Baumkante Abw. (mm) | RMS Tiefe (mm) |")
    p("|---|---|---|---|---|")
    grenz = Balken(laenge=2000, seite=240, tiefe=180, krummung=NORM_KRUMMUNG,
                   verdrehung_grad=NORM_VERDREHUNG_GRAD, baumkante=30)
    for name, a in (("blau 0,3 px, 2028x1520", standard),
                    ("rot 1 px, 2028x1520", replace(standard, rauschen_px=1.0)),
                    ("rot 1 px, 1332x990, 120/s (Seite passt nicht ins Bild)", replace(standard, rauschen_px=1.0, kamera=optik.HQ_SCHNELL))):
        w = wiederhole(a, grenz)
        p(f"| {name} | {spanne(w['krummung_gemessen'], NORM_KRUMMUNG)} "
          f"| {spanne(w['verdrehung_gemessen'], NORM_VERDREHUNG_GRAD, 3)} "
          f"| {spanne(w['seite_gemessen'], grenz.seite - grenz.baumkante)} | {z(max(w['tiefe_rms']), 3)} |")
    p("")
    p("Die Zufallsfehler mitteln sich über tausende Querschnitte weg. Was in Wirklichkeit begrenzt, sind die "
      "systematischen Fehler aus Ebene 2: Geradheit der Führung, Kalibrierung, Durchbiegung des Balkens auf den Böcken.")
    p("")

    # 4 Anschlag
    p("## 4. Schärfe beim Drehen und bei anderen Querschnitten")
    p("")
    p("Ist auf eine feste Tiefe scharfgestellt und liegt der Balken an einem hinteren Anschlag, rückt die Seite bei "
      "einem schmaleren Maß von der Kamera weg. Scharfgestellt auf 180 mm Tiefe, 300 mm Abstand.")
    p("")
    p("| Balken (Seite x Tiefe) | Modus | Abstand zur Seite | im Schärfebereich |")
    p("|---|---|---|---|")
    for seite, tiefe in ((240, 180), (180, 240), (160, 100), (100, 100)):
        for k in (optik.HQ_VOLL, optik.HQ_BINNING):
            r = ls.pruefe_aufbau(replace(standard, kamera=k), Balken(seite=seite, tiefe=tiefe), bezug_tiefe=180)
            p(f"| {seite} x {tiefe} | {k.name} | {z(r['abstand_seite'], 0)} | {ja(r['seite_scharf'])} |")
    p("")
    p("Ohne Anschlag hinten (Seite immer gleich weit weg, z. B. vorderer Anschlag oder Kamera auf die Fläche "
      "nachgeführt) ist das kein Thema.")
    p("")

    # 5 Zeit
    p("## 5. Zeit")
    p("")
    for v in (25, 50, 100):
        a = replace(standard, geschwindigkeit=v)
        r = ls.pruefe_aufbau(a, Balken(laenge=2500))
        p(f"- {v} mm/s: 2,5 m je Seite {z(r['dauer_seite_s'], 0)} s, vier Seiten {z(4 * r['dauer_seite_s'] / 60, 1)} min "
          f"plus Drehen; Querschnitt alle {z(r['querschnitt_abstand'], 2)} mm bei 40/s, Bewegungsunschärfe "
          f"{z(r['unschaerfe_px'], 2)} px bei 1 ms.")
    p("")
    p("## Was Ebene 1 nicht kann")
    p("")
    p("- Keine Bilder, kein Licht: wie die Linie auf vergrautem oder rotem Holz aussieht, steckt nur als Rauschannahme drin.")
    p("- Keine Schatten an Rissen und Stufen, keine Verzeichnung, keine Mechanik (Führung, Riemen, Schwingung).")
    p("- Die vier Seiten werden einzeln betrachtet; den Querschnitt aus vier Durchgängen zusammensetzen ist Ebene 3.")
    return "\n".join(z_) + "\n"


def main():
    ziel = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "docs" / "simulation-ebene1.md"
    ziel.write_text(bericht(), encoding="utf-8")
    print(ziel)


if __name__ == "__main__":
    main()
