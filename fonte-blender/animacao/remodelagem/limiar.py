"""LIMIAR, a porta dourada. Da referência: gigante de ouro de peito nu, elmo com grandes chifres curvos, a listra preta em ômega no peito
e olho verde-água. O que já era dele ficou: a meia-lua com a joia no meio (a porta) e as argolas no pulso. Ele é todo dourado:
ouro polido no corpo, ouro velho nas peças e tecido de ouro; de escuro só o ômega e o fundo do olho.
uso: python limiar.py <limiar.blend> <saida.blend>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gigantes import *
ent, sai = sys.argv[1:3]; EM = 1.12; prepara("limiar", ent, EM)
our = mat("ouro", (.90, .62, .20)); vel = mat("velho", (.55, .34, .10)); obs = mat("obsidiana", (.08, .10, .20)); sal = mat("salto", (1., .86, .40), 4.); por = mat("portal", (.20, .90, .86), 4.); tec = mat("tecido", (.80, .52, .20)); esc = mat("escuro", (.03, .03, .07)); D["Corpo"].data.materials.clear(); D["Corpo"].data.materials.append(our)
# ---------------------------------------------------------------- rosto de estátua e elmo
alisa("Corpo", lambda P: (P[:, 2] > 1.69) & (P[:, 2] < 1.79) & (np.abs(P[:, 0]) > .066), 50); apoia(); fenda_olho((por, esc), t=(10, 47), alto=.0115, sobe=.008)
ang = lambda P: np.degrees(np.arctan2(np.abs(P[:, 0]), -(P[:, 1] + .065)))
casca("elmo", "Corpo", lambda P, o: (o == "head") & (P[:, 2] > 1.655) & ~((ang(P) < 58) & (P[:, 2] < 1.768 - .010 * np.cos(np.radians(ang(P) * 3)))), .012, vel, apara=26); BE = bvh("elmo", "Corpo")
def em(az, el, e): a, q = math.radians(az), math.radians(el); d = V(math.sin(a) * math.cos(q), -math.cos(a) * math.cos(q), math.sin(q)); x = BE.ray_cast(Vector(CR + d * .3), Vector(-d)); return np.array(x[0]) + d * e
TS = np.array([[em(az, I(abs(az), [0, 24, 44, 58, 68], [-3, 4, 3, -7, -24]) + k, .010) for az in range(-66, 67, 6)] for k in (6.5, 0, -6.5)])
for _ in range(3): TS[:, 1:-1] = TS[:, 1:-1] * .4 + .3 * (TS[:, 2:] + TS[:, :-2])      # tira o serrilhado da borda do elmo
peca("testeira", fora_de(TS, CR, .008), our, "head", True); fita("crista", [em(0, el, 0) for el in (4, 24, 46, 68)] + [em(180, el, 0) for el in (88, 66, 44, 22, 0)], .0160, our, B=BE, e=.004, esp=.012, pesos=lambda p: {"head": 1.}, fina=(.7, 1, 1, .7))
peca("joia_t", bola(em(0, 2, .006), (.013, .009, .017), 8, 6), por, "head")
# meia-lua: dois chifres grossos que quase se fecham em volta da joia, vistos de lado como uma porta redonda
CM = CR + V(0, .000, .245); RM = .150; pt = []; g0, g1 = -78, 62
for s in (1, -1):
    an = np.radians(np.linspace(g0 - 4, g1, 17)); P = np.array([CM + V(0, s * math.cos(a) * RM * (1 + .05 * math.sin(a)), math.sin(a) * RM * 1.06) for a in an]); pt.append((*tubo(P, [.030, .036, .036, .032, .024, .013, .0015], 10, .95, X_), 0))
    for k in (4, 7, 10): c = P[k]; d = un(P[k + 1] - P[k - 1]); r = I(k / 16, np.linspace(0, 1, 7), [.030, .036, .036, .032, .024, .013, .0015]); pt.append((*torno(c, d, [(-.009, r * .9), (-.007, r + .005), (.007, r + .005), (.009, r * .9)], 10, X_), 1))
peca("chifres", pt, [our, vel], "head", True); b0 = CM + V(0, 0, -RM * 1.06); peca("base", [(*torno(b0 + V(0, 0, -.030), Z_, [(-.030, .052), (-.022, .058), (.006, .046), (.030, .030)], 12), 1), (*torno(b0 + V(0, 0, -.052), Z_, [(-.008, .058), (-.005, .066), (.005, .066), (.008, .058)], 12), 0)], [our, vel], "head", True)
q = CM + V(0, 0, .010); P = [q + V(0, 0, .052), q - V(0, 0, .052)] + [q + V(math.cos(a) * .028, math.sin(a) * .034, 0) for a in np.arange(6) * math.pi / 3]; peca("joia", (np.array(P), [(0, 2 + i, 2 + (i + 1) % 6) for i in range(6)] + [(1, 2 + (i + 1) % 6, 2 + i) for i in range(6)]), sal, "head")
# ---------------------------------------------------------------- ômega de obsidiana no peito e nas costas
T = lambda g_, z: tronco(g_, z, 0.); PT = pele_de("Corpo")
def omega(nome, g0, z0, rg_, rz, w, m, e):
    A = np.radians(np.linspace(-62, 242, 15)); P = [T(g0 + math.cos(a) * rg_, z0 + math.sin(a) * rz) for a in A]; a0, a1 = A[0], A[-1]
    P = [T(g0 + rg_ * 1.55, z0 - rz * 1.12), T(g0 + rg_ * .85, z0 - rz * 1.18)] + P + [T(g0 - rg_ * .85, z0 - rz * 1.18), T(g0 - rg_ * 1.55, z0 - rz * 1.12)]; fita(nome, P, w, m, e=e, sub=3, esp=.007, pesos=PT, fina=(.5, 1, 1, 1, .5))
omega("omega", -90, 1.345, 46, .098, .0185, obs, .005); omega("omega_c", 90, 1.360, 44, .090, .0170, obs, .005); peca("joia_p", bola(T(-90, 1.350) + V(0, -.004, 0), (.022, .013, .030), 8, 6), por, {"spine_03": 1.})
# ---------------------------------------------------------------- ombreiras em duas lâminas, argolas-porta, luvas e botas de obsidiana
for l, s in (("l", 1), ("r", -1)):
    u, a, c = "upperarm_" + l, "lowerarm_" + l, "calf_" + l; LD = V(s, 0, .5)
    for nome, s0, s1, gr, e, m, pf, cl in (("ombro_b", .06, .46, 88, .018, vel, [1.2, 1.3, 1.3, 1.1, .9, .7], .15), ("ombro_a", -.16, .32, 92, .028, our, [.5, 1.2, 1.5, 1.5, 1.3, 1.1], .30)):
        G, c_ = membro(C.corpo, u, s0, s1, -gr, gr, e, 21, 6, LD, pf); peca(nome + l, fora_de(lisa(G, 8), c_, .015), m, {u: 1 - cl, "clavicle_" + l: cl}, True)
    casca("luva" + l, "Corpo", lambda P, o, l=l: np.isin(o, [b.name for b in M.arm.data.bones if b.name[:4] in MAO and b.name[-1] == l]) | ((o == "lowerarm_" + l) & ((P - h("lowerarm_" + l)) @ un(t("lowerarm_" + l) - h("lowerarm_" + l)) > .56 * np.linalg.norm(t("lowerarm_" + l) - h("lowerarm_" + l)))), .003, vel, apara=8)
    p, d = h(a), un(t(a) - h(a)); n = np.linalg.norm(t(a) - p); peca("punho" + l, torno(p, d, [(.50 * n, .048), (.52 * n, .058), (.60 * n, .057), (.62 * n, .046)], 14), our, a, True)
    q = p + d * n * .80; f = np.radians(np.linspace(0, 360, 25)); e1 = un(np.cross(d, Z_)); e2 = np.cross(d, e1); arg = lambda R_, r, ns: tubo([q + (e1 * math.cos(x) + e2 * math.sin(x)) * R_ for x in f], [r], ns, 1.35, d); peca("argola" + l, [(*arg(.094, .0125, 8), 0), (*arg(.079, .0055, 6), 1)], [our, sal], a, True)
    vira_palma(l)      # "pare": a mão erguida mostra a palma para quem vem
    for fd in ("index", "middle", "ring", "pinky"): b = fd + "_01_" + l; do = -eixos_mao(l)[2]; peca("no_%s%s" % (fd, l), bola(h(b) + do * .007, (.0110, .0115, .0110), 8, 6, (eixos_mao(l)[1], un(t(b) - h(b)), do)), our, {"hand_" + l: .5, b: .5}, True)
    casca("bota" + l, "Corpo", lambda P, o, l=l: np.isin(o, ["foot_" + l, "ball_" + l]) | ((o == "calf_" + l) & ((P[:, 2] < .285))), lambda P: I(P[:, 2], [0, .03, .10, .28], [.004, .010, .012, .010]), vel, apara=10); alisa("bota" + l, lambda P: P[:, 2] < .10, 30)
BB = bvh("botal", "botar", "Corpo")
for l in "lr":
    c = "calf_" + l; anel_perna("bota_t" + l, c, .47, .56, .016, our, BB); placa_membro("canela" + l, c, .50, .90, -40, 40, .012, our, B=BB, esp=.010, perfil=[1.5, 1.2, 1, 1, .9, .6])
    b0, b1 = h("ball_" + l), t("ball_" + l); f_ = un((b1 - h("foot_" + l)) * [1, 1, 0]); e_ = np.cross(Z_, f_); peca("bico" + l, bola(b0 * [1, 1, 0] + f_ * .030 + V(0, 0, .030), (.044, .064, .034), 12, 8, (e_, f_, Z_)), our, "ball_" + l, True)
# ---------------------------------------------------------------- cinturão e panos: avental na frente, cauda comprida atrás, lâminas curtas do lado
PE = ["pelvis", "thigh_l", "thigh_r"]; casca("sunga", "Corpo", lambda P, o: (np.isin(o, PE + ["spine_01"])) & (P[:, 2] > .875 + .55 * np.maximum(0, np.abs(P[:, 0]) - .06)) & (P[:, 2] < 1.075), .010, vel, apara=14); C.tr = so_tronco("Corpo", "sunga"); CI = {"pelvis": .7, "spine_01": .3}
peca("cinto", fora_de(lisa(cinta(1.010, 1.078, .024), 6, True), V(0, -.03, 1.04), .016), vel, CI)
for z0, z1 in ((1.070, 1.086), (1.002, 1.018)): peca("cinto_%d" % (z0 * 1000), fora_de(lisa(cinta(z0, z1, .034, k=2), 6, True), V(0, -.03, 1.04), .012), our, CI)
p, l_, c_, o = base_local(-90, 1.044, .036); peca("fivela", [(*torno(p, o, [(-.016, .046), (-.010, .054), (.008, .052), (.014, .040)], 14, l_), 0), (*torno(p + o * .012, o, [(0, .034), (.008, .028)], 12, l_), 1), (*bola(p + o * .020, (.013, .009, .020), 8, 6, (l_, o, c_)), 2)], [our, vel, por], CI, True)
def COX(p): k = float(1 - suave(.78, 1.00, p[2])) * .80; s = float(suave(-.09, .09, p[0])); return {"pelvis": 1 - k, "thigh_l": k * s, "thigh_r": k * (1 - s)}
def aba(nome, g_, meia, comp, NL, NC, peso, ponta):
    G = [[tronco(g_ + x * (1 + .10 * q), 1.018, .030) * V(1, 1, 0) + V(0, math.sin(math.radians(g_)) * .030 * q, 1.018 - comp * q) for x in np.linspace(-meia, meia, NC)] for q in np.linspace(0, 1, NL)]
    pano(nome, G, "pelvis", COX, [1, .40, .08, .02] + [0] * (NL - 4), folga=.022 if comp < .4 else .030, vento=.7, bate=("tronco", "pernas"), peso=peso, dobra=.16, dentro=.25); us = np.linspace(0, NC - 1, 25); m = (NC - 1) / 2; fim = 1 - ponta * np.abs(us - m) / m
    veste(nome, nome, np.tile(us, (30, 1)), np.linspace(0, 1, 30)[:, None] * fim * (NL - 1), .012, [tec, our, sal], 0, 0, 1, pinta_=lambda u, q, NC=NC, NL=NL: 1 if u < .32 or u > NC - 1.32 or q > (NL - 1) * (1 - ponta * abs(u - m) / m) - .75 else 2 if nome in ("avental", "cauda") and abs(u - m) < .22 and 1.0 < q < NL * .62 else 0)
aba("avental", -90, 34, .50, 9, 5, 1.8, .22); aba("cauda", 90, 46, .74, 12, 6, 1.7, .16); aba("lado_r", 178, 24, .30, 6, 4, 3.0, .30); aba("lado_l", 2, 24, .30, 6, 4, 3.0, .30)
M.cfg.update({"raios": {"quadril": (.165, .165), "barriga": (.155, .165), "peito": (.180, .125), "thigh_": (.122, .096), "calf_": (.098, .084), "foot_": (.074, .062), "upperarm_": (.085, .075), "lowerarm_": (.078, .064)},
    "vento": {"idle": [0, .9, 0], "intro": [0, 1.5, .4], "victory": [0, 1.6, .3], "limiar_queda": [0, .3, 3.4], "limiar_pouso": [0, .6, [2.2, .4, 0, 0]], "limiar_recolhe": [0, [.6, 1.6, .8], [0, .8, 1.4]]}}); salva(sai)
