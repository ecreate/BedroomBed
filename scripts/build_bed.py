"""Parametryczny model łóżka lewitującego 140x200 (Blender 5.3), stan jak w 4.blend.

Uruchomienie w Blenderze (lub przez blender-mcp):
    exec(open(r"D:\\Projects\\BedroomBed\\scripts\\build_bed.py", encoding="utf-8").read())

Wszystkie wymiary poniżej w milimetrach. Skrypt usuwa i buduje od nowa
kolekcje "Lozko" i "Pokoj", więc można go uruchamiać wielokrotnie.
Układ: X = szerokość, Y = długość (+Y = wezgłowie / ściana), Z = góra.

Konstrukcja (wersja 6, 4.blend):
- rama zewnętrzna: lite belki drewniane 90x90, łączone na ucios 45°; na czole przy
  wezgłowiu nadstawka 90x90 wysokości HEAD_EXTRA belek, cięcia 90°: pusta (HEAD_HOLLOW) =
  górna belka na 2 słupkach nad końcami boków, otwór szerokości wnętrza ramy za materacem,
- 2 nogi-ramki z rury 40x60 (40 w płaszczyźnie nogi, 60 w głąb): płoza + 3 pionowe
  słupki (końce płozy + środek pod belką środkową), same cięcia pod 90°; osadzone asymetrycznie: 450 mm od krawędzi w nogach,
  320 mm od krawędzi przy ścianie,
- górą nogi jest poprzeczka 40x60 leżąca NA PŁASKO (60 w głąb, 40 wysokości),
  wpuszczona między boki drewna; jej spód jest równo ze spodem drewna,
- na każdym z 4 połączeń poprzeczka/bok drewna: blacha 100x140x5 pod spodem
  (wkręty w górę w drewno, spaw do poprzeczki), a po obu stronach poprzeczki kątowniki
  100x100x4 szer. 40 (spaw do poprzeczki, wkręty poziomo w bok drewna; razem 8),
- w wewnętrznych narożnikach ramy drewnianej kątowniki 100x100x4 (wkręty w oba boki);
  przy wezgłowiu, gdzie poprzeczka stoi 100 mm od czoła, narożnik i kątownik poprzeczki
  są jednym ceownikiem U (spaw do poprzeczki, wkręty w bok i czoło),
- belka środkowa w 3 odcinkach z rury 40x60 na płasko, równo z poprzeczkami; odcinek
  między nogami przykręcany do poprzeczek przez 2 kątowniki na każdym końcu
  (przyspawane do belki), dzięki czemu nogi i belka rozbierają się na osobne części,
- wsporniki listew: łata 50x30 na płasko, przykręcona do wewnętrznego lica boków,
  góra równo z górą poprzeczek; 3 odcinki na bok (przerwane poprzeczkami),
- stelaż: listwy 48x24 leżą na wspornikach, belce środkowej i NA poprzeczkach
  (na środku każdej poprzeczki jest listwa), materac 30 cm wpuszczony w ramę,
- 2 platformy w poprzek łóżka (przy nogach i przy wezgłowiu), na każdej 2 skrzynki SAMLA
  obok siebie; kółka z boku płyty (nie pod nią), więc płyta jest tuż nad podłogą,
  a całe łóżko o tyle niżej; platformy wysuwane na boki.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

# ---------------------------------------------------------------- parametry
MATTRESS_W, MATTRESS_L, MATTRESS_H = 1400, 2000, 300
FIT = 10                    # luz na materac (łącznie na szerokości i długości; ok. 5 mm na stronę pod prześcieradło)
BEAM = 90                   # lita belka ramy 90x90

TUBE_W, TUBE_H = 40, 60     # rura stalowa 40x60 (wąski x szeroki bok)
TUBE_T = 2                  # ścianka rury; w modelu rury są puste w środku (otwarte końce)
PLATE_W, PLATE_L, PLATE_T = 100, 140, 5   # blacha uchwytu: w poprzek, wzdłuż, grubość
PLATE_ON_WOOD = 45          # ile blachy wchodzi pod drewno (reszta pod poprzeczkę)

BATTEN_W, BATTEN_H = 50, 30  # wspornik listew: łata 50x30 na płasko
SLAT_W, SLAT_H = 48, 24     # listwy stelaża (łata 48x24 na płasko)
SLAT_GAP_MAX = 60           # max odstęp między listwami (materac kieszeniowy: zalecane <= 6-7 cm; daje 20 listew co 53 mm)
SLAT_END_GAP = 2            # luz skrajnej listwy do czoła ramy

FOOT_INSET = 450            # krawędź w nogach łóżka -> oś nogi
HEAD_INSET = 320            # krawędź przy ścianie -> oś nogi (320: 2 kątowniki 100 między poprzeczką a czołem)
ANGLE_L, ANGLE_H, ANGLE_T = 100, 40, 4   # kątownik poprzeczka/bok: ramię, szerokość, grubość
ANGLE_S = 50                # ramię małego kątownika (belka środkowa / czoło ramy)
LEG_BOT_W = 1000            # rozstaw osi zewnętrznych słupków nogi (szerzej = stabilniej)
HEAD_EXTRA = 4              # wysokość nadstawki wezgłowia w belkach 90x90 nad czołem
HEAD_HOLLOW = True          # True: górna belka + 2 słupki na końcach, otwór 1410 pod spodem (za materacem)

# do rachunku stabilności (wartości ostrożne, czyli raczej lekkie)
WOOD_KG_M3 = 500            # sosna ~500, dąb ~700
STEEL_KG_M = 3.0            # rura 40x60x2 mm
MATTRESS_KG = 20

BOX_D, BOX_W, BOX_H = 560, 390, 280   # IKEA SAMLA 45 l
BOXES_PER_PLATFORM = 2      # skrzynki obok siebie w poprzek łóżka, dłuższym bokiem wzdłuż łóżka
BOX_GAP = 10
PLAT_T = 18                 # płyta platformy
CASTOR_D, CASTOR_T = 50, 20 # kółko: średnica, szerokość
PLAT_Z = CASTOR_D // 2 - PLAT_T // 2  # spód płyty: oś kółka (z boku płyty) w połowie grubości płyty (16)
CASTOR_GAP = 5              # od krawędzi płyty do kółka (mocowanie)
PLAT_PAIR_GAP = 10          # między kółkami sąsiednich platform
BOX_PASS = 10               # zapas nad skrzynką przy wysuwaniu pod belką boczną ramy
Z_WOOD = PLAT_Z + PLAT_T + BOX_H + BOX_PASS   # spód ramy = spód poprzeczek nóg (324)
PLAT_CENTER_GAP = 25        # od osi łóżka do strefy skrzynki (pod belką środkową bez skrzynek)

# elementy, których nie ma w 4.blend (zostały usunięte ze sceny); True = dodaj
ADD_LED = False             # pasek LED pod ramą drewnianą
ADD_FLOOR = False           # podłoga
ADD_CAMERA = False          # kamera "oczy" do sprawdzania widoczności nóg
LED_INSET = 25              # pasek LED pod ramą, od zewnętrznej krawędzi
EYE = 1600                  # wysokość oczu do analizy widoczności

MM = 0.001

# ------------------------------------------------------------- wartości pochodne
IW, IL = MATTRESS_W + FIT, MATTRESS_L + FIT          # wnętrze ramy drewnianej
OW, OL = IW + 2 * BEAM, IL + 2 * BEAM                # wymiar zewnętrzny
Z_TOP = Z_WOOD + BEAM                                # góra ramy drewnianej
SLAT_BOT = Z_WOOD + TUBE_W                           # góra poprzeczek = spód listew
SLAT_TOP = SLAT_BOT + SLAT_H
LEG_H = Z_WOOD                                       # noga: od podłogi do spodu poprzeczki
Y_FOOT = -OL / 2 + FOOT_INSET
Y_HEAD = OL / 2 - HEAD_INSET
# odcinki między czołami ramy a poprzeczkami (belka środkowa i wsporniki listew)
SPANS = (("1_nogi", -IL / 2, Y_FOOT - TUBE_H / 2),
         ("2_srodek", Y_FOOT + TUBE_H / 2, Y_HEAD - TUBE_H / 2),
         ("3_wezglowie", Y_HEAD + TUBE_H / 2, IL / 2))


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


def group(name, col, parent=None):
    """Pusty obiekt-rodzic: klik w element zaznacza element, rodzic zbiera całą grupę."""
    e = bpy.data.objects.new(name, None)
    e.empty_display_type = "PLAIN_AXES"
    e.empty_display_size = 0.15
    col.objects.link(e)
    e.parent = parent
    return e


def tube_into(bm, size, wall, miter=None):
    """Rura prostokątna wzdłuż najdłuższego wymiaru: ścianka wall, otwarte końce.
    miter = {koniec (-1/+1): (oś k, strona s)}: ten koniec cięty pod 45° w płaszczyźnie
    (oś rury, k); długi bok (pełna długość) jest po stronie s osi k, krótki o size[k] krótszy."""
    ax = max(range(3), key=lambda i: size[i])
    a, b = [k for k in range(3) if k != ax]
    half_l = size[ax] / 2
    corners = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    miter = miter or {}

    def ring(end, inset):
        out = []
        for sa, sb in corners:
            c = [0.0, 0.0, 0.0]
            c[a] = sa * (size[a] / 2 - inset)
            c[b] = sb * (size[b] / 2 - inset)
            l = half_l
            if end in miter:
                k, s = miter[end]
                l -= size[k] / 2 - s * c[k]        # 45°: cofnięcie = odległość od długiego boku
            c[ax] = end * l
            out.append(bm.verts.new([v * MM for v in c]))
        return out

    o0, i0, o1, i1 = ring(-1, 0), ring(-1, wall), ring(1, 0), ring(1, wall)
    for k in range(4):
        n = (k + 1) % 4
        bm.faces.new((o0[k], o0[n], o1[n], o1[k]))   # ścianka zewnętrzna
        bm.faces.new((i0[k], i1[k], i1[n], i0[n]))   # ścianka wewnętrzna
        bm.faces.new((o0[k], i0[k], i0[n], o0[n]))   # czoło rury z jednej strony
        bm.faces.new((o1[k], o1[n], i1[n], i1[k]))   # i z drugiej
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)


def part(name, center, size, mat, col, parent=None, rot=None, label=None, hollow=False,
         miter=None):
    """Osobny element (własny obiekt, środek w środku elementu); wymiary w mm.
    hollow=True: rura prostokątna o ściance TUBE_T zamiast pełnego prostopadłościanu."""
    bm = bmesh.new()
    if hollow:
        tube_into(bm, size, TUBE_T, miter)
    else:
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


def spaced(a, b, pitch_max):
    """Punkty od a do b włącznie, w równych odstępach nie większych niż pitch_max."""
    n = max(1, math.ceil((b - a) / pitch_max - 1e-9))
    return [a + (b - a) * i / n for i in range(n + 1)]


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

oak = material("Wenge", (0.075, 0.050, 0.036), rough=0.55)   # rama: wenge, ciemny szarobrąz jak szafa, mniej nasycony
pine = material("Sosna_stelaz", (0.75, 0.58, 0.38), rough=0.7)
steel = material("Stal_czarna", (0.015, 0.015, 0.015), rough=0.45, metal=0.8)
fabric = material("Materac", (0.88, 0.87, 0.84), rough=0.9)
plywood = material("Sklejka", (0.70, 0.55, 0.38), rough=0.7)
plastic = material("SAMLA", (0.85, 0.90, 0.95), rough=0.15, alpha=0.35,
                   transmission=0.9)
rubber = material("Kolka", (0.05, 0.05, 0.05), rough=0.8)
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
# Nadstawka wezgłowia: kolejne belki 90x90 na pełną szerokość, ułożone na czole ramy,
# cięcia 90°; każda warstwa klejona i skręcona z niższą wkrętami konstrukcyjnymi
Z_HEAD_TOP = Z_TOP + HEAD_EXTRA * BEAM
y_head = OL / 2 - BEAM / 2
if HEAD_EXTRA and HEAD_HOLLOW:
    # pusta: górna belka na całą szerokość + 2 słupki nad końcami boków; otwór = wnętrze ramy
    post_h = (HEAD_EXTRA - 1) * BEAM
    for s_, side in ((-1, "L"), (1, "P")):
        part(f"Rama_wezglowie_slupek_{side}", (s_ * (OW / 2 - BEAM / 2), y_head, Z_TOP + post_h / 2),
             (BEAM, BEAM, post_h), oak, bed, g_wood,
             label=f"{BEAM}x{BEAM}, dł. {post_h}, cięcia 90°, pionowo na czole ramy")
    part("Rama_wezglowie_gorna", (0, y_head, Z_HEAD_TOP - BEAM / 2), (OW, BEAM, BEAM), oak, bed, g_wood,
         label=f"{BEAM}x{BEAM}, dł. {OW}, cięcia 90°, na słupkach")
    cut.append(("drewno", "90x90", OW, 1, "wezgłowie: górna belka, cięcia 90°"))
    cut.append(("drewno", "90x90", post_h, 2,
                f"wezgłowie: słupki na końcach czoła, cięcia 90°; otwór {IW} x {post_h} pod górną belką"))
    head_vol = (OW + 2 * post_h) * BEAM * BEAM
else:
    for i in range(HEAD_EXTRA):
        part(f"Rama_wezglowie_nadstawka_{i + 1}", (0, y_head, Z_TOP + BEAM * (i + 0.5)),
             (OW, BEAM, BEAM), oak, bed, g_wood,
             label=f"{BEAM}x{BEAM}, dł. {OW}, cięcia 90°, warstwa {i + 1} nad czołem")
    if HEAD_EXTRA:
        cut.append(("drewno", "90x90", OW, HEAD_EXTRA,
                    "nadstawka wezgłowia, cięcia 90°, klejone warstwami + wkręty konstrukcyjne"))
    head_vol = HEAD_EXTRA * OW * BEAM * BEAM

# Rama stalowa: poprzeczki nóg + belka środkowa, wszystko z rury 40x60 na płasko
g_steel = group("Rama_stalowa", bed)
z_flat = Z_WOOD + TUBE_W / 2
for y, side in ((Y_FOOT, "nogi"), (Y_HEAD, "wezglowie")):
    part(f"Stal_poprzeczka_{side}", (0, y, z_flat), (IW, TUBE_H, TUBE_W), steel, bed,
         g_steel, label=f"{TUBE_W}x{TUBE_H}x{TUBE_T} na płasko, dł. {IW}", hollow=True)
cut.append(("stal", "40x60", IW, 2, "poprzeczki na płasko = góra nóg"))
for i, (tag, a, b) in enumerate(SPANS, start=1):
    part(f"Stal_srodek_{i}", (0, (a + b) / 2, z_flat), (TUBE_H, b - a, TUBE_W), steel,
         bed, g_steel, label=f"{TUBE_W}x{TUBE_H}x{TUBE_T} na płasko, dł. {b - a:.0f}", hollow=True)
    how = "przykręcany kątownikami do poprzeczek" if tag == "2_srodek" else "spawany"
    cut.append(("stal", "40x60", b - a, 1, f"belka środkowa na płasko, odcinek {i} ({how})"))

# Uchwyty: blacha pod drewnem i końcem poprzeczki, na 4 połączeniach
x_plate = IW / 2 + PLATE_ON_WOOD - PLATE_W / 2
for y, nm in ((Y_FOOT, "nogi"), (Y_HEAD, "wezglowie")):
    for s, side in ((-1, "L"), (1, "P")):
        part(f"Uchwyt_{nm}_{side}", (s * x_plate, y, Z_WOOD - PLATE_T / 2),
             (PLATE_W, PLATE_L, PLATE_T), steel, bed, g_steel,
             label=f"blacha {PLATE_W} x {PLATE_L} x {PLATE_T}")
cut.append(("stal", f"blacha {PLATE_T} mm", PLATE_L, 4,
            f"uchwyty {PLATE_W}x{PLATE_L}: wkręty w górę w drewno, spaw do poprzeczki"))

def angle_bracket(name, xc, yc, dx, dy, note, arm=ANGLE_L):
    """Kątownik stojący (L w rzucie z góry), narożnik wewnętrzny w (xc, yc);
    ramię X idzie w stronę dx, ramię Y w stronę dy, wysokość od Z_WOOD."""
    bm = bmesh.new()
    zc = Z_WOOD + ANGLE_H / 2
    box_into(bm, (xc + dx * arm / 2, yc + dy * ANGLE_T / 2, zc), (arm, ANGLE_T, ANGLE_H))
    box_into(bm, (xc + dx * ANGLE_T / 2, yc + dy * (ANGLE_T + arm) / 2, zc),
             (ANGLE_T, arm - ANGLE_T, ANGLE_H))
    ob = obj_from_bm(name, bm, steel, bed)
    ob.parent = g_steel
    ob["wymiar_mm"] = f"kątownik {arm}x{arm}x{ANGLE_T}, szer. {ANGLE_H}: {note}"


# Kątowniki poprzeczka/rama: po obu stronach każdej poprzeczki (zew = ku czołu ramy,
# wew = ku środkowi); jedno ramię spawane do boku poprzeczki, drugie przykręcone
# (2 wkręty) do wewnętrznego lica boku drewna
# (od strony czoła przy wezgłowiu zamiast kątownika jest ceownik U, patrz niżej)
y_gap_head = IL / 2 - (Y_HEAD + TUBE_H / 2)        # poprzeczka wezgłowia -> czoło ramy
u_head = y_gap_head < 2 * ANGLE_L                   # za ciasno na 2 osobne kątowniki
legs_ang = [(Y_FOOT, -1, "nogi_zew"), (Y_FOOT, 1, "nogi_wew"), (Y_HEAD, -1, "wezglowie_wew")]
if not u_head:
    legs_ang.append((Y_HEAD, 1, "wezglowie_zew"))
for y, d, nm in legs_ang:
    for s, side in ((-1, "L"), (1, "P")):
        angle_bracket(f"Katownik_{nm}_{side}", s * IW / 2, y + d * TUBE_H / 2, -s, d,
                      "spaw do poprzeczki, 2 wkręty w bok ramy")
# Kątowniki belki środkowej: Stal_srodek_2 jest przykręcana do poprzeczek (nie spawana);
# na każdym końcu 2 kątowniki przyspawane do jej boków, drugim ramieniem przykręcone
# śrubami do boku poprzeczki
for y, d, nm in ((Y_FOOT, 1, "nogi"), (Y_HEAD, -1, "wezglowie")):
    for s, side in ((-1, "L"), (1, "P")):
        angle_bracket(f"Katownik_srodek_{nm}_{side}", s * TUBE_H / 2, y + d * TUBE_H / 2,
                      s, d, "spaw do belki środkowej, 2 śruby w bok poprzeczki", arm=ANGLE_S)
# Małe kątowniki: krótkie odcinki belki środkowej (spawane do nóg) przykręcone drugim
# końcem do wewnętrznego lica czoła ramy drewnianej, po 2 na koniec
for d, nm in ((-1, "nogi"), (1, "wezglowie")):
    for s, side in ((-1, "L"), (1, "P")):
        angle_bracket(f"Katownik_czolo_{nm}_{side}", s * TUBE_H / 2, d * IL / 2, s, -d,
                      "spaw do belki środkowej, 2 wkręty w czoło ramy", arm=ANGLE_S)
# Kątowniki w wewnętrznych narożnikach ramy drewnianej (wzmocnienie ucios 45°):
# oba ramiona przykręcone do drewna (czoło i bok). Przy wezgłowiu, gdzie poprzeczka stoi
# za blisko czoła, narożnik i kątownik poprzeczki łączą się w jeden ceownik U:
# spaw do poprzeczki, wkręty w bok i w czoło ramy.
n_big = 0
for d, nm in ((-1, "nogi"), (1, "wezglowie")):
    for s, side in ((-1, "L"), (1, "P")):
        if d > 0 and u_head:
            y0 = Y_HEAD + TUBE_H / 2
            bm = bmesh.new()
            zc = Z_WOOD + ANGLE_H / 2
            x_arm = s * (IW / 2 - ANGLE_L / 2)
            box_into(bm, (x_arm, y0 + ANGLE_T / 2, zc), (ANGLE_L, ANGLE_T, ANGLE_H))
            box_into(bm, (x_arm, IL / 2 - ANGLE_T / 2, zc), (ANGLE_L, ANGLE_T, ANGLE_H))
            box_into(bm, (s * (IW / 2 - ANGLE_T / 2), (y0 + IL / 2) / 2, zc),
                     (ANGLE_T, y_gap_head - 2 * ANGLE_T, ANGLE_H))
            ob = obj_from_bm(f"Ceownik_wezglowie_{side}", bm, steel, bed)
            ob.parent = g_steel
            ob["wymiar_mm"] = (f"ceownik U {ANGLE_L}/{y_gap_head:.0f}/{ANGLE_L} x{ANGLE_T}, "
                               f"szer. {ANGLE_H}: spaw do poprzeczki, wkręty w bok i czoło")
        else:
            angle_bracket(f"Katownik_rog_{nm}_{side}", s * IW / 2, d * IL / 2, -s, -d,
                          "wkręty w czoło i w bok ramy")
            n_big += 1
n_big += 2 * len(legs_ang)
cut += [("stal", f"płaskownik {ANGLE_H}x{ANGLE_T}", 2 * ANGLE_L, n_big,
         f"kątowniki {ANGLE_L}x{ANGLE_L} (zgięty płaskownik lub odcinek kątownika): "
         "poprzeczki/rama + narożniki ramy"),
        ("stal", f"płaskownik {ANGLE_H}x{ANGLE_T}", 2 * ANGLE_S, 8,
         f"kątowniki {ANGLE_S}x{ANGLE_S}: 4 belka środkowa/poprzeczki, 4 belka/czoła ramy")]
if u_head:
    cut.append(("stal", f"płaskownik {ANGLE_H}x{ANGLE_T}", 2 * ANGLE_L + y_gap_head, 2,
                "ceowniki U przy wezgłowiu (zgięte 2x pod 90°)"))

# Nogi: prostokątne ramki pod poprzeczkami (40 w płaszczyźnie, 60 w głąb):
# płoza na podłodze + 3 pionowe słupki: na końcach płozy i na środku (pod belką środkową,
# która oddaje tam obciążenie z listew); słupki spawane do płozy i do spodu poprzeczki.
# Dolne narożniki na ucios 45° (LEG_MITER): płoza i zewnętrzne słupki cięte pod 45°,
# więc z boku nie widać otwartego końca rury; zewnętrzny słupek sięga wtedy do podłogi.
LEG_MITER = True
runner_len = LEG_BOT_W + TUBE_W
post_len = LEG_H - TUBE_W                           # słupek środkowy (i zewnętrzne bez uciosu)
outer_len = LEG_H if LEG_MITER else post_len        # zewnętrzny słupek po długim boku
for y, nm in ((Y_FOOT, "nogi"), (Y_HEAD, "wezglowie")):
    g_leg = group(f"Noga_stal_{nm}", bed, g_steel)
    part(f"Noga_{nm}_ploza", (0, y, TUBE_W / 2), (runner_len, TUBE_H, TUBE_W), steel, bed,
         g_leg, label=(f"{TUBE_W}x{TUBE_H}x{TUBE_T}, dł. {runner_len} po spodzie, oba końce 45°"
                       if LEG_MITER else f"{TUBE_W}x{TUBE_H}x{TUBE_T}, dł. {runner_len}, cięcia 90°"),
         hollow=True, miter={-1: (2, -1), 1: (2, -1)} if LEG_MITER else None)
    for x, kind in ((-LEG_BOT_W / 2, "zew_L"), (0, "srodek"), (LEG_BOT_W / 2, "zew_P")):
        outer = kind != "srodek" and LEG_MITER
        length = outer_len if outer else post_len
        part(f"Noga_{nm}_slupek_{kind}", (x, y, LEG_H - length / 2),
             (TUBE_W, TUBE_H, length), steel, bed, g_leg,
             label=(f"{TUBE_W}x{TUBE_H}x{TUBE_T}, dł. {length} po zewnętrznym boku, dół 45°, góra 90°"
                    if outer else f"{TUBE_W}x{TUBE_H}x{TUBE_T}, dł. {length}, cięcia 90°"),
             hollow=True, miter={-1: (0, 1 if x > 0 else -1)} if outer else None)
if LEG_MITER:
    cut += [("stal", "40x60", runner_len, 2, "nogi: płozy, oba końce 45° (wymiar po spodzie)"),
            ("stal", "40x60", outer_len, 4, "nogi: zewnętrzne słupki, dół 45° (wymiar po zewnętrznym boku), góra 90°"),
            ("stal", "40x60", post_len, 2, "nogi: środkowe słupki, cięcia 90°")]
else:
    cut += [("stal", "40x60", runner_len, 2, "nogi: płozy"),
            ("stal", "40x60", post_len, 6, "nogi: słupki (3 na nogę: końce płozy + środek)")]

# Stelaż: wsporniki listew przy bokach + listwy.
# Każdy koniec zaczyna się za kątownikiem (ANGLE_T od poprzeczki / czoła ramy) i ma od
# strony drewna wpust ANGLE_T głęboki na długości ramienia kątownika
# (przy poprzeczce kątownik duży, przy narożniku ramy mały).
g_slats = group("Stelaz_listwy", bed)
z_bat = SLAT_BOT - BATTEN_H / 2
for s, side in ((-1, "L"), (1, "P")):
    for tag, a, b in SPANS:
        notch_a = notch_b = ANGLE_L - ANGLE_T
        a += ANGLE_T
        b -= ANGLE_T
        notches = [(a, min(b, a + notch_a)), (max(a, b - notch_b), b)]
        yc = (a + b) / 2
        bm = bmesh.new()
        cuts = sorted({a, b, *[p for n in notches for p in n]})
        for p, q in zip(cuts, cuts[1:]):
            if q - p < 0.1:
                continue
            notched = any(n0 <= p and q <= n1 for n0, n1 in notches)
            w = BATTEN_W - ANGLE_T if notched else BATTEN_W
            x_off = -s * ANGLE_T / 2 if notched else 0   # wpust od strony drewna
            box_into(bm, (x_off, (p + q) / 2 - yc, 0), (w, q - p, BATTEN_H))
        ob = obj_from_bm(f"Wspornik_listew_{side}_{tag}", bm, pine, bed)
        ob.parent = g_slats
        ob.matrix_world = Matrix.Translation(
            Vector((s * (IW / 2 - BATTEN_W / 2), yc, z_bat)) * MM)
        if notches[0][1] >= notches[1][0]:
            note = f", wpust {ANGLE_T} mm na całej długości"
        else:
            note = (f", wpust {ANGLE_T} mm na obu końcach, dł. "
                    f"{notches[0][1] - notches[0][0]:.0f}/{notches[1][1] - notches[1][0]:.0f}")
        ob["wymiar_mm"] = f"łata {BATTEN_W}x{BATTEN_H} na płasko, dł. {b - a:.0f}{note}"
        if side == "L":
            cut.append(("drewno", f"{BATTEN_W}x{BATTEN_H}", b - a, 2,
                        f"wspornik listew ({tag}), przykręcony do boku{note}"))

# listwy: po jednej na środku każdej poprzeczki, pomiędzy poprzeczkami równo
# (odstęp <= SLAT_GAP_MAX); w strefach przy czołach ten sam rozstaw idzie dalej od
# poprzeczki, a jeśli przy czole zostałaby za duża szczelina, skrajna listwa staje
# przy czole i strefa dzieli się równo
slat_len = IW - 10
y_end = IL / 2 - SLAT_END_GAP - SLAT_W / 2
pitch = SLAT_W + SLAT_GAP_MAX
mid = spaced(Y_FOOT, Y_HEAD, pitch)
pitch_mid = mid[1] - mid[0]


def end_zone(y0, d):
    pts, k = [], 1
    while d * (y0 + d * k * pitch_mid) <= y_end + 1e-6:
        pts.append(y0 + d * k * pitch_mid)
        k += 1
    last_edge = (pts[-1] if pts else y0) + d * SLAT_W / 2
    if IL / 2 - d * last_edge > SLAT_GAP_MAX:
        pts = spaced(y0, d * y_end, pitch)[1:] if d > 0 else spaced(-y_end, y0, pitch)[:-1]
    return sorted(pts)


ys = end_zone(Y_FOOT, -1) + mid + end_zone(Y_HEAD, 1)
for i, y in enumerate(ys):
    part(f"Listwa_{i + 1:02d}", (0, y, SLAT_BOT + SLAT_H / 2),
         (slat_len, SLAT_W, SLAT_H), pine, bed, g_slats,
         label=f"{slat_len} x {SLAT_W} x {SLAT_H}")
cut.append(("drewno", f"{SLAT_W}x{SLAT_H}", slat_len, len(ys), "listwy stelaża"))
gaps = [b - a - SLAT_W for a, b in zip(ys, ys[1:])]

# Platformy z kółkami + SAMLA: 2 platformy w poprzek łóżka (przy nogach i przy wezgłowiu),
# na każdej 2 skrzynki obok siebie (dłuższy bok wzdłuż łóżka), wolny pas pod belką środkową.
# Kółka są z boku płyty (oś wzdłuż łóżka, toczą się na boki), więc płyta leży tuż nad podłogą.
plat_w = 2 * (PLAT_CENTER_GAP + BOX_GAP + BOX_W + BOX_GAP)     # w poprzek łóżka
plat_d = BOX_D + 2 * BOX_GAP                                   # wzdłuż łóżka
wheel_zone = CASTOR_GAP + CASTOR_T                             # kółka po obu stronach płyty
plat_need = BOXES_PER_PLATFORM * (plat_d + 2 * wheel_zone) + PLAT_PAIR_GAP
y_lo = Y_FOOT + TUBE_H / 2
y_hi = Y_HEAD - TUBE_H / 2
y_plat = (y_lo + y_hi) / 2
pitch = plat_d + 2 * wheel_zone + PLAT_PAIR_GAP
x_box = PLAT_CENTER_GAP + BOX_GAP + BOX_W / 2
for s, nm in ((-1, "nogi"), (1, "wezglowie")):
    yp = y_plat + s * pitch / 2
    box(f"Platforma_{nm}", (0, yp, PLAT_Z + PLAT_T / 2), (plat_w, plat_d, PLAT_T), plywood, bed)
    bm = bmesh.new()
    for cx in (-1, 1):
        for cy in (-1, 1):
            c = (cx * (plat_w / 2 - 60), yp + cy * (plat_d / 2 + CASTOR_GAP + CASTOR_T / 2))
            bmesh.ops.create_cone(
                bm, cap_ends=True, segments=16, radius1=CASTOR_D / 2 * MM,
                radius2=CASTOR_D / 2 * MM, depth=CASTOR_T * MM,
                matrix=Matrix.Translation((c[0] * MM, c[1] * MM, CASTOR_D / 2 * MM))
                @ Matrix.Rotation(math.radians(90), 4, "X"))
    obj_from_bm(f"Kolka_{nm}", bm, rubber, bed)
    for i, side in enumerate((-1, 1)):
        ob = box(f"SAMLA_{nm}_{i + 1}", (side * x_box, yp, PLAT_Z + PLAT_T + BOX_H / 2),
                 (BOX_W, BOX_D, BOX_H), plastic, bed)
        ob.modifiers.new("Bevel", "BEVEL").width = 0.012

# Materac
mat_ob = box("Materac", (0, 0, SLAT_TOP + MATTRESS_H / 2),
             (MATTRESS_W, MATTRESS_L, MATTRESS_H), fabric, bed)
bev = mat_ob.modifiers.new("Bevel", "BEVEL")
bev.width, bev.segments = 0.03, 4

# LED pod ramą drewnianą (obwód)
if ADD_LED:
    led = material("LED", (1.0, 0.75, 0.45), emission=(1.0, 0.72, 0.42), strength=40.0)
    bm = bmesh.new()
    z_led = Z_WOOD - 2
    for s in (-1, 1):
        box_into(bm, (s * (OW / 2 - LED_INSET), 0, z_led), (10, OL - 2 * LED_INSET, 4))
        box_into(bm, (0, s * (OL / 2 - LED_INSET), z_led), (OW - 2 * LED_INSET, 10, 4))
    obj_from_bm("LED_pasek", bm, led, bed)

# Pokój: ściana za wezgłowiem (i opcjonalnie podłoga)
if ADD_FLOOR:
    box("Podloga", (0, 0, -5), (5000, 5000, 10),
        material("Podloga", (0.45, 0.40, 0.35), rough=0.6), room)
box("Sciana", (0, OL / 2 + 15, 1300), (5000, 30, 2600), wall_m, room)

# Kamera "oczy": 1,6 m nad podłogą, ok. 1,5 m od narożnika w nogach
if ADD_CAMERA:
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


plat_inset = OW / 2 - plat_w / 2
box_top = PLAT_Z + PLAT_T + BOX_H
print(f"Wymiar zewnętrzny: {OW} x {OL} mm; rama drewniana {Z_WOOD}-{Z_TOP} mm, "
      f"listwy {SLAT_BOT}-{SLAT_TOP}, góra materaca {SLAT_TOP + MATTRESS_H} mm "
      f"(materac schowany w ramie na {Z_TOP - SLAT_TOP} mm)")
if HEAD_EXTRA:
    print(f"Wezgłowie: {'puste (górna belka + 2 słupki), otwór %d x %d' % (IW, (HEAD_EXTRA - 1) * BEAM) if HEAD_HOLLOW else '%d belek' % (1 + HEAD_EXTRA)}, góra {Z_HEAD_TOP} mm, "
          f"{Z_HEAD_TOP - (SLAT_TOP + MATTRESS_H)} mm nad materacem")
print(f"Poprzeczki i belka środkowa {Z_WOOD}-{SLAT_BOT} mm; nogi {LEG_H} mm; "
      f"miejsce na platformę wzdłuż {y_hi - y_lo:.0f} mm (potrzeba {plat_need} z kółkami)")
print(f"Listwy: {len(ys)} szt., odstępy {min(gaps):.1f}-{max(gaps):.1f} mm")
print(f"Platforma {plat_w} x {plat_d} (w poprzek), cofnięta {plat_inset:.0f} mm od boku; "
      f"góra skrzynki {box_top} mm, zapas pod listwami {SLAT_BOT - box_top} mm, "
      f"pod belką boczną przy wysuwaniu {Z_WOOD - box_top} mm")
print("Widoczne od odległości [mm od krawędzi]: "
      f"płoza z boku {visible_from((OW - LEG_BOT_W) / 2, TUBE_W):.0f}, "
      f"płoza od nóg {visible_from(FOOT_INSET - TUBE_H / 2, TUBE_W):.0f}, "
      f"platforma z boku {visible_from(plat_inset, PLAT_Z + PLAT_T):.0f}")

# Stabilność: masa łóżka (bez skrzynek, stoją na podłodze) vs ciężar na krawędzi.
wood_m3 = sum(q * L * (int(p.split("x")[0]) * int(p.split("x")[1])) * 1e-9
              for m, p, L, q, _ in cut if m == "drewno")
steel_m = sum(q * L / 1000 for m, p, L, q, _ in cut if m == "stal" and p == "40x60")
W = wood_m3 * WOOD_KG_M3 + steel_m * STEEL_KG_M + MATTRESS_KG
W_head = head_vol * 1e-9 * WOOD_KG_M3              # nadstawka przesuwa środek ciężkości
y_cg = W_head * (OL / 2 - BEAM / 2) / W
b = LEG_BOT_W / 2                                   # krawędź podparcia w poprzek
y_foot_edge = Y_FOOT - TUBE_H / 2                   # zewnętrzne lico płozy w nogach
tip_side = W * b / (OW / 2 - b)
tip_foot = W * (y_cg - y_foot_edge) / (y_foot_edge + OL / 2)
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
