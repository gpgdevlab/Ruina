"""Base da remodelagem: abre o .blend de um lutador e oferece peças, olhos colados no rosto e panos para o pano.py simular.
Regra: ossos e poses não mudam (são eles que acertam o golpe). Só o desenho muda."""
import bpy, bmesh, math, json, os
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
V = lambda *a: np.array(a, float); I = np.interp
un = lambda v: np.asarray(v, float) / (np.linalg.norm(v) + 1e-9)
suave = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
class _D:
    """bpy.data.objects do arquivo aberto agora (guardar a coleção antes de abrir outro .blend deixa ela velha)"""
    __getattr__ = lambda s, n: getattr(bpy.data.objects, n)
    __getitem__ = lambda s, n: bpy.data.objects[n]
    __iter__ = lambda s: iter(bpy.data.objects)
D = _D()
class M:
    """estado do modelo aberto"""
    id = ""; arm = None; panos = []
def abre(blend, cid):
    bpy.ops.wm.open_mainfile(filepath=blend); M.id = cid; M.arm = next(o for o in D if o.type == "ARMATURE"); M.panos = []; return M.arm
def salva(sai):
    M.arm["panos"] = json.dumps(M.panos)
    for o in D:
        if o.type == "MESH" and o.parent == M.arm: o.hide_render = False
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(sai), compress=True); print("MODELO OK", sum(len(o.data.vertices) for o in D if o.type == "MESH"), "vértices")
h = lambda b: np.array(M.arm.data.bones[b].head_local)
t = lambda b: np.array(M.arm.data.bones[b].tail_local)
def tira(*pref, exceto=()):
    for o in list(D):
        if o.type == "MESH" and any(o.name.startswith(p) for p in pref) and o.name not in exceto: D.remove(o, do_unlink=True)
def mat(cat, cor, emi=0):
    nm = M.id + "_" + cat; m = bpy.data.materials.get(nm) or bpy.data.materials.new(nm); m.use_nodes = True
    b = [x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"][0]; b.inputs["Base Color"].default_value = (*cor, 1)
    if emi: b.inputs["Emission Color"].default_value = (*cor, 1); b.inputs["Emission Strength"].default_value = emi
    return m
def pts(o): return np.array([v.co for v in (D[o] if isinstance(o, str) else o).data.vertices])
def bvh(*n):
    P, F = [], []
    for x in n: o = D[x]; k = len(P); P += [v.co[:] for v in o.data.vertices]; F += [tuple(i + k for i in p.vertices) for p in o.data.polygons]
    return BVHTree.FromPolygons(P, F)
def arvore(Q):
    k = KDTree(len(Q))
    for i, q in enumerate(Q): k.insert(q, i)
    k.balance(); return k
def matriz_pesos(o):
    nm = [g.name for g in o.vertex_groups]; W = np.zeros((len(o.data.vertices), len(nm)))
    for v in o.data.vertices:
        for g in v.groups: W[v.index, g.group] = g.weight
    return nm, W / (W.sum(1, keepdims=True) + 1e-9)
def afina(nome, fator):
    """cada parte cresce ou encolhe em volta do próprio osso, sem mudar o comprimento. fator: {começo do nome do osso: escala}"""
    o = D[nome]; nm, W = matriz_pesos(o); P = pts(o); Q = np.zeros_like(P); S = np.zeros(len(P))
    for i, g in enumerate(nm):
        if g not in M.arm.data.bones: continue
        e = next((v for k, v in fator.items() if g.startswith(k)), 1.); a, c = h(g), t(g)
        if g[:5] == "spine" or g == "pelvis": a, c = V(0, -.03, 0), V(0, -.03, 1)
        d = un(c - a); x = a + ((P - a) @ d)[:, None] * d; Q += W[:, i:i + 1] * (x + (P - x) * e); S += W[:, i]
    m = S > 1e-4; P[m] = Q[m] / S[m][:, None]; o.data.vertices.foreach_set("co", P.astype(np.float32).ravel()); o.data.update()
def apaga(nome, m):
    o = D[nome]; bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[v for v in bm.verts if m[v.index]], context="VERTS"); bm.to_mesh(o.data); bm.free()
def alisa(nome, cond, it=20, k=.5):
    """amacia só a parte escolhida da malha (tira dedo de bota, por exemplo)"""
    o = D[nome]; P = pts(o); m = cond(P)[:, None]; E = np.array([e.vertices[:] for e in o.data.edges]); g = np.bincount(E.ravel(), minlength=len(P))[:, None] + 1e-9
    for _ in range(it): a = np.zeros_like(P); np.add.at(a, E[:, 0], P[E[:, 1]]); np.add.at(a, E[:, 1], P[E[:, 0]]); P = P + k * (a / g - P) * m
    o.data.vertices.foreach_set("co", P.astype(np.float32).ravel()); o.data.update()
def pinta(nome, mats, fn):
    """fn(centro da face, osso dono) -> índice do material"""
    o = D[nome]; nm, W = matriz_pesos(o); P = pts(o); dono = np.array(nm)[W.argmax(1)]; me = o.data; me.materials.clear()
    for m in mats: me.materials.append(m)
    me.polygons.foreach_set("material_index", [fn(P[list(f.vertices)].mean(0), dono[f.vertices[0]]) for f in me.polygons]); me.update()
def peca(nome, partes, mats, osso, liso=False):
    """partes: (V, F[, material]) ou lista delas; osso: nome, {osso: peso}, função(vértice) ou lista com um desses por parte"""
    partes = partes if isinstance(partes, list) else [partes]; VV, FF, ix, ow = [], [], [], []
    for k, q in enumerate(partes): n = len(VV); VV += [tuple(p) for p in q[0]]; FF += [tuple(i + n for i in f) for f in q[1]]; ix += [q[2] if len(q) > 2 else 0] * len(q[1]); ow += [osso[k] if isinstance(osso, list) else osso] * len(q[0])
    me = bpy.data.meshes.new(nome); me.from_pydata(VV, [], FF); me.update(); o = D.new(nome, me); bpy.context.scene.collection.objects.link(o)
    for m in (mats if isinstance(mats, list) else [mats]): me.materials.append(m)
    me.polygons.foreach_set("material_index", ix)
    if liso: me.polygons.foreach_set("use_smooth", [True] * len(FF))
    for i, (p, w) in enumerate(zip(VV, ow)):
        w = w(np.array(p)) if callable(w) else {w: 1.} if isinstance(w, str) else w
        for b, x in w.items():
            if x > 1e-3: (o.vertex_groups.get(b) or o.vertex_groups.new(name=b)).add([i], float(x), "REPLACE")
    o.parent = M.arm; o.modifiers.new("Arm", "ARMATURE").object = M.arm; return o
def casca(nome, de, cond, off, m, liso=True):
    """roupa justa: copia as faces de uma malha escolhidas por cond(pontos, osso dono), afasta pela normal e herda os pesos"""
    o = D[de]; nm, W = matriz_pesos(o); P = pts(o); N = np.array([v.normal for v in o.data.vertices]); c = cond(P, np.array(nm)[W.argmax(1)]); F = [tuple(f.vertices) for f in o.data.polygons]; F = [f for f in F if c[list(f)].all()]
    us = sorted({i for f in F for i in f}); nv = {i: k for k, i in enumerate(us)}; n = len(us); ar = {(a, b) for f in F for a, b in zip(f, f[1:] + f[:1])}; bd = [(a, b) for a, b in ar if (b, a) not in ar]; bi = sorted({i for e in bd for i in e}); mb = {i: n + k for k, i in enumerate(bi)}
    VV = np.vstack([P[us] + N[us] * (off(P[us])[:, None] if callable(off) else off), P[bi] - N[bi] * .002]); FF = [tuple(nv[i] for i in f) for f in F] + [(nv[b], nv[a], mb[a], mb[b]) for a, b in bd]; ow = us + bi
    q = peca(nome, (VV, FF), m, {}, liso)
    for j, b in enumerate(nm):
        k = [i for i, x in enumerate(ow) if W[x, j] > 1e-3]
        if k:
            g = q.vertex_groups.new(name=b)
            for i in k: g.add([i], float(W[ow[i], j]), "REPLACE")
    return q
def pele_de(*nomes, n=8, mistura=None):
    """função de peso: copia do corpo mais próximo (média de n vizinhos), com uma parte fixa opcional ({osso: peso}, quanto)"""
    P, L = [], []
    for x in nomes:
        nm, W = matriz_pesos(D[x]); P += list(pts(x)); L += [{nm[j]: w[j] for j in np.where(w > .01)[0]} for w in W]
    kd = arvore(P)
    def f(p):
        r = {}; S = 0
        for _, i, d in kd.find_n(p, n):
            k = 1 / (d + .01); S += k
            for b, w in L[i].items(): r[b] = r.get(b, 0) + w * k
        r = {b: w / S for b, w in r.items()}
        if mistura:
            q = mistura[1]; r = {b: w * (1 - q) for b, w in r.items()}
            for b, w in mistura[0].items(): r[b] = r.get(b, 0) + w * q
        return r
    return f
# ------------------------------------------------------------------ formas
def folha(G, e, dirs=None):
    G = np.asarray(G, float); m, n = G.shape[:2]
    if dirs is None: dirs = np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0)); dirs /= np.linalg.norm(dirs, axis=-1, keepdims=True) + 1e-9
    A = (G + dirs * e / 2).reshape(-1, 3); C = (G - dirs * e / 2).reshape(-1, 3); o = m * n
    q = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(m - 1) for i in range(n - 1)]
    bd = [j * n for j in range(m)] + [(m - 1) * n + i for i in range(1, n)] + [j * n + n - 1 for j in range(m - 2, -1, -1)] + list(range(n - 2, 0, -1))
    return np.vstack([A, C]), [f[::-1] for f in q], [tuple(x + o for x in f) for f in q], [(a, b, b + o, a + o) for a, b in zip(bd, bd[1:] + bd[:1])]
def placa(G, e, ext=0, dentro=None, borda=None):
    """grade (m, n, 3) -> placa com espessura e um material por lado"""
    P, F, Dn, L = folha(G, e); return [(P, F, ext), (P, Dn, ext if dentro is None else dentro), (P, L, ext if borda is None else borda)]
def tubo(p, r, ns=8, ach=1., eixo=None):
    p = np.asarray(p, float); n = len(p); r = I(np.linspace(0, 1, n), np.linspace(0, 1, len(r)), r); VV = []; a = eixo
    for i in range(n):
        d = un(p[min(i + 1, n - 1)] - p[max(i - 1, 0)]); a = un(np.cross(d, [0, 0, 1] if abs(d[2]) < .9 else [1, 0, 0])) if a is None else un(np.asarray(a) - d * (np.asarray(a) @ d)); b = np.cross(d, a)
        VV += [p[i] + r[i] * (a * math.cos(f) + b * math.sin(f) * ach) for f in np.arange(ns) * 2 * math.pi / ns]
    return np.array(VV), [(i * ns + k, i * ns + (k + 1) % ns, (i + 1) * ns + (k + 1) % ns, (i + 1) * ns + k) for i in range(n - 1) for k in range(ns)] + [tuple(range(ns))[::-1], tuple((n - 1) * ns + k for k in range(ns))]
def bola(c, r, n=10, m=7, ex=None):
    R = np.eye(3) if ex is None else np.column_stack(ex); VV = [V(*c) + R @ (V(math.sin(a) * math.cos(f), math.sin(a) * math.sin(f), math.cos(a)) * V(*r)) for a in np.linspace(0, math.pi, m) for f in np.arange(n) * 2 * math.pi / n]
    return np.array(VV), [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i)[::-1] for j in range(m - 1) for i in range(n)]
def torno(c, eixo, perfil, ns=16, ref=None, quinas=None):
    """gira um perfil [(posição no eixo, raio)] em volta de c; ref = direção do ângulo zero"""
    d = un(eixo); a = un(np.cross(d, [0, 0, 1] if abs(d[2]) < .9 else [1, 0, 0])) if ref is None else un(np.asarray(ref) - d * (np.asarray(ref) @ d)); b = np.cross(d, a); m = len(perfil)
    P = [np.asarray(c) + d * s + r * (a * math.cos(f) + b * math.sin(f)) for s, r in perfil for f in (np.arange(ns) + .5) * 2 * math.pi / ns]
    return np.array(P), [(j * ns + i, j * ns + (i + 1) % ns, (j + 1) * ns + (i + 1) % ns, (j + 1) * ns + i) for j in range(m - 1) for i in range(ns)] + [tuple(range(ns))[::-1], tuple((m - 1) * ns + i for i in range(ns))]
def cubica(a, b, c, d, n=9): u = np.linspace(0, 1, n)[:, None]; return (1-u)**3 * a + 3*(1-u)**2*u * b + 3*(1-u)*u*u * c + u**3 * d
def elipse(grau, z, rx, ry, cy=0., cx=0.): f = math.radians(grau); return V(cx + math.cos(f) * rx, cy + math.sin(f) * ry, z)
# ------------------------------------------------------------------ rosto
class Rosto:
    """tudo é colado na pele por um raio que vem de fora para o eixo da cabeça: olho nunca mais vira bola para fora do rosto"""
    def __init__(s, *malhas, eixo_y, z_olho, osso="head"): s.b = bvh(*malhas); s.y = eixo_y; s.z = z_olho; s.osso = osso
    def cola(s, grau, z, e):
        """grau a partir do nariz (positivo = lado de longe da câmera)"""
        f = math.radians(grau); c = V(0, s.y, z); d = V(math.sin(f), -math.cos(f), 0); q = s.b.ray_cast(Vector(c + d * .4), Vector(-d))
        return np.array(q[0]) + un(np.array(q[1]) * .6 + d * .4) * e
    def remendo(s, nome, t0, t1, cima, baixo, e, m, n=9, k=4, lados=(1, -1)):
        for l in lados:
            G = np.array([[s.cola(l * (t0 + (t1 - t0) * u), s.z + baixo(u) + (cima(u) - baixo(u)) * v, e) for u in np.linspace(0, 1, n)] for v in np.linspace(1, 0, k)])
            peca(nome + ("r" if l < 0 else "l"), placa(G if l < 0 else G[:, ::-1], .004), m, s.osso)
# ------------------------------------------------------------------ tecido
def pano(nome, G, pai, pesos, prende, fecha=False, folga=.012, vento=1., bate=("tronco", "pernas", "bracos"), peso=1., dobra=.10, dentro=.02, inercia=.30):
    """registra uma grade de partículas (linhas x colunas x 3) que o pano.py simula.
    pesos: função(ponto) -> {osso: peso}, onde o pano estaria se fosse colado no corpo; prende: quanto o corpo segura cada linha por passo (1 = costurado)"""
    G = np.asarray(G, float); nl, nc = G.shape[:2]; W = [pesos(p) for p in G.reshape(-1, 3)]; os_ = sorted({b for w in W for b in w})
    M.panos.append(dict(nome=nome, nl=nl, nc=nc, fecha=fecha, G=np.round(G, 5).ravel().tolist(), pai=pai, ossos=os_, W=[[round(w.get(b, 0), 4) for b in os_] for w in W], prende=[float(x) for x in I(np.arange(nl), np.linspace(0, nl - 1, len(prende)), prende)] if len(prende) != nl else list(prende), folga=folga, vento=vento, bate=list(bate), peso=peso, dobra=dobra, dentro=dentro, inercia=inercia, malhas=[]))
def bases(n, us, fecha=False):
    """pesos da spline cúbica: quanto cada ponto de controle puxa cada parâmetro (0..n-1)"""
    W = np.zeros((len(us), n))
    for a, u in enumerate(us):
        k = int(math.floor(u)) if fecha else min(int(u), n - 2); f = u - k
        for o, x in zip((-1, 0, 1, 2), ((1-f)**3/6, (3*f**3-6*f*f+4)/6, (-3*f**3+3*f*f+3*f+1)/6, f**3/6)):
            q = k + o
            if fecha: W[a, q % n] += x
            elif q < 0: W[a, 0] += 2 * x; W[a, 1] -= x
            elif q >= n: W[a, n - 1] += 2 * x; W[a, n - 2] -= x
            else: W[a, q] += x
    return np.maximum(W, 0) / np.maximum(W, 0).sum(1, keepdims=True)
def normais(G, fecha=False):
    X = np.concatenate([G[..., -1:, :], G, G[..., :1, :]], -2) if fecha else G; N = np.cross(np.gradient(X, axis=-2), np.gradient(X, axis=-3)); N = N[..., 1:-1, :] if fecha else N
    return N / (np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9)
def veste(nome_pano, nome, U, Q, e, mats, fora=0, dentro=None, borda=None, desloca=0., pinta_=None, liso=True):
    """malha do pano: U, Q = grades de parâmetros (coluna 0..nc-1, linha 0..nl-1). Os pesos vão para as partículas em volta, por isso dobra liso.
    desloca > 0 afasta do corpo; pinta_(u, q) -> material da face de fora"""
    p = next(x for x in M.panos if x["nome"] == nome_pano); nl, nc = p["nl"], p["nc"]; G = np.array(p["G"]).reshape(nl, nc, 3); U, Q = np.asarray(U, float), np.asarray(Q, float); m, n = U.shape
    WU, WQ = bases(nc, U.ravel(), p["fecha"]), bases(nl, Q.ravel()); N = normais(G, p["fecha"]); c = G.mean((0, 1)) * [1, 1, 0]; N = N * np.sign((N * (G - c) * [1, 1, 0]).sum()) if p["fecha"] or nc > 6 else N * np.sign((N * G * [1, 1, 0]).sum())
    X = np.einsum("ki,kj,jic->kc", WU, WQ, G) + np.einsum("ki,kj,jic->kc", WU, WQ, N) * desloca; P, F, Dn, L = folha(X.reshape(m, n, 3), e); FF = F + Dn + L
    dc = np.einsum("ki,kj,jic->kc", WU, WQ, N); vira = ((P[:m * n] - P[m * n:]) * dc).sum() < 0      # descobre que lado da folha ficou para fora
    if vira: F, Dn = Dn, F
    me = bpy.data.meshes.new(nome); me.from_pydata([tuple(x) for x in P], [], FF); me.update(); o = D.new(nome, me); bpy.context.scene.collection.objects.link(o)
    for x in (mats if isinstance(mats, list) else [mats]): me.materials.append(x)
    dentro = fora if dentro is None else dentro; borda = fora if borda is None else borda; k = len(F)
    if pinta_: ext = [pinta_(float(U.ravel()[[v % (m * n) for v in f]].mean()), float(Q.ravel()[[v % (m * n) for v in f]].mean())) for f in F]
    else: ext = [fora] * k
    a, b = (ext, [dentro] * k) if not vira else ([dentro] * k, ext); me.polygons.foreach_set("material_index", a + b + [borda] * len(L)); me.polygons.foreach_set("use_smooth", [liso] * len(FF)); me.update()
    WW = np.einsum("ki,kj->kji", WU, WQ).reshape(m * n, -1); WW = np.vstack([WW, WW])
    for j in range(nl * nc):
        q = np.where(WW[:, j] > 1e-3)[0]
        if len(q):
            g = o.vertex_groups.new(name="pano_%s_%d_%d" % (nome_pano, j // nc, j % nc))
            for v in q: g.add([int(v)], float(WW[v, j]), "REPLACE")
    o["solto"] = 1; o.parent = M.arm; o.modifiers.new("Arm", "ARMATURE").object = M.arm; p["malhas"].append(nome); return o
def fios(nome, mechas, m, osso="head", linhas=5, prende=(1, .10, .030, .016, .011), bola_=None, vento=.8, peso=1.):
    """cabelo com física. mechas: lista de (pontos da curva, raios, lados do tubo, achatamento, eixo ou None).
    Cada mecha é um fio de partículas com a raiz presa; prende = força que devolve cada ponto ao penteado. bola_: (centro, raio) do crânio, para não entrar na cabeça"""
    G = np.zeros((linhas, len(mechas), 3)); VV, FF, dono, us = [], [], [], []
    for i, (p, r, ns, ach, eixo) in enumerate(mechas):
        p = np.asarray(p, float); u = np.linspace(0, 1, len(p)); G[:, i] = np.stack([I(np.linspace(0, 1, linhas), u, p[:, k]) for k in range(3)], 1)
        P, F = tubo(p, r, ns, ach, eixo); n = len(VV); VV += [tuple(x) for x in P]; FF += [tuple(a + n for a in f) for f in F]; dono += [i] * len(P); us += list(np.repeat(u, ns) * (linhas - 1))
    M.panos.append(dict(nome=nome, tipo="fio", nl=linhas, nc=len(mechas), fecha=False, G=np.round(G, 5).ravel().tolist(), pai=osso, ossos=[osso], W=[[1.]] * (linhas * len(mechas)), prende=list(prende), folga=0., vento=vento, bate=[], bola=[list(map(float, bola_[0])), bola_[1]] if bola_ else None, peso=peso, dobra=.6, dentro=0., inercia=.35, malhas=[nome]))
    me = bpy.data.meshes.new(nome); me.from_pydata(VV, [], FF); me.update(); o = D.new(nome, me); bpy.context.scene.collection.objects.link(o); me.materials.append(m); me.polygons.foreach_set("use_smooth", [True] * len(FF))
    B = bases(linhas, us)
    for v in range(len(VV)):
        for j in np.where(B[v] > 1e-3)[0]: b = "pano_%s_%d_%d" % (nome, j, dono[v]); (o.vertex_groups.get(b) or o.vertex_groups.new(name=b)).add([v], float(B[v, j]), "REPLACE")
    o["solto"] = 1; o.parent = M.arm; o.modifiers.new("Arm", "ARMATURE").object = M.arm; return o
