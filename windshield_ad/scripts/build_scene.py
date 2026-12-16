# Windshield cover ad - Blender scene builder (Blender 5.x, run headless via bpy)
# Builds the whole 3D set, characters/props and all shot animation on one timeline.
import bpy, bmesh, math, json, random, sys, os
from mathutils import Vector, Matrix, Euler

FPS = 30
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
random.seed(7)

# ---------------------------------------------------------------- shots (frames)
SHOTS = {
 "S1": (0, 51), "S2": (51, 104), "S3": (104, 137), "S4": (137, 191),
 "S5": (191, 234), "S6": (234, 296), "S7": (296, 359), "S8": (359, 423),
 "S9": (423, 468), "S10": (468, 515), "S11": (515, 570), "S12": (570, 633),
 "S13": (633, 688), "S14": (688, 734), "S15": (734, 793)}

def reset():
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = FPS
    sc.frame_start, sc.frame_end = 0, 792
    sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
    return sc

sc = reset()
col_cache = {}

# ---------------------------------------------------------------- helpers
def link(ob):
    sc.collection.objects.link(ob)
    return ob

def mesh_from(name, verts, faces, mat=None, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata([Vector(v) for v in verts], [], faces)
    me.update()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    ob = link(bpy.data.objects.new(name, me))
    if mat: ob.data.materials.append(mat)
    return ob

def add_prim(kind, name, mat=None, **kw):
    getattr(bpy.ops.mesh, "primitive_%s_add" % kind)(**kw)
    ob = bpy.context.object
    ob.name = name
    if mat:
        ob.data.materials.clear(); ob.data.materials.append(mat)
    return ob

def bevel(ob, w=0.04, seg=3, angle=None):
    m = ob.modifiers.new("bev", "BEVEL"); m.width = w; m.segments = seg
    m.limit_method = 'ANGLE'
    if angle: m.angle_limit = math.radians(angle)
    return m

def smooth_shade(ob):
    for p in ob.data.polygons: p.use_smooth = True

def apply_mods(ob):
    bpy.context.view_layer.objects.active = ob
    for o in bpy.context.selected_objects: o.select_set(False)
    ob.select_set(True)
    for m in list(ob.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)

def join(obs, name):
    for o in bpy.context.selected_objects: o.select_set(False)
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.join()
    obs[0].name = name
    return obs[0]

def parent(child, par, keep=True):
    mw = child.matrix_world.copy()
    child.parent = par
    if keep:
        child.matrix_parent_inverse = par.matrix_world.inverted()

def empty(name, loc=(0, 0, 0)):
    e = link(bpy.data.objects.new(name, None)); e.location = loc
    e.empty_display_size = 0.1
    return e

# ---------------------------------------------------------------- materials
def mat(name, color, rough=0.5, metal=0.0, emit=None, estr=0.0, coat=0.0, spec=0.5):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Specular IOR Level"].default_value = spec
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = estr
    m.diffuse_color = (*color, 1)
    return m

def srgb(h):
    h = h.lstrip("#"); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)

M = {}
M["car"] = mat("CarPaint", srgb("c9302c"), 0.32, 0.0, coat=0.6)
M["car_blue"] = mat("CarPaintBlue", srgb("6f93c4"), 0.32, coat=0.5)
M["black"] = mat("Rubber", srgb("1d1f24"), 0.7)
M["trim"] = mat("Trim", srgb("2a2d33"), 0.45)
M["chrome"] = mat("Chrome", srgb("c9ced6"), 0.2, 1.0)
M["hub"] = mat("Hub", srgb("9aa1ab"), 0.35, 0.8)
M["plate"] = mat("Plate", srgb("eef1f5"), 0.4)
M["interior"] = mat("Interior", srgb("2c3440"), 0.8)
M["seat"] = mat("Seat", srgb("3a4350"), 0.75)
M["ground"] = mat("Snow", srgb("dfe6ee"), 0.85)
M["drive"] = mat("Driveway", srgb("b9c2cc"), 0.8)
M["road"] = mat("Road", srgb("5a616b"), 0.9)
M["roadline"] = mat("RoadLine", srgb("e9e9e3"), 0.7)
M["sidewalk"] = mat("Sidewalk", srgb("c7ced6"), 0.85)
M["bark"] = mat("Bark", srgb("4a3d36"), 0.9)
M["roof"] = mat("Roof", srgb("5a6170"), 0.8)
M["snowroof"] = mat("SnowRoof", srgb("f7f9fc"), 0.75)
M["snowroof"].node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value = 0.3
def _snowbump(m):
    N = m.node_tree.nodes; L = m.node_tree.links
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 18; nz.inputs["Detail"].default_value = 8
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.6
    L.new(nz.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs[0], N["Principled BSDF"].inputs["Normal"])
    sp = N.new("ShaderNodeTexNoise"); sp.inputs["Scale"].default_value = 300
    cr = N.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].position = 0.62; cr.color_ramp.elements[1].position = 0.7
    L.new(sp.outputs["Fac"], cr.inputs[0]); L.new(cr.outputs[0], N["Principled BSDF"].inputs["Coat Weight"])
_snowbump(M["snowroof"]); _snowbump(M["ground"])
M["sleeve"] = mat("Sleeve", srgb("2f5fa8"), 0.7)
M["glove"] = mat("Glove", srgb("26292f"), 0.6)
M["scraper"] = mat("Scraper", srgb("2b74e6"), 0.35, coat=0.4)
M["scraper_blade"] = mat("ScraperBlade", srgb("7fb2ff"), 0.25)
M["coat_purple"] = mat("CoatPurple", srgb("7a4a9e"), 0.75)
M["hat_teal"] = mat("HatTeal", srgb("2fa39a"), 0.8)
M["skin"] = mat("Skin", srgb("e7b48f"), 0.6)
M["pants"] = mat("Pants", srgb("2b2f3a"), 0.8)
M["mirror_glass"] = mat("MirrorGlass", srgb("9fb4c8"), 0.1, 1.0)
M["orange"] = mat("Reflective", srgb("f08a24"), 0.35, emit=srgb("f08a24"), estr=0.15)
M["magnet"] = mat("Magnet", srgb("dfe3e8"), 0.25, 0.9)
house_cols = ["e9e3da", "d9dee6", "e6d8c8", "cfd8e3", "ece6dc", "dad3c9"]
M["houses"] = [mat("House%d" % i, srgb(c), 0.85) for i, c in enumerate(house_cols)]

# headlight / tail light / house windows: emission animated via value nodes
def emissive_mat(name, base, ecol):
    m = mat(name, base, 0.15, emit=ecol, estr=0.0)
    return m
M["headlight"] = emissive_mat("Headlight", srgb("f4f1e6"), srgb("fff3c8"))
M["taillight"] = emissive_mat("Taillight", srgb("8a1a1a"), srgb("ff3020"))
M["housewin"] = emissive_mat("HouseWindow", srgb("6c7686"), srgb("ffc76a"))

# ---- glass with animated frost mask
def frost_glass(name, frost_key):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    for n in list(N): N.remove(n)
    out = N.new("ShaderNodeOutputMaterial")
    # clear glass: dark tinted, glossy, slightly see-through
    g = N.new("ShaderNodeBsdfPrincipled")
    g.inputs["Base Color"].default_value = (*srgb("1c2a3c"), 1)
    g.inputs["Roughness"].default_value = 0.06
    g.inputs["Coat Weight"].default_value = 0.5
    tr = N.new("ShaderNodeBsdfTransparent")
    tmix = N.new("ShaderNodeMixShader"); tmix.inputs[0].default_value = 0.22
    L.new(g.outputs[0], tmix.inputs[1]); L.new(tr.outputs[0], tmix.inputs[2])
    # frost: crystals from voronoi edges + noise
    tc = N.new("ShaderNodeTexCoord")
    vor = N.new("ShaderNodeTexVoronoi"); vor.feature = 'DISTANCE_TO_EDGE'; vor.inputs["Scale"].default_value = 9
    vor2 = N.new("ShaderNodeTexVoronoi"); vor2.feature = 'DISTANCE_TO_EDGE'; vor2.inputs["Scale"].default_value = 26
    noi = N.new("ShaderNodeTexNoise"); noi.inputs["Scale"].default_value = 3.0; noi.inputs["Detail"].default_value = 6
    L.new(tc.outputs["Object"], vor.inputs["Vector"]); L.new(tc.outputs["Object"], vor2.inputs["Vector"]); L.new(tc.outputs["Object"], noi.inputs["Vector"])
    cr = N.new("ShaderNodeValToRGB")  # crystal lines bright
    cr.color_ramp.elements[0].position = 0.0; cr.color_ramp.elements[0].color = (1, 1, 1, 1)
    cr.color_ramp.elements[1].position = 0.12; cr.color_ramp.elements[1].color = (*srgb("e2ebf4"), 1)
    L.new(vor.outputs["Distance"], cr.inputs[0])
    cr2 = N.new("ShaderNodeValToRGB")
    cr2.color_ramp.elements[0].position = 0.0; cr2.color_ramp.elements[0].color = (1, 1, 1, 1)
    cr2.color_ramp.elements[1].position = 0.12; cr2.color_ramp.elements[1].color = (0, 0, 0, 1)
    L.new(vor2.outputs["Distance"], cr2.inputs[0])
    addc = N.new("ShaderNodeMix"); addc.data_type = 'RGBA'; addc.blend_type = 'SCREEN'; addc.inputs[0].default_value = 0.6
    L.new(cr.outputs[0], addc.inputs[6]); L.new(cr2.outputs[0], addc.inputs[7])
    f = N.new("ShaderNodeBsdfPrincipled")
    f.inputs["Roughness"].default_value = 0.5
    f.inputs["Emission Strength"].default_value = 0.18
    L.new(addc.outputs[2], f.inputs["Base Color"]); L.new(addc.outputs[2], f.inputs["Emission Color"])
    bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.35
    L.new(vor.outputs["Distance"], bump.inputs["Height"]); L.new(bump.outputs[0], f.inputs["Normal"])
    # growth mask: frost where noise < growth (grows from edges using gradient)
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["UV"], sep.inputs[0])
    # edge distance in uv -> frost starts at edges
    ex = N.new("ShaderNodeMath"); ex.operation = 'PINGPONG'; ex.inputs[1].default_value = 0.5
    ey = N.new("ShaderNodeMath"); ey.operation = 'PINGPONG'; ey.inputs[1].default_value = 0.5
    L.new(sep.outputs[0], ex.inputs[0]); L.new(sep.outputs[1], ey.inputs[0])
    emin = N.new("ShaderNodeMath"); emin.operation = 'MINIMUM'
    L.new(ex.outputs[0], emin.inputs[0]); L.new(ey.outputs[0], emin.inputs[1])
    mixn = N.new("ShaderNodeMath"); mixn.operation = 'MULTIPLY_ADD'; mixn.inputs[1].default_value = 0.55
    L.new(emin.outputs[0], mixn.inputs[0]); L.new(noi.outputs["Fac"], mixn.inputs[2])
    grow = N.new("ShaderNodeValue"); grow.name = frost_key; grow.label = frost_key
    grow.outputs[0].default_value = 1.2
    sub = N.new("ShaderNodeMath"); sub.operation = 'SUBTRACT'
    L.new(grow.outputs[0], sub.inputs[0]); L.new(mixn.outputs[0], sub.inputs[1])
    mul = N.new("ShaderNodeMath"); mul.operation = 'MULTIPLY'; mul.use_clamp = True; mul.inputs[1].default_value = 14
    L.new(sub.outputs[0], mul.inputs[0])
    fm = N.new("ShaderNodeMixShader")
    L.new(mul.outputs[0], fm.inputs[0]); L.new(tmix.outputs[0], fm.inputs[1]); L.new(f.outputs[0], fm.inputs[2])
    L.new(fm.outputs[0], out.inputs[0])
    m.diffuse_color = (0.7, 0.75, 0.8, 1)
    return m

def clear_glass(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*srgb("1c2a3c"), 1)
    b.inputs["Roughness"].default_value = 0.06; b.inputs["Coat Weight"].default_value = 0.5
    tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader"); mx.inputs[0].default_value = 0.22
    out = N["Material Output"]
    L.new(b.outputs[0], mx.inputs[1]); L.new(tr.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs[0])
    return m

M["glass_front"] = frost_glass("GlassFront", "frost")
M["glass_side"] = frost_glass("GlassSide", "frost")
M["glass_clear"] = clear_glass("GlassClear")
M["glass_blue"] = frost_glass("GlassBlueCar", "frost")

def quilt_mat(name, frost_key=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*srgb("d9dde3"), 1)
    b.inputs["Metallic"].default_value = 0.75
    b.inputs["Roughness"].default_value = 0.33
    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value[2] = math.radians(45)
    mp.inputs["Scale"].default_value = (14, 14, 14)
    L.new(tc.outputs["UV"], mp.inputs[0])
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(mp.outputs[0], sep.inputs[0])
    def tri(inp):
        fr = N.new("ShaderNodeMath"); fr.operation = 'PINGPONG'; fr.inputs[1].default_value = 0.5
        L.new(inp, fr.inputs[0]); return fr
    tx, ty = tri(sep.outputs[0]), tri(sep.outputs[1])
    mn = N.new("ShaderNodeMath"); mn.operation = 'MINIMUM'
    L.new(tx.outputs[0], mn.inputs[0]); L.new(ty.outputs[0], mn.inputs[1])
    pw = N.new("ShaderNodeMath"); pw.operation = 'POWER'; pw.inputs[1].default_value = 0.45
    L.new(mn.outputs[0], pw.inputs[0])
    bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.55; bump.inputs["Distance"].default_value = 0.02
    L.new(pw.outputs[0], bump.inputs["Height"]); L.new(bump.outputs[0], b.inputs["Normal"])
    # stitch line darkening
    st = N.new("ShaderNodeMath"); st.operation = 'LESS_THAN'; st.inputs[1].default_value = 0.035
    L.new(mn.outputs[0], st.inputs[0])
    cm = N.new("ShaderNodeMix"); cm.data_type = 'RGBA'
    cm.inputs[6].default_value = (*srgb("e3e6ea"), 1); cm.inputs[7].default_value = (*srgb("9aa0a8"), 1)
    L.new(st.outputs[0], cm.inputs[0]); L.new(cm.outputs[2], b.inputs["Base Color"])
    if frost_key:
        # frost on top of cover (white crystals)
        vor = N.new("ShaderNodeTexVoronoi"); vor.feature = 'DISTANCE_TO_EDGE'; vor.inputs["Scale"].default_value = 9
        noi = N.new("ShaderNodeTexNoise"); noi.inputs["Scale"].default_value = 3.0
        L.new(tc.outputs["Object"], vor.inputs["Vector"]); L.new(tc.outputs["Object"], noi.inputs["Vector"])
        cr = N.new("ShaderNodeValToRGB")
        cr.color_ramp.elements[0].color = (1, 1, 1, 1); cr.color_ramp.elements[1].position = 0.1
        cr.color_ramp.elements[1].color = (*srgb("cfdbe7"), 1)
        L.new(vor.outputs["Distance"], cr.inputs[0])
        f = N.new("ShaderNodeBsdfPrincipled"); f.inputs["Roughness"].default_value = 0.6
        f.inputs["Emission Strength"].default_value = 0.06
        L.new(cr.outputs[0], f.inputs["Base Color"]); L.new(cr.outputs[0], f.inputs["Emission Color"])
        grow = N.new("ShaderNodeValue"); grow.name = frost_key; grow.outputs[0].default_value = 0.0
        sub = N.new("ShaderNodeMath"); sub.operation = 'SUBTRACT'
        L.new(grow.outputs[0], sub.inputs[0]); L.new(noi.outputs["Fac"], sub.inputs[1])
        mul = N.new("ShaderNodeMath"); mul.operation = 'MULTIPLY'; mul.use_clamp = True; mul.inputs[1].default_value = 10
        L.new(sub.outputs[0], mul.inputs[0])
        fm = N.new("ShaderNodeMixShader")
        L.new(mul.outputs[0], fm.inputs[0]); L.new(b.outputs[0], fm.inputs[1]); L.new(f.outputs[0], fm.inputs[2])
        L.new(fm.outputs[0], N["Material Output"].inputs[0])
    m.diffuse_color = (0.85, 0.86, 0.88, 1)
    return m

M["quilt"] = quilt_mat("Quilt", "cover_frost")
M["quilt_mirror"] = quilt_mat("QuiltMirror", None)
M["quilt_black"] = mat("QuiltInner", srgb("202227"), 0.8)

def towel_mat():
    m = bpy.data.materials.new("Towel"); m.use_nodes = True
    N = m.node_tree.nodes; L = m.node_tree.links
    b = N["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.95
    b.inputs["Sheen Weight"].default_value = 0.6
    tc = N.new("ShaderNodeTexCoord")
    w = N.new("ShaderNodeTexWave"); w.wave_type = 'BANDS'; w.bands_direction = 'X'
    w.wave_profile = 'SAW'; w.inputs["Scale"].default_value = 3.5; w.inputs["Distortion"].default_value = 0.0
    L.new(tc.outputs["UV"], w.inputs["Vector"])
    cr = N.new("ShaderNodeValToRGB"); cr.color_ramp.interpolation = 'CONSTANT'
    e = cr.color_ramp.elements
    e[0].color = (*srgb("3f6fa6"), 1); e[1].position = 0.55; e[1].color = (*srgb("d9cdb4"), 1)
    x = e.new(0.78); x.color = (*srgb("b8a98c"), 1)
    L.new(w.outputs["Fac"], cr.inputs[0]); L.new(cr.outputs[0], b.inputs["Base Color"])
    noi = N.new("ShaderNodeTexNoise"); noi.inputs["Scale"].default_value = 160
    bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.25
    L.new(noi.outputs["Fac"], bump.inputs["Height"]); L.new(bump.outputs[0], b.inputs["Normal"])
    m.diffuse_color = (0.7, 0.65, 0.55, 1)
    return m
M["towel"] = towel_mat()

# ---------------------------------------------------------------- CAR
def build_car(prefix, paint, glass_front, glass_side):
    parts = []
    W = 0.9
    # lower body: side profile (y,z) extruded along x
    prof = [(-2.12, 0.28), (-2.2, 0.55), (-2.17, 0.78), (-2.0, 0.93), (-1.0, 1.06),
            (1.55, 1.08), (2.05, 1.02), (2.18, 0.75), (2.15, 0.28)]
    v = [(-W, y, z) for y, z in prof] + [(W, y, z) for y, z in prof]
    n = len(prof)
    f = [list(range(n))[::-1], [n + i for i in range(n)]]
    for i in range(n):
        j = (i + 1) % n
        f.append([i, j, n + j, n + i])
    body = mesh_from(prefix + "Body", v, f, paint)
    bevel(body, 0.09, 4, 40); smooth_shade(body)
    m = body.modifiers.new("ws", "WEIGHTED_NORMAL")
    parts.append(body)
    # cabin / greenhouse
    bw, tw = 0.84, 0.7
    by0, by1, bz = -1.0, 1.55, 1.06
    ty0, ty1, tz = -0.22, 0.98, 1.62
    cv = [(-bw, by0, bz), (bw, by0, bz), (bw, by1, bz), (-bw, by1, bz),
          (-tw, ty0, tz), (tw, ty0, tz), (tw, ty1, tz), (-tw, ty1, tz)]
    cf = [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7], [4, 5, 6, 7], [3, 2, 1, 0]]
    cab = mesh_from(prefix + "Cabin", cv, cf, paint)
    bevel(cab, 0.07, 4, 30); smooth_shade(cab); parts.append(cab)
    # windows as inset quads slightly outside cabin faces
    def win(name, quad, margin, matw, off=0.012):
        c = sum((Vector(p) for p in quad), Vector()) / 4
        nrm = (Vector(quad[1]) - Vector(quad[0])).cross(Vector(quad[3]) - Vector(quad[0])).normalized()
        q = []
        for p in quad:
            p = Vector(p); d = (c - p)
            q.append(p + d * margin + nrm * off)
        ob = mesh_from(prefix + name, [tuple(x) for x in q], [[0, 1, 2, 3]], matw)
        ob.data.uv_layers.new(name="UV")
        uv = ob.data.uv_layers[0].data
        for li, uvv in zip(range(4), [(0, 0), (1, 0), (1, 1), (0, 1)]):
            uv[li].uv = uvv
        return ob, q, nrm
    ws, wsq, wsn = win("Windshield", [cv[0], cv[1], cv[5], cv[4]], 0.07, glass_front)
    rw, _, _ = win("RearWindow", [cv[2], cv[3], cv[7], cv[6]], 0.09, glass_side)
    # side windows split by B pillar
    def sidewin(sign, nm):
        if sign < 0:
            quad_f = [cv[3], cv[0], cv[4], cv[7]]
        else:
            quad_f = [cv[1], cv[2], cv[6], cv[5]]
        # interpolate along y for front & rear windows
        A, B, C, D = [Vector(p) for p in quad_f]
        def lerp(a, b, t): return a + (b - a) * t
        if sign < 0:  # verts order: rear-bottom, front-bottom, front-top, rear-top
            fb, ft, rb, rt = B, C, A, D
        else:
            fb, ft, rb, rt = A, D, B, C
        mbf = lerp(fb, rb, 0.47); mtf = lerp(ft, rt, 0.47)
        mbr = lerp(fb, rb, 0.52); mtr = lerp(ft, rt, 0.52)
        if sign < 0:
            o1 = win(nm + "F", [tuple(mbf), tuple(fb), tuple(ft), tuple(mtf)], 0.1, glass_side)
            o2 = win(nm + "R", [tuple(rb), tuple(mbr), tuple(mtr), tuple(rt)], 0.1, glass_side)
        else:
            o1 = win(nm + "F", [tuple(fb), tuple(mbf), tuple(mtf), tuple(ft)], 0.1, glass_side)
            o2 = win(nm + "R", [tuple(mbr), tuple(rb), tuple(rt), tuple(mtr)], 0.1, glass_side)
        return o1[0], o2[0]
    lf, lr = sidewin(-1, "WinL"); rf, rr = sidewin(1, "WinR")
    parts += [ws, rw, lf, lr, rf, rr]
    # wheels
    wheels = []
    for sx in (-1, 1):
        for sy, yy in (("F", -1.35), ("R", 1.4)):
            t = add_prim("cylinder", prefix + "Tire" + sy + str(sx), M["black"], vertices=40, radius=0.36, depth=0.26,
                         location=(sx * 0.8, yy, 0.36), rotation=(0, math.radians(90), 0))
            bevel(t, 0.06, 3); smooth_shade(t)
            h = add_prim("cylinder", prefix + "Hub" + sy + str(sx), M["hub"], vertices=32, radius=0.2, depth=0.04,
                         location=(sx * 0.935, yy, 0.36), rotation=(0, math.radians(90), 0))
            bevel(h, 0.02, 2); smooth_shade(h)
            parts += [t, h]; wheels += [t, h]
    # wheel arch shadows (dark, slightly outside body)
    # front details
    for sx in (-1, 1):
        hl = add_prim("cube", prefix + "HeadL%d" % sx, M["headlight"], size=1, location=(sx * 0.6, -2.12, 0.8))
        hl.scale = (0.48, 0.12, 0.15); hl.rotation_euler = (0, 0, math.radians(-8 * sx))
        bevel(hl, 0.05, 3); smooth_shade(hl); parts.append(hl)
        tl = add_prim("cube", prefix + "TailL%d" % sx, M["taillight"], size=1, location=(sx * 0.62, 2.13, 0.82))
        tl.scale = (0.45, 0.1, 0.14); bevel(tl, 0.04, 2); parts.append(tl)
        # mirrors
        st = add_prim("cube", prefix + "MirStalk%d" % sx, paint, size=1, location=(sx * 0.95, -0.82, 1.1))
        st.scale = (0.14, 0.08, 0.05); parts.append(st)
        mh = add_prim("uv_sphere", prefix + "Mirror%d" % sx, paint, segments=24, ring_count=12, radius=1,
                      location=(sx * 1.1, -0.82, 1.17))
        mh.scale = (0.17, 0.1, 0.11); smooth_shade(mh); parts.append(mh)
        mg = add_prim("cylinder", prefix + "MirGlass%d" % sx, M["mirror_glass"], vertices=24, radius=1, depth=0.01,
                      location=(sx * 1.1, -0.73, 1.17), rotation=(math.radians(90), 0, 0))
        mg.scale = (0.14, 0.085, 1); parts.append(mg)
    gr = add_prim("cube", prefix + "Grille", M["trim"], size=1, location=(0, -2.17, 0.6))
    gr.scale = (0.9, 0.1, 0.16); bevel(gr, 0.04, 3); parts.append(gr)
    for k in range(4):
        sl = add_prim("cube", prefix + "Slat%d" % k, M["black"], size=1, location=(0, -2.215, 0.54 + k * 0.04))
        sl.scale = (0.84, 0.02, 0.012); parts.append(sl)
    pl = add_prim("cube", prefix + "Plate", M["plate"], size=1, location=(0, -2.235, 0.4))
    pl.scale = (0.42, 0.02, 0.12); bevel(pl, 0.015, 2); parts.append(pl)
    bm = add_prim("cube", prefix + "BumperLip", M["trim"], size=1, location=(0, -2.12, 0.3))
    bm.scale = (1.72, 0.18, 0.08); bevel(bm, 0.04, 3); parts.append(bm)
    for sx in (-1, 1):
        fg = add_prim("cylinder", prefix + "Fog%d" % sx, M["headlight"], vertices=20, radius=0.06, depth=0.03,
                      location=(sx * 0.62, -2.2, 0.42), rotation=(math.radians(90), 0, 0)); parts.append(fg)
    # wipers (resting at cowl)
    wipers = []
    for sx in (-1, 1):
        wp = add_prim("cube", prefix + "Wiper%d" % sx, M["black"], size=1)
        p0 = Vector(wsq[0]).lerp(Vector(wsq[1]), 0.25 if sx < 0 else 0.68) + wsn * 0.03 + Vector((0, 0, 0.02))
        wp.location = p0; wp.scale = (0.62, 0.025, 0.02)
        wp.rotation_euler = (math.radians(0), 0, math.radians(4))
        parts.append(wp); wipers.append(wp)
    # door seams + handles (both sides)
    for sx in (-1, 1):
        for yy in (-0.98, 0.28, 1.5):
            sm = add_prim("cube", prefix + "Seam%d_%0.1f" % (sx, yy), M["trim"], size=1, location=(sx * 0.912, yy, 0.72))
            sm.scale = (0.004, 0.012, 0.62); parts.append(sm)
        for yy in (-0.25, 1.0):
            hd = add_prim("cube", prefix + "Handle%d_%0.1f" % (sx, yy), M["trim"], size=1, location=(sx * 0.915, yy, 0.93))
            hd.scale = (0.02, 0.2, 0.035); bevel(hd, 0.01, 2); parts.append(hd)
    # interior seats (visible through glass)
    for sx in (-1, 1):
        for yy, s in ((-0.05, 1.0), (1.05, 0.95)):
            sb = add_prim("cube", prefix + "SeatB%d%0.1f" % (sx, yy), M["seat"], size=1, location=(sx * 0.4, yy + 0.25, 1.2))
            sb.scale = (0.48, 0.12, 0.55); sb.rotation_euler = (math.radians(-12), 0, 0); bevel(sb, 0.06, 3); parts.append(sb)
            hr = add_prim("cube", prefix + "HeadR%d%0.1f" % (sx, yy), M["seat"], size=1, location=(sx * 0.4, yy + 0.32, 1.52))
            hr.scale = (0.3, 0.1, 0.16); bevel(hr, 0.05, 3); parts.append(hr)
    floor = add_prim("cube", prefix + "Cabin_in", M["interior"], size=1, location=(0, 0.3, 1.0))
    floor.scale = (1.6, 2.4, 0.1); parts.append(floor)
    dash = add_prim("cube", prefix + "Dash", M["interior"], size=1, location=(0, -0.75, 1.12))
    dash.scale = (1.55, 0.35, 0.14); bevel(dash, 0.05, 2); parts.append(dash)
    root = empty(prefix + "Root")
    for p in parts:
        p.parent = root
    return dict(root=root, body=body, cab=cab, ws=ws, wsq=[Vector(x) for x in wsq], wsn=wsn,
                wipers=wipers, parts=parts)

CAR = build_car("Car_", M["car"], M["glass_front"], M["glass_side"])
BLUE = build_car("Blue_", M["car_blue"], M["glass_blue"], M["glass_blue"])
BLUE["root"].location = (60, 0, 0)

def ws_point(u, v, off=0.0, car=CAR):
    q = car["wsq"]
    a = q[0].lerp(q[1], u); b = q[3].lerp(q[2], u)
    return a.lerp(b, v) + car["wsn"] * off

# ---------------------------------------------------------------- ENVIRONMENT
def build_env():
    g = add_prim("plane", "Ground", M["ground"], size=400, location=(0, 0, 0))
    dw = add_prim("plane", "Driveway", M["drive"], size=1, location=(0, -1, 0.004)); dw.scale = (7, 14, 1)
    road = add_prim("plane", "Road", M["road"], size=1, location=(0, 11, 0.012)); road.scale = (400, 7, 1)
    for i in range(-40, 41):
        ln = add_prim("plane", "Dash%d" % i, M["roadline"], size=1, location=(i * 5, 11, 0.018)); ln.scale = (2.2, 0.14, 1)
    sw = add_prim("cube", "SidewalkFar", M["sidewalk"], size=1, location=(0, 15.6, 0.06)); sw.scale = (400, 2.2, 0.12)
    sw2 = add_prim("cube", "SidewalkNear", M["sidewalk"], size=1, location=(0, 6.6, 0.055)); sw2.scale = (400, 1.8, 0.11)
    # snow banks (soft lumps) along road
    for i in range(70):
        x = random.uniform(-60, 90); y = random.choice([7.7, 14.4]) + random.uniform(-0.1, 0.1)
        s = add_prim("uv_sphere", "Bank%d" % i, M["ground"], segments=16, ring_count=8, radius=1, location=(x, y, 0))
        s.scale = (random.uniform(1.2, 2.6), random.uniform(0.35, 0.55), random.uniform(0.2, 0.35)); smooth_shade(s)
    # houses
    xs = -46
    hi = 0
    while xs < 100:
        w = random.uniform(6, 9); d = 7; h = random.uniform(3.0, 4.2)
        cx = xs + w / 2; cy = 22 + random.uniform(-0.5, 1.0)
        mh = M["houses"][hi % len(M["houses"])]
        hb = add_prim("cube", "House%d" % hi, mh, size=1, location=(cx, cy, h / 2)); hb.scale = (w, d, h)
        # gable roof prism
        rh = random.uniform(1.6, 2.3)
        rv = [(-w / 2 - 0.35, -d / 2 - 0.35, h), (w / 2 + 0.35, -d / 2 - 0.35, h), (0, -d / 2 - 0.35, h + rh),
              (-w / 2 - 0.35, d / 2 + 0.35, h), (w / 2 + 0.35, d / 2 + 0.35, h), (0, d / 2 + 0.35, h + rh)]
        rf = [[0, 1, 2], [5, 4, 3], [0, 3, 4, 1], [1, 4, 5, 2], [2, 5, 3, 0]]
        r = mesh_from("Roof%d" % hi, rv, rf, M["snowroof"]); r.location = (cx, cy, 0)
        tr = mesh_from("RoofTrim%d" % hi, [(p[0], p[1] - 0.02, p[2] - 0.12) for p in rv], rf, M["roof"]); tr.location = (cx, cy, 0)
        # windows + door
        nwin = 2 if w < 7.5 else 3
        for k in range(nwin):
            wx = cx - w / 2 + (k + 0.5) * w / nwin
            wn = add_prim("cube", "HWin%d_%d" % (hi, k), M["housewin"], size=1, location=(wx, cy - d / 2 - 0.03, h * 0.55))
            wn.scale = (1.0, 0.06, 0.9)
            fr = add_prim("cube", "HWinF%d_%d" % (hi, k), M["snowroof"], size=1, location=(wx, cy - d / 2 - 0.02, h * 0.55))
            fr.scale = (1.2, 0.04, 1.1)
        # chimney occasionally
        if random.random() < 0.5:
            ch = add_prim("cube", "Chim%d" % hi, M["roof"], size=1, location=(cx + w * 0.25, cy, h + rh * 0.6)); ch.scale = (0.6, 0.6, 1.4)
        # garage/ fence
        xs += w + random.uniform(2.5, 4.5); hi += 1
    # bare trees
    def tree(name, base, height):
        segs = []
        def branch(p, d, length, rad, depth):
            e = p + d * length
            c = add_prim("cylinder", name + "b", M["bark"], vertices=6, radius=rad, depth=length,
                         location=(p + e) / 2)
            c.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
            segs.append(c)
            if depth == 0: return
            for k in range(random.choice([2, 3])):
                nd = (d + Vector((random.uniform(-.9, .9), random.uniform(-.4, .4), random.uniform(-.1, .5)))).normalized()
                branch(e, nd, length * random.uniform(0.55, 0.75), rad * 0.62, depth - 1)
        branch(Vector(base), Vector((0, 0, 1)), height * 0.4, height * 0.035, 4)
        return join(segs, name)
    for i in range(16):
        x = -40 + i * 9 + random.uniform(-2, 2)
        tree("Tree%d" % i, (x, 18.3 + random.uniform(-0.5, 0.5), 0), random.uniform(6, 9))
    for i in range(6):
        tree("TreeFar%d" % i, (-30 + i * 14 + random.uniform(-3, 3), 30, 0), random.uniform(9, 12))
    # sky backdrop: big curved plane with gradient emission (keys drive top/bottom colors)
    sky = add_prim("plane", "SkyCard", None, size=1, location=(10, 70, 20)); sky.scale = (320, 120, 1)
    sky.rotation_euler = (math.radians(90), 0, 0)
    m = bpy.data.materials.new("SkyGrad"); m.use_nodes = True
    N = m.node_tree.nodes; L = m.node_tree.links
    for n in list(N): N.remove(n)
    out = N.new("ShaderNodeOutputMaterial"); em = N.new("ShaderNodeEmission")
    tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["UV"], sep.inputs[0])
    mr = N.new("ShaderNodeMapRange"); mr.inputs[1].default_value = 0.45; mr.inputs[2].default_value = 0.7
    L.new(sep.outputs[1], mr.inputs[0])
    mix = N.new("ShaderNodeMix"); mix.data_type = 'RGBA'; mix.name = "SkyMix"
    L.new(mr.outputs[0], mix.inputs[0]); L.new(mix.outputs[2], em.inputs[0])
    em.inputs[1].default_value = 1.0
    L.new(em.outputs[0], out.inputs[0])
    sky.data.materials.append(m)
    M["sky"] = m
    # moon
    moon = add_prim("uv_sphere", "Moon", None, segments=32, ring_count=16, radius=2.2, location=(14, 66, 24))
    mm = bpy.data.materials.new("MoonMat"); mm.use_nodes = True
    mb = mm.node_tree.nodes["Principled BSDF"]
    mb.inputs["Emission Color"].default_value = (1, 0.97, 0.88, 1); mb.inputs["Emission Strength"].default_value = 6
    moon.data.materials.append(mm); smooth_shade(moon)
    # stars
    stars = []
    for i in range(140):
        s = add_prim("ico_sphere", "Star", None, subdivisions=1, radius=random.uniform(0.05, 0.14),
                     location=(random.uniform(-60, 80), 68, random.uniform(16, 60)))
        stars.append(s)
    st = join(stars, "Stars")
    sm = bpy.data.materials.new("StarMat"); sm.use_nodes = True
    sb = sm.node_tree.nodes["Principled BSDF"]; sb.inputs["Emission Color"].default_value = (1, 1, 1, 1)
    sb.inputs["Emission Strength"].default_value = 8
    st.data.materials.clear(); st.data.materials.append(sm)
    return moon, st

MOON, STARS = build_env()

# frost/snow sitting on car body (hood + roof): thin white caps animated via visibility
def snow_caps(car, prefix):
    caps = []
    hood = add_prim("cube", prefix + "HoodSnow", M["snowroof"], size=1, location=(0, -1.5, 1.005))
    hood.scale = (1.58, 0.96, 0.025); hood.rotation_euler = (math.radians(7.4), 0, 0); bevel(hood, 0.012, 3)
    roof = add_prim("cube", prefix + "RoofSnow", M["snowroof"], size=1, location=(0, 0.38, 1.645))
    roof.scale = (1.3, 1.1, 0.025); bevel(roof, 0.012, 2)
    for o in (hood, roof): o.parent = car["root"]; caps.append(o)
    return caps
CAPS = snow_caps(CAR, "Car_")
BCAPS = snow_caps(BLUE, "Blue_")

# ---------------------------------------------------------------- COVER (windshield cover + flaps + magnets + mirror covers)
def build_cover():
    q = CAR["wsq"]; n = CAR["wsn"]
    # main panel, a bit larger than glass, slightly above surface
    def P(u, v, off): return ws_point(u, v, off)
    gu, gv = 12, 8
    verts = []; faces = []
    for j in range(gv + 1):
        for i in range(gu + 1):
            u = -0.08 + 1.16 * i / gu; v = -0.12 + 1.2 * j / gv
            verts.append(tuple(P(u, v, 0.03)))
    for j in range(gv):
        for i in range(gu):
            a = j * (gu + 1) + i
            faces.append([a, a + 1, a + gu + 2, a + gu + 1])
    cov = mesh_from("Cover", verts, faces, M["quilt"])
    uvl = cov.data.uv_layers.new(name="UV")
    for poly in cov.data.polygons:
        for li in poly.loop_indices:
            vi = cov.data.loops[li].vertex_index
            i, j = vi % (gu + 1), vi // (gu + 1)
            uvl.data[li].uv = (i / gu * 1.6, j / gv * 1.1)
    sol = cov.modifiers.new("thick", "SOLIDIFY"); sol.thickness = 0.018; sol.offset = 1
    bevel(cov, 0.006, 2)
    smooth_shade(cov)
    # side ear flaps (go into doors) - wrap over A pillar toward front side windows
    flaps = []
    for sx in (-1, 1):
        top = P(0.5 + sx * 0.56, 1.0, 0.03); bot = P(0.5 + sx * 0.6, 0.06, 0.03)
        rb = Vector((sx * 0.905, -0.45, 1.1)); rt = Vector((sx * 0.775, -0.05, 1.5))
        fv = [tuple(top), tuple(bot), tuple(rb), tuple(rt)]
        fl = mesh_from("Flap%d" % sx, fv, [[0, 1, 2, 3] if sx > 0 else [3, 2, 1, 0]], M["quilt"])
        fl.data.uv_layers.new(name="UV")
        s2 = fl.modifiers.new("thick", "SOLIDIFY"); s2.thickness = 0.012
        flaps.append(fl)
    # magnets on top edge
    mags = []
    for k in range(4):
        u = 0.14 + k * 0.24
        p = P(u, 0.97, 0.05)
        mg = add_prim("cylinder", "Magnet%d" % k, M["magnet"], vertices=24, radius=0.045, depth=0.012, location=p)
        mg.rotation_euler = n.to_track_quat('Z', 'Y').to_euler(); bevel(mg, 0.004, 2); smooth_shade(mg)
        mags.append(mg)
    croot = empty("CoverRoot", (0, 0, 0))
    for o in [cov] + flaps + mags: o.parent = croot
    # mirror covers
    mcs = []
    for sx in (-1, 1):
        mc = add_prim("uv_sphere", "MirrorCover%d" % sx, M["quilt_mirror"], segments=28, ring_count=14, radius=1,
                      location=(sx * 1.1, -0.82, 1.17))
        mc.scale = (0.185, 0.115, 0.125); smooth_shade(mc)
        for k, dz in enumerate((-0.012, 0.012)):
            sp = add_prim("torus", "MirStripe%d_%d" % (sx, k), M["orange"], major_radius=1, minor_radius=0.05,
                          major_segments=40, minor_segments=8, location=(0, 0, 0))
            sp.parent = mc; sp.location = (0, 0, dz * 10); sp.scale = (1.02, 1.02, 0.45)
            sp.rotation_euler = (0, 0, 0)
        mcs.append(mc)
    return dict(root=croot, cover=cov, flaps=flaps, mags=mags, mcs=mcs)

COV = build_cover()

# frost strips (clear-glass reveal) on windshield: shape-key based growth
def strip(name, u0, u1, vtop, vbot, matx, off=0.004):
    pts_full = [ws_point(u0, vbot, off), ws_point(u1, vbot, off), ws_point(u1, vtop, off), ws_point(u0, vtop, off)]
    pts_zero = [ws_point(u0, vtop - 0.001, off), ws_point(u1, vtop - 0.001, off), ws_point(u1, vtop, off), ws_point(u0, vtop, off)]
    ob = mesh_from(name, [tuple(p) for p in pts_zero], [[0, 1, 2, 3]], matx)
    ob.shape_key_add(name="Basis")
    k = ob.shape_key_add(name="Grow")
    for i, p in enumerate(pts_full): k.data[i].co = p
    return ob

def strip_up(name, u0, u1, vbot, vtop, matx, off=0.004):
    """clear strip that grows upward from bottom (scraper pushes up)."""
    pts_full = [ws_point(u0, vbot, off), ws_point(u1, vbot, off), ws_point(u1, vtop, off), ws_point(u0, vtop, off)]
    pts_zero = [ws_point(u0, vbot, off), ws_point(u1, vbot, off), ws_point(u1, vbot + 0.001, off), ws_point(u0, vbot + 0.001, off)]
    ob = mesh_from(name, [tuple(p) for p in pts_zero], [[0, 1, 2, 3]], matx)
    ob.shape_key_add(name="Basis")
    k = ob.shape_key_add(name="Grow")
    for i, p in enumerate(pts_full): k.data[i].co = p
    return ob

STRIPS = {
 "a": strip_up("StripA", 0.60, 0.72, 0.0, 0.98, M["glass_clear"]),
 "b": strip_up("StripB", 0.48, 0.60, 0.0, 0.98, M["glass_clear"]),
 "c": strip_up("StripC", 0.36, 0.48, 0.0, 0.98, M["glass_clear"]),
}
for s in STRIPS.values(): s.parent = CAR["root"]

# defrost blobs (S4): ellipses growing from bottom
def ellipse(name, u, v, rx, ry, matx):
    c = ws_point(u, v, 0.005); n = CAR["wsn"]
    xa = (CAR["wsq"][1] - CAR["wsq"][0]).normalized(); ya = n.cross(xa).normalized() * -1
    verts = [tuple(c)]
    for i in range(48):
        a = 2 * math.pi * i / 48
        verts.append(tuple(c + xa * math.cos(a) * rx + ya * math.sin(a) * ry))
    faces = [[0, i + 1, (i + 1) % 48 + 1] for i in range(48)]
    ob = mesh_from(name, verts, faces, matx)
    # origin at center for scaling
    ob.data.transform(Matrix.Translation(-c)); ob.location = c
    return ob
DEF = [ellipse("DefrostL", 0.3, 0.02, 0.38, 0.22, M["glass_clear"]), ellipse("DefrostR", 0.7, 0.02, 0.38, 0.22, M["glass_clear"])]
# magnifier reveal (S12): clear-glass disc + ring, sitting just above cover
LENS = ellipse("LensGlass", 0.33, 0.45, 0.2, 0.2, M["glass_clear"])
LENS.location += CAR["wsn"] * 0.06
ring_m = mat("LensRing", srgb("ffd21f"), 0.3, emit=srgb("ffd21f"), estr=0.6)
LRING = add_prim("torus", "LensRing", ring_m, major_radius=0.2, minor_radius=0.014, major_segments=64, minor_segments=8,
                 location=LENS.location + CAR["wsn"] * 0.005)
LRING.rotation_euler = CAR["wsn"].to_track_quat('Z', 'Y').to_euler()
LENS.scale = (1, 1, 1)

# towel (S7): drapes down over windshield (shape key)
def build_towel():
    gu, gv = 10, 10
    full, rolled = [], []
    for j in range(gv + 1):
        for i in range(gu + 1):
            u = -0.04 + 1.08 * i / gu; v = -0.06 + 1.1 * j / gv
            wob = 0.012 * math.sin(i * 1.7 + j * 0.9)
            full.append(ws_point(u, v, 0.02 + wob))
            rolled.append(ws_point(u, 1.04, 0.05 + 0.02 * math.sin(j)) + Vector((0, 0.02 * j, 0.01 * j)))
    faces = []
    for j in range(gv):
        for i in range(gu):
            a = j * (gu + 1) + i
            faces.append([a, a + 1, a + gu + 2, a + gu + 1])
    ob = mesh_from("Towel", [tuple(p) for p in rolled], faces, M["towel"])
    uvl = ob.data.uv_layers.new(name="UV")
    for poly in ob.data.polygons:
        for li in poly.loop_indices:
            vi = ob.data.loops[li].vertex_index
            uvl.data[li].uv = ((vi % (gu + 1)) / gu, (vi // (gu + 1)) / gv)
    ob.shape_key_add(name="Basis"); k = ob.shape_key_add(name="Drape")
    for i, p in enumerate(full): k.data[i].co = p
    s = ob.modifiers.new("thick", "SOLIDIFY"); s.thickness = 0.012
    sub = ob.modifiers.new("sub", "SUBSURF"); sub.levels = 1; sub.render_levels = 2
    smooth_shade(ob)
    return ob
TOWEL = build_towel()

# ---------------------------------------------------------------- ARMS / HANDS / SCRAPER
def build_arm(name, with_scraper=True):
    hand = empty(name + "_Hand")
    glove = add_prim("cube", name + "_Glove", M["glove"], size=1); glove.scale = (0.09, 0.12, 0.06)
    bevel(glove, 0.03, 4); smooth_shade(glove); glove.parent = hand
    thumb = add_prim("cube", name + "_Thumb", M["glove"], size=1, location=(0.055, -0.02, 0.01)); thumb.scale = (0.03, 0.07, 0.035)
    bevel(thumb, 0.012, 3); smooth_shade(thumb); thumb.parent = hand
    for k in range(4):
        fg = add_prim("cube", name + "_Fing%d" % k, M["glove"], size=1, location=(-0.035 + k * 0.023, 0.075, -0.012))
        fg.scale = (0.021, 0.06, 0.03); bevel(fg, 0.009, 2); smooth_shade(fg); fg.parent = hand
    cuff = add_prim("cylinder", name + "_Cuff", M["glove"], vertices=20, radius=0.06, depth=0.07, location=(0, -0.085, 0))
    cuff.rotation_euler = (math.radians(90), 0, 0); smooth_shade(cuff); cuff.parent = hand
    tool = None
    if with_scraper:
        tool = empty(name + "_Tool"); tool.parent = hand
        hdl = add_prim("cylinder", name + "_SHandle", M["scraper"], vertices=20, radius=0.028, depth=0.32, location=(0, 0.05, 0))
        hdl.rotation_euler = (math.radians(90), 0, 0); bevel(hdl, 0.01, 2); smooth_shade(hdl); hdl.parent = tool
        head = add_prim("cube", name + "_SHead", M["scraper"], size=1, location=(0, 0.25, 0)); head.scale = (0.16, 0.08, 0.035)
        bevel(head, 0.012, 3); smooth_shade(head); head.parent = tool
        blade = add_prim("cube", name + "_SBlade", M["scraper_blade"], size=1, location=(0, 0.30, 0)); blade.scale = (0.17, 0.02, 0.012)
        blade.parent = tool
    sh = empty(name + "_Shoulder")
    # sleeve: cylinder from shoulder stretched to hand
    sl = add_prim("cylinder", name + "_Sleeve", M["sleeve"], vertices=24, radius=0.058, depth=1, location=(0, 0.5, 0))
    sl.rotation_euler = (math.radians(-90), 0, 0)
    bpy.context.view_layer.objects.active = sl
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    smooth_shade(sl)
    sl.parent = sh
    c = sl.constraints.new("STRETCH_TO"); c.target = hand; c.rest_length = 1.0; c.volume = 'NO_VOLUME'
    c.keep_axis = 'PLANE_Z'
    return dict(hand=hand, shoulder=sh, sleeve=sl, tool=tool, parts=[glove, thumb, cuff, sl])

ARM_R = build_arm("ArmR", True)
ARM_L = build_arm("ArmL", False)
ARM_R2 = build_arm("ArmR2", False)
for _a in (ARM_R, ARM_L, ARM_R2): _a["hand"].scale = (1.3, 1.3, 1.3)

# ---------------------------------------------------------------- neighbour character (S14)
def build_person():
    root = empty("Person")
    def part(kind, nm, m, loc, scale, **kw):
        o = add_prim(kind, "P_" + nm, m, location=loc, **kw); o.scale = scale; smooth_shade(o); o.parent = root; return o
    part("cylinder", "LegL", M["pants"], (-0.1, 0, 0.42), (0.08, 0.08, 0.42), vertices=16)
    part("cylinder", "LegR", M["pants"], (0.1, 0, 0.42), (0.08, 0.08, 0.42), vertices=16)
    part("uv_sphere", "BootL", M["black"], (-0.1, -0.04, 0.05), (0.09, 0.14, 0.06))
    part("uv_sphere", "BootR", M["black"], (0.1, -0.04, 0.05), (0.09, 0.14, 0.06))
    b = part("cylinder", "Coat", M["coat_purple"], (0, 0, 1.12), (0.25, 0.18, 0.38), vertices=24)
    bevel(b, 0.06, 3)
    part("uv_sphere", "Head", M["skin"], (0, 0, 1.68), (0.14, 0.14, 0.16))
    part("uv_sphere", "Hat", M["hat_teal"], (0, 0, 1.76), (0.155, 0.155, 0.12))
    part("uv_sphere", "Pom", M["hat_teal"], (0, 0, 1.9), (0.05, 0.05, 0.05))
    part("cylinder", "Scarf", M["hat_teal"], (0, 0, 1.5), (0.15, 0.15, 0.05), vertices=20)
    sh = empty("P_Shoulder", (0, 0, 1.4)); sh.parent = root
    arm = add_prim("cylinder", "P_Arm", M["coat_purple"], vertices=12, radius=0.06, depth=0.6, location=(0, 0, -0.3))
    bpy.context.view_layer.objects.active = arm; bpy.ops.object.transform_apply(location=True)
    arm.parent = sh; smooth_shade(arm)
    sc_ = add_prim("cube", "P_Scraper", M["scraper"], size=1, location=(0, 0, -0.68)); sc_.scale = (0.05, 0.05, 0.2); sc_.parent = sh
    return root, sh
PERSON, PERSON_SH = build_person()

# exhaust puffs (S4): small spheres
PUFFS = []
pm = mat("Puff", srgb("eef2f6"), 0.9)
for i in range(10):
    p = add_prim("uv_sphere", "Puff%d" % i, pm, segments=16, ring_count=8, radius=0.25, location=(0.55, 2.4, 0.35))
    smooth_shade(p); PUFFS.append(p)

# ---------------------------------------------------------------- LIGHTS / WORLD / CAMERA
sun = link(bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", 'SUN')))
sun.data.angle = math.radians(6)
sun.rotation_euler = (math.radians(55), 0, math.radians(-35))
fill = link(bpy.data.objects.new("Fill", bpy.data.lights.new("Fill", 'AREA')))
fill.data.size = 8; fill.location = (-4, -9, 6); fill.rotation_euler = (math.radians(60), 0, math.radians(-25))
rim = link(bpy.data.objects.new("Rim", bpy.data.lights.new("Rim", 'AREA')))
rim.data.size = 6; rim.location = (5, 6, 5); rim.rotation_euler = (math.radians(-50), 0, math.radians(140))
world = bpy.data.worlds.new("World"); sc.world = world; world.use_nodes = True
bg = world.node_tree.nodes["Background"]

cam = link(bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")))
sc.camera = cam
cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 36
tgt = empty("CamTarget")
tc = cam.constraints.new("TRACK_TO"); tc.target = tgt; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
cam.data.clip_start = 0.05; cam.data.clip_end = 400

# ---------------------------------------------------------------- keyframe helpers
def key(ob, path, f, val, interp='BEZIER', idx=-1):
    if isinstance(val, (tuple, list, Vector)):
        setattr(ob, path, val) if not path.startswith('[') else None
        getattr(ob, path)[:] = val
    else:
        setattr(ob, path, val)
    ob.keyframe_insert(path, frame=f, index=idx)
    ad = ob.animation_data
    if ad and ad.action:
        for fc in iter_fcurves(ad.action):
            if fc.data_path == path:
                for kp in fc.keyframe_points:
                    if abs(kp.co[0] - f) < 0.01:
                        kp.interpolation = interp

def iter_fcurves(action):
    try:
        return list(action.fcurves)
    except Exception:
        out = []
        for layer in action.layers:
            for strip_ in layer.strips:
                for cb in strip_.channelbags:
                    out += list(cb.fcurves)
        return out

def nodekey(mat_, nodename, f, val, interp='BEZIER', inp=None):
    n = mat_.node_tree.nodes[nodename]
    sock = n.outputs[0] if inp is None else n.inputs[inp]
    sock.default_value = val
    sock.keyframe_insert("default_value", frame=f)
    for fc in iter_fcurves(mat_.node_tree.animation_data.action):
        for kp in fc.keyframe_points:
            if abs(kp.co[0] - f) < 0.01 and nodename in fc.data_path:
                kp.interpolation = interp

def vis(objs, ranges):
    """objs visible only in frame ranges list[(a,b)]; constant keys"""
    if not isinstance(objs, (list, tuple)): objs = [objs]
    for o in objs:
        allo = [o] + [c for c in o.children_recursive]
        for x in allo:
            x.hide_render = True; x.keyframe_insert("hide_render", frame=0)
            x.hide_viewport = False
            for a, b in ranges:
                x.hide_render = False; x.keyframe_insert("hide_render", frame=a)
                x.hide_render = True; x.keyframe_insert("hide_render", frame=b)
            for fc in iter_fcurves(x.animation_data.action):
                for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'

def sk(ob, keyname, f, val, interp='BEZIER'):
    kb = ob.data.shape_keys.key_blocks[keyname]; kb.value = val
    kb.keyframe_insert("value", frame=f)
    for fc in iter_fcurves(ob.data.shape_keys.animation_data.action):
        for kp in fc.keyframe_points:
            if abs(kp.co[0] - f) < 0.01: kp.interpolation = interp

def camkey(f, loc, look, lens=50):
    key(cam, "location", f, Vector(loc)); key(tgt, "location", f, Vector(look))
    cam.data.lens = lens; cam.data.keyframe_insert("lens", frame=f)

def ease(t): return t * t * (3 - 2 * t)

# ---------------------------------------------------------------- LOOKS (time of day)
LOOKS = {
 # sun strength, sun color, sun rot, world col, world str, fill, rim, sky top, sky bottom, house win, moon/star
 "dawn": dict(sun=3.2, sunc=(1.0, 0.78, 0.6), world=srgb("aab8d0"), wstr=0.9, fill=350, rim=250,
              top=srgb("8e9bc4"), bot=srgb("f2b38c"), win=1.5, moon=False),
 "morning": dict(sun=4.2, sunc=(1.0, 0.9, 0.78), world=srgb("c3d0e2"), wstr=1.0, fill=380, rim=250,
                 top=srgb("9fb5d9"), bot=srgb("f6d2b4"), win=0.3, moon=False),
 "night": dict(sun=0.35, sunc=(0.6, 0.72, 1.0), world=srgb("2a3552"), wstr=0.45, fill=160, rim=320,
               top=srgb("0b1330"), bot=srgb("2a3760"), win=6.0, moon=True),
}
sky_mix = M["sky"].node_tree.nodes["SkyMix"]
def look(f, name):
    L_ = LOOKS[name]
    sun.data.energy = L_["sun"]; sun.data.keyframe_insert("energy", frame=f)
    sun.data.color = L_["sunc"]; sun.data.keyframe_insert("color", frame=f)
    bg.inputs[0].default_value = (*L_["world"], 1); bg.inputs[0].keyframe_insert("default_value", frame=f)
    bg.inputs[1].default_value = L_["wstr"]; bg.inputs[1].keyframe_insert("default_value", frame=f)
    fill.data.energy = L_["fill"]; fill.data.keyframe_insert("energy", frame=f)
    rim.data.energy = L_["rim"]; rim.data.keyframe_insert("energy", frame=f)
    sky_mix.inputs[6].default_value = (*L_["bot"], 1); sky_mix.inputs[6].keyframe_insert("default_value", frame=f)
    sky_mix.inputs[7].default_value = (*L_["top"], 1); sky_mix.inputs[7].keyframe_insert("default_value", frame=f)
    hw = M["housewin"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    hw.default_value = L_["win"]; hw.keyframe_insert("default_value", frame=f)

for shot, lk in [("S1", "dawn"), ("S2", "dawn"), ("S3", "dawn"), ("S4", "dawn"), ("S5", "night"), ("S6", "night"),
                 ("S7", "dawn"), ("S9", "dawn"), ("S10", "dawn"), ("S11", "morning"), ("S12", "night"), ("S13", "morning"),
                 ("S14", "dawn")]:
    a, b = SHOTS[shot]
    look(a, lk); look(b - 1, lk)
# make all look keys constant
for idb in (sun.data, fill.data, rim.data, world.node_tree, M["sky"].node_tree, M["housewin"].node_tree):
    if idb.animation_data and idb.animation_data.action:
        for fc in iter_fcurves(idb.animation_data.action):
            for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
vis([MOON, STARS], [SHOTS["S5"], SHOTS["S6"], SHOTS["S12"]])

# ---------------------------------------------------------------- SHOT ANIMATION
R = lambda s: SHOTS[s]
frost_f = M["glass_front"]; frost_s = M["glass_side"]

def frost_all(f, val, interp='CONSTANT'):
    for m_ in (frost_f, frost_s):
        nodekey(m_, "frost", f, val, interp)

# default: full frost everywhere, constant
frost_all(0, 1.3)
nodekey(M["glass_blue"], "frost", 0, 1.3, 'CONSTANT')
nodekey(M["quilt"], "cover_frost", 0, 0.0, 'CONSTANT')

# car snow caps visible when frosty
vis(CAPS, [(0, 296), (570, 633)])
vis(BCAPS, [R("S14")])

# visibility of props
vis(COV["root"], [R("S9"), R("S10"), R("S11"), R("S12"), (633, 672)])
vis(COV["mcs"], [R("S11"), R("S12"), (633, 672)])
vis(TOWEL, [R("S7")])
vis(CAR["wipers"], [(0, 423), (672, 793)])
vis(DEF, [R("S4")])
vis([LENS, LRING], [(588, 633)])
vis(PUFFS, [R("S4")])
vis(BLUE["root"], [R("S14")])
vis(PERSON, [R("S14")])
vis([ARM_R["hand"], ARM_R["shoulder"]], [R("S1"), R("S2"), R("S3"), R("S11"), R("S13")])
vis([ARM_L["hand"], ARM_L["shoulder"]], [R("S7"), R("S13")])
vis([ARM_R2["hand"], ARM_R2["shoulder"]], [R("S7")])
for s in STRIPS.values(): vis(s, [(0, 137)])
# tool only on scraping shots
vis(ARM_R["tool"], [R("S1"), R("S2"), R("S3")])

# ---- scraping (S1-S3): strips grow upward as scraper pushes up
def scrape_pass(stripname, u, f0, f1, arm=ARM_R, shoulder=(3.0, -2.1, 1.05)):
    st = STRIPS[stripname]
    sk(st, "Grow", f0, 0.0, 'LINEAR')
    for f in range(f0, f1 + 1, 2):
        t = (f - f0) / max(1, f1 - f0)
        te = ease(t)
        sk(st, "Grow", f, te, 'LINEAR')
        v = 0.98 * te
        p = ws_point(u, v, 0.06)
        key(arm["hand"], "location", f, p + Vector((0.0, -0.05, -0.04)), 'LINEAR')
        # scraper points up the glass
        up = (ws_point(u, 1, 0) - ws_point(u, 0, 0)).normalized()
        rq = up.to_track_quat('Y', 'Z')
        e = rq.to_euler(); e.rotate_axis('Y', math.radians(-15))
        key(arm["hand"], "rotation_euler", f, e, 'LINEAR')
    key(arm["shoulder"], "location", f0, Vector(shoulder))

# stagger: S1 strip a (fast), S2 strip b continuing, S3 strip c
for s in STRIPS.values(): sk(s, "Grow", 0, 0.0, 'CONSTANT')
# hook: at frame 0 the scrape is already 30% in
sk(STRIPS["a"], "Grow", 0, 0.3, 'LINEAR')
scrape_pass("a", 0.66, -8, 30)
sk(STRIPS["b"], "Grow", 30, 0.0, 'CONSTANT')
scrape_pass("b", 0.54, 32, 100)
sk(STRIPS["c"], "Grow", 100, 0.0, 'CONSTANT')
scrape_pass("c", 0.42, 104, 136)
sk(STRIPS["a"], "Grow", 136, 1.0, 'CONSTANT'); sk(STRIPS["b"], "Grow", 136, 1.0, 'CONSTANT'); sk(STRIPS["c"], "Grow", 136, 1.0, 'CONSTANT')

# cameras S1-S3
camkey(0, (1.7, -3.6, 1.75), ws_point(0.62, 0.55), 34)   # hook: close, fast push
camkey(50, (1.3, -3.0, 1.6), ws_point(0.6, 0.55), 34)
camkey(51, (0, -6.6, 1.9), (0, 0, 0.2), 42)             # S2 wide front
camkey(103, (0, -6.0, 1.85), (0, 0, 0.2), 42)
camkey(104, (-1.4, -3.4, 1.9), ws_point(0.45, 0.5), 32)   # S3 close other side
camkey(136, (-1.1, -3.0, 1.8), ws_point(0.47, 0.52), 32)

# ---- S4: idling, headlights on, defrost blobs grow, exhaust puffs
a, b = R("S4")
camkey(a, (0, -6.4, 1.8), (0, 0, 0.2), 42); camkey(b - 1, (0, -5.8, 1.75), (0, 0, 0.2), 42)
hl = M["headlight"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
hl.default_value = 0; hl.keyframe_insert("default_value", frame=0)
hl.default_value = 0; hl.keyframe_insert("default_value", frame=a - 1)
hl.default_value = 12; hl.keyframe_insert("default_value", frame=a + 3)
hl.default_value = 12; hl.keyframe_insert("default_value", frame=b - 1)
hl.default_value = 0; hl.keyframe_insert("default_value", frame=b)
tlm = M["taillight"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
tlm.default_value = 0; tlm.keyframe_insert("default_value", frame=0)
for d in DEF:
    key(d, "scale", a, (0.05, 0.05, 0.05)); key(d, "scale", a + 8, (0.12, 0.12, 0.12)); key(d, "scale", b - 1, (1.0, 1.0, 1.0))
for i, p in enumerate(PUFFS):
    st_ = a + i * 5; base = Vector((0.55 + random.uniform(-0.05, 0.05), 2.35, 0.32))
    key(p, "location", st_, base); key(p, "scale", st_, (0.2, 0.2, 0.2))
    key(p, "location", st_ + 26, base + Vector((random.uniform(-0.6, 0.3), 1.6, 1.0))); key(p, "scale", st_ + 26, (1.6, 1.6, 1.6))
    key(p, "scale", st_ + 34, (0.01, 0.01, 0.01))
# car shake while idling (subtle)
key(CAR["root"], "location", 0, Vector((0, 0, 0)), 'CONSTANT')
for f in range(a, b, 2):
    key(CAR["root"], "location", f, Vector((0, 0, 0.004 * math.sin(f * 2.3))), 'LINEAR')
key(CAR["root"], "location", b, Vector((0, 0, 0)), 'CONSTANT')

# ---- S5: night, frost regrows overnight on clean glass
a, b = R("S5")
frost_all(a, 0.0, 'LINEAR'); frost_all(b - 4, 1.3, 'CONSTANT')
camkey(a, (0, -7.2, 2.0), (0, 0, 0.25), 42); camkey(b - 1, (0, -6.4, 1.9), (0, 0, 0.25), 42)
# ---- S6: night closer on glass, frost full
a, b = R("S6")
frost_all(a, 1.3, 'CONSTANT')
camkey(a, (0, -6.0, 2.3), (0, -0.2, 0.45), 42); camkey(b - 1, (0, -5.4, 2.25), (0, -0.2, 0.5), 42)

# ---- S7: towel laid by two hands, glass frost-free under it (towel shot shows morning before)
a, b = R("S7")
frost_all(a, 0.0, 'CONSTANT')
sk(TOWEL, "Drape", 0, 0.0, 'CONSTANT'); sk(TOWEL, "Drape", a, 0.0); sk(TOWEL, "Drape", a + 30, 1.0); sk(TOWEL, "Drape", b, 1.0)
camkey(a, (0, -6.0, 2.0), (0, 0, 0.25), 42); camkey(b - 1, (0, -5.4, 1.95), (0, 0, 0.25), 42)
for arm, u, sh in ((ARM_L, 0.1, (-2.4, -3.2, 0.9)), (ARM_R2, 0.9, (2.4, -3.2, 0.9))):
    key(arm["shoulder"], "location", a, Vector(sh))
    for f in range(a, a + 42, 3):
        t = min(1, (f - a) / 30)
        v = 1.05 - 1.1 * ease(t)
        p = ws_point(u, max(v, -0.05), 0.09)
        key(arm["hand"], "location", f, p, 'LINEAR')
        key(arm["hand"], "rotation_euler", f, Euler((math.radians(-60), 0, math.radians(180 if u < 0.5 else 180))), 'LINEAR')
    # hands retreat
    key(arm["hand"], "location", a + 54, Vector(sh) + Vector((0, 0.5, 0.4)))
# wipers flip up then down onto towel
for w in CAR["wipers"]:
    r0 = w.rotation_euler.copy()
    key(w, "rotation_euler", 0, r0, 'CONSTANT')

# ---- S8 is 2D (product card) -> park camera
camkey(359, (0, -11, 2.0), (0, 0, 1), 42)

# ---- S9: cover drops onto windshield & magnets clack
a, b = R("S9")
frost_all(a, 0.0, 'CONSTANT')
croot = COV["root"]
key(croot, "location", 0, Vector((0, 0, 2.2)), 'CONSTANT')
key(croot, "location", a, Vector((0, 0.3, 2.4)))
key(croot, "location", a + 10, Vector((0, 0, -0.025)))
key(croot, "location", a + 13, Vector((0, 0, 0.01)))
key(croot, "location", a + 16, Vector((0, 0, 0.0)))
key(croot, "location", b, Vector((0, 0, 0.0)))
camkey(a, (0.4, -6.2, 2.3), (0, -0.3, 0.35), 42); camkey(b - 1, (0.2, -5.4, 2.2), (0, -0.4, 0.45), 42)
# magnets pulse (scale pop) after landing
for k, mg in enumerate(COV["mags"]):
    s0 = mg.scale.copy()
    key(mg, "scale", a + 14 + k * 2, s0); key(mg, "scale", a + 17 + k * 2, s0 * 1.6); key(mg, "scale", a + 21 + k * 2, s0)

# ---- S10: side view of driver door closing on flap (car rotated so left side faces camera)
a, b = R("S10")
key(CAR["root"], "rotation_euler", 0, Euler((0, 0, 0)), 'CONSTANT')
key(CAR["root"], "rotation_euler", a, Euler((0, 0, math.radians(90))), 'CONSTANT')
key(CAR["root"], "rotation_euler", b, Euler((0, 0, 0)), 'CONSTANT')
for o in [croot]:
    key(o, "rotation_euler", 0, Euler((0, 0, 0)), 'CONSTANT')
    key(o, "rotation_euler", a, Euler((0, 0, math.radians(90))), 'CONSTANT')
    key(o, "rotation_euler", b, Euler((0, 0, 0)), 'CONSTANT')
# door: separate panel hinged at front edge; after rotation car left side faces -Y
door_m = M["car"]
hinge = empty("DoorHinge")
door = mesh_from("Door", [(-0.025, 0, -0.33), (-0.025, 1.24, -0.33), (-0.025, 1.24, 0.29), (-0.025, 0, 0.29),
                          (0.025, 0, -0.33), (0.025, 1.24, -0.33), (0.025, 1.24, 0.29), (0.025, 0, 0.29)],
                 [[3, 2, 1, 0], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]], door_m)
bevel(door, 0.02, 3); smooth_shade(door); door.parent = hinge
dw = mesh_from("DoorWin", [(0.0, 0.08, 0.3), (0.0, 1.2, 0.3), (0.06, 1.15, 0.74), (0.06, 0.62, 0.8)], [[0, 1, 2, 3]], M["glass_clear"])
dw.parent = hinge
dfr = mesh_from("DoorFrame", [(0.0, 0.02, 0.29), (0.06, 0.58, 0.84), (0.06, 1.2, 0.79), (0.06, 1.24, 0.74), (0.06, 0.62, 0.79), (0.0, 0.1, 0.29)],
                [[0, 1, 4, 5], [1, 2, 3, 4]], door_m)
s_ = dfr.modifiers.new("t", "SOLIDIFY"); s_.thickness = 0.03; dfr.parent = hinge
opening = add_prim("cube", "DoorOpening", M["interior"], size=1); opening.scale = (0.02, 1.2, 0.62)
seatS = add_prim("cube", "SeatSide", M["seat"], size=1); seatS.scale = (0.05, 0.55, 0.5)
bevel(seatS, 0.06, 3)
hinge.location = (-0.935, -0.98, 0.78); opening.location = (-0.92, -0.36, 0.76); seatS.location = (-0.9, -0.05, 0.85)
for o in (hinge, opening, seatS): o.parent = CAR["root"]
vis([hinge, opening, seatS], [R("S10")])
key(hinge, "rotation_euler", a, Euler((0, 0, math.radians(55))))
key(hinge, "rotation_euler", a + 12, Euler((0, 0, math.radians(55))))
key(hinge, "rotation_euler", a + 22, Euler((0, 0, math.radians(-1.5))))
key(hinge, "rotation_euler", a + 25, Euler((0, 0, 0)))
camkey(a, (0.35, -4.6, 1.5), (0.35, 0, 0.65), 32); camkey(b - 1, (0.35, -4.2, 1.5), (0.35, 0, 0.7), 32)

# ---- S11: mirror cover slipped onto mirror by gloved hand
a, b = R("S11")
mc = COV["mcs"][0]  # left mirror (sx=-1)
mloc = mc.location.copy(); msc = mc.scale.copy()
key(mc, "location", a, mloc + Vector((-0.4, 0.45, 0.05))); key(mc, "scale", a, msc * 1.15)
key(mc, "location", a + 22, mloc); key(mc, "scale", a + 22, msc * 1.0)
key(mc, "location", b, mloc)
key(ARM_R["shoulder"], "location", a, Vector((-2.0, 1.0, 1.1)))
key(ARM_R["hand"], "location", a, mloc + Vector((-0.55, 0.55, 0.05)))
key(ARM_R["hand"], "rotation_euler", a, Euler((0, math.radians(90), math.radians(-90))))
key(ARM_R["hand"], "location", a + 22, mloc + Vector((-0.2, 0.12, 0.0)))
key(ARM_R["hand"], "location", a + 34, mloc + Vector((-0.24, 0.16, 0.0)))
key(ARM_R["hand"], "location", b, mloc + Vector((-0.7, 0.8, 0.1)))
camkey(a, (-2.2, -3.4, 2.1), (-0.8, -0.8, 1.0), 42); camkey(b - 1, (-2.0, -3.1, 2.0), (-0.85, -0.8, 1.02), 42)

# ---- S12: night - frost forms on the cover, lens reveals clear glass beneath
a, b = R("S12")
nodekey(M["quilt"], "cover_frost", a, 0.0, 'LINEAR'); nodekey(M["quilt"], "cover_frost", a + 28, 1.2, 'CONSTANT')
nodekey(M["quilt"], "cover_frost", 633, 1.2, 'CONSTANT'); nodekey(M["quilt"], "cover_frost", 672, 0.0, 'CONSTANT')
frost_all(a, 0.0, 'CONSTANT')
key(LENS, "scale", 588, (0.01, 0.01, 0.01)); key(LENS, "scale", 596, (1.12, 1.12, 1.12)); key(LENS, "scale", 600, (1, 1, 1))
key(LRING, "scale", 588, (0.01, 0.01, 0.01)); key(LRING, "scale", 596, (1.12, 1.12, 1.12)); key(LRING, "scale", 600, (1, 1, 1))
camkey(a, (0, -6.6, 2.1), (0, 0, 0.25), 42); camkey(b - 1, (0, -5.4, 2.0), (0, -0.2, 0.4), 42)

# ---- S13: morning - hands pull cover off (slides right & up), mirror covers removed, clear glass
a, b = R("S13")
key(croot, "location", a, Vector((0, 0, 0)))
key(croot, "location", a + 8, Vector((0, 0, 0.03)))
key(croot, "location", a + 26, Vector((3.4, -0.6, 0.9)))
key(croot, "rotation_euler", a + 8, Euler((0, 0, 0)))
key(croot, "rotation_euler", a + 26, Euler((0, math.radians(-25), math.radians(-12))))
for mcx in COV["mcs"]:
    l0 = mcx.location.copy()
    key(mcx, "location", a, l0); key(mcx, "location", a + 20, l0); key(mcx, "location", a + 30, l0 + Vector((math.copysign(0.6, l0.x), -0.4, 0.5)))
    s0_ = mcx.scale.copy(); key(mcx, "scale", a + 20, s0_); key(mcx, "scale", a + 30, s0_ * 0.01)
key(ARM_R["shoulder"], "location", a, Vector((3.2, -3.0, 0.8)))
key(ARM_R["hand"], "location", a, ws_point(1.02, 0.55, 0.1))
key(ARM_R["hand"], "rotation_euler", a, Euler((math.radians(-70), 0, math.radians(90))))
key(ARM_R["hand"], "location", a + 8, ws_point(1.02, 0.55, 0.12))
key(ARM_R["hand"], "location", a + 26, Vector((3.5, -0.7, 2.0)))
key(ARM_L["shoulder"], "location", a, Vector((3.0, -3.4, 0.4)))
key(ARM_L["hand"], "location", a, ws_point(1.0, 0.2, 0.1))
key(ARM_L["hand"], "rotation_euler", a, Euler((math.radians(-70), 0, math.radians(90))))
key(ARM_L["hand"], "location", a + 8, ws_point(1.0, 0.2, 0.12))
key(ARM_L["hand"], "location", a + 26, Vector((3.4, -0.9, 1.6)))
# lights blink "go"
hl.default_value = 0; hl.keyframe_insert("default_value", frame=a + 34)
hl.default_value = 14; hl.keyframe_insert("default_value", frame=a + 37)
hl.default_value = 0; hl.keyframe_insert("default_value", frame=a + 41)
hl.default_value = 14; hl.keyframe_insert("default_value", frame=a + 44)
hl.default_value = 14; hl.keyframe_insert("default_value", frame=b - 1)
hl.default_value = 0; hl.keyframe_insert("default_value", frame=b + 46)
camkey(a, (0, -6.2, 1.95), (0, 0, 0.2), 42); camkey(b - 1, (0, -5.6, 1.9), (0, 0, 0.2), 42)

# ---- S14: side street - neighbour scraping blue car, red car drives away left
a, b = R("S14")
key(CAR["root"], "rotation_euler", a, Euler((0, 0, math.radians(-90))), 'CONSTANT')
key(CAR["root"], "location", a, Vector((60.5, -4.6, 0)), 'LINEAR')
key(CAR["root"], "location", a + 10, Vector((59.8, -4.6, 0)))
key(CAR["root"], "location", b, Vector((52.0, -4.6, 0)))
key(CAR["root"], "location", b + 1, Vector((0, 0, 0)), 'CONSTANT')
key(CAR["root"], "rotation_euler", b + 1, Euler((0, 0, 0)), 'CONSTANT')
BLUE["root"].rotation_euler = (0, 0, math.radians(-90)); BLUE["root"].location = (61.5, 0.2, 0)
PERSON.location = (63.4, -0.95, 0); PERSON.rotation_euler = (0, 0, math.radians(200))
for f in range(a, b + 1, 4):
    key(PERSON_SH, "rotation_euler", f, Euler((math.radians(-95 + 25 * math.sin(f * 0.55)), 0, 0)), 'LINEAR')
camkey(a, (61.4, -10.4, 1.6), (61.4, 0, 0.35), 35); camkey(b - 1, (60.6, -10.1, 1.6), (60.6, 0, 0.35), 35)
# exhaust stays off; wheels roll - skip (small)

# ---- S15 2D
camkey(734, (0, -11, 2.0), (0, 0, 1), 42)

# make camera cuts hard: set constant interpolation between shot end and next start
for ob_ in (cam, tgt):
    for fc in iter_fcurves(ob_.animation_data.action):
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'
            kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'
        for i in range(len(fc.keyframe_points) - 1):
            k0, k1 = fc.keyframe_points[i], fc.keyframe_points[i + 1]
            if k1.co[0] - k0.co[0] <= 1.01:
                k0.interpolation = 'CONSTANT'
# simple camera micro-shake on hook & impacts
for f in range(0, 12):
    pass

# ---------------------------------------------------------------- ANCHORS for 2D labels
ANCH = {
 "glass": ws_point(0.92, 0.95, 0.05),
 "towel": ws_point(0.5, 0.6, 0.05),
 "magnet": None, "doorflap": None, "mirror": None,
}
anc = {}
for k_, p in ANCH.items():
    e = empty("A_" + k_, p if p is not None else (0, 0, 0)); anc[k_] = e
    e.parent = CAR["root"]
anc["magnet"].parent = COV["mags"][2]; anc["magnet"].location = (0, 0, 0)
anc["doorflap"].parent = COV["flaps"][0]; anc["doorflap"].location = tuple(sum((Vector(v.co) for v in COV["flaps"][0].data.vertices), Vector()) / 4)
anc["mirror"].parent = COV["mcs"][0]; anc["mirror"].location = (0, 0, 1.0)

# ---------------------------------------------------------------- RENDER SETTINGS
sc.render.engine = 'CYCLES'
cy = sc.cycles
cy.device = 'CPU'
cy.samples = 10
cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.05
cy.use_denoising = True
try:
    cy.denoiser = 'OPENIMAGEDENOISE'
except Exception:
    pass
cy.max_bounces = 4; cy.diffuse_bounces = 2; cy.glossy_bounces = 2; cy.transmission_bounces = 2
cy.transparent_max_bounces = 6; cy.caustics_reflective = False; cy.caustics_refractive = False
cy.blur_glossy = 1.0
sc.render.use_persistent_data = True
sc.view_settings.view_transform = 'AgX'
try:
    sc.view_settings.look = 'AgX - Punchy'
except Exception:
    pass
sc.view_settings.exposure = 0.25
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_depth = '8'
sc.render.film_transparent = False

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "windshield_ad.blend"))
print("BUILD OK")
