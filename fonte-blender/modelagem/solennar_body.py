"""SOLENNAR, o Rei Sem Coroa — corpo de OBSIDIANA RACHADA com luz violeta escorrendo das rachaduras.
Corpo MakeHuman CC0 (mh_loader, só arquivos de dados) masculino esguio de ombros largos, membros e dedos longos
(garras), rosto alisado (a máscara é peça à parte), rig game_engine + pesos.
Superfície: placas de vidro vulcânico (Voronoi 3D) com faces de fratura CONCOIDAL (ondas concêntricas em cada
lasca), quinas vivas, rachaduras acesas em violeta (estrela de rachaduras no peito, de onde o Cristal-Mãe o
"rachou"), filetes de luz escorrendo PARA BAIXO das rachaduras. Cores em atributos c_base / c_emit (linear).
Escala: o corpo é feito a 1,76 m e o objeto Armature recebe escala 1,3 no render (≈2,29 m em jogo).
Grava out/solennar/s_body.blend (objeto "Solennar" + "Body").  uso: bvenv/python solennar_body.py
"""
import sys, bpy, bmesh, math, os, json
sys.path.insert(0, "/home/ruina/work/scripts")
import numpy as np
import mh_loader as L
from solennar_noise import vnoise, fbm, smoothstep, hash1
from PIL import Image

OUT = "/home/ruina/work/out/solennar/"
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
verts, uvs, faces = L.read_obj()
T = "macrodetails/"
L.apply_targets(verts, [
    (T + "universal-male-young-maxmuscle-minweight.target.gz", 0.55),
    (T + "universal-male-young-averagemuscle-minweight.target.gz", 0.45),
    (T + "height/male-young-maxmuscle-minweight-maxheight.target.gz", 0.55),
    (T + "height/male-young-averagemuscle-minweight-maxheight.target.gz", 0.45),
    (T + "proportions/male-young-maxmuscle-minweight-idealproportions.target.gz", 0.55),
    (T + "proportions/male-young-averagemuscle-minweight-idealproportions.target.gz", 0.45),
    ("torso/measure-shoulder-dist-incr.target.gz", 0.9), ("torso/torso-vshape-incr.target.gz", 0.9),
    ("torso/measure-waist-circ-decr.target.gz", 0.7), ("torso/torso-muscle-pectoral-incr.target.gz", 0.5),
    ("torso/measure-napetowaist-dist-incr.target.gz", 0.4),
    ("neck/measure-neck-height-incr.target.gz", 0.6), ("neck/neck-scale-horiz-decr.target.gz", 0.3),
    ("arms/measure-upperarm-length-incr.target.gz", 0.5), ("arms/measure-lowerarm-length-incr.target.gz", 0.6),
    ("legs/measure-upperleg-height-incr.target.gz", 0.35), ("legs/measure-lowerleg-height-incr.target.gz", 0.4),
    ("hands/r-hand-fingers-length-incr.target.gz", 1.0), ("hands/l-hand-fingers-length-incr.target.gz", 1.0),
    ("hands/r-hand-fingers-diameter-decr.target.gz", 0.6), ("hands/l-hand-fingers-diameter-decr.target.gz", 0.6),
    ("hands/r-hand-scale-incr.target.gz", 0.5), ("hands/l-hand-scale-incr.target.gz", 0.5),
    ("head/head-oval.target.gz", 0.7), ("head/head-scale-vert-incr.target.gz", 0.3),
])
minz = min(L.conv(*verts[i])[2] for g, vi, _ in faces if g == "body" for i in vi)
for v in verts: v[1] -= minz * 10.0
maxz = max(L.conv(*verts[i])[2] for g, vi, _ in faces if g == "body" for i in vi)
SC = 1.80 / maxz
for v in verts: v[0] *= SC; v[1] *= SC; v[2] *= SC
jc = lambda n: L.joint_center(verts, faces, n)
eL, eR = jc("joint-l-eye"), jc("joint-r-eye")

# ------------------------------------------------ cabeça lisa (ovo sob a máscara), orelhas fundidas, dedos do pé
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


def taubin(P, m, it, lam=0.5, mu=-0.53):
    """alisa sem encolher (cabeça-ovo do mesmo tamanho)."""
    for _ in range(it):
        P = lap(P, m, 1, lam); P = lap(P, m, 1, mu)
    return P


_wj = json.load(open(f"{L.DATA}/rigs/standard/weights.game_engine.json"))["weights"]
WMH = {}
for bn, lst in _wj.items():
    a = np.zeros(len(P))
    for vi, wt in lst: a[vi] = wt
    WMH[bn] = a
headm = np.clip(WMH["head"] * 1.2, 0, 1)
P = taubin(P, np.clip(headm * 0.95 + lips + eyel, 0, 1) * used * ~bnd, 120)
P = lap(P, np.clip(ears * 1.0, 0, 1) * used, 80)
toe = np.maximum(WMH["ball_l"], WMH["ball_r"])
P = lap(P, np.clip(toe * 1.6, 0, 1) * used * ~bnd, 60)

# ------------------------------------------------ GARRAS: falange da ponta afinada e alongada em ponta curva
rigj = json.load(open(f"{L.DATA}/rigs/standard/rig.game_engine.json"))
vv = np.array([L.conv(*v) for v in verts])


def jpos(spec):
    if spec["strategy"] == "CUBE":
        return np.array(L.joint_center(verts, faces, spec["cube_name"]))
    return vv[spec["vertex_indices"]].mean(0)


J = {bn: (jpos(b["head"]), jpos(b["tail"])) for bn, b in rigj.items()}
for s in "lr":
    for fg in ("index", "middle", "ring", "pinky", "thumb"):
        bn = f"{fg}_03_{s}"; w = WMH[bn]; sel = (w > 0.25) & used
        if not sel.any(): continue
        H, Tt = J[bn]; a = Tt - H; la = np.linalg.norm(a); a = a / la
        d = P[sel] - H; t = d @ a; r = d - np.outer(t, a)
        tt = np.clip(t / la, 0, 1.3)
        k = smoothstep(0.15, 1.05, tt)
        ext = 1.0 + 0.75 * k                       # a ponta avança 75% do comprimento da falange
        rad = 1.0 - 0.72 * k                       # e afina até virar unha-garra
        # curva para a palma (dedos curvados como garra): "para baixo" do dorso
        palm = J["hand_" + s][0] - J["middle_01_" + s][0]
        curl = -0.010 * k ** 2
        P[sel] = H + np.outer(t * ext, a) + r * rad[:, None] + curl[:, None] * np.cross(a, [1.0 if s == "l" else -1.0, 0, 0])[None]


def unconv(p): return [p[0] * 10.0, p[2] * 10.0, -p[1] * 10.0]


verts2 = [list(v) for v in verts]
for i in np.where(used)[0]: verts2[i] = unconv(P[i])
body = L.build_mesh("Body", verts2, uvs, faces, {"body"})
arm = L.build_rig(verts, faces)
arm.name = "Solennar"; arm.data.name = "Solennar"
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


n = len(body.data.vertices)
P = np.zeros(n * 3); body.data.vertices.foreach_get("co", P); P = P.reshape(-1, 3)
N = np.zeros(n * 3); body.data.vertices.foreach_get("normal", N); N = N.reshape(-1, 3)
Wt = weights(body); Wt = Wt / np.maximum(Wt.sum(1, keepdims=True), 1e-6)
bw = lambda *names: sum(Wt[:, BONES.index(x)] for x in names)
FIN = [b for b in BONES if b.startswith(("index", "middle", "ring", "pinky", "thumb"))]
w_hand = bw("hand_l", "hand_r", *FIN)
w_claw = bw(*[b for b in FIN if "_03_" in b])
w_head = bw("head")
w_foot = bw("foot_l", "foot_r", "ball_l", "ball_r")
w_chest = bw("spine_03", "spine_02")
w_farm = bw("lowerarm_l", "lowerarm_r")
w_leg = bw("thigh_l", "thigh_r", "calf_l", "calf_r")
w_knee = np.zeros(n)
for s in "lr":
    kc = np.array(arm.data.bones["calf_" + s].head_local)
    w_knee = np.maximum(w_knee, np.exp(-np.sum((P - kc) ** 2, 1) / 0.07 ** 2))
print("verts", n)


# ------------------------------------------------ Voronoi 3D (lascas de vidro vulcânico)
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
    hk = hash1(I1, seed + 5)
    # lasca: plano inclinado + concha (fratura concoidal: cavidade rasa com ondas concêntricas)
    tl = np.stack([hash1(I1, seed + 7), hash1(I1, seed + 8), hash1(I1, seed + 9)], 1) - 0.5
    tl = tl - (tl * N).sum(1, keepdims=True) * N
    off = np.stack([hash1(I1, seed + 12), hash1(I1, seed + 13), hash1(I1, seed + 14)], 1) - 0.5
    cen = S1 + off * cell * 0.5
    rr = np.linalg.norm(P - cen, axis=1)
    facet = ((P - S1) * tl).sum(1) * 0.18
    shell = -0.10 * (1 - (rr / (cell * 0.9)) ** 2).clip(0, 1) * cell
    ripple = np.sin(rr / (cell * 0.16) * 2 * np.pi) * np.exp(-rr / (cell * 0.7))
    w = crack_w * (0.6 + 0.8 * hash1(np.minimum(I1, I2) * 31 + np.maximum(I1, I2), seed + 3))
    body_ = smoothstep(0.0, w, edge)
    bevel = smoothstep(w, w + cell * 0.06, edge)
    pair = hash1(np.minimum(I1, I2) * 977 + np.maximum(I1, I2), seed + 11)
    return dict(edge=edge, hk=hk, facet=facet, shell=shell, ripple=ripple, body=body_, bevel=bevel, pair=pair, w=w)


A = plates(P, N, 0.095, 501, 0.0040)
B = plates(P, N, 0.060, 602, 0.0032)
C = plates(P, N, 0.034, 703, 0.0024)
m_small = smoothstep(0.35, 0.6, w_hand)
m_med = smoothstep(0.35, 0.6, w_head + w_foot + bw("neck_01")) * (1 - m_small)
m_big = 1 - m_small - m_med


def blend(key):
    return A[key] * m_big + B[key] * m_med + C[key] * m_small


edge = blend("edge"); hk = blend("hk"); facet = blend("facet"); shell = blend("shell"); ripple = blend("ripple")
pb = blend("body"); bev = blend("bevel"); pair = blend("pair"); cw = blend("w")

# ------------------------------------------------ estrela de rachaduras no peito (onde o cristal o rachou)
st3 = np.array(arm.data.bones["spine_03"].head_local)
sel_c = w_chest > 0.3
yfront = float(np.percentile(P[sel_c, 1], 3))           # o peito olha para -Y
SC0 = np.array([0.0, yfront, st3[2] + 0.05])
dx = P[:, 0] - SC0[0]; dz = P[:, 2] - SC0[2]
r_s = np.hypot(dx, dz)
th_s = np.arctan2(dz, dx)
front = smoothstep(0.08, -0.02, P[:, 1] - yfront)
wob = (fbm(P, 9.0, 3, 77) - 0.5) * 0.9
NR = 7
q = th_s / (2 * np.pi) * NR + wob + 0.5 * np.sin(r_s * 22)
dline = np.abs(q - np.round(q)) * (2 * np.pi / NR) * np.maximum(r_s, 0.02)     # distância ao raio (m)
rlen = 0.10 + 0.16 * hash1(np.round(q).astype(np.int64) % NR, 91)
star = (1 - smoothstep(0.0018, 0.0042, dline)) * smoothstep(0.012, 0.03, r_s) * (1 - smoothstep(rlen * 0.7, rlen, r_s))
ring = (1 - smoothstep(0.002, 0.006, np.abs(r_s - 0.032 - 0.006 * np.sin(th_s * 5))))
core = 1 - smoothstep(0.010, 0.020, r_s)
star = np.clip((star + ring) * front, 0, 1)
core = core * front


# ------------------------------------------------ fissuras longas ramificadas (braços, costas, coxas)
def fiss_at(Q):
    fz = np.abs(fbm(Q * np.array([1.0, 1.0, 0.45]), 6.0, 3, 61) - 0.5)
    return 1 - smoothstep(0.006, 0.017, fz)


heat = np.clip(0.10 + 0.35 * w_chest + 0.75 * w_hand + 0.45 * w_farm + 0.30 * bw("neck_01") + 0.25 * w_knee
               - 0.05 * w_leg, 0.05, 1.0)
heat = heat * (1 - 0.85 * smoothstep(0.4, 0.7, w_head))          # a cabeça fica sob a máscara
lit = (pair < heat * 0.30).astype(np.float64)
crack = 1 - smoothstep(0.0, cw * 0.85, edge)
fmask = np.clip(0.60 * w_farm + 0.15 * w_chest + 0.12 * w_leg + 0.25 * bw("upperarm_l", "upperarm_r"), 0, 1) * (1 - w_head)
fiss = fiss_at(P) * fmask
glow = np.clip(crack * lit + fiss + star, 0, 1)
glow = np.maximum(glow, core)

# ------------------------------------------------ luz escorrendo: filetes que descem das rachaduras acesas
streak = 1 - smoothstep(0.08, 0.20, np.abs(fbm(P * np.array([1.0, 1.0, 0.05]), 38.0, 2, 83) - 0.5))
drip = np.zeros(n)
for k in range(1, 9):
    up_ = P + np.array([0.0, 0.0, 0.0075 * k])
    src = fiss_at(up_) * fmask * 0.8
    dxu = up_[:, 0] - SC0[0]; dzu = up_[:, 2] - SC0[2]
    rs2 = np.hypot(dxu, dzu); th2 = np.arctan2(dzu, dxu)
    q2 = th2 / (2 * np.pi) * NR + (fbm(up_, 9.0, 3, 77) - 0.5) * 0.9 + 0.5 * np.sin(rs2 * 22)
    dl2 = np.abs(q2 - np.round(q2)) * (2 * np.pi / NR) * np.maximum(rs2, 0.02)
    st2 = (1 - smoothstep(0.0025, 0.0065, dl2)) * smoothstep(0.012, 0.03, rs2) * (1 - smoothstep(0.18, 0.26, rs2)) * front
    drip = np.maximum(drip, np.clip(src + st2, 0, 1) * (0.92 ** k))
drip = drip * streak * (1 - glow) * smoothstep(0.2, 0.6, N[:, 2] * -0.5 + 0.6)
glow = np.clip(glow + 0.75 * drip, 0, 1)

# ------------------------------------------------ deslocamento (vidro: lascas, conchas e ondas, quinas vivas)
plate_h = 0.0040 + 0.0030 * hk + facet + shell
d = pb * plate_h - (1 - pb) * (0.0022 + 0.003 * lit) - 0.0010 * (1 - bev) * pb
d += 0.00045 * ripple * pb
d -= 0.0030 * (fiss + star)
d *= (1 - 0.75 * smoothstep(0.4, 0.7, w_head))
d += -0.0008 * w_claw            # garras lisas e polidas
newP = P + N * d[:, None]
body.data.vertices.foreach_set("co", newP.ravel()); body.data.update()

# ------------------------------------------------ cores (linear)
v1 = fbm(P, 3.0, 3, 3)
base = np.array([0.0065, 0.0070, 0.0120]) * (0.75 + 0.6 * hk[:, None]) * (0.85 + 0.3 * v1[:, None])
base = base * (1 + 1.6 * (1 - bev)[:, None] * pb[:, None])                # aresta da lasca: brilho de vidro
base = base * (1 + 0.25 * ripple[:, None] * pb[:, None])
crackc = np.array([0.003, 0.002, 0.005])
c = base * pb[:, None] + crackc * (1 - pb)[:, None]
halo = (1 - smoothstep(cw, cw + 0.010, edge)) * lit * (1 - pb * 0.3) + (fiss + star) * 0.6
c = c + (np.array([0.040, 0.012, 0.085]) - c) * np.clip(halo * 0.55, 0, 1)[:, None]
c = c * (1 - 0.15 * w_claw[:, None])
emit = np.array([0.60, 0.22, 1.0])[None, :] * glow[:, None] * (0.75 + 0.25 * fbm(P, 90.0, 2, 5)[:, None])
emit = emit + np.array([0.9, 0.7, 1.0])[None, :] * core[:, None]            # miolo quase branco no peito
c = np.where(glow[:, None] > 0.3, c * 0.3 + np.array([0.18, 0.06, 0.35]) * 0.7, c)
for nm, arr in (("c_base", np.clip(c, 0, 1)), ("c_emit", np.clip(emit, 0, 1.5))):
    at = body.data.color_attributes.new(nm, "FLOAT_COLOR", "POINT")
    rgba = np.concatenate([arr, np.ones((len(arr), 1))], 1).astype(np.float32)
    at.data.foreach_set("color", rgba.ravel())
print("disp", d.min(), d.max(), "glow frac", (glow > 0.3).mean(), "drip", (drip > 0.3).mean())
zs = newP[:, 2]; print("HEIGHT", zs.max(), "WIDTH", newP[:, 0].max() - newP[:, 0].min())
np.save(OUT + "eyes.npy", np.array([eL, eR]))
np.save(OUT + "chest.npy", SC0)
J2 = {n_: list(b.head_local) + list(b.tail_local) for n_, b in arm.data.bones.items()}
json.dump(J2, open(OUT + "bones.json", "w"))
bpy.ops.wm.save_as_mainfile(filepath=OUT + "s_body.blend")
print("OK")
