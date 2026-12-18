# Atrezo: barriles de pólvora, mecha encendida con chispas, humo, bola de fuego,
# y el Mirador de San Nicolás (banco, barandilla blanca, empedrado).
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math, random
from mathutils import Vector
from common import box, cyl, torus, ball, mat, R
import kit


def barrel(name, loc, rz=0, scale=1.0):
    """Barrel built around an Empty at its base (children use local coordinates)."""
    wood, iron = mat("barrel_wood", (.45, .26, .1), .7), mat("barrel_iron", (.15, .14, .14), .4)
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    parts = [cyl(f"{name}_body", .44, 1.0, (0, 0, .5), wood, verts=12, bevel=.03)]
    for i, z in enumerate((.12, .5, .88)):
        parts.append(torus(f"{name}_hoop{i}", .46 if i != 1 else .48, .035, (0, 0, z), iron, rot=(0, 0, 0)))
    parts.append(cyl(f"{name}_lid", .38, .04, (0, 0, 1.01), mat("barrel_lid_wood", (.35, .2, .08), .7), verts=12))
    parts.append(box(f"{name}_mark", (.3, .04, .2), (0, -.45, .55), mat("barrel_mark", (.85, .8, .7), .8), bevel=0))
    for o in parts:
        o.parent = root
    root.location = Vector(loc)
    root.rotation_euler.z = R(rz)
    root.scale = (scale,) * 3
    return root


def fuse(name, pts, segs_per_unit=12):
    """Rope fuse along pts (ground polyline). Returns list of (segment object, position) in order."""
    rope = mat("fuse_rope", (.55, .42, .25), .9)
    out = []
    P = [Vector(p) for p in pts]
    for a, b in zip(P, P[1:]):
        n = max(1, int((b - a).length * segs_per_unit))
        for i in range(n):
            p = a + (b - a) * ((i + .5) / n)
            d = b - a
            s = box(f"{name}_{len(out):03d}", (.05, (b - a).length / n * 1.05, .05), p, rope, bevel=0,
                    rot=(0, 0, math.degrees(math.atan2(-d.x, d.y))))
            out.append((s, p))
    return out


def burn(segs, t0, t1, glow=True):
    """Spark travels along the fuse from t0 to t1; burnt segments shrink to black stubs.
    Returns (spark ball, light, spark particles) so the caller can kill the flame."""
    fire = kit.emit_mat("spark_fire", (1, .5, .1), 15)
    core = ball("Spark", .12, segs[0][1], fire)
    L = kit.point("SparkLight", segs[0][1] + Vector((0, 0, .15)), 60, (1, .55, .2), .05)
    n = len(segs)
    for i, (s, p) in enumerate(segs):
        t = t0 + (t1 - t0) * i / n
        for o in (core,):
            kit.key(o, "location", t, p + Vector((0, 0, .04)))
        kit.key(L, "location", t, p + Vector((0, 0, .2)))
        kit.key(s, "scale", t - .01, (1, 1, 1))
        kit.key(s, "scale", t + .05, (.5, 1, .3))
    for fc in kit.fcurves(core) + kit.fcurves(L):
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"
    # flicker
    rnd = random.Random(1)
    t = t0
    while t < t1:
        kit.key(L.data, "energy", t, rnd.uniform(40, 90))
        kit.key(core, "scale", t, [rnd.uniform(.8, 1.4)] * 3)
        t += 1 / 12
    # sparks: small glowing cubes spraying from the core, recycled
    sparks = []
    for j in range(14):
        sp = box(f"SparkBit{j}", (.025, .025, .025), (0, 0, 0), fire, bevel=0)
        sp.parent = core
        sparks.append(sp)
        t = t0 + j * .03
        while t < t1:
            d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(.3, 1.3))).normalized() * rnd.uniform(.15, .45)
            kit.key(sp, "location", t, (0, 0, 0))
            kit.key(sp, "scale", t, (1, 1, 1))
            kit.key(sp, "location", t + .2, d)
            kit.key(sp, "scale", t + .21, (0, 0, 0))
            t += .22
    return core, L, sparks


def smoke_puffs(name, center, t0, n=8, spread=3.0, size=2.5, rise=6.0, dur=3.0, color=(.25, .23, .22), seed=4):
    m = mat(f"{name}_smoke", color, 1.0)
    rnd = random.Random(seed)
    out = []
    for i in range(n):
        st = t0 + rnd.uniform(0, dur * .4)
        c = Vector(center) + Vector((rnd.uniform(-spread, spread), rnd.uniform(-spread * .5, spread * .5), rnd.uniform(0, spread * .5)))
        o = ball(f"{name}{i}", 1.0, c, m)
        kit.key(o, "scale", st - .01, (0.001,) * 3)
        kit.key(o, "scale", st + .3, [size * .6 * rnd.uniform(.8, 1.2)] * 3)
        kit.key(o, "scale", st + dur, [size * rnd.uniform(.9, 1.4)] * 3)
        kit.key(o, "location", st, c)
        kit.key(o, "location", st + dur, c + Vector((rnd.uniform(-1, 1), 0, rise * rnd.uniform(.7, 1.2))))
        out.append(o)
    return out


def fireball(name, center, t0, size=8.0, energy=4e6):
    """Orange flash: emissive ball that swells and dies + a huge point light."""
    m = kit.emit_mat(f"{name}_fire", (1, .4, .06), 12)
    o = ball(name, 1.0, center, m)
    o.visible_shadow = False  # the light sits inside it
    kit.key(o, "scale", t0 - .02, (0.001,) * 3)
    kit.key(o, "scale", t0 + .15, [size * .7] * 3)
    kit.key(o, "scale", t0 + .5, [size] * 3)
    kit.key(o, "scale", t0 + .9, (0.001,) * 3)
    em = m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    kit.node_key(em, t0, 14)
    kit.node_key(em, t0 + .8, 3)
    L = kit.point(f"{name}_light", Vector(center), 0, (1, .5, .15), .5)  # a big soft radius among close debris = speckled shadows
    energy *= .1  # the light used to be half hidden inside the (shadow-casting) ball
    L.data.use_shadow = False  # its shadow map aliased into bright speckles on the far ground
    kit.key(L.data, "energy", t0 - .02, 0)
    kit.key(L.data, "energy", t0 + .1, energy)
    kit.key(L.data, "energy", t0 + 1.2, energy * .08)
    kit.key(L.data, "energy", t0 + 2.5, 0)
    return o, L


# ---------------- Mirador de San Nicolás ----------------
MIRADOR = Vector((0, -165, -4.5))  # bench position; the Alhambra is to +Y


def mirador():
    m = MIRADOR
    cob, white = mat("mirador_cobble", (.62, .58, .52), .9), mat("rail_white_wall", (.95, .94, .9), .6)
    kit.blocks("Mirador_floor", [((m.x, m.y - 6, m.z - .25), (30, 16, .5))], cob)
    kit.blocks("Mirador_base", [((m.x, m.y - 6, m.z - 6), (30, 16, 11))], mat("mirador_stone", (.75, .68, .58), .9))
    # white railing along the edge (toward the Alhambra)
    ry = m.y + 1.8
    posts = [((m.x + x * .45, ry, m.z + .5), (.14, .14, 1.0)) for x in range(-30, 31)]
    kit.blocks("Mirador_balusters", posts, white)
    kit.blocks("Mirador_rail", [((m.x, ry, m.z + 1.05), (28, .28, .14)), ((m.x, ry, m.z + .05), (28, .3, .1))], white)
    for x in (-13.5, -6.75, 0, 6.75, 13.5):
        kit.blocks(f"Mirador_pillar{x}", [((m.x + x, ry, m.z + .6), (.4, .4, 1.2))], white)
    # bench (faces -Y, back toward the railing)
    wood, iron = mat("bench_wood", (.48, .28, .12), .6), mat("bench_iron", (.12, .12, .13), .4)
    seat = .36 - .16
    kit.blocks("Bench_seat", [((m.x + 0, m.y + .1 + i * .17 - .17, m.z + seat), (2.6, .14, .07)) for i in range(3)], wood)
    kit.blocks("Bench_back", [((m.x, m.y + .4, m.z + seat + .3 + i * .18), (2.6, .07, .13)) for i in range(3)], wood)
    kit.blocks("Bench_legs", [((m.x + x, m.y + .1, m.z + seat / 2), (.08, .5, seat)) for x in (-1.1, 1.1)] +
               [((m.x + x, m.y + .43, m.z + seat + .3), (.08, .06, .7)) for x in (-1.1, 1.1)], iron)
    # a couple of whitewashed walls and a church corner behind the camera side
    kit.blocks("Mirador_walls", [((m.x - 14, m.y - 10, m.z + 2.5), (3, 6, 5)), ((m.x + 15, m.y - 9, m.z + 3), (4, 8, 6))], mat("albaicin_white_wall", (.95, .93, .88), .8))
    kit.blocks("Mirador_pots", [((m.x + x, m.y + 1.2, m.z + .25), (.5, .5, .5)) for x in (-4, 3.5)], mat("pot_terracotta", (.7, .3, .15), .8))
    kit.blocks("Mirador_geraniums", [((m.x + x, m.y + 1.2, m.z + .65), (.6, .6, .35)) for x in (-4, 3.5)], mat("geranium", (.85, .1, .2), .8))
    return m
