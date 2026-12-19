"""Morrowen, o Guardião de Casca: corpo MakeHuman + rig + pesos + casca deslocada (baixa e alta).
Gera out/morrowen/m_body.blend com Armature, BodyLow (exporta) e BodyHigh (só para assar)."""
import sys, bpy, bmesh, math, os
sys.path.insert(0, "/home/ruina/work/scripts")
import numpy as np
import mh_loader as L
from morrowen_noise import vnoise, fbm, smoothstep, hash1
from mathutils import Vector
from PIL import Image
OUT = "/home/ruina/work/out/morrowen/"
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
verts, uvs, faces = L.read_obj()
T = "macrodetails/"
L.apply_targets(verts, [
 (T + "universal-male-young-maxmuscle-averageweight.target.gz", 0.35),
 (T + "universal-male-young-maxmuscle-maxweight.target.gz", 0.65),
 (T + "height/male-young-maxmuscle-averageweight-maxheight.target.gz", 0.55),
 (T + "proportions/male-young-maxmuscle-averageweight-uncommonproportions.target.gz", 0.25),
 ("torso/torso-vshape-incr.target.gz", 1.0), ("torso/torso-muscle-pectoral-incr.target.gz", 0.7),
 ("torso/torso-muscle-dorsi-incr.target.gz", 0.9), ("torso/measure-shoulder-dist-incr.target.gz", 0.9),
 ("torso/torso-scale-horiz-incr.target.gz", 0.35), ("torso/measure-waist-circ-decr.target.gz", 0.2),
 ("arms/l-upperarm-muscle-incr.target.gz", 1.0), ("arms/r-upperarm-muscle-incr.target.gz", 1.0),
 ("arms/l-lowerarm-muscle-incr.target.gz", 1.0), ("arms/r-lowerarm-muscle-incr.target.gz", 1.0),
 ("arms/l-upperarm-shoulder-muscle-incr.target.gz", 1.0), ("arms/r-upperarm-shoulder-muscle-incr.target.gz", 1.0),
 ("arms/l-lowerarm-scale-depth-incr.target.gz", 0.5), ("arms/r-lowerarm-scale-depth-incr.target.gz", 0.5),
 ("legs/l-lowerleg-muscle-incr.target.gz", 0.8), ("legs/r-lowerleg-muscle-incr.target.gz", 0.8),
 ("legs/l-upperleg-muscle-incr.target.gz", 0.9), ("legs/r-upperleg-muscle-incr.target.gz", 0.9),
 ("neck/measure-neck-circ-incr.target.gz", 1.0), ("neck/neck-scale-horiz-incr.target.gz", 0.6),
 ("head/head-square.target.gz", 0.6), ("head/head-scale-horiz-incr.target.gz", 0.15),
 ("hands/l-hand-scale-incr.target.gz", 0.5), ("hands/r-hand-scale-incr.target.gz", 0.5),
 ("feet/l-foot-scale-incr.target.gz", 0.4), ("feet/r-foot-scale-incr.target.gz", 0.4),
])
minz = min(L.conv(*verts[i])[2] for g, vi, _ in faces if g == "body" for i in vi)
for v in verts: v[1] -= minz * 10.0
maxz = max(L.conv(*verts[i])[2] for g, vi, _ in faces if g == "body" for i in vi)
SC = 1.86 / maxz
for v in verts: v[0] *= SC; v[1] *= SC; v[2] *= SC
jc = lambda n: L.joint_center(verts, faces, n)
eL, eR, head_j = jc("joint-l-eye"), jc("joint-r-eye"), jc("joint-head")
print("eyes", eL, eR, "head", head_j)

# ---------- suaviza rosto/orelhas/lábios na malha base (apaga traços humanos) ----------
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
ears = uvmask("mpfb_ears.jpg"); lips = uvmask("mpfb_lips.jpg")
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
ellb = np.sqrt((rel[:, 0] / 0.074) ** 2 + ((rel[:, 2] + 0.03) / 0.098) ** 2)
frontb = smoothstep(0.035, 0.0, rel[:, 1]) * used
face_m = (1 - smoothstep(0.75, 1.0, ellb)) * frontb
deye = np.minimum(np.linalg.norm(P - np.array(eL), axis=1), np.linalg.norm(P - np.array(eR), axis=1)) / FS
# ajusta uma superfície suave (máscara) ao rosto, sem nariz/boca/olhos
fitsel = (face_m > 0.3) & (deye > 0.022) & ~((np.abs(rel[:, 0]) < 0.03) & (rel[:, 2] < 0.0) & (rel[:, 2] > -0.09))
X, Z = rel[fitsel, 0], rel[fitsel, 2]
A = np.stack([np.ones_like(X), X ** 2, Z, Z ** 2, X ** 2 * Z, X ** 4], 1)
coef, *_ = np.linalg.lstsq(A, rel[fitsel, 1], rcond=None)
def ymask(x, z): return coef[0] + coef[1] * x ** 2 + coef[2] * z + coef[3] * z ** 2 + coef[4] * x ** 2 * z + coef[5] * x ** 4
yt = ymask(rel[:, 0], rel[:, 2]) - 0.004
P[:, 1] = P[:, 1] + (yt * FS + ec[1] - P[:, 1]) * face_m
ecount = {}
for vi, _ in bfaces:
    for k in range(len(vi)):
        e = (min(vi[k], vi[(k + 1) % len(vi)]), max(vi[k], vi[(k + 1) % len(vi)])); ecount[e] = ecount.get(e, 0) + 1
bnd = np.zeros(len(P), bool)
for (a_, b_), c_ in ecount.items():
    if c_ == 1: bnd[a_] = bnd[b_] = True
m_s = np.clip(face_m * 0.6 + lips * 0.8, 0, 1) * used * ~bnd
m_e = np.clip(ears * 1.0, 0, 1) * used
deg = np.bincount(E.ravel(), minlength=len(P)).astype(float); deg[deg == 0] = 1
def lap(P, m, it, lam=0.5):
    for _ in range(it):
        acc = np.zeros_like(P)
        np.add.at(acc, E[:, 0], P[E[:, 1]]); np.add.at(acc, E[:, 1], P[E[:, 0]])
        P = P + lam * m[:, None] * (acc / deg[:, None] - P)
    return P
P = lap(P, m_s, 8)
P = lap(P, m_e, 80)
# dedos dos pés fundidos (pé de raiz): suaviza a região do osso ball
import json
_wj = json.load(open(f"{L.DATA}/rigs/standard/weights.game_engine.json"))["weights"]
toe = np.zeros(len(P))
for bn in ("ball_l", "ball_r"):
    for vi, wt in _wj[bn]: toe[vi] = max(toe[vi], wt)
P = lap(P, np.clip(toe * 1.6, 0, 1) * used * ~bnd, 60)
# devolve para os vértices (só body; juntas/helpers ficam como estavam pro rig)
def unconv(p): return [p[0] * 10.0, p[2] * 10.0, -p[1] * 10.0]
body_ids = np.where(used)[0]
verts2 = [list(v) for v in verts]
for i in body_ids: verts2[i] = unconv(P[i])
body = L.build_mesh("Body", verts2, uvs, faces, {"body"})
arm = L.build_rig(verts, faces)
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
subdiv(body, 1)
high = body.copy(); high.data = body.data.copy(); high.name = "BodyHigh"
bpy.context.scene.collection.objects.link(high)
body.name = "BodyLow"
subdiv(high, 2)
# alta não precisa de armature
for m in list(high.modifiers): high.modifiers.remove(m)
high.parent = None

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

# --------- parâmetros por osso ---------
def bparam(n):
    if n.startswith(("index", "middle", "ring", "pinky", "thumb")): return 0.011, 0.03, 1
    if n.startswith("hand"): return 0.017, 0.05, 1
    if n.startswith("ball"): return 0.014, 0.04, 1
    if n.startswith("foot"): return 0.02, 0.06, 1
    if n.startswith(("spine", "pelvis")): return 0.036, 0.12, 0
    if n.startswith("thigh"): return 0.033, 0.12, 0
    if n.startswith("calf"): return 0.029, 0.11, 0
    if n.startswith("upperarm"): return 0.030, 0.10, 0
    if n.startswith("lowerarm"): return 0.027, 0.09, 0
    if n.startswith("clavicle"): return 0.030, 0.08, 0
    if n.startswith("neck"): return 0.026, 0.07, 0
    return 0.03, 0.09, 0   # head, Root
Pl, Nl = coords(body); Wl = weights(body)
binfo = []
for j, n in enumerate(BONES):
    b = arm.data.bones[n]
    H = np.array(b.head_local); a = np.array(b.tail_local) - H; a /= np.linalg.norm(a)
    ref = np.array([0, 1.0, 0]) if abs(a[1]) < 0.9 else np.array([1.0, 0, 0])
    u = np.cross(a, ref); u /= np.linalg.norm(u); w = np.cross(a, u)
    sel = Wl[:, j] > 0.5
    if sel.sum() < 3: sel = Wl[:, j] > 0.05
    if sel.sum() < 3: rho = 0.05
    else:
        r = Pl[sel] - H; r = r - np.outer(r @ a, a); rho = float(np.median(np.linalg.norm(r, axis=1)))
    sp, seg, wood = bparam(n)
    ncol = max(4, int(round(2 * math.pi * rho / sp)))
    binfo.append(dict(H=H, a=a, u=u, w=w, rho=rho, ncol=ncol, seg=seg, wood=wood, j=j))

eLv, eRv = np.array(eL), np.array(eR); EC = (eLv + eRv) / 2
HEADJ = BONES.index("head")
chest_z = arm.data.bones["spine_03"].head_local.z
neck_z = arm.data.bones["neck_01"].head_local.z
mouth_z = EC[2] - 0.072

def bark_bone(P, bi, seed):
    H, a, u, w = bi["H"], bi["a"], bi["u"], bi["w"]
    d = P - H; t = d @ a; r = d - np.outer(t, a)
    th = np.arctan2(r @ w, r @ u)
    n = bi["ncol"]; colw = 2 * np.pi * bi["rho"] / n
    if bi["wood"]:
        c = th / (2 * np.pi) * n * 2 + (fbm(P, 30.0, 3, seed) - 0.5) * 2.0
        g = np.sin(c * 2 * np.pi)
        h = 0.88 + 0.07 * g - 0.08 * fbm(P, 120.0, 3, seed + 5)
        crack = smoothstep(0.93, 0.99, np.abs(np.sin(c * np.pi * 0.5 + 0.3))) * smoothstep(0.5, 0.65, fbm(P, 12.0, 2, seed + 9))
        h = h * (1 - 0.7 * crack)
        return h, crack, np.zeros(len(P)), np.zeros(len(P))
    seglen = colw * 3.6
    c = th / (2 * np.pi) * n + (fbm(P, 6.0, 3, seed) - 0.5) * 0.7
    y = t / seglen + (fbm(P, 11.0, 2, seed + 3) - 0.5) * 0.6
    ci = np.floor(c).astype(np.int64); cj = np.floor(y).astype(np.int64)
    F1 = np.full(len(P), 9.0); F2 = np.full(len(P), 9.0); ID = np.zeros(len(P), np.int64)
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            cx = ci + di; cy = cj + dj; key = (cx % n) + cy * 997 + bi["j"] * 1000003
            jx = hash1(key, seed); jy = hash1(key, seed + 1)
            dx = (cx + 0.3 + 0.4 * jx - c) * colw; dy = (cy + 0.1 + 0.8 * jy - y) * seglen * 0.5
            dd = np.sqrt(dx * dx + dy * dy)
            m1 = dd < F1
            F2 = np.where(m1, F1, np.minimum(F2, dd)); ID = np.where(m1, key, ID); F1 = np.where(m1, dd, F1)
    edge = (F2 - F1) * 0.5
    hk = hash1(ID, seed + 2); hk2 = hash1(ID, seed + 4)
    fw = 0.0025 + 0.004 * hk2
    plate = smoothstep(0.0, fw, edge)
    dome = 1.0 - 0.25 * smoothstep(0.0, colw * 1.2, F1)
    fib = np.sin((th / (2 * np.pi) * n * 7 + (fbm(P, 50.0, 2, seed + 6) - 0.5) * 3) * 2 * np.pi)
    fine = fbm(P, 160.0, 3, seed + 5)
    h = plate * (0.68 + 0.32 * hk) * dome * (1 - 0.05 * fib - 0.08 * fine)
    deep = (1 - smoothstep(0.0, fw * 0.6, edge)) * (0.4 + 0.6 * hk2)
    return h, deep, 1 - plate, hk

def fields(P, N, W):
    n = len(P)
    W2 = W ** 2; W2 /= np.maximum(W2.sum(1, keepdims=True), 1e-6)
    h = np.zeros(n); deep = np.zeros(n); brk = np.zeros(n); wood = np.zeros(n); pv = np.zeros(n)
    for bi in binfo:
        j = bi["j"]; sel = W2[:, j] > 0.01
        if not sel.any(): continue
        hb, db, bb, pb = bark_bone(P[sel], bi, 11 + j)
        ww = W2[sel, j]
        h[sel] += ww * hb; deep[sel] += ww * db; brk[sel] += ww * bb; wood[sel] += ww * bi["wood"]; pv[sel] += ww * pb
    # ---------- máscara entalhada do rosto ----------
    rel = (P - EC) / FS
    ell = np.sqrt((rel[:, 0] / 0.074) ** 2 + ((rel[:, 2] + 0.03) / 0.098) ** 2)
    front = smoothstep(0.04, 0.0, rel[:, 1]) * (W[:, HEADJ] + W[:, BONES.index("neck_01")] * 0.5 > 0.3)
    mask = (1 - smoothstep(0.88, 1.0, ell)) * front
    rim = np.exp(-((ell - 1.0) / 0.055) ** 2) * front
    x, z, y = rel[:, 0], rel[:, 2], rel[:, 1]
    ax = np.abs(x)
    grain = np.sin((x + (fbm(P, 25.0, 3, 5) - 0.5) * 0.03 + 0.012 * np.exp(-(z / 0.03) ** 2) * np.sign(x) * (eyesd := 1)) * 2 * np.pi / 0.0048)
    carve = np.zeros(n)
    # sobrancelha pesada e reta (prateleira entalhada)
    brow = np.exp(-((z - 0.024 + 0.006 * (ax / 0.05)) / 0.011) ** 2) * (1 - smoothstep(0.055, 0.07, ax))
    # crista do nariz: tábua reta do cenho até sobre a boca
    nose = (1 - smoothstep(0.009, 0.014, ax)) * smoothstep(-0.062, -0.05, z) * (1 - smoothstep(0.01, 0.025, z))
    # boca: fenda larga, angulosa
    mz = -0.076 - 0.006 * (ax / 0.03) ** 2
    mouth = np.exp(-((z - mz) / 0.0034) ** 4) * (1 - smoothstep(0.027, 0.031, ax))
    # órbitas fundas
    eyes = np.zeros(n)
    for e in (eLv, eRv):
        sx = np.sign(e[0]); dxe = (P[:, 0] - e[0]) / FS; dze = (P[:, 2] - e[2]) / FS
        ex = (dxe + 0.002 * sx) / 0.0225; ez = (dze - 0.30 * dxe * sx + 0.001) / 0.0115
        eyes = np.maximum(eyes, np.exp(-((ex * ex + ez * ez) ** 2)))
    # maçãs: dois cortes chanfrados descendo dos olhos
    cheek = np.exp(-((z + 0.030 + 0.25 * (ax - 0.04)) / 0.006) ** 2) * smoothstep(0.02, 0.035, ax) * (1 - smoothstep(0.06, 0.07, ax))
    # rachadura de seiva na testa
    fx = x - 0.004 * np.sin(z * 260)
    crack = np.exp(-(fx / 0.0018) ** 2) * smoothstep(0.03, 0.04, z) * (1 - smoothstep(0.085, 0.10, z))
    face_d = (0.010 * brow + 0.007 * nose - 0.010 * mouth - 0.009 * eyes - 0.003 * cheek + 0.0006 * grain - 0.004 * crack)
    # ---------- musgo ----------
    upper = smoothstep(chest_z - 0.06, chest_z + 0.05, P[:, 2]) * (1 - smoothstep(neck_z + 0.02, neck_z + 0.08, P[:, 2]))
    uarm = W[:, BONES.index("upperarm_l")] + W[:, BONES.index("upperarm_r")] + W[:, BONES.index("lowerarm_l")] + W[:, BONES.index("lowerarm_r")]
    region = np.clip(np.maximum(smoothstep(0.0, 0.06, P[:, 1]), smoothstep(0.45, 0.75, N[:, 2]) * smoothstep(0.08, 0.13, np.abs(P[:, 0]))), 0, 1) * (1 - smoothstep(0.3, 0.75, uarm))
    moss = upper * region * smoothstep(0.47, 0.60, fbm(P, 6.0, 4, 77) * 0.75 + fbm(P, 28.0, 3, 78) * 0.25)
    moss = np.clip(moss * 1.6, 0, 1) * (1 - mask)
    mfine = fbm(P, 220.0, 3, 91)
    # ---------- deslocamento ----------
    AMP = 0.0095
    disp_bark = 0.0035 + AMP * (h - 1.0) * (0.55 + 0.45 * (1 - wood))
    disp = disp_bark * (1 - mask) + mask * (0.0025 + face_d) + rim * 0.0035
    disp += moss * (0.003 + 0.005 * mfine)
    # ---------- seiva (emissão) ----------
    sapmask = smoothstep(0.58, 0.70, fbm(P, 5.0, 3, 33))
    sap = np.clip(smoothstep(0.35, 0.8, deep) * sapmask * (1 - wood) * (1 - mask) * (1 - moss) + crack * mask * 1.2 + 0.0 * mouth, 0, 1)
    # ---------- cor ----------
    v1 = fbm(P, 3.0, 4, 3); v2 = fbm(P, 25.0, 3, 4); lich = smoothstep(0.66, 0.74, fbm(P, 16.0, 3, 9))
    top = np.array([0.066, 0.040, 0.024]); grey = np.array([0.095, 0.078, 0.060]); dark = np.array([0.018, 0.011, 0.007])
    c = top + (grey - top) * (v1[:, None] * 1.2 - 0.3).clip(0, 1)
    c = c * (0.75 + 0.5 * v2[:, None])
    c = dark + (c - dark) * smoothstep(0.15, 0.85, h)[:, None]
    c = c + (np.array([0.20, 0.23, 0.15]) - c) * (lich * (h > 0.7) * 0.35)[:, None]
    c = c * (0.9 + 0.1 * np.sin(fbm(P, 3.0, 2, 41) * 40 + np.arctan2(P[:, 1], P[:, 0]) * 60))[:, None]
    woodc = np.array([0.075, 0.042, 0.022]) * (0.8 + 0.4 * v2[:, None]) * (0.85 + 0.15 * smoothstep(0.2, 0.9, h)[:, None])
    c = c + (woodc - c) * wood[:, None] * 0.8
    maskc = np.array([0.13, 0.068, 0.030]) * (0.85 + 0.15 * grain[:, None]) * (0.85 + 0.3 * v2[:, None])
    maskc = maskc * (1 - 0.75 * np.clip(mouth + eyes * 0.9 + crack, 0, 1))[:, None]
    maskc = maskc * (1 + 0.35 * brow + 0.25 * nose)[:, None]
    c = c + (maskc - c) * mask[:, None]
    c = c + (np.array([0.10, 0.06, 0.03]) - c) * (rim * 0.6)[:, None]
    mossc = np.array([0.016, 0.036, 0.008]) + np.array([0.04, 0.06, 0.010]) * (mfine[:, None] ** 2) * (0.6 + 0.6 * v2[:, None])
    c = c + (mossc - c) * moss[:, None]
    sapc = np.array([0.55, 0.85, 0.12])
    c = c + (sapc * 0.3 - c) * sap[:, None]
    rough = 0.9 - 0.15 * h * (1 - wood) - 0.25 * wood - 0.3 * mask + 0.1 * moss - 0.4 * sap
    emit = sapc[None, :] * (sap * (0.6 + 0.4 * v2))[:, None]
    return disp, np.clip(c, 0, 1), np.clip(rough, 0.2, 1), np.clip(emit, 0, 1)

for ob in (body, high):
    P, N = coords(ob)
    W = Wl if ob is body else weights(ob)
    disp, col, rough, emit = fields(P, N, W)
    newP = P + N * disp[:, None]
    ob.data.vertices.foreach_set("co", newP.ravel()); ob.data.update()
    if ob is high:
        for nm, arr in (("c_base", col), ("c_emit", emit), ("c_rough", np.repeat(rough[:, None], 3, 1))):
            at = ob.data.color_attributes.new(nm, "FLOAT_COLOR", "POINT")
            rgba = np.concatenate([arr, np.ones((len(arr), 1))], 1).astype(np.float32)
            at.data.foreach_set("color", rgba.ravel())
    print(ob.name, len(P), "disp range", disp.min(), disp.max())
np.save(OUT + "eyes.npy", np.array([eL, eR]))
bpy.ops.wm.save_as_mainfile(filepath=OUT + "m_body.blend")
print("OK")
