"""Ysolde: armadura de placas derivada da malha do corpo. Lê out/ysolde/body.blend, salva out/ysolde/geo.blend"""
import sys, bpy, bmesh, math, json, heapq, random
sys.path.insert(0, "/home/ruina/work/scripts")
import mh_loader as L
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
random.seed(3)
OUT = "/home/ruina/work/out/ysolde/"
bpy.ops.wm.open_mainfile(filepath=OUT + "body.blend")
body = bpy.data.objects["Body"]; arm = bpy.data.objects["Armature"]
me = body.data
_, _, objfaces = L.read_obj()
BONES = [b.name for b in arm.data.bones]
B = {n: (b.head_local.copy(), b.tail_local.copy()) for n, b in arm.data.bones.items()}
def jcube(name):
    ids = set()
    for g, vi, _ in objfaces:
        if g == name: ids.update(vi)
    return sum((me.vertices[i].co for i in ids), Vector()) / len(ids)
EYE_L, EYE_R = jcube("joint-l-eye"), jcube("joint-r-eye")
EYE = (EYE_L + EYE_R) / 2
# ---------------- dados do corpo ----------------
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
def dom_bone(vids):
    acc = {}
    for i in vids:
        for b, w in W[i].items(): acc[b] = acc.get(b, 0) + w
    return max(acc, key=acc.get) if acc else None
uvl = me.uv_layers.active.data
FACES = []  # (poly index, verts, center, dom, uvs)
for p in me.polygons:
    vids = list(p.vertices)
    FACES.append(dict(i=p.index, v=vids, c=p.center.copy(), n=p.normal.copy(), dom=dom_bone(vids),
                      uv=[uvl[li].uv.copy() for li in p.loop_indices]))
print("faces", len(FACES))

def bone_frame(bname, front=Vector((0, -1, 0))):
    h, t = B[bname]; a = (t - h); ln = a.length; a = a / ln
    f = front - a * front.dot(a)
    if f.length < 1e-3: f = Vector((0, 0, 1)) - a * a.z
    f.normalize(); s = a.cross(f).normalized()
    return h, a, ln, f, s
def limb_coords(c, bname, front=Vector((0, -1, 0))):
    h, a, ln, f, s = bone_frame(bname, front)
    r = c - h; t = r.dot(a) / ln
    rr = r - a * r.dot(a)
    phi = math.degrees(math.atan2(rr.dot(s), rr.dot(f)))
    return t, phi
def side_of(b): return b[-1] if b and b[-2:] in ("_l", "_r") else None
def lat(phi, side, bname):
    """phi positivo = lado de fora (lateral)."""
    h, a, ln, f, s = bone_frame(bname)
    sx = 1 if s.x > 0 else -1
    want = 1 if side == "l" else -1
    return phi * sx * want

# ---------------- classificação das faces em peças ----------------
hip_z = B["thigh_l"][0].z; waist_z = B["spine_02"][0].z + 0.01; neck_base = B["neck_01"][0].z
head_c = B["head"][0]
def classify(F):
    c = F["c"]; d = F["dom"]; sd = side_of(d) or ("l" if c.x > 0 else "r")
    S = "_" + sd
    fing = ("thumb", "index", "middle", "ring", "pinky")
    if d and d.startswith(fing):
        return "finger_" + d
    if d == "head":
        rel = c - EYE
        return "helmet"
    if d == "neck_01" or (d in ("spine_03", "clavicle_l", "clavicle_r") and c.z > neck_base - 0.035 and abs(c.x) < 0.09):
        if c.z > neck_base + 0.045: return "gorget_1"
        if c.z > neck_base - 0.005: return "gorget_2"
        return "gorget_3"
    if d in ("clavicle" + S, "upperarm" + S):
        ua_h, ua_a, ua_ln, _, _ = bone_frame("upperarm" + S)
        dd = (c - ua_h).dot(ua_a)
        if d.startswith("clavicle") and abs(c.x) < abs(ua_h.x) - 0.075:
            pass  # vai pro peitoral/costas
        else:
            if dd < -0.035: return "pauldron_1" + S
            if dd < 0.03: return "pauldron_2" + S
            if dd < 0.085: return "pauldron_3" + S
            t, phi = limb_coords(c, "upperarm" + S)
            if t < 0.80: return "rerebrace" + S
            el = elbow_dir(sd)
            if (c - B["lowerarm" + S][0]).normalized().dot(el) > 0.05: return "couter_1" + S
            return None
    if d == "lowerarm" + S:
        t, phi = limb_coords(c, "lowerarm" + S)
        if t < 0.16:
            el = elbow_dir(sd)
            if (c - B["lowerarm" + S][0]).normalized().dot(el) > -0.25:
                return "couter_2" + S if t < 0.07 else "couter_3" + S
            return None
        if t < 0.86: return "vambrace" + S
        return "cuff" + S
    if d == "hand" + S:
        return "handplate" + S
    if d in ("spine_02", "spine_03", "clavicle_l", "clavicle_r", "spine_01", "pelvis") and c.z > waist_z:
        front = c.y < -0.01 - 0.004 * (c.z - waist_z) * 0
        return "breast" if c.y < torso_mid_y(c.z) else "back"
    if d in ("spine_01", "spine_02", "pelvis", "spine_03") and c.z > hip_z + 0.035:
        k = 1 + min(2, int((waist_z - c.z) / ((waist_z - hip_z - 0.035) / 3)))
        return f"fauld_{k}"
    if d in ("pelvis", "thigh" + S):
        t, phi = limb_coords(c, "thigh" + S)
        if d == "pelvis" or t < 0.36:
            # tiras: só onde não é virilha/interno
            ang = math.degrees(math.atan2(c.x, -(c.y - B["pelvis"][0].y)))  # 0 = frente, +90 = esquerda
            if abs(c.x) < 0.075 and c.z < hip_z - 0.02 and c.y < 0.03: return None  # virilha
            lp = lat(phi, sd, "thigh" + S)
            if d != "pelvis" and lp < -60: return None  # parte interna da coxa
            if d == "pelvis" and c.z < hip_z - 0.06 and abs(c.x) < 0.06: return None
            k = int((ang + 180) // 20)
            return f"tasset_{k:02d}"
    if d == "thigh" + S:
        t, phi = limb_coords(c, "thigh" + S)
        if t < 0.78:
            return "cuisse" + S if abs(phi) < 125 else None
        if abs(phi) < 105 or (lat(phi, sd, "thigh" + S) > 0 and abs(phi) < 140):
            return "poleyn_1" + S if t < 0.89 else "poleyn_2" + S
        return None
    if d == "calf" + S:
        t, phi = limb_coords(c, "calf" + S)
        if t < 0.13:
            lp = lat(phi, sd, "calf" + S)
            if abs(phi) < 105 or (lp > 0 and abs(phi) < 150): return "poleyn_2" + S if t < 0.04 else "poleyn_3" + S
            return None
        if t < 0.92: return "greave" + S
        return "sabaton_0" + S if c.z > 0.03 else None
    if d in ("foot" + S, "ball" + S):
        if c.z < 0.022: return None
        if d.startswith("ball"): return "sabaton_4" + S
        fy = B["foot" + S][0].y; by = B["ball" + S][0].y
        u = (c.y - fy) / (by - fy)
        return "sabaton_%d" % (1 + min(2, max(0, int(u * 3)))) + S
    return None

def elbow_dir(sd):
    S = "_" + sd
    ua = (B["upperarm" + S][1] - B["upperarm" + S][0]).normalized()
    la = (B["lowerarm" + S][1] - B["lowerarm" + S][0]).normalized()
    return (ua - la).normalized()
# meio do tronco (frente/costas) por altura
_tz = {}
for F in FACES:
    if F["dom"] in ("spine_02", "spine_03", "spine_01"):
        k = round(F["c"].z * 50); _tz.setdefault(k, []).append(F["c"].y)
def torso_mid_y(z):
    k = round(z * 50)
    for d in (0, 1, -1, 2, -2, 3, -3):
        if k + d in _tz:
            ys = _tz[k + d]; return (min(ys) + max(ys)) / 2
    return 0.0

pieces = {}
for F in FACES:
    k = classify(F)
    if k: pieces.setdefault(k, []).append(F)
for k in [k for k, v in pieces.items() if len(v) < 7 and not k.startswith("finger")]:
    print("descarta", k, len(pieces[k])); del pieces[k]
print({k: len(v) for k, v in sorted(pieces.items())})

# ---------------- parâmetros por peça ----------------
def smoothstep(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0))); return t * t * (3 - 2 * t)
def d_scale(c, k, extra=None):
    def f(p):
        q = c + (p - c) * k
        return extra(q) if extra else q
    return f
_hv = sorted({i for F in FACES if F["dom"] == "head" for i in F["v"]})
_mn = Vector([min(P[i][k] for i in _hv) for k in range(3)]); _mx = Vector([max(P[i][k] for i in _hv) for k in range(3)])
HEAD_C = (_mn + _mx) / 2 + Vector((0, 0.0, 0.01))
print("HEAD_C", HEAD_C, "EYE", EYE)
def d_helm(p):
    # proa da viseira: aresta vertical na frente, abaixo dos olhos
    w = max(0.0, 1 - abs(p.x) / 0.07) ** 1.5 * (1 if p.y < HEAD_C.y - 0.03 else 0)
    below = smoothstep(EYE.z + 0.02, EYE.z - 0.05, p.z)
    q = p + Vector((0, -0.022 * w * below, 0))
    # flare na base (gola do elmo)
    q = HEAD_C + (q - HEAD_C) * (1.0 + 0.08 * smoothstep(HEAD_C.z - 0.08, HEAD_C.z - 0.16, p.z))
    return q
def d_breast(p):
    ridge = max(0.0, 1 - abs(p.x) / 0.17) ** 1.4 * smoothstep(1.06, 1.30, p.z) * (1 - smoothstep(1.36, 1.46, p.z))
    return p + Vector((0, -0.032 * ridge, 0))
def d_tasset(p):
    py = B["pelvis"][0].y
    r = Vector((p.x, p.y - py, 0)); 
    if r.length < 1e-4: return p
    k = max(0.0, hip_z + 0.06 - p.z) * 0.32
    return p + r.normalized() * k
def d_wing(bn, amount, side):
    def f(p):
        h, a, ln, fr, s_ = bone_frame(bn)
        r = p - h; rr = r - a * r.dot(a)
        latd = s_ if lat(90, side, bn) > 0 else -s_
        w = max(0.0, rr.normalized().dot(latd)) ** 2 if rr.length > 1e-4 else 0
        return p + latd * amount * w + rr.normalized() * amount * 0.3
    return f
def d_point(dirv, amount, center):
    def f(p):
        r = p - center
        w = max(0.0, r.normalized().dot(dirv)) ** 3 if r.length > 1e-4 else 0
        return p + dirv * amount * w
    return f
def d_toe(S):
    def f(p):
        by = B["ball" + S][0].y
        u = max(0.0, (by - p.y) / 0.08)
        q = p + Vector((0, -0.018 * u, 0.004 * u))
        cx = B["ball" + S][0].x
        q.x = cx + (q.x - cx) * (1 - 0.35 * min(1, u))
        return q
    return f

def spec(name):
    sp = spec0(name)
    base = name.split("_")[0]; S = name[-2:]
    if base == "helmet": sp.update(chull=lambda p: HEAD_C, relax=120, hull=30, deform=d_helm, groove=True)
    if base in ("breast", "back"): sp.update(chull=lambda p: Vector((0, torso_mid_y(p.z), p.z)), relax=30, hull=30)
    if base == "breast": sp["deform"] = d_breast
    if base == "gorget": sp.update(hull=20)
    if base == "pauldron":
        k = int(name.split("_")[1]); sp.update(chull=lambda p, S=S: B["upperarm" + S][0] + Vector((-0.03 if S == "_l" else 0.03, 0, -0.05)), hull=8, deform=d_scale(B["upperarm" + S][0] + Vector((0, 0, -0.03)), 1.16 - 0.03 * k))
    if base == "tasset": sp["deform"] = d_tasset
    if base == "fauld": sp.update(hull=15)
    if base == "poleyn" and name.split("_")[1] == "2": sp["deform"] = d_wing("calf" + S, 0.03, S[1])
    if base == "couter" and name.split("_")[1] == "2":
        sp["deform"] = d_point(elbow_dir(S[1]), 0.025, B["lowerarm" + S][0])
    if base == "sabaton" and name.split("_")[1] in ("3", "4"): sp["deform"] = d_toe(S)
    if base == "cuff": sp["deform"] = d_scale(B["hand" + S][0], 1.12)
    return sp
def spec0(name):
    """offset, iterações de suavização, espessura, modo de peso, encolhimento lateral, borda"""
    base = name.split("_")[0]
    S = name[-2:] if name[-2:] in ("_l", "_r") else ""
    if base == "finger": return dict(off=0.0035, it=2, th=0.0016, wmode="rigid", rim=0.0, rivet=0)
    if base == "eyeglow": return dict(off=0.010, it=3, th=0.0, wmode="rigid:head", rim=0, rivet=0)
    if base == "helmet": return dict(off=0.022, it=60, th=0.004, wmode="rigid:head", rim=0.005, rivet=0.035, gap=0.018)
    if base == "gorget":
        k = int(name[-1]); return dict(off=0.016 + 0.005 * (3 - k) * 0 + 0.004 * k, it=12, th=0.003, wmode="body", rim=0.004, rivet=0, ext=0.012)
    if base == "breast": return dict(off=0.03, it=40, th=0.0045, wmode="body", rim=0.006, rivet=0.04, gap=0.02)
    if base == "back": return dict(off=0.026, it=40, th=0.0045, wmode="body", rim=0.006, rivet=0.04, gap=0.018)
    if base == "fauld":
        k = int(name[-1]); return dict(off=0.028 - 0.002 * k, it=25, th=0.0035, wmode="body", rim=0.005, rivet=0.05, ext=0.014, gap=0.018)
    if base == "tasset": return dict(off=0.022, it=14, th=0.0035, wmode="body", rim=0.003, rivet=0.06, shrink=0.72, ext=0.025, gap=0.016)
    if base == "pauldron":
        k = int(name.split("_")[1]); return dict(off=0.034 - 0.006 * k, it=25, th=0.004, wmode="body", rim=0.005, rivet=0.04, ext=0.02, gap=0.016)
    if base == "rerebrace": return dict(off=0.012, it=16, th=0.003, wmode="body", rim=0.004, rivet=0.05)
    if base == "couter":
        k = int(name.split("_")[1]); return dict(off=0.02 if k == 2 else 0.014, it=10, th=0.003, wmode="body", rim=0.004, rivet=0.03 if k == 2 else 0, ext=0.008)
    if base == "vambrace": return dict(off=0.012, it=16, th=0.003, wmode="rigid:lowerarm" + S, rim=0.004, rivet=0.05)
    if base == "cuff": return dict(off=0.016, it=8, th=0.003, wmode="body", rim=0.004, rivet=0, ext=0.012)
    if base == "handplate": return dict(off=0.006, it=8, th=0.0025, wmode="rigid:hand" + S, rim=0.003, rivet=0.025)
    if base == "cuisse": return dict(off=0.016, it=16, th=0.0035, wmode="rigid:thigh" + S, rim=0.005, rivet=0.05)
    if base == "poleyn":
        k = int(name.split("_")[1]); return dict(off=0.024 if k == 2 else 0.018, it=10, th=0.0035, wmode="body", rim=0.004, rivet=0.035 if k == 2 else 0, ext=0.01)
    if base == "greave": return dict(off=0.013, it=16, th=0.0035, wmode="rigid:calf" + S, rim=0.005, rivet=0.05)
    if base == "sabaton":
        k = int(name.split("_")[1]); return dict(off=0.019 - 0.0015 * k, it=6, th=0.003, ext=0.016, wmode="body" if k == 0 else ("rigid:ball" + S if k == 4 else "rigid:foot" + S), rim=0.0035, rivet=0)
    return dict(off=0.015, it=10, th=0.003, wmode="body", rim=0.004, rivet=0)

# ---------------- runas: coordenadas (s, y) por peça ----------------
G = 0.032  # tamanho do glifo (m)
def rune_fn(name):
    base = name.split("_")[0]; S = name[-2:]
    if base == "breast":
        return lambda p: ((p.z - 1.10) / 0.034, p.x / 0.017)
    if base == "back":
        return lambda p: ((p.z - 1.10) / 0.034, p.x / 0.017)
    if base == "helmet":
        return lambda p: (p.x / G * 1.2, (p.z - (EYE.z + 0.03)) / (G * 0.42)) if p.y < EYE.y + 0.02 else (0, 9)
    if base in ("vambrace", "greave", "cuisse", "rerebrace"):
        bn = {"vambrace": "lowerarm", "greave": "calf", "cuisse": "thigh", "rerebrace": "upperarm"}[base] + S
        h, a, ln, f, s = bone_frame(bn)
        tmid = {"vambrace": 0.5, "greave": 0.42, "cuisse": 0.55, "rerebrace": 0.5}[base]
        rad = 0.05
        def fn(p):
            r = p - h; along = r.dot(a); rr = r - a * along
            phi = math.atan2(rr.dot(s), rr.dot(f))
            if base in ("greave", "cuisse"):  # coluna vertical na frente
                return (along / G, phi * rr.length / (G * 0.5))
            return (phi * rr.length / G, (along - tmid * ln) / (G * 0.5))
        return fn
    if base == "pauldron" and name.split("_")[1] == "1":
        h, a, ln, f, s = bone_frame("upperarm" + S)
        def fn(p):
            r = p - h; along = r.dot(a); rr = r - a * along
            phi = math.atan2(rr.dot(s), rr.dot(f))
            return (phi * 0.08 / G, (along + 0.06) / (G * 0.5))
        return fn
    return lambda p: (0.0, 9.0)

# ---------------- construção ----------------
def taubin(pos, nbrs, fixed, it, lam=0.55, mu=-0.58):
    for k in range(it):
        for f_ in (lam, mu):
            new = list(pos)
            for i, ns in enumerate(nbrs):
                if not ns: continue
                avg = sum((pos[j] for j in ns), Vector()) / len(ns)
                new[i] = pos[i] + (avg - pos[i]) * f_
            pos = new
    return pos

FIL = {"helmet", "breast", "back", "pauldron", "cuisse", "greave", "vambrace", "rerebrace", "fauld"}
def build_piece(name, Fs):
    sp = spec(name)
    vids = sorted({i for F in Fs for i in F["v"]})
    loc = {g: k for k, g in enumerate(vids)}
    n = len(vids)
    # vizinhança
    edges = set()
    for F in Fs:
        vv = [loc[i] for i in F["v"]]
        for a, b in zip(vv, vv[1:] + vv[:1]): edges.add((min(a, b), max(a, b)))
    ecount = {}
    for F in Fs:
        vv = [loc[i] for i in F["v"]]
        for a, b in zip(vv, vv[1:] + vv[:1]):
            e = (min(a, b), max(a, b)); ecount[e] = ecount.get(e, 0) + 1
    bedges = [e for e, c in ecount.items() if c == 1]
    bverts = {i for e in bedges for i in e}
    nbrs = [[] for _ in range(n)]
    bset = set(bedges)
    for a, b in edges:
        if a not in bverts: nbrs[a].append(b)
        if b not in bverts: nbrs[b].append(a)
        if (a, b) in bset: nbrs[a].append(b); nbrs[b].append(a)
    nbrs_all = [[] for _ in range(n)]
    for a, b in edges: nbrs_all[a].append(b); nbrs_all[b].append(a)
    off = sp["off"]; gap = sp.get("gap", off * 0.7)
    pos = [P[g] + N[g] * off for g in vids]
    # encolhe tiras pro eixo da tira
    if sp.get("shrink"):
        c = sum(pos, Vector()) / n
        ax = Vector((0, 0, 1))
        for i in range(n):
            r = pos[i] - c; along = ax * r.dot(ax)
            pos[i] = c + along + (r - along) * sp["shrink"]
    if sp.get("rhull"):
        cfn, dil, smit = sp["rhull"]
        cs = [cfn(p) for p in pos]
        dirs = [(pos[i] - cs[i]).normalized() for i in range(n)]
        rs = [(pos[i] - cs[i]).length for i in range(n)]
        rd_ = list(rs)
        for i in range(n):  # dilatação geodésica
            best = rs[i]; seen = {i}; fr = [(0.0, i)]
            while fr:
                d0, k = heapq.heappop(fr)
                for j in nbrs_all[k]:
                    if j in seen: continue
                    seen.add(j); nd = d0 + (pos[k] - pos[j]).length
                    if nd < dil:
                        fall = 1.0 - 0.5 * (nd / dil) ** 2
                        best = max(best, rs[j] * dirs[j].dot(dirs[i]) * 0 + rs[j] - (1 - fall) * 0.01)
                        heapq.heappush(fr, (nd, j))
            rd_[i] = best
        for it in range(smit):
            new = list(rd_)
            for i in range(n):
                ns = nbrs_all[i]
                if ns: new[i] = rd_[i] * 0.4 + 0.6 * sum(rd_[j] for j in ns) / len(ns)
            rd_ = new
        pos = [cs[i] + dirs[i] * rd_[i] for i in range(n)]
        if name == "helmet":
            ds = [(p - TREE.find_nearest(p)[0]).length for p in pos]
            print("DBG helm dist", min(ds), max(ds), "miny", min(p.y for p in pos), "r range", min(rs), max(rs), min(rd_), max(rd_))
        for i in range(n):
            loc_, nn, _, _ = TREE.find_nearest(pos[i])
            d = (pos[i] - loc_).dot(nn)
            if d < gap: pos[i] = pos[i] + nn * (gap - d)
    if sp.get("chull"):
        cfn = sp["chull"]
        bmh = bmesh.new()
        for p in pos: bmh.verts.new(p)
        r = bmesh.ops.convex_hull(bmh, input=list(bmh.verts))
        bmesh.ops.delete(bmh, geom=list({g for g in r["geom_interior"] + r["geom_unused"] if isinstance(g, bmesh.types.BMVert)}), context="VERTS")
        th_ = BVHTree.FromBMesh(bmh)
        newp = []
        for i in range(n):
            c = cfn(pos[i]); d = pos[i] - c
            if d.length < 1e-5: newp.append(pos[i]); continue
            d.normalize()
            hit = th_.ray_cast(c + d * 1.0, -d, 2.0)
            newp.append(hit[0] if hit[0] is not None and (hit[0] - c).dot(d) > 0 else pos[i])
        pos = newp
        def proj(p, c):
            d = p - c
            if d.length < 1e-5: return p
            d.normalize(); hit = th_.ray_cast(c + d * 1.0, -d, 2.0)
            return hit[0] if hit[0] is not None else p
        for it in range(sp.get("relax", 0)):
            new = list(pos)
            for i, ns in enumerate(nbrs):
                if ns: new[i] = proj(pos[i].lerp(sum((pos[j] for j in ns), Vector()) / len(ns), 0.7), cfn(pos[i]))
            pos = new
        if sp.get("slit"):
            for i in bverts:
                p = pos[i]
                if abs(p.z - EYE.z) < 0.04 and p.y < HEAD_C.y - 0.03:
                    ax = abs(p.x)
                    if ax < 0.012: ax = 0.0105
                    dz = 0.0062 + 0.006 * (ax / 0.06) ** 2
                    z = EYE.z + 0.003 + (dz if p.z > EYE.z + 0.003 else -dz * 0.8)
                    q = Vector((math.copysign(min(ax, 0.062), p.x), p.y, z))
                    pos[i] = proj(q, HEAD_C)
        bmh.free()
    if sp.get("hull"):
        for it in range(sp["hull"]):
            new = list(pos)
            for i, ns in enumerate(nbrs):
                if ns: new[i] = pos[i].lerp(sum((pos[j] for j in ns), Vector()) / len(ns), 0.6)
            pos = new
            for i in range(n):
                loc_, nn, _, _ = TREE.find_nearest(pos[i])
                d = (pos[i] - loc_).dot(nn)
                if d < gap: pos[i] = pos[i] + nn * (gap - d)
    if sp.get("deform"):
        pos = [sp["deform"](p) for p in pos]
        pos = taubin(pos, nbrs, bverts, 2)
    rounds = 3 if sp["it"] > 4 else 1
    for rd in range(rounds):
        pos = taubin(pos, nbrs, bverts, max(1, sp["it"] // rounds))
        if off > 0:
            for i in range(n):
                loc_, nn, _, _ = TREE.find_nearest(pos[i])
                if loc_ is None: continue
                d = (pos[i] - loc_).dot(nn)
                if d < gap: pos[i] = pos[i] + nn * (gap - d)
    slitv = set()
    if sp.get("groove"):
        for i in range(n):
            p = pos[i]
            if p.y > HEAD_C.y - 0.03: continue
            ax = abs(p.x); dz = 0.0058 + 0.005 * (ax / 0.06) ** 2
            zc = EYE.z + 0.004 + 0.012 * (ax / 0.06) ** 2
            inside = (0.011 < ax < 0.063) and abs(p.z - zc) < dz
            if inside:
                slitv.add(i)
                loc_, nn, _, _ = TREE.find_nearest(p)
                pos[i] = p - (p - HEAD_C).normalized() * 0.009
    if name == "helmet": print("DBG maxz after shell", max(p.z for p in pos), "minz", min(p.z for p in pos))
    # bmesh
    bm = bmesh.new()
    dl = bm.verts.layers.deform.verify()
    uvL = bm.loops.layers.uv.new("UVMap")
    ruv = bm.loops.layers.uv.new("rune_uv")
    ed = bm.verts.layers.float.new("edist")
    glow = bm.verts.layers.float.new("glow")
    filL = bm.verts.layers.float.new("fil")
    BV = [bm.verts.new(p) for p in pos]
    for F in Fs:
        try:
            f = bm.faces.new([BV[loc[i]] for i in F["v"]])
        except ValueError:
            continue
        for lp, uv in zip(f.loops, F["uv"]): lp[uvL].uv = uv
    bm.normal_update()
    # pesos
    wmode = sp["wmode"]
    if wmode.startswith("rigid"):
        bn = wmode.split(":")[1] if ":" in wmode else name.split("_", 1)[1]
        for v in BV: v[dl][BONES.index(bn)] = 1.0
    else:
        ws = [dict(W[g]) for g in vids]
        for it in range(6):  # suaviza pesos na peça (placa não amassa)
            new = []
            for i in range(n):
                acc = dict(ws[i]); cnt = 1
                for j in nbrs_all[i]:
                    for b, w in ws[j].items(): acc[b] = acc.get(b, 0) + w
                    cnt += 1
                new.append({b: w / cnt for b, w in acc.items()})
            ws = new
        for i, v in enumerate(BV):
            items = sorted(ws[i].items(), key=lambda x: -x[1])[:4]
            tot = sum(w for _, w in items)
            for b, w in items: v[dl][BONES.index(b)] = w / tot
    # distância geodésica até a borda
    bm.verts.ensure_lookup_table()
    dist = [1e9] * n; hq = []
    for i in bverts: dist[i] = 0.0; heapq.heappush(hq, (0.0, i))
    while hq:
        d, i = heapq.heappop(hq)
        if d > dist[i]: continue
        for j in nbrs_all[i]:
            nd = d + (pos[i] - pos[j]).length
            if nd < dist[j]: dist[j] = nd; heapq.heappush(hq, (nd, j))
    for i, v in enumerate(BV): v[ed] = min(dist[i], 1.0); v[glow] = 1.0 if i in slitv else 0.0; v[filL] = 1.0 if name.split("_")[0] in FIL else 0.0
    rf = rune_fn(name)
    for f in bm.faces:
        for lp in f.loops:
            s, y = rf(lp.vert.co); lp[ruv].uv = (s, y)
    # borda enrolada: extruda o contorno 2x
    rim = sp["rim"]
    rim_faces = []
    rivets = []
    if rim > 0 and sp["th"] > 0:
        bnd = [e for e in bm.edges if e.is_boundary]
        # direção pra fora (tangente) por vértice de borda
        tout = {}
        for e in bnd:
            f = e.link_faces[0]
            a, b = e.verts
            ev = (b.co - a.co).normalized()
            t = ev.cross(f.normal).normalized()
            if t.dot(f.calc_center_median() - (a.co + b.co) / 2) > 0: t = -t
            for v in (a, b): tout[v] = tout.get(v, Vector()) + t
        nrm0 = {v: v.normal.copy() for v in tout}
        ext = sp.get("ext", 0.0)
        cur = bnd
        steps = [(0.0, 0.0)] if ext > 0 else []
        steps = [(ext * 0.5, 0.0), (ext, -0.001)] if ext > 0 else []
        steps += [(rim * 0.55, rim * 0.2), (rim * 0.8, rim * 0.6), (rim * 0.55, rim * 0.95)]
        base_co = {v: v.co.copy() for v in tout}
        for si, (dt, dn) in enumerate(steps):
            prev = {v for e in cur for v in e.verts}
            res = bmesh.ops.extrude_edge_only(bm, edges=cur)
            newv = [g for g in res["geom"] if isinstance(g, bmesh.types.BMVert)]
            newe = [g for g in res["geom"] if isinstance(g, bmesh.types.BMEdge)]
            newf = [g for g in res["geom"] if isinstance(g, bmesh.types.BMFace)]
            # mapeia novo vértice -> original pela posição
            for v in newv:
                # encontra origem: vértice de borda conectado por aresta não-borda
                src = None
                for e in v.link_edges:
                    o = e.other_vert(v)
                    if o in prev: src = o; break
                if src is None: continue
                t = tout.get(src, Vector()); t = t.normalized() if t.length > 0 else Vector()
                nn = nrm0.get(src, Vector((0, 0, 1)))
                v.co = base_co[src] + t * dt + nn * dn
                tout[v] = tout.get(src); nrm0[v] = nn; base_co[v] = base_co[src]
                v[ed] = 0.0 if si >= len(steps) - 3 else 0.004 * (1 - si / max(1, len(steps) - 3))
            if si >= len(steps) - 3: rim_faces += newf
            cur = [e for e in newe if e.is_boundary]
        # rebites ao longo da borda
        if sp.get("rivet"):
            loops = []
            seen = set()
            for e in bnd:
                pass
            pts = sorted(base_co.items(), key=lambda kv: 0)
            # amostra pontos de borda espaçados
            chosen = []
            orig = [v for v in BV if v in tout]
            random.shuffle(orig)
            for v in orig:
                p = base_co[v]
                if all((p - q).length > sp["rivet"] for q, _, _ in chosen):
                    t = tout[v].normalized(); nn = nrm0[v]
                    chosen.append((p, t, nn))
            for p, t, nn in chosen:
                rivets.append((p - t * 0.009 + nn * 0.0006, nn))
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    for f in bm.faces: f.material_index = 0
    for f in rim_faces: f.material_index = 1
    if name == "helmet": print("DBG maxz after rim", max(v.co.z for v in bm.verts))
    mesh = bpy.data.meshes.new(name); bm.to_mesh(mesh); bm.free()
    ob = bpy.data.objects.new(name, mesh); bpy.context.scene.collection.objects.link(ob)
    for b in BONES: ob.vertex_groups.new(name=b)
    for p in mesh.polygons: p.use_smooth = True
    mesh.materials.append(MAT_S); mesh.materials.append(MAT_G)
    if sp["th"] > 0:
        so = ob.modifiers.new("sol", "SOLIDIFY"); so.thickness = sp["th"]; so.offset = -1; so.use_rim = True
        so.material_offset_rim = 1; so.use_even_offset = False; so.use_quality_normals = True
        bpy.context.view_layer.objects.active = ob; bpy.ops.object.modifier_apply(modifier="sol")
        mz = max(v.co.z for v in mesh.vertices)
        if mz > 2.0: print("SPIKE", name, mz)
    return ob, rivets

MAT_S = bpy.data.materials.new("armadura_aco"); MAT_G = bpy.data.materials.new("armadura_ouro")
objs = []; all_rivets = []
for name in sorted(pieces):
    ob, rv = build_piece(name, pieces[name])
    objs.append(ob); all_rivets += [(name, p, n) for p, n in rv]
print("pieces built", len(objs), "rivets", len(all_rivets))

# ---------------- crista/lâmina do elmo (perfil sagital do elmo) ----------------
helm = bpy.data.objects["helmet"]
bmh = bmesh.new(); bmh.from_mesh(helm.data); htree = BVHTree.FromBMesh(bmh); bmh.free()
cb = bmesh.new(); cdl = cb.verts.layers.deform.verify()
NS = 44; rings = []
for k in range(NS + 1):
    u = k / NS
    a_ = math.radians(28 + 128 * u)  # da testa até a nuca
    d = Vector((0, -math.cos(a_), math.sin(a_)))
    hit = htree.ray_cast(HEAD_C + d * 0.5, -d, 1.0)
    base = hit[0] - d * 0.004
    saw = 1.0 - 0.22 * ((u * 7) % 1.0) * smoothstep(0.35, 0.6, u)
    h = (0.006 + 0.085 * math.sin(math.pi * min(1.0, u * 1.02)) ** 0.75 * (0.45 + 0.55 * u)) * saw
    out = (d + Vector((0, 0.55, 0.25)) * u).normalized()
    top = base + out * h
    w0 = 0.0065; w1 = 0.0016
    ring = [cb.verts.new(base + Vector((-w0, 0, 0))), cb.verts.new(top + Vector((-w1, 0, 0))),
            cb.verts.new(top + Vector((w1, 0, 0))), cb.verts.new(base + Vector((w0, 0, 0)))]
    rings.append(ring)
for k in range(NS):
    r0, r1 = rings[k], rings[k + 1]
    for j in range(3):
        cb.faces.new((r0[j], r1[j], r1[j + 1], r0[j + 1]))
cb.faces.new(rings[0][::-1]); cb.faces.new(rings[-1])
bmesh.ops.recalc_face_normals(cb, faces=cb.faces)
for v in cb.verts: v[cdl][BONES.index("head")] = 1.0
crm = bpy.data.meshes.new("Crest"); cb.to_mesh(crm); cb.free()
crest = bpy.data.objects.new("Crest", crm); bpy.context.scene.collection.objects.link(crest)
for b_ in BONES: crest.vertex_groups.new(name=b_)
crm.materials.append(MAT_S); crm.materials.append(MAT_G)
for p in crm.polygons: p.material_index = 1; p.use_smooth = False
objs.append(crest)

# ---------------- rebites ----------------
rb = bmesh.new()
rdl = rb.verts.layers.deform.verify()
pc = {o.name: o for o in objs}
for name, p, nn in all_rivets:
    m = Matrix.Translation(p) @ nn.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Diagonal((1, 1, 0.45, 1))
    r = bmesh.ops.create_icosphere(rb, subdivisions=1, radius=0.0042, matrix=m)
    # peso = do vértice mais próximo da peça
    src = pc[name]
    best = min(src.data.vertices, key=lambda v: (v.co - p).length_squared)
    gw = {src.vertex_groups[g.group].name: g.weight for g in best.groups}
    for v in r["verts"]:
        for b, w in gw.items(): v[rdl][BONES.index(b)] = w
rm = bpy.data.meshes.new("Rivets"); rb.to_mesh(rm); rb.free()
riv = bpy.data.objects.new("Rivets", rm); bpy.context.scene.collection.objects.link(riv)
for b in BONES: riv.vertex_groups.new(name=b)
for p in rm.polygons: p.use_smooth = True; p.material_index = 1
objs.append(riv)

# ---------------- junta tudo em Armor ----------------
riv.data.materials.append(MAT_S); riv.data.materials.append(MAT_G)
for o in bpy.data.objects: o.select_set(False)
for o in objs: o.select_set(True)
bpy.context.view_layer.objects.active = objs[0]
bpy.ops.object.join()
armor = bpy.context.object; armor.name = "Armor"; armor.data.name = "Armor"
# bevel leve nas quinas
bv = armor.modifiers.new("bev", "BEVEL"); bv.width = 0.0009; bv.segments = 1; bv.limit_method = "ANGLE"
bv.angle_limit = math.radians(50); bv.harden_normals = False
bpy.context.view_layer.objects.active = armor; bpy.ops.object.modifier_apply(modifier="bev")
m = armor.modifiers.new("Armature", "ARMATURE"); m.object = arm; armor.parent = arm
print("ARMOR polys", len(armor.data.polygons), "verts", len(armor.data.vertices))
bpy.ops.wm.save_as_mainfile(filepath=OUT + "geo.blend")
