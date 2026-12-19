"""Iskra — "A Voz das Gerações": véu longo em tiras, túnica clara em camadas sobre veste ocre, faixas e pingentes,
botas amarradas, cajado ritual de pedra/osso/cobre. Derivado de crysse_build.py; tudo a partir da malha do corpo
(out/iskra/body.blend). Salva out/iskra/geo.blend + cajado.json."""
import sys, bpy, bmesh, math, json, heapq, random
sys.path.insert(0, "/home/ruina/work/scripts")
import mh_loader as L
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

random.seed(17)
OUT = "/home/ruina/work/out/iskra/"
bpy.ops.wm.open_mainfile(filepath=OUT + "body.blend")
body = bpy.data.objects["Body"]; arm = bpy.data.objects["Armature"]
arm.name = "Iskra"
me = body.data
_, _, objfaces = L.read_obj()
B = {n: (b.head_local.copy(), b.tail_local.copy()) for n, b in arm.data.bones.items()}


def jcube(name):
    ids = set()
    for g, vi, _ in objfaces:
        if g == name: ids.update(vi)
    return sum((me.vertices[i].co for i in ids), Vector()) / len(ids)


EYE_L, EYE_R = jcube("joint-l-eye"), jcube("joint-r-eye")
EYE = (EYE_L + EYE_R) / 2
NV = len(me.vertices)
P = [v.co.copy() for v in me.vertices]
bmb = bmesh.new(); bmb.from_mesh(me)
bmesh.ops.delete(bmb, geom=[v for v in bmb.verts if not v.link_faces], context="VERTS")
bmb.normal_update()
TREE = BVHTree.FromBMesh(bmb)
bmb.free()
bmn = bmesh.new(); bmn.from_mesh(me); bmn.normal_update(); bmn.verts.ensure_lookup_table()
N = [v.normal.copy() for v in bmn.verts]
bmn.free()
gidx = {vg.index: vg.name for vg in body.vertex_groups}
W = [dict() for _ in range(NV)]
for v in me.vertices:
    for g in v.groups:
        if g.weight > 0.001: W[v.index][gidx[g.group]] = g.weight
used = set()
for p in me.polygons: used.update(p.vertices)
KD = KDTree(len(used))
for i in used: KD.insert(P[i], i)
KD.balance()


def dom_bone(vids):
    acc = {}
    for i in vids:
        for b, w in W[i].items(): acc[b] = acc.get(b, 0) + w
    return max(acc, key=acc.get) if acc else None


FACES = []
for p in me.polygons:
    vids = list(p.vertices)
    FACES.append(dict(i=p.index, v=vids, c=p.center.copy(), n=p.normal.copy(), dom=dom_bone(vids)))

_hv = sorted({i for F in FACES if F["dom"] == "head" for i in F["v"]})
_mn = Vector([min(P[i][k] for i in _hv) for k in range(3)]); _mx = Vector([max(P[i][k] for i in _hv) for k in range(3)])
HEAD_C = (_mn + _mx) / 2
HEAD_TOP = _mx.z
print("HEAD_C", HEAD_C, "EYE", EYE, "TOP", HEAD_TOP)
hip_z = B["thigh_l"][0].z; neck_base = B["neck_01"][0].z


def smoothstep(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0))); return t * t * (3 - 2 * t)


def bone_frame(bname, front=Vector((0, -1, 0))):
    h, t = B[bname]; a = (t - h); ln = a.length; a = a / ln
    f = front - a * front.dot(a)
    if f.length < 1e-3: f = Vector((0, 0, 1)) - a * a.z
    f.normalize(); s = a.cross(f).normalized()
    return h, a, ln, f, s


def limb_coords(c, bname):
    h, a, ln, f, s = bone_frame(bname)
    r = c - h; t = r.dot(a) / ln
    rr = r - a * r.dot(a)
    return t, rr


def outward(c, bname):
    """direção radial para fora do osso no ponto c."""
    h, a, ln, f, s = bone_frame(bname)
    r = c - h; rr = r - a * r.dot(a)
    return rr.normalized() if rr.length > 1e-5 else f



# ---------------------------------------------------------------- materiais (procedurais, coordenadas de repouso)
def nn(nt, t, **kw):
    x = nt.nodes.new(t)
    for k, v in kw.items(): setattr(x, k, v)
    return x


def lk(nt, a, b): nt.links.new(a, b)


def mth(nt, op, a, b=None, clamp=False):
    m = nn(nt, "ShaderNodeMath", operation=op, use_clamp=clamp)
    for i, s in enumerate((a, b)):
        if s is None: continue
        if isinstance(s, (int, float)): m.inputs[i].default_value = s
        else: lk(nt, s, m.inputs[i])
    return m.outputs[0]


def mixc(nt, a, b, fac):
    mx = nn(nt, "ShaderNodeMix", data_type="RGBA", blend_type="MIX")
    if isinstance(fac, (int, float)): mx.inputs[0].default_value = fac
    else: lk(nt, fac, mx.inputs[0])
    for i, src in ((6, a), (7, b)):
        if isinstance(src, tuple): mx.inputs[i].default_value = src
        else: lk(nt, src, mx.inputs[i])
    return mx.outputs[2]


def sstep(nt, x, e0, e1):
    m = nn(nt, "ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
    m.inputs[1].default_value = e0; m.inputs[2].default_value = e1
    lk(nt, x, m.inputs[0]); return m.outputs[0]


def pulse(nt, x, c, w, soft):
    d = mth(nt, "ABSOLUTE", mth(nt, "SUBTRACT", x, c))
    return mth(nt, "SUBTRACT", 1.0, sstep(nt, d, w, w + soft))


def attr(nt, name, out="Fac"):
    return nn(nt, "ShaderNodeAttribute", attribute_name=name).outputs[out]


def new_mat(name):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    b = nt.nodes.get("Principled BSDF")
    return m, nt, b



def cloth_base(nt, rp, c0, c1, c2, scale_w=200, fold=22):
    """tecido: ruído de cor + trama fina + pregas."""
    nz = nn(nt, "ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 8; nz.inputs["Detail"].default_value = 5
    lk(nt, rp, nz.inputs[0])
    tw = nn(nt, "ShaderNodeTexWave", wave_type="BANDS", bands_direction="DIAGONAL", wave_profile="SIN")
    tw.inputs["Scale"].default_value = scale_w; tw.inputs["Distortion"].default_value = 2
    lk(nt, rp, tw.inputs[0])
    pl = nn(nt, "ShaderNodeTexWave", wave_type="BANDS", bands_direction="X", wave_profile="SIN")
    pl.inputs["Scale"].default_value = fold; pl.inputs["Distortion"].default_value = 6; pl.inputs["Detail"].default_value = 3
    lk(nt, rp, pl.inputs[0])
    col = mixc(nt, c0, c1, nz.outputs["Fac"])
    col = mixc(nt, col, c2, mth(nt, "MULTIPLY", sstep(nt, pl.outputs["Fac"], 0.55, 0.9), 0.5))
    col = mixc(nt, col, c1, mth(nt, "MULTIPLY", tw.outputs["Fac"], 0.15))
    return col


def gold_dust(nt, rp, col, amt=1.0):
    """manchas de pó dourado (grandes e salpicos)."""
    g1 = nn(nt, "ShaderNodeTexNoise"); g1.inputs["Scale"].default_value = 6.5; g1.inputs["Detail"].default_value = 3
    lk(nt, rp, g1.inputs[0])
    g2 = nn(nt, "ShaderNodeTexNoise"); g2.inputs["Scale"].default_value = 70; g2.inputs["Detail"].default_value = 1
    lk(nt, rp, g2.inputs[0])
    m = mth(nt, "MAXIMUM", sstep(nt, g1.outputs["Fac"], 0.60, 0.63),
            mth(nt, "MULTIPLY", sstep(nt, g2.outputs["Fac"], 0.70, 0.72), sstep(nt, g1.outputs["Fac"], 0.50, 0.58)))
    m = mth(nt, "MULTIPLY", m, amt)
    return mixc(nt, col, (0.78, 0.50, 0.10, 1), m)


def sangue(nt, rp, col, amt=1.0, topo=None, drip=1.0):
    """(17/12, visual novo) sangue: respingos + escorridos verticais (ruído esticado em z)."""
    mp = nn(nt, "ShaderNodeVectorMath", operation="MULTIPLY"); mp.inputs[1].default_value = (34.0, 34.0, 2.2)
    lk(nt, rp, mp.inputs[0])
    dr = nn(nt, "ShaderNodeTexNoise"); dr.inputs["Scale"].default_value = 1.0; dr.inputs["Detail"].default_value = 2
    lk(nt, mp.outputs[0], dr.inputs[0])
    sp = nn(nt, "ShaderNodeTexNoise"); sp.inputs["Scale"].default_value = 45; sp.inputs["Detail"].default_value = 2
    lk(nt, rp, sp.inputs[0])
    big = nn(nt, "ShaderNodeTexNoise"); big.inputs["Scale"].default_value = 5; big.inputs["Detail"].default_value = 2
    lk(nt, rp, big.inputs[0])
    sx = nn(nt, "ShaderNodeSeparateXYZ"); lk(nt, rp, sx.inputs[0])
    alto = sstep(nt, sx.outputs[2], topo[0], topo[1]) if topo else 1.0
    escorre = mth(nt, "MULTIPLY", sstep(nt, dr.outputs["Fac"], 0.55, 0.57), mth(nt, "MULTIPLY", alto, drip))
    resp = mth(nt, "MULTIPLY", sstep(nt, sp.outputs["Fac"], 0.64, 0.66), sstep(nt, big.outputs["Fac"], 0.48, 0.56))
    mancha = sstep(nt, big.outputs["Fac"], 0.62, 0.64)
    m = mth(nt, "MULTIPLY", mth(nt, "MAXIMUM", mth(nt, "MAXIMUM", escorre, resp), mancha), amt, clamp=True)
    tom = mixc(nt, (0.36, 0.02, 0.015, 1), (0.55, 0.04, 0.025, 1), big.outputs["Fac"])
    return mixc(nt, col, tom, m)


def mat_veu():
    m, nt, b = new_mat("iskra_veu")
    rp = attr(nt, "rpos", "Vector"); ed = attr(nt, "edist"); gd = attr(nt, "gold")
    sx = nn(nt, "ShaderNodeSeparateXYZ"); lk(nt, rp, sx.inputs[0])
    # (17/12, visual novo) véu BRANCO ensanguentado: o sangue escorre do alto da cabeça e respinga no resto
    col = cloth_base(nt, rp, (0.86, 0.85, 0.82, 1), (0.93, 0.92, 0.90, 1), (0.70, 0.70, 0.72, 1), 260, 30)
    hem = mth(nt, "MAXIMUM", mth(nt, "SUBTRACT", 1.0, sstep(nt, ed, 0.003, 0.007)), pulse(nt, ed, 0.016, 0.0012, 0.001))
    col = mixc(nt, col, (0.62, 0.60, 0.60, 1), mth(nt, "MULTIPLY", hem, 0.6))
    col = sangue(nt, rp, col, 1.0, topo=(0.95, 1.55), drip=1.0)
    lk(nt, col, b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.85
    return m


def _veu_antigo_olhos(nt, b, sx, col):
    """fenda dos olhos do véu fechado (não usada desde o visual novo: o rosto fica à mostra)."""
    # fenda dos olhos (reta, levemente curva para cima nas pontas) com cavidade escura
    ax = mth(nt, "ABSOLUTE", sx.outputs[0])
    zc = mth(nt, "ADD", EYE.z + 0.002, mth(nt, "MULTIPLY", mth(nt, "MULTIPLY", ax, ax), 1.6))
    dz = mth(nt, "ABSOLUTE", mth(nt, "SUBTRACT", sx.outputs[2], zc))
    hw = mth(nt, "SUBTRACT", 0.0062, mth(nt, "MULTIPLY", ax, 0.045))
    iny = mth(nt, "SUBTRACT", 1.0, sstep(nt, sx.outputs[1], HEAD_C.y - 0.045, HEAD_C.y - 0.035))
    inx = mth(nt, "SUBTRACT", 1.0, sstep(nt, ax, 0.050, 0.056))
    hz = mth(nt, "SUBTRACT", 1.0, sstep(nt, mth(nt, "SUBTRACT", dz, hw), -0.0006, 0.0004))
    sl = mth(nt, "MULTIPLY", mth(nt, "MULTIPLY", hz, inx), iny, clamp=True)
    eye = mth(nt, "MULTIPLY", mth(nt, "SUBTRACT", 1.0, sstep(nt, mth(nt, "ABSOLUTE", mth(nt, "SUBTRACT", ax, 0.031)), 0.008, 0.016)), sl)
    hz2 = mth(nt, "SUBTRACT", 1.0, sstep(nt, mth(nt, "SUBTRACT", dz, mth(nt, "ADD", hw, 0.005)), -0.001, 0.0008))
    inx2 = mth(nt, "SUBTRACT", 1.0, sstep(nt, ax, 0.058, 0.066))
    halo = mth(nt, "MULTIPLY", mth(nt, "MULTIPLY", hz2, inx2), iny, clamp=True)
    col = mixc(nt, col, (0.20, 0.15, 0.10, 1), halo)
    col = mixc(nt, col, (0.03, 0.02, 0.015, 1), sl)
    lk(nt, col, b.inputs["Base Color"])
    e = mixc(nt, (0, 0, 0, 1), (1.0, 0.55, 0.12, 1), eye)
    lk(nt, e, b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 9.0
    b.inputs["Roughness"].default_value = 0.85
    return m


def mat_pano(name, c0, c1, c2, trimc, emb=True, dust=0.0, sangue_amt=0.0):
    m, nt, b = new_mat(name)
    rp = attr(nt, "rpos", "Vector"); ed = attr(nt, "edist")
    col = cloth_base(nt, rp, c0, c1, c2)
    sx = nn(nt, "ShaderNodeSeparateXYZ"); lk(nt, rp, sx.inputs[0])
    if emb:   # barra bordada: faixa com losangos perto da borda
        wv = nn(nt, "ShaderNodeTexWave", wave_type="BANDS", bands_direction="Z", wave_profile="TRI")
        wv.inputs["Scale"].default_value = 60; lk(nt, rp, wv.inputs[0])
        band = mth(nt, "MULTIPLY", sstep(nt, ed, 0.006, 0.009), mth(nt, "SUBTRACT", 1.0, sstep(nt, ed, 0.026, 0.030)))
        dia = pulse(nt, wv.outputs["Fac"], 0.5, 0.12, 0.06)
        col = mixc(nt, col, trimc, mth(nt, "MULTIPLY", band, mth(nt, "ADD", 0.25, mth(nt, "MULTIPLY", dia, 0.75))))
        col = mixc(nt, col, trimc, pulse(nt, ed, 0.0035, 0.0015, 0.001))
    # pespontos horizontais e desgaste perto do chão
    sl = mth(nt, "MULTIPLY", pulse(nt, mth(nt, "FRACT", mth(nt, "MULTIPLY", sx.outputs[2], 11.0)), 0.5, 0.010, 0.006), 0.5)
    col = mixc(nt, col, c2, sl)
    wear = mth(nt, "MULTIPLY", mth(nt, "SUBTRACT", 1.0, sstep(nt, sx.outputs[2], 0.05, 0.35)), 0.35)
    col = mixc(nt, col, (0.42, 0.36, 0.32, 1), wear)
    if dust: col = gold_dust(nt, rp, col, dust)
    if sangue_amt: col = sangue(nt, rp, col, sangue_amt, topo=(0.55, 1.45), drip=0.8)
    lk(nt, col, b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.85
    return m


def mat_couro():
    m, nt, b = new_mat("iskra_couro")
    rp = attr(nt, "rpos", "Vector"); ed = attr(nt, "edist")
    nz = nn(nt, "ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 40; nz.inputs["Detail"].default_value = 6
    lk(nt, rp, nz.inputs[0])
    vo = nn(nt, "ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE"); vo.inputs["Scale"].default_value = 55
    lk(nt, rp, vo.inputs[0])
    col = mixc(nt, (0.10, 0.055, 0.03, 1), (0.20, 0.12, 0.065, 1), nz.outputs["Fac"])
    col = mixc(nt, col, (0.05, 0.03, 0.02, 1), mth(nt, "MULTIPLY", mth(nt, "SUBTRACT", 1.0, sstep(nt, vo.outputs["Distance"], 0.0, 0.05)), 0.6))
    col = mixc(nt, col, (0.30, 0.20, 0.12, 1), mth(nt, "MULTIPLY", mth(nt, "SUBTRACT", 1.0, sstep(nt, ed, 0.002, 0.006)), 0.7))
    lk(nt, col, b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.6
    return m


def mat_pedra():
    m, nt, b = new_mat("iskra_pedra")
    rp = attr(nt, "rpos", "Vector")
    nz = nn(nt, "ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 60; nz.inputs["Detail"].default_value = 8
    lk(nt, rp, nz.inputs[0])
    vo = nn(nt, "ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE"); vo.inputs["Scale"].default_value = 30
    lk(nt, rp, vo.inputs[0])
    col = mixc(nt, (0.035, 0.032, 0.036, 1), (0.09, 0.083, 0.08, 1), nz.outputs["Fac"])
    col = mixc(nt, col, (0.012, 0.011, 0.012, 1), mth(nt, "SUBTRACT", 1.0, sstep(nt, vo.outputs["Distance"], 0.0, 0.03)))
    lk(nt, col, b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.55
    return m


def mat_osso():
    m, nt, b = new_mat("iskra_osso")
    rp = attr(nt, "rpos", "Vector")
    gr = nn(nt, "ShaderNodeTexWave", wave_type="RINGS", rings_direction="SPHERICAL", wave_profile="SIN")
    gr.inputs["Scale"].default_value = 90; gr.inputs["Distortion"].default_value = 8; gr.inputs["Detail"].default_value = 2
    lk(nt, rp, gr.inputs[0])
    nz = nn(nt, "ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 25; lk(nt, rp, nz.inputs[0])
    col = mixc(nt, (0.55, 0.49, 0.38, 1), (0.74, 0.69, 0.57, 1), nz.outputs["Fac"])
    col = mixc(nt, col, (0.22, 0.18, 0.12, 1), mth(nt, "MULTIPLY", pulse(nt, gr.outputs["Fac"], 0.5, 0.06, 0.04), 0.9))
    lk(nt, col, b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.5
    return m


def mat_cobre():
    m, nt, b = new_mat("iskra_cobre")
    rp = attr(nt, "rpos", "Vector")
    nz = nn(nt, "ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 35; nz.inputs["Detail"].default_value = 6
    lk(nt, rp, nz.inputs[0])
    col = mixc(nt, (0.36, 0.13, 0.05, 1), (0.62, 0.28, 0.12, 1), nz.outputs["Fac"])
    col = mixc(nt, col, (0.10, 0.22, 0.16, 1), mth(nt, "MULTIPLY", sstep(nt, nz.outputs["Fac"], 0.62, 0.72), 0.5))
    lk(nt, col, b.inputs["Base Color"])
    b.inputs["Metallic"].default_value = 1.0; b.inputs["Roughness"].default_value = 0.35
    return m


def mat_pele():
    """(17/12) rosto: pele pálida, escorridos de sangue da testa para baixo, olhos azuis brilhantes, boca."""
    m, nt, b = new_mat("iskra_pele")
    rp = attr(nt, "rpos", "Vector")
    sx = nn(nt, "ShaderNodeSeparateXYZ"); lk(nt, rp, sx.inputs[0])
    nz = nn(nt, "ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 30; lk(nt, rp, nz.inputs[0])
    col = mixc(nt, (0.86, 0.72, 0.64, 1), (0.93, 0.81, 0.73, 1), nz.outputs["Fac"])
    col = sangue(nt, rp, col, 1.0, topo=(EYE.z - 0.14, EYE.z + 0.02), drip=2.0)
    frente = mth(nt, "SUBTRACT", 1.0, sstep(nt, sx.outputs[1], HEAD_C.y - 0.045, HEAD_C.y - 0.030))
    def disco(c, r0, r1):
        dx = mth(nt, "SUBTRACT", sx.outputs[0], c.x); dz = mth(nt, "SUBTRACT", sx.outputs[2], c.z + 0.002)
        d = mth(nt, "SQRT", mth(nt, "ADD", mth(nt, "MULTIPLY", dx, dx), mth(nt, "MULTIPLY", dz, dz)))
        return mth(nt, "MULTIPLY", mth(nt, "SUBTRACT", 1.0, sstep(nt, d, r0, r1)), frente, clamp=True)
    olho = mth(nt, "MAXIMUM", disco(EYE_L, 0.0075, 0.0095), disco(EYE_R, 0.0075, 0.0095))
    orbita = mth(nt, "MAXIMUM", disco(EYE_L, 0.013, 0.016), disco(EYE_R, 0.013, 0.016))
    col = mixc(nt, col, (0.22, 0.06, 0.05, 1), orbita)
    col = mixc(nt, col, (0.25, 0.55, 0.95, 1), olho)
    bz = mth(nt, "SUBTRACT", 1.0, sstep(nt, mth(nt, "ABSOLUTE", mth(nt, "SUBTRACT", sx.outputs[2], EYE.z - 0.072)), 0.002, 0.004))
    bx = mth(nt, "SUBTRACT", 1.0, sstep(nt, mth(nt, "ABSOLUTE", sx.outputs[0]), 0.016, 0.020))
    col = mixc(nt, col, (0.16, 0.03, 0.03, 1), mth(nt, "MULTIPLY", mth(nt, "MULTIPLY", bz, bx), frente, clamp=True))
    lk(nt, col, b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.6
    e = mixc(nt, (0, 0, 0, 1), (0.30, 0.65, 1.0, 1), olho)
    lk(nt, e, b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 9.0
    return m


def mat_cabelo():
    m, nt, b = new_mat("iskra_cabelo")
    rp = attr(nt, "rpos", "Vector")
    wv = nn(nt, "ShaderNodeTexWave", wave_type="BANDS", bands_direction="X", wave_profile="SIN")
    wv.inputs["Scale"].default_value = 90; wv.inputs["Distortion"].default_value = 3; lk(nt, rp, wv.inputs[0])
    col = mixc(nt, (0.025, 0.02, 0.025, 1), (0.09, 0.08, 0.10, 1), mth(nt, "MULTIPLY", wv.outputs["Fac"], 0.6))
    lk(nt, col, b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.35
    return m


M_PELE = mat_pele()
M_CAB = mat_cabelo()
M_VEU = mat_veu()
M_TUN = mat_pano("iskra_tunica", (0.80, 0.79, 0.76, 1), (0.88, 0.87, 0.84, 1), (0.64, 0.63, 0.64, 1), (0.46, 0.05, 0.03, 1), sangue_amt=1.0)
M_VES = mat_pano("iskra_veste", (0.58, 0.56, 0.54, 1), (0.66, 0.64, 0.62, 1), (0.44, 0.43, 0.44, 1), (0.40, 0.04, 0.03, 1), emb=False, sangue_amt=1.0)
M_COU, M_PED, M_OSS, M_COB = mat_couro(), mat_pedra(), mat_osso(), mat_cobre()

# ---------------------------------------------------------------- utilidades de malha
def taubin(pos, nbrs, it, lam=0.55, mu=-0.58):
    for k in range(it):
        for f_ in (lam, mu):
            new = list(pos)
            for i, ns in enumerate(nbrs):
                if not ns: continue
                avg = sum((pos[j] for j in ns), Vector()) / len(ns)
                new[i] = pos[i] + (avg - pos[i]) * f_
            pos = new
    return pos


def push_out(pos, gap):
    for i in range(len(pos)):
        loc_, n_, _, _ = TREE.find_nearest(pos[i])
        if loc_ is None: continue
        d = (pos[i] - loc_).dot(n_)
        if d < gap: pos[i] = pos[i] + n_ * (gap - d)
    return pos


def topo(Fs):
    vids = sorted({i for F in Fs for i in F["v"]})
    loc = {g: k for k, g in enumerate(vids)}
    n = len(vids)
    ecount = {}
    for F in Fs:
        vv = [loc[i] for i in F["v"]]
        for a, b in zip(vv, vv[1:] + vv[:1]):
            e = (min(a, b), max(a, b)); ecount[e] = ecount.get(e, 0) + 1
    bverts = {i for e, c in ecount.items() if c == 1 for i in e}
    nb_in = [[] for _ in range(n)]; nb_all = [[] for _ in range(n)]
    for (a, b), c in ecount.items():
        nb_all[a].append(b); nb_all[b].append(a)
        if a not in bverts or c == 1: nb_in[a].append(b)
        if b not in bverts or c == 1: nb_in[b].append(a)
    return vids, loc, bverts, nb_in, nb_all


def geodesic_border(pos, bverts, nb_all):
    n = len(pos); dist = [1e9] * n; hq = []
    for i in bverts: dist[i] = 0.0; heapq.heappush(hq, (0.0, i))
    while hq:
        d, i = heapq.heappop(hq)
        if d > dist[i]: continue
        for j in nb_all[i]:
            nd = d + (pos[i] - pos[j]).length
            if nd < dist[j]: dist[j] = nd; heapq.heappush(hq, (nd, j))
    return dist


class Part:
    """acumula geometria de um objeto: verts, faces, material por face, pesos e atributos por vértice."""
    def __init__(s, name, mats):
        s.name = name; s.mats = mats; s.V = []; s.F = []; s.FM = []; s.WT = []; s.A = {}; s.smooth = []

    def add(s, pos, faces, mat, weights, attrs=None, smooth=True):
        o = len(s.V)
        s.V += list(pos); s.WT += list(weights)
        for f in faces: s.F.append([o + i for i in f]); s.FM.append(mat); s.smooth.append(smooth)
        attrs = attrs or {}
        for k in set(list(s.A) + list(attrs)):
            if k not in s.A: s.A[k] = [default_attr(k)] * o
            vals = attrs.get(k)
            s.A[k] += list(vals) if vals is not None else [default_attr(k)] * len(pos)
        return o

    def build(s):
        mesh = bpy.data.meshes.new(s.name)
        mesh.from_pydata([tuple(v) for v in s.V], [], s.F)
        for m in s.mats: mesh.materials.append(m)
        for p, mi, sm in zip(mesh.polygons, s.FM, s.smooth): p.material_index = mi; p.use_smooth = sm
        ob = bpy.data.objects.new(s.name, mesh); bpy.context.scene.collection.objects.link(ob)
        for k, vals in s.A.items():
            if k == "rpos": continue
            at = mesh.attributes.new(k, "FLOAT", "POINT"); at.data.foreach_set("value", [float(v) for v in vals])
        at = mesh.attributes.new("rpos", "FLOAT_VECTOR", "POINT")
        at.data.foreach_set("vector", [c for v in s.V for c in v])
        groups = {}
        for vi, wd in enumerate(s.WT):
            for b, w in wd.items():
                if b not in groups: groups[b] = ob.vertex_groups.new(name=b)
                groups[b].add([vi], w, "REPLACE")
        mod = ob.modifiers.new("Armature", "ARMATURE"); mod.object = arm
        ob.parent = arm
        print("PART", s.name, len(s.V), "verts", len(s.F), "faces")
        return ob


def default_attr(k):
    return {"edist": 1.0, "ct": 0.0, "fct": 0.5, "slit": 0.0, "core": 0.0}.get(k, 0.0)


def smooth_weights(vids, nb_all, it=6):
    ws = [dict(W[g]) for g in vids]
    for _ in range(it):
        new = []
        for i in range(len(vids)):
            acc = dict(ws[i]); cnt = 1
            for j in nb_all[i]:
                for b, w in ws[j].items(): acc[b] = acc.get(b, 0) + w
                cnt += 1
            new.append({b: w / cnt for b, w in acc.items()})
        ws = new
    out = []
    for wd in ws:
        items = sorted(wd.items(), key=lambda x: -x[1])[:4]
        tot = sum(w for _, w in items)
        out.append({b: w / tot for b, w in items})
    return out


def shell(part, Fs, off, it, mat, gap=None, deform=None, hull=None, solid=0.0, wfix=None, chull=None, relax=0):
    """casca derivada das faces do corpo: desloca pela normal, suaviza (Taubin), mantém fora do corpo,
    opcionalmente projeta num casco convexo (máscara lisa) e dá espessura na borda (bainha)."""
    vids, loc, bverts, nb_in, nb_all = topo(Fs)
    n = len(vids)
    offf = off if callable(off) else (lambda p, o=off: o)
    pos = [P[g] + N[g] * offf(P[g]) for g in vids]
    gp = gap if gap is not None else 0.6 * (off if not callable(off) else 0.01)
    if chull:
        cfn = chull
        bmh = bmesh.new()
        for p in pos: bmh.verts.new(p)
        r = bmesh.ops.convex_hull(bmh, input=list(bmh.verts))
        bmesh.ops.delete(bmh, geom=list({g for g in r["geom_interior"] + r["geom_unused"] if isinstance(g, bmesh.types.BMVert)}), context="VERTS")
        th_ = BVHTree.FromBMesh(bmh)

        def proj(p):
            c = cfn(p); d = p - c
            if d.length < 1e-5: return p
            d.normalize(); hit = th_.ray_cast(c + d * 1.0, -d, 2.0)
            return hit[0] if hit[0] is not None else p
        pos = [proj(p) for p in pos]
        for _ in range(relax):
            new = list(pos)
            for i, ns in enumerate(nb_in):
                if ns: new[i] = proj(pos[i].lerp(sum((pos[j] for j in ns), Vector()) / len(ns), 0.7))
            pos = new
        bmh.free()
    if hull:
        for _ in range(hull):
            new = list(pos)
            for i, ns in enumerate(nb_in):
                if ns: new[i] = pos[i].lerp(sum((pos[j] for j in ns), Vector()) / len(ns), 0.6)
            pos = push_out(new, gp)
    if deform: pos = [deform(p) for p in pos]
    for rd in range(3):
        pos = taubin(pos, nb_in, max(1, it // 3))
        pos = push_out(pos, gp)
    faces = [[loc[i] for i in F["v"]] for F in Fs]
    ed = geodesic_border(pos, bverts, nb_all)
    wts = smooth_weights(vids, nb_all) if wfix is None else [dict(wfix) for _ in vids]
    rpos = [p.copy() for p in pos]
    o = part.add(pos, faces, mat, wts, {"edist": [min(1.0, d) for d in ed], "rpos": rpos})
    if solid > 0:
        # bainha: anel da borda empurrado para dentro (no sentido do corpo)
        bloops = boundary_loops(faces, n)
        ring_new = {}
        add_pos, add_w, add_ed, add_rp = [], [], [], []
        for i in bverts:
            loc_, n_, _, _ = TREE.find_nearest(pos[i])
            inward = -(n_ if n_ is not None else Vector((0, 0, 1)))
            q = pos[i] + inward * solid
            ring_new[i] = n + len(add_pos)
            add_pos.append(q); add_w.append(wts[i]); add_ed.append(0.0); add_rp.append(q.copy())
        hem = []
        for lp in bloops:
            for a, b in zip(lp, lp[1:] + lp[:1]):
                hem.append([b, a, ring_new[a], ring_new[b]])
        part.V += add_pos; part.WT += add_w
        part.A["edist"] += add_ed; part.A["rpos"] += add_rp
        for k in part.A:
            if k not in ("edist", "rpos"): part.A[k] += [default_attr(k)] * len(add_pos)
        for f in hem: part.F.append([o + i for i in f]); part.FM.append(mat); part.smooth.append(True)
    return pos


def boundary_loops(faces, n):
    ecount = {}
    for f in faces:
        for a, b in zip(f, f[1:] + f[:1]):
            ecount[(a, b)] = ecount.get((a, b), 0) + 1
    bnd = {}
    for (a, b) in ecount:
        if (b, a) not in ecount: bnd[a] = b
    loops, seen = [], set()
    for s in bnd:
        if s in seen: continue
        lp = [s]; seen.add(s); c = bnd[s]
        while c != s and c not in seen and c in bnd:
            lp.append(c); seen.add(c); c = bnd[c]
        loops.append(lp)
    return loops


# ---------------------------------------------------------------- seleção de faces do corpo
def side(F):
    d = F["dom"] or ""
    return d[-1] if d[-2:] in ("_l", "_r") else ("l" if F["c"].x > 0 else "r")


TORSO = ("spine_01", "spine_02", "spine_03", "clavicle_l", "clavicle_r", "pelvis")
K = 0.944
WAIST_Z = 1.035 * K


def sel(fn):
    return [F for F in FACES if fn(F)]


def is_head(F): return F["dom"] == "head"


def bodice_face(F):
    c = F["c"]
    if F["dom"] not in TORSO: return False
    if c.z < WAIST_Z - 0.06: return False
    if c.z > neck_base - 0.015 and abs(c.x) < 0.10: return False
    if F["dom"] in ("clavicle_l", "clavicle_r") and abs(c.x) > 0.15: return False
    return True


def skirt_sector(F):
    """lâminas do saiote: índice de setor 0..7 ou None."""
    c = F["c"]; d = F["dom"]
    if d not in ("pelvis", "thigh_l", "thigh_r", "spine_01"): return None
    if c.z > WAIST_Z - 0.01: return None
    ang = math.degrees(math.atan2(c.x, -(c.y - B["pelvis"][0].y)))   # 0 frente, +90 esquerda(+X)
    k = int(((ang + 22.5) % 360) // 45)                                # 0 frente, 2 esq, 4 trás, 6 dir
    zlow = {0: 0.64, 1: 0.58, 2: 0.50, 3: 0.46, 4: 0.44, 5: 0.46, 6: 0.50, 7: 0.58}[k]
    if c.z < zlow: return None
    if abs(c.x) < 0.07 and c.z < hip_z - 0.03 and c.y < 0.04: return None  # virilha
    if d.startswith("thigh"):
        t, rr = limb_coords(c, d)
        sx = 1 if d.endswith("_l") else -1
        if rr.x * sx < -0.02 and c.z < hip_z - 0.06: return None             # parte interna da coxa
    return k



CLUSTERS = []
def crystal(part, base, d, length, rad, bone, mat=0, sides=None, rng=random, tipk=0.30, sink=0.35, glow_tip=False, ctk=1.0):
    """prisma irregular facetado com ponta piramidal; ct = 0 na base, 1 na ponta."""
    d = d.normalized()
    t1 = d.orthogonal().normalized(); t2 = d.cross(t1)
    ns = sides or rng.choice((5, 6, 6, 7))
    a0 = rng.uniform(0, 6.28)
    angs = sorted(a0 + 2 * math.pi * (k + rng.uniform(-0.18, 0.18)) / ns for k in range(ns))
    rr = [rad * rng.uniform(0.82, 1.15) for _ in range(ns)]
    b0 = base - d * rad * sink
    lb = length * (1 - tipk) * rng.uniform(0.9, 1.05)
    flare = rng.uniform(0.95, 1.18)
    ring0 = [b0 + (t1 * math.cos(a) + t2 * math.sin(a)) * r for a, r in zip(angs, rr)]
    ring1 = [b0 + d * lb + (t1 * math.cos(a) + t2 * math.sin(a)) * r * flare for a, r in zip(angs, rr)]
    tip = b0 + d * length + (t1 * rng.uniform(-0.15, 0.15) + t2 * rng.uniform(-0.15, 0.15)) * rad
    pos = ring0 + ring1 + [tip, b0]
    faces = []
    for k in range(ns):
        k2 = (k + 1) % ns
        faces.append([k, k2, ns + k2, ns + k])
        faces.append([ns + k, ns + k2, 2 * ns])
        faces.append([k2, k, 2 * ns + 1])
    # cada faceta com seus próprios vértices (flat + fct por face)
    V, Fo, ct, fc = [], [], [], []
    for f in faces:
        r = rng.random()
        idx = []
        for vi in f:
            V.append(pos[vi]); idx.append(len(V) - 1)
            ct.append(ctk * (0.0 if vi < ns or vi == 2 * ns + 1 else (0.72 if vi < 2 * ns else 1.0))); fc.append(r)
        Fo.append(idx)
    wts = [{bone: 1.0}] * len(V)
    o = part.add(V, Fo, mat, wts, {"ct": ct, "fct": fc, "rpos": [v.copy() for v in V]}, smooth=False)
    if glow_tip:
        for i, c in enumerate(ct):
            if c >= 1.0: pass
    return o




# ---------------------------------------------------------------- Body: veste ocre; mãos e punhos enfaixados (véu + pó)
body.data.materials.clear()
body.data.materials.append(M_VES); body.data.materials.append(M_VEU); body.data.materials.append(M_PELE)
FING = ("hand", "thumb", "index", "middle", "ring", "pinky")
for F, p in zip(FACES, me.polygons):
    d = F["dom"] or ""
    wrap = d.startswith(FING)
    if d.startswith("lowerarm"):
        t, rr = limb_coords(F["c"], d); wrap = t > 0.62
    p.material_index = 1 if wrap else (2 if d in ("head", "neck_01") else 0)
at = me.attributes.new("rpos", "FLOAT_VECTOR", "POINT"); at.data.foreach_set("vector", [c for v in P for c in v])
at = me.attributes.new("edist", "FLOAT", "POINT"); at.data.foreach_set("value", [1.0] * NV)
at = me.attributes.new("gold", "FLOAT", "POINT"); at.data.foreach_set("value", [1.0] * NV)


def ribbon_loft(part, pts, widths, thick, across, mat, wfun, gold=0.0, nside=10, pleat=0.006, nrm=None):
    """tira de pano: seção achatada (elipse com pregas) varrida ao longo de pts; across(i) = direção da largura."""
    V, F, G = [], [], []
    n = len(pts)
    for i, p in enumerate(pts):
        tg = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        a = across(i); a = (a - tg * a.dot(tg)).normalized(); nv = tg.cross(a).normalized()
        if nrm is not None and nv.dot(nrm(i)) < 0: nv = -nv
        for k in range(nside):
            ph = 2 * math.pi * k / nside
            u = math.cos(ph)
            V.append(p + a * (widths[i] * 0.5 * u) + nv * (thick * 0.5 * math.sin(ph) + pleat * math.sin(3.0 * math.pi * u) * min(1.0, widths[i] / 0.05)))
    for i in range(n - 1):
        for k in range(nside):
            k2 = (k + 1) % nside
            F.append([i * nside + k, i * nside + k2, (i + 1) * nside + k2, (i + 1) * nside + k])
    V.append(pts[0]); V.append(pts[-1]); c0, c1 = len(V) - 2, len(V) - 1
    for k in range(nside):
        k2 = (k + 1) % nside
        F.append([k2, k, c0]); F.append([(n - 1) * nside + k, (n - 1) * nside + k2, c1])
    wts = [wfun(i // nside if i < n * nside else (0 if i == c0 else n - 1)) for i in range(len(V))]
    ed = [min(1.0, abs(math.cos(2 * math.pi * (i % nside) / nside)) * 0 + 1.0) for i in range(len(V))]
    # edist ~ distância à borda da largura (bainha nas laterais e no fim)
    ed = []
    for i in range(len(V)):
        if i >= n * nside: ed.append(0.0); continue
        j, k = divmod(i, nside); u = abs(math.cos(2 * math.pi * k / nside))
        ed.append(min(1.0, (1 - u) * widths[j] * 0.5, (n - 1 - j) / (n - 1) * 0.3))
    return part.add(V, F, mat, wts, {"edist": ed, "rpos": [v.copy() for v in V], "gold": [gold] * len(V)})


def sweep(part, pts, rads, mat, wts, nside=8, smooth=True, attrs=None):
    V, F = [], []
    n = len(pts)
    ref = Vector((0, 0, 1))
    for i, p in enumerate(pts):
        tg = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        a = ref - tg * ref.dot(tg)
        if a.length < 1e-3: a = Vector((1, 0, 0)) - tg * tg.x
        a.normalize(); b = tg.cross(a)
        for k in range(nside):
            ph = 2 * math.pi * k / nside
            V.append(p + (a * math.cos(ph) + b * math.sin(ph)) * rads[i])
    for i in range(n - 1):
        for k in range(nside):
            k2 = (k + 1) % nside
            F.append([i * nside + k, i * nside + k2, (i + 1) * nside + k2, (i + 1) * nside + k])
    V.append(pts[0]); V.append(pts[-1]); c0, c1 = len(V) - 2, len(V) - 1
    for k in range(nside):
        k2 = (k + 1) % nside
        F.append([k2, k, c0]); F.append([(n - 1) * nside + k, (n - 1) * nside + k2, c1])
    W_ = wts if isinstance(wts, list) else [wts] * len(V)
    return part.add(V, F, mat, W_, {"rpos": [v.copy() for v in V], **(attrs or {})}, smooth=smooth)


def lathe_at(part, base, ax, us, rs, mat, wts, nside=8, jit=0.0, rng=None):
    ax = ax.normalized(); t1 = ax.orthogonal().normalized(); t2 = ax.cross(t1)
    V, F = [], []
    for u, r in zip(us, rs):
        for k in range(nside):
            a = 2 * math.pi * k / nside
            rr = r * (1 + (rng.uniform(-jit, jit) if rng else 0))
            V.append(base + ax * u + (t1 * math.cos(a) + t2 * math.sin(a)) * rr)
    for j in range(len(us) - 1):
        for k in range(nside):
            k2 = (k + 1) % nside
            F.append([j * nside + k, j * nside + k2, (j + 1) * nside + k2, (j + 1) * nside + k])
    V.append(base + ax * us[0]); V.append(base + ax * us[-1]); c0, c1 = len(V) - 2, len(V) - 1
    for k in range(nside):
        k2 = (k + 1) % nside
        F.append([k2, k, c0]); F.append([(len(us) - 1) * nside + k, (len(us) - 1) * nside + k2, c1])
    return part.add(V, F, mat, [wts] * len(V), {"rpos": [v.copy() for v in V]})


# ---------------------------------------------------------------- Túnica (clara, em camadas) + faixas da cintura
tun = Part("Tunica", [M_TUN, M_VES, M_COU])
shell(tun, sel(bodice_face), 0.010, 18, 0, solid=0.006)
for k in range(8):           # túnica longa em 8 painéis (abre nas pernas)
    Fs = [F for F in FACES if skirt_sector(F) == k]
    if len(Fs) < 6: continue
    lay = 0.004 * (k % 2)
    def off(p, lay=lay): return 0.016 + lay + 0.10 * max(0.0, (WAIST_Z - 0.04) - p.z) ** 1.2
    shell(tun, Fs, off, 12, 0, gap=0.012, solid=0.006)
# mangas largas até o cotovelo (sino)
for s in "lr":
    def sleeve(F, s=s):
        if F["dom"] != "upperarm_" + s: return False
        return True
    def off_sl(p, s=s):
        t, rr = limb_coords(p, "upperarm_" + s)
        return 0.012 + 0.035 * max(0.0, t - 0.35) ** 1.3
    shell(tun, sel(sleeve), off_sl, 10, 0, gap=0.010, solid=0.005)
# faixa larga ocre amarrada na cintura + cinto fino de couro por cima
sash = sel(lambda F: F["dom"] in ("pelvis", "spine_01") and WAIST_Z - 0.06 < F["c"].z < WAIST_Z + 0.035)
shell(tun, sash, 0.030, 10, 1, gap=0.024, solid=0.007)
belt = sel(lambda F: F["dom"] in ("pelvis", "spine_01") and WAIST_Z - 0.028 < F["c"].z < WAIST_Z - 0.008)
shell(tun, belt, 0.043, 8, 2, gap=0.036, solid=0.005)


def waist_pt(ang_deg, z, extra):
    th = math.radians(ang_deg); d = Vector((math.sin(th), -math.cos(th), 0))
    c = Vector((0, B["pelvis"][0].y, z))
    hit = TREE.ray_cast(c + d * 0.6, -d, 1.0)
    return (hit[0] if hit[0] is not None else c + d * 0.15) + d * extra, d


# pontas soltas da faixa (nó do lado esquerdo-frente) e cordões com pingentes de osso e pedra
rng2 = random.Random(4)
kp, kd = waist_pt(60, WAIST_Z - 0.02, 0.04)
for j, (ln, sw) in enumerate(((0.30, 0.02), (0.24, -0.03))):
    pts = [kp + Vector((0, 0, 0.0))]
    for i in range(1, 8):
        t = i / 7
        pts.append(kp + kd * (0.015 * t) + Vector((sw * t, -0.01 * t, -ln * t)))
    ribbon_loft(tun, pts, [0.045 - 0.012 * (i / 7) for i in range(8)], 0.006, lambda i, kd=kd: kd.cross(Vector((0, 0, 1))),
                1, lambda i: {"pelvis": 1.0}, pleat=0.003)
# nó
lathe_at(tun, kp, kd, [-0.01, 0.0, 0.02, 0.03], [0.012, 0.026, 0.022, 0.008], 1, {"pelvis": 1.0}, nside=10)
PEND = []
for ang, ln in ((25, 0.10), (-30, 0.13), (95, 0.11), (-95, 0.09), (140, 0.12)):
    p0, d0 = waist_pt(ang, WAIST_Z - 0.035, 0.040)
    pts = [p0 + d0 * 0.002 * t + Vector((0, 0, -ln * t / 6)) for t in range(7)]
    sweep(tun, pts, [0.0022] * 7, 2, {"pelvis": 1.0}, nside=5)
    PEND.append((pts[-1], d0))

# ---------------------------------------------------------------- Botas de couro amarradas (cano até a canela)
botas = Part("Botas", [M_COU, M_VES])
for s in "lr":
    S = "_" + s
    def boot_face(F, S=S):
        d = F["dom"]
        if d in ("foot" + S, "ball" + S): return F["c"].z > 0.004
        if d == "calf" + S:
            t, rr = limb_coords(F["c"], "calf" + S)
            return t > 0.5
        return False
    def d_cuff(p, S=S):
        k = smoothstep(0.30 * K, 0.40 * K, p.z)
        cc = Vector((B["calf" + S][1].x, B["calf" + S][1].y, p.z))
        return p + (p - cc) * 0.18 * k + Vector((0, 0, 0.012 * k))
    shell(botas, sel(boot_face), 0.010, 8, 0, gap=0.006, hull=10, deform=d_cuff, solid=0.007)
    # amarras cruzadas (tiras finas em espiral em volta da canela)
    h, a, ln, f, sd = bone_frame("calf" + S)
    pts = []
    for i in range(40):
        t = 0.52 + 0.40 * i / 39
        c = h + a * ln * t
        ang = i * 0.62
        dd = f * math.cos(ang) + sd * math.sin(ang)
        hit = TREE.ray_cast(c + dd * 0.3, -dd, 0.5)
        q = (hit[0] if hit[0] is not None else c + dd * 0.05) + dd * 0.016
        pts.append(q)
    sweep(botas, pts, [0.0035] * len(pts), 1, {"calf" + S: 1.0}, nside=5)
BO = botas.build()

# ---------------------------------------------------------------- Véu: cobre cabeça e rosto + manto nos ombros
veu = Part("Veu", [M_VEU, M_COU, M_COB])
def rosto(F):
    """(17/12) oval do rosto que fica descoberto (o véu vira um capuz)."""
    c = F["c"]
    return (c.y < HEAD_C.y - 0.030 and EYE.z - 0.115 < c.z < EYE.z + 0.050 and abs(c.x) < 0.060)
def full_head(F): return is_head(F) and not rosto(F)
def d_head(p):
    q = p + Vector((0, 0.03 * smoothstep(HEAD_C.z, HEAD_TOP, p.z) * smoothstep(HEAD_C.y - 0.02, HEAD_C.y + 0.08, p.y), 0))
    f = 0.75 * smoothstep(EYE.z - 0.03, EYE.z - 0.15, p.z)      # o pano cai do nariz/queixo para os ombros
    c = Vector((0, HEAD_C.y + 0.012, q.z))
    return c + (q - c) * (1 + f) - Vector((0, 0, 0.012 * f))
HPOS = shell(veu, sel(full_head), 0.020, 30, 0, chull=lambda p: HEAD_C + Vector((0, 0.01, -0.01)), relax=30, solid=0.006,
      deform=d_head,
      wfix={"head": 1.0})
veu.A["gold"] = [0.6] * len(veu.V)
SH_Z = B["upperarm_l"][0].z
def mantle_face(F):
    c = F["c"]
    if F["dom"] == "neck_01": return True
    if F["dom"] not in ("spine_03", "clavicle_l", "clavicle_r", "spine_02", "upperarm_l", "upperarm_r"): return False
    if F["dom"].startswith("upperarm"):
        t, rr = limb_coords(c, F["dom"]); return t < 0.22 and F["n"].z > -0.2
    zlim = SH_Z - (0.12 if c.y > B["spine_03"][0].y else 0.08)
    return c.z > zlim
def off_m(p):
    return 0.024 + 0.02 * smoothstep(SH_Z, SH_Z - 0.12, p.z)
def d_mant(p):
    f = 0.40 * smoothstep(SH_Z + 0.01, neck_base + 0.05, p.z)
    c = Vector((0, B["neck_01"][0].y + 0.01, p.z))
    return c + (p - c) * (1 + f)
shell(veu, sel(mantle_face), off_m, 16, 0, gap=0.016, solid=0.007, deform=d_mant)
# diadema de couro trançado com contas de cobre sobre o véu, na testa
DZ = EYE.z + 0.042
cc = Vector((0, HEAD_C.y + 0.01, DZ))
band = [p for p in HPOS if abs(p.z - DZ) < 0.012]
ring = []
for i in range(33):
    a = 2 * math.pi * i / 32
    d = Vector((math.sin(a), -math.cos(a), 0))
    r = max([(p - cc).dot(d) for p in band if (Vector((p.x, p.y, 0)) - Vector((cc.x, cc.y, 0))).normalized().dot(d) > 0.97] or [0.09])
    ring.append(cc + d * (r + 0.004) + Vector((0, 0, -0.010 * math.cos(a))))
# (17/12) diadema e contas removidos no visual novo
n0 = len(veu.A["gold"]) if "gold" in veu.A else 0

# tiras longas do véu: 6 tiras saindo dos ombros/costas, cada uma numa cadeia de 2 ossos (veu_k_a -> veu_k_b)
VEIL = []
ANG = [100, 128, 156, 204, 232, 260]       # 0 = frente, 90 = esquerda (+X), 180 = costas
for k, th_d in enumerate(ANG):
    th = math.radians(th_d); d = Vector((math.sin(th), -math.cos(th), 0))
    cy = B["spine_03"][0].y
    def surf(z, extra, d=d, cy=cy):
        c = Vector((0, cy, z))
        hit = TREE.ray_cast(c + d * 0.7, -d, 1.0)
        return (hit[0] if hit[0] is not None else c + d * 0.15) + d * extra
    R_ = surf(SH_Z - 0.04, 0.035) + Vector((0, 0, 0.02))
    M_ = surf(hip_z - 0.02, 0.085 + 0.02 * abs(math.cos(th)))
    E_ = Vector((M_.x, M_.y, 0.36 * K + 0.03 * (k % 2))) + d * 0.03
    ln_a = (M_ - R_).length; ln_b = (E_ - M_).length
    VEIL.append(dict(k=k, th=th_d, R=R_, M=M_, E=E_))
    nseg = 16
    pts, wid = [], []
    for i in range(nseg + 1):
        t = i / nseg
        if t <= 0.5: p = R_.lerp(M_, t / 0.5)
        else: p = M_.lerp(E_, (t - 0.5) / 0.5)
        # curva suave no meio da cadeia (canto arredondado)
        p = p + d * 0.012 * math.sin(math.pi * t)
        pts.append(p)
        wid.append((0.125 - 0.05 * t) * (0.55 + 0.45 * min(1.0, t * 6)))
    ba, bb = "veu_%d_a" % k, "veu_%d_b" % k
    def wf(i, ba=ba, bb=bb, nseg=nseg):
        t = i / nseg; w = smoothstep(0.40, 0.58, t)
        return {ba: 1 - w, bb: w} if 0 < w < 1 else ({bb: 1.0} if w >= 1 else {ba: 1.0})
    ribbon_loft(veu, pts, wid, 0.007, lambda i, d=d: Vector((0, 0, 1)).cross(d), 0, wf, gold=0.35 + 0.65 * (k % 3 == 1),
                nrm=lambda i, d=d: d)
    # pontas desfiadas: 3 fiapos finos que continuam a tira
    ac = Vector((0, 0, 1)).cross(d).normalized()
    for j in (-1, 0, 1):
        q0 = E_ + ac * (j * 0.016)
        fl = 0.05 + 0.03 * ((k + j) % 3)
        fp = [q0 + Vector((0, 0, -fl * t / 4)) + ac * (j * 0.006 * t / 4) + d * (0.004 * t / 4) for t in range(5)]
        sweep(veu, fp, [0.006, 0.005, 0.004, 0.003, 0.0015], 0, {bb: 1.0}, nside=5)
VO = veu.build()

# ---------------------------------------------------------------- (17/12) cabelo preto molhado: franja + mechas laterais
cab = Part("Cabelo", [M_CAB])
def sup(x, z, extra=0.005):
    hit = TREE.ray_cast(Vector((x, HEAD_C.y - 0.4, z)), Vector((0, 1, 0)), 1.0)
    p = hit[0] if hit[0] is not None else Vector((x, HEAD_C.y - 0.09, z))
    return p + Vector((0, -extra, 0))
rng_c = random.Random(7)
for j in range(11):                      # franja: cai da borda do capuz até a sobrancelha
    x = -0.052 + 0.104 * j / 10
    z0 = EYE.z + 0.062; z1 = EYE.z + 0.010 + rng_c.uniform(-0.006, 0.010)
    pts = [sup(x + 0.004 * math.sin(t * 2), z0 + (z1 - z0) * t / 5, 0.004 + 0.003 * (1 - t / 5)) for t in range(6)]
    sweep(cab, pts, [0.007, 0.0065, 0.006, 0.005, 0.0035, 0.0015], 0, {"head": 1.0}, nside=6)
for sgn in (-1, 1):                      # mechas longas e molhadas dos lados do rosto, até o peito
    for j in range(3):
        x0 = sgn * (0.050 + 0.007 * j)
        pts, W_ = [], []
        n = 9
        for i in range(n):
            t = i / (n - 1)
            z = EYE.z + 0.040 - t * (EYE.z + 0.040 - (SH_Z - 0.06 - 0.02 * j))
            if z > EYE.z - 0.10:
                p = sup(x0, z, 0.006)
            else:
                k = (EYE.z - 0.10 - z) / 0.2
                p = sup(x0, EYE.z - 0.10, 0.006) + Vector((sgn * 0.012 * k, -0.02 * k, z - (EYE.z - 0.10)))
            pts.append(p)
        rads = [0.008 - 0.005 * i / (n - 1) for i in range(n)]
        V0 = len(cab.V) if hasattr(cab, "V") else 0
        def wz(z):
            w = smoothstep(neck_base + 0.02, neck_base - 0.10, z)
            return {"head": 1 - w, "spine_03": w} if 0 < w < 1 else ({"spine_03": 1.0} if w >= 1 else {"head": 1.0})
        nside = 6
        wl = [wz(pts[i].z) for i in range(n) for _ in range(nside)] + [wz(pts[0].z), wz(pts[-1].z)]
        sweep(cab, pts, rads, 0, wl, nside=nside)
CB = cab.build()

# ---------------------------------------------------------------- Cajado ritual (pedra escura, anéis de cobre, topo de osso)
H_R = B["hand_r"][0]
mid_r = B["middle_01_r"][0]; idx_r = B["index_01_r"][0]; pk_r = B["pinky_01_r"][0]
hdir = (mid_r - H_R).normalized()
S0 = (idx_r - pk_r); S0 = (S0 - hdir * S0.dot(hdir)).normalized()
palm_n = hdir.cross(S0).normalized()
G0 = (H_R + mid_r) / 2 + hdir * 0.025
N0 = palm_n
E0 = N0.cross(S0).normalized()
caj = Part("Cajado", [M_PED, M_COB, M_OSS, M_COU])
U_BUTT, U_TOP, U_TIP = -0.70, 0.44, 0.66


def frame_pt(u, e, n):
    return G0 + S0 * u + E0 * e + N0 * n


rj = random.Random(8)
us, rs, ms = [], [], []
u = U_BUTT
prof = [(U_BUTT, 0.006), (U_BUTT + 0.02, 0.014)]
u = U_BUTT + 0.05
while u < U_TOP - 0.02:
    prof.append((u, 0.0125 + rj.uniform(-0.0018, 0.0018)))
    u += rj.uniform(0.035, 0.06)
prof.append((U_TOP, 0.016))
lathe_at(caj, G0, S0, [p[0] for p in prof], [p[1] for p in prof], 0, {"hand_r": 1.0}, nside=7, jit=0.08, rng=rj)
for uc, w in ((U_BUTT + 0.06, 0.03), (-0.34, 0.02), (0.16, 0.025), (0.30, 0.02), (U_TOP - 0.03, 0.035)):   # anéis de cobre
    lathe_at(caj, G0, S0, [uc - w / 2, uc - w / 2 + 0.004, uc + w / 2 - 0.004, uc + w / 2],
             [0.0145, 0.0175, 0.0175, 0.0145], 1, {"hand_r": 1.0}, nside=10)
# empunhadura enrolada em couro
for i in range(9):
    uc = -0.10 + i * 0.024
    lathe_at(caj, G0, S0, [uc, uc + 0.008, uc + 0.016, uc + 0.022], [0.0135, 0.0158, 0.0158, 0.0135], 3, {"hand_r": 1.0}, nside=8)
# topo de osso: nó entalhado + duas hastes curvas (lira) + disco de pedra suspenso no meio
lathe_at(caj, G0, S0, [U_TOP - 0.01, U_TOP + 0.01, U_TOP + 0.03, U_TOP + 0.05, U_TOP + 0.065, U_TOP + 0.075],
         [0.016, 0.024, 0.027, 0.022, 0.014, 0.010], 2, {"hand_r": 1.0}, nside=9)
for sg in (1, -1):
    pts, rr = [], []
    for i in range(13):
        t = i / 12
        e = sg * (0.012 + 0.055 * math.sin(math.pi * t * 0.75)) - sg * 0.018 * t * t
        uu = U_TOP + 0.06 + 0.17 * t
        pts.append(frame_pt(uu, e, 0)); rr.append(0.010 * (1 - 0.7 * t) + 0.002)
    sweep(caj, pts, rr, 2, {"hand_r": 1.0}, nside=7)
    for i in (3, 6, 9):   # entalhes: anéis finos ao longo das hastes
        sweep(caj, [pts[i] - (pts[i + 1] - pts[i]) * 0.15, pts[i] + (pts[i + 1] - pts[i]) * 0.15], [rr[i] * 1.35] * 2, 2, {"hand_r": 1.0}, nside=7)
# cordão e disco de pedra pendurado entre as hastes
dc = frame_pt(U_TOP + 0.15, 0, 0)
sweep(caj, [frame_pt(U_TOP + 0.22, 0, 0), dc], [0.0022, 0.0022], 3, {"hand_r": 1.0}, nside=5)
lathe_at(caj, dc + S0 * -0.022, N0, [-0.006, -0.004, 0.004, 0.006], [0.016, 0.021, 0.021, 0.016], 0, {"hand_r": 1.0}, nside=10)
lathe_at(caj, dc + S0 * -0.022, N0, [-0.007, 0.007], [0.006, 0.006], 1, {"hand_r": 1.0}, nside=8)
GO = caj.build()

# pingentes da cintura (osso alongado facetado / disco de pedra) — usam crystal() do módulo
pend = Part("Pingentes", [M_OSS, M_PED, M_COB])
for j, (p_, d_) in enumerate(PEND):
    if j % 2 == 0:
        crystal(pend, p_ + Vector((0, 0, 0.004)), Vector((0, 0, -1)), 0.05, 0.007, "pelvis", mat=0, sides=5, rng=rj, tipk=0.35, sink=0.0)
    else:
        lathe_at(pend, p_ + Vector((0, 0, -0.014)), d_, [-0.004, -0.003, 0.003, 0.004], [0.010, 0.014, 0.014, 0.010], 1, {"pelvis": 1.0}, nside=9)
    lathe_at(pend, p_, Vector((0, 0, 1)), [-0.003, 0.003], [0.004, 0.004], 2, {"pelvis": 1.0}, nside=6)
PO = pend.build()
TO = tun.build()

# ---------------------------------------------------------------- ossos extras das tiras do véu
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
for v in VEIL:
    ea = arm.data.edit_bones.new("veu_%d_a" % v["k"]); ea.head = v["R"]; ea.tail = v["M"]
    ea.parent = arm.data.edit_bones["spine_03"]; ea.use_deform = True
    eb = arm.data.edit_bones.new("veu_%d_b" % v["k"]); eb.head = v["M"]; eb.tail = v["E"]
    eb.parent = ea; eb.use_deform = True; eb.use_connect = False
bpy.ops.object.mode_set(mode="OBJECT")
json.dump({"G0": list(G0), "S0": list(S0), "N0": list(N0), "E0": list(E0), "U_BUTT": U_BUTT, "U_TOP": U_TOP,
           "U_TIP": U_TIP, "H_R": list(H_R), "tip_extra": 0.0, "veil": [dict(k=v["k"], th=v["th"]) for v in VEIL]},
          open(OUT + "cajado.json", "w"), indent=1)
for o in (body, TO, BO, VO, GO, PO, CB):
    print("OBJ", o.name, len(o.data.vertices))
zs = [ (arm.matrix_world @ v.co).z for o in (VO,) for v in o.data.vertices]
print("ALTURA VEU", max(zs))
bpy.ops.wm.save_as_mainfile(filepath=OUT + "geo.blend")
print("BUILD OK")
