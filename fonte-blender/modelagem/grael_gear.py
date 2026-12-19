"""GRAEL — equipamento modelado a partir da malha do corpo (lê out/grael/g_body.blend, salva out/grael/g_geo.blend).

Peças (todas com pesos no rig game_engine + 10 ossos extras das correntes):
  Grael_Corpo  : corpo enrolado em tiras de pano (sulcos/ressaltos deslocados, tiras cruzadas nas canelas)
  Grael_Pano   : capa curta (capelete) esfarrapada + tabardo em 4 abas com dobras e tiras desfiadas, cinto
  Grael_Metal  : elmo-sino (perfil de sino, faixas gravadas, fenda acesa, alças no topo), gorjal em 2 lâminas,
                 ombreiras em 3 lâminas, manoplas e escarpes (cascas da malha da mão/pé), placas do cinto
  Grael_Corrente: elos modelados enrolados nos antebraços + pontas soltas com sinos (ossos chain_<l|r>_1..5)
Cores por vértice no atributo "col" (albedo linear); pátina verde-azulada nas reentrâncias do bronze.
"""
import sys, bpy, bmesh, math, json
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
sys.path.insert(0, "/home/ruina/work/scripts")
from morrowen_noise import fbm, vnoise, hash1, smoothstep as SS

OUT = "/home/ruina/work/out/grael/"
bpy.ops.wm.open_mainfile(filepath=OUT + "g_body.blend")
body = bpy.data.objects["Body"]; arm = bpy.data.objects["Grael"]
me = body.data
CH_LEN, CH_N = 0.17, 5

# ------------------------------------------------------------------ ossos extras das correntes
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
eb = arm.data.edit_bones
ATT = {}
for s in "lr":
    la = eb["lowerarm_" + s]; hd = eb["hand_" + s]
    a = (la.tail - la.head)
    # ponto de pendura: lado de baixo do antebraço, perto do punho
    p = la.head + a * 0.86 + Vector((0, 0, -0.045)) + Vector((0.012 if s == "l" else -0.012, 0, 0))
    ATT[s] = p.copy()
    prev = la
    for k in range(1, CH_N + 1):
        b = eb.new("chain_%s_%d" % (s, k))
        b.head = p + Vector((0, 0, -CH_LEN * (k - 1))); b.tail = p + Vector((0, 0, -CH_LEN * k))
        b.roll = 0; b.parent = prev; b.use_connect = (k > 1); prev = b
bpy.ops.object.mode_set(mode="OBJECT")
BONES = [b.name for b in arm.data.bones]; BI = {n: i for i, n in enumerate(BONES)}; NB = len(BONES)
J = {n: (b.head_local.copy(), b.tail_local.copy()) for n, b in arm.data.bones.items()}
print("bones", NB)

# ------------------------------------------------------------------ dados do corpo
n = len(me.vertices)
P = np.zeros(n * 3); me.vertices.foreach_get("co", P); P = P.reshape(-1, 3)
Nn = np.zeros(n * 3); me.vertices.foreach_get("normal", Nn); Nn = Nn.reshape(-1, 3)
W = np.zeros((n, NB), np.float32)
gi = {vg.index: BI[vg.name] for vg in body.vertex_groups if vg.name in BI}
for v in me.vertices:
    for g in v.groups:
        j = gi.get(g.group)
        if j is not None: W[v.index, j] = g.weight
W /= np.maximum(W.sum(1, keepdims=True), 1e-6)
FACES = np.array([list(p.vertices) for p in me.polygons])   # quads (subdividido)
DOM = W.argmax(1)
bmb = bmesh.new(); bmb.from_mesh(me); bmb.normal_update()
TREE = BVHTree.FromBMesh(bmb)
KD = KDTree(n)
for i in range(n): KD.insert(P[i], i)
KD.balance()
HIP = J["thigh_l"][0].z; KNEE = J["calf_l"][0].z; ANK = J["foot_l"][0].z
NECK = J["neck_01"][0].z; HEADZ = J["head"][0].z; SH = J["upperarm_l"][0].z
def bw(*names):
    return sum(W[:, BI[x]] for x in names)
FING = [b for b in BONES if b.startswith(("thumb", "index", "middle", "ring", "pinky"))]
headw = W[:, BI["head"]]
hv = P[headw > 0.6]
HC = Vector((0.0, float((hv[:, 1].min() + hv[:, 1].max()) / 2), 0.0))
TOPZ = float(P[:, 2].max())
print("head center y", HC.y, "top", TOPZ, "hip", HIP, "neck", NECK)


def nearest_w(pts, k=6):
    out = np.zeros((len(pts), NB), np.float32)
    for i, p in enumerate(pts):
        acc = 0
        for co, idx, d in KD.find_n(Vector(p), k):
            w = 1.0 / (d + 0.01); out[i] += W[idx] * w; acc += w
        out[i] /= acc
    return out


# ------------------------------------------------------------------ montagem de peças
class Geo:
    def __init__(s):
        s.V = []; s.F = []; s.W = []; s.C = []; s.M = []; s.off = 0

    def add(s, V, F, Wt, C, mat):
        V = np.asarray(V, np.float64); s.V.append(V)
        Wt = np.asarray(Wt, np.float32)
        if Wt.ndim == 1:                   # índice de osso único
            ww = np.zeros((len(V), NB), np.float32); ww[np.arange(len(V)), Wt.astype(int)] = 1; Wt = ww
        s.W.append(Wt); s.C.append(np.broadcast_to(np.asarray(C, np.float32), (len(V), 3)).copy())
        mats = mat if isinstance(mat, (list, np.ndarray)) else [mat] * len(F)
        for f, m in zip(F, mats):
            s.F.append([s.off + int(i) for i in f]); s.M.append(m)
        s.off += len(V)


MATS = {}
def make_mat(name, metal=0.0, rough=0.6, emit=None):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; bs = nt.nodes["Principled BSDF"]
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "col"; at.attribute_type = "GEOMETRY"
    nt.links.new(at.outputs["Color"], bs.inputs["Base Color"])
    bs.inputs["Metallic"].default_value = metal; bs.inputs["Roughness"].default_value = rough
    if emit:
        bs.inputs["Emission Color"].default_value = (*emit, 1); bs.inputs["Emission Strength"].default_value = 4.0
    MATS[name] = m
    return m


def build(name, g, solid=0.0):
    V = np.concatenate(g.V); Wt = np.concatenate(g.W); C = np.concatenate(g.C)
    mm = bpy.data.meshes.new(name)
    mm.from_pydata([tuple(v) for v in V], [], g.F)
    mm.update(calc_edges=True)
    names = sorted(set(g.M), key=lambda x: list(MATS).index(x))
    for nm in names: mm.materials.append(MATS[nm])
    mi = [names.index(x) for x in g.M]
    mm.polygons.foreach_set("material_index", mi)
    for p in mm.polygons: p.use_smooth = True
    at = mm.color_attributes.new("col", "FLOAT_COLOR", "POINT")
    at.data.foreach_set("color", np.concatenate([C, np.ones((len(C), 1), np.float32)], 1).ravel())
    ob = bpy.data.objects.new(name, mm); bpy.context.scene.collection.objects.link(ob)
    for j, b in enumerate(BONES):
        idx = np.nonzero(Wt[:, j] > 0.002)[0]
        if len(idx) == 0: continue
        vg = ob.vertex_groups.new(name=b)
        for i in idx: vg.add([int(i)], float(Wt[i, j]), "REPLACE")
    if solid > 0:
        bpy.context.view_layer.objects.active = ob
        sm = ob.modifiers.new("Sol", "SOLIDIFY"); sm.thickness = solid; sm.offset = -1; sm.use_rim = True
        bpy.ops.object.modifier_apply(modifier="Sol")
    md = ob.modifiers.new("Armature", "ARMATURE"); md.object = arm
    ob.parent = arm
    print("BUILD", name, len(ob.data.vertices), "verts", len(ob.data.polygons), "faces")
    return ob


def grid_faces(nr, nc, wrap=True, keep=None):
    """quads de uma grade (linhas x colunas); keep(r, c) -> bool decide se o quad (r..r+1, c..c+1) existe."""
    F = []
    for r in range(nr - 1):
        for c in range(nc if wrap else nc - 1):
            c2 = (c + 1) % nc
            if keep is not None and not keep(r, c): continue
            F.append((r * nc + c, r * nc + c2, (r + 1) * nc + c2, (r + 1) * nc + c))
    return F


def smooth_w(Wt, F, it=4):
    nb = [[] for _ in range(len(Wt))]
    for f in F:
        for a, b in zip(f, f[1:] + f[:1]): nb[a].append(b); nb[b].append(a)
    for _ in range(it):
        new = Wt.copy()
        for i, ns in enumerate(nb):
            if ns: new[i] = 0.5 * Wt[i] + 0.5 * Wt[ns].mean(0)
        Wt = new
    return Wt / np.maximum(Wt.sum(1, keepdims=True), 1e-6)


make_mat("grael_pano", rough=0.9)
make_mat("grael_roupa", rough=0.9)
make_mat("grael_la", rough=0.95)
make_mat("grael_bronze", metal=0.9, rough=0.4)
make_mat("grael_ferro", metal=0.9, rough=0.45)
make_mat("grael_corrente", metal=0.9, rough=0.5)
make_mat("grael_espectro", emit=(0.55, 0.82, 1.0))


# ================================================================== 1. CORPO enrolado em tiras
def bone_frame(b):
    h, t = J[b]; a = t - h; ln = a.length; a = a / ln
    ref = Vector((0, -1, 0)) if abs(a.y) < 0.9 else Vector((0, 0, 1))
    u = (ref - a * ref.dot(a)).normalized(); w = a.cross(u)
    return np.array(h), np.array(a), ln, np.array(u), np.array(w)


disp = np.zeros(n); col = np.zeros((n, 3)); W2 = W ** 2; W2 /= np.maximum(W2.sum(1, keepdims=True), 1e-6)
LINEN = np.array([0.105, 0.096, 0.082]); CORD = np.array([0.030, 0.022, 0.016]); ROUPA = np.array([0.020, 0.020, 0.028])
ROUPA_B = {b for b in BONES if b.startswith(("spine", "pelvis", "clavicle", "neck", "thigh", "upperarm", "head"))}
for j, b in enumerate(BONES):
    sel = W2[:, j] > 0.01
    if not sel.any() or b.startswith("chain"): continue
    h, a, ln, u, w = bone_frame(b)
    d = P[sel] - h; t = d @ a; r = d - np.outer(t, a)
    ph = np.arctan2(r @ w, r @ u)
    pitch = 0.030 if not b.startswith(("spine", "pelvis")) else 0.045
    s = t / pitch + ph / (2 * np.pi) * 0.55 + (fbm(P[sel], 9.0, 2, 3 + j) - 0.5) * 0.5
    fr = s - np.floor(s); sid = np.floor(s).astype(np.int64) + j * 1000
    groove = np.exp(-(np.minimum(fr, 1 - fr) / 0.10) ** 2)
    ridge = np.sin(np.pi * fr) ** 0.5
    dd = 0.0026 * ridge - 0.0018 * groove + 0.0012 * (hash1(sid, 5) - 0.5)
    tone = 0.75 + 0.5 * hash1(sid, 9)
    c = LINEN[None] * tone[:, None] * (1 - 0.70 * groove)[:, None]
    if b in ROUPA_B:
        dd = dd * 0.4
        c = ROUPA[None] * (0.85 + 0.3 * hash1(sid, 9))[:, None] * (1 - 0.3 * groove)[:, None]
    if b.startswith(("calf", "foot")):   # tiras cruzadas (cordão escuro) nas canelas
        k1 = np.abs(np.sin(np.pi * (t / 0.085 + ph / (2 * np.pi))))
        k2 = np.abs(np.sin(np.pi * (t / 0.085 - ph / (2 * np.pi))))
        cord = np.maximum(SS(0.22, 0.08, k1), SS(0.22, 0.08, k2)) * SS(0.05, 0.12, t / ln) * SS(0.98, 0.85, t / ln)
        dd = dd + 0.004 * cord; c = c * (1 - cord[:, None]) + CORD[None] * cord[:, None]
    ww = W2[sel, j]
    disp[sel] += ww * dd; col[sel] += ww[:, None] * c
dirt = fbm(P, 6.0, 3, 41)
col *= (0.75 + 0.45 * dirt)[:, None]
Pb = P + Nn * disp[:, None]
gC = Geo()
keepf = [f for f in FACES if headw[f].mean() < 0.35]
fdom = [BONES[int(W[f].sum(0).argmax())] for f in keepf]
gC.add(Pb, keepf, W, col, ["grael_roupa" if b in ROUPA_B else "grael_pano" for b in fdom])
corpo = build("Grael_Corpo", gC)

# ================================================================== 2. ELMO-SINO
AXY = (0.0, HC.y + 0.004)
z0 = NECK - 0.045           # boca do sino (sobre os ombros)
prof = [(0.000, 0.176), (0.010, 0.186), (0.022, 0.184), (0.034, 0.170), (0.060, 0.150), (0.100, 0.134),
        (0.150, 0.126), (0.210, 0.124), (0.270, 0.126), (0.300, 0.122), (0.330, 0.110), (0.352, 0.088),
        (0.366, 0.058), (0.373, 0.028), (0.375, 0.004)]
NT, NZ = 96, 96
zs = np.linspace(0, prof[-1][0], NZ)
rp = np.interp(zs, [p[0] for p in prof], [p[1] for p in prof])
# folga em volta da cabeça (raio máximo da cabeça por altura + 2 cm)
hz = P[headw > 0.25]
for k, zz in enumerate(zs):
    m = np.abs(hz[:, 2] - (z0 + zz)) < 0.012
    if m.any() and zz < 0.36:
        rr = np.hypot(hz[m, 0] - AXY[0], hz[m, 1] - AXY[1]).max() + 0.02
        rp[k] = max(rp[k], rr) if zz > 0.03 else rp[k]
top_z = z0 + zs[-1]
print("SINO boca", z0, "topo", top_z)
th = np.linspace(0, 2 * np.pi, NT, endpoint=False)
TT, ZZ = np.meshgrid(th, zs)             # (NZ, NT)
RR = np.repeat(rp[:, None], NT, 1).copy()
# faixas gravadas (sulcos) e frisos
def band(zc, wd): return np.exp(-((ZZ - zc) / wd) ** 2)
grooves = band(0.046, 0.0035) + band(0.084, 0.0035) + band(0.262, 0.0035) + band(0.292, 0.0035)
ridges = band(0.012, 0.006) + band(0.318, 0.004)
# padrão original nas faixas: ondas encadeadas (baixo) e losangos (alto)
b1 = (ZZ > 0.050) & (ZZ < 0.080)
u1 = (TT * 18 / (2 * np.pi)) % 1.0; v1 = (ZZ - 0.050) / 0.030
wave = np.abs(v1 - (0.5 + 0.32 * np.sin(2 * np.pi * u1))) < 0.12
b2 = (ZZ > 0.266) & (ZZ < 0.288)
u2 = (TT * 24 / (2 * np.pi)) % 1.0; v2 = (ZZ - 0.266) / 0.022
dia = (np.abs(u2 - 0.5) + np.abs(v2 - 0.5)) < 0.36
eng = (b1 & wave) | (b2 & dia)
# fenda vertical na frente (theta = 0 aponta para -Y = frente)
thf = np.angle(np.exp(1j * TT))
slit_w = 0.030 / 0.125
SLZ0, SLZ1 = (HEADZ - z0) - 0.02, (HEADZ - z0) + 0.115
slit = (np.abs(thf) < slit_w / 2) & (ZZ > SLZ0) & (ZZ < SLZ1)
slit_rim = (np.abs(thf) < slit_w / 2 + 0.05) & (ZZ > SLZ0 - 0.012) & (ZZ < SLZ1 + 0.012) & ~slit
RR = RR - 0.0028 * grooves + 0.004 * ridges - 0.0015 * eng - 0.010 * slit + 0.0035 * slit_rim
X = AXY[0] + RR * np.sin(TT); Y = AXY[1] - RR * np.cos(TT); Z = z0 + ZZ
BV = np.stack([X, Y, Z], -1).reshape(-1, 3)
# pátina: reentrâncias + manchas + escorrido; bronze vivo nas arestas/frisos
pn = fbm(BV, 30.0, 2, 7)
ci = np.tile(np.arange(NT), NZ)
zone = (((ZZ > 0.040) & (ZZ < 0.090)) | ((ZZ > 0.256) & (ZZ < 0.298))).ravel() & ~eng.ravel()
hd_ = hash1(ci // 2, 13); dl = np.where(hd_ > 0.45, 0.02 + 0.13 * hash1(ci // 2, 17), 0.0)
drip = ((ZZ.ravel() < 0.256) & (ZZ.ravel() > 0.256 - dl)) | ((ZZ.ravel() < 0.040) & (ZZ.ravel() > 0.040 - dl * 0.25))
blob = (fbm(BV, 4.0, 2, 21) > 0.60) & (ZZ.ravel() > 0.10)
pat = np.clip(zone * 1.0 + drip * 0.95 + blob * 0.9, 0, 1) * (1 - ridges.ravel().clip(0, 1))
BRZ = np.array([0.30, 0.15, 0.055]); PAT = np.array([0.055, 0.15, 0.12])
cB = BRZ[None] * (0.8 + 0.4 * fbm(BV, 40.0, 2, 3))[:, None]
cB = cB * (1 - pat[:, None]) + PAT[None] * (0.8 + 0.4 * pn)[:, None] * pat[:, None]
cB = cB * (1 - 0.6 * np.clip(eng.ravel() + grooves.ravel(), 0, 1))[:, None]
cB[slit.ravel()] = (0.6, 0.85, 1.0)
gM = Geo()
Fb = grid_faces(NZ, NT, True)
mats = []
for f in Fb:
    mats.append("grael_espectro" if all(slit.ravel()[i] for i in f) else "grael_bronze")
hb = BI["head"]
# parede interna curta + fundo da boca (para não ver o oco)
inner = np.stack([AXY[0] + (rp[0] - 0.010) * np.sin(th), AXY[1] - (rp[0] - 0.010) * np.cos(th), np.full(NT, z0 + 0.004)], 1)
inner2 = np.stack([AXY[0] + (rp[0] - 0.030) * np.sin(th), AXY[1] - (rp[0] - 0.030) * np.cos(th), np.full(NT, z0 + 0.06)], 1)
BV2 = np.concatenate([BV, inner, inner2])
o1 = NZ * NT; o2 = o1 + NT
for c in range(NT):
    c2 = (c + 1) % NT
    Fb.append((c, o1 + c, o1 + c2, c2)); mats.append("grael_bronze")
    Fb.append((o1 + c, o2 + c, o2 + c2, o1 + c2)); mats.append("grael_bronze")
cB2 = np.concatenate([cB, np.tile(BRZ * 0.4, (2 * NT, 1))])
gM.add(BV2, Fb, np.full(len(BV2), hb), cB2, mats)


# alças (coroa do sino): dois arcos em tubo
def tube(path, rad, nseg=10):
    path = np.asarray(path); m = len(path)
    V = []
    for i in range(m):
        tg = path[min(i + 1, m - 1)] - path[max(i - 1, 0)]; tg /= np.linalg.norm(tg)
        ref = np.array([0, 0, 1.0]) if abs(tg[2]) < 0.9 else np.array([1.0, 0, 0])
        a = np.cross(tg, ref); a /= np.linalg.norm(a); b = np.cross(tg, a)
        r = rad[i] if hasattr(rad, "__len__") else rad
        for k in range(nseg):
            ang = 2 * np.pi * k / nseg
            V.append(path[i] + r * (np.cos(ang) * a + np.sin(ang) * b))
    F = []
    for i in range(m - 1):
        for k in range(nseg):
            k2 = (k + 1) % nseg
            F.append((i * nseg + k, i * nseg + k2, (i + 1) * nseg + k2, (i + 1) * nseg + k))
    return np.array(V), F


for plane, R0_, hgt in (("yz", 0.052, 0.060), ("xz", 0.040, 0.048)):
    ang = np.linspace(-0.05, np.pi + 0.05, 24)
    a1 = np.cos(ang) * R0_; a2 = np.sin(ang) * hgt
    if plane == "yz": path = np.stack([np.full(24, AXY[0]), AXY[1] + a1, top_z - 0.012 + a2], 1)
    else: path = np.stack([AXY[0] + a1, np.full(24, AXY[1]), top_z - 0.012 + a2], 1)
    V, F = tube(path, 0.011 if plane == "yz" else 0.009, 10)
    cc = BRZ[None] * (0.9 + 0.2 * fbm(V, 30, 2, 5))[:, None]
    pp = SS(0.5, 0.7, fbm(V, 25, 3, 8))[:, None]
    gM.add(V, F, np.full(len(V), hb), cc * (1 - pp) + PAT * pp, "grael_bronze")

# ================================================================== 3. GORJAL (2 lâminas sob a boca do sino)
def ring_plate(zb, zt, rx_b, ry_b, rx_t, ry_t, nt=96, nz=8, cy=0.0, bead=0.004, seed=1):
    thh = np.linspace(0, 2 * np.pi, nt, endpoint=False)
    V = []; Cc = []
    for k in range(nz):
        t = k / (nz - 1)
        z = zb + (zt - zb) * t
        rx = rx_b + (rx_t - rx_b) * t; ry = ry_b + (ry_t - ry_b) * t
        bd = bead * math.exp(-((t - 0.06) / 0.12) ** 2)
        for a in thh:
            V.append((math.sin(a) * (rx + bd), cy - math.cos(a) * (ry + bd), z))
    V = np.array(V)
    pn = fbm(V, 16.0, 3, seed)
    t = np.repeat(np.linspace(0, 1, nz), nt)
    pat = np.clip(SS(0.45, 0.65, pn) + SS(0.75, 1.0, t) * 0.6, 0, 1) * (1 - SS(0.15, 0.0, t))
    Cc = BRZ[None] * (0.85 + 0.3 * pn)[:, None] * (1 - pat[:, None]) + PAT[None] * pat[:, None]
    return V, grid_faces(nz, nt, True), Cc


cy = float(np.median(P[(np.abs(P[:, 2] - 1.45) < 0.02), 1]))
for (zb, zt, rb, rt, sd) in ((NECK - 0.120, NECK - 0.060, 0.205, 0.176, 3), (NECK - 0.078, NECK - 0.028, 0.190, 0.164, 4)):
    V, F, Cc = ring_plate(zb, zt, rb, rb * 0.74, rt, rt * 0.80, cy=cy, seed=sd)
    # não deixa entrar no corpo: empurra para fora do corpo + 1.2 cm
    for i in range(len(V)):
        loc, nrm, _, d = TREE.find_nearest(Vector(V[i]))
        if loc is not None:
            dd = (Vector(V[i]) - loc).dot(nrm)
            if dd < 0.03: V[i] = V[i] + np.array(nrm) * (0.03 - dd)
    Wt = np.zeros((len(V), NB), np.float32); Wt[:, BI["spine_03"]] = 0.75; Wt[:, BI["neck_01"]] = 0.25
    gG = Geo(); gG.add(V, F, Wt, Cc, "grael_bronze")
    gorj = build("Grael_Gorjal_%d" % sd, gG, solid=0.004)


# ================================================================== 4. OMBREIRAS (3 lâminas cada)
def pauldron(s):
    sg = 1 if s == "l" else -1
    o = Vector(J["upperarm_" + s][0]) + Vector((-sg * 0.006, 0.006, -0.004))
    outv = Vector((sg, 0, 0))
    pole = Vector((sg * 0.62, 0.0, 0.78)).normalized()
    fwd = Vector((0, -1, 0)); e1 = (fwd - pole * fwd.dot(pole)).normalized(); e2 = pole.cross(e1)
    if e2.dot(outv) < 0: e2 = -e2
    LAM = ((0.0, 0.46, 0.112), (0.38, 0.70, 0.106), (0.62, 0.92, 0.100), (0.85, 1.10, 0.094))
    for k, (f0, f1, R0_) in enumerate(LAM):
        nt, na = 48, 6
        V = []; tt = []
        phis = np.linspace(-math.pi * 0.80, math.pi * 0.80, nt)     # 0 = para fora; corta o lado do pescoço
        for ia in range(na):
            for phi in phis:
                outw = math.cos(phi)
                amax = math.radians(58 + 40 * max(0.0, outw) ** 0.7)
                a = amax * (f0 + (f1 - f0) * ia / (na - 1))
                R = R0_ + 0.022 * (a / amax) ** 2 + (0.0035 if ia == na - 1 else 0.0)
                d = pole * math.cos(a) + (e2 * math.cos(phi) + e1 * math.sin(phi)) * math.sin(a)
                q = o + d * R
                if k == 0: q += pole * 0.010 * math.exp(-(math.sin(phi) / 0.22) ** 2) * (1 - ia / (na - 1))
                V.append(tuple(q)); tt.append(a / amax)
        V = np.array(V); tt = np.array(tt)
        F = grid_faces(na, nt, False)
        wu = np.clip(0.5 + 0.5 * tt, 0, 1)
        Wt = np.zeros((len(V), NB), np.float32); Wt[:, BI["upperarm_" + s]] = wu; Wt[:, BI["clavicle_" + s]] = 1 - wu
        pn = fbm(V, 18.0, 3, 20 + k)
        rowt = np.repeat(np.linspace(0, 1, na), nt)
        pat = (rowt < 0.85).astype(float) * (1 - 0.9 * SS(0.66, 0.74, pn))
        Cc = BRZ[None] * (0.85 + 0.3 * pn)[:, None] * (1 - pat[:, None]) + PAT[None] * pat[:, None]
        Cc[np.abs(rowt - 0.8) < 0.05] *= 0.5     # sulco antes do friso
        g = Geo(); g.add(V, F, Wt, Cc, "grael_bronze")
        build("Grael_Ombreira_%s%d" % (s, k), g, solid=0.004)


for s in "lr": pauldron(s)


# ================================================================== 5. MANOPLAS e ESCARPES (cascas da malha)
def shell(sel_v, off, deform=None, seed=0, name="x", rib=None):
    fsel = [f for f in FACES if sel_v[f].all()]
    ids = sorted({i for f in fsel for i in f}); loc = {g: k for k, g in enumerate(ids)}
    V = Pb[ids] + Nn[ids] * off
    if deform: V = deform(V, np.array(ids))
    F = [[loc[i] for i in f] for f in fsel]
    Wt = W[ids].copy()
    Wt = smooth_w(Wt, F, 2)
    pn = fbm(V, 30.0, 3, seed)
    IRON = np.array([0.085, 0.090, 0.102])
    Cc = IRON[None] * (0.7 + 0.6 * pn)[:, None]
    if rib is not None: Cc *= (1 - 0.6 * rib(V, np.array(ids)))[:, None]
    g = Geo(); g.add(V, F, Wt, Cc, "grael_ferro")
    return build(name, g, solid=0.003)


for s in "lr":
    hand = bw("hand_" + s, *[f for f in FING if f.endswith("_" + s)])
    la_h, la_t = J["lowerarm_" + s]
    ax = np.array(la_t - la_h); axl = np.linalg.norm(ax); ax /= axl
    t_la = ((P - np.array(la_h)) @ ax) / axl
    selh = (hand > 0.45) | ((W[:, BI["lowerarm_" + s]] > 0.3) & (t_la > 0.84))
    def dfm(V, ids, s=s):
        tt = ((V - np.array(la_h)) @ ax) / axl
        cuff = SS(0.96, 0.84, tt) * SS(0.78, 0.86, tt)
        c = np.array(la_h) + np.outer(tt * axl, ax)
        r = V - c; r -= np.outer(r @ ax, ax)
        rn = r / np.maximum(np.linalg.norm(r, axis=1, keepdims=True), 1e-6)
        V = V + rn * (0.016 * cuff)[:, None]
        # nós dos dedos: placa elevada no dorso
        kn = sum(W[ids, BI[f]] for f in FING if f.endswith("01_" + s) and not f.startswith("thumb"))
        V = V + Nn[ids] * (0.004 * kn)[:, None]
        return V
    def rib(V, ids, s=s):
        mx = W[ids][:, [BI[f] for f in FING if f.endswith("_" + s)] + [BI["hand_" + s]]].max(1)
        return SS(0.75, 0.55, mx)
    shell(selh, 0.0065, dfm, seed=31, name="Grael_Manopla_" + s, rib=rib)

for s in "lr":
    fh = J["foot_" + s][0]; bh = J["ball_" + s][0]
    selp = (bw("foot_" + s, "ball_" + s) > 0.45) & (P[:, 2] > 0.016) & (P[:, 1] < fh.y + 0.005)
    def dfm(V, ids, s=s, bh=bh):
        u = np.clip((bh.y - V[:, 1]) / 0.07, 0, 1.5)
        V = V.copy()
        V[:, 1] -= 0.035 * u ** 1.5
        V[:, 2] += 0.010 * u ** 2
        V[:, 0] = bh.x + (V[:, 0] - bh.x) * (1 - 0.45 * np.clip(u, 0, 1))
        return V
    def rib(V, ids, fh=fh):
        k = ((fh.y - V[:, 1]) / 0.028) % 1.0
        return np.exp(-(np.minimum(k, 1 - k) / 0.08) ** 2)
    shell(selp, 0.009, dfm, seed=33, name="Grael_Escarpe_" + s, rib=rib)


# ================================================================== 6. PANO: capelete + tabardo + cinto
_AY = {}
def axis_y(z):
    k = round(z, 3)
    if k in _AY: return _AY[k]
    _AY[k] = _axis_y(k); return _AY[k]
def _axis_y(z):
    m = (np.abs(P[:, 2] - z) < 0.02) & (DOM <= BI["neck_01"] + 1) & (np.abs(P[:, 0]) < 0.12)
    return float(np.median(P[m, 1])) if m.any() else -0.015


torso_bones = {BI[b] for b in ("pelvis", "spine_01", "spine_02", "spine_03", "thigh_l", "thigh_r", "calf_l", "calf_r",
                               "clavicle_l", "clavicle_r", "neck_01")}
# BVH só de tronco+pernas (sem braços) para o tabardo
bm2 = bmesh.new(); bm2.from_mesh(me); bm2.verts.ensure_lookup_table()
dele = [f for f in bm2.faces if DOM[[v.index for v in f.verts]].tolist()[0] not in torso_bones]
bmesh.ops.delete(bm2, geom=dele, context="FACES")
TREE_T = BVHTree.FromBMesh(bm2)


def ray_r(tree, th_, z, cyz, rmax=0.7):
    d = Vector((math.sin(th_), -math.cos(th_), 0))
    o = Vector((0, cyz, z)) + d * rmax
    hit = tree.ray_cast(o, -d, rmax)
    if hit[0] is None: return None
    return (hit[0] - Vector((0, cyz, z))).length


LA = np.array([0.050, 0.056, 0.068])       # lã cinza-ardósia (linear)
def wool_col(V, seed, base=LA, hemt=None):
    pn = fbm(V, 10.0, 4, seed); fib = fbm(V * np.array([3, 3, 0.5]), 60.0, 2, seed + 1)
    c = base[None] * (0.75 + 0.45 * pn)[:, None] * (0.9 + 0.2 * fib)[:, None]
    if hemt is not None: c *= (1 - 0.35 * hemt)[:, None]
    return c


def cloth_grid(th_arr, z_arr, rfun, hem, cut, seed, base, wfun, fold_amp, name, solid=0.005, extra=None):
    nr, nc = len(z_arr), len(th_arr)
    R = np.zeros((nr, nc))
    for r, z in enumerate(z_arr):
        for c, t in enumerate(th_arr): R[r, c] = rfun(t, z)
    V = np.zeros((nr, nc, 3)); cyv = [axis_y(z) for z in z_arr]
    rng = np.random.default_rng(seed)
    ph = rng.uniform(0, 6.28, 3)
    for r, z in enumerate(z_arr):
        fa = fold_amp(z)
        for c, t in enumerate(th_arr):
            rr = R[r, c] + fa * (np.sin(13 * t + ph[0] + 3 * np.sin(2 * t + ph[1])) * 0.7 + 0.3 * np.sin(29 * t + ph[2]))
            V[r, c] = (math.sin(t) * rr, cyv[r] - math.cos(t) * rr, z)
    hemz = np.array([hem(t) for t in th_arr])
    # tiras desfiadas: colunas em grupos; cada tira termina numa altura própria e afina
    strip = (np.arange(nc) // 3)
    send = hemz - 0.05 * hash1(strip, seed) - 0.02
    gapc = (np.arange(nc) % 3 == 2) & (hash1(strip, seed + 3) > 0.25)
    gapz = hemz + 0.03 + 0.07 * hash1(strip, seed + 4)
    def keep(r, c):
        z_lo = z_arr[r + 1]
        if cut(th_arr[c], th_arr[(c + 1) % nc], z_lo): return False
        if gapc[c] and z_lo < gapz[c]: return False
        return z_lo >= send[c]
    F = grid_faces(nr, nc, True, keep)
    # afina as pontas das tiras (puxa para o centro da tira abaixo do começo do rasgo)
    Vf = V.reshape(-1, 3).copy()
    for c in range(nc):
        sc = strip[c]; cc = [k for k in range(nc) if strip[k] == sc and not gapc[k]]
        cen = np.mean([th_arr[k] for k in cc])
        for r, z in enumerate(z_arr):
            if z < gapz[c]:
                k = SS(gapz[c], send[c], z) * 0.45
                i = r * nc + c; t = th_arr[c] + (cen - th_arr[c]) * k
                rr = math.hypot(Vf[i, 0], Vf[i, 1] - cyv[r])
                Vf[i, 0] = math.sin(t) * rr; Vf[i, 1] = cyv[r] - math.cos(t) * rr
                Vf[i, 2] -= 0.01 * k
    used = sorted({i for f in F for i in f}); loc = {g: k for k, g in enumerate(used)}
    F = [[loc[i] for i in f] for f in F]; Vf = Vf[used]
    Wt = np.array([wfun(Vf[i], th_arr[used[i] % nc]) for i in range(len(Vf))], np.float32)
    Wt = smooth_w(Wt, F, 3)
    hemt = np.array([SS(hemz[u % nc] + 0.10, send[u % nc], Vf[k, 2]) for k, u in enumerate(used)])
    Cc = wool_col(Vf, seed, base, hemt)
    if extra: Cc = extra(Vf, Cc)
    g = Geo(); g.add(Vf, F, Wt, Cc, "grael_la")
    return build(name, g, solid)


NWB = nearest_w
def w_near(p, t):
    return NWB([p], 5)[0]


# -------- capelete (do sino até o peito/braço)
TH_C = np.linspace(0, 2 * np.pi, 120, endpoint=False)
Z_C = np.arange(NECK + 0.0, 1.22, -0.011)
def r_cap(t, z):
    r = ray_r(TREE, t, z, axis_y(z), 0.8)
    return (r if r else 0.12) + 0.020 + 0.012 * SS(NECK - 0.05, NECK - 0.25, z)
def hem_cap(t):
    side = abs(math.sin(t))
    return 1.30 + 0.10 * side ** 2 + 0.035 * math.sin(5 * t + 1.0) - 0.02 * math.cos(t)
cap = cloth_grid(TH_C, Z_C, r_cap, hem_cap, lambda a, b, z: False, 11, LA * 1.12,
                 w_near, lambda z: 0.006 * SS(NECK - 0.05, 1.32, z), "Grael_Capelete", solid=0.005)

# -------- tabardo (4 abas abaixo do quadril)
TH_T = np.linspace(0, 2 * np.pi, 144, endpoint=False)
Z_T = np.arange(1.44, 0.30, -0.012)
RT = np.zeros((len(Z_T), len(TH_T)))
for r, z in enumerate(Z_T):
    for c, t in enumerate(TH_T):
        rr = ray_r(TREE_T, t, z, axis_y(z), 0.8); RT[r, c] = rr if rr else 0.0
HWIDE = HIP - 0.05
for r in range(1, len(Z_T)):           # abaixo do quadril: cai do mais largo, abrindo um pouco
    if Z_T[r] < HWIDE:
        RT[r] = np.maximum(RT[r], RT[r - 1] + 0.012 * 0.09)
for _ in range(6):                    # suaviza em theta (tapa a virilha)
    RT = 0.5 * RT + 0.25 * (np.roll(RT, 1, 1) + np.roll(RT, -1, 1))
RT_z = {round(z, 4): r for r, z in enumerate(Z_T)}
def r_tab(t, z):
    r = RT_z[round(z, 4)]; c = int(round(t / (2 * np.pi) * len(TH_T))) % len(TH_T)
    return RT[r, c] + 0.016 + 0.018 * SS(HIP, 0.4, z)
def hem_tab(t):
    return 0.42 + 0.06 * math.sin(3 * t + 0.4) + 0.03 * math.sin(7 * t)
SLIT_SIDE, SLIT_C = HIP - 0.10, HIP - 0.16
def cut_tab(a, b, z):
    for ang, zc in ((0.0, SLIT_C), (math.pi / 2, SLIT_SIDE), (math.pi, SLIT_C), (3 * math.pi / 2, SLIT_SIDE)):
        if z < zc:
            da = (ang - a) % (2 * math.pi); db = (b - a) % (2 * math.pi)
            if da < db or abs(da) < 1e-6: return True
    return False
def w_tab(p, t):
    z = p[2]
    base = w_near(p, t)
    k = SS(HIP + 0.02, HIP - 0.22, z) * 0.8
    if k <= 0: return base
    side = "l" if math.sin(t) > 0 else "r"
    wl = np.zeros(NB, np.float32); wl[BI["thigh_" + side]] = k; wl[BI["pelvis"]] = 1 - k
    return wl
def tab_extra(V, Cc):   # barra mais escura e bordas puídas; faixa de pano cru costurada na barra
    hemb = np.exp(-((V[:, 2] - 0.62) / 0.012) ** 2)
    return Cc * (1 - 0.45 * hemb)[:, None]
tab = cloth_grid(TH_T, Z_T, r_tab, hem_tab, cut_tab, 21, LA, w_tab, lambda z: 0.012 * SS(HIP + 0.05, 0.45, z) + 0.002,
                 "Grael_Tabardo", solid=0.005, extra=tab_extra)

# -------- cinto (couro escuro) com placas de bronze
zb0, zb1 = 1.095, 1.150
nt_ = 144; nz_ = 6
V = []; Cc = []; mats = []
for k in range(nz_):
    z = zb0 + (zb1 - zb0) * k / (nz_ - 1)
    for c in range(nt_):
        t = 2 * math.pi * c / nt_
        plate = (int(c / (nt_ / 12)) % 2 == 0) and (abs(((c % 12) - 5.5)) < 4.5)
        rr = r_tab(TH_T[int(c * len(TH_T) / nt_)], Z_T[np.argmin(np.abs(Z_T - z))]) + 0.010 + (0.005 if plate and 0 < k < nz_ - 1 else 0)
        V.append((math.sin(t) * rr, axis_y(z) - math.cos(t) * rr, z))
V = np.array(V)
F = grid_faces(nz_, nt_, True)
for f in F:
    c = f[0] % nt_
    plate = (int(c / (nt_ / 12)) % 2 == 0) and (abs(((c % 12) - 5.5)) < 4.5)
    mats.append("grael_bronze" if plate else "grael_pano")
pn = fbm(V, 25, 3, 51)
LEATHER = np.array([0.040, 0.024, 0.014])
Cc = LEATHER[None] * (0.7 + 0.6 * pn)[:, None]
cplate = np.array([(int((i % nt_) / (nt_ / 12)) % 2 == 0) and (abs((((i % nt_) % 12) - 5.5)) < 4.5) for i in range(len(V))])
pat = SS(0.45, 0.6, pn)
Cc[cplate] = (BRZ[None] * (1 - pat[:, None]) + PAT[None] * pat[:, None])[cplate]
Wt = NWB(V, 6)
g = Geo(); g.add(V, F, Wt, Cc, mats); build("Grael_Cinto", g, solid=0.004)


# ================================================================== 7. CORRENTES
def link(c, d, up, Lk=0.014, Wk=0.0085, rt=0.0034, nu=10, nv=6):
    """elo oval: centro c, direção d (ao longo da corrente), up = normal do plano do elo."""
    d = d / np.linalg.norm(d); up = up - d * up.dot(d); up /= np.linalg.norm(up); sd = np.cross(d, up)
    V = []
    for i in range(nu):
        a = 2 * np.pi * i / nu
        ce = c + d * Lk * np.cos(a) + sd * Wk * np.sin(a)
        tg = -d * Lk * np.sin(a) + sd * Wk * np.cos(a); tg /= np.linalg.norm(tg)
        nrm = np.cross(tg, up)
        for j in range(nv):
            b = 2 * np.pi * j / nv
            V.append(ce + rt * (np.cos(b) * nrm + np.sin(b) * up))
    F = []
    for i in range(nu):
        for j in range(nv):
            i2 = (i + 1) % nu; j2 = (j + 1) % nv
            F.append((i * nv + j, i2 * nv + j, i2 * nv + j2, i * nv + j2))
    return np.array(V), F


CHAIN = np.array([0.115, 0.108, 0.100])
gK = Geo()
for s in "lr":
    la_h, la_t = J["lowerarm_" + s]
    h = np.array(la_h); a = np.array(la_t - la_h); ln = np.linalg.norm(a); a /= ln
    ref = np.array([0, 0, 1.0]); u = np.cross(a, ref); u /= np.linalg.norm(u); w = np.cross(a, u)
    # raio do antebraço por altura
    def rad_at(t):
        pts = P[(W[:, BI["lowerarm_" + s]] > 0.5)]
        d = pts - h; tt = d @ a / ln
        m = np.abs(tt - t) < 0.06
        r = d[m] - np.outer(d[m] @ a, a)
        return float(np.percentile(np.linalg.norm(r, axis=1), 90)) if m.any() else 0.04
    turns = 4.5; t0, t1 = 0.20, 0.80
    L = 0
    pts = []
    for i in range(1200):
        tt = t0 + (t1 - t0) * i / 1199
        ang = 2 * np.pi * turns * (tt - t0) / (t1 - t0)
        rr = rad_at(tt) + 0.011
        pts.append(h + a * tt * ln + rr * (np.cos(ang) * u + np.sin(ang) * w))
    pts = np.array(pts)
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1); cum = np.concatenate([[0], np.cumsum(seg)])
    pitch = 0.021
    for k, sv in enumerate(np.arange(0, cum[-1], pitch)):
        i = np.searchsorted(cum, sv); i = min(max(i, 1), len(pts) - 1)
        c = pts[i]; d = pts[i] - pts[i - 1]
        rad = c - (h + a * ((c - h) @ a)); rad /= np.linalg.norm(rad)
        up = rad if k % 2 == 0 else np.cross(d / np.linalg.norm(d), rad)
        V, F = link(c, d, up)
        cc = CHAIN * (0.7 + 0.6 * hash1(np.array([k + 77 * (s == "l")]), 3)[0])
        gK.add(V, F, np.full(len(V), BI["lowerarm_" + s]), cc, "grael_corrente")
    # ponta solta: do ponto de pendura até o fim do 5o osso, com sino na ponta
    A = np.array(ATT[s]); total = CH_LEN * CH_N - 0.04
    for k, sv in enumerate(np.arange(0.0, total, 0.026)):
        c = A + np.array([0, 0, -sv]); d = np.array([0, 0, -1.0])
        up = np.array([1.0, 0, 0]) if k % 2 == 0 else np.array([0, 1.0, 0])
        V, F = link(c, d, up, Lk=0.017, Wk=0.011, rt=0.0048)
        bi = BI["chain_%s_%d" % (s, min(CH_N, int(sv / CH_LEN) + 1))]
        gK.add(V, F, np.full(len(V), bi), CHAIN * (0.8 + 0.4 * hash1(np.array([k]), 9)[0]), "grael_corrente")
    # sininho (bronze) na ponta
    zt = A[2] - total + 0.004
    pr = [(0.0, 0.0), (0.006, 0.009), (0.016, 0.015), (0.030, 0.018), (0.048, 0.024), (0.062, 0.037), (0.070, 0.046), (0.075, 0.043)]
    ntb = 20
    Vb = []
    for (dz, rr) in pr:
        for c in range(ntb):
            t = 2 * np.pi * c / ntb
            Vb.append((A[0] + rr * np.cos(t), A[1] + rr * np.sin(t), zt - dz))
    Vb = np.array(Vb); Fb_ = grid_faces(len(pr), ntb, True)
    pn = fbm(Vb, 60, 2, 61)
    cb = BRZ[None] * (0.9 + 0.3 * pn)[:, None]
    pp = SS(0.5, 0.65, pn)[:, None]
    gK.add(Vb, Fb_, np.full(len(Vb), BI["chain_%s_%d" % (s, CH_N)]), cb * (1 - pp) + PAT * pp, "grael_bronze")
build("Grael_Corrente", gK)
metal = build("Grael_Metal", gM)

# limpa o corpo base original
bpy.data.objects.remove(body, do_unlink=True)
json.dump({"att": {s: list(ATT[s]) for s in "lr"}, "ch_len": CH_LEN, "ch_n": CH_N,
           "bell": [z0, top_z]}, open(OUT + "gear.json", "w"))
bpy.ops.wm.save_as_mainfile(filepath=OUT + "g_geo.blend")
print("GEAR OK")
