"""Odrane — utilidades de malha (numpy) usadas por odrane_body.py / odrane_props.py."""
import sys, math, heapq
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix
sys.path.insert(0, "/home/ruina/work/scripts")
from morrowen_noise import vnoise, fbm, smoothstep, hash1   # só leitura (funções de ruído)

OUT = "/home/ruina/work/out/odrane/"


def coords(ob):
    n = len(ob.data.vertices)
    P = np.zeros(n * 3); ob.data.vertices.foreach_get("co", P)
    return P.reshape(-1, 3)


def set_coords(ob, P):
    ob.data.vertices.foreach_set("co", np.asarray(P, np.float64).ravel()); ob.data.update()


def normals(ob):
    ob.data.update()
    n = len(ob.data.vertices)
    N = np.zeros(n * 3); ob.data.vertices.foreach_get("normal", N)
    return N.reshape(-1, 3)


def edges(ob):
    n = len(ob.data.edges)
    E = np.zeros(n * 2, np.int64); ob.data.edges.foreach_get("vertices", E)
    return E.reshape(-1, 2)


def weights(ob, bones):
    n = len(ob.data.vertices); W = np.zeros((n, len(bones)), np.float32)
    bi = {b: i for i, b in enumerate(bones)}
    gi = {vg.index: bi[vg.name] for vg in ob.vertex_groups if vg.name in bi}
    for v in ob.data.vertices:
        for g in v.groups:
            j = gi.get(g.group)
            if j is not None: W[v.index, j] = g.weight
    return W


def boundary_verts(ob):
    cnt = {}
    for p in ob.data.polygons:
        vs = list(p.vertices)
        for k in range(len(vs)):
            e = (min(vs[k], vs[(k + 1) % len(vs)]), max(vs[k], vs[(k + 1) % len(vs)])); cnt[e] = cnt.get(e, 0) + 1
    b = np.zeros(len(ob.data.vertices), bool)
    loops = [e for e, c in cnt.items() if c == 1]
    for a, c in loops: b[a] = b[c] = True
    return b, loops


def laplace(P, E, m, it, lam=0.5, mu=None):
    """suavização laplaciana (Taubin se mu) com máscara m (0..1) por vértice."""
    n = len(P); deg = np.bincount(E.ravel(), minlength=n).astype(float); deg[deg == 0] = 1
    m = np.asarray(m, float)[:, None]
    for _ in range(it):
        for l in ((lam, mu) if mu else (lam,)):
            acc = np.zeros_like(P)
            np.add.at(acc, E[:, 0], P[E[:, 1]]); np.add.at(acc, E[:, 1], P[E[:, 0]])
            P = P + l * m * (acc / deg[:, None] - P)
    return P


def smooth_field(f, E, it, lam=0.5):
    n = len(f); deg = np.bincount(E.ravel(), minlength=n).astype(float); deg[deg == 0] = 1
    for _ in range(it):
        acc = np.zeros_like(f)
        np.add.at(acc, E[:, 0], f[E[:, 1]]); np.add.at(acc, E[:, 1], f[E[:, 0]])
        f = f + lam * (acc / deg - f)
    return f


def boundary_dist(P, E, bmask, loops, maxd=0.2):
    """distância geodésica (pelas arestas) até a borda + comprimento de arco (ao longo da borda) do ponto de
    borda mais próximo. Devolve (d, s)."""
    n = len(P)
    # comprimento de arco ao longo dos laços de borda
    adj = {}
    for a, c in loops: adj.setdefault(a, []).append(c); adj.setdefault(c, []).append(a)
    s_b = {}; seen = set()
    for st in adj:
        if st in seen: continue
        cur, prev, acc = st, None, 0.0
        while True:
            seen.add(cur); s_b[cur] = acc
            nx = [x for x in adj[cur] if x != prev and x not in seen]
            if not nx: break
            prev, cur = cur, nx[0]; acc += float(np.linalg.norm(P[cur] - P[prev]))
    nb = [[] for _ in range(n)]
    L = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1)
    for (a, c), l in zip(E, L): nb[a].append((c, l)); nb[c].append((a, l))
    d = np.full(n, 9.0); src = np.full(n, -1)
    h = []
    for i in np.nonzero(bmask)[0]:
        d[i] = 0.0; src[i] = i; h.append((0.0, int(i)))
    heapq.heapify(h)
    while h:
        dd, i = heapq.heappop(h)
        if dd > d[i] or dd > maxd: continue
        for j, l in nb[i]:
            nd = dd + l
            if nd < d[j]: d[j] = nd; src[j] = src[i]; heapq.heappush(h, (nd, j))
    s = np.array([s_b.get(int(x), 0.0) if x >= 0 else 0.0 for x in src])
    return d, s


def color_attr(ob, name, arr):
    me = ob.data
    if name in me.color_attributes: me.color_attributes.remove(me.color_attributes[name])
    at = me.color_attributes.new(name, "FLOAT_COLOR", "POINT")
    arr = np.asarray(arr, np.float32)
    if arr.ndim == 1: arr = np.repeat(arr[:, None], 3, 1)
    rgba = np.concatenate([arr[:, :3], np.ones((len(arr), 1), np.float32)], 1)
    at.data.foreach_set("color", rgba.ravel())


def get_color(ob, name):
    at = ob.data.color_attributes[name]; n = len(at.data)
    a = np.zeros(n * 4, np.float32); at.data.foreach_get("color", a)
    return a.reshape(-1, 4)[:, :3]


def subdiv(ob, lv):
    bpy.context.view_layer.objects.active = ob
    s = ob.modifiers.new("Sub", "SUBSURF"); s.levels = lv; s.render_levels = lv; s.uv_smooth = "NONE"
    while ob.modifiers[0].name != "Sub":
        bpy.ops.object.modifier_move_up(modifier="Sub")
    bpy.ops.object.modifier_apply(modifier="Sub")


def apply_first(ob, mod):
    bpy.context.view_layer.objects.active = ob
    for o in bpy.context.view_layer.objects: o.select_set(o is ob)
    while ob.modifiers[0].name != mod.name:
        bpy.ops.object.modifier_move_up(modifier=mod.name)
    bpy.ops.object.modifier_apply(modifier=mod.name)


def bone_frame(arm, bname, front=Vector((0, -1, 0))):
    b = arm.data.bones[bname]
    h = np.array(b.head_local); t = np.array(b.tail_local); a = t - h; ln = np.linalg.norm(a); a = a / ln
    f = np.array(front) - a * np.dot(np.array(front), a)
    if np.linalg.norm(f) < 1e-3: f = np.array([0, 0, 1.0]) - a * a[2]
    f /= np.linalg.norm(f); s = np.cross(a, f)
    return h, a, ln, f, s


def limb_tp(P, arm, bname):
    """coordenada ao longo do osso (0..1) e ângulo em torno (rad, 0 = frente)."""
    h, a, ln, f, s = bone_frame(arm, bname)
    r = P - h; t = r @ a / ln
    rr = r - np.outer(r @ a, a)
    return t, np.arctan2(rr @ s, rr @ f), np.linalg.norm(rr, axis=1)


def copy_weights_nearest(dst, src, P_dst_world=None, rigid=None):
    """pesos do vértice mais próximo de src (no repouso). rigid = nome de osso para tudo igual."""
    from mathutils.kdtree import KDTree
    for vg in list(dst.vertex_groups): dst.vertex_groups.remove(vg)
    if rigid:
        vg = dst.vertex_groups.new(name=rigid); vg.add(list(range(len(dst.data.vertices))), 1.0, "REPLACE")
        return
    sp = coords(src); kd = KDTree(len(sp))
    for i, p in enumerate(sp): kd.insert(p, i)
    kd.balance()
    gname = {vg.index: vg.name for vg in src.vertex_groups}
    sw = [[(gname[g.group], g.weight) for g in v.groups if g.weight > 0.01] for v in src.data.vertices]
    groups = {}
    dp = coords(dst) if P_dst_world is None else P_dst_world
    for i, p in enumerate(dp):
        acc = {}
        for (co, j, d) in kd.find_n(Vector(p), 4):
            wt = 1.0 / (d + 0.004)
            for g, w in sw[j]: acc[g] = acc.get(g, 0) + w * wt
        tot = sum(acc.values()) or 1
        for g, w in acc.items():
            groups.setdefault(g, []).append((i, w / tot))
    for g, lst in groups.items():
        vg = dst.vertex_groups.new(name=g)
        for i, w in lst:
            if w > 0.02: vg.add([i], w, "REPLACE")


def bind(ob, arm):
    for m in list(ob.modifiers):
        if m.type == "ARMATURE": ob.modifiers.remove(m)
    m = ob.modifiers.new("Armature", "ARMATURE"); m.object = arm; ob.parent = arm


def new_obj(name, bm):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    for p in me.polygons: p.use_smooth = True
    return ob


# ------------------------------------------------------------------ construção paramétrica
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


def tube(bm, pts, radii, ring=10, rmod=None, cap0=False, cap1=True):
    """tubo ao longo de pts (Vectors). rmod(i, ang, s) multiplica o raio. devolve lista de anéis de BMVerts."""
    T, U = frames(pts)
    rings = []; acc = 0.0
    for i, p in enumerate(pts):
        if i: acc += (pts[i] - pts[i - 1]).length
        t, u = T[i], U[i]; w = t.cross(u)
        rv = []
        for k in range(ring):
            a = k / ring * 2 * math.pi
            r = radii[i] * (rmod(i, a, acc) if rmod else 1.0)
            rv.append(bm.verts.new(p + (u * math.cos(a) + w * math.sin(a)) * r))
        rings.append(rv)
    for i in range(len(rings) - 1):
        for k in range(ring):
            bm.faces.new((rings[i][k], rings[i][(k + 1) % ring], rings[i + 1][(k + 1) % ring], rings[i + 1][k]))
    if cap1:
        tip = bm.verts.new(pts[-1] + T[-1] * radii[-1] * 0.6)
        for k in range(ring): bm.faces.new((rings[-1][k], rings[-1][(k + 1) % ring], tip))
    if cap0:
        tip = bm.verts.new(pts[0] - T[0] * radii[0] * 0.6)
        for k in range(ring): bm.faces.new((rings[0][(k + 1) % ring], rings[0][k], tip))
    return rings


def lathe(bm, prof, center, axis, seg=24, ref=None, rmod=None, close_top=True, close_bot=True):
    """superfície de revolução. prof = [(r, h)] de baixo para cima; axis = Vector unitário.
    rmod(ang, h, r) -> novo raio (amassados, nervuras). devolve anéis."""
    axis = axis.normalized()
    ref = ref or (Vector((1, 0, 0)) if abs(axis.x) < 0.9 else Vector((0, 1, 0)))
    u = (ref - axis * ref.dot(axis)).normalized(); w = axis.cross(u)
    rings = []
    for (r, hh) in prof:
        rv = []
        for k in range(seg):
            a = k / seg * 2 * math.pi
            rr = rmod(a, hh, r) if rmod else r
            rv.append(bm.verts.new(center + axis * hh + (u * math.cos(a) + w * math.sin(a)) * rr))
        rings.append(rv)
    for i in range(len(rings) - 1):
        for k in range(seg):
            bm.faces.new((rings[i][k], rings[i][(k + 1) % seg], rings[i + 1][(k + 1) % seg], rings[i + 1][k]))
    if close_top and prof[-1][0] > 1e-5:
        c = bm.verts.new(center + axis * prof[-1][1])
        for k in range(seg): bm.faces.new((rings[-1][k], rings[-1][(k + 1) % seg], c))
    if close_bot and prof[0][0] > 1e-5:
        c = bm.verts.new(center + axis * prof[0][1])
        for k in range(seg): bm.faces.new((rings[0][(k + 1) % seg], rings[0][k], c))
    return rings, u, w
