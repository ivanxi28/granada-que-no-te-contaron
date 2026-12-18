# Shared helpers (copied from PuebloReglas): materials, bevelled boxes, blocky humanoid rig, pose(), face().
# a simple humanoid rig, pose() and face() for expressions, stage + render.
import bpy, bmesh, math, os, time
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
R = math.radians
EXPRS = ("neutral", "happy", "surprised", "scared", "angry")

# shared palette: name -> (rgb, roughness)
C = {
    "skin": ((1.0, 0.78, 0.6), 0.6), "white": ((0.95, 0.95, 0.95), 0.3),
    "black": ((0.02, 0.02, 0.02), 0.2), "shoe": ((0.2, 0.2, 0.2), 0.6),
    "ground": ((0.45, 0.75, 0.4), 0.9), "blush": ((1.0, 0.5, 0.5), 0.7),
}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def mat(name, rgb=None, rough=0.6, emit=0.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    if rgb is None:
        rgb, rough = C[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = (*rgb, 1)
        b.inputs["Emission Strength"].default_value = emit
    return m


def attach(o, arm, bone):
    """Parent o to a bone, keeping its current (rest) world placement."""
    b = arm.data.bones[bone]
    o.parent, o.parent_type, o.parent_bone = arm, "BONE", bone
    o.matrix_parent_inverse = (arm.matrix_world @ b.matrix_local
                               @ Matrix.Translation((0, b.length, 0))).inverted()


def _finish(o, name, m, bevel, arm, bone):
    o.name = name
    if bevel:
        mod = o.modifiers.new("bevel", "BEVEL")
        mod.width, mod.segments, mod.harden_normals = bevel, 3, True
        for p in o.data.polygons:
            p.use_smooth = True
    o.data.materials.append(m if isinstance(m, bpy.types.Material) else mat(m))
    if arm:
        attach(o, arm, bone)
    return o


def box(name, size, loc, m, arm=None, bone=None, bevel=0.04, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.rotation_euler = [R(a) for a in rot]
    return _finish(o, name, m, bevel, arm, bone)


def cyl(name, r, depth, loc, m, arm=None, bone=None, rot=(0, 0, 0), sz=(1, 1, 1),
        verts=32, bevel=0):
    """Cylinder along local Z; rot=(90,0,0) makes a disc facing -Y (camera)."""
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, vertices=verts, location=loc)
    o = bpy.context.object
    o.scale = sz
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.rotation_euler = [R(a) for a in rot]
    return _finish(o, name, m, bevel, arm, bone)


def cone(name, r1, r2, depth, loc, m, verts=32):
    bpy.ops.mesh.primitive_cone_add(radius1=r1, radius2=r2, depth=depth, vertices=verts, location=loc)
    return _finish(bpy.context.object, name, m, 0, None, None)


def ball(name, r, loc, m, arm=None, bone=None):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=16, ring_count=8)
    o = bpy.context.object
    for p in o.data.polygons:
        p.use_smooth = True
    return _finish(o, name, m, 0, arm, bone)


def limb(name, size, x, z_top, z_bot, z_joint, m_top, m_bot, arm, b_top, b_bot):
    """One box that bends softly at z_joint (two bones, skinned) - no seam at elbows/knees."""
    w, d = size
    cz = (z_top + z_bot) / 2
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, 0, cz))
    o = bpy.context.object
    o.scale = (w, d, z_top - z_bot)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    for zc in (z_joint - .05, z_joint + .05):
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, zc - cz), plane_no=(0, 0, 1))
    bm.to_mesh(o.data)
    bm.free()
    _finish(o, name, m_top, .04, None, None)
    if m_bot is not m_top:
        o.data.materials.append(m_bot if isinstance(m_bot, bpy.types.Material) else mat(m_bot))
        for p in o.data.polygons:
            p.material_index = int(p.center.z + cz < z_joint)
    gt, gb = o.vertex_groups.new(name=b_top), o.vertex_groups.new(name=b_bot)
    for v in o.data.vertices:
        t = min(1, max(0, (v.co.z + cz - (z_joint - .05)) / .1))
        gt.add([v.index], t, "REPLACE")
        gb.add([v.index], 1 - t, "REPLACE")
    o.parent, o.matrix_parent_inverse = arm, arm.matrix_world.inverted()
    o.modifiers.new("rig", "ARMATURE").object = arm
    return o


def torus(name, R1, r, loc, m, arm=None, bone=None, rot=(90, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R1, minor_radius=r, location=loc,
                                     rotation=[math.radians(a) for a in rot])
    return _finish(bpy.context.object, name, m, 0, arm, bone)


def prism(name, w, d, h, loc, m, rot_z=0):
    """Gable roof: triangle across X, ridge along Y, base centred at loc."""
    x, y = w / 2, d / 2
    v = [(-x, -y, 0), (x, -y, 0), (0, -y, h), (-x, y, 0), (x, y, 0), (0, y, h)]
    f = [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (0, 2, 5, 3)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.location, o.rotation_euler.z = loc, R(rot_z)
    o.data.materials.append(m if isinstance(m, bpy.types.Material) else mat(m))
    return o


# ---------------- rig ----------------
def rig(name, bones):
    a = bpy.data.objects.new(name, bpy.data.armatures.new(name + "_rig"))
    bpy.context.scene.collection.objects.link(a)
    bpy.ops.object.select_all(action="DESELECT")
    a.select_set(True)
    bpy.context.view_layer.objects.active = a
    bpy.ops.object.mode_set(mode="EDIT")
    for n, h, t, p in bones:
        e = a.data.edit_bones.new(n)
        e.head, e.tail = h, t
        if p:
            e.parent = a.data.edit_bones[p]
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in a.pose.bones:
        pb.rotation_mode = "XYZ"
    a.show_in_front = True
    return a


def pose(arm, rots, frame=None):
    """rots: {bone: (x, y, z) degrees}. Arms/legs: -x swings forward, +x back;
    ShoulderR +z / ShoulderL -z lift the arm sideways. Torso/Neck: +x bends forward."""
    for b, xyz in rots.items():
        pb = arm.pose.bones[b]
        pb.rotation_euler = [R(a) for a in xyz]
        if frame is not None:
            pb.keyframe_insert("rotation_euler", frame=frame)


def face(arm, expr, frame=None):
    """Show one expression set (neutral/happy/surprised/scared), hide the rest."""
    assert expr in EXPRS, expr
    for o in arm.children_recursive:  # recursive: pairs (twins, sisters) share one face() call
        if "expr" in o:
            o.hide_render = o.hide_viewport = o["expr"] != expr
            if frame is not None:
                o.keyframe_insert("hide_render", frame=frame)
                o.keyframe_insert("hide_viewport", frame=frame)


def faces(arm, name, hc, hs, eye=1.0, mouth_dz=0.0, eye_mat="white"):
    s = hs[0] / 0.8
    cx, y, cz = hc[0], hc[1] - hs[1] / 2, hc[2]
    er, ex, ez, mz = 0.13 * s * eye, 0.18 * s, cz + 0.05 * s, cz - 0.17 * s + mouth_dz

    def tag(o, E):
        o["expr"] = E
        attach(o, arm, "Head")

    for S, sx in (("L", 1), ("R", -1)):  # cheeks, shown with every expression
        attach(cyl(f"{name}_blush{S}", .055 * s, .01, (cx + sx * .27 * s, y - .004, cz - .1 * s), "blush",
                   rot=(90, 0, 0), sz=(1, .6, 1)), arm, "Head")
    for E in EXPRS:
        big = {"neutral": 1, "happy": 1, "surprised": 1.2, "scared": 1.15, "angry": .95}[E]
        pr = {"neutral": .55, "happy": .6, "surprised": .35, "scared": .3, "angry": .5}[E]
        sq = 0.45 if E == "happy" else 1
        for S, sx in (("L", 1), ("R", -1)):
            x = cx + sx * ex
            tag(cyl(f"{name}_{E}_eye{S}", er * big, .02, (x, y - .005, ez), eye_mat,
                    rot=(90, 0, 0), sz=(1, sq, 1)), E)
            pz = ez - (0.035 if E == "scared" else 0.02) * s
            tag(cyl(f"{name}_{E}_pupil{S}", er * pr, .02, (x, y - .02, pz), "black",
                    rot=(90, 0, 0), sz=(1, sq, 1)), E)
            if E != "happy":
                tag(cyl(f"{name}_{E}_shine{S}", er * .2, .02,
                        (x + .03 * s, y - .03, pz + .035 * s), "white", rot=(90, 0, 0)), E)
            if E != "happy":
                tag(cyl(f"{name}_{E}_shine2{S}", er * .1, .02,
                        (x - .035 * s, y - .03, pz - .03 * s), "white", rot=(90, 0, 0)), E)
            brow_rot = {"neutral": 0, "happy": 0, "surprised": 0, "scared": sx * 20, "angry": -sx * 22}[E]
            brow_up = {"neutral": .04, "happy": .06, "surprised": .09, "scared": .07, "angry": .02}[E]
            tag(box(f"{name}_{E}_brow{S}", (.15 * s, .02, .035 * s),
                    (x, y - .01, ez + er * big * (sq if E == "happy" else 1) + brow_up * s), "black", bevel=.012,
                    rot=(0, brow_rot, 0)), E)
        if E == "neutral":
            tag(box(f"{name}_{E}_mouth", (.18 * s, .02, .04 * s), (cx, y - .005, mz), "black", bevel=.01), E)
        elif E == "happy":
            tag(box(f"{name}_{E}_mouth", (.14 * s, .02, .04 * s), (cx, y - .005, mz - .02 * s), "black", bevel=.01), E)
            for S, sx in (("L", 1), ("R", -1)):
                tag(box(f"{name}_{E}_smile{S}", (.08 * s, .02, .035 * s), (cx + sx * .09 * s, y - .005, mz),
                        "black", bevel=.008, rot=(0, -sx * 35, 0)), E)
        elif E == "angry":  # frown
            tag(box(f"{name}_{E}_mouth", (.12 * s, .02, .04 * s), (cx, y - .005, mz + .01 * s), "black", bevel=.01), E)
            for S, sx in (("L", 1), ("R", -1)):
                tag(box(f"{name}_{E}_frown{S}", (.08 * s, .02, .035 * s), (cx + sx * .085 * s, y - .005, mz - .015 * s),
                        "black", bevel=.008, rot=(0, sx * 35, 0)), E)
        elif E == "surprised":
            tag(cyl(f"{name}_{E}_mouth", .06 * s, .02, (cx, y - .005, mz - .02 * s), "black", rot=(90, 0, 0)), E)
        else:  # scared: zig-zag mouth
            for i, dx in enumerate((-.09, -.03, .03, .09)):
                tag(box(f"{name}_{E}_mouth{i}", (.07 * s, .02, .03 * s), (cx + dx * s, y - .005, mz),
                        "black", bevel=.006, rot=(0, 30 if i % 2 else -30, 0)), E)


class G:  # handy measurements of a built character
    pass


def humanoid(name, p):
    """Blocky body + rig. p: leg_h, leg_w, leg_d, leg_x, torso(w,d,h), head(w,d,h),
    arm_w, arm_len, top, legs, shoes [, sleeve, lower_legs, skin, eye, mouth_dz, shoe_h]."""
    hip = p["leg_h"]
    tw, td, th = p["torso"]
    hw, hd, hh = p["head"]
    aw, al = p["arm_w"], p["arm_len"]
    lw, ld, lx = p["leg_w"], p["leg_d"], p["leg_x"]
    neck = hip + th
    shz, sx = neck - .07, tw / 2 + aw / 2 + .01
    elbow, wrist, knee = shz - al * .5, shz - al, hip * .5
    shoe = p.get("shoe_h", .12)
    hc = (0, 0, neck + .025 + hh / 2)

    bones = [("Root", (0, 0, 0), (0, .5, 0), None),
             ("Torso", (0, 0, hip), (0, 0, neck), "Root"),
             ("Neck", (0, 0, neck), (0, 0, neck + .1), "Torso"),
             ("Head", (0, 0, neck + .1), (0, 0, neck + .1 + hh), "Neck")]
    for S, s in (("L", 1), ("R", -1)):
        bones += [(f"Shoulder{S}", (s * sx, 0, shz), (s * sx, 0, elbow), "Torso"),
                  (f"Elbow{S}", (s * sx, 0, elbow), (s * sx, 0, wrist), f"Shoulder{S}"),
                  (f"Hip{S}", (s * lx, 0, hip), (s * lx, 0, knee), "Root"),
                  (f"Knee{S}", (s * lx, 0, knee), (s * lx, 0, .02), f"Hip{S}")]
    arm = rig(name, bones)

    sleeve, lower = p.get("sleeve", p["top"]), p.get("lower_legs", p["legs"])
    skin = p.get("skin", "skin")
    box(f"{name}_torso", (tw, td, th), (0, 0, hip + th / 2), p["top"], arm, "Torso")
    box(f"{name}_head", (hw, hd, hh), hc, skin, arm, "Head", bevel=.08)
    for S, s in (("L", 1), ("R", -1)):
        x = s * sx
        limb(f"{name}_arm{S}", (aw, aw * 1.1), x, neck, wrist + .06, elbow, sleeve, sleeve, arm, f"Shoulder{S}", f"Elbow{S}")
        box(f"{name}_hand{S}", (aw * .85, aw * .95, .14), (x, 0, wrist), skin, arm, f"Elbow{S}", bevel=.05)
        box(f"{name}_thumb{S}", (aw * .3, aw * .35, .09), (x - s * aw * .38, -aw * .3, wrist + .01), skin, arm, f"Elbow{S}", bevel=.025)
        x = s * lx
        limb(f"{name}_leg{S}", (lw, ld), x, hip, shoe, knee, p["legs"], lower, arm, f"Hip{S}", f"Knee{S}")
        box(f"{name}_shoe{S}", (lw + .02, ld + .1, shoe), (x, -.05, shoe / 2), p["shoes"], arm, f"Knee{S}")
    faces(arm, name, hc, (hw, hd, hh), p.get("eye", 1.0), p.get("mouth_dz", 0.0), p.get("eye_mat", "white"))
    face(arm, "neutral")

    g = G()
    g.hc, g.hs, g.neck, g.hip, g.sx, g.wrist, g.top = hc, (hw, hd, hh), neck, hip, sx, wrist, hc[2] + hh / 2
    g.front = hc[1] - hd / 2  # y of the face plane
    arm["height"] = g.top
    return arm, g


def dup_char(arm, name, loc=(0, 0, 0), rz=0.0):
    """Cheap copy of a built character (meshes shared, own rig + pose) for crowds."""
    new = arm.copy()
    new.data = arm.data  # same bones; each object keeps its own pose
    new.name = name
    bpy.context.scene.collection.objects.link(new)
    m = {arm: new}
    todo = list(arm.children)
    while todo:
        o = todo.pop(0)
        c = o.copy()
        bpy.context.scene.collection.objects.link(c)
        c.parent = m[o.parent]
        for md in c.modifiers:
            if md.type == "ARMATURE" and md.object in m:
                md.object = m[md.object]
        m[o] = c
        todo += list(o.children)
    new.location, new.rotation_euler.z = loc, R(rz)
    return new


# ---------------- stage / render ----------------
def world(rgb, strength):
    w = bpy.data.worlds.new("Sky")
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (*rgb, 1)
    bg.inputs[1].default_value = strength
    bpy.context.scene.world = w


def light(name, kind, energy, loc, rot, size=2.0, color=(1, 1, 1)):
    d = bpy.data.lights.new(name, kind)
    d.energy, d.color = energy, color
    if kind == "AREA":
        d.size = size
    o = bpy.data.objects.new(name, d)
    o.location, o.rotation_euler = loc, [R(a) for a in rot]
    bpy.context.scene.collection.objects.link(o)
    return o


def settings(samples=32):
    scn = bpy.context.scene
    for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):  # name differs by version
        try:
            scn.render.engine = eng
            break
        except TypeError:
            pass
    r = scn.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, 100
    scn.eevee.taa_render_samples = samples
    scn.view_settings.view_transform = "Standard"  # AgX washes out the cartoon colours


def stage():
    """Fresh scene: green ground, sky, three-point light, render settings."""
    reset()
    bpy.ops.mesh.primitive_plane_add(size=60)
    bpy.context.object.name = "Ground"
    bpy.context.object.data.materials.append(mat("ground"))
    world((0.55, 0.75, 1.0), 0.35)
    light("Key", "AREA", 110, (2.5, -3, 3.5), (50, 0, 35), 3)
    light("Fill", "AREA", 50, (-3, -2.5, 2), (65, 0, -50), 3)
    light("Rim", "AREA", 120, (0, 3, 3.5), (-45, 0, 0), 3)
    settings()


def camera(loc, target, lens=50):
    scn = bpy.context.scene
    cam = scn.camera or bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    if not cam.users_collection:
        scn.collection.objects.link(cam)
    scn.camera = cam
    cam.data.lens = lens
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return cam


def render(name):
    scn = bpy.context.scene
    import look  # v2 look: textures, AgX, bloom (once per scene)
    look.finish(scn)
    if os.environ.get("PREVIEW") == "1":  # quick check renders on a slow PC
        scn.eevee.taa_render_samples, scn.render.resolution_percentage = 16, 50
    scn.render.filepath = os.path.join(HERE, name)
    t = time.time()
    bpy.ops.render.render(write_still=True)
    assert os.path.exists(scn.render.filepath), "render not written: " + name
    print(f"RENDERED {name} in {time.time() - t:.1f}s")


def save(name):
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, name))


def char_main(build, name, expr34="happy"):
    """Standalone run of a character script: front + 3/4 renders and .blend."""
    t = time.time()
    stage()
    arm = build()
    H = arm["height"]
    d, tz = 2.4 * H, H * .5
    camera((0, -d, tz * 1.05), (0, 0, tz))
    render(f"{name}_front.png")
    face(arm, expr34)
    camera((d * .62, -d * .78, tz * 1.1), (0, 0, tz))
    render(f"{name}_34.png")
    face(arm, "neutral")
    save(f"{name}.blend")
    print(f"DONE {name} total {time.time() - t:.1f}s")
