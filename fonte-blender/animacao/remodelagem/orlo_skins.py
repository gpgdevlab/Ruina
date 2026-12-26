"""As skins do ORLO com modelo próprio. Corpo, ossos e tamanho são os do orlo.py, que é lido em trechos (cada "# ------" dele é um): o golpe acerta igual.
chaleira = o que ele seria se tivesse nascido em Karvan: ferro, cobre, serpentina e fogo dentro. queda = quebrou e foi remontado com cacos dos outros.
uso: python orlo_skins.py <chaleira|queda> <kobar.blend> <saida.blend>"""
import sys, re, os
A = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, A)
SK, _e, _s = sys.argv[1:4]; sys.argv = ["orlo.py", _e, _s]
TRECHO = re.split(r"(?m)^(?=# -{20,})", open(A + "/orlo.py").read().replace("sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))", "pass"))
CORPO, POTE, MANTO, CALCA, PANO, REDE = range(6)
def troca(k, *pares):
    for a, b in pares: assert a in TRECHO[k], (k, a); TRECHO[k] = TRECHO[k].replace(a, b)
def corta(k, de, ate=None):
    t = TRECHO[k]; i = t.index(de); j = t.index(ate, i) if ate else len(t); TRECHO[k] = t[:i] + t[j:]
def roda(k): exec(compile(TRECHO[k], "orlo[%d]" % k, "exec"), globals())
CORES = dict(ferro=(.20, .21, .27), ferro_e=(.09, .09, .13), cobre=(.80, .42, .20), cobre_e=(.42, .20, .12), couro=(.42, .24, .16), couro_e=(.22, .12, .10), lona=(.36, .33, .30), lona_e=(.20, .18, .18),
             cinza=(.56, .50, .52), cinza_e=(.32, .27, .32), faixa=(.86, .80, .70), azul=(.24, .40, .56), trapo=(.56, .20, .20), trapo_e=(.32, .11, .14), saco=(.50, .40, .30), saco_e=(.30, .23, .20))
usa = dict(chaleira="bar=ferro bae=ferro_e cre=cobre pre=ferro_e esm=cobre pan=couro pae=couro_e cal=lona cae=lona_e cor=couro", queda="bar=cinza bae=cinza_e cre=faixa pre=cinza_e esm=azul pan=trapo pae=trapo_e cal=saco cae=saco_e cor=corda")[SK]
def veste_cores():
    for x in usa.split(): v, n = x.split("="); globals()[v] = mat(n, CORES.get(n, (.70, .56, .38)))
troca(CORPO, ("def cor_corpo(c, d):", "barro_ = bar; veste_cores()\ndef cor_corpo(c, d):"))
if SK == "chaleira":
    troca(CORPO, (".175 + .030 * math.sin(3.2 * math.atan2(c[1] - x0[1], c[0] - x0[0]) + 1.0)", ".120"))
    roda(CORPO)
    # ------------------------------------------------------------ a cabeça: chaleira baixa e larga, vigia redonda no lugar do olho, grade de fornalha na boca
    EY = -.058; AZ = -13; PF = np.array([(1.560, .100), (1.580, .165), (1.615, .204), (1.665, .222), (1.715, .218), (1.762, .196), (1.798, .164), (1.822, .134), (1.830, .120)]); raio = lambda z: float(np.interp(z, PF[:, 0], PF[:, 1]))
    def sup(a, z, e=0.): f = math.radians(a + AZ); r = raio(z) + e; return V(math.sin(f) * r, EY - math.cos(f) * r, z)
    AA = np.linspace(-180, 180, 61); ZZ = np.unique(np.concatenate([np.linspace(1.560, 1.830, 24), PF[:, 0]])); G = np.array([[sup(a, z) for a in AA] for z in ZZ]); m_, n_ = G.shape[:2]; FA = [[], [], []]
    for j in range(m_ - 1):
        z = (ZZ[j] + ZZ[j + 1]) / 2
        for i in range(n_ - 1): FA[2 if 1.768 < z < 1.796 else 1 if z < 1.60 else 0].append((j * n_ + i, j * n_ + i + 1, (j + 1) * n_ + i + 1, (j + 1) * n_ + i))
    fundo = np.array([[V(math.sin(math.radians(a)) * r, EY - math.cos(math.radians(a)) * r, z) for a in AA] for z, r in ((1.830, .120), (1.800, .108), (1.798, .001))]); nd = [(j * n_ + i, j * n_ + i + 1, (j + 1) * n_ + i + 1, (j + 1) * n_ + i) for j in range(2) for i in range(n_ - 1)]
    peca("pote", [(G.reshape(-1, 3), f, k) for k, f in enumerate(FA)] + [(fundo.reshape(-1, 3), nd[:n_ - 1], 3), (fundo.reshape(-1, 3), nd[n_ - 1:], 4)], [bar, bae, cre, esc, luz], "head", True)
    exec(TRECHO[POTE][TRECHO[POTE].index("def argola(a, z"):TRECHO[POTE].index("for s, n in ((-1")], globals())
    peca("rebites", [(*bola(sup(a, z, .002), (.0105,) * 3, 7, 5), 0) for z, da, a0 in ((1.782, 24, 0), (1.622, 30, 15)) for a in np.arange(-180 + a0, 180, da) if z > 1.7 or abs(a) > 24], [cre], "head", True)
    for s, n in ((-1, "r"), (1, "l")):
        a, z = s * 32, 1.702; peca("aro_" + n, tubo(argola(a, z, 15.2, .054, .006), [.0135], 7), bae, "head", True); peca("orbita_" + n, tampo(a, z, 14., .050, .006), esc, "head"); peca("olho_" + n, tampo(a - s * 1., z, 9.6, .035, .012), luz, "head")
        peca("grade_" + n, tubo([sup(a - s, z + k, .020) for k in (-.044, 0, .044)], [.0065], 5), bae, "head")
    peca("boca", [(*tampo(a, 1.628, 1.5, .017, .006), 0) for a in (-15, -9, -3, 3, 9, 15)], luz, "head"); peca("boca_a", tubo([sup(20 * math.cos(f), 1.628 + .028 * math.sin(f), .006) for f in np.linspace(0, 2 * math.pi, 24)], [.0075], 6), cre, "head", True)
    # bico: sai da nuca e sobe, cortado em chanfro. A alça passa por cima da tampa, da testa à nuca, com o meio forrado de couro
    c0 = sup(-158, 1.665, -.020); fo = un(sup(-158, 1.665) - V(0, EY, 1.665)); peca("bico", [(*tubo(cubica(c0, c0 + fo * .110 + V(0, 0, -.005), c0 + fo * .080 + V(0, 0, .120), c0 + fo * .180 + V(0, 0, .165), 13), [.052, .044, .032, .026, .024], 9), 0), (*tubo([c0 + fo * .166 + V(0, 0, .150), c0 + fo * .186 + V(0, 0, .170)], [.032, .031], 9), 1)], [bar, cre], "head", True)
    q0, q1 = sup(4, 1.790, .0), sup(178, 1.790, .0); arco = cubica(q0, q0 + V(-.02, -.090, .300), q1 + V(.02, .090, .300), q1, 21); peca("alca", [(*tubo(arco, [.0125], 7), 0), (*tubo(arco[7:14], [.021, .024, .024, .021], 8), 1)] + [(*bola(q, (.024,) * 3, 8, 6), 0) for q in (q0, q1)], [cre, cor], "head", True)
    zt = 1.832; ct = V(0, EY + .110, zt); osso_arma(ct, "head", "tampa"); lid = V(0, EY, zt); P, F_ = torno(lid, (0, 0, 1), [(.0, .128), (.010, .132), (.026, .118), (.042, .080), (.050, .030)], 32); peca("tampa", [(P, [f for f in F_ if (P[list(f)].mean(0)[2] - zt < .010) == bool(k)], k) for k in (0, 1)] + [(*tubo([lid + V(0, 0, .046), lid + V(0, 0, .062)], [.014, .012], 8), 1), (*bola(lid + V(0, 0, .078), (.026, .026, .021), 10, 7), 1)], [bar, cre], "tampa", True)
    osso_arma(sup(0, 1.76, .03), "head", "testa"); M.cfg["tampa"] = dict(c=ct.tolist(), abre=.55)
    # ------------------------------------------------------------ ombreiras de chapa rebitada, serpentina de cobre na barriga, pistão no antebraço
    t = TRECHO[MANTO]; a = t.index("for fila, (n, u0, u1)"); b = t.index("for i, z in enumerate(np.arange(1.095"); c = t.index('for l in "lr"', b)
    TRECHO[MANTO] = t[:a] + '''for fila, (n, u0, u1) in enumerate(((8, .02, .46), (10, .36, .80), (12, .70, 1.08))):      # chapas iguais, uma em cima da outra, com rebite nos cantos
    for i in range(n):
        f = 2 * math.pi * (i + .5 * (fila % 2)) / n; w = math.pi / n * .97; al = .022 - .006 * fila; ps = [(a, u) for u in np.linspace(u0, u1, 3) for a in (-w, 0, w)]; X = np.array([manto(f + a, u) for a, u in ps]); X = X + np.array([un(x - CO) * (al + .012 * (u - u0) / (u1 - u0)) for x, (a, u) in zip(X, ps)])
        T_ += fora_de(X.reshape(3, 3, 3), CO, .012, [0, 1][(i + fila) % 4 == 0], 3, 3); T_ += [(*bola(X[k] * .88 + X[4] * .12 + un(X[k] - CO) * .008, (.009,) * 3, 6, 5), 2 if (i + fila) % 4 else 0) for k in (6, 8)]
peca("cacos", T_, [bar, cre, cre, bae], PM)
for i in range(7): z0 = 1.090 + .036 * i; peca("rolo%d" % i, tubo([tronco(a, z0 + .018 * (a + 180) / 360 * 2 * .98, .004) for a in np.linspace(-180, 180, 41)], [.0125], 7), cre, PT, True)      # a serpentina sobe em volta dele
''' + t[c:]
    troca(MANTO, ("5.0 + 1.1 * math.sin(2 * math.pi * 3 * (sum(v % nn_ for v in f) / len(f)) / nn_)", "6.1")); roda(MANTO)
    for l in "lr":      # o pistão ao lado do antebraço, do cotovelo ao punho
        g_, c_ = membro(BC, "lowerarm_" + l, .14, .86, 60, 100, .052, 3, 5); p_ = g_[:, 1]; peca("pistao" + l, [(*tubo(p_[:3], [.019], 8), 0), (*tubo(p_[2:], [.0095], 7), 1), (*bola(p_[2], (.022,) * 3, 8, 6), 1)], [bar, cre], "lowerarm_" + l, True)
    troca(CALCA, ('anel_perna("barra" + l, "calf_" + l, .24, .34, .018, cor)', 'anel_perna("barra" + l, "calf_" + l, .24, .36, .020, cre)')); roda(CALCA)
    # avental de ferreiro virado para trás: duas abas de couro grosso, retas, com barra de cobre
    troca(PANO, ("((0, 3.3, .78), (8.7, 12, .78), (2.4, 6.3, 1.), (5.7, 9.6, .94))", "((0, 4.4, .80), (7.6, 12, .80), (3.6, 8.4, .97))"), ("(1 - .20 * np.abs(x * 2 - 1))", "np.ones(9)"), ("2 if .60 < q / 7 / L_ < .68 else 1 if .72 < q / 7 / L_ < .80 or q / 7 / L_ < .10 else 0", "2 if q / 7 / L_ > .90 else 1 if q / 7 / L_ < .10 or .80 < q / 7 / L_ < .84 else 0")); roda(PANO)
    # nas costas, a caldeirinha com o manômetro no lugar da rede de potes
    corta(REDE, "def potinho", 'peca("alcas"'); k = V(0, .165, 1.255); TRECHO[REDE] = '''P1, F1 = torno(k, (0, 0, 1), [(-.115, .030), (-.105, .062), (-.060, .078), (.060, .078), (.105, .062), (.115, .030)], 18); PP = [(P1, F1, 0)] + [(*tubo([k + V(.080 * math.cos(f), .080 * math.sin(f), z) for f in np.linspace(0, 2 * math.pi, 19)], [.010], 6), 1) for z in (-.062, 0, .062)]
g0 = k + V(-.052, .062, .020); PP += [(*bola(g0, (.034, .034, .034), 12, 8), 1), (*bola(g0 + V(-.010, .012, .0), (.028,) * 3, 10, 7), 2)] + [(*tubo(cubica(k + V(s * .03, 0, .11), k + V(s * .05, -.01, .17), k + V(s * .09, -.05, .17), k + V(s * .10, -.10, .15), 9), [.012], 7), 1) for s in (-1, 1)]
peca("potes", PP, [bar, cre, luz], "spine_02", True)
''' + TRECHO[REDE]
else:
    roda(CORPO)
    # o braço de perto veio de outro pote: barro vermelho com esmalte verde
    verde = mat("esmalte", (.10, .34, .36)); me = D["Corpo"].data; me.materials.append(barro_); me.materials.append(verde); W_ = matriz_pesos(D["Corpo"]); dono = np.array(W_[0])[W_[1].argmax(1)]
    for p in me.polygons:
        o = dono[p.vertices[0]]
        if o.endswith("_r") and o.split("_")[0] in ("upperarm", "lowerarm"): p.material_index = len(me.materials) - 2
        elif o.endswith("_r") and o.split("_")[0] in ("hand", "index", "middle", "ring", "pinky", "thumb"): p.material_index = len(me.materials) - 1
    # ------------------------------------------------------------ a cabeça: o mesmo pote, em cacos de cores diferentes grampeados. Falta um pedaço em cima, e a luz aparece por ali
    t = TRECHO[POTE]; a = t.index("G = np.array([[sup(a, z) for a in AA]"); b = t.index("def argola(a, z")
    TRECHO[POTE] = t[:a] + '''AA = np.linspace(-180, 180, 109); ZZ = np.linspace(1.560, 1.888, 52); G = np.array([[sup(a, z) for a in AA] for z in ZZ]); m_, n_ = G.shape[:2]; rp = np.random.RandomState(12); CK = [(x + rp.uniform(-14, 14), y + rp.uniform(-.018, .018)) for y in (1.590, 1.690, 1.800) for x in range(-170, 180, 60)]; TON = [int(x) for x in rp.choice([0, 0, 0, 0, 2, 1, 3], len(CK))]
FA = [[] for _ in range(6)]; perto = lambda a, z: sorted((math.hypot(((a - x + 180) % 360 - 180) * .0032, z - y), k) for k, (x, y) in enumerate(CK))[:2]
def falta(a, z): return z > 1.762 + .030 * abs(((a + 58) * .10) % 2 - 1) + .0040 * max(0, abs(a + 58) - 20) ** 1.2      # o rombo, de beira serrilhada, do lado de quem olha
for j in range(m_ - 1):
    for i in range(n_ - 1):
        a, z = (AA[i] + AA[i + 1]) / 2, (ZZ[j] + ZZ[j + 1]) / 2
        if falta(a, z): continue
        (d0, k0), (d1, k1) = perto(a, z); FA[5 if d1 - d0 < .0036 else TON[k0]].append((j * n_ + i, j * n_ + i + 1, (j + 1) * n_ + i + 1, (j + 1) * n_ + i))
VG = G.reshape(-1, 3); miolo = np.array([[V(math.sin(math.radians(a)) * r, EY - math.cos(math.radians(a)) * r, ALT(z)) for a in AA] for z, r in ((1.62, .10), (1.71, .182), (1.772, .164), (1.804, .122), (1.810, .001))]); nd = [(j * n_ + i, j * n_ + i + 1, (j + 1) * n_ + i + 1, (j + 1) * n_ + i) for j in range(4) for i in range(n_ - 1)]; DI = G - (G - V(0, EY, 0)) * [.045, .045, 0]
peca("pote", [(VG, f, k) for k, f in enumerate(FA) if f] + [(DI.reshape(-1, 3), [f[::-1] for g in FA for f in g], 6), (miolo.reshape(-1, 3), nd, 7)], [bar, barro_, cre, esm, bae, esc, esc, luz], "head", True)
GR = []      # grampos de ferro atravessando as rachaduras
for a, z, g_ in ((-52, 1.668, 40), (-8, 1.690, 90), (-74, 1.720, 0), (-30, 1.625, 100), (22, 1.660, 20), (-100, 1.690, 70)): d = (math.cos(math.radians(g_)) * 6.5, math.sin(math.radians(g_)) * .020); GR.append((*tubo([sup(a - d[0], z - d[1], .001), sup(a - d[0], z - d[1], .011), sup(a + d[0], z + d[1], .011), sup(a + d[0], z + d[1], .001)], [.0062], 5), 0))
peca("grampos", GR, esc, "head")
''' + t[b:]
    corta(POTE, 'peca("cenho"', 'peca("boca"')
    troca(POTE, ("ct = V(0, EY + .128, zt)", 'ALCAS = [D["alca_r"], D["no_r"]]; ct = V(0, EY + .128, zt)'))
    t = TRECHO[POTE]; a = t.index("TP = np.array"); b = t.index("osso_arma(sup(0, 1.79"); TRECHO[POTE] = t[:a] + '''g_ = np.linspace(0, 2 * math.pi, 19)[:-1]; rq = np.array([.190, .178, .186, .170, .182, .188, .176, .150, .120, .138, .176, .186, .172, .184, .190, .180, .188, .178]); disco = lambda k, z: np.array([lid + V(math.cos(x) * r * k, math.sin(x) * r * k, z) for x, r in zip(g_, rq)])      # a tampa agora é um prato rachado de outra pessoa, preso com corda e uma pedra em cima
AN_ = [disco(1, 0), disco(1.02, .016), disco(.74, .020), disco(.66, .018), disco(.40, .016), disco(.02, .016)]; PV = np.vstack(AN_); nq = len(g_); FQ = [(j * nq + i, j * nq + (i + 1) % nq, (j + 1) * nq + (i + 1) % nq, (j + 1) * nq + i) for j in range(5) for i in range(nq)]
peca("tampa", [(PV, [f for f in FQ if f[0] // nq in q_], k) for k, q_ in enumerate(((0, 1, 3, 4), (2,)))] + [(PV, [tuple(range(nq))[::-1]], 0), (*bola(lid + V(.01, 0, .050), (.062, .052, .036), 9, 6), 2), (*tubo([lid + V(x, y, z) for x, y, z in ((-.150, 0, .020), (-.050, 0, .064), (.01, 0, .090), (.072, 0, .064), (.150, 0, .020))], [.0085], 6), 3), (*tubo([lid + V(x, y, z) for x, y, z in ((0, -.150, .020), (.01, -.048, .064), (.01, 0, .092), (.01, .052, .064), (0, .150, .020))], [.0085], 6), 3)], [cre, esm, bae, cor], "tampa", False)
''' + t[b:]
    roda(POTE)
    # ------------------------------------------------------------ os cacos que sobraram estão numa estopa em volta dos ombros; o resto do corpo está enfaixado
    troca(MANTO, ("enumerate(((13, .02, .42), (18, .30, .74), (22, .60, 1.06)))", "enumerate(((9, .10, .46), (11, .56, 1.02)))"), ("w = math.pi / n * 1.14", "w = math.pi / n * .74"), ("[bar, cre, pre, esm], PM)", "[barro_, cre, verde, esm], PM)"), ("np.linspace(0, .86, 7)", "np.linspace(0, 1.04, 8)"), ("bar if i % 4 else cre, PT, True)", "(bar, bar, barro_, bar, cre)[i % 5], PT, True)"))
    corta(MANTO, 'for i, (s0, s1, m) in enumerate(((.42', "G_, c_ = membro"); TRECHO[MANTO] = TRECHO[MANTO].replace('], [bar, esm], "lowerarm_" + l, True)', '], [barro_ if l == "r" else bar, verde if l == "r" else esm], "lowerarm_" + l, True)'); roda(MANTO)
    def enfaixa(nome, osso, s0, s1, voltas, e, m=None, BB=None):
        """faixa de pano em espiral num braço ou perna"""
        n = int(voltas * 14); L = []
        for k in range(n + 1): u = k / n; g_ = -180 + (360 * voltas * u) % 360; q = membro(BB or BC, osso, s0 + (s1 - s0) * u, s0 + (s1 - s0) * u + .001, g_, g_ + 1, e, 2, 2)[0][0][0]; L.append(q)
        peca(nome, tubo(L, [.013], 6, .7), m or cre, osso, True)
    for l in "lr": enfaixa("fx_b" + l, "upperarm_" + l, .40, .80, 4.2, .008); enfaixa("fx_p" + l, "calf_" + l, .34, .56, 3.2, .010, None, BO)
    enfaixa("fx_al", "lowerarm_l", .20, .60, 4.2, .026)
    peca("fx_t", tubo([tronco(a, z, .016) for a, z in ((-178, 1.33), (-150, 1.29), (-120, 1.24), (-90, 1.18), (-62, 1.13), (-34, 1.10), (0, 1.09), (45, 1.12), (90, 1.18), (135, 1.25), (178, 1.33))], [.020], 7, .5), cre, PT, True)
    troca(CALCA, ('"calf_" + l, .24, .34, .018, cor)', '"calf_" + l, .23, .30, .016, cae)')); roda(CALCA)
    # o que sobrou do pano: cinco trapos de tamanhos diferentes
    troca(PANO, ("((0, 3.3, .78), (8.7, 12, .78), (2.4, 6.3, 1.), (5.7, 9.6, .94))", "((0, 2.4, .62), (9.8, 12, .70), (2.0, 4.8, .98), (4.4, 7.4, .74), (7.0, 9.9, 1.))"), ("(1 - .20 * np.abs(x * 2 - 1))", "(1 - .16 * np.abs(((x * 3.1 + i) % 1) * 2 - 1))"), ("2 if .60 < q / 7 / L_ < .68 else 1 if .72 < q / 7 / L_ < .80 or", "1 if (int(u * 1.3) + int(q)) % 5 == 0 or")); roda(PANO)
    # um pote só, inteiro, e a trouxa com os cacos que ele ainda não sabe onde vão
    t = TRECHO[REDE]; a = t.index("PO = ["); b = t.index("for i, (c, k, ex) in enumerate(PO)"); TRECHO[REDE] = t[:a] + "PO = [(b0(108, 1.275, .090), 1.12, (.25, .1, 1))]; PP = [(*bola(b0(74, 1.180, .070), (.085, .070, .078), 12, 8), 3)] + [(*bola(b0(74, 1.180, .070) + V(x, y, z), (.030, .012, .036), 5, 4), m) for x, y, z, m in ((-.04, .02, .075, 0), (.02, .03, .085, 1), (.05, .0, .07, 2), (-.01, -.01, .09, 0))]\n" + t[b:]
roda(REDE)
