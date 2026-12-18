# Personajes de bloques (rig copiado de PuebloReglas/common.py):
#   don_paco()   narrador fijo: abuelo granadino, boina, bigote blanco, chaqueta de punto granate, bastón
#   soldado(v)   soldado francés de 1812, 4 variantes (casaca azul, pantalón blanco, chacó negro, fusil)
#   jose()       José García, cabo de inválidos: uniforme marrón gastado, canoso, muleta y pata de palo
#   turista(v)   turistas de hoy, 4 variantes
# Todos miran a -Y. Cada build() devuelve el armature (Root en el suelo, x/y en el origen).
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from common import humanoid, box, cyl, torus, ball, mat, pose, face, attach, R
import kit


def _mustache(name, arm, g, m, wide=1.0):
    s = g.hs[0] / .8
    cz, f = g.hc[2], g.front
    box(f"{name}_nose", (.12 * s, .1, .14 * s), (0, f - .04, cz - .03 * s), "skin", arm, "Head", bevel=.03)
    box(f"{name}_mustache", (.4 * s * wide, .07, .09 * s), (0, f - .05, cz - .11 * s), m, arm, "Head", bevel=.03)


def _hair_sides(name, arm, g, m, top=False):
    hw, hd, hh = g.hs
    cz = g.hc[2]
    for S, sx in (("L", 1), ("R", -1)):
        box(f"{name}_hair{S}", (.06, hd * .75, hh * .45), (sx * (hw / 2 + .02), .05, cz + .05), m, arm, "Head", bevel=.02)
    box(f"{name}_hairBack", (hw + .04, .08, hh * .6), (0, hd / 2 + .02, cz + .05), m, arm, "Head", bevel=.02)
    if top:
        box(f"{name}_hairTop", (hw + .04, hd + .04, .12), (0, 0, g.top + .02), m, arm, "Head", bevel=.04)


# ---------------- Don Paco ----------------
def don_paco(name="Paco"):
    wool = mat("paco_cardigan_wool", (.45, .06, .1), .95)
    arm, g = humanoid(name, dict(
        leg_h=.72, leg_w=.27, leg_d=.32, leg_x=.16, torso=(.72, .44, .74), head=(.78, .74, .74),
        arm_w=.21, arm_len=.72, top=wool, legs=mat("paco_pants", (.25, .24, .23), .8),
        shoes=mat("paco_shoe", (.08, .05, .03), .4)))
    white, beret = mat("paco_white_hair", (.92, .92, .9), .8), mat("paco_beret_wool", (.16, .16, .18), .95)
    n, f, t = g.neck, g.front, g.top
    _mustache(name, arm, g, white, 1.15)
    _hair_sides(name, arm, g, white)
    cyl(f"{name}_beret", g.hs[0] * .66, .14, (0, .03, t + .02), beret, arm, "Head", sz=(1, 1, 1), rot=(-6, 4, 0), bevel=.05)
    cyl(f"{name}_beretTab", .04, .08, (0, .03, t + .12), beret, arm, "Head", verts=8)
    box(f"{name}_collar", (.24, .04, .2), (0, -g.hs[1] * .3 - .02, n - .1), mat("paco_shirt", (.92, .9, .85), .6), arm, "Torso", bevel=.02, rot=(0, 45, 0))
    for i in range(4):
        cyl(f"{name}_button{i}", .03, .03, (0, -.23, n - .3 - i * .13), mat("paco_button", (.85, .75, .5), .3), arm, "Torso", rot=(90, 0, 0), verts=8)
    for S, sx in (("L", 1), ("R", -1)):  # pockets
        box(f"{name}_pocket{S}", (.18, .03, .14), (sx * .18, -.23, g.hip + .16), mat("paco_pocket_wool", (.38, .05, .08), .95), arm, "Torso", bevel=.02)
    # cane in the left hand
    hx, hz = g.sx, g.wrist
    wood = mat("paco_cane_wood", (.3, .16, .07), .5)
    cyl(f"{name}_cane", .035, hz + .05, (hx, -.08, (hz + .05) / 2), wood, arm, "ElbowL", verts=10)
    box(f"{name}_caneHandle", (.06, .22, .06), (hx, -.16, hz + .07), wood, arm, "ElbowL", bevel=.025)
    arm["height"] = t + .16
    arm["seat"] = .72 * .5  # hip height when seated
    return arm


def sit(arm, frame=None):
    """Seated on a bench: thighs forward, shins down. Root sinks so the hip lands on the seat."""
    pose(arm, {"HipL": (-90, 0, 0), "HipR": (-90, 0, 0), "KneeL": (90, 0, 0), "KneeR": (90, 0, 0)}, frame)


# ---------------- soldados franceses ----------------
SOLDIER_VARIANTS = [  # skin, mustache, plume, scale
    ((1.0, .78, .6), None, (.8, .05, .05), 1.0),
    ((.9, .66, .48), (.2, .12, .06), (.95, .95, .95), 1.04),
    ((1.0, .82, .68), (.55, .3, .12), (.8, .05, .05), .97),
    ((.82, .58, .42), (.08, .06, .05), (.1, .5, .15), 1.02),
]


def soldado(v=0, name=None):
    skin, must, plume, sc = SOLDIER_VARIANTS[v % 4]
    name = name or f"Soldado{v}"
    sk = mat(f"skin_soldier{v}", skin, .6)
    arm, g = humanoid(name, dict(
        leg_h=.74, leg_w=.26, leg_d=.3, leg_x=.15, torso=(.66, .4, .76), head=(.74, .7, .7),
        arm_w=.2, arm_len=.74, top=mat("fr_coat", (.1, .17, .5), .7), legs=mat("fr_trousers", (.92, .9, .86), .7),
        shoes=mat("fr_boots", (.05, .05, .05), .3), skin=sk, eye=.95))
    t, f, n = g.top, g.front, g.neck
    red, white, brass = mat("fr_red", (.75, .06, .05), .6), mat("fr_belt", (.95, .94, .9), .5), mat("fr_brass", (.9, .7, .25), .25)
    shako = mat("fr_shako", (.03, .03, .035), .35)
    cyl(f"{name}_shako", g.hs[0] * .5, .5, (0, 0, t + .23), shako, arm, "Head", sz=(1, .95, 1), verts=16)
    cyl(f"{name}_shakoTop", g.hs[0] * .54, .06, (0, 0, t + .48), shako, arm, "Head", verts=16)
    box(f"{name}_visor", (.42, .2, .05), (0, f - .05, t + .02), shako, arm, "Head", bevel=.02, rot=(-15, 0, 0))
    box(f"{name}_plate", (.18, .03, .18), (0, f + .08, t + .24), brass, arm, "Head", bevel=.02)
    cyl(f"{name}_plume", .08, .3, (0, -.05, t + .65), mat(f"fr_plume{v}", plume, .8), arm, "Head", verts=10)
    box(f"{name}_collar", (g.hs[0] * .9, .44, .14), (0, 0, n - .02), red, arm, "Torso", bevel=.03)
    for S, sx in (("L", 1), ("R", -1)):
        box(f"{name}_belt{S}", (.1, .03, 1.0), (0, -.215, n - .4), white, arm, "Torso", bevel=0, rot=(0, sx * 32, 0))
        box(f"{name}_cuff{S}", (.24, .25, .1), (sx * g.sx, 0, g.wrist + .1), red, arm, f"Elbow{S}", bevel=.02)
        box(f"{name}_epaulet{S}", (.26, .3, .06), (sx * g.sx, 0, n), red, arm, "Torso", bevel=.02)
    for i in range(3):
        cyl(f"{name}_button{i}", .025, .03, (0, -.215, n - .3 - i * .15), brass, arm, "Torso", rot=(90, 0, 0), verts=8)
    if must:
        _mustache(name, arm, g, mat(f"fr_mustache{v}", must, .8))
    else:
        s = g.hs[0] / .8
        box(f"{name}_nose", (.12 * s, .1, .14 * s), (0, f - .04, g.hc[2] - .03 * s), sk, arm, "Head", bevel=.03)
    # musket on the right shoulder
    hx = -g.sx
    wood, steel = mat("musket_wood", (.38, .2, .08), .5), mat("musket_steel", (.55, .56, .6), .25)
    box(f"{name}_stock", (.1, .14, .9), (hx, -.12, g.wrist + .3), wood, arm, "ElbowR", bevel=.02)
    cyl(f"{name}_barrel", .03, 1.3, (hx, -.12, g.wrist + 1.3), steel, arm, "ElbowR", verts=8)
    cyl(f"{name}_bayonet", .015, .4, (hx, -.12, g.wrist + 2.15), steel, arm, "ElbowR", verts=6)
    pose(arm, {"ShoulderR": (-10, 0, 0), "ElbowR": (-70, 0, 0)})
    arm.scale = (sc,) * 3
    arm["height"] = (t + .7) * sc
    return arm


def hide_musket(arm):
    for o in arm.children_recursive:
        if any(k in o.name for k in ("_stock", "_barrel", "_bayonet")):
            o.hide_render = o.hide_viewport = True


# ---------------- José García ----------------
def jose(name="Jose", torch=True):
    sk = mat("skin_jose", (.95, .72, .55), .65)
    coat = mat("jose_coat_wool", (.4, .27, .15), .95)
    arm, g = humanoid(name, dict(
        leg_h=.7, leg_w=.26, leg_d=.3, leg_x=.15, torso=(.68, .42, .74), head=(.76, .72, .72),
        arm_w=.2, arm_len=.72, top=coat, legs=mat("jose_trousers", (.5, .43, .32), .9),
        shoes=mat("jose_boots", (.12, .08, .05), .5), skin=sk))
    grey = mat("jose_grey_hair", (.72, .72, .72), .85)
    t, f, n = g.top, g.front, g.neck
    _mustache(name, arm, g, grey, 1.0)
    _hair_sides(name, arm, g, grey, top=True)
    cap = mat("jose_cap_wool", (.3, .2, .1), .95)
    box(f"{name}_cap", (g.hs[0] * .95, g.hs[1] * .9, .2), (0, .04, t + .13), cap, arm, "Head", bevel=.05, rot=(-5, 0, 0))
    box(f"{name}_capBand", (g.hs[0] * .97, g.hs[1] * .92, .07), (0, .04, t + .06), mat("jose_red", (.55, .1, .07), .8), arm, "Head", bevel=.02)
    box(f"{name}_belt", (.72, .46, .1), (0, 0, g.hip + .08), mat("jose_belt", (.15, .1, .06), .5), arm, "Torso", bevel=.02)
    patch = mat("jose_patch_wool", (.3, .22, .14), .95)
    box(f"{name}_patch", (.16, .03, .14), (.16, -.22, n - .35), patch, arm, "Torso", bevel=.01, rot=(0, 12, 0))
    for i in range(4):
        cyl(f"{name}_button{i}", .025, .03, (0, -.22, n - .2 - i * .14), mat("jose_brass", (.6, .48, .2), .5), arm, "Torso", rot=(90, 0, 0), verts=8)
    # wooden peg leg (right): hide the boot, add a tapered peg
    for o in arm.children:
        if o.name == f"{name}_shoeR":
            o.hide_render = o.hide_viewport = True
    wood = mat("jose_wood", (.42, .27, .12), .6)
    cyl(f"{name}_peg", .07, .3, (-.15, 0, .15), wood, arm, "KneeR", verts=8)
    # crutch under the left arm
    cw = mat("crutch_wood", (.5, .33, .15), .6)
    hx = g.sx + .08
    cyl(f"{name}_crutch", .04, n - .1, (hx, .02, (n - .1) / 2), cw, arm, "ShoulderL", verts=8)
    box(f"{name}_crutchTop", (.08, .3, .06), (hx, .02, n - .1), cw, arm, "ShoulderL", bevel=.02)
    if torch:
        hx, hz = -g.sx, g.wrist
        cyl(f"{name}_torch", .05, .8, (hx, -.06, hz + .2), wood, arm, "ElbowR", verts=8)
        fl = ball(f"{name}_flame", .16, (hx, -.06, hz + .68), kit.emit_mat("torch_flame", (1, .45, .08), 25), arm, "ElbowR")
        fl.scale = (1, 1, 1.5)
        L = kit.point(f"{name}_torchLight", (0, 0, 0), 120, (1, .5, .18), .2)
        L.parent, L.parent_type, L.parent_bone = fl, "OBJECT", ""
        L.location = (0, 0, .15)
        pose(arm, {"ShoulderR": (-35, 0, 0), "ElbowR": (-40, 0, 0)})
    arm["height"] = t + .26
    return arm


# ---------------- turistas ----------------
TOURISTS = [  # shirt, shorts, cap, skin, backpack
    ((.95, .78, .1), (.2, .35, .65), (.9, .2, .2), (1.0, .8, .65), (.2, .5, .3)),
    ((.2, .6, .85), (.85, .8, .65), None, (.85, .6, .42), (.8, .3, .1)),
    ((.95, .45, .6), (.25, .25, .3), (.95, .95, .95), (1.0, .85, .72), None),
    ((.3, .75, .4), (.7, .6, .45), (.15, .25, .6), (.55, .36, .25), (.15, .15, .2)),
]


def turista(v=0, name=None):
    shirt, shorts, capc, skin, pack = TOURISTS[v % 4]
    name = name or f"Turista{v}"
    sk = mat(f"skin_tourist{v}", skin, .6)
    arm, g = humanoid(name, dict(
        leg_h=.7, leg_w=.25, leg_d=.3, leg_x=.15, torso=(.66, .4, .7), head=(.74, .7, .7),
        arm_w=.2, arm_len=.7, top=mat(f"tee{v}", shirt, .8), sleeve=mat(f"tee{v}", shirt, .8),
        legs=mat(f"shorts{v}", shorts, .8), lower_legs=sk, shoes=mat("sneaker", (.95, .95, .95), .5), skin=sk))
    t, f = g.top, g.front
    if capc:
        cm = mat(f"cap_{v}", capc, .8)
        box(f"{name}_cap", (g.hs[0] * .98, g.hs[1] * .95, .16), (0, 0, t + .06), cm, arm, "Head", bevel=.05)
        box(f"{name}_capVisor", (.5, .3, .04), (0, f - .12, t + .0), cm, arm, "Head", bevel=.02)
    else:
        _hair_sides(name, arm, g, mat(f"hair_tourist{v}", (.15, .08, .04), .8), top=True)
    if pack:
        box(f"{name}_backpack", (.5, .26, .55), (0, .33, g.neck - .35), mat(f"pack{v}", pack, .7), arm, "Torso", bevel=.06)
    if v % 2:  # phone in hand
        box(f"{name}_phone", (.1, .03, .2), (-g.sx, -.1, g.wrist), mat("phone", (.05, .05, .07), .2), arm, "ElbowR", bevel=.01)
    arm["height"] = t + .2
    return arm


if __name__ == "__main__":  # line-up check: blender -b -P personajes.py
    kit.scene_setup(1)
    kit.sky("sunset")
    kit.blocks("Floor", [((0, 0, -.05), (40, 40, .1))], mat("plaza_cobble", (.6, .55, .5), .9))
    for i, a in enumerate([don_paco(), soldado(0), soldado(1), soldado(2), soldado(3), jose(), turista(0), turista(1)]):
        a.location.x = (i - 3.5) * 1.5
    kit.point("Fill", (0, -6, 4), 1500, (1, .9, .8), 2)
    kit.cam("Cam", (0, -24, 2.2), (0, 0, 1.4), 40)
    kit.still(os.path.join(kit.out_dir("tests"), "lineup.png"), 1)
