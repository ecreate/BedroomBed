import bpy, json, sys, mathutils
out = sys.argv[sys.argv.index("--") + 1]
d = []
dg = bpy.context.evaluated_depsgraph_get()
for o in bpy.data.collections["Lozko"].all_objects:
    if o.type != "MESH": continue
    vs = [o.matrix_world @ v.co for v in o.data.vertices]
    d.append({"n": o.name, "m": o.active_material.name if o.active_material else "",
              "lo": [round(min(v[i] for v in vs) * 1000, 1) for i in range(3)],
              "hi": [round(max(v[i] for v in vs) * 1000, 1) for i in range(3)]})
    # kątowniki i wsporniki z wpustami są złożone z kilku prostopadłościanów (po 8 wierzchołków):
    # zapisz każdy osobno, żeby rzut z góry pokazał kształt L, a nie pełny kwadrat obrysu
    # rury nóg cięte pod 45°: zapisz wierzchołki, rzuty z boku rysują wtedy ich prawdziwy obrys
    if o.name.startswith("Noga_"):
        d[-1]["pts"] = [[round(v[i] * 1000, 1) for i in range(3)] for v in vs]
    if o.name.startswith(("Katownik", "Ceownik", "Wspornik")) and len(vs) % 8 == 0 and len(vs) > 8:
        d[-1]["boxes"] = [[[round(min(v[i] for v in vs[k:k + 8]) * 1000, 1) for i in range(3)],
                           [round(max(v[i] for v in vs[k:k + 8]) * 1000, 1) for i in range(3)]]
                          for k in range(0, len(vs), 8)]
json.dump(d, open(out, "w"), ensure_ascii=False)
print("OK", len(d))
