"""Quillon: placas de porcelana (bordas de latão), juntas, janela do peito com engrenagens e coração-rubi, crista de lâminas,
chave de corda (osso extra key). Derivado da malha do corpo (base: ysolde_armor.py). Lê out/quillon/body.blend, salva geo.blend"""
import sys, bpy, bmesh, math, json, heapq, random
sys.path.insert(0, "/home/ruina/work/scripts")
import mh_loader as L
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
random.seed(3)
OUT = "/home/ruina/work/out/quillon/"
bpy.ops.wm.open_mainfile(filepath=OUT + "body.blend")
body = bpy.data.objects["Body"]; arm = bpy.data.objects["quillon"]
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

# ---------------- classificação das faces em peças de porcelana (juntas ficam expostas) ----------------
hip_z = B["thigh_l"][0].z; waist_z = B["spine_02"][0].z + 0.02; neck_base = B["neck_01"][0].z
head_c = B["head"][0]
WIN_C = Vector((0.0, 0.0, B["spine_03"][0].z + 0.155)); WIN_A, WIN_B = 0.080, 0.085   # janela do peito (elipse)
def in_window(c):
    return ((c.x - WIN_C.x) / WIN_A) ** 2 + ((c.z - WIN_C.z) / WIN_B) ** 2 < 1.0 and c.y < -0.03
def classify(F):
    c = F["c"]; d = F["dom"]; sd = side_of(d) or ("l" if c.x > 0 else "r")
    S = "_" + sd
    fing = ("thumb", "index", "middle", "ring", "pinky")
    if d and d.startswith(fing):
        return "finger_" + d
    if d == "head":
        return "helmet"
    if d == "neck_01" or (d in ("spine_03", "clavicle_l", "clavicle_r") and c.z > neck_base - 0.03 and abs(c.x) < 0.085):
        return None                                   # pescoço de anéis (modelado à parte)
    if d in ("clavicle" + S, "upperarm" + S):
        ua_h, ua_a, ua_ln, _, _ = bone_frame("upperarm" + S)
        dd = (c - ua_h).dot(ua_a)
        if d.startswith("clavicle") and abs(c.x) < abs(ua_h.x) - 0.07:
            pass
        else:
            if dd < -0.03: return "pauldron_1" + S
            if dd < 0.045: return "pauldron_2" + S
            t, phi = limb_coords(c, "upperarm" + S)
            if 0.30 < t < 0.80: return "rerebrace" + S
            return None                               # cotovelo exposto
    if d == "lowerarm" + S:
        t, phi = limb_coords(c, "lowerarm" + S)
        if 0.14 < t < 0.84: return "vambrace" + S
        return None
    if d == "hand" + S:
        return "handplate" + S
    if d in ("spine_02", "spine_03", "clavicle_l", "clavicle_r", "spine_01", "pelvis") and c.z > waist_z:
        if c.y < torso_mid_y(c.z):
            return None if in_window(c) else "breast"
        return "back"
    if d in ("spine_01", "spine_02", "pelvis", "spine_03") and c.z > hip_z + 0.045:
        # cintura de anéis: 2 cintas de porcelana com folga entre elas
        u = (waist_z - c.z) / (waist_z - hip_z - 0.045)
        if 0.30 < u < 0.42: return None
        return "fauld_1" if u <= 0.30 else "fauld_2"
    if d in ("pelvis", "thigh" + S):
        t, phi = limb_coords(c, "thigh" + S)
        if d == "pelvis" or t < 0.30:
            if abs(c.x) < 0.07 and c.z < hip_z - 0.02 and c.y < 0.03: return None  # virilha
            lp = lat(phi, sd, "thigh" + S)
            if d != "pelvis" and lp < -60: return None
            if d == "pelvis" and c.z < hip_z - 0.06 and abs(c.x) < 0.06: return None
            ang = math.degrees(math.atan2(c.x, -(c.y - B["pelvis"][0].y)))
            k = int((ang + 180) // 45)
            return f"tasset_{k:02d}"
    if d == "thigh" + S:
        t, phi = limb_coords(c, "thigh" + S)
        if 0.36 < t < 0.80: return "cuisse" + S if abs(phi) < 150 else None
        return None                                   # joelho exposto
    if d == "calf" + S:
        t, phi = limb_coords(c, "calf" + S)
        if 0.12 < t < 0.86: return "greave" + S
        return None
    if d in ("foot" + S, "ball" + S):
        if c.z < 0.018: return None
        if d.startswith("ball"): return "sabaton_2" + S
        fy = B["foot" + S][0].y; by = B["ball" + S][0].y
        u = (c.y - fy) / (by - fy)
        if u < 0.25: return None                      # tornozelo/calcanhar exposto
        return "sabaton_1" + S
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


def d_mask(p):
    # máscara serena: rosto liso levemente alongado e queixo afilado
    q = HEAD_C + (p - HEAD_C) * Vector((0.97, 1.0, 1.04))
    chin = smoothstep(HEAD_C.z - 0.03, HEAD_C.z - 0.11, p.z) * (1 if p.y < HEAD_C.y else 0)
    q.x = HEAD_C.x + (q.x - HEAD_C.x) * (1 - 0.18 * chin)
    return q

def spec(name):
    sp = spec0(name)
    base = name.split("_")[0]; S = name[-2:]
    if base == "helmet": sp.update(chull=lambda p: HEAD_C, relax=120, hull=30, deform=d_mask)
    if base in ("breast", "back"): sp.update(chull=lambda p: Vector((0, torso_mid_y(p.z), p.z)), relax=30, hull=30)
    if base == "fauld": sp.update(hull=15)
    if base == "pauldron":
        k = int(name.split("_")[1]); sp.update(chull=lambda p, S=S: B["upperarm" + S][0] + Vector((-0.03 if S == "_l" else 0.03, 0, -0.05)), hull=8, deform=d_scale(B["upperarm" + S][0] + Vector((0, 0, -0.03)), 1.12 - 0.04 * k))
    if base == "tasset": sp["deform"] = d_tasset
    if base == "sabaton" and name.split("_")[1] == "2": sp["deform"] = d_toe(S)
    return sp

def spec0(name):
    base = name.split("_")[0]
    S = name[-2:] if name[-2:] in ("_l", "_r") else ""
    if base == "finger": return dict(off=0.0032, it=2, th=0.0016, wmode="rigid", rim=0.0, rivet=0)
    if base == "helmet": return dict(off=0.016, it=60, th=0.004, wmode="rigid:head", rim=0.0, rivet=0, gap=0.012)
    if base == "breast": return dict(off=0.022, it=40, th=0.004, wmode="body", rim=0.005, rivet=0.045, gap=0.016)
    if base == "back": return dict(off=0.02, it=40, th=0.004, wmode="body", rim=0.005, rivet=0.05, gap=0.014)
    if base == "fauld": return dict(off=0.018, it=25, th=0.0035, wmode="body", rim=0.004, rivet=0.05, ext=0.006, gap=0.013)
    if base == "tasset": return dict(off=0.018, it=14, th=0.0035, wmode="body", rim=0.004, rivet=0.05, shrink=0.8, ext=0.016, gap=0.013)
    if base == "pauldron":
        k = int(name.split("_")[1]); return dict(off=0.026 - 0.006 * k, it=25, th=0.004, wmode="body", rim=0.0045, rivet=0.04, ext=0.016, gap=0.014)
    if base == "rerebrace": return dict(off=0.010, it=16, th=0.003, wmode="rigid:upperarm" + S, rim=0.004, rivet=0.05)
    if base == "vambrace": return dict(off=0.011, it=16, th=0.003, wmode="rigid:lowerarm" + S, rim=0.004, rivet=0.05)
    if base == "handplate": return dict(off=0.006, it=8, th=0.0025, wmode="rigid:hand" + S, rim=0.003, rivet=0)
    if base == "cuisse": return dict(off=0.013, it=16, th=0.0035, wmode="rigid:thigh" + S, rim=0.0045, rivet=0.05)
    if base == "greave": return dict(off=0.012, it=16, th=0.0035, wmode="rigid:calf" + S, rim=0.0045, rivet=0.05)
    if base == "sabaton":
        k = int(name.split("_")[1]); return dict(off=0.012, it=6, th=0.003, ext=0.008, wmode="rigid:ball" + S if k == 2 else "rigid:foot" + S, rim=0.0035, rivet=0)
    return dict(off=0.012, it=10, th=0.003, wmode="body", rim=0.004, rivet=0)

def rune_fn(name):
    return lambda p: (0.0, 9.0)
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

MAT_S = bpy.data.materials.new("quillon_porcelana"); MAT_G = bpy.data.materials.new("quillon_latao")
MAT_J = bpy.data.materials.new("quillon_juntas"); MAT_E = bpy.data.materials.new("quillon_engrenagem")
MAT_R = bpy.data.materials.new("quillon_rubi")
objs = []; all_rivets = []
for name in sorted(pieces):
    ob, rv = build_piece(name, pieces[name])
    if name.startswith("finger_"):          # dedos segmentados: folga de junta entre as falanges
        bn = name.split("_", 1)[1]; h, t = B[bn]; a = (t - h); ln = max(a.length, 1e-4); a /= ln
        c = h + a * ln * 0.5
        for v in ob.data.vertices:
            r = v.co - c; al = r.dot(a)
            v.co = c + a * al * 0.78 + (r - a * al)
    objs.append(ob); all_rivets += [(name, p, n) for p, n in rv]
print("pieces built", len(objs), "rivets", len(all_rivets))

def rigid_obj(name, bm, bone, mats):
    me_ = bpy.data.meshes.new(name); bm.to_mesh(me_); bm.free()
    ob = bpy.data.objects.new(name, me_); bpy.context.scene.collection.objects.link(ob)
    for m in mats: me_.materials.append(m)
    vg = ob.vertex_groups.new(name=bone); vg.add(list(range(len(me_.vertices))), 1.0, "REPLACE")
    return ob

def frame_from(nrm, up=Vector((0, 0, 1))):
    z = nrm.normalized(); x = up.cross(z)
    if x.length < 1e-4: x = Vector((1, 0, 0)).cross(z)
    x.normalize(); y = z.cross(x)
    return Matrix((x, y, z)).transposed()

def tube_ring(bm, center, axis, R, r, seg=20, rs=6, mat=0):
    Mf = frame_from(axis); rings = []
    for i in range(seg):
        a = 2 * math.pi * i / seg; ca, sa = math.cos(a), math.sin(a)
        ring = []
        for j in range(rs):
            b = 2 * math.pi * j / rs
            rr = R + r * math.cos(b)
            ring.append(bm.verts.new(center + Mf @ Vector((rr * ca, rr * sa, r * math.sin(b)))))
        rings.append(ring)
    for i in range(seg):
        r0, r1 = rings[i], rings[(i + 1) % seg]
        for j in range(rs):
            f = bm.faces.new((r0[j], r1[j], r1[(j + 1) % rs], r0[(j + 1) % rs])); f.material_index = mat; f.smooth = True

def cyl(bm, p0, p1, r, seg=14, mat=0, cap=True, r1=None):
    ax = (p1 - p0); Mf = frame_from(ax); r1 = r if r1 is None else r1
    a0 = [bm.verts.new(p0 + Mf @ Vector((r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), 0))) for i in range(seg)]
    a1 = [bm.verts.new(p1 + Mf @ Vector((r1 * math.cos(2 * math.pi * i / seg), r1 * math.sin(2 * math.pi * i / seg), 0))) for i in range(seg)]
    for i in range(seg):
        f = bm.faces.new((a0[i], a0[(i + 1) % seg], a1[(i + 1) % seg], a1[i])); f.material_index = mat; f.smooth = True
    if cap:
        f = bm.faces.new(a0[::-1]); f.material_index = mat
        f = bm.faces.new(a1); f.material_index = mat

def sphere(bm, c, r, mat=0, sub=2, scale=(1, 1, 1), rot=None, smooth=True):
    M = Matrix.Translation(c) @ ((rot.to_4x4()) if rot else Matrix()) @ Matrix.Diagonal((scale[0], scale[1], scale[2], 1))
    res = bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r, matrix=M)
    fs = {f for v in res["verts"] for f in v.link_faces}
    for f in fs: f.material_index = mat; f.smooth = smooth

def gear(bm, c, nrm, r, teeth, th, mat=0, hub=True, spokes=0):
    """engrenagem dentada: contorno com dentes trapezoidais, espessura th, cubo e raios vazados."""
    Mf = frame_from(nrm, Vector((0, 0, 1)) if abs(nrm.z) < 0.9 else Vector((1, 0, 0)))
    pts = []
    for k in range(teeth):
        a0 = 2 * math.pi * k / teeth; da = 2 * math.pi / teeth
        for fa, rr in ((0.0, r * 0.84), (0.18, r * 0.84), (0.30, r), (0.62, r), (0.74, r * 0.84)):
            a = a0 + fa * da; pts.append((rr * math.cos(a), rr * math.sin(a)))
    ri = r * (0.62 if spokes else 0.3)
    top = [bm.verts.new(c + Mf @ Vector((x, y, th / 2))) for x, y in pts]
    bot = [bm.verts.new(c + Mf @ Vector((x, y, -th / 2))) for x, y in pts]
    n = len(pts); m = 48
    itop = [bm.verts.new(c + Mf @ Vector((ri * math.cos(2 * math.pi * i / m), ri * math.sin(2 * math.pi * i / m), th / 2))) for i in range(m)]
    ibot = [bm.verts.new(c + Mf @ Vector((ri * math.cos(2 * math.pi * i / m), ri * math.sin(2 * math.pi * i / m), -th / 2))) for i in range(m)]
    def link(outer, inner, flip):
        # ponte entre contorno externo (n) e anel interno (m) por ângulo
        import bisect
        ao = [math.atan2(*(Mf.transposed() @ (v.co - c)).yx) % (2 * math.pi) for v in outer]
        ai = [2 * math.pi * i / m for i in range(m)]
        i = j = 0; faces_ = []
        while i < n or j < m:
            o0, o1 = outer[i % n], outer[(i + 1) % n]; n0, n1 = inner[j % m], inner[(j + 1) % m]
            na = ao[(i + 1) % n] + (2 * math.pi if i + 1 >= n else 0); ma = ai[(j + 1) % m] + (2 * math.pi if j + 1 >= m else 0)
            if j >= m or (i < n and na <= ma):
                fv = (o0, o1, n0); i += 1
            else:
                fv = (o0, n1, n0); j += 1
            faces_.append(fv[::-1] if flip else fv)
        for fv in faces_:
            try:
                f = bm.faces.new(fv); f.material_index = mat
            except ValueError: pass
    link(top, itop, False); link(bot, ibot, True)
    for i in range(n):
        f = bm.faces.new((bot[i], bot[(i + 1) % n], top[(i + 1) % n], top[i])); f.material_index = mat
    if spokes:
        # aro interno + raios
        rh = r * 0.22
        for i in range(m):
            f = bm.faces.new((itop[i], itop[(i + 1) % m], ibot[(i + 1) % m], ibot[i])); f.material_index = mat
        for s in range(spokes):
            a = 2 * math.pi * s / spokes; d2 = Vector((math.cos(a), math.sin(a), 0))
            p0 = c + Mf @ (d2 * rh); p1 = c + Mf @ (d2 * ri * 1.02)
            cyl(bm, p0, p1, th * 0.45, seg=6, mat=mat)
        cyl(bm, c - Mf @ Vector((0, 0, th * 0.9)), c + Mf @ Vector((0, 0, th * 0.9)), rh, seg=16, mat=mat)
    elif hub:
        cyl(bm, c - Mf @ Vector((0, 0, th * 0.9)), c + Mf @ Vector((0, 0, th * 0.9)), ri * 0.9, seg=16, mat=mat)
    bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces])

extra = []
# ---------------- olhos de rubi (amêndoas) ----------------
helm = bpy.data.objects["helmet"]
bmh = bmesh.new(); bmh.from_mesh(helm.data); bmh.normal_update(); htree = BVHTree.FromBMesh(bmh); bmh.free()
bm = bmesh.new()
for E_ in (EYE_L, EYE_R):
    o = E_ + Vector((0, -0.25, 0.002)); hit = htree.ray_cast(o, Vector((0, 1, 0)), 0.4)
    p = hit[0]; nn = hit[1] if hit[1].y < 0 else -hit[1]
    lat_ = 1 if E_.x > 0 else -1
    rot = frame_from(nn, Vector((0, 0, 1)))
    tilt = Matrix.Rotation(math.radians(-12 * lat_), 3, "Z")        # canto externo mais alto: olhar sereno
    sphere(bm, p - nn * 0.0008, 0.0125, mat=0, sub=2, scale=(1.0, 0.40, 0.42), rot=rot @ tilt, smooth=False)
extra.append(rigid_obj("RubyEyes", bm, "head", [MAT_R]))

# ---------------- crista de lâminas de latão em leque (leque dobrável no plano sagital) ----------------
top = htree.ray_cast(HEAD_C + Vector((0, 0.02, 0.4)), Vector((0, 0, -1)), 1.0)[0]
hub = top + Vector((0, 0.012, -0.012))
cb = bmesh.new()
NBL = 6
for k in range(NBL):
    u = k / (NBL - 1)
    af = math.radians(46 - 132 * u)                  # + = inclinada para a frente
    d = Vector((0, -math.sin(af), math.cos(af)))
    side = Vector((1, 0, 0))
    Lb = 0.090 + 0.060 * math.sin(math.pi * (0.10 + 0.75 * u)) ** 1.2
    xo = 0.0022 * (1 if k % 2 else -1)
    NS = 12; rings = []
    wv = d.cross(side).normalized()
    for i in range(NS + 1):
        t = i / NS
        cpt = hub + d * (0.012 + Lb * t) + side * xo
        w = (0.0055 + 0.0075 * min(1.0, t * 2.5)) * (1.0 if t < 0.62 else max(0.06, 1.0 - (t - 0.62) / 0.38))
        th = 0.0024 * (1 - 0.5 * t) + 0.0006
        ring = [cb.verts.new(cpt + wv * w), cb.verts.new(cpt + side * th), cb.verts.new(cpt - wv * w), cb.verts.new(cpt - side * th)]
        rings.append(ring)
    for i in range(NS):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(4):
            f = cb.faces.new((r0[j], r1[j], r1[(j + 1) % 4], r0[(j + 1) % 4])); f.smooth = False
    cb.faces.new(rings[0][::-1]); cb.faces.new(rings[-1])
    # entalhe/furo decorativo perto da ponta: pequena esfera de rubi seria demais; só um botão de latão
sphere(cb, hub, 0.014, sub=2, scale=(1.3, 1.0, 1.0))
tube_ring(cb, hub, Vector((1, 0, 0)), 0.016, 0.004, seg=16, rs=5)
bmesh.ops.recalc_face_normals(cb, faces=cb.faces)
extra.append(rigid_obj("Crest", cb, "head", [MAT_G]))

# ---------------- janela do peito: engrenagens + coração-rubi ----------------
hit = TREE.ray_cast(WIN_C + Vector((0, -0.25, 0)), Vector((0, 1, 0)), 0.5)
wy = hit[0].y
print("WIN body y", wy)
nF = Vector((0, -1, 0))
bm = bmesh.new()
gear(bm, Vector((-0.020, wy - 0.006, WIN_C.z + 0.012)), nF, 0.046, 18, 0.006, spokes=5)
gear(bm, Vector((0.042, wy - 0.011, WIN_C.z - 0.028)), nF, 0.030, 13, 0.006)
gear(bm, Vector((0.036, wy - 0.004, WIN_C.z + 0.048)), nF, 0.021, 10, 0.005)
gear(bm, Vector((-0.044, wy - 0.013, WIN_C.z - 0.050)), nF, 0.019, 9, 0.005)
extra.append(rigid_obj("Gears", bm, "spine_03", [MAT_E]))
bm = bmesh.new()
hc = Vector((0.006, wy - 0.024, WIN_C.z - 0.008))
sphere(bm, hc + Vector((-0.011, 0, 0.009)), 0.016, sub=1, scale=(1, 0.75, 1), smooth=False)
sphere(bm, hc + Vector((0.011, 0, 0.009)), 0.016, sub=1, scale=(1, 0.75, 1), smooth=False)
sphere(bm, hc + Vector((0, 0, -0.008)), 0.017, sub=1, scale=(1.05, 0.75, 1.25), smooth=False)
extra.append(rigid_obj("RubyHeart", bm, "spine_03", [MAT_R]))

# ---------------- juntas expostas: cotovelos, joelhos, ombros, pulsos, tornozelos, pescoço ----------------
for s in "lr":
    S = "_" + s; lat_ = 1 if s == "l" else -1
    bm = bmesh.new(); el = B["lowerarm" + S][0]
    sphere(bm, el, 0.036, mat=0, sub=2)
    axE = elbow_dir(s).cross((B["lowerarm" + S][1] - el).normalized()).normalized()
    if axE.x * lat_ < 0: axE = -axE
    cyl(bm, el + axE * 0.028, el + axE * 0.041, 0.017, seg=12, mat=1, r1=0.012)
    tube_ring(bm, B["hand" + S][0] - (B["hand" + S][0] - el).normalized() * 0.012, (B["hand" + S][0] - el), 0.026, 0.0065, mat=0)
    extra.append(rigid_obj("Elbow" + S, bm, "lowerarm" + S, [MAT_J, MAT_G]))
    bm = bmesh.new(); kn = B["calf" + S][0]
    sphere(bm, kn + Vector((0, -0.008, 0)), 0.050, mat=0, sub=2)
    axK = Vector((lat_, 0, 0))
    cyl(bm, kn + axK * 0.040, kn + axK * 0.056, 0.022, seg=12, mat=1, r1=0.015)
    cyl(bm, kn - axK * 0.040, kn - axK * 0.054, 0.018, seg=12, mat=1, r1=0.013)
    extra.append(rigid_obj("Knee" + S, bm, "calf" + S, [MAT_J, MAT_G]))
    bm = bmesh.new(); an = B["foot" + S][0]
    tube_ring(bm, an + Vector((0, 0, 0.012)), Vector((0, 0, 1)), 0.040, 0.008, mat=0)
    cyl(bm, an + axK * 0.035, an + axK * 0.048, 0.016, seg=12, mat=1, r1=0.011)
    extra.append(rigid_obj("Ankle" + S, bm, "calf" + S, [MAT_J, MAT_G]))
    bm = bmesh.new(); sh0 = B["upperarm" + S][0]
    sphere(bm, sh0 + Vector((0, 0, -0.01)), 0.052, mat=0, sub=2)
    extra.append(rigid_obj("Shoulder" + S, bm, "upperarm" + S, [MAT_J]))
bm = bmesh.new(); nh, nt_ = B["neck_01"]; nax = (nt_ - nh)
for k, t in enumerate((0.05, 0.38, 0.70, 1.0)):
    tube_ring(bm, nh + nax * t, nax, 0.044 - 0.004 * k, 0.0075, mat=1 if k == 0 else 0)
extra.append(rigid_obj("NeckRings", bm, "neck_01", [MAT_J, MAT_G]))

# ---------------- chave de corda (osso extra "key") ----------------
kz = B["spine_03"][0].z + 0.20
hit = TREE.ray_cast(Vector((0, -0.05, kz)), Vector((0, 1, 0)), 0.6)
k0 = hit[0] + Vector((0, 0.016, 0))
print("KEY base", k0)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
KD = Vector((0, math.cos(math.radians(38)), math.sin(math.radians(38))))
eb = arm.data.edit_bones.new("key"); eb.head = k0; eb.tail = k0 + KD * 0.08; eb.roll = 0
eb.parent = arm.data.edit_bones["spine_03"]; eb.use_deform = True
bpy.ops.object.mode_set(mode="OBJECT")
bm = bmesh.new(); Y = Vector((0, 1, 0))
cyl(bm, k0 - Y * 0.01, k0 + Y * 0.010, 0.020, seg=16, mat=0, r1=0.016)          # flange na placa das costas
cyl(bm, k0 + Y * 0.010, k0 + Y * 0.112, 0.011, seg=12, mat=0)                  # haste
tube_ring(bm, k0 + Y * 0.030, Y, 0.0105, 0.0035, seg=14, rs=5, mat=0)
tube_ring(bm, k0 + Y * 0.060, Y, 0.0105, 0.0035, seg=14, rs=5, mat=0)
C0 = k0 + Y * 0.150                                                              # centro do arco (3 lóbulos no plano YZ)
for off in (Y * 0.054, Vector((0, 0, 0.058)) + Y * -0.008, Vector((0, 0, -0.058)) + Y * -0.008):
    tube_ring(bm, C0 + off, Vector((1, 0, 0)), 0.038, 0.0105, seg=24, rs=6, mat=0)
sphere(bm, C0, 0.026, mat=0, sub=2, scale=(0.7, 1, 1))
bmesh.ops.rotate(bm, verts=bm.verts, cent=k0, matrix=Matrix.Rotation(math.radians(38), 3, "X"))  # inclina a chave para cima/trás
extra.append(rigid_obj("WindKey", bm, "key", [MAT_G]))

# ---------------- rebites ----------------
rb = bmesh.new()
pc = {o.name: o for o in objs}
riv_w = []
for name, p, nn in all_rivets:
    m = Matrix.Translation(p) @ nn.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Diagonal((1, 1, 0.45, 1))
    r = bmesh.ops.create_icosphere(rb, subdivisions=1, radius=0.0038, matrix=m)
    src = pc[name]
    best = min(src.data.vertices, key=lambda v: (v.co - p).length_squared)
    gw = {src.vertex_groups[g.group].name: g.weight for g in best.groups}
    riv_w.append((len(r["verts"]), gw))
rm = bpy.data.meshes.new("Rivets"); rb.to_mesh(rm); rb.free()
riv = bpy.data.objects.new("Rivets", rm); bpy.context.scene.collection.objects.link(riv)
rm.materials.append(MAT_S); rm.materials.append(MAT_G)
k = 0
for cnt, gw in riv_w:
    for b, w in gw.items():
        vg = riv.vertex_groups.get(b) or riv.vertex_groups.new(name=b)
        vg.add(list(range(k, k + cnt)), w, "REPLACE")
    k += cnt
for p in rm.polygons: p.use_smooth = True; p.material_index = 1
objs.append(riv)

# ---------------- junta tudo em Shell ----------------
for o in bpy.data.objects: o.select_set(False)
for o in objs + extra: o.select_set(True)
bpy.context.view_layer.objects.active = objs[0]
bpy.ops.object.join()
shell = bpy.context.object; shell.name = "Shell"; shell.data.name = "Shell"
bv = shell.modifiers.new("bev", "BEVEL"); bv.width = 0.0008; bv.segments = 1; bv.limit_method = "ANGLE"
bv.angle_limit = math.radians(50)
bpy.context.view_layer.objects.active = shell; bpy.ops.object.modifier_apply(modifier="bev")
m = shell.modifiers.new("Armature", "ARMATURE"); m.object = arm; shell.parent = arm
body.data.materials.clear(); body.data.materials.append(MAT_J)
# posição de repouso como atributo (texturas procedurais presas à malha durante a animação)
for o in (shell, body):
    n_ = len(o.data.vertices); co = [0.0] * (3 * n_); o.data.vertices.foreach_get("co", co)
    at = o.data.attributes.new("rp", "FLOAT_VECTOR", "POINT"); at.data.foreach_set("vector", co)
print("SHELL polys", len(shell.data.polygons), "verts", len(shell.data.vertices), [m.name for m in shell.data.materials])
bpy.ops.wm.save_as_mainfile(filepath=OUT + "geo.blend")
json.dump({"eye_l": list(EYE_L), "eye_r": list(EYE_R), "head_c": list(HEAD_C), "win_c": list(WIN_C), "key": list(k0)},
          open(OUT + "marks.json", "w"))
