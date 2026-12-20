"""Kit de construção: parte de um corpo do jogo (malha + esqueleto + ações) e veste um visual novo."""
import bpy, os, math
import numpy as np
from mathutils import kdtree
B = r"C:\home\ruina\fonte-blender\modelos"
SAI = r"C:\home\claude\v4\novos"
V = lambda *a: np.array(a, float)
def un(v): v = np.asarray(v, float); return v / (np.linalg.norm(v) + 1e-9)
def arm(d, *b): return np.isin(d, [x + "_" + l for x in b for l in "lr"])


class Kit:
    def __init__(s, cid, base, corpo):
        bpy.ops.wm.open_mainfile(filepath=os.path.join(B, base + ".blend"))
        s.id = cid; s.arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
        s.body = bpy.data.objects[corpo]
        for o in list(bpy.data.objects):
            if o not in (s.arm, s.body): bpy.data.objects.remove(o, do_unlink=True)
        s.body.hide_render = False; s.body.name = "Corpo"
        for m in list(s.body.modifiers):
            if m.type != "ARMATURE": s.body.modifiers.remove(m)
        me = s.body.data; n = len(me.vertices)
        s.P = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", s.P); s.P = s.P.reshape(-1, 3).astype(float)
        s.gn = [g.name for g in s.body.vertex_groups]; s.W = np.zeros((n, len(s.gn)), np.float32)
        for v in me.vertices:
            for g in v.groups: s.W[v.index, g.group] = g.weight
        s.dom = np.array(s.gn)[s.W.argmax(1)]; s.dom[s.W.sum(1) < 1e-5] = ""
        s.F = [tuple(p.vertices) for p in me.polygons]
        s.used = np.zeros(n, bool)
        for f in s.F: s.used[list(f)] = True
        s.mats = {}; s.upd()

    def upd(s):
        s.body.data.vertices.foreach_set("co", s.P.astype(np.float32).ravel()); s.body.data.update()
        s.N = np.array([v.normal for v in s.body.data.vertices])
        ids = np.where(s.used)[0]; s.kd = kdtree.KDTree(len(ids))
        for i in ids: s.kd.insert(s.P[i], int(i))
        s.kd.balance()

    def h(s, b): return np.array(s.arm.data.bones[b].head_local)
    def t(s, b): return np.array(s.arm.data.bones[b].tail_local)

    def lisa(s, it=8, f=0.5):
        E = np.array([e.vertices[:] for e in s.body.data.edges]); n = len(s.P)
        dg = np.bincount(E.ravel(), minlength=n)[:, None] + 1e-9
        for k in range(it * 2):
            a = np.zeros_like(s.P); np.add.at(a, E[:, 0], s.P[E[:, 1]]); np.add.at(a, E[:, 1], s.P[E[:, 0]])
            s.P += (f if k % 2 == 0 else -f * 1.02) * (a / dg - s.P) * s.used[:, None]
        s.upd()

    def inflar(s, amp):
        a = np.zeros(len(s.gn))
        for i, g in enumerate(s.gn):
            for k, v in amp.items():
                if g.startswith(k): a[i] = v
        s.P += s.N * (s.W @ a)[:, None]; s.upd()

    def mat(s, cat, cor, emi=0):
        nm = s.id + "_" + cat
        if nm in s.mats: return s.mats[nm]
        m = bpy.data.materials.new(nm); m.use_nodes = True
        b = [x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"][0]
        b.inputs["Base Color"].default_value = (*cor, 1)
        if emi:
            b.inputs["Emission Color"].default_value = (*cor, 1); b.inputs["Emission Strength"].default_value = emi
        s.mats[nm] = m; return m

    def obj(s, nome, VV, FF, W, mats, idx=None):
        me = bpy.data.meshes.new(nome); me.from_pydata([tuple(v) for v in VV], [], FF); me.update()
        o = bpy.data.objects.new(nome, me); bpy.context.scene.collection.objects.link(o)
        for m in mats: me.materials.append(m)
        if idx is not None: me.polygons.foreach_set("material_index", idx)
        for g in s.gn: o.vertex_groups.new(name=g)
        for j in range(W.shape[1]):
            for i in np.where(W[:, j] > 0.001)[0]: o.vertex_groups[j].add([int(i)], float(W[i, j]), "REPLACE")
        o.parent = s.arm; md = o.modifiers.new("Arm", "ARMATURE"); md.object = s.arm
        return o

    def pintar(s, mats, fn):
        me = s.body.data; me.materials.clear()
        for m in mats: me.materials.append(m)
        me.polygons.foreach_set("material_index", [fn(s.P[list(f)].mean(0), s.dom[f[0]]) for f in s.F]); me.update()

    def casca(s, nome, sel, off, mat):
        """casca de roupa: faces do corpo escolhidas por sel(P, dom), afastadas pela normal; herda os pesos"""
        m = sel(s.P, s.dom) & s.used; fs = [f for f in s.F if m[list(f)].all()]
        if not fs: raise RuntimeError("casca vazia: " + nome)
        ids = np.unique(np.concatenate([np.array(f) for f in fs])); mp = {int(i): k for k, i in enumerate(ids)}
        d = off(s.P[ids]) if callable(off) else np.full(len(ids), off)
        VV = s.P[ids] + s.N[ids] * np.asarray(d)[:, None]
        ar = {(a, b) for f in fs for a, b in zip(f, f[1:] + f[:1])}
        bd = [(a, b) for (a, b) in ar if (b, a) not in ar]; FF = [tuple(mp[i] for i in f) for f in fs]
        bi = sorted({x for e in bd for x in e}); mb = {x: len(ids) + k for k, x in enumerate(bi)}; W = s.W[ids]
        if bi:
            VV = np.vstack([VV, s.P[bi]]); W = np.vstack([W, s.W[bi]])
            FF += [(mp[b], mp[a], mb[a], mb[b]) for a, b in bd]
        return s.obj(nome, VV, FF, W, [mat])

    def idx(s, b):
        if b not in s.gn:
            s.gn.append(b); s.body.vertex_groups.new(name=b); s.W = np.hstack([s.W, np.zeros((len(s.W), 1), np.float32)])
        return s.gn.index(b)

    def pesos(s, VV, osso):
        if osso == "auto": return np.array([s.W[s.kd.find(tuple(v))[1]] for v in VV])
        d = osso if isinstance(osso, dict) else {osso: 1.0}
        for b in d: s.idx(b)
        W = np.zeros((len(VV), len(s.gn)))
        for b, v in d.items(): W[:, s.idx(b)] = v
        return W

    def peca(s, nome, geo, mat, osso="auto"):
        """geo: (V, F) ou lista de (V, F[, índice de material])"""
        g = geo if isinstance(geo, list) else [geo]; VV, FF, ix = [], [], []; n = 0
        for q in g:
            VV.append(np.asarray(q[0])); FF += [tuple(i + n for i in f) for f in q[1]]
            ix += [q[2] if len(q) > 2 else 0] * len(q[1]); n += len(q[0])
        VV = np.vstack(VV)
        return s.obj(nome, VV, FF, s.pesos(VV, osso), mat if isinstance(mat, list) else [mat], ix)

    def risco(s, nome, pts, r, mat):
        """rachadura de luz colada na superfície do corpo"""
        q = []
        for p in pts:
            i = s.kd.find(tuple(p))[1]; q.append(s.P[i] + s.N[i] * .003)
        return s.peca(nome, tubo(np.array(q), [r * .6, r * 1.1, r, r * .5], 5), mat, "auto")

    def salvar(s, escala=1.0):
        s.arm.scale = (escala,) * 3
        p = os.path.join(SAI, s.id + ".blend")
        bpy.ops.wm.save_as_mainfile(filepath=p, compress=True); print("SALVO", p)


# ------------------------------------------------------------------ formas
def base3(d):
    d = un(d); a = un(np.cross(d, [0, 0, 1] if abs(d[2]) < 0.9 else [1, 0, 0])); return d, a, np.cross(d, a)

def tubo(pts, r, ns=8, achata=1.0, eixo=None):
    pts = np.asarray(pts, float); n = len(pts)
    r = np.full(n, r) if np.isscalar(r) else np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(r)), r)
    VV = []; a0 = None
    for i in range(n):
        d, a, b = base3(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)])
        ref = eixo if eixo is not None else a0
        if ref is not None: a = un(np.asarray(ref) - d * np.dot(ref, d)); b = np.cross(d, a)
        a0 = a
        for k in range(ns):
            f = 2 * math.pi * k / ns; VV.append(pts[i] + r[i] * (a * math.cos(f) + b * math.sin(f) * achata))
    FF = [(i * ns + k, i * ns + (k + 1) % ns, (i + 1) * ns + (k + 1) % ns, (i + 1) * ns + k) for i in range(n - 1) for k in range(ns)]
    return np.array(VV), FF + [tuple(range(ns))[::-1], tuple((n - 1) * ns + k for k in range(ns))]

def curva(p0, p1, p2, n=8):
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 2 * np.asarray(p0) + 2 * t * (1 - t) * np.asarray(p1) + t * t * np.asarray(p2)

def elips(c, r, ex=None, nu=14, nv=9):
    R = np.eye(3) if ex is None else np.column_stack(ex); VV = []
    for j in range(nv + 1):
        f = math.pi * j / nv
        for i in range(nu):
            a = 2 * math.pi * i / nu
            VV.append(np.asarray(c) + R @ (np.array([math.sin(f) * math.cos(a), math.sin(f) * math.sin(a), math.cos(f)]) * np.asarray(r)))
    return np.array(VV), [(j * nu + i, (j + 1) * nu + i, (j + 1) * nu + (i + 1) % nu, j * nu + (i + 1) % nu) for j in range(nv) for i in range(nu)]

def caixa(c, d, ex=None, ch=0.8):
    """caixa chanfrada; d = meias medidas"""
    R = np.eye(3) if ex is None else np.column_stack(ex); VV = []; d = np.asarray(d)
    for z, k in ((-1, ch), (-ch, 1), (ch, 1), (1, ch)):
        for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)): VV.append(np.asarray(c) + R @ (np.array([x * k, y * k, z]) * d))
    F = [(0, 3, 2, 1), (12, 13, 14, 15)]
    for j in range(3): F += [(j * 4 + i, j * 4 + (i + 1) % 4, j * 4 + 4 + (i + 1) % 4, j * 4 + 4 + i) for i in range(4)]
    return np.array(VV), F

def anel(c, n, R, r, ns=8, nt=28, a0=0, a1=360, sx=1.0, sy=1.0, ref=None):
    d, a, b = base3(n)
    if ref is not None: a = un(np.asarray(ref, float) - d * np.dot(ref, d)); b = np.cross(d, a)
    VV = []
    for t in np.radians(np.linspace(a0, a1, nt + 1)):
        e = a * math.cos(t) * sx + b * math.sin(t) * sy; o = np.asarray(c) + e * R; u = un(e)
        for k in range(ns):
            f = 2 * math.pi * k / ns; VV.append(o + u * math.cos(f) * r + d * math.sin(f) * r)
    return np.array(VV), [(i * ns + k, i * ns + (k + 1) % ns, (i + 1) * ns + (k + 1) % ns, (i + 1) * ns + k) for i in range(nt) for k in range(ns)]

def placa(pts, e=0.012):
    """polígono plano com espessura"""
    p = np.asarray(pts, float); n = un(np.cross(p[1] - p[0], p[2] - p[0])); m = len(p)
    return np.vstack([p + n * e / 2, p - n * e / 2]), [tuple(range(m)), tuple(range(m, 2 * m))[::-1]] + [(i, i + m, (i + 1) % m + m, (i + 1) % m) for i in range(m)]

def mechas(rng, pontos, dirs, comp, r, dobra, ponta=0.35, n=7, ns=5):
    """mechas cônicas; a raiz usa o material 0 e a ponta o 1"""
    out = []
    for p, d in zip(pontos, dirs):
        L = comp * rng.uniform(0.75, 1.25); d = un(np.asarray(d) + rng.normal(0, 0.12, 3))
        c = curva(p, p + d * L * 0.6, p + d * L + dobra * L, n)
        VV, FF = tubo(c, np.interp(np.linspace(0, 1, n), [0, .35, 1], [r, r * .85, r * .06]), ns, 0.6)
        k = int(round((n - 1) * (1 - ponta))) * ns
        out += [(VV, [f for f in FF if min(f) < k], 0), (VV, [f for f in FF if min(f) >= k], 1)]
    return out

def cresce(g, c, f):
    """aumenta uma peça (ou lista) em volta do ponto c"""
    return [(np.asarray(c) + (np.asarray(q[0]) - c) * f, *q[1:]) for q in (g if isinstance(g, list) else [g])]

def em_volta(rng, n, aceita):
    out = []
    while len(out) < n:
        u = un(rng.normal(0, 1, 3))
        if aceita(u): out.append(u)
    return out
