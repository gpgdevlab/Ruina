"""NYRA VARENNE pela referência do dono do jogo: espiã de traje preto, colete verde-petróleo com zíper e três fivelas, tiras na coxa, joelheiras
e dois bastões. Continua ruiva, de rabo de cavalo comprida, e com a eletricidade dela. Era a roupa normal; hoje é a skin MENSAGEIRA e a base da
roupa de agora (nyra.py). uso: python nyra_mensageira.py <nyra antiga.blend> <saida.blend>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from irmas import *
import irmas
ent, sai = sys.argv[1:3]; ESC = 1.24; corpo("nyra", ent, ESC, {"thigh": 1.03, "upperarm": 1.04}); rg = np.random.default_rng(5)
pele = mat("pele", (.86, .60, .48)); cab = mat("cabelo", (.62, .13, .05)); malha = mat("malha", (.05, .055, .08)); col = mat("colete", (.05, .22, .24)); cob = mat("cobre", (.72, .40, .20)); cou = mat("couro", (.15, .10, .11)); pre = mat("preto", (.03, .03, .045)); raio = mat("raio", (1., .92, .35), 3.)
bra = mat("olho", (.95, .94, .94)); iri = mat("iris", (.08, .50, .36)); esc = mat("escuro", (.03, .02, .03)); sbr = mat("sobrancelha", (.40, .09, .04)); boc = mat("boca", (.62, .16, .16)); som = mat("sombra", (.45, .24, .22))
def cor_corpo(c, d):
    if d in ("head", "neck_01"): return 0
    if d[:4] in MAO: return 0 if DEDO(d) else 2
    if c[1] < -.03 and c[2] > 1.335 and abs(c[0]) < .012 + (c[2] - 1.335) * .55: return 0      # zíper aberto no pescoço
    return 1
pinta("Corpo", [pele, malha, cou], cor_corpo); rosto(bra, iri, esc, sbr, som, boc)
# ---------------------------------------------------------------- colete com zíper, painéis e três fivelas
TR = {"spine_01", "spine_02", "spine_03", "pelvis", "clavicle_l", "clavicle_r"}
no_tronco = lambda P, o: np.isin(o, list(TR)) | ((np.char.startswith(o.astype(str), "upperarm")) & (np.abs(P[:, 0]) < .150))
vale = lambda P: ~((P[:, 1] < -.03) & (P[:, 2] > 1.315) & (np.abs(P[:, 0]) < .020 + (P[:, 2] - 1.315) * .75))
casca("colete", "Corpo", lambda P, o: no_tronco(P, o) & (P[:, 2] > 1.015) & (P[:, 2] < 1.385) & (np.abs(P[:, 0]) < I(P[:, 2], [1.0, 1.24, 1.30, 1.36], [.3, .160, .138, .118])) & vale(P), .0125, col, apara=14)
casca("gola", "Corpo", lambda P, o: (P[:, 2] > 1.385) & (P[:, 2] < 1.455) & (np.isin(o, ["neck_01", "spine_03", "clavicle_l", "clavicle_r"])) & ~((P[:, 1] < -.03) & (np.abs(P[:, 0]) < .040)), .013, pre, apara=10)
C.tr = so_tronco("Corpo", "colete"); PT = pele_de("Corpo", mistura=({"spine_03": 1.}, .0)); BA = pele_de("Corpo", mistura=({"spine_01": .5, "pelvis": .5}, .5))
peca("ziper", [tubo([tronco(-90, z, .004) for z in np.linspace(1.018, 1.312, 12)], [.0065], 6)] + [bola(tronco(-90, 1.306, .012), (.008, .006, .013), 8, 6)], cob, PT)
for s in (1, -1): peca("lapela%d" % s, tubo([tronco(-90 + s * I(z, [1.312, 1.385], [3, 22]), z, .004) for z in np.linspace(1.308, 1.388, 6)], [.009, .010, .008], 6, .6), cob, PT)
for s in (1, -1):      # costuras que descem do ombro à cintura: dão leitura de painel no sprite
    peca("costura%d" % s, tubo([tronco(-90 + s * g_, z, .003) for g_, z in ((52, 1.345), (44, 1.29), (47, 1.23), (38, 1.16), (36, 1.09), (42, 1.03))], [.0055], 5, .7), pre, PT)
    peca("lateral%d" % s, tubo([tronco(-90 + s * g_, z, .003) for g_, z in ((98, 1.27), (96, 1.20), (94, 1.12), (95, 1.03))], [.0055], 5, .7), cob, PT)
for i, z in enumerate((1.150, 1.105, 1.060)):
    peca("tira_c%d" % i, fora_de(cinta(z - .011, z + .011, .005), V(0, -.03, z), .007), pre, BA)
    for g_ in (-104, -164): p, l, c_, o = base_local(g_, z, .012); peca("fivela_c%d_%d" % (i, -g_), caixa(p, (l, c_, o), (.017, .014, .006)), cob, BA)
C.tr = so_tronco("Corpo", "colete")
peca("cinto", fora_de(cinta(.955, .997, .010), V(0, -.03, .97), .012), cou, "pelvis"); p, l, c_, o = base_local(-90, .976, .024); peca("fivela", caixa(p, (l, c_, o), (.030, .022, .009)), cob, "pelvis")
for i, (g_, w) in enumerate(((-140, .030), (-172, .030), (160, .024), (-38, .030), (-10, .028))): p, l, c_, o = base_local(g_, .960, .032); peca("bolsa%d" % i, [(*caixa(p, (l, c_, o), (w, .032, .018)), 0), (*caixa(p + c_ * .016 + o * .008, (l, c_, o), (w * 1.05, .014, .014)), 1), (*bola(p + o * .023 + c_ * .006, (.006, .006, .005), 6, 5), 2)], [cou, pre, cob], "pelvis")
# ---------------------------------------------------------------- ombro, cotovelo e bracelete com a bobina
for s, l in ((1, "l"), (-1, "r")):
    lado = V(s, 0, .4); u_ = "upperarm_" + l; a_ = "lowerarm_" + l
    for i, (s0, s1, e) in enumerate(((-.02, .20, .020), (.14, .32, .015))): placa_membro("ombro%d%s" % (i, l), u_, s0, s1, -100, 100, e, [col if i == 0 else pre, cob], frente=lado, esp=.012, perfil=[.8, 1.2, 1.25, 1.2, 1.1, 1], solto={u_: .7, "clavicle_" + l: .3} if i == 0 else u_)
    placa_membro("cotovelo" + l, a_, -.06, .16, -75, 75, .012, [pre, cou], frente=(0, 1, 0), esp=.012, perfil=[.6, 1.2, 1.5, 1.5, 1.2, .6])
    a, c = h(a_), t(a_); n = np.linalg.norm(c - a); d = (c - a) / n; ref = np.cross(d, Z_); pt = [(*torno(a, d, [(n * .48, .038), (n * .50, .046), (n * .94, .038), (n * .97, .030)], 12, ref), 0)]
    for k in range(5): z = n * (.55 + .085 * k); w = .0455 - .0018 * k; b = .0042 if k % 2 else .0075; pt.append((*torno(a, d, [(z - b, w - .004), (z - b * .7, w + .004), (z + b * .7, w + .004), (z + b, w - .004)], 12, ref), 1 if k % 2 == 0 else 2))
    peca("bracelete" + l, pt, [cou, cob, raio], a_)
# ---------------------------------------------------------------- pernas: tiras na coxa, joelheira, canela e bota
bota(cou, pre, cob); BT = bvh("Corpo", "botal", "botar")
for s, l in ((1, "l"), (-1, "r")):
    th, ca = "thigh_" + l, "calf_" + l
    for i, x in enumerate((.40, .54)): anel_perna("tira_p%d%s" % (i, l), th, x, x + .062, .007, cou); G, c = membro(C.corpo, th, x + .014, x + .048, 40, 66, .017, 4, 3); peca("fivela_p%d%s" % (i, l), fora_de(G, c, .006), cob, th)
    placa_membro("estojo" + l, th, .33, .66, 78, 118, .020, [pre, cob], esp=.020, nv=5)
    placa_membro("joelho" + l, ca, -.10, .15, -68, 68, .012, [col, cob], esp=.012, perfil=[.5, 1.3, 1.8, 1.8, 1.3, .6], solto={ca: .55, th: .45})
    placa_membro("canela" + l, ca, .20, .80, -52, 52, .010, [pre, cob], B=BT, esp=.010, perfil=[1.2, 1.3, 1.2, 1.1, 1, .9])
    for i, x in enumerate((.17, .44, .66)): anel_perna("cano%d%s" % (i, l), ca, x, x + .055, .009, cob if i == 0 else pre, BT)
# ---------------------------------------------------------------- bastões: a mão fecha no cabo e o punho aponta a arma para a frente
for s, l in ((1, "l"), (-1, "r")):
    pc, la, fr, pa = pega(l, ESC, (45, 125, 190)); torce("hand_" + l, np.cross(la, fr), 38); d = un(la * .97 + fr * .22); l == "r" and ergue(l, d); q = lambda x: pc + d * x; e1 = un(np.cross(d, pa)); oss = "hand_" + l; k_ = 1 / ESC; w = lambda r: r * k_
    pt = [(*torno(pc, d, [(-.085 * k_, w(.010)), (-.078 * k_, w(.0125)), (.075 * k_, w(.0125)), (.082 * k_, w(.021)), (.094 * k_, w(.021)), (.100 * k_, w(.013)), (.395 * k_, w(.013)), (.405 * k_, w(.017))], 10), 0), (*torno(pc, d, [(-.104 * k_, w(.010)), (-.098 * k_, w(.019)), (-.084 * k_, w(.019)), (-.080 * k_, w(.010))], 10), 1)]
    for x in (.112, .150, .245, .340, .378): pt.append((*torno(q(x * k_), d, [(-w(.010), w(.013)), (-w(.007), w(.0215)), (w(.007), w(.0215)), (w(.010), w(.013))], 10), 1))
    for x in (.131, .359): pt.append((*torno(q(x * k_), d, [(-w(.013), w(.0125)), (-w(.010), w(.0175)), (w(.010), w(.0175)), (w(.013), w(.0125))], 8), 2))
    pt += [(*torno(q(.405 * k_), d, [(0, w(.022)), (w(.014), w(.022)), (w(.018), w(.012))], 10), 1), (*bola(q(.434 * k_), (w(.018),) * 3, 10, 7), 2)] + [(*tubo([q(x * k_) + e1 * w(.0135) * math.cos(x * 150) + np.cross(d, e1) * w(.0135) * math.sin(x * 150) for x in np.linspace(.165, .325, 40)], [w(.0045)], 5), 3)]; peca("bastao_" + l, pt, [pre, cob, raio, cou], oss); osso_arma(q(.36 * k_), oss, "arma" if l == "r" else "arma_l")
# ---------------------------------------------------------------- cabelo: rabo de cavalo alto e volumoso, preso numa argola de cobre; franja caída para o lado
touca(cab); RZ = (180, 30); penteado(cab, RZ, [-158, -144, -130, -117, -104, -92, -81, -71, -61, -52, -43, -34, -25, -16, -7, 2, 11, 20, 29, 38, 48, 58, 69, 81, 94, 108, 124, 142, 160, 178], r=(.008, .0145, .013, .008), alto=.007)
p0, d0 = rabo("rabo", RZ, cab, .47, r=.021, n=17, onda=.013, abre=.075, sobe=.062, vento=.55, peso=1.25)
peca("presilha", [(*torno(p0 + d0 * .002, d0, [(-.014, .024), (-.010, .034), (.010, .034), (.014, .024)], 12), 0)], cob, "head")
H = []
for az, el, fx, fz, r in ((14, 40, -.052, -.030, .019), (4, 40, -.062, -.052, .020), (-8, 41, -.068, -.080, .019), (-20, 41, -.060, -.104, .017), (-34, 38, -.046, -.124, .015), (26, 38, .050, -.060, .017), (40, 34, .040, -.112, .015)):
    p, d = cranio(az, el, .010); q = V(np.clip(p[0] + fx, -.092, .094), 0, p[2] + fz); y = -.045 - math.sqrt(max(.0004, 1 - (q[0] / .104) ** 2)) * I(q[2], [1.52, 1.58, 1.66], [.110, .124, .118]); q[1] = y
    m = (p + q) / 2 + un((p + q) / 2 - CR) * .022; H.append((cubica(p - d * .006, p + d * .020 + V(fx * .25, -.004, .010), m, q, 10), [r * .55, r, r * .85, .003], 6, .55, np.cross(d, V(fx, 0, fz))))
fios("franja", H, cab, linhas=5, prende=(1, .35, .14, .09, .06), bola_=(CR + V(0, -.012, -.010), .094), vento=.35)
# ---------------------------------------------------------------- abas do colete: duas caudas curtas de couro verde
P0 = pele_de("Corpo", n=16)
def COX(p): k = float(1 - suave(.80, .98, p[2])) * .85; s = float(suave(-.06, .06, p[0])); return {"pelvis": 1 - k, "thigh_l": k * s, "thigh_r": k * (1 - s)}
PR = lambda u, q: .005 * math.sin(u * math.pi * 3 + .6) * min(1, q * 1.6)      # pregas rasas: marcam o pano sem criar volume
for nome, s_ in (("aba_r", -1), ("aba_l", 1)):
    NL, NC = 11, 9; G = []
    for q in np.linspace(0, 1, NL):
        ln = []
        for u in np.linspace(0, 1, NC):      # u: 0 = meio das costas, 1 = lado do quadril; o lado é bem mais curto que o meio (corte em ponta)
            g_ = 90 - s_ * (4 + 60 * u); c = .50 - .28 * u ** 1.4; z = .978 - c * q; f_ = math.radians(g_); o_ = V(math.cos(f_), math.sin(f_), 0)
            r_ = max((tronco(g_, z_, .006) - V(0, -.02, 0)) @ o_ for z_ in np.arange(max(z, .86), .981, .02)); ln.append(V(0, -.02, z) + o_ * (r_ + PR(u, q)))      # deita no quadril e dali cai a prumo, sem abrir
        G.append(ln)
    pano(nome, G, "pelvis", COX, [1, .60, .12, .02, 0, 0, 0, 0, 0, 0, 0], folga=.006, vento=.45, bate=("tronco", "pernas"), peso=2.4, dobra=.05, dentro=.30)
    us = np.linspace(0, NC - 1, 41); veste(nome, nome, np.tile(us, (30, 1)), np.tile(np.linspace(0, NL - 1, 30)[:, None], (1, 41)), .006, [col, cob, pre], 0, 2, 1, pinta_=lambda u, q: 1 if q > NL - 1.55 or u < .22 else 0)
M.cfg.update({"raios": {"quadril": (.126, .124), "barriga": (.112, .118), "peito": (.120, .095), "thigh_": (.102, .078), "calf_": (.078, .066), "foot_": (.060, .050), "upperarm_": (.060, .055), "lowerarm_": (.062, .055)}, "vento": {"intro": [0, 1.6, .3], "victory": [0, 1.6, .3], "idle": [0, 1.2, .1]}}); perfil(.014); salva(sai)
