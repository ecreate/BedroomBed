import bpy, sys, math, mathutils
out = sys.argv[sys.argv.index("--") + 1]
sc = bpy.context.scene
for o in sc.objects:
    steel = o.type == "MESH" and o.active_material and o.active_material.name == "Stal_czarna"
    o.hide_render = not steel
    if steel:
        m = o.active_material
        n = o.name
        col = (0.85, 0.35, 0.1, 1) if n == "Stal_srodek_2" or n.startswith("Katownik_srodek") else \
              (0.15, 0.35, 0.75, 1) if n.startswith("Katownik_rog") else (0.25, 0.25, 0.27, 1)
        o.color = col
sc.render.engine = "BLENDER_WORKBENCH"
sh = sc.display.shading
sh.light = "STUDIO"; sh.color_type = "OBJECT"; sh.show_cavity = True; sh.show_shadows = False
sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
sc.render.film_transparent = False
sc.world.color = (1, 1, 1) if sc.world else None
cam = bpy.data.objects.new("CamPdf", bpy.data.cameras.new("CamPdf"))
sc.collection.objects.link(cam)
cam.data.lens = 45
target = mathutils.Vector((0, 0, 0.18))
cam.location = mathutils.Vector((2.25, -2.75, 1.75))
cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print("OK", out)
