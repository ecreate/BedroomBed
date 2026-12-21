"""Sypialnia ze zdjęć docs/room, zbudowana wokół łóżka z build_bed.py (Blender 5.3).

Uruchomienie (po build_bed.py, w tej samej scenie):
    exec(open(r"D:\\Projects\\BedroomBed\\scripts\\build_room.py", encoding="utf-8").read())

Skrypt czyści i odbudowuje tylko kolekcję "Sypialnia". Łóżko zostaje tam, gdzie jest
(środek w 0,0, wezgłowie w +Y); pokój ustawia się wokół niego.

Układ pokoju (patrząc od łóżka na ścianę przy wezgłowiu):
- lewa ściana: potrójne okno z roletami dzień-noc, parapet, grzejnik; w rogu przy
  wezgłowiu atlas do ćwiczeń na macie,
- ściana przy wezgłowiu: pusta; w prawym rogu komin, front równo z szafą; w rogu między
  ścianą a kominem narożna półka zygzak (ćwiartki koła, panele na przemian na obu ścianach),
- prawa ściana: szafa z 3 modułów (100 + 50 + 100 cm, 5 drzwi), dalej drzwi na korytarz,
- ściana w nogach: komoda z 3 części po 4 szuflady,
- zabudowa przy suficie wzdłuż ściany z oknem i ściany z komodą, z listwą LED na
  wewnętrznej krawędzi; liniowa lampa LED w suficie nad nogami łóżka.

WSZYSTKIE WYMIARY SĄ SZACOWANE ZE ZDJĘĆ (miarą był stary materac 180x200); po zmierzeniu
pokoju wystarczy poprawić parametry poniżej.

Współrzędne w parametrach: u = od ściany z oknem w stronę szafy, v = od ściany przy
wezgłowiu w stronę komody, z = od podłogi; wszystko w mm.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

# ---------------------------------------------------------------- parametry
ROOM_W = 4100           # ściana z oknem -> ściana z szafą
ROOM_L = 3950           # ściana przy wezgłowiu -> ściana z komodą
ROOM_H = 2600
BED_U = 2070            # oś łóżka od ściany z oknem (oś starego materaca 180, minus 10 cm)
HEAD_Y = 1095           # wezgłowie łóżka (OL/2 z build_bed.py) dotyka ściany

WIN_V = (600, 3000)     # okno: zakres wzdłuż ściany
WIN_Z = (900, 2300)
WIN_DEPTH = 250         # głębokość wnęki okiennej
BLIND_BOTTOM = 1150     # dół rolet (opuszczone prawie do końca)
RAD_V, RAD_Z = (1500, 2900), (150, 750)

DOOR_V = (2950, 3750)   # drzwi na korytarz w ścianie z szafą (za szafą i filarkiem z włącznikiem)
DOOR_H = 2050
WALL_T = 200

SOFFIT_W, SOFFIT_DROP = 500, 150   # zabudowa przy suficie: szerokość, obniżenie
LED_CEIL_V = 2500                  # liniowa lampa w suficie (biegnie w poprzek pokoju)

WARD_MODULES = (1000, 500, 1000)   # szafa od wezgłowia: moduły 2-, 1- i 2-drzwiowy
WARD_START = 250        # głębokość komina w rogu; szafa stoi we wnęce za nim, front równo z kominem
WARD_V = (WARD_START, WARD_START + sum(WARD_MODULES))
WARD_D, WARD_H = 600, 2360
DRESSER_U = (550, 2150)            # komoda przy ścianie w nogach (3 części)
DRESSER_PARTS, DRESSER_ROWS = 3, 4
DRESSER_D, DRESSER_H = 480, 780
ATLAS_U = 600           # oś atlasu od ściany z oknem
SHELF_R = 220           # narożna półka zygzak: promień półek (ćwiartka koła)
SHELF_PANEL = 200       # szerokość paneli na ścianach
SHELF_Z = (150, 2250)   # od dołu najniższego panelu do góry najwyższego
SHELF_LEVELS = 10       # liczba paneli (półek jest o jedną mniej)

MM = 0.001


def P(u, v, z):
    """Współrzędne pokoju (mm) -> Blender (m)."""
    return Vector(((u - BED_U) * MM, (HEAD_Y - v) * MM, z * MM))


def D(du, dv, dz):
    """Kierunek w pokoju -> kierunek w Blenderze."""
    return Vector((du, -dv, dz))


# ---------------------------------------------------------------- pomocnicze
def collection(name):
    col = bpy.data.collections.get(name)
    if col:
        for ob in list(col.all_objects):
            bpy.data.objects.remove(ob, do_unlink=True)
    else:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col


def material(name, color, rough=0.6, metal=0.0, emit=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*color, 1.0)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*color, 1.0)
        b.inputs["Emission Strength"].default_value = emit
    m.diffuse_color = (*color, 1.0)
    m.use_backface_culling = True       # ściany widać tylko od środka (widok "domku")
    return m


def uv_box(bm):
    """UV w metrach, rzut na płaszczyznę najbliższą ścianie (do tekstur powtarzalnych)."""
    bm.normal_update()
    uvl = bm.loops.layers.uv.verify()
    for f in bm.faces:
        ax = max(range(3), key=lambda i: abs(f.normal[i]))
        a, b = {0: (1, 2), 1: (0, 2), 2: (0, 1)}[ax]
        for lp in f.loops:
            lp[uvl].uv = (lp.vert.co[a], lp.vert.co[b])


def finish(name, bm, mat, parent, label=None):
    uv_box(bm)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    me.materials.append(mat)
    col.objects.link(ob)
    ob.parent = parent
    if label:
        ob["opis"] = label
    return ob


def box_into(bm, u0, u1, v0, v1, z0, z1):
    size = Vector(((u1 - u0) * MM, (v1 - v0) * MM, (z1 - z0) * MM))
    m = Matrix.Translation(P((u0 + u1) / 2, (v0 + v1) / 2, (z0 + z1) / 2)) @ \
        Matrix.Diagonal((*size, 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m)


def cyl_into(bm, p0, p1, r, seg=16):
    a, b = P(*p0), P(*p1)
    d = b - a
    rot = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r * MM, radius2=r * MM,
                          depth=d.length, matrix=Matrix.Translation((a + b) / 2) @ rot)


def boxes(name, items, mat, parent, label=None):
    bm = bmesh.new()
    for it in items:
        box_into(bm, *it)
    return finish(name, bm, mat, parent, label)


def box(name, u0, u1, v0, v1, z0, z1, mat, parent, label=None):
    return boxes(name, [(u0, u1, v0, v1, z0, z1)], mat, parent, label)


def quads(name, faces, mat, parent):
    """Płaskie ściany jednostronne; faces = [(4 punkty u,v,z), normalna w pokoju]."""
    bm = bmesh.new()
    for pts, n in faces:
        f = bm.faces.new([bm.verts.new(P(*p)) for p in pts])
        f.normal_update()
        if f.normal.dot(D(*n)) < 0:
            f.normal_flip()
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    return finish(name, bm, mat, parent)


def wall_faces(fixed, axis, length, normal, holes, height=ROOM_H):
    """Ściana z otworami; holes = [(a0, a1, z0, z1, głębokość wnęki)]."""
    def pt(a, z):
        return (fixed, a, z) if axis == "v" else (a, fixed, z)
    cuts = sorted({0, length, *[h[0] for h in holes], *[h[1] for h in holes]})
    faces = []
    for a0, a1 in zip(cuts, cuts[1:]):
        h = next((h for h in holes if h[0] <= a0 and a1 <= h[1]), None)
        for z0, z1 in ([(0, height)] if not h else [(0, h[2]), (h[3], height)]):
            if z1 - z0 > 0.5:
                faces.append(([pt(a0, z0), pt(a1, z0), pt(a1, z1), pt(a0, z1)], normal))
    along = (0, 1, 0) if axis == "v" else (1, 0, 0)
    for a0, a1, z0, z1, d in holes:
        def q(p, d=d):
            return (p[0] - normal[0] * d, p[1] - normal[1] * d, p[2])
        if z0 > 0:
            faces.append(([pt(a0, z0), pt(a1, z0), q(pt(a1, z0)), q(pt(a0, z0))], (0, 0, 1)))
        faces.append(([pt(a0, z1), pt(a1, z1), q(pt(a1, z1)), q(pt(a0, z1))], (0, 0, -1)))
        faces.append(([pt(a0, z0), pt(a0, z1), q(pt(a0, z1)), q(pt(a0, z0))], along))
        faces.append(([pt(a1, z0), pt(a1, z1), q(pt(a1, z1)), q(pt(a1, z0))],
                      tuple(-c for c in along)))
    return faces


def lamp(name, u0, u1, v0, v1, z, power, parent):
    """Światło powierzchniowe świecące w dół (w stronie www: RectAreaLight)."""
    e = bpy.data.objects.new(name, None)
    e.empty_display_type = "PLAIN_AXES"
    e.empty_display_size = 0.1
    col.objects.link(e)
    e.location = P((u0 + u1) / 2, (v0 + v1) / 2, z)
    e.parent = parent
    e["sw_w"] = (u1 - u0) * MM          # wymiar wzdłuż X
    e["sw_h"] = (v1 - v0) * MM          # wymiar wzdłuż Y Blendera
    e["sw_moc"] = power
    return e


# ------------------------------------------------------------------- budowa
col = collection("Sypialnia")
root = bpy.data.objects.new("Sypialnia_pokoj", None)
col.objects.link(root)

wall_m = material("Sciana_biala", (0.86, 0.86, 0.85), rough=0.9)
ceil_m = material("Sufit", (0.9, 0.9, 0.89), rough=0.9)
floor_m = material("Podloga_plytki", (0.42, 0.29, 0.19), rough=0.6)
white_m = material("Bialy_polysk", (0.9, 0.9, 0.9), rough=0.35)
frame_m = material("Okno_rama", (0.92, 0.92, 0.92), rough=0.4)
glass_m = material("Szyba_noc", (0.02, 0.03, 0.05), rough=0.05)
blind_m = material("Roleta_dzien_noc", (0.36, 0.27, 0.2), rough=0.8)
led_m = material("LED", (1.0, 0.97, 0.9), rough=0.5, emit=6.0)
ward_m = material("Orzech_szafa", (0.25, 0.16, 0.1), rough=0.5)
dress_m = material("Orzech_komoda", (0.25, 0.16, 0.1), rough=0.5)
dark_m = material("Czarnobraz", (0.08, 0.06, 0.05), rough=0.5)
black_m = material("Czarny_mat", (0.03, 0.03, 0.03), rough=0.5)
steel_m = material("Atlas_stal", (0.04, 0.04, 0.045), rough=0.4, metal=0.6)
red_m = material("Atlas_czerwony", (0.45, 0.04, 0.03), rough=0.55)
seat_m = material("Atlas_siedzisko", (0.06, 0.05, 0.05), rough=0.6)
chrome_m = material("Atlas_chrom", (0.75, 0.75, 0.75), rough=0.2, metal=1.0)
mat_m = material("Mata", (0.12, 0.12, 0.12), rough=0.9)
hall_m = material("Korytarz_sciana", (0.8, 0.79, 0.77), rough=0.9)
door_m = material("Drzwi_biale", (0.88, 0.88, 0.87), rough=0.4)

W, L, H = ROOM_W, ROOM_L, ROOM_H

# Podłoga, sufit, ściany (jednostronne: z zewnątrz pokój jest otwarty jak domek dla lalek)
quads("Podloga", [([(0, 0, 0), (W, 0, 0), (W, L, 0), (0, L, 0)], (0, 0, 1)),
                  ([(W, DOOR_V[0], 0), (W + WALL_T, DOOR_V[0], 0),
                    (W + WALL_T, DOOR_V[1], 0), (W, DOOR_V[1], 0)], (0, 0, 1))],
      floor_m, root)
quads("Sufit", [([(0, 0, H), (W, 0, H), (W, L, H), (0, L, H)], (0, 0, -1))], ceil_m, root)
win_hole = [(WIN_V[0], WIN_V[1], WIN_Z[0], WIN_Z[1], WIN_DEPTH)]
door_hole = [(DOOR_V[0], DOOR_V[1], 0, DOOR_H, WALL_T)]
quads("Sciana_okno", wall_faces(0, "v", L, (1, 0, 0), win_hole), wall_m, root)
quads("Sciana_wezglowie", wall_faces(0, "u", W, (0, 1, 0), []), wall_m, root)
quads("Sciana_szafa", wall_faces(W, "v", L, (-1, 0, 0), door_hole), wall_m, root)
quads("Sciana_komoda", wall_faces(L, "u", W, (0, -1, 0), []), wall_m, root)

# Korytarz za drzwiami (krótki fragment, żeby otwór nie prowadził w pustkę)
hu0, hu1, hv0, hv1 = W + WALL_T, W + WALL_T + 1600, DOOR_V[0] - 300, DOOR_V[1] + 400
quads("Korytarz", [
    ([(hu0, hv0, 0), (hu1, hv0, 0), (hu1, hv1, 0), (hu0, hv1, 0)], (0, 0, 1)),
    ([(hu0, hv0, H), (hu1, hv0, H), (hu1, hv1, H), (hu0, hv1, H)], (0, 0, -1)),
    ([(hu0, hv0, 0), (hu1, hv0, 0), (hu1, hv0, H), (hu0, hv0, H)], (0, 1, 0)),
    ([(hu0, hv1, 0), (hu1, hv1, 0), (hu1, hv1, H), (hu0, hv1, H)], (0, -1, 0)),
    ([(hu1, hv0, 0), (hu1, hv1, 0), (hu1, hv1, H), (hu1, hv0, H)], (-1, 0, 0)),
    ([(hu0, hv0, DOOR_H), (hu0, DOOR_V[0], DOOR_H), (hu0, DOOR_V[0], 0), (hu0, hv0, 0)],
     (1, 0, 0)),
    ([(hu0, DOOR_V[1], 0), (hu0, hv1, 0), (hu0, hv1, H), (hu0, DOOR_V[1], H)], (1, 0, 0)),
    ([(hu0, hv0, DOOR_H), (hu0, hv1, DOOR_H), (hu0, hv1, H), (hu0, hv0, H)], (1, 0, 0)),
], hall_m, root)
box("Drzwi_skrzydlo", hu0 + 50, hu0 + 850, hv1 - 40, hv1, 0, 2000, door_m, root)
boxes("Drzwi_oscieznica", [
    (W - 15, W, DOOR_V[0] - 70, DOOR_V[0], 0, DOOR_H + 70),
    (W - 15, W, DOOR_V[1], DOOR_V[1] + 70, 0, DOOR_H + 70),
    (W - 15, W, DOOR_V[0], DOOR_V[1], DOOR_H, DOOR_H + 70)], white_m, root)
box("Wlacznik_swiatla", W - 12, W, DOOR_V[0] - 190, DOOR_V[0] - 110, 1050, 1130, white_m, root)

# Listwy przypodłogowe
boxes("Listwy_przypodlogowe", [
    (0, 12, 0, L, 0, 60), (0, W - WARD_D, 0, 12, 0, 60), (W - WARD_D - 12, W - WARD_D, 0, WARD_V[0], 0, 60), (0, W, L - 12, L, 0, 60),
    (W - 12, W, WARD_V[1], DOOR_V[0] - 70, 0, 60), (W - 12, W, DOOR_V[1] + 70, L, 0, 60)],
    white_m, root)

# Okno: rama, 3 skrzydła, szyby, rolety dzień-noc, parapet, grzejnik
g_win = bpy.data.objects.new("Okno", None)
col.objects.link(g_win)
g_win.parent = root
fu0, fu1 = -170, -100                       # rama w głębi wnęki
v0, v1 = WIN_V
z0, z1 = WIN_Z
fr = 60
inner = (v1 - v0 - 2 * fr - 2 * fr) / 3
sashes = []
a = v0 + fr
for i in range(3):
    sashes.append((a, a + inner))
    a += inner + fr
frame = [(fu0, fu1, v0, v0 + fr, z0, z1), (fu0, fu1, v1 - fr, v1, z0, z1),
         (fu0, fu1, v0, v1, z0, z0 + fr), (fu0, fu1, v0, v1, z1 - fr, z1)]
frame += [(fu0, fu1, s1, s1 + fr, z0, z1) for (_, s1) in sashes[:2]]
for s0, s1 in sashes:                       # ramki skrzydeł
    frame += [(fu0 + 10, fu1, s0, s0 + 45, z0 + fr, z1 - fr),
              (fu0 + 10, fu1, s1 - 45, s1, z0 + fr, z1 - fr),
              (fu0 + 10, fu1, s0, s1, z0 + fr, z0 + fr + 45),
              (fu0 + 10, fu1, s0, s1, z1 - fr - 45, z1 - fr)]
boxes("Okno_rama", frame, frame_m, g_win)
boxes("Okno_szyby", [(fu0 + 20, fu0 + 30, s0, s1, z0, z1) for s0, s1 in sashes], glass_m, g_win)
boxes("Okno_klamki", [(fu1, fu1 + 30, s0 + 15, s0 + 35, 1500, 1640) for s0, _ in sashes[1:]],
      white_m, g_win)
boxes("Rolety", [(fu1 + 30, fu1 + 35, s0 + 20, s1 - 20, BLIND_BOTTOM, z1 - fr - 60)
                 for s0, s1 in sashes], blind_m, g_win)
boxes("Rolety_kasety", [(fu1 + 25, fu1 + 75, s0 + 10, s1 - 10, z1 - fr - 70, z1 - fr)
                        for s0, s1 in sashes], frame_m, g_win)
box("Parapet", fu1 - 20, 150, v0 - 100, v1 + 100, z0 - 30, z0, white_m, g_win)
fins = [(40, 140, RAD_V[0], RAD_V[1], RAD_Z[0], RAD_Z[0] + 40),
        (40, 140, RAD_V[0], RAD_V[1], RAD_Z[1] - 40, RAD_Z[1])]
fins += [(40, 140, vv, vv + 18, RAD_Z[0], RAD_Z[1]) for vv in range(RAD_V[0], RAD_V[1] - 17, 33)]
boxes("Grzejnik", fins, white_m, g_win)

# Zabudowa przy suficie z LED
g_soff = bpy.data.objects.new("Zabudowa_sufit", None)
col.objects.link(g_soff)
g_soff.parent = root
zs = H - SOFFIT_DROP
boxes("Zabudowa", [(0, SOFFIT_W, 0, L, zs, H), (SOFFIT_W, W, L - SOFFIT_W, L, zs, H)],
      ceil_m, g_soff)
boxes("LED_zabudowa", [(SOFFIT_W - 5, SOFFIT_W + 15, 0, L - SOFFIT_W + 15, zs - 8, zs),
                       (SOFFIT_W - 5, W, L - SOFFIT_W - 15, L - SOFFIT_W + 5, zs - 8, zs)],
      led_m, g_soff)
box("LED_sufit", SOFFIT_W, W - WARD_D,LED_CEIL_V - 15, LED_CEIL_V + 15, H - 4, H,
    led_m, g_soff)
lamp("Swiatlo_zabudowa_okno", SOFFIT_W - 20, SOFFIT_W + 30, 0, L - SOFFIT_W, zs - 10, 1.0,
     g_soff)
lamp("Swiatlo_zabudowa_komoda", SOFFIT_W, W, L - SOFFIT_W - 30, L - SOFFIT_W + 20, zs - 10,
     1.0, g_soff)
lamp("Swiatlo_sciana_okno", 30, 130, 0, L, zs - 10, 0.6, g_soff)
lamp("Swiatlo_sciana_komoda", SOFFIT_W, W, L - 130, L - 30, zs - 10, 0.6, g_soff)
lamp("Swiatlo_sufit", SOFFIT_W, W - WARD_D, LED_CEIL_V - 40, LED_CEIL_V + 40, H - 10, 1.4,
     g_soff)

# Komin w rogu ściany przy wezgłowiu: szafa stoi we wnęce między nim a ścianą, front równo z kominem
box("Komin", W - WARD_D, W, 0, WARD_START, 0, H, wall_m, root,
    label=f"komin {WARD_D} x {WARD_START} mm, szafa we wnęce za nim")

# Szafa z modułów 100 + 50 + 100 cm (drzwi po 50 cm), długie czarne uchwyty jak na zdjęciu:
# w module 2-drzwiowym jeden uchwyt przy środkowej szczelinie, w 1-drzwiowym przy krawędzi
g_ward = bpy.data.objects.new("Szafa", None)
col.objects.link(g_ward)
g_ward.parent = root
wu = W - WARD_D
v = WARD_V[0]
doors, handles = [], []
for k, mw in enumerate(WARD_MODULES):
    box(f"Szafa_modul_{k + 1}", wu + 20, W, v, v + mw, 0, WARD_H, ward_m, g_ward,
        f"moduł szafy {mw}x{WARD_D}x{WARD_H} ({mw // 500}-drzwiowy)")
    n = max(1, round(mw / 500))
    for i in range(n):
        doors.append((wu, wu + 20, v + i * mw / n + 2, v + (i + 1) * mw / n - 2, 8, WARD_H - 3))
    hv = v + mw / 2 + 25 if n == 2 and k == 0 else (v + mw / 2 - 45 if n == 2 else v + mw - 45)
    handles.append((wu - 22, wu, hv, hv + 20, 850, 1650))
    v += mw
boxes("Szafa_drzwi", doors, ward_m, g_ward)
boxes("Szafa_uchwyty", handles, black_m, g_ward)

# Narożna półka zygzak w rogu między ścianą przy wezgłowiu a bokiem komina: pionowe panele na
# przemian na jednej i drugiej ścianie (najwyższy na ścianie przy wezgłowiu), między nimi
# półki w kształcie ćwiartki koła z czarnymi kołkami mocującymi na panelach
def prism_into(bm, pts, z0, z1):
    lo = [bm.verts.new(P(u, v, z0)) for u, v in pts]
    hi = [bm.verts.new(P(u, v, z1)) for u, v in pts]
    bm.faces.new(lo)
    bm.faces.new(hi)
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))


g_sh = bpy.data.objects.new("Polka_narozna", None)
col.objects.link(g_sh)
g_sh.parent = root
bm = bmesh.new()
sx = W - WARD_D                                  # róg: ściana przy wezgłowiu / bok komina
step = (SHELF_Z[1] - SHELF_Z[0]) / SHELF_LEVELS
arc = [(sx - SHELF_R * math.cos(a), SHELF_R * math.sin(a))
       for a in (math.pi / 2 * i / 12 for i in range(13))]
pegs = []
for i in range(SHELF_LEVELS):
    z1 = SHELF_Z[1] - i * step
    z0 = z1 - step
    zm = (z0 + z1) / 2
    if i % 2 == 0:                                   # panel na ścianie przy wezgłowiu
        box_into(bm, sx - SHELF_PANEL, sx, 0, 15, z0, z1)
        pegs.append(((sx - SHELF_PANEL / 2, 15, zm), (sx - SHELF_PANEL / 2, 27, zm)))
    else:                                            # panel na ścianie z szafą
        box_into(bm, sx - 15, sx, 0, SHELF_PANEL, z0, z1)
        pegs.append(((sx - 15, SHELF_PANEL / 2, zm), (sx - 27, SHELF_PANEL / 2, zm)))
    if i < SHELF_LEVELS - 1:                         # półka pod panelem
        prism_into(bm, [(sx, 0)] + arc, z0 - 15, z0)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
finish("Polka_zygzak", bm, black_m, g_sh,
       f"narożna półka zygzak: {SHELF_LEVELS - 1} półek, wys. {SHELF_Z[1] - SHELF_Z[0]} mm")
bm = bmesh.new()
for p0, p1 in pegs:
    cyl_into(bm, p0, p1, 9, 12)
finish("Polka_kolki", bm, black_m, g_sh)

# Komoda z 3 części stojących obok siebie, każda z 4 szufladami
g_dr = bpy.data.objects.new("Komoda", None)
col.objects.link(g_dr)
g_dr.parent = root
du0, du1 = DRESSER_U
dv = L - DRESSER_D
pw = (du1 - du0) / DRESSER_PARTS
rh = (DRESSER_H - 20 - 40) / DRESSER_ROWS
for k in range(DRESSER_PARTS):
    a, b = du0 + k * pw + 1, du0 + (k + 1) * pw - 1
    box(f"Komoda_czesc_{k + 1}", a, b, dv, L - 10, 0, DRESSER_H - 20, dress_m, g_dr,
        f"część komody {pw:.0f}x{DRESSER_D}x{DRESSER_H} (wymiar szacowany)")
    box(f"Komoda_blat_{k + 1}", a, b, dv - 20, L - 10, DRESSER_H - 20, DRESSER_H, dress_m, g_dr)
    boxes(f"Komoda_szuflady_{k + 1}",
          [(a + 3, b - 3, dv - 20, dv, 40 + r * rh + 2, 40 + (r + 1) * rh - 2)
           for r in range(DRESSER_ROWS)], dress_m, g_dr)

# Atlas do ćwiczeń (uproszczony): wieża z obciążeniem przy ścianie, belka górna z wyciągiem,
# siedzisko, oparcie, ramiona do wyciskania z czerwonymi wałkami, wyprost nóg
g_at = bpy.data.objects.new("Atlas", None)
col.objects.link(g_at)
g_at.parent = root
c = ATLAS_U
box("Atlas_mata", c - 520, c + 530, 150, 1950, 0, 6, mat_m, g_at, "mata pod atlas")
frame = [
    (c - 30, c + 30, 180, 1850, 6, 66),            # płoza wzdłuż
    (c - 350, c + 350, 180, 260, 6, 66),           # stopa tylna
    (c - 200, c + 200, 1770, 1850, 6, 66),         # stopa przednia
    (c - 190, c - 130, 190, 270, 66, 2050),        # wieża: słupek lewy
    (c + 130, c + 190, 190, 270, 66, 2050),        # wieża: słupek prawy
    (c - 190, c + 190, 190, 270, 2000, 2060),      # wieża: góra
    (c - 30, c + 30, 190, 1300, 2000, 2060),       # belka górna wyciągu
    (c - 30, c + 30, 340, 400, 66, 1480),          # kolumna oparcia
    (c - 60, c + 60, 330, 430, 1400, 1490),        # przegub ramion
    (c - 380, c + 380, 370, 430, 1420, 1470),      # ramiona w poprzek
    (c - 410, c - 350, 370, 700, 1380, 1470),      # ramię lewe do przodu
    (c + 350, c + 410, 370, 700, 1380, 1470),      # ramię prawe do przodu
    (c - 30, c + 30, 760, 820, 66, 430),           # kolumna siedziska
    (c - 30, c + 30, 820, 1250, 380, 440),         # rama wyprostu nóg
    (c - 30, c + 30, 1190, 1250, 66, 440),
]
boxes("Atlas_rama", frame, steel_m, g_at, "atlas do ćwiczeń (uproszczony)")
boxes("Atlas_obciazenie", [(c - 110, c + 110, 200, 260, 70 + i * 40, 70 + i * 40 + 34)
                           for i in range(14)], black_m, g_at)
bm = bmesh.new()
for x in (c - 80, c + 80):                         # prowadnice obciążenia
    cyl_into(bm, (x, 230, 66), (x, 230, 2000), 9, 10)
cyl_into(bm, (c - 450, 1300, 1700), (c + 450, 1300, 1700), 14)   # drążek wyciągu
cyl_into(bm, (c, 1300, 1720), (c, 1300, 2000), 3, 6)             # linka
cyl_into(bm, (c, 1270, 1990), (c, 1330, 1990), 45)               # kółko na belce
cyl_into(bm, (c - 260, 1220, 410), (c + 260, 1220, 410), 12)     # oś wałków górnych
cyl_into(bm, (c - 260, 1220, 180), (c + 260, 1220, 180), 12)     # oś wałków dolnych
finish("Atlas_chrom", bm, chrome_m, g_at)
bm = bmesh.new()
for x in (c - 380, c + 380):                       # pionowe wałki ramion
    cyl_into(bm, (x, 680, 950), (x, 680, 1320), 45)
for z in (410, 180):                               # wałki wyprostu nóg
    for x0, x1 in ((c - 250, c - 50), (c + 50, c + 250)):
        cyl_into(bm, (x0, 1220, z), (x1, 1220, z), 45)
box_into(bm, c - 130, c + 130, 400, 470, 620, 1280)              # oparcie
finish("Atlas_czerwone", bm, red_m, g_at)
box("Atlas_siedzisko", c - 160, c + 160, 640, 960, 430, 510, seat_m, g_at)

# Pies: kremowy szpic miniaturowy siedzący na materacu (stylizowany, z elipsoid).
# Osobna kolekcja "Pies"; położenie w układzie łóżka (mm), patrzy w stronę nóg łóżka i drzwi.
DOG_XY = (300, -450)    # na materacu: w prawo od osi, w stronę nóg
DOG_Z = 688             # góra materaca
DOG_YAW = 205           # stopnie; 180 = przodem do nóg łóżka

dcol = bpy.data.collections.get("Pies")
if dcol:
    for ob in list(dcol.all_objects):
        bpy.data.objects.remove(ob, do_unlink=True)
else:
    dcol = bpy.data.collections.new("Pies")
    bpy.context.scene.collection.children.link(dcol)
fur_m = material("Siersc_kremowa", (0.9, 0.8, 0.64), rough=0.95)
fur2_m = material("Siersc_jasna", (0.96, 0.92, 0.84), rough=0.95)
nose_m = material("Pies_nos_oczy", (0.02, 0.02, 0.02), rough=0.25)
dog_m = (Matrix.Translation((DOG_XY[0] * MM, DOG_XY[1] * MM, DOG_Z * MM))
         @ Matrix.Rotation(math.radians(DOG_YAW), 4, "Z"))


def dog_part(name, items, mat):
    """items: (środek x,y,z, promienie rx,ry,rz) w mm, układ psa: x w prawo, y do przodu."""
    bm = bmesh.new()
    for cx, cy, cz, rx, ry, rz in items:
        m = dog_m @ Matrix.Translation((cx * MM, cy * MM, cz * MM)) @ \
            Matrix.Diagonal((rx * MM, ry * MM, rz * MM, 1.0))
        bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=14, radius=1.0, matrix=m)
    for f in bm.faces:
        f.smooth = True
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    me.materials.append(mat)
    dcol.objects.link(ob)
    ob.parent = dog_root
    return ob


dog_root = bpy.data.objects.new("Pies", None)
dcol.objects.link(dog_root)
dog_root["opis"] = "szpic miniaturowy, ok. 28 cm wysokości"
dog_part("Pies_tulow", [
    (0, -45, 75, 100, 95, 75),          # zad
    (0, 0, 125, 90, 80, 100),           # tułów
    (0, -105, 150, 50, 55, 80),         # ogon zawinięty na grzbiet
], fur_m)
dog_part("Pies_kryza", [
    (0, 30, 160, 100, 75, 85),          # puszysta kryza na piersi
    (0, 38, 215, 78, 58, 56),           # policzki
    (-64, 20, 85, 32, 50, 40), (64, 20, 85, 32, 50, 40),   # pióra na przednich łapach
], fur2_m)
dog_part("Pies_glowa", [
    (0, 40, 235, 58, 55, 54),           # głowa
    (0, 92, 216, 22, 30, 19),           # pyszczek
    (-30, 22, 285, 16, 12, 30), (30, 22, 285, 16, 12, 30),   # uszy
    (-30, 62, 12, 17, 26, 12), (30, 62, 12, 17, 26, 12),     # przednie łapki
    (-75, 5, 14, 22, 36, 14), (75, 5, 14, 22, 36, 14),       # tylne łapki
    (-30, 52, 60, 15, 15, 55), (30, 52, 60, 15, 15, 55),     # przednie nogi
], fur_m)
dog_part("Pies_nos_oczy", [
    (0, 121, 220, 9, 7, 7),
    (-24, 86, 245, 8, 6, 8), (24, 86, 245, 8, 6, 8),
], nose_m)

print(f"Sypialnia: {W} x {L} x {H} mm (szacunek ze zdjęć); łóżko {BED_U} mm od ściany z oknem, "
      f"przy szafie zostaje {W - WARD_D - BED_U - 795} mm, do komody "
      f"{L - DRESSER_D - 20 - 2190} mm")
try:
    bpy.ops.ed.undo_push(message="Przebudowa sypialni (build_room.py)")
except RuntimeError:
    pass
