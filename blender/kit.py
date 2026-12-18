# Project helpers for Granada Sin Contar: skies, merged block meshes, time-based
# keyframes, cameras with cuts, and clip/still rendering (preview or final).
import bpy, bmesh, math, os, random, time
from mathutils import Vector, Euler
import common
from common import mat, R

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PREVIEW = os.environ.get("FINAL") != "1"
FPS = 24


def fr(t):
    """Seconds -> frame number."""
    return 1 + round(t * FPS)


def scene_setup(seconds):
    common.reset()
    scn = bpy.context.scene
    scn.render.engine = "BLENDER_EEVEE"
    scn.render.fps = FPS
    scn.frame_start, scn.frame_end = 1, fr(seconds) - 1
    r = scn.render
    r.resolution_x, r.resolution_y = 1080, 1920
    r.resolution_percentage = 50 if PREVIEW else int(os.environ.get("GSC_PCT", "100"))
    return scn


# ---------- merged meshes (cheap: one object for hundreds of blocks) ----------
def blocks(name, items, m, bevel=0.0):
    """items: [(center, size[, rot_z_deg])] -> one mesh object."""
    bm = bmesh.new()
    for it in items:
        c, s = Vector(it[0]), Vector(it[1])
        rz = R(it[2]) if len(it) > 2 else 0
        g = bmesh.ops.create_cube(bm, size=1)
        vs = g["verts"]
        for v in vs:
            v.co = Vector((v.co.x * s.x, v.co.y * s.y, v.co.z * s.z))
            v.co.rotate(Euler((0, 0, rz)))
            v.co += c
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(m if isinstance(m, bpy.types.Material) else mat(m))
    if bevel:
        md = o.modifiers.new("bevel", "BEVEL")
        md.width, md.segments = bevel, 2
    return o


def cones(name, items, m, verts=6):
    """items: [(base_center, radius, height)] -> one mesh of cones (cypresses, mountains)."""
    bm = bmesh.new()
    for c, r, h in items:
        g = bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=0, depth=h)
        for v in g["verts"]:
            v.co += Vector(c) + Vector((0, 0, h / 2))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(m if isinstance(m, bpy.types.Material) else mat(m))
    return o


def emit_mat(name, rgb, strength):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Emission Color"].default_value = (*rgb, 1)
    b.inputs["Emission Strength"].default_value = strength
    return m


# ---------- light / sky ----------
SKIES = {  # horizon, zenith, sun colour, sun strength, sun (rot x, rot z), world strength
    "sunset": ((1.0, .5, .22), (.28, .3, .62), (1, .62, .38), 4.0, (78, -35), 1.0),
    "night": ((.05, .07, .16), (.008, .01, .03), (.5, .6, 1), .35, (55, 30), 1.0),
    "dawn": ((1.0, .62, .5), (.42, .52, .8), (1, .75, .6), 2.5, (80, 60), 1.0),
    "day": ((.75, .87, 1.0), (.25, .48, .95), (1, .95, .85), 4.5, (40, -30), 1.0),
}


def sky(kind):
    hz, zen, sc, se, (rx, rz), ws = SKIES[kind]
    w = bpy.data.worlds.new("Sky")
    w.use_nodes = True
    nt = w.node_tree
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], ramp.inputs[0])
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.0, (*[c * .8 for c in hz], 1)
    e[1].position, e[1].color = 0.45, (*zen, 1)
    mid = e.new(0.08)
    mid.color = (*hz, 1)
    nt.links.new(ramp.outputs["Color"], nt.nodes["Background"].inputs[0])
    nt.nodes["Background"].inputs[1].default_value = ws
    bpy.context.scene.world = w
    d = bpy.data.lights.new("Sun", "SUN")
    d.energy, d.color, d.angle = se, sc, R(2)
    o = bpy.data.objects.new("Sun", d)
    o.rotation_euler = (R(rx), 0, R(rz))
    bpy.context.scene.collection.objects.link(o)
    return o


def point(name, loc, energy, color=(1, .55, .2), radius=.3):
    d = bpy.data.lights.new(name, "POINT")
    d.energy, d.color, d.shadow_soft_size = energy, color, radius
    o = bpy.data.objects.new(name, d)
    o.location = loc
    bpy.context.scene.collection.objects.link(o)
    return o


# ---------- keyframes ----------
def key(o, path, t, value, index=-1, interp=None):
    v = getattr(o, path)
    if index >= 0:
        v[index] = value
    elif hasattr(v, "__len__") and not isinstance(value, (int, float)):
        v[:] = value
    else:
        setattr(o, path, value)
    o.keyframe_insert(path, index=index, frame=fr(t))
    if interp and o.animation_data and o.animation_data.action:
        for fc in fcurves(o):
            for k in fc.keyframe_points:
                if k.co.x == fr(t):
                    k.interpolation = interp


def fcurves(o):
    a = o.animation_data.action
    if hasattr(a, "fcurves"):
        return a.fcurves
    out = []  # Blender 5 layered actions
    for layer in a.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                out += list(cb.fcurves)
    return out


def node_key(sock, t, value):
    sock.default_value = value
    sock.keyframe_insert("default_value", frame=fr(t))


# ---------- cameras ----------
def cam(name, loc, target, lens=35):
    c = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    bpy.context.scene.collection.objects.link(c)
    c.data.lens = lens
    aim(c, loc, target)
    if bpy.context.scene.camera is None:
        bpy.context.scene.camera = c
    return c


def aim(c, loc, target):
    c.location = loc
    c.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


def move(c, t0, t1, a, b, ease="BEZIER"):
    """Dolly camera c from (loc, target) a to b between t0 and t1."""
    for t, (loc, tgt) in ((t0, a), (t1, b)):
        aim(c, loc, tgt)
        c.keyframe_insert("location", frame=fr(t))
        c.keyframe_insert("rotation_euler", frame=fr(t))
    if ease != "BEZIER":
        for fc in fcurves(c):
            for k in fc.keyframe_points:
                k.interpolation = ease


def cut(t, c):
    """Switch the active camera to c at time t (a second angle inside the shot)."""
    m = bpy.context.scene.timeline_markers.new(f"cut{t}", frame=fr(t))
    m.camera = c


def dof(c, dist, fstop=2.8):
    c.data.dof.use_dof = True
    c.data.dof.focus_distance, c.data.dof.aperture_fstop = dist, fstop


# ---------- characters ----------
def walk(arm, t0, t1, a, b, step=.45, swing=28, limp=False, arms=None):
    """Walk Root from a to b with swinging arms/legs and a bob; limp = uneven, lurching gait."""
    a, b = Vector(a), Vector(b)
    d = b - a
    arm.rotation_euler.z = math.atan2(-d.x, d.y) + math.pi  # face the direction of travel (rig faces -Y)
    n = max(2, int((t1 - t0) / step))
    for i in range(n + 1):
        t = t0 + (t1 - t0) * i / n
        s = 1 if i % 2 else -1
        f = i / n
        p = a + d * f
        bob = .06 if i % 2 else 0
        if limp:
            bob = .18 if i % 2 else -.02
        arm.location = (p.x, p.y, p.z + bob)
        arm.keyframe_insert("location", frame=fr(t))
        sw = swing * (1.4 if limp and s > 0 else 1)
        common.pose(arm, {"HipL": (s * sw, 0, 0), "HipR": (-s * sw * (.4 if limp else 1), 0, 0),
                          "KneeL": (max(0, s) * 30, 0, 0), "KneeR": (max(0, -s) * (5 if limp else 30), 0, 0),
                          "ShoulderL": (-s * sw * .8, 0, 0), "ShoulderR": (s * sw * .8, 0, 0),
                          "Torso": (8 + (10 if limp and s > 0 else 0), 0, (6 * s if limp else 0)), **(arms or {})}, frame=fr(t))
    for fc in fcurves(arm):
        for k in fc.keyframe_points:
            k.interpolation = "BEZIER"


def blink(arm, t):
    for o in arm.children_recursive:
        if any(k in o.name for k in ("_eye", "_pupil", "_shine")):
            for tt, k in ((t - .05, 1), (t + .03, .08), (t + .12, 1)):
                o.scale.y = k
                o.keyframe_insert("scale", index=1, frame=fr(tt))


# ---------- render ----------
def finish_look(scn):
    import look
    if scn.get("gsc_done"):
        return
    scn["gsc_done"] = 1
    look.finish(scn)
    e = scn.eevee
    e.taa_render_samples = 12 if PREVIEW else int(os.environ.get("GSC_SAMPLES", "48"))
    if hasattr(e, "use_raytracing"):
        e.use_raytracing = not PREVIEW and os.environ.get("GSC_RT", "1") == "1"  # too slow on the integrated GPU
    if hasattr(e, "shadow_ray_count"):
        e.shadow_ray_count = 1 if PREVIEW else 2
    scn.view_settings.view_transform = "Standard"  # AgX looked milky on these warm cartoon colours
    scn.view_settings.look = "Medium High Contrast"
    scn.view_settings.exposure = -.2
    ng = getattr(scn, "compositing_node_group", None)
    if not PREVIEW and ng:  # final: OIDN denoise before the bloom (Eevee has no denoiser of its own)
        rl = next(n for n in ng.nodes if n.bl_idname == "CompositorNodeRLayers")
        gl = next(n for n in ng.nodes if n.bl_idname == "CompositorNodeGlare")
        dn = ng.nodes.new("CompositorNodeDenoise")
        ng.links.new(rl.outputs["Image"], dn.inputs["Image"])
        ng.links.new(dn.outputs["Image"], gl.inputs["Image"])


def out_dir(kind):
    p = os.path.join(ROOT, "reel1", kind)
    os.makedirs(p, exist_ok=True)
    return p


def still(path, frame, samples=None):
    scn = bpy.context.scene
    finish_look(scn)
    scn.frame_set(frame)
    if samples:
        scn.eevee.taa_render_samples = samples
    r = scn.render
    if hasattr(r.image_settings, "media_type"):
        r.image_settings.media_type = "IMAGE"
    r.image_settings.file_format = "PNG"
    r.filepath = path
    t = time.time()
    bpy.ops.render.render(write_still=True)
    assert os.path.exists(path), path
    print(f"STILL {os.path.basename(path)} {time.time() - t:.1f}s", flush=True)


def clip(path):
    scn = bpy.context.scene
    finish_look(scn)
    r = scn.render
    if hasattr(r.image_settings, "media_type"):
        r.image_settings.media_type = "VIDEO"
    r.image_settings.file_format = "FFMPEG"
    r.ffmpeg.format, r.ffmpeg.codec, r.ffmpeg.constant_rate_factor = "MPEG4", "H264", "HIGH"
    tmp = path[:-4] + "_tmp_"
    r.filepath = tmp
    t = time.time()
    bpy.ops.render.render(animation=True)
    d = os.path.dirname(path)
    made = [f for f in os.listdir(d) if f.startswith(os.path.basename(tmp)) and f.endswith(".mp4")]
    assert made, "clip not written: " + path
    if os.path.exists(path):
        os.remove(path)
    os.rename(os.path.join(d, made[0]), path)
    print(f"CLIP {os.path.basename(path)} {scn.frame_end} frames {time.time() - t:.1f}s", flush=True)


def shake(c, t0, t1, amp=1.5, seed=0):
    """Camera shake on delta_rotation (keeps the dolly keys intact)."""
    rnd = random.Random(seed)
    t = t0
    c.keyframe_insert("delta_rotation_euler", frame=fr(t0 - .05))
    while t < t1:
        k = amp * (1 - (t - t0) / (t1 - t0))
        c.delta_rotation_euler = (R(rnd.uniform(-k, k)), R(rnd.uniform(-k, k) * .5), R(rnd.uniform(-k, k)))
        c.keyframe_insert("delta_rotation_euler", frame=fr(t))
        t += 1 / 12
    c.delta_rotation_euler = (0, 0, 0)
    c.keyframe_insert("delta_rotation_euler", frame=fr(t1))
