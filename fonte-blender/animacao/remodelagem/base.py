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
    id = ""; arm = None; panos = []; cfg = {}
def abre(blend, cid):
    bpy.ops.wm.open_mainfile(filepath=blend); M.id = cid; M.arm = next(o for o in D if o.type == "ARMATURE"); M.panos = []; M.cfg = {}; return M.arm
def salva(sai):
    M.arm["panos"] = json.dumps(M.panos); M.arm["pano_cfg"] = json.dumps(M.cfg)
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
def casca(nome, de, cond, off, m, liso=True, apara=0):
    """roupa justa: copia as faces de uma malha escolhidas por cond(pontos, osso dono), afasta pela normal e herda os pesos.
    apara: passadas que alisam o corte (sem isso a borda segue os triângulos e sai serrilhada) e jogam fora os retalhos soltos"""
    o = D[de]; nm, W = matriz_pesos(o); P = pts(o); N = np.array([v.normal for v in o.data.vertices]); c = cond(P, np.array(nm)[W.argmax(1)]); F = [tuple(f.vertices) for f in o.data.polygons]; F = [f for f in F if c[list(f)].all()]
    if apara:
        g = list(range(len(P)))
        def raiz(i):
            while g[i] != i: g[i] = g[g[i]]; i = g[i]
            return i
        for f in F:
            for i in f[1:]: g[raiz(i)] = raiz(f[0])
        q = {}
        for f in F: q[raiz(f[0])] = q.get(raiz(f[0]), 0) + 1
        F = [f for f in F if q[raiz(f[0])] > .12 * max(q.values())]
    us = sorted({i for f in F for i in f}); nv = {i: k for k, i in enumerate(us)}; n = len(us); ar = {(a, b) for f in F for a, b in zip(f, f[1:] + f[:1])}; bd = [(a, b) for a, b in ar if (b, a) not in ar]; bi = sorted({i for e in bd for i in e}); mb = {i: n + k for k, i in enumerate(bi)}
    if apara:      # a borda vira uma linha macia; o miolo perto dela acompanha
        P = P.copy(); viz = {i: [] for i in us}; bv = {i: [] for i in bi}; sup = BVHTree.FromPolygons([tuple(p) for p in P], [tuple(f.vertices) for f in o.data.polygons])
        for a, b in bd: bv[a].append(b); bv[b].append(a)
        for f in F:
            for a, b in zip(f, f[1:] + f[:1]): viz[a].append(b); viz[b].append(a)
        perto = set(bi)
        for _ in range(3): perto |= {j for i in perto for j in viz[i]}
        for _ in range(apara):
            Q = P.copy()
            for i in perto: q = bv.get(i) or viz[i]; Q[i] = P[i] * .4 + .6 * np.mean([P[j] for j in q], 0)
            P = Q
        for i in perto: q, m_, _, _ = sup.find_nearest(Vector(P[i])); P[i] = np.array(q); N[i] = un(np.array(m_))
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
# ------------------------------------------------------------------ mão
def gira(a, b):
    """menor rotação que leva a direção a na direção b"""
    a, b = un(a), un(b); v = np.cross(a, b); K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / max(1e-6, 1 + a @ b)
def eixos_mao(l, corpo="Corpo"):
    """(frente dos dedos, lado do indicador, palma) da mão em repouso"""
    a = h("hand_" + l); fr = un(t("middle_01_" + l) - a); la = h("index_01_" + l) - h("pinky_01_" + l); la = un(la - fr * (la @ fr)); pa = np.cross(la, fr) * (1 if l == "r" else -1)
    dobra = (t("middle_03_" + l) - h("middle_01_" + l)); return fr, la, pa if abs(dobra @ pa) < 1e-4 or dobra @ pa > 0 else -pa
def pega(l, escala=1., angulos=(35, 120, 185), so_em=None):
    """fecha a mão em volta de um cabo em TODOS os quadros: dedos por um lado, polegar pelo outro. Devolve (centro do cabo, direção do cabo do mindinho ao indicador, frente, palma)
    já no tamanho final da mão. escala: aumento da mão (vai para o pano.py em cfg). so_em: lista de ações em que a mão fica assim (sem ela, em todas)"""
    fr, la, pa = eixos_mao(l); r = lambda b: np.array(M.arm.data.bones[b].matrix_local)[:3, :3]; alvo = {}
    for f in ("index", "middle", "ring", "pinky"):
        for k, g_ in enumerate(angulos): f_ = math.radians(g_); alvo["%s_0%d_%s" % (f, k + 1, l)] = fr * math.cos(f_) + pa * math.sin(f_)
    for k, d in enumerate((pa * .80 + la * .35 + fr * .45, pa * .45 + fr * .85 - la * .20, fr * .85 - pa * .35 - la * .45)): alvo["thumb_0%d_%s" % (k + 1, l)] = d
    Q = {}
    for b, d in alvo.items():
        if b not in M.arm.data.bones: continue
        Q[b] = gira(t(b) - h(b), d); p = M.arm.data.bones[b].parent.name; m_ = np.round((Q.get(p, np.eye(3)) @ r(b)).T @ Q[b] @ r(b), 6).tolist()
        for a_ in so_em or [None]: (M.cfg.setdefault("fixos", {}) if a_ is None else M.cfg.setdefault("fixos_em", {}).setdefault(a_, {}))[b] = m_
    M.cfg.setdefault("escala", {})["hand_" + l] = escala; b0 = h("middle_01_" + l) * .5 + h("ring_01_" + l) * .5; o = h("hand_" + l); k = np.linalg.norm(h("middle_01_" + l) - o) / .12; c = b0 + (pa * .030 - fr * .010) * k; return o + (c - o) * escala, la, fr, pa
def tranca(p, r, voltas=7, lado=(1, 0, 0), ns=6, n=70):
    """três mechas trançadas em volta de uma curva; r = raio ao longo dela"""
    p = np.asarray(p, float); u = np.linspace(0, 1, n); Pc = np.stack([I(u, np.linspace(0, 1, len(p)), p[:, k]) for k in range(3)], 1); r = I(u, np.linspace(0, 1, len(r)), r); T = np.gradient(Pc, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    A = np.asarray(lado, float) - T * (T @ np.asarray(lado, float))[:, None]; A /= np.linalg.norm(A, axis=1, keepdims=True); B = np.cross(T, A); VV, FF, uu = [], [], []
    for k in range(3):
        f = u * voltas * 2 * math.pi + k * 2 * math.pi / 3; C = Pc + A * (r * .62 * np.sin(f))[:, None] + B * (r * .42 * np.sin(2 * f))[:, None]; P, F = tubo(C, r * .62, ns, .9); m = len(VV); VV += list(P); FF += [tuple(a + m for a in x) for x in F]; uu += list(np.repeat(u, ns))
    return dict(p=p, V=np.array(VV), F=FF, u=uu)
def torce(osso, eixo, grau, menos=()):
    """gira um osso em volta da própria raiz em todos os quadros (o punho que aponta o bastão para a frente). menos: ações em que não gira"""
    r = np.array(M.arm.data.bones[osso].matrix_local)[:3, :3]; e = un(eixo); f = math.radians(grau); K = np.array([[0, -e[2], e[1]], [e[2], 0, -e[0]], [-e[1], e[0], 0]]); Q = np.eye(3) + math.sin(f) * K + (1 - math.cos(f)) * K @ K
    M.cfg.setdefault("torce", {})[osso] = [np.round(r.T @ Q @ r, 6).tolist(), list(menos)]
def torce_em(osso, eixo, acao, graus):
    """gira o osso só numa animação, com um ângulo por quadro (0 nas pontas, para não dar pulo): o pulso que joga a arma para a frente no golpe"""
    r = np.array(M.arm.data.bones[osso].matrix_local)[:3, :3]; M.cfg.setdefault("torce_em", {}).setdefault(osso, {})[acao] = [np.round(r.T @ un(eixo), 6).tolist(), list(map(float, graus))]
def ergue(l, cabo, cotovelo=16, punho=26):
    """bastão curto na horizontal na altura da cintura vira guarda de verdade: o cotovelo dobra mais e a ponta sobe (o pano.py acha os quadros). cabo: rumo da arma"""
    M.cfg.setdefault("ergue", {})[l] = [np.asarray(cabo, float).round(5).tolist(), cotovelo, punho]
def vira_palma(l, antebraco=80):
    """mão aberta e erguida mostra a palma para o adversário (o pano.py acha os quadros). antebraco: graus da meia-volta que saem do antebraço"""
    fr, la, pa = eixos_mao(l); M.cfg.setdefault("palma", {})[l] = [fr.tolist(), pa.tolist(), antebraco]
def empunha(l, osso, c, d, pc, fr, pa, **mais):
    """arma de haste num osso próprio: ela não sai do lugar e o pano.py acha a pegada (mão por cima, punho reto). c, d: ponto e direção da haste; pc, fr, pa: o que pega() devolve.
    passa={ação: [a, b]}: entre esses dois quadros a haste vai direto de uma pose para a outra"""
    M.cfg["empunha"] = dict(mais, l=l, osso=osso, c=list(map(float, c)), d=list(map(float, d)), pc=list(map(float, pc)), o=h("hand_" + l).tolist(), fr=fr.tolist(), pa=pa.tolist())
def perfil(nariz=0., alvo=10, limite=38):
    """rosto de lado no jogo: puxa o nariz para fora (a 63 px por metro um nariz real some) e pede ao pano.py para virar a cabeça até faltarem `alvo` graus
    para o perfil. limite: o máximo que o pescoço gira além da pose. O retrato não muda: ele usa uma pose só dele"""
    M.cfg["perfil"] = [alvo, limite]
    if not nariz: return
    pts_ = lambda o: np.array([v.co[:] for v in o.data.vertices]); ze = np.concatenate([pts_(o) for o in D if o.type == "MESH" and o.name.startswith("iris_")])[:, 2].mean(); melhor = None
    for o in D:
        if o.type != "MESH" or not any(m and "pele" in m.name.lower() for m in o.data.materials): continue
        v = pts_(o); k = np.nonzero((abs(v[:, 0]) < .012) & (v[:, 2] < ze - .012) & (v[:, 2] > ze - .055))[0]
        if len(k) and (melhor is None or v[k, 1].min() < melhor[2][1]): melhor = (o, v, v[k[v[k, 1].argmin()]].copy())
    o, v, p = melhor; w = np.exp(-(v[:, 0] / .0115) ** 2 - ((v[:, 2] - p[2]) / np.where(v[:, 2] > p[2], .030, .013)) ** 2) * (v[:, 1] < p[1] + .045)
    v[:, 1] -= nariz * w; v[:, 2] -= nariz * .18 * w; o.data.vertices.foreach_set("co", v.ravel()); o.data.update(); print("NARIZ", o.name, np.round(p, 3))
def aparece(osso, so_em=None, menos=None):
    """arma que surge do nada: so_em / menos = {ação: [primeiro quadro, último quadro]}"""
    M.cfg.setdefault("aparece", {})[osso] = [so_em, menos]
def fora_de(G, c, e, *m):
    """placa com o lado certo para fora (longe do ponto ou do eixo c)"""
    G = np.asarray(G, float); N = np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0)); return placa(G if (N * (G - np.asarray(c))).sum() > 0 else G[:, ::-1], e, *m)
def membro(B, osso, s0, s1, g0, g1, e, nu=13, nv=4, frente=(0, -1, 0), perfil=None):
    """grade colada num braço ou perna: s = fração do osso, g = graus em volta dele (0 = frente, positivo = lado de fora do corpo). Devolve (grade, eixo)"""
    a, c = h(osso), t(osso); d = un(c - a); L = np.linalg.norm(c - a); f = un(np.asarray(frente, float) - d * (d @ np.asarray(frente, float))); l = np.cross(d, f); l = l * (1 if l[0] * a[0] > 0 else -1); G, C = [], []
    for j, s in enumerate(np.linspace(s0, s1, nv)):
        x = a + d * L * s; ln = []
        for g_ in np.linspace(g0, g1, nu):
            k = math.radians(g_); o = f * math.cos(k) + l * math.sin(k); q = B.ray_cast(Vector(x + o * .16), Vector(-o)); w = (np.array(q[0]) - x) @ o if q[0] else .05; ln.append(x + o * (min(w, .13) + e * (perfil[j] if perfil else 1)))
        G.append(ln); C.append([x] * nu)
    return np.array(G), np.array(C)
def osso_arma(p, pai, nome="arma"):
    """osso no lugar da arma que bate (cabeça do martelo, ponta do bastão, lâmina): sai no .json e é ele que acerta o golpe no jogo"""
    bpy.context.view_layer.objects.active = M.arm; M.arm.hide_set(False); bpy.ops.object.mode_set(mode="EDIT"); EB = M.arm.data.edit_bones
    b = EB.get(nome) or EB.new(nome); b.head = tuple(p); b.tail = tuple(V(*p) + V(0, 0, .03)); b.parent = EB[pai]; b.use_connect = False; bpy.ops.object.mode_set(mode="OBJECT")
def solta(osso, l):
    """arma num osso próprio, filho da mão aumentada: ela não cresce junto. Devolve quanto somar à malha para cair no lugar certo"""
    e = M.cfg.get("escala", {}).get("hand_" + l, 1.); M.cfg.setdefault("escala", {})[osso] = 1 / e; return (h(osso) - h("hand_" + l)) * (1 - e)
# ------------------------------------------------------------------ rosto
class Rosto:
    """tudo é colado na pele por um raio que vem de fora para o eixo da cabeça: olho nunca mais vira bola para fora do rosto"""
    def __init__(s, *malhas, eixo_y, z_olho, osso="head", tapa=0.): s.b = bvh(*malhas); s.y = eixo_y; s.z = z_olho; s.osso = osso; s.tapa = tapa
    def cola(s, grau, z, e):
        """grau a partir do nariz (positivo = lado de longe da câmera)"""
        f = math.radians(grau); d = V(math.sin(f), -math.cos(f), 0); q = [s.b.ray_cast(Vector(V(0, s.y, z + k) + d * .4), Vector(-d)) for k in ((0,) if not s.tapa else (-s.tapa, 0, s.tapa))]
        r = max(np.array(x[0]) @ d for x in q if x[0]); p = V(0, s.y, z); return p + d * (r - p @ d) + un(np.array(q[len(q) // 2][1]) * .4 + d * .6) * e      # tapa: pula o buraco entre as pálpebras
    def remendo(s, nome, t0, t1, cima, baixo, e, m, n=9, k=4, lados=(1, -1)):
        for l in lados:
            G = np.array([[s.cola(l * (t0 + (t1 - t0) * u), s.z + baixo(u) + (cima(u) - baixo(u)) * v, e) for u in np.linspace(0, 1, n)] for v in np.linspace(1, 0, k)])
            peca(nome + ("r" if l < 0 else "l"), placa(G if l < 0 else G[:, ::-1], .004), m, s.osso)
# ------------------------------------------------------------------ tecido
def pano(nome, G, pai, pesos, prende, fecha=False, folga=.012, vento=1., bate=("tronco", "pernas", "bracos"), peso=1., dobra=.10, dentro=.02, inercia=.30, macio=False):
    """registra uma grade de partículas (linhas x colunas x 3) que o pano.py simula.
    pesos: função(ponto) -> {osso: peso}, onde o pano estaria se fosse colado no corpo; prende: quanto o corpo segura cada linha por passo (1 = costurado);
    macio: com o lutador caído, o pano dobra por cima do joelho em vez de passar reto"""
    G = np.asarray(G, float); nl, nc = G.shape[:2]; W = [pesos(p) for p in G.reshape(-1, 3)]; os_ = sorted({b for w in W for b in w})
    M.panos.append(dict(nome=nome, nl=nl, nc=nc, fecha=fecha, G=np.round(G, 5).ravel().tolist(), pai=pai, ossos=os_, W=[[round(w.get(b, 0), 4) for b in os_] for w in W], prende=[float(x) for x in I(np.arange(nl), np.linspace(0, nl - 1, len(prende)), prende)] if len(prende) != nl else list(prende), folga=folga, vento=vento, bate=list(bate), peso=peso, dobra=dobra, dentro=dentro, inercia=inercia, malhas=[], **({"macio": True} if macio else {})))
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
CABELO = ("cabelo", "cabelo_c", "cabelo_s", "barba", "crista", "penacho", "pluma")      # materiais que são cabelo: ganham mecha em feixe, tons e a física de cabelo do pano.py
def eh_cabelo(m): return m is not None and m.name[len(M.id) + 1:] in CABELO
def tons(m):
    """o mesmo material em três tons: normal, sombra (#e) e brilho (#c). O pixelB_style.py lê o fim do nome e desce ou sobe uma faixa da rampa"""
    L = [m]
    for s, k in (("#e", .55), ("#c", 1.5)):
        x = bpy.data.materials.get(m.name + s)
        if x is None: x = m.copy(); x.name = m.name + s; b = [q for q in x.node_tree.nodes if q.type == "BSDF_PRINCIPLED"][0].inputs["Base Color"]; b.default_value = (*[min(1, c * k) for c in b.default_value[:3]], 1)
        L.append(x)
    return L
def feixe(p, r, ns, ach, eixo, i=0, brilho=(.12, .60)):
    """uma mecha de verdade: três fios grossos que nascem juntos, torcem de leve e se abrem na ponta, cada um com seu comprimento.
    Devolve V, F, u (posição na curva) e o tom de cada face: de cada três mechas uma pega o brilho no trecho pedido, e de cada quatro uma fica na sombra: é o que separa uma da outra. i: número da mecha, para variar"""
    p = np.asarray(p, float); n = max(len(p), 9); u = np.linspace(0, 1, n); P = np.stack([I(u, np.linspace(0, 1, len(p)), p[:, k]) for k in range(3)], 1); R = I(u, np.linspace(0, 1, len(r)), r); rm = R.max(); VV, FF, uu, tom = [], [], [], []
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9; a = eixo; A = []
    for t in T: a = un(np.cross(t, [0, 0, 1] if abs(t[2]) < .9 else [1, 0, 0])) if a is None else un(np.asarray(a) - t * (np.asarray(a) @ t)); A.append(a)
    A = np.array(A); B = np.cross(T, A); torce_ = (1 if i % 2 else -1) * (.9 + .25 * (i % 3)); luz_, esc = i % 3 == 0, i % 4 == 2      # o tom é da mecha inteira: na tela ela tem 2 ou 3 pixels
    for k in range(3):
        f = k * 2 * math.pi / 3 + i * 1.7 + torce_ * u; c = (1., .93, .86)[(k + i) % 3]; v = u * c; fora_ = R * .50 + rm * .42 * np.maximum(0, u - .45) ** 2 / .30; Q = P + A * (np.cos(f) * fora_)[:, None] + B * (np.sin(f) * fora_ * ach)[:, None]; Q = np.stack([I(v, u, Q[:, j]) for j in range(3)], 1)
        X, F = tubo(Q, np.maximum(I(v, u, R) * .66 * np.clip((1 - u) / .34, .08, 1) ** .8, .0012), max(5, ns - 1), max(ach, .7), A[0]); m = len(VV); VV += list(X); FF += [tuple(a_ + m for a_ in q) for q in F]; ns_ = len(X) // n; uu += list(np.repeat(v, ns_))
        for q in F: h_ = float(np.mean([v[g // ns_] for g in q])); tom.append(2 if brilho and luz_ and k < 2 and brilho[0] < h_ < brilho[1] else 1 if esc and k else 0)
    return np.array(VV), FF, uu, tom
def fios(nome, mechas, m, osso="head", linhas=5, prende=(1, .10, .030, .016, .011), bola_=None, vento=.8, peso=1., ponta=None, onda=0., cai=2.5, dobra=.6, bate=(), folga=.012, rosto=None, brilho=(.12, .60), solto=1., cabelo=None):
    """cabelo com física. mechas: lista de (pontos da curva, raios, lados do tubo, achatamento, eixo ou None),
    ou dicionário com malha própria (trança, dread): p, V, F, u e, se m for uma lista de materiais, o índice "m" de cada face.
    Cada mecha é um fio de partículas com a raiz presa; prende = força que devolve cada ponto ao penteado. bola_: (centro, raio) do crânio, para não entrar na cabeça.
    ponta: (material, de onde ela começa, 0 a 1). onda: metros que a ponta ondula sozinha (tinta viva, fogo); cai: força do peso; dobra: rigidez (0 = corrente); bate: partes do corpo em que ele encosta; rosto: True não deixa a mecha que nasce atrás passar por cima do rosto (precisa da bola_).
    Material de cabelo (CABELO) muda a mecha para feixe() e liga a física de cabelo; brilho: trecho da mecha que brilha; solto: quanto ele cede ao peso (1 = normal, menor = mais armado); cabelo: True ou False decide na mão; "fita" = pano preso no cabelo (só a física, sem virar mecha).
    Argola, conta e laço na mesma curva de uma mecha não precisam de nada: o pano.py os prende nela"""
    lista = m if isinstance(m, list) else [m]; cabelo = any(eh_cabelo(x) for x in lista) if cabelo is None else cabelo; rosto = bool(cabelo and bola_) if rosto is None else rosto
    G = np.zeros((linhas, len(mechas), 3)); VV, FF, dono, us, cor = [], [], [], [], []
    for i, mc in enumerate(mechas):
        if isinstance(mc, dict):      # mecha com malha própria (trança): p = curva guia, V, F e u (posição de cada vértice na curva)
            p = np.asarray(mc["p"], float); G[:, i] = np.stack([I(np.linspace(0, 1, linhas), np.linspace(0, 1, len(p)), p[:, k]) for k in range(3)], 1); n = len(VV)
            VV += [tuple(x) for x in mc["V"]]; FF += [tuple(a + n for a in f) for f in mc["F"]]; dono += [i] * len(mc["V"]); us += list(np.asarray(mc["u"]) * (linhas - 1)); cor += list(mc.get("m", [0] * len(mc["F"]))); continue
        p, r, ns, ach, eixo = mc
        p = np.asarray(p, float); u = np.linspace(0, 1, len(p)); G[:, i] = np.stack([I(np.linspace(0, 1, linhas), u, p[:, k]) for k in range(3)], 1)
        n = len(VV)
        if cabelo and cabelo != "fita" and len(lista) == 1: P, F, u_, tm = feixe(p, r, ns, ach, eixo, i, brilho); us += list(np.array(u_) * (linhas - 1)); cor += tm
        else: P, F = tubo(p, r, ns, ach, eixo); us += list(np.repeat(u, ns) * (linhas - 1)); cor += [0] * len(F)
        VV += [tuple(x) for x in P]; FF += [tuple(a + n for a in f) for f in F]; dono += [i] * len(P)
    if cabelo and cabelo != "fita" and len(lista) == 1: m = tons(m)
    M.panos.append(dict(nome=nome, tipo="fio", nl=linhas, nc=len(mechas), fecha=False, G=np.round(G, 5).ravel().tolist(), pai=osso, ossos=[osso], W=[[1.]] * (linhas * len(mechas)), prende=list(prende), folga=folga, vento=vento, bate=list(bate), bola=[list(map(float, bola_[0])), bola_[1]] if bola_ else None, peso=peso, dobra=dobra, dentro=0., inercia=.35, onda=onda, cai=cai, malhas=[nome], **({"rosto": 1} if rosto else {}), **({"cabelo": solto} if cabelo else {})))
    me = bpy.data.meshes.new(nome); me.from_pydata(VV, [], FF); me.update(); o = D.new(nome, me); bpy.context.scene.collection.objects.link(o); [me.materials.append(x) for x in (m if isinstance(m, list) else [m])]; me.polygons.foreach_set("use_smooth", [True] * len(FF)); me.polygons.foreach_set("material_index", cor)
    if ponta: k = len(me.materials); me.materials.append(ponta[0]); me.polygons.foreach_set("material_index", [k if np.mean([us[v] for v in f]) > ponta[1] * (linhas - 1) else c for f, c in zip(FF, cor)])
    B = bases(linhas, us)
    for v in range(len(VV)):
        for j in np.where(B[v] > 1e-3)[0]: b = "pano_%s_%d_%d" % (nome, j, dono[v]); (o.vertex_groups.get(b) or o.vertex_groups.new(name=b)).add([v], float(B[v, j]), "REPLACE")
    o["solto"] = 1; o.parent = M.arm; o.modifiers.new("Arm", "ARMATURE").object = M.arm; return o
