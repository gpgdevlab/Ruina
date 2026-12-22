"""CÁSSIO, terceira versão do modelo: rosto, gola, gravata e casaco refeitos em cima do corpo que já existia.
O que estava errado: as íris eram bolas fora do olho; o nó da gravata encostava no queixo; e o casaco eram 13 peças encostadas (tronco
justo, três pedaços por manga, gola, cinto, duas abas), com degrau em cada encontro. Agora ele é uma malha só, dos ombros à barra.
uso: python modelo.py <cassio.blend> <saida.blend>"""
import bpy, sys, os, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ent, sai = sys.argv[1:3]; bpy.ops.wm.open_mainfile(filepath=ent)
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); V = lambda *a: np.array(a, float)
un = lambda v: np.asarray(v, float) / (np.linalg.norm(v) + 1e-9); I = np.interp
def bvh(*n):
    P, F = [], []
    for x in n:
        o = bpy.data.objects[x]; k = len(P); P += [v.co[:] for v in o.data.vertices]; F += [tuple(i + k for i in p.vertices) for p in o.data.polygons]
    return BVHTree.FromPolygons(P, F)
# rosto: maxilar largo e quadrado, queixo mais comprido e nariz mais marcado
hc = bpy.data.objects["cabeca"].data; H_ = np.array([v.co for v in hc.vertices]); sm = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(np.clip((x - a) / (b - a), 0, 1))
mx = sm(1.708, 1.650, H_[:, 2]) * sm(-.020, -.060, H_[:, 1]); H_[:, 0] *= 1 + .17 * mx * sm(.010, .035, np.abs(H_[:, 0]))
qx = sm(1.662, 1.625, H_[:, 2]) * sm(-.080, -.130, H_[:, 1]); H_[:, 2] -= .013 * qx; H_[:, 1] -= .008 * qx
nz = np.exp(-((H_[:, 2] - 1.716) / .016) ** 2) * (np.abs(H_[:, 0]) < .016) * (H_[:, 1] < -.165); H_[:, 1] -= .007 * nz
hc.vertices.foreach_set("co", H_.astype(np.float32).ravel()); hc.update()
CAB, TRO, CAS = bvh("cabeca"), bvh("Corpo", "colete"), bvh("Corpo", "colete", "sobretudo")
for o in list(bpy.data.objects):      # sai tudo o que vai ser refeito
    if any(o.name.startswith(p) for p in ("olho", "iris", "cilio", "sobrancelha", "mecha", "gravata", "colarinho", "peitilho", "paleto", "lapela", "gola_", "aba", "barra", "bolso", "cinto", "botao")) or o.name == "no": bpy.data.objects.remove(o, do_unlink=True)
def afina(nome, k):
    """braço mais fino: puxa a roupa (e o braço por baixo dela) para o eixo do osso, na medida do peso que cada ponto tem no braço"""
    o = bpy.data.objects[nome]; nm = {g.index: g.name for g in o.vertex_groups}
    for v in o.data.vertices:
        p = np.array(v.co); s_ = np.zeros(3); tot = sum(g.weight for g in v.groups) or 1
        for g in v.groups:
            b = nm[g.group]
            if b[:-2] in ("upperarm", "lowerarm"): a, c = (np.array(x) for x in (arm.data.bones[b].head_local, arm.data.bones[b].tail_local)); d = un(c - a); e = a + d * ((p - a) @ d); s_ += (e - p) * k * g.weight / tot
        v.co = p + s_
    o.data.update()
for n_ in ("Corpo", "mangal", "mangar", "ombrol", "ombror", "sobretudo"): afina(n_, .15)
bpy.data.objects["cabeca"].data.polygons.foreach_set("use_smooth", [True] * len(bpy.data.objects["cabeca"].data.polygons))
def mat(cat, cor, emi=0):
    nm = "cassio_" + cat; m = bpy.data.materials.get(nm) or bpy.data.materials.new(nm); m.use_nodes = True
    b = [x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"][0]; b.inputs["Base Color"].default_value = (*cor, 1)
    if emi: b.inputs["Emission Color"].default_value = (*cor, 1); b.inputs["Emission Strength"].default_value = emi
    return m
sob = mat("sobretudo", (.030, .029, .046)); gola = mat("gola", (.016, .015, .026)); forro = mat("forro", (.20, .022, .055)); cam = mat("camisa", (.075, .085, .13)); vin = mat("gravata", (.30, .025, .07))
cab = mat("cabelo", (.17, .075, .035)); pele = mat("pele", (.78, .52, .40)); esc = mat("escuro", (.02, .015, .025)); bra = mat("olho", (.95, .94, .92)); iri = mat("iris", (.10, .05, .03)); boca = mat("boca", (.36, .16, .13)); bras = mat("brasa", (1., .16, .07), 3.); cob = mat("cobre", (.42, .19, .09)); aco = mat("arma", (.20, .27, .34)); cou = mat("couro", (.05, .03, .03)); lat = mat("latao", (.80, .58, .22)); mat("barba", (.55, .35, .27)); mat("calca", (.045, .055, .11)); mat("sapato", (.30, .13, .06))
def peca(nome, partes, mats, osso):
    """partes: [(V, F, material)]; osso: {osso: peso} ou função(vértice) -> {osso: peso}"""
    VV, FF, ix, n = [], [], [], 0
    for q in partes: VV += [tuple(p) for p in q[0]]; FF += [tuple(i + n for i in f) for f in q[1]]; ix += [q[2] if len(q) > 2 else 0] * len(q[1]); n += len(q[0])
    me = bpy.data.meshes.new(nome); me.from_pydata(VV, [], FF); me.update(); o = bpy.data.objects.new(nome, me); bpy.context.scene.collection.objects.link(o)
    for m in mats: me.materials.append(m)
    me.polygons.foreach_set("material_index", ix)
    for i, p in enumerate(VV):
        for b, w in (osso(p) if callable(osso) else osso).items():
            if w > 1e-3: (o.vertex_groups.get(b) or o.vertex_groups.new(name=b)).add([i], w, "REPLACE")
    o.parent = arm; o.modifiers.new("Arm", "ARMATURE").object = arm; return o
def folha(G, e, dirs=None):
    """grade (m, n, 3) -> placa com espessura e; material 0 por fora, 1 por dentro e 0 na borda"""
    G = np.asarray(G, float); m, n = G.shape[:2]
    if dirs is None: dirs = np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0)); dirs /= np.linalg.norm(dirs, axis=-1, keepdims=True) + 1e-9
    A = (G + dirs * e / 2).reshape(-1, 3); C = (G - dirs * e / 2).reshape(-1, 3); o = m * n
    q = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(m - 1) for i in range(n - 1)]
    bd = [j * n for j in range(m)] + [(m - 1) * n + i for i in range(1, n)] + [j * n + n - 1 for j in range(m - 2, -1, -1)] + list(range(n - 2, 0, -1))
    return np.vstack([A, C]), [f[::-1] for f in q], [tuple(x + o for x in f) for f in q], [(a, b, b + o, a + o) for a, b in zip(bd, bd[1:] + bd[:1])]
def placa(G, e, ext=0, int_=None, borda=None, dirs=None):
    P, F, D, L = folha(G, e, dirs); v = np.zeros((0, 3)); int_ = ext if int_ is None else int_; borda = ext if borda is None else borda
    return [(P, F, ext), (P, D, int_), (P, L, borda)]
def tubo(pts, r, ns=8, ach=1.0):
    pts = np.asarray(pts, float); n = len(pts); r = I(np.linspace(0, 1, n), np.linspace(0, 1, len(r)), r); VV = []; a = None
    for i in range(n):
        d = un(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]); a = un(np.cross(d, [0, 0, 1] if abs(d[2]) < .9 else [1, 0, 0])) if a is None else un(a - d * (a @ d)); b = np.cross(d, a)
        VV += [pts[i] + r[i] * (a * math.cos(f) + b * math.sin(f) * ach) for f in np.arange(ns) * 2 * math.pi / ns]
    return np.array(VV), [(i * ns + k, i * ns + (k + 1) % ns, (i + 1) * ns + (k + 1) % ns, (i + 1) * ns + k) for i in range(n - 1) for k in range(ns)] + [tuple(range(ns))[::-1], tuple((n - 1) * ns + k for k in range(ns))]
def bola(c, r, n=10, m=7):
    VV = [V(*c) + V(math.sin(t) * math.cos(f), math.sin(t) * math.sin(f), math.cos(t)) * V(*r) for t in np.linspace(0, math.pi, m) for f in np.arange(n) * 2 * math.pi / n]
    return np.array(VV), [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i)[::-1] for j in range(m - 1) for i in range(n)]
# ---------------------------------------------------------------- rosto: tudo colado na pele por um raio que sai de fora para o eixo da cabeça
def cola(th, z, e):
    """th em graus a partir do nariz (positivo = lado de longe da câmera)"""
    t = math.radians(th); c = V(0, -.060, z); d = V(math.sin(t), -math.cos(t), 0); h = CAB.ray_cast(Vector(c + d * .4), Vector(-d)); return np.array(h[0]) + un(np.array(h[1]) * .6 + d * .4) * e
CABECA = {"head": 1.0}; ZO = 1.7475
def remendo(nome, t0, t1, cima, baixo, e, m, n=9, k=4):
    """remendo colado entre dois ângulos; cima/baixo dão a altura em cada ponto (0..1 da largura)"""
    for s in (1, -1):
        G = [[cola(s * (t0 + (t1 - t0) * u), ZO + baixo(u) + (cima(u) - baixo(u)) * v, e) for u in np.linspace(0, 1, n)] for v in np.linspace(1, 0, k)]
        G = np.array(G) if s < 0 else np.array(G)[:, ::-1]; peca("%s%s" % (nome, "r" if s < 0 else "l"), placa(G, .004), [m], CABECA)
am = lambda u: math.sin(math.pi * min(1, max(0, u)) ** .8) ** .7
# olho semicerrado: a pálpebra corta a íris no alto e a linha de cima é quase reta
remendo("olho_", 12, 47, lambda u: .0092 * am(u) + .002 * u, lambda u: -.0125 * am(u) + .002 * u, .0022, bra)
remendo("iris_", 19, 33, lambda u: .0088, lambda u: -.0110 * math.sin(math.pi * (.18 + .64 * u)) ** .5, .0040, iri, 7)
remendo("cilio_", 10, 53, lambda u: .0126 * am(.15 + .75 * u) + .003 * u, lambda u: .0082 * am(.15 + .75 * u) + .003 * u, .0054, esc)
remendo("sobrancelha_", 6, 57, lambda u: I(u, [0, .6, 1], [.0315, .0405, .0325]), lambda u: I(u, [0, .6, 1], [.0150, .0225, .0225]), .0100, mat("sobrancelha", (.07, .03, .015)), 11)
# boca com meio sorriso (sobe do lado da câmera)
zb = lambda t: 1.6690 + I(t, [-30, -12, 24], [.0065, .0005, -.0010])
peca("boca", [tubo([cola(t, zb(t), .0008) for t in np.linspace(-30, 24, 11)], [.0022, .0042, .0044, .0036, .0012], 6)], [boca], CABECA)
# cabelo: topete alto jogado para trás e para o lado, laterais curtas (a casca "cabelo" que já existia)
rg = np.random.default_rng(4); H = []
for fila, (y0, dz, alto, comp, r, cai) in enumerate(((-.150, .0, .112, .150, .031, .40), (-.098, .030, .078, .118, .029, .30), (-.046, .034, .040, .078, .025, -.10))):
    for i in range(6):
        x = -.060 + .0245 * i; j = rg.uniform(-.006, .006); lad = 1 - 1.5 * abs(x - .010) / .1; a = V(x, y0 + abs(x) * .30, I(abs(x), [0, .07], [1.838, 1.820]) + dz)
        c1 = a + V(.004, -.040 if fila == 0 else -.010, alto * (.75 + .35 * lad)); c2 = a + V(.016, comp * .45, alto * (.95 + .35 * lad) + j); f = a + V(.018 + j, comp + j, alto * cai)
        H.append(tubo([(1-t)**3*a + 3*(1-t)**2*t*c1 + 3*(1-t)*t*t*c2 + t**3*f for t in np.linspace(0, 1, 10)], [r * .7, r, r * 1.08, r * .9, r * .40], 8, .9))
peca("topete", H, [cab], CABECA)
# ---------------------------------------------------------------- colarinho, camisa e gravata
frente = lambda b, x, z: (lambda h: h[0].y if h[0] else None)(b.ray_cast(Vector((x, -1, z)), Vector((0, 1, 0))))
def peito(x, z, e): y = frente(TRO, x, z); return V(x, (y if y is not None else -.06) - e, z)
G = [[peito(x * I(z, [1.33, 1.42, 1.50, 1.60], [.006, .034, .060, .060]), z, .007) for x in np.linspace(1, -1, 9)] for z in np.linspace(1.60, 1.33, 12)]
peca("camisa_frente", placa(np.array(G), .006), [cam], lambda p: {"spine_03": 1 - (w := I(p[2], [1.53, 1.60], [0, .6])), "neck_01": w})
anel = lambda z0, z1, r0, r1, cy, a0, a1, n: np.array([[V(math.sin(t) * I(q, [0, 1], [r0[0], r1[0]]), cy + math.cos(t) * I(q, [0, 1], [r0[1], r1[1]]), (z0(t) if callable(z0) else z0) * (1 - q) + (z1(t) if callable(z1) else z1) * q) for t in np.radians(np.linspace(a0, a1, n))] for q in (1, .5, 0)])
PESC = {"spine_03": .45, "neck_01": .55}
alt = lambda t: 1.612 - .034 * (1 - math.cos(t)) / 2      # gola fechada e escura, com um filete da cor da gravata no alto
A_ = anel(lambda t: 1.545 - .020 * (1 - math.cos(t)) / 2, alt, (.071, .070), (.064, .064), -.018, -176, 176, 29)
FI = anel(lambda t: alt(t) - .010, alt, (.0675, .0675), (.0660, .0660), -.018, -176, 176, 29)
peca("colarinho", placa(A_, .008) + [(q[0], q[1], 1) for q in placa(FI, .010)], [cam, vin], PESC)
# botão redondo no alto da gola e a gravata estreita que nasce logo abaixo dele, já apoiada no peito
peca("botao_gola", [bola((0, -.099, 1.572), (.0145, .010, .0145), 12, 7)], [vin], PESC)
zs = np.linspace(1.548, 1.165, 13); lg = I(zs, [1.165, 1.195, 1.40, 1.548], [.003, .027, .021, .013])
G = [[peito(0, z, I(z, [1.48, 1.525], [.022, .018])) * V(0, 1, 1) + V(x * l, 0, 0) for x in (1, 0, -1)] for z, l in zip(zs, lg)]
peca("gravata", placa(np.array(G), .008), [vin], {"spine_03": 1.0})
# ---------------------------------------------------------------- casaco: uma malha só, dos ombros à barra
# 1) volume: tronco com saia (anéis de elipse) + duas mangas (tubos), fundidos por remesh; a costura do ombro vira pano contínuo
PZ = [.40, .44, .80, .95, 1.05, 1.15, 1.25, 1.35, 1.42, 1.48, 1.53, 1.57, 1.60, 1.618]
RX = lambda z: I(z, PZ, [.360, .352, .262, .230, .212, .201, .196, .200, .206, .212, .202, .168, .128, .09])
YF = lambda z: I(z, PZ, [-.360, -.350, -.252, -.212, -.190, -.180, -.180, -.182, -.174, -.150, -.122, -.094, -.066, -.045])
YT = lambda z: I(z, PZ, [.322, .315, .218, .176, .148, .126, .116, .114, .116, .114, .107, .098, .088, .075])
XO = lambda z: I(z, [.44, .80, .95, 1.05, 1.12, 1.20, 1.40, 1.56, 1.62], [.250, .168, .118, .076, .056, .058, .072, .094, .098])      # meia abertura da frente
CY = lambda z: (YF(z) + YT(z)) / 2; RY = lambda z: (YT(z) - YF(z)) / 2; A0 = lambda z: -np.arccos(np.clip(XO(z) / RX(z), -1, 1))
def casca(z, t):
    """ponto do tronco na altura z e no ângulo t; a barra tem mais pano que o peito, por isso ondula (pregas)"""
    k = 1 + .085 * np.clip((1.12 - z) / .68, 0, 1) * np.sin(8 * t + .6); return V(np.cos(t) * RX(z) * k, CY(z) + np.sin(t) * RY(z) * k, z)
def anel_solido(zs, n=72):
    P = [casca(z, t) for z in zs for t in np.arange(n) * 2 * math.pi / n]; m = len(zs)
    return np.array(P), [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(m - 1) for i in range(n)] + [tuple(range(n))[::-1], tuple((m - 1) * n + i for i in range(n))]
VELHO = [bpy.data.objects[n] for n in ("sobretudo", "mangal", "mangar", "ombrol", "ombror")]; PV = np.array([v.co for o in VELHO for v in o.data.vertices])
OS = [g.name for g in VELHO[0].vertex_groups]; WV = np.zeros((len(PV), len(OS))); n = 0
for o in VELHO:
    nm = {g.index: OS.index(g.name) if g.name in OS else None for g in o.vertex_groups}
    for v in o.data.vertices:
        for g in v.groups:
            if nm[g.group] is not None: WV[n, nm[g.group]] += g.weight
        n += 1
WV /= WV.sum(1, keepdims=True) + 1e-9
def eixo(l):
    S_, E_, H_ = (np.array(arm.data.bones[b + l].head_local) for b in ("upperarm_", "lowerarm_", "hand_")); return S_, E_, H_
def no_braco(P, l):
    """distância percorrida no eixo do braço (0 no ombro) e distância até ele"""
    S_, E_, H_ = eixo(l); a, b = np.linalg.norm(E_ - S_), np.linalg.norm(H_ - E_); d1, d2 = (E_ - S_) / a, (H_ - E_) / b
    q1 = (P - S_) @ d1; q2 = (P - E_) @ d2; r1 = np.linalg.norm(P - S_ - np.clip(q1, -9, a)[:, None] * d1, axis=1); r2 = np.linalg.norm(P - E_ - np.clip(q2, 0, 9)[:, None] * d2, axis=1); m = r2 < r1
    return np.where(m, a + q2, np.minimum(q1, a)), np.minimum(r1, r2), a, a + b
PARTES = [anel_solido([.40, .44, .55, .67, .80, .88, .95, 1.0, 1.05, 1.10, 1.15, 1.20, 1.25, 1.30, 1.35, 1.42, 1.48, 1.53, 1.57, 1.60, 1.618])]; FIM = {}
for l in "lr":
    S_, E_, H_ = eixo(l); q, d, a, tot = no_braco(PV, l); lado = PV[:, 0] * np.sign(S_[0]) > .16; FIM[l] = tot - .030; qs = np.linspace(-.075, tot + .03, 26)
    rs = np.array([np.percentile(d[lado & (np.abs(q - max(.05, min(x, tot - .04))) < .025)], 82) for x in qs]) + .005; rs = np.convolve(np.pad(rs, 3, "edge"), np.ones(7) / 7, "valid"); rs = np.maximum(rs, .052) * I(qs, [-.075, 0, .10], [.62, .90, 1.0])
    rs += .0045 * np.sin((qs - a) * 2 * math.pi / .050) * np.exp(-((qs - a) / .070) ** 2)      # dobras do pano no cotovelo
    dentro = (V(0, S_[1], S_[2] + .012) - S_) / abs(S_[0]); pt = [S_ + (dentro * -x if x < 0 else (E_ - S_) / a * x) if x < a else E_ + (H_ - E_) / (tot - a) * (x - a) for x in qs]; PARTES.append(tubo(pt, rs, 24))
VV, FF = [], []
for P, F in PARTES: FF += [tuple(i + len(VV) for i in f) for f in F]; VV += [tuple(p) for p in P]
me = bpy.data.meshes.new("vol"); me.from_pydata(VV, [], FF); o = bpy.data.objects.new("vol", me); bpy.context.scene.collection.objects.link(o)
md = o.modifiers.new("r", "REMESH"); md.mode = "VOXEL"; md.voxel_size = .0105; bpy.context.view_layer.update(); ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
P = np.array([v.co for v in ev.vertices]); F = [tuple(f.vertices) for f in ev.polygons]; AR = np.array([e.vertices[:] for e in ev.edges]); bpy.data.objects.remove(o, do_unlink=True)
def media(X, AR, it, k=.5):
    g = np.bincount(AR.ravel(), minlength=len(X)).reshape(-1, *[1] * (X.ndim - 1)) + 1e-9
    for _ in range(it): a = np.zeros_like(X); np.add.at(a, AR[:, 0], X[AR[:, 1]]); np.add.at(a, AR[:, 1], X[AR[:, 0]]); X = X + k * (a / g - X)
    return X
P = media(P, AR, 12)
def normal(P, F):
    N = np.zeros_like(P); Fq = np.array([f if len(f) == 4 else (*f, f[-1]) for f in F]); c = np.cross(P[Fq[:, 2]] - P[Fq[:, 0]], P[Fq[:, 3]] - P[Fq[:, 1]])
    for i in range(4): np.add.at(N, Fq[:, i], c)
    return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)
if (normal(P, F)[P[:, 2].argmax()] @ [0, 0, 1]) < 0: F = [f[::-1] for f in F]
# 2) o corpo não pode furar o pano: apaga o braço que ficou coberto e empurra o casaco onde o tronco encosta
co = bpy.data.objects["Corpo"]; PC = np.array([v.co for v in co.data.vertices]); some = np.zeros(len(PC), bool)
for l in "lr": q, d, a, tot = no_braco(PC, l); some |= (PC[:, 0] * np.sign(eixo(l)[0][0]) > .17) & (PC[:, 2] > 1.12) & (q > .02) & (q < tot - .055)
import bmesh
sob_pano = lambda Q: (Q[:, 2] > 1.06) & (Q[:, 2] < 1.52) & (np.abs(Q[:, 0]) < .26) & ((Q[:, 1] > .015) | (np.abs(Q[:, 0]) > .135))
some |= sob_pano(PC); cl = bpy.data.objects["colete"]
for o, m in ((co, some), (cl, sob_pano(np.array([v.co for v in cl.data.vertices])))):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[v for v in bm.verts if m[v.index]], context="VERTS"); bm.to_mesh(o.data); bm.free()
TR2 = bvh("Corpo", "colete"); N = normal(P, F); e = np.zeros(len(P))
for i in np.where((P[:, 2] > .90) & (np.abs(P[:, 0]) < .20))[0]:
    h = TR2.ray_cast(Vector(P[i] - N[i] * .05), Vector(N[i]), .075)
    if h[0]: e[i] = max(0, h[3] - .05 + .010)
P = P + N * np.maximum(e, media(e, AR, 6))[:, None]
# 3) abre a frente, o pescoço, a barra e os punhos com corte limpo (o vértice da beira vai para cima da linha do corte)
C = np.array([P[list(f)].mean(0) for f in F]); q_ = {l: no_braco(C, l) for l in "lr"}; braco = {l: (C[:, 0] * np.sign(eixo(l)[0][0]) > .24) & (C[:, 2] > 1.08) for l in "lr"}
pesc = lambda Q: np.hypot(Q[:, 0] / .114, (Q[:, 1] + .008) / .090)
fr = (C[:, 1] < CY(C[:, 2])) & (np.abs(C[:, 0]) < XO(C[:, 2])) & (C[:, 2] < 1.60); fica = ~(fr | ((C[:, 2] > 1.52) & (pesc(C) < 1)) | (C[:, 2] < .44))
for l in "lr": fica &= ~(braco[l] & (q_[l][0] > FIM[l]))
F = [f for f, k in zip(F, fica) if k]; uso = {}
for f in F:
    for a, b in zip(f, f[1:] + f[:1]): uso[(min(a, b), max(a, b))] = uso.get((min(a, b), max(a, b)), 0) + 1
bei = np.array(sorted({i for k, c in uso.items() if c == 1 for i in k}))
for i in bei:
    p = P[i]; l = "l" if p[0] * eixo("l")[0][0] > 0 else "r"; q, d, a, tot = no_braco(p[None], l)
    if abs(p[0]) > .24 and p[2] > 1.10: S_, E_, H_ = eixo(l); P[i] += (H_ - E_) / np.linalg.norm(H_ - E_) * (FIM[l] - q[0])
    elif p[2] < .46 and abs(p[2] - .44) < .012 and not (p[1] < CY(p[2]) and abs(abs(p[0]) - XO(p[2])) < .009): P[i, 2] = .44
    elif p[2] > 1.52 and pesc(p[None])[0] < 1.16 and not (p[1] < -.06 and abs(p[0]) < .1): f_ = 1 / pesc(p[None])[0]; P[i, :2] = [p[0] * f_, (p[1] + .008) * f_ - .008]
    elif p[1] < CY(p[2]): P[i, 0] = np.sign(p[0]) * XO(p[2])
ab_ = np.array([k for k, c in uso.items() if c == 1]); viz = {}
for a, b in ab_: viz.setdefault(a, []).append(b); viz.setdefault(b, []).append(a)
P[:, 2] = np.maximum(P[:, 2], .44)
for _ in range(10): P[bei] = np.array([P[i] * .5 + .25 * (P[viz[i][0]] + P[viz[i][1]]) if len(viz[i]) == 2 else P[i] for i in bei])      # tira o serrilhado que sobrou na beira
us = sorted({i for f in F for i in f}); nv = {a: b for b, a in enumerate(us)}; P = P[us]; F = [tuple(nv[i] for i in f) for f in F]; ab_ = np.array([[nv[a], nv[b]] for a, b in ab_]); AR = np.array([[nv[a], nv[b]] for a, b in uso])
# 4) pesos do corpo copiados do modelo antigo (vizinhos mais próximos) e espalhados; na saia quem manda é o tecido.py
from mathutils.kdtree import KDTree
def arvore(Q):
    k = KDTree(len(Q))
    for i, q in enumerate(Q): k.insert(q, i)
    k.balance(); return k
kd = arvore(PV); W = np.zeros((len(P), len(OS)))
for i, p in enumerate(P):
    for _, j, d in kd.find_n(p, 6): W[i] += WV[j] / (d + .004)
W /= W.sum(1, keepdims=True); W = media(W, AR, 10); BR = np.array([any(k in b for k in ("upperarm", "lowerarm", "hand")) for b in OS])
# 5) grade de partículas do tecido.py: um lençol só, de uma beira da frente até a outra, passando pelas costas
NC, ZL = 21, np.linspace(1.42, .44, 15); GR_ = np.array([[casca(z, t) for t in np.linspace(A0(z), math.pi - A0(z), NC)] for z in ZL]); kd = arvore(P); TOR = ["pelvis", "spine_01", "spine_02", "spine_03", "clavicle_l", "clavicle_r"]
WG_ = np.array([W[kd.find(p)[1]] for p in GR_.reshape(-1, 3)])[:, [OS.index(b) for b in TOR]]; WG_ /= WG_.sum(1, keepdims=True) + 1e-9; k = np.repeat(I(ZL, [1.0, 1.12], [1, 0]), NC)[:, None]; WG_ = WG_ * (1 - k) + k * np.eye(6)[0]
arm["grade_casaco"] = GR_.ravel().tolist(); arm["grade_pesos"] = WG_.ravel().tolist(); arm["grade_dim"] = [NC, len(ZL)]; arm["grade_ossos"] = ",".join(TOR)
t = np.arctan2((P[:, 1] - CY(P[:, 2])) / RY(P[:, 2]), P[:, 0] / RX(P[:, 2])); t = np.where(t < -math.pi / 2, t + 2 * math.pi, t); a0 = A0(P[:, 2]); U = np.clip((t - a0) / (math.pi - 2 * a0), 0, 1) * (NC - 1); VQ = np.clip((ZL[0] - P[:, 2]) / (ZL[0] - ZL[-1]), 0, 1) * (len(ZL) - 1)
PANO = I(P[:, 2], [1.30, 1.41], [1, 0]) * (1 - np.clip(media(W[:, BR].sum(1), AR, 4) * 1.4, 0, 1)); PANO[np.abs(P[:, 0]) > .30] *= (P[np.abs(P[:, 0]) > .30, 2] < 1.05)
# 6) espessura: por dentro o forro; na beira o próprio pano
N = normal(P, F); n = len(P); LB = [f for f in F if not ((np.abs(P[list(f), 0]) > .26) & (P[list(f), 2] > 1.05)).all()]
ori = {(a, b) for f in F for a, b in zip(f, f[1:] + f[:1])}; VV = np.vstack([P, P - N * .012]); FF = F + [tuple(i + n for i in f[::-1]) for f in LB]; mt = [0] * len(F) + [2 if P[f[0], 2] > .90 and min(U[f[0]], NC - 1 - U[f[0]]) < I(P[f[0], 2], [.90, 1.05], [0, 5.2]) else 1 for f in LB]      # a parte de dentro da beira da frente (a "vista") é do próprio pano, não do forro
for a, b in ab_:
    if (a, b) in ori: a, b = b, a
    FF.append((a, b, b + n, a + n)); mt.append(0)
DAD = [np.hstack([W, U[:, None], VQ[:, None], PANO[:, None]])] * 2; CN = BVHTree.FromPolygons([tuple(p) for p in P], F)
# 7) lapela e gola são o mesmo pano dobrado: grudam no ponto do casaco que está embaixo e se mexem junto com ele
def fora(x, z, e):
    y = [q for q in (frente(CN, x, z), frente(CN, x * 1.15, z), frente(CN, np.sign(x) * (XO(z) + .012), z)) if q is not None]; return (min(y) if y else YF(z)) - e
def junta(partes, dados):
    global VV, FF, mt, DAD
    for Q, G, m in partes: FF += [tuple(i + len(VV) for i in f) for f in G]; mt += [m] * len(G); DAD = DAD + [dados(Q)]; VV = np.vstack([VV, Q])
dado = lambda Q: np.array([DAD[0][kd.find(p)[1]] for p in Q])
for s, l in ((1, "l"), (-1, "r")):
    Z = np.linspace(1.585, 1.10, 17); lar = I(Z, [1.10, 1.22, 1.36, 1.44, 1.52, 1.585], [.004, .030, .060, .092, .076, .050]); G = []
    for z, w in zip(Z, lar):
        x0 = XO(z) - .004; G.append([V(s * (x0 + w * u), fora(s * (x0 + w * u), z, .009 + .009 * math.sin(math.pi * min(1, u * 1.1))), z - .030 * u * (z > 1.3)) for u in np.linspace(0, 1, 6)])
    G = np.array(G); G[:, :, 1] = np.apply_along_axis(lambda c: np.convolve(np.pad(c, 1, "edge"), [.25, .5, .25], "valid"), 0, G[:, :, 1])
    junta(placa(G if s < 0 else G[:, ::-1], .010, 2), dado); junta([(*tubo(G[1:-3, 4] + V(0, -.006, 0), [.0036, .0042, .0030], 5), 3)], dado)
frio = lambda t: abs(math.degrees(t))
g = anel(lambda t: I(frio(t), [0, 70, 138], [1.535, 1.530, 1.500]), lambda t: I(frio(t), [0, 60, 105, 138], [1.655, 1.665, 1.640, 1.575]), (.120, .096), (.142, .124), -.008, -138, 138, 31)
def dado_gola(Q):
    D = dado(Q); k = I(Q[:, 2], [1.55, 1.62], [0, 1])[:, None]; A = np.zeros_like(D); A[:, OS.index("spine_03")] = .7; A[:, OS.index("neck_01")] = .3; return D * (1 - k) + A * k
junta(placa(g, .014, 2, 1, 2), dado_gola)
for o in VELHO: bpy.data.objects.remove(o, do_unlink=True)
me = bpy.data.meshes.new("sobretudo"); me.from_pydata([tuple(p) for p in VV], [], FF); me.update(); o = bpy.data.objects.new("sobretudo", me); bpy.context.scene.collection.objects.link(o)
for m in (sob, forro, gola, mat("costura", (.01, .02, .025))): me.materials.append(m)
me.polygons.foreach_set("material_index", mt); me.polygons.foreach_set("use_smooth", [True] * len(FF)); D = np.vstack(DAD); assert len(D) == len(VV)
for j, b in enumerate(OS):
    g_ = o.vertex_groups.new(name=b)
    for i in np.where(D[:, j] > 2e-3)[0]: g_.add([int(i)], float(D[i, j]), "REPLACE")
for j, b in ((-3, "pano_u"), (-2, "pano_v"), (-1, "pano_w")): me.attributes.new(b, "FLOAT", "POINT").data.foreach_set("value", D[:, j].astype(np.float32))
o.parent = arm; o.modifiers.new("Arm", "ARMATURE").object = arm
# camisa no lugar do colete azul, e o cinto só na calça, por baixo do casaco
bpy.data.objects["colete"].data.materials[0] = cam; TR2 = bvh("Corpo", "colete")
cin = [[V(x, (frente(TR2, x, z) or -.13) - .006, z) for x in np.linspace(.13, -.13, 13)] for z in (1.062, 1.040, 1.018)]
peca("cinto", placa(np.array(cin), .008), [cou], {"pelvis": .8, "spine_01": .2}); peca("fivela", [bola((0, frente(TR2, 0, 1.04) - .012, 1.040), (.020, .008, .017), 8, 5)], [lat], {"pelvis": .8, "spine_01": .2})
print("casaco: %d vértices em 1 malha" % len(VV))
# ---------------------------------------------------------------- arma e soco inglês: a mesma peça de aço azulado, cobre e brasa
for o in list(bpy.data.objects):
    if any(o.name.startswith(p) for p in ("pistola", "pist_luz", "soqueira", "faixa_luz")): bpy.data.objects.remove(o, do_unlink=True)
M = np.array(arm.data.bones["pist"].matrix_local)[:3]; d = un([-.16, .97, .09]); c = un(V(-1, 0, 0) - d * (V(-1, 0, 0) @ d)); w = np.cross(d, c); K = .92      # d = para onde atira, c = cima, w = lado (no osso da arma)
def g(s, u, x=0.): return M[:, :3] @ (V(-.060, .040, -.010) + K * (d * s + c * u + w * x)) + M[:, 3]
def torno(perfil, ns=14, ach=1.0, subida=lambda s: 0.):
    """gira um perfil [(s, raio)] em volta do cano; ach < 1 deixa mais fino de lado"""
    P = [g(s, subida(s) + r * math.cos(f), r * ach * math.sin(f)) for s, r in perfil for f in np.arange(ns) * 2 * math.pi / ns]; m = len(perfil)
    return np.array(P), [(j * ns + i, (j + 1) * ns + i, (j + 1) * ns + (i + 1) % ns, j * ns + (i + 1) % ns) for j in range(m - 1) for i in range(ns)] + [tuple(range(ns)), tuple((m - 1) * ns + i for i in range(ns))[::-1]]
def caixa(a, b, l0, l1, u0, u1):
    """barra de seção quadrada entre dois pontos (s, u): largura (lado) e altura (ao longo de s) em cada ponta"""
    P = [g(p[0] + q * u_, p[1], e * l) for p, l, u_ in ((a, l0, u0), (b, l1, u1)) for q, e in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; return np.array(P), [(0, 1, 2, 3), (7, 6, 5, 4)] + [(i, i + 4, (i + 1) % 4 + 4, (i + 1) % 4) for i in range(4)]
sb = lambda s: I(s, [-.13, -.06, .09], [.016, .006, 0])
corpo = torno([(-.135, .004), (-.122, .014), (-.095, .027), (-.055, .037), (-.010, .040), (.040, .036), (.075, .027), (.092, .016)], 16, .66, sb)
cano = torno([(.085, .013), (.260, .011)], 10); anel_ = torno([(.112, .017), (.116, .026), (.128, .026), (.131, .021), (.140, .021), (.143, .028), (.158, .028), (.161, .021), (.170, .021), (.173, .025), (.184, .023), (.188, .015)], 14)
mola = tubo([g(.196 + .056 * k / 48, .0165 * math.cos(k * math.pi / 6), .0165 * math.sin(k * math.pi / 6)) for k in range(49)], [.0042 * K], 6); boca_ = torno([(.250, .012), (.253, .019), (.264, .019), (.266, .010)], 12)
respiro = [caixa((s, .030), (s - .010, .054), .0165, .0140, .0040, .0040) for s in (-.052, -.034, -.016, .002, .020)]; brasa_ = torno([(-.070, .004), (-.060, .0155), (.030, .0155), (.040, .004)], 8, .9, lambda s: .035)
cabo = caixa((-.022, -.026), (-.052, -.128), .016, .019, .020, .024); placa_ = caixa((-.030, -.050), (-.047, -.112), .0215, .0225, .012, .014); base = caixa((-.050, -.122), (-.054, -.137), .021, .021, .029, .027)
guarda = tubo([g(.012, -.030), g(.018, -.058), g(.002, -.074), g(-.030, -.070)], [.0042 * K], 6); gat = tubo([g(-.004, -.034), g(.002, -.050), g(-.002, -.060)], [.0050 * K, .0036 * K], 6)
peca("pistola", [(*corpo, 0), (*cano, 2), (*anel_, 1), (*mola, 2), (*boca_, 1), (*cabo, 0), (*placa_, 3), (*base, 1), (*guarda, 0), (*gat, 1)] + [(*x, 0) for x in respiro], [aco, cob, esc, cou], {"pist": 1.0})
peca("pist_luz", [brasa_, torno([(.262, .007), (.269, .007)], 8)], [bras], {"pist": 1.0})
# soco inglês: um anel de cobre por dedo, placa de aço por cima e uma linha acesa; preso na primeira falange, então acompanha a mão
for l in "lr":
    b_ = lambda f, k: np.array(arm.data.bones["%s_0%d_%s" % (f, k, l)].head_local); FD = ("index", "middle", "ring", "pinky"); lat_ = un(b_("pinky", 1) - b_("index", 1)); PT, fora_ = [], None
    for f in FD:
        x = un(b_(f, 2) - b_(f, 1)); nd = un(np.cross(x, lat_)); nd *= -np.sign(nd @ (un(b_(f, 3) - b_(f, 2)) - x)) if fora_ is None else np.sign(nd @ fora_); fora_ = nd if fora_ is None else fora_; PT.append((f, b_(f, 1) * .50 + b_(f, 2) * .50, x, nd, np.cross(nd, x)))
    dedo = lambda p: {"%s_01_%s" % (min(PT, key=lambda q: np.linalg.norm(q[1] - p))[0], l): 1.0}; partes = []; luz = []
    for f, p, x, nd, y in PT:
        partes.append((*tubo([p + (nd * math.cos(a) + y * math.sin(a)) * .0165 for a in np.linspace(0, 2 * math.pi, 15)], [.0050], 7), 1))
        cunha = np.array([p + nd * h + y * i * a + x * j * b for h, a, b in ((.014, .0125, .0150), (.0265, .0120, .0140), (.0325, .0075, .0080)) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); partes.append((cunha, [(3, 2, 1, 0), (8, 9, 10, 11)] + [(k + i, k + (i + 1) % 4, k + 4 + (i + 1) % 4, k + 4 + i) for k in (0, 4) for i in range(4)], 0))
        luz.append(tubo([p + nd * .0315 - y * .0085, p + nd * .0345, p + nd * .0315 + y * .0085], [.0030, .0042, .0030], 6))
    ponta = lambda h, e: [PT[0][1] + PT[0][3] * h - lat_ * e] + [p + nd * h for _, p, _, nd, _ in PT] + [PT[-1][1] + PT[-1][3] * h + lat_ * e]
    partes += [(*tubo(ponta(.0185, .012), [.0070, .0085, .0070], 8), 0), (*tubo(ponta(-.0185, .006), [.0065], 8), 1)]
    peca("soqueira" + l, partes, [aco, cob], dedo); peca("faixa_luz" + l, luz, [bras], dedo)
for o in bpy.data.objects:
    if o.type == "MESH" and o.parent == arm: o.hide_render = False
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(sai), compress=True); print("MODELO OK")
