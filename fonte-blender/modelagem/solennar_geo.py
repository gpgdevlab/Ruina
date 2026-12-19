"""SOLENNAR — peças modeladas a partir da malha do corpo (lê out/solennar/s_body.blend, grava s_geo.blend).

  Mascara   : máscara LISA sem rosto (casca ajustada à frente da cabeça por raios, alisada; oval alongado com
              queixo em ponta e testa alta) em pedra-lua pálida, com UMA rachadura fina acesa em violeta.
  Coroa     : coroa QUEBRADA — 9 estilhaços de cristal facetados (bipirâmides irregulares, levemente curvas)
              flutuando num anel em volta/acima da cabeça, com um VÃO na frente (onde faltaria a peça central)
              e dois tocos partidos ladeando o vão; lascas miúdas soltas. Osso extra "coroa" (filho de head).
  Manto     : manto longo esfarrapado de FUMAÇA PETRIFICADA: pende dos ombros pelas costas até a canela, aberto
              na frente; superfície de volutas de fumaça endurecida (cristas, sulcos, redemoinhos); barra em
              tiras que afinam e se ENROLAM para fora/cima como fiapos de fumaça.
  Gola      : 9 línguas de fumaça petrificada subindo atrás e dos lados da cabeça (halo de pedra).
  Fio       : um único fio de ouro velho costurado na borda do manto (gola e a borda do lado da câmera).
Materiais (atributos c_base / c_emit, linear): solennar_obsidiana (corpo), solennar_manto, solennar_mascara,
solennar_cristal, solennar_ouro.
"""
import sys, bpy, bmesh, math, json
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
sys.path.insert(0, "/home/ruina/work/scripts")
from solennar_noise import fbm, vnoise, hash1, smoothstep as SS

OUT = "/home/ruina/work/out/solennar/"
bpy.ops.wm.open_mainfile(filepath=OUT + "s_body.blend")
body = bpy.data.objects["Body"]; arm = bpy.data.objects["Solennar"]
me = body.data
rng = np.random.default_rng(11)

# ------------------------------------------------------------------ osso extra da coroa
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
eb = arm.data.edit_bones
hd = eb["head"]
cb = eb.new("coroa")
cb.head = Vector((0.0, hd.head.y, 1.80)); cb.tail = cb.head + Vector((0, 0, 0.10)); cb.roll = 0
cb.parent = hd; cb.use_connect = False
bpy.ops.object.mode_set(mode="OBJECT")
BONES = [b.name for b in arm.data.bones]; BI = {n: i for i, n in enumerate(BONES)}; NB = len(BONES)
J = {n: (b.head_local.copy(), b.tail_local.copy()) for n, b in arm.data.bones.items()}

# ------------------------------------------------------------------ dados do corpo
n = len(me.vertices)
P = np.zeros(n * 3); me.vertices.foreach_get("co", P); P = P.reshape(-1, 3)
W = np.zeros((n, NB), np.float32)
gi = {vg.index: BI[vg.name] for vg in body.vertex_groups if vg.name in BI}
for v in me.vertices:
    for g in v.groups:
        j = gi.get(g.group)
        if j is not None: W[v.index, j] = g.weight
W /= np.maximum(W.sum(1, keepdims=True), 1e-6)
DOM = W.argmax(1)
bmb = bmesh.new(); bmb.from_mesh(me); bmb.normal_update()
TREE = BVHTree.FromBMesh(bmb)
KD = KDTree(n)
for i in range(n): KD.insert(P[i], i)
KD.balance()
HIP = J["thigh_l"][0].z; NECK = J["neck_01"][0].z; SH = J["upperarm_l"][0].z
headw = W[:, BI["head"]]
hv = P[headw > 0.6]
HCY = float((hv[:, 1].min() + hv[:, 1].max()) / 2)
HCZ = float((hv[:, 2].min() + hv[:, 2].max()) / 2)
TOPZ = float(hv[:, 2].max())
print("cabeça centro y", HCY, "z", HCZ, "topo", TOPZ, "neck", NECK, "hip", HIP)


def nearest_w(pts, k=6, allow=None):
    out = np.zeros((len(pts), NB), np.float32)
    for i, p in enumerate(pts):
        acc = 0
        for co, idx, d in KD.find_n(Vector(p), k * (4 if allow is not None else 1)):
            ww = W[idx].copy()
            if allow is not None:
                ww = ww * allow
                if ww.sum() < 1e-4: continue
                ww /= ww.sum()
            w = 1.0 / (d + 0.01); out[i] += ww * w; acc += w
        if acc > 0: out[i] /= acc
        else: out[i, BI["spine_03"]] = 1
    return out


def grid_faces(nr, nc, wrap=True, keep=None):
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
        for a, b in zip(f, list(f[1:]) + [f[0]]): nb[a].append(b); nb[b].append(a)
    for _ in range(it):
        new = Wt.copy()
        for i, ns in enumerate(nb):
            if ns: new[i] = 0.5 * Wt[i] + 0.5 * Wt[ns].mean(0)
        Wt = new
    return Wt / np.maximum(Wt.sum(1, keepdims=True), 1e-6)


MATS = {}


def make_mat(name, estr=0.0, metal=0.0, rough=0.6):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; bs = nt.nodes["Principled BSDF"]
    a1 = nt.nodes.new("ShaderNodeAttribute"); a1.attribute_name = "c_base"
    a2 = nt.nodes.new("ShaderNodeAttribute"); a2.attribute_name = "c_emit"
    nt.links.new(a1.outputs["Color"], bs.inputs["Base Color"])
    nt.links.new(a2.outputs["Color"], bs.inputs["Emission Color"])
    bs.inputs["Emission Strength"].default_value = estr
    bs.inputs["Metallic"].default_value = metal; bs.inputs["Roughness"].default_value = rough
    MATS[name] = m
    return m


make_mat("solennar_obsidiana", 4.0, 0.0, 0.15)
make_mat("solennar_manto", 4.0, 0.0, 0.85)
make_mat("solennar_mascara", 4.0, 0.0, 0.3)
make_mat("solennar_cristal", 5.0, 0.0, 0.1)
make_mat("solennar_ouro", 0.0, 0.9, 0.45)
body.data.materials.append(MATS["solennar_obsidiana"])


def build(name, V, F, Wt, C, Em, mat, solid=0.0, sub=0):
    V = np.asarray(V, np.float64)
    mm = bpy.data.meshes.new(name)
    mm.from_pydata([tuple(v) for v in V], [], [tuple(int(i) for i in f) for f in F])
    mm.update(calc_edges=True)
    mm.materials.append(MATS[mat])
    for p in mm.polygons: p.use_smooth = True
    for nm, arr in (("c_base", C), ("c_emit", Em)):
        arr = np.broadcast_to(np.asarray(arr, np.float32), (len(V), 3))
        at = mm.color_attributes.new(nm, "FLOAT_COLOR", "POINT")
        at.data.foreach_set("color", np.concatenate([np.clip(arr, 0, 2), np.ones((len(V), 1), np.float32)], 1).ravel())
    ob = bpy.data.objects.new(name, mm); bpy.context.scene.collection.objects.link(ob)
    Wt = np.asarray(Wt, np.float32)
    if Wt.ndim == 0: Wt = np.full(len(V), float(Wt), np.float32)
    if Wt.ndim == 1:
        ww = np.zeros((len(V), NB), np.float32); ww[np.arange(len(V)), Wt.astype(int)] = 1; Wt = ww
    for j, b in enumerate(BONES):
        idx = np.nonzero(Wt[:, j] > 0.002)[0]
        if len(idx) == 0: continue
        vg = ob.vertex_groups.new(name=b)
        for i in idx: vg.add([int(i)], float(Wt[i, j]), "REPLACE")
    bpy.context.view_layer.objects.active = ob
    if sub:
        s = ob.modifiers.new("S", "SUBSURF"); s.levels = sub; s.render_levels = sub
        bpy.ops.object.modifier_apply(modifier="S")
    if solid > 0:
        sm = ob.modifiers.new("Sol", "SOLIDIFY"); sm.thickness = solid; sm.offset = -1; sm.use_rim = True
        bpy.ops.object.modifier_apply(modifier="Sol")
    md = ob.modifiers.new("Armature", "ARMATURE"); md.object = arm
    ob.parent = arm
    print("BUILD", name, len(ob.data.vertices), "verts", len(ob.data.polygons), "faces")
    return ob


def vco(ob):
    k = len(ob.data.vertices); A = np.zeros(k * 3); ob.data.vertices.foreach_get("co", A)
    Nn = np.zeros(k * 3); ob.data.vertices.foreach_get("normal", Nn)
    return A.reshape(-1, 3), Nn.reshape(-1, 3)


def set_cols(ob, C, Em):
    k = len(ob.data.vertices)
    for nm, arr in (("c_base", C), ("c_emit", Em)):
        if nm in ob.data.color_attributes: ob.data.color_attributes.remove(ob.data.color_attributes[nm])
        at = ob.data.color_attributes.new(nm, "FLOAT_COLOR", "POINT")
        arr = np.broadcast_to(np.asarray(arr, np.float32), (k, 3))
        at.data.foreach_set("color", np.concatenate([np.clip(arr, 0, 2), np.ones((k, 1), np.float32)], 1).ravel())


# ================================================================== 1. MÁSCARA LISA
NU, NV = 44, 60
fy0 = float(hv[:, 1].min())             # ponta da frente da cabeça (olha para -Y)
mz0, mz1 = HCZ - 0.135, HCZ + 0.115      # queixo em ponta .. testa alta
MV = np.zeros((NV, NU, 3)); OK = np.zeros((NV, NU), bool)
for i in range(NV):
    t = i / (NV - 1); z = mz0 + (mz1 - mz0) * t
    # meia-largura: oval alongado, queixo em ponta, topo arredondado
    hw = 0.074 * math.sin(math.pi * min(1.0, 0.04 + t * 0.98)) ** 0.62 * (0.55 + 0.45 * SS(0.0, 0.35, t))
    hw = max(hw, 0.004)
    for j in range(NU):
        x = -hw + 2 * hw * j / (NU - 1)
        h = TREE.ray_cast(Vector((x, fy0 - 0.4, z)), Vector((0, 1, 0)), 0.8)
        if h[0] is not None:
            MV[i, j] = (x, h[0].y, z); OK[i, j] = True
        else:
            MV[i, j] = (x, fy0 + 0.05, z)
# alisa a casca (sem nariz/boca: superfície de ovo) e afasta 6 mm do rosto
Y = MV[..., 1].copy()
for _ in range(80):
    Yp = np.pad(Y, 1, mode="edge")
    Ys = (Yp[:-2, 1:-1] + Yp[2:, 1:-1] + Yp[1:-1, :-2] + Yp[1:-1, 2:]) / 4
    Y = Y + 0.7 * (Ys - Y)
    Y = np.minimum(Y, MV[..., 1] - 0.004)
MV[..., 1] = Y - 0.006
# leve quina vertical no meio (plano do nariz apagado vira uma aresta muito suave) — lê melhor em pixel
xs_ = MV[..., 0]
MV[..., 1] -= 0.004 * np.exp(-(xs_ / 0.02) ** 2)
mV = MV.reshape(-1, 3)
mF = grid_faces(NV, NU, wrap=False)
# rachadura fina: linha diagonal quebrada da testa até a bochecha (lado da câmera, x<0)
u = (mV[:, 0]); z = mV[:, 2]
cline = -0.010 - 0.30 * (z - HCZ) + 0.006 * np.sin((z - HCZ) * 160)
crk = (1 - SS(0.0012, 0.0032, np.abs(u - cline))) * SS(HCZ - 0.07, HCZ - 0.04, z) * SS(mz1 - 0.01, mz1 - 0.04, z)
pn = fbm(mV, 30.0, 3, 5)
mC = np.array([0.30, 0.28, 0.37])[None] * (0.88 + 0.2 * pn)[:, None]
mC = mC * (1 - 0.85 * crk)[:, None]
mE = np.array([0.6, 0.25, 1.0])[None] * crk[:, None]
mask = build("Mascara", mV, mF, BI["head"], mC, mE, "solennar_mascara", solid=0.004)

# ================================================================== 2. COROA QUEBRADA (estilhaços flutuando)
CZ0 = TOPZ - 0.035                    # plano do anel (passa um pouco abaixo do topo da cabeça)
CRAD = 0.118
cV, cF, cC, cE = [], [], [], []


def shard(base, axis, length, rad, nside, seed, bend=0.0, tip2=0.25):
    """bipirâmide irregular alongada: base -> ponta ao longo de axis; ponta de baixo curta (quebrada)."""
    rs = np.random.default_rng(seed)
    axis = axis / np.linalg.norm(axis)
    ref = np.array([0, 0, 1.0]) if abs(axis[2]) < 0.9 else np.array([1.0, 0, 0])
    e1 = np.cross(axis, ref); e1 /= np.linalg.norm(e1); e2 = np.cross(axis, e1)
    rings = [(-length * tip2, 0.0), (0.0, 1.0), (length * 0.45, 0.82), (length, 0.0)]
    angs = np.sort(rs.uniform(0, 2 * np.pi, nside)) if nside > 3 else np.linspace(0, 2 * np.pi, nside, endpoint=False)
    radj = rs.uniform(0.6, 1.25, nside)
    V = []; off = len(cV)
    for k, (t, rf) in enumerate(rings):
        c = base + axis * t + e1 * bend * (t / length) ** 2
        if rf == 0.0:
            V.append(c + e1 * rs.uniform(-0.15, 0.15) * rad); continue
        for a, rj in zip(angs, radj):
            V.append(c + (e1 * math.cos(a) + e2 * math.sin(a)) * rad * rf * rj)
    V = np.array(V)
    F = []
    # índices: 0 = ponta de baixo, 1..ns = anel 1, ns+1..2ns = anel 2, 2ns+1 = ponta
    ns = nside; t0, r1, r2, tp = 0, 1, 1 + ns, 1 + 2 * ns
    for a in range(ns):
        b = (a + 1) % ns
        F.append((t0 + off, r1 + b + off, r1 + a + off))
        F.append((r1 + a + off, r1 + b + off, r2 + b + off, r2 + a + off))
        F.append((r2 + a + off, r2 + b + off, tp + off))
    # cor: miolo aceso mais forte perto do eixo e da base; bordas de cristal violeta escuro
    rel = V - base
    ax_t = rel @ axis
    rr = np.linalg.norm(rel - np.outer(ax_t, axis), axis=1) / max(rad, 1e-6)
    hot = np.clip(1.0 - 0.55 * rr - 0.35 * np.clip(ax_t / length, 0, 1), 0, 1)
    col = np.array([0.20, 0.06, 0.42])[None] * (0.6 + 0.5 * rs.uniform(0, 1, (len(V), 1)))
    em = np.array([0.55, 0.20, 1.0])[None] * (0.25 + 0.9 * hot)[:, None]
    cV.extend(V.tolist()); cF.extend(F); cC.extend(col.tolist()); cE.extend(em.tolist())


NSH = 11
angles = []
for k in range(NSH):
    a = math.pi - 2.55 + 5.1 * k / (NSH - 1)   # em volta pelas costas (0 = frente): vão de ~68° na frente
    angles.append(a)
for k, a in enumerate(angles):
    rs = np.random.default_rng(100 + k)
    a2 = a + rs.uniform(-0.06, 0.06)
    d = np.array([math.sin(a2), -math.cos(a2), 0.0])      # a = 0 -> frente (-Y)
    back = 0.5 - 0.5 * math.cos(a2)                         # 0 frente .. 1 costas
    base = np.array([0.0, HCY, CZ0]) + d * (CRAD + rs.uniform(-0.008, 0.012)) + np.array([0, 0, 0.018 + 0.03 * back])
    tilt = 0.30 + 0.15 * rs.uniform()
    axis = np.array([0, 0, 1.0]) + d * tilt + np.array([rs.uniform(-0.1, 0.1), rs.uniform(-0.1, 0.1), 0])
    edge = k in (0, NSH - 1)                                # ladeando o vão: tocos partidos (curtos, tortos)
    length = (0.055 if edge else 0.085 + 0.085 * math.sin(math.pi * k / (NSH - 1)) + rs.uniform(-0.015, 0.025))
    rad = 0.013 + 0.007 * rs.uniform() + (0.004 if edge else 0)
    shard(base, axis, length, rad, int(rs.integers(5, 8)), 200 + k, bend=rs.uniform(-0.012, 0.012),
          tip2=0.35 if not edge else 0.15)
    if edge:   # toco partido: ponta cortada de viés -> uma lasca solta ao lado
        shard(base + axis / np.linalg.norm(axis) * 0.085 + d * 0.012, axis + d * 0.8, 0.028, 0.007, 4, 300 + k)
# lascas miúdas soltas acima do vão e atrás
for k in range(7):
    rs = np.random.default_rng(400 + k)
    a = rs.uniform(-2.9, 2.9)
    if abs(a) < 0.6: a += 0.8 * np.sign(a + 1e-3)
    d = np.array([math.sin(a), -math.cos(a), 0.0])
    base = np.array([0.0, HCY, CZ0 + 0.10 + rs.uniform(0, 0.06)]) + d * (CRAD * rs.uniform(0.7, 1.15))
    shard(base, np.array([rs.uniform(-1, 1), rs.uniform(-1, 1), 1.0]), rs.uniform(0.018, 0.03), 0.0055, 4, 500 + k)
crown = build("Coroa", cV, cF, BI["coroa"], cC, cE, "solennar_cristal")
for p in crown.data.polygons: p.use_smooth = False

# ================================================================== 3. MANTO DE FUMAÇA PETRIFICADA
torso_bones = {BI[b] for b in ("pelvis", "spine_01", "spine_02", "spine_03", "thigh_l", "thigh_r", "calf_l", "calf_r",
                               "clavicle_l", "clavicle_r", "neck_01")}
bm2 = bmesh.new(); bm2.from_mesh(me); bm2.verts.ensure_lookup_table()
dele = [f for f in bm2.faces if DOM[f.verts[0].index] not in torso_bones]
bmesh.ops.delete(bm2, geom=dele, context="FACES")
TREE_T = BVHTree.FromBMesh(bm2)
_AY = {}


def axis_y(z):
    k = round(z, 3)
    if k in _AY: return _AY[k]
    m = (np.abs(P[:, 2] - k) < 0.02) & np.isin(DOM, list(torso_bones)) & (np.abs(P[:, 0]) < 0.10)
    _AY[k] = float(np.median(P[m, 1])) if m.any() else 0.0
    return _AY[k]


def ray_r(tree, t, z, cy, rmax=0.8):
    d = Vector((math.sin(t), -math.cos(t), 0))
    o = Vector((0, cy, z)) + d * rmax
    h = tree.ray_cast(o, -d, rmax)
    if h[0] is None: return None
    return (h[0] - Vector((0, cy, z))).length


TH = np.linspace(math.pi - 1.18, math.pi + 1.18, 118)
ZT = np.arange(SH + 0.045, 0.20, -0.011)
NRr, NCc = len(ZT), len(TH)
R = np.zeros((NRr, NCc)); CY = np.array([axis_y(z) for z in ZT])
for r, z in enumerate(ZT):
    tree = TREE if z > SH - 0.06 else TREE_T            # no alto, passa POR CIMA dos ombros
    for c, t in enumerate(TH):
        rr = ray_r(tree, t, z, CY[r]); R[r, c] = rr if rr else 0.0
for _ in range(8):
    R = 0.5 * R + 0.25 * (np.roll(R, 1, 1) + np.roll(R, -1, 1)); R[:, 0] = R[:, 1]; R[:, -1] = R[:, -2]
# abaixo das omoplatas o manto cai: o raio nunca diminui (não entra na cintura) e abre devagar
for r in range(1, NRr):
    if ZT[r] < SH - 0.12:
        R[r] = np.maximum(R[r], R[r - 1] + 0.011 * 0.035)
for r in range(1, NRr):                                    # o eixo não volta para a frente na barriga
    if ZT[r] < SH - 0.12: CY[r] = max(CY[r], CY[r - 1])
SS_ = np.linspace(0, 1, NCc)
TT, ZZ = np.meshgrid(TH, ZT)
# dobras grandes (cai em gomos) + volutas de fumaça endurecida
fold_amp = 0.020 * SS(SH - 0.10, 0.35, ZZ) + 0.004
ph = rng.uniform(0, 6.28, 3)
folds = fold_amp * (np.sin(9 * TT + ph[0] + 2.2 * np.sin(2 * TT + ZZ * 3 + ph[1])) * 0.75 + 0.25 * np.sin(23 * TT + ph[2]))
off = 0.028 + 0.015 * SS(SH, HIP, ZZ) + 0.030 * SS(HIP, 0.25, ZZ) ** 1.3
RR = R + off + folds
# barra: tiras de alturas próprias que afinam e se enrolam como fiapos de fumaça
HEM = 0.47 + 0.05 * np.sin(3 * TH + 0.5) + 0.03 * np.sin(8 * TH + 1.3)
strip = np.arange(NCc) // 4
send = HEM - 0.06 - 0.20 * hash1(strip, 21) ** 1.5
gapc = (np.arange(NCc) % 4 == 3) & (hash1(strip, 23) > 0.2)
gapz = HEM + 0.02 + 0.16 * hash1(strip, 24)
send = np.maximum(send, 0.22)
V = np.zeros((NRr, NCc, 3))
for r, z in enumerate(ZT):
    for c, t in enumerate(TH):
        V[r, c] = (math.sin(t) * RR[r, c], CY[r] - math.cos(t) * RR[r, c], z)
Vf = V.reshape(-1, 3).copy()
for c in range(NCc):
    sc_ = strip[c]; cc = [k for k in range(NCc) if strip[k] == sc_ and not gapc[k]]
    if not cc: continue
    cen = float(np.mean([TH[k] for k in cc])); top = gapz[c]; bot = send[c]
    side = 1.0 if hash1(np.array([sc_]), 29)[0] > 0.5 else -1.0
    for r, z in enumerate(ZT):
        if z < top:
            k = float(SS(top, bot, z))
            i = r * NCc + c
            # afina para o centro da tira
            tt = TH[c] + (cen - TH[c]) * (0.55 * k)
            rr = math.hypot(Vf[i, 0], Vf[i, 1] - CY[r])
            # enrola: a ponta sai para fora, sobe e gira para o lado (fiapo de fumaça endurecido)
            curl = k ** 2.2
            rr += 0.035 * curl
            tt += side * 0.14 * curl
            Vf[i, 0] = math.sin(tt) * rr; Vf[i, 1] = CY[r] - math.cos(tt) * rr
            Vf[i, 2] += 0.03 * curl


def keep(r, c):
    z_lo = ZT[r + 1]
    if gapc[c] and z_lo < gapz[c]: return False
    return z_lo >= send[c] - 0.004


F = grid_faces(NRr, NCc, wrap=False, keep=keep)
used = sorted({i for f in F for i in f}); loc = {g: k for k, g in enumerate(used)}
F = [[loc[i] for i in f] for f in F]; Vc = Vf[used]
th_c = TH[np.array(used) % NCc]; z_c = ZZ.ravel()[used]
# superfície de fumaça petrificada: volutas (cristas e sulcos) que sobem e se torcem
Q = np.stack([th_c * 0.25, Vc[:, 2], np.zeros(len(Vc))], 1)
warp = np.stack([fbm(Q, 3.0, 3, 31), fbm(Q, 3.0, 3, 32), np.zeros(len(Q))], 1) - 0.5
Q2 = Q + warp * np.array([0.25, 0.35, 0.0])
sm = fbm(Q2 * np.array([1.0, 0.35, 1.0]), 9.0, 4, 33)
ridge = 1 - np.abs(sm - 0.5) * 2                     # 1 nas cristas
swirl = np.sin((Q2[:, 0] * 40 + Q2[:, 1] * 12) + 6 * fbm(Q2, 4.0, 2, 34))
dsm = 0.010 * SS(0.55, 0.95, ridge) - 0.006 * SS(0.35, 0.0, ridge) + 0.0025 * swirl
radial = np.stack([np.sin(th_c), -np.cos(th_c), np.zeros(len(Vc))], 1)
Vc = Vc + radial * dsm[:, None]
# pesos: no alto segue o tronco (sem braços); embaixo, bacia + coxa do lado (fraco)
allow = np.zeros(NB, np.float32)
for b in ("pelvis", "spine_01", "spine_02", "spine_03", "clavicle_l", "clavicle_r", "neck_01"): allow[BI[b]] = 1
Wn = nearest_w(Vc, 6, allow)
Wc = np.zeros_like(Wn)
for i, (p, t) in enumerate(zip(Vc, th_c)):
    z = p[2]
    k = float(SS(HIP + 0.10, HIP - 0.30, z))
    lw = np.zeros(NB, np.float32)
    sd = "l" if math.sin(t) > 0 else "r"
    side_k = abs(math.sin(t)) ** 0.7
    lw[BI["thigh_" + sd]] = 0.30 * side_k; lw[BI["pelvis"]] = 1 - 0.30 * side_k
    up = float(SS(SH - 0.02, SH - 0.20, z))
    sp = np.zeros(NB, np.float32); sp[BI["spine_03"]] = 1.0
    top = Wn[i] * up + sp * (1 - up)            # a beirada de cima fica presa no tronco alto
    Wc[i] = top * (1 - k) + lw * k
Wc = smooth_w(Wc, F, 4)
# cores: ardósia azulada escura; cristas de fumaça mais claras, sulcos quase pretos; barra mais escura
base = np.array([0.020, 0.022, 0.034])
Cm = base[None] * (0.55 + 0.9 * SS(0.35, 1.0, ridge))[:, None] * (0.85 + 0.3 * fbm(Vc, 20.0, 2, 41))[:, None]
Cm += np.array([0.020, 0.021, 0.030])[None] * SS(0.85, 1.0, ridge)[:, None]
hemt = SS(0.60, 0.25, Vc[:, 2])
Cm *= (1 - 0.35 * hemt)[:, None]
# pouquíssimas veias violeta (o manto também está rachado por dentro)
vein = (1 - SS(0.004, 0.012, np.abs(fbm(Vc * np.array([1, 1, 0.4]), 5.0, 3, 47) - 0.5))) * SS(0.62, 0.75, fbm(Vc, 2.0, 2, 48))
Em = np.array([0.55, 0.20, 1.0])[None] * (vein * 0.9)[:, None]
Cm = np.where(vein[:, None] > 0.3, np.array([0.12, 0.04, 0.25])[None], Cm)
manto = build("Manto", Vc, F, Wc, Cm, Em, "solennar_manto", solid=0.010)

# ================================================================== 4. GOLA: línguas de fumaça petrificada
gV, gF, gC, gW = [], [], [], []
NPL = 9
zb = NECK - 0.02
cyn = axis_y(NECK)
for k in range(NPL):
    rs = np.random.default_rng(700 + k)
    a = math.pi + (-1.25 + 2.5 * k / (NPL - 1)) + rs.uniform(-0.05, 0.05)
    d = np.array([math.sin(a), -math.cos(a), 0.0]); tg = np.array([math.cos(a), math.sin(a), 0.0])
    backness = 0.5 - 0.5 * math.cos(a)
    h = 0.08 + 0.11 * backness ** 1.5 + rs.uniform(-0.015, 0.02)
    r0 = 0.15 + 0.02 * (1 - backness)
    wid = 0.050 + 0.015 * backness
    twist = rs.uniform(-1, 1)
    NS, NA = 16, 10
    off = len(gV)
    for i in range(NS):
        s = i / (NS - 1)
        c = np.array([0, cyn, zb]) + d * (r0 + 0.035 * s + 0.07 * s ** 2.4) + np.array([0, 0, h * s]) \
            + tg * twist * 0.04 * s ** 2
        w = wid * (1 - s) ** 0.75 + 0.003
        th_ = 0.012 * (1 - s) + 0.003
        rot = twist * 1.6 * s
        ax1 = tg * math.cos(rot) + d * math.sin(rot); ax2 = -tg * math.sin(rot) + d * math.cos(rot)
        for j in range(NA):
            phi = 2 * math.pi * j / NA
            gV.append(c + ax1 * math.cos(phi) * w + ax2 * math.sin(phi) * th_)
    for i in range(NS - 1):
        for j in range(NA):
            j2 = (j + 1) % NA
            gF.append((off + i * NA + j, off + i * NA + j2, off + (i + 1) * NA + j2, off + (i + 1) * NA + j))
    gF.append(tuple(off + (NS - 1) * NA + j for j in range(NA))[::-1])
gV = np.array(gV)
qq = np.stack([np.arctan2(gV[:, 0], gV[:, 1] - cyn) * 0.3, gV[:, 2], np.zeros(len(gV))], 1)
rid = 1 - np.abs(fbm(qq * np.array([1, 0.5, 1]), 14.0, 3, 61) - 0.5) * 2
gC = np.array([0.020, 0.022, 0.034])[None] * (0.6 + 0.9 * SS(0.4, 1.0, rid))[:, None]
gola = build("Gola", gV, gF, BI["spine_03"], gC, np.zeros(3), "solennar_manto", sub=1)

# ================================================================== 5. FIO DE OURO VELHO (um só)
# corre pela beirada de cima do manto (de um ombro ao outro) e desce pela borda do lado da câmera (x<0)
path = []
for c in range(NCc):                          # beirada de cima (linha 1 do grid original, por cima da costura)
    i = 1 * NCc + c
    p = Vf[i].copy(); t = TH[c]
    p[:2] += np.array([math.sin(t), -math.cos(t)]) * 0.012
    path.append(p)
cside = NCc - 1 if math.sin(TH[-1]) < 0 else 0
for r in range(2, NRr):
    if ZT[r] < send[cside] + 0.02: break
    i = r * NCc + cside
    t = TH[cside]; p = Vf[i].copy()
    p[:2] += np.array([math.sin(t), -math.cos(t)]) * 0.012
    p[:2] += np.array([math.cos(t), math.sin(t)]) * (-0.006 if cside == NCc - 1 else 0.006)
    path.append(p)
path = np.array(path)
# suaviza o caminho
for _ in range(6):
    path[1:-1] = 0.5 * path[1:-1] + 0.25 * (path[:-2] + path[2:])
tV, tF = [], []
NA = 6; RT = 0.0065
for i, p in enumerate(path):
    tgt = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]; tgt /= np.linalg.norm(tgt) + 1e-9
    ref = np.array([0, 0, 1.0]) if abs(tgt[2]) < 0.9 else np.array([1.0, 0, 0])
    e1 = np.cross(tgt, ref); e1 /= np.linalg.norm(e1); e2 = np.cross(tgt, e1)
    tw = 0.0015 * math.sin(i * 1.7)          # fio torcido
    for j in range(NA):
        phi = 2 * math.pi * j / NA + i * 0.9
        tV.append(p + (e1 * math.cos(phi) + e2 * math.sin(phi)) * (RT + tw))
for i in range(len(path) - 1):
    for j in range(NA):
        j2 = (j + 1) % NA
        tF.append((i * NA + j, i * NA + j2, (i + 1) * NA + j2, (i + 1) * NA + j))
tV = np.array(tV)
# pesos do fio = pesos do manto mais próximos
KM = KDTree(len(Vc))
for i, p in enumerate(Vc): KM.insert(p, i)
KM.balance()
tW = np.array([Wc[KM.find(Vector(p))[1]] for p in tV])
gold = np.array([0.30, 0.19, 0.06])
tCol = gold[None] * (0.6 + 0.6 * fbm(tV, 60.0, 2, 71))[:, None]
fio = build("Fio", tV, tF, tW, tCol, np.zeros(3), "solennar_ouro")

for ob in bpy.data.objects:
    if ob.type == "MESH" and ob.name != "Coroa":
        for p in ob.data.polygons: p.use_smooth = True
bmb.free(); bm2.free()
bpy.ops.wm.save_as_mainfile(filepath=OUT + "s_geo.blend")
print("OK", {o.name: len(o.data.vertices) for o in bpy.data.objects if o.type == "MESH"})
