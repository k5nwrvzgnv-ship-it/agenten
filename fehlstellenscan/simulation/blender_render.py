"""In Blender ohne Oberfläche ausführen: Videos des Scanvorgangs aus der fertigen Szene (blender_szene.py).

  Blender -b <Ordner>/scanner_<Balken>.blend --python <Ordner>/blender_render.py -- probe|kamera|aussen|alle

- probe: Standbilder (aussen und Kamera, an markanten Stellen) nach <Ordner>/render/probe_*.png
- kamera: Sicht der HQ-Kamera vom Anfang von Scan 1 bis zum Ende von Scan 2, 6-fach schneller (render/kamera.mp4)
- aussen: mitfahrende Kamera von schräg vorn über den ganzen Ablauf, 12-fach schneller (render/aussen.mp4)
- alle: kamera und aussen
EEVEE, 1920 x 1080 (Kamera im Seitenverhältnis des Sensors). Zeiten aus szene.json (Abschnitte).
"""

import json
import sys
from pathlib import Path

import bpy

ORDNER = Path(__file__).resolve().parent
FPS = 25


def frame(t):
    return 1 + round(t * FPS)


def leer(name, ort, eltern=None):
    o = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(o)
    o.location = ort
    o.parent = eltern
    return o


def motor(sc, proben):
    for m in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
        try:
            sc.render.engine = m
            break
        except TypeError:
            continue
    ee = sc.eevee
    for attr, wert in (("taa_render_samples", proben), ("use_raytracing", True), ("use_shadows", True),
                       ("use_gtao", True), ("use_bloom", True)):
        if hasattr(ee, attr):
            try:
                setattr(ee, attr, wert)
            except (TypeError, AttributeError):
                pass
    sc.render.film_transparent = False
    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass


def aussenkamera(sc):
    """Kamera fährt dem Schlitten nach (x, gedämpft), blickt auf die Oberseite unter dem Schlitten, Schärfe dort."""
    schlitten = bpy.data.objects["Schlitten"]
    fahrt = leer("Kamerafahrt", (0, 0, 0))
    c = fahrt.constraints.new("COPY_LOCATION")
    c.target = schlitten
    c.use_y = c.use_z = False
    c.influence = 0.75
    ziel = leer("Außenziel", (0.15, 0.0, 0.70), fahrt)
    cam = bpy.data.cameras.new("Außen")
    cam.lens = 28
    cam.dof.use_dof = True
    cam.dof.focus_object = ziel
    cam.dof.aperture_fstop = 2.8
    o = bpy.data.objects.new("Außen", cam)
    sc.collection.objects.link(o)
    o.parent = fahrt
    o.location = (1.45, -1.95, 2.3)  # hoch genug, dass die Schiene den flachen Balken nicht verdeckt
    t = o.constraints.new("TRACK_TO")
    t.target = ziel
    return o


def faecher(sichtbar):
    """Laserfächer nur von außen: die HQ-Kamera schaut durch die Ebene, im echten Bild ist die Luft nicht rot."""
    o = bpy.data.objects.get("Laserfächer")
    if o is not None:
        o.hide_render = not sichtbar


def linienbreite(halb_m):
    """Halbe Breite der Laserlinie in allen Materialien (außen breiter, sonst zerfällt sie in Punkte)."""
    for m in bpy.data.materials:
        if m.node_tree is None:
            continue
        for n in m.node_tree.nodes:
            if n.type == "MATH" and n.operation == "LESS_THAN" and n.inputs[1].default_value < 0.01:
                n.inputs[1].default_value = halb_m


def video(sc, pfad):
    s = sc.render.image_settings
    try:
        s.media_type = "VIDEO"
    except (AttributeError, TypeError):
        pass
    s.file_format = "FFMPEG"
    f = sc.render.ffmpeg
    f.format = "MPEG4"
    f.codec = "H264"
    f.constant_rate_factor = "HIGH"
    f.ffmpeg_preset = "GOOD"
    sc.render.filepath = str(pfad)


def bild(sc, pfad):
    s = sc.render.image_settings
    try:
        s.media_type = "IMAGE"
    except (AttributeError, TypeError):
        pass
    s.file_format = "PNG"
    sc.render.filepath = str(pfad)
    bpy.ops.render.render(write_still=True)


def abschnitte(d):
    scans = [a for a in d["abschnitte"] if a["art"] == "scan"]
    dreh = [a for a in d["abschnitte"] if a["art"] == "drehen"]
    return scans, dreh


def main():
    art = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "probe"
    d = json.loads((ORDNER / "szene.json").read_text())
    sc = bpy.context.scene
    ziel = ORDNER / "render"
    ziel.mkdir(exist_ok=True)
    aussen = aussenkamera(sc)
    hq = bpy.data.objects["HQ-Kamera"]
    scans, dreh = abschnitte(d)
    px, py = d["kamera"]["pixel"]
    if art == "probe":
        motor(sc, 16)
        sc.render.resolution_percentage = 50
        stellen = [("scan1", (scans[0]["t0"] + scans[0]["t1"]) / 2), ("drehen", (dreh[0]["t0"] + dreh[0]["t1"]) / 2),
                   ("scan2", (scans[1]["t0"] + scans[1]["t1"]) / 2)]
        for name, t in stellen:
            sc.frame_set(frame(t))
            sc.camera, sc.render.resolution_x, sc.render.resolution_y = aussen, 1920, 1080
            faecher(True)
            linienbreite(0.0018)
            bild(sc, ziel / f"probe_aussen_{name}.png")
            if name != "drehen":
                sc.camera, sc.render.resolution_x, sc.render.resolution_y = hq, px, py
                faecher(False)
                linienbreite(0.0004)
                bild(sc, ziel / f"probe_kamera_{name}.png")
        return
    motor(sc, 24)
    sc.render.resolution_percentage = 100
    if art in ("kamera", "alle"):
        sc.camera = hq
        faecher(False)
        linienbreite(0.0004)
        sc.render.resolution_x, sc.render.resolution_y = 1440, round(1440 * py / px / 2) * 2
        sc.frame_start, sc.frame_end = frame(scans[0]["t0"]) - FPS, frame(scans[1]["t1"]) + FPS
        sc.frame_step = 6
        video(sc, ziel / "kamera.mp4")
        bpy.ops.render.render(animation=True)
    if art in ("aussen", "alle"):
        sc.camera = aussen
        faecher(True)
        linienbreite(0.0018)
        sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
        sc.frame_start, sc.frame_end = 1, frame(d["keyframes"][-1]["t"])
        sc.frame_step = 12
        video(sc, ziel / "aussen.mp4")
        bpy.ops.render.render(animation=True)
    print("fertig:", sorted(p.name for p in ziel.iterdir()))


main()
