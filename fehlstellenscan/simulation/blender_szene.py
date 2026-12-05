"""In Blender ausführen: baut die animierte Scanner-Szene aus dem Ordner, in dem diese Datei liegt.

Der Ordner kommt von simulation/blender_export.py (fest.glb, schlitten.glb, bilder/, szene.json). Am Mac:
  /Applications/Blender.app/Contents/MacOS/Blender --python <Ordner>/blender_szene.py
Speichert <Ordner>/scanner_<Balken>.blend. Läuft nur in Blender (bpy), nicht in den Tests.

Szene: Schlitten fährt nach dem Ablauf aus steuerung.py (Referenzfahrt, vier Scans, Drehen von Hand dazwischen),
der Balken trägt die vier Seitenbilder aus der Galerie, die Laserlinie entsteht dort, wo die geneigte Laserebene
Holz oder Platte schneidet (Material), nur solange der Laser an ist. Kamera „HQ-Kamera“ zeigt, was die echte Kamera
sieht (Brennweite, Sensorbreite, Auflösung wie optik.py); „Übersicht“ schaut von schräg oben. Marker in der
Zeitleiste: Abschnitte des Ablaufs. Zeit: echte Sekunden, 25 Bilder/s.
"""

import json
import math
from pathlib import Path

import bpy



def _ordner():
    """Ordner mit szene.json: neben dieser Datei, oder (im Text-Editor von Blender geöffnet) neben dem Text."""
    kandidaten = [Path(__file__).resolve().parent]
    kandidaten += [Path(bpy.path.abspath(t.filepath)).parent for t in bpy.data.texts if t.filepath]
    for k in kandidaten:
        if (k / "szene.json").exists():
            return k
    raise SystemExit("szene.json nicht gefunden: blender_szene.py im exportierten Ordner starten")


ORDNER = _ordner()
MM = 0.001  # szene.json in mm, Blender in m
FPS = 25
LINIE_M = 0.0004  # halbe Breite der Laserlinie


def frame(t):
    return 1 + round(t * FPS)


def knoten(x):
    """Knoten einschalten (ab Blender 5 immer an, use_nodes dort veraltet)."""
    if bpy.app.version < (5, 0, 0):
        x.use_nodes = True


def leeren():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)


def gltf(datei):
    vorher = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(datei))
    return [o for o in bpy.data.objects if o not in vorher]


def leer(name, ort=(0, 0, 0), eltern=None):
    o = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(o)
    o.location = ort
    if eltern:
        o.parent = eltern
    return o


def laserschalter():
    """Knotengruppe mit einem Wert „an“ (1 = Laser an, 0 = aus), den alle Materialien mit Laserlinie teilen."""
    g = bpy.data.node_groups.get("Laserschalter")
    if g is None:
        g = bpy.data.node_groups.new("Laserschalter", "ShaderNodeTree")
        g.interface.new_socket(name="An", in_out="OUTPUT", socket_type="NodeSocketFloat")
        wert = g.nodes.new("ShaderNodeValue")
        wert.name = "an"
        wert.outputs[0].default_value = 0.0
        aus = g.nodes.new("NodeGroupOutput")
        g.links.new(wert.outputs[0], aus.inputs[0])
    return g


def laserlinie(mat, ebene):
    """Rote Linie im Material, wo die Laserebene (lokale x = 0 des Objekts ebene) die Fläche schneidet,
    nur solange der Laserschalter an ist."""
    knoten(mat)
    nt = mat.node_tree
    aus = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    alt = aus.inputs["Surface"].links[0].from_socket if aus.inputs["Surface"].links else None
    tk = nt.nodes.new("ShaderNodeTexCoord")
    tk.object = ebene
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tk.outputs["Object"], sep.inputs[0])
    betrag = nt.nodes.new("ShaderNodeMath")
    betrag.operation = "ABSOLUTE"
    nt.links.new(sep.outputs["X"], betrag.inputs[0])
    klein = nt.nodes.new("ShaderNodeMath")
    klein.operation = "LESS_THAN"
    klein.inputs[1].default_value = LINIE_M
    nt.links.new(betrag.outputs[0], klein.inputs[0])
    schalter = nt.nodes.new("ShaderNodeGroup")
    schalter.node_tree = laserschalter()
    mal = nt.nodes.new("ShaderNodeMath")
    mal.operation = "MULTIPLY"
    nt.links.new(klein.outputs[0], mal.inputs[0])
    nt.links.new(schalter.outputs[0], mal.inputs[1])
    licht = nt.nodes.new("ShaderNodeEmission")
    licht.inputs["Color"].default_value = (1.0, 0.02, 0.01, 1.0)
    licht.inputs["Strength"].default_value = 40.0
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mal.outputs[0], mix.inputs[0])
    if alt is not None:
        nt.links.new(alt, mix.inputs[1])
    nt.links.new(licht.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], aus.inputs["Surface"])


def holz_material(name, bild):
    mat = bpy.data.materials.new(name)
    knoten(mat)
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 0.8
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(bild))
    tex.extension = "EXTEND"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def balken(d, ebene):
    """Quader in echten Maßen, Achse bei y = z = 0, x von 0 bis Länge. Seite i: Normale +z um -90°·(i-1) um x
    gedreht (1 oben, 2 +y, 3 unten, 4 -y), obere Bildkante zur nächsten Seite (wie koerper.py/koerper.js)."""
    b = d["balken"]
    lang, hy, hz = b["laenge"] * MM, b["breite_y"] * MM / 2, b["hoehe_z"] * MM / 2
    # je Seite: (Ecke bei Bild links unten, Richtung Bild oben, halbe Ausdehnung quer); Bild rechts = +x
    seiten = {"1": ((0, -hy, hz), (0, 1, 0)), "2": ((0, hy, hz), (0, 0, -1)),
              "3": ((0, hy, -hz), (0, -1, 0)), "4": ((0, -hy, -hz), (0, 0, 1))}
    quer = {"1": 2 * hy, "2": 2 * hz, "3": 2 * hy, "4": 2 * hz}
    mesh = bpy.data.meshes.new("Balken")
    punkte, flaechen, uvs, mats = [], [], [], []
    for n, (ecke, oben) in seiten.items():
        for datei, a, w in b["seiten"][n]:
            x0, x1 = a * lang, (a + w) * lang
            q = quer[n]
            p = [(x0, ecke[1], ecke[2]), (x1, ecke[1], ecke[2]),
                 (x1, ecke[1] + oben[1] * q, ecke[2] + oben[2] * q),
                 (x0, ecke[1] + oben[1] * q, ecke[2] + oben[2] * q)]
            k = len(punkte)
            punkte += p
            flaechen.append((k, k + 1, k + 2, k + 3))
            uvs.append([(0, 0), (1, 0), (1, 1), (0, 1)])
            mats.append(holz_material(f"Holz {datei}", ORDNER / "bilder" / datei))
    # Stirnseiten
    for x, reihe in ((0.0, ((-hy, -hz), (-hy, hz), (hy, hz), (hy, -hz))),
                     (lang, ((-hy, -hz), (hy, -hz), (hy, hz), (-hy, hz)))):
        k = len(punkte)
        punkte += [(x, y, z) for y, z in reihe]
        flaechen.append((k, k + 1, k + 2, k + 3))
        uvs.append([(0, 0)] * 4)
        mats.append(None)
    mesh.from_pydata(punkte, [], flaechen)
    uv = mesh.uv_layers.new(name="UV")
    for f, poly in enumerate(mesh.polygons):
        for j, li in enumerate(poly.loop_indices):
            uv.data[li].uv = uvs[f][j]
    stirn = bpy.data.materials.new("Stirnholz")
    knoten(stirn)
    next(n for n in stirn.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = \
        (0.45, 0.32, 0.2, 1)
    alle = []
    for m in mats + [stirn]:
        if m is not None and m.name not in [x.name for x in alle]:
            alle.append(m)
    for m in alle:
        mesh.materials.append(m)
        laserlinie(m, ebene)
    for f, poly in enumerate(mesh.polygons):
        poly.material_index = alle.index(mats[f] or stirn)
    # Normalen zeigen durch die Reihenfolge der Ecken nach außen
    mesh.update()
    obj = bpy.data.objects.new("Balken", mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def keys(obj, pfad, index, werte, art="LINEAR"):
    """Keyframes setzen; Interpolation über die Voreinstellung (geht in allen Blender-Versionen gleich)."""
    pref = bpy.context.preferences.edit
    alt = pref.keyframe_new_interpolation_type
    pref.keyframe_new_interpolation_type = art
    try:
        for f, w in werte:
            if index is None:
                setattr(obj, pfad, w)
                obj.keyframe_insert(data_path=pfad, frame=f)
            else:
                getattr(obj, pfad)[index] = w
                obj.keyframe_insert(data_path=pfad, index=index, frame=f)
    finally:
        pref.keyframe_new_interpolation_type = alt


def bauen():
    d = json.loads((ORDNER / "szene.json").read_text())
    leeren()
    sc = bpy.context.scene
    sc.unit_settings.length_unit = "MILLIMETERS"
    sc.render.fps = FPS
    # Maschine
    gltf(ORDNER / "fest.glb")
    schlitten = leer("Schlitten")
    for o in gltf(ORDNER / "schlitten.glb"):
        if o.parent is None:
            o.parent = schlitten
    # Laserebene: lokale x-Achse = Normale der Ebene (cos w, 0, -sin w); x = Schlitten + Höhe * tan(w)
    ebene = leer("Laserebene", (0, 0, d["laser"]["z"] * MM), schlitten)
    ebene.rotation_euler = (0, math.radians(d["laser"]["winkel"]), 0)
    ebene.empty_display_type = "SINGLE_ARROW"
    # Laserlinie auch auf Schwarz (Platte, Leisten): dunkle Materialien aus fest.glb
    for m in bpy.data.materials:
        if m.node_tree is not None and not m.name.startswith(("Holz", "Stirn")):
            bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is not None and max(bsdf.inputs["Base Color"].default_value[:3]) < 0.06:
                bsdf.inputs["Roughness"].default_value = 1.0
                laserlinie(m, ebene)
    # Balken in einem Halter: der Halter dreht und hebt, der Balken liegt mittig darin
    halter = leer("Balkenhalter", (0, 0, d["auflage_z"] * MM))
    drehung = leer("Balkendrehung", (0, 0, 0), halter)
    b = balken(d, ebene)
    b.parent = drehung
    # Kameras
    kd = d["kamera"]
    cam = bpy.data.cameras.new("HQ-Kamera")
    cam.lens = kd["brennweite"]
    cam.sensor_fit = "HORIZONTAL"
    cam.sensor_width = kd["sensor_quer"]
    cam.clip_start = 0.01
    kamera = bpy.data.objects.new("HQ-Kamera", cam)
    sc.collection.objects.link(kamera)
    kamera.parent = schlitten
    kamera.location = (0, 0, kd["z"] * MM)
    kamera.rotation_euler = (0, 0, math.radians(90))  # Bild quer = über den Balken (y)
    sc.render.resolution_x, sc.render.resolution_y = kd["pixel"]
    cam2 = bpy.data.cameras.new("Übersicht")
    cam2.lens = 28
    ueber = bpy.data.objects.new("Übersicht", cam2)
    sc.collection.objects.link(ueber)
    lang = d["balken"]["laenge"] * MM
    ueber.location = (lang / 2 + 1.6, -2.6, 2.4)
    ziel = leer("Blickziel", (lang / 2, -0.1, 0.6))
    c = ueber.constraints.new("TRACK_TO")
    c.target = ziel
    sc.camera = ueber
    # Licht: Sonne schräg, Umgebung grau
    sonne = bpy.data.objects.new("Sonne", bpy.data.lights.new("Sonne", "SUN"))
    sc.collection.objects.link(sonne)
    sonne.rotation_euler = (math.radians(40), math.radians(15), math.radians(30))
    sonne.data.energy = 3.0
    if sc.world is None:
        sc.world = bpy.data.worlds.new("Welt")
    knoten(sc.world)
    hg = next((n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if hg is not None:
        hg.inputs["Color"].default_value = (0.35, 0.36, 0.38, 1)
        hg.inputs["Strength"].default_value = 0.6
    # Animation
    kf = d["keyframes"]
    keys(schlitten, "location", 0, [(frame(k["t"]), k["x"] * MM) for k in kf])
    keys(drehung, "rotation_euler", 0, [(frame(k["t"]), math.radians(k["drehung"])) for k in kf])
    keys(drehung, "location", 2, [(frame(k["t"]), k["mitte_z"] * MM) for k in kf])
    # Laser an/aus: Wert „an“ im Laserschalter, sprunghaft
    wert = laserschalter().nodes["an"].outputs[0]
    wechsel, vorher = [], None
    for k in kf:
        if k["laser"] != vorher:
            wechsel.append((frame(k["t"]), 1.0 if k["laser"] else 0.0))
            vorher = k["laser"]
    keys(wert, "default_value", None, wechsel, "CONSTANT")
    namen = {"referenz": "Referenzfahrt", "fahrt": "Eilgang", "scan": "Scan Seite {}", "drehen": "Drehen auf Seite {}"}
    letzte = None
    for a in d["abschnitte"]:
        name = namen.get(a["art"], a["art"]).format(a["seite"])
        if name != letzte:
            sc.timeline_markers.new(name, frame=frame(a["t0"]))
            letzte = name
    sc.frame_start, sc.frame_end = 1, frame(kf[-1]["t"])
    for motor in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
        try:
            sc.render.engine = motor
            break
        except TypeError:
            continue
    try:
        for area in bpy.context.screen.areas:
            if area.type == "VIEW_3D":
                area.spaces[0].shading.type = "MATERIAL"
                area.spaces[0].clip_end = 100
    except AttributeError:
        pass
    datei = ORDNER / f"scanner_{d['balken']['id']}.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(datei))
    z = d["kennzahlen"]
    print(f"gespeichert: {datei}; Ablauf {z['dauer_s'] / 60:.1f} min, {z['bilder']} Bilder")


bauen()
