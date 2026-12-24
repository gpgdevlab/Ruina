"""YSOLDE, a cavaleira das runas. Ficam a armadura azul gravada, o filete de ouro, as runas acesas e a crista.
Muda: a cabeça lisa com orelhas vira um elmo com viseira em proa e fenda de runa; penacho comprido, com física, saindo da crista;
cota de armas rasgada em quatro panos com runas bordadas; e manoplas maiores, com a runa nas costas da mão.
uso: python ysolde.py <ysolde.blend> <saida.blend>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from irmas import *
import irmas
from gigantes import lisa, fita
ent, sai = sys.argv[1:3]; ESC = 1.36; abre(ent, "ysolde"); D["Body"].name = "Corpo"; irmas.CR = CR = V(0, -.078, 1.700); CRN = (V(0, -.070, 1.720), .150); PE, S1, S2, ES = "pelvis", "spine_01", "spine_02", "spine_03"
def ilhas(nome):
    o = D[nome]; P = pts(o); nm, W = matriz_pesos(o); dono = np.array(nm)[W.argmax(1)]; g = list(range(len(P)))
    def raiz(i):
        while g[i] != i: g[i] = g[g[i]]; i = g[i]
        return i
    for e in o.data.edges: g[raiz(e.vertices[0])] = raiz(e.vertices[1])
    return P, dono, np.array([raiz(i) for i in range(len(P))])
P, dono, r = ilhas("Armor"); fora = np.zeros(len(P), bool)
for k in np.unique(r):
    m = r == k
    if dono[np.where(m)[0][0]] == "head" and (m.sum() > 5000 or P[m][:, 2].max() < 1.80): fora |= m      # cabeça lisa com orelha; a crista de ouro fica
apaga("Armor", fora); P = pts("Corpo"); nm, W = matriz_pesos(D["Corpo"]); apaga("Corpo", (np.array(nm)[W.argmax(1)] == "head") & (P[:, 2] > 1.590)); C.corpo = bvh("Corpo", "Armor"); C.tr = so_tronco("Corpo", "Armor"); BA = bvh("Armor")
for l in "lr": M.cfg.setdefault("escala", {})["hand_" + l] = ESC
aco = mat("aco_n", (.030, .040, .105)); acl = mat("aco_c", (.095, .130, .300)); our = mat("ouro_n", (.80, .56, .20)); run = mat("runa_n", (.62, .34, 1.), 5.); esc = mat("escuro", (.03, .02, .06)); plu = mat("penacho", (.40, .16, .66)); plp = mat("penacho_p", (.78, .56, .98)); cot = mat("cota", (.20, .09, .34)); fob = mat("forro", (.06, .03, .11))
# ---------------------------------------------------------------- elmo: casco inteiriço, viseira em proa, fenda acesa, respiros e rebites
ZE = [1.540, 1.560, 1.600, 1.650, 1.700, 1.750, 1.790, 1.822, 1.846, 1.858]; RX = [.090, .084, .091, .102, .107, .106, .096, .075, .044, .006]; RY = [.106, .100, .110, .124, .131, .130, .118, .093, .054, .008]
def elmo(g_, z, e=0., proa=0.): k = math.exp(-((g_ + 90) / 26) ** 2) * proa; p = elipse(g_, z, I(z, ZE, RX) + e, I(z, ZE, RY) + e, -.078); return p + V(0, -k, 0)
GR = np.linspace(-180, 180, 41); peca("casco", fora_de([[elmo(g_, z) for g_ in GR] for z in (1.858, 1.846, 1.822, 1.790, 1.750, 1.700, 1.650, 1.600, 1.560, 1.540)], CR, .006), aco, "head", True)
GV = np.linspace(-170, -10, 27); cai = lambda g_: .018 * (abs(g_ + 90) / 80) ** 1.5      # a viseira sobe para os lados
def faixa(z0, z1, e, p0, p1, n=6): return fora_de([[elmo(g_, z + cai(g_), e + .006 * math.sin(math.pi * k), p0 + (p1 - p0) * k) for g_ in GV] for k, z in zip(np.linspace(0, 1, n), np.linspace(z0, z1, n))], CR, .008)
peca("viseira_c", faixa(1.772, 1.716, .010, .006, .056), aco, "head", True); peca("viseira_b", faixa(1.694, 1.572, .012, .066, .006, 8), acl, "head", True)
peca("fundo_f", faixa(1.722, 1.688, .001, .034, .040, 3), esc, "head"); peca("fenda", faixa(1.7120, 1.6980, .006, .042, .046, 3), run, "head")
for z, p, r_ in ((1.772, .006, .0052), (1.716, .056, .0060), (1.694, .066, .0060), (1.572, .006, .0054)): peca("filete%d" % (z * 1000), tubo([elmo(g_, z + cai(g_), .015, p) for g_ in GV], [r_], 6), our, "head", True)
peca("quilha", tubo([elmo(-90, z, .020, p) for z, p in ((1.690, .066), (1.650, .050), (1.610, .026), (1.574, .008))], [.0065, .0075, .0065, .0050], 6), our, "head", True)
RES = []
for s in (1, -1):
    for i, g_ in enumerate((16, 26, 36, 46)): RES.append(tubo([elmo(-90 + s * g_, z + cai(g_) * .3, .019, (.054 if z > 1.64 else .030)) for z in (1.664 - .004 * i, 1.622 + .004 * i)], [.0042], 5))
peca("respiros", RES, esc, "head"); peca("pivo", [torno(elmo(-90 + s * 80, 1.716, .012), elmo(-90 + s * 80, 1.716, 1) - CR, [(-.004, .026), (.006, .024), (.012, .012), (.014, .002)], 12) for s in (1, -1)], our, "head", True)
peca("barra_e", tubo([elmo(g_, 1.546, .004) for g_ in GR], [.0080], 6), our, "head", True)
# ---------------------------------------------------------------- penacho: crina violeta que nasce atrás da crista e cai pelas costas
H = []; rg = np.random.default_rng(9)
for i in range(34):
    q = (i % 17) / 16; lado = (-1 if i < 17 else 1) * .010 + rg.uniform(-.006, .006); g_ = I(q, [0, 1], [-60, 88]); y = I(q, [0, .5, 1], [-.120, .010, .075]); z = I(q, [0, .35, .7, 1], [1.838, 1.872, 1.850, 1.780]); p = V(lado, y, z); L = .34 + .30 * q + rg.uniform(-.05, .05)
    H.append((cubica(p - Z_ * .014, p + V(lado * 1.2, .050 + .02 * (1 - q), .072 * (1 - .5 * q)), p + V(lado * 3.0, .150 + .10 * (1 - q), -L * .40), p + V(lado * 2.6, .120 + .10 * (1 - q), -L), 14), [.012, .0195, .0215, .0190, .0125, .002], 6, .7, None))
fios("penacho", H, plu, linhas=7, prende=(1, .46, .14, .045, .020, .012, .009), bola_=CRN, vento=.75, peso=1.05, ponta=(plp, .74))
# ---------------------------------------------------------------- cota de armas: quatro panos com barra de ouro e runas bordadas que acendem
GL = ("101101111101101", "010111010010010", "100110101110100", "111001010100111", "101010010010010", "110101110100100")
def rasga(us, n, f0, f1, sem):
    g = np.random.default_rng(sem); f = 1 - .02 * np.abs(np.sin(us * 3.1))
    for c_, w, k in zip(np.linspace(us[0] + .2, us[-1] - .2, n) + g.uniform(-.15, .15, n), g.uniform(.12, .34, n), g.uniform(f0, f1, n)): f = f - k * np.clip(1 - np.abs(us - c_) / w, 0, 1) ** .8
    return f
coxas = lambda p: (lambda k, x: {PE: 1 - k, "thigh_l": k * x, "thigh_r": k * (1 - x)})(.40 * float(suave(.95, .55, p[2])), float(suave(-.10, .10, p[0])))
for i, (nome, g0, larg, comp, NL, NC, abre_) in enumerate((("cota_f", -90, 25, .60, 10, 5, .060), ("cota_t", 90, 40, .74, 12, 7, .110), ("cota_r", 176, 32, .56, 10, 5, .080), ("cota_l", 4, 32, .56, 10, 5, .080))):
    r0 = .012 if i < 2 else 0; G = [[elipse(g0 + larg * x, 1.040 - comp * q, .222 + r0 + abre_ * q, .176 + r0 + abre_ * 1.2 * q, -.020) for x in np.linspace(-1, 1, NC)] for q in np.linspace(0, 1, NL)]; pano(nome, G, PE, coxas, [1, .62, .20, .05, .012] + [0] * (NL - 5), folga=.050 + r0, vento=.85, bate=("tronco", "pernas"), peso=1.35, dobra=.10, dentro=.25, macio=nome == "cota_f"); us = np.linspace(0, NC - 1, (NC - 1) * 16 + 1); f = rasga(us, 6, .03, .15, 21 + i)
    def cor(u, q, f=f, us=us, NC=NC, NL=NL, comp=comp, larg=larg, i=i):
        a, t_ = u / (NC - 1), q / (NL - 1); d = min(a, 1 - a) * larg * .0075 * 2
        if d < .016: return 1
        x = (a - .5) * larg * .0075 * 2 / .016 + 1.5; y = (t_ * comp - .13) / .018; k = int(y // 7)
        if 0 <= x < 3 and 0 <= y % 7 < 5 and 0 <= k < 3 and GL[(k + 2 * i) % 6][int(y % 7) * 3 + int(x)] == "1": return 2
        return 0
    veste(nome, nome, np.tile(us, (72, 1)), np.linspace(0, 1, 72)[:, None] * f * (NL - 1), .012, [cot, our, run, fob], 0, 3, 0, pinta_=cor)
CI = {PE: .8, S1: .2}; peca("cinto", fora_de(lisa(cinta(1.020, 1.062, .020), 3, True), V(0, -.03, 1.04), .012), our, CI, True); p, l_, c_, o = base_local(-90, 1.042, .040); peca("fivela", [(*torno(p, o, [(-.012, .040), (.000, .044), (.010, .034)], 6, c_), 0), (*torno(p + o * .010, o, [(0, .024), (.008, .020), (.012, .002)], 6, c_), 1)], [our, run], CI)
# ---------------------------------------------------------------- manoplas: chapa com a runa nas costas da mão, nós de ouro e punho largo
for l in "lr":
    hd, la_ = "hand_" + l, "lowerarm_" + l; fr, la, pa = eixos_mao(l); c = h(hd) + (h("middle_01_" + l) - h(hd)) * .56 - pa * .024
    peca("chapa" + l, [(*caixa(c, (la, fr, pa), (.038, .040, .010), .2), 0), (*tubo([c - pa * .011 + fr * y for y in (-.030, .030)], [.0046], 5), 1), (*tubo([c - pa * .011 + fr * y + la * x for x, y in ((-.020, .026), (0, -.002), (.020, .026))], [.0046], 5), 1)], [acl, run], hd)
    peca("nos" + l, [bola(h(f + "_01_" + l) - pa * .008 + fr * .004, (.0135, .0135, .0120), 8, 6) for f in ("index", "middle", "ring", "pinky")], our, hd, True)
    a, b = h(la_), t(la_); d = un(b - a); L = np.linalg.norm(b - a); peca("punho" + l, [(*torno(a + d * L * .80, d, [(-.050, .046), (-.010, .050), (.030, .062), (.046, .070), (.046, .058)], 16), 0), (*torno(a + d * L * .80, d, [(.038, .069), (.050, .073), (.054, .069)], 16), 1)], [acl, our], la_, True)
M.cfg.update({"raios": {"quadril": (.180, .172), "barriga": (.155, .155), "peito": (.180, .140), "thigh_": (.122, .100), "calf_": (.100, .088), "foot_": (.080, .070), "upperarm_": (.090, .080), "lowerarm_": (.080, .074)}, "vento": {"idle": [0, .9, .1], "victory": [0, 1.7, .4], "intro": [0, 1.6, .4]}}); salva(sai)
