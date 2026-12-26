"""SAEL VARENNE pela referência do dono do jogo: macacão branco com recortes cinza, arnês com um cristal no peito, cartuchos, cinto de bolsas,
braceletes canelados, meia luva e cabelo loiro num rabo de cavalo baixo. O cachecol verde-água é dela e ficou, agora como pano de verdade.
Luta com a faca na mão direita; a pistola surge no lugar dela só no especial. Era a roupa normal; hoje é a skin SENTINELA e a base da roupa de
agora (sael.py) e da Tilde. uso: python sael_sentinela.py <sael antiga.blend> <saida.blend>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from irmas import *
ent, sai = sys.argv[1:3]; ESC = 1.24; corpo("sael", ent, ESC, {"thigh": 1.05, "upperarm": 1.06}); rg = np.random.default_rng(8)
pele = mat("pele", (.90, .68, .56)); cab = mat("cabelo", (.82, .62, .28)); la_ = mat("la", (.86, .87, .90)); lin = mat("linho", (.50, .53, .60)); agu = mat("agua", (.08, .46, .44)); cou = mat("couro", (.26, .28, .36)); aco = mat("aco", (.30, .34, .42)); cri = mat("cristal", (.30, .95, .82), 3.); lat = mat("latao", (.76, .56, .22))
bra = mat("olho", (.95, .95, .96)); iri = mat("iris", (.10, .34, .72)); esc = mat("escuro", (.05, .04, .05)); sbr = mat("sobrancelha", (.58, .40, .16)); boc = mat("boca", (.72, .28, .26)); som = mat("sombra", (.74, .36, .32))
def cor_corpo(c, d):
    if d in ("head", "neck_01"): return 0
    if d[:4] in MAO: return 0 if DEDO(d) else 2
    a = math.degrees(math.atan2(c[1] + .03, abs(c[0]))); z = c[2]
    if d[:5] in ("spine", "pelvi") and z < 1.30: return 2 if -28 - 30 * abs(math.sin((z - .95) * 9)) < a < 34 else 1      # painel cinza na lateral, estreito na cintura
    if d[:5] == "thigh":
        o = c - h(d) - (t(d) - h(d)) * ((h(d)[2] - z) / (h(d)[2] - t(d)[2])); g_ = math.degrees(math.atan2(o[0] * (1 if d[-1] == "l" else -1), -o[1])); return 2 if 58 < g_ < 96 or abs(g_) > 128 else 1      # faixa de fora e parte de trás
    if d[:8] == "lowerarm" or d[:8] == "upperarm": o = c - h(d); return 2 if o[2] < -.020 and abs(c[0]) > .22 else 1
    return 1
pinta("Corpo", [pele, la_, lin], cor_corpo); rosto(bra, iri, esc, sbr, som, boc)
# ---------------------------------------------------------------- peitoral branco, arnês cinza e o cristal
TR = ["spine_01", "spine_02", "spine_03", "clavicle_l", "clavicle_r"]
casca("peitoral", "Corpo", lambda P, o: np.isin(o, TR) & (P[:, 1] < I(P[:, 2], [1.14, 1.26, 1.34], [-.020, -.030, -.055])) & (P[:, 2] > 1.135 + .05 * (np.abs(P[:, 0]) / .12) ** 2) & (P[:, 2] < 1.350) & (np.abs(P[:, 0]) < I(P[:, 2], [1.14, 1.28, 1.35], [.150, .142, .100])), .0135, la_, apara=14)
C.tr = so_tronco("Corpo", "peitoral"); PT = pele_de("Corpo", mistura=({"spine_03": 1.}, .25)); BA = pele_de("Corpo", mistura=({"spine_01": .5, "pelvis": .5}, .5))
peca("peito_v", [tubo([tronco(-90 + s * g_, z, .003) for g_, z in ((0, 1.150), (18, 1.165), (38, 1.195), (52, 1.235))], [.0065], 5, .7) for s in (1, -1)] + [tubo([tronco(-90 + s * g_, z, .003) for g_, z in ((48, 1.345), (36, 1.30), (30, 1.25), (14, 1.215), (0, 1.205))], [.0050], 5, .7) for s in (1, -1)], lin, PT)
for s in (1, -1):      # alças que passam por cima do ombro e descem nas costas
    cam = [(-90 + s * 20, 1.262), (-90 + s * 34, 1.300), (-90 + s * 46, 1.345), (-90 + s * 62, 1.385)]; P = [tronco(g_, z, .013) for g_, z in cam]; ct = [tronco(90 - s * g_, z, .012) for g_, z in ((48, 1.385), (36, 1.33), (24, 1.26), (30, 1.17), (40, 1.08), (46, 1.01))]
    alto = V(s * .088, -.012, 1.436); peca("alca%d" % s, tubo(np.vstack([P, [alto], ct]), [.018], 6, .40, V(1, 0, 0)), cou, PT)
    p, l, c_, o = base_local(-90 + s * 42, 1.330, .020); peca("regulador%d" % s, caixa(p, (l, c_, o), (.021, .013, .007)), aco, PT)
peca("arnes", fora_de(cinta(1.236, 1.262, .012, -150, -30, 17), V(0, -.03, 1.25), .009), cou, PT); peca("arnes_c", fora_de(cinta(1.236, 1.262, .009, 30, 150, 17), V(0, -.03, 1.25), .009), cou, PT)
p, l, c_, o = base_local(-90, 1.249, .024); lo = lambda r, k: (np.array([p + o * .010] + [p + l * math.cos(a) * r + c_ * math.sin(a) * r * 1.35 for a in np.arange(4) * math.pi / 2] + [p - o * .012]) + o * k, [(0, 1 + i, 1 + (i + 1) % 4) for i in range(4)] + [(5, 1 + (i + 1) % 4, 1 + i) for i in range(4)])
peca("emblema", [(*caixa(p - o * .004, (l + c_, c_ - l, o), (.026, .026, .008)), 0), (*lo(.021, .006), 1)], [aco, cri], PT)
# cartuchos de cristal na cintura, dois grupos na frente
peca("cinta_c", fora_de(cinta(1.080, 1.106, .009), V(0, -.03, 1.09), .008), cou, BA); H = []
for g0 in (-90 - 32, -90 + 32, -168):
    for k in range(4): p, l, c_, o = base_local(g0 + (k - 1.5) * 8.5, 1.092, .019); H += [(*torno(p, c_, [(-.030, .0055), (-.028, .0085), (.018, .0085), (.020, .0070)], 8), 0), (*torno(p + c_ * .020, c_, [(0, .0070), (.010, .0060), (.015, .0025)], 8), 1)]
peca("cartuchos", H, [aco, cri], BA)
peca("cinto", fora_de(cinta(.958, 1.000, .010), V(0, -.03, .98), .012), cou, "pelvis"); p, l, c_, o = base_local(-90, .979, .024); peca("fivela", [(*caixa(p, (l, c_, o), (.036, .021, .008)), 0)] + [(*caixa(p + l * s * .017 + o * .006, (l + c_, c_ - l, o), (.009, .009, .005)), 1) for s in (1, -1)], [aco, cri], "pelvis")
for i, (g_, w, b) in enumerate(((-142, .032, .034), (-175, .030, .032), (150, .028, .030), (-38, .032, .034), (-6, .028, .032))): p, l, c_, o = base_local(g_, .962, .033); peca("bolsa%d" % i, [(*caixa(p, (l, c_, o), (w, b, .020)), 0), (*caixa(p + c_ * .017 + o * .008, (l, c_, o), (w * 1.05, .016, .016)), 1), (*bola(p + o * .025 + c_ * .006, (.006, .006, .005), 6, 5), 2)], [lin, la_, aco], "pelvis")
# ---------------------------------------------------------------- ombro, cotovelo e bracelete canelado
for s, l in ((1, "l"), (-1, "r")):
    lado = V(s, 0, .4); u_ = "upperarm_" + l; a_ = "lowerarm_" + l
    placa_membro("ombro" + l, u_, .00, .34, -70, 70, .013, [la_, lin], frente=lado, esp=.012, perfil=[.7, 1.3, 1.5, 1.4, 1.2, .8], solto={u_: .75, "clavicle_" + l: .25}); G, c = membro(C.corpo, u_, .10, .26, -16, 16, .034, 5, 4, lado); peca("ombro_c" + l, fora_de(G, c, .006), agu, {u_: .75, "clavicle_" + l: .25})
    anel_perna("braco_t" + l, u_, .56, .66, .007, lin); anel_perna("braco_u" + l, a_, .22, .32, .007, lin); placa_membro("cotovelo" + l, a_, -.07, .15, -70, 70, .010, [la_, lin], frente=(0, 1, 0), perfil=[.6, 1.3, 1.6, 1.6, 1.2, .6])
    a, c = h(a_), t(a_); n = np.linalg.norm(c - a); d = (c - a) / n; ref = np.cross(d, Z_); pt = [(*torno(a, d, [(n * .52, .036), (n * .54, .043), (n * .95, .037), (n * .97, .029)], 12, ref), 0)]; e1 = un(ref); e2 = np.cross(d, e1)
    pt += [(*torno(a, d, [(z - .006, .038), (z - .004, .047), (z + .004, .047), (z + .006, .038)], 12, ref), 0) for z in (n * .56, n * .92)] + [(*tubo([a + d * x + (e1 * math.cos(f) + e2 * math.sin(f)) * r_ for x, r_ in ((n * .58, .044), (n * .90, .039))], [.0070], 5), 1 if i % 4 else 2) for i, f in enumerate(np.arange(12) * math.pi / 6)]
    peca("bracelete" + l, pt, [cou, aco, cri], a_)
# ---------------------------------------------------------------- pernas: tiras na coxa de perto, joelheira e bota branca
bota(la_, cou, aco); BT = bvh("Corpo", "botal", "botar")
for s, l in ((1, "l"), (-1, "r")):
    th, ca = "thigh_" + l, "calf_" + l
    for i, x in enumerate((.36, .52)[:2 if l == "r" else 1]):
        anel_perna("tira_p%d%s" % (i, l), th, x, x + .070, .007, cou); G, c = membro(C.corpo, th, x + .010, x + .060, 34, 62, .017, 4, 3); peca("fivela_p%d%s" % (i, l), fora_de(G, c, .007), aco, th)
    if l == "r": placa_membro("estojo", th, .30, .64, 74, 116, .020, [lin, cou], esp=.022, nv=5)
    placa_membro("joelho" + l, ca, -.12, .16, -72, 72, .012, [la_, lin], esp=.012, perfil=[.5, 1.3, 1.8, 1.8, 1.3, .6], solto={ca: .55, th: .45}); anel_perna("joelho_t" + l, ca, .10, .15, .007, lin)
    placa_membro("canela" + l, ca, .22, .78, -46, 46, .010, [la_, lin], B=BT, esp=.010, perfil=[1.1, 1.3, 1.2, 1.1, 1, .9])
    for i, x in enumerate((.17, .48, .72)): anel_perna("cano%d%s" % (i, l), ca, x, x + .055, .008, lin if i else cou, BT)
# ---------------------------------------------------------------- mãos: a direita segura a faca; no especial a pistola toma o lugar
k_ = 1 / ESC; pega("l", ESC, (55, 145, 205)); pc, la, fr, pa = pega("r", ESC, (45, 125, 190)); torce("hand_r", np.cross(la, fr), 40, ("special", "rajada")); w = lambda r: r * k_
osso_arma(pc, "hand_r", "i_faca"); osso_arma(pc, "hand_r", "i_pist"); M.cfg["escala"].update(i_faca=1., i_pist=1.)
d = un(la * .96 + fr * .28); q = lambda x, y=0., z=0.: pc + (d * x + b_ * y + n_ * z) * k_; n_ = un(pa - d * (pa @ d)); b_ = np.cross(n_, d); b_ = b_ * (1 if b_ @ fr > 0 else -1)      # b_ = lado do fio
fio = [(.062, .017, -.015), (.100, .019, -.015), (.170, .019, -.015), (.215, .012, -.014), (.262, -.010, -.012)]; P = np.array([[q(x, a, 0), q(x, (a + c) / 2, .0055), q(x, c, 0), q(x, (a + c) / 2, -.0055)] for x, a, c in fio]).reshape(-1, 3)
lam = (P, [(4 * j + i, 4 * j + (i + 1) % 4, 4 * j + 4 + (i + 1) % 4, 4 * j + 4 + i) for j in range(4) for i in range(4)] + [(3, 2, 1, 0), (16, 17, 18, 19)])
peca("faca", [(*lam, 0), (*tubo([q(x, y) for x, y in ((-.070, -.004), (-.030, .002), (.020, .001), (.055, 0))], [w(.0125), w(.0145), w(.0135), w(.0125)], 8), 1), (*caixa(q(.058), (b_, n_, d), (w(.026), w(.010), w(.006))), 2), (*bola(q(-.074, -.004), (w(.013),) * 3, 8, 6), 2)], [aco, cou, lat], "i_faca"); osso_arma(q(.215), "i_faca", "arma")
f_, u_ = fr, la; Q = lambda x, y, z=0.: pc + (f_ * x + u_ * y + pa * z) * k_; bx = lambda x0, x1, y0, y1, z, m: (*caixa(Q((x0 + x1) / 2, (y0 + y1) / 2), (u_, pa, f_), (w((y1 - y0) / 2), w(z), w((x1 - x0) / 2)), .3), m)
pist = [bx(-.045, .105, .052, .088, .017, 0), (*torno(Q(.10, .072), f_, [(0, w(.013)), (w(.004), w(.015)), (w(.075), w(.012)), (w(.080), w(.017)), (w(.094), w(.017)), (w(.096), w(.008))], 10), 1), (*tubo([Q(-.018, -.060), Q(-.010, 0), Q(0, .055)], [w(.017), w(.0155), w(.016)], 8, .85), 2), (*bola(Q(.022, .100), (w(.036), w(.016), w(.017)), 10, 7, (f_, pa, u_)), 3), (*tubo([Q(.012, .048), Q(.030, .020), Q(.052, .022), Q(.058, .050)], [w(.004)], 5), 0), bx(-.060, -.040, .058, .096, .010, 1)] + [(*torno(Q(x, .072), f_, [(-w(.004), w(.012)), (-w(.003), w(.019)), (w(.003), w(.019)), (w(.004), w(.012))], 10), 3) for x in (.128, .150)]
peca("pistola", pist, [lat, aco, cou, cri], "i_pist"); aparece("i_pist", so_em={"special": [1, 7], "rajada": [1, 13]}); aparece("i_faca", menos={"special": [1, 7], "rajada": [1, 13]})
# ---------------------------------------------------------------- cabelo: puxado para trás num rabo de cavalo baixo e liso, preso com couro e um cristal
touca(cab, .010); RZ = (180, 4); penteado(cab, RZ, [-160, -148, -136, -124, -112, -100, -89, -78, -68, -58, -48, -38, -29, -20, -11, -3, 6, 15, 24, 33, 43, 53, 64, 75, 87, 100, 113, 128, 144, 162, 178], r=(.008, .0155, .014, .009), alto=.006, e=.010); H = []
p0, d0 = rabo("rabo", RZ, cab, .40, r=.018, n=14, abre=.046, sobe=.046, vento=.50, peso=1.3, semente=8)
peca("presilha", [(*torno(p0 + d0 * .004, d0, [(-.018, .022), (-.015, .029), (.015, .029), (.018, .022)], 12), 0), (*torno(p0 + d0 * .004, d0, [(-.005, .029), (-.003, .033), (.003, .033), (.005, .029)], 12), 1)], [cou, cri], "head")
for az, el, fx, fz, r in ((-30, 36, -.020, -.100, .010), (-46, 30, -.012, -.120, .011), (34, 35, .024, -.105, .010)):      # dois fios que escapam na frente
    p, d = cranio(az, el, .008); b = p + V(fx, .004, fz); H.append((cubica(p - d * .006, p + d * .034 + V(fx * .3, -.004, .004), b + d * .020 + V(0, 0, .040), b, 9), [r * .6, r, r * .8, .002], 5, .6, None))
fios("fio_t", H, cab, linhas=5, prende=(1, .30, .11, .07, .045), bola_=(CR + V(0, -.012, -.010), .090), vento=.45)
# ---------------------------------------------------------------- cachecol: volta no pescoço e duas pontas com física
PC = pele_de("Corpo", n=16, mistura=({"spine_03": .6, "neck_01": .4}, .6)); vol = lambda g_, z, rx, ry, cy: V(rx * math.cos(math.radians(g_)), cy + ry * math.sin(math.radians(g_)), z - .030 * math.sin(math.radians(-g_)) * (math.sin(math.radians(-g_)) > 0))
H = [tubo([vol(g_, z + .006 * math.sin(math.radians(g_ * 2 + f)), rx, ry, cy) for g_ in np.linspace(-90, 270, 33)], [r], 9, .82, V(0, 0, 1)) for z, rx, ry, cy, r, f in ((1.432, .092, .088, -.024, .024, 0), (1.462, .080, .078, -.022, .021, 90))]; peca("cachecol", H, agu, PC, True)
OMB = lambda p: {"spine_03": 1.}
for nome, x0, x1, c, gir in (("ponta_a", -.105, -.030, .58, 1), ("ponta_b", -.020, .050, .46, 0)):
    NL, NC = 10, 4; G = [[V(x0 + (x1 - x0) * u + .030 * q * (-1 if gir else 1), .070 + .040 * math.sin(q * 1.4) + .008 * math.sin(u * 3), 1.452 - c * q) for u in np.linspace(0, 1, NC)] for q in np.linspace(0, 1, NL)]
    pano(nome, G, "spine_03", OMB, [1, .55, .12, .02, 0, 0, 0, 0, 0, 0], folga=.016, vento=.65, bate=("tronco",), peso=1.9, dobra=.12, dentro=.3)
    us = np.linspace(0, NC - 1, 13); veste(nome, nome, np.tile(us, (28, 1)), np.tile(np.linspace(0, NL - 1, 28)[:, None], (1, 13)), .009, [agu, la_, lin], 0, 0, 0, pinta_=lambda u, q: 1 if 7.35 < q < 7.75 or 8.1 < q < 8.35 else 0)
M.cfg.update({"raios": {"quadril": (.125, .125), "barriga": (.118, .125), "peito": (.130, .100), "thigh_": (.110, .080), "calf_": (.078, .066), "foot_": (.060, .050), "upperarm_": (.060, .055), "lowerarm_": (.062, .055)}, "vento": {"intro": [0, 1.6, .3], "victory": [0, 1.6, .3], "idle": [0, .55, 0]}}); perfil(.014); salva(sai)
