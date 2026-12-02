"""3D-Modell zum Anschauen auf dem Handy: USDZ (iPhone-Vorschau Quick Look, auch AR in Originalgröße) und GLB
(Android, Browser). Ohne neues Paket: USDZ = unkomprimiertes ZIP mit einer .usda-Datei, Daten auf 64 Byte
ausgerichtet; GLB = glTF 2.0 binär.

Eingabe wie ansicht3d.dreiecke_aus: punkte (N,3) in mm im Weltsystem (Z oben), dreiecke (M,3), farben (M,3).
Ausgabe in Metern mit Y oben (Vorgabe beider Formate). Je Farbe ein Netz mit eigenen Ecken je Dreieck und
Flächennormale, so bleiben Kanten scharf.
"""

from __future__ import annotations

import json
import struct
import zipfile
from pathlib import Path

import numpy as np


def nach_farbe(punkte: np.ndarray, dreiecke: np.ndarray, farben: np.ndarray) -> list[dict]:
    """Netze je Farbe: ecken (K*3, 3) in m, Y oben, normalen (K*3, 3), farbe (3,). Leere Dreiecke fallen weg."""
    p = np.asarray(punkte, float)[:, [0, 2, 1]] * np.array([1.0, 1.0, -1.0]) / 1000.0  # (x, z, -y) in m
    netze = []
    schluessel = np.round(np.asarray(farben, float), 4)
    for farbe in np.unique(schluessel, axis=0):
        auswahl = np.all(schluessel == farbe, axis=1)
        e = p[np.asarray(dreiecke)[auswahl]]  # (K, 3, 3)
        n = np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0])
        laenge = np.linalg.norm(n, axis=1)
        gut = laenge > 1e-15
        e, n = e[gut], n[gut] / laenge[gut, None]
        if not len(e):
            continue
        netze.append({"ecken": e.reshape(-1, 3), "normalen": np.repeat(n, 3, axis=0), "farbe": farbe})
    return netze


def _liste(a: np.ndarray, nachkomma: int) -> str:
    return ", ".join("(" + ", ".join(f"{v:.{nachkomma}f}" for v in zeile) + ")" for zeile in a)


def usda(netze: list[dict], name: str = "Scanner") -> str:
    """USD-Text mit UsdPreviewSurface je Farbe (matt, beidseitig)."""
    teile = ["#usda 1.0", f'(\n    defaultPrim = "{name}"\n    metersPerUnit = 1\n    upAxis = "Y"\n)', "",
             f'def Xform "{name}" (\n    kind = "component"\n)\n{{']
    for i, nz in enumerate(netze):
        r, g, b = (float(v) for v in nz["farbe"])
        k = len(nz["ecken"]) // 3
        teile.append(f'''    def Material "Stoff{i}"
    {{
        token outputs:surface.connect = </{name}/Stoff{i}/Flaeche.outputs:surface>
        def Shader "Flaeche"
        {{
            uniform token info:id = "UsdPreviewSurface"
            color3f inputs:diffuseColor = ({r:.4f}, {g:.4f}, {b:.4f})
            float inputs:roughness = 0.6
            float inputs:metallic = 0
            token outputs:surface
        }}
    }}
    def Mesh "Netz{i}" (
        prepend apiSchemas = ["MaterialBindingAPI"]
    )
    {{
        uniform bool doubleSided = 1
        uniform token subdivisionScheme = "none"
        int[] faceVertexCounts = [{", ".join(["3"] * k)}]
        int[] faceVertexIndices = [{", ".join(map(str, range(3 * k)))}]
        point3f[] points = [{_liste(nz["ecken"], 5)}]
        normal3f[] normals = [{_liste(nz["normalen"], 4)}] (
            interpolation = "vertex"
        )
        rel material:binding = </{name}/Stoff{i}>
    }}''')
    teile.append("}\n")
    return "\n".join(teile)


def usdz_schreiben(pfad: Path, inhalt: str, name: str = "scanner.usda") -> None:
    """USDZ: ZIP ohne Kompression, Dateidaten auf 64 Byte ausgerichtet (Vorgabe von Pixar/Apple)."""
    daten = inhalt.encode("utf-8")
    info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
    info.compress_type = zipfile.ZIP_STORED
    kopf = 30 + len(name.encode())  # lokaler Dateikopf ohne Extrafeld, Datei steht am Anfang
    luecke = (-(kopf + 4)) % 64  # Extrafeld: 4 Byte Kennung und Länge, dann Füllbytes
    info.extra = struct.pack("<HH", 0x1986, luecke) + b"\0" * luecke
    with zipfile.ZipFile(pfad, "w", zipfile.ZIP_STORED) as z:
        z.writestr(info, daten)


def glb(netze: list[dict]) -> bytes:
    """glTF 2.0 binär: je Netz POSITION und NORMAL (float32), Material mit Grundfarbe, matt."""
    puffer = bytearray()
    ansichten, zugriffe, materialien, netze_gltf = [], [], [], []
    for i, nz in enumerate(netze):
        for art, a in (("POSITION", nz["ecken"]), ("NORMAL", nz["normalen"])):
            roh = np.asarray(a, "<f4").tobytes()
            ansichten.append({"buffer": 0, "byteOffset": len(puffer), "byteLength": len(roh), "target": 34962})
            puffer += roh
            zugriff = {"bufferView": len(ansichten) - 1, "componentType": 5126, "count": len(a), "type": "VEC3"}
            if art == "POSITION":
                zugriff["min"] = [float(v) for v in np.min(a, axis=0)]
                zugriff["max"] = [float(v) for v in np.max(a, axis=0)]
            zugriffe.append(zugriff)
        materialien.append({"pbrMetallicRoughness": {"baseColorFactor": [float(v) for v in nz["farbe"]] + [1.0],
                                                     "metallicFactor": 0.0, "roughnessFactor": 0.6},
                            "doubleSided": True})
        netze_gltf.append({"primitives": [{"attributes": {"POSITION": 2 * i, "NORMAL": 2 * i + 1}, "material": i}]})
    gltf = {"asset": {"version": "2.0", "generator": "fehlstellenscan konstruktion.modell3d"},
            "scene": 0, "scenes": [{"nodes": list(range(len(netze_gltf)))}],
            "nodes": [{"mesh": i} for i in range(len(netze_gltf))], "meshes": netze_gltf,
            "materials": materialien, "accessors": zugriffe, "bufferViews": ansichten,
            "buffers": [{"byteLength": len(puffer)}]}
    js = json.dumps(gltf, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    puffer += b"\0" * (-len(puffer) % 4)
    gesamt = 12 + 8 + len(js) + 8 + len(puffer)
    return (struct.pack("<III", 0x46546C67, 2, gesamt) + struct.pack("<II", len(js), 0x4E4F534A) + js
            + struct.pack("<II", len(puffer), 0x004E4942) + bytes(puffer))


def schreiben(punkte, dreiecke, farben, stamm: Path) -> list[Path]:
    """stamm.usdz und stamm.glb schreiben, Pfade zurück."""
    netze = nach_farbe(punkte, dreiecke, farben)
    u, g = stamm.with_suffix(".usdz"), stamm.with_suffix(".glb")
    usdz_schreiben(u, usda(netze))
    g.write_bytes(glb(netze))
    return [u, g]
