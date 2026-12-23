"""KESSA, a caçadora de runas. Fica o que é dela (elmo de aço com o aro de cobre e a runa em C, trança branca, capa marrom, manopla de tambor com gancho).
Muda: o elmo abre e o rosto aparece, com olho de verdade; o aro vira um C que nasce na testa e morre na nuca, sem riscar a cara; capa, trança, mechas e
panos da cintura têm física; o gancho fica na frente do punho, acerta o soco e some da manopla enquanto a corrente está no ar.
uso: python kessa.py <kessa.blend> <saida.blend>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from irmas import *
import irmas
from gigantes import lisa, fita, no
ent, sai = sys.argv[1:3]; ESC = 1.24; abre(ent, "kessa"); tira(*[o.name for o in D if o.type == "MESH" and o.name not in ("Corpo", "botal", "botar")]); irmas.CR = CR = V(0, -.045, 1.645); CRN = (V(0, -.050, 1.632), .080)
alisa("Corpo", lambda P: (P[:, 1] < -.095) & (P[:, 2] > 1.20) & (P[:, 2] < 1.380) & (np.abs(P[:, 0]) < .140), 40); apoio(ESC, {"thigh": 1.05, "upperarm": 1.05, "calf": 1.03}); C.R = Rosto("Corpo", eixo_y=-.045, z_olho=1.6105, tapa=.009); rg = np.random.default_rng(8)
for m in list(bpy.data.materials): m.name = "antigo_" + m.name
pele = mat("pele", (.30, .16, .10)); cab = mat("cabelo", (.85, .82, .80)); aco = mat("aco", (.55, .60, .68)); fer = mat("ferro", (.12, .13, .17)); cob = mat("cobre", (.70, .38, .20)); cou = mat("couro", (.20, .11, .08)); cap = mat("capa", (.40, .23, .14)); fra = mat("franja", (.82, .72, .52)); cal = mat("calca", (.20, .19, .25)); tun = mat("tunica", (.13, .11, .20)); run = mat("runa", (.20, .55, 1.), 3.)
bra = mat("olho", (.95, .95, .97)); iri = mat("iris", (.12, .48, .95)); esc = mat("escuro", (.03, .02, .03)); sbr = mat("sobrancelha", (.60, .57, .58)); boc = mat("boca", (.42, .17, .16))
def cor_corpo(c, d):
    if d in ("head", "neck_01"): return 0
    if d[:4] in MAO: return 0 if DEDO(d) and d[-1] == "l" else 3
    return 2 if d[:4] in ("thig", "calf", "foot", "ball", "pelv") else 1
pinta("Corpo", [pele, tun, cal, cou], cor_corpo); rosto(bra, iri, esc, sbr, None, boc, boca_z=1.545)
PE, S1, S2, ES = "pelvis", "spine_01", "spine_02", "spine_03"; PT = pele_de("Corpo", mistura=({ES: 1.}, .35)); BA = pele_de("Corpo", mistura=({S1: .5, PE: .5}, .35))
# ---------------------------------------------------------------- elmo aberto: calota com faceira, aro de cobre em C e runa acesa de cada lado
HC = V(0, -.054, 1.640)
def em(az, el, e=0.): a, q = math.radians(az), math.radians(el); d = V(math.sin(a) * math.cos(q), -math.cos(a) * math.cos(q), math.sin(q)); return HC + d * (V(.094, .116, .104) + e)
LB = lambda az: float(I(abs(az), [0, 34, 50, 62, 78, 100, 140, 180], [17, 16, 9, -32, -46, -42, -36, -38]))
AZ = np.linspace(-180, 180, 49); peca("elmo", fora_de([[em(az, LB(az) + (88 - LB(az)) * v) for az in AZ] for v in np.linspace(1, 0, 10)], HC, .012), aco, "head", True)
peca("elmo_b", tubo([em(az, LB(az), .007) for az in AZ], [.0095], 7), cob, "head", True); peca("elmo_c", tubo([em(0, e, .010) for e in np.linspace(20, 90, 9)] + [em(180, e, .010) for e in np.linspace(82, -20, 12)], [.012], 6, .6), cob, "head", True)
peca("elmo_t", fora_de(lisa([[em(az, 17 + k + 5 * max(0, 1 - abs(az) / 26), .014) for az in np.linspace(-58, 58, 15)] for k in (13, 7, 1)], 1), HC, .010), aco, "head", True)      # viseira levantada: uma testeira mais grossa
for s in (1, -1): peca("runa_c%d" % s, tubo([em(s * (100 + 24 * math.cos(q)), 16 + 25 * math.sin(q), .016) for q in np.radians(np.linspace(48, 312, 15))], [.0095], 6), run, "head", True); peca("pino%d" % s, bola(em(s * 100, 16, .014), (.012, .012, .012), 8, 6), cob, "head", True)
AC, AR_ = HC + V(0, .024, .030), .188; ar = lambda q, r=AR_: AC + V(0, -math.cos(math.radians(q)) * r, math.sin(math.radians(q)) * r)
peca("aro", [(*tubo([ar(q) for q in np.linspace(38, 214, 27)], [.0135], 8), 0)] + [(*tubo([ar(q, .088), ar(q)], [.011, .008], 6), 0) for q in (72, 128, 186)] + [(*bola(ar(q), (.021, .027, .027), 9, 7), 1) for q in (38, 128, 214)], [cob, run], "head", True)
# ---------------------------------------------------------------- cabelo branco: franja debaixo da testeira, mechas na frente da orelha e trança nas costas
peca("franja", [tubo([cranio(a, 32, .010)[0], cranio(a + d * .5, 19, .020)[0], cranio(a + d, f, .013)[0]], [.013, .015, .003], 6, .6) for a, d, f in ((-46, -10, -14), (-34, -8, 2), (-22, -6, 6), (-10, 6, 9), (4, 8, 7), (18, 8, 6), (32, 9, 2), (46, 10, -14))], cab, "head", True); H = []
for s in (-1, 1):
    for az, c, r in ((54, .29, .0135), (60, .24, .0115)): p, d = cranio(s * az, 2, .012); H.append((cubica(p, p + V(s * .016, -.010, -.060), p + V(s * .018, -.012, -c * .6), p + V(s * .008, -.004, -c), 12), [r * .7, r, r * 1.05, r, r * .75, .003], 7, .8, None))
MP = (1, .30, .09, .030, .016, .010); fios("mechas", H, cab, linhas=6, prende=MP, bola_=CRN, vento=.6, peso=1.2)
def anel(p, k, r=.0165): p = np.asarray(p); i = min(len(p) - 2, max(1, int(round(k * (len(p) - 1))))); q = [(-.012, r * .8), (-.008, r), (.008, r), (.012, r * .8)]; P, F = torno(p[i], un(p[i + 1] - p[i - 1]), q, 8); return dict(p=p, V=P, F=F, u=[k] * len(P))
fios("contas", [anel(H[0][0], .60), anel(H[2][0], .60)], cob, linhas=6, prende=MP, bola_=CRN, vento=.6, peso=1.2)
TP = cubica(V(-.010, .048, 1.592), V(-.018, .135, 1.575), V(-.034, .195, 1.42), V(-.040, .205, 1.090), 16); TR = (1, .45, .14, .040, .018, .010, .007, .005)
fios("tranca", [tranca(TP, [.024, .033, .033, .030, .024, .016], 6)], cab, linhas=8, prende=TR, bola_=CRN, vento=.5, peso=1.4); fios("tranca_a", [anel(TP, .55, .034), anel(TP, .94, .026)], cob, linhas=8, prende=TR, bola_=CRN, vento=.5, peso=1.4)
fios("tranca_p", [dict(p=TP, V=np.vstack([q[0] for q in PP]), F=[tuple(i + 24 * k for i in f) for k, q in enumerate(PP) for f in q[1]], u=[1.] * 24 * len(PP)) for PP in [[tubo([TP[-1] + V(x, y, .01), TP[-1] + V(x * 1.8, y * 1.8, -.030), TP[-1] + V(x * 1.2, y * 1.2, -.075)], [.010, .012, .002], 8) for x, y in ((.008, 0), (-.008, 0), (0, .008), (0, -.008))]]], cab, linhas=8, prende=TR, bola_=CRN, vento=.5, peso=1.4)
# ---------------------------------------------------------------- roupa de baixo: manga com prega e calça folgada que afunila na bota
casca("manga", "Corpo", lambda P, o: np.isin(o, ("upperarm_l", "upperarm_r", "lowerarm_l", "lowerarm_r")) | (np.isin(o, ("clavicle_l", "clavicle_r")) & (np.abs(P[:, 0]) > .13)), lambda P: .009 + .007 * np.abs(np.sin(P[:, 2] * 52 + P[:, 0] * 18)), tun, apara=8)
casca("calcas", "Corpo", lambda P, o: (np.isin(o, (PE, "thigh_l", "thigh_r")) & (P[:, 2] < 1.01)) | (np.isin(o, ("calf_l", "calf_r")) & (P[:, 2] > .345)), lambda P: I(P[:, 2], [.35, .45, .60, .85, 1.0], [.006, .020, .030, .022, .010]) + .006 * np.abs(np.sin(P[:, 2] * 64 + P[:, 0] * 22)), cal, apara=10)
# ---------------------------------------------------------------- couraça com quina no meio, friso de cobre e runa no peito; barriga em lâminas
G = lisa([[tronco(g_, z, .022 + .016 * max(0, 1 - abs(g_ + 90) / 46)) for g_ in np.linspace(-180, 180, 41)] for z in np.linspace(1.392, 1.165, 12)], 3, True); peca("couraca", fora_de(G, V(0, -.03, 1.27), .014), aco, PT, True); casca("ombros", "Corpo", lambda P, o: np.isin(o, (ES, "clavicle_l", "clavicle_r", "neck_01")) & (P[:, 2] > 1.360) & (P[:, 2] < 1.475) & (np.abs(P[:, 0]) < .185), .018, aco, apara=10); BC = bvh("couraca")
peca("friso", fora_de(lisa(cinta(1.150, 1.184, .032), 3, True), V(0, -.03, 1.17), .014), cob, PT, True)
for s in (1, -1): fita("friso_p%d" % s, [tronco(-90 + s * a, z, .05) for a, z in ((74, 1.372), (58, 1.300), (34, 1.262), (6, 1.248))], .011, cob, B=BC, e=.007, esp=.012, pesos=PT, fina=(1, 1, 1, 1))
glifo = lambda nome, L, B, ps, w=.010: [fita("%s_%d" % (nome, i), q, w, run, B=B, e=.008, esp=.010, pesos=ps, fina=(1, 1, 1, 1)) for i, q in enumerate(L)]
GP = lambda g0, z0, L: [[tronco(g0 + a, z0 + b, .05) for a, b in q] for q in L]
glifo("runa_p", GP(-126, 1.335, (((0, .030), (0, -.050)), ((-13, .008), (0, .034), (13, .008)))), BC, PT); glifo("runa_q", GP(-52, 1.335, (((0, .030), (0, -.045)), ((0, .010), (12, -.012), (0, -.030)))), BC, PT)
for i, (z0, z1, e, m) in enumerate(((1.098, 1.158, .016, fer), (1.046, 1.106, .021, aco), (.998, 1.054, .026, fer))): peca("lamina%d" % i, fora_de(lisa(cinta(z0, z1, e), 3, True), V(0, -.03, z0), .012), m, BA, True)
CI = {PE: .8, S1: .2}; peca("cinto", fora_de(lisa(cinta(.950, 1.004, .040), 4, True), V(0, -.03, .98), .016), cou, CI, True); p, l_, c_, o = base_local(-90, .978, .058); peca("fivela", [(*torno(p, o, [(-.012, .040), (.002, .043), (.010, .032)], 10, l_), 0), (*torno(p + o * .010, o, [(-.004, .020), (.006, .018), (.008, .004)], 6, l_), 1)], [cob, run], CI, True)
# ---------------------------------------------------------------- gola de lã crua, presilhas e capa curta de caça
TU = []
for j in range(3):
    for i in range(20): a = 2 * math.pi * (i + .5 * j) / 20; d = V(math.cos(a), math.sin(a), 0); c = V(math.cos(a) * (.100 + .022 * j), -.014 + math.sin(a) * (.090 + .019 * j), 1.484 + .030 * math.sin(a) - .026 * j); k = rg.uniform(.85, 1.2); TU.append(tubo([c - d * .012, c + d * .024 * k + Z_ * .006, c + d * .046 * k - Z_ * .036 * k], [.026, .031, .012], 6, .8))
peca("la", TU, fra, {ES: .85, "neck_01": .15}, True)
for s in (1, -1): p, l_, c_, o = base_local(-90 + s * 40, 1.392, .050); peca("presilha%d" % s, [(*torno(p, o, [(-.016, .026), (.004, .029), (.012, .020)], 10, l_), 0), (*bola(p + o * .012, (.012, .012, .012), 8, 6), 1)], [cob, run], PT, True)
OMB = lambda p: {ES: .74, "clavicle_l": .26 * float(suave(-.12, .12, p[0])), "clavicle_r": .26 * float(1 - suave(-.12, .12, p[0]))}
def rasga(us, n, fundo, sem):
    g = np.random.default_rng(sem); f = 1 - .02 * np.abs(np.sin(us * 3.1))
    for c, w, k in zip(np.linspace(us[0] + .3, us[-1] - .3, n) + g.uniform(-.2, .2, n), g.uniform(.10, .30, n), g.uniform(.04, fundo, n)): f = f - k * np.clip(1 - np.abs(us - c) / w, 0, 1)
    return f
NL, NC = 13, 11; G = [[elipse(g_, 1.452 - .87 * q, I(q, [0, .2, 1], [.176, .225, .285]) * (1 + .06 * q * math.sin(math.radians(g_) * 9)), I(q, [0, .2, 1], [.124, .160, .270]) * (1 + .08 * q * math.sin(math.radians(g_) * 9)), -.012) for g_ in np.linspace(18, 170, NC)] for q in np.linspace(0, 1, NL)]
pano("capa", G, ES, OMB, [1, .9, .10, .012] + [0] * (NL - 4), folga=.030, vento=.8, bate=("tronco", "pernas"), peso=1.9, dobra=.07, dentro=.30, inercia=.20); us = np.linspace(0, NC - 1, 97)
veste("capa", "capa", np.tile(us, (72, 1)), np.linspace(0, 1, 72)[:, None] * rasga(us, 11, .12, 5) * (NL - 1), .012, [cap, fra, cou], 0, 2, 0, pinta_=lambda u, q: int(.80 < q / (NL - 1) < .85))
# ---------------------------------------------------------------- ombreiras de três lâminas, com friso de cobre; a do lado da câmera tem runa
for l, s in (("l", 1), ("r", -1)):
    u = "upperarm_" + l; f = un(V(s * .80, 0, .60)); W = {"clavicle_" + l: .45, u: .55}; c_ = h(u) + f * .010; peca("ombreira" + l, torno(c_, f, [(-.040, .100), (-.010, .106), (.022, .100), (.050, .080), (.070, .050), (.080, .012)], 18, Y_), aco, W, True); peca("ombreira_f" + l, torno(c_, f, [(-.052, .100), (-.048, .109), (-.034, .110), (-.030, .102)], 18, Y_), cob, W, True)
    for i, (s0, s1, e) in enumerate(((.24, .46, .030), (.42, .62, .024))): G, cc = membro(C.corpo, u, s0, s1, -100, 100, e, 13, 4, V(s, 0, .5), [.9, 1.1, 1.2, 1.1]); peca("lame%d%s" % (i, l), fora_de(G, cc, .012, 0, 0, 1), [aco, cob], u, True)
    BO = bvh("ombreira" + l); e1 = un(np.cross(f, Y_)); e1 = e1 * (1 if e1[2] < 0 else -1); g = lambda x, y: c_ + f * .060 + Y_ * x + e1 * y; glifo("runa_o" + l, [[g(-.034, .014), g(0, .046), g(.034, .014)], [g(0, .046), g(0, -.020)]], BO, lambda p, W=W: W)
# ---------------------------------------------------------------- braço livre: braçadeira de couro; mãos fechadas em punho
pega("l", ESC, (68, 150, 215)); pega("r", ESC, (68, 150, 215)); a_ = "lowerarm_l"; G, cc = membro(C.corpo, a_, .18, .95, -180, 180, .018, 25, 6, perfil=[.8, 1.1, 1.1, 1., 1., 1.2]); peca("bracal", fora_de(G, cc, .010), cou, a_, True); BB = bvh("bracal")
for i, x in enumerate((.18, .52, .86)): anel_perna("aro_b%d" % i, a_, x, x + .08, .007, cob if i != 1 else aco, BB)
# ---------------------------------------------------------------- manopla de tambor: a corrente enrola nele e termina no gancho, na frente do punho
a_ = "lowerarm_r"; a0, a1 = h(a_), t(a_); fa = un(a1 - a0); L = np.linalg.norm(a1 - a0); n = un(np.cross(fa, Z_)); n = n * (1 if n[0] < 0 else -1); u = np.cross(n, fa); u = u * (1 if u[2] > 0 else -1)
G, cc = membro(C.corpo, a_, .06, .98, -180, 180, .022, 21, 8, perfil=[1.2, 1.2, 1.1, 1., .95, 1., 1.2, 1.7]); peca("manopla", fora_de(G, cc, .012), aco, a_, True); BB = bvh("manopla")
for i, x in enumerate((.06, .90)): anel_perna("aro_m%d" % i, a_, x, x + .09, .006, cob, BB)
DC = a0 + fa * L * .44 + n * .034 + u * .066; disco = lambda k, r: torno(DC + n * k, n, [(-.009, r * .92), (-.005, r), (.005, r), (.009, r * .92)], 20, u)
peca("tambor", [(*disco(-.036, .084), 0), (*disco(.036, .088), 0), (*torno(DC, n, [(-.034, .054), (.034, .054)], 14, u), 1), (*torno(DC + n * .046, n, [(-.004, .064), (.006, .062), (.007, .044), (.002, .042)], 20, u), 2), (*torno(DC + n * .046, n, [(-.002, .042), (.012, .036), (.018, .022), (.020, .006)], 12, u), 0)] + [(*bola(DC + n * k + (u * math.cos(q) + fa * math.sin(q)) * .066, (.0105, .012, .015), 6, 5, (n, u * math.cos(q) + fa * math.sin(q), fa * math.cos(q) - u * math.sin(q))), 1 if (i + j) % 2 else 3) for j, k in enumerate((-.018, 0, .018)) for i, q in enumerate(np.arange(14) * 2 * math.pi / 14 + .2 * j)], [cob, fer, run, aco], a_, True)
peca("berco", [caixa(DC - u * .058 + n * k, (n, fa, u), (.009, .034, .040), .3) for k in (-.036, .036)], fer, a_, True)
fr, la, pa = eixos_mao("r"); mb = (h("middle_01_r") + h("ring_01_r")) / 2 - pa * .026; hw = h("hand_r"); CP = cubica(DC + u * .066 + fa * .030, DC + u * .064 + fa * .085, hw - pa * .055, mb - fr * .035 - pa * .008, 11)
peca("elos", [(*bola(CP[i], (.0085, .0115, .0135) if i % 2 else (.0115, .0085, .0135), 6, 5, (np.cross(un(CP[min(i + 1, 10)] - CP[max(i - 1, 0)]), u), u, un(CP[min(i + 1, 10)] - CP[max(i - 1, 0)]))), i % 2) for i in range(11)], [aco, fer], [a_] * 7 + ["hand_r"] * 4, True)
osso_arma(mb, "hand_r", "i_gancho"); GA = [(*torno(mb - fr * .036, fr, [(0, .013), (.008, .020), (.052, .021), (.062, .012)], 8), 1), (*torno(mb - fr * .010, fr, [(0, .021), (.004, .026), (.012, .026), (.016, .021)], 8), 2), (*bola(mb + fr * .044, (.016, .016, .016), 8, 6), 3)]
for q in (90, 205, 335): dr = la * math.cos(math.radians(q)) - pa * math.sin(math.radians(q)); GA.append((*tubo(cubica(mb + fr * .016, mb + fr * .046 + dr * .062, mb + fr * .100 + dr * .066, mb + fr * .128 + dr * .010, 9), [.012, .014, .013, .009, .002], 6), 0))
peca("gancho", GA, [aco, fer, cob, run], "i_gancho", True); osso_arma(mb + fr * .112, "hand_r"); aparece("i_gancho", menos={"corrente": [5, 7], "corrente_puxa": [0, 7], "corrente_volta": [0, 4]})
# ---------------------------------------------------------------- pernas: coxote com runa, joelheira, bota com dobra de lã e caneleira
bota(cou, esc, cob, .40); BT = bvh("Corpo", "calcas", "botal", "botar")
for l, s in (("l", 1), ("r", -1)):
    th, ca = "thigh_" + l, "calf_" + l; placa_membro("coxote" + l, th, .22, .66, -72, 84, .014, [aco, cob], B=BT, esp=.014, perfil=[.8, 1.2, 1.4, 1.4, 1.2, .8]); BX = bvh("coxote" + l)
    for i, x in enumerate((.30, .55)): anel_perna("correia%d%s" % (i, l), th, x, x + .050, .012, cou, BT)
    glifo("runa_t" + l, [[no(th, x, g_, .16) for x, g_ in q] for q in (((.29, 52), (.42, 30), (.44, 66), (.59, 44)),)], BX, th, .011)
    placa_membro("joelho" + l, ca, -.13, .15, -72, 72, .016, [aco, cob], B=BT, esp=.014, perfil=[.5, 1.3, 1.9, 1.9, 1.3, .6], solto={ca: .55, th: .45})
    placa_membro("canela" + l, ca, .30, .76, -58, 58, .012, [aco, cob], B=BT, esp=.012, perfil=[1.1, 1.3, 1.2, 1.1, 1., .8]); G, cc = membro(BT, ca, .19, .28, -180, 180, .016, 25, 3)
    peca("dobra" + l, [tubo([G[0][i] - Z_ * .004, G[1][i] + un(G[1][i] - cc[1][i]) * .010, G[2][i] - Z_ * .014 * rg.uniform(.7, 1.4)], [.012, .016, .004], 6) for i in range(0, 24)], fra, ca, True)
# ---------------------------------------------------------------- cintura: panos com runa bordada, coxotes de quadril e tabuinhas de runa caçada
def coxas(p): k = float(1 - suave(.74, .97, p[2])) * .80; s = float(suave(-.07, .07, p[0])); return {PE: 1 - k, "thigh_l": k * s, "thigh_r": k * (1 - s)}
for i, (g0, larg, comp) in enumerate(((-90, 21, .43), (90, 30, .40))):
    NL, NC = 8, 4; nome = "saiote_%d" % i; G = [[elipse(g0 + larg * x, .966 - comp * q, .188 + .070 * q, .152 + .080 * q, -.022) for x in np.linspace(-1, 1, NC)] for q in np.linspace(0, 1, NL)]; pano(nome, G, PE, coxas, [1, .42, .12, .04, .01, 0, 0, 0], folga=.030, vento=.8, bate=("tronco", "pernas"), peso=1.4, dobra=.11, dentro=.25); us = np.linspace(0, NC - 1, 25)
    veste(nome, nome, np.tile(us, (44, 1)), np.linspace(0, 1, 44)[:, None] * (1 - .13 * np.abs(us / (NC - 1) - .5) * 2) * (NL - 1), .010, [tun, fra, run], 0, 0, 1, pinta_=lambda u, q: (lambda x, k: 1 if k > .90 or abs(x) > .88 else 2 if .10 < abs(x) * .55 + abs(k - .60) < .19 else 0)(u / 3 * 2 - 1, q / 7))
for i, g0 in enumerate((-152, -28, 150, 30)): G = [[tronco(g0 + a, z, .044 + .020 * v) for a in np.linspace(-23 + 4 * v, 23 - 4 * v, 7)] for v, z in zip((0, .5, 1), (.968, .912, .852))]; peca("tasseta%d" % i, fora_de(lisa(G, 2), V(0, -.03, .91), .013, 0, 0, 1), [aco if i < 2 else cou, cob], {PE: .80, "thigh_l" if abs(g0) < 90 else "thigh_r": .20}, True)
for i, (g_, z) in enumerate(((-176, .900), (-198, .884), (-116, .896), (4, .894))): p, l_, c_, o = base_local(g_, z, .070); peca("tabua%d" % i, [(*caixa(p, (l_, o, c_), (.022, .009, .036), .35), 0), (*tubo([p + c_ * .034, p + c_ * .070 - o * .012], [.005], 5), 1), (*tubo([p + o * .011 - c_ * .020, p + o * .011 + c_ * .018, p + o * .011 + l_ * .011 + c_ * .004], [.0062], 5), 2)], [fer, cou, run], {PE: .80, "thigh_l" if p[0] > 0 else "thigh_r": .20}, True)
M.cfg.update({"raios": {"quadril": (.160, .148), "barriga": (.140, .140), "peito": (.168, .134), "thigh_": (.128, .102), "calf_": (.092, .080), "foot_": (.068, .058), "upperarm_": (.084, .074), "lowerarm_": (.080, .074)}, "vento": {"idle": [0, .9, .1], "victory": [0, 1.6, .3], "intro": [0, 1.6, .3]}}); perfil(.012); salva(sai)
