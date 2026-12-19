"""VESSRA, a Andarilha das Dunas — corpo MakeHuman (dados CC0 via mh_loader) + rig game_engine + roupa modelada a
partir da malha do corpo (derivado de thallow_body.py). Salva out/vessra/v_geo.blend.

Objetos (filhos da armature "Vessra", modificador Armature):
  Vessra_Corpo    material vessra_tecido (roupa de tecido cru; botas/luvas/joelheiras de couro por albedo escuro)
  Vessra_Tiras    material vessra_couro  (tiras de couro curtido em camadas, braçadeiras, bolsinhas, cadarços)
  Vessra_Lenco    material vessra_lenco  (capuz de pano, capa curta de ombros, LENÇO longo atrás + tiras desfiadas)
  Vessra_Mascara  materiais vessra_veu (pano enrolado no rosto) + vessra_ambar (lentes dos óculos, emissão fraca)
  Vessra_Metal    material vessra_cobre  (aros dos óculos, respirador de 2 grades, fivelas, rebites, aros, fecho)
"""
import sys, os, math, json
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
sys.path.insert(0, "/home/ruina/work/scripts")
import mh_loader as L
from vessra_noise import fbm, smoothstep, hash1, vnoise

OUT = os.environ.get("VESSRA_OUT", "/home/ruina/work/out/vessra/")   # (17/12) pasta alternativa para testes
os.makedirs(OUT, exist_ok=True)
HEIGHT = 1.69                       # altura do corpo (o capuz leva a ~1,72 m)
rng = np.random.default_rng(7)

bpy.ops.wm.read_factory_settings(use_empty=True)
verts, uvs, faces = L.read_obj()
T = "macrodetails/"
L.apply_targets(verts, [
    (T + "universal-female-young-averagemuscle-minweight.target.gz", 0.55),
    (T + "universal-female-young-maxmuscle-minweight.target.gz", 0.20),
    (T + "universal-female-young-averagemuscle-averageweight.target.gz", 0.25),
    (T + "proportions/female-young-averagemuscle-averageweight-idealproportions.target.gz", 0.85),
    (T + "height/female-young-averagemuscle-averageweight-maxheight.target.gz", 0.25),
    ("breast/female-young-averagemuscle-averageweight-mincup-averagefirmness.target.gz", 0.6),
    ("torso/measure-waist-circ-decr.target.gz", 0.35),
    ("legs/l-lowerleg-muscle-incr.target.gz", 0.15), ("legs/r-lowerleg-muscle-incr.target.gz", 0.15),
    ("neck/measure-neck-circ-decr.target.gz", 0.25),
])
minz = min(L.conv(*verts[i])[2] for g, vi, _ in faces if g == "body" for i in vi)
for v in verts: v[1] -= minz * 10.0
maxz = max(L.conv(*verts[i])[2] for g, vi, _ in faces if g == "body" for i in vi)
SC = HEIGHT / maxz
for v in verts: v[0] *= SC; v[1] *= SC; v[2] *= SC
jc = lambda n: L.joint_center(verts, faces, n)
eL, eR = jc("joint-l-eye"), jc("joint-r-eye")

# ------------------------------------------------ suaviza orelhas/lábios e funde dedos dos pés (fica sob capuz/botas)
P0 = np.array([L.conv(*v) for v in verts])
UVa = np.array(uvs)
bfaces = [(vi, ti) for g, vi, ti in faces if g == "body"]
vuv = np.zeros((len(P0), 2)); used = np.zeros(len(P0), bool)
Es = set()
for vi, ti in bfaces:
    used[vi] = True
    for a, t in zip(vi, ti): vuv[a] = UVa[t]
    for k in range(len(vi)):
        a, b = vi[k], vi[(k + 1) % len(vi)]; Es.add((min(a, b), max(a, b)))
E0 = np.array(sorted(Es))
from PIL import Image
def uvmask(fname):
    im = np.asarray(Image.open(f"{L.DATA}/textures/{fname}").convert("L"), dtype=np.float64) / 255.0
    h, w = im.shape
    x = np.clip((vuv[:, 0] * (w - 1)).astype(int), 0, w - 1); y = np.clip(((1 - vuv[:, 1]) * (h - 1)).astype(int), 0, h - 1)
    return im[y, x]
deg0 = np.bincount(E0.ravel(), minlength=len(P0)).astype(float); deg0[deg0 == 0] = 1
def lap0(P, m, it, lam=0.5):
    for _ in range(it):
        acc = np.zeros_like(P)
        np.add.at(acc, E0[:, 0], P[E0[:, 1]]); np.add.at(acc, E0[:, 1], P[E0[:, 0]])
        P = P + lam * m[:, None] * (acc / deg0[:, None] - P)
    return P
P0 = lap0(P0, np.clip(uvmask("mpfb_ears.jpg") * 1.5, 0, 1) * used, 260)
_wj = json.load(open(f"{L.DATA}/rigs/standard/weights.game_engine.json"))["weights"]
toe = np.zeros(len(P0))
for bn in ("ball_l", "ball_r"):
    for vi, wt in _wj[bn]: toe[vi] = max(toe[vi], wt)
P0 = lap0(P0, np.clip(toe * 1.6, 0, 1) * used, 160)
def unconv(p): return [p[0] * 10.0, p[2] * 10.0, -p[1] * 10.0]
verts2 = [list(v) for v in verts]
for i in np.where(used)[0]: verts2[i] = unconv(P0[i])

body = L.build_mesh("Vessra_Corpo", verts2, uvs, faces, {"body"})
arm = L.build_rig(verts, faces)
arm.name = "Vessra"; arm.data.name = "Vessra"
# ossos da cauda da capa (posição provisória; reposicionados depois que a cauda existe). Recebem "gravidade" no anim.
bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="EDIT")
_eb = arm.data.edit_bones; _par = _eb["spine_03"]
for _i, _n in enumerate(("capa_1", "capa_2")):
    _b = _eb.new(_n); _b.head = (0, 0.15, 1.2 - 0.3 * _i); _b.tail = (0, 0.15, 0.9 - 0.3 * _i)
    _b.parent = _par if _i == 0 else _eb["capa_1"]; _b.use_connect = _i == 1; _b.use_deform = True
bpy.ops.object.mode_set(mode="OBJECT")
L.apply_weights(body, arm)
bm = bmesh.new(); bm.from_mesh(body.data)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
bm.to_mesh(body.data); bm.free()
for p in body.data.polygons: p.use_smooth = True
bpy.context.view_layer.objects.active = body
s = body.modifiers.new("Sub", "SUBSURF"); s.levels = 1; s.render_levels = 1; s.uv_smooth = "NONE"
body.modifiers.move(len(body.modifiers) - 1, 0)
bpy.ops.object.modifier_apply(modifier="Sub")

BONES = [b.name for b in arm.data.bones]
BI = {n: i for i, n in enumerate(BONES)}
BH = {b.name: Vector(b.head_local) for b in arm.data.bones}
BT = {b.name: Vector(b.tail_local) for b in arm.data.bones}


# ================================================================ utilidades
def coords(ob):
    n = len(ob.data.vertices)
    P = np.zeros(n * 3); ob.data.vertices.foreach_get("co", P)
    return P.reshape(-1, 3)


def set_coords(ob, P):
    ob.data.attributes["position"].data.foreach_set("vector", np.asarray(P, np.float32).ravel())
    ob.data.update()


def vnormals(ob):
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.normal_update(); bm.verts.ensure_lookup_table()
    N = np.array([tuple(v.normal) for v in bm.verts]); bm.free()
    return N


def weights(ob):
    n = len(ob.data.vertices); W = np.zeros((n, len(BONES)), np.float32)
    gi = {vg.index: BI[vg.name] for vg in ob.vertex_groups if vg.name in BI}
    for v in ob.data.vertices:
        for g in v.groups:
            j = gi.get(g.group)
            if j is not None: W[v.index, j] = g.weight
    return W


def set_weights(ob, W):
    for vg in list(ob.vertex_groups): ob.vertex_groups.remove(vg)
    W = W / np.maximum(W.sum(1, keepdims=True), 1e-6)
    for j, n in enumerate(BONES):
        idx = np.where(W[:, j] > 0.004)[0]
        if not len(idx): continue
        vg = ob.vertex_groups.new(name=n)
        for i in idx: vg.add([int(i)], float(W[i, j]), "REPLACE")


def edges_of(ob):
    E = np.zeros(len(ob.data.edges) * 2, np.int64); ob.data.edges.foreach_get("vertices", E)
    return E.reshape(-1, 2)


def boundary_mask(ob):
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.verts.ensure_lookup_table()
    m = np.array([v.is_boundary for v in bm.verts]); bm.free(); return m


def taubin(ob, it, lam=0.5, mu=-0.53, pin=None, mask=None):
    P = coords(ob); E = edges_of(ob)
    deg = np.bincount(E.ravel(), minlength=len(P)).astype(float); deg[deg == 0] = 1
    m = np.ones(len(P)) if mask is None else mask.astype(float)
    if pin is not None: m = m * (~pin)
    for _ in range(it):
        for k in (lam, mu):
            acc = np.zeros_like(P)
            np.add.at(acc, E[:, 0], P[E[:, 1]]); np.add.at(acc, E[:, 1], P[E[:, 0]])
            P = P + k * m[:, None] * (acc / deg[:, None] - P)
    set_coords(ob, P)


def lap_region(ob, m, it, lam=0.5):
    P = coords(ob); E = edges_of(ob)
    deg = np.bincount(E.ravel(), minlength=len(P)).astype(float); deg[deg == 0] = 1
    for _ in range(it):
        acc = np.zeros_like(P)
        np.add.at(acc, E[:, 0], P[E[:, 1]]); np.add.at(acc, E[:, 1], P[E[:, 0]])
        P = P + lam * m[:, None] * (acc / deg[:, None] - P)
    set_coords(ob, P)


def smooth_weights(ob, W, it=6):
    E = edges_of(ob)
    deg = np.bincount(E.ravel(), minlength=len(W)).astype(float); deg[deg == 0] = 1
    for _ in range(it):
        acc = np.zeros_like(W)
        np.add.at(acc, E[:, 0], W[E[:, 1]]); np.add.at(acc, E[:, 1], W[E[:, 0]])
        W = 0.5 * W + 0.5 * acc / deg[:, None]
    return W


def dup_faces(src, sel, name):
    ob = src.copy(); ob.data = src.data.copy(); ob.name = name; ob.data.name = name
    bpy.context.scene.collection.objects.link(ob)
    for m in list(ob.modifiers): ob.modifiers.remove(m)
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not sel[f.index]], context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(ob.data); bm.free()
    ob.parent = None
    return ob


def solidify(ob, th, off=-1.0):
    bpy.context.view_layer.objects.active = ob
    m = ob.modifiers.new("Sol", "SOLIDIFY"); m.thickness = th; m.offset = off; m.use_even_offset = False
    m.use_quality_normals = False
    bpy.ops.object.modifier_apply(modifier="Sol")


def subsurf(ob, lv):
    bpy.context.view_layer.objects.active = ob
    m = ob.modifiers.new("Sub", "SUBSURF"); m.levels = lv; m.render_levels = lv
    bpy.ops.object.modifier_apply(modifier="Sub")


def join(objs, name):
    objs = [o for o in objs if o is not None]
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; o.name = name; o.data.name = name
    return o


def mesh_from(name, V, F):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], [tuple(f) for f in F]); me.update()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    for p in me.polygons: p.use_smooth = True
    return ob


def poly_info(ob, W):
    n = len(ob.data.polygons)
    C = np.zeros(n * 3); ob.data.polygons.foreach_get("center", C); C = C.reshape(-1, 3)
    dom = np.zeros(n, np.int64)
    for p in ob.data.polygons:
        dom[p.index] = int(np.argmax(W[list(p.vertices)].sum(0)))
    return C, dom


def bone_t(C, bn):
    h, t = np.array(BH[bn]), np.array(BT[bn]); a = t - h; ln = np.linalg.norm(a); a /= ln
    return ((C - h) @ a) / ln, a, ln


def bisect_band(ob, co, no, half):
    """mantém só a faixa |(p-co)·no| <= half (cortes limpos por planos)."""
    bm = bmesh.new(); bm.from_mesh(ob.data)
    no = Vector(no).normalized(); co = Vector(co)
    g = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=g, plane_co=co + no * half, plane_no=no, clear_outer=True)
    g = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=g, plane_co=co - no * half, plane_no=no, clear_inner=True)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(ob.data); bm.free()


def offset_normal(ob, d):
    P = coords(ob); N = vnormals(ob)
    d = np.broadcast_to(np.asarray(d, float), (len(P),))
    set_coords(ob, P + N * d[:, None])


def paint(ob, col, name="alb"):
    col = np.asarray(col, np.float32)
    if name in ob.data.color_attributes: ob.data.color_attributes.remove(ob.data.color_attributes[name])
    at = ob.data.color_attributes.new(name, "FLOAT_COLOR", "POINT")
    rgba = np.concatenate([col, np.ones((len(col), 1), np.float32)], 1)
    at.data.foreach_set("color", rgba.ravel())


# ---------------------------------------------------------------- dados do corpo
_P = coords(body); _W = weights(body)
_hw = smoothstep(0.4, 0.9, _W[:, BI["head"]])
_hc = np.array(BH["head"]) + np.array([0, 0.01, 0.07])
_fr = smoothstep(-0.06, -0.10, _P[:, 1])          # rosto (sob a máscara) encolhe menos
_P = _P + (_hc - _P) * (0.035 * _hw * (1 - 0.6 * _fr))[:, None]   # (17/12) sem capuz: quase sem encolher
set_coords(body, _P)
PB_ = coords(body); NB = vnormals(body); WB = weights(body)
CB, DOMB = poly_info(body, WB)
NBP = len(body.data.polygons)
EC = (np.array(eL) + np.array(eR)) / 2
FS = (eL.x - eR.x) / 0.0726
neck_z = BH["neck_01"].z; head_z = BH["head"].z
chest_z = BH["spine_03"].z
TORSO = {BI[n] for n in ("pelvis", "spine_01", "spine_02", "spine_03", "clavicle_l", "clavicle_r", "neck_01")}
KD = KDTree(len(PB_))
for i, p in enumerate(PB_): KD.insert(p, i)
KD.balance()
# BVH do tronco/ombros para o manto e a capa
def bvh_of(sel_poly):
    vs = [tuple(p) for p in PB_]
    ps = [tuple(p.vertices) for p in body.data.polygons if sel_poly[p.index]]
    return BVHTree.FromPolygons(vs, ps)


def near_weights(P, allow=None, k=6):
    W = np.zeros((len(P), len(BONES)), np.float32)
    for i, p in enumerate(P):
        acc = np.zeros(len(BONES), np.float32); tw = 0
        for co, j, d in KD.find_n(Vector(p), k):
            w = 1.0 / (d + 0.01); acc += WB[j] * w; tw += w
        W[i] = acc / tw
    if allow is not None:
        keep = np.zeros(len(BONES), bool); keep[[BI[n] for n in allow]] = True
        W[:, ~keep] = 0
        z = W.sum(1) < 1e-4
        if z.any(): W[z, BI[allow[0]]] = 1
    return W


print("corpo", len(PB_), "verts; olhos", eL, eR, "pescoço z", neck_z)

# ================================================================ 1) MÁSCARA DE OSSO
rel = (CB - EC) / FS
ellp = np.sqrt((rel[:, 0] / 0.072) ** 2 + ((rel[:, 2] + 0.02) / 0.098) ** 2)
front = rel[:, 1] < 0.025
headish = np.isin(DOMB, [BI["head"], BI["neck_01"]])
mask_sel = headish & front & (ellp < 1.06)
mask = dup_faces(body, mask_sel, "Vessra_Mascara")
Pm = coords(mask)
r = (Pm - EC) / FS
deye = np.minimum(np.linalg.norm(Pm - np.array(eL), axis=1), np.linalg.norm(Pm - np.array(eR), axis=1)) / FS
fs_ = (deye > 0.025) & ~((np.abs(r[:, 0]) < 0.032) & (r[:, 2] < 0.005) & (r[:, 2] > -0.10))
X_, Z_ = r[fs_, 0], r[fs_, 2]
A_ = np.stack([np.ones_like(X_), X_ ** 2, Z_, Z_ ** 2, X_ ** 2 * Z_, X_ ** 4, Z_ ** 3], 1)
coef, *_ = np.linalg.lstsq(A_, r[fs_, 1], rcond=None)
X_, Z_ = r[:, 0], r[:, 2]
yfit = np.stack([np.ones_like(X_), X_ ** 2, Z_, Z_ ** 2, X_ ** 2 * Z_, X_ ** 4, Z_ ** 3], 1) @ coef
bnd_ = boundary_mask(mask)
ellm = np.sqrt((X_ / 0.072) ** 2 + ((Z_ + 0.02) / 0.098) ** 2)
wfit = 1 - smoothstep(0.9, 1.06, ellm)
Pm[:, 1] = Pm[:, 1] + (np.minimum(yfit, r[:, 1] + 0.004) * FS + EC[1] - Pm[:, 1]) * wfit
set_coords(mask, Pm)
taubin(mask, 6, pin=bnd_)
Pm = coords(mask); Nm = vnormals(mask)
r = (Pm - EC) / FS; x, z = r[:, 0], r[:, 2]; ax = np.abs(x)
ell = np.sqrt((x / 0.072) ** 2 + ((z + 0.02) / 0.098) ** 2)
# pano enrolado: voltas diagonais sobrepostas (degraus), dobras, borda de cada volta; sem pele, sem fendas
wr = (z + 0.18 * x) / 0.028
step = (wr - np.floor(wr)); edge_ = np.exp(-(step / 0.12) ** 2)
fold = np.sin(x * 140 + 6 * fbm(Pm, 30.0, 2, 7)) * 0.5 + 0.5
disp = 0.0075 + 0.0022 * step - 0.0010 * edge_ + 0.0006 * fold * smoothstep(-0.02, -0.10, z)
disp += 0.0005 * (fbm(Pm, 120.0, 3, 5) - 0.5)
disp *= 1 - 0.35 * smoothstep(0.85, 1.05, ell)
set_coords(mask, Pm + Nm * disp[:, None])
v1 = fbm(Pm, 40.0, 4, 11); v2 = fbm(Pm, 200.0, 3, 12)
veu_c = np.array([0.20, 0.135, 0.075]) * (0.85 + 0.3 * v1[:, None]) * (0.92 + 0.16 * v2[:, None])
veu_c = veu_c * (1 - 0.45 * edge_[:, None])
paint(mask, veu_c)
paint(mask, np.zeros((len(Pm), 3)), "emi")
mask.data.materials.clear()
for mn in ("vessra_veu", "vessra_ambar"): mask.data.materials.append(bpy.data.materials.new(mn))
for p in mask.data.polygons: p.material_index = 0
solidify(mask, 0.004)

# ================================================================ 2) CAPUZ com bico caído para trás
hood_sel = headish & ~(front & (ellp < 1.0))   # (17/12) turbante: rosto inteiro aberto
collar = np.isin(DOMB, list(TORSO)) & (CB[:, 2] > neck_z - 0.035) & (np.abs(CB[:, 0]) < 0.13)
hood_sel = hood_sel | collar
hood = dup_faces(body, hood_sel, "Hood")
taubin(hood, 40)
_Ph = coords(hood); _Wh = weights(hood)
_c = np.array(BH["head"]) + np.array([0, 0.005, 0.06])
_d = _Ph - _c; _r = np.linalg.norm(_d, axis=1); _u = _d / _r[:, None]
_E = edges_of(hood)
_deg = np.bincount(_E.ravel(), minlength=len(_r)).astype(float); _deg[_deg == 0] = 1
_m = np.clip(_Wh[:, BI["head"]] * 1.6, 0, 1) * (~boundary_mask(hood))
_rs = _r.copy()
for _ in range(220):
    _acc = np.zeros_like(_rs); np.add.at(_acc, _E[:, 0], _rs[_E[:, 1]]); np.add.at(_acc, _E[:, 1], _rs[_E[:, 0]])
    _rs = _rs + 0.5 * _m * (_acc / _deg - _rs)
_rs = np.maximum(_rs, _r * 0.97)
set_coords(hood, _c + _u * _rs[:, None])
taubin(hood, 10)
Ph = coords(hood); Nh = vnormals(hood)
hc = np.array(BH["head"]) + np.array([0, 0.0, 0.07])
d = Ph - hc
rr = (Ph - EC) / FS
ellh = np.sqrt((rr[:, 0] / 0.072) ** 2 + ((rr[:, 2] + 0.02) / 0.098) ** 2)
fr = (rr[:, 1] < 0.03).astype(float)
top = smoothstep(-0.02, 0.10, d[:, 2])
back = smoothstep(-0.03, 0.08, d[:, 1])
off = 0.011 + 0.010 * top + 0.007 * back
# dobras radiais a partir do alto da cabeça
ang = np.arctan2(d[:, 0], d[:, 1])
fold = np.sin(ang * 7 + 3.0 * (fbm(Ph, 8.0, 2, 21) - 0.5)) * smoothstep(0.03, -0.08, d[:, 2])
off += 0.004 * fold
# borda da abertura: puxada para a frente e mais grossa (sombra funda sobre a máscara)
rim = np.exp(-((ellh - 1.0) / 0.10) ** 2) * fr
newP = Ph + Nh * off[:, None]
newP[:, 1] -= 0.005 * rim
newP[:, 2] += 0.006 * rim * smoothstep(0.0, 0.05, rr[:, 2])
# bico: o alto-trás escorre para trás/baixo como um capuz de ladino
pk = np.array([0.0, hc[1] + 0.07, hc[2] + 0.06])
w = np.exp(-np.sum(((Ph - pk) / np.array([0.075, 0.08, 0.075])) ** 2, 1))
w2 = np.exp(-np.sum(((Ph - pk - np.array([0, 0.03, -0.01])) / np.array([0.04, 0.05, 0.04])) ** 2, 1))
# (17/12) turbante: sem bico; voltas de pano diagonais (degraus) em vez de dobras radiais
_wv = (d[:, 2] + 0.45 * np.abs(d[:, 0]) - 0.25 * d[:, 1]) / 0.024
_st = _wv - np.floor(_wv)
newP += Nh * (0.004 * _st)[:, None]
hood_wrap_edge = np.exp(-(_st / 0.14) ** 2)
set_coords(hood, newP)
solidify(hood, 0.008)
hfold = fold

# ================================================================ 3) MANTO CURTO (paramétrico, cai dos ombros) + CAUDA DA CAPA
shoulder_sel = np.isin(DOMB, list(TORSO) + [BI["upperarm_l"], BI["upperarm_r"]])
for s in "lr":
    t_, _, _ = bone_t(CB, "upperarm_" + s)
    shoulder_sel &= ~((DOMB == BI["upperarm_" + s]) & (t_ > 0.55))
BV_sh = bvh_of(shoulder_sel)
yc_spine = lambda zz: np.interp(zz, [BH[n].z for n in ("pelvis", "spine_01", "spine_02", "spine_03", "neck_01")],
                                [BH[n].y for n in ("pelvis", "spine_01", "spine_02", "spine_03", "neck_01")])
z_top = neck_z - 0.012
NS, NR = 72, 14
th = np.linspace(0, 2 * np.pi, NS, endpoint=False)
# ângulo 0 = frente (-Y); comprimento do manto por ângulo: frente/trás mais compridos, lados (braços) mais curtos
def cape_len(a):
    c = np.cos(a)
    base = 0.12 + 0.05 * c * c + 0.05 * (c < 0) * c * c
    tat = 0.045 * np.abs(((a * 9 / (2 * np.pi)) % 1.0) - 0.5) * 2         # pontas esfarrapadas
    nz = 0.03 * (vnoise(np.stack([np.cos(a) * 3, np.sin(a) * 3, np.zeros_like(a)], 1), 4) - 0.5)
    return base + tat + nz
Lc = cape_len(th)
V = np.zeros((NR, NS, 3)); prevR = np.zeros(NS)
for k in range(NR):
    t = k / (NR - 1)
    for j, a in enumerate(th):
        zz = z_top - t * Lc[j] - 0.01 * t
        dirv = Vector((math.sin(a), -math.cos(a), 0.0))
        cen = Vector((0.0, float(yc_spine(zz)), zz))
        hit = BV_sh.ray_cast(cen + dirv * 0.7, -dirv, 0.8)
        rh = ((hit[0] - cen).length if hit[0] is not None else 0.10)
        rad = rh + 0.022 + 0.012 * t
        if k > 0: rad = max(rad, prevR[j] + 0.004)              # pano cai, não abraça o peito
        rad += 0.010 * t * math.sin(a * 13 + 1.7 * math.sin(a * 3)) # dobras
        prevR[j] = rad if k > 0 else rh + 0.022
        V[k, j] = (cen + dirv * rad)[:]
Fm = []
for k in range(NR - 1):
    for j in range(NS):
        j2 = (j + 1) % NS
        Fm.append((k * NS + j, k * NS + j2, (k + 1) * NS + j2, (k + 1) * NS + j))
mantle = mesh_from("Mantle", V.reshape(-1, 3), Fm)
Wm = near_weights(V.reshape(-1, 3), allow=["spine_03", "spine_02", "neck_01", "clavicle_l", "clavicle_r", "upperarm_l", "upperarm_r"])
# perto do braço: segue mais o braço; no meio da frente/costas: só tronco
side = np.abs(np.sin(np.tile(th, NR)))
for s in "lr":
    Wm[:, BI["upperarm_" + s]] *= 0.4 + 0.9 * side
Wm = smooth_weights(mantle, Wm, 8)
mantle_hem = [(NR - 1) * NS + j for j in range(NS)]
mantle_tips = [j for j in range(NS) if Lc[j] >= Lc[(j - 1) % NS] and Lc[j] >= Lc[(j + 1) % NS]]

# cauda da capa (atrás, até o meio da coxa, rasgada em tiras)
BV_back = bvh_of(np.isin(DOMB, list(TORSO) + [BI["thigh_l"], BI["thigh_r"]]))
NU, NV_ = 22, 22
z0c = z_top - 0.03; zend = 0.16                  # (17/12) xale: cauda quase até o chão
uu = np.linspace(-1, 1, NU)
def tail_len(u):
    tat = 0.10 * np.abs(((u * 2.5 + 0.5) % 1.0) - 0.5) * 2
    return (z0c - zend) + tat + 0.04 * (vnoise(np.stack([u * 4, np.zeros_like(u), np.ones_like(u)], 1), 9) - 0.5) - 0.03 * u * u
Lt = tail_len(uu)
Vt = np.zeros((NV_, NU, 3)); prevY = np.full(NU, -9.0)
for k in range(NV_):
    t = k / (NV_ - 1)
    for j, u in enumerate(uu):
        zz = z0c - t * Lt[j]
        xx = u * (0.095 + 0.09 * t) + 0.03 * math.sin(t * 2.2)
        hit = BV_back.ray_cast(Vector((xx, 0.8, zz)), Vector((0, -1, 0)), 1.2)
        y = (hit[0].y + 0.03 + 0.03 * t * t) if hit[0] is not None else prevY[j] + 0.004
        y = max(y, prevY[j] + 0.002 * (k > 0))
        prevY[j] = y
        y += 0.012 * t * math.sin(u * math.pi * 4.5 + 0.5)
        Vt[k, j] = (xx, y, zz)
Ft = [(k * NU + j, k * NU + j + 1, (k + 1) * NU + j + 1, (k + 1) * NU + j) for k in range(NV_ - 1) for j in range(NU - 1)]
tail = mesh_from("Tail", Vt.reshape(-1, 3), Ft)
Pt = Vt.reshape(-1, 3)
Wt = np.zeros((len(Pt), len(BONES)), np.float32)
zz = Pt[:, 2]
z3, z2, z1, zp = BH["spine_03"].z, BH["spine_02"].z, BH["spine_01"].z, BH["pelvis"].z
Wt[:, BI["spine_03"]] = smoothstep(z2, z3 + 0.05, zz)
Wt[:, BI["spine_02"]] = np.clip(1 - np.abs(zz - z2) / (z3 - z2 + 0.04), 0, 1) * (zz < z3 + 0.05)
Wt[:, BI["spine_01"]] = np.clip(1 - np.abs(zz - z1) / (z2 - z1 + 0.04), 0, 1)
Wt[:, BI["pelvis"]] = smoothstep(z1, zp, zz) + 0.01
# cauda presa no alto ao spine_03; do 1/5 para baixo passa a seguir capa_1 e, na metade de baixo, capa_2
_tk = np.repeat(np.arange(NV_) / (NV_ - 1), NU)
_c1 = smoothstep(0.08, 0.30, _tk); _c2 = smoothstep(0.42, 0.68, _tk)
Wt *= (1 - _c1)[:, None]
Wt[:, BI["capa_1"]] = _c1 * (1 - _c2); Wt[:, BI["capa_2"]] = _c1 * _c2
_yb = float(np.median(Vt[2, :, 1])); _z1 = float(Vt[2, NU // 2, 2]); _zm = float(Vt[NV_ // 2, NU // 2, 2]); _ze = float(Vt[-1, NU // 2, 2])
_ym = float(np.median(Vt[NV_ // 2, :, 1])); _ye = float(np.median(Vt[-1, :, 1]))
bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="EDIT")
_eb = arm.data.edit_bones
_eb["capa_1"].head = (0, _yb, _z1); _eb["capa_1"].tail = (0, _ym, _zm); _eb["capa_2"].tail = (0, _ye, _ze - 0.15)
bpy.ops.object.mode_set(mode="OBJECT")
print("capa ossos", (_yb, _z1), (_ym, _zm), (_ye, _ze))
tail_hem = [(NV_ - 1) * NU + j for j in range(NU)]
tail_tips = [j for j in range(NU) if Lt[j] >= Lt[max(0, j - 1)] and Lt[j] >= Lt[min(NU - 1, j + 1)]]


# ---------------------------------------------------------------- fiapos de sombra (tubos afinando, curvos como fumaça)
def tendril(p0, d0, length, r0, seed, drift, curl):
    """fiapo sinuoso: cai na direção d0 e vai sendo levado por 'drift' (para trás), ondulando como fumaça."""
    rs = np.random.default_rng(seed)
    ns, nr = 16, 6
    pts = []; p = np.array(p0, float); d0 = np.array(d0, float); d0 /= np.linalg.norm(d0)
    dr = np.array(drift, float)
    perp = np.cross(d0, [0, 1.0, 0]); perp = perp / max(np.linalg.norm(perp), 1e-6)
    seg = length / ns
    ph = rs.uniform(0, 6.28); fq = rs.uniform(6.0, 9.0)
    for i in range(ns + 1):
        pts.append(p.copy())
        t = i / ns
        bd = d0 + dr * (1.7 * t)
        bd /= np.linalg.norm(bd)
        wv = perp * math.sin(ph + t * fq) * curl * 0.7 + np.array([0, 0.25, 0]) * math.cos(ph + t * fq) * curl
        dvec = bd + wv; dvec /= np.linalg.norm(dvec)
        p = p + dvec * seg
    pts = np.array(pts)
    V, F = [], []
    for i, c in enumerate(pts):
        t = i / ns
        tg = pts[min(i + 1, ns)] - pts[max(i - 1, 0)]; tg /= np.linalg.norm(tg)
        a = np.cross(tg, [0.3, 0.2, 0.9]); a /= np.linalg.norm(a); b = np.cross(tg, a)
        rad = r0 * (1 - t) ** 0.9 + 0.0012
        for k in range(nr):
            q = 2 * math.pi * k / nr
            V.append(c + (a * math.cos(q) * 1.7 + b * math.sin(q) * 0.32) * rad)
    for i in range(ns):
        for k in range(nr):
            k2 = (k + 1) % nr
            F.append((i * nr + k, i * nr + k2, (i + 1) * nr + k2, (i + 1) * nr + k))
    F.append(tuple(ns * nr + k for k in range(nr))[::-1])
    return np.array(V), F


tend_V, tend_F, tend_W = [], [], []
def add_tendril(p0, d0, length, r0, seed, drift, curl, wrow):
    Vv, Ff = tendril(p0, d0, length, r0, seed, drift, curl)
    base = sum(len(v) for v in tend_V)
    tend_V.append(Vv); tend_F.extend([tuple(i + base for i in f) for f in Ff])
    tend_W.append(np.repeat(wrow[None, :], len(Vv), 0))


Pm_ = V.reshape(-1, 3)
for n_, j in enumerate(mantle_tips):
    vi = mantle_hem[j]; a = th[j]
    out = np.array([math.sin(a), -math.cos(a), 0]) * 0.5
    if n_ % 2: continue
    add_tendril(Pm_[vi], [out[0], out[1], -1.0], 0.04 + 0.04 * hash1(n_, 3), 0.008, 100 + n_,
                [out[0] * 0.3, 0.5, 0.1], 0.3, Wm[vi])
for n_, j in enumerate(tail_tips):
    vi = tail_hem[j]
    for kk in range(2):
        add_tendril(Pt[vi] + np.array([0.012 * (kk - 0.5), 0, 0]), [uu[j] * 0.3 + 0.2 * (kk - 0.5), 0.3, -1.0],
                    0.20 + 0.18 * hash1(n_ * 2 + kk, 5), 0.013, 200 + n_ * 2 + kk, [uu[j] * 0.25, 1.0, 0.15], 0.45, Wt[vi])
tend = mesh_from("Tendrils", np.concatenate(tend_V, 0), tend_F)
Wtd = np.concatenate(tend_W, 0)
NAVY = np.array([0.40, 0.29, 0.16]); SMOKE = np.array([0.56, 0.45, 0.30])
_tt = np.concatenate([np.repeat(np.arange(len(v) // 6) / (len(v) // 6 - 1), 6) for v in tend_V])
_g = smoothstep(0.35, 0.95, _tt)
paint(tend, NAVY + (SMOKE - NAVY) * _g[:, None])
for _o in (hood, mantle, tail):
    _P = coords(_o); _v1 = fbm(_P, 20.0, 4, 31); _v2 = fbm(_P, 90.0, 3, 32)
    paint(_o, NAVY * (0.8 + 0.45 * _v1[:, None]) * (0.92 + 0.16 * _v2[:, None]))

for ob_, Wx in ((mantle, Wm), (tail, Wt)):
    set_weights(ob_, Wx)
    solidify(ob_, 0.006)
    subsurf(ob_, 1)
set_weights(tend, Wtd)
subsurf(tend, 1)
hood_W = weights(hood); set_weights(hood, hood_W)
# (17/12) turbante: cor das voltas (borda de cada volta mais escura) e ponto do nó dos locs no alto-trás
_Ph = coords(hood); _dh = _Ph - hc
_wv = (_dh[:, 2] + 0.45 * np.abs(_dh[:, 0]) - 0.25 * _dh[:, 1]) / 0.024; _st = _wv - np.floor(_wv)
_v1 = fbm(_Ph, 30.0, 3, 33)
paint(hood, np.array([0.30, 0.26, 0.20]) * (0.85 + 0.3 * _v1[:, None]) * (1 - 0.45 * np.exp(-(_st / 0.14) ** 2))[:, None])
_dirk = np.array([0.0, 0.55, 0.84]); _dirk /= np.linalg.norm(_dirk)
LOC_TIE = _Ph[np.argmax(_dh @ _dirk)] + _dirk * 0.006
LOC_HC = hc.copy(); LOC_HOODP = _Ph.copy()
sombra = join([hood, mantle, tail, tend], "Vessra_Lenco")
# cor: azul-negro profundo, mais escuro nos vales das dobras, fiapos clareando para um azul-fumaça nas pontas

# ================================================================ 4) TIRAS de couro (faixas cortadas por planos)
def band_bone(bn, t0, half, tilt=(0, 0, 0), offs=0.006, name="band", allow_doms=None):
    tt, a, ln = bone_t(CB, bn)
    doms = [BI[bn]] + [BI[x] for x in (allow_doms or [])]
    sel = np.isin(DOMB, doms) & (np.abs(tt - t0) < (half / ln + 0.12))
    ob = dup_faces(body, sel, name)
    co = Vector(BH[bn]) + Vector(a) * (t0 * ln)
    no = (Vector(a) + Vector(tilt)).normalized()
    bisect_band(ob, co, no, half)
    taubin(ob, 3)
    offset_normal(ob, offs)
    return ob


def band_plane(co, no, half, doms, offs=0.007, name="band", extra=None):
    no_ = np.array(no, float); no_ /= np.linalg.norm(no_)
    dd = (CB - np.array(co)) @ no_
    sel = np.isin(DOMB, doms) & (np.abs(dd) < half + 0.03)
    if extra is not None: sel &= extra
    ob = dup_faces(body, sel, name)
    bisect_band(ob, co, no_, half)
    taubin(ob, 3)
    offset_normal(ob, offs)
    return ob


bands = []
belt_z = BH["thigh_l"].z + 0.085
torso_doms = list(TORSO) + [BI["thigh_l"], BI["thigh_r"]]
bands.append(band_plane((0, 0, belt_z), (0, 0.12, 1), 0.026, torso_doms, 0.008, "belt"))
# (17/12) sem bandoleira (A/Bp ficam para a fivela do peito); peitoral nervurado
A = np.array(BT["clavicle_l"]) + np.array([-0.03, 0, 0.04]); Bp = np.array(BH["thigh_r"]) + np.array([-0.06, 0, 0.02])
bands.append(band_plane((0, 0, chest_z - 0.02), (0, 0.10, 1), 0.075, list(TORSO), 0.010, "peitoral", extra=(CB[:, 2] > belt_z + 0.05)))
for s in "lr":
    # (17/12) placas: coxal, ombreira, joelheira e caneleira
    bands.append(band_bone("thigh_" + s, 0.42, 0.080, (0, 0, 0), 0.009, "coxal"))
    bands.append(band_bone("upperarm_" + s, 0.16, 0.055, (0, 0, 0), 0.011, "ombreira", allow_doms=["clavicle_" + s]))
    bands.append(band_bone("calf_" + s, 0.05, 0.040, (0, 0, 0), 0.014, "joelho", allow_doms=["thigh_" + s]))
    bands.append(band_bone("calf_" + s, 0.55, 0.095, (0, 0, 0), 0.012, "caneleira"))
    # braçadeira grossa do antebraço
    bands.append(band_bone("lowerarm_" + s, 0.62, 0.075, (0, 0, 0), 0.010, "bracer"))
    bands.append(band_bone("foot_" + s, 0.45, 0.012, (0, 0, 0.5), 0.005, "instep", allow_doms=["ball_" + s]))
for b_ in bands: solidify(b_, 0.0035)


# bolsinhas no cinto (caixas arredondadas, aba, fecho)
def rounded_box(c, size, frame, name, flap=True):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    if flap:
        r_ = bmesh.ops.create_cube(bm, size=1.0)
        for v in r_["verts"]:
            v.co = Vector((v.co.x * size[0] * 1.08, v.co.y * size[1] * 1.15 - size[1] * 0.06, v.co.z * size[2] * 0.42 + size[2] * 0.33))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bv = ob.modifiers.new("B", "BEVEL"); bv.width = min(size) * 0.28; bv.segments = 2
    bpy.ops.object.modifier_apply(modifier="B")
    subsurf(ob, 1)
    M = Matrix(frame).to_4x4(); M.translation = Vector(c)
    ob.data.transform(M)
    for p in ob.data.polygons: p.use_smooth = True
    return ob


def surf_frame(p_dir_origin, ray_dir, bvh):
    hit = bvh.ray_cast(Vector(p_dir_origin), Vector(ray_dir), 2.0)
    n = hit[1]; up = Vector((0, 0, 1)); xa = up.cross(n).normalized(); za = n.cross(xa).normalized()
    return hit[0], Matrix((xa, -n, za)).transposed(), n


BV_all = bvh_of(np.ones(NBP, bool))
pouches = []; pouch_W = []
for k, (ang_, sz) in enumerate(((-55, (0.055, 0.03, 0.065)), (40, (0.05, 0.028, 0.06)), (150, (0.07, 0.03, 0.055)),
                                 (-125, (0.045, 0.026, 0.05)))):
    a = math.radians(ang_)
    dirv = Vector((math.sin(a), -math.cos(a), 0))
    org = Vector((0, float(yc_spine(belt_z)), belt_z - 0.035)) + dirv * 0.6
    hp, Fr, n = surf_frame(org, -dirv, BV_all)
    c = hp + n * (sz[1] * 0.9 + 0.009)
    ob = rounded_box(c, sz, Fr, "pouch%d" % k)
    pouches.append(ob); pouch_W.append(np.repeat(near_weights([tuple(hp)], allow=["pelvis"])[0:1], len(ob.data.vertices), 0))
# bolsinha na coxa direita (perto da câmera)
tt_, a_, ln_ = bone_t(np.zeros((1, 3)), "thigh_r")
c0 = Vector(BH["thigh_r"]) + (Vector(BT["thigh_r"]) - Vector(BH["thigh_r"])) * 0.44
hp, Fr, n = surf_frame(c0 + Vector((-0.5, -0.1, 0)), Vector((1, 0.2, 0)).normalized(), BV_all)
ob = rounded_box(hp + n * 0.03, (0.045, 0.025, 0.06), Fr, "pouch_thigh")
pouches.append(ob); pouch_W.append(np.repeat(near_weights([tuple(hp)], allow=["thigh_r"])[0:1], len(ob.data.vertices), 0))
for ob, Wp in zip(pouches, pouch_W): set_weights(ob, Wp)
tiras = join(bands + pouches, "Vessra_Tiras")
Pt_ = coords(tiras)
v1 = fbm(Pt_, 30.0, 4, 41); v2 = fbm(Pt_, 150.0, 3, 42)
# (17/12) placas cor de areia mais escura, com nervuras horizontais
_rib = np.exp(-((np.modf(np.abs(Pt_[:, 2]) / 0.020)[0] - 0.5) / 0.13) ** 2)
col = np.array([0.30, 0.25, 0.18]) * (0.8 + 0.4 * v1[:, None]) * (0.92 + 0.16 * v2[:, None]) * (1 - 0.40 * _rib)[:, None]
paint(tiras, col)

# ================================================================ 5) METAL: lâminas dos antebraços, fivelas, rebites, aros, fecho
metal_parts = []; metal_W = []
def add_metal(ob, Wrow):
    metal_parts.append(ob); metal_W.append(None if Wrow is None else np.repeat(Wrow[None, :], len(ob.data.vertices), 0))


def onehot(bn):
    w = np.zeros(len(BONES), np.float32); w[BI[bn]] = 1; return w


for s in "lr":
    sx = 1.0 if s == "l" else -1.0
    H0 = np.array(BH["lowerarm_" + s]); Hh = np.array(BH["hand_" + s])
    ax_ = Hh - H0; lnf = np.linalg.norm(ax_); ax_ /= lnf
    lat = np.array([sx, 0, 0.0]); lat = lat - lat.dot(ax_) * ax_; lat /= np.linalg.norm(lat)
    up_ = np.cross(ax_, lat); up_ /= np.linalg.norm(up_)
    # raio do antebraço ao longo do eixo (para assentar a lâmina sobre a braçadeira)
    sel = WB[:, BI["lowerarm_" + s]] > 0.5
    rrad = np.linalg.norm((PB_[sel] - H0) - np.outer((PB_[sel] - H0) @ ax_, ax_), axis=1)
    rf = float(np.median(rrad)) + 0.012
    nt, nv = 30, 6
    edge = lat + up_ * 0.75; edge /= np.linalg.norm(edge)
    Vb = []
    for i in range(nt):
        u = i / (nt - 1)                       # 0 = perto do punho, 1 = ponta atrás do cotovelo
        t = 0.92 - 1.42 * u
        hgt = 0.050 * (u ** 0.55) * ((1 - u) ** 0.6) * 1.7 + 0.004 * (1 - u)
        outw = 0.055 * max(0.0, -t) ** 1.4
        base = H0 + ax_ * (t * lnf) + edge * (rf + outw) + lat * (0.25 * outw)
        for j in range(nv):
            v = j / (nv - 1)
            thk = (0.0042 * (1 - v) ** 0.7 + 0.0006) * (1 - 0.6 * u)
            p = base + edge * (v * hgt) + ax_ * (0.012 * v * v * (0.3 + u))
            Vb.append(p + np.cross(ax_, edge) * thk); Vb.append(p - np.cross(ax_, edge) * thk)
    Fb = []
    S2 = 2 * nv
    for i in range(nt - 1):
        for j in range(nv - 1):
            a0 = i * S2 + 2 * j; a1 = a0 + 2; b0 = a0 + S2; b1 = a1 + S2
            Fb.append((a0, a1, b1, b0)); Fb.append((a0 + 1, b0 + 1, b1 + 1, a1 + 1))
        Fb.append((i * S2 + S2 - 2, i * S2 + S2 - 1, (i + 1) * S2 + S2 - 1, (i + 1) * S2 + S2 - 2))  # fio
        Fb.append((i * S2, (i + 1) * S2, (i + 1) * S2 + 1, i * S2 + 1))                               # costas
    Fb.append(tuple(range(0, S2, 2)) + tuple(range(S2 - 1, 0, -2)))
    # aros de prata nas pontas da braçadeira + rebites ao longo
    for t0 in (0.36, 0.88):
        rim_ = band_bone("lowerarm_" + s, t0, 0.006, (0, 0, 0), 0.0145, "rim")
        solidify(rim_, 0.003)
        add_metal(rim_, None)
    for t0 in (0.48, 0.62, 0.76):
        for side_ in (-1, 1):
            c = H0 + ax_ * (t0 * lnf) + (lat * 0.5 + up_ * side_ * 0.85) / np.linalg.norm(lat * 0.5 + up_ * side_ * 0.85) * (rf + 0.001)
            bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=5, radius=0.0042)
            me = bpy.data.meshes.new("rivet"); bm.to_mesh(me); bm.free()
            o = bpy.data.objects.new("rivet", me); bpy.context.scene.collection.objects.link(o)
            o.data.transform(Matrix.Translation(Vector(c)))
            add_metal(o, onehot("lowerarm_" + s))
# fivelas: cinto (frente), bandoleira (peito), coxas (lado de fora)
def buckle(p_origin, ray, size, allow):
    hp, Fr, n = surf_frame(p_origin, ray, BV_all)
    ob = rounded_box(hp + n * 0.014, size, Fr, "buckle", flap=False)
    add_metal(ob, near_weights([tuple(hp)], allow=allow)[0])
buckle((0, -0.6, belt_z), (0, 1, 0), (0.026, 0.006, 0.022), ["pelvis"])
mid = (A + Bp) / 2 + np.array([0, 0, 0.12])
buckle((mid[0], -0.6, mid[2]), (0, 1, 0), (0.022, 0.006, 0.02), ["spine_03", "spine_02"])
for s in "lr":
    sx = 1 if s == "l" else -1
    for t0 in (0.30, 0.58):
        c0 = Vector(BH["thigh_" + s]) + (Vector(BT["thigh_" + s]) - Vector(BH["thigh_" + s])) * t0
        buckle(tuple(c0 + Vector((sx * 0.5, -0.2, 0))), tuple(Vector((-sx, 0.4, 0)).normalized()), (0.016, 0.005, 0.014),
               ["thigh_" + s])
# fecho do manto: disco em crescente na garganta
zc = z_top - 0.035
hp, Fr, n = surf_frame((0, -0.6, zc), (0, 1, 0), BV_all)
ob = rounded_box(hp + n * 0.035, (0.024, 0.008, 0.024), Fr, "clasp", flap=False)
add_metal(ob, near_weights([tuple(hp)], allow=["spine_03", "neck_01"])[0])
for ob, Wm_ in zip(metal_parts, metal_W):
    if Wm_ is None: continue
    set_weights(ob, Wm_)
# ---- ÓCULOS (aros de cobre + lentes âmbar na máscara) e RESPIRADOR (2 grades redondas) — sobre o pano do rosto
BV_mask = BVHTree.FromObject(mask, bpy.context.evaluated_depsgraph_get())
def torus(c, n, R_, r_, nu=20, nv=6):
    n = Vector(n).normalized(); a_ = n.orthogonal().normalized(); b_ = n.cross(a_)
    V_, F_ = [], []
    for i in range(nu):
        u = 2 * math.pi * i / nu; d_ = a_ * math.cos(u) + b_ * math.sin(u)
        for j in range(nv):
            v = 2 * math.pi * j / nv
            V_.append(tuple(Vector(c) + d_ * (R_ + r_ * math.cos(v)) + n * (r_ * math.sin(v))))
    for i in range(nu):
        for j in range(nv):
            i2, j2 = (i + 1) % nu, (j + 1) % nv
            F_.append((i * nv + j, i2 * nv + j, i2 * nv + j2, i * nv + j2))
    return V_, F_
def disc(c, n, R_, dome, nu=20, nr=4):
    n = Vector(n).normalized(); a_ = n.orthogonal().normalized(); b_ = n.cross(a_)
    V_ = [tuple(Vector(c) + n * dome)]; F_ = []
    for k in range(1, nr + 1):
        rr_ = R_ * k / nr
        for i in range(nu):
            u = 2 * math.pi * i / nu
            V_.append(tuple(Vector(c) + (a_ * math.cos(u) + b_ * math.sin(u)) * rr_ + n * dome * (1 - (k / nr) ** 2)))
    for i in range(nu):
        F_.append((0, 1 + i, 1 + (i + 1) % nu))
    for k in range(nr - 1):
        for i in range(nu):
            i2 = (i + 1) % nu
            F_.append((1 + k * nu + i, 1 + (k + 1) * nu + i, 1 + (k + 1) * nu + i2, 1 + k * nu + i2))
    return V_, F_
def hit_face(px, pz):
    h = BV_mask.ray_cast(Vector((px, -0.6, pz)), Vector((0, 1, 0)), 1.5)
    return h[0], h[1]
# (17/12) visual novo: sem óculos e sem respirador (rosto à mostra)
for ob, Wm_ in zip(metal_parts, metal_W):
    if Wm_ is not None and not ob.vertex_groups: set_weights(ob, Wm_)
metal = join(metal_parts, "Vessra_Metal")
Pq = coords(metal)
v1 = fbm(Pq, 60.0, 3, 51)
paint(metal, np.array([0.62, 0.27, 0.11]) * (0.7 + 0.5 * v1[:, None]))
# (17/12) a máscara de pano também sai: o objeto só servia de apoio aos óculos
bpy.data.objects.remove(mask, do_unlink=True); mask = None

# ================================================================ 5b) BOTAS (casca do pé e da canela baixa, cano dobrado)
boot_parts = []
for s_ in "lr":
    tt_, _, _ = bone_t(CB, "calf_" + s_)
    sel = np.isin(DOMB, [BI["foot_" + s_], BI["ball_" + s_]]) | ((DOMB == BI["calf_" + s_]) & (tt_ > 0.46))
    ob = dup_faces(body, sel, "boot_" + s_)
    _Wb = weights(ob)
    lap_region(ob, np.clip(_Wb[:, BI["ball_" + s_]] * 2.0, 0, 1) * (~boundary_mask(ob)), 200)
    taubin(ob, 6, pin=boundary_mask(ob))
    Pb = coords(ob); Nb_ = vnormals(ob)
    ttb, _, _ = bone_t(Pb, "calf_" + s_)
    cuff = 0
    dd = 0.0055 + 0.006 * np.exp(-((ttb - 0.48) / 0.025) ** 2) * (ttb < 1.0)
    sole = Pb[:, 2] < 0.022
    Pb = Pb + Nb_ * dd[:, None]
    Pb[sole, 2] = np.minimum(Pb[sole, 2], 0.004)
    set_coords(ob, Pb)
    solidify(ob, 0.004)
    boot_parts.append(ob)
boots_ob = join(boot_parts, "boots")
Pbt = coords(boots_ob)
ttl = np.maximum(bone_t(Pbt, "calf_l")[0] * (Pbt[:, 0] > 0), bone_t(Pbt, "calf_r")[0] * (Pbt[:, 0] < 0))
vb = fbm(Pbt, 50.0, 3, 71)
bc = np.array([0.105, 0.060, 0.032]) * (0.8 + 0.4 * vb[:, None])
bc = bc * (1 - 0.5 * np.exp(-((ttl - 0.48) / 0.008) ** 2))[:, None]
bc = bc + (np.array([0.035, 0.022, 0.014]) - bc) * (Pbt[:, 2] < 0.012)[:, None]
paint(boots_ob, bc)

# ================================================================ 6) cor do TRAJE (corpo)
P = PB_; Wb = WB
v1 = fbm(P, 18.0, 4, 61); v2 = fbm(P, 120.0, 3, 62)
leather = np.array([0.36, 0.28, 0.18])
col = leather * (0.78 + 0.4 * v1[:, None]) * (0.92 + 0.16 * v2[:, None])
g = lambda *ns: sum(Wb[:, BI[n]] for n in ns)
torso_w = g("spine_01", "spine_02", "spine_03", "clavicle_l", "clavicle_r")
# acolchoado em losangos no tronco
q1 = np.sin((P[:, 2] + 0.35 * P[:, 0]) * 2 * np.pi / 0.05)
quilt = np.clip(np.exp(-(q1 + 1) * 5), 0, 1) * torso_w * (P[:, 2] > belt_z + 0.03)
# costuras ao longo dos membros
seam = np.zeros(len(P))
for bn in ("thigh_l", "thigh_r", "calf_l", "calf_r", "upperarm_l", "upperarm_r", "lowerarm_l", "lowerarm_r"):
    h, t_ = np.array(BH[bn]), np.array(BT[bn]); a = t_ - h; a /= np.linalg.norm(a)
    rr = (P - h) - np.outer((P - h) @ a, a)
    ref = np.array([0, -1.0, 0]); ref = ref - ref.dot(a) * a; ref /= np.linalg.norm(ref)
    ang = np.arctan2(rr @ np.cross(a, ref), rr @ ref)
    s_ = np.exp(-((np.abs(ang) - 1.65) / 0.06) ** 2)
    seam = np.maximum(seam, s_ * (Wb[:, BI[bn]] > 0.5))
boots = smoothstep(0.35, 0.8, g("foot_l", "foot_r", "ball_l", "ball_r") + g("calf_l", "calf_r") * smoothstep(0.30, 0.20, P[:, 2]))
gloves = smoothstep(0.4, 0.8, sum(Wb[:, BI[n]] for n in BONES if n.startswith(("hand", "thumb", "index", "middle", "ring", "pinky"))))
headw = smoothstep(0.3, 0.7, g("head", "neck_01"))
# joelheiras de couro mais claro
knee = np.zeros(len(P))
for s in "lr":
    kc = np.array(BH["calf_" + s]) + np.array([0, -0.045, 0.01])
    knee = np.maximum(knee, np.exp(-np.sum(((P - kc) / np.array([0.05, 0.035, 0.055])) ** 2, 1)))
# (17/12) macacão com nervuras horizontais no tronco, antebraços e coxas (placas de traje do deserto)
arms_w = g("lowerarm_l", "lowerarm_r") + g("thigh_l", "thigh_r") * 0.6
rib = np.exp(-((np.modf(np.abs(P[:, 2]) / 0.032)[0] - 0.5) / 0.09) ** 2)
ribs = rib * np.clip(torso_w + arms_w, 0, 1) * (P[:, 2] > belt_z + 0.02)
quilt = np.maximum(quilt * 0.4, ribs)
col = col * (1 - 0.40 * quilt[:, None]) * (1 - 0.45 * seam[:, None])
col = col + (np.array([0.105, 0.060, 0.032]) - col) * boots[:, None]
col = col + (np.array([0.11, 0.062, 0.03]) - col) * gloves[:, None]
col = col + (np.array([0.12, 0.068, 0.034]) - col) * (smoothstep(0.3, 0.6, knee) * 0.9)[:, None]
col = col + (np.array([0.20, 0.135, 0.075]) - col) * headw[:, None]
paint(body, col)
body.data.materials.clear()
body.data.materials.append(bpy.data.materials.new("tmp_tecido")); body.data.materials.append(bpy.data.materials.new("tmp_pele"))
_head_i = {BI["head"], BI["neck_01"]}
for p_ in body.data.polygons: p_.material_index = 1 if DOMB[p_.index] in _head_i else 0
_bm = bmesh.new(); _bm.from_mesh(body.data); _bm.faces.ensure_lookup_table()
_feet = {BI[n] for n in ("foot_l", "foot_r", "ball_l", "ball_r")}
bmesh.ops.delete(_bm, geom=[f for f in _bm.faces if DOMB[f.index] in _feet], context="FACES")
_bm.to_mesh(body.data); _bm.free()
body = join([body, boots_ob], "Vessra_Corpo")


# ================================================================ (17/12) CABELO em locs presos no alto de trás da cabeça
_hcen = np.array(LOC_HC); _tie = np.array(LOC_TIE)            # v2: locs saem do nó no alto-trás do turbante
_R = np.linalg.norm(_tie - _hcen) + 0.004
_rng = np.random.default_rng(11)
def _out(q, R):
    dq = q - _hcen; n_ = np.linalg.norm(dq)
    return _hcen + dq / n_ * max(n_, R) if q[2] > _hcen[2] - 0.10 else q
loc_V, loc_F, loc_W = [], [], []
def _tube(pts, rads, wrows, ns=5):
    b0 = sum(len(v) for v in loc_V); V_ = []
    n = len(pts)
    for i in range(n):
        tg = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]; tg = tg / (np.linalg.norm(tg) + 1e-9)
        a_ = np.cross(tg, [0.0, 0.0, 1.0])
        if np.linalg.norm(a_) < 1e-3: a_ = np.cross(tg, [1.0, 0, 0])
        a_ = a_ / np.linalg.norm(a_); b_ = np.cross(tg, a_)
        for k in range(ns):
            ph = 2 * np.pi * k / ns
            V_.append(pts[i] + (a_ * np.cos(ph) + b_ * np.sin(ph)) * rads[i])
    F_ = [(b0 + i * ns + k, b0 + i * ns + (k + 1) % ns, b0 + (i + 1) * ns + (k + 1) % ns, b0 + (i + 1) * ns + k)
          for i in range(n - 1) for k in range(ns)]
    loc_V.append(np.array(V_)); loc_F.extend(F_)
    loc_W.append(np.repeat(np.array(wrows), ns, 0))
def _wrow(z):
    w = np.zeros(len(BONES), np.float32)
    t = float(smoothstep(neck_z + 0.03, neck_z - 0.08, z))
    w[BI["head"]] = 1 - t; w[BI["neck_01"]] = t * 0.5; w[BI["spine_03"]] = t * 0.5
    return w
for k_ in range(40):                                         # rabo de locs: sobe do nó e cai pelas costas
    a_ = _rng.uniform(0, 2 * np.pi); rr_ = 0.016 * np.sqrt(_rng.uniform())
    p0 = _tie + np.array([np.cos(a_) * rr_, np.sin(a_) * rr_ * 0.5, 0.004])
    up = p0 + np.array([np.cos(a_) * 0.02, 0.025 + 0.01 * np.sin(a_), 0.018])
    end = p0 + np.array([np.cos(a_) * _rng.uniform(0.03, 0.09), _rng.uniform(0.03, 0.07), -_rng.uniform(0.22, 0.34)])
    pts = []
    for i in range(16):
        t = i / 15
        q = (1 - t) ** 2 * p0 + 2 * (1 - t) * t * up + t * t * end
        pts.append(_out(q, _R * (1.0 - 0.1 * t)))
    pts = np.array(pts)
    _tube(pts, np.linspace(0.0068, 0.0048, 16), [_wrow(p[2]) for p in pts])
for sx in (1, -1):                                          # mechas soltas na frente das orelhas, emoldurando o rosto
    for k_ in range(3):
        tgt = _hcen + np.array([sx * (0.070 + 0.006 * k_), -0.035 + 0.012 * k_, 0.005 - 0.01 * k_])
        p0 = LOC_HOODP[np.argmin(np.linalg.norm(LOC_HOODP - tgt, axis=1))]
        end = p0 + np.array([sx * 0.012, -0.010 + 0.01 * k_, -0.13 - 0.03 * k_])
        pts = np.array([_out(p0 + (end - p0) * (i / 9) + np.array([sx * 0.012 * np.sin(np.pi * i / 9), 0, 0]), 0.0) for i in range(10)])
        _tube(pts, np.linspace(0.0060, 0.0045, 10), [_wrow(p[2]) for p in pts])
cabelo = mesh_from("Vessra_Cabelo", np.concatenate(loc_V, 0), loc_F)
set_weights(cabelo, np.concatenate(loc_W, 0))
paint(cabelo, np.tile([[0.05, 0.035, 0.03]], (len(cabelo.data.vertices), 1)))


# ================================================================ materiais
def make_mat(name, rough, metal_=0.0, emis=None, attr="alb", spec=0.4):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    if m.node_tree is None: m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"])
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = attr; at.attribute_type = "GEOMETRY"
    nt.links.new(at.outputs["Color"], bs.inputs["Base Color"])
    bs.inputs["Roughness"].default_value = rough; bs.inputs["Metallic"].default_value = metal_
    if "Specular IOR Level" in bs.inputs: bs.inputs["Specular IOR Level"].default_value = spec
    if emis:
        ea = nt.nodes.new("ShaderNodeAttribute"); ea.attribute_name = "emi"; ea.attribute_type = "GEOMETRY"
        mul = nt.nodes.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"
        mul.inputs["Factor"].default_value = 1.0
        nt.links.new(ea.outputs["Color"], mul.inputs[6]); mul.inputs[7].default_value = (*emis[0], 1)
        nt.links.new(mul.outputs[2], bs.inputs["Emission Color"])
        bs.inputs["Emission Strength"].default_value = emis[1]
    return m


M_tecido = make_mat("vessra_tecido", 0.85, spec=0.25)
M_couro = make_mat("vessra_couro", 0.55, spec=0.4)
M_lenco = make_mat("vessra_lenco", 0.9, spec=0.2)
M_veu = make_mat("vessra_veu", 0.9, spec=0.2)
M_ambar = make_mat("vessra_ambar", 0.3, emis=((1.0, 0.62, 0.20), 1.5))
M_cobre = make_mat("vessra_cobre", 0.35, metal_=1.0)
M_pele = make_mat("vessra_pele", 0.6, spec=0.3)
M_cabelo = make_mat("vessra_cabelo", 0.5, spec=0.3)
_bidx = [p.material_index for p in body.data.polygons]
for ob, mats in ((body, [M_tecido, M_pele]), (tiras, [M_couro]), (sombra, [M_lenco]), (metal, [M_cobre]), (cabelo, [M_cabelo])):
    ob.data.materials.clear()
    for mm in mats: ob.data.materials.append(mm)
    for p in ob.data.polygons: p.material_index = 0
for p, i in zip(body.data.polygons, _bidx): p.material_index = i
for o in bpy.data.materials:
    if o.users == 0: bpy.data.materials.remove(o)

# ================================================================ parent + armature
for ob in (body, tiras, sombra, metal, cabelo):
    for m in list(ob.modifiers): ob.modifiers.remove(m)
    ob.parent = arm
    md = ob.modifiers.new("Armature", "ARMATURE"); md.object = arm
    for p in ob.data.polygons: p.use_smooth = True
    print("OBJ", ob.name, len(ob.data.vertices), "verts", [m.name for m in ob.data.materials])
bpy.ops.wm.save_as_mainfile(filepath=OUT + "v_geo.blend")
print("VESSRA_BODY OK")
