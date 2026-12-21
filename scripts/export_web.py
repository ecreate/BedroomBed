"""Eksport łóżka i sypialni do web/sypialnia.json (glTF z danymi w środku, dla web/index.html).

Uruchomienie w tle, bez ruszania otwartej sceny:
    blender -b 5.blend --python scripts/export_web.py
Buduje pokój (build_room.py) wokół łóżka zapisanego w pliku i eksportuje kolekcje
"Lozko", "Sypialnia" i "Pies" (także obiekty ukryte, np. materac; strona steruje widocznością).
Serwer stron nie przyjmuje .glb, więc GLB jest przerabiany na glTF w JSON (bufor base64).
"""
import base64
import json
import os
import struct

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "web", "sypialnia.json")
TMP = OUT[:-5] + ".glb"

exec(open(os.path.join(HERE, "build_room.py"), encoding="utf-8").read())

def layer_collections(lc):
    yield lc
    for child in lc.children:
        yield from layer_collections(child)


# kolekcje wyłączone w pliku (odznaczony checkbox) nie dają się zaznaczyć - włącz je
for lc in layer_collections(bpy.context.view_layer.layer_collection):
    if lc.name in ("Lozko", "Sypialnia", "Pies"):
        lc.exclude = False
        lc.hide_viewport = False

bpy.ops.object.select_all(action="DESELECT")
for name in ("Lozko", "Sypialnia", "Pies"):
    # lista z góry: zmiana widoczności w trakcie iteracji po kolekcji gubi obiekty
    for ob in list(bpy.data.collections[name].all_objects):
        ob.hide_set(False)
        ob.hide_viewport = False
        ob.select_set(True)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=TMP, export_format="GLB", use_selection=True,
                          export_extras=True, export_yup=True, export_apply=True,
                          export_cameras=False, export_lights=False)

# GLB = nagłówek 12 B, kawałek JSON, kawałek BIN -> jeden plik JSON z buforem w data: URI
data = open(TMP, "rb").read()
jlen = struct.unpack_from("<I", data, 12)[0]
gltf = json.loads(data[20:20 + jlen])
blen = struct.unpack_from("<I", data, 20 + jlen)[0]
binary = data[28 + jlen:28 + jlen + blen]
gltf["buffers"][0]["uri"] = ("data:application/octet-stream;base64,"
                             + base64.b64encode(binary).decode("ascii"))
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(gltf, f, ensure_ascii=False, separators=(",", ":"))
os.remove(TMP)
print("Zapisano", OUT, os.path.getsize(OUT) // 1024, "KB")
