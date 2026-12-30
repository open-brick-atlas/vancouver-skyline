r"""Reproduzierbares Studiobild aus den Außenmaßen des Reliefs, Blender 4.3 mit Cycles.

Beide Ansichten verwenden dieselbe Kameraposition für alle Höhenvarianten.
Eingabe jeweils aus bauen.vorschau. Für den identischen Rahmen der Totalen
die größte Variante übergeben. Alle sechs Bilder vom Projektstamm aus erzeugen:

ausgabe=$(mktemp -d)
for slug in 1x 2-5x 5x; do
    python3 region/bauen.py "$ausgabe/$slug" --variante "$slug"
done
for slug in 1x 2-5x 5x; do
    blender -b -t 4 --factory-startup --python-exit-code 1 -P region/render.py -- \
        "$ausgabe/$slug/ansicht.json" "region/bilder/$slug-insel.jpg" \
        --breite 1296 --samples 16 --rahmen "$ausgabe/5x/ansicht.json"
    blender -b -t 4 --factory-startup --python-exit-code 1 -P region/render.py -- \
        "$ausgabe/$slug/ansicht.json" "region/bilder/$slug-detail.jpg" \
        --breite 1296 --samples 16 --detail
done

Eingabe in Noppen und Plattenhöhen. X nach Osten, Y nach Süden, Z nach oben.
Je Teil [x, y, z, Breite, Tiefe, Höhe, "#rrggbb", Elementnummer].
Das Feld „fliesen“ listet die Elementnummern ohne Noppen auf der Oberseite.
"""

import argparse
from collections import defaultdict
import json
from math import cos, radians, sin
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector

NOPPE = 0.008
PLATTE = 0.4 * NOPPE
SPALT = 0.0002
RADIUS = 0.0024
KOPF = 0.0018


def objekt(name, daten, ort=(0, 0, 0)):
    obj = bpy.data.objects.new(name, daten)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = ort
    return obj


def material(farbwert, rau=0.32):
    mat = bpy.data.materials.new(farbwert)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    rgb = [v / 255 for v in bytes.fromhex(farbwert[1:])]
    linear = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in rgb]
    shader.inputs["Base Color"].default_value = (*linear, 1)
    shader.inputs["Roughness"].default_value = rau
    shader.inputs["IOR"].default_value = 1.53
    return mat


def form(b, t, h):
    # Die schmalen Rundungen an den Formkanten brechen das Licht.
    bm = bmesh.new()
    if h:
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(b * NOPPE - SPALT, t * NOPPE - SPALT, h * PLATTE),
                        verts=list(bm.verts))
        kanten = list(bm.edges)
    else:
        bmesh.ops.create_cone(bm, cap_ends=True, segments=40, radius1=RADIUS,
                              radius2=RADIUS, depth=KOPF)
        kanten = [e for e in bm.edges if all(v.co.z > 0 for v in e.verts)]
    bmesh.ops.bevel(bm, geom=kanten, offset=.00013, segments=3, affect="EDGES")
    bm.normal_update()
    for f in bm.faces:
        f.smooth = not h and abs(f.normal.z) < .999
    mesh = bpy.data.meshes.new(f"{b}×{t}×{h}" if h else "Noppe")
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def anordnung(daten):
    # Auf einem belegten Anschluss liegt die Noppe in der nächsten Platte.
    # Das Außenmodell spart diese Anschlüsse und sämtliche Innenrohre aus.
    x0, y0 = daten["breite"] / 2, daten["tiefe"] / 2
    fliesen = set(daten.get("fliesen", []))
    darueber = {(i, j, z) for x, y, z, b, t, *_ in daten["teile"]
                for i in range(x, x + b) for j in range(y, y + t)}
    gruppen = defaultdict(list)
    for x, y, z, b, t, h, farbe, eid in daten["teile"]:
        gruppen[farbe, b, t, h].append(((x + b / 2 - x0) * NOPPE, (y0 - y - t / 2) * NOPPE,
                                        (z + h / 2) * PLATTE))
        if eid in fliesen:
            continue
        for i in range(x, x + b):
            for j in range(y, y + t):
                if (i, j, z + h) not in darueber:
                    gruppen[farbe, 0, 0, 0].append(((i + .5 - x0) * NOPPE, (y0 - j - .5) * NOPPE,
                                                    (z + h) * PLATTE + KOPF / 2))
    return gruppen


def relief(gruppen):
    # Nur eine Geometrie pro Form und Farbe anlegen und für alle Lagen instanzieren.
    farben = {farbe: material(farbe) for farbe in sorted({k[0] for k in gruppen})}
    for (farbe, b, t, h), orte in gruppen.items():
        geometrie = form(b, t, h)
        geometrie.materials.append(farben[farbe])
        punkte = bpy.data.meshes.new("Positionen")
        punkte.from_pydata(orte, [], [])
        instanzen = objekt("Anordnung", punkte)
        instanzen.instance_type = "VERTS"
        objekt(geometrie.name, geometrie).parent = instanzen


def huelle(gruppen):
    """Ecken aller Hüllquader einschließlich der tatsächlich sichtbaren Noppen."""
    for (_, b, t, h), orte in gruppen.items():
        if h:
            dx, dy, dz = (b * NOPPE - SPALT) / 2, (t * NOPPE - SPALT) / 2, h * PLATTE / 2
        else:
            dx, dy, dz = RADIUS, RADIUS, KOPF / 2
        for x, y, z in orte:
            for i in (-dx, dx):
                for j in (-dy, dy):
                    for k in (-dz, dz):
                        yield Vector((x + i, y + j, z + k))


def studio(daten, gruppen, args):
    szene = bpy.context.scene
    kamera = objekt("Kamera", bpy.data.cameras.new("Kamera"))
    szene.camera = kamera
    if args.rahmen:
        vorlage = json.loads(args.rahmen.read_text(encoding="utf-8"))
        if any(vorlage[k] != daten[k] for k in ("breite", "tiefe")):
            raise ValueError("Der Bildrahmen muss zum Grundriss des Modells passen.")
        gruppen = anordnung(vorlage)
    ecken = list(huelle(gruppen))
    x, y, _ = zip(*ecken)
    rand = max(max(x) - min(x), max(y) - min(y))
    zentrum = Vector(((min(x) + max(x)) / 2, (min(y) + max(y)) / 2, 0))
    az, elev = radians(args.azimut), radians(args.winkel)
    ort = Vector((sin(az) * cos(elev), -cos(az) * cos(elev), sin(elev)))
    kamera.rotation_euler = (-ort).to_track_quat("-Z", "Y").to_euler()
    kamera.data.sensor_fit = "HORIZONTAL"
    if args.ausschnitt:
        # Ausschnitt in Noppen. Fokus auf den mittleren Ebenen der Bebauung.
        x, y, b = args.ausschnitt
        mitte = Vector(((x - daten["breite"] / 2) * NOPPE, (daten["tiefe"] / 2 - y) * NOPPE,
                        args.fokus * PLATTE))
        kamera.data.lens = 40
        distanz = b * NOPPE * kamera.data.lens / kamera.data.sensor_width
        kamera.location = mitte + ort * distanz
    else:
        kamera.location = zentrum + ort * (3.15 * rand)
        # Alle äußeren Ecken projizieren, damit auch hohe Bauwerke ins Bild passen.
        bpy.context.view_layer.update()
        inv = kamera.matrix_world.inverted()
        projektion = (inv @ ecke for ecke in ecken)
        u, v = zip(*[(-e.x / e.z, -e.y / e.z) for e in projektion])
        # Bei 3:2 muss auch die vertikale Projektion in 2/3 der Breite passen.
        feld = 1.09 * max(max(u) - min(u), 1.5 * (max(v) - min(v)))
        kamera.data.lens = kamera.data.sensor_width / feld
        kamera.data.shift_x = (max(u) + min(u)) / (2 * feld)
        kamera.data.shift_y = (max(v) + min(v)) / (2 * feld)
    szene.render.resolution_x = args.breite
    szene.render.resolution_y = round(args.breite * 2 / 3)
    szene.render.resolution_percentage = 100

    # Die Hohlkehle hinter dem Modell vermeidet einen sichtbaren Horizont
    # hinter der Bergkette, auch beim flachen Blick auf die Innenstadt.
    bogen = [(-5, 0), (1.6, 0)]
    for grad in range(5, 91, 5):
        winkel = radians(grad)
        bogen.append((1.6 + sin(winkel), 1 - cos(winkel)))
    bogen.append((2.6, 5))
    flaeche = bpy.data.meshes.new("Hohlkehle")
    flaeche.from_pydata(
        [(x * rand, y * rand, z * rand) for y, z in bogen for x in (-5, 5)],
        [],
        [(i, i + 1, i + 3, i + 2) for i in range(0, 2 * len(bogen) - 2, 2)],
    )
    for f in flaeche.polygons:
        f.use_smooth = True
    flaeche.materials.append(material("#fff7e6", .85))
    objekt("Hintergrund", flaeche, zentrum)
    szene.world.use_nodes = True
    welt = szene.world.node_tree.nodes.get("Background")
    welt.inputs["Color"].default_value = (.86, .93, 1, 1)
    welt.inputs["Strength"].default_value = .42
    for name, pos, groesse, leistung, farbe in (
            ("Weiches Fenster", (-1.6, .95, .97), .92, 96, (1., .945, .85)),
            ("Reflektor", (.55, -.95, .9), 1.65, 27, (.89, .93, 1.))):
        licht = objekt(name, bpy.data.lights.new(name, "AREA"), zentrum + Vector(pos) * rand)
        licht.rotation_euler = (zentrum - licht.location).to_track_quat("-Z", "Y").to_euler()
        licht.data.shape = "DISK"
        licht.data.size = groesse * rand
        licht.data.energy = leistung * rand**2
        licht.data.color = farbe


def main():
    parser = argparse.ArgumentParser(description="Studiobild eines Skyline-Reliefs")
    parser.add_argument("daten", type=Path)
    parser.add_argument("bild", type=Path)
    parser.add_argument("--breite", type=int, default=1296)
    parser.add_argument("--samples", type=int, default=16)
    parser.add_argument("--winkel", type=float, help="Höhenwinkel in Grad")
    parser.add_argument("--azimut", type=float, help="Grad von Süd nach Ost")
    parser.add_argument("--fokus", type=float, default=19, help="Fokushöhe des Ausschnitts in Platten")
    auswahl = parser.add_mutually_exclusive_group()
    auswahl.add_argument("--rahmen", type=Path, help="Höchste Bauvariante als Referenz für die Totale")
    auswahl.add_argument("--detail", action="store_true", help="Downtown vor den North Shore Mountains")
    auswahl.add_argument("--ausschnitt", type=float, metavar=("X", "Y", "BREITE"), nargs=3,
                         help="Bildmitte und Bildbreite in Noppen, Aufnahme im Format 3:2")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if args.detail:
        args.ausschnitt = (44, 38, 39)
    if args.winkel is None:
        args.winkel = 12.5 if args.ausschnitt else 28
    if args.azimut is None:
        args.azimut = -31 if args.ausschnitt else 11
    daten = json.loads(args.daten.read_text(encoding="utf-8"))
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()
    szene = bpy.context.scene
    szene.render.engine = "CYCLES"
    szene.cycles.samples = args.samples
    szene.cycles.use_denoising = False
    szene.cycles.max_bounces = 1
    szene.cycles.sample_clamp_indirect = 2
    szene.cycles.use_adaptive_sampling = False
    szene.cycles.seed = 13
    szene.view_settings.view_transform = "AgX"
    szene.view_settings.look = "AgX - Medium High Contrast"
    if args.bild.suffix.lower() in (".jpg", ".jpeg"):
        szene.render.image_settings.file_format = "JPEG"
        szene.render.image_settings.quality = 92
    else:
        szene.render.image_settings.file_format = "PNG"
    szene.render.image_settings.color_mode = "RGB"
    szene.render.filepath = str(args.bild.resolve())
    ortsgruppen = anordnung(daten)
    relief(ortsgruppen)
    studio(daten, ortsgruppen, args)
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
