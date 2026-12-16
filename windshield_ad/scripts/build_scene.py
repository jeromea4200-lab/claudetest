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
    """Windshield glass. Node 'flake' = 0: soft even layer of snow/frost (scraping shots);
    'flake' = 1: snowflake ice crystals growing on clear glass (overnight shot). Growth driven by the frost_key Value node."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    for n in list(N): N.remove(n)
    out = N.new("ShaderNodeOutputMaterial")
    def math_(op, a=None, b=None, clamp=False):
        n = N.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        for k, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[k].default_value = v
            else: L.new(v, n.inputs[k])
        return n.outputs[0]
    def mixv(fac, a, b):
        n = N.new("ShaderNodeMix"); n.data_type = 'FLOAT'
        L.new(fac, n.inputs[0]); L.new(a, n.inputs[2]); L.new(b, n.inputs[3]); return n.outputs[0]
    g = N.new("ShaderNodeBsdfPrincipled")
    g.inputs["Base Color"].default_value = (*srgb("1c2a3c"), 1)
    g.inputs["Roughness"].default_value = 0.06; g.inputs["Coat Weight"].default_value = 0.5
    tr = N.new("ShaderNodeBsdfTransparent")
    tmix = N.new("ShaderNodeMixShader"); tmix.inputs[0].default_value = 0.22
    L.new(g.outputs[0], tmix.inputs[1]); L.new(tr.outputs[0], tmix.inputs[2])
    tc = N.new("ShaderNodeTexCoord")
    grow = N.new("ShaderNodeValue"); grow.name = frost_key; grow.label = frost_key; grow.outputs[0].default_value = 1.2
    flk = N.new("ShaderNodeValue"); flk.name = "flake"; flk.label = "flake"; flk.outputs[0].default_value = 0.0
    # ---- snow layer: soft white with gentle drifts, fine grain and sparkle specks
    n1 = N.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 4.0; n1.inputs["Detail"].default_value = 3
    n2 = N.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 90; n2.inputs["Detail"].default_value = 2
    vs = N.new("ShaderNodeTexVoronoi"); vs.inputs["Scale"].default_value = 46
    for n_ in (n1, n2, vs): L.new(tc.outputs["Object"], n_.inputs["Vector"])
    scol = N.new("ShaderNodeValToRGB")
    scol.color_ramp.elements[0].position = 0.3; scol.color_ramp.elements[0].color = (*srgb("dbe7f4"), 1)
    scol.color_ramp.elements[1].position = 0.7; scol.color_ramp.elements[1].color = (1, 1, 1, 1)
    L.new(n1.outputs["Fac"], scol.inputs[0])
    spark = math_('LESS_THAN', vs.outputs["Distance"], 0.085)
    # ---- snowflake crystals (image: R = crystal mask, G = growth order)
    img = N.new("ShaderNodeTexImage")
    img.image = bpy.data.images.load(os.path.join(ROOT, "assets", "frost_flakes.png"), check_existing=True)
    img.image.colorspace_settings.name = 'Non-Color'; img.extension = 'EXTEND'
    L.new(tc.outputs["UV"], img.inputs["Vector"])
    sepi = N.new("ShaderNodeSeparateColor"); L.new(img.outputs["Color"], sepi.inputs[0])
    fgrow = math_('MULTIPLY', math_('SUBTRACT', math_('MULTIPLY', grow.outputs[0], 0.9), sepi.outputs[1]), 7, clamp=True)
    cryst = math_('MULTIPLY', math_('MULTIPLY', sepi.outputs[0], fgrow), 1.0, clamp=True)
    # frozen-over film between the crystals: pale icy-blue glaze that thickens as the night goes on
    haze = math_('MULTIPLY', math_('MULTIPLY', grow.outputs[0], 0.42, clamp=True), math_('ADD', math_('MULTIPLY', n1.outputs["Fac"], 0.7), 0.35))
    fmask = math_('MAXIMUM', cryst, haze)
    # ---- snow coverage: grows from the glass edges inward
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["UV"], sep.inputs[0])
    emin = math_('MINIMUM', math_('PINGPONG', sep.outputs[0], 0.5), math_('PINGPONG', sep.outputs[1], 0.5))
    mixn = N.new("ShaderNodeMath"); mixn.operation = 'MULTIPLY_ADD'; mixn.inputs[1].default_value = 0.55
    L.new(emin, mixn.inputs[0]); L.new(n1.outputs["Fac"], mixn.inputs[2])
    smask = math_('MULTIPLY', math_('SUBTRACT', grow.outputs[0], mixn.outputs[0]), 14, clamp=True)
    smask = math_('MULTIPLY', smask, 0.97)
    # ---- frost shader shared by both looks
    f = N.new("ShaderNodeBsdfPrincipled")
    f.inputs["Roughness"].default_value = 0.55; f.inputs["Subsurface Weight"].default_value = 0.25
    ice = N.new("ShaderNodeMix"); ice.data_type = 'RGBA'                     # icy blue: blue glaze -> bright cyan-white crystal cores
    ice.inputs[6].default_value = (*srgb("4f9fe0"), 1); ice.inputs[7].default_value = (*srgb("c9ecff"), 1)
    L.new(cryst, ice.inputs[0])
    col = N.new("ShaderNodeMix"); col.data_type = 'RGBA'
    L.new(flk.outputs[0], col.inputs[0]); L.new(scol.outputs[0], col.inputs[6]); L.new(ice.outputs[2], col.inputs[7])
    L.new(mixv(flk.outputs[0], math_('ADD', 0.55, 0.0), math_('ADD', 0.18, 0.0)), f.inputs["Roughness"])   # ice is glossier than snow
    L.new(math_('MULTIPLY', flk.outputs[0], 0.6), f.inputs["Coat Weight"])
    L.new(col.outputs[2], f.inputs["Base Color"]); L.new(col.outputs[2], f.inputs["Emission Color"])
    L.new(math_('ADD', mixv(flk.outputs[0], math_('MULTIPLY', spark, 1.6), math_('ADD', math_('MULTIPLY', cryst, 0.75), 0.25)), 0.14), f.inputs["Emission Strength"])
    hgt = mixv(flk.outputs[0], math_('ADD', math_('MULTIPLY', n1.outputs["Fac"], 1.0), math_('MULTIPLY', n2.outputs["Fac"], 0.12)), sepi.outputs[0])
    bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.5; bump.inputs["Distance"].default_value = 0.02
    L.new(hgt, bump.inputs["Height"]); L.new(bump.outputs[0], f.inputs["Normal"])
    fm = N.new("ShaderNodeMixShader")
    L.new(mixv(flk.outputs[0], smask, fmask), fm.inputs[0]); L.new(tmix.outputs[0], fm.inputs[1]); L.new(f.outputs[0], fm.inputs[2])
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
M["glass_wipe"] = clear_glass("GlassWipe")
M["glass_wipe"].node_tree.nodes["Mix Shader"].inputs[0].default_value = 0.0   # opaque: ice underneath must not show through cleared areas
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
        cr.color_ramp.elements[0].position = 0.3; cr.color_ramp.elements[0].color = (*srgb("dbe7f4"), 1)
        cr.color_ramp.elements[1].position = 0.7; cr.color_ramp.elements[1].color = (1, 1, 1, 1)
        sn_ = N.new("ShaderNodeTexNoise"); sn_.inputs["Scale"].default_value = 5.0; sn_.inputs["Detail"].default_value = 3
        L.new(tc.outputs["Object"], sn_.inputs["Vector"]); L.new(sn_.outputs["Fac"], cr.inputs[0])   # soft snow, not cracked ice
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

U_START, U_END = 0.88, 0.48
ROWS = {"a": (0.64, 0.92), "b": (0.36, 0.64), "c": (0.08, 0.36)}
def strip_side(name, v0, v1, matx, off=0.004):
    full = [ws_point(U_END, v0, off), ws_point(U_START, v0, off), ws_point(U_START, v1, off), ws_point(U_END, v1, off)]
    zero = [ws_point(U_START - 0.001, v0, off), ws_point(U_START, v0, off), ws_point(U_START, v1, off), ws_point(U_START - 0.001, v1, off)]
    ob = mesh_from(name, [tuple(p) for p in zero], [[0, 1, 2, 3]], matx)
    ob.shape_key_add(name="Basis")
    k = ob.shape_key_add(name="Grow")
    for i, p in enumerate(full): k.data[i].co = p
    return ob
STRIPS = {k_: strip_side("Strip" + k_.upper(), v0, v1, M["glass_wipe"]) for k_, (v0, v1) in ROWS.items()}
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
DEF = [ellipse("DefrostL", 0.3, 0.02, 0.38, 0.22, M["glass_wipe"]), ellipse("DefrostR", 0.7, 0.02, 0.38, 0.22, M["glass_wipe"])]
# magnifier reveal (S12): clear-glass disc + ring, sitting just above cover
LENS = ellipse("LensGlass", 0.33, 0.45, 0.2, 0.2, M["glass_wipe"])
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

# ---------------------------------------------------------------- HERO CHARACTER (fixed-length two-bone limbs, never stretch)
HS = 1.15
def build_hand(name, with_scraper=True):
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
    hand.scale = (HS, HS, HS)
    return dict(hand=hand, tool=tool)

M["coat_blue"] = mat("CoatBlue", srgb("2f5fa8"), 0.75)
M["hat_orange"] = mat("HatOrange", srgb("f0902a"), 0.8)
M["eye_white"] = mat("EyeWhite", srgb("ffffff"), 0.4)
M["pupil"] = mat("Pupil", srgb("14161a"), 0.3)

def limb_bone(name, L, rad, m):
    c = add_prim("cylinder", name, m, vertices=18, radius=rad, depth=L, location=(0, L / 2, 0))
    c.rotation_euler = (math.radians(-90), 0, 0)
    j0 = add_prim("uv_sphere", name + "j0", m, segments=16, ring_count=8, radius=rad * 1.03, location=(0, 0, 0))
    j1 = add_prim("uv_sphere", name + "j1", m, segments=16, ring_count=8, radius=rad * 1.03, location=(0, L, 0))
    ob = join([c, j0, j1], name)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.context.scene.cursor.location = (0, 0, 0)
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    smooth_shade(ob); ob.rotation_mode = 'QUATERNION'
    return ob

ARM_U, ARM_F, LEG_U, LEG_L, HIP_Z = 0.30, 0.28, 0.43, 0.43, 0.85
def build_hero():
    H = {}
    torso = empty("Hero_Torso"); torso.rotation_mode = 'QUATERNION'
    def tp(kind, nm, m, loc, scale, **kw):
        o = add_prim(kind, "Hero_" + nm, m, location=loc, **kw); o.scale = scale; smooth_shade(o); o.parent = torso; return o
    coat = tp("cylinder", "Coat", M["coat_blue"], (0, 0, 0.24), (0.215, 0.155, 0.27), vertices=28); bevel(coat, 0.07, 4)
    tp("uv_sphere", "ShL", M["coat_blue"], (-0.2, 0, 0.455), (0.075, 0.075, 0.075))
    tp("uv_sphere", "ShR", M["coat_blue"], (0.2, 0, 0.455), (0.075, 0.075, 0.075))
    tp("cylinder", "Scarf", M["hat_orange"], (0, 0, 0.525), (0.125, 0.125, 0.04), vertices=20)
    tp("uv_sphere", "Head", M["skin"], (0, 0.005, 0.675), (0.13, 0.13, 0.14))
    tp("uv_sphere", "Hat", M["hat_orange"], (0, -0.005, 0.735), (0.142, 0.142, 0.115))
    tp("uv_sphere", "Pom", M["hat_orange"], (0, -0.005, 0.865), (0.045, 0.045, 0.045))
    for sx in (-1, 1):
        tp("uv_sphere", "Eye%d" % sx, M["eye_white"], (sx * 0.05, 0.112, 0.675), (0.03, 0.02, 0.034))
        tp("uv_sphere", "Pupil%d" % sx, M["pupil"], (sx * 0.05, 0.128, 0.672), (0.014, 0.008, 0.018))
    H["torso"] = torso
    for side in ("L", "R"):
        H["ua" + side] = limb_bone("Hero_UArm" + side, ARM_U, 0.058, M["coat_blue"])
        H["fa" + side] = limb_bone("Hero_FArm" + side, ARM_F, 0.052, M["coat_blue"])
        H["ul" + side] = limb_bone("Hero_ULeg" + side, LEG_U, 0.078, M["pants"])
        H["ll" + side] = limb_bone("Hero_LLeg" + side, LEG_L, 0.066, M["pants"])
        bt = add_prim("uv_sphere", "Hero_Boot" + side, M["black"], segments=16, ring_count=8, radius=1); bt.scale = (0.085, 0.15, 0.075)
        smooth_shade(bt); bt.rotation_mode = 'QUATERNION'; H["boot" + side] = bt
    return H
HERO = build_hero()
HAND_S = build_hand("ArmR", True)    # scraper hand (object name kept so the 2D ice-chip anchor still works)
HAND_O = build_hand("ArmL", False)
for h_ in (HAND_S, HAND_O): h_["hand"].rotation_mode = 'QUATERNION'
HERO_ALL = list(HERO.values()) + [HAND_S["hand"], HAND_O["hand"]]
CLAMPS = []

def _quat(y, z):
    y = y.normalized(); z = (z - y * z.dot(y)).normalized(); x = y.cross(z)
    return Matrix((x, y, z)).transposed().to_quaternion()
def _kq(ob, f, loc, q):
    ob.location = loc; ob.rotation_quaternion = q
    ob.keyframe_insert("location", frame=f); ob.keyframe_insert("rotation_quaternion", frame=f)
def two_bone(S, T, L1, L2, pole, tag=""):
    d = T - S; dist = d.length; mx = 0.97 * (L1 + L2)
    if dist > mx:
        CLAMPS.append((tag, round(dist - mx, 3))); T = S + d.normalized() * mx; d = T - S; dist = mx
    dist = max(dist, abs(L1 - L2) + 0.01)
    dn = d.normalized()
    a = (L1 * L1 - L2 * L2 + dist * dist) / (2 * dist); h = math.sqrt(max(L1 * L1 - a * a, 0.0))
    pp = pole - dn * pole.dot(dn)
    pp = pp.normalized() if pp.length > 1e-5 else Vector((0, 0, -1))
    return S + dn * a + pp * h, T
def _frame(hips_xy, F, lean, hipz):
    Zu = Vector((0, 0, 1)); F = Vector((F[0], F[1], 0)).normalized()
    U = (Zu + F * lean).normalized(); Y = (F - U * F.dot(U)).normalized(); X = Y.cross(U)
    return Vector((hips_xy[0], hips_xy[1], hipz)), F, U, Y, X
def shoulder(hips_xy, F, lean, side, hipz=HIP_Z):
    hips, F, U, Y, X = _frame(hips_xy, F, lean, hipz)
    return hips + X * (0.2 if side == "R" else -0.2) + U * 0.455
def solve_lean(hips_xy, F, wrist, side, lo=0.12, hi=1.15):
    """lean the torso only as far as needed for the wrist to sit inside 90% reach (body moves, arm never stretches)"""
    ln = lo
    while ln < hi and (wrist - shoulder(hips_xy, F, ln, side)).length > 0.9 * (ARM_U + ARM_F): ln += 0.03
    return ln
def hero_pose(f, hips_xy, F, lean, hands=None, feet=None, lift=None):
    """hands: {'L'|'R': (handobj, pos, yaxis, zaxis, weight)}; feet: {'L': Vector, 'R': Vector} ground points"""
    hands = hands or {}; lift = lift or {}
    hipz = HIP_Z
    hips, Fv, U, Y, X = _frame(hips_xy, F, lean, hipz)
    if feet is None:
        feet = {"L": Vector((hips.x, hips.y, 0)) - X * 0.11 * Vector((1, 1, 0)), "R": Vector((hips.x, hips.y, 0)) + X * 0.11 * Vector((1, 1, 0))}
    # drop the hips until both ankles are inside leg reach
    for _ in range(40):
        ok = True
        for sd, sg in (("L", -1), ("R", 1)):
            hj = Vector((hips_xy[0], hips_xy[1], hipz)) + X * 0.1 * sg
            if (feet[sd] + Vector((0, 0, 0.09 + lift.get(sd, 0))) - hj).length > 0.95 * (LEG_U + LEG_L): ok = False
        if ok: break
        hipz -= 0.01
    hips, Fv, U, Y, X = _frame(hips_xy, F, lean, hipz)
    _kq(HERO["torso"], f, hips, _quat(Y, U))
    used = set(id(v[0]) for v in hands.values())
    for sd, sg in (("L", -1), ("R", 1)):
        S = hips + X * 0.2 * sg + U * 0.455
        idle_w = S - U * 0.50 + Y * 0.10 + X * 0.04 * sg
        idle_y, idle_z = (-U + Y * 0.25).normalized(), X * sg
        if sd in hands:
            hob, pos, ya, za, w = hands[sd]
            ya = ya.normalized(); wrist = pos - ya * 0.12 * HS
            wrist = idle_w.lerp(wrist, w); ya = idle_y.lerp(ya, w).normalized(); za = idle_z.lerp(za, w)
        else:
            hob = None; wrist, ya, za = idle_w, idle_y, idle_z
        E, wrist = two_bone(S, wrist, ARM_U, ARM_F, -U * 0.7 - Y * 0.45 + X * 0.45 * sg, "arm%s@%d" % (sd, f))
        _kq(HERO["ua" + sd], f, S, (E - S).to_track_quat('Y', 'Z'))
        _kq(HERO["fa" + sd], f, E, (wrist - E).to_track_quat('Y', 'Z'))
        if hob is None:
            hob = [h_ for h_ in (HAND_S["hand"], HAND_O["hand"]) if id(h_) not in used][0]; used.add(id(hob))
        _kq(hob, f, wrist + ya * 0.12 * HS, _quat(ya, za))
        # legs
        hj = hips + X * 0.1 * sg
        ank = feet[sd] + Vector((0, 0, 0.09 + lift.get(sd, 0)))
        K, ank = two_bone(hj, ank, LEG_U, LEG_L, Y + Vector((0, 0, 0.15)), "leg%s@%d" % (sd, f))
        _kq(HERO["ul" + sd], f, hj, (K - hj).to_track_quat('Y', 'Z'))
        _kq(HERO["ll" + sd], f, K, (ank - K).to_track_quat('Y', 'Z'))
        _kq(HERO["boot" + sd], f, ank + Y * 0.045 - Vector((0, 0, 0.02)), _quat(Vector((Y.x, Y.y, 0)), Vector((0, 0, 1))))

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
for m_ in (frost_f, frost_s):                                      # snow look, except snowflake crystals in the overnight shots
    nodekey(m_, "flake", 0, 0.0, 'CONSTANT'); nodekey(m_, "flake", R("S5")[0], 1.0, 'CONSTANT'); nodekey(m_, "flake", R("S7")[0], 0.0, 'CONSTANT')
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
vis(HERO_ALL, [R("S1"), R("S2"), R("S3"), R("S7"), R("S11"), R("S13")])
for _o in [HAND_S["tool"]] + list(HAND_S["tool"].children_recursive): _o.animation_data_clear()
vis(HAND_S["tool"], [(R("S1")[0], R("S3")[1])])                 # scraper only exists while scraping
for s in STRIPS.values(): vis(s, [(0, 137)])
# tool only on scraping shots
vis(HAND_S["tool"], [R("S1"), R("S2"), R("S3")])

# ---- scraping (S1-S3): a real person stands by the driver door and pushes the scraper across the glass
HERO_XY = (1.27, -0.45)
WS_N = CAR["wsn"]
def blade_pose(row, u):
    v0, v1 = ROWS[row]; vc = (v0 + v1) / 2
    d = (ws_point(0, vc) - ws_point(1, vc)).normalized()          # push direction: away from the person
    ya = (d - WS_N * 0.32).normalized()                           # handle slightly raised off the glass
    blade = ws_point(u, vc, 0.03)
    return blade - ya * 0.30 * HS, ya, WS_N                        # hand position, hand axes
STROKES = [("b", -14, 30), ("a", 38, 74), ("c", 82, 136)]
for st_ in STRIPS.values(): sk(st_, "Grow", -20, 0.0, 'CONSTANT')
def scrape_state(f):
    """returns (hand pos, y axis, z axis) and sets strip growth"""
    for i, (row, f0, f1) in enumerate(STROKES):
        if f0 <= f <= f1:
            te = ease((f - f0) / (f1 - f0)); sk(STRIPS[row], "Grow", f, te, 'LINEAR')
            return blade_pose(row, U_START + (U_END - U_START) * te)
        if i + 1 < len(STROKES) and f1 < f < STROKES[i + 1][1]:
            nrow, nf0, _ = STROKES[i + 1]
            t = ease((f - f1) / (nf0 - f1))
            p0, y0, z0 = blade_pose(row, U_END); p1, y1, z1 = blade_pose(nrow, U_START)
            return p0.lerp(p1, t) + WS_N * 0.14 * math.sin(math.pi * t), y0.lerp(y1, t), z0
    return blade_pose(STROKES[-1][0], U_END)
brace = Vector((0.70, -0.16, 1.66))                                # free hand rests on the roof edge
LEAN_MAX = 0.50                                                    # torso never tips more than ~27 deg: head stays outside the car
HX_NEAR = 1.06                                                     # hips may shift in until the coat touches the fender
_F0 = Vector((-1.0, 0, 0)); _X0 = _frame(HERO_XY, _F0, 0.12, HIP_Z)[4]
FEET_S = {"L": Vector((HERO_XY[0] - 0.02, HERO_XY[1], 0)) - _X0 * 0.14, "R": Vector((HERO_XY[0] - 0.02, HERO_XY[1], 0)) + _X0 * 0.14}   # planted
_short = 0.0
for f in range(-14, 137):
    hp_, ya_, za_ = scrape_state(f)
    wrist = hp_ - ya_ * 0.12 * HS
    hx = HERO_XY[0]; hy = HERO_XY[1]
    while True:                                                    # far reach = shift the hips toward the car first, lean second
        Fh = Vector((-1.0, (wrist.y - hy) * 0.6, 0))
        ln = solve_lean((hx, hy), Fh, wrist, "L", hi=LEAN_MAX)
        if ln < LEAN_MAX or hx <= HX_NEAR: break
        hx -= 0.01
    _short = max(_short, (wrist - shoulder((hx, hy), Fh, ln, "L")).length - 0.97 * (ARM_U + ARM_F))
    hero_pose(f, (hx, hy), Fh, ln, hands={"L": (HAND_S["hand"], hp_, ya_, za_, 1.0)}, feet=FEET_S)
print("SCRAPE worst reach shortfall %.3f" % _short)
for st_ in STRIPS.values(): sk(st_, "Grow", 136, 1.0, 'CONSTANT')

# cameras S1-S3
camkey(0, (-1.75, -3.5, 2.0), ws_point(0.66, 0.5) + Vector((0.1, 0, 0.1)), 34)   # hook: person scraping, face to camera
camkey(50, (-1.4, -3.05, 1.9), ws_point(0.66, 0.5) + Vector((0.1, 0, 0.1)), 34)
camkey(51, (0.25, -6.9, 1.95), (0.25, 0, 0.25), 42)            # S2 wide front (person fully in frame)
camkey(103, (0.25, -6.3, 1.9), (0.25, 0, 0.25), 42)
camkey(104, (0.1, -3.7, 2.1), ws_point(0.62, 0.3) + Vector((0.15, 0, 0)), 36)    # S3 close front
camkey(136, (0.15, -3.3, 2.0), ws_point(0.62, 0.3) + Vector((0.15, 0, 0)), 36)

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
camkey(a, (0.25, -6.8, 2.0), (0.25, 0, 0.25), 42); camkey(b - 1, (0.25, -6.2, 1.95), (0.25, 0, 0.25), 42)
dT = (ws_point(0, 0.5) - ws_point(1, 0.5)).normalized()
for f in range(a, b):
    t = min(1, (f - a) / 30); v = 1.05 - 1.1 * ease(t)
    w = 1.0 if f < a + 36 else max(0.0, 1 - (f - a - 36) / 10)       # let go, arms relax to the sides
    hL = ws_point(1.0, max(v, -0.04), 0.07); hR = ws_point(1.0, min(max(v, -0.04) + 0.3, 1.04), 0.07)
    ya = (dT - WS_N * 0.25).normalized()
    wr = hL - ya * 0.12 * HS
    Fh = Vector((-1.0, (wr.y - HERO_XY[1]) * 0.5, 0))
    ln = solve_lean(HERO_XY, Fh, wr, "L") * w + 0.1 * (1 - w)
    hero_pose(f, HERO_XY, Fh, ln, hands={"L": (HAND_S["hand"], hL, ya, WS_N, w), "R": (HAND_O["hand"], hR, ya, WS_N, w)})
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
HX2 = (-1.66, -0.12)
c_start = mloc + Vector((-0.28, 0.28, 0.1))
for f in range(a, b):
    t = ease(min(1, (f - a) / 22))
    cpos = c_start.lerp(mloc, t)
    mc.location = cpos; mc.keyframe_insert("location", frame=f)
    mc.scale = msc * (1.15 - 0.15 * t); mc.keyframe_insert("scale", frame=f)
    w = 1.0 if f < a + 34 else max(0.0, 1 - (f - a - 34) / 10)
    Fh = Vector((mloc.x - HX2[0], mloc.y - HX2[1], 0))
    ya = Vector((Fh.x, Fh.y, 0)).normalized()
    hp_ = cpos - ya * 0.17 + Vector((0, 0, 0.01))
    wr = hp_ - ya * 0.12 * HS
    ln = solve_lean(HX2, Fh, wr, "R") * w + 0.1 * (1 - w)
    hero_pose(f, HX2, Fh, ln, hands={"R": (HAND_O["hand"], hp_, ya, Vector((0, 0, 1)), w)})
camkey(a, (-2.5, -3.5, 1.95), (-1.05, -0.7, 1.05), 40); camkey(b - 1, (-2.3, -3.2, 1.9), (-1.08, -0.72, 1.07), 40)

for fl_ in COV["flaps"]:
    fl_.animation_data_clear(); vis(fl_, [R("S9"), R("S10"), R("S12")])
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
G1, G2 = ws_point(0.99, 0.62, 0.05), ws_point(0.99, 0.30, 0.05)
feet = {"L": Vector((HERO_XY[0], HERO_XY[1] - 0.11, 0)), "R": Vector((HERO_XY[0], HERO_XY[1] + 0.11, 0))}
swing = {}   # side -> (f_start, from, to)
for f in range(a, b):
    e = ease(min(1, max(0, (f - (a + 8)) / 24)))
    loc = Vector((1.75 * e, -0.15 * e, 0.03 + 0.12 * math.sin(math.pi * e) - 0.25 * e))
    rot = Euler((0, math.radians(-72) * e, math.radians(-8) * e))
    croot.location = loc; croot.rotation_euler = rot
    croot.keyframe_insert("location", frame=f); croot.keyframe_insert("rotation_euler", frame=f)
    Mx = Matrix.Translation(loc) @ rot.to_matrix().to_4x4()
    g1, g2 = Mx @ G1, Mx @ G2
    reach_t = ease(min(1, (f - a) / 7))                       # first reach in and grab the edge
    hx = max(HERO_XY[0], (g1.x + g2.x) / 2 + 0.40)          # body follows the hands (never the reverse)
    hxy = (hx, HERO_XY[1])
    # stepping: planted foot stays fixed, swing foot lifts and moves back with the body
    lift = {}
    for sd in ("L", "R"):
        if sd in swing:
            fs, p0, p1 = swing[sd]; tt = (f - fs) / 6
            if tt >= 1: feet[sd] = p1; del swing[sd]
            else: feet[sd] = p0.lerp(p1, ease(tt)); lift[sd] = 0.09 * math.sin(math.pi * tt)
    if not swing:
        far = max(("L", "R"), key=lambda sd_: hx - feet[sd_].x)
        if hx - feet[far].x > 0.2:
            swing[far] = (f, feet[far].copy(), Vector((hx + 0.24, feet[far].y, 0)))
    Fh = Vector((-1, 0, 0))
    ya = Vector((-1, 0, -0.35)).normalized()
    wr = g1 - ya * 0.12 * HS
    ln = solve_lean(hxy, Fh, wr, "L") * reach_t + 0.1 * (1 - reach_t)
    hero_pose(f, hxy, Fh, ln, hands={"L": (HAND_S["hand"], g2 + Vector((0.05, 0, 0.02)), ya, Vector((0, 0, 1)), reach_t),
                                     "R": (HAND_O["hand"], g1 + Vector((0.05, 0, 0.02)), ya, Vector((0, 0, 1)), reach_t)},
              feet={k_: v_.copy() for k_, v_ in feet.items()}, lift=lift)
for mcx in COV["mcs"]:
    l0 = mcx.location.copy()
    key(mcx, "location", a, l0); key(mcx, "location", a + 20, l0); key(mcx, "location", a + 30, l0 + Vector((math.copysign(0.6, l0.x), -0.4, 0.5)))
    s0_ = mcx.scale.copy(); key(mcx, "scale", a + 20, s0_); key(mcx, "scale", a + 30, s0_ * 0.01)
# lights blink "go"
hl.default_value = 0; hl.keyframe_insert("default_value", frame=a + 34)
hl.default_value = 14; hl.keyframe_insert("default_value", frame=a + 37)
hl.default_value = 0; hl.keyframe_insert("default_value", frame=a + 41)
hl.default_value = 14; hl.keyframe_insert("default_value", frame=a + 44)
hl.default_value = 14; hl.keyframe_insert("default_value", frame=b - 1)
hl.default_value = 0; hl.keyframe_insert("default_value", frame=b + 46)
camkey(a, (0.35, -6.9, 1.95), (0.35, 0, 0.25), 42); camkey(b - 1, (0.35, -6.4, 1.9), (0.35, 0, 0.25), 42)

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
import collections
print("LIMB CLAMPS:", len(CLAMPS), collections.Counter(c[0].split("@")[0] + ":" + str(int(c[0].split("@")[1]) // 50 * 50) for c in CLAMPS), max([c[1] for c in CLAMPS] or [0]))
print("BUILD OK")
