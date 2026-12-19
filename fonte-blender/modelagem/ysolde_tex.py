"""Ysolde: assa texturas (2048) nas UVs do corpo MakeHuman.
Armadura: base, rough/metal (ORM), emissão, altura. Gibão (corpo): base, altura. Salva out/ysolde/tex/*.png"""
import sys, bpy, os
OUT = "/home/ruina/work/out/ysolde/"; TEX = OUT + "tex/"
bpy.ops.wm.open_mainfile(filepath=OUT + "geo.blend")
armor = bpy.data.objects["Armor"]; body = bpy.data.objects["Body"]
EYEZ = 1.6925
SIZE = int(os.environ.get("TSIZE", "2048"))
sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 1
sc.render.threads_mode = "FIXED"; sc.render.threads = 3
sc.render.bake.margin = 12

def n(nt, t, **kw):
    x = nt.nodes.new(t)
    for k, v in kw.items(): setattr(x, k, v)
    return x
def L(nt, a, b): nt.links.new(a, b)
def math_(nt, op, a, b=None, clamp=False):
    m = n(nt, "ShaderNodeMath", operation=op, use_clamp=clamp)
    for i, s in enumerate((a, b)):
        if s is None: continue
        if isinstance(s, (int, float)): m.inputs[i].default_value = s
        else: L(nt, s, m.inputs[i])
    return m.outputs[0]
def mix(nt, a, b, fac):
    mx = n(nt, "ShaderNodeMix", data_type="RGBA", blend_type="MIX")
    if isinstance(fac, (int, float)): mx.inputs[0].default_value = fac
    else: L(nt, fac, mx.inputs[0])
    for i, src in ((6, a), (7, b)):
        if isinstance(src, tuple): mx.inputs[i].default_value = src
        else: L(nt, src, mx.inputs[i])
    return mx.outputs[2]
def mixf(nt, a, b, fac):
    mx = n(nt, "ShaderNodeMix", data_type="FLOAT")
    for i, src in ((0, fac), (2, a), (3, b)):
        if isinstance(src, (int, float)): mx.inputs[i].default_value = src
        else: L(nt, src, mx.inputs[i])
    return mx.outputs[0]
def sstep(nt, x, e0, e1):
    m = n(nt, "ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
    m.inputs[1].default_value = e0; m.inputs[2].default_value = e1
    L(nt, x, m.inputs[0]); return m.outputs[0]
def pulse(nt, x, c, w, soft):
    """1 perto de c (meia-largura w)"""
    d = math_(nt, "ABSOLUTE", math_(nt, "SUBTRACT", x, c))
    return math_(nt, "SUBTRACT", 1.0, sstep(nt, d, w, w + soft))
def gray(v): return (v, v, v, 1)

def armor_tree(nt):
    tc = n(nt, "ShaderNodeTexCoord")
    ed = n(nt, "ShaderNodeAttribute", attribute_name="edist").outputs["Fac"]
    obj = tc.outputs["Object"]
    # fenda da viseira analítica (posição de repouso)
    sp_ = n(nt, "ShaderNodeSeparateXYZ"); L(nt, obj, sp_.inputs[0])
    ax = math_(nt, "ABSOLUTE", sp_.outputs[0])
    q = math_(nt, "POWER", math_(nt, "DIVIDE", ax, 0.06), 2.0)
    zc = math_(nt, "ADD", EYEZ + 0.004, math_(nt, "MULTIPLY", q, 0.012))
    dz = math_(nt, "ADD", 0.0042, math_(nt, "MULTIPLY", q, 0.0035))
    dzz = math_(nt, "ABSOLUTE", math_(nt, "SUBTRACT", sp_.outputs[2], zc))
    inz = math_(nt, "SUBTRACT", 1.0, sstep(nt, math_(nt, "SUBTRACT", dzz, dz), -0.0008, 0.0))
    inx = math_(nt, "MULTIPLY", sstep(nt, ax, 0.011, 0.0135), math_(nt, "SUBTRACT", 1.0, sstep(nt, ax, 0.057, 0.062)))
    iny = math_(nt, "SUBTRACT", 1.0, sstep(nt, sp_.outputs[1], -0.115, -0.105))
    glow = math_(nt, "MULTIPLY", math_(nt, "MULTIPLY", inz, inx), iny, clamp=True)
    # ---- runas ----
    ruv = n(nt, "ShaderNodeUVMap", uv_map="rune_uv")
    sep = n(nt, "ShaderNodeSeparateXYZ"); L(nt, ruv.outputs[0], sep.inputs[0])
    s_, y_ = sep.outputs[0], sep.outputs[1]
    cx = n(nt, "ShaderNodeCombineXYZ")
    L(nt, math_(nt, "DIVIDE", s_, 16.0), cx.inputs[0])
    L(nt, math_(nt, "MULTIPLY_ADD", y_, 0.5) if False else math_(nt, "ADD", math_(nt, "MULTIPLY", y_, 0.5), 0.5), cx.inputs[1])
    rimg = n(nt, "ShaderNodeTexImage"); rimg.image = bpy.data.images.load(TEX + "runes.png")
    rimg.image.colorspace_settings.name = "Non-Color"; rimg.extension = "REPEAT"; rimg.interpolation = "Cubic"
    L(nt, cx.outputs[0], rimg.inputs[0])
    ay = math_(nt, "ABSOLUTE", y_)
    band = math_(nt, "SUBTRACT", 1.0, sstep(nt, ay, 0.95, 1.0))
    glyph = math_(nt, "MULTIPLY", rimg.outputs[0], band, clamp=True)
    rline = pulse(nt, ay, 1.22, 0.05, 0.05)  # filetes dourados ladeando a faixa
    # ---- gravura dourada perto das bordas ----
    inlay = pulse(nt, ed, 0.0125, 0.0013, 0.0008)
    filA = n(nt, "ShaderNodeAttribute", attribute_name="fil").outputs["Fac"]
    fband = math_(nt, "MULTIPLY", math_(nt, "MULTIPLY", sstep(nt, ed, 0.015, 0.0175), filA), math_(nt, "SUBTRACT", 1.0, sstep(nt, ed, 0.03, 0.034)))
    wv = n(nt, "ShaderNodeTexWave", wave_type="RINGS", rings_direction="SPHERICAL", wave_profile="SIN")
    wv.inputs["Scale"].default_value = 55; wv.inputs["Distortion"].default_value = 9; wv.inputs["Detail"].default_value = 2.5
    wv.inputs["Detail Scale"].default_value = 1.4
    L(nt, obj, wv.inputs[0])
    wv2 = n(nt, "ShaderNodeTexWave", wave_type="BANDS", bands_direction="DIAGONAL", wave_profile="SIN")
    wv2.inputs["Scale"].default_value = 70; wv2.inputs["Distortion"].default_value = 14; wv2.inputs["Detail"].default_value = 2
    L(nt, obj, wv2.inputs[0])
    l1 = pulse(nt, wv.outputs["Fac"], 0.5, 0.05, 0.05)
    l2 = pulse(nt, wv2.outputs["Fac"], 0.5, 0.04, 0.04)
    fil = math_(nt, "MULTIPLY", math_(nt, "MAXIMUM", l1, math_(nt, "MULTIPLY", l2, 0.85)), fband, clamp=True)
    goldm = math_(nt, "MAXIMUM", inlay, fil)
    rline = math_(nt, "MULTIPLY", rline, sstep(nt, ed, 0.012, 0.02))
    glyph = math_(nt, "MAXIMUM", glyph, math_(nt, "MULTIPLY", rline, 0.7))
    goldm = math_(nt, "MULTIPLY", goldm, math_(nt, "SUBTRACT", 1.0, glow), clamp=True)
    # ---- aço azulado escuro ----
    nz = n(nt, "ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 6; nz.inputs["Detail"].default_value = 6
    L(nt, obj, nz.inputs[0])
    nzf = n(nt, "ShaderNodeTexNoise"); nzf.inputs["Scale"].default_value = 140; nzf.inputs["Detail"].default_value = 3
    L(nt, obj, nzf.inputs[0])
    # arranhões: bandas finíssimas distorcidas
    sc_ = n(nt, "ShaderNodeTexWave", wave_type="BANDS", bands_direction="Z", wave_profile="SAW")
    sc_.inputs["Scale"].default_value = 260; sc_.inputs["Distortion"].default_value = 30; sc_.inputs["Detail"].default_value = 1
    L(nt, obj, sc_.inputs[0])
    scr = math_(nt, "MULTIPLY", sstep(nt, sc_.outputs["Fac"], 0.97, 0.995), sstep(nt, nz.outputs["Fac"], 0.5, 0.62))
    steel = mix(nt, (0.020, 0.026, 0.048, 1), (0.040, 0.050, 0.085, 1), nz.outputs["Fac"])
    steel = mix(nt, steel, (0.012, 0.012, 0.020, 1), math_(nt, "MULTIPLY", nzf.outputs["Fac"], 0.35))
    wear = math_(nt, "MULTIPLY", math_(nt, "SUBTRACT", 1.0, sstep(nt, ed, 0.002, 0.009)), sstep(nt, nzf.outputs["Fac"], 0.4, 0.6))
    steel = mix(nt, steel, (0.16, 0.17, 0.20, 1), math_(nt, "MAXIMUM", math_(nt, "MULTIPLY", wear, 0.8), math_(nt, "MULTIPLY", scr, 0.5)))
    gold = mix(nt, (0.85, 0.55, 0.20, 1), (1.0, 0.76, 0.36, 1), nzf.outputs["Fac"])
    base = mix(nt, steel, gold, goldm)
    base = mix(nt, base, (0.05, 0.01, 0.10, 1), glyph)
    base = mix(nt, base, (0.004, 0.003, 0.008, 1), glow)
    rough = mixf(nt, mixf(nt, 0.34, 0.50, nz.outputs["Fac"]), 0.24, goldm)
    rough = mixf(nt, mixf(nt, rough, 0.55, glyph), 0.9, glow)
    rough = mixf(nt, rough, 0.18, math_(nt, "MULTIPLY", scr, 0.6))
    metal = mixf(nt, mixf(nt, 0.8, 1.0, goldm), 0.0, math_(nt, "MAXIMUM", glyph, glow))
    orm = n(nt, "ShaderNodeCombineColor"); orm.inputs[0].default_value = 1.0
    L(nt, rough, orm.inputs[1]); L(nt, metal, orm.inputs[2])
    violet = (0.55, 0.12, 1.0, 1)
    em = mix(nt, (0, 0, 0, 1), violet, glyph)
    em = mix(nt, em, (0.40, 0.10, 0.85, 1), math_(nt, "MULTIPLY", glow, 1.0))
    h = math_(nt, "ADD", 0.5, math_(nt, "MULTIPLY", fil, 0.25))
    h = math_(nt, "SUBTRACT", h, math_(nt, "MULTIPLY", inlay, 0.3))
    h = math_(nt, "SUBTRACT", h, math_(nt, "MULTIPLY", glyph, 0.45))
    h = math_(nt, "SUBTRACT", h, math_(nt, "MULTIPLY", rline, 0.25))

    hc = n(nt, "ShaderNodeCombineColor")
    for i in range(3): L(nt, h, hc.inputs[i])
    return {"base": base, "orm": orm.outputs[0], "emit": em, "height": hc.outputs[0]}

def gambeson_tree(nt):
    tc = n(nt, "ShaderNodeTexCoord"); obj = tc.outputs["Object"]
    geo = n(nt, "ShaderNodeNewGeometry")
    sepn = n(nt, "ShaderNodeSeparateXYZ"); L(nt, geo.outputs["Normal"], sepn.inputs[0])
    sepp = n(nt, "ShaderNodeSeparateXYZ"); L(nt, obj, sepp.inputs[0])
    X, Y, Z = sepp.outputs[0], sepp.outputs[1], sepp.outputs[2]
    side = sstep(nt, math_(nt, "ABSOLUTE", sepn.outputs[0]), 0.55, 0.8)
    hz = mixf(nt, X, Y, side)
    k = 22.0
    def seam(a):
        f = math_(nt, "FRACT", math_(nt, "MULTIPLY", a, k))
        d = math_(nt, "ABSOLUTE", math_(nt, "SUBTRACT", f, 0.5))  # 0.5 na costura
        return d
    d1 = seam(math_(nt, "ADD", hz, Z)); d2 = seam(math_(nt, "SUBTRACT", hz, Z))
    line1 = sstep(nt, d1, 0.43, 0.48); line2 = sstep(nt, d2, 0.43, 0.48)
    seamm = math_(nt, "MAXIMUM", line1, line2)
    puff = math_(nt, "MULTIPLY", math_(nt, "SUBTRACT", 0.5, d1), math_(nt, "SUBTRACT", 0.5, d2))  # 0..0.25
    puff = sstep(nt, puff, 0.0, 0.08)
    # pespontos ao longo da costura
    st = math_(nt, "FRACT", math_(nt, "MULTIPLY", Z, 260.0))
    stitch = math_(nt, "MULTIPLY", sstep(nt, st, 0.35, 0.45), math_(nt, "SUBTRACT", 1.0, sstep(nt, st, 0.75, 0.85)))
    stitch = math_(nt, "MULTIPLY", stitch, math_(nt, "MAXIMUM", pulse(nt, d1, 0.455, 0.012, 0.006), pulse(nt, d2, 0.455, 0.012, 0.006)))
    nz = n(nt, "ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 9; nz.inputs["Detail"].default_value = 5
    L(nt, obj, nz.inputs[0])
    wv = n(nt, "ShaderNodeTexWave", wave_type="BANDS", bands_direction="Z"); wv.inputs["Scale"].default_value = 900
    L(nt, obj, wv.inputs[0])
    base = mix(nt, (0.030, 0.026, 0.042, 1), (0.045, 0.036, 0.060, 1), nz.outputs["Fac"])
    base = mix(nt, base, (0.022, 0.019, 0.030, 1), math_(nt, "MULTIPLY", wv.outputs["Fac"], 0.5))
    base = mix(nt, base, (0.008, 0.007, 0.012, 1), math_(nt, "MULTIPLY", seamm, 0.85))
    base = mix(nt, base, (0.16, 0.08, 0.24, 1), stitch)
    h = math_(nt, "ADD", math_(nt, "MULTIPLY", puff, 0.6), 0.2)
    h = math_(nt, "SUBTRACT", h, math_(nt, "MULTIPLY", seamm, 0.2))
    h = math_(nt, "ADD", h, math_(nt, "MULTIPLY", wv.outputs["Fac"], 0.03))
    hc = n(nt, "ShaderNodeCombineColor")
    for i in range(3): L(nt, h, hc.inputs[i])
    return {"base": base, "height": hc.outputs[0]}

def bake(ob, tree_fn, outputs, prefix):
    m = bpy.data.materials.new("bake_" + prefix); nt = m.node_tree
    for x in list(nt.nodes): nt.nodes.remove(x)
    outp = n(nt, "ShaderNodeOutputMaterial"); em = n(nt, "ShaderNodeEmission")
    L(nt, em.outputs[0], outp.inputs[0])
    socks = tree_fn(nt)
    tex = n(nt, "ShaderNodeTexImage"); nt.nodes.active = tex
    saved = [s.material for s in ob.material_slots]
    for s in ob.material_slots: s.material = m
    for o in bpy.data.objects: o.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob
    for key in outputs:
        nonc = key != "base" and key != "emit"
        img = bpy.data.images.new(f"{prefix}_{key}", SIZE, SIZE, alpha=False, float_buffer=False)
        if nonc: img.colorspace_settings.name = "Non-Color"
        tex.image = img
        L(nt, socks[key], em.inputs[0])
        bpy.ops.object.bake(type="EMIT")
        img.filepath_raw = TEX + f"{prefix}_{key}.png"; img.file_format = "PNG"; img.save()
        print("baked", prefix, key, flush=True)
    for s, mm in zip(ob.material_slots, saved): s.material = mm

which = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["armor", "body"]
if "armor" in which: bake(armor, armor_tree, ["base", "orm", "emit", "height"], "armor")
if "body" in which:
    if not body.material_slots: body.data.materials.append(bpy.data.materials.new("gibao"))
    bake(body, gambeson_tree, ["base", "height"], "gibao")
