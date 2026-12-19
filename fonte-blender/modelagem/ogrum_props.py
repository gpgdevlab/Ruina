"""Ogrum: avental de couro de ferreiro (bib + duas abas de perna, tachas), cinto com fivela, alças, braçadeiras de
ferro com elos quebrados, punho-bigorna (direito), brasas dos olhos, materiais. Lê out/ogrum/o_body.blend e grava
out/ogrum/o_geo.blend.  uso: bvenv/python ogrum_props.py"""
import sys, bpy, bmesh, math, json
sys.path.insert(0, "/home/ruina/work/scripts")
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
from ogrum_noise import fbm, smoothstep, hash1, vnoise

OUT = "/home/ruina/work/out/ogrum/"
bpy.ops.wm.open_mainfile(filepath=OUT + "o_body.blend")
arm = bpy.data.objects["Ogrum"]; body = bpy.data.objects["Body"]
BN = arm.data.bones
H = lambda n: BN[n].head_local.copy()
Tl = lambda n: BN[n].tail_local.copy()
eL, eR = [Vector(e) for e in np.load(OUT + "eyes.npy")]
bmb = bmesh.new(); bmb.from_mesh(body.data); bmb.normal_update()
TREE = BVHTree.FromBMesh(bmb)
rng = np.random.default_rng(7)


def cast(o, d, maxd=3.0, tree=None):
    h = (tree or TREE).ray_cast(Vector(o), Vector(d).normalized(), maxd)
    return h[0], h[1]


def to_obj(name, V, F, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in V], [], [tuple(f) for f in F]); me.update()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    for p in me.polygons: p.use_smooth = smooth
    return ob


def grid_faces(nr, nc, skip=None, wrap=False):
    F = []
    cc = nc if wrap else nc - 1
    for i in range(nr - 1):
        for j in range(cc):
            if skip and skip(i, j): continue
            j2 = (j + 1) % nc
            F.append((i * nc + j, i * nc + j2, (i + 1) * nc + j2, (i + 1) * nc + j))
    return F


def solidify(ob, t, off=-1.0, rim=True):
    m = ob.modifiers.new("sol", "SOLIDIFY"); m.thickness = t; m.offset = off; m.use_rim = rim
    m.use_even_offset = True
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier="sol")


def subsurf(ob, lv=1):
    bpy.context.view_layer.objects.active = ob
    s = ob.modifiers.new("S", "SUBSURF"); s.levels = lv; s.render_levels = lv
    bpy.ops.object.modifier_apply(modifier="S")


def set_cols(ob, col, emit=None):
    n = len(ob.data.vertices)
    if emit is None: emit = np.zeros((n, 3))
    for nm, arr in (("c_base", col), ("c_emit", emit)):
        if nm in ob.data.color_attributes: ob.data.color_attributes.remove(ob.data.color_attributes[nm])
        at = ob.data.color_attributes.new(nm, "FLOAT_COLOR", "POINT")
        at.data.foreach_set("color", np.concatenate([np.clip(arr, 0, 2), np.ones((n, 1))], 1).astype(np.float32).ravel())


def vco(ob):
    n = len(ob.data.vertices); P = np.zeros(n * 3); ob.data.vertices.foreach_get("co", P)
    N = np.zeros(n * 3); ob.data.vertices.foreach_get("normal", N)
    return P.reshape(-1, 3), N.reshape(-1, 3)


def setco(ob, P):
    ob.data.vertices.foreach_set("co", P.ravel()); ob.data.update()


def finish(ob):
    m = ob.modifiers.new("Armature", "ARMATURE"); m.object = arm; ob.parent = arm


def rigid(ob, bone):
    vg = ob.vertex_groups.new(name=bone); vg.add(list(range(len(ob.data.vertices))), 1.0, "REPLACE")
    finish(ob)


def transfer(ob, src):
    dt = ob.modifiers.new("dt", "DATA_TRANSFER"); dt.object = src
    dt.use_vert_data = True; dt.data_types_verts = {"VGROUP_WEIGHTS"}; dt.vert_mapping = "POLYINTERP_NEAREST"
    dt.layers_vgroup_select_src = "ALL"; dt.layers_vgroup_select_dst = "NAME"
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.datalayout_transfer(modifier="dt")
    bpy.ops.object.modifier_apply(modifier="dt")
    finish(ob)


# ====================================================================== AVENTAL
Z_TOP, Z_WAIST, Z_SPLIT, Z_BOT = 1.45, 1.17, 1.00, 0.42
NR, NC = 84, 46
thr, thl = H("thigh_r"), H("thigh_l"); car = H("calf_r")


def halfw(z):
    if z > Z_WAIST: return 0.15 + (0.245 - 0.15) * smoothstep(Z_TOP, Z_WAIST - 0.02, z)
    return 0.245


def cxleg(z):     # centro da coxa (x>0) em z
    t = np.clip((thr.z - z) / (thr.z - car.z), 0, 1.2)
    return abs(thr.x) + (abs(car.x) - abs(thr.x)) * t


zs = np.linspace(Z_TOP, Z_BOT, NR)
ss = np.linspace(0, 1, NC)
mid = NC // 2      # colunas mid-1 e mid são as bordas internas da fenda
X = np.zeros((NR, NC)); Y = np.zeros((NR, NC)); HIT = np.zeros((NR, NC))
for i, z in enumerate(zs):
    hw = halfw(z)
    up = np.linspace(-hw, hw, NC)
    cx = cxleg(z); pw = 0.112 + 0.008 * (1 - smoothstep(0.5, 0.9, z))
    lo = np.zeros(NC)
    for j in range(NC):
        if j < mid:
            t = j / (mid - 1); lo[j] = -(cx + pw) + t * (2 * pw - 0.012)
        else:
            t = (j - mid) / (NC - mid - 1); lo[j] = (cx - pw + 0.012) + t * (2 * pw - 0.012)
    k = smoothstep(Z_SPLIT + 0.05, Z_SPLIT - 0.06, z)
    X[i] = up * (1 - k) + lo * k
    for j in range(NC):
        h, _ = cast((X[i, j], -1.2, z), (0, 1, 0))
        if h is not None: Y[i, j] = h.y; HIT[i, j] = 1
        else: Y[i, j] = np.nan
    # preenche faltas com o vizinho válido mais perto
    v = ~np.isnan(Y[i])
    if v.any():
        Y[i, ~v] = np.interp(np.where(~v)[0], np.where(v)[0], Y[i, v])
yb = Y.copy()
off = 0.016 + 0.006 * smoothstep(Z_SPLIT, Z_BOT, zs)[:, None]
Y = Y - off
# suaviza (couro grosso não entra nos sulcos), mantém fora do corpo e cai reto a partir da barriga
for it in range(40):
    Yp = np.pad(Y, 1, mode="edge")
    Ys = (Yp[:-2, 1:-1] + Yp[2:, 1:-1] + Yp[1:-1, :-2] + Yp[1:-1, 2:]) / 4
    Y = Y + 0.6 * (Ys - Y)
    Y = np.minimum(Y, yb - 0.010)
dz = zs[0] - zs[1]
for i in range(1, NR):
    lim = Y[i - 1] + (0.10 if zs[i] > Z_SPLIT + 0.02 else 0.35) * dz
    Y[i] = np.minimum(Y[i], np.maximum(lim, yb[i] - 0.06))
# dobras: vincos horizontais nas abas (dobra do quadril e do joelho) + ondulação de couro
S_, Z_ = np.meshgrid(ss, zs)
fold = (0.006 * np.exp(-((Z_ - 0.93) / 0.03) ** 2) * np.sin(S_ * 40 + 1.0) + 0.004 * np.exp(-((Z_ - 0.60) / 0.05) ** 2)
        * np.sin(Z_ * 90 + S_ * 6) + 0.003 * np.sin(Z_ * 37 + np.sin(S_ * 9) * 2))
lower = smoothstep(Z_SPLIT + 0.04, Z_SPLIT - 0.05, Z_)
Y = Y - fold * (0.4 + 0.6 * lower)
# barra de baixo levemente aberta para frente
Y = Y - 0.012 * smoothstep(Z_BOT + 0.08, Z_BOT, Z_)
V = np.stack([X, Y, Z_], -1).reshape(-1, 3)


def skip(i, j):
    return j == mid - 1 and zs[i + 1] < Z_SPLIT - 0.01


F = grid_faces(NR, NC, skip)
apron = to_obj("Avental", V, F)
# UV-ish coordenadas para cor: s, z
S_flat = S_.ravel(); Z_flat = Z_.ravel()
apron["ns"] = len(V)
subsurf(apron, 1)
solidify(apron, 0.008, off=1.0)

# ====================================================================== CINTO
_bm2 = bmesh.new()
for _o in (body, apron): _bm2.from_mesh(_o.data)
TREE2 = BVHTree.FromBMesh(_bm2)
_bm3 = bmesh.new(); _bm3.from_mesh(apron.data); TREE_AP = BVHTree.FromBMesh(_bm3)
def ring_band(z0, width, thick, cen_y=0.0, nang=72, nz=5, extra=0.004):
    V = []; F = []
    for k in range(nz):
        z = z0 - width / 2 + width * k / (nz - 1)
        for a in range(nang):
            th = 2 * math.pi * a / nang
            d = Vector((math.sin(th), -math.cos(th), 0))
            c = Vector((0, cen_y, z))
            h, _ = cast(c, d, 0.6)                       # de dentro para fora: só o tronco
            r = (h - c).length if h is not None else 0.25
            h2, _ = cast(c + d * 0.6, -d, 0.6, TREE_AP)     # avental por cima
            if h2 is not None and (h2 - c).length < r + 0.12: r = max(r, (h2 - c).length)
            bulge = 0.002 * math.sin(math.pi * k / (nz - 1))
            V.append(c + d * (r + extra + bulge))
    F = grid_faces(nz, nang, wrap=True)
    return V, F


bV, bF = ring_band(Z_WAIST - 0.01, 0.075, 0.013, cen_y=0.0)
belt = to_obj("Cinto", bV, bF)
solidify(belt, 0.013, off=-1.0)

# ====================================================================== ALÇAS (sobre os ombros/trapézio)
def strap(x, w=0.05, nang=40, th0=-0.05, th1=1.25):
    V = []
    c = Vector((x, 0.01, Z_TOP + 0.04))
    for a in range(nang):
        th = math.pi * (th0 + (th1 - th0) * a / (nang - 1))
        d = Vector((0, -math.cos(th), math.sin(th)))
        for k, dx in enumerate((-w / 2, 0, w / 2)):
            o = c + Vector((dx, 0, 0))
            h, _ = cast(o + d * 0.8, -d, 0.8, TREE2)
            r = (h - o).length if h is not None else 0.2
            V.append(o + d * (r + 0.006))
    F = grid_faces(nang, 3)
    return V, F


sV, sF = [], []
for x in (-0.135, 0.135):
    v_, f_ = strap(x)
    sF += [tuple(i + len(sV) for i in f) for f in f_]; sV += v_
straps = to_obj("Alcas", sV, sF)
solidify(straps, 0.009, off=-1.0)

# ====================================================================== TACHAS (bordas do avental + cruz no peito)
stud_pts = []
Vg = V.reshape(NR, NC, 3)
def add_stud(p, n, r=0.0085):
    stud_pts.append((Vector(p), Vector(n).normalized(), r))


def grid_normal(i, j):
    a = Vg[min(i + 1, NR - 1), j] - Vg[max(i - 1, 0), j]
    b = Vg[i, min(j + 1, NC - 1)] - Vg[i, max(j - 1, 0)]
    n = np.cross(b, a); n = n / (np.linalg.norm(n) + 1e-9)
    if n[1] > 0: n = -n
    return n


for i in range(2, NR - 2, 3):
    for j in (1, NC - 2):
        p = Vg[i, j]; n = grid_normal(i, j); add_stud(p - n * -0.009, n)
    if zs[i] < Z_SPLIT - 0.04:
        for j in (mid - 2, mid + 1):
            p = Vg[i, j]; n = grid_normal(i, j); add_stud(p + n * 0.009, n)
for j in range(2, NC - 2, 3):
    for i in (1, NR - 2):
        if i == NR - 2 or abs(Vg[i, j][0]) < halfw(zs[i]) - 0.01:
            p = Vg[i, j]; n = grid_normal(i, j); add_stud(p + n * 0.009, n)
# placa de tachas no peito do avental (losango)
ic = int(np.argmin(np.abs(zs - 1.36))); jc = NC // 2
for di, dj in ((0, 0), (-3, 0), (3, 0), (0, -3), (0, 3), (-6, 0), (6, 0), (0, -6), (0, 6)):
    p = Vg[ic + di, jc + dj]; n = grid_normal(ic + di, jc + dj); add_stud(p + n * 0.009, n, 0.010)
SV, SF = [], []
for p, n, r in stud_pts:
    q = n.to_track_quat("Z", "Y")
    rings = []
    for a in range(4):
        el = (a / 3) * (math.pi / 2)
        rr = r * math.cos(el); zz = r * 0.55 * math.sin(el)
        ring = []
        for b in range(8):
            th = 2 * math.pi * b / 8
            ring.append(len(SV)); SV.append(p + q @ Vector((rr * math.cos(th), rr * math.sin(th), zz - 0.002)))
        rings.append(ring)
    for a in range(3):
        for b in range(8):
            SF.append((rings[a][b], rings[a][(b + 1) % 8], rings[a + 1][(b + 1) % 8], rings[a + 1][b]))
    SF.append(tuple(rings[0][::-1]))
studs = to_obj("Tachas", SV, SF)

# ====================================================================== BRAÇADEIRAS + ELOS
def bracer(s):
    h0, h1 = H("lowerarm_" + s), H("hand_" + s)
    ax = (h1 - h0); L = ax.length; ax.normalize()
    ref = Vector((0, 0, 1)) if abs(ax.z) < 0.9 else Vector((1, 0, 0))
    u = ax.cross(ref).normalized(); w = ax.cross(u)
    big = s == "r"
    t0, t1 = (0.50, 0.95) if big else (0.60, 0.95)
    nt, na = 14, 40
    V = []; Rr = []
    for k in range(nt):
        t = t0 + (t1 - t0) * k / (nt - 1)
        c = h0 + ax * (L * t)
        row = []
        for a in range(na):
            th = 2 * math.pi * a / na
            d = u * math.cos(th) + w * math.sin(th)
            hh, _ = cast(c, d, 0.3)
            r = (hh - c).length if hh is not None else 0.06
            row.append(r)
        Rr.append(row)
    Rr = np.array(Rr)
    # raio liso (a placa de ferro não segue cada placa de pedra): média móvel + folga
    Rm = np.maximum(Rr, np.percentile(Rr, 60, axis=1, keepdims=True) * 0.92)
    for _ in range(6):
        Rm = (np.roll(Rm, 1, 1) + np.roll(Rm, -1, 1) + 2 * Rm) / 4
    Rm = np.maximum(Rm, Rr) + 0.010
    tt = np.linspace(0, 1, nt)
    rim = 0.007 * (np.exp(-((tt - 0.04) / 0.07) ** 2) + np.exp(-((tt - 0.96) / 0.07) ** 2))
    if big: rim += 0.006 * np.exp(-((tt - 0.5) / 0.05) ** 2)
    Rm = Rm + rim[:, None]
    for k in range(nt):
        t = t0 + (t1 - t0) * k / (nt - 1)
        c = h0 + ax * (L * t)
        for a in range(na):
            th = 2 * math.pi * a / na
            d = u * math.cos(th) + w * math.sin(th)
            V.append(c + d * Rm[k, a])
    F = grid_faces(nt, na, wrap=True)
    return V, F, (h0, ax, L, u, w, Rm, t0, t1)


def link(c, a1, a2, rx, ry, rt, gap=0.0, nseg=20, nring=8):
    """elo oval: centro c, eixos a1 (comprido), a2; raio do tubo rt; gap = fração aberta (elo quebrado)."""
    V = []; F = []
    nseg_used = int(nseg * (1 - gap)) + 1
    n3 = a1.cross(a2).normalized()
    for i in range(nseg_used):
        th = 2 * math.pi * (i / nseg) + math.pi * gap
        p = c + a1 * (rx * math.cos(th)) + a2 * (ry * math.sin(th))
        tg = (-a1 * (rx * math.sin(th)) + a2 * (ry * math.cos(th))).normalized()
        nn = (p - c).normalized(); nn = (nn - nn.dot(tg) * tg).normalized()
        for k in range(nring):
            ph = 2 * math.pi * k / nring
            V.append(p + (nn * math.cos(ph) + n3 * math.sin(ph)) * rt)
    closed = gap == 0.0
    rows = nseg_used if not closed else nseg
    for i in range(rows - (0 if closed else 1)):
        i2 = (i + 1) % nseg_used
        for k in range(nring):
            k2 = (k + 1) % nring
            F.append((i * nring + k, i * nring + k2, i2 * nring + k2, i2 * nring + k))
    if not closed:
        F.append(tuple(range(nring))[::-1]); F.append(tuple((nseg_used - 1) * nring + k for k in range(nring)))
    if closed:   # usou nseg_used = nseg+1 pontos; remove a última fileira repetida
        V = V[:nseg * nring]
        F = [tuple(x % (nseg * nring) for x in f) for f in F]
    return V, F


iron_parts = {}
for s in "lr":
    V_, F_, info = bracer(s)
    ob = to_obj("Bracadeira_" + s, V_, F_)
    solidify(ob, 0.008, off=-1.0)
    iron_parts["bracer_" + s] = ob
    h0, ax, Lb, u, w, Rm, t0, t1 = info
    # rebites em volta
    RV, RF = [], []
    tt = (t0 + 0.08 * (t1 - t0), t1 - 0.08 * (t1 - t0)) + ((t0 + 0.5 * (t1 - t0),) if s == "r" else ())
    for t in tt:
        k = int(round((t - t0) / (t1 - t0) * (len(Rm) - 1)))
        for a in range(0, 40, 5):
            th = 2 * math.pi * a / 40
            d = u * math.cos(th) + w * math.sin(th)
            p = h0 + ax * (Lb * t) + d * (Rm[k, a] + 0.001)
            q = d.to_track_quat("Z", "Y")
            base = len(RV); r = 0.0065 if s == "r" else 0.0055
            for e in range(3):
                el = e / 2 * (math.pi / 2)
                for b in range(6):
                    tb = 2 * math.pi * b / 6
                    RV.append(p + q @ Vector((r * math.cos(el) * math.cos(tb), r * math.cos(el) * math.sin(tb), r * 0.6 * math.sin(el))))
            for e in range(2):
                for b in range(6):
                    RF.append((base + e * 6 + b, base + e * 6 + (b + 1) % 6, base + (e + 1) * 6 + (b + 1) % 6, base + (e + 1) * 6 + b))
    iron_parts["rivets_" + s] = to_obj("Rebites_" + s, RV, RF)
    # elos pendurados embaixo do pulso (lado de baixo do antebraço no repouso)
    down = Vector((0, 0, -1)); down = (down - down.dot(ax) * ax).normalized()
    side = ax.cross(down).normalized()
    tl = t1 - 0.12
    k = int(round((tl - t0) / (t1 - t0) * (len(Rm) - 1)))
    rr = float(Rm[k].max())
    p0 = h0 + ax * (Lb * tl) + down * (rr + 0.006)
    LV, LF = [], []
    sc = 1.25 if s == "r" else 1.0
    chain = [(p0 + down * 0.012 * sc, down, ax, 0.018, 0.011, 0.0042, 0.0),
             (p0 + down * 0.040 * sc, down, side, 0.018, 0.011, 0.0042, 0.0),
             (p0 + down * 0.068 * sc + side * 0.004, (down + side * 0.35).normalized(), ax, 0.018, 0.011, 0.0042, 0.28)]
    if s == "l": chain = chain[:2] + [(p0 + down * 0.066 + ax * 0.004, (down - ax * 0.4).normalized(), side, 0.017, 0.010, 0.004, 0.30)]
    for c, a1, a2, rx, ry, rt, gap in chain:
        v_, f_ = link(c, a1, a2, rx * sc, ry * sc, rt * sc, gap)
        LF += [tuple(i + len(LV) for i in f) for f in f_]; LV += v_
    iron_parts["chain_" + s] = to_obj("Elos_" + s, LV, LF)

# ====================================================================== PUNHO-BIGORNA (mão direita)
FIST = {}
for fg in ("index", "middle", "ring", "pinky"):
    for k, a in ((1, 75), (2, 95), (3, 60)): FIST[f"{fg}_0{k}_r"] = Quaternion((1, 0, 0), math.radians(a))
for k, a in ((1, 30), (2, 30), (3, 40)): FIST[f"thumb_0{k}_r"] = Quaternion((1, 0, 0), math.radians(a))
for pb in arm.pose.bones: pb.rotation_mode = "QUATERNION"
for n, q in FIST.items(): arm.pose.bones[n].rotation_quaternion = q
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
be = body.evaluated_get(dg); me = be.to_mesh()
Pp = np.array([v.co[:] for v in me.vertices]); be.to_mesh_clear()
names = ["hand_r"] + [n for n in FIST]
gi = {body.vertex_groups[n].index for n in names}
wsel = np.zeros(len(body.data.vertices))
for v in body.data.vertices:
    wsel[v.index] = sum(g.weight for g in v.groups if g.group in gi)
FP = Pp[wsel > 0.6]
for n in FIST: arm.pose.bones[n].rotation_quaternion = Quaternion()
bpy.context.view_layer.update()
hh = H("hand_r")
along = (H("middle_01_r") - hh).normalized()
across = (H("index_01_r") - H("pinky_01_r")); across = (across - across.dot(along) * along).normalized()
dors = along.cross(across).normalized()
Mh = Matrix((along, across, dors)).transposed()        # colunas a, s, d
Lc = (FP - np.array(hh)) @ np.array(Mh)                # coords locais (a, s, d)
amin, smin, dmin = Lc.min(0); amax, smax, dmax = Lc.max(0)
akn = (H("middle_01_r") - hh).length
print("FIST local a[%.3f %.3f] s[%.3f %.3f] d[%.3f %.3f] knuckle %.3f" % (amin, amax, smin, smax, dmin, dmax, akn))
# bloco: cobre dorso + nós dos dedos + frente do punho fechado
a0, a1 = akn * 0.25, amax + 0.018
s0, s1 = smin - 0.014, smax + 0.012
d0, d1 = dmin + (dmax - dmin) * 0.30, dmax + 0.026
ca, cs, cd = (a0 + a1) / 2, (s0 + s1) / 2, (d0 + d1) / 2
ra, rs, rd = (a1 - a0) / 2, (s1 - s0) / 2, (d1 - d0) / 2
CV, CF = [], []
nu, nv = 32, 18
ex = 0.28                                  # quinas quase retas, arredondadas


def spow(x, e): return math.copysign(abs(x) ** e, x)


for i in range(nv + 1):
    v = -math.pi / 2 + math.pi * i / nv
    for j in range(nu):
        u = 2 * math.pi * j / nu
        la = spow(math.cos(v), ex) * spow(math.cos(u), ex)
        ls = spow(math.cos(v), ex) * spow(math.sin(u), ex)
        ld = spow(math.sin(v), ex)
        # face de cima (bigorna) mais larga que a base: trapézio
        wid = 1.0 + 0.12 * (ld + 1) / 2
        CV.append((ca + ra * la * (1.0 + 0.06 * (ld + 1) / 2), cs + rs * ls * wid, cd + rd * ld))
for i in range(nv):
    for j in range(nu):
        j2 = (j + 1) % nu
        CF.append((i * nu + j, i * nu + j2, (i + 1) * nu + j2, (i + 1) * nu + j))
CV = np.array(CV)
# chifre da bigorna para o lado do mindinho (s-), curvando para a frente
HV, HF = [], []
nh, nr_ = 12, 10
base_c = np.array([ca + ra * 0.15, s0 + 0.01, cd + rd * 0.35])
for i in range(nh):
    t = i / (nh - 1)
    c = base_c + np.array([0.030 * t * t + 0.010 * t, -0.060 * t, 0.004 * t])
    r = 0.022 * (1 - t) ** 1.15 + 0.0025
    tg = np.array([0.060 * t + 0.010, -0.060, 0.004]); tg /= np.linalg.norm(tg)
    n1 = np.array([0, 0, 1.0]); n1 = n1 - n1.dot(tg) * tg; n1 /= np.linalg.norm(n1); n2 = np.cross(tg, n1)
    for k in range(nr_):
        ph = 2 * math.pi * k / nr_
        HV.append(c + (n1 * math.cos(ph) * 0.85 + n2 * math.sin(ph)) * r)
for i in range(nh - 1):
    for k in range(nr_):
        k2 = (k + 1) % nr_
        HF.append((i * nr_ + k, i * nr_ + k2, (i + 1) * nr_ + k2, (i + 1) * nr_ + k))
HF.append(tuple((nh - 1) * nr_ + k for k in range(nr_)))
HV = np.array(HV)
allV = np.concatenate([CV, HV]); allF = CF + [tuple(x + len(CV) for x in f) for f in HF]
Wv = (allV @ np.array(Mh).T) + np.array(hh)            # local -> repouso
cap = to_obj("Bigorna", Wv, allF)
subsurf(cap, 2)
# marteladas (covinhas Voronoi), lascas nas quinas, rebites grandes no topo
Pc, Nc = vco(cap)
from ogrum_vor import voronoi_simple
F1, F2, I1 = voronoi_simple(Pc, 0.018, 9)
dimp = -0.0016 * (1 - smoothstep(0.0, 0.009, F1)) * (0.6 + 0.4 * hash1(I1, 3))
chip = -0.002 * smoothstep(0.62, 0.75, fbm(Pc, 40.0, 3, 4))
setco(cap, Pc + Nc * (dimp + chip)[:, None])
iron_parts["cap"] = cap

# ====================================================================== BRASAS DOS OLHOS
EV, EF = [], []
for e in (eL, eR):
    h, _ = cast((e.x, -0.8, e.z), (0, 1, 0))
    yc = h.y + 0.004 if h is not None else e.y
    r = 0.0105
    base = len(EV)
    for i in range(7):
        v = -math.pi / 2 + math.pi * i / 6
        for j in range(10):
            u = 2 * math.pi * j / 10
            EV.append((e.x + r * 1.35 * math.cos(v) * math.cos(u), yc + r * 0.8 * math.cos(v) * math.sin(u), e.z + r * 0.8 * math.sin(v)))
    for i in range(6):
        for j in range(10):
            EF.append((base + i * 10 + j, base + i * 10 + (j + 1) % 10, base + (i + 1) * 10 + (j + 1) % 10, base + (i + 1) * 10 + j))
eyes = to_obj("Brasas", EV, EF)

# ====================================================================== cores por vértice
# couro do avental
for ob, dark in ((apron, 1.0), (belt, 0.62), (straps, 0.75)):
    P, N = vco(ob)
    v1 = fbm(P, 6.0, 3, 21); v2 = fbm(P, 40.0, 3, 22)
    c = np.array([0.090, 0.044, 0.020]) * dark * (0.7 + 0.6 * v1[:, None]) * (0.85 + 0.3 * v2[:, None])
    burn = smoothstep(0.56, 0.66, fbm(P, 5.0, 4, 23) * 0.7 + fbm(P, 30.0, 2, 24) * 0.3)
    if ob is apron: burn = np.maximum(burn, smoothstep(0.42, 0.35, P[:, 2]) * smoothstep(0.4, 0.6, v2))  # barra chamuscada
    c = c + (np.array([0.016, 0.010, 0.008]) - c) * (burn * 0.9)[:, None]
    ember = smoothstep(0.66, 0.70, fbm(P, 5.0, 4, 23) * 0.7 + fbm(P, 30.0, 2, 24) * 0.3) * smoothstep(0.6, 0.7, v2)
    em = np.array([1.0, 0.3, 0.05])[None, :] * (ember * 0.0)[:, None]
    set_cols(ob, c, em)
for nm, ob in iron_parts.items():
    P, N = vco(ob)
    v1 = fbm(P, 12.0, 3, 31); v2 = fbm(P, 70.0, 2, 32)
    c = np.array([0.060, 0.062, 0.068]) * (0.7 + 0.6 * v1[:, None]) * (0.85 + 0.3 * v2[:, None])
    rust = smoothstep(0.6, 0.7, fbm(P, 9.0, 3, 33))
    c = c + (np.array([0.07, 0.030, 0.012]) - c) * (rust * 0.5)[:, None]
    em = np.zeros_like(c)
    if nm == "cap":   # face de golpe da bigorna em brasa (fresca da forja) perto da frente
        Lc2 = (P - np.array(hh)) @ np.array(Mh)
        hot = smoothstep(a1 - 0.03, a1 - 0.002, Lc2[:, 0]) * smoothstep(0.45, 0.6, fbm(P, 30.0, 2, 35))
        em = np.array([1.0, 0.32, 0.05])[None, :] * (hot * 0.5)[:, None]
    set_cols(ob, c, em)
P, N = vco(studs); set_cols(studs, np.tile([0.10, 0.095, 0.09], (len(P), 1)) * (0.8 + 0.4 * fbm(P, 80.0, 2, 41))[:, None])
P, N = vco(eyes); set_cols(eyes, np.tile([0.9, 0.5, 0.1], (len(P), 1)), np.tile([1.0, 0.62, 0.15], (len(P), 1)))

# ====================================================================== pesos
transfer(apron, body); transfer(belt, body); transfer(straps, body); transfer(studs, apron)
for s in "lr":
    rigid(iron_parts["bracer_" + s], "lowerarm_" + s); rigid(iron_parts["rivets_" + s], "lowerarm_" + s)
    rigid(iron_parts["chain_" + s], "lowerarm_" + s)
rigid(cap, "hand_r"); rigid(eyes, "head")

# ====================================================================== materiais
def mat(name, estr=0.0, metal=0.0, rough=0.7):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; bs = nt.nodes["Principled BSDF"]
    a1_ = nt.nodes.new("ShaderNodeAttribute"); a1_.attribute_name = "c_base"
    a2_ = nt.nodes.new("ShaderNodeAttribute"); a2_.attribute_name = "c_emit"
    nt.links.new(a1_.outputs["Color"], bs.inputs["Base Color"])
    nt.links.new(a2_.outputs["Color"], bs.inputs["Emission Color"])
    bs.inputs["Emission Strength"].default_value = estr
    bs.inputs["Metallic"].default_value = metal; bs.inputs["Roughness"].default_value = rough
    return m


M_PEDRA = mat("ogrum_pedra", 4.0, 0.0, 0.85)
M_COURO = mat("ogrum_couro", 4.0, 0.0, 0.6)
M_FERRO = mat("ogrum_ferro", 4.0, 0.9, 0.45)
M_BRASA = mat("ogrum_brasa", 8.0, 0.0, 0.5)
body.data.materials.append(M_PEDRA)
for ob in (apron, belt, straps): ob.data.materials.append(M_COURO)
for ob in list(iron_parts.values()) + [studs]: ob.data.materials.append(M_FERRO)
eyes.data.materials.append(M_BRASA)
for ob in bpy.data.objects:
    if ob.type == "MESH":
        for p in ob.data.polygons: p.use_smooth = True
bmb.free()
bpy.ops.wm.save_as_mainfile(filepath=OUT + "o_geo.blend")
print("OK", {o.name: len(o.data.vertices) for o in bpy.data.objects if o.type == "MESH"})
