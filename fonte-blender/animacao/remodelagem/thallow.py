"""THALLOW, o ladrão de sombras. Fica o que é dele (capuz pontudo, máscara, manto esfarrapado azul-noite, tiras de couro e a adaga).
Muda: a máscara vira porcelana de teatro com fenda acesa e sorriso; o manto ganha tentáculos de sombra que se mexem sozinhos; e agora são duas
adagas, com o cabo no meio da palma, e é a lâmina que acerta. O ouro que ele roubou vai pendurado na cintura e no peito.
uso: python thallow.py <thallow.blend> <saida.blend>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from irmas import *
import irmas
from gigantes import lisa, fita, no, fenda_olho
ent, sai = sys.argv[1:3]; ESC = 1.24; abre(ent, "thallow"); D["Thallow_Corpo"].name = "Corpo"; tira(*[o.name for o in D if o.type == "MESH" and o.name != "Corpo"]); irmas.CR = CR = V(0, -.045, 1.645); CRN = (V(0, -.050, 1.640), .100); rg = np.random.default_rng(31)
for m in list(bpy.data.materials): m.name = "antigo_" + m.name
alisa("Corpo", lambda P: (P[:, 1] < -.095) & (P[:, 2] > 1.17) & (P[:, 2] < 1.385) & (np.abs(P[:, 0]) < .150), 60); apoio(ESC, {"thigh": 1.05, "upperarm": 1.08, "calf": 1.06, "lowerarm": 1.06}); C.R = Rosto("Corpo", eixo_y=-.045, z_olho=1.6105, tapa=.009)
sob = mat("sombra", (.08, .09, .20)); vio = mat("ponta", (.30, .20, .58)); osm = mat("porcelana", (.86, .82, .74)); brs = mat("brasa", (1., .74, .26), 4.); tra = mat("traje", (.15, .13, .16)); cou = mat("couro", (.26, .15, .10)); fai = mat("faixa", (.38, .32, .30)); pra = mat("prata", (.70, .74, .82)); our = mat("ouro", (.86, .60, .18)); esc = mat("escuro", (.02, .018, .03))
def cor_corpo(c, d):
    if d in ("head", "neck_01"): return 1
    if d[:4] in MAO: return 1 if DEDO(d) else 2
    return 0
pinta("Corpo", [tra, esc, cou], cor_corpo); PE, S1, S2, ES = "pelvis", "spine_01", "spine_02", "spine_03"; PT = pele_de("Corpo", mistura=({ES: 1.}, .3)); BA = pele_de("Corpo", mistura=({S1: .5, PE: .5}, .35))
# ---------------------------------------------------------------- máscara de porcelana: lisa, com fenda acesa e sorriso de teatro
R0 = C.R; MZ = lambda az, v: I(v, [0, 1], [1.684 - .028 * (abs(az) / 64) ** 2, 1.508 + .052 * (abs(az) / 64) ** 1.8])
G = lisa([[R0.cola(az, MZ(az, v), .010 + .005 * math.cos(math.radians(az))) for az in np.linspace(-64, 64, 25)] for v in np.linspace(0, 1, 15)], 7); peca("mascara", fora_de(G, V(0, .02, 1.60), .010), osm, "head", True)
C.R = Rosto("mascara", eixo_y=-.045, z_olho=1.6105); fenda_olho((brs, esc), 0., (7, 54), .0185, .016); R1 = C.R
R1.remendo("riso_", 1, 40, lambda u: -.0600 + .030 * u ** 2 + .0055 * math.sin(math.pi * (.35 + .65 * u)), lambda u: -.0625 + .030 * u ** 2 - .0040 * math.sin(math.pi * (.35 + .65 * u)), .0030, esc, 11); R1.remendo("lagrima_", 24, 31, lambda u: -.018, lambda u: -.040 + .010 * abs(2 * u - 1), .0030, vio, 5, 4, (-1,))
peca("testa_m", fita("tm", [R1.cola(a, z, .004) for a, z in ((0, 1.680), (0, 1.662), (0, 1.640))], .007, our, B=bvh("mascara"), e=.004, sub=3, esp=.005, pesos=lambda p: {"head": 1.}, fina=(1, .8, .1)) and bola(R1.cola(0, 1.668, .006), (.008, .006, .010), 7, 5), our, "head", True)
# ---------------------------------------------------------------- capuz: fundo, com a borda grossa caindo sobre a máscara e a ponta comprida que balança
HC = V(0, -.036, 1.636)
def em(az, el, e=0.): a, q = math.radians(az), math.radians(el); d = V(math.sin(a) * math.cos(q), -math.cos(a) * math.cos(q), math.sin(q)); return HC + d * (V(.104, .136, .114) + e) + V(0, .030, .018) * max(0, math.sin(q)) ** 2 * (.5 + .5 * -math.cos(a) * -1)
LB = lambda az: float(I(abs(az), [0, 20, 40, 54, 66, 80, 180], [30, 27, 14, -12, -40, -52, -52])); AZ = np.linspace(-180, 180, 49)
peca("capuz", fora_de([[em(az, LB(az) + (88 - LB(az)) * v, .004 * math.sin(az * .13 + v * 7)) for az in AZ] for v in np.linspace(1, 0, 12)], HC, .012, 0, 1), [sob, esc], "head", True)
peca("capuz_b", tubo([em(az, LB(az), .006) for az in np.linspace(-84, 84, 35)], [.010, .015, .017, .015, .010], 7), sob, "head", True)
peca("capuz_v", tubo([em(az, LB(az) + 3, .019) for az in np.linspace(-80, 80, 33)], [.0045], 5), our, "head", True); p0 = em(180, 48, -.020)
fios("bico", [(cubica(p0, p0 + V(0, .080, .040), p0 + V(-.014, .185, -.020), p0 + V(-.020, .215, -.200), 14), [.072, .062, .046, .032, .020, .010, .003], 10, .85, X_)], sob, linhas=6, prende=(1, .60, .20, .060, .026, .014), bola_=CRN, vento=.6, peso=1.1, ponta=(vio, .72), onda=.012)
# ---------------------------------------------------------------- gola em voltas de pano e colete de couro com facas de arremesso
peca("gola", [tubo([V(math.cos(a) * (.088 + .021 * j), -.020 + math.sin(a) * (.082 + .020 * j) - .010 * j * max(0, -math.sin(a)), 1.524 - .030 * j + .014 * math.sin(a) + .008 * math.sin(2 * a + 2 * j)) for a in np.linspace(0, 2 * math.pi, 33)], [.022, .026, .021, .027, .022], 8, .75, Z_) for j in range(3)], sob, {"neck_01": .45, ES: .55}, True)
G = lisa([[tronco(g_, z, .014 + .008 * max(0, 1 - abs(g_ + 90) / 60)) for g_ in np.linspace(-180, 180, 41)] for z in np.linspace(1.400, 1.085, 15)], 3, True); peca("colete", fora_de(G, V(0, -.03, 1.25), .012), tra, PT, True); BC = bvh("colete", "Corpo")
for i, z in enumerate(np.linspace(1.335, 1.115, 5)): fita("cruz%d" % i, [tronco(-90 + a, z + b, .03) for a, b in ((-17, .022), (0, 0), (17, -.022))], .0065, fai, B=BC, e=.010, sub=3, esp=.006, pesos=PT, fina=(1, 1, 1)); fita("cruzb%d" % i, [tronco(-90 + a, z + b, .03) for a, b in ((-17, -.022), (0, 0), (17, .022))], .0065, fai, B=BC, e=.007, sub=3, esp=.006, pesos=PT, fina=(1, 1, 1))
fita("tiracolo", [tronco(g_, z, .03) for g_, z in ((-156, 1.105), (-130, 1.170), (-104, 1.250), (-74, 1.325), (-48, 1.380), (-22, 1.420))], .020, cou, B=BC, e=.014, sub=5, esp=.010, pesos=PT, fina=(1, 1, 1, 1))
for i, (g_, z) in enumerate(((-143, 1.138), (-128, 1.176), (-113, 1.220), (-98, 1.266))): p, l_, c_, o = base_local(g_, z, .036); e_ = un(c_ + l_ * .7); s_ = np.cross(e_, o); peca("faca%d" % i, [(*tubo([p - e_ * .004, p + e_ * .030], [.0075], 6), 1), (*torno(p + e_ * .034, o, [(-.004, .010), (.004, .010)], 8), 0), (*tubo([p - e_ * .006, p - e_ * .024, p - e_ * .050], [.010, .009, .001], 6, .4, s_), 0)], [pra, cou], PT, True)
# ---------------------------------------------------------------- o que ele roubou: corrente com amuleto aceso, bolsa de moedas e um cinto de chaves
CO = [tronco(-90 + a, z, .034) for a, z in ((-52, 1.418), (-36, 1.360), (-18, 1.316), (0, 1.296), (18, 1.316), (36, 1.360), (52, 1.418))]; u7 = np.linspace(0, 6, 25); CO = np.stack([I(u7, np.arange(7), np.array(CO)[:, k]) for k in range(3)], 1); peca("colar", [bola(p, (.0075, .0065, .0075), 6, 5) for p in CO], our, PT, True)
p, l_, c_, o = base_local(-90, 1.282, .038); peca("amuleto", [(*torno(p, o, [(-.006, .024), (.004, .026), (.010, .020)], 10, l_), 0), (*torno(p + o * .008, o, [(-.004, .015), (.005, .013), (.008, .004)], 6, l_), 1)], [our, brs], PT, True)
CI = {PE: .8, S1: .2}; peca("cinto", fora_de(lisa(cinta(1.000, 1.046, .024, cai=lambda g_: .010 * math.cos(math.radians(g_))), 4, True), V(0, -.03, 1.02), .014), cou, CI, True); peca("cinto_b", fora_de(lisa(cinta(.940, .975, .030, cai=lambda g_: .034 * math.cos(math.radians(g_))), 4, True), V(0, -.03, .95), .012), cou, {PE: .9, S1: .1}, True); p, l_, c_, o = base_local(-90, 1.022, .040); peca("fivela", [caixa(p, (l_, o, c_), (.030, .008, .024), .35), caixa(p + o * .006, (l_, o, c_), (.012, .006, .010), .3)], our, CI, True)
for i, (g_, z, r) in enumerate(((-160, .905, .040), (-24, .900, .036))): p, l_, c_, o = base_local(g_, z, .034 + r * .6); peca("saco%d" % i, [(*bola(p, (r, r * .78, r * 1.05), 10, 8, (l_, o, c_)), 0), (*torno(p + c_ * r * .85, c_, [(0, r * .45), (.012, r * .36), (.026, r * .62)], 9), 0), (*torno(p + c_ * (r * .85 + .010), c_, [(-.004, r * .42), (.006, r * .42)], 9), 1)] + [(*torno(p + c_ * (r * 1.02 + .016) + l_ * a + o * b, un(o + c_ * .6 + l_ * a * 8), [(-.003, .013), (.003, .013)], 9), 1) for a, b in ((-.012, .006), (.010, -.004), (.002, .014))], [cou, our], {PE: .85, "thigh_l" if p[0] > 0 else "thigh_r": .15}, True)
for i, g_ in enumerate((-126, -118, -111)): p, l_, c_, o = base_local(g_, .915, .050); peca("chave%d" % i, [torno(p + c_ * .022, l_ + o * .3, [(-.004, .012), (.004, .012)], 8), tubo([p + c_ * .012, p - c_ * .040 - l_ * .004 * i], [.005], 5), caixa(p - c_ * .034 + o * .008, (l_, o, c_), (.003, .009, .008), .2)], our, {PE: .85, "thigh_r": .15}, True)
# ---------------------------------------------------------------- manto de sombra: um pano fundo rasgado, um peitilho e tentáculos que se mexem sozinhos
casca("ombros", "Corpo", lambda P, o: (np.isin(o, (ES, "clavicle_l", "clavicle_r", "neck_01")) | (np.isin(o, ("upperarm_l", "upperarm_r")) & (np.abs(P[:, 0]) < .265))) & (P[:, 2] > 1.335) & (P[:, 2] < 1.500), lambda P: .022 + .006 * np.abs(np.sin(P[:, 0] * 46 + P[:, 1] * 18)), sob, apara=8)
OMB = lambda p: {ES: .70, "clavicle_l": .30 * float(suave(-.12, .12, p[0])), "clavicle_r": .30 * float(1 - suave(-.12, .12, p[0]))}
def rasga(us, n, f0, f1, sem):
    """farrapos: cortes fundos entre tiras que terminam em ponta"""
    g = np.random.default_rng(sem); f = 1 - .03 * np.abs(np.sin(us * 3.1))
    for c, w, k in zip(np.linspace(us[0] + .3, us[-1] - .3, n) + g.uniform(-.2, .2, n), g.uniform(.16, .42, n), g.uniform(f0, f1, n)): f = f - k * np.clip(1 - np.abs(us - c) / w, 0, 1) ** .8
    return f
NL, NC = 13, 13; G = [[elipse(g_, 1.448 - 1.02 * q, I(q, [0, .16, 1], [.205, .262, .325]) * (1 + .07 * q * math.sin(math.radians(g_) * 9)), I(q, [0, .16, 1], [.135, .172, .300]) * (1 + .09 * q * math.sin(math.radians(g_) * 9)), -.012) for g_ in np.linspace(2, 184, NC)] for q in np.linspace(0, 1, NL)]
pano("manto", G, ES, OMB, [1, .9, .10, .012] + [0] * (NL - 4), folga=.030, vento=.80, bate=("tronco", "pernas"), peso=2.2, dobra=.07, dentro=.30, inercia=.16); us = np.linspace(0, NC - 1, 121); fm = rasga(us, 9, .16, .42, 5)
veste("manto", "manto", np.tile(us, (84, 1)), np.linspace(0, 1, 84)[:, None] * fm * (NL - 1), .010, [sob, esc, vio], 0, 1, 2, pinta_=lambda u, q: int(q / (NL - 1) / max(.3, float(I(u, us, fm))) > .945) * 2)
NL, NC = 7, 8; G = [[elipse(g_, 1.424 - .33 * q, I(q, [0, .3, 1], [.200, .238, .215]), I(q, [0, .3, 1], [.150, .176, .172]), -.022) for g_ in np.linspace(-164, -16, NC)] for q in np.linspace(0, 1, NL)]
pano("peitilho", G, ES, OMB, [1, .70, .20, .05, .01, 0, 0], folga=.040, vento=.9, bate=("tronco",), peso=1.2, dobra=.08, dentro=.22, inercia=.26); u2 = np.linspace(0, NC - 1, 71); fp = rasga(u2, 7, .20, .55, 11) * (1 - .22 * np.sin(np.linspace(0, math.pi, 71)))
veste("peitilho", "peitilho", np.tile(u2, (36, 1)), np.linspace(0, 1, 36)[:, None] * fp * (NL - 1), .010, [sob, esc], 0, 1, 0); T = []
for i, (g_, c) in enumerate(((28, .82), (52, .98), (74, 1.04), (96, 1.06), (118, 1.04), (142, .98), (166, .84))):
    a = elipse(g_, 1.36, .245, .165, -.012); d = un(a * [1, 1, 0]); w = un(np.cross(Z_, d)) * (.05 * math.sin(i * 2.1)); T.append((cubica(a, a + d * .055 - Z_ * c * .30, a + d * .110 - Z_ * c * .66 + w, a + d * .200 - Z_ * c - w, 16), [.026, .036, .038, .032, .024, .015, .008, .002], 7, .34, np.cross(Z_, d)))
fios("tentaculos", T, sob, osso=ES, linhas=8, prende=(1, .30, .070, .022, .010, .006, .004, .003), vento=1.1, peso=.75, ponta=(vio, .70), onda=.055, cai=1.4)
# ---------------------------------------------------------------- braços enfaixados, braçadeira com lâmina de cotovelo e anel de ouro
for l, s in (("l", 1), ("r", -1)):
    a_, ua = "lowerarm_" + l, "upperarm_" + l; G, cc = membro(C.corpo, a_, .22, .90, -180, 180, .015, 25, 6, perfil=[.8, 1.1, 1.15, 1.1, 1., .8]); peca("bracal" + l, fora_de(G, cc, .010), cou, a_, True); BB = bvh("bracal" + l)
    for i, x in enumerate((.22, .80)): anel_perna("aro%d%s" % (i, l), a_, x, x + .07, .006, pra, BB)
    for i, x in enumerate((.34, .48, .62)): anel_perna("tira%d%s" % (i, l), a_, x, x + .045, .007, fai, BB)
    a0, a1 = h(a_), t(a_); fa = un(a1 - a0); o = un(np.cross(fa, Z_)); o = o * (1 if o[0] * s > 0 else -1); p = a0 + fa * .080 + o * .048
    peca("cotoveleira" + l, tubo(cubica(p + fa * .050, p + o * .022 - fa * .010, p + o * .040 - fa * .080, p + o * .030 - fa * .175, 10), [.014, .024, .022, .015, .002], 6, .32, np.cross(fa, o)), pra, a_, True)
    for i, x in enumerate((.46, .60, .74)): anel_perna("faixa%d%s" % (i, l), ua, x, x + .085, .010 + .002 * (i % 2), fai)
# ---------------------------------------------------------------- duas adagas curvas: cabo na palma, lâmina que acerta o golpe
for l in "rl":
    pc, la, fr, pa = pega(l, ESC, (52, 135, 200)); b_ = "i_adaga_" + l; osso_arma(pc, "hand_" + l, b_); so = solta(b_, l); d = un(la + fr * .16); n_ = np.cross(d, fr); g0 = pc + so
    CV = cubica(g0 + d * .058, g0 + d * .130 - fr * .010, g0 + d * .215 + fr * .006, g0 + d * .300 + fr * .052, 12); peca("adaga_" + l, [(*tubo(CV, [.017, .021, .023, .021, .015, .001], 6, .34, fr), 0), (*tubo([g0 - d * .060, g0 + d * .050], [.0125, .0145, .0125], 8), 1), (*bola(g0 - d * .066, (.018, .018, .018), 8, 6), 2), (*tubo([g0 + d * .054 - fr * .046 + d * .014, g0 + d * .054, g0 + d * .054 + fr * .046 - d * .006], [.006, .011, .006], 6), 2)], [pra, cou, our], b_, True)
    osso_arma(CV[8], b_, "arma" if l == "r" else "arma_l")
    gr = {"r": (("jab", 8, (3, 5), 60), ("special", 20, (9, 11), 40)), "l": (("cross", 13, (4, 6), 62), ("crouch_punch", 7, (2, 4), 60), ("jump_punch", 8, (3, 6), 56), ("kick_round", 16, (6, 9), 44))}[l]
    for ac, n, (i0, i1), k in gr: q = np.arange(n); torce_em("hand_" + l, np.cross(la, fr), ac, k * np.clip(np.minimum((q - i0 + 2) / 2, (i1 + 2 - q) / 2), 0, 1) * (q > 0) * (q < n - 1))
# ---------------------------------------------------------------- pernas: calça justa com tiras, joelheira mole e bota de pano enfaixada
for l in "lr": casca("bota" + l, "Corpo", lambda P, o, l=l: np.isin(o, ["foot_" + l, "ball_" + l]) | ((o == "calf_" + l) & (P[:, 2] < .400)), lambda P: I(P[:, 2], [0, .10, .30, .40], [.009, .010, .012, .018]), cou, apara=12)
bota(cou, esc, pra, .41); BT = bvh("Corpo", "botal", "botar")
for l, s in (("l", 1), ("r", -1)):
    ca, th = "calf_" + l, "thigh_" + l
    for i, x in enumerate((.26, .38, .50, .62, .74, .86)): anel_perna("faixa_b%d%s" % (i, l), ca, x, x + .060, .007 + .002 * (i % 2), fai, BT)
    for i, (x, w) in enumerate(((.24, .055), (.46, .055))): anel_perna("tira_c%d%s" % (i, l), th, x, x + w, .008, cou); G, cc = membro(C.corpo, th, x, x + w, 52, 88, .020, 5, 3); c0 = G.mean((0, 1)); w_ = c0 - cc.mean((0, 1)); peca("fiv%d%s" % (i, l), caixa(c0, (np.cross(Z_, w_), w_, Z_), (.017, .006, .017), .3), our, th, True)
    fita("liga" + l, [no(th, x, g_, .12) for x, g_ in ((.26, 40), (.36, 62), (.48, 40))], .008, cou, e=.007, esp=.007, pesos=th, fina=(1, 1, 1)); placa_membro("joelho" + l, ca, -.10, .15, -66, 66, .010, [cou, pra], esp=.012, perfil=[.5, 1.4, 2.0, 2.0, 1.3, .6], solto={ca: .55, th: .45})
M.cfg.update({"sobre_braco": ["peitilho"], "solta_da_mao": ["manto"], "mao_encosta_em": ["crouch", "getup"], "cauda": {"manto": ["crouch_kick"]}, "raios": {"quadril": (.148, .136), "barriga": (.130, .130), "peito": (.165, .128), "thigh_": (.112, .090), "calf_": (.084, .074), "foot_": (.066, .056), "upperarm_": (.080, .070), "lowerarm_": (.072, .064)}, "vento": {"idle": [0, 1.0, .1], "victory": [0, 1.7, .4], "intro": [0, 1.8, .4]}}); salva(sai)
