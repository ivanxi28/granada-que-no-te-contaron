# Shared "v2" look: render settings, bloom, and procedural detail added to the
# plain materials common.mat() creates (matched by material name).
# common.render() calls finish() once per scene, so every script gets it.
import bpy

# name fragment -> recipe (first match wins)
RECIPES = [
    ("check", "check"), ("rib", "rib"), ("beanie", "knit"), ("scarf", "knit"), ("shawl", "knit"), ("wool", "knit"), ("cap_", "knit"),
    ("jeans", "denim"), ("tights", "denim"), ("suit", "denim"), ("skirt", "denim"),
    ("jacket", "leather"), ("shoe", "leather"), ("boots", "rubber"), ("oilskin", "glossy"), ("lola_coat", "glossy"),
    ("plush", "fuzz"), ("skin", "skin"), ("hair", "hair"), ("beard", "hair"),
    ("stone", "blocks"), ("cobble", "cobble"), ("plaza", "cobble"), ("roof", "tiles"),
    ("wall", "plaster"), ("hall", "plaster"), ("door", "wood"), ("wood", "wood"), ("crate", "wood"), ("mast", "wood"),
    ("rope", "rope"), ("hull_", "paint"), ("water", "water"), ("ground", "grass"), ("hill", "grass"), ("snow", "snow"),
]


def _new(nt, kind, **attrs):
    n = nt.nodes.new(kind)
    for k, v in attrs.items():
        setattr(n, k, v)
    return n


def _coords(nt):
    return _new(nt, "ShaderNodeTexCoord").outputs["Object"]


def _planar(nt, co):
    """2D coords that work on tops (x,y) and walls (x+y, z): picks by face normal."""
    sep = _new(nt, "ShaderNodeSeparateXYZ")
    nt.links.new(co, sep.inputs[0])
    nsep = _new(nt, "ShaderNodeSeparateXYZ")
    nt.links.new(_new(nt, "ShaderNodeNewGeometry").outputs["Normal"], nsep.inputs[0])
    absz = _new(nt, "ShaderNodeMath", operation="ABSOLUTE")
    nt.links.new(nsep.outputs["Z"], absz.inputs[0])
    top = _new(nt, "ShaderNodeMath", operation="GREATER_THAN")
    nt.links.new(absz.outputs[0], top.inputs[0])
    top.inputs[1].default_value = .5
    xy = _new(nt, "ShaderNodeMath", operation="ADD")
    nt.links.new(sep.outputs["X"], xy.inputs[0])
    nt.links.new(sep.outputs["Y"], xy.inputs[1])
    side = _new(nt, "ShaderNodeCombineXYZ")
    nt.links.new(xy.outputs[0], side.inputs["X"])
    nt.links.new(sep.outputs["Z"], side.inputs["Y"])
    mix = _new(nt, "ShaderNodeMix", data_type="VECTOR")
    nt.links.new(top.outputs[0], mix.inputs["Factor"])
    nt.links.new(side.outputs[0], mix.inputs[4])
    nt.links.new(co, mix.inputs[5])
    return mix.outputs[1]


def _noise(nt, co, scale, detail=4, rough=.6):
    n = _new(nt, "ShaderNodeTexNoise")
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, detail
    n.inputs["Roughness"].default_value = rough
    nt.links.new(co, n.inputs["Vector"])
    return n.outputs["Fac"]


def _wave(nt, co, scale, direction="X", distortion=0., kind="BANDS"):
    n = _new(nt, "ShaderNodeTexWave", wave_type=kind)
    if kind == "BANDS":
        n.bands_direction = direction
    else:
        n.rings_direction = direction
    n.inputs["Scale"].default_value, n.inputs["Distortion"].default_value = scale, distortion
    nt.links.new(co, n.inputs["Vector"])
    return n.outputs["Fac"]


def _brick(nt, co, scale, w=.5, h=.25, mortar=.02, offset=.5):
    b = _new(nt, "ShaderNodeTexBrick", offset=offset)
    b.inputs["Scale"].default_value, b.inputs["Mortar Size"].default_value = scale, mortar
    b.inputs["Brick Width"].default_value, b.inputs["Row Height"].default_value = w, h
    b.inputs["Color1"].default_value, b.inputs["Color2"].default_value = (1, 1, 1, 1), (.8, .8, .8, 1)
    b.inputs["Mortar"].default_value = (.45, .45, .45, 1)
    nt.links.new(co, b.inputs["Vector"])
    return b.outputs["Color"], b.outputs["Fac"]


def _shade(nt, bsdf, tone, low, height, strength):
    """Multiply base colour by tone remapped to [low, 1]; bump from height."""
    if tone is not None:
        mr = _new(nt, "ShaderNodeMapRange")
        nt.links.new(tone, mr.inputs["Value"])
        mr.inputs["To Min"].default_value = low
        mix = _new(nt, "ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY")
        mix.inputs["Factor"].default_value = 1
        mix.inputs[6].default_value = bsdf.inputs["Base Color"].default_value[:]
        nt.links.new(mr.outputs["Result"], mix.inputs[7])
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    if height is not None and strength:
        bump = _new(nt, "ShaderNodeBump")
        bump.inputs["Strength"].default_value = strength
        bump.inputs["Distance"].default_value = .02
        nt.links.new(height, bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def _set(bsdf, name, value):
    if name in bsdf.inputs:
        bsdf.inputs[name].default_value = value


def enhance(m):
    nt = m.node_tree if m.use_nodes else None
    bsdf = nt and nt.nodes.get("Principled BSDF")
    if not bsdf or m.get("look") or bsdf.inputs["Base Color"].is_linked:
        return
    recipe = next((r for k, r in RECIPES if k in m.name), None)
    if not recipe:
        return
    m["look"] = 1
    co = _coords(nt)
    if recipe == "knit":
        loops = _wave(nt, co, 55, "Z", 2)
        _shade(nt, bsdf, loops, .82, loops, .35)
        _set(bsdf, "Sheen Weight", .4)
    elif recipe == "rib":
        ribs = _wave(nt, co, 45, "X")
        _shade(nt, bsdf, ribs, .78, ribs, .5)
    elif recipe == "denim":
        weave = _wave(nt, co, 160, "Y", 3)
        _shade(nt, bsdf, _noise(nt, co, 25), .85, weave, .12)
    elif recipe == "leather":
        grain = _noise(nt, co, 90, 6)
        _shade(nt, bsdf, _noise(nt, co, 6), .8, grain, .18)
    elif recipe in ("glossy", "rubber"):
        _set(bsdf, "Roughness", .14 if recipe == "glossy" else .3)
        _set(bsdf, "Coat Weight", .6 if recipe == "glossy" else .2)
        _shade(nt, bsdf, None, 1, _noise(nt, co, 12, 3), .08)
    elif recipe == "fuzz":
        _set(bsdf, "Sheen Weight", .8)
        _shade(nt, bsdf, _noise(nt, co, 30), .85, _noise(nt, co, 220, 2), .25)
    elif recipe == "skin":
        _set(bsdf, "Subsurface Weight", .15)
        _set(bsdf, "Subsurface Radius", (1, .4, .25))
        _shade(nt, bsdf, _noise(nt, co, 8, 2), .94, None, 0)
    elif recipe == "hair":
        strands = _wave(nt, co, 70, "X", 4)
        _shade(nt, bsdf, strands, .75, strands, .3)
    elif recipe == "blocks":
        col, mortar = _brick(nt, _planar(nt, co), 1.6, .6, .3, .02)
        bw = _new(nt, "ShaderNodeRGBToBW")
        nt.links.new(col, bw.inputs[0])
        wear = _new(nt, "ShaderNodeMath", operation="MULTIPLY")
        nt.links.new(bw.outputs[0], wear.inputs[0])
        nt.links.new(_noise(nt, co, 3), wear.inputs[1])
        _shade(nt, bsdf, wear.outputs[0], .55, bw.outputs[0], .5)
    elif recipe == "cobble":
        col, mortar = _brick(nt, _planar(nt, co), 3.5, .5, .5, .06, .5)
        bw = _new(nt, "ShaderNodeRGBToBW")
        nt.links.new(col, bw.inputs[0])
        _shade(nt, bsdf, bw.outputs[0], .6, bw.outputs[0], .6)
    elif recipe == "tiles":
        col, mortar = _brick(nt, _planar(nt, co), 3, .5, .35, .025, .5)
        rows = _wave(nt, _planar(nt, co), 8.5, "Y")
        bw = _new(nt, "ShaderNodeRGBToBW")
        nt.links.new(col, bw.inputs[0])
        h = _new(nt, "ShaderNodeMath", operation="ADD")
        nt.links.new(bw.outputs[0], h.inputs[0])
        nt.links.new(rows, h.inputs[1])
        _shade(nt, bsdf, bw.outputs[0], .7, h.outputs[0], .5)
    elif recipe == "plaster":
        dirt = _noise(nt, co, 2.5, 6)
        _shade(nt, bsdf, dirt, .78, _noise(nt, co, 40, 3), .12)
    elif recipe in ("wood", "paint"):
        grain = _wave(nt, co, 4 if recipe == "wood" else 1, "Z", 6, "RINGS")
        _shade(nt, bsdf, grain, .7 if recipe == "wood" else .9, grain, .25 if recipe == "wood" else .05)
    elif recipe == "rope":
        twist = _wave(nt, co, 60, "X", 1)
        _shade(nt, bsdf, twist, .7, twist, .5)
    elif recipe == "water":
        _set(bsdf, "Roughness", .06)
        big, small = _noise(nt, co, .25, 3), _noise(nt, co, 3, 6)
        h = _new(nt, "ShaderNodeMath", operation="ADD")
        nt.links.new(big, h.inputs[0])
        nt.links.new(small, h.inputs[1])
        _shade(nt, bsdf, big, .75, h.outputs[0], .35)
    elif recipe == "grass":
        _shade(nt, bsdf, _noise(nt, co, 4, 6), .7, _noise(nt, co, 60, 3), .2)
    elif recipe == "check":
        ch = _new(nt, "ShaderNodeTexChecker")
        ch.inputs["Scale"].default_value = 14
        nt.links.new(co, ch.inputs["Vector"])
        _shade(nt, bsdf, ch.outputs["Fac"], .5, _noise(nt, co, 120, 2), .1)
    elif recipe == "snow":
        _set(bsdf, "Subsurface Weight", .3)
        _shade(nt, bsdf, None, 1, _noise(nt, co, 6, 4), .3)


def bloom(scn):
    """Soft glare on bright windows/lamps via the compositor (API differs across versions)."""
    try:
        if hasattr(scn, "compositing_node_group"):  # Blender 5.x
            ng = bpy.data.node_groups.new("LookComp", "CompositorNodeTree")
            ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
            rl, gl, out = ng.nodes.new("CompositorNodeRLayers"), ng.nodes.new("CompositorNodeGlare"), ng.nodes.new("NodeGroupOutput")
            scn.compositing_node_group = ng
        else:
            scn.use_nodes = True
            ng = scn.node_tree
            rl, gl, out = ng.nodes["Render Layers"], ng.nodes.new("CompositorNodeGlare"), ng.nodes["Composite"]
        if "Type" in gl.inputs:
            gl.inputs["Type"].default_value = "Bloom"
        else:
            gl.glare_type = "BLOOM"
        for name, v in (("Threshold", .9), ("Strength", .5), ("Size", .5)):
            if name in gl.inputs:
                gl.inputs[name].default_value = v
        ng.links.new(rl.outputs["Image"], gl.inputs["Image"])
        ng.links.new(gl.outputs["Image"], out.inputs[0])
        scn.render.use_compositing = True
    except Exception as ex:  # keep rendering without bloom
        print("LOOK bloom skipped:", ex)


def finish(scn):
    if scn.get("look_done"):
        return
    scn["look_done"] = 1
    e = scn.eevee
    e.taa_render_samples = 64
    for attr, v in (("use_raytracing", True), ("use_shadows", True), ("shadow_ray_count", 2),
                    ("shadow_step_count", 8), ("use_gtao", True)):
        if hasattr(e, attr):
            setattr(e, attr, v)
    scn.view_settings.view_transform = "AgX"
    scn.view_settings.exposure = .8  # lights were tuned for Standard; AgX reads ~1 stop darker
    try:
        scn.view_settings.look = "AgX - Punchy"  # AgX keeps highlights soft; Punchy keeps the cartoon colours rich
    except TypeError:
        pass
    for o in scn.objects:
        if o.type == "LIGHT" and o.data.type != "SUN":
            o.data.shadow_soft_size = max(o.data.shadow_soft_size, .5)
    for m in bpy.data.materials:
        enhance(m)
    bloom(scn)
