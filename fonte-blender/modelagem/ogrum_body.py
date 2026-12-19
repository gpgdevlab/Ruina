"""Ogrum, o Ferreiro de Basalto: corpo MakeHuman pesado + rig game_engine + pesos + placas de basalto com
rachaduras de magma (geometria deslocada + cores por vértice). Grava out/ogrum/o_body.blend (Armature, Body).
uso: /home/ruina/bvenv/bin/python ogrum_body.py
"""
import sys, bpy, bmesh, math, os, json
sys.path.insert(0, "/home/ruina/work/scripts")
import numpy as np
import mh_loader as L
from ogrum_noise import vnoise, fbm, smoothstep, hash1
from mathutils import Vector
from PIL import Image

OUT = "/home/ruina/work/out/ogrum/"
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
verts, uvs, faces = L.read_obj()
T = "macrodetails/"
L.apply_targets(verts, [
    (T + "universal-male-young-maxmuscle-maxweight.target.gz", 1.0),
    (T + "height/male-young-maxmuscle-maxweight-maxheight.target.gz", 0.35),
    (T + "proportions/male-young-maxmuscle-maxweight-uncommonproportions.target.gz", 0.5),
    ("torso/torso-scale-horiz-incr.target.gz", 1.0), ("torso/measure-shoulder-dist-incr.target.gz", 1.0),
    ("torso/torso-vshape-incr.target.gz", 0.7), ("torso/torso-scale-depth-incr.target.gz", 0.6),
    ("torso/torso-muscle-pectoral-incr.target.gz", 1.0), ("torso/torso-muscle-dorsi-incr.target.gz", 1.0),
    ("stomach/stomach-pregnant-incr.target.gz", 0.25),
    ("arms/l-upperarm-muscle-incr.target.gz", 1.0), ("arms/r-upperarm-muscle-incr.target.gz", 1.0),
    ("arms/l-upperarm-shoulder-muscle-incr.target.gz", 1.0), ("arms/r-upperarm-shoulder-muscle-incr.target.gz", 1.0),
    ("arms/l-lowerarm-muscle-incr.target.gz", 1.0), ("arms/r-lowerarm-muscle-incr.target.gz", 1.0),
    ("arms/r-lowerarm-scale-horiz-incr.target.gz", 1.0), ("arms/r-lowerarm-scale-depth-incr.target.gz", 1.0),
    ("arms/l-lowerarm-scale-depth-incr.target.gz", 0.4),
    ("hands/r-hand-scale-incr.target.gz", 1.0), ("hands/l-hand-scale-incr.target.gz", 0.55),
    ("hands/r-hand-fingers-diameter-incr.target.gz", 1.0), ("hands/l-hand-fingers-diameter-incr.target.gz", 0.8),
    ("hands/r-hand-fingers-length-decr.target.gz", 0.6), ("hands/l-hand-fingers-length-decr.target.gz", 0.4),
    ("legs/l-upperleg-muscle-incr.target.gz", 1.0), ("legs/r-upperleg-muscle-incr.target.gz", 1.0),
    ("legs/l-lowerleg-muscle-incr.target.gz", 1.0), ("legs/r-lowerleg-muscle-incr.target.gz", 1.0),
    ("legs/upperlegs-height-decr.target.gz", 0.35), ("legs/lowerlegs-height-decr.target.gz", 0.25),
    ("neck/measure-neck-height-decr.target.gz", 1.0), ("neck/neck-scale-vert-decr.target.gz", 1.0),
    ("neck/measure-neck-circ-incr.target.gz", 1.0), ("neck/neck-scale-horiz-incr.target.gz", 1.0),
    ("neck/neck-trans-down.target.gz", 0.6),
    ("head/head-scale-horiz-decr.target.gz", 0.45), ("head/head-scale-vert-decr.target.gz", 0.45),
    ("head/head-scale-depth-decr.target.gz", 0.3), ("head/head-square.target.gz", 0.8),
    ("head/head-trans-down.target.gz", 0.7),
    ("feet/l-foot-scale-incr.target.gz", 0.6), ("feet/r-foot-scale-incr.target.gz", 0.6),
])
minz = min(L.conv(*verts[i])[2] for g, vi, _ in faces if g == "body" for i in vi)
for v in verts: v[1] -= minz * 10.0
maxz = max(L.conv(*verts[i])[2] for g, vi, _ in faces if g == "body" for i in vi)
SC = 1.91 / maxz            # + placas/cabeça de pedra -> ~1,95 m
for v in verts: v[0] *= SC; v[1] *= SC; v[2] *= SC
jc = lambda n: L.joint_center(verts, faces, n)
eL, eR = jc("joint-l-eye"), jc("joint-r-eye")
print("eyes", eL, eR)

# ------------------------------------------------ rosto liso (máscara de pedra), orelhas fundidas, dedos do pé
P = np.array([L.conv(*v) for v in verts])
UVa = np.array(uvs)
bfaces = [(vi, ti) for g, vi, ti in faces if g == "body"]
vuv = np.zeros((len(P), 2))
for vi, ti in bfaces:
    for a, t in zip(vi, ti): vuv[a] = UVa[t]


def uvmask(fname):
    im = np.asarray(Image.open(f"{L.DATA}/textures/{fname}").convert("L"), dtype=np.float64) / 255.0
    h, w = im.shape
    x = np.clip((vuv[:, 0] * (w - 1)).astype(int), 0, w - 1); y = np.clip(((1 - vuv[:, 1]) * (h - 1)).astype(int), 0, h - 1)
    return im[y, x]


ears = uvmask("mpfb_ears.jpg"); lips = uvmask("mpfb_lips.jpg"); eyel = uvmask("mpfb_eyelids.jpg")
used = np.zeros(len(P), bool)
E = set()
for vi, _ in bfaces:
    used[vi] = True
    for k in range(len(vi)):
        a, b = vi[k], vi[(k + 1) % len(vi)]; E.add((min(a, b), max(a, b)))
E = np.array(sorted(E))
ec = (np.array(eL) + np.array(eR)) / 2
FS = (eL.x - eR.x) / 0.0726
rel = (P - ec) / FS
ellb = np.sqrt((rel[:, 0] / 0.08) ** 2 + ((rel[:, 2] + 0.03) / 0.105) ** 2)
frontb = smoothstep(0.035, 0.0, rel[:, 1]) * used
face_m = (1 - smoothstep(0.75, 1.0, ellb)) * frontb
ecount = {}
for vi, _ in bfaces:
    for k in range(len(vi)):
        e = (min(vi[k], vi[(k + 1) % len(vi)]), max(vi[k], vi[(k + 1) % len(vi)])); ecount[e] = ecount.get(e, 0) + 1
bnd = np.zeros(len(P), bool)
for (a_, b_), c_ in ecount.items():
    if c_ == 1: bnd[a_] = bnd[b_] = True
deg = np.bincount(E.ravel(), minlength=len(P)).astype(float); deg[deg == 0] = 1


def lap(P, m, it, lam=0.5):
    for _ in range(it):
        acc = np.zeros_like(P)
        np.add.at(acc, E[:, 0], P[E[:, 1]]); np.add.at(acc, E[:, 1], P[E[:, 0]])
        P = P + lam * m[:, None] * (acc / deg[:, None] - P)
    return P


P = lap(P, np.clip(face_m * 0.9 + lips + eyel, 0, 1) * used * ~bnd, 30)
P = lap(P, np.clip(ears * 1.0, 0, 1) * used, 80)
_wj = json.load(open(f"{L.DATA}/rigs/standard/weights.game_engine.json"))["weights"]
WMH = {}
for bn, lst in _wj.items():
    a = np.zeros(len(P))
    for vi, wt in lst: a[vi] = wt
    WMH[bn] = a
toe = np.maximum(WMH["ball_l"], WMH["ball_r"])
P = lap(P, np.clip(toe * 1.6, 0, 1) * used * ~bnd, 60)
# dedos grossos de pedra: aproxima um pouco os dedos (fecha as frestas) suavizando a mão
fing = sum(WMH[k] for k in WMH if k.startswith(("index", "middle", "ring", "pinky")))
P = lap(P, np.clip(fing * 0.35, 0, 0.35) * used * ~bnd, 6)

# ------------------------------------------------ inflar por osso (antebraço direito e punho maiores, sem pescoço)
J = {}
rigj = json.load(open(f"{L.DATA}/rigs/standard/rig.game_engine.json"))
vv = np.array([L.conv(*v) for v in verts])


def jpos(spec):
    if spec["strategy"] == "CUBE":
        return np.array(L.joint_center(verts, faces, spec["cube_name"]))
    return vv[spec["vertex_indices"]].mean(0)


for bn, b in rigj.items():
    J[bn] = (jpos(b["head"]), jpos(b["tail"]))
INF = {"lowerarm_r": 1.30, "hand_r": 1.32, "lowerarm_l": 1.06, "hand_l": 1.12,
       "upperarm_r": 1.10, "upperarm_l": 1.08, "thigh_l": 1.06, "thigh_r": 1.06, "calf_l": 1.10, "calf_r": 1.10,
       "neck_01": 1.55, "foot_l": 1.08, "foot_r": 1.08}
for s in "lr":
    k = 1.38 if s == "r" else 1.18
    for fg in ("index", "middle", "ring", "pinky", "thumb"):
        for n in (1, 2, 3): INF[f"{fg}_0{n}_{s}"] = k
disp = np.zeros_like(P)
for bn, k in INF.items():
    w = WMH[bn]
    sel = w > 0.001
    if not sel.any(): continue
    H, Tt = J[bn]; a = Tt - H; la = np.linalg.norm(a); a = a / la
    d = P[sel] - H; t = np.clip(d @ a, 0, la); r = d - np.outer(t, a)
    disp[sel] += w[sel, None] * (k - 1) * r
P = P + disp * used[:, None]
# montanha do trapézio: a base do pescoço sobe e alarga (cabeça afunda nos ombros)
nk = WMH["neck_01"] + 0.6 * (WMH["clavicle_l"] + WMH["clavicle_r"]) * smoothstep(J["neck_01"][0][2] - 0.10, J["neck_01"][0][2], P[:, 2])
up = np.clip(nk, 0, 1) * smoothstep(0.0, 0.15, np.abs(P[:, 0]) + 0.05)
P[:, 2] += 0.035 * up * used
P[:, 0] *= 1 + 0.10 * np.clip(WMH["neck_01"], 0, 1) * used


def unconv(p): return [p[0] * 10.0, p[2] * 10.0, -p[1] * 10.0]


verts2 = [list(v) for v in verts]
for i in np.where(used)[0]: verts2[i] = unconv(P[i])
body = L.build_mesh("Body", verts2, uvs, faces, {"body"})
arm = L.build_rig(verts, faces)
arm.name = "Ogrum"; arm.data.name = "Ogrum"
L.apply_weights(body, arm)
bm = bmesh.new(); bm.from_mesh(body.data)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
bm.to_mesh(body.data); bm.free()
for p in body.data.polygons: p.use_smooth = True


def subdiv(ob, lv):
    bpy.context.view_layer.objects.active = ob
    s = ob.modifiers.new("Sub", "SUBSURF"); s.levels = lv; s.render_levels = lv; s.uv_smooth = "NONE"
    ob.modifiers.move(len(ob.modifiers) - 1, 0)
    bpy.ops.object.modifier_apply(modifier="Sub")


subdiv(body, 2)
BONES = [b.name for b in arm.data.bones]


def weights(ob):
    n = len(ob.data.vertices); W = np.zeros((n, len(BONES)), np.float32)
    gi = {vg.index: BONES.index(vg.name) for vg in ob.vertex_groups if vg.name in BONES}
    for v in ob.data.vertices:
        for g in v.groups:
            j = gi.get(g.group)
            if j is not None: W[v.index, j] = g.weight
    return W


def coords(ob):
    n = len(ob.data.vertices)
    P = np.zeros(n * 3); ob.data.vertices.foreach_get("co", P)
    N = np.zeros(n * 3); ob.data.vertices.foreach_get("normal", N)
    return P.reshape(-1, 3), N.reshape(-1, 3)


P, N = coords(body); Wt = weights(body)
Wt = Wt / np.maximum(Wt.sum(1, keepdims=True), 1e-6)
bw = lambda *names: sum(Wt[:, BONES.index(n)] for n in names)
FINR = [b for b in BONES if b.endswith("_r") and b.startswith(("index", "middle", "ring", "pinky", "thumb"))]
FINL = [b for b in BONES if b.endswith("_l") and b.startswith(("index", "middle", "ring", "pinky", "thumb"))]
w_hand = bw("hand_l", "hand_r", *FINR, *FINL)
w_head = bw("head")
w_foot = bw("foot_l", "foot_r", "ball_l", "ball_r")
w_chest = bw("spine_03", "spine_02")
w_farm = bw("lowerarm_l", "lowerarm_r")
w_rside = bw("lowerarm_r", "hand_r", *FINR)
w_leg = bw("thigh_l", "thigh_r", "calf_l", "calf_r")
print("verts", len(P))


# ------------------------------------------------ Voronoi 3D (placas): F1, F2, id1, id2
def voronoi(P, cell, seed, chunk=60000):
    n = len(P)
    F1 = np.full(n, 9.0); F2 = np.full(n, 9.0); I1 = np.zeros(n, np.int64); I2 = np.zeros(n, np.int64)
    S1 = np.zeros((n, 3))
    for c0 in range(0, n, chunk):
        Q = P[c0:c0 + chunk] / cell
        base = np.floor(Q).astype(np.int64)
        f1 = np.full(len(Q), 9.0); f2 = np.full(len(Q), 9.0); i1 = np.zeros(len(Q), np.int64); i2 = np.zeros(len(Q), np.int64)
        s1 = np.zeros((len(Q), 3))
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    c = base + np.array([dx, dy, dz])
                    key = (c[:, 0] * 73856093) ^ (c[:, 1] * 19349663) ^ (c[:, 2] * 83492791)
                    j = np.stack([hash1(key, seed), hash1(key, seed + 1), hash1(key, seed + 2)], 1)
                    sp = c + 0.12 + 0.76 * j
                    d = np.linalg.norm(sp - Q, axis=1)
                    m1 = d < f1; m2 = ~m1 & (d < f2)
                    f2 = np.where(m1, f1, np.where(m2, d, f2)); i2 = np.where(m1, i1, np.where(m2, key, i2))
                    f1 = np.where(m1, d, f1); i1 = np.where(m1, key, i1)
                    s1 = np.where(m1[:, None], sp, s1)
        F1[c0:c0 + chunk] = f1 * cell; F2[c0:c0 + chunk] = f2 * cell; I1[c0:c0 + chunk] = i1; I2[c0:c0 + chunk] = i2
        S1[c0:c0 + chunk] = s1 * cell
    return F1, F2, I1, I2, S1


def plates(P, N, cell, seed, crack_w):
    F1, F2, I1, I2, S1 = voronoi(P, cell, seed)
    edge = (F2 - F1) * 0.5
    hk = hash1(I1, seed + 5); hk2 = hash1(I1, seed + 6)
    # faceta: plano inclinado por placa (basalto partido em faces planas)
    tl = np.stack([hash1(I1, seed + 7), hash1(I1, seed + 8), hash1(I1, seed + 9)], 1) - 0.5
    tl = tl - (tl * N).sum(1, keepdims=True) * N
    facet = ((P - S1) * tl).sum(1) * 0.22
    w = crack_w * (0.7 + 0.6 * hash1(np.minimum(I1, I2) * 31 + np.maximum(I1, I2), seed + 3))
    body_ = smoothstep(0.0, w, edge)                       # 0 na fenda
    bevel = smoothstep(w, w + cell * 0.10, edge)           # quina gasta
    pair = hash1(np.minimum(I1, I2) * 977 + np.maximum(I1, I2), seed + 11)
    return dict(edge=edge, hk=hk, hk2=hk2, facet=facet, body=body_, bevel=bevel, pair=pair, w=w, F1=F1, cell=cell)


fine = fbm(P, 90.0, 3, 5)
pores = smoothstep(0.62, 0.72, fbm(P, 260.0, 2, 9))      # bolhas do basalto (vesículas)
A = plates(P, N, 0.085, 101, 0.0045)
B = plates(P, N, 0.050, 202, 0.0035)
C = plates(P, N, 0.032, 303, 0.0026)
m_small = smoothstep(0.35, 0.6, w_hand)
m_med = smoothstep(0.35, 0.6, w_head + w_foot) * (1 - m_small)
m_big = 1 - m_small - m_med


def blend(key):
    return A[key] * m_big + B[key] * m_med + C[key] * m_small


edge = blend("edge"); hk = blend("hk"); hk2 = blend("hk2"); facet = blend("facet"); pb = blend("body"); bev = blend("bevel")
pair = blend("pair"); cw = blend("w")

# ------------------------------------------------ rosto de pedra: sobrancelha pesada, órbitas, boca de fornalha
rel = (P - np.array(ec)) / FS
x, z, y = rel[:, 0], rel[:, 2], rel[:, 1]
ax = np.abs(x)
frontf = smoothstep(0.05, -0.02, y) * smoothstep(0.3, 0.6, w_head + 0.6 * bw("neck_01"))
brow = np.exp(-((z - 0.020 + 0.012 * (ax / 0.05) ** 2) / 0.013) ** 2) * (1 - smoothstep(0.055, 0.075, ax))
eyes_c = np.zeros(len(P))
for e in (eL, eR):
    dxe = (P[:, 0] - e[0]) / FS; dze = (P[:, 2] - e[2]) / FS
    eyes_c = np.maximum(eyes_c, np.exp(-(((dxe / 0.020) ** 2 + ((dze + 0.002) / 0.012) ** 2) ** 2)))
jag = 0.006 * np.sin(x * 210) + 0.004 * np.sin(x * 470 + 1.3)
mouth = np.exp(-((z + 0.072 - jag) / 0.0042) ** 2) * (1 - smoothstep(0.030, 0.040, ax))
jaw = np.exp(-((z + 0.105) / 0.02) ** 2) * (1 - smoothstep(0.05, 0.07, ax))
face_d = (0.012 * brow - 0.013 * eyes_c - 0.009 * mouth + 0.006 * jaw) * frontf
facezone = (1 - smoothstep(0.85, 1.0, np.sqrt((x / 0.075) ** 2 + ((z + 0.03) / 0.10) ** 2))) * frontf

# ------------------------------------------------ magma: fendas acesas (mais forte no peito e nos punhos)
chest_front = w_chest * smoothstep(0.03, -0.06, P[:, 1] - np.median(P[w_chest > 0.5, 1]))
heat = np.clip(0.07 + 0.85 * chest_front + 0.85 * w_hand + 0.30 * w_farm + 0.25 * w_rside - 0.05 * w_leg
               - 0.05 * bw("upperarm_l", "upperarm_r", "clavicle_l", "clavicle_r"), 0.04, 1.0)
heat = heat * (1 - 0.7 * facezone)
lit = (pair < heat * 0.80).astype(np.float64)                 # quais fendas (pares de placas) estão acesas
crack = 1 - smoothstep(0.0, cw * 0.85, edge)
# grandes fissuras ramificadas no peito e antebraço direito
fz = np.abs(fbm(P * np.array([1.0, 1.0, 0.55]), 7.0, 3, 61) - 0.5)
fiss = (1 - smoothstep(0.012, 0.030, fz)) * np.clip(w_rside * 0.9 + 0.2 * w_farm, 0, 1) * (1 - facezone)
glow = np.clip(crack * lit + fiss, 0, 1)
glow = np.maximum(glow, mouth * frontf * 1.0)
glow = glow * (1 - smoothstep(0.55, 0.9, eyes_c * frontf))     # órbitas: brasas são objetos à parte

# ------------------------------------------------ deslocamento
plate_h = 0.0045 + 0.0035 * hk + facet * (1 - 0.8 * facezone)
d = pb * plate_h - (1 - pb) * (0.0025 + 0.004 * lit) - 0.0012 * (1 - bev) * pb
d += -0.0007 * pores - 0.0012 * (fine - 0.5)
d = d * (1 - 0.6 * facezone) + face_d + facezone * 0.003
d -= 0.004 * fiss
# poeira/cinza nas faces de cima
dust = smoothstep(0.45, 0.85, N[:, 2]) * smoothstep(0.45, 0.62, fbm(P, 9.0, 3, 71)) * pb * (1 - w_foot * 0.5)
newP = P + N * d[:, None]
body.data.vertices.foreach_set("co", newP.ravel()); body.data.update()

# ------------------------------------------------ cores (linear)
v1 = fbm(P, 3.0, 3, 3)
base = np.array([0.020, 0.021, 0.026]) * (0.75 + 0.6 * hk[:, None]) * (0.85 + 0.3 * v1[:, None])
base = base * (1 + 0.8 * (1 - bev)[:, None] * pb[:, None])        # quinas gastas mais claras
base = base * (1 - 0.45 * pores)[:, None]
crackc = np.array([0.006, 0.005, 0.005])
c = base * pb[:, None] + crackc * (1 - pb)[:, None]
# calor ao redor das fendas acesas: pedra avermelhada
halo = (1 - smoothstep(cw, cw + 0.010, edge)) * lit * (1 - pb * 0.3) + fiss * 0.6
c = c + (np.array([0.09, 0.022, 0.006]) - c) * np.clip(halo * 0.55, 0, 1)[:, None]
c = c + (np.array([0.16, 0.15, 0.14]) - c) * (dust * 0.85)[:, None]
emit = np.array([1.0, 0.36, 0.06])[None, :] * glow[:, None] * (0.75 + 0.25 * fine[:, None])
emit = emit + np.array([1.0, 0.75, 0.25])[None, :] * (np.clip(glow - 0.6, 0, 1) * mouth * frontf)[:, None]
c = np.where(glow[:, None] > 0.3, c * 0.3 + np.array([0.3, 0.08, 0.01]) * 0.7, c)
for nm, arr in (("c_base", np.clip(c, 0, 1)), ("c_emit", np.clip(emit, 0, 1.5))):
    at = body.data.color_attributes.new(nm, "FLOAT_COLOR", "POINT")
    rgba = np.concatenate([arr, np.ones((len(arr), 1))], 1).astype(np.float32)
    at.data.foreach_set("color", rgba.ravel())
print("disp", d.min(), d.max(), "glow frac", (glow > 0.3).mean(), "dust", (dust > 0.5).mean())
zs = newP[:, 2]; print("HEIGHT", zs.max(), "WIDTH", newP[:, 0].max() - newP[:, 0].min())
np.save(OUT + "eyes.npy", np.array([eL, eR]))
J2 = {n: list(b.head_local) + list(b.tail_local) for n, b in arm.data.bones.items()}
json.dump(J2, open(OUT + "bones.json", "w"))
bpy.ops.wm.save_as_mainfile(filepath=OUT + "o_body.blend")
print("OK")
