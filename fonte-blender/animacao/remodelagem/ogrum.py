"""OGRUM, o ferreiro de basalto. Fica o corpo antigo, de rocha rachada com magma por baixo, que já era bom.
Muda: colunas de basalto hexagonais nascem nos ombros (a lava esfria assim de verdade); a bigorna virou bigorna, com chifre,
cintura e face quente, presa no punho por corrente, e é ela que acerta; o quadril ganha um saiote das mesmas colunas, sem cinto nem pano. O rosto é o antigo, com o olho em fenda fina de brasa.
uso: python ogrum.py <ogrum.blend> <saida.blend>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from irmas import *
import irmas
from gigantes import lisa, fita, no, fenda_olho
ent, sai = sys.argv[1:3]; abre(ent, "ogrum"); D["Body"].name = "Corpo"; tira(*[o.name for o in D if o.type == "MESH" and o.name != "Corpo"])
D["Corpo"].data.polygons.foreach_set("use_smooth", [True] * len(D["Corpo"].data.polygons)); irmas.CR = CR = V(0, -.045, 1.800); rg = np.random.default_rng(31)
C.corpo = bvh("Corpo"); C.R = R = Rosto("Corpo", eixo_y=-.045, z_olho=1.787, tapa=.010)
for m in list(bpy.data.materials): m.name = m.name if m.name == "ogrum_pedra" else "antigo_" + m.name      # a rocha antiga fica; couro e ferro novos sem a textura velha
for l in "lr": M.cfg.setdefault("escala", {})["hand_" + l] = 1.02
bas = mat("basalto", (.060, .058, .085)); cin = mat("cinza", (.34, .32, .31)); mag = mat("magma", (1., .36, .05), 2.4); coe = mat("couro_e", (.13, .07, .04)); fer = mat("ferro", (.28, .30, .36)); lat = mat("latao", (.62, .40, .16)); olh = mat("olho", (1., .84, .42), 4.); col = mat("coluna", (.12, .115, .15)); esc = mat("escuro", (.02, .015, .02))
for m in (fer, lat): b_ = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"); b_.inputs["Metallic"].default_value = .8; b_.inputs["Roughness"].default_value = .42
PE, S1, S2, ES = "pelvis", "spine_01", "spine_02", "spine_03"; PT = pele_de("Corpo", mistura=({ES: 1.}, .35)); BA = pele_de("Corpo", mistura=({S1: .5, PE: .5}, .4)); CI = {PE: .70, S1: .30}
def busto():
    """tronco largo do Ogrum, sem os braços"""
    o = D["Corpo"]; nm, W = matriz_pesos(o); d = np.array(nm)[W.argmax(1)]; ok = np.array([b[:5] in ("spine", "pelvi", "thigh", "clavi", "neck_") for b in d]) & (np.abs(pts(o)[:, 0]) < .30); return BVHTree.FromPolygons([v.co[:] for v in o.data.vertices], [tuple(f.vertices) for f in o.data.polygons if ok[list(f.vertices)].all()])
C.tr = BT = busto()
def tr(g_, z, e, cy=-.055):
    """ponto na superfície do tronco. -90 = frente, 90 = costas, 180 = lado da câmera"""
    f = math.radians(g_); d = V(math.cos(f), math.sin(f), 0); c = V(0, cy, z); q = BT.ray_cast(Vector(c + d * .42), Vector(-d)); p = np.array(q[0]) if q[0] else c + d * .18; return p + d * e
# ---------------------------------------------------------------- rosto: é o do corpo antigo, com a boca acesa. O olho é uma fenda fina em brasa, que vira para o lado porque o jogo mostra ele quase de perfil
fenda_olho((olh, esc), .000, (5, 46), .0115, .008)
# ---------------------------------------------------------------- colunas de basalto: feixe de prismas de seis lados no ombro, cinza no topo e brasa nos quebrados
def coluna(c, f, r, alto, tipo, ref):
    """prisma de seis lados: parede de basalto, tampa de cinza ou de brasa"""
    q = torno(c, f, [(-.075, r), (alto - .006, r), (alto, r * .90)], 6, ref); return [(q[0], q[1], 0), (*torno(c, f, [(alto - .004, r * .80), (alto + .004, r * .74)], 6, ref), tipo)]
for l, s, n_ in (("r", -1, 9), ("l", 1, 7)):
    u = "upperarm_" + l; o_ = h(u); f = un(V(s * .52, .16, .84)); a_ = un(np.cross(f, Y_)); b_ = np.cross(f, a_); P = []; c0 = o_ + f * .070 + V(s * .010, .012, 0)
    LUG = [(0, 0), (1, 0), (-1, 0), (.5, .87), (-.5, .87), (.5, -.87), (-.5, -.87), (1.5, .87), (-1.5, -.87)][:n_]; AL = [.092, .058, .070, .046, .104, .030, .066, .022, .040]
    for i, (x, y) in enumerate(LUG): r = .0385; P += coluna(c0 + (a_ * x + b_ * y) * r * 1.76 - f * .012 * (x * x + y * y), f, r * .97, AL[i] * (1. if l == "r" else .72), 2 if i in (3, 5) else 1, a_)
    peca("colunas_" + l, P, [col, cin, mag], {"clavicle_" + l: .45, u: .55})
P = []
for g_, z, k in ((62, 1.545, 1.), (90, 1.575, 1.25), (118, 1.545, 1.05), (76, 1.470, .8), (104, 1.470, .75)): p = tr(g_, z, -.030); f = un(V(math.cos(math.radians(g_)) * .55, .80, .62)); P += coluna(p, f, .036, .072 * k, 2 if k == .8 else 1, X_)
peca("colunas_c", P, [col, cin, mag], {ES: 1.})
# ---------------------------------------------------------------- bigorna de verdade: base, cintura, face com borda quente, chifre e calcanhar. Presa no punho direito
hd, la = h("hand_r"), h("lowerarm_r"); d = un(hd - la); up = un(Z_ - d * d[2]); w_ = np.cross(d, up); c0 = hd + d * .112; osso_arma(c0 + d * .100, "hand_r")
def quadro(c, a, b):
    """anel de quatro lados com curva suave na cintura: lista de (posição em d, meia altura, meia largura)"""
    P, F = [], []
    for s, x, y in c:
        P += [c0 + d * s + up * x * i + w_ * y * j for i, j in ((1, .80), (.86, 1), (-.86, 1), (-1, .80), (-1, -.80), (-.86, -1), (.86, -1), (1, -.80))]
    n = len(c); F = [(8 * k + i, 8 * k + (i + 1) % 8, 8 * k + 8 + (i + 1) % 8, 8 * k + 8 + i) for k in range(n - 1) for i in range(8)] + [tuple(range(8))[::-1], tuple(8 * (n - 1) + i for i in range(8))]; P = np.array(P); q = np.array([P[i] for i in F[0]]); fora = np.cross(q[1] - q[0], q[2] - q[0]) @ (q.mean(0) - c0 - d * ((q.mean(0) - c0) @ d)); return P, F if fora > 0 else [x[::-1] for x in F]
corpo_b = quadro([(-.098, .088, .070), (-.092, .100, .080), (-.066, .100, .080), (-.054, .086, .070), (-.030, .064, .056), (.004, .064, .056), (.028, .084, .062), (.040, .104, .068), (.082, .106, .070), (.090, .100, .064)], 0, 0)
chifre = torno(c0 + d * .060 + up * .098, un(up + d * .10), [(-.010, .050), (.022, .046), (.052, .034), (.080, .019), (.098, .005)], 10, d); calc = caixa(c0 + d * .066 - up * .118, (up, w_, d), (.034, .050, .022), .2)
peca("bigorna", [(*corpo_b, 0), (*chifre, 0), (*calc, 0), (*caixa(c0 + d * .091, (up, w_, d), (.088, .052, .005), .2), 1)], [fer, mag], "arma")
peca("bigorna_r", [bola(c0 - d * .079 + up * x + w_ * y, (.010, .010, .010), 7, 5) for x in (-.080, .080) for y in (-.082, .082)] + [caixa(c0 + d * .062 + w_ * s * .071, (up, d, w_), (.046, .012, .004), .3) for s in (1, -1)], lat, "arma", True)
def elos(P, passo=.034, r=.0066, larg=.0155):
    """elos de verdade ao longo de uma curva, um de lado e um de frente. Devolve (V, F, u de cada vértice)"""
    P = np.asarray(P, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; at = lambda x: V(*[I(x, s, P[:, k]) for k in range(3)]); VV, FF, uu = [], [], []
    for i, x in enumerate(np.arange(passo * .6, s[-1] - passo * .3, passo)):
        c = at(x); e = un(at(min(x + .01, s[-1])) - at(max(x - .01, 0))); a = un(np.cross(e, X_ if abs(e[0]) < .8 else Y_)); n_ = a if i % 2 else np.cross(e, a); Q, F = tubo([c + e * math.cos(g) * passo * .74 + n_ * math.sin(g) * larg for g in np.linspace(0, 2 * math.pi, 11)], [r], 5); m = len(VV); VV += list(Q); FF += [tuple(k + m for k in f) for f in F]; uu += [x / s[-1]] * len(Q)
    return np.array(VV), FF, uu
GI = [c0 + d * (-.026 + .026 * k / 12) + (up * math.cos(a) * .080 + w_ * math.sin(a) * .073) for k, a in enumerate(np.linspace(0, 4 * math.pi, 25))]; VE, FE, _ = elos(GI, .036, .0070, .0150); peca("corrente_b", (VE, FE), lat, "arma", True)
# ---------------------------------------------------------------- braçadeiras de ferro com rebite, e a corrente arrebentada que balança
for l, s in (("l", 1), ("r", -1)):
    a_ = "lowerarm_" + l; p0, p1 = h(a_), t(a_); e = un(p1 - p0); G, cc = membro(C.corpo, a_, .50, .90, -180, 180, .014, 23, 5, perfil=[1.5, 1.1, 1., 1.1, 1.5]); peca("bracadeira_" + l, fora_de(lisa(G, 2, True), cc, .012), fer, a_, True)
    for i, (x0, x1) in enumerate(((.47, .55), (.85, .93))): G, cc = membro(C.corpo, a_, x0, x1, -180, 180, .024, 23, 3); peca("aro%d%s" % (i, l), fora_de(lisa(G, 2, True), cc, .010), lat, a_, True)
    RB = []
    for g_ in range(-160, 180, 40): G, cc = membro(C.corpo, a_, .70, .70, g_, g_, .026, 1, 1); RB.append(bola(G[0][0], (.010, .010, .010), 7, 5))
    peca("rebite_" + l, RB, lat, a_, True); q0 = p0 + (p1 - p0) * .72 + V(0, .010, -.062); L = .30 if l == "l" else .17; cu = [q0, q0 - Z_ * L * .33 + V(s * .004, .004, 0), q0 - Z_ * L * .66, q0 - Z_ * L]; VC, FC, uc = elos(cu, .036, .0072, .0165)
    fios("elo_" + l, [dict(p=cu, V=VC, F=FC, u=uc)], fer, osso=a_, linhas=6, prende=(1, .004, 0, 0, 0, 0), vento=.22, peso=2.8, cai=9.8, dobra=.02, bate=("tronco", "pernas"), folga=.020)
# ---------------------------------------------------------------- quadril: colunas de basalto que nascem da pedra e descem abrindo, iguais às do ombro; sem cinto e sem pano
coxas = lambda p: (lambda k, x: {PE: 1 - k, "thigh_l": k * x, "thigh_r": k * (1 - x)})(.62 * float(suave(1.10, .80, p[2])), float(suave(-.08, .08, p[0])))
def pendente(c, f, r, alto, tipo, ref):
    """coluna de ponta-cabeça: em cima some na pedra com a quebra à mostra, embaixo tem um anel claro e a tampa"""
    return [(*torno(c, f, [(-.030, r * .80), (-.012, r), (alto - .030, r)], 6, ref), 0), (*torno(c, f, [(-.036, r * .58), (-.029, r * .78)], 6, ref), 1), (*torno(c, f, [(alto - .032, r * 1.04), (alto - .008, r * 1.04), (alto, r * .86)], 6, ref), tipo)]
P, W_ = [], []; rq = np.random.default_rng(8); COMP = (1., .52, .82, .38, .94, .62, .72)      # comprimentos bem diferentes: iguais, viram uma saia plissada no sprite
for fila, (z0, e, dg, a0, k_) in enumerate(((1.045, .006, 24, -180, 1.12), (1.105, .026, 24, -168, .74), (1.150, .018, 40, -160, .34))):
    for i, g_ in enumerate(np.arange(a0, a0 + 359, dg)):
        gr = math.radians(g_); o = V(math.cos(gr), math.sin(gr), 0); la_ = abs(math.cos(gr)) ** 1.3; z = z0 + rq.uniform(-.014, .014) + .020 * la_; r = .0440 * rq.uniform(.88, 1.10); alto = (.110 + .150 * la_) * COMP[(i * 3 + fila) % 7] * k_ + .035
        Q = pendente(tr(g_, z, e), un(-Z_ + o * (.24 + .12 * fila)), r, alto, 2 if (i * 5 + fila * 2) % 6 == 0 else 1, o); P += Q; W_ += [coxas] * len(Q)
peca("saiote", P, [col, cin, mag], W_)
G = lisa([[tr(g_, z, .010 + .030 * q) for g_ in np.linspace(-180, 180, 45)] for q, z in zip(np.linspace(0, 1, 5), np.linspace(1.120, .960, 5))], 3, True); peca("vao", fora_de(G, V(0, -.055, 1.04), .006), mag, coxas, True)      # a lava que aparece nos vãos entre as colunas
# ---------------------------------------------------------------- pernas: joelheira e canela de ferro, presas por tiras de couro
for l in "lr":
    ca, th = "calf_" + l, "thigh_" + l; placa_membro("joelho" + l, ca, -.10, .11, -60, 60, .016, [fer, lat], esp=.014, perfil=[.6, 1.4, 2.0, 2.0, 1.3, .6], solto={ca: .55, th: .45}); placa_membro("canela" + l, ca, .24, .78, -50, 50, .016, [fer, lat], esp=.011, perfil=[1.2, 1., 1., 1., 1., 1.3])
    for i, x in enumerate((.32, .66)): anel_perna("cinta%d%s" % (i, l), ca, x, x + .055, .012, coe)
M.cfg.update({"vento": {"idle": [0, .9, .1], "victory": [0, 1.4, .4], "intro": [0, 1.4, .4]}}); salva(sai)
