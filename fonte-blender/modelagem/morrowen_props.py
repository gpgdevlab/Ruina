"""Morrowen: olhos, coroa de galhos, cipós, raízes dos pés, folhas e saia de folhas com cinto trançado.
Lê out/morrowen/m_body.blend e grava out/morrowen/m_geo.blend"""
import sys, bpy, bmesh, math, random
sys.path.insert(0, "/home/ruina/work/scripts")
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
OUT = "/home/ruina/work/out/morrowen/"
bpy.ops.wm.open_mainfile(filepath=OUT + "m_body.blend")
random.seed(5)
arm = bpy.data.objects["Armature"]; body = bpy.data.objects["BodyLow"]
B = lambda n: arm.data.bones[n]
eL, eR = [Vector(e) for e in np.load(OUT + "eyes.npy")]
FS = (eL.x - eR.x) / 0.0726
bm0 = bmesh.new(); bm0.from_mesh(body.data); bm0.normal_update()
TREE = BVHTree.FromBMesh(bm0)
BV = np.array([v.co[:] for v in bm0.verts])
_armg = {vg.index for vg in body.vertex_groups if vg.name.split("_")[0] in ("upperarm", "lowerarm", "hand", "index", "middle", "ring", "pinky", "thumb")}
ARMW = np.array([sum(g.weight for g in v.groups if g.group in _armg) for v in body.data.vertices])
BVT = BV[ARMW < 0.05]
# regiões do atlas (u0,u1)
R_BARK, R_VINE, R_FIBER, R_LEAF = (0.0, 0.4), (0.4, 0.6), (0.6, 0.8), (0.8, 1.0)

def frames(pts):
    T = []
    for i in range(len(pts)):
        t = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
        T.append(t.normalized() if t.length > 1e-9 else Vector((0, 0, 1)))
    ref = Vector((0, 0, 1)) if abs(T[0].z) < 0.9 else Vector((1, 0, 0))
    U = [T[0].cross(ref).normalized()]
    for i in range(1, len(pts)):
        u = U[-1] - T[i] * U[-1].dot(T[i])
        U.append(u.normalized() if u.length > 1e-6 else U[-1])
    return T, U

class Builder:
    def __init__(self):
        self.bm = bmesh.new(); self.uv = self.bm.loops.layers.uv.new("UVMap")
        self.tag = self.bm.verts.layers.float.new("tag")      # usado para pesos
    def tube(self, pts, radii, ring, region, rmod=None, cap=True, vscale=1.0, tagval=0.0):
        T, U = frames(pts)
        u0, u1 = region
        acc = 0.0; rings = []
        rref = max(radii) * 1.0
        for i, p in enumerate(pts):
            if i: acc += (pts[i] - pts[i - 1]).length
            t, u = T[i], U[i]; w = t.cross(u)
            ringv = []
            for k in range(ring + 1):
                a = (k % ring) / ring * 2 * math.pi
                r = radii[i] * (rmod(i, a, acc) if rmod else 1.0)
                v = self.bm.verts.new(p + (u * math.cos(a) + w * math.sin(a)) * r)
                v[self.tag] = tagval
                ringv.append((v, u0 + (u1 - u0) * k / ring, acc / (2 * math.pi * rref) * (u1 - u0) * vscale))
            rings.append(ringv)
        for i in range(len(rings) - 1):
            for k in range(ring):
                q = (rings[i][k], rings[i][k + 1], rings[i + 1][k + 1], rings[i + 1][k])
                f = self.bm.faces.new([x[0] for x in q])
                for l, x in zip(f.loops, q): l[self.uv].uv = (x[1], x[2])
        if cap:
            tip = self.bm.verts.new(pts[-1] + T[-1] * radii[-1] * 1.5); tip[self.tag] = tagval
            vv = rings[-1][-1][2] + 0.02
            for k in range(ring):
                q = (rings[-1][k], rings[-1][k + 1])
                f = self.bm.faces.new((q[0][0], q[1][0], tip))
                for l, uvv in zip(f.loops, ((q[0][1], q[0][2]), (q[1][1], q[1][2]), ((q[0][1] + q[1][1]) / 2, vv))): l[self.uv].uv = uvv
    def leaf(self, base, d, n, length, width, curl=0.25, fold=0.25, tagval=0.0, segs=8):
        """folha: base, direção d (comprimento), n (normal da face)"""
        d = d.normalized(); s = d.cross(n).normalized(); n = s.cross(d).normalized()
        rows = []
        for i in range(segs + 1):
            l = i / segs
            wprof = width * (math.sin(math.pi * min(1, 0.08 + l)) ** 0.8) * (1 - 0.15 * l) if i < segs else 0.0
            c = base + d * (l * length) + n * (curl * length * l * l)
            row = []
            for k, a in enumerate((-1, -0.5, 0, 0.5, 1)):
                p = c + s * (a * wprof * 0.5) + n * (-fold * wprof * 0.5 * abs(a))
                v = self.bm.verts.new(p); v[self.tag] = tagval
                row.append((v, R_LEAF[0] + (R_LEAF[1] - R_LEAF[0]) * (0.5 + a * 0.45), 0.03 + 0.94 * l))
            rows.append(row)
        for i in range(segs):
            for k in range(4):
                q = (rows[i][k], rows[i][k + 1], rows[i + 1][k + 1], rows[i + 1][k])
                vs = [x[0] for x in q]
                if len(set(vs)) < 4: continue
                f = self.bm.faces.new(vs)
                for l, x in zip(f.loops, q): l[self.uv].uv = (x[1], x[2])
    def to_object(self, name):
        me = bpy.data.meshes.new(name); self.bm.to_mesh(me); self.bm.free()
        ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
        for p in me.polygons: p.use_smooth = True
        return ob

def surf_dist(c, d, maxd=0.25):
    """distância do ponto interno c até a superfície externa do corpo na direção d"""
    hit = TREE.ray_cast(c + d * maxd, -d, maxd)
    return (hit[0] - c).length if hit[0] is not None else None

# ================= OLHOS =================
eyes = []
for e in (eL, eR):
    sx = 1 if e.x > 0 else -1
    ys = []
    for k in range(12):
        an = k / 12 * 2 * math.pi
        o = Vector((e.x + 0.024 * FS * math.cos(an), -0.5, e.z + 0.013 * FS * math.sin(an)))
        h = TREE.ray_cast(o, Vector((0, 1, 0)), 0.45)
        if h[0] is not None: ys.append(h[0].y)
    yr = sorted(ys)[len(ys) // 2]
    r = 0.0115 * FS
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=r, location=(0, 0, 0))
    o = bpy.context.object; o.name = "Eye_l" if sx > 0 else "Eye_r"
    o.scale = (1.55, 0.9, 0.8); o.rotation_euler = (0, -0.30 * sx, 0)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    o.location = Vector((e.x + 0.002 * sx * FS, yr + r * 0.9 - 0.0015, e.z + 0.001))
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)
    for p in o.data.polygons: p.use_smooth = True
    eyes.append(o)

# ================= COROA DE GALHOS =================
headB = B("head"); htop = max(BV[:, 2])
crown = Builder()
def knotmod(knots, base_r):
    def f(i, a, s):
        k = 1.0 + sum(A * math.exp(-((s - s0) / w) ** 2) * (1 + 0.5 * math.cos(a * 2 + ph)) for s0, A, w, ph in knots)
        ridge = 1.0 + 0.07 * math.sin(a * 7 + 0.6 * math.sin(s * 35)) + 0.03 * math.sin(a * 13 + s * 90)
        return k * ridge
    return f
NSEG = 0
def grow(p, d, r0, L, depth, out, seedk):
    global NSEG
    rnd = random.Random(seedk)
    step = 0.011 if depth == 0 else 0.008
    n = max(3, int(L / step))
    pts, rad = [p.copy()], [r0]
    dd = d.normalized()
    kids = []
    nk = {0: 3, 1: 2, 2: 1}.get(depth, 0)
    kid_at = sorted(rnd.uniform(0.25, 0.8) for _ in range(nk))
    knots = [(rnd.uniform(0.2, 0.9) * L, rnd.uniform(0.15, 0.3), 0.012, rnd.uniform(0, 6)) for _ in range(rnd.randint(1, 2))]
    for i in range(1, n + 1):
        s = i / n
        jit = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))) * 0.22
        trop = Vector((0, 0, 1)) * 0.10 + out * 0.10
        dd = (dd + (jit + trop) * (step / 0.01) * 0.6).normalized()
        # dobra angulosa ocasional (nós)
        if rnd.random() < 0.06: dd = (dd + Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 0.5))) * 0.5).normalized()
        p = p + dd * (L / n)
        pts.append(p.copy())
        rad.append(max(0.0022, r0 * (1 - 0.78 * s ** 0.8)))
        while kids and False: pass
        if kid_at and s >= kid_at[0]:
            kid_at.pop(0)
            ax = dd.cross(Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1)))).normalized()
            cd = Quaternion(ax, math.radians(rnd.uniform(35, 60))) @ dd
            if cd.z < -0.1: cd.z = abs(cd.z)
            kids.append((p.copy(), cd, rad[-1] * 0.72, L * (1 - s) * rnd.uniform(0.6, 0.85)))
            knots.append((s * L, 0.28, 0.01, rnd.uniform(0, 6)))
    crown.tube(pts, rad, 8 if depth == 0 else 6, R_BARK, rmod=knotmod(knots, r0), tagval=1.0)
    NSEG += 1
    for i, (kp, kd, kr, kl) in enumerate(kids):
        if kl > 0.03 and depth < 3:
            grow(kp - kd * kr * 0.5, kd, kr, kl, depth + 1, out, seedk * 7 + i + 1)
    if depth >= 1:
        tips.append((pts[-1], (pts[-1] - pts[-2]).normalized()))
tips = []
hc = Vector((0, B("head").head_local.y, 0))
def scalp_point(x, y_rel, up=True):
    # ponto na superfície do crânio sobre (x, y): raio de cima pra baixo
    o = Vector((x, y_rel, htop + 0.1)); hit = TREE.ray_cast(o, Vector((0, 0, -1)), 0.5)
    return hit[0], hit[1]
roots = [(0.048, -0.07, 0.31, 0.0135, 0), (-0.048, -0.07, 0.31, 0.0135, 1),
         (0.064, -0.02, 0.22, 0.010, 2), (-0.066, -0.015, 0.21, 0.010, 3),
         (0.028, 0.015, 0.16, 0.008, 4), (-0.026, 0.02, 0.15, 0.008, 5), (0.0, 0.035, 0.12, 0.007, 6),
         (0.052, 0.04, 0.12, 0.0065, 7), (-0.05, 0.045, 0.11, 0.0065, 8)]
hy = B("head").head_local.y
for x, yo, Ln, r, k in roots:
    x *= FS; yo *= FS
    p, nrm = scalp_point(x, hy + yo)
    if p is None: continue
    outv = Vector((x, yo, 0)); outv = outv.normalized() if outv.length > 1e-4 else Vector((0, 1, 0))
    d = (nrm * 0.5 + Vector((0, 0, 1)) * 0.6 + outv * 0.55 + Vector((0, 0.18, 0))).normalized()
    grow(p - nrm * 0.012, d, r, Ln * 0.95, 0, outv, 100 + k)
# folhinhas nas pontas
for i, (tp, td) in enumerate(tips):
    if i % 2: continue
    rr = random.Random(i)
    for j in range(2):
        n = Vector((rr.gauss(0, 1), rr.gauss(0, 1), rr.gauss(0, 1))).normalized()
        dd = (td + Vector((rr.gauss(0, 0.6), rr.gauss(0, 0.6), rr.gauss(0, 0.6)))).normalized()
        crown.leaf(tp - td * 0.004, dd, n, rr.uniform(0.045, 0.065), rr.uniform(0.022, 0.03), tagval=1.0, segs=5)
crown_ob = crown.to_object("Crown")
print("crown segments", NSEG, "tips", len(tips), "verts", len(crown_ob.data.vertices))

# ================= CIPÓS NOS ANTEBRAÇOS E CANELAS =================
vines = Builder()
def vine_on(b0, b1, t0, t1, turns, phase, r, seed, leaves=3, extra=0.0):
    H = B(b0).head_local.copy(); Tt = B(b1).head_local.copy()
    a = (Tt - H); Ln = a.length; a.normalize()
    ref = Vector((0, 1, 0)) if abs(a.y) < 0.9 else Vector((1, 0, 0))
    u = a.cross(ref).normalized(); w = a.cross(u)
    rr = random.Random(seed)
    pts, rad = [], []
    N = int(Ln * (t1 - t0) * 120 * (1 + abs(turns) * 0.6)) + 8
    for i in range(N + 1):
        s = i / N; t = t0 + (t1 - t0) * s
        ph = phase + 2 * math.pi * turns * s + 0.3 * math.sin(s * 9 + seed)
        dvec = u * math.cos(ph) + w * math.sin(ph)
        c = H + a * (t * Ln)
        sd = surf_dist(c, dvec) or 0.05
        rad_i = r * (0.55 + 0.45 * math.sin(math.pi * min(1, s * 1.3 + 0.05)) ** 0.5)
        pts.append(c + dvec * (sd + rad_i * 0.55 + extra)); rad.append(rad_i)
    vines.tube(pts, rad, 6, R_VINE, rmod=lambda i, aa, s: 1 + 0.08 * math.sin(aa * 3 + s * 160), vscale=1.0)
    # gavinha solta na ponta superior
    for k in range(leaves):
        i = int((0.15 + 0.7 * (k + rr.random() * 0.5) / leaves) * N)
        p = pts[i]; tdir = (pts[min(i + 1, N)] - pts[i]).normalized()
        nout = (p - (H + a * ((p - H).dot(a)))).normalized()
        dd = (tdir * 0.5 + nout * 0.6 + Vector((rr.gauss(0, .3), rr.gauss(0, .3), rr.gauss(0, .3)))).normalized()
        vines.leaf(p, dd, nout, rr.uniform(0.04, 0.06), rr.uniform(0.02, 0.03), curl=0.3, segs=5)
for s, sg in (("l", 1), ("r", -1)):
    vine_on(f"lowerarm_{s}", f"hand_{s}", 0.08, 1.02, 2.3 * sg, 0.3, 0.0075, 1 if s == "l" else 2)
    vine_on(f"lowerarm_{s}", f"hand_{s}", 0.25, 0.98, -1.4 * sg, 2.5, 0.0045, 3 if s == "l" else 4, leaves=1)
    vine_on(f"calf_{s}", f"foot_{s}", 0.06, 0.97, -2.6 * sg, 1.0, 0.0085, 5 if s == "l" else 6)
    vine_on(f"calf_{s}", f"foot_{s}", 0.35, 0.95, 1.5 * sg, 3.6, 0.005, 7 if s == "l" else 8, leaves=1)
vines_ob = vines.to_object("Vines")

# ================= RAÍZES DOS PÉS =================
roots_b = Builder()
def foot_top(x, y):
    h = TREE.ray_cast(Vector((x, y, 0.13)), Vector((0, 0, -1)), 0.2)
    return h[0].z if h[0] is not None else 0.0
for s_, sx in (("l", 1), ("r", -1)):
    ank = B(f"foot_{s_}").head_local; ball = B(f"ball_{s_}").head_local
    fdir = Vector((ball.x - ank.x, ball.y - ank.y, 0)).normalized()
    side = Vector((-fdir.y, fdir.x, 0)) * (1 if sx > 0 else -1)
    if side.x * sx < 0: side = -side
    flen = (Vector((ball.x, ball.y, 0)) - Vector((ank.x, ank.y, 0))).length
    # (fração ao longo do pé onde nasce, lado no início, ângulo final, comprimento além do pé, raio, toe?)
    specs = [(0.45, 0.1, 0.0, 0.05, 0.012, 1), (0.40, 0.55, 0.45, 0.045, 0.0105, 1), (0.40, -0.5, -0.4, 0.045, 0.0105, 1),
             (0.25, 0.95, 1.25, 0.04, 0.009, 0), (0.2, -0.9, -1.2, 0.035, 0.0085, 0), (-0.05, 0.7, 2.3, 0.035, 0.008, 0),
             (-0.08, -0.6, -2.4, 0.03, 0.008, 0)]
    for k, (fa, sa, ang, ext, r, toe) in enumerate(specs):
        rr = random.Random(k * 13 + (1 if sx > 0 else 2))
        sa *= 0.035 * FS
        A0 = Vector((ank.x, ank.y, 0)) + fdir * (fa * flen) + side * sa
        A0.z = foot_top(A0.x, A0.y) - 0.012
        dend = (fdir * math.cos(ang) + side * math.sin(ang)).normalized()
        tipdist = flen * 1.12
        G = Vector((ank.x, ank.y, 0)) + fdir * tipdist * max(0.1, math.cos(ang)) + side * sa * 1.6 + dend * ext
        G.z = 0.0
        n = 22; pts, rad = [], []
        c1 = A0 + (fdir * 0.6 + side * (sa / 0.035) * 0.15) * 0.05 + Vector((0, 0, 0.012))
        c2 = G - dend * 0.05 + Vector((0, 0, 0.03))
        for i in range(n + 1):
            t = i / n
            p = (1 - t) ** 3 * A0 + 3 * (1 - t) ** 2 * t * c1 + 3 * (1 - t) * t * t * c2 + t ** 3 * G
            p = p + Vector((rr.gauss(0, 1), rr.gauss(0, 1), 0)) * 0.002 * math.sin(math.pi * t)
            rad_i = max(0.0018, r * (1 - 0.8 * t ** 1.3))
            if t > 0.12:
                zt = foot_top(p.x, p.y)
                if zt > p.z + 0.015: zt = 0.0
                p.z = max(p.z, zt + rad_i * 0.35, rad_i * 0.55)
            pts.append(p); rad.append(rad_i)
        roots_b.tube(pts, rad, 7, R_BARK, rmod=lambda i, aa, sv: 1 + 0.12 * math.sin(aa * 4 + sv * 90) + 0.05 * math.sin(aa * 9 + sv * 300), tagval=(10 + toe) * sx)
roots_ob = roots_b.to_object("FootRoots")

# ================= SAIA DE FOLHAS + CINTO =================
pel = B("pelvis").head_local
zb = pel.z + 0.06
cx, cy = 0.0, pel.y
def hull(z, nang=72, slab=0.015):
    sel = BVT[np.abs(BVT[:, 2] - z) < slab]
    ang = np.arctan2(sel[:, 1] - cy, sel[:, 0] - cx); rad = np.hypot(sel[:, 0] - cx, sel[:, 1] - cy)
    out = np.zeros(nang)
    for i in range(nang):
        a = -math.pi + 2 * math.pi * i / nang
        dd = np.abs((ang - a + math.pi) % (2 * math.pi) - math.pi)
        m = dd < 0.22
        out[i] = rad[m].max() if m.any() else 0.1
    # suaviza
    k = np.array([0.25, 0.5, 0.25])
    for _ in range(2): out = np.convolve(np.r_[out[-1], out, out[0]], k, "valid")
    return out
ZL = np.linspace(zb + 0.03, zb - 0.42, 24)
HULL = np.array([hull(z) for z in ZL])
for i in range(1, len(ZL)):  # saia nunca entra (cai reta ou abre)
    HULL[i] = np.maximum(HULL[i], HULL[i - 1] * 0.985)
def hull_r(a, z):
    fi = (a + math.pi) / (2 * math.pi) * 72; i0 = int(math.floor(fi)) % 72; i1 = (i0 + 1) % 72; ft = fi - math.floor(fi)
    zi = (ZL[0] - z) / (ZL[0] - ZL[-1]) * (len(ZL) - 1); zi = min(max(zi, 0), len(ZL) - 1.001)
    j0 = int(zi); jt = zi - j0
    r0 = HULL[j0, i0] * (1 - ft) + HULL[j0, i1] * ft; r1 = HULL[j0 + 1, i0] * (1 - ft) + HULL[j0 + 1, i1] * ft
    return r0 * (1 - jt) + r1 * jt
skirt = Builder()
leafw = skirt.bm.verts.layers.float.new("lw")   # fração ao longo da folha (0 topo, 1 ponta)
NL = 22
for layer in (0, 1):
    for i in range(NL):
        rr = random.Random(i * 31 + layer * 7)
        a0 = -math.pi + 2 * math.pi * (i + 0.5 * layer + rr.uniform(-0.15, 0.15)) / NL
        front = -math.sin(a0)   # 1 = frente (-y)
        Ln = rr.uniform(0.26, 0.33) - 0.05 * layer + 0.04 * max(0, front) - 0.02 * max(0, -front)
        Wd = rr.uniform(0.075, 0.095)
        segs, cols = 12, 6
        rows = []
        for si in range(segs + 1):
            l = si / segs
            wprof = Wd * (0.45 + 0.55 * math.sin(math.pi * min(1.0, 0.25 + l * 0.85))) * (1 - l ** 3)
            z = zb - l * Ln
            row = []
            for k in range(cols + 1):
                ac = -1 + 2 * k / cols
                hr = hull_r(a0, z)
                ang = a0 + ac * wprof * 0.5 / max(hr, 0.08)
                rr_ = hull_r(ang, z) + 0.010 + 0.007 * layer + 0.006 * (1 - abs(ac)) + 0.03 * l * l + 0.003 * math.sin(l * 9 + i)
                p = Vector((cx + rr_ * math.cos(ang), cy + rr_ * math.sin(ang), z + 0.004 * (1 - abs(ac)) * l))
                v = skirt.bm.verts.new(p); v[skirt.tag] = a0; v[leafw] = l
                row.append((v, R_LEAF[0] + (R_LEAF[1] - R_LEAF[0]) * (0.5 + ac * 0.45), 0.03 + 0.94 * l))
            rows.append(row)
        for si in range(segs):
            for k in range(cols):
                q = (rows[si][k], rows[si][k + 1], rows[si + 1][k + 1], rows[si + 1][k])
                f = skirt.bm.faces.new([x[0] for x in q])
                for lp, x in zip(f.loops, q): lp[skirt.uv].uv = (x[1], x[2])
skirt_ob = skirt.to_object("Skirt")
# cinto trançado: 3 cordões em hélice sobre o casco
belt = Builder()
N = 140
for st in range(3):
    pts, rad = [], []
    for k in range(N + 1):
        a = -math.pi + 2 * math.pi * k / N
        z = zb + 0.012
        r = hull_r(a, z) + 0.019
        ph = a * 18 + st * 2 * math.pi / 3
        pts.append(Vector((cx + (r + 0.006 * math.cos(ph)) * math.cos(a), cy + (r + 0.006 * math.cos(ph)) * math.sin(a), z + 0.008 * math.sin(ph))))
        rad.append(0.0062)
    belt.tube(pts, rad, 6, R_FIBER, cap=False, vscale=3.0)
# nó e pontas penduradas na frente-esquerda
ka = -math.pi * 0.62; kr = hull_r(ka, zb) + 0.03
knot = Vector((cx + kr * math.cos(ka), cy + kr * math.sin(ka), zb + 0.008))
for sg, Ln in ((1, 0.22), (-1, 0.18)):
    pts = [knot + Vector((sg * 0.012 * t + 0.006 * math.sin(t * 4), -0.012 * math.sin(t * 2.0), -Ln * t)) for t in np.linspace(0, 1, 14)]
    belt.tube(pts, [0.0075 * (1 - 0.3 * t) for t in np.linspace(0, 1, 14)], 6, R_FIBER, vscale=3.0)
bk = bmesh.ops.create_icosphere(belt.bm, subdivisions=2, radius=0.016, matrix=Matrix.Translation(knot))
belt_ob = belt.to_object("Belt")
for p in belt_ob.data.polygons:
    if p.loop_total == 3 and all(belt_ob.data.uv_layers[0].data[l].uv.length == 0 for l in p.loop_indices):
        for l in p.loop_indices: belt_ob.data.uv_layers[0].data[l].uv = (0.7, 0.5)

# ================= PESOS =================
def rigid(ob, bone):
    vg = ob.vertex_groups.new(name=bone); vg.add(list(range(len(ob.data.vertices))), 1.0, "REPLACE")
def finish(ob):
    m = ob.modifiers.new("Armature", "ARMATURE"); m.object = arm; ob.parent = arm
for e in eyes: rigid(e, "head"); finish(e)
rigid(crown_ob, "head"); finish(crown_ob)
def transfer(ob, src, mapping="POLYINTERP_NEAREST"):
    dt = ob.modifiers.new("dt", "DATA_TRANSFER"); dt.object = src
    dt.use_vert_data = True; dt.data_types_verts = {"VGROUP_WEIGHTS"}; dt.vert_mapping = mapping
    dt.layers_vgroup_select_src = "ALL"; dt.layers_vgroup_select_dst = "NAME"
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.datalayout_transfer(modifier="dt")
    bpy.ops.object.modifier_apply(modifier="dt")
    finish(ob)
transfer(vines_ob, body); transfer(belt_ob, body)
# raízes: dedos -> ball, resto -> foot
tg = roots_ob.data.attributes["tag"].data
for s, sx in (("l", 1), ("r", -1)):
    vf = roots_ob.vertex_groups.get(f"foot_{s}") or roots_ob.vertex_groups.new(name=f"foot_{s}")
    vb = roots_ob.vertex_groups.get(f"ball_{s}") or roots_ob.vertex_groups.new(name=f"ball_{s}")
    for i, d in enumerate(tg):
        v = d.value
        if v * sx <= 0: continue
        toe = abs(v) - 10
        if toe > 0.5: vb.add([i], 1.0, "REPLACE")
        else: vf.add([i], 1.0, "REPLACE")
finish(roots_ob)
# saia: topo na pelve, ponta divide entre pelve e coxas
sa = skirt_ob.data.attributes["tag"].data; sl = skirt_ob.data.attributes["lw"].data
vp = skirt_ob.vertex_groups.new(name="pelvis"); vl = skirt_ob.vertex_groups.new(name="thigh_l"); vr = skirt_ob.vertex_groups.new(name="thigh_r")
for i in range(len(skirt_ob.data.vertices)):
    a0 = sa[i].value; l = sl[i].value
    x = math.cos(a0)
    side = min(1, max(0, 0.5 + x * 0.9))
    th = 0.72 * (l ** 1.2)
    vp.add([i], 1 - th, "REPLACE"); vl.add([i], th * side, "REPLACE"); vr.add([i], th * (1 - side), "REPLACE")
finish(skirt_ob)
bm0.free()
bpy.ops.wm.save_as_mainfile(filepath=OUT + "m_geo.blend")
print("OK", {o.name: len(o.data.vertices) for o in bpy.data.objects if o.type == "MESH"})
