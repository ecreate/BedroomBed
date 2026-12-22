"""Rendery ramy stalowej z podświetlonym jednym typem elementu (karty elementów w PDF)."""
import bpy, sys, re, mathutils
outdir = sys.argv[sys.argv.index("--") + 1]
GROUPS = {
    "slupek_zew": r"Noga_.*_slupek_zew",
    "slupek_sr": r"Noga_.*_slupek_srodek",
    "ploza": r"Noga_.*_ploza",
    "poprzeczka": r"Stal_poprzeczka_",
    "belka": r"Stal_srodek_2$",
    "odc_nogi": r"Stal_srodek_1$",
    "odc_wezgl": r"Stal_srodek_3$",
    "kat100": r"Katownik_(nogi|wezglowie|rog)_",
    "kat50": r"Katownik_(czolo|srodek)_",
    "blacha": r"Uchwyt_",
}
sc = bpy.context.scene
for lc in bpy.context.view_layer.layer_collection.children:
    lc.exclude = False
steel = [o for o in sc.objects if o.type == "MESH" and o.active_material and o.active_material.name == "Stal_czarna"]
for o in sc.objects:
    o.hide_render = o not in steel
sc.render.engine = "BLENDER_WORKBENCH"
sh = sc.display.shading
sh.light = "STUDIO"; sh.color_type = "OBJECT"; sh.show_cavity = True; sh.show_shadows = False
sc.render.resolution_x, sc.render.resolution_y = 1200, 620
sc.render.film_transparent = True
cam = bpy.data.objects.new("CamPdf", bpy.data.cameras.new("CamPdf"))
sc.collection.objects.link(cam)
cam.data.lens = 45
target = mathutils.Vector((0, 0, 0.18))
cam.location = mathutils.Vector((2.25, -2.75, 1.75))
cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam
for key, pat in GROUPS.items():
    n = 0
    for o in steel:
        hit = re.match(pat, o.name) is not None
        n += hit
        # kontrast także na wydruku czarno-białym: element bardzo ciemny, reszta jasnoszara
        o.color = (0.06, 0.012, 0.0, 1) if hit else (0.55, 0.55, 0.58, 1)
    sc.render.filepath = f"{outdir}/el_{key}.png"
    bpy.ops.render.render(write_still=True)
    print("OK", key, n)
