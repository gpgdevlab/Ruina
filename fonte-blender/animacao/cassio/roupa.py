"""Rosto, cabelo, barba, calça, sapato e gravata do CÁSSIO, por cima do modelo que já tem o sobretudo simulado (saída do tecido.py).
A calça antiga eram duas malhas por perna (coxa colada no corpo e canela solta), com degrau no joelho e barra serrilhada. Agora é um volume só, da cintura à barra.
uso: python roupa.py <cassio_casaco.blend> <saida.blend>, depois ../remodelagem/pano.py <saida> <poses> <final> "" <pasta> soma"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "remodelagem"))
from base import *
ent, sai = sys.argv[1:3]; arm = abre(ent, "cassio"); m_ = lambda n: bpy.data.materials["cassio_" + n]
C = pts("Corpo"); nm, W = matriz_pesos(D["Corpo"]); dono = np.array(nm)[W.argmax(1)]; PERNA = np.array([d[:5] in ("thigh", "calf_") for d in dono]); QUADRIL = PERNA | np.isin(dono, ["pelvis", "spine_01"])
def fatia(z, m, e=.012):
    """caixa do corpo naquela altura: centro e meias medidas"""
    q = C[m & (np.abs(C[:, 2] - z) < e)]; a, b = q.min(0), q.max(0); return (a + b) / 2, (b - a) / 2
def anel(c, rx, ry, z, n=36, k=2.3):
    f = np.arange(n) * 2 * math.pi / n; s, o = np.sin(f), np.cos(f); r = (np.abs(s) ** k + np.abs(o) ** k) ** (-1 / k); return np.stack([c[0] + s * r * rx, c[1] - o * r * ry, np.full(n, z)], 1)
def loft(An):
    n = len(An[0]); P = np.vstack(An); m = len(An); return P, [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(m - 1) for i in range(n)] + [tuple(range(n))[::-1], tuple((m - 1) * n + i for i in range(n))]
def macio(X, it=3):
    X = np.array(X, float)
    for _ in range(it): X[1:-1] = X[1:-1] * .5 + (X[:-2] + X[2:]) * .25
    return X
# ---------------------------------------------------------------- calça: quadril e duas pernas fundidos em um volume, corte reto do joelho para baixo
partes = []; Z = np.linspace(1.066, .905, 9); An = [fatia(z, QUADRIL & (np.abs(C[:, 0]) < .19)) for z in Z]; partes.append(loft([anel(c, r[0] + .005, r[1] + .005, z) for (c, r), z in zip(An, Z)][::-1])); EIXO = {}
for l, s in (("l", 1), ("r", -1)):
    lado = PERNA & (C[:, 0] * s > .012); Z = np.linspace(.955, .082, 26); An = [fatia(max(z, .12), lado) for z in Z]
    cs = np.array([c for c, _ in An]); rs = np.array([r[:2] for _, r in An]); hem = (h("foot_" + l) * .55 + t("calf_" + l) * .45) * [1, 1, 0] + V(0, -.012, 0); w = suave(.50, .16, Z)[:, None]
    cs[:, :2] = cs[:, :2] * (1 - w) + (hem[:2]) * w; folga = I(Z, [.08, .40, .55, .95], [.010, .012, .011, .008]); corte = np.stack([I(Z, [.08, .30, .52, .70], [.062, .060, .060, .0]), I(Z, [.08, .30, .52, .70], [.080, .072, .066, .0])], 1)
    rs = macio(np.maximum(rs + folga[:, None], corte)); cs = macio(cs); partes.append(loft([anel(c, r[0], r[1], z) for c, r, z in zip(cs, rs, Z)][::-1])); EIXO[l] = (Z[::-1], cs[::-1])
VV, FF = [], []
for P, F in partes: n = len(VV); VV += [tuple(p) for p in P]; FF += [tuple(i + n for i in f) for f in F]
me = bpy.data.meshes.new("tmp"); me.from_pydata(VV, [], FF); me.update(); o = D.new("tmp", me); bpy.context.scene.collection.objects.link(o); r = o.modifiers.new("r", "REMESH"); r.mode = "VOXEL"; r.voxel_size = .0075
bpy.context.view_layer.update(); ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; P = np.array([v.co for v in ev.vertices]); F = [tuple(p.vertices) for p in ev.polygons]; D.remove(o, do_unlink=True)
E = np.array(sorted({(min(a, b), max(a, b)) for f in F for a, b in zip(f, f[1:] + f[:1])})); gr = np.bincount(E.ravel(), minlength=len(P))[:, None]
def media(X, it, k=.5, m=1.):
    for _ in range(it): a = np.zeros_like(X); np.add.at(a, E[:, 0], X[E[:, 1]]); np.add.at(a, E[:, 1], X[E[:, 0]]); X = X + k * (a / gr - X) * m
    return X
meio = ((P[:, 2] > .100) & (P[:, 2] < 1.050))[:, None]; P = media(P, 10, .5, meio)      # a barra e a cintura ficam com o corte reto
for l, s in (("l", 1), ("r", -1)):      # vinco passado na frente e atrás, joelho marcado e a quebra do pano em cima do sapato
    Z, cs = EIXO[l]; q = (P[:, 0] * s > .0) & (P[:, 2] < .90); c = np.stack([I(P[:, 2], Z, cs[:, k]) for k in (0, 1)], 1); d = P[:, :2] - c; a = np.abs(np.arctan2(d[:, 0], -d[:, 1])); u = d / (np.linalg.norm(d, axis=1, keepdims=True) + 1e-9); z = P[:, 2]
    e = .0060 * np.exp(-(a / .16) ** 2) * suave(.86, .74, z) + .0035 * np.exp(-((a - math.pi) / .16) ** 2) * suave(.86, .74, z); fr = np.exp(-(a / 1.1) ** 2)
    e += fr * (-.0060 * np.exp(-((z - .150) / .014) ** 2) + .0045 * np.exp(-((z - .122) / .013) ** 2)) + np.exp(-((a - math.pi) / .8) ** 2) * (-.006 * np.exp(-((z - .492) / .012) ** 2) + .004 * np.exp(-((z - .520) / .014) ** 2) - .005 * np.exp(-((z - .548) / .011) ** 2))
    P[q, :2] += (u * e[:, None])[q]
usa = [b for b in ("pelvis", "spine_01", "thigh_l", "thigh_r", "calf_l", "calf_r") if b in nm]; f_ = pele_de("Corpo", n=10); X = np.zeros((len(P), len(usa)))
for i, p in enumerate(P):
    for b, w in f_(p).items():
        b = {"foot": "calf_", "ball_": "calf_"}.get(b[:4] if b[:4] == "foot" else b[:5], b[:-1]) + b[-1] if b[:4] in ("foot", "ball") else b
        if b in usa and not (b[-2:] == "_l" and p[0] < -.02) and not (b[-2:] == "_r" and p[0] > .02): X[i, usa.index(b)] += w
X = media(X / np.maximum(X.sum(1, keepdims=True), 1e-6), 14); X /= X.sum(1, keepdims=True)
tira("calca", "sapato", "cinto", "fivela"); cal = peca("calca", (P, F), [m_("calca")], {}, liso=True)
for j, b in enumerate(usa):
    g = cal.vertex_groups.new(name=b)
    for i in np.where(X[:, j] > 1e-3)[0]: g.add([int(i)], float(X[i, j]), "REPLACE")
apaga("Corpo", (C[:, 2] < 1.02) & (QUADRIL | np.array([d[:4] in ("foot", "ball") for d in dono]))); apaga("colete", pts("colete")[:, 2] < 1.030)      # o corpo escondido sai: nada para furar o pano; a camisa vai por dentro da calça
B = bvh("calca"); fr_ = lambda x, z: (lambda q: q[0].y if q[0] else -.12)(B.ray_cast(Vector((x, -1, z)), Vector((0, 1, 0))))
cin = [[elipse(g_, z, 1, 1) for g_ in np.linspace(-180, 180, 41)] for z in (1.062, 1.042, 1.022)]
def volta(g_, z):
    f = math.radians(g_); d = V(math.cos(f), math.sin(f), 0); c = V(0, -.03, min(z, 1.052)); q = B.ray_cast(Vector(c + d * .3), Vector(-d)); return (np.array(q[0]) if q[0] else c + d * .13) * [1, 1, 0] + V(0, 0, z) + d * .005
CI = {"pelvis": .8, "spine_01": .2}; peca("cinto", fora_de([[volta(g_, z) for g_ in np.linspace(-180, 180, 41)] for z in (1.062, 1.042, 1.022)], (0, -.03, 1.04), .007), [m_("couro")], CI)
peca("fivela", [bola((0, fr_(0, 1.042) - .012, 1.042), (.021, .008, .018), 8, 5)], [m_("latao")], CI)
# ---------------------------------------------------------------- sapato social: gáspea lisa, biqueira, sola com salto (o antigo mostrava os dedos do pé)
for l, s in (("l", 1), ("r", -1)):
    a, b, c = h("foot_" + l), h("ball_" + l), t("ball_" + l); y = np.array([.082, .070, .035, -.005, -.045, -.085, -.125, -.160, -.195, -.222, -.240]); cx = I(-y, [-.09, .14, .23], [a[0], b[0], c[0] + s * .002])
    la = np.array([.018, .034, .040, .040, .041, .045, .050, .050, .043, .030, .012]); al = np.array([.060, .098, .112, .114, .104, .084, .066, .056, .049, .041, .026]); f = np.linspace(-90, 270, 25)[:-1]
    def corte(i, g=0., z0=-.004, z1=None):
        z1 = al[i] if z1 is None else z1; zm, rz = (z0 + z1) / 2, (z1 - z0) / 2; k = 2.6; S_, O_ = np.sin(np.radians(f)), np.cos(np.radians(f)); r = (np.abs(S_) ** k + np.abs(O_) ** k) ** (-1 / k); q = np.stack([cx[i] + O_ * r * (la[i] + g) * np.where(S_ > 0, 1 - .22 * S_, 1), np.full(len(f), y[i]), zm + S_ * r * rz], 1); return q
    G = [corte(i) for i in range(len(y))]; bico = [G[i] + (G[i] - G[i].mean(0)) * .05 for i in range(7, len(y))]; so = [corte(i, .0045, -.0185, .0015 if i < 4 or i > 5 else .004) for i in range(len(y))]
    for i, q in enumerate(so):
        if 4 <= i <= 5: q[:, 2] = np.maximum(q[:, 2], -.008)      # vão entre o salto e a planta
    pe = lambda p, l=l: {"foot_" + l: 1 - (w := float(suave(-.105, -.150, p[1]))), "ball_" + l: w}
    X_ = [loft(G), loft(bico), (*loft(so), 1)]; X_ = [(q[0], [f_[::-1] for f_ in q[1]] if s < 0 else q[1], *q[2:]) for q in X_]; peca("sapato" + l, X_, [m_("sapato"), m_("escuro")], pe, liso=True)
# pescoço: a cabeça e o corpo não se tocavam e aparecia uma falha preta serrilhada em cima da gola
pc = [anel((0, y), rx, ry, z, 28, 2.) for z, y, rx, ry in ((1.500, -.018, .058, .052), (1.560, -.018, .058, .052), (1.600, -.021, .056, .050), (1.640, -.030, .050, .046), (1.675, -.036, .044, .040))]      # por dentro da gola (raio .070 x .064)
peca("pescoco", loft(pc), [m_("pele")], lambda p: {"neck_01": 1 - (w := float(suave(1.575, 1.655, p[2]))), "head": w}, liso=True)
C2 = pts("Corpo"); apaga("Corpo", (C2[:, 2] > 1.548) & (np.abs(C2[:, 0]) < .12))      # a borda do pescoço antigo aparecia em triângulos por dentro da gola
# gravata: agora é um pano pesado que encosta na camisa e volta para ela. A antiga era um fio solto: no golpe ia parar longe do peito e virava um risco vermelho no ar
tira("gravata"); T_ = bvh("camisa_frente", "colete", "Corpo"); fT = lambda x, z: (lambda q: q[0].y if q[0] else -.10)(T_.ray_cast(Vector((x, -1, z)), Vector((0, 1, 0))))
zs = np.linspace(1.548, 1.175, 9); lg = I(zs, [1.175, 1.215, 1.40, 1.548], [.016, .029, .022, .013]); yg = macio([fT(0, z) - I(z, [1.48, 1.525], [.021, .016]) for z in zs], 2)
G = [[V(x * l, y, z - (.022 * (1 - abs(x)) if k == 8 else 0)) for x in (-1, 0, 1)] for k, (z, l, y) in enumerate(zip(zs, lg, yg))]
pano("gravata", G, "spine_03", lambda p: {"spine_03": 1.}, [1, .9, .45, .22, .13, .09, .07, .06, .05], folga=.004, vento=.55, bate=(), peso=2.2, dobra=.30, dentro=1.)
u_ = np.linspace(0, 2, 7); veste("gravata", "gravata", np.tile(u_, (22, 1)), np.tile(np.linspace(0, 8, 22)[:, None], (1, 7)), .008, [m_("gravata")])
# ---------------------------------------------------------------- rosto pela referência: maxilar com quina embaixo da orelha, queixo comprido e quadrado, nariz reto e pontudo
P = pts("cabeca"); P0 = P.copy(); FORCA = .5; g2 = lambda v, c, l: np.exp(-((v - c) / l) ** 2); x_, y_, z_ = P.T; lx = np.sign(x_); ax = np.abs(x_)
q = suave(1.672, 1.622, z_) * suave(-.070, -.135, y_); P[:, 2] -= .013 * q; P[:, 1] -= .002 * q; P[:, 0] += lx * .010 * q * suave(.006, .030, ax)      # queixo
k = g2(z_, 1.664, .024) * g2(y_, -.052, .042) * suave(.020, .050, ax); P[:, 0] += lx * .014 * k; P[:, 2] -= .006 * k      # quina do maxilar
k = g2(z_, 1.698, .016) * g2(y_, -.110, .035) * suave(.030, .055, ax); P[:, 0] -= lx * .003 * k      # bochecha funda acima do maxilar
k = g2(z_, 1.728, .012) * g2(y_, -.105, .045) * suave(.035, .060, ax); P[:, 0] += lx * .003 * k      # maçã do rosto
zj = I(P[:, 1], [-.185, -.050, -.020], [1.597, 1.650, 1.640]); b = (P[:, 2] < zj) & (P[:, 1] < -.020); P[b, 2] = zj[b] + (P[b, 2] - zj[b]) * .22      # embaixo do maxilar é plano, não redondo
yn = I(P[:, 2], [1.700, 1.709, 1.745, 1.768], [-.202, -.207, -.191, -.180]); w = suave(.021, .006, np.abs(P[:, 0])) * suave(1.695, 1.704, P[:, 2]) * suave(1.775, 1.757, P[:, 2]) * (P[:, 1] < -.150); P[:, 1] += (np.minimum(yn, P[:, 1]) - P[:, 1]) * w      # nariz: linha reta da testa à ponta
P = P0 + (P - P0) * FORCA      # 1 = traço da referência inteiro: em 3D vira caricatura
D["cabeca"].data.vertices.foreach_set("co", P.astype(np.float32).ravel()); D["cabeca"].data.update()
alisa("cabeca", lambda P: np.exp(-((np.abs(P[:, 0]) - .084) ** 2 + (P[:, 1] + .058) ** 2 + (P[:, 2] - 1.734) ** 2) / .015 ** 2), 160); alisa("cabeca", lambda P: (P[:, 2] < 1.700) & (np.abs(P[:, 0]) > .020), 5)      # caroço na frente da orelha e passada final
# ---------------------------------------------------------------- topete: as mesmas mechas aprovadas, fixas na cabeça (cabelo curto com gel não balança)
tira("topete"); rg = np.random.default_rng(4); H = []
for fila, (y0, dz, alto, comp, r, cai) in enumerate(((-.150, .0, .112, .150, .031, .40), (-.098, .030, .078, .118, .029, .30), (-.046, .034, .040, .078, .025, -.10))):
    for i in range(6):
        x = -.060 + .0245 * i; j = rg.uniform(-.006, .006); lad = 1 - 1.5 * abs(x - .010) / .1; a = V(x, y0 + abs(x) * (.46 if fila == 0 else .30), I(abs(x), [0, .018, .042, .07], [1.829, 1.838, 1.852, 1.848] if fila == 0 else [1.838, 1.835, 1.828, 1.820]) + dz)
        c1 = a + V(.004, -.040 if fila == 0 else -.010, alto * (.75 + .35 * lad)); c2 = a + V(.016, comp * .45, alto * (.95 + .35 * lad) + j); f = a + V(.018 + j, comp + j, alto * cai)
        H.append(tubo(cubica(a, c1, c2, f, 10), [r * .7, r, r * 1.08, r * .9, r * .40], 8, .9))
peca("topete", H, m_("cabelo"), "head", liso=True)
# base do cabelo: uma touca só, com a linha da testa, da costeleta e da nuca desenhada (a antiga seguia os triângulos da cabeça: borda serrilhada e pele aparecendo atrás do topete)
tira("cabelo"); BC = bvh("cabeca"); CC = V(0, -.070, 1.775); cabel = m_("cabelo")
LC = ([0, 16, 34, 48, 60, 69, 75, 79, 88, 93, 102, 134, 143, 160, 180], [35, 38, 42, 42, 36, 22, 2, -26, -30, -10, 3, 3, -28, -40, -43])      # bico no meio da testa, entradas dos lados
def cr(az, el, e): a, q = math.radians(az), math.radians(el); d = V(math.sin(a) * math.cos(q), -math.cos(a) * math.cos(q), math.sin(q)); x = BC.ray_cast(Vector(CC + d * .3), Vector(-d)); return (np.array(x[0]) if x[0] else CC + d * .095) + d * e
def sulco(az, el): return .0017 * math.cos(math.radians(el - .16 * abs(az)) * 26) * I(abs(az), [58, 72, 150, 172], [0, 1, 1, 0]) * I(el, [20, 42], [1, 0])      # riscos do pente nas laterais, de frente para trás, no próprio volume
G = []
for u in np.linspace(.02, 1, 46):
    ln = []
    for az in np.arange(-180, 181, 4): el = 90 - (90 - I(abs(az), *LC)) * u; ln.append(cr(az, el, I(u, [0, .80, .94, 1], [.015, .013, .009, .001]) + sulco(az, el) * I(u, [.85, .97], [1, 0])))
    G.append(ln)
peca("cabelo", fora_de(G, CC, .006), cabel, "head", liso=True)
for n in ("orelha-1", "orelha1"): D[n].data.polygons.foreach_set("use_smooth", [True] * len(D[n].data.polygons)); D[n].data.update()
# sobrancelha: ficava 1 cm para fora do rosto e aparecia solta de perfil. Olhos: o branco furava a íris; agora cada camada é colada um pouco mais para fora que a de baixo
tira("olho", "iris", "cilio", "sobrancelha"); R = Rosto("cabeca", eixo_y=-.070, z_olho=1.7465, tapa=.012); am = lambda u: math.sin(math.pi * min(1, max(0, u)) ** .8) ** .7
# olhar da referência: pálpebra pesada, olho estreito, íris clara e sobrancelha grossa em V, encostada no olho
R.remendo("olho_", 13, 47, lambda u: .0092 * am(u) + .0025 * u, lambda u: -.0100 * am(u) + .002 * u, .0004, m_("olho"))
R.remendo("iris_", 21, 35, lambda u: .0089, lambda u: -.0092 * math.sin(math.pi * (.18 + .64 * u)) ** .5, .0016, m_("iris"), 7)
R.remendo("cilio_", 11, 52, lambda u: .0132 * am(.14 + .75 * u) + .0035 * u, lambda u: .0076 * am(.14 + .75 * u) + .003 * u, .0030, m_("escuro"))
R.remendo("sobrancelha_", 4, 53, lambda u: I(u, [0, .15, .68, .86, 1], [.0275, .0300, .0385, .0365, .0285]), lambda u: I(u, [0, .15, .68, .86, 1], [.0150, .0170, .0255, .0260, .0235]), .0035, m_("sobrancelha"), 15)
o = D["cabeca"]
# barba por fazer: era pintada triângulo a triângulo e o contorno saía em degraus. Agora é uma camada fina colada na pele, de orelha a orelha, com a linha do maxilar reta
nomes = [m.name for m in o.data.materials]; ib, ip = nomes.index("cassio_barba"), nomes.index("cassio_pele"); mi = np.array([p.material_index for p in o.data.polygons]); mi[mi == ib] = ip; o.data.polygons.foreach_set("material_index", mi); o.data.update()
R0 = Rosto("cabeca", eixo_y=-.070, z_olho=0.); cima = lambda g: I(abs(g), [0, 12, 24, 40, 60, 85, 100, 108], [1.656, 1.657, 1.668, 1.681, 1.692, 1.706, 1.718, 1.727]); baixo = lambda g: I(abs(g), [0, 18, 78, 94, 101, 108], [1.6100, 1.6115, 1.6470, 1.6570, 1.6780, 1.7180])
def cola(g, z, e):      # se o raio passa por baixo do queixo, sobe até achar pele
    while True:
        try: return R0.cola(g, z, e)
        except ValueError: z += .0015
G = np.array([[cola(g, cima(g) + (baixo(g) - cima(g)) * v, .0020) for g in np.linspace(-108, 108, 73)] for v in np.linspace(0, 1, 14)]); peca("barba", placa(G, .003)[:1], m_("barba"), "head", True)      # só a face de fora: a borda com espessura virava um risco escuro na bochecha
# boca pequena e torta, com o canto do lado da câmera subindo
tira("boca"); zb = lambda g: 1.6695 + I(g, [-24, -12, 0, 17], [.0050, .0006, -.0004, .0006]); peca("boca", [tubo([R0.cola(g, zb(g), .0014) for g in np.linspace(-24, 17, 11)], [.0014, .0030, .0036, .0032, .0012], 6)], m_("boca"), "head", True)
salva(sai)
