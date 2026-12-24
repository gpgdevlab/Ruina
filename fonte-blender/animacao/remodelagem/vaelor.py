"""VAELOR, o herdeiro da fenda: cavaleiro de basalto rachado com lava por baixo. Fica o que é dele (cratera no alto do elmo, bocarra de presas acesa,
ombreira de vulcão, espada de energia). Muda o acabamento: placas de pedra lascada no lugar dos blocos, rachaduras que correm pelo corpo, olhos em
brasa acima da boca, mão que fecha no cabo e um tabardo queimado com física.
uso: python vaelor.py <vaelor.blend> <saida.blend>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import irmas
from gigantes import *
ent, sai = sys.argv[1:3]; ESC = 1.20; rg = np.random.default_rng(12); abre(ent, "vaelor"); tira(*[o.name for o in D if o.type == "MESH" and o.name not in ("Corpo", "cabo", "gume", "lamina")])
irmas.CR = CR = V(0, -.055, 1.765); alisa("Corpo", lambda P: (P[:, 1] < -.060) & (P[:, 2] < .080), 60); D["Corpo"].data.polygons.foreach_set("use_smooth", [True] * len(D["Corpo"].data.polygons))
for m in list(bpy.data.materials): m.name = "antigo_" + m.name
bas = mat("basalto", (.055, .05, .065)); cro = mat("crosta", (.20, .19, .23)); lav = mat("lava", (1., .16, .05), 3.); ene = mat("energia", (1., .75, .30), 4.); pan = mat("pano", (.34, .27, .26)); cou = mat("couro", (.22, .12, .08)); esc = mat("escuro", (.02, .015, .02))
D["Corpo"].data.materials.clear(); D["Corpo"].data.materials.append(bas); D["Corpo"].data.polygons.foreach_set("material_index", [0] * len(D["Corpo"].data.polygons))
def apoia(*m): C.corpo = bvh("Corpo", *m); C.tr = so_tronco("Corpo", *m)
apoia(); PE, S1, S2, ES = "pelvis", "spine_01", "spine_02", "spine_03"; PT = pele_de("Corpo", mistura=({ES: 1.}, .45)); BA = pele_de("Corpo", mistura=({S1: .5, S2: .5}, .4))
def lasca(G, f, sem):
    """borda irregular de pedra lascada: mexe só nas beiradas da grade"""
    g = np.random.default_rng(sem); G = np.array(G, float); m, n = G.shape[:2]; du = np.gradient(G, axis=1); dv = np.gradient(G, axis=0)
    for i in range(n): G[0, i] -= dv[0, i] * g.uniform(-f, f); G[-1, i] += dv[-1, i] * g.uniform(-f, f)
    for j in range(m): G[j, 0] -= du[j, 0] * g.uniform(-f, f); G[j, -1] += du[j, -1] * g.uniform(-f, f)
    return G
class Fora:
    """BVH que devolve sempre a normal para fora do corpo (as placas têm dois lados e o de dentro engana)"""
    def __init__(s, B, osso): s.B = B; s.a, s.c = (h(osso), t(osso)) if isinstance(osso, str) else (V(0, -.03, 0), V(0, -.03, 1))
    def find_nearest(s, p): q, n, i, d = s.B.find_nearest(p); e = un(s.c - s.a); x = np.array(q); f = x - s.a - e * ((x - s.a) @ e); return q, (n if np.array(n) @ f > 0 else -n), i, d
def racha(nome, P, w, osso, B, ramos=()):
    """rachadura acesa colada na pedra: linha quebrada que afina na ponta"""
    for k, q in enumerate([P, *ramos]): fita("%s_%d" % (nome, k), q, w * (.66 if k == 0 else .45), lav, B=Fora(B, osso), e=.006, sub=4, esp=.014, pesos=osso, fina=(.5, 1, 1, .9, .15))
# ---------------------------------------------------------------- elmo: crânio de pedra, testa em bico, bocarra acesa com presas e olhos em brasa
def em(az, el, e=0.): a, q = math.radians(az), math.radians(el); d = V(math.sin(a) * math.cos(q), -math.cos(a) * math.cos(q), math.sin(q)); return CR + d * V(.118, .134, .142) + d * e
G = [[em(az, el, .006 * math.sin(az * .21 + el * .13)) for az in range(-180, 181, 12)] for el in (62, 50, 36, 22, 8, -8, -24, -38)]; peca("elmo", [(p, [f for f in F_ if not any((v % 31 in range(11, 21)) and (v % 248) // 31 >= 3 for v in f)]) for p, F_, *_ in fora_de(G, CR, .012)], bas, "head")      # aberto na frente, onde fica a boca
peca("goela", bola(CR + V(0, -.012, -.046), (.112, .124, .070), 18, 10), lav, "head", True)      # brasa por trás da boca
BR = lisa([[CR + V(x * (1 - .10 * v), -.100 - .050 * (1 - (abs(x) / .118) ** 1.6) - .034 * v * (1 - abs(x) / .16), .078 - .040 * v + .030 * (abs(x) / .118) ** 1.4 * (.4 + v)) for x in np.linspace(-.118, .118, 11)] for v in (-.75, 0, .5, 1)], 1); peca("testa", fora_de(BR, CR + V(0, .05, -.05), .020), cro, "head")      # sobrancelha de pedra: em V, cara fechada
for s in (1, -1):
    peca("olho%d" % s, fora_de([[CR + V(s * x, y, z + dz) for x, y, z in ((.018, -.146, .020), (.048, -.140, .027), (.080, -.122, .040), (.106, -.088, .054))] for dz in (.013, -.013)], CR, .010), ene, "head")
    peca("maca%d" % s, fora_de(lasca([[CR + V(s * x, y, z + v) for x, y, z in ((.010, -.152, -.004), (.060, -.138, .002), (.104, -.092, .010), (.124, -.034, .018))] for v in (.010, 0, -.010)], .1, 3 + s), CR, .016), cro, "head")
    peca("lasca_n%d" % s, [tubo([CR + V(s * x, y, z), CR + V(s * x * 1.15, y + c * .6, z + c * .10), CR + V(s * x * 1.2, y + c, z + c * .34)], [w, w * .7, .003], 5) for x, y, z, c, w in ((.100, .040, .060, .110, .030), (.108, .050, .000, .100, .028), (.098, .060, -.060, .085, .024))], cro, "head")      # lascas viradas para trás: em pé pareciam orelha
    J = lisa([[CR + V(s * x, y, z) for x, y, z in L_] for L_ in (((.128, .030, -.040), (.126, -.040, -.084), (.098, -.112, -.100), (.050, -.156, -.104), (0, -.170, -.106)), ((.116, .030, -.090), (.112, -.036, -.130), (.088, -.102, -.146), (.044, -.142, -.150), (0, -.152, -.152)))], 1); peca("mandibula%d" % s, fora_de(J, CR + V(0, 0, -.06), .026), cro, "head")
DT = []
for x, c, w in ((.024, .058, .019), (.070, .052, .018), (.106, .040, .015)):
    for s in ((1, -1) if x else (1,)): y = -.152 + (x / .1) ** 2 * .062; DT.append((*tubo([CR + V(s * x, y, -.006 + x * .12), CR + V(s * x * .98, y - .006, -.006 + x * .12 - c * .6), CR + V(s * x * .95, y + .004, -.006 + x * .12 - c)], [w, w * .7, .0015], 5), 0))
for x, c, w in ((.046, .050, .017), (.092, .044, .016)):
    for s in (1, -1): y = -.156 + (x / .1) ** 2 * .062; DT.append((*tubo([CR + V(s * x, y + .008, -.112), CR + V(s * x, y - .004, -.112 + c * .6), CR + V(s * x * .97, y + .002, -.112 + c)], [w, w * .7, .0015], 5), 0))
peca("presas", DT, mat("presa", (.05, .045, .06)), "head")
BO = [CR + V(math.cos(a) * .100, .004 + math.sin(a) * .112, .142 + .022 * math.sin(a * 3 + 1.1)) for a in np.linspace(0, 2 * math.pi, 13)[:-1]]; peca("cratera_b", [caixa(p, (un((p - CR) * [1, 1, 0]), np.cross(Z_, un((p - CR) * [1, 1, 0])), Z_ + un((p - CR) * [1, 1, 0]) * -.35), (.028, .030 * rg.uniform(.80, 1.05), .044 * rg.uniform(.75, 1.25)), .45) for p in BO], cro, "head")
peca("cratera_l", [bola(CR + V(0, .004, .136), (.092, .102, .052), 14, 8)] + [tubo([CR + V(.128 * math.sin(math.radians(a)) * k, .004 - .142 * math.cos(math.radians(a)) * k, z) for k, z in ((.72, .186), (1.02, .160), (1.06, .110), (1.04, .110 - c))], [.022, .024, .019, .008], 6) for a, c in ((-62, .050), (-118, .085), (64, .06), (150, .08), (-158, .05), (112, .07))], lav, "head", True); peca("cratera_n", [torno(CR + V(.02 * math.cos(a), .004 + .02 * math.sin(a), .184), Z_, [(-.008, .034), (.004, .026), (.010, .006)], 6) for a in (0, 2.1, 4.2)], ene, "head")
peca("nuca", [fora_de(lasca([[CR + V(math.sin(math.radians(a)) * r, -math.cos(math.radians(a)) * r * 1.05 + .012 * j, z) for a in np.linspace(112, 248, 7)] for r, z in ((.128, -.02 - .05 * j), (.146, -.08 - .05 * j))], .25, 20 + j), CR, .014)[0] for j in range(3)], bas, {"head": .5, "neck_01": .5})
# ---------------------------------------------------------------- tronco: peitorais e placas de abdômen lascadas, com a fenda acesa no meio
casca("base", "Corpo", lambda P, o: np.isin(o, (PE, S1, S2, ES, "clavicle_l", "clavicle_r")) & (P[:, 2] > 1.02) & (P[:, 2] < 1.60) & (np.abs(P[:, 0]) < .22), .008, bas, apara=10); BB = bvh("Corpo", "base")
for s, l in ((1, "l"), (-1, "r")):
    q = lambda a: -90 + s * a; G = lisa([[tronco(q(a), z + .020 * (a / 60), .026 + .012 * math.sin(math.pi * v)) for a in np.linspace(7 + 5 * v, 66, 8)] for v, z in zip(np.linspace(0, 1, 6), np.linspace(1.500, 1.335, 6))], 2); peca("peito" + l, fora_de(lasca(G, .35, 30 + s), V(0, 0, 1.42), .022), cro, PT)
    for i, (z0, z1, a1) in enumerate(((1.318, 1.262, 46), (1.252, 1.198, 42), (1.188, 1.128, 38))): G = [[tronco(q(a), z + .010 * (a / 40), .020 + .006 * (1 - abs(2 * v - 1))) for a in np.linspace(6, a1, 5)] for v, z in zip((0, .5, 1), np.linspace(z0, z1, 3))]; peca("abdo%d%s" % (i, l), fora_de(lasca(G, .22, 40 + i + 5 * s), V(0, 0, z0), .016), cro, BA)
    for i, (z0, z1) in enumerate(((1.420, 1.330), (1.318, 1.240), (1.228, 1.150))): G = [[tronco(q(a), z, .016) for a in np.linspace(54 if i else 74, 108, 5)] for z in (z0, (z0 + z1) / 2, z1)]; peca("lado%d%s" % (i, l), fora_de(lasca(G, .25, 50 + i + 5 * s), V(0, 0, z0), .014), bas if i % 2 else cro, BA if i else PT)
    for i, (z0, z1) in enumerate(((1.520, 1.400), (1.388, 1.280), (1.268, 1.160))): G = [[tronco(s * a + 90, z, .020 + .010 * v) for a in np.linspace(8, 62 - 6 * i, 6)] for v, z in zip((0, .5, 1), np.linspace(z0, z1, 3))]; peca("costas%d%s" % (i, l), fora_de(lasca(G, .3, 60 + i + 5 * s), V(0, 0, z0), .018), cro if i % 2 == 0 else bas, PT if i < 2 else BA)
peca("fenda", [bola(tronco(-90, z, .010), (.020 + .010 * math.sin(i * 2.1), .012, .034), 8, 6) for i, z in enumerate(np.linspace(1.500, 1.110, 13))], lav, PT, True); peca("coracao", torno(tronco(-90, 1.400, .022), V(0, -1, 0), [(-.02, .030), (.004, .034), (.016, .020), (.020, .004)], 7), ene, ES)
BP = bvh("Corpo", "base", "peitol", "peitor"); Q = lambda *L: [tronco(-90 + a, z, .03) for a, z in L]
racha("racha_r", Q((-12, 1.41), (-24, 1.43), (-32, 1.40), (-46, 1.43), (-60, 1.45)), .011, PT, BP, [Q((-32, 1.40), (-38, 1.37), (-46, 1.355)), Q((-24, 1.43), (-28, 1.465), (-26, 1.49))]); racha("racha_l", Q((12, 1.42), (24, 1.40), (36, 1.43), (52, 1.42)), .010, PT, BP, [Q((24, 1.40), (28, 1.37), (24, 1.35))])
racha("racha_c", [tronco(90 + a, z, .03) for a, z in ((0, 1.50), (8, 1.45), (-4, 1.38), (6, 1.32), (0, 1.24), (4, 1.16))], .013, PT, bvh("Corpo", "base"))
peca("gola", [(*caixa(V(math.cos(a) * .128, -.020 + math.sin(a) * .118, 1.600 + .014 * math.sin(3 * a)), (V(math.cos(a), math.sin(a), 0), V(-math.sin(a), math.cos(a), 0), Z_ + V(math.cos(a), math.sin(a), 0) * .5), (.018, .036, .034 * rg.uniform(.85, 1.2)), .4), i % 2) for i, a in enumerate(np.linspace(0, 2 * math.pi, 13)[:-1])], [cro, bas], {ES: .8, "neck_01": .2})
# ---------------------------------------------------------------- ombros: o da câmera é um vulcão pequeno; o outro, placas empilhadas
for l, s in (("l", 1), ("r", -1)):
    u = "upperarm_" + l; o_ = h(u); f = un(V(s * .80, 0, .62)); W = {"clavicle_" + l: .45, u: .55}; r = 1.22 if l == "r" else .92; a_ = un(np.cross(f, Y_)); b_ = np.cross(f, a_)
    c_ = o_ + f * .015; peca("vulcao" + l, torno(c_, f, [(-.045, .104 * r), (.000, .108 * r), (.045, .088 * r), (.085, .060 * r), (.100, .050 * r), (.092, .040 * r), (.080, .036 * r)], 10, Y_), cro, W); peca("vulcao_l" + l, torno(c_, f, [(.060, .044 * r), (.088, .040 * r), (.096, .020 * r)], 9), lav, W)
    H = []
    for k in range(8 if l == "r" else 6): a = k * 2 * math.pi / (8 if l == "r" else 6) + .3; dr = a_ * math.cos(a) + b_ * math.sin(a); p = c_ + dr * .098 * r - f * .010; c = (.075 if k % 2 else .105) * r; H.append((*tubo([p, p + (dr * .8 + f * .55) * c * .55, p + (dr * .55 + f * .95) * c], [.026 * r, .018 * r, .002], 5), k % 2))
    peca("espinho" + l, H, [cro, bas], W); BV = bvh("vulcao" + l)
    for k in range(4): a = k * math.pi / 2 + .5; dr = a_ * math.cos(a) + b_ * math.sin(a); dk = a_ * math.cos(a + .25) + b_ * math.sin(a + .25); fita("escorre%s%d" % (l, k), [c_ + f * .090 * 1 + dr * .052 * r, c_ + f * .060 + dk * .080 * r, c_ + f * .020 + dr * .100 * r], .012 * r, lav, B=BV, e=.004, sub=3, esp=.006, pesos=lambda p, W=W: W, fina=(1, .8, .3))
    for i, (s0, s1, e) in enumerate(((.22, .56, .026), (.50, .84, .020))): G, cc = membro(C.corpo, u, s0, s1, -95, 95, e, 11, 4, V(s, 0, .5), [.8, 1.1, 1.2, 1.1]); peca("braco%d%s" % (i, l), fora_de(lasca(G, .4, 70 + i + 5 * s), cc, .016), cro if i == 0 else bas, u)
# ---------------------------------------------------------------- antebraço de pedra rachada e mão que fecha no cabo
for l, s in (("l", 1), ("r", -1)):
    a_ = "lowerarm_" + l; G, cc = membro(C.corpo, a_, .10, .92, -180, 180, .026, 19, 7, perfil=[.7, 1.1, 1.3, 1.25, 1.1, 1.05, 1.2]); peca("braco_g" + l, fora_de(lasca(G, .18, 80 + s), cc, .014), cro, a_); BG = bvh("braco_g" + l)
    for k, g0 in enumerate((40, 150, -90)): racha("racha_b%s%d" % (l, k), [no(a_, x, g0 + d, .10) for x, d in ((.16, 0), (.32, 16), (.46, -8), (.62, 12), (.80, 0))], .011, a_, BG, [[no(a_, .46, g0 - 8, .10), no(a_, .54, g0 - 34, .10), no(a_, .64, g0 - 40, .10)]])
    peca("cotovelo" + l, tubo([h(a_) + V(0, .030, 0), h(a_) + V(s * .012, .080, .018), h(a_) + V(s * .020, .135, .060)], [.050, .034, .003], 6), cro, {a_: .6, "upperarm_" + l: .4}); anel_perna("punho_p" + l, a_, .86, .99, .034, bas)
pega("l", ESC, (68, 150, 215)); pc, la, fr, pa = pega("r", ESC, (50, 130, 195))
for l in "lr":      # nós dos dedos de pedra: leem como punho na escala do sprite
    fr_, la_, pa_ = eixos_mao(l); K = [(*caixa(h("%s_01_%s" % (f, l)) - pa_ * .012, (la_, fr_, pa_), (.0125, .017, .012), .35), 0) for f in ("index", "middle", "ring", "pinky")]; o_ = h("hand_" + l); m_ = h("middle_01_" + l) * .5 + h("ring_01_" + l) * .5; peca("nos" + l, K + [(*caixa((o_ + m_) / 2 - pa_ * .018, (la_, fr_, pa_), (.036, .036, .011), .35), 0), (*caixa((o_ + m_) / 2 - pa_ * .030, (la_ + fr_ * .4, fr_ - la_ * .4, pa_), (.006, .024, .003), .2), 1)], [cro, lav], "hand_" + l)
# ---------------------------------------------------------------- pernas: coxote, joelheira em bico, greva rachada e bota de pedra
for l, s in (("l", 1), ("r", -1)):
    th, ca = "thigh_" + l, "calf_" + l
    for i, (s0, s1, g0, g1, m_) in enumerate(((.16, .52, -80, 84, cro), (.48, .84, -74, 70, bas), (.20, .62, 100, 176, bas))): G, cc = membro(C.corpo, th, s0, s1, g0, g1, .022, 11, 5, perfil=[.8, 1.1, 1.2, 1.1, .9]); peca("coxa%d%s" % (i, l), fora_de(lasca(G, .35, 90 + i + 5 * s), cc, .018), m_, th)
    BC = bvh("coxa0" + l, "coxa1" + l, "Corpo"); racha("racha_t" + l, [no(th, x, g_, .14) for x, g_ in ((.18, 40), (.30, 56), (.42, 38), (.56, 54), (.74, 42))], .014, th, BC, [[no(th, .42, 38, .14), no(th, .50, 14, .14), no(th, .60, 8, .14)]])
    kn = h(ca); peca("joelho" + l, [torno(kn + V(0, -.050, .008), V(0, -1, .25), [(-.030, .076), (.010, .068), (.040, .040), (.066, .004)], 7)], cro, {ca: .6, th: .4})
    G, cc = membro(C.corpo, ca, .10, .82, -120, 120, .024, 13, 7, perfil=[1.2, 1.2, 1.3, 1.2, 1.1, 1., .9]); peca("greva" + l, fora_de(lasca(G, .25, 110 + s), cc, .016), cro, ca); racha("racha_g" + l, [no(ca, x, g_, .14) for x, g_ in ((.16, 60), (.30, 44), (.44, 62), (.60, 46), (.78, 58))], .013, ca, bvh("greva" + l), [[no(ca, .44, 62, .14), no(ca, .52, 86, .14), no(ca, .62, 94, .14)]])
    casca("bota" + l, "Corpo", lambda P, o, l=l: np.isin(o, ["foot_" + l, "ball_" + l]) | ((o == "calf_" + l) & (P[:, 2] < .190)), lambda P: I(P[:, 2], [0, .03, .10, .2], [.006, .016, .020, .016]), bas, apara=12); alisa("bota" + l, lambda P: P[:, 2] < .10, 60)
    F0, F1 = h("foot_" + l), h("ball_" + l); fd = un(F1 - F0); lt = un(np.cross(fd, Z_)); peca("pe" + l, [(*caixa(F0 * .42 + F1 * .58 + np.cross(lt, fd) * .040, (lt, fd, np.cross(lt, fd)), (.050, .058, .018), .4), 0), (*caixa(F0 + V(0, .034, -.020), (X_, Y_, Z_), (.044, .030, .044), .4), 1)], [cro, bas], "foot_" + l)
    b0, b1 = h("ball_" + l), t("ball_" + l); f_ = un((b1 - h("foot_" + l)) * [1, 1, 0]); e_ = np.cross(Z_, f_)
    peca("garra" + l, [(*caixa(b0 * [1, 1, 0] + f_ * .010 + V(0, 0, .042), (e_, f_, Z_), (.056, .046, .034), .4), 0)] + [(*tubo([b0 * [1, 1, 0] + e_ * x + f_ * .040 + V(0, 0, .034), b0 * [1, 1, 0] + e_ * x * 1.1 + f_ * .088 + V(0, 0, .030), b0 * [1, 1, 0] + e_ * x * 1.15 + f_ * .116 + V(0, 0, .010)], [.022, .017, .003], 5), 1) for x in (-.036, 0, .036)], [cro, bas], "ball_" + l)
# ---------------------------------------------------------------- cinto de pedra e tabardo queimado: pano de cinza com a barra em brasa, em física
CI = {PE: .8, S1: .2}; pt = []
for i, g_ in enumerate(np.linspace(-180, 180, 15)[:-1]): p, l_, c_, o = base_local(g_, 1.055, .030); pt.append((*caixa(p, (l_, o, c_), (.038 * rg.uniform(.85, 1.1), .018, .030 * rg.uniform(.9, 1.2)), .35), i % 2))
peca("cinto", pt, [cro, bas], CI); p, l_, c_, o = base_local(-90, 1.055, .055); peca("fivela", torno(p, o, [(-.010, .042), (.004, .046), (.014, .030), (.018, .008)], 6, l_), lav, CI)
def coxas(p): k = float(1 - suave(.80, 1.02, p[2])) * .80; s = float(suave(-.07, .07, p[0])); return {PE: 1 - k, "thigh_l": k * s, "thigh_r": k * (1 - s)}
for i, (g0, larg, comp, r0) in enumerate(((-90, 25, .56, 0), (90, 30, .66, 0), (-128, 20, .40, .026), (-52, 20, .40, .026), (-168, 22, .44, .026), (12, 22, .40, .026), (134, 20, .50, .026), (50, 20, .46, .026))):
    NL, NC = 8, 4; nome = "tabardo_%d" % i; G = [[elipse(g0 + larg * x, 1.030 - comp * q, .196 + r0 + .060 * q, .160 + r0 + .072 * q, -.022) for x in np.linspace(-1, 1, NC)] for q in np.linspace(0, 1, NL)]; pano(nome, G, PE, coxas, [1, .42, .12, .04, .01, 0, 0, 0], folga=.024 + r0, vento=.80, bate=("tronco", "pernas"), peso=1.5, dobra=.11, dentro=.25)
    us = np.linspace(0, NC - 1, 25); fim = 1 - .02 * np.abs(np.sin(us * 4 + i)); g = np.random.default_rng(130 + i)
    for c, w, k in zip(np.linspace(.5, NC - 1.5, 2) + g.uniform(-.2, .2, 2), g.uniform(.45, .65, 2), g.uniform(.12, .26, 2)): fim = fim - k * np.clip(1 - np.abs(us - c) / w, 0, 1)
    fu = [(g.uniform(0, 1), g.uniform(.35, .75), g.uniform(.03, .06)) for _ in range(1 if i < 2 else 0)]
    veste(nome, nome, np.tile(us, (40, 1)), np.linspace(0, 1, 40)[:, None] * fim * (NL - 1), .009, [pan, lav, bas], 0, 0, 0, pinta_=lambda u, q, fim=fim, us=us, fu=fu: (lambda k: 1 if k > .925 else 2 if k > .80 else 1 if any((u / (NC - 1) - a) ** 2 * .3 + (k - b) ** 2 < (r * .45) ** 2 for a, b, r in fu) else 2 if any((u / (NC - 1) - a) ** 2 * .3 + (k - b) ** 2 < r * r for a, b, r in fu) else 0)(q / (NL - 1) / max(.3, float(I(u, us, fim)))))
for i, g_ in enumerate((-148, -110, -70, -32, 165, 110, 70)): p, l_, c_, o = base_local(g_, 1.000, .046); peca("escama%d" % i, caixa(p - c_ * .030 + o * .006, (l_, o + c_ * .25, c_), (.046, .012, .058), .4), cro if i % 2 == 0 else bas, {PE: .82, "thigh_l" if p[0] > 0 else "thigh_r": .18})
# ---------------------------------------------------------------- espada: o cabo atravessa a palma; a lâmina de energia é que acerta
AR = ["cabo", "gume", "lamina"]; PC_, PL = pts("cabo"), pts("gume"); ex = np.linalg.svd(np.vstack([PC_, PL]) - np.vstack([PC_, PL]).mean(0), full_matrices=False)[2][0]; ex = ex * (1 if (PL.mean(0) - PC_.mean(0)) @ ex > 0 else -1); x = (PC_ - PC_.mean(0)) @ ex; meio = PC_[x < np.quantile(x, .55)].mean(0); lat = (pc - meio) - ex * ((pc - meio) @ ex); print("cabo fora da palma", np.round(np.linalg.norm(lat), 4), "eixo x lado", round(float(ex @ la), 3))
osso_arma(pc, "hand_r", "i_espada"); so = solta("i_espada", "r"); mt = dict(cabo=[cou, cro], gume=[lav], lamina=[ene])
for n in AR:
    o = D[n]; P = pts(o) + lat + so; o.data.vertices.foreach_set("co", P.astype(np.float32).ravel()); ix = [min(f.material_index, len(mt[n]) - 1) for f in o.data.polygons]; o.data.materials.clear()
    for m in mt[n]: o.data.materials.append(m)
    o.data.polygons.foreach_set("material_index", ix); o.data.update(); o.vertex_groups.clear(); g = o.vertex_groups.new(name="i_espada"); g.add(list(range(len(P))), 1., "REPLACE")
for n in ("gume", "lamina"):      # segunda lâmina cruzada: de perfil a espada não vira um risco
    P = pts(n); c = pc + so; x = (P - c) @ ex; lt = np.linalg.svd((P - P.mean(0)) - np.outer((P - P.mean(0)) @ ex, ex), full_matrices=False)[2][0]; e2 = np.cross(ex, lt); m = c + lt * ((P - c) @ lt).mean() + e2 * ((P - c) @ e2).mean(); W_ = m + np.outer(x, ex) + np.outer(((P - m) @ lt) * .55, e2) + np.outer(((P - m) @ e2), lt); peca(n + "_x", (W_, [tuple(f.vertices) for f in D[n].data.polygons]), mt[n][0], "i_espada")
P = pts("gume"); k = P @ ex; osso_arma(P[k > np.quantile(k, .60)].mean(0), "i_espada"); print("lamina", round(float((k - (pc + so) @ ex).max()), 3))
TAB = [f"tabardo_{k}" for k in range(8)]      # o tabardo cai como saia: mão e braço passam por cima dele sem levantar o pano
M.cfg.update({"solta_da_mao": TAB, "solta_do_braco": TAB, "raios": {"quadril": (.165, .150), "barriga": (.160, .165), "peito": (.200, .150), "thigh_": (.142, .112), "calf_": (.105, .092), "foot_": (.080, .068), "upperarm_": (.100, .085), "lowerarm_": (.085, .080)}, "vento": {"idle": [0, 1.0, .1], "victory": [0, 1.6, .3], "intro": [0, 1.5, .3]}}); salva(sai)
