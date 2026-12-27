"""Peças de roupa feitas em cima do corpo: recorta, afasta, simula o caimento e prende nos ossos."""
import bpy, bmesh, math, numpy as np
from mathutils import Vector, Matrix
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree
import cena


def normais(v, f):
    n = np.zeros_like(v)
    for q in f:
        a = np.cross(v[q[2]] - v[q[0]], v[q[-1]] - v[q[1]]) if len(q) == 4 else np.cross(v[q[1]] - v[q[0]], v[q[2]] - v[q[0]])
        for i in q: n[i] += a
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def vizinhos(n, f):
    a = set()
    for q in f:
        for i in range(len(q)): a.add((min(q[i], q[i-1]), max(q[i], q[i-1])))
    return np.array(sorted(a))


def alisa(v, f, vezes, forca=.5, fixo=None):
    e = vizinhos(len(v), f); g = np.bincount(e.ravel(), minlength=len(v))[:, None]; v = v.copy()
    for _ in range(vezes):
        s = np.zeros_like(v); np.add.at(s, e[:, 0], v[e[:, 1]]); np.add.at(s, e[:, 1], v[e[:, 0]]); m = s / np.maximum(g, 1)
        d = (m - v) * forca
        if fixo is not None: d[fixo] = 0
        v += d
    return v


class Peca:
    """Malha solta: vértices no eixo do jogo, faces, uv por canto e nome do material."""
    def __init__(s, nome, v, f, uv, mat, W=None): s.nome, s.v, s.f, s.uv, s.mat, s.W = nome, np.asarray(v, float), [list(map(int, q)) for q in f], np.asarray(uv, float), mat, W
    def limites(s):
        """Arestas de borda, já em ordem: lista de laços de índices."""
        c = {}
        for q in s.f:
            for i in range(len(q)): k = (q[i-1], q[i]); c[k] = 1
        prox = {a: b for (a, b) in c if (b, a) not in c}; r = []
        chegam = set(prox.values()); inicio = [a for a in prox if a not in chegam] + list(prox)
        for a in inicio:
            if a not in prox: continue
            l = [a]
            while l[-1] in prox:
                b = prox.pop(l[-1])
                if b == l[0]: break
                l.append(b)
            r.append(l)
        return r


def recorta(D, faces_ok, nome, mat, esc_uv=1.):
    """Copia do corpo as faces pedidas."""
    F = [D["corpo"][i] for i in np.nonzero(faces_ok)[0]]; U = [D["corpo_uv"][i] for i in np.nonzero(faces_ok)[0]]
    ids = sorted({i for q in F for i in q}); r = {a: i for i, a in enumerate(ids)}
    p = Peca(nome, D["v"][ids], [[r[i] for i in q] for q in F], np.concatenate([D["uv"][q] for q in U]) * esc_uv, mat); p.ids = np.array(ids); return p


def para_bpy(p):
    o = cena.malha(p.nome, p.v, p.f, p.uv); return o


def de_bpy(o, nome, mat):
    """Lê a malha avaliada (com modificadores) de volta."""
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); m = e.to_mesh(); n = len(m.vertices)
    v = np.empty(n * 3, np.float32); m.vertices.foreach_get("co", v); v = v.reshape(-1, 3).astype(float); v = np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1)
    f = [list(q.vertices) for q in m.polygons]; uv = np.zeros(len(m.loops) * 2, np.float32)
    if m.uv_layers: m.uv_layers[0].data.foreach_get("uv", uv)
    e.to_mesh_clear(); return Peca(nome, v, f, uv.reshape(-1, 2), mat)


def corta(p, planos):
    """Corta com planos (ponto, normal) limpos, criando arestas certinhas na borda."""
    o = para_bpy(p); b = bmesh.new(); b.from_mesh(o.data)
    for c, n in planos: bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=cena.yz(c), plane_no=cena.yz(n), dist=1e-5)
    b.to_mesh(o.data); b.free(); r = de_bpy(o, p.nome, p.mat); bpy.data.objects.remove(o); return r


def tira(p, fora):
    """Remove as faces cujo centro satisfaz fora(centro [n x 3])."""
    c = np.array([p.v[q].mean(0) for q in p.f]); k = ~fora(c); ini = np.cumsum([0] + [len(q) for q in p.f]); uv = np.concatenate([p.uv[ini[i]:ini[i+1]] for i in np.nonzero(k)[0]])
    f = [p.f[i] for i in np.nonzero(k)[0]]; ids = sorted({i for q in f for i in q}); r = {a: i for i, a in enumerate(ids)}
    return Peca(p.nome, p.v[ids], [[r[i] for i in q] for q in f], uv, p.mat)


def subdivide(p, n=1, simples=False):
    o = para_bpy(p); m = o.modifiers.new("s", "SUBSURF"); m.levels = n; m.subdivision_type = "SIMPLE" if simples else "CATMULL_CLARK"; m.boundary_smooth = "PRESERVE_CORNERS"
    r = de_bpy(o, p.nome, p.mat); bpy.data.objects.remove(o); return r


def espessura(p, t, para_fora=True, chanfro=0.):
    o = para_bpy(p); m = o.modifiers.new("e", "SOLIDIFY"); m.thickness = t; m.offset = 1 if para_fora else -1; m.use_even_offset = False
    if chanfro: b = o.modifiers.new("c", "BEVEL"); b.width = chanfro; b.segments = 2; b.limit_method = "ANGLE"; b.angle_limit = math.radians(50)
    r = de_bpy(o, p.nome, p.mat); bpy.data.objects.remove(o); return r


def caimento(p, corpo, presos, sobra=.05, quadros=36, massa=.3, dobra=.5, tensao=15, folga=.004, gravidade=.6, semente=0):
    """Simula o tecido com um pouco de pano sobrando: as rugas vêm sozinhas."""
    o = para_bpy(p); g = o.vertex_groups.new(name="preso")
    for i in np.nonzero(presos > 0)[0]: g.add([int(i)], float(presos[i]), "REPLACE")
    # um tremidinho inicial decide para que lado cada ruga vai
    R = np.random.default_rng(semente); n = normais(p.v, p.f); v = p.v + n * (R.random(len(p.v))[:, None] * .003) * (presos < .5)[:, None]
    o.data.vertices.foreach_set("co", cena.yz(v).astype(np.float32).ravel()); o.data.update()
    c = cena.malha("corpo_col", corpo.v, corpo.f); cm = c.modifiers.new("col", "COLLISION"); c.collision.thickness_outer = folga; c.collision.cloth_friction = 12
    m = o.modifiers.new("t", "CLOTH"); s = m.settings; s.quality = 7; s.mass = massa; s.tension_stiffness = s.compression_stiffness = tensao; s.shear_stiffness = 5; s.bending_stiffness = dobra; s.air_damping = 2
    s.shrink_min = -sobra; s.vertex_group_mass = "preso"; s.pin_stiffness = 1; s.effector_weights.gravity = gravidade
    m.collision_settings.collision_quality = 3; m.collision_settings.distance_min = folga; m.collision_settings.use_self_collision = False
    sc = bpy.context.scene; m.point_cache.frame_start = 1; m.point_cache.frame_end = quadros
    for q in range(1, quadros + 1): sc.frame_set(q)
    r = de_bpy(o, p.nome, p.mat); bpy.data.objects.remove(o); bpy.data.objects.remove(c); sc.frame_set(1); return r


def pesa(p, D, suave=2, so=None):
    """Pesos de osso copiados do ponto mais próximo do corpo. so: usa só alguns ossos."""
    if "kd" not in D:
        ids = np.array(sorted({i for q in D["corpo"] for i in q})); k = KDTree(len(ids)); [k.insert(D["v"][i], int(i)) for i in ids]; k.balance(); D["kd"] = k
    W = D["W"] if so is None else D["W"] * np.isin(D["nomes"], so)
    r = np.zeros((len(p.v), W.shape[1]))
    for i, x in enumerate(p.v):
        # com poucos ossos permitidos, os vizinhos podem não ter nenhum deles: procura mais longe
        for viz in (6, 60, 600):
            for _, j, d in D["kd"].find_n(x, viz): r[i] += W[j] / (d + .004) ** 2
            if r[i].sum() > 0: break
    e = vizinhos(len(p.v), p.f); g = np.bincount(e.ravel(), minlength=len(p.v))[:, None]
    for _ in range(suave):
        s = np.zeros_like(r); np.add.at(s, e[:, 0], r[e[:, 1]]); np.add.at(s, e[:, 1], r[e[:, 0]]); r = (r / np.maximum(r.sum(1, keepdims=True), 1e-9) + s / np.maximum(s.sum(1, keepdims=True), 1e-9))
    p.W = r / np.maximum(r.sum(1, keepdims=True), 1e-9); return p


def fixa(p, D, **ossos):
    """Peça rígida: o mesmo peso em todos os vértices."""
    p.W = np.zeros((len(p.v), len(D["nomes"])))
    for n, w in ossos.items(): p.W[:, D["nomes"].index(n)] = w
    return p


# ------------------------------------------------------------------ formas soltas
def grade(P, U, fecha_u=False):
    """Superfície a partir de uma grade de pontos [linhas x colunas x 3] e uvs [linhas x colunas x 2]."""
    a, b = P.shape[:2]; f, uv = [], []
    if fecha_u: assert U.shape[1] == b + 1
    for i in range(a - 1):
        for j in range(b if fecha_u else b - 1):
            k = (j + 1) % b; f.append([i*b+j, i*b+k, (i+1)*b+k, (i+1)*b+j]); uv += [U[i, j], U[i, j+1], U[i+1, j+1], U[i+1, j]]
    return P.reshape(-1, 3), f, np.array(uv)


def junta(nome, ps, mat=None):
    v, f, uv, W, k = [], [], [], [], 0
    for p in ps: v.append(p.v); f += [[i + k for i in q] for q in p.f]; uv.append(p.uv); W.append(p.W); k += len(p.v)
    return Peca(nome, np.concatenate(v), f, np.concatenate(uv), mat or ps[0].mat, None if W[0] is None else np.concatenate(W))


def secao(ps, c, n, perto=None):
    """Corta peças com um plano e devolve o contorno convexo (como uma cinta apertada): pontos em ordem."""
    c, n = np.asarray(c, float), np.asarray(n, float); n = n / np.linalg.norm(n); P = []
    for p in ps:
        s = (p.v - c) @ n; e = vizinhos(len(p.v), p.f); k = s[e[:, 0]] * s[e[:, 1]] < 0; a, b = e[k, 0], e[k, 1]; t = s[a] / (s[a] - s[b]); P.append(p.v[a] + (p.v[b] - p.v[a]) * t[:, None])
    P = np.concatenate(P)
    if perto is not None: P = P[perto(P)]
    x = np.cross(n, [0, 0, 1.]) if abs(n[2]) < .9 else np.array([1., 0, 0]); x /= np.linalg.norm(x); y = np.cross(n, x)
    Q = np.stack([(P - c) @ x, (P - c) @ y], 1); Q = Q[np.lexsort((Q[:, 1], Q[:, 0]))]
    def meia(S):
        h = []
        for q in S:
            while len(h) > 1 and (h[-1] - h[-2])[0] * (q - h[-1])[1] - (h[-1] - h[-2])[1] * (q - h[-1])[0] <= 0: h.pop()
            h.append(q)
        return h
    H = np.array(meia(Q)[:-1] + meia(Q[::-1])[:-1]); return c + H[:, :1] * x + H[:, 1:] * y, n


def reamostra(P, m, fechado=True, liso=2):
    if fechado: P = np.concatenate([P, P[:1]])
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); t = np.linspace(0, d[-1], m, endpoint=not fechado); R = np.stack([np.interp(t, d, P[:, k]) for k in range(3)], 1)
    for _ in range(liso if fechado else 0): R = R * .5 + (np.roll(R, 1, 0) + np.roll(R, -1, 0)) * .25
    return R, d[-1]


def cinta(nome, ps, c, n, larg, esp, mat, folga=.003, m=56, perto=None, esc_uv=3., trecho=None):
    """Tira de couro ou tecido em volta de alguma coisa. trecho=(a, b): só esse pedaço da volta (0 a 1)."""
    H, n = secao(ps, c, n, perto); R, comp = reamostra(H, m); ce = R.mean(0); fora = R - ce; fora -= n * (fora @ n)[:, None]
    t = np.roll(R, -1, 0) - np.roll(R, 1, 0); t /= np.linalg.norm(t, axis=1, keepdims=True); no = np.cross(t, n); no *= np.sign((no * fora).sum(1))[:, None]
    perfil = [(-.5, 0), (-.5, .55), (-.42, 1), (.42, 1), (.5, .55), (.5, 0)]; idx = np.arange(m)
    if trecho: idx = np.arange(int(trecho[0] * m), int(trecho[1] * m) + 1) % m
    P = np.array([R[idx] + n * larg * a + no[idx] * (folga + esp * b) for a, b in perfil]); k = len(idx); us = np.arange(k + (0 if trecho else 1)) / m * comp * esc_uv
    U = np.stack([np.tile(us, (6, 1)), np.tile(np.array([-.55, -.5, -.42, .42, .5, .55])[:, None] * larg * esc_uv, (1, len(us)))], -1)
    v, f, uv = grade(P, U, fecha_u=not trecho)
    if np.cross(P[2, 1] - P[2, 0], P[3, 0] - P[2, 0]) @ no[idx[0]] < 0: f = [q[::-1] for q in f]; uv = uv.reshape(-1, 4, 2)[:, ::-1].reshape(-1, 2)
    p = Peca(nome, v, f, uv, mat); p.linha, p.fora, p.dir = R[idx] + no[idx] * (folga + esp), no[idx], n; return p


def caixa(c, t, X, Y, mat, chanfro=.002, nome="caixa", esc_uv=3., seg=2):
    """Bloco chanfrado: centro, tamanhos (x, y, z) e os eixos X e Y dele."""
    X, Y = np.asarray(X, float), np.asarray(Y, float); X = X / np.linalg.norm(X); Y = Y - X * (X @ Y); Y /= np.linalg.norm(Y); Z = np.cross(X, Y); b = bmesh.new(); bmesh.ops.create_cube(b, size=1.)
    for q in b.verts: q.co = Vector((q.co.x * t[0], q.co.y * t[1], q.co.z * t[2]))
    if chanfro: bmesh.ops.bevel(b, geom=b.edges[:], offset=chanfro, segments=seg, profile=.6, affect="EDGES")
    b.verts.ensure_lookup_table(); L = np.array([q.co for q in b.verts]); f = [[q.index for q in a.verts] for a in b.faces]; uv = []
    for a in f:
        k = np.argmax(np.abs(np.cross(L[a[1]] - L[a[0]], L[a[2]] - L[a[1]]))); uv += [np.delete(L[i], k) * esc_uv for i in a]
    b.free(); return Peca(nome, np.asarray(c) + L[:, :1] * X + L[:, 1:2] * Y + L[:, 2:] * Z, f, np.array(uv), mat)


def tubo(P, r, mat, lados=8, nome="tubo", esc_uv=3., fechado=False, tampa=True):
    P = np.asarray(P, float); m = len(P); r = np.broadcast_to(r, m); T = np.gradient(P, axis=0) if not fechado else np.roll(P, -1, 0) - np.roll(P, 1, 0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    a = np.array([0, 1., 0]) if abs(T[0][1]) < .9 else np.array([1., 0, 0]); N = []
    for t in T: a = a - t * (a @ t); a /= np.linalg.norm(a); N.append(a)
    N = np.array(N); B = np.cross(T, N); g = np.arange(lados) * 2 * np.pi / lados
    V = P[:, None] + (N[:, None] * np.cos(g)[None, :, None] + B[:, None] * np.sin(g)[None, :, None]) * r[:, None, None]
    if fechado: V = np.concatenate([V, V[:1]])
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(V.mean(1), axis=0), axis=1))]); U = np.stack(np.broadcast_arrays(np.arange(lados + 1)[None] / lados * 2 * np.pi * r.mean() * esc_uv, d[:, None] * esc_uv), -1)
    v, f, uv = grade(V, U, fecha_u=True)
    if tampa and not fechado: f += [list(range(lados))[::-1], list(range((m-1)*lados, m*lados))]; uv = np.concatenate([uv, np.zeros((lados * 2, 2))])
    return Peca(nome, v, f, uv, mat)


def pesponto(P, fora, mat="linha", passo=.011, comp=.007, r=.0011, folga=.0008):
    """Costura aparente: pontinhos de linha ao longo de um caminho."""
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); n = max(2, int(d[-1] / passo)); ps = []
    for k in range(n):
        a = [k * d[-1] / n + x * comp for x in (0, .5, 1)]; q = np.array([[np.interp(t, d, P[:, i]) for i in range(3)] for t in a]); o = np.array([[np.interp(t, d, fora[:, i]) for i in range(3)] for t in a])
        q += o * np.array([[.2], [1.], [.2]]) * (r + folga); ps.append(tubo(q, r, mat, lados=4, tampa=False))
    return junta("pesponto", ps)
