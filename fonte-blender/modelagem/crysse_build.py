"""Crysse — "A Senhora da Geada": roupa em camadas, armadura de cristais de gelo, máscara, coroa de pingentes e
bastão-glaive, tudo derivado da malha do corpo MakeHuman (out/crysse/body.blend). Salva out/crysse/geo.blend.

Peças (objetos filhos do armature, com pesos):
  Body      — o próprio corpo vira o traje justo (tecido), mãos = manoplas (metal)
  Veste     — corpete, gola alta, capuz, saiote em lâminas de pano, cinto (tecido / metal)
  Mascara   — máscara de gelo lisa (convexa), fendas acesas (emissão)
  Botas     — botas de metal com bico
  Cristais  — aglomerados de prismas facetados (ombros, antebraços, quadris, canelas) + coroa de pingentes;
              cada aglomerado preso a um osso extra crys_* (escala anima o crescimento do gelo na intro)
  Glaive    — bastão de metal escuro com lâmina curva de cristal, preso à mão direita (peso 100% hand_r)
Atributos (rest pose, estáveis na animação): rpos (posição de repouso), edist (distância à borda), ct (0 base ->
1 ponta do cristal), fct (variação por faceta), slit (fendas da máscara), core (fio de geada da lâmina).
"""
import sys, bpy, bmesh, math, json, heapq, random
sys.path.insert(0, "/home/ruina/work/scripts")
import mh_loader as L
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

random.seed(11)
OUT = "/home/ruina/work/out/crysse/"
bpy.ops.wm.open_mainfile(filepath=OUT + "body.blend")
body = bpy.data.objects["Body"]; arm = bpy.data.objects["Armature"]
arm.name = "Crysse"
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


def mat_tecido():
    m, nt, b = new_mat("crysse_tecido")
    rp = attr(nt, "rpos", "Vector")
    ed = attr(nt, "edist")
    sp = nn(nt, "ShaderNodeSeparateXYZ"); lk(nt, rp, sp.inputs[0])
    x, y, z = sp.outputs[0], sp.outputs[1], sp.outputs[2]
    nz = nn(nt, "ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 9; nz.inputs["Detail"].default_value = 5
    lk(nt, rp, nz.inputs[0])
    # tecido: trama diagonal fina + pregas (bandas verticais distorcidas)
    tw = nn(nt, "ShaderNodeTexWave", wave_type="BANDS", bands_direction="DIAGONAL", wave_profile="SIN")
    tw.inputs["Scale"].default_value = 240; tw.inputs["Distortion"].default_value = 2
    lk(nt, rp, tw.inputs[0])
    pl = nn(nt, "ShaderNodeTexWave", wave_type="BANDS", bands_direction="X", wave_profile="SIN")
    pl.inputs["Scale"].default_value = 26; pl.inputs["Distortion"].default_value = 6; pl.inputs["Detail"].default_value = 3
    lk(nt, rp, pl.inputs[0])
    navy = mixc(nt, (0.010, 0.026, 0.062, 1), (0.020, 0.048, 0.105, 1), nz.outputs["Fac"])
    navy = mixc(nt, navy, (0.006, 0.014, 0.036, 1), mth(nt, "MULTIPLY", sstep(nt, pl.outputs["Fac"], 0.55, 0.9), 0.55))
    navy = mixc(nt, navy, (0.03, 0.06, 0.12, 1), mth(nt, "MULTIPLY", tw.outputs["Fac"], 0.18))
    # costuras: princesa no tronco (|x| ~ 0.075), faixas horizontais (cintura, sob o busto, mangas)
    ax = mth(nt, "ABSOLUTE", x)
    seam = mth(nt, "MULTIPLY", pulse(nt, ax, 0.078, 0.0018, 0.001), sstep(nt, z, 0.98, 1.02))
    seam = mth(nt, "MULTIPLY", seam, mth(nt, "SUBTRACT", 1.0, sstep(nt, z, 1.40, 1.44)))
    zb = mth(nt, "MAXIMUM", pulse(nt, z, 1.205, 0.0016, 0.001), pulse(nt, z, 1.06, 0.0016, 0.001))
    zb = mth(nt, "MULTIPLY", zb, mth(nt, "SUBTRACT", 1.0, sstep(nt, ax, 0.20, 0.22)))
    sl = mth(nt, "MULTIPLY", pulse(nt, mth(nt, "FRACT", mth(nt, "MULTIPLY", z, 9.0)), 0.5, 0.012, 0.008), sstep(nt, ax, 0.22, 0.26))
    seams = mth(nt, "MAXIMUM", mth(nt, "MAXIMUM", seam, zb), mth(nt, "MULTIPLY", sl, 0.8))
    navy = mixc(nt, navy, (0.003, 0.007, 0.018, 1), seams)
    # filigrana de geada (fio prateado) perto das bordas das peças sobrepostas
    wv = nn(nt, "ShaderNodeTexWave", wave_type="RINGS", rings_direction="SPHERICAL", wave_profile="SIN")
    wv.inputs["Scale"].default_value = 48; wv.inputs["Distortion"].default_value = 10; wv.inputs["Detail"].default_value = 2
    lk(nt, rp, wv.inputs[0])
    fil = mth(nt, "MULTIPLY", pulse(nt, wv.outputs["Fac"], 0.5, 0.045, 0.04),
              mth(nt, "MULTIPLY", sstep(nt, ed, 0.022, 0.028), mth(nt, "SUBTRACT", 1.0, sstep(nt, ed, 0.05, 0.06))))
    trim = pulse(nt, ed, 0.011, 0.0045, 0.0015)
    silver = mth(nt, "MAXIMUM", trim, mth(nt, "MULTIPLY", fil, 0.9))
    col = mixc(nt, navy, (0.55, 0.62, 0.72, 1), silver)
    lk(nt, col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.8
    return m


def mat_metal():
    m, nt, b = new_mat("crysse_metal")
    rp = attr(nt, "rpos", "Vector"); ed = attr(nt, "edist")
    nz = nn(nt, "ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 30; nz.inputs["Detail"].default_value = 6
    lk(nt, rp, nz.inputs[0])
    gr = nn(nt, "ShaderNodeTexWave", wave_type="RINGS", rings_direction="Z", wave_profile="SIN")
    gr.inputs["Scale"].default_value = 70; gr.inputs["Distortion"].default_value = 12; gr.inputs["Detail"].default_value = 2
    lk(nt, rp, gr.inputs[0])
    eng = pulse(nt, gr.outputs["Fac"], 0.5, 0.05, 0.04)
    st = mixc(nt, (0.16, 0.18, 0.22, 1), (0.30, 0.33, 0.38, 1), nz.outputs["Fac"])
    st = mixc(nt, st, (0.05, 0.055, 0.07, 1), mth(nt, "MULTIPLY", eng, 0.85))
    edge = mth(nt, "SUBTRACT", 1.0, sstep(nt, ed, 0.002, 0.008))
    st = mixc(nt, st, (0.62, 0.68, 0.76, 1), mth(nt, "MULTIPLY", edge, 0.8))
    lk(nt, st, b.inputs["Base Color"])
    b.inputs["Metallic"].default_value = 1.0; b.inputs["Roughness"].default_value = 0.35
    return m


def mat_cristal():
    m, nt, b = new_mat("crysse_cristal")
    ct = attr(nt, "ct"); fc = attr(nt, "fct")
    col = mixc(nt, (0.80, 0.90, 0.97, 1), (0.20, 0.48, 0.82, 1), sstep(nt, ct, 0.32, 0.95))
    col = mixc(nt, col, (0.08, 0.20, 0.48, 1), mth(nt, "MULTIPLY", sstep(nt, fc, 0.72, 0.95), 0.6))
    col = mixc(nt, col, (0.92, 0.97, 1.0, 1), mth(nt, "MULTIPLY", sstep(nt, fc, 0.0, 0.12), mth(nt, "SUBTRACT", 1.0, ct)))
    lk(nt, col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.08; b.inputs["Transmission Weight"].default_value = 0.0
    b.inputs["Coat Weight"].default_value = 0.6
    return m


def mat_mascara():
    m, nt, b = new_mat("crysse_mascara")
    rp = attr(nt, "rpos", "Vector")
    sx = nn(nt, "ShaderNodeSeparateXYZ"); lk(nt, rp, sx.inputs[0])
    ax = mth(nt, "ABSOLUTE", sx.outputs[0])
    t = mth(nt, "DIVIDE", mth(nt, "SUBTRACT", ax, 0.010), 0.052)
    zc = mth(nt, "ADD", EYE.z + 0.003, mth(nt, "MULTIPLY", mth(nt, "SUBTRACT", ax, 0.010), 0.30))
    hw = mth(nt, "SUBTRACT", 0.0068, mth(nt, "MULTIPLY", t, 0.0036))
    dz = mth(nt, "ABSOLUTE", mth(nt, "SUBTRACT", sx.outputs[2], zc))
    inz = mth(nt, "SUBTRACT", 1.0, sstep(nt, mth(nt, "SUBTRACT", dz, hw), -0.0006, 0.0004))
    inx = mth(nt, "MULTIPLY", sstep(nt, ax, 0.009, 0.012), mth(nt, "SUBTRACT", 1.0, sstep(nt, t, 0.97, 1.0)))
    iny = mth(nt, "SUBTRACT", 1.0, sstep(nt, sx.outputs[1], HEAD_C.y - 0.04, HEAD_C.y - 0.03))
    sl = mth(nt, "MULTIPLY", mth(nt, "MULTIPLY", inz, inx), iny, clamp=True)
    vo = nn(nt, "ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE"); vo.inputs["Scale"].default_value = 38
    lk(nt, rp, vo.inputs[0])
    crack = mth(nt, "SUBTRACT", 1.0, sstep(nt, vo.outputs["Distance"], 0.0, 0.035))
    nz = nn(nt, "ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 12; lk(nt, rp, nz.inputs[0])
    col = mixc(nt, (0.70, 0.82, 0.93, 1), (0.86, 0.93, 0.99, 1), nz.outputs["Fac"])
    col = mixc(nt, col, (0.30, 0.48, 0.70, 1), mth(nt, "MULTIPLY", crack, 0.55))
    # cavidade escura em volta das fendas (lê como olhar a distância, o brilho fica dentro)
    hz = mth(nt, "SUBTRACT", 1.0, sstep(nt, mth(nt, "SUBTRACT", dz, mth(nt, "ADD", hw, 0.0060)), -0.0010, 0.0008))
    hx = mth(nt, "MULTIPLY", sstep(nt, ax, 0.004, 0.008), mth(nt, "SUBTRACT", 1.0, sstep(nt, t, 1.06, 1.14)))
    halo = mth(nt, "MULTIPLY", mth(nt, "MULTIPLY", hz, hx), iny, clamp=True)
    col = mixc(nt, col, (0.05, 0.10, 0.24, 1), halo)
    col = mixc(nt, col, (0.02, 0.04, 0.08, 1), sl)
    lk(nt, col, b.inputs["Base Color"])
    e = mixc(nt, (0, 0, 0, 1), (0.45, 0.82, 1.0, 1), sl)
    lk(nt, e, b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 9.0
    b.inputs["Roughness"].default_value = 0.15
    return m


def mat_geada():
    m, nt, b = new_mat("crysse_geada")
    b.inputs["Base Color"].default_value = (0.7, 0.9, 1.0, 1)
    b.inputs["Emission Color"].default_value = (0.70, 0.90, 1.0, 1); b.inputs["Emission Strength"].default_value = 6.0
    return m


M_TEC, M_MET, M_CRI, M_MAS, M_GEA = mat_tecido(), mat_metal(), mat_cristal(), mat_mascara(), mat_geada()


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
WAIST_Z = 1.035


def sel(fn):
    return [F for F in FACES if fn(F)]


def is_head(F): return F["dom"] == "head"


def mask_face(F):
    if not is_head(F): return False
    c = F["c"]; r = c - HEAD_C
    if c.z < EYE.z - 0.115 or c.z > EYE.z + 0.075: return False
    return r.y < -0.025 and F["n"].y < -0.15 and abs(r.x) < 0.075


def hood_face(F):
    if is_head(F) and not mask_face(F): return True
    if F["dom"] == "neck_01": return True
    return False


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
    zlow = {0: 0.70, 1: 0.64, 2: 0.58, 3: 0.54, 4: 0.52, 5: 0.54, 6: 0.58, 7: 0.64}[k]
    if c.z < zlow: return None
    if abs(c.x) < 0.07 and c.z < hip_z - 0.03 and c.y < 0.04: return None  # virilha
    if d.startswith("thigh"):
        t, rr = limb_coords(c, d)
        sx = 1 if d.endswith("_l") else -1
        if rr.x * sx < -0.02 and c.z < hip_z - 0.06: return None             # parte interna da coxa
    return k


# ---------------------------------------------------------------- Body: material por face
body.data.materials.clear()
body.data.materials.append(M_TEC); body.data.materials.append(M_MET)
for F, p in zip(FACES, me.polygons):
    d = F["dom"] or ""
    p.material_index = 1 if (d.startswith("hand") or d.startswith(("thumb", "index", "middle", "ring", "pinky"))) else 0
at = me.attributes.new("rpos", "FLOAT_VECTOR", "POINT"); at.data.foreach_set("vector", [c for v in P for c in v])
at = me.attributes.new("edist", "FLOAT", "POINT"); at.data.foreach_set("value", [1.0] * NV)

# ---------------------------------------------------------------- Veste
veste = Part("Veste", [M_TEC, M_MET])
# corpete justo sobre o tronco
shell(veste, sel(bodice_face), 0.009, 18, 0, solid=0.006)


# gola alta: pescoço + base, abrindo em leque para cima
def d_collar(p):
    k = smoothstep(neck_base - 0.02, neck_base + 0.10, p.z)
    c = Vector((0, B["neck_01"][0].y + 0.005, p.z))
    return c + (p - c) * (1.0 + 0.45 * k) + Vector((0, 0, 0.012 * k))


collar = sel(lambda F: (F["dom"] == "neck_01" and F["c"].z < neck_base + 0.085) or
             (F["dom"] in ("spine_03", "clavicle_l", "clavicle_r") and F["c"].z > neck_base - 0.04 and abs(F["c"].x) < 0.12))
shell(veste, collar, 0.022, 14, 0, deform=d_collar, solid=0.008)
# capuz (parte de trás e topo da cabeça)
shell(veste, sel(lambda F: is_head(F) and not mask_face(F)), 0.020, 30, 0,
      chull=lambda p: HEAD_C + Vector((0, 0.01, -0.02)), relax=25, solid=0.006,
      deform=lambda p: p + Vector((0, 0.035 * smoothstep(HEAD_C.z, HEAD_TOP, p.z) * smoothstep(HEAD_C.y - 0.02, HEAD_C.y + 0.08, p.y), 0)),
      wfix={"head": 1.0})
# saiote em 8 lâminas sobrepostas
for k in range(8):
    Fs = [F for F in FACES if skirt_sector(F) == k]
    if len(Fs) < 6: continue
    lay = 0.004 * (k % 2)
    def off(p, lay=lay): return 0.014 + lay + 0.11 * max(0.0, (WAIST_Z - 0.04) - p.z) ** 1.2
    shell(veste, Fs, off, 12, 0, gap=0.012, solid=0.006)
# cinto de metal com placa central
belt = sel(lambda F: F["dom"] in ("pelvis", "spine_01") and WAIST_Z - 0.035 < F["c"].z < WAIST_Z + 0.025)
shell(veste, belt, 0.03, 10, 1, gap=0.024, solid=0.007)
VO = veste.build()

# ---------------------------------------------------------------- Botas (metal, bico pontudo)
botas = Part("Botas", [M_MET])
for s in "lr":
    S = "_" + s
    def boot_face(F, S=S):
        d = F["dom"]
        if d in ("foot" + S, "ball" + S): return F["c"].z > 0.004
        if d == "calf" + S:
            t, rr = limb_coords(F["c"], "calf" + S)
            return t > 0.55
        return False
    def d_toe(p, S=S):
        by = B["ball" + S][0].y
        u = max(0.0, (by - p.y) / 0.07)
        q = p + Vector((0, -0.03 * u, 0.006 * u))
        cx = B["ball" + S][0].x
        q.x = cx + (q.x - cx) * (1 - 0.4 * min(1.0, u))
        # cano alto em leque na borda de cima
        k = smoothstep(0.30, 0.40, p.z)
        cc = Vector((B["calf" + S][1].x, B["calf" + S][1].y, p.z))
        return q + (q - cc) * 0.25 * k + Vector((0, 0, 0.02 * k))
    shell(botas, sel(boot_face), 0.010, 8, 0, gap=0.006, deform=d_toe, solid=0.008)
BO = botas.build()

# ---------------------------------------------------------------- Máscara de gelo
masc = Part("Mascara", [M_MAS])
mpos = shell(masc, sel(mask_face), 0.026, 40, 0, chull=lambda p: HEAD_C + Vector((0, 0.04, 0.0)), relax=40,
             wfix={"head": 1.0}, gap=0.014,
             deform=lambda p: p + Vector((0, -0.012 * max(0.0, 1 - abs(p.x) / 0.035) * smoothstep(EYE.z + 0.04, EYE.z - 0.02, p.z), 0)))
# fendas dos olhos: duas lâminas finas inclinadas para cima e para fora
sl = masc.A.setdefault("slit", [0.0] * len(masc.V))
for i, p in enumerate(masc.V):
    ax = abs(p.x)
    if 0.010 < ax < 0.062 and p.y < HEAD_C.y - 0.03:
        zc = EYE.z + 0.003 + 0.30 * (ax - 0.010)
        hw = 0.0075 - 0.0036 * ((ax - 0.010) / 0.052)
        if abs(p.z - zc) < hw:
            sl[i] = 1.0
            masc.V[i] = p + (HEAD_C - p).normalized() * 0.004
MO = masc.build()

# ---------------------------------------------------------------- Cristais (aglomerados + coroa)
cris = Part("Cristais", [M_CRI, M_GEA, M_MET])
CLUSTERS = []   # (osso extra, osso pai, centro)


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


def surface_pts(Fs, nmax, rng):
    pts = [(F["c"], F["n"]) for F in Fs]
    rng.shuffle(pts)
    return pts[:nmax]


def cluster(name, parent, Fs, n, lmin, lmax, rmin, rmax, bias, spread, rng, mindist=0.03):
    pts = surface_pts(Fs, n * 8, rng)
    chosen = []
    for c, nrm in pts:
        if all((c - q).length > mindist for q, _ in chosen): chosen.append((c, nrm))
        if len(chosen) >= n: break
    if not chosen: print("cluster vazio", name); return
    cen = sum((c for c, _ in chosen), Vector()) / len(chosen)
    CLUSTERS.append((name, parent, cen, sum((m for _, m in chosen), Vector()).normalized()))
    for c, nrm in chosen:
        d = (nrm + bias + Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))) * spread).normalized()
        L_ = rng.uniform(lmin, lmax); R_ = rng.uniform(rmin, rmax)
        loc_, n2, _, _ = TREE.find_nearest(c)
        crystal(cris, c + n2 * 0.012, d, L_, R_, name, rng=rng)


rng = random.Random(5)
for s in "lr":
    S = "_" + s; sx = 1 if s == "l" else -1
    # ombros: geodo grande, prismas para cima/fora/trás (epaulette de gelo)
    def sh_face(F, S=S):
        if F["dom"] not in ("upperarm" + S, "clavicle" + S): return False
        h = B["upperarm" + S][0]
        r = F["c"] - h
        return r.length < 0.11 and F["n"].z > 0.05 and abs(F["c"].x) > abs(h.x) - 0.06
    cluster("crys_sh" + S, "upperarm" + S, sel(sh_face), 11, 0.07, 0.19, 0.016, 0.03,
            Vector((sx * 0.6, 0.35, 0.9)), 0.35, rng, mindist=0.022)
    # antebraços: aletas apontando para o cotovelo, lado de fora
    def fa_face(F, S=S):
        if F["dom"] != "lowerarm" + S: return False
        t, rr = limb_coords(F["c"], "lowerarm" + S)
        return 0.15 < t < 0.85 and rr.normalized().dot(Vector((sx, 0.2, 0.6)).normalized()) > 0.35
    el = (B["upperarm" + S][0] - B["lowerarm" + S][1]).normalized()
    cluster("crys_fa" + S, "lowerarm" + S, sel(fa_face), 7, 0.05, 0.11, 0.010, 0.018, el * 0.9, 0.3, rng, mindist=0.03)
    # quadris: sobre as lâminas do saiote, para fora e para trás
    def hp_face(F, S=S):
        c = F["c"]
        return F["dom"] in ("pelvis", "thigh" + S) and abs(c.x) > 0.13 and c.x * sx > 0 and 0.86 < c.z < 1.0 and c.y > -0.06
    cluster("crys_hp" + S, "pelvis", sel(hp_face), 6, 0.05, 0.12, 0.012, 0.022, Vector((sx * 0.5, 0.5, -0.2)), 0.3, rng, mindist=0.03)
    # canelas: grevas de cristal na frente, apontando para cima/frente
    def sn_face(F, S=S):
        if F["dom"] != "calf" + S: return False
        t, rr = limb_coords(F["c"], "calf" + S)
        return 0.15 < t < 0.62 and F["n"].y < -0.25
    cluster("crys_sn" + S, "calf" + S, sel(sn_face), 7, 0.04, 0.10, 0.010, 0.017, Vector((0, -0.2, 0.9)), 0.25, rng, mindist=0.026)
    # joelhos: um prisma central maior
    kn = B["calf" + S][0] + Vector((0, -0.07, 0.02))
    loc_, n2, _, _ = TREE.find_nearest(kn)
    crystal(cris, loc_ + n2 * 0.012, n2 + Vector((0, 0, 0.6)), 0.08, 0.018, "crys_sn" + S, rng=rng)

# coroa: aro de metal + pingentes de gelo (o da frente maior)
CZ = EYE.z + 0.055
crown_c = Vector((HEAD_C.x, HEAD_C.y + 0.012, CZ))
rad_c = 0.0
for F in sel(is_head):
    if abs(F["c"].z - CZ) < 0.01: rad_c = max(rad_c, (Vector((F["c"].x, F["c"].y, 0)) - Vector((crown_c.x, crown_c.y, 0))).length)
rad_c += 0.034
CLUSTERS.append(("crys_cr", "head", crown_c + Vector((0, 0, 0.02)), Vector((0, 0, 1))))
ring_pts = []
NB = 28
for k in range(NB):
    a = 2 * math.pi * k / NB
    ring_pts.append(Vector((crown_c.x + rad_c * math.sin(a) * 1.0, crown_c.y - rad_c * math.cos(a) * 1.12, CZ + 0.012 * math.cos(a))))
bandV, bandF = [], []
for k, p in enumerate(ring_pts):
    o = (p - crown_c); o.z = 0; o.normalize()
    bandV += [p + Vector((0, 0, -0.011)), p + Vector((0, 0, 0.011)), p + o * 0.006 + Vector((0, 0, 0.0))]
for k in range(NB):
    a, b = 3 * k, 3 * ((k + 1) % NB)
    bandF += [[a, b, b + 2, a + 2], [a + 2, b + 2, b + 1, a + 1]]
cris.add(bandV, bandF, 2, [{"crys_cr": 1.0}] * len(bandV), {"rpos": [v.copy() for v in bandV], "edist": [0.0, 0.0, 0.5] * NB})
for k in range(-6, 7):
    a = math.radians(k * 17.0)
    p = Vector((crown_c.x + rad_c * math.sin(a), crown_c.y - rad_c * 1.12 * math.cos(a), CZ + 0.01))
    o = (p - crown_c); o.z = 0; o.normalize()
    big = 1.0 - abs(k) / 7.0
    Lk = 0.05 + 0.13 * big ** 1.6 + rng.uniform(-0.01, 0.01)
    d = Vector((0, 0, 1)) + o * (0.25 + 0.25 * (1 - big))
    crystal(cris, p, d, Lk, 0.009 + 0.007 * big, "crys_cr", sides=5, rng=rng, tipk=0.55, sink=0.2, ctk=0.45)
    if abs(k) in (2, 4):   # pingentes menores intercalados
        crystal(cris, p + o * 0.004, d + o * 0.4, Lk * 0.55, 0.007, "crys_cr", sides=5, rng=rng, tipk=0.6, sink=0.2, ctk=0.45)
CO = cris.build()

# ---------------------------------------------------------------- Glaive (preso à mão direita)
hb = arm.data.bones["hand_r"]
H_R = B["hand_r"][0]
mid_r = B["middle_01_r"][0]; idx_r = B["index_01_r"][0]; pk_r = B["pinky_01_r"][0]
hdir = (mid_r - H_R).normalized()
S0 = (idx_r - pk_r); S0 = (S0 - hdir * S0.dot(hdir)).normalized()      # sentido da lâmina (lado do polegar)
palm_n = hdir.cross(S0).normalized()
G0 = (H_R + mid_r) / 2 + hdir * 0.025 + palm_n * 0.0  # centro do punho fechado (aprox.)
# normal do plano da lâmina: perpendicular ao bastão (escolhida = palm_n); borda curva para E0 = N0 x S0
N0 = palm_n
E0 = N0.cross(S0).normalized()
glv = Part("Glaive", [M_MET, M_CRI, M_GEA])
U_BUTT, U_BLADE, U_TIP = -0.46, 0.56, 1.00


def frame_pt(u, e, n):
    return G0 + S0 * u + E0 * e + N0 * n


def lathe(us, rs, nside=10, mat=0, attrs=None):
    V, F = [], []
    for u, r in zip(us, rs):
        for k in range(nside):
            a = 2 * math.pi * k / nside
            V.append(frame_pt(u, r * math.cos(a), r * math.sin(a)))
    for j in range(len(us) - 1):
        for k in range(nside):
            k2 = (k + 1) % nside
            F.append([j * nside + k, j * nside + k2, (j + 1) * nside + k2, (j + 1) * nside + k])
    V.append(frame_pt(us[0], 0, 0)); V.append(frame_pt(us[-1], 0, 0))
    c0, c1 = len(V) - 2, len(V) - 1
    for k in range(nside):
        k2 = (k + 1) % nside
        F.append([k2, k, c0]); F.append([(len(us) - 1) * nside + k, (len(us) - 1) * nside + k2, c1])
    glv.add(V, F, mat, [{"hand_r": 1.0}] * len(V), {"rpos": [v.copy() for v in V], **(attrs or {})})


# haste: perfil torneado com anéis, empunhadura enrolada e colar da lâmina
us, rs = [], []
prof = [(U_BUTT, 0.004), (U_BUTT + 0.03, 0.016), (U_BUTT + 0.05, 0.019), (U_BUTT + 0.07, 0.013)]
u = U_BUTT + 0.09
while u < U_BLADE - 0.06:
    near_grip = (-0.14 < u < 0.18) or (0.30 < u < 0.42)
    if near_grip:
        prof += [(u, 0.0135), (u + 0.012, 0.0158), (u + 0.024, 0.0135)]; u += 0.026   # tiras enroladas
    elif abs(u - 0.24) < 0.02 or abs(u + 0.25) < 0.02:
        prof += [(u, 0.012), (u + 0.01, 0.019), (u + 0.025, 0.019), (u + 0.035, 0.012)]; u += 0.045   # anéis
    else:
        prof += [(u, 0.0115)]; u += 0.05
prof += [(U_BLADE - 0.06, 0.012), (U_BLADE - 0.045, 0.021), (U_BLADE - 0.02, 0.024), (U_BLADE, 0.017)]
lathe([p[0] for p in prof], [p[1] for p in prof], 10, 0)
# ponta de gelo no pé do bastão
crystal(glv, frame_pt(U_BUTT + 0.01, 0, 0), -S0, 0.07, 0.011, "hand_r", mat=1, sides=6, rng=random.Random(3), tipk=0.6, sink=0.0)
# lâmina curva de cristal: espinha (lado -E) reta, gume (lado +E) em arco; seção em losango (aresta central)
nb = 14
Vb, Fb, ctb, fcb, cob = [], [], [], [], []
for j in range(nb + 1):
    t = j / nb
    u = U_BLADE + (U_TIP - U_BLADE) * t
    curve = 0.10 * t * t                            # a lâmina toda curva para trás (-E)
    wid = 0.085 * math.sin(math.pi * min(1.0, t * 1.15) * 0.92) * (1 - t ** 3) + 0.012 * (1 - t)
    spine = -0.010 - curve
    edge = spine + wid
    thick = 0.011 * (1 - 0.8 * t)
    mid = spine + wid * 0.42
    Vb += [frame_pt(u, spine, 0), frame_pt(u, mid, thick), frame_pt(u, edge, 0), frame_pt(u, mid, -thick)]
    ctb += [0.35 + 0.6 * t] * 4; cob += [0, 1, 0, 1]
for j in range(nb):
    a = 4 * j; b = 4 * (j + 1)
    for k in range(4):
        k2 = (k + 1) % 4
        Fb.append([a + k, a + k2, b + k2, b + k])
Vb.append(frame_pt(U_TIP + 0.03, -0.012 - 0.10 - 0.02, 0)); tipi = len(Vb) - 1; ctb.append(1.0); cob.append(0)
for k in range(4):
    Fb.append([4 * nb + k, 4 * nb + (k + 1) % 4, tipi])
Fb.append([3, 2, 1, 0])
# facetas com vértices próprios
V2, F2, ct2, fc2 = [], [], [], []
rr_ = random.Random(9)
for f in Fb:
    r = rr_.random(); idx = []
    for vi in f:
        V2.append(Vb[vi]); idx.append(len(V2) - 1); ct2.append(ctb[vi]); fc2.append(r)
    F2.append(idx)
glv.add(V2, F2, 1, [{"hand_r": 1.0}] * len(V2), {"rpos": [v.copy() for v in V2], "ct": ct2, "fct": fc2}, smooth=False)
# fio de geada (emissivo) ao longo da aresta da lâmina, nos dois lados
for sgn in (1, -1):
    Vg, Fg = [], []
    for j in range(1, nb):
        t = j / nb; u = U_BLADE + (U_TIP - U_BLADE) * t
        curve = 0.10 * t * t
        wid = 0.085 * math.sin(math.pi * min(1.0, t * 1.15) * 0.92) * (1 - t ** 3) + 0.012 * (1 - t)
        spine = -0.010 - curve; mid = spine + wid * 0.42; thick = 0.011 * (1 - 0.8 * t) + 0.0012
        Vg += [frame_pt(u, mid - 0.004, sgn * thick * 0.96), frame_pt(u, mid + 0.004, sgn * thick * 0.96)]
    for j in range(nb - 2):
        a = 2 * j
        Fg.append([a, a + 1, a + 3, a + 2] if sgn > 0 else [a + 1, a, a + 2, a + 3])
    glv.add(Vg, Fg, 2, [{"hand_r": 1.0}] * len(Vg), {"rpos": [v.copy() for v in Vg]})
# cristais no colar da lâmina (garras de gelo segurando a lâmina)
r2 = random.Random(21)
for k in range(5):
    a = 2 * math.pi * k / 5 + 0.3
    base = frame_pt(U_BLADE - 0.03, 0.02 * math.cos(a), 0.02 * math.sin(a))
    d = S0 * 1.0 + (E0 * math.cos(a) + N0 * math.sin(a)) * 0.7
    crystal(glv, base, d, r2.uniform(0.04, 0.07), 0.008, "hand_r", mat=1, sides=5, rng=r2, tipk=0.5, sink=0.1)
GO = glv.build()

# ---------------------------------------------------------------- ossos extras dos aglomerados
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
for name, parent, cen, nrm in CLUSTERS:
    eb = arm.data.edit_bones.new(name)
    eb.head = cen; eb.tail = cen + nrm * 0.05
    eb.parent = arm.data.edit_bones[parent]; eb.use_deform = True
bpy.ops.object.mode_set(mode="OBJECT")
json.dump({"G0": list(G0), "S0": list(S0), "N0": list(N0), "E0": list(E0), "U_BUTT": U_BUTT, "U_BLADE": U_BLADE,
           "U_TIP": U_TIP, "H_R": list(H_R), "tip_extra": 0.03},
          open(OUT + "glaive.json", "w"), indent=1)
for o in (body, VO, BO, MO, CO, GO):
    print("OBJ", o.name, len(o.data.vertices))
bpy.ops.wm.save_as_mainfile(filepath=OUT + "geo.blend")
print("BUILD OK")
