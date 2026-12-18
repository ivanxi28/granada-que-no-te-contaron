# La Alhambra en bloques sobre su colina: murallas almenadas, Torre de Comares, Torre de la Vela
# con bandera, Torre de los Siete Suelos (entera o rota), Puerta de la Justicia, Palacio de Carlos V,
# cipreses, ciudad abajo, Sierra Nevada nevada al fondo.
# Coordenadas: la ciudad y el Mirador de San Nicolás quedan hacia -Y; la sierra hacia +Y.
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math, random
from mathutils import Vector, noise
import common, kit
from common import mat, box, cyl, R

WALL_H = 8.0
# positions used by the shots
GATE = Vector((25, -21, 0))          # Puerta de la Justicia (front face)
SIETE = Vector((62, -17, 0))          # Torre de los Siete Suelos
COMARES = Vector((-20, -19, 0))
VELA = Vector((-78, -17, 0))
CARLOS = Vector((8, 8, 0))
RAMP_BOTTOM = Vector((25, -52, -5))   # foot of the cuesta up to the gate
SIETE_BLOCK = 2.0
SIETE_DIMS = (5, 4, 7)               # blocks in x, y, z


def _hex(h):
    return tuple((int(h[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5))


def tapial(name, light="#C8714F", base="#B5553A", stain="#7E3A24", bands=True):
    """Rammed-earth wall: blotchy reddish noise, faint horizontal formwork lines, bump."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes.new, nt.links.new
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = .92
    co = N("ShaderNodeTexCoord").outputs["Object"]
    big, small = N("ShaderNodeTexNoise"), N("ShaderNodeTexNoise")
    for t, sc, d in ((big, .25, 4), (small, 1.5, 2)):  # low detail: finer bump aliases into sparkles
        t.inputs["Scale"].default_value, t.inputs["Detail"].default_value = sc, d
        L(co, t.inputs["Vector"])
    ramp = N("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = .3, (*_hex(stain), 1)
    e[1].position, e[1].color = .72, (*_hex(light), 1)
    mid = e.new(.5)
    mid.color = (*_hex(base), 1)
    L(big.outputs["Fac"], ramp.inputs["Fac"])
    col = ramp.outputs["Color"]
    height = small.outputs["Fac"]
    if bands:  # tapial is poured in ~0.9 m courses: thin darker lines between them
        wave = N("ShaderNodeTexWave")
        wave.bands_direction = "Z"
        wave.inputs["Scale"].default_value = .7
        wave.inputs["Distortion"].default_value = .6
        L(co, wave.inputs["Vector"])
        line = N("ShaderNodeMapRange")
        line.inputs["From Min"].default_value, line.inputs["From Max"].default_value = .0, .12
        line.inputs["To Min"].default_value, line.inputs["To Max"].default_value = .72, 1
        L(wave.outputs["Fac"], line.inputs["Value"])
        mul = N("ShaderNodeMix")
        mul.data_type, mul.blend_type = "RGBA", "MULTIPLY"
        mul.inputs["Factor"].default_value = 1
        L(col, mul.inputs["A"])
        L(line.outputs["Result"], mul.inputs["B"])
        col = mul.outputs["Result"]
    L(col, bsdf.inputs["Base Color"])  # no AO node: Eevee's horizon scan made speckles at grazing angles
    bump = N("ShaderNodeBump")
    bump.inputs["Strength"].default_value = .15
    L(height, bump.inputs["Height"])
    L(bump.outputs["Normal"], bsdf.inputs["Normal"])
    m["look"] = 1
    return m


def mats():
    return dict(
        wall=tapial("alh_tapial"),
        wall_dark=tapial("alh_tapial_dark", "#A9503A", "#94432E", "#6A2F1E", bands=False),
        win=mat("alh_window", (.08, .04, .03), .9),
        carlos=mat("carlos_stone", (.86, .72, .52), .8),
        roof=mat("alh_roof", (.62, .24, .12), .7),
        white=mat("alh_whitewall", (.93, .9, .84), .8),
        hill=mat("hill_grass", (.36, .42, .18), .95),
        earth=mat("hill_earth", (.55, .38, .22), .95),
        tree=tapial("forest_leaves", "#3E6B2A", "#2C5420", "#1A3314", bands=False),
        ground=tapial("hill_soil", "#4E5A2A", "#3E4A22", "#3A3020", bands=False),
        cypress=mat("cypress_leaves", (.05, .2, .08), .9),
        rock=mat("sierra_rock", (.52, .45, .6), .9),
        snow=mat("sierra_snow", (.97, .96, 1.0), .5),
        valley=mat("valley_ground", (.45, .48, .28), .95),
        path=mat("path_cobble", (.62, .5, .38), .9),
        flag=mat("flag_red", (.75, .08, .06), .7),
        pole=mat("pole_wood", (.35, .22, .1), .6),
    )


def merlons(items, a, b, z, thick, step=2.0):
    a, b = Vector(a), Vector(b)
    d = b - a
    n = int(d.length / step)
    rz = math.degrees(math.atan2(d.y, d.x))
    for i in range(n):
        p = a + d * ((i + .5) / n)
        items.append(((p.x, p.y, z + .6), (step * .55, thick, 1.2), rz))


def wall(name, a, b, h, thick, m, mer):
    a, b = Vector(a), Vector(b)
    d = b - a
    c = (a + b) / 2
    rz = math.degrees(math.atan2(d.y, d.x))
    kit.blocks(name, [((c.x, c.y, (h - 6) / 2), (d.length + thick, thick, h + 6), rz)], m, bevel=.12)
    merlons(mer, a, b, h, thick * .5)


def tower(name, c, w, d, h, M, mer, windows=2):
    c = Vector(c)
    box(name, (w, d, h + 6), (c.x, c.y, (h - 6) / 2), M["wall"], bevel=.2)
    for (a, b) in (((c.x - w / 2, c.y - d / 2), (c.x + w / 2, c.y - d / 2)),
                   ((c.x - w / 2, c.y + d / 2), (c.x + w / 2, c.y + d / 2))):
        merlons(mer, (*a, 0), (*b, 0), h, .7, 1.8)
    for (a, b) in (((c.x - w / 2, c.y - d / 2), (c.x - w / 2, c.y + d / 2)),
                   ((c.x + w / 2, c.y - d / 2), (c.x + w / 2, c.y + d / 2))):
        merlons(mer, (*a, 0), (*b, 0), h, .7, 1.8)
    wins = []
    for i in range(windows):
        z = h * (.45 + .3 * i)
        for k in (-1, 1):
            wins.append(((c.x + k * w * .2, c.y - d / 2 - .05, z), (w * .12, .3, h * .12)))
    kit.blocks(name + "_win", wins, M["win"])


def siete_suelos(M, broken=False, separate=False):
    """The tower as a shell of 2 m blocks. separate=True: one object per block (for the explosion)."""
    nx, ny, nz = SIETE_DIMS
    s = SIETE_BLOCK
    rnd = random.Random(7)
    cells = []
    for k in range(nz):
        for i in range(nx):
            for j in range(ny):
                if 0 < i < nx - 1 and 0 < j < ny - 1:
                    continue
                if broken:  # jagged ruin: the top half is gone, the edge is ragged
                    lim = 3 + (1 if (i + j) % 3 == 0 else 0) + (1 if i == 0 and j == 0 else 0)
                    if k >= lim:
                        continue
                p = (SIETE.x + (i - (nx - 1) / 2) * s, SIETE.y + (j - (ny - 1) / 2) * s, k * s + s / 2)
                cells.append(p)
    tint = [tapial("siete_tapial_a"), tapial("siete_tapial_b", "#B9634A", "#A4503A", "#74361F")]
    objs = []
    if separate:
        me = bpy.data.meshes.new("siete_block")
        import bmesh
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=s * .98)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(tint[0])
        for n, p in enumerate(cells):
            o = bpy.data.objects.new(f"Siete_{n:03d}", me)
            o.location = p
            bpy.context.scene.collection.objects.link(o)
            o.material_slots[0].link = "OBJECT"
            o.material_slots[0].material = tint[(n * 7 // 3) % 2]
            objs.append(o)
    else:
        kit.blocks("Siete_tower", [(p, (s * .98,) * 3) for p in cells], tint[0])
    top = nz * s
    if not broken:
        mer = []
        for (a, b) in (((-1, -1), (1, -1)), ((-1, 1), (1, 1)), ((-1, -1), (-1, 1)), ((1, -1), (1, 1))):
            hx, hy = nx * s / 2, ny * s / 2
            merlons(mer, (SIETE.x + a[0] * hx, SIETE.y + a[1] * hy, 0), (SIETE.x + b[0] * hx, SIETE.y + b[1] * hy, 0), top, .7, 1.8)
        o = kit.blocks("Siete_merlons", mer, M["wall_dark"])
        objs_m = o
    else:
        rubble = []
        for _ in range(70):
            a = rnd.uniform(0, 2 * math.pi)
            r = rnd.uniform(5, 13)
            z = rnd.uniform(.3, 1.0)
            sz = rnd.uniform(.6, 1.8)
            rubble.append(((SIETE.x + math.cos(a) * r, SIETE.y - abs(math.sin(a)) * r * .8, z * sz * .5), (sz, sz * .8, sz * .7), rnd.uniform(0, 90)))
        kit.blocks("Siete_rubble", rubble, tint[1])
        objs_m = None
    # dark doorway at the base, front face (soldiers carry the barrels in here)
    box("Siete_door", (2.4, .4, 3.4), (SIETE.x, SIETE.y - ny * s / 2 - .05, 1.7), M["win"], bevel=0)
    return objs, objs_m


def gate(M, mer):
    """Puerta de la Justicia: tall square tower with a horseshoe arch cut through it."""
    w, d, h = 14, 10, 15
    g = box("Justicia", (w, d, h), (GATE.x, GATE.y + d / 2, h / 2), M["wall"], bevel=0)
    cut = cyl("Justicia_cutA", 3.0, d + 2, (GATE.x, GATE.y + d / 2, 6.0), M["win"], rot=(90, 0, 0), verts=24)
    cutb = box("Justicia_cutB", (4.6, d + 2, 6.2), (GATE.x, GATE.y + d / 2, 3.0), M["win"], bevel=0)
    for c in (cut, cutb):
        md = g.modifiers.new("arch", "BOOLEAN")
        md.operation, md.object = "DIFFERENCE", c
        c.hide_render, c.display_type = True, "WIRE"  # hide_viewport would disable the boolean
    # darker arch rim + passage floor shadow
    for (a, b) in (((GATE.x - w / 2, GATE.y), (GATE.x + w / 2, GATE.y)),):
        merlons(mer, (*a, 0), (*b, 0), h, .8, 1.8)
    box("Justicia_inner", (4.4, d - .5, 9), (GATE.x, GATE.y + d / 2 + .2, 0), M["wall_dark"], bevel=0)
    box("Justicia_hand", (.8, .2, .8), (GATE.x, GATE.y - .05, 10.4), M["white"], bevel=.1)  # the famous hand on the keystone
    return g


def carlos_v(M):
    w, h = 30, 11
    b = box("CarlosV", (w, w, h), (CARLOS.x, CARLOS.y, h / 2), M["carlos"], bevel=0)
    c = cyl("CarlosV_patio", 9.5, h * 3, (CARLOS.x, CARLOS.y, h / 2), M["carlos"], verts=48)
    md = b.modifiers.new("patio", "BOOLEAN")
    md.operation, md.object = "DIFFERENCE", c
    c.hide_render, c.display_type = True, "WIRE"
    cols = [((CARLOS.x + math.cos(a) * 8.6, CARLOS.y + math.sin(a) * 8.6, 2.6), (.7, .7, 5.2))
            for a in [i * 2 * math.pi / 24 for i in range(24)]]
    kit.blocks("CarlosV_columns", cols, M["carlos"])
    kit.blocks("CarlosV_floor", [((CARLOS.x, CARLOS.y, .05), (19, 19, .1))], M["path"])
    wins = []
    for row, z in enumerate((3.5, 7.8)):
        for i in range(7):
            x = CARLOS.x - w / 2 + 2.5 + i * (w - 5) / 6
            wins.append(((x, CARLOS.y - w / 2 - .05, z), (1.6, .3, 2.2)))
            wins.append(((CARLOS.x - w / 2 - .05, CARLOS.y - w / 2 + 2.5 + i * (w - 5) / 6, z), (.3, 1.6, 2.2)))
    kit.blocks("CarlosV_windows", wins, M["win"])


def ground_z(x, y):
    """Sabika hill: flat top where the Alhambra stands, wooded slopes down to the city (z -40);
    the Generalife on its own higher knoll to the east."""
    dx = max(0, abs(x) - 100)
    dy = max(0, -27 - y, y - 37)
    d = math.hypot(dx, dy)
    z = -d * .22 if d < 25 else -5.5 - (d - 25) * .9
    g = 7.5 - max(0, math.hypot(x - 150, y - 38) - 26) * .35  # Generalife knoll
    z = max(z, g, -40.5)
    if d > 3:
        z += noise.noise(Vector((x * .03, y * .03, 0))) * 2.0
    if abs(x - GATE.x) < 13 and RAMP_BOTTOM.y - 10 < y < GATE.y - 6:  # keep the cuesta clear of the slope
        f = min(1, max(0, (y - RAMP_BOTTOM.y) / (GATE.y - 7 - RAMP_BOTTOM.y)))
        z = min(z, RAMP_BOTTOM.z * (1 - f) - 1.2)  # a 4 m grid interpolates: stay well under the ramp
    return z


def hill(M):
    """Smooth wooded hill (Bosque de la Alhambra), road ramp up to the gate."""
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=170, y_segments=80, size=1)
    for v in bm.verts:  # grid spans -1..1
        v.co.x, v.co.y = v.co.x * 340, 10 + v.co.y * 160
        v.co.z = ground_z(v.co.x, v.co.y)
    me = bpy.data.meshes.new("Hill")
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new("Hill", me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(M["ground"])
    # flat shading: smooth normals on this coarse grid gave speckled self-shadowing under point lights
    kit.blocks("Valley", [((0, 0, -71), (3000, 3000, 60))], M["valley"])
    # cuesta: from the slope (z=-5) up to the gate (z=0)
    a, b = RAMP_BOTTOM, Vector((GATE.x, GATE.y - 7, 0))
    L = (b - a).length
    ang = math.degrees(math.atan2(b.z - a.z, (b - a).xy.length))
    box("Ramp", (7, L + 1, .8), ((a + b) / 2 - Vector((0, 0, .4))), M["path"], bevel=0, rot=(ang, 0, 0))
    kit.blocks("Ramp_walls", [(((a.x + s * 4), (a.y + b.y) / 2, (a.z + b.z) / 2 + .2), (.8, L, 1.2)) for s in (-1, 1)], M["wall_dark"])
    box("GateApron", (9, 8, .6), (GATE.x, GATE.y - 4, -.3), M["path"], bevel=0)
    # forest: rounded tree crowns packed on the slopes
    rnd = random.Random(3)
    bm = bmesh.new()
    n = 0
    while n < 6000:
        x, y = rnd.uniform(-330, 330), rnd.uniform(-140, 165)
        z = ground_z(x, y)
        flat = abs(x) < 101 and -28 < y < 38
        esplanade = 8 < x < 78 and -78 < y  # open ground in front of the gate and Siete Suelos (cameras stand here)
        if flat or esplanade or z < -39.5 or math.hypot(x - 150, y - 38) < 24:
            continue
        r = rnd.uniform(2.6, 4.6)
        g = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r)
        sq = rnd.uniform(.75, 1.0)
        for v in g["verts"]:
            v.co = Vector((v.co.x, v.co.y, v.co.z * sq)) + Vector((x, y, z + r * .55))
        n += 1
    me = bpy.data.meshes.new("Forest")
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new("Forest", me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(M["tree"])


def generalife(M):
    """Summer palace on its own knoll to the east: white pavilions, long garden, rows of cypresses."""
    z = 7.5
    items = [((150, 46, z + 3.5), (34, 8, 7)), ((136, 32, z + 3), (8, 22, 6)), ((164, 32, z + 2.5), (6, 22, 5))]
    kit.blocks("Generalife", items, M["white"], bevel=.1)
    kit.blocks("Generalife_roofs", [((c[0], c[1], c[2] + sz[2] / 2 + .5), (sz[0] + 1, sz[1] + 1, 1)) for c, sz in items], M["roof"])
    kit.blocks("Generalife_garden", [((150, 30, z + .3), (20, 20, .6))], M["hill"])
    kit.cones("Generalife_cypress", [((x, y, z), 1.1, 8) for x in (141, 159) for y in range(22, 42, 3)], M["cypress"], verts=6)


def haze(color=(.95, .72, .55), density=.0018):
    """Depth fog: a big volume box (a world volume would be infinite in Eevee and hide the sky),
    so the far city and the foot of the Sierra fade into the warm air."""
    m = bpy.data.materials.new("haze")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    vol, out = nt.nodes.new("ShaderNodeVolumePrincipled"), nt.nodes.new("ShaderNodeOutputMaterial")
    vol.inputs["Color"].default_value = (*color, 1)
    vol.inputs["Density"].default_value = density
    vol.inputs["Anisotropy"].default_value = .5
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    box("Haze", (3000, 1650, 110), (0, 425, -15), m, bevel=0)
    scn = bpy.context.scene
    scn.eevee.volumetric_end = 2000
    scn.eevee.volumetric_tile_size = "16" if kit.PREVIEW else "8"
    scn.eevee.volumetric_samples = 24 if kit.PREVIEW else 64


def cypresses(M, extra=()):
    rnd = random.Random(5)
    pts = [(-55, 18), (-50, 22), (-45, 18), (40, 25), (45, 28), (50, 24), (-5, 30), (0, 34), (30, 0),
           (34, 4), (-70, 5), (70, 12), (75, 16), (-30, 10), (-36, 14)] + list(extra)
    items = []
    for x, y in pts:
        h = rnd.uniform(7, 11)
        items.append(((x, y, 0), 1.3, h))
    return kit.cones("Cypresses", items, M["cypress"], verts=6)


def city(M):
    """White houses with tile roofs below the hill (between the Albaicín and the Alhambra)."""
    rnd = random.Random(11)
    houses, roofs = [], []
    for _ in range(520):
        x, y = rnd.uniform(-260, 260), rnd.uniform(-300, -95)
        if -60 < x < 60 and -200 < y < -150:
            continue  # leave the Mirador de San Nicolás clear
        z = -40 if y > -140 else -40 + (-140 - y) * .25  # the Albaicín climbs towards the mirador
        w, d, h = rnd.uniform(4, 8), rnd.uniform(4, 8), rnd.uniform(3, 7)
        houses.append(((x, y, z + h / 2), (w, d, h)))
        roofs.append(((x, y, z + h + .4), (w + .6, d + .6, .8)))
    kit.blocks("City_houses", houses, M["white"])
    kit.blocks("City_roofs", roofs, M["roof"])
    kit.blocks("Albaicin_hill", [((0, -240, -50), (700, 200, 60))], M["earth"])


def sierra(M):
    rnd = random.Random(2)
    rock, snow = [], []
    for i in range(14):
        x = -1300 + i * 200 + rnd.uniform(-50, 50)
        y = rnd.uniform(1300, 1500)
        r, h = rnd.uniform(300, 420), rnd.uniform(240, 330)
        rock.append(((x, y, -60), r, h))
        f = .38
        snow.append(((x, y, -60 + h * (1 - f) - 1), r * f * 1.04, h * f + 1))
    kit.cones("Sierra_rock", rock, M["rock"], verts=5)
    kit.cones("Sierra_snow", snow, M["snow"], verts=5)


def flag(M, at, h):
    cyl("Vela_pole", .15, 5, (at.x, at.y, h + 2.5), M["pole"], verts=8)
    box("Vela_flag", (3.2, .1, 2.0), (at.x + 1.7, at.y, h + 3.8), M["flag"], bevel=0)


def nasrid(M):
    """Low palace blocks with tile roofs behind Comares, the Partal pavilion."""
    items = [((-20, 2, 4), (26, 18, 8)), ((-45, 0, 3.5), (18, 14, 7)), ((5, 28, 3), (20, 8, 6)), ((-30, 25, 3), (14, 8, 6))]
    kit.blocks("Nasrid_palaces", items, M["white"])
    roofs = [((c[0], c[1], c[2] + s[2] / 2 + .5), (s[0] + 1, s[1] + 1, 1)) for c, s in items]
    kit.blocks("Nasrid_roofs", roofs, M["roof"])


def build(broken=False, separate_siete=False, far=True):
    """Whole Alhambra scene (no sky/lights). Returns the list of Siete Suelos block objects."""
    M = mats()
    mer = []
    P = [(-88, -20), (-40, -22), (20, -21), (60, -19), (85, -10), (90, 22), (40, 34), (-30, 32), (-88, 16)]
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]
        wall(f"Wall_{i}", (*a, 0), (*b, 0), WALL_H, 1.6, M["wall"], mer)
    tower("Torre_Vela", VELA, 12, 12, 20, M, mer, 3)
    flag(M, VELA + Vector((0, 0, 0)), 20)
    tower("Torre_Comares", COMARES, 14, 14, 26, M, mer, 3)
    # (x, y, w, d, h): Alcazaba towers, Damas, Picos, Cautiva, Infantas, Cabo de la Carrera, far wall
    for i, (x, y, w, d, h) in enumerate([(-62, -20.5, 7, 7, 12), (-52, -21.5, 6, 6, 10), (0, -21.5, 7, 7, 13),
                                         (8, -21.5, 9, 8, 16), (43, -20.5, 7, 7, 12), (75, -15, 6, 6, 10),
                                         (85, -10, 8, 8, 13), (88, 8, 7, 7, 11), (62, 30, 7, 7, 12),
                                         (20, 34, 6, 6, 10), (-15, 33, 8, 7, 12), (-58, 30, 7, 7, 11)]):
        tower(f"Torre_{i}", (x, y, 0), w, d, h, M, mer, 1)
    tower("Alcazaba_keep", (-70, 4, 0), 10, 10, 18, M, mer, 2)
    tower("Alcazaba_quebrada", (-84, 6, 0), 8, 8, 15, M, mer, 1)
    blocks, _ = siete_suelos(M, broken, separate_siete)
    gate(M, mer)
    carlos_v(M)
    nasrid(M)
    kit.blocks("Merlons", mer, M["wall_dark"])
    hill(M)
    cypresses(M)
    if far:
        city(M)
        sierra(M)
        generalife(M)
    return blocks


if __name__ == "__main__":  # quick look: blender -b -P alhambra.py
    import os
    kit.scene_setup(1)
    build()
    kit.sky("sunset")
    haze()
    c = kit.cam("Cam", (20, -175, 2), (25, 0, 6), 24)
    kit.still(os.path.join(kit.out_dir("tests"), "alhambra_test.png"), 1)
