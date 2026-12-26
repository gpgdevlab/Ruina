"""NYRA VARENNE, mergulhadora do reino afogado de Selvara: corpete de escamas, gola de ouro e coral em três voltas, saia de escama que abre na frente,
calça de mergulho, faixas de coral na canela e um caracol do mar no ombro. O rosto, o rabo de cavalo ruivo, os braceletes com bobina e os dois bastões são os mesmos.
O traje de espiã que ela usava é a skin Mensageira (nyra_mensageira.py). uso: python nyra.py <nyra_mensageira.blend> <saida.blend>"""
from irmas_roupa import *
import irmas
T, FIM = veste_irma("nyra", globals(), "nyra_mensageira"); linho = mat("linho", (.80, .74, .60))
def concha_ombro(s, l="r"):
    PO = {"upperarm_" + l: .72, "clavicle_" + l: .28}; a = h("upperarm_" + l); d = un(t("upperarm_" + l) - a); H = []
    # a boca se abre para baixo, por cima do braço, e as voltas vão fechando no centro
    fo = un(V(s, -.10, .30)); c0 = a + fo * .046 + V(0, .006, .016); e1 = un(V(0, -1, 0) - fo * (V(0, -1, 0) @ fo)); e2 = np.cross(fo, e1); e2 = e2 * (1 if e2[2] > 0 else -1); n = 74; th = np.linspace(0, 2.35 * 2 * math.pi, n); R = .0158 * np.exp(.150 * th); g0 = math.radians(-72) - th[-1]
    P = [c0 + (e1 * math.cos(g0 + x) + e2 * math.sin(g0 + x)) * r * .74 + fo * (.034 * (1 - r / R[-1])) for x, r in zip(th, R)]; rr = R * .47; ns = 9
    Vt, Ft = tubo(P, rr, ns, .92, fo); nf = [1 if (f[0] // ns) % 12 == 0 and f[0] // ns > 40 else 0 for f in Ft]
    for m_ in (0, 1): H.append((Vt, [f for f, q in zip(Ft, nf) if q == m_], m_))
    i0 = 32; H.append((*tubo([c0 + (e1 * math.cos(g0 + x) + e2 * math.sin(g0 + x)) * r * .74 * .665 + fo * (.034 * (1 - r / R[-1]) + r * .30) for x, r in list(zip(th, R))[i0 - 8:]], [.004, .0085, .0105], 6), 3))      # o sulco entre as voltas: é ele que faz a espiral aparecer no tamanho do jogo
    u = un(P[-1] - P[-2]); H.append((*tubo([P[-1] - u * .006, P[-1] + u * .010], [rr[-1] * 1.04, rr[-1] * 1.20], 10, .92, fo), 2))
    peca("concha", H, [concha, cor_, ouro, concha_e], PO, True)
# ------------ a roupa
mar = mat("mar", (.06, .42, .46)); mar_c = mat("mar_c", (.30, .74, .70)); ouro = mat("ouro", (.90, .68, .22)); cor_ = mat("coral", (.86, .34, .30)); concha = mat("concha", (.90, .86, .94)); concha_e = mat("concha_e", (.30, .16, .34)); fundo = mat("fundo", (.05, .16, .24))
CC = corpo_cor(1, 0, 0, 1, 1); pinta("Corpo", [pele, fundo], lambda c, d: 0 if c[2] > 1.375 or (c[2] > 1.10 and abs(c[0]) > .135) else CC(c, d)); bota(cou, pre, cob); PT, BC = base_()
blusa("blusa", fundo, .98, 1.38, .010, .150); H = []
for j, z in enumerate(np.arange(1.055, 1.335, .036)):      # escamas em fiada, uma cobrindo a outra
    for g_ in np.arange(-180, 180, 17.) + (8.5 if j % 2 else 0):
        p, l, c_, o = base_local(g_, z, .016); G = [[p + Z_ * (.030 - .056 * v) + l * .026 * k * a + o * (.007 * v + .006 * (1 - abs(a))) for a in (-1, 0, 1)] for v, k in ((0, 1), (.5, 1), (.8, .7), (1, .15))]; H += [(*q[:2], int((j * 3 + int(g_ // 17)) % 5 == 0)) for q in fora_de(np.array(G), p - o, .006)]
peca("escama", H, [mar, mar_c], PT)
for k, (z, e, m) in enumerate(((1.392, .024, ouro), (1.365, .034, cor_), (1.336, .034, ouro))): peca("gola%d" % k, fora_de(np.array([[tronco(g_, zz, e) for g_ in np.linspace(-180, 180, 49)] for zz in (z + .013, z, z - .013)]), V(0, -.03, 1.36), .012), m, PT, True)
cinto("cinto", .982, 1.050, .030, cor_); cinto("cinto2", 1.008, 1.026, .043, ouro)
saia("rede", 20, 236, 1.015, .52, [mar, mar_c, ouro], lambda x, v, q: 2 if v > .92 else 1 if int(q * 7) % 2 and ((x * 9 + .5 * (int(q * 7) // 2 % 2)) % 1 - .5) ** 2 * 4 + ((q * 7) % 1 - .1) ** 2 < .55 else 0, r0=.008, abre=.136, corte=lambda x: 1 - .45 * x ** 1.4)
for l, s in (("l", 1), ("r", -1)):
    if l == "r": concha_ombro(s)
    anel_perna("aro_b" + l, "upperarm_" + l, .46, .54, .008, ouro)
calca(fundo, .010, .20, ouro); faixas("faixa", "calf_", .50, .94, 5, .010, [cor_, linho], bvh("Corpo", "botal", "botar"))
i0 = T[2].index("    a, c = h(a_), t(a_)"); exec("for s, l in ((1, 'l'), (-1, 'r')):\n    a_ = 'lowerarm_' + l\n" + T[2][i0:], globals())      # os braceletes com a bobina são dela e continuam
roda(T, 4, globals()); roda(T, 5, globals()); exec(FIM, globals())
