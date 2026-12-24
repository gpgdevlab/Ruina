"""ROMA, a legião de uma só: legionária enorme com armadura de campanha movida a motor. Fica o que é dela (crista vermelha, bronze, núcleo aceso,
manopla da frente maior). Muda o acabamento: manopla com dedos, pistão e punho de verdade no lugar do bloco, couraça lisa, saiote de tecido e
tiras com física, crista de cerdas que balança, trança solta e um rosto com olho e boca.
uso: python roma.py <roma.blend> <saida.blend>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import irmas
from gigantes import *
ent, sai = sys.argv[1:3]; rg = np.random.default_rng(7); abre(ent, "roma"); tira(*[o.name for o in D if o.type == "MESH" and o.name != "Corpo"])
irmas.CR = CR = V(0, -.055, 1.645); CRANIO = (V(0, -.052, 1.640), .088); alisa("Corpo", lambda P: (P[:, 1] < -.060) & (P[:, 2] < .075), 60); D["Corpo"].data.polygons.foreach_set("use_smooth", [True] * len(D["Corpo"].data.polygons))
def apoia(*m): C.corpo = bvh("Corpo", *m); C.tr = so_tronco("Corpo", *m); C.R = Rosto("Corpo", eixo_y=-.055, z_olho=1.617, tapa=.008)
apoia(); PE, ES = "pelvis", "spine_03"
pele = mat("pele", (.42, .22, .13)); mal = mat("malha", (.06, .05, .08)); bro = mat("bronze", (.62, .34, .12)); fer = mat("ferro", (.22, .24, .30)); cri = mat("crista", (.75, .04, .06)); luz = mat("nucleo", (.10, .95, .85), 3.); cab = mat("cabelo", (.05, .03, .03)); cou = mat("couro", (.28, .07, .05)); esc = mat("escuro", (.03, .02, .03))
bra = mat("olho", (.95, .95, .95)); iri = mat("iris", (.45, .22, .06)); sbr = mat("sobrancelha", (.06, .03, .03)); boc = mat("boca", (.50, .16, .13)); D["Corpo"].data.materials.clear(); D["Corpo"].data.materials.append(pele)
# ---------------------------------------------------------------- rosto e elmo
rosto(bra, iri, esc, sbr, None, boc, boca_z=1.545)
ang = lambda P: np.degrees(np.arctan2(np.abs(P[:, 0]), -(P[:, 1] + .055)))
casca("elmo", "Corpo", lambda P, o: (o == "head") & (P[:, 2] > np.where(ang(P) < 62, 1.652 - .006 * np.cos(np.radians(ang(P) * 2.4)), 1.572)), .016, fer, apara=24); BE = bvh("elmo", "Corpo")
def em(az, el, e): a, q = math.radians(az), math.radians(el); d = V(math.sin(a) * math.cos(q), -math.cos(a) * math.cos(q), math.sin(q)); x = BE.ray_cast(Vector(CR + d * .3), Vector(-d)); return np.array(x[0]) + d * e
TS = lisa([[em(az, I(abs(az), [0, 30, 60, 80], [4, 8, 5, -4]) + k, .009) for az in range(-78, 79, 6)] for k in (6, 0, -6)], 4); peca("testeira", fora_de(TS, CR, .010), bro, "head", True)
for l, s in (("l", 1), ("r", -1)):      # guarda da bochecha: desce do elmo e acompanha a mandíbula
    G = lisa([[C.R.cola(s * g_, z, .012) for g_ in np.linspace(g0, 104, 7)] for z, g0 in ((1.640, 78), (1.612, 66), (1.580, 60), (1.552, 64), (1.532, 74))], 3); peca("bochecha" + l, fora_de(G, V(0, -.055, 1.6), .010), bro, "head", True); peca("rebite" + l, bola(em(s * 82, 4, .010), (.010, .010, .010), 8, 6), fer, "head", True)
G = lisa([[em(az, -34 - 4 * j, 0) * 1. + V(0, .014 * j, -.007 * j) for az in range(112, 249, 8)] for j in range(4)], 3); peca("guarda_nuca", fora_de(G, V(0, -.055, 1.62), .010), fer, "head", True)
AR = np.radians(np.linspace(-62, 108, 40)); arco = lambda a, r: CR + V(0, math.sin(a) * r * 1.02, math.cos(a) * r); RB = [np.linalg.norm(em(0 if a < 0 else 180, 90 - abs(math.degrees(a)), 0) - CR) for a in AR]
peca("crista_b", tubo([arco(a, r + .012) for a, r in zip(AR, RB)], [.014, .018, .018, .014], 8, 1.1, X_), bro, "head", True); H = []
for i, (a, r) in enumerate(zip(AR, RB)):      # cerdas: duas fileiras de tufos largos, maiores no alto
    for s in (1, -1):
        c = (.118 + .034 * math.sin(math.pi * i / 39)) * rg.uniform(.92, 1.08); b = a + math.radians(5); p0 = arco(a, r + .016) + X_ * s * .008; d0 = un(arco(a, 1) - CR); d1 = un(arco(b, 1) - CR); H.append((cubica(p0, p0 + d0 * c * .35, p0 + d1 * c * .7 + X_ * s * .004, p0 + d1 * c + V(s * .006, .012, 0), 7), [.012, .0135, .0135, .012, .0035], 6, .75, X_))
fios("crista", H, cri, linhas=4, prende=(1, .62, .34, .20), vento=.55, peso=1.2, solto=.3)
# ---------------------------------------------------------------- trança com peso, presa por um anel de bronze
nk = cranio(180, -24, .012)[0]; P = cubica(nk + V(0, -.020, .010), nk + V(-.010, .055, .000), nk + V(-.030, .085, -.120), nk + V(-.036, .060, -.390), 12); peca("cabelo_n", bola(nk + V(0, -.012, 0), (.050, .030, .040), 10, 7), cab, "head", True)
fios("tranca", [tranca(P, [.030, .034, .032, .028, .022], 6)], cab, linhas=7, prende=(1, .40, .10, .035, .015, .010, .008), bola_=CRANIO, vento=.35, peso=1.8)
e = P[-1]; fios("tranca_p", [dict(p=P, V=np.vstack([torno(e, un(P[-1] - P[-2]), [(-.020, .020), (-.016, .028), (.010, .028), (.014, .020)], 10)[0], tubo([e, e + V(0, -.004, -.055)], [.022, .026, .004], 7)[0]]), F=torno(e, un(P[-1] - P[-2]), [(-.020, .020), (-.016, .028), (.010, .028), (.014, .020)], 10)[1] + [tuple(i + 40 for i in f) for f in tubo([e, e + V(0, -.004, -.055)], [.022, .026, .004], 7)[1]], u=[1.] * (40 + len(tubo([e, e + V(0, -.004, -.055)], [.022, .026, .004], 7)[0])))], bro, linhas=7, prende=(1, .40, .10, .035, .015, .010, .008), bola_=CRANIO, vento=.35, peso=1.8)
# ---------------------------------------------------------------- malha por baixo, couraça de peito e faixas articuladas na barriga
TR = ("pelvis", "spine_01", "spine_02", "spine_03", "clavicle_l", "clavicle_r")
casca("malha", "Corpo", lambda P, o: (np.isin(o, TR) & (P[:, 2] < 1.45) & (np.abs(P[:, 0]) < .185)) | (np.isin(o, ("thigh_l", "thigh_r")) & (P[:, 2] > .735)), .006, mal, apara=14); apoia("malha")
PT = pele_de("Corpo", mistura=({ES: 1.}, .45)); casca("peitoral", "Corpo", lambda P, o: np.isin(o, TR) & (P[:, 2] > 1.150 + .030 * np.cos(np.clip(P[:, 0] / .15, -1, 1) * math.pi / 2) * -1) & (P[:, 2] < np.where(P[:, 1] < -.02, 1.385 + np.abs(P[:, 0]) * .45, 1.430)) & (np.abs(P[:, 0]) < I(P[:, 2], [1.15, 1.28, 1.36, 1.46], [.200, .190, .160, .135])), .024, bro, apara=22)
alisa("peitoral", lambda P: P[:, 1] < -.05, 25); apoia("malha", "peitoral")
for i, (z0, z1, e, m) in enumerate(((1.095, 1.160, .026, fer), (1.045, 1.110, .030, bro), (.995, 1.060, .034, fer))): peca("lorica%d" % i, fora_de(lisa(cinta(z0, z1, e, k=3, b=C.tr), 6, True), V(0, -.03, 1.08), .012), m, pele_de("Corpo", mistura=({"spine_01": .6, "spine_02": .4}, .5)), True)
p, l_, c_, o = base_local(-90, 1.300, .002); peca("nucleo_a", [torno(p, o, [(-.020, .062), (-.004, .068), (.014, .064), (.020, .050), (.010, .044)], 18, l_)] + [bola(p + (l_ * math.cos(a) + c_ * math.sin(a)) * .062 + o * .014, (.009, .009, .009), 7, 5) for a in np.arange(6) * math.pi / 3], fer, ES, True); peca("nucleo", bola(p + o * .010, (.040, .018, .040), 14, 9, (l_, o, c_)), luz, ES, True)
fita("filete_l", [tronco(g_, z, 0) for g_, z in ((-128, 1.385), (-120, 1.300), (-106, 1.215), (-90, 1.185), (-74, 1.215), (-60, 1.300), (-52, 1.385))], .012, fer, B=bvh("peitoral"), e=.004, esp=.008, pesos=PT, fina=(.7, 1, 1, .7))
peca("gorjal", torno(V(0, -.050, 1.440), V(0, -.16, 1), [(-.020, .128), (.000, .124), (.034, .092), (.058, .084), (.064, .076)], 20), fer, {ES: .7, "neck_01": .3}, True); peca("lenco", [tubo([V(math.cos(a) * (.074 + .006 * j), -.050 + math.sin(a) * (.072 + .010 * j), 1.516 - .020 * j + .007 * math.sin(3 * a + j * 2) + .013 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 25)], [.015, .018, .014, .019, .015], 7, .62, Z_) for j in range(3)] + [caixa(V(-.026, -.136, 1.462), (V(1, 0, .2), V(0, 1, .3), Z_), (.017, .010, .034), .4)], cri, {"neck_01": .6, ES: .4}, True)
# ---------------------------------------------------------------- motor nas costas, com dois escapes
g0 = V(0, .125, 1.300); peca("gerador", [(*caixa(g0, np.eye(3), (.100, .052, .098), .35), 0), (*torno(g0 + V(0, .048, .012), Y_, [(0, .062), (.020, .060), (.030, .044)], 16), 1), (*tubo([g0 + V(x, .050, -.066) for x in (-.080, .080)], [.018], 8), 1)], [fer, bro], ES)
peca("ger_luz", [torno(g0 + V(0, .076, .012), Y_, [(0, .036), (.006, .030)], 14)] + [caixa(g0 + V(-.102, 0, z), np.eye(3), (.005, .030, .010)) for z in (-.045, -.010, .025)], luz, ES)
for s in (1, -1): b = [g0 + V(s * .066, .020, .070), g0 + V(s * .080, .050, .150), g0 + V(s * .098, .092, .215), g0 + V(s * .104, .130, .240)]; peca("escape%d" % s, [(*tubo(cubica(*b, 10), [.024, .024, .025, .026], 10), 0), (*torno(b[3], un(b[3] - b[2]), [(-.030, .028), (-.024, .036), (.002, .040), (.006, .030)], 12), 1), (*torno(b[1], un(b[2] - b[1]), [(-.010, .026), (-.007, .032), (.007, .032), (.010, .026)], 12), 1)], [fer, bro], ES, True)
# ---------------------------------------------------------------- ombreiras em lâminas (a da câmera é maior), braço de fora
for l, s in (("l", 1), ("r", -1)):
    u, r = "upperarm_" + l, 1.35 if l == "r" else 1.1
    for nome, s0, s1, e, m, pf, cl in (("ombro_c", .26, .56, .020, fer, [1.6, 1.5, 1.4, 1.3, 1.2, .8], .08), ("ombro_b", .08, .42, .034, bro, [1.3, 1.4, 1.4, 1.35, 1.2, 1.0], .20), ("ombro_a", -.20, .26, .048, bro if l == "l" else fer, [.5, 1.1, 1.35, 1.4, 1.3, 1.1], .32)):
        G, c_ = membro(C.corpo, u, s0, s1, -98, 98, e * r, 21, 6, V(s, 0, .55), pf); peca(nome + l, fora_de(lisa(G, 8), c_, .014), m, {u: 1 - cl, "clavicle_" + l: cl}, True)
# ---------------------------------------------------------------- manoplas de guerra: antebraço de canhão, pulso articulado e punho com dedos
for l, G_ in (("r", 1.52), ("l", 1.22)):
    a, b = h("lowerarm_" + l), t("lowerarm_" + l); L = b - a; n = np.linalg.norm(L); d = L / n; e1 = un(np.cross(d, Z_)); e2 = np.cross(d, e1); q = lambda x, f, r: a + d * n * x + (e1 * math.cos(f) + e2 * math.sin(f)) * r * G_
    pt = [(*torno(a, d, [(n * .06, .046 * G_), (n * .10, .064 * G_), (n * .26, .078 * G_), (n * .60, .084 * G_), (n * .90, .078 * G_), (n * .96, .060 * G_)], 16), 0)]
    for x, r, w in ((.12, .074, .016), (.90, .086, .018)): pt.append((*torno(a + d * n * x, d, [(-w, (r - .010) * G_), (-w * .7, r * G_), (w * .7, r * G_), (w, (r - .010) * G_)], 16), 1))
    for f in (.5, 2.2, 3.9, 5.5): pt += [(*tubo([q(.20, f, .088), q(.52, f, .096)], [.017 * G_], 8), 1), (*tubo([q(.50, f, .096), q(.84, f, .092)], [.009 * G_], 6), 0)]      # pistões
    peca("cano" + l, pt, [fer, bro], "lowerarm_" + l, True); peca("cano_luz" + l, [torno(a + d * n * x, d, [(-.007, .080 * G_), (-.005, .0885 * G_), (.005, .0885 * G_), (.007, .080 * G_)], 16) for x in (.40, .72)], luz, "lowerarm_" + l, True)
    pega(l, 1., (75, 160, 225)); h0 = h("hand_" + l); hd = un(t("middle_01_" + l) - h0); up = un(Z_ - hd * hd[2]); la = np.cross(hd, up); k = G_; Q = lambda x, y, z: h0 + la * x * k + hd * y * k + up * z * k; pt = [(*bola(Q(0, .006, 0), (.046 * k, .040 * k, .046 * k), 12, 8, (la, hd, up)), 1), (*caixa(Q(0, .058, .004), (la, up, hd), (.060 * k, .046 * k, .046 * k), .30), 0), (*caixa(Q(0, .046, .050), (la, hd, up), (.050 * k, .036 * k, .010 * k), .30), 1)]
    for x in (-.0465, -.0155, .0155, .0465): pt += [(*caixa(Q(x, .112, .020), (la, up, hd), (.0142 * k, .021 * k, .024 * k), .30), 1), (*caixa(Q(x, .118, -.022), (la, hd, up), (.0135 * k, .020 * k, .026 * k), .30), 0), (*caixa(Q(x, .080, -.046), (la, up, hd), (.0125 * k, .013 * k, .022 * k), .30), 0)]      # nó, falange e ponta dobrada na palma
    s = 1 if l == "r" else -1; pt += [(*caixa(Q(-s * .058, .058, -.026), (un(hd * .75 - up * .35 + la * s * .25), la, up), (.034 * k, .015 * k, .016 * k), .3), 0), (*caixa(Q(-s * .034, .092, -.046), (un(la * s + hd * .25), hd, up), (.026 * k, .014 * k, .014 * k), .3), 1)]; peca("punho" + l, pt, [fer, bro], "hand_" + l); peca("punho_luz" + l, [caixa(Q(0, .046, .0605), (la, hd, up), (.034 * k, .010 * k, .004 * k), .2)] + [caixa(Q(x, .113, .0425), (la, hd, up), (.0060 * k, .014 * k, .003 * k), .2) for x in (-.0465, -.0155, .0155, .0465)], luz, "hand_" + l)
# ---------------------------------------------------------------- pernas: greva com friso, joelheira, pistão atrás e bota
for l, s in (("l", 1), ("r", -1)):
    c = "calf_" + l; kn, pe = h(c), t(c); L = pe - kn
    casca("bota" + l, "Corpo", lambda P, o, l=l: np.isin(o, ["foot_" + l, "ball_" + l]) | ((o == "calf_" + l) & (P[:, 2] < .200)), lambda P: I(P[:, 2], [0, .03, .10, .2], [.006, .014, .016, .014]), fer, apara=12); alisa("bota" + l, lambda P: P[:, 2] < .10, 35)
    b0, b1 = h("ball_" + l), t("ball_" + l); f_ = un((b1 - h("foot_" + l)) * [1, 1, 0]); e_ = np.cross(Z_, f_); peca("bico" + l, bola(b0 * [1, 1, 0] + f_ * .022 + V(0, 0, .030), (.050, .064, .037), 12, 8, (e_, f_, Z_)), bro, "ball_" + l, True)
    G, c_ = membro(C.corpo, c, .10, .84, -112, 112, .020, 19, 7, perfil=[1.2, 1.2, 1.1, 1.1, 1., .9, .8]); peca("greva" + l, fora_de(lisa(G, 5), c_, .014), fer, c, True)
    G, c_ = membro(bvh("greva" + l, "Corpo"), c, .16, .80, -13, 13, .006, 5, 7, perfil=[1, 1.4, 1.6, 1.6, 1.4, 1, .6]); peca("friso" + l, fora_de(G, c_, .012), bro, c, True); anel_perna("aro_b" + l, c, .80, .88, .026, bro, bvh("bota" + l, "greva" + l, "Corpo"))
    peca("joelho" + l, [bola(kn + V(0, -.074, .004), (.060, .036, .066), 14, 9), torno(kn + V(0, -.108, .004), V(0, -1, 0), [(-.010, .026), (.000, .024), (.006, .014)], 12)], bro, {c: .6, "thigh_" + l: .4}, True); anel_perna("tira_k" + l, "thigh_" + l, .84, .93, .010, mal)
    pb = V(s * .012, .092, 0); peca("pistao" + l, [(*tubo([kn + L * .20 + pb, kn + L * .52 + pb], [.020], 8), 0), (*tubo([kn + L * .50 + pb, kn + L * .82 + pb * .72], [.011], 6), 1), (*bola(kn + L * .20 + pb, (.024, .024, .020), 8, 6), 1), (*bola(kn + L * .82 + pb * .72, (.018, .018, .016), 8, 6), 0)], [bro, fer], c, True)
# ---------------------------------------------------------------- cinto e saiote: túnica vermelha e tiras de couro com ponteira, em física
CI = {PE: .75, "spine_01": .25}; peca("cinto", fora_de(lisa(cinta(.945, 1.005, .034), 6, True), V(0, -.03, .97), .016), fer, CI, True); peca("cinto_b", fora_de(lisa(cinta(.940, .954, .046, k=2), 6, True), V(0, -.03, .95), .012) + fora_de(lisa(cinta(.996, 1.010, .044, k=2), 6, True), V(0, -.03, 1.), .012), bro, CI, True)
p, l_, c_, o = base_local(-90, .975, .050); peca("fivela", [(*torno(p, o, [(-.016, .040), (-.006, .050), (.010, .048), (.016, .034)], 14, l_), 0), (*bola(p + o * .014, (.022, .010, .022), 10, 7, (l_, o, c_)), 1)], [bro, luz], CI, True)
def coxas(p): k = float(1 - suave(.74, .95, p[2])) * .78; s = float(suave(-.07, .07, p[0])); return {PE: 1 - k, "thigh_l": k * s, "thigh_r": k * (1 - s)}
# painéis soltos, como no saiote romano: num anel fechado a coxa que avança levanta o pano inteiro
N, NL, NC = 11, 6, 3; US = np.linspace(0, NC - 1, 7)
for camada, (comp, larg, r0, fo, m_) in enumerate(((.300, 25., .0, .020, [cri, cri]), (.262, 13.5, .020, .042, [cou, bro]))):
    for i in range(N):
        g0 = -90 + 360 * (i + .5 * camada) / N; nome = ("pano_%d" if camada == 0 else "tira_%d") % i
        G = [[elipse(g0 + larg * x, .966 - comp * q, .232 + r0 + .050 * q, .178 + r0 + .056 * q, -.028) for x in (-1, 0, 1)] for q in np.linspace(0, 1, NL)]
        pano(nome, G, PE, coxas, [1, .40, .10, .03, .01, .01], folga=fo, vento=.40, bate=("tronco", "pernas"), peso=3.0, dobra=.12, dentro=.25)
        q = np.linspace(0, 1, 13)[:, None] * (1 - (.10 if camada else .02) * np.abs(US - 1)) * (NL - 1); veste(nome, nome, np.tile(US, (13, 1)), q, .009 if camada == 0 else .014, m_, 0, 0, 0, pinta_=(lambda u, q: 1 if q > NL - 1.85 else 0) if camada else None)
M.cfg.update({"raios": {"quadril": (.156, .156), "barriga": (.155, .160), "peito": (.190, .135), "thigh_": (.112, .090), "calf_": (.100, .090), "foot_": (.080, .068), "upperarm_": (.095, .080), "lowerarm_": (.120, .115)}, "vento": {"idle": [0, 1.0, .1], "victory": [0, 1.6, .3], "intro": [0, 1.4, .3], "via": [0, [.6, 2.0, .8], [0, -1.0, 1.4, .2]]}}); perfil(.012); salva(sai)
