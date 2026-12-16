"""Parametryczny model łóżka lewitującego 140x200 (Blender 5.3).

Uruchomienie w Blenderze (lub przez blender-mcp):
    exec(open(r"D:\\Projects\\BedroomBed\\scripts\\build_bed.py", encoding="utf-8").read())

Wszystkie wymiary poniżej w milimetrach. Skrypt usuwa i buduje od nowa
kolekcje "Lozko" i "Pokoj", więc można go uruchamiać wielokrotnie.
Układ: X = szerokość, Y = długość (+Y = wezgłowie / ściana), Z = góra.

Konstrukcja (wersja 2):
- rama zewnętrzna: lite belki drewniane 90x90, łączone na ucios 45°,
- pod spodem spawana rama stalowa z rury 40x60 (stoi 60 w pionie):
  obwód przy wewnętrznych licach drewna, 2 poprzeczki nad nogami, belka środkowa,
- rama drewniana leży na stalowych łapach (blacha 5 mm) przyspawanych do obwodu,
- nogi: 2 trapezy z tej samej rury (40 w płaszczyźnie trapezu, 60 w głąb),
- stelaż z listew 20x30 leży na ramie stalowej, materac wpuszczony w ramę drewnianą,
- 2 platformy na kółkach po 2 skrzynki SAMLA, wysuwane na boki.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

# ---------------------------------------------------------------- parametry
MATTRESS_W, MATTRESS_L, MATTRESS_H = 1400, 2000, 200
FIT = 5                     # luz na materac (łącznie na szerokości i długości)
BEAM = 90                   # lita belka ramy 90x90
MATTRESS_SINK = 40          # o ile rama drewniana wystaje ponad listwy stelaża

SLAT_BOT = 380              # spód listew nad podłogą (28 cm SAMLA + 10 cm platforma)
SLAT_W, SLAT_H = 30, 20     # listwy stelaża (leżą płasko)
SLAT_GAP_MAX = 45           # max odstęp między listwami

TUBE_W, TUBE_H = 40, 60     # rura stalowa 40x60 (szer. x wys.)
TAB_T, TAB_L, TAB_IN = 5, 50, 40   # łapy pod drewno: grubość, długość, wysięg
TABS_LONG, TABS_SHORT = 4, 2       # liczba łap na boku długim / krótkim

FOOT_INSET = 450            # krawędź w nogach łóżka -> oś nogi (trapezu)
HEAD_INSET = 200            # krawędź przy ścianie -> oś nogi
LEG_TOP_W = 1250            # trapez: rozstaw skosów u góry (pod poprzeczką)
LEG_BOT_W = 1000            # trapez: płoza na podłodze (szerzej = stabilniej)

# do rachunku stabilności (wartości ostrożne, czyli raczej lekkie)
WOOD_KG_M3 = 500            # sosna ~500, dąb ~700
STEEL_KG_M = 3.0            # rura 40x60x2 mm
MATTRESS_KG = 20

BOX_D, BOX_W, BOX_H = 560, 390, 280   # IKEA SAMLA 45 l
BOXES_PER_PLATFORM = 2      # skrzynki dłuższym bokiem wzdłuż łóżka
BOX_GAP = 10
PLAT_T = 18                 # płyta platformy
CASTOR_H = 50               # kółka (spód płyty nad podłogą)
PLAT_CENTER_GAP = 25        # od osi łóżka do wewnętrznej krawędzi platformy

LED_INSET = 25              # pasek LED pod ramą, od zewnętrznej krawędzi
EYE = 1600                  # wysokość oczu do analizy widoczności

MM = 0.001

# ------------------------------------------------------------- wartości pochodne
IW, IL = MATTRESS_W + FIT, MATTRESS_L + FIT          # wnętrze ramy drewnianej
OW, OL = IW + 2 * BEAM, IL + 2 * BEAM                # wymiar zewnętrzny
SLAT_TOP = SLAT_BOT + SLAT_H
Z_TOP = SLAT_TOP + MATTRESS_SINK                     # góra ramy drewnianej
Z_WOOD = Z_TOP - BEAM                                # spód ramy drewnianej
Z_TUBE = SLAT_BOT - TUBE_H                           # spód rur stalowych
LEG_H = Z_TUBE                                       # wysokość trapezu
GAP_W = TAB_T - 1                                    # szczelina stal-drewno (łapy)
X_RAIL = IW / 2 - GAP_W - TUBE_W / 2                 # oś boków ramy stalowej
Y_RAIL = IL / 2 - GAP_W - TUBE_W / 2                 # oś czół ramy stalowej
IN_X = 2 * (X_RAIL - TUBE_W / 2)                     # długość rur między bokami
Y_FOOT = -OL / 2 + FOOT_INSET
Y_HEAD = OL / 2 - HEAD_INSET


# ---------------------------------------------------------------- pomocnicze
def collection(name, parent=None):
    col = bpy.data.collections.get(name)
    if col:
        for ob in list(col.all_objects):
            bpy.data.objects.remove(ob, do_unlink=True)
    else:
        col = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(col)
    return col


def set_in(node, names, value):
    for n in names:
        if n in node.inputs:
            node.inputs[n].default_value = value
            return


def material(name, color, rough=0.5, metal=0.0, alpha=1.0, transmission=0.0,
             emission=None, strength=0.0):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    set_in(bsdf, ["Base Color"], (*color, 1.0))
    set_in(bsdf, ["Roughness"], rough)
    set_in(bsdf, ["Metallic"], metal)
    set_in(bsdf, ["Alpha"], alpha)
    set_in(bsdf, ["Transmission Weight", "Transmission"], transmission)
    if emission:
        set_in(bsdf, ["Emission Color", "Emission"], (*emission, 1.0))
        set_in(bsdf, ["Emission Strength"], strength)
    mat.diffuse_color = (*color, alpha)
    return mat


def obj_from_bm(name, bm, mat, col):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.data.materials.append(mat)
    col.objects.link(ob)
    return ob


def box_into(bm, center, size, rot=None):
    """Prostopadłościan; center/size w mm."""
    m = Matrix.Translation(Vector(center) * MM)
    if rot is not None:
        m = m @ rot.to_4x4()
    m = m @ Matrix.Diagonal((size[0] * MM, size[1] * MM, size[2] * MM, 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m)


def box(name, center, size, mat, col):
    bm = bmesh.new()
    box_into(bm, center, size)
    return obj_from_bm(name, bm, mat, col)


def bar_xz_into(bm, p1, p2, inplane, depth, extend=0.0):
    """Rura w płaszczyźnie XZ: `inplane` w płaszczyźnie trapezu, `depth` wzdłuż Y."""
    p1, p2 = Vector(p1), Vector(p2)
    z = (p2 - p1).normalized()
    y = Vector((0, 1, 0))
    x = y.cross(z)
    rot = Matrix((x, y, z)).transposed()
    box_into(bm, (p1 + p2) / 2, (inplane, depth, (p2 - p1).length + extend), rot)
    return (p2 - p1).length


def group(name, col):
    """Pusty obiekt-rodzic: klik w element zaznacza element, rodzic zbiera całą grupę."""
    e = bpy.data.objects.new(name, None)
    e.empty_display_type = "PLAIN_AXES"
    e.empty_display_size = 0.15
    col.objects.link(e)
    return e


def part(name, center, size, mat, col, parent=None, rot=None, label=None):
    """Osobny element (własny obiekt, środek w środku elementu); wymiary w mm."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal(
        (size[0] * MM, size[1] * MM, size[2] * MM, 1.0)))
    ob = obj_from_bm(name, bm, mat, col)
    ob.parent = parent
    m = Matrix.Translation(Vector(center) * MM)
    if rot is not None:
        m = m @ rot.to_4x4()
    ob.matrix_world = m
    ob["wymiar_mm"] = label or " x ".join(f"{v:.0f}" for v in size)
    return ob


def bar_part(name, p1, p2, inplane, depth, mat, col, parent, extend=0.0):
    """Rura w płaszczyźnie XZ jako osobny element; zwraca długość osiową (mm)."""
    p1, p2 = Vector(p1), Vector(p2)
    z = (p2 - p1).normalized()
    y = Vector((0, 1, 0))
    rot = Matrix((y.cross(z), y, z)).transposed()
    length = (p2 - p1).length
    part(name, (p1 + p2) / 2, (inplane, depth, length + extend), mat, col, parent, rot,
         label=f"{inplane:.0f}x{depth:.0f}, dł. ok. {length + extend:.0f}")
    return length


def frame_beam(name, axis, sign, mat, col):
    """Lita belka 90x90, końce cięte pod 45° (połączenie na ucios)."""
    profile = [(0, 0), (BEAM, 0), (BEAM, BEAM), (0, BEAM)]   # (d od zewn., z)
    half_out = OL / 2 if axis == "Y" else OW / 2
    half_across = OW / 2 if axis == "Y" else OL / 2
    bm = bmesh.new()
    ends = {-1: [], 1: []}
    for d, z in profile:
        a = sign * (half_across - d)
        for e in (-1, 1):
            b = e * (half_out - d)
            x, y = (a, b) if axis == "Y" else (b, a)
            ends[e].append(bm.verts.new((x * MM, y * MM, (Z_WOOD + z) * MM)))
    n = len(profile)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((ends[-1][i], ends[-1][j], ends[1][j], ends[1][i]))
    bm.faces.new(ends[-1])
    bm.faces.new(list(reversed(ends[1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj_from_bm(name, bm, mat, col)


# ------------------------------------------------------------------- budowa
scene = bpy.context.scene
cube = bpy.data.objects.get("Cube")
if cube and cube.type == "MESH" and cube.dimensions.x == 2.0:
    bpy.data.objects.remove(cube, do_unlink=True)

try:
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.length_unit = "MILLIMETERS"
except TypeError:
    pass

bed = collection("Lozko")
room = collection("Pokoj")

oak = material("Dab", (0.50, 0.30, 0.15), rough=0.55)
pine = material("Sosna_stelaz", (0.75, 0.58, 0.38), rough=0.7)
steel = material("Stal_czarna", (0.015, 0.015, 0.015), rough=0.45, metal=0.8)
fabric = material("Materac", (0.88, 0.87, 0.84), rough=0.9)
plywood = material("Sklejka", (0.70, 0.55, 0.38), rough=0.7)
plastic = material("SAMLA", (0.85, 0.90, 0.95), rough=0.15, alpha=0.35,
                   transmission=0.9)
rubber = material("Kolka", (0.05, 0.05, 0.05), rough=0.8)
led = material("LED", (1.0, 0.75, 0.45), emission=(1.0, 0.72, 0.42), strength=40.0)
floor_m = material("Podloga", (0.45, 0.40, 0.35), rough=0.6)
wall_m = material("Sciana", (0.80, 0.78, 0.74), rough=0.9)
try:
    plastic.surface_render_method = "BLENDED"
except (AttributeError, TypeError):
    pass

cut = []   # lista cięć: (materiał, przekrój, długość, ilość, uwagi)

# Każdy element konstrukcji to osobny obiekt (klik = jeden element), podpięty pod
# pusty obiekt-rodzic grupy. Wymiar elementu: Właściwości obiektu > Custom Properties.

# Rama drewniana
g_wood = group("Rama_drewniana", bed)
for nm, axis, sign, length in (("Rama_bok_lewy", "Y", -1, OL), ("Rama_bok_prawy", "Y", 1, OL),
                               ("Rama_nogi", "X", -1, OW), ("Rama_wezglowie", "X", 1, OW)):
    ob = frame_beam(nm, axis, sign, oak, bed)
    ob.parent = g_wood
    ob["wymiar_mm"] = f"{BEAM}x{BEAM}, dł. {length}, końce 45°"
cut += [("drewno", "90x90", OL, 2, "boki, końce 45°"),
        ("drewno", "90x90", OW, 2, "czoła, końce 45°")]

# Rama stalowa (spawana z rury 40x60)
g_steel = group("Rama_stalowa", bed)
zc = Z_TUBE + TUBE_H / 2
side_len = 2 * Y_RAIL + TUBE_W


def tube(name, center, size, length):
    part(name, center, size, steel, bed, g_steel,
         label=f"{TUBE_W}x{TUBE_H}, dł. {length:.0f}")


for s, side in ((-1, "lewy"), (1, "prawy")):
    tube(f"Stal_bok_{side}", (s * X_RAIL, 0, zc), (TUBE_W, side_len, TUBE_H), side_len)
for s, side in ((-1, "nogi"), (1, "wezglowie")):
    tube(f"Stal_czolo_{side}", (0, s * Y_RAIL, zc), (IN_X, TUBE_W, TUBE_H), IN_X)
cut += [("stal", "40x60", side_len, 2, "boki ramy stalowej"),
        ("stal", "40x60", IN_X, 2, "czoła ramy stalowej")]
for y, side in ((Y_FOOT, "nogi"), (Y_HEAD, "wezglowie")):
    tube(f"Stal_poprzeczka_{side}", (0, y, zc), (IN_X, TUBE_W, TUBE_H), IN_X)
cut.append(("stal", "40x60", IN_X, 2, "poprzeczki = góra trapezów nóg"))
# belka środkowa w 3 odcinkach między czołami i poprzeczkami
stops = [-Y_RAIL + TUBE_W / 2, Y_FOOT - TUBE_W / 2, Y_FOOT + TUBE_W / 2,
         Y_HEAD - TUBE_W / 2, Y_HEAD + TUBE_W / 2, Y_RAIL - TUBE_W / 2]
for i, (a, b) in enumerate(zip(stops[0::2], stops[1::2]), start=1):
    tube(f"Stal_srodek_{i}", (0, (a + b) / 2, zc), (TUBE_W, b - a, TUBE_H), b - a)
    cut.append(("stal", "40x60", b - a, 1, f"belka środkowa, odcinek {i}"))
# łapy pod ramę drewnianą
z_tab = Z_WOOD - TAB_T / 2
tab_out = IW / 2 - GAP_W + TAB_IN / 2 + GAP_W / 2
k = 0
for s in (-1, 1):
    for i in range(TABS_LONG):
        k += 1
        y = -IL / 2 + (i + 0.5) * IL / TABS_LONG
        part(f"Lapa_{k:02d}", (s * tab_out, y, z_tab), (TAB_IN + GAP_W, TAB_L, TAB_T),
             steel, bed, g_steel)
    for i in range(TABS_SHORT):
        k += 1
        x = -IW / 2 + (i + 0.5) * IW / TABS_SHORT
        part(f"Lapa_{k:02d}", (x, s * tab_out, z_tab), (TAB_L, TAB_IN + GAP_W, TAB_T),
             steel, bed, g_steel)
cut.append(("stal", f"blacha {TAB_T} mm", TAB_L, k,
            f"łapy {TAB_L}x{TAB_IN + GAP_W}, pod spód drewna (wkręty w górę)"))

# Nogi: trapezy pod poprzeczkami (40 w płaszczyźnie, 60 w głąb);
# górą trapezu jest poprzeczka ramy stalowej, skosy i słupki spawane do jej spodu
leg_cut = {}
for y, nm in ((Y_FOOT, "nogi"), (Y_HEAD, "wezglowie")):
    g_leg = group(f"Noga_stal_{nm}", bed)
    g_leg.parent = g_steel
    zb = TUBE_W / 2
    bt, tp = LEG_BOT_W / 2, LEG_TOP_W / 2
    leg_cut["płoza"] = bar_part(f"Noga_{nm}_ploza", (-bt, y, zb), (bt, y, zb),
                                TUBE_W, TUBE_H, steel, bed, g_leg, extend=TUBE_W)
    for s, side in ((-1, "L"), (1, "P")):
        leg_cut["skos"] = bar_part(f"Noga_{nm}_skos_{side}", (s * bt, y, zb),
                                   (s * tp, y, LEG_H), TUBE_W, TUBE_H, steel, bed,
                                   g_leg, extend=TUBE_W)
        leg_cut["słupek"] = bar_part(f"Noga_{nm}_slupek_{side}", (s * bt / 3, y, TUBE_W),
                                     (s * bt / 3, y, LEG_H), TUBE_W, TUBE_H, steel, bed,
                                     g_leg)
for key, n in (("płoza", 2), ("skos", 4), ("słupek", 4)):
    cut.append(("stal", "40x60", leg_cut[key], n,
                f"trapez: {key} (≈, docięcie na miarę), spaw do poprzeczki"))

# Stelaż (listwy) na ramie stalowej
g_slats = group("Stelaz_listwy", bed)
slat_len = IW - 10
n_slats = math.ceil((IL + SLAT_GAP_MAX) / (SLAT_W + SLAT_GAP_MAX))
gap = (IL - n_slats * SLAT_W) / (n_slats + 1)
for i in range(n_slats):
    y = -IL / 2 + gap + SLAT_W / 2 + i * (SLAT_W + gap)
    part(f"Listwa_{i + 1:02d}", (0, y, SLAT_BOT + SLAT_H / 2),
         (slat_len, SLAT_W, SLAT_H), pine, bed, g_slats)
cut.append(("drewno", f"{SLAT_H}x{SLAT_W}", slat_len, n_slats, "listwy stelaża"))

# Platformy z kółkami + SAMLA (dłuższy bok skrzynki wzdłuż łóżka)
plat_d = BOX_W + 2 * BOX_GAP
plat_l = BOXES_PER_PLATFORM * BOX_D + (BOXES_PER_PLATFORM + 1) * BOX_GAP
y_lo = Y_FOOT + TUBE_H / 2
y_hi = Y_HEAD - TUBE_H / 2
y_plat = (y_lo + y_hi) / 2
for s, nm in ((-1, "lewa"), (1, "prawa")):
    x_plat = s * (PLAT_CENTER_GAP + plat_d / 2)
    box(f"Platforma_{nm}", (x_plat, y_plat, CASTOR_H + PLAT_T / 2),
        (plat_d, plat_l, PLAT_T), plywood, bed)
    bm = bmesh.new()
    for cx in (-1, 1):
        for cy in (-1, 1):
            c = (x_plat + cx * (plat_d / 2 - 40), y_plat + cy * (plat_l / 2 - 40))
            bmesh.ops.create_cone(
                bm, cap_ends=True, segments=16, radius1=CASTOR_H / 2 * MM,
                radius2=CASTOR_H / 2 * MM, depth=20 * MM,
                matrix=Matrix.Translation((c[0] * MM, c[1] * MM, CASTOR_H / 2 * MM))
                @ Matrix.Rotation(math.radians(90), 4, "X"))
    obj_from_bm(f"Kolka_{nm}", bm, rubber, bed)
    for i in range(BOXES_PER_PLATFORM):
        y = y_plat - plat_l / 2 + BOX_GAP + BOX_D / 2 + i * (BOX_D + BOX_GAP)
        ob = box(f"SAMLA_{nm}_{i + 1}", (x_plat, y, CASTOR_H + PLAT_T + BOX_H / 2),
                 (BOX_W, BOX_D, BOX_H), plastic, bed)
        ob.modifiers.new("Bevel", "BEVEL").width = 0.012

# Materac
mat_ob = box("Materac", (0, 0, SLAT_TOP + MATTRESS_H / 2),
             (MATTRESS_W, MATTRESS_L, MATTRESS_H), fabric, bed)
bev = mat_ob.modifiers.new("Bevel", "BEVEL")
bev.width, bev.segments = 0.03, 4

# LED pod ramą drewnianą (obwód)
bm = bmesh.new()
z_led = Z_WOOD - 2
for s in (-1, 1):
    box_into(bm, (s * (OW / 2 - LED_INSET), 0, z_led), (10, OL - 2 * LED_INSET, 4))
    box_into(bm, (0, s * (OL / 2 - LED_INSET), z_led), (OW - 2 * LED_INSET, 10, 4))
obj_from_bm("LED_pasek", bm, led, bed)

# Pokój: podłoga i ściana za wezgłowiem
box("Podloga", (0, 0, -5), (5000, 5000, 10), floor_m, room)
box("Sciana", (0, OL / 2 + 15, 1300), (5000, 30, 2600), wall_m, room)

# Kamera "oczy": 1,6 m nad podłogą, ok. 1,5 m od narożnika w nogach
cam = bpy.data.objects.new("Kamera_oczy", bpy.data.cameras.new("Kamera_oczy"))
room.objects.link(cam)
eye = Vector(((OW / 2 + 1100) * MM, (-OL / 2 - 1100) * MM, EYE * MM))
target = Vector((0, 0, Z_WOOD * MM))
cam.location = eye
cam.rotation_euler = (target - eye).to_track_quat("-Z", "Y").to_euler()
cam.data.lens = 28
scene.camera = cam

# Światło sufitowe (miękkie)
lamp = bpy.data.objects.new("Lampa_sufit", bpy.data.lights.new("Lampa_sufit", "AREA"))
lamp.data.energy, lamp.data.size = 300.0, 1.5
lamp.location = (0.0, -0.8, 2.6)
room.objects.link(lamp)


# ------------------------------------------------------------------ raport
def visible_from(inset, z):
    """Od jakiej odległości (mm od krawędzi ramy) punkt pod łóżkiem staje się widoczny."""
    if z >= Z_WOOD:
        return float("inf")
    return (EYE - Z_WOOD) * inset / (Z_WOOD - z)


plat_inset = OW / 2 - (PLAT_CENTER_GAP + plat_d)
print(f"Wymiar zewnętrzny: {OW} x {OL} mm; rama drewniana {Z_WOOD}-{Z_TOP} mm, "
      f"listwy {SLAT_BOT}-{SLAT_TOP}, góra materaca {SLAT_TOP + MATTRESS_H} mm")
print(f"Rama stalowa {Z_TUBE}-{SLAT_BOT} mm; nogi {LEG_H} mm; "
      f"miejsce na platformę wzdłuż {y_hi - y_lo:.0f} mm (potrzeba {plat_l})")
print(f"Platforma {plat_d} x {plat_l}, cofnięta {plat_inset:.0f} mm od boku; "
      f"góra skrzynki {CASTOR_H + PLAT_T + BOX_H} mm, zapas pod listwami "
      f"{SLAT_BOT - (CASTOR_H + PLAT_T + BOX_H)} mm")
print("Widoczne od odległości [mm od krawędzi]: "
      f"płoza z boku {visible_from((OW - LEG_BOT_W) / 2, TUBE_W):.0f}, "
      f"płoza od nóg {visible_from(FOOT_INSET - TUBE_H / 2, TUBE_W):.0f}, "
      f"platforma z boku {visible_from(plat_inset, CASTOR_H + PLAT_T):.0f}")

# Stabilność: masa łóżka (bez skrzynek, stoją na podłodze) vs ciężar na krawędzi.
wood_m3 = sum(q * L * (int(p.split("x")[0]) * int(p.split("x")[1])) * 1e-9
              for m, p, L, q, _ in cut if m == "drewno")
steel_m = sum(q * L / 1000 for m, p, L, q, _ in cut if m == "stal" and p == "40x60")
W = wood_m3 * WOOD_KG_M3 + steel_m * STEEL_KG_M + MATTRESS_KG
b = LEG_BOT_W / 2                                   # krawędź podparcia w poprzek
y_foot_edge = Y_FOOT - TUBE_H / 2                   # zewnętrzne lico płozy w nogach
tip_side = W * b / (OW / 2 - b)
tip_foot = W * (-y_foot_edge) / (y_foot_edge + OL / 2)
print(f"Masa łóżka ok. {W:.0f} kg (drewno {wood_m3 * WOOD_KG_M3:.0f}, "
      f"stal {steel_m:.1f} m = {steel_m * STEEL_KG_M:.0f}, materac {MATTRESS_KG})")
print(f"Przewróci się przy ciężarze na samej krawędzi: z boku {tip_side:.0f} kg, "
      f"w nogach {tip_foot:.0f} kg")
print("LISTA CIĘĆ:")
for m, prof, length, qty, note in cut:
    print(f"  {m:6} {prof:14} {length:7.0f} mm x {qty:2}  {note}")

# Zapisz stan jako krok cofania: bez tego Ctrl+Z (np. po zaznaczeniu obiektu)
# wraca do stanu sprzed uruchomienia skryptu i przebudowa "znika".
try:
    bpy.ops.ed.undo_push(message="Przebudowa lozka (build_bed.py)")
except RuntimeError as exc:
    print("Uwaga: nie udało się zapisać kroku cofania:", exc)
