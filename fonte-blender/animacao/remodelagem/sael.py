"""SAEL VARENNE, guarda da cidadela de Nocthera: cota verde com o losango das bandeiras do castelo, malha de ferro, ombreiras e joelheiras de aço,
e a lanterna de fogo verde no cinto. O rosto, o cabelo, o cachecol verde-água, a faca e a pistola (só no especial) são os mesmos.
O macacão branco que ela usava é a skin Sentinela (sael_sentinela.py). uso: python sael.py <sael_sentinela.blend> <saida.blend>"""
from irmas_roupa import *
T, FIM = veste_irma("sael", globals(), "sael_sentinela")
# ------------ a roupa
verde = mat("verde", (.05, .24, .17)); verde_e = mat("verde_e", (.03, .11, .10)); ouro = mat("latao", (.76, .56, .22)); malha_ = mat("malha", (.36, .40, .46)); fogo = mat("fogo", (.35, 1., .55), 3.)
alisa("Corpo", lambda P: (P[:, 2] > 1.04) & (P[:, 2] < 1.38) & (P[:, 1] < -.03) & (np.abs(P[:, 0]) < .15), 160)      # a cota é pano grosso: cai reta em vez de colar no peito
pinta("Corpo", [pele, malha_, verde_e, cou, verde], corpo_cor(4, 1, 1, 2, 2, 3)); PT, BC = base_()
blusa("cota", verde, .97, 1.40, .024, .140);L = [(-90 + a, z) for a, z in ((0, 1.345), (26, 1.262), (0, 1.175), (-26, 1.262), (0, 1.345))]; peca("losango", tubo(np.vstack([[tronco(g0 + (g1 - g0) * u, z0 + (z1 - z0) * u, .008) for u in np.linspace(0, 1, 6)] for (g0, z0), (g1, z1) in zip(L, L[1:])]), [.0075], 6), ouro, PT)
p, l, c_, o = base_local(-90, 1.262, .012); peca("losango_m", (np.array([p + o * .010, p + c_ * .030, p + l * .021, p - c_ * .030, p - l * .021]), [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1)]), ouro, PT)
for l, s in (("l", 1), ("r", -1)):
    for i, (s0, s1, e) in enumerate(((-.10, .22, .032), (.12, .38, .026), (.30, .52, .020))): placa_membro("ombro%d%s" % (i, l), "upperarm_" + l, s0, s1, -112, 112, e, [aco, ouro], frente=V(s, 0, .45), esp=.012, perfil=[.7, 1.2, 1.3, 1.25, 1.15, 1.], solto={"upperarm_" + l: .7, "clavicle_" + l: .3} if i == 0 else "upperarm_" + l)
    manga("manga", l, .40, 1.02, .012, malha_, [1, 1.1, 1.1, 1.05, 1.]); placa_membro("braçal" + l, "lowerarm_" + l, .22, .98, -180, 180, .012, [aco, ouro], perfil=[1.4, 1.2, 1.1, 1., .9, 1.2]); placa_membro("cotovelo" + l, "lowerarm_" + l, -.09, .16, -78, 78, .014, [aco, ouro], frente=(0, 1, 0), perfil=[.6, 1.4, 1.8, 1.8, 1.4, .6])
peca("gorjal", fora_de(np.array([[elipse(a, 1.400 + .070 * v, .094 - .008 * v, .092 - .008 * v, -.024) for a in np.linspace(-180, 180, 41)] for v in np.linspace(1, 0, 4)]), V(0, -.02, 1.43), .012), aco, {"spine_03": .6, "neck_01": .4}, True)
cinto("cinto", .985, 1.035, .012, cou); cinto("cinto2", .960, .985, .028, ouro, -.02)
cr = lambda x, v, q: 1 if v > .94 or x < .03 or x > .97 else 1 if .05 < abs(abs(x - .5) * 3.2 + abs(q - .58) * 2.2 - .62) < .12 and q > .2 else 0
saia("cota_t", 20, 160, 1.005, .62, [verde, ouro, verde_e], cr, abre=.11, NC=11, dentro=2, corte=lambda x: 1 - .16 * abs(2 * x - 1) ** 1.2); saia("cota_f", -118, -62, 1.000, .50, [verde, ouro, verde_e], lambda x, v, q: 1 if v > .93 or x < .07 or x > .93 else 0, abre=.05, NC=7, dentro=2, corte=lambda x: 1 - .20 * abs(2 * x - 1))
calca(verde_e, .014, .30); bota(cou, cou, aco); BT = bvh("Corpo", "botal", "botar")
for l in "lr": placa_membro("joelho" + l, "calf_" + l, -.12, .16, -76, 76, .016, [aco, ouro], perfil=[.5, 1.4, 1.9, 1.9, 1.4, .6], solto={"calf_" + l: .55, "thigh_" + l: .45}); placa_membro("canela" + l, "calf_" + l, .18, .86, -100, 100, .014, [aco, ouro], B=BT, perfil=[1.3, 1.3, 1.2, 1.1, 1, 1.1])
pendura("lanterna", -192, .930, lambda p, l, c_, o: [(*torno(p, Z_, [(-.052, .020), (-.046, .030), (-.040, .030), (-.038, .022)], 8), 0), (*torno(p, Z_, [(.030, .022), (.034, .030), (.046, .022), (.062, .006)], 8), 0), (*bola(p - Z_ * .004, (.020, .020, .030), 8, 6), 1)] + [(*tubo([p + (l * math.cos(a) + o * math.sin(a)) * .026 - Z_ * .042, p + (l * math.cos(a) + o * math.sin(a)) * .026 + Z_ * .034], [.0040], 4), 0) for a in np.arange(4) * math.pi / 2 + .78], [ouro, fogo], .058)
roda(T, 4, globals()); roda(T, 5, globals()); roda(T, 6, globals()); exec(FIM, globals())
