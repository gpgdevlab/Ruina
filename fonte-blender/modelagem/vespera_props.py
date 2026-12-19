"""Vespera: carapaça em camadas (cascas derivadas da malha do corpo), saiote de pétalas de quitina, esporões,
penugem prateada (colo e punhos), antenas plumosas e ASAS de mariposa (malha em leque com textura pintada e ossos
de abertura: wing_root_* + wing_rib0..3_*). Lê out/vespera/v_body.blend, grava out/vespera/v_geo.blend.
Materiais: vespera_quitina (corpo/cascas/pétalas/esporões: atributos c_base/c_emit), vespera_penugem (atributo),
vespera_asa (textura out/vespera/tex/asa.png)."""
import sys, bpy, bmesh, math, os
sys.path.insert(0, "/home/ruina/work/scripts")
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree
from morrowen_noise import fbm, smoothstep, hash1
from PIL import Image, ImageDraw, ImageFilter
OUT = "/home/ruina/work/out/vespera/"
os.makedirs(OUT + "tex", exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=OUT + "v_body.blend")
arm = bpy.data.objects["Vespera"]; body = bpy.data.objects["Body"]
BN = arm.data.bones
BONES = [b.name for b in BN]
sc = bpy.context.scene
rng = np.random.default_rng(7)

def bh(n): return np.array(BN[n].head_local)
def bt(n): return np.array(BN[n].tail_local)

nB = len(body.data.vertices)
PB = np.zeros(nB * 3); body.data.vertices.foreach_get("co", PB); PB = PB.reshape(-1, 3)
NB = np.zeros(nB * 3); body.data.vertices.foreach_get("normal", NB); NB = NB.reshape(-1, 3)
gi = {vg.index: BONES.index(vg.name) for vg in body.vertex_groups if vg.name in BONES}
WB = np.zeros((nB, len(BONES)), np.float32)
for v in body.data.vertices:
    for g in v.groups:
        j = gi.get(g.group)
        if j is not None: WB[v.index, j] = g.weight
WB /= np.maximum(WB.sum(1, keepdims=True), 1e-6)
kd = KDTree(nB)
for i, p in enumerate(PB): kd.insert(p, i)
kd.balance()
bm_b = bmesh.new(); bm_b.from_mesh(body.data); bvh = BVHTree.FromBMesh(bm_b)
J = {n: i for i, n in enumerate(BONES)}


def nearest_w(P):
    idx = np.array([kd.find(Vector(p))[1] for p in P])
    return WB[idx], idx


def set_weights(ob, W):
    for n in BONES: ob.vertex_groups.new(name=n)
    for j, n in enumerate(BONES):
        col = W[:, j]; nz = np.where(col > 0.01)[0]
        if len(nz) == 0: continue
        vg = ob.vertex_groups[n]
        for w in np.unique(np.round(col[nz], 2)):
            ids = nz[np.round(col[nz], 2) == w]
            vg.add(ids.tolist(), float(w), "REPLACE")
    mod = ob.modifiers.new("Armature", "ARMATURE"); mod.object = arm
    ob.parent = arm


def set_colors(ob, col, emit=None):
    n = len(ob.data.vertices)
    for nm, arr in (("c_base", col), ("c_emit", emit if emit is not None else np.zeros((n, 3)))):
        at = ob.data.color_attributes.new(nm, "FLOAT_COLOR", "POINT")
        at.data.foreach_set("color", np.concatenate([arr, np.ones((n, 1))], 1).astype(np.float32).ravel())


def mesh_obj(name, V, F):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], F); me.update()
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    for p in me.polygons: p.use_smooth = True
    return ob


def apply_mod(ob, mod):
    bpy.context.view_layer.objects.active = ob
    for o in sc.objects: o.select_set(False)
    ob.select_set(True)
    ob.modifiers.move(len(ob.modifiers) - 1, 0)
    bpy.ops.object.modifier_apply(modifier=mod.name)


def solidify(ob, th, off=1.0):
    m = ob.modifiers.new("Sol", "SOLIDIFY"); m.thickness = th; m.offset = off; m.use_rim = True; m.use_even_offset = False
    apply_mod(ob, m)


def coords(ob):
    n = len(ob.data.vertices); P = np.zeros(n * 3); ob.data.vertices.foreach_get("co", P)
    N = np.zeros(n * 3); ob.data.vertices.foreach_get("normal", N)
    return P.reshape(-1, 3), N.reshape(-1, 3)


SILV = np.array([0.52, 0.55, 0.68])
def chitin_col(P, d, hue=0.0, rim=0.012, line=0.024, seed=1):
    """cor de casca: índigo com borda prateada, linha gravada paralela à borda e veios finos."""
    v1 = fbm(P, 5.0, 3, seed); v2 = fbm(P, 40.0, 2, seed + 1)
    deep = np.array([0.016, 0.014, 0.062]); mid = np.array([0.034, 0.032, 0.135]) + np.array([0.01, -0.004, 0.0]) * hue
    c = deep + (mid - deep) * np.clip(0.3 + 0.8 * (v1 - 0.5) + 0.5 * smoothstep(0.0, 0.05, d), 0, 1)[:, None]
    c = c * (0.88 + 0.24 * v2[:, None])
    vein = np.abs(np.sin((fbm(P, 9.0, 3, seed + 3) * 9.0) * np.pi)) < 0.06
    c = c * (1 - 0.35 * vein)[:, None]
    s_rim = 1 - smoothstep(rim * 0.7, rim, d)
    s_line = np.exp(-((d - line) / 0.0028) ** 2) * 0.0
    s = np.clip(s_rim + s_line, 0, 1)
    c = c + (SILV * (0.9 + 0.2 * v2[:, None]) - c) * s[:, None]
    return np.clip(c, 0, 1)


def boundary_dist(ob):
    me = ob.data; n = len(me.vertices)
    bm = bmesh.new(); bm.from_mesh(me)
    bnd = [v.index for v in bm.verts if v.is_boundary]; bm.free()
    P, _ = coords(ob)
    if not bnd: return np.full(n, 1.0)
    k = KDTree(len(bnd))
    for i in bnd: k.insert(P[i], i)
    k.balance()
    return np.array([k.find(Vector(p))[2] for p in P])


# ============================================================ CASCAS derivadas do corpo
def shell(name, f, off, th=0.004, hue=0.0, seed=1, rim=0.010, line=0.024):
    """f: campo (0..1) por vértice do corpo; mantém f>0.5, desloca pela normal com bordas afinando."""
    keep = f > 0.5
    ob = body.copy(); ob.data = body.data.copy(); ob.name = name; sc.collection.objects.link(ob)
    for a in list(ob.data.color_attributes): ob.data.color_attributes.remove(a)
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.where(~keep)[0]], context="VERTS")
    # tira ilhas pequenas
    bm.to_mesh(ob.data); bm.free()
    d = boundary_dist(ob)
    P, N = coords(ob)
    prof = off * (0.35 + 0.65 * smoothstep(0.0, 0.03, d))
    ob.data.vertices.foreach_set("co", (P + N * prof[:, None]).ravel()); ob.data.update()
    set_colors(ob, chitin_col(P, d, hue, rim, line, seed))
    solidify(ob, th, 1.0)
    print("SHELL", name, len(ob.data.vertices))
    return ob


def bone_local(n, P):
    H = bh(n); a = bt(n) - H; Ln = np.linalg.norm(a); a = a / Ln
    d = P - H; t = (d @ a) / Ln; r = d - np.outer(d @ a, a)
    rn = r / np.maximum(np.linalg.norm(r, axis=1, keepdims=True), 1e-6)
    return t, rn, np.linalg.norm(r, axis=1)

noise = lambda s, fr=14.0: (fbm(PB, fr, 3, s) - 0.5)
W = WB
# --- placa do peito (plastrão em escudo, ponta no esterno) ---
zc0 = bh("spine_03")[2]; zn = bh("neck_01")[2]
yc = bh("spine_03")[1]
zz = (PB[:, 2] - (zc0 - 0.05)) / (zn - (zc0 - 0.05))
hw = 0.04 + 0.12 * smoothstep(0.0, 0.75, zz)
front = smoothstep(0.0, 0.25, -NB[:, 1]) * (PB[:, 1] < yc + 0.02)
f_chest = (np.abs(PB[:, 0]) < hw + 0.012 * np.sin(PB[:, 2] * 90)) * (zz > 0.0) * (zz < 0.93) * front
f_chest = f_chest * (W[:, J["upperarm_l"]] + W[:, J["upperarm_r"]] < 0.15)
f_chest = f_chest + 0.15 * noise(3)
sh_chest = shell("C_peito", f_chest, 0.010, hue=0.5, seed=11, line=0.022)

# --- ombreiras em duas lâminas ---
for s, sx in (("l", 1), ("r", -1)):
    S0 = bh("upperarm_" + s) + np.array([0.012 * sx, 0.0, 0.035])
    dd = np.linalg.norm(PB - S0, axis=1)
    up = smoothstep(-0.25, 0.2, NB[:, 2] + NB[:, 0] * sx * 0.6)
    ang = np.arctan2(PB[:, 1] - S0[1], (PB[:, 0] - S0[0]) * sx)
    for k, (R, off) in enumerate(((0.115, 0.012), (0.082, 0.022))):
        sca = 0.010 * np.sin(ang * 7 + k)
        f = (dd < R + sca) * up * (PB[:, 2] > S0[2] - 0.075 + 0.03 * k) + 0.12 * noise(20 + k)
        f = f * (W[:, J["neck_01"]] + W[:, J["head"]] < 0.2)
        shell("C_ombro%d_%s" % (k, s), f, off, hue=0.3 * k, seed=30 + k, rim=0.008, line=0.020)
    # braçadeira do antebraço, ponta sobre o dorso da mão
    t, rn, _ = bone_local("lowerarm_" + s, PB)
    outer = rn @ np.array([sx * 0.7, 0.0, 0.7])
    tip = 0.95 + 0.12 * smoothstep(0.2, 0.9, outer)
    f = (t > 0.28 + 0.04 * np.sin(np.arctan2(rn[:, 1], rn[:, 2]) * 5)) * (t < tip) * (outer > -0.55) * (W[:, J["lowerarm_" + s]] + W[:, J["hand_" + s]] > 0.5)
    shell("C_braco_" + s, f + 0.1 * noise(40), 0.009, hue=0.2, seed=41, rim=0.008, line=0.018)
    # coxa: placa frontal/externa
    t, rn, _ = bone_local("thigh_" + s, PB)
    fo = rn @ np.array([sx * 0.55, -0.85, 0.0])
    f = (t > 0.32 + 0.05 * fo) * (t < 0.93) * (fo > -0.15) * (W[:, J["thigh_" + s]] > 0.4)
    shell("C_coxa_" + s, f + 0.12 * noise(50), 0.010, hue=0.4, seed=51)
    # joelheira + caneleira (ponta no joelho)
    t, rn, _ = bone_local("calf_" + s, PB)
    fo = rn @ np.array([sx * 0.25, -0.97, 0.0])
    f = (t > -0.10 - 0.06 * smoothstep(0.5, 1.0, fo)) * (t < 0.88) * (fo > 0.05 + 0.25 * smoothstep(0.6, 0.9, t)) * (W[:, J["calf_" + s]] + W[:, J["thigh_" + s]] > 0.5)
    shell("C_canela_" + s, f + 0.1 * noise(60), 0.011, hue=0.1, seed=61)

# --- cinta segmentada na cintura ---
zw = bh("spine_01")[2] + 0.015
f = (np.abs(PB[:, 0]) < 0.22) * (np.abs(PB[:, 2] - zw - 0.008 * np.sin(np.arctan2(PB[:, 1], PB[:, 0]) * 6)) < 0.028) * (W[:, J["upperarm_l"]] + W[:, J["upperarm_r"]] + W[:, J["hand_l"]] + W[:, J["hand_r"]] + W[:, J["lowerarm_l"]] + W[:, J["lowerarm_r"]] < 0.1)
sh_belt = shell("C_cinta", f + 0.0 * noise(70), 0.012, hue=0.0, seed=71, rim=0.006, line=0.014)

# ============================================================ SAIOTE DE PÉTALAS
pc = bh("pelvis")
def surf_r(theta, z):
    d = Vector((-math.sin(theta), -math.cos(theta), 0.0))     # theta=0 -> frente (-Y)
    o = Vector((pc[0], pc[1], z)) + d * 0.26
    hit = bvh.ray_cast(o, -d, 0.26)
    if hit[0] is None: return 0.10
    return 0.26 - hit[3]
ztop = zw - 0.01; LP = 0.36
PV, PF, PU = [], [], []
nu, nv = 9, 18
for k in range(8):
    th0 = math.radians(22.5 + 45 * k)
    if abs(math.cos(th0)) < -1: continue
    lay = 0.006 * (k % 2) + (0.004 if math.cos(th0) > 0 else 0.0)
    base = len(PV)
    for iv in range(nv + 1):
        v = iv / nv; z = ztop - v * LP * (0.9 + 0.1 * abs(math.cos(th0)))
        w = 0.035 * (1 - v) + 0.062 * math.sin(math.pi * min(v * 1.05, 1.0)) ** 0.8 + 0.004
        if iv == nv: w = 0.002
        for iu in range(nu + 1):
            u = iu / nu * 2 - 1
            r0 = surf_r(th0, max(z, 0.45))
            th = th0 + u * w / max(r0, 0.08)
            r = surf_r(th, max(z, 0.45)) + 0.016 + lay + 0.07 * v ** 1.6 + 0.006 * (1 - u * u)
            PV.append((pc[0] - math.sin(th) * r, pc[1] - math.cos(th) * r, z + 0.012 * u * u * v))
            PU.append((u, v))
    for iv in range(nv):
        for iu in range(nu):
            a = base + iv * (nu + 1) + iu
            PF.append((a, a + 1, a + nu + 2, a + nu + 1))
petal = mesh_obj("Petalas", PV, PF)
PVa = np.array(PV); PUa = np.array(PU)
Wp, _ = nearest_w(PVa)
# perto da cinta, prende na bacia
top = smoothstep(0.35, 0.0, PUa[:, 1])
Wp = Wp * (1 - top[:, None]); Wp[:, J["pelvis"]] += top
Wp /= Wp.sum(1, keepdims=True)
dP = np.minimum(1 - np.abs(PUa[:, 0]), (1 - PUa[:, 1]) * 2) * 0.07
pcol = chitin_col(PVa, dP, 0.8, 0.007, 0.020, 81)
rib = np.exp(-(PUa[:, 0] / 0.08) ** 2) * smoothstep(0.05, 0.2, PUa[:, 1]) * (1 - smoothstep(0.85, 1.0, PUa[:, 1]))
pcol = pcol + (SILV * 0.8 - pcol) * (rib * 0.8)[:, None]
set_colors(petal, pcol)
set_weights(petal, Wp)
solidify(petal, 0.003, 0.0)

# ============================================================ ESPORÕES (antebraço e panturrilha)
SV, SF = [], []
def thorn(base, direc, bend, L, r0, sides=6, rings=6):
    b0 = len(SV)
    direc = Vector(direc).normalized(); bend = Vector(bend)
    up = direc.orthogonal().normalized(); side = direc.cross(up)
    for i in range(rings + 1):
        t = i / rings
        c = Vector(base) + direc * (L * t) + bend * (L * t * t)
        r = r0 * (1 - t) ** 1.2 + 0.0008
        for j in range(sides):
            a = 2 * math.pi * j / sides
            SV.append(tuple(c + (up * math.cos(a) + side * math.sin(a)) * r))
    for i in range(rings):
        for j in range(sides):
            a = b0 + i * sides + j; b = b0 + i * sides + (j + 1) % sides
            SF.append((a, b, b + sides, a + sides))
def surf_from_bone(n, t, outdir):
    H = Vector(bh(n)); T = Vector(bt(n)); c = H.lerp(T, t)
    o = c + Vector(outdir) * 0.3
    hit = bvh.ray_cast(o, -Vector(outdir), 0.3)
    return (hit[0] if hit[0] is not None else c), (T - H).normalized()
for s, sx in (("l", 1), ("r", -1)):
    for t, L in ((0.38, 0.065), (0.62, 0.045)):
        p, ax = surf_from_bone("lowerarm_" + s, t, (sx * 0.75, 0.25, 0.6))
        thorn(p - Vector((sx * 0.004, 0, 0)), Vector((sx * 0.7, 0.3, 0.55)) * 0.6 + ax * 0.4, ax * 0.5, L, 0.011)
    p, ax = surf_from_bone("calf_" + s, 0.32, (sx * 0.6, 0.8, 0.0))
    thorn(p, Vector((sx * 0.5, 0.85, 0.0)) * 0.7 + ax * 0.3, ax * 0.6, 0.07, 0.012)
spur = mesh_obj("Esporoes", SV, SF)
SVa = np.array(SV)
Ws, _ = nearest_w(SVa)
# cor: índigo com ponta prateada
tt = np.tile(np.repeat(np.linspace(0, 1, 7), 6), len(SV) // 42)
scol = np.array([0.03, 0.03, 0.12])[None, :] + (SILV - np.array([0.03, 0.03, 0.12]))[None, :] * smoothstep(0.4, 0.9, tt)[:, None]
set_colors(spur, scol); set_weights(spur, Ws)

# ============================================================ PENUGEM (tufos no colo e nos punhos)
FV, FF, FC = [], [], []
def tuft(base, direc, L, r0, seed):
    b0 = len(FV); direc = Vector(direc).normalized()
    up = direc.orthogonal().normalized(); side = direc.cross(up)
    curl = (up * (hash1(seed, 3) - 0.5) + side * (hash1(seed, 4) - 0.5)) * 0.6 + Vector((0, 0, -0.5))
    sides, rings = 5, 5
    for i in range(rings + 1):
        t = i / rings
        c = Vector(base) + direc * (L * t) + curl * (L * t * t * 0.5)
        r = r0 * (1 - t) ** 0.9 + 0.0006
        for j in range(sides):
            a = 2 * math.pi * j / sides + seed
            FV.append(tuple(c + (up * math.cos(a) + side * math.sin(a)) * r))
            FC.append(t)
    for i in range(rings):
        for j in range(sides):
            a = b0 + i * sides + j; b = b0 + i * sides + (j + 1) % sides
            FF.append((a, b, b + sides, a + sides))
# colo: anel na base do pescoço
nk = bh("neck_01"); zn0 = nk[2] - 0.035
cand = np.where((np.abs(PB[:, 2] - zn0) < 0.035) & (np.linalg.norm(PB[:, :2] - nk[:2], axis=1) < 0.13) &
                (W[:, J["upperarm_l"]] + W[:, J["upperarm_r"]] < 0.05))[0]
sel = rng.choice(cand, 130, replace=False)
for k, i in enumerate(sel):
    out = Vector((PB[i, 0] - nk[0], PB[i, 1] - nk[1], 0)).normalized()
    d = Vector(NB[i]) * 0.5 + out * 0.6 + Vector((0, 0, -0.25 + 0.5 * (PB[i, 2] - zn0) / 0.035))
    tuft(PB[i] - NB[i] * 0.004, d, 0.045 + 0.03 * hash1(k, 1), 0.011, k)
for s in "lr":
    t, rn, _ = bone_local("hand_" + s, PB)
    cand = np.where((t > -0.18) & (t < 0.02) & (W[:, J["hand_" + s]] + W[:, J["lowerarm_" + s]] > 0.8))[0]
    a = bt("hand_" + s) - bh("hand_" + s); a /= np.linalg.norm(a)
    sel = rng.choice(cand, 45, replace=False)
    for k, i in enumerate(sel):
        d = Vector(NB[i]) * 0.8 + Vector(a) * 0.5
        tuft(PB[i] - NB[i] * 0.003, d, 0.028 + 0.018 * hash1(k, 7), 0.008, 500 + k)
fur = mesh_obj("Penugem", FV, FF)
FVa = np.array(FV); FCa = np.array(FC)
Wf, _ = nearest_w(FVa)
v2 = fbm(FVa, 60.0, 2, 3)
fcol = np.array([0.30, 0.31, 0.42])[None, :] + (np.array([0.80, 0.80, 0.90]) - np.array([0.30, 0.31, 0.42]))[None, :] * (0.4 + 0.6 * FCa * (0.7 + 0.3 * v2))[:, None]
fcol = fcol + (np.array([0.85, 0.66, 0.74]) - fcol) * (smoothstep(0.75, 1.0, FCa) * 0.35)[:, None]   # pontas rosadas
set_colors(fur, fcol); set_weights(fur, Wf)

# ============================================================ ANTENAS PLUMOSAS
eyes = np.load(OUT + "eyes.npy"); EC = eyes.mean(0)
AV, AF, AC = [], [], []
def bez(p0, p1, p2, p3, t):
    return p0 * (1 - t) ** 3 + p1 * 3 * t * (1 - t) ** 2 + p2 * 3 * t * t * (1 - t) + p3 * t ** 3
for sx in (1, -1):
    p0 = Vector((EC[0] + 0.022 * sx, EC[1] + 0.035, EC[2] + 0.085))
    p1 = p0 + Vector((0.015 * sx, -0.03, 0.12)); p2 = p0 + Vector((0.07 * sx, 0.07, 0.26)); p3 = p0 + Vector((0.10 * sx, 0.22, 0.28))
    NS = 44
    pts = [bez(p0, p1, p2, p3, i / NS) for i in range(NS + 1)]
    # haste (tubo fino)
    b0 = len(AV)
    for i, c in enumerate(pts):
        tg = (pts[min(i + 1, NS)] - pts[max(i - 1, 0)]).normalized()
        up = tg.cross(Vector((1, 0, 0))).normalized(); side = tg.cross(up)
        r = 0.0035 * (1 - 0.6 * i / NS)
        for j in range(5):
            a = 2 * math.pi * j / 5
            AV.append(tuple(c + (up * math.cos(a) + side * math.sin(a)) * r)); AC.append(0.0)
    for i in range(NS):
        for j in range(5):
            a = b0 + i * 5 + j; b = b0 + i * 5 + (j + 1) % 5
            AF.append((a, b, b + 5, a + 5))
    # farpas: tiras planas nos dois lados, no plano de frente para a câmera
    for i in range(3, NS):
        t = i / NS
        c = pts[i]; tg = (pts[min(i + 1, NS)] - pts[i - 1]).normalized()
        side = tg.cross(Vector((1, 0, 0))).normalized()
        Lb = 0.034 * math.sin(math.pi * min(t * 1.15, 1.0)) ** 0.7 * (1 - 0.35 * t) + 0.004
        for sgn in (1, -1):
            d = (side * sgn * 0.75 + tg * 0.65).normalized()
            q0 = c - tg * 0.003; q1 = c + tg * 0.003
            tipp = c + d * Lb
            n = Vector((1, 0, 0)) * 0.0015
            b1 = len(AV)
            AV += [tuple(q0 - n), tuple(q1 - n), tuple(tipp + tg * 0.002), tuple(tipp - tg * 0.002)]
            AC += [0.2, 0.2, 1.0, 1.0]
            AF.append((b1, b1 + 1, b1 + 2, b1 + 3))
ant = mesh_obj("Antenas", AV, AF)
ACa = np.array(AC)
acol = np.array([0.20, 0.20, 0.32])[None, :] + (np.array([0.78, 0.78, 0.90]) - np.array([0.20, 0.20, 0.32]))[None, :] * ACa[:, None] ** 0.8
set_colors(ant, acol)
Wa = np.zeros((len(AV), len(BONES)), np.float32); Wa[:, J["head"]] = 1
set_weights(ant, Wa)
solidify(ant, 0.0015, 0.0)

# ============================================================ ASAS
# leque polar (abertas): raio R(phi) em torno da dobradiça; phi=0 eixo da asa anterior, phi>0 para o lado de fora/trás
PHI = np.array([-9, -5, 0, 6, 12, 18, 24, 28, 33, 42, 52, 60, 66, 72, 79, 85, 89])
RAD = np.array([0.0, 0.62, 0.95, 1.02, 0.97, 0.86, 0.70, 0.55, 0.57, 0.62, 0.64, 0.63, 0.58, 0.60, 0.44, 0.26, 0.0])
FOLD = 0.40            # fator de fechamento do leque em repouso (dobrada)
RIBS = [-4.0, 16.0, 40.0, 70.0]        # phi (aberta) de cada costela
def Rphi(phi):
    r = np.interp(phi, PHI, RAD)
    sc_ = 1 + 0.035 * np.sin(np.radians(phi) * 26) * smoothstep(30, 45, phi)      # borda recortada da posterior
    return r * sc_
# textura no espaço aberto (x = ao longo do eixo, y = para o lado da asa posterior)
TS = 1024; EXT = 1.06
def tex_xy(x, y): return (x / EXT * (TS - 1)), ((y + 0.15) / EXT * (TS - 1))
def paint_wing():
    yy, xx = np.mgrid[0:TS, 0:TS].astype(np.float64)
    x = xx / (TS - 1) * EXT; y = yy / (TS - 1) * EXT - 0.15
    r = np.hypot(x, y); phi = np.degrees(np.arctan2(y, x))
    R = Rphi(phi); q = r / np.maximum(R, 1e-3)
    P3 = np.stack([x, y, np.zeros_like(x)], -1).reshape(-1, 3)
    n1 = fbm(P3, 6.0, 4, 5).reshape(TS, TS); n2 = fbm(P3, 40.0, 2, 9).reshape(TS, TS)
    IND = np.array([42, 34, 98]); IND2 = np.array([24, 20, 60]); CRE = np.array([238, 224, 192]); ROS = np.array([232, 178, 194])
    SIL = np.array([236, 240, 252])
    # base: índigo perto da dobradiça -> rosa -> creme na área de fora
    t = smoothstep(0.18, 0.55, q + 0.12 * (n1 - 0.5))
    col = IND2 + (IND - IND2) * smoothstep(0.0, 0.2, q)[..., None]
    mid = ROS + (CRE - ROS) * smoothstep(0.45, 0.8, q + 0.2 * (n1 - 0.5))[..., None]
    col = col + (mid - col) * t[..., None]
    # faixa de "luas": banda escura submarginal com crescentes creme
    band = np.exp(-((q - 0.86) / 0.05) ** 2)
    col = col + (IND - col) * (band * 0.9)[..., None]
    for k in range(-1, 30):
        ph = -4 + k * 3.4
        if Rphi(ph) < 0.2: continue
        rr = Rphi(ph) * 0.86
        cx, cy = rr * math.cos(math.radians(ph)), rr * math.sin(math.radians(ph))
        d1 = np.hypot(x - cx, y - cy); ox = 0.012 * math.cos(math.radians(ph)); oy = 0.012 * math.sin(math.radians(ph))
        d2 = np.hypot(x - cx - ox, y - cy - oy)
        cres = (d1 < 0.022) & (d2 > 0.019)
        col[cres] = CRE
    # margem: índigo com franja creme
    marg = q > 0.95
    col[marg] = IND2
    # nervuras radiais escuras (ramificando)
    for ph0 in (-2, 5, 11, 17, 23, 31, 40, 49, 58, 67, 76, 83):
        wob = ph0 + 2.5 * np.sin(r * 6 + ph0)
        dv = np.abs(phi - wob) * np.radians(1) * r
        vein = (dv < 0.0035 + 0.002 * (1 - q)) & (q < 0.95) & (q > 0.08)
        col[vein] = col[vein] * 0.45 + IND2 * 0.55
    # nervura transversal (célula discal)
    cell = np.abs(q - 0.42 - 0.05 * np.sin(np.radians(phi) * 5)) < 0.006
    col[cell & (q < 1)] = IND
    # OLHOS (ocelos): anterior e posterior
    for (cr, cph, rad) in ((0.60, 8.0, 0.105), (0.40, 55.0, 0.095)):
        cx, cy = cr * math.cos(math.radians(cph)), cr * math.sin(math.radians(cph))
        d = np.hypot(x - cx, (y - cy) * 1.1) / rad
        col[(d < 1.0)] = IND2
        col[(d < 0.88)] = CRE
        col[(d < 0.70)] = ROS
        col[(d < 0.52)] = IND
        hl = np.hypot(x - cx + rad * 0.12, y - cy - rad * 0.12) / rad
        col[(d < 0.52) & (hl < 0.22) & (hl > 0.08)] = SIL         # meia-lua prateada no olho
        col[(d < 0.15)] = IND2
    # escamas: leve granulado
    col = col * (0.92 + 0.12 * n2[..., None])
    col = np.clip(col, 0, 255).astype(np.uint8)
    im = Image.fromarray(col, "RGB")
    im.save(OUT + "tex/asa.png")
    return OUT + "tex/asa.png"
asa_png = paint_wing()

# malha do leque (polar), dobradiça, orientação dobrada
s3 = bh("spine_03"); zh = s3[2] + 0.17
NR, NP = 34, 60
WV, WF, WUV, WPHI = [], [], [], []
wings = {}
for s, sx in (("l", 1), ("r", -1)):
    hinge = Vector((0.045 * sx, s3[1] + 0.135, zh))
    # base da asa dobrada: eixo aponta para baixo e um pouco para trás; lado posterior gira para fora
    ax = Vector((0.0, 0.17, -1.0)).normalized()                 # eixo da asa anterior (dobrada)
    outv = Vector((sx * 1.0, -0.62, 0.0)).normalized()         # direção "para fora" no plano da asa (telhado)
    outv = (outv - ax * outv.dot(ax)).normalized()
    nrm = ax.cross(outv).normalized()
    if nrm.y < 0: nrm = -nrm
    wings[s] = dict(hinge=hinge, ax=ax, outv=outv, nrm=nrm, sx=sx)
    b0 = len(WV)
    rr = np.linspace(0.035, 1.0, NR)
    for ip in range(NP + 1):
        ph = -9 + (89 + 9) * ip / NP
        R = Rphi(ph)
        for ir in range(NR):
            r = rr[ir] * max(R, 0.002)
            phf = math.radians(ph * FOLD)
            p = hinge + (ax * math.cos(phf) + outv * math.sin(phf)) * r
            # camadas: asa posterior por baixo (mais perto do corpo) da anterior
            p = p - nrm * (0.004 + 0.016 * smoothstep(0, 40, ph) * min(r / 0.3, 1.0))
            # leve curvatura (cúpula) para não ficar chapa
            p = p + nrm * (0.03 * math.sin(math.pi * rr[ir]) * 0.6)
            WV.append(tuple(p))
            x, y = r * math.cos(math.radians(ph)), r * math.sin(math.radians(ph))
            u, v = tex_xy(x, y)
            WUV.append((u / (TS - 1), 1 - v / (TS - 1))); WPHI.append(ph)
    for ip in range(NP):
        for ir in range(NR - 1):
            a = b0 + ip * NR + ir
            WF.append((a, a + 1, a + NR + 1, a + NR) if sx > 0 else (a, a + NR, a + NR + 1, a + 1))
wing = mesh_obj("Asas", WV, WF)
uvl = wing.data.uv_layers.new(name="UVMap")
for poly in wing.data.polygons:
    for li in poly.loop_indices:
        uvl.data[li].uv = WUV[wing.data.loops[li].vertex_index]
# ossos das asas
bpy.context.view_layer.objects.active = arm
for o in sc.objects: o.select_set(False)
arm.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
eb = arm.data.edit_bones
for s, wd in wings.items():
    r = eb.new("wing_root_" + s); r.head = wd["hinge"]; r.tail = wd["hinge"] + wd["ax"] * 0.25
    r.parent = eb["spine_03"]; r.use_connect = False
    r.align_roll(wd["nrm"])
    for k, ph in enumerate(RIBS):
        b = eb.new("wing_rib%d_%s" % (k, s)); phf = math.radians(ph * FOLD)
        b.head = wd["hinge"]; b.tail = wd["hinge"] + (wd["ax"] * math.cos(phf) + wd["outv"] * math.sin(phf)) * 0.5
        b.parent = r; b.use_connect = False; b.align_roll(wd["nrm"])
bpy.ops.object.mode_set(mode="OBJECT")
for b in ("l", "r"):
    for nm in ["wing_root_" + b] + ["wing_rib%d_%s" % (k, b) for k in range(4)]:
        wing.vertex_groups.new(name=nm)
WPHIa = np.array(WPHI); half = len(WV) // 2
for side_i, s in enumerate(("l", "r")):
    ids = np.arange(side_i * half, (side_i + 1) * half)
    ph = WPHIa[ids]
    for k in range(4):
        lo = RIBS[k - 1] if k > 0 else -1e9; c = RIBS[k]; hi = RIBS[k + 1] if k < 3 else 1e9
        w = np.where(ph <= c, np.clip((ph - lo) / (c - lo), 0, 1) if k > 0 else 1.0, np.clip((hi - ph) / (hi - c), 0, 1) if k < 3 else 1.0)
        w = np.broadcast_to(w, ph.shape)
        vg = wing.vertex_groups["wing_rib%d_%s" % (k, s)]
        for wv in np.unique(np.round(w, 2)):
            if wv < 0.01: continue
            sel = ids[np.round(w, 2) == wv]; vg.add(sel.tolist(), float(wv), "REPLACE")
mod = wing.modifiers.new("Armature", "ARMATURE"); mod.object = arm; wing.parent = arm
solidify(wing, 0.004, 0.0)

# ============================================================ MATERIAIS
def mat_attr(name, emis=False):
    m = bpy.data.materials.new(name); nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = "c_base"; nt.links.new(a.outputs["Color"], b.inputs["Base Color"])
    if emis:
        e = nt.nodes.new("ShaderNodeAttribute"); e.attribute_name = "c_emit"; nt.links.new(e.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = 1.0
    b.inputs["Roughness"].default_value = 0.35
    return m
mq = mat_attr("vespera_quitina", True); mp = mat_attr("vespera_penugem")
ma = bpy.data.materials.new("vespera_asa"); nt = ma.node_tree; b = nt.nodes["Principled BSDF"]
tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(asa_png); tx.interpolation = "Closest"
nt.links.new(tx.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.6
for o in sc.objects:
    if o.type != "MESH": continue
    o.data.materials.clear()
    if o.name in ("Penugem", "Antenas"): o.data.materials.append(mp)
    elif o.name == "Asas": o.data.materials.append(ma)
    else: o.data.materials.append(mq)
bpy.ops.wm.save_as_mainfile(filepath=OUT + "v_geo.blend")
print("OBJS", [(o.name, len(o.data.vertices)) for o in sc.objects if o.type == "MESH"])
print("OK")
