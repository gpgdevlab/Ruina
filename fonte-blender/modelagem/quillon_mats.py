"""Quillon: materiais procedurais (Principled) presos à posição de repouso (atributo rp). geo.blend -> mats.blend.
Porcelana marfim com craquelê, rachaduras e filete de esmalte rubi junto às bordas; latão gravado; engrenagens de
latão avermelhado; juntas de metal escuro com anéis; rubi emissivo. Rosto da máscara pintado (pálpebras, rachadura
atravessando o olho direito)."""
import bpy, json, sys
OUT = "/home/ruina/work/out/quillon/"
bpy.ops.wm.open_mainfile(filepath=OUT + "geo.blend")
J = json.load(open(OUT + "bones.json"))
import mathutils
# olhos (repouso) a partir do mesh RubyEyes já unido: usa os centros gravados no script da casca
def n(nt, t, **kw):
    x = nt.nodes.new(t)
    for k, v in kw.items(): setattr(x, k, v)
    return x
def L(nt, a, b): nt.links.new(a, b)
def M(nt, op, a, b=None, clamp=False):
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
def ss(nt, x, e0, e1):
    m = n(nt, "ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
    m.inputs[1].default_value = e0; m.inputs[2].default_value = e1
    L(nt, x, m.inputs[0]); return m.outputs[0]
def pulse(nt, x, c, w, soft):
    d = M(nt, "ABSOLUTE", M(nt, "SUBTRACT", x, c))
    return M(nt, "SUBTRACT", 1.0, ss(nt, d, w, w + soft))
def attr(nt, name, out="Vector"):
    return n(nt, "ShaderNodeAttribute", attribute_name=name).outputs[out]
def seg_dist(nt, P, a, b):
    """distância 2D (x,z) de P até o segmento a-b (constantes)."""
    sep = n(nt, "ShaderNodeSeparateXYZ"); L(nt, P, sep.inputs[0])
    px, pz = sep.outputs[0], sep.outputs[2]
    ax, az = a; bx, bz = b; dx, dz = bx - ax, bz - az; ll = dx * dx + dz * dz
    t = M(nt, "DIVIDE", M(nt, "ADD", M(nt, "MULTIPLY", M(nt, "SUBTRACT", px, ax), dx), M(nt, "MULTIPLY", M(nt, "SUBTRACT", pz, az), dz)), ll)
    t = M(nt, "MINIMUM", M(nt, "MAXIMUM", t, 0.0), 1.0)
    ex = M(nt, "SUBTRACT", px, M(nt, "ADD", ax, M(nt, "MULTIPLY", t, dx)))
    ez = M(nt, "SUBTRACT", pz, M(nt, "ADD", az, M(nt, "MULTIPLY", t, dz)))
    return M(nt, "SQRT", M(nt, "ADD", M(nt, "MULTIPLY", ex, ex), M(nt, "MULTIPLY", ez, ez)))

def reset(mat):
    nt = mat.node_tree
    for x in list(nt.nodes): nt.nodes.remove(x)
    o = n(nt, "ShaderNodeOutputMaterial"); b = n(nt, "ShaderNodeBsdfPrincipled")
    L(nt, b.outputs[0], o.inputs[0]); return nt, b

MK = json.load(open(OUT + "marks.json")); EYEZ = MK["eye_l"][2]; EX = MK["eye_l"][0]
def porcelana(mat):
    nt, b = reset(mat)
    P = attr(nt, "rp")
    ed = attr(nt, "edist", "Fac"); fil = attr(nt, "fil", "Fac")
    nz = n(nt, "ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 7; nz.inputs["Detail"].default_value = 5; L(nt, P, nz.inputs[0])
    nzf = n(nt, "ShaderNodeTexNoise"); nzf.inputs["Scale"].default_value = 120; nzf.inputs["Detail"].default_value = 3; L(nt, P, nzf.inputs[0])
    # craquelê fino
    vo = n(nt, "ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE"); vo.inputs["Scale"].default_value = 55
    vo.inputs["Randomness"].default_value = 0.9; L(nt, P, vo.inputs[0])
    craq = M(nt, "SUBTRACT", 1.0, ss(nt, vo.outputs["Distance"], 0.0, 0.035))
    craq = M(nt, "MULTIPLY", craq, ss(nt, nz.outputs["Fac"], 0.45, 0.65))
    # rachaduras grandes (poucas): voronoi largo, só em manchas
    vb = n(nt, "ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE"); vb.inputs["Scale"].default_value = 9
    vb.inputs["Randomness"].default_value = 1.0
    dist = n(nt, "ShaderNodeVectorMath", operation="ADD"); L(nt, P, dist.inputs[0])
    nzv = n(nt, "ShaderNodeTexNoise"); nzv.inputs["Scale"].default_value = 30; nzv.inputs["Detail"].default_value = 4; L(nt, P, nzv.inputs[0])
    sc_ = n(nt, "ShaderNodeVectorMath", operation="SCALE"); L(nt, nzv.outputs["Color"], sc_.inputs[0]); sc_.inputs["Scale"].default_value = 0.012
    L(nt, sc_.outputs[0], dist.inputs[1]); L(nt, dist.outputs[0], vb.inputs[0])
    nzb = n(nt, "ShaderNodeTexNoise"); nzb.inputs["Scale"].default_value = 3.2; nzb.inputs["Detail"].default_value = 2; L(nt, P, nzb.inputs[0])
    crack = M(nt, "MULTIPLY", M(nt, "SUBTRACT", 1.0, ss(nt, vb.outputs["Distance"], 0.002, 0.010)), ss(nt, nzb.outputs["Fac"], 0.56, 0.62))
    # rosto pintado: só na frente da máscara
    sep = n(nt, "ShaderNodeSeparateXYZ"); L(nt, P, sep.inputs[0])
    face = M(nt, "MULTIPLY", ss(nt, sep.outputs[2], EYEZ - 0.09, EYEZ - 0.075), M(nt, "SUBTRACT", 1.0, ss(nt, sep.outputs[1], -0.09, -0.07)))
    # pálpebras pintadas (arcos finos acima dos olhos) e sobrancelhas longas
    lids = None
    for sx in (1, -1):
        ex = EX * sx
        for (a, b_, w) in ((( ex - 0.010 * sx, EYEZ + 0.011), (ex + 0.012 * sx, EYEZ + 0.014), 0.0010),
                           ((ex - 0.012 * sx, EYEZ + 0.026), (ex + 0.016 * sx, EYEZ + 0.031), 0.0013)):
            d = seg_dist(nt, P, a, b_)
            l_ = M(nt, "SUBTRACT", 1.0, ss(nt, d, w, w + 0.0012))
            lids = l_ if lids is None else M(nt, "MAXIMUM", lids, l_)
    lids = M(nt, "MULTIPLY", lids, face)
    # rachadura que atravessa o olho direito (lado da câmera, -X)
    pts = [(-0.012, EYEZ + 0.080), (-0.019, EYEZ + 0.063), (-0.015, EYEZ + 0.050), (-0.026, EYEZ + 0.034),
           (-0.024, EYEZ + 0.018), (-0.034, EYEZ + 0.004), (-0.030, EYEZ - 0.012), (-0.041, EYEZ - 0.026),
           (-0.037, EYEZ - 0.040), (-0.046, EYEZ - 0.052)]
    cr = None
    for a, b_ in zip(pts, pts[1:]):
        d = seg_dist(nt, P, a, b_)
        cr = d if cr is None else M(nt, "MINIMUM", cr, d)
    rface = M(nt, "SUBTRACT", 1.0, ss(nt, sep.outputs[1], -0.10, -0.03))
    eyecrack = M(nt, "MULTIPLY", M(nt, "SUBTRACT", 1.0, ss(nt, cr, 0.0016, 0.0032)), rface)
    eyecrack_halo = M(nt, "MULTIPLY", M(nt, "SUBTRACT", 1.0, ss(nt, cr, 0.003, 0.007)), rface)
    # filete de esmalte rubi junto à borda (nas placas grandes)
    enamel = M(nt, "MULTIPLY", pulse(nt, ed, 0.0105, 0.0016, 0.0008), fil)
    enamel = M(nt, "MULTIPLY", enamel, M(nt, "SUBTRACT", 1.0, face))
    ivory = mix(nt, (0.80, 0.73, 0.58, 1), (0.88, 0.83, 0.70, 1), nz.outputs["Fac"])
    ivory = mix(nt, ivory, (0.70, 0.62, 0.48, 1), M(nt, "MULTIPLY", nzf.outputs["Fac"], 0.35))
    grime = M(nt, "MULTIPLY", M(nt, "SUBTRACT", 1.0, ss(nt, ed, 0.0, 0.006)), 0.6)
    base = mix(nt, ivory, (0.52, 0.44, 0.33, 1), grime)
    base = mix(nt, base, (0.45, 0.38, 0.30, 1), M(nt, "MULTIPLY", craq, 0.6))
    base = mix(nt, base, (0.36, 0.30, 0.25, 1), M(nt, "MULTIPLY", eyecrack_halo, 0.25))
    base = mix(nt, base, (0.12, 0.08, 0.07, 1), crack)
    base = mix(nt, base, (0.07, 0.04, 0.05, 1), eyecrack)
    base = mix(nt, base, (0.25, 0.10, 0.12, 1), lids)
    base = mix(nt, base, (0.42, 0.015, 0.03, 1), enamel)
    L(nt, base, b.inputs["Base Color"])
    L(nt, mixf(nt, 0.22, 0.4, M(nt, "MAXIMUM", crack, craq)), b.inputs["Roughness"])
    b.inputs["Metallic"].default_value = 0.0
    b.inputs["Coat Weight"].default_value = 0.4

def latao(mat, col=(0.78, 0.52, 0.20, 1), dark=(0.40, 0.24, 0.08, 1), scale=1.0):
    nt, b = reset(mat)
    P = attr(nt, "rp")
    nz = n(nt, "ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 18 * scale; nz.inputs["Detail"].default_value = 5; L(nt, P, nz.inputs[0])
    wv = n(nt, "ShaderNodeTexWave", wave_type="RINGS", rings_direction="SPHERICAL"); wv.inputs["Scale"].default_value = 90
    wv.inputs["Distortion"].default_value = 12; wv.inputs["Detail"].default_value = 2; L(nt, P, wv.inputs[0])
    eng = M(nt, "MULTIPLY", pulse(nt, wv.outputs["Fac"], 0.5, 0.05, 0.04), 0.5)
    base = mix(nt, col, (min(1, col[0] * 1.15), min(1, col[1] * 1.15), col[2] * 1.1, 1), nz.outputs["Fac"])
    base = mix(nt, base, dark, M(nt, "MAXIMUM", eng, M(nt, "MULTIPLY", ss(nt, nz.outputs["Fac"], 0.62, 0.8), 0.6)))
    L(nt, base, b.inputs["Base Color"])
    b.inputs["Metallic"].default_value = 1.0; b.inputs["Roughness"].default_value = 0.32

def juntas(mat):
    nt, b = reset(mat)
    P = attr(nt, "rp")
    nz = n(nt, "ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 25; nz.inputs["Detail"].default_value = 4; L(nt, P, nz.inputs[0])
    wv = n(nt, "ShaderNodeTexWave", wave_type="BANDS", bands_direction="Z"); wv.inputs["Scale"].default_value = 60
    wv.inputs["Distortion"].default_value = 1.5; L(nt, P, wv.inputs[0])
    ribs = ss(nt, wv.outputs["Fac"], 0.75, 0.95)
    base = mix(nt, (0.040, 0.042, 0.055, 1), (0.075, 0.075, 0.090, 1), nz.outputs["Fac"])
    base = mix(nt, base, (0.014, 0.014, 0.020, 1), M(nt, "MULTIPLY", ribs, 0.8))
    L(nt, base, b.inputs["Base Color"])
    b.inputs["Metallic"].default_value = 0.85; b.inputs["Roughness"].default_value = 0.45

def rubi(mat):
    nt, b = reset(mat)
    b.inputs["Base Color"].default_value = (0.45, 0.01, 0.03, 1)
    b.inputs["Roughness"].default_value = 0.1
    b.inputs["Emission Color"].default_value = (1.0, 0.04, 0.07, 1); b.inputs["Emission Strength"].default_value = 5.0

D = bpy.data.materials
porcelana(D["quillon_porcelana"]); latao(D["quillon_latao"])
latao(D["quillon_engrenagem"], col=(0.82, 0.42, 0.16, 1), dark=(0.36, 0.15, 0.05, 1), scale=2.0)
juntas(D["quillon_juntas"]); rubi(D["quillon_rubi"])
for m in D:
    if m.name.startswith("quillon_"): m.use_backface_culling = False
bpy.ops.wm.save_as_mainfile(filepath=OUT + "mats.blend")
print("MATS OK")
