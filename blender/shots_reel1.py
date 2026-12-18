# Reel 1 "El cabo que salvó la Alhambra": 12 planos + portada.
#   blender -b -P shots_reel1.py -- s03            -> one shot (clip + keyframe PNG)
#   blender -b -P shots_reel1.py -- s03 --still    -> keyframe PNG only
#   blender -b -P shots_reel1.py -- portada
# FINAL=1 in the environment renders 1080x1920 final quality (sNN.mp4); otherwise 540x960 preview (sNN_preview.mp4).
# Framing rule: keep the top third for the title, the central-low band free for subtitles.
import os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import kit, alhambra, personajes as P, props, placa
from kit import cam, move, cut, key, fr, dof
from common import pose, face, mat, dup_char, R
from alhambra import SIETE, GATE, RAMP_BOTTOM

V = Vector


def env(sky="sunset", broken=False, separate=False, far=True):
    blocks = alhambra.build(broken, separate, far)
    kit.sky(sky)
    if far:
        alhambra.haze(*({"night": [(.35, .4, .6), .0012], "day": [(.85, .9, 1), .0012]}.get(sky, [])))
    return blocks


def ramp_z(y):
    a, b = RAMP_BOTTOM, V((GATE.x, GATE.y - 7, 0))
    f = min(1, max(0, (y - a.y) / (b.y - a.y)))
    return a.z + (b.z - a.z) * f


def explode(blocks, t0, seed=9, until=4.0):
    """Blocks above a ragged line fly out ballistically, land on the hill and shrink away inside the smoke,
    leaving the broken stump; a fireball, smoke and a low dust cloud from the middle."""
    rnd = random.Random(seed)
    c = SIETE + V((0, 0, 9))
    gone = t0  # when the last fragment has vanished
    for o in blocks:
        p0 = o.location.copy()
        if p0.z < 6 + (2 if rnd.random() < .4 else 0):
            continue
        d = (p0 - c)
        d.z = 0
        d = d.normalized() if d.length > .01 else V((0, -1, 0))
        v = d * rnd.uniform(5, 13) + V((rnd.uniform(-2, 2), -abs(rnd.uniform(0, 4)), rnd.uniform(6, 15)))
        w = V((rnd.uniform(-8, 8), rnd.uniform(-8, 8), rnd.uniform(-8, 8)))
        fade = t0 + rnd.uniform(1.1, 1.7)  # starts shrinking here, gone .45 s later
        key(o, "location", t0 - .02, p0)
        key(o, "rotation_euler", t0 - .02, (0, 0, 0))
        key(o, "scale", fade, (1, 1, 1))
        key(o, "scale", fade + .45, (0, 0, 0))
        t = 0.0
        while t0 + t <= fade + .5:
            p = p0 + v * t + V((0, 0, -9.8 * t * t / 2))
            gz = alhambra.ground_z(p.x, p.y) + 1.0
            if p.z < gz:  # lands: stays on the ground until it has shrunk
                p.z = gz
                key(o, "location", t0 + t, p)
                break
            key(o, "location", t0 + t, p)
            key(o, "rotation_euler", t0 + t, w * min(t, 1.2))
            t += 1 / 12
        gone = max(gone, fade + .45)
    assert gone <= until - 30 / 24 or until < t0 + 3, "fragments must be gone 30 frames before the shot ends"
    props.fireball("Boom", c, t0, size=5, energy=2e6)
    props.smoke_puffs("BoomSmoke", c, t0 + .2, n=14, spread=5, size=4.5, rise=10, dur=3.5, color=(.18, .16, .15))
    props.smoke_puffs("BoomDust", SIETE + V((0, -6, 1.5)), t0 + .5, n=12, spread=9, size=4, rise=3, dur=4, color=(.42, .3, .22), seed=8)


# ---------------------------------------------------------------- shots
def s01():
    """Gancho: push-in rápido a la Alhambra al atardecer, destello naranja tras la torre."""
    kit.scene_setup(3)
    env("sunset")
    c = cam("A", (25, -150, 6), (40, 0, 14), 30)
    move(c, 0, 3, ((25, -150, 6), (40, 0, 16)), ((48, -68, 3), (58, -17, 13)))
    for i, (o, sz) in enumerate([((3, 14, 9), 11), ((-4, 16, 13), 8), ((8, 15, 15), 7), ((1, 18, 19), 6)]):
        props.fireball(f"Flash{i}", SIETE + V(o), 2.0 + i * .06, size=sz, energy=3e6 if i == 0 else 0)
    kit.shake(c, 2.05, 2.9, 1.0)
    return 2.3


def paco_on_bench(expr="neutral"):
    m = props.mirador()
    p = P.don_paco()
    P.sit(p)
    p.location = (m.x, m.y + .12, m.z - .325)
    face(p, expr)
    return m, p


def s02():
    """Don Paco en el banco de San Nicolás mira a cámara y se inclina: va a contar un secreto."""
    kit.scene_setup(4)
    env("sunset")
    m, p = paco_on_bench()
    head = V((m.x, m.y, m.z + 1.55))
    a = cam("A", head + V((1.2, -7.5, -.3)), head + V((0, 0, -.3)), 40)
    move(a, 0, 2, (head + V((1.2, -7.5, -.3)), head + V((0, 0, -.3))), (head + V((1.0, -6.4, -.25)), head + V((0, 0, -.3))))
    b = cam("B", head + V((-.5, -4.6, 0)), head + V((0, 0, -.15)), 50)
    move(b, 2, 4, (head + V((-.5, -4.6, 0)), head + V((0, 0, -.15))), (head + V((-.4, -3.8, 0)), head + V((0, -.3, -.12))))
    cut(2, b)
    dof(b, 4.0, 2.8)
    kit.blink(p, .7)
    pose(p, {"Torso": (0, 0, 0), "Neck": (0, 0, 0), "ShoulderR": (0, 0, 0), "ElbowR": (0, 0, 0)}, fr(1.1))
    pose(p, {"Torso": (22, 0, 0), "Neck": (-14, 0, 0), "ShoulderR": (-75, 0, -20), "ElbowR": (-70, 0, 0)}, fr(2.1))
    pose(p, {"Torso": (26, 0, 0), "Neck": (-16, 8, 0), "ShoulderR": (-80, 0, -22), "ElbowR": (-75, 0, 0)}, fr(4))
    face(p, "neutral", fr(1))
    face(p, "happy", fr(2.4))
    kit.blink(p, 3.3)
    return 2.8


def soldiers(n=8):
    base = [P.soldado(v) for v in range(4)]
    out = list(base)
    while len(out) < n:
        out.append(dup_char(base[len(out) % 4], f"SoldadoC{len(out)}"))
    return out


def s03():
    """1812: soldados franceses marchan por la cuesta hacia la Puerta de la Justicia."""
    kit.scene_setup(10.5)  # matches the narration (Año 1812 ... nada en pie)
    env("sunset")
    S = [P.soldado(i % 4, f"Soldado{i}") for i in range(8)]
    for i, s in enumerate(S):
        row, col = i // 2, i % 2
        x = GATE.x + (-.9 if col else .9)
        y0 = RAMP_BOTTOM.y - 2 - row * 1.8
        y1 = y0 + 18
        kit.walk(s, 0, 10.5, (x, y0, ramp_z(y0) if y0 > RAMP_BOTTOM.y else RAMP_BOTTOM.z),
                 (x, y1, ramp_z(y1)), step=.5, swing=24)
    a = cam("A", (GATE.x + 4.5, -36, 1.2), (GATE.x, -50, -3), 30)
    move(a, 0, 5, ((GATE.x + 4.5, -36, 1.2), (GATE.x, -50, -3.2)), ((GATE.x + 4, -38.5, .6), (GATE.x, -48, -3.0)))
    b = cam("B", (GATE.x - 1.5, -62, -3.0), (GATE.x, -21, 7), 28)
    move(b, 5, 10.5, ((GATE.x - 1.5, -64, -3.0), (GATE.x, -21, 7)), ((GATE.x - 1, -55, -2.4), (GATE.x, -21, 7.5)))
    cut(5, b)
    return 2.2


def carriers(n=2):
    out = []
    for i in range(n):
        s = P.soldado(i + 1, f"Carrier{i}")
        P.hide_musket(s)
        b = props.barrel(f"Carried{i}", (0, 0, 0), scale=.8)
        b.parent = s
        b.location, b.rotation_euler = (0, -.62, 1.15), (R(90), 0, R(90))
        out.append(s)
    return out


def s04():
    """Soldados meten barriles de pólvora en la torre; primer plano de un barril."""
    kit.scene_setup(5)
    env("night", far=True)
    door = V((SIETE.x, SIETE.y - 4.1, 0))
    for i, (dx, dy, z) in enumerate([(1.8, -.8, 0), (2.7, -.6, 0), (2.2, -.7, 1.0), (-1.9, -.7, 0), (.3, 1.0, 0)]):
        props.barrel(f"Stack{i}", door + V((dx, dy, z)), rz=i * 23)
    hero = props.barrel("Hero", door + V((1.2, -2.2, 0)), rz=10)
    segs = props.fuse("Fuse", [door + V((1.2, -2.2, .02)) + V((0, -.42, 0)), door + V((.3, -4.5, .03)), door + V((-2, -7, .03))])
    C = carriers(2)
    arms = {"ShoulderL": (-65, 0, 0), "ShoulderR": (-65, 0, 0), "ElbowL": (-30, 0, 0), "ElbowR": (-30, 0, 0)}
    kit.walk(C[0], 0, 2.6, door + V((-6, -6, 0)), door + V((0, -.5, 0)), step=.55, arms=arms)
    kit.walk(C[1], 0, 2.6, door + V((-9.5, -7.8, 0)), door + V((-3, -2.6, 0)), step=.55, arms=arms)
    lamp = kit.point("Lantern", door + V((-2.4, -1.5, 2.6)), 600, (1, .6, .25), .3)
    props.ball("LanternGlass", .18, door + V((-2.4, -1.2, 2.5)), kit.emit_mat("lantern_glow", (1, .6, .2), 20))
    a = cam("A", door + V((-5, -13, 2.4)), door + V((-1.5, -1, 2.6)), 28)
    move(a, 0, 2.5, (door + V((-5, -13, 2.4)), door + V((-1.5, -1, 2.6))), (door + V((-4.2, -11.5, 2.2)), door + V((-1, -1, 2.5))))
    hb = hero.location
    b = cam("B", hb + V((-1.6, -4.4, 1.0)), hb + V((0, 0, .9)), 45)
    move(b, 2.5, 5, (hb + V((-1.6, -4.4, 1.0)), hb + V((0, 0, .9))), (hb + V((-1.1, -3.2, .8)), hb + V((0, 0, .75))))
    dof(b, 3.4, 2.0)
    cut(2.5, b)
    return 1.5


def fuse_scene(sky="night"):
    """Stone floor at the foot of the tower with a long fuse; returns segments and the tower door."""
    env(sky, far=False)
    door = V((SIETE.x, SIETE.y - 4.1, 0))
    props.barrel("Hero", door + V((1.2, -2.2, 0)), rz=10)
    pts = [door + V((1.2, -2.65, .03)), door + V((.3, -4.5, .03)), door + V((-1.2, -6.5, .03)), door + V((-2.4, -9, .03)), door + V((-4.5, -11, .03))]
    segs = props.fuse("Fuse", pts)
    segs.reverse()  # the spark runs from the far end toward the barrels
    kit.point("Moonfill", door + V((-6, -14, 6)), 300, (.5, .6, 1), 3)
    kit.blocks("Fuse_floor", [((door.x - 1, door.y - 7, .01), (14, 14, .02))], mat("plaza_cobble", (.5, .46, .42), .9))
    return door, segs


def s05():
    """Primer plano de la mecha encendida avanzando con chispas, de noche."""
    kit.scene_setup(3)
    door, segs = fuse_scene()
    half = len(segs) // 2
    props.burn(segs[:half], 0, 3.2)
    p = [s[1] for s in segs]
    a = cam("A", p[3] + V((1.8, -1.3, .6)), p[3], 55)
    move(a, 0, 1.5, (p[3] + V((1.8, -1.3, .6)), p[3] + V((0, 0, .1))), (p[int(half * .47)] + V((1.6, -1.2, .5)), p[int(half * .47)] + V((0, 0, .1))), "LINEAR")
    dof(a, 2.3, 1.4)
    q = p[half - 1]
    b = cam("B", q + (q - p[0]).normalized() * 2.4 + V((.3, 0, .35)), p[int(half * .6)], 35)
    move(b, 1.5, 3, (q + (q - p[0]).normalized() * 2.4 + V((.3, 0, .35)), p[int(half * .55)]),
         (q + (q - p[0]).normalized() * 1.8 + V((.3, 0, .3)), p[int(half * .8)]))
    dof(b, 2.4, 1.4)
    cut(1.5, b)
    return 1.0


def s06():
    """La Torre de los Siete Suelos explota: bloques volando, humo, luz naranja."""
    kit.scene_setup(6)
    blocks = env("night", separate=True)
    explode(blocks, 1.2, until=6)
    a = cam("A", (48, -54, -2.5), (62, -17, 9), 30)
    move(a, 0, 3, ((48, -54, -2.5), (62, -17, 9)), ((50, -50, -2.3), (62, -17, 10)))
    kit.shake(a, 1.25, 2.6, 2.0)
    b = cam("B", (55, -33, 1.2), (62, -17, 10), 22)
    move(b, 3, 6, ((55, -33, 1.2), (62, -17, 11)), ((56, -31, 1.0), (62, -17, 8)))
    kit.shake(b, 3.0, 3.8, .8, 3)
    kit.point("Embers", SIETE + V((0, -5, 6)), 2e4, (1, .4, .1), 4).data.use_shadow = False
    cut(3, b)
    return 1.6


def corridor():
    wall, cob = mat("alh_wall", (.74, .36, .21), .85), mat("path_cobble", (.62, .5, .38), .9)
    kit.blocks("Corr_walls", [((x, 10, 3), (1.4, 50, 6)) for x in (-3, 3)], wall)
    mer = []
    for x in (-3, 3):
        alhambra.merlons(mer, (x, -15, 0), (x, 35, 0), 6, .7)
    kit.blocks("Corr_merlons", mer, mat("alh_wall_dark", (.55, .25, .15), .9))
    kit.blocks("Corr_floor", [((0, 10, -.05), (8, 50, .1))], cob)
    kit.blocks("Corr_tower", [((0, 40, 7), (12, 6, 14))], wall)
    kit.point("FarGlow", (0, 34, 9), 4000, (1, .45, .15), 4)  # the fire behind, far away
    kit.point("Moonfill", (0, -10, 12), 600, (.5, .6, 1), 5)


def s07():
    """José García cojea a toda prisa entre muros, de noche, con antorcha."""
    kit.scene_setup(6)
    kit.sky("night")
    corridor()
    j = P.jose()
    kit.walk(j, 0, 6, (.3, 20, 0), (-.2, 2, 0), step=.42, swing=26, limp=True,
             arms={"ShoulderR": (-35, 0, 0), "ElbowR": (-40, 0, 0)})
    a = cam("A", (.4, 10, 1.3), (.2, 18, 1.7), 30)
    move(a, 0, 3, ((.4, 13.5, 1.3), (.2, 20, 1.8)), ((.4, 8.5, 1.3), (.1, 15, 1.8)), "LINEAR")
    b = cam("B", (2.0, 7.8, 1.9), (0, 10.5, 1.8), 26)
    move(b, 3, 6, ((2.0, 8.6, 1.9), (0, 11.0, 1.8)), ((2.0, 1.5, 1.9), (0, 3.9, 1.7)), "LINEAR")
    cut(3, b)
    return 1.2


def s08():
    """Primer plano de sus manos cortando la mecha: la chispa se apaga."""
    kit.scene_setup(4)
    door, segs = fuse_scene()
    k = int(len(segs) * .7)
    core, L, sparks = props.burn(segs[int(len(segs) * .55):k], 0, 2.0)
    for o in [core] + sparks:
        key(o, "scale", 2.05, (0, 0, 0))
    key(L.data, "energy", 2.02, 30)
    key(L.data, "energy", 2.15, 0)
    props.smoke_puffs("Puff", segs[k][1] + V((0, 0, .1)), 2.05, n=5, spread=.12, size=.18, rise=.6, dur=1.6, color=(.45, .43, .42))
    # José's hand (sleeve + hand + thumb) comes down and pinches the spark
    sk, coat = mat("skin_jose", (.95, .72, .55), .65), mat("jose_coat_wool", (.4, .27, .15), .95)
    arm = props.box("Hand_sleeve", (.26, .26, .9), (0, 0, .62), coat, bevel=.04)
    props.box("Hand_palm", (.2, .22, .2), (0, 0, .08), sk, bevel=.05).parent = arm
    props.box("Hand_thumb", (.07, .08, .12), (-.12, -.07, .1), sk, bevel=.02).parent = arm
    tgt = segs[k][1]
    key(arm, "location", 0, tgt + V((-.6, .4, 1.6)))
    key(arm, "location", 1.6, tgt + V((-.15, .1, .5)))
    key(arm, "location", 2.0, tgt + V((0, 0, .02)))
    key(arm, "location", 4.0, tgt + V((0, 0, .02)))
    for i in range(3):
        props.box(f"Hand_finger{i}", (.05, .06, .14), (.07 - i * .07, -.04, -.06), sk, bevel=.02).parent = arm
    key(arm, "rotation_euler", 0, (R(-30), R(60), 0))
    key(arm, "rotation_euler", 2.0, (R(-10), R(45), 0))
    torch = kit.point("TorchAbove", tgt + V((.8, -.3, 1.6)), 90, (1, .5, .18), .2)
    p0 = segs[int(len(segs) * .55)][1]
    a = cam("A", p0 + V((2.0, -1.6, .7)), (p0 + tgt) / 2, 40)
    move(a, 0, 1.8, (p0 + V((2.0, -1.6, .7)), (p0 + tgt) / 2), (p0 + V((1.8, -1.5, .6)), tgt + (p0 - tgt) * .3))
    dof(a, 2.6, 1.6)
    b = cam("B", tgt + V((1.3, -1.9, 1.0)), tgt + V((0, 0, .25)), 40)
    move(b, 1.8, 4, (tgt + V((1.3, -1.9, 1.0)), tgt + V((0, 0, .25))), (tgt + V((1.0, -1.5, .8)), tgt + V((0, 0, .2))))
    dof(b, 2.3, 2.0)
    cut(1.8, b)
    return 2.3


def s09():
    """Amanecer: la Alhambra en pie, la torre rota humeando; José García de espaldas."""
    kit.scene_setup(5)
    env("dawn", broken=True)
    for w in range(3):
        props.smoke_puffs(f"Ruin{w}", SIETE + V((0, 0, 7)), -1.5 + w * 1.8, n=6, spread=3, size=3.2, rise=12, dur=4.5, color=(.42, .4, .4), seed=w)
    j = P.jose(torch=False)
    j.location = (46, -27, 0)
    j.rotation_euler.z = math.atan2(-(SIETE.x - 46), SIETE.y + 27) + math.pi
    pose(j, {"Torso": (6, 0, 0), "Neck": (-8, 0, 0)})
    pose(j, {"Neck": (-8, 0, 0)}, fr(0))
    pose(j, {"Neck": (-12, 0, 6)}, fr(5))
    a = cam("A", (38, -40, 4), (58, -17, 6), 28)
    move(a, 0, 2.5, ((38, -40, 4), (58, -17, 6)), ((40, -37, 3.4), (59, -17, 6)))
    jh = V((46, -27, 2.1))
    away = (jh - SIETE).normalized()
    away.z = 0
    side = V((-away.y, away.x, 0)) * .35
    b = cam("B", jh + away * 4.5 + side + V((0, 0, .5)), SIETE + V((0, 0, 5)), 40)
    move(b, 2.5, 5, (jh + away * 4.5 + side + V((0, 0, .5)), SIETE + V((0, 0, 5))), (jh + away * 3.6 + side + V((0, 0, .4)), SIETE + V((0, 0, 4.5))))
    cut(2.5, b)
    return 3.5


def s10():
    """Hoy: turistas de bloques entrando en los palacios, día soleado."""
    kit.scene_setup(3)
    env("day")
    door = V((-10, -7, 0))
    props.box("Palace_door", (2.6, .3, 3.6), door + V((0, -.1, 1.8)), mat("alh_window", (.08, .04, .03), .9), bevel=0)
    tiles = [mat(f"azulejo{i}", c, .2) for i, c in enumerate([(.1, .35, .6), (.1, .5, .3), (.85, .65, .15), (.9, .9, .85)])]
    for i in range(24):
        for r in range(2):
            props.box(f"Tile{i}_{r}", (.4, .06, .4), door + V((-5 + i * .44, -.2, .3 + r * .44)), tiles[(i + r) % 4], bevel=0)
    T = [P.turista(v) for v in range(4)]
    for i, t in enumerate(T):
        y0 = -17.5 - i * 1.6
        x = door.x + (-.6 if i % 2 else .6)
        kit.walk(t, 0, 3, (x, y0, 0), (x, y0 + 4.8, 0), step=.5, swing=22)
    a = cam("A", (-7.5, -20.5, 2.2), (-10, -7, 3.2), 28)
    move(a, 0, 1.5, ((-7.5, -20.5, 2.2), (-10, -7, 3.6)), ((-7.8, -19.5, 2.1), (-10, -7, 3.4)))
    # B: a tourist stops to take a photo of the door
    ph = T[1]
    b = cam("B", (-12.6, -9.0, 1.8), (-10.6, -13.5, 1.9), 35)
    move(b, 1.5, 3, ((-12.6, -9.0, 1.8), (-10.6, -14, 2.0)), ((-12.4, -9.6, 1.75), (-10.6, -13, 2.0)))
    cut(1.5, b)
    return 1.0


def s11():
    """La placa en la Plaza de los Aljibes, push-in lento al texto."""
    kit.scene_setup(4)
    kit.sky("day")
    placa.build()
    z = placa.PLACA.z
    a = cam("A", (.4, -6.0, 1.9), (0, 0, z - .35), 40)
    move(a, 0, 2.2, ((.4, -6.0, 1.9), (0, 0, z - .35)), ((.2, -4.6, 2.0), (0, 0, z - .4)))
    b = cam("B", (-.35, -3.0, z + .35), (0, 0, z + .05), 50)
    move(b, 2.2, 4, ((-.35, -3.0, z + .35), (0, 0, z + .05)), ((.05, -2.5, z + .3), (0, 0, z + .05)))
    dof(b, 2.6, 4)
    cut(2.2, b)
    return 3.0


def s12():
    """Don Paco guiña un ojo y señala a cámara (cierre)."""
    kit.scene_setup(4)
    env("sunset")
    m, p = paco_on_bench("happy")
    head = V((m.x, m.y, m.z + 1.55))
    a = cam("A", head + V((.9, -7.0, -.2)), head + V((0, 0, -.4)), 38)
    move(a, 0, 2, (head + V((.9, -7.0, -.2)), head + V((0, 0, -.4))), (head + V((.7, -6.0, -.15)), head + V((0, 0, -.35))))
    pose(p, {"ShoulderR": (0, 0, 0), "ElbowR": (0, 0, 0)}, fr(.4))
    pose(p, {"ShoulderR": (-85, 0, 8), "ElbowR": (-10, 0, 0)}, fr(1.1))
    pose(p, {"ShoulderR": (-88, 0, 8), "ElbowR": (-8, 0, 0)}, fr(4))
    b = cam("B", head + V((-.4, -4.5, 0)), head + V((0, 0, -.15)), 50)
    move(b, 2, 4, (head + V((-.4, -4.5, 0)), head + V((0, 0, -.15))), (head + V((-.3, -3.7, 0)), head + V((0, 0, -.12))))
    dof(b, 4.0, 2.8)
    cut(2, b)
    for o in p.children_recursive:  # wink: the left eye closes
        if o.name.startswith("Paco_happy_") and o.name[-1] == "L" and any(k in o.name for k in ("eye", "pupil", "shine")):
            for t, k in ((2.6, 1), (2.75, .08), (3.4, .08), (3.55, 1)):
                o.scale.y = k
                o.keyframe_insert("scale", index=1, frame=fr(t))
    return 3.0


def portada():
    """1080x1920: Don Paco a la derecha, la torre explotando a la izquierda, hueco arriba para el título."""
    kit.scene_setup(2)
    blocks = env("sunset", separate=True)
    explode(blocks, .3)
    C = V((44, -46, 0.5))
    d = (SIETE + V((0, 0, 9)) - C)
    d.z = 0
    d.normalize()
    right = V((d.y, -d.x, 0))
    p = P.don_paco()
    face(p, "surprised")
    p.location = C + d * 4.2 + right * 1.0 + V((0, 0, -1.75))
    p.rotation_euler.z = math.atan2(-d.x, d.y) + R(-20)
    pose(p, {"ShoulderL": (-75, 0, -30), "ElbowL": (-15, 0, 0), "ShoulderR": (-20, 0, 25), "ElbowR": (-60, 0, 0), "Neck": (0, 0, 10)})
    kit.blocks("Portada_step", [((p.location.x, p.location.y, p.location.z - .25), (3, 3, .5))], mat("mirador_cobble", (.62, .58, .52), .9))
    kit.point("PacoKey", p.location + V((0, 0, 2)) - d * 2.5 + right * 2, 300, (1, .75, .5), 1.5)
    c = cam("Cam", C, C + d * 12 + right * 2.6 + V((0, 0, 2.6)), 28)
    dof(c, 4.4, 4.0)
    return 0.62


SHOTS = {f"s{i:02d}": f for i, f in enumerate([s01, s02, s03, s04, s05, s06, s07, s08, s09, s10, s11, s12], 1)}


def check_debris(scn):
    """No exploded fragment may still be visible in the last 30 frames of a shot."""
    frag = [o for o in scn.objects if o.name.startswith("Siete_") and o.animation_data]
    for f in range(scn.frame_end - 29, scn.frame_end + 1):
        scn.frame_set(f)
        left = [o.name for o in frag if max(o.scale) > .01]
        assert not left, f"frame {f}: fragments still visible {left[:5]}"
    if frag:
        print(f"CHECK {len(frag)} fragmentos, ninguno visible en los ultimos 30 fotogramas")


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    still_only = "--still" in args
    names = [a for a in args if not a.startswith("--")] or list(SHOTS) + ["portada"]
    for n in names:
        if n == "portada":
            t = portada()
            bpy.context.scene.render.resolution_percentage = 100
            kit.still(os.path.join(kit.ROOT, "reel1", "portada.png"), fr(t), samples=48)
            continue
        t = SHOTS[n]()
        scn = bpy.context.scene
        if scn.timeline_markers:  # before the first cut, show camera A
            scn.timeline_markers.new("A", frame=1).camera = bpy.data.objects["A"]
        check_debris(scn)
        kit.still(os.path.join(kit.out_dir("keyframes"), f"{n}.png"), fr(t))
        if not still_only:
            bpy.context.scene.eevee.taa_render_samples = 8 if kit.PREVIEW else int(os.environ.get("GSC_ANIM_SAMPLES", "32"))
            kit.clip(os.path.join(kit.out_dir("frames"), f"{n}_preview.mp4" if kit.PREVIEW else f"{n}.mp4"))


main()
