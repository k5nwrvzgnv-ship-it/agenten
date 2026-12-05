"""In Blender: angedeutete Werkhalle in Spandau als Kulisse für den Scanner (nach Jans Fotos vom 05.12.2026).

Stahlhalle: Boden aus Verbundpflaster, unten beiges Trapezblech mit Fensterband (Milchglas, Gitter), darüber beige
Dämmbahnen, rotbraune Stützen, graue Pfetten unter der Decke, Leuchtstoffröhren in Reihen. An der Rückwand eine
lange Werkbank aus Holz mit Unterboden und zwei grauen Werkzeugwagen, rechts ein Stapel Kantholz. Maße geschätzt.

Nur bpy, von blender_szene.py aufgerufen (halle(holzbild)). Welt: x längs der Schiene, Balken bei y = 0, Meter.
"""

import math

import bpy

# Hallengrenzen (m): Rückwand hinter dem Scanner, Kamera steht vorn (y < 0)
X0, X1 = -7.0, 10.0
Y0, Y1 = -9.0, 6.0
HOCH = 6.2
SOCKEL = 2.7  # Trapezblech bis hier, darüber Dämmbahnen
FENSTER = (1.05, 2.15)  # Fensterband unten/oben


def _principled(mat):
    return next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def stoff(name, farbe, rau=0.7, metall=0.0, licht=None, staerke=0.0):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    if bpy.app.version < (5, 0, 0):
        mat.use_nodes = True
    p = _principled(mat)
    p.inputs["Base Color"].default_value = (*farbe, 1)
    p.inputs["Roughness"].default_value = rau
    p.inputs["Metallic"].default_value = metall
    if licht is not None:
        for name_e in ("Emission Color", "Emission"):
            if name_e in p.inputs:
                p.inputs[name_e].default_value = (*licht, 1)
                break
        p.inputs["Emission Strength"].default_value = staerke
    return mat


def _muster(mat, art, skala, farbe_a, farbe_b, fuge=None, relief=0.3):
    """Prozedurales Muster als Farbe und Relief: art "pflaster" (Ziegelmuster), "welle" (Trapezblech),
    "bahnen" (Dämmbahnen, Rauschen)."""
    nt = mat.node_tree
    p = _principled(mat)
    tk = nt.nodes.new("ShaderNodeTexCoord")
    if art == "pflaster":
        tex = nt.nodes.new("ShaderNodeTexBrick")
        tex.inputs["Scale"].default_value = skala
        tex.inputs["Color1"].default_value = (*farbe_a, 1)
        tex.inputs["Color2"].default_value = (*farbe_b, 1)
        tex.inputs["Mortar"].default_value = (*(fuge or (0.25, 0.24, 0.22)), 1)
        tex.inputs["Mortar Size"].default_value = 0.015
        tex.offset = 0.5
        tex.squash = 1.0
        nt.links.new(tk.outputs["Object"], tex.inputs["Vector"])
        nt.links.new(tex.outputs["Color"], p.inputs["Base Color"])
        hoehe = tex.outputs["Fac"]
    elif art == "welle":
        tex = nt.nodes.new("ShaderNodeTexWave")
        tex.inputs["Scale"].default_value = skala
        tex.wave_profile = "TRI"
        nt.links.new(tk.outputs["Object"], tex.inputs["Vector"])
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs["A"].default_value = (*farbe_a, 1)
        mix.inputs["B"].default_value = (*farbe_b, 1)
        nt.links.new(tex.outputs["Fac"], mix.inputs["Factor"])
        nt.links.new(mix.outputs["Result"], p.inputs["Base Color"])
        hoehe = tex.outputs["Fac"]
    else:
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = skala
        tex.inputs["Detail"].default_value = 6
        nt.links.new(tk.outputs["Object"], tex.inputs["Vector"])
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs["A"].default_value = (*farbe_a, 1)
        mix.inputs["B"].default_value = (*farbe_b, 1)
        nt.links.new(tex.outputs["Fac"], mix.inputs["Factor"])
        nt.links.new(mix.outputs["Result"], p.inputs["Base Color"])
        hoehe = tex.outputs["Fac"]
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = relief
    nt.links.new(hoehe, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], p.inputs["Normal"])
    return mat


def quader(name, mitte, mass, mat, drehung=(0, 0, 0)):
    """Quader mit Mitte und Kantenlängen (m)."""
    hx, hy, hz = (m / 2 for m in mass)
    p = [(sx * hx, sy * hy, sz * hz) for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)]
    f = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(p, [], f)
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.location = mitte
    o.rotation_euler = drehung
    return o


def flaeche(name, ecken, mat):
    me = bpy.data.meshes.new(name)
    me.from_pydata(ecken, [], [tuple(range(len(ecken)))])
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def _wand(name, a, b, mat_unten, mat_oben, glas, rahmen, fenster_x):
    """Wand von Punkt a nach b (x, y am Boden). fenster_x: Liste (von, bis) entlang der Wand in m."""
    (ax, ay), (bx, by) = a, b
    lang = math.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / lang, (by - ay) / lang

    def pkt(s, z, versatz=0.0):
        return (ax + ux * s - uy * versatz, ay + uy * s + ux * versatz, z)

    flaeche(f"{name} oben", [pkt(0, SOCKEL), pkt(lang, SOCKEL), pkt(lang, HOCH), pkt(0, HOCH)], mat_oben)
    # Sockel: unter, über und zwischen den Fenstern
    flaeche(f"{name} Sockel unten", [pkt(0, 0), pkt(lang, 0), pkt(lang, FENSTER[0]), pkt(0, FENSTER[0])], mat_unten)
    flaeche(f"{name} Sockel oben", [pkt(0, FENSTER[1]), pkt(lang, FENSTER[1]), pkt(lang, SOCKEL),
                                    pkt(0, SOCKEL)], mat_unten)
    s = 0.0
    for von, bis in sorted(fenster_x) + [(lang, lang)]:
        if von > s:
            flaeche(f"{name} Pfeiler", [pkt(s, FENSTER[0]), pkt(von, FENSTER[0]), pkt(von, FENSTER[1]),
                                         pkt(s, FENSTER[1])], mat_unten)
        if bis > von:
            # Glas etwas zurückgesetzt, Rahmen und senkrechte Gitterstäbe davor
            flaeche(f"{name} Glas", [pkt(von, FENSTER[0], 0.08), pkt(bis, FENSTER[0], 0.08),
                                     pkt(bis, FENSTER[1], 0.08), pkt(von, FENSTER[1], 0.08)], glas)
            for z in FENSTER:
                q = quader(f"{name} Rahmen", pkt((von + bis) / 2, z, 0.04), (bis - von, 0.08, 0.07), rahmen)
                q.rotation_euler = (0, 0, math.atan2(uy, ux))
            n = max(2, round((bis - von) / 0.12))
            for k in range(1, n):
                q = quader(f"{name} Gitter", pkt(von + (bis - von) * k / n, sum(FENSTER) / 2, 0.02),
                           (0.012, 0.012, FENSTER[1] - FENSTER[0]), rahmen)
            for k in (1, 2):
                q = quader(f"{name} Sprosse", pkt(von + (bis - von) * k / 3, sum(FENSTER) / 2, 0.03),
                           (0.06, 0.06, FENSTER[1] - FENSTER[0]), rahmen)
        s = bis


def halle(holzbild=None):
    """Baut die Halle. holzbild: Pfad eines Seitenbilds für den Kantholzstapel."""
    boden = _muster(stoff("Pflaster", (0.24, 0.22, 0.2), 0.9), "pflaster", 2.5,
                    (0.25, 0.23, 0.20), (0.19, 0.18, 0.16), relief=0.4)
    blech = _muster(stoff("Trapezblech", (0.72, 0.68, 0.56), 0.5, 0.3), "welle", 5.0,
                    (0.50, 0.47, 0.37), (0.40, 0.37, 0.29), relief=0.6)
    daemm = _muster(stoff("Dämmbahnen", (0.66, 0.62, 0.50), 0.95), "bahnen", 3.0,
                    (0.45, 0.42, 0.33), (0.36, 0.33, 0.26), relief=0.25)
    glas = stoff("Milchglas", (0.85, 0.88, 0.9), 0.3, licht=(0.86, 0.9, 0.95), staerke=0.9)
    rahmen = stoff("Fensterrahmen", (0.08, 0.08, 0.09), 0.5, 0.5)
    stuetze = stoff("Stütze rotbraun", (0.38, 0.10, 0.07), 0.6, 0.4)
    pfette = stoff("Pfette grau", (0.30, 0.31, 0.32), 0.5, 0.6)
    decke = stoff("Decke", (0.35, 0.34, 0.30), 0.9)
    roehre = stoff("Leuchtstoffröhre", (1, 1, 1), 0.2, licht=(1.0, 0.97, 0.9), staerke=6.0)
    holzbank = stoff("Werkbank Holz", (0.80, 0.66, 0.46), 0.7)
    wagen = stoff("Werkzeugwagen", (0.25, 0.26, 0.28), 0.4, 0.7)
    # Boden, Decke
    flaeche("Hallenboden", [(X0, Y0, 0), (X1, Y0, 0), (X1, Y1, 0), (X0, Y1, 0)], boden)
    flaeche("Hallendecke", [(X0, Y0, HOCH), (X0, Y1, HOCH), (X1, Y1, HOCH), (X1, Y0, HOCH)], decke)
    # Wände: Rückwand mit drei Fenstern, Seitenwände mit je einem, vorn geschlossen
    _wand("Rückwand", (X1, Y1), (X0, Y1), blech, daemm, glas, rahmen, [(2.0, 4.6), (7.2, 9.0), (12.5, 15.0)])
    _wand("Wand rechts", (X1, Y0), (X1, Y1), blech, daemm, glas, rahmen, [(6.0, 8.5)])
    _wand("Wand links", (X0, Y1), (X0, Y0), blech, daemm, glas, rahmen, [(4.0, 6.0)])
    _wand("Wand vorn", (X0, Y0), (X1, Y0), blech, daemm, glas, rahmen, [])
    # Stützen an den Wänden, Pfetten quer unter der Decke, Längsträger
    for x in (-6.9, -1.0, 4.5, 9.9):
        for y in (Y0 + 0.12, Y1 - 0.12):
            quader("Stütze", (x, y, HOCH / 2), (0.2, 0.18, HOCH), stuetze)
        quader("Pfette", (x, (Y0 + Y1) / 2, HOCH - 0.2), (0.18, Y1 - Y0, 0.35), pfette)
    for y in (Y0 + 3, (Y0 + Y1) / 2, Y1 - 3):
        quader("Längsträger", ((X0 + X1) / 2, y, HOCH - 0.45), (X1 - X0, 0.12, 0.16), pfette)
    quader("Wandriegel hinten", ((X0 + X1) / 2, Y1 - 0.1, 3.6), (X1 - X0, 0.1, 0.12), pfette)
    # Leuchtstoffröhren in zwei Reihen, darunter Flächenlichter für das eigentliche Licht
    for y in (-2.0, 2.5):
        for x in (-4.0, 0.5, 5.0):
            quader("Röhre", (x, y, HOCH - 0.9), (3.6, 0.06, 0.05), roehre)
            li = bpy.data.lights.new("Hallenlicht", "AREA")
            li.shape = "RECTANGLE"
            li.size, li.size_y = 3.6, 0.3
            li.energy = 160.0
            li.color = (1.0, 0.96, 0.9)
            o = bpy.data.objects.new("Hallenlicht", li)
            bpy.context.scene.collection.objects.link(o)
            o.location = (x, y, HOCH - 0.95)
    # Werkbank an der Rückwand: Platte, Unterboden, Beine, zwei Werkzeugwagen
    by = Y1 - 0.5
    quader("Werkbank Platte", (1.5, by, 0.9), (13.0, 0.85, 0.05), holzbank)
    quader("Werkbank Boden", (1.5, by, 0.25), (13.0, 0.7, 0.03), holzbank)
    for x in [-4.8 + 1.6 * k for k in range(9)]:
        for dy in (-0.36, 0.36):
            quader("Werkbank Bein", (x, by + dy, 0.45), (0.07, 0.07, 0.9), holzbank)
    for x in (-1.2, -0.5):
        quader("Werkzeugwagen", (x, by, 0.48), (0.6, 0.5, 0.82), wagen)
    # Kantholzstapel rechts hinten, mit Holzbild wenn vorhanden
    if holzbild is not None:
        holz = stoff("Kantholz", (0.8, 0.62, 0.4), 0.7)
        nt = holz.node_tree
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(holzbild), check_existing=True)
        tk = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (0.25, 3.0, 1.0)
        nt.links.new(tk.outputs["Object"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
        nt.links.new(tex.outputs["Color"], _principled(holz).inputs["Base Color"])
    else:
        holz = holzbank
    # Stapel: Kanthölzer längs x, lagenweise auf Stapelhölzern quer
    for lage in range(4):
        z = 0.1 + lage * 0.135
        for k in range(5 - lage % 2):
            quader("Kantholz", (6.6 + 0.08 * (lage % 2), 1.6 + k * 0.23 + 0.11 * (lage % 2), z + 0.065),
                   (4.0, 0.2, 0.12), holz, (0, 0, math.radians(1.5 * (k - 2))))
    for x in (5.0, 6.6, 8.2):
        quader("Stapelholz", (x, 2.05, 0.05), (0.1, 1.3, 0.1), holzbank)
