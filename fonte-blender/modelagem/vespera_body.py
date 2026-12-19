"""Vespera, a Mariposa do Eclipse: corpo MakeHuman feminino esguio + rig game_engine + pesos + CARAPAÇA de quitina
deslocada na própria malha (placas orgânicas sobrepostas em telha, bordas prateadas, anéis segmentados no abdome),
máscara lisa sem rosto com dois olhos compostos acesos. Gera out/vespera/v_body.blend (Armature + Body).
Cores/emissão ficam em atributos de vértice (c_base, c_emit) — o render pixel lê albedo/emissão direto deles."""
import sys, bpy, bmesh, math, os, json
sys.path.insert(0, "/home/ruina/work/scripts")
import numpy as np
import mh_loader as L
from morrowen_noise import fbm, smoothstep, hash1
from PIL import Image
OUT = "/home/ruina/work/out/vespera/"
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
verts, uvs, faces = L.read_obj()
T = "macrodetails/"
L.apply_targets(verts, [
 (T + "universal-female-young-averagemuscle-minweight.target.gz", 0.55),
 (T + "universal-female-young-averagemuscle-averageweight.target.gz", 0.45),
 (T + "height/female-young-averagemuscle-minweight-maxheight.target.gz", 0.35),
 (T + "proportions/female-young-averagemuscle-minweight-idealproportions.target.gz", 0.8),
 ("breast/female-young-averagemuscle-minweight-mincup-averagefirmness.target.gz", 0.7),
 ("torso/measure-waist-circ-decr.target.gz", 0.75), ("torso/measure-shoulder-dist-incr.target.gz", 0.15),
 ("torso/torso-vshape-incr.target.gz", 0.25), ("torso/measure-napetowaist-dist-incr.target.gz", 0.2),
 ("neck/measure-neck-height-incr.target.gz", 0.5), ("neck/measure-neck-circ-decr.target.gz", 0.3),
 ("legs/l-lowerleg-scale-vert-incr.target.gz", 0.25), ("legs/r-lowerleg-scale-vert-incr.target.gz", 0.25),
 ("head/head-oval.target.gz", 0.6), ("head/head-scale-vert-incr.target.gz", 0.25),
 ("head/head-back-scale-depth-incr.target.gz", 0.4),
])
minz = min(L.conv(*verts[i])[2] for g, vi, _ in faces if g == "body" for i in vi)
for v in verts: v[1] -= minz * 10.0
maxz = max(L.conv(*verts[i])[2] for g, vi, _ in faces if g == "body" for i in vi)
SC = 1.70 / maxz
for v in verts: v[0] *= SC; v[1] *= SC; v[2] *= SC
jc = lambda n: L.joint_center(verts, faces, n)
eL, eR = jc("joint-l-eye"), jc("joint-r-eye")

# ---------- apaga o rosto: superfície lisa ajustada + suavização forte (rosto/lábios/orelhas/dedos dos pés) ----------
P = np.array([L.conv(*v) for v in verts]); UVa = np.array(uvs)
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
used = np.zeros(len(P), bool); E = set()
for vi, _ in bfaces:
    used[vi] = True
    for k in range(len(vi)):
        a, b = vi[k], vi[(k + 1) % len(vi)]; E.add((min(a, b), max(a, b)))
E = np.array(sorted(E))
ec = (np.array(eL) + np.array(eR)) / 2
FS = (eL.x - eR.x) / 0.0726
rel = (P - ec) / FS
ellb = np.sqrt((rel[:, 0] / 0.080) ** 2 + ((rel[:, 2] + 0.03) / 0.105) ** 2)
frontb = smoothstep(0.10, 0.075, rel[:, 1]) * used
face_m = (1 - smoothstep(0.85, 1.0, ellb)) * frontb
fitsel = (face_m > 0.3) & (rel[:, 1] < 0.03) & ~((np.abs(rel[:, 0]) < 0.035) & (rel[:, 2] < 0.01))
fitsel &= ~(np.minimum(np.linalg.norm(P - np.array(eL), axis=1), np.linalg.norm(P - np.array(eR), axis=1)) / FS < 0.025)
X, Z = rel[fitsel, 0], rel[fitsel, 2]
A = np.stack([np.ones_like(X), X ** 2, Z, Z ** 2, X ** 2 * Z, X ** 4], 1)
coef, *_ = np.linalg.lstsq(A, rel[fitsel, 1], rcond=None)
yt = coef[0] + coef[1] * rel[:, 0] ** 2 + coef[2] * rel[:, 2] + coef[3] * rel[:, 2] ** 2 + coef[4] * rel[:, 0] ** 2 * rel[:, 2] + coef[5] * rel[:, 0] ** 4
P[:, 1] = P[:, 1] + (yt * FS + ec[1] - P[:, 1]) * face_m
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
P = lap(P, np.clip(face_m * 0.9 + lips, 0, 1) * used, 25)
P = lap(P, np.clip(ears * 1.0, 0, 1) * used, 90)
_wj = json.load(open(f"{L.DATA}/rigs/standard/weights.game_engine.json"))["weights"]
toe = np.zeros(len(P))
for bn in ("ball_l", "ball_r"):
    for vi, wt in _wj[bn]: toe[vi] = max(toe[vi], wt)
P = lap(P, np.clip(toe * 1.6, 0, 1) * used * ~bnd, 60)
def unconv(p): return [p[0] * 10.0, p[2] * 10.0, -p[1] * 10.0]
verts2 = [list(v) for v in verts]
for i in np.where(used)[0]: verts2[i] = unconv(P[i])
body = L.build_mesh("Body", verts2, uvs, faces, {"body"})
arm = L.build_rig(verts, faces)
arm.name = "Vespera"; arm.data.name = "Vespera"
L.apply_weights(body, arm)
bm = bmesh.new(); bm.from_mesh(body.data)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
# fecha os buracos de olhos/boca (a máscara é lisa)
hz = ec[2] - 0.20
hole_e = [e for e in bm.edges if e.is_boundary and all(v.co.z > hz and v.co.y < ec[1] + 0.06 and abs(v.co.x) < 0.09 for v in e.verts)]
res = bmesh.ops.holes_fill(bm, edges=hole_e, sides=0)
print("buracos fechados", len(res["faces"]))
bmesh.ops.triangulate(bm, faces=res["faces"])
bm.to_mesh(body.data); bm.free()
for p in body.data.polygons: p.use_smooth = True


def subdiv(ob, lv):
    bpy.context.view_layer.objects.active = ob
    s = ob.modifiers.new("Sub", "SUBSURF"); s.levels = lv; s.render_levels = lv; s.uv_smooth = "NONE"
    ob.modifiers.move(len(ob.modifiers) - 1, 0)
    bpy.ops.object.modifier_apply(modifier="Sub")
subdiv(body, 2)
# suavização forte da frente da cabeça já na malha fina (apaga pálpebras/boca/nariz)
def mesh_lap(ob, m, it, lam=0.5):
    n = len(ob.data.vertices); co = np.zeros(n * 3); ob.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    ed = np.zeros(len(ob.data.edges) * 2, np.int64); ob.data.edges.foreach_get("vertices", ed); ed = ed.reshape(-1, 2)
    dg = np.bincount(ed.ravel(), minlength=n).astype(float); dg[dg == 0] = 1
    for _ in range(it):
        acc = np.zeros_like(co); np.add.at(acc, ed[:, 0], co[ed[:, 1]]); np.add.at(acc, ed[:, 1], co[ed[:, 0]])
        co = co + lam * m[:, None] * (acc / dg[:, None] - co)
    ob.data.vertices.foreach_set("co", co.ravel()); ob.data.update()
_n = len(body.data.vertices); _co = np.zeros(_n * 3); body.data.vertices.foreach_get("co", _co); _co = _co.reshape(-1, 3)
_r = (_co - ec) / FS
_ell = np.sqrt((_r[:, 0] / 0.085) ** 2 + ((_r[:, 2] + 0.035) / 0.11) ** 2)
_fm = (1 - smoothstep(0.75, 1.05, _ell)) * smoothstep(0.06, -0.01, _r[:, 1])
_yf = coef[0] + coef[1] * _r[:, 0] ** 2 + coef[2] * _r[:, 2] + coef[3] * _r[:, 2] ** 2 + coef[4] * _r[:, 0] ** 2 * _r[:, 2] + coef[5] * _r[:, 0] ** 4
_cav = (_fm > 0.4) & (_r[:, 1] > _yf - 0.004) & (_r[:, 1] < 0.11)
_co[_cav, 1] = (_yf[_cav] - 0.004) * FS + ec[1]
body.data.vertices.foreach_set("co", _co.ravel()); body.data.update()
print("cavidade achatada", int(_cav.sum()))
mesh_lap(body, _fm, 60)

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
    Pc = np.zeros(n * 3); ob.data.vertices.foreach_get("co", Pc)
    N = np.zeros(n * 3); ob.data.vertices.foreach_get("normal", N)
    return Pc.reshape(-1, 3), N.reshape(-1, 3)


# --------- parâmetros por osso: (espaço entre colunas, comprimento da placa, tipo) tipo 0 placa, 1 anel, 2 fino
def bparam(n):
    if n.startswith(("index", "middle", "ring", "pinky", "thumb")): return 0.012, 0.022, 2
    if n.startswith("hand"): return 0.022, 0.035, 2
    if n.startswith("ball"): return 0.02, 0.03, 2
    if n.startswith("foot"): return 0.035, 0.05, 0
    if n.startswith(("spine_01", "spine_02", "pelvis")): return 0.075, 0.042, 1     # abdome segmentado
    if n.startswith("spine_03"): return 0.085, 0.085, 0
    if n.startswith("thigh"): return 0.060, 0.090, 0
    if n.startswith("calf"): return 0.055, 0.085, 0
    if n.startswith("upperarm"): return 0.050, 0.075, 0
    if n.startswith("lowerarm"): return 0.045, 0.065, 0
    if n.startswith("clavicle"): return 0.06, 0.07, 0
    if n.startswith("neck"): return 0.05, 0.022, 1
    return 0.06, 0.06, 0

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
    sp, seg, kind = bparam(n)
    ncol = max(3, int(round(2 * math.pi * rho / sp)))
    sdir = -np.sign(a[2]) if abs(a[2]) > 0.3 else 1.0      # telhas sobrepostas "para baixo" (ou para fora nos braços)
    binfo.append(dict(H=H, a=a, u=u, w=w, rho=rho, ncol=ncol, seg=seg, kind=kind, j=j, sdir=sdir))

EC = ec; eLv, eRv = np.array(eL), np.array(eR)
HEADJ = BONES.index("head"); NECKJ = BONES.index("neck_01")


def plates(Pp, bi, seed):
    """placas de quitina tipo telha: h (altura relativa), edge (dist. da borda), up (lado exposto da placa)."""
    H, a, u, w = bi["H"], bi["a"], bi["u"], bi["w"]
    d = Pp - H; t = d @ a; r = d - np.outer(t, a)
    th = np.arctan2(r @ w, r @ u)
    n = bi["ncol"]; colw = 2 * np.pi * bi["rho"] / n; seglen = bi["seg"]
    c = th / (2 * np.pi) * n + (fbm(Pp, 5.0, 3, seed) - 0.5) * (0.25 if bi["kind"] == 1 else 0.55)
    y = t / seglen + (fbm(Pp, 9.0, 2, seed + 3) - 0.5) * (0.35 if bi["kind"] == 1 else 0.5)
    ci = np.floor(c).astype(np.int64); cj = np.floor(y).astype(np.int64)
    F1 = np.full(len(Pp), 9.0); F2 = np.full(len(Pp), 9.0); ID = np.zeros(len(Pp), np.int64); DY = np.zeros(len(Pp))
    sy = 0.15 if bi["kind"] == 1 else 1.0          # anel: células largas e baixas
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            cx = ci + di; cy = cj + dj; key = (cx % n) + cy * 997 + bi["j"] * 1000003
            jx = hash1(key, seed); jy = hash1(key, seed + 1)
            dx = (cx + 0.2 + 0.6 * jx - c) * colw * (0.25 if bi["kind"] == 1 else 1.0)
            dy = (cy + 0.5 + 0.3 * (jy - 0.5) * sy - y) * seglen
            dd = np.sqrt(dx * dx + dy * dy)
            m1 = dd < F1
            F2 = np.where(m1, F1, np.minimum(F2, dd)); ID = np.where(m1, key, ID); DY = np.where(m1, dy, DY); F1 = np.where(m1, dd, F1)
    edge = (F2 - F1) * 0.5
    hk = hash1(ID, seed + 2)
    # posição dentro da placa ao longo da sobreposição (0 = lado escondido, 1 = borda exposta)
    up = np.clip(0.5 - DY * bi["sdir"] / (seglen * 0.9), 0, 1)
    return edge, up, hk, F1, colw


def fields(Pp, N, W):
    n = len(Pp)
    W2 = W ** 2; W2 /= np.maximum(W2.sum(1, keepdims=True), 1e-6)
    h = np.zeros(n); silver = np.zeros(n); tone = np.zeros(n); groove = np.zeros(n)
    for bi in binfo:
        j = bi["j"]; sel = W2[:, j] > 0.01
        if not sel.any(): continue
        edge, up, hk, F1, colw = plates(Pp[sel], bi, 17 + j)
        fw = 0.0022 if bi["kind"] == 2 else 0.0035
        step = smoothstep(0.0, fw, edge)                       # sulco entre placas
        hb = step * (0.35 + 0.65 * up ** 1.6)                  # telha: sobe até a borda exposta
        ew = 0.005 if bi["kind"] == 2 else 0.008               # faixa prateada na borda exposta
        sb = (1 - smoothstep(ew * 0.6, ew, edge)) * smoothstep(0.75, 0.95, up) * step
        sb = np.maximum(sb, (1 - smoothstep(0.0, fw * 1.4, edge)) * 0.0)
        gr = np.abs(np.sin(edge / 0.0065 * np.pi)) < 0.12      # estrias paralelas à borda (gravura)
        gr = gr & (edge > ew * 1.3) & (bi["kind"] != 2)
        ww = W2[sel, j]
        h[sel] += ww * hb; silver[sel] += ww * sb; tone[sel] += ww * hk; groove[sel] += ww * gr
    # ---------- máscara de quitina lisa (cabeça) ----------
    rel = (Pp - EC) / FS
    headw = W[:, HEADJ]
    x, z, y = rel[:, 0], rel[:, 2], rel[:, 1]
    ax = np.abs(x)
    hm = smoothstep(0.3, 0.7, headw)                           # cabeça inteira lisa (elmo-carapaça)
    # olhos compostos: elipsoides grandes nas laterais da frente
    eyes = np.zeros(n); facet = np.zeros(n)
    for e in (eLv, eRv):
        sx = np.sign(e[0])
        c0 = e + np.array([0.012 * sx * FS / 1.0, 0.004, 0.004])
        dd = (Pp - c0) / FS
        q = np.sqrt((dd[:, 0] / 0.034) ** 2 + (dd[:, 2] / 0.027) ** 2 + (np.maximum(dd[:, 1], 0) / 0.05) ** 2)
        m = np.clip(1 - q, 0, 1)
        eyes = np.maximum(eyes, m)
        # facetas hexagonais (bolinhas)
        g = (np.sin(dd[:, 0] / 0.0042 * np.pi) * np.sin(dd[:, 2] / 0.0042 * np.pi + 0.5 * np.sin(dd[:, 0] / 0.0042 * np.pi)))
        facet = np.where(m > 0, g, facet)
    eyemask = smoothstep(0.0, 0.15, eyes) * hm
    # sulco central e dois arcos prateados na testa (cristas de quitina)
    seam = np.exp(-(x / 0.0025) ** 2) * smoothstep(-0.07, -0.02, z) * hm
    browz = 0.040 - 0.25 * ax ** 1.3 * 6
    brow = np.exp(-((z - 0.036 + 1.6 * (ax - 0.03) ** 2 * 10) / 0.006) ** 2) * smoothstep(0.012, 0.03, ax) * (1 - smoothstep(0.065, 0.08, ax)) * hm * smoothstep(0.03, -0.01, y)
    # queixo em ponta: lâmina lisa
    chin = np.exp(-((z + 0.105) / 0.02) ** 2) * (1 - smoothstep(0.0, 0.03, ax)) * hm
    # ---------- deslocamento ----------
    AMP = 0.0065
    body_d = 0.0025 + AMP * (h - 0.55) - 0.0012 * groove
    head_d = 0.0030 + 0.0010 * (tone - 0.5) * 0 + 0.0016 * brow - 0.0012 * seam + 0.010 * eyes ** 0.6 + 0.0004 * facet * (eyes > 0)
    disp = body_d * (1 - hm) + head_d * hm
    # ---------- cor (linear) ----------
    v1 = fbm(Pp, 4.0, 3, 5); v2 = fbm(Pp, 30.0, 2, 6)
    deep = np.array([0.014, 0.012, 0.055]); mid = np.array([0.030, 0.030, 0.120]); vio = np.array([0.050, 0.026, 0.110])
    col = deep + (mid - deep) * np.clip(0.25 + 0.6 * tone + 0.3 * (v1 - 0.5), 0, 1)[:, None]
    col = col + (vio - col) * (smoothstep(0.55, 0.75, v1) * 0.6)[:, None]
    col = col * (0.75 + 0.45 * np.clip(h, 0, 1))[:, None] * (0.9 + 0.2 * v2[:, None])
    col = col * (1 - 0.45 * np.clip(groove, 0, 1))[:, None]
    silv = np.array([0.50, 0.53, 0.64]) * (0.85 + 0.3 * v2[:, None])
    sv = np.clip(silver, 0, 1) * (1 - hm)
    col = col + (np.array([0.075, 0.075, 0.20]) - col) * (sv * 0.8)[:, None]   # borda das placas do corpo: índigo claro (a prata fica nas cascas)
    # máscara: índigo liso, mais claro no topo, arcos prateados e sulco
    mcol = np.array([0.026, 0.026, 0.105]) * (0.85 + 0.3 * smoothstep(-0.05, 0.06, z))[:, None]
    mcol = mcol + (silv - mcol) * np.clip(brow * 1.4 + chin * 0.0, 0, 1)[:, None]
    mcol = mcol * (1 - 0.6 * seam)[:, None]
    col = col + (mcol - col) * hm[:, None]
    eyec = np.array([0.80, 0.82, 0.95]) * (0.75 + 0.25 * (facet > 0.2))[:, None]
    col = col + (eyec - col) * eyemask[:, None]
    emit = np.array([0.82, 0.86, 1.0])[None, :] * (eyemask * (1.4 + 1.6 * smoothstep(0.2, 0.7, eyes) * (0.7 + 0.3 * (facet > 0)))).reshape(-1, 1)
    return disp, np.clip(col, 0, 1), emit


Pb, Nb = coords(body)
disp, col, emit = fields(Pb, Nb, weights(body))
body.data.vertices.foreach_set("co", (Pb + Nb * disp[:, None]).ravel()); body.data.update()
for nm, arr in (("c_base", col), ("c_emit", emit)):
    at = body.data.color_attributes.new(nm, "FLOAT_COLOR", "POINT")
    rgba = np.concatenate([arr, np.ones((len(arr), 1))], 1).astype(np.float32)
    at.data.foreach_set("color", rgba.ravel())
print("Body", len(Pb), "disp", disp.min(), disp.max())
np.save(OUT + "eyes.npy", np.array([eL, eR]))
bpy.ops.wm.save_as_mainfile(filepath=OUT + "v_body.blend")
print("OK")
