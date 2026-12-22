"""Widoki 3D łóżka do PDF (jak w podglądzie Blendera: kolory materiałów, bez tekstur).

blender -b 9.blend --python render_views.py -- <folder>   ->  <folder>/widok_1.png ... widok_6.png
"""
import bpy, sys, math
from mathutils import Vector

out = sys.argv[sys.argv.index("--") + 1]
sc = bpy.context.scene
for lc in bpy.context.view_layer.layer_collection.children:
    lc.exclude = False
bed = [o for o in bpy.data.collections["Lozko"].all_objects if o.type == "MESH"]
for o in sc.objects:
    o.hide_render = True

sc.render.engine = "BLENDER_WORKBENCH"
sh = sc.display.shading
sh.light = "STUDIO"
sh.color_type = "MATERIAL"
sh.show_cavity = True
sh.cavity_type = "BOTH"
sh.show_shadows = True
sh.shadow_intensity = 0.35
sh.show_object_outline = True
sc.display.light_direction = (0.45, -0.35, 0.82)
sc.render.film_transparent = True
sc.render.resolution_x, sc.render.resolution_y = 1800, 1050

cam = bpy.data.objects.new("CamWidoki", bpy.data.cameras.new("CamWidoki"))
sc.collection.objects.link(cam)
cam.data.lens = 40
sc.camera = cam

home = {o.name: o.location.copy() for o in bed}


def pull(prefix, dx):
    """Wysuń platformę (płyta, kółka, skrzynki) w bok o dx [m]."""
    for o in bed:
        if o.name.startswith((f"Platforma_{prefix}", f"Kolka_{prefix}", f"SAMLA_{prefix}")):
            o.location.x = home[o.name].x + dx


# (plik, kierunek od łóżka do oka, co ukryć, wysunięcia platform)
VIEWS = [
    (1, (1.0, -1.35, 0.55), (), ()),
    (2, (-1.5, -0.45, 0.32), (), (("nogi", -0.95),)),
    (3, (0.85, -1.1, 1.7), ("Materac",), ()),
    (4, (-0.95, -1.25, 1.15), ("Materac", "Listwa"), ()),
    (5, (1.3, -0.95, 0.2), ("Materac",), (("nogi", 0.95),)),
    (6, (-0.9, 1.45, 0.55), ("Materac",), ()),
]
for n, d, hide, pulls in VIEWS:
    for o in bed:
        o.location = home[o.name]
    for prefix, dx in pulls:
        pull(prefix, dx)
    vis = [o for o in bed if not o.name.startswith(hide)] if hide else list(bed)
    for o in bed:
        o.hide_render = o not in vis
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in vis for c in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    center, radius = (lo + hi) / 2, (hi - lo).length / 2
    fov = 2 * math.atan(cam.data.sensor_width / 2 / cam.data.lens) * sc.render.resolution_y / sc.render.resolution_x
    dirv = Vector(d).normalized()
    cam.location = center + dirv * radius / math.sin(fov / 2) * 0.8
    cam.rotation_euler = (-dirv).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = f"{out}/widok_{n}.png"
    bpy.ops.render.render(write_still=True)
    print("OK", n)
