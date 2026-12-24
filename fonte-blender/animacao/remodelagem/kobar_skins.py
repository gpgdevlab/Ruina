"""As skins do KOBAR com modelo próprio (roupa, cabelo e lança), ainda em rascunho. Corpo, rosto e pegada vêm dos trechos do kobar.py.
uso: python kobar_skins.py <futurista|pescador|manto|gelo> <thor.blend> <saida.blend>"""
import sys, re, os
A = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, A)
SK, ent0, sai0 = sys.argv[1:4]; sys.argv = ["kobar.py", ent0, sai0]
T = open(A + "/kobar.py").read(); T = T.replace("sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))", "pass")
P_ = re.split(r"(?m)^(?=# -{20,})", T); g = globals()
def roda(k): exec(compile(P_[k], "kobar[%d]" % k, "exec"), g)
def so(k, ini, fim=None):
    """só as linhas do trecho k entre os textos dados"""
    x = P_[k]; a = x.index(ini); b = x.index(fim, a) if fim else len(x); exec(compile(x[a:b], "kobar[%d]*" % k, "exec"), g)
NOVO = {"gelo": 0}
CORES = {}
if SK == "pescador":      # pés de verdade: não apaga o pé do corpo
    P_[5] = P_[5].replace("np.arange(.44, .80, .062)", "np.arange(.74, .80, .062)").replace("np.arange(.24, .94, .098)", "()")
roda(0)
m_ = lambda n, c, e=0: mat(n, c, *([e] if e else []))
if SK == "futurista":
    tra = m_("traje", (.045, .05, .06)); pai_ = m_("painel", (.10, .11, .13)); lin = m_("linha", (.25, .95, .62), 2.2); jaq = m_("jaqueta", (.78, .80, .82)); jae = m_("jaqueta_e", (.42, .45, .50)); jaf = m_("forro", (.10, .11, .13)); dob = m_("dobra", (.30, 1., .65), 3.5); cou = m_("couro", (.66, .68, .72)); sol = m_("sola", (.12, .13, .15)); mad = m_("madeira", (.12, .13, .15)); fai = m_("faixa", (.42, .45, .50)); lam = m_("lamina", (.74, .77, .80))
if SK == "manto":
    tra = m_("traje", (.30, .17, .11)); pai_ = tra; jaq = m_("jaqueta", (.36, .05, .10)); jae = m_("jaqueta_e", (.80, .56, .16)); jaf = m_("forro", (.07, .05, .10)); lin = m_("linha", (.85, .62, .20)); cou = m_("couro", (.25, .12, .06)); lam = m_("lamina", (.85, .62, .20)); mad = m_("madeira", (.07, .05, .05)); fai = m_("faixa", (.85, .62, .20)); cal = m_("calca", (.08, .07, .13))
if SK == "pescador":
    tra = m_("traje", (.30, .17, .11)); pai_ = tra; cal = m_("calca", (.10, .30, .32)); cal2 = m_("calca_e", (.06, .18, .20)); cor = m_("corda", (.72, .58, .36)); lam = m_("lamina", (.45, .50, .52)); mad = m_("madeira", (.42, .28, .16)); cou = m_("couro", (.24, .13, .08)); fai = m_("faixa", (.72, .58, .36)); jaq = m_("jaqueta", (.75, .20, .12)); lin = m_("linha", (.88, .84, .74))
if SK == "gelo":
    tra = m_("traje", (.10, .13, .20)); pai_ = m_("painel", (.18, .24, .34)); jaq = m_("jaqueta", (.30, .46, .62)); jae = m_("jaqueta_e", (.15, .26, .40)); pel_ = m_("pelo", (.86, .84, .80)); lin = m_("linha", (.90, .88, .84)); cou = m_("couro", (.30, .24, .20)); fai = m_("faixa", (.86, .84, .80)); lam = m_("lamina", (.62, .88, .98)); mad = m_("madeira", (.55, .50, .46)); sol = m_("sola", (.16, .16, .18))
def corp(c, d):
    if d in ("head", "neck_01"): return 0
    if d[:4] in MAO: return 0
    if SK in ("manto", "pescador"): return 0 if d[:5] not in ("pelvi", "thigh", "calf_") or (SK == "pescador" and d[:4] == "calf") else 1
    return 1
if SK in ("manto", "pescador"): pinta("Corpo", [pele, cal, pai_], corp)
roda(1)
# ---------------- cabelo
CR_ = V(0, -.070, 1.765); B_ = bvh("cabeca")
so(2, "def couro_cab", "LIN ="); so(2, "LIN =", "for el in (90"); so(2, "def dread", "H = []; j = 0")
ZF = lambda az: 1.788 + .022 * math.cos(math.radians(az)); an = np.linspace(-180, 180, 37)
def testa(az, z, e): a = math.radians(az); d = V(math.sin(a), -math.cos(a), 0); q = B_.ray_cast(Vector(V(0, -.070, z) + d * .4), Vector(-d)); return np.array(q[0]) + d * e
def capacete(e, els=(90, 76, 62, 50, 40, 28, 14, 0, -12, -22), rel=0., liga=True, nome="cabelo_b", m=None, passo=6):
    G = []
    for el in els:
        ln = []
        for az in range(-180, 181, passo): lim = I(abs(az), *LIN); p, d = couro_cab(az, max(el, lim)); k = min(1, max(0, (max(el, lim) - lim) / 14)); ln.append(p + d * (e * k ** .5 * (1 + rel * rg.uniform(-1, 1)) - .003 * (el <= lim)))
        G.append(ln)
    return peca(nome, placa(np.array(G), .005), m or cab, "head", True)
if SK == "futurista":      # raspado dos lados, dreads puxados para um coque alto com pontas caindo atrás
    capacete(.004); H = []; no = V(0, .035, 1.925)
    for i in range(15):
        az = -62 + 124 * i / 14 if i < 9 else -180 + (i - 9) * 72; el = 48 if i < 9 else 52; a, d = couro_cab(az, el + rg.uniform(-3, 6)); H.append(dread(cubica(a - d * .005, a + d * .024 + V(0, .02, .01), no + V(a[0] * .35, -.04, .012), no, 12), .0125, i % 3 == 0))
    for i in range(12):
        f = i * 2 * math.pi / 12; r = V(math.cos(f), math.sin(f), 0); H.append(dread(cubica(no, no + r * .040 + V(0, .01, .050), no + r * .062 + V(0, .050, .02), no + r * .050 + V(0, .085, -.10 - .10 * rg.random()), 12), .0118, i % 2, .7 if i % 4 == 0 else None))
    peca("dreads_c", [(x["V"], [tuple(f) for f in x["F"]], 0) for x in H[:15]], [cab], "head", True); fios("dreads", H[15:], [cab, cac, pon, con], linhas=5, prende=(1, .5, .10, .045, .03), bola_=(V(0, -.072, 1.752), .100), vento=.6, peso=1.25, dobra=.4)
    peca("anel_c", [torno(no + V(0, -.005, -.005), V(0, .35, 1), [(-.014, .040), (-.010, .048), (.010, .048), (.014, .040)], 16)], dob, "head", True)
    peca("visor", placa(np.array([[testa(az, 1.800 + dz + .010 * math.cos(math.radians(az)), .013) for az in np.linspace(-78, 78, 25)] for dz in (.014, 0, -.014)]), .008), [dob], "head", True)
elif SK == "pescador":      # tranças nagô coladas que viram rabinhos na nuca, lenço no pescoço
    capacete(.0025); H = []
    for i, x in enumerate(np.linspace(-.066, .066, 8)):
        P1 = []
        for k in np.linspace(0, 1, 16):
            f = math.radians(-40 + 200 * k); d = un(V(x * 9 * (1 - .25 * k), -math.cos(f), math.sin(f) * .98 + .02)); q = B_.ray_cast(Vector(CR_ + d * .4), Vector(-d)); P1.append(np.array(q[0]) + d * .0075)
        P1 = [p for p in P1 if not (p[1] < -.10 and p[2] < 1.812)]; e = P1[-1]; P1 += [e + V(0, .012, -.025), e + V(0, .016, -.055 - .015 * (i % 3)), e + V(0, .010, -.090 - .02 * (i % 2))]
        H.append(dread(P1, .0098, i % 2, .93 if i % 3 == 0 else None))
    peca("dreads", [(x["V"], [tuple(f) for f in np.array(x["F"], dtype=object)], 0) for x in H], [cab, cac, pon, con], "head", True)
elif SK == "manto":      # black power com pente-coroa de ouro
    G = []
    for el in (90, 80, 68, 56, 44, 32, 20, 8, -6, -18):
        ln = []
        for az in range(-180, 181, 8):
            lim = I(abs(az), [0, 25, 45, 60, 72, 84, 100, 180], [36, 36, 34, 26, 10, -8, -14, -24]); a_, d = couro_cab(az, max(el, lim)); k = min(1, max(0, (el - lim) / 16)) ** .5; ln.append(a_ + d * (.074 * k * (1 + .05 * rg.uniform(-1, 1)) - .003 * (k == 0)) + V(0, 0, .016 * k))
        ln[-1] = ln[0]; G.append(ln)
    peca("cabelo_b", placa(np.array(G), .006), cab, "head", True); pts_ = []
    for el in range(-14, 84, 7):
        for az in range(-180, 180, 14):
            lim = I(abs(az), [0, 25, 45, 60, 72, 84, 100, 180], [40, 40, 38, 30, 14, -4, -10, -20])
            if el < lim: continue
            a_, d = couro_cab(az + rg.uniform(-6, 6), el + rg.uniform(-3, 3)); pts_.append((*bola(a_ + d * .072 + V(0, 0, .014), (.017, .017, .017), 6, 5), int(rg.random() < .3)))
    peca("crespo", pts_, [cab, cac], "head", True)
    peca("faixa_t", fora_de(np.array([[testa(az, ZF(az) + dz, .012) for az in an] for dz in (.012, 0, -.012)]), CR_, .008, 0, 0, 1), [lin, cou], "head", True)
    p = testa(0, 1.812, .016); peca("gema", bola(p, (.011, .008, .014), 8, 6), dob, "head", True)
elif SK == "gelo":      # capuz de pele levantado, franja de dreads curtos saindo na frente
    capacete(.012); H = []
    for i, az in enumerate((-58, -44, -30, -14, 4, 20, 36, 52)):
        a, d = couro_cab(az, 50); H.append(dread(cubica(a, a + d * .030, a + d * .045 + V(.02 * np.sign(az), -.012, -.03), a + d * .030 + V(.03 * np.sign(az), -.006, -.050 - .012 * (i % 3)), 10), .0115, i % 2, .75 if i % 3 == 1 else None))
    peca("dreads", [(x["V"], [tuple(f) for f in x["F"]], 0) for x in H], [cab], "head", True)
    G = []      # casca do capuz: da nuca até a boca, que passa da testa e volta até o queixo
    for tt in np.linspace(0, 1, 11):
        a_ = math.pi * (.06 + .56 * tt); r = .128 * math.sin(a_); ln = []
        for f in np.linspace(-2.5, 2.5, 25): alto = .5 + .5 * math.cos(f); ln.append(V(math.sin(f) * r * .92, -.045 - math.cos(a_) * -.135 * (1 if a_ < math.pi / 2 else .55 + .75 * alto), 1.772 + math.cos(f) * r * 1.10 - .012 * tt))
        G.append(ln)
    peca("capuz_a", placa(np.array(G), .012, 0, 1, 0), [jaq, jae], "head", True); b = np.array(G[-1]); FP = []
    for i in range(0, 45): u = i / 44 * 24; q = np.array([I(u, np.arange(25), b[:, c]) for c in range(3)]); FP.append((*bola(q + rg.uniform(-.004, .004, 3), (.021, .021, .021), 6, 5), 0))
    peca("pele_c", FP, pel_, "head", True)
    peca("oculos", placa(np.array([[testa(az, 1.812 + dz, .020) for az in np.linspace(-46, 46, 15)] for dz in (.017, 0, -.017)]), .010, 0, 1, 1), [m_("lente", (.55, .30, .10), .6), cou], "head", True)
# ---------------- traje
if SK in ("futurista", "gelo"): roda(3)
else:
    so(3, "C.corpo =", "BN ="); so(3, "def na_perna", "for l in"); so(3, "BN =", 'peca("gola_t"'); GG = GG + (GG - V(0, -.03, 0)) * [1, 1, 0] * (.10 if SK == "pescador" else .02); peca("gola_t", fora_de(GG, V(0, -.03, 1.58), .012, 0, 0, 1), [jaq if SK == "pescador" else lin, lin], {"neck_01": .6, "spine_03": .4}, True)
if SK in ("futurista", "gelo", "manto"): roda(4)
else: so(4, "CIN =", 'peca("cinto"')
JQ = P_[6]
if 1:
    if SK == "manto": P_[5] = P_[5].replace("np.arange(.24, .94, .098)", "np.arange(.62, .94, .098)").replace("np.arange(.44, .80, .062)", "np.arange(.60, .80, .062)")
    roda(5)
if SK == "futurista":      # casaco rígido fechado, ombreira em casca, peitoral e placas de perna
    JQ2 = JQ.replace("[.092, .076, .058, .050]", "[.022, .016, .012, .010]"); P_[6] = JQ2; so(6, "def na_jaqueta", "borda ="); BJ = bvh("Corpo", "jaqueta"); C.tr = so_tronco("Corpo", "jaqueta")
    for s, l in ((1, "l"), (-1, "r")):
        G_, c_ = membro(BJ, "upperarm_" + l, -.22, .46, -20, 200, .024, 17, 7, perfil=[.7, 1.2, 1.5, 1.6, 1.5, 1.4, 1.1]); peca("ombreira" + l, fora_de(G_, c_, .014, 0, 0, 1), [jaq, lin], {"upperarm_" + l: .75, "clavicle_" + l: .25}, True)
        for o_, a, b, g0, g1, e in (("thigh_", .16, .72, 10, 170, .018), ("calf_", -.08, .20, -70, 70, .024), ("calf_", .24, .72, -80, 80, .018)): G_, c_ = membro(bvh("Corpo", "bota" + l), o_ + l, a, b, g0, g1, e, 13, 6, perfil=[.6, 1.1, 1.2, 1.2, 1.1, .7]); peca("pl_%s%s%d" % (o_, l, int(a * 100)), fora_de(G_, c_, .010, 0, 0, 1), [jaq, jae], o_ + l, True)
    peca("peitoral", placa(np.array([[tronco(g_, z, .020 + .012 * math.sin(math.pi * v)) for g_ in np.linspace(-160, -20, 21)] for v, z in ((0, 1.50), (.35, 1.44), (.7, 1.37), (1, 1.31))]), .012, 0, 1, 1), [jaq, jae], PT, True)
    peca("barra_f", fora_de(cinta_(1.20, 1.30, .022, 4), V(0, -.03, 1.25), .010, 0, 0, 1), [jae, lin], PT, True)
    peca("nucleo", tubo([tronco(g_, z, .040) for g_, z in ((-90, 1.47), (-90, 1.42), (-78, 1.39), (-102, 1.36), (-90, 1.33))], [.0085], 6), dob, PT)
if SK == "manto":      # manto listrado de um ombro só, colar em camadas, saia longa até a canela
    for k, (z, r, e) in enumerate(((1.545, .094, .02), (1.525, .120, .016), (1.500, .145, .012))):
        peca("colar%d" % k, fora_de(np.array([[tronco(g_, z - dz - .045 * max(0, -math.sin(math.radians(g_))) , .010) for g_ in np.linspace(-180, 180, 41)] for dz in (0, .011, .020)]), V(0, -.03, z), .009), lin if k % 2 == 0 else jaq, PT, True)
    def faixa_m(u, v):      # do ombro esquerdo (perto da câmera? lado -x) cruzando até o quadril do outro lado
        return None
    NL, NC = 9, 25; GA = np.linspace(-180, 180, NC); G = [[tronco(g_, 1.05 - .10 * q, .020 + .010 * q) * V(1, 1, 0) * V(1 + .55 * q, 1 + .75 * q, 0) + V(0, 0, 1.055 - .62 * q) for g_ in GA[:-1]] for q in np.linspace(0, 1, NL)]
    pano("saia", G, "pelvis", lambda p: {"pelvis": 1.}, [1, .75, .25, .08, .03, .02, .012, .01, .01], fecha=True, folga=.016, vento=.6, bate=("tronco", "pernas"), peso=1.7, dobra=.16, dentro=.3); us = np.linspace(0, 24, 97); LIS = lambda q: 2 if q % 2.0 < .34 else 1 if 6.6 < q else 0
    veste("saia", "saia", np.tile(us, (33, 1)), np.tile(np.linspace(0, NL - 1, 33)[:, None], (1, 97)), .009, [jaq, jaf, jae], 0, 1, 2, desloca=.006, pinta_=lambda u, q: 2 if q > NL - 1.4 or q % 2.4 < .30 else 0)
    def na_f(P, o):
        o = o.astype(str); tr = np.isin(o, ["spine_01", "spine_02", "spine_03", "clavicle_l", "clavicle_r", "neck_01", "upperarm_r", "upperarm_l"]); w = P[:, 0] * -.75 + (P[:, 2] - 1.36) * 1.; ok = tr & (P[:, 0] < .10) & (P[:, 2] > 1.02) & (P[:, 2] < 1.60)
        return ok & (P[:, 2] - 1.04 > 0) & (P[:, 2] < 1.50 - 2.3 * (P[:, 0] + .00)) & (np.abs(P[:, 0]) < .23)
    casca("faixa_m", "Corpo", na_f, .016, jaq, apara=14)
    for l in "lr": G_, c_ = membro(BC, "upperarm_" + l, .42, .60, -180, 180, .008, 25, 4, perfil=[.8, 1.2, 1.2, .8]); peca("bracel" + l, fora_de(G_, c_, .008), lin, "upperarm_" + l, True)
if SK == "pescador":      # peito nu, arnês de corda, calça larga enrolada no joelho, pé no chão
    for l in "lr":
        a = lambda P: P
    def na_c(P, o): o = o.astype(str); L = h("calf_l"); T_ = t("calf_l"); return (np.isin(o, ["pelvis", "thigh_l", "thigh_r", "spine_01"]) & (P[:, 2] < 1.045)) | (np.char.startswith(o, "calf") & (P[:, 2] > .36))
    casca("calca", "Corpo", na_c, lambda P: .014 + .030 * suave(.90, .50, P[:, 2]), cal, apara=16); alisa("calca", lambda P: np.ones(len(P)), 8, .5)
    for l in "lr": G_, c_ = membro(bvh("calca"), "calf_" + l, .08, .30, -180, 180, .008, 25, 5, perfil=[.6, 1.5, 1.8, 1.5, .6]); peca("dobra_c" + l, fora_de(G_, c_, .010), cal2, "calf_" + l, True); fr, la, pa = eixos_mao(l); a_ = h("hand_" + l); peca("munh" + l, [torno(a_ + fr * z, fr, [(-.009, .034), (-.006, .040), (.006, .040), (.009, .034)], 10, la) for z in (-.030, -.012, .006)], cor, {"lowerarm_" + l: .6, "hand_" + l: .4}, True)
    peca("corda_q", fora_de(cinta_(.995, 1.040, .024, 5), V(0, -.03, 1.01), .014), jaq, CIN, True)
    def gira_(P, r, passo=.022):
        P = np.array(P); return tranca(P, r, max(3, int(np.linalg.norm(np.diff(P, axis=0), axis=1).sum() / .05)))
    X = [tronco(g_, z, .014) for g_, z in zip(np.linspace(-20, -168, 14), np.linspace(1.08, 1.50, 14))] ; peca("arnes1", tubo(X, [.017], 8, .7), cou, PT, True)
    X = [tronco(g_, z, .014) for g_, z in zip(np.linspace(20, 168, 14), np.linspace(1.10, 1.50, 14))] ; peca("arnes2", tubo(X, [.017], 8, .7), cou, PT, True)
    for k in range(5): c = tronco(-172, 1.02, .040) + V(0, 0, -.012 * k); peca("rolo%d" % k, torno(c + V(-.006 * (k % 2), 0, -.08), V(1, .1 * (k - 2), 0), [(-.011 + .016 * (k - 2), .062), (.011 + .016 * (k - 2), .062), (.011 + .016 * (k - 2), .080), (-.011 + .016 * (k - 2), .080)], 18), cor, "pelvis", True)
    p = tronco(100, 1.535, .02); fios("pontas_l", [(cubica(p, p + V(k * .02, .05, .01), p + V(k * .05, .07, -.06), p + V(k * .06, .06, -c), 10), [.010, .022, .026, .008], 6, .22, V(1, 0, .2 * k)) for k, c in ((1, .17), (-1, .13))], jaq, osso="spine_03", linhas=5, prende=(1, .15, .03, .01, .006), vento=1., peso=.8, dobra=.2, bate=("tronco",))
    peca("bico", placa(np.array([[tronco(-90 + g_ * (1 - v) , 1.545 - .115 * v, .014) for g_ in np.linspace(-62, 62, 13)] for v in np.linspace(0, .97, 6)]), .009), jaq, PT, True)
if SK == "gelo":      # casaco comprido fechado com pele na gola, no punho e na barra
    P_[6] = JQ.replace("[.092, .076, .058, .050]", "[.012, .010, .008, .006]").replace("L * .74", "L * 1.02").replace("np.full(len(P), .0125)", "np.full(len(P), .020)"); so(6, "def na_jaqueta", "for s, l in"); C.tr = so_tronco("Corpo", "jaqueta"); BJ = bvh("Corpo", "jaqueta")
    def tufo(L_, r): return [(*bola(np.array(q) + rg.uniform(-.004, .004, 3), (r, r, r), 6, 5), 0) for q in L_]
    for l in "lr":
        G_, c_ = membro(BC, "lowerarm_" + l, -.05, .66, -180, 180, .020, 25, 7, perfil=[1, 1.1, 1.1, 1, 1, 1, 1]); peca("manga" + l, fora_de(G_, c_, .010), jaq, {"lowerarm_" + l: 1.}, True); G_, c_ = membro(BC, "lowerarm_" + l, .70, .70, -180, 170, .022, 16, 1); peca("pele_p" + l, tufo(G_[0], .024), pel_, "lowerarm_" + l, True)
    NL, NC = 8, 21; GA = np.linspace(-90 + 4, 270 - 4, NC); G = [[tronco(g_, 1.10 - .06 * q, .034) * V(1 + .45 * q, 1 + .55 * q, 0) + V(0, 0, 1.10 - .58 * q) for g_ in GA] for q in np.linspace(0, 1, NL)]
    pano("casaco", G, "pelvis", lambda p: {"pelvis": .8, "spine_01": .2}, [1, .6, .2, .08, .04, .02, .015, .01], folga=.018, vento=.6, peso=1.9, dobra=.16, dentro=.4); us = np.linspace(0, NC - 1, 81)
    veste("casaco", "casaco", np.tile(us, (33, 1)), np.tile(np.linspace(0, NL - 1, 33)[:, None], (1, 81)), .012, [jaq, jae, pel_, lin], 0, 1, 2, desloca=.008, pinta_=lambda u, q: 2 if q > NL - 1.7 or u < .7 or u > NC - 1.7 else 3 if NL - 2.3 < q < NL - 2.0 else 0)
    peca("cinto_g", fora_de(cinta_(1.06, 1.11, .034, 4), V(0, -.03, 1.08), .012), cou, CIN, True)
# ---------------- lança
L = P_[7]; a = L.index("CABO, PONTA"); b = L.index('peca("lanca"'); exec(compile(L[:a], "l0", "exec"), g)
CABO, PONTA = -.60, 1.02
def folha_(xs, w, e, k, vao=None):
    VV, FF = [], []
    for x, a_, b_ in zip(xs, w, e): VV += [q(x, a_), q(x, 0, b_), q(x, -a_), q(x, 0, -b_)]
    FF = [(i * 4 + j, i * 4 + (j + 1) % 4, i * 4 + 4 + (j + 1) % 4, i * 4 + 4 + j) for i in range(len(xs) - 1) for j in range(4)]; return (np.array(VV), FF, k)
def tira_(p, w, e, k): VV = []; [VV.extend([q(x, a_ + w_), q(x, a_, e), q(x, a_ - w_), q(x, a_, -e)]) for (x, a_), w_ in zip(p, w)]; return (np.array(VV), [(i * 4 + j, i * 4 + (j + 1) % 4, i * 4 + 4 + (j + 1) % 4, i * 4 + 4 + j) for i in range(len(p) - 1) for j in range(4)] + [(3, 2, 1, 0), tuple(len(VV) - 4 + j for j in range(4))], k)
pt = [(*tubo([q(x) for x in np.linspace(CABO, .72, 12)], [.0165, .0175, .0175, .0165], 9), 0)]; an_ = lambda x, r, s, k: (*torno(q(x), d, [(-s, r - .007), (-s * .7, r), (s * .7, r), (s, r - .007)], 9), k)
if SK == "futurista":
    for x in (-.45, -.25, .22, .50): pt.append(an_(x, .024, .05, 5))
    for x in (-.32, .34, .60): pt.append(an_(x, .021, .010, 4))
    pt += [an_(.70, .030, .035, 5)]
    for s in (1, -1): pt.append(tira_([(.70, s * .015), (.76, s * .050), (.84, s * .052), (.93, s * .040), (1.0, s * .026)], [.012, .016, .015, .012, .002], .012, 3))
    pt.append(folha_(np.array([.75, .80, .90, .98, 1.05]), np.array([.004, .020, .020, .012, .001]), np.array([.004, .006, .006, .005, .001]), 4))
if SK == "manto":
    for x in np.linspace(-.5, .60, 9): pt.append(an_(x, .0215, .010, 1))
    pt += [(*bola(q(.715), (.030, .030, .030), 10, 8), 3), folha_(np.array([.735, .77, .82, .88, .95, 1.03]), np.array([.016, .040, .078, .070, .040, .001]), np.array([.010, .014, .014, .013, .010, .001]), 3), folha_(np.array([.79, .83, .88, .95]), np.array([.004, .026, .024, .003]), np.array([.016, .0175, .0165, .012]), 4)]
    for s in (1, -1): pt.append(tira_([(.735, s * .018), (.725, s * .065), (.755, s * .100), (.805, s * .112)], [.016, .014, .011, .001], .009, 3))
if SK == "pescador":
    for x in np.arange(.38, .66, .017): pt.append(an_(x, .0235, .009, 2))
    for x in np.arange(-.30, -.16, .017): pt.append(an_(x, .0225, .009, 2))
    pt += [(*tubo([q(.70), q(.80), q(.93)], [.015, .012, .010], 8), 3), folha_(np.array([.90, .925, .96, 1.03]), np.array([.010, .034, .024, .001]), np.array([.010, .012, .009, .001]), 3)]
    for s, x in ((1, .93), (-1, .93), (1, .86)): pt.append(tira_([(x, s * .010), (x - .035, s * .034), (x - .075, s * .052)], [.012, .010, .001], .008, 3))
    pt.append((*tubo(cubica(q(.44, .02), q(.30, .10), q(.05, .13), q(-.20, .022), 14), [.0075], 6), 2))
if SK == "gelo":
    for x in (-.5, -.1, .14, .28, .62): pt.append(an_(x, .024, .022, 2))
    pt += [an_(.69, .036, .030, 2), folha_(np.array([.70, .76, .84, .90, .96, 1.06]), np.array([.016, .040, .030, .034, .020, .001]), np.array([.014, .022, .018, .018, .012, .001]), 3), folha_(np.array([.72, .80, .87]), np.array([.030, .058, .066]) * 0 + np.array([.012, .012, .001]), np.array([.012, .030, .001]), 3)]
    for s, x1, a1 in ((1, .86, .085), (-1, .82, .070), (1, .78, .060)): pt.append(tira_([(.72, s * .012), ((.72 + x1) / 2, s * a1 * .55), (x1, s * a1)], [.018, .013, .001], .012, 3))
exec(compile(L[b:].replace("[mad, lin, fai, lam, dob, jaq]", "[mad, lin, fai, lam, dob, jaq]"), "l1", "exec"), g)
